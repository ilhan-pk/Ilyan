use std::fs::File;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::Arc;
use std::time::Instant;

use anyhow::{Context, Result, anyhow, bail};
use candle_core::quantized::{QMatMul, gguf_file};
use candle_core::{DType, Device, Module, Tensor, D};
use rand::rngs::StdRng;
use rand::{Rng, SeedableRng};
use tokenizers::Tokenizer;

use crate::store::Sampling;

pub enum EngineCommand {
    Load { path: String, ctx_size: usize },
    Generate { id: u64, prompt: String, max_tokens: usize, sampling: Sampling },
}

pub enum EngineEvent {
    Loaded { ok: bool, error: Option<String>, path: String },
    Token { id: u64, text: String },
    Done { id: u64, tokens: usize, seconds: f64 },
    Error { id: u64, message: String },
}

pub struct EngineClient {
    pub cmd_tx: Sender<EngineCommand>,
    pub evt_rx: Receiver<EngineEvent>,
    stop: Arc<AtomicBool>,
}

impl EngineClient {
    pub fn load(&self, path: &str, ctx_size: usize) {
        self.stop.store(true, Ordering::SeqCst);
        let _ = self.cmd_tx.send(EngineCommand::Load {
            path: path.to_string(),
            ctx_size,
        });
    }

    pub fn generate(&self, id: u64, prompt: String, max_tokens: usize, sampling: Sampling) {
        self.stop.store(false, Ordering::SeqCst);
        let _ = self.cmd_tx.send(EngineCommand::Generate {
            id,
            prompt,
            max_tokens,
            sampling,
        });
    }

    pub fn stop(&self) {
        self.stop.store(true, Ordering::SeqCst);
    }
}

/// Spawns the persistent inference worker. The worker owns all model memory;
/// the UI thread only exchanges small messages with it.
pub fn spawn_engine() -> EngineClient {
    let (cmd_tx, cmd_rx) = channel::<EngineCommand>();
    let (evt_tx, evt_rx) = channel::<EngineEvent>();
    let stop = Arc::new(AtomicBool::new(false));
    let worker_stop = stop.clone();
    let tx = evt_tx.clone();
    std::thread::Builder::new()
        .name("ilyan-engine".to_string())
        .stack_size(8 * 1024 * 1024)
        .spawn(move || {
            worker_loop(cmd_rx, tx, worker_stop);
        })
        .expect("spawn inference worker");
    EngineClient {
        cmd_tx,
        evt_rx,
        stop,
    }
}

fn worker_loop(
    cmd_rx: Receiver<EngineCommand>,
    evt_tx: Sender<EngineEvent>,
    stop: Arc<AtomicBool>,
) {
    let tokenizer = match Tokenizer::from_bytes(include_bytes!("../assets/tokenizer.json")) {
        Ok(t) => t,
        Err(e) => {
            let _ = evt_tx.send(EngineEvent::Loaded {
                ok: false,
                error: Some(format!("Tokenizer failed to load: {e}")),
                path: String::new(),
            });
            return;
        }
    };
    let mut model: Option<QuantModel> = None;
    while let Ok(cmd) = cmd_rx.recv() {
        match cmd {
            EngineCommand::Load { path, ctx_size } => {
                stop.store(false, Ordering::SeqCst);
                model = None;
                match QuantModel::load(&path, ctx_size, &tokenizer) {
                    Ok(m) => {
                        model = Some(m);
                        let _ = evt_tx.send(EngineEvent::Loaded {
                            ok: true,
                            error: None,
                            path,
                        });
                    }
                    Err(e) => {
                        let _ = evt_tx.send(EngineEvent::Loaded {
                            ok: false,
                            error: Some(format!("{e:#}")),
                            path,
                        });
                    }
                }
            }
            EngineCommand::Generate {
                id,
                prompt,
                max_tokens,
                sampling,
            } => {
                let Some(m) = model.as_mut() else {
                    let _ = evt_tx.send(EngineEvent::Error {
                        id,
                        message: "No model is loaded. Upload a .gguf model first.".to_string(),
                    });
                    continue;
                };
                stop.store(false, Ordering::SeqCst);
                let prompt_ids = match tokenizer.encode(prompt.as_str(), false) {
                    Ok(enc) => enc.get_ids().to_vec(),
                    Err(e) => {
                        let _ = evt_tx.send(EngineEvent::Error {
                            id,
                            message: format!("Could not encode prompt: {e}"),
                        });
                        continue;
                    }
                };
                if prompt_ids.is_empty() {
                    let _ = evt_tx.send(EngineEvent::Error {
                        id,
                        message: "The prompt is empty.".to_string(),
                    });
                    continue;
                }
                let started = Instant::now();
                let tx_tok = evt_tx.clone();
                let mut on_token = |delta: String| {
                    let _ = tx_tok.send(EngineEvent::Token { id, text: delta });
                };
                let result = m.generate(
                    &tokenizer,
                    &prompt_ids,
                    max_tokens,
                    &sampling,
                    &stop,
                    &mut on_token,
                );
                match result {
                    Ok(tokens) => {
                        let _ = evt_tx.send(EngineEvent::Done {
                            id,
                            tokens,
                            seconds: started.elapsed().as_secs_f64(),
                        });
                    }
                    Err(e) => {
                        let _ = evt_tx.send(EngineEvent::Error {
                            id,
                            message: format!("{e:#}"),
                        });
                    }
                }
            }
        }
    }
}

struct Layer {
    wq: QMatMul,
    wk: QMatMul,
    wv: QMatMul,
    wo: QMatMul,
    gate: QMatMul,
    up: QMatMul,
    down: QMatMul,
    attn_norm: Tensor,
    ffn_norm: Tensor,
    k_cache: Option<Tensor>,
    v_cache: Option<Tensor>,
}

struct QuantModel {
    embed: QMatMul,
    output: QMatMul,
    norm: Tensor,
    layers: Vec<Layer>,
    n_head: usize,
    n_kv_head: usize,
    head_dim: usize,
    hidden: usize,
    vocab: usize,
    rms_eps: f64,
    max_ctx: usize,
    cos: Tensor,
    sin: Tensor,
    eos_ids: Vec<u32>,
    device: Device,
}

fn meta_u32(ct: &gguf_file::Content, key: &str) -> Option<usize> {
    ct.metadata.get(key).and_then(|v| v.to_u32().ok()).map(|v| v as usize)
}
fn meta_f32(ct: &gguf_file::Content, key: &str) -> Option<f32> {
    ct.metadata.get(key).and_then(|v| v.to_f32().ok())
}

impl QuantModel {
    fn load(path: &str, ctx_size: usize, tokenizer: &Tokenizer) -> Result<Self> {
        let mut f = File::open(path).with_context(|| format!("Cannot open {path}"))?;
        let ct = gguf_file::Content::read(&mut f).context("Not a valid GGUF model file")?;
        let arch = ct
            .metadata
            .get("general.architecture")
            .and_then(|v| v.to_string().ok())
            .cloned()
            .unwrap_or_else(|| "llama".to_string());
        if arch != "llama" {
            bail!("Unsupported model architecture: {arch} (expected llama)");
        }
        let prefix = "llama.";
        let n_head = meta_u32(&ct, &format!("{prefix}attention.head_count"))
            .ok_or_else(|| anyhow!("GGUF is missing attention.head_count"))?;
        let n_kv_head = meta_u32(&ct, &format!("{prefix}attention.head_count_kv")).unwrap_or(n_head);
        let n_layer = meta_u32(&ct, &format!("{prefix}block_count"))
            .ok_or_else(|| anyhow!("GGUF is missing block_count"))?;
        let hidden = meta_u32(&ct, &format!("{prefix}embedding_length"))
            .ok_or_else(|| anyhow!("GGUF is missing embedding_length"))?;
        let head_dim = hidden / n_head;
        let rms_eps = meta_f32(&ct, &format!("{prefix}attention.layer_norm_rms_epsilon"))
            .unwrap_or(1e-5) as f64;
        let rope_theta = meta_f32(&ct, &format!("{prefix}rope.freq_base")).unwrap_or(10000.0);
        if n_head == 0 || n_kv_head == 0 || head_dim == 0 || n_head % n_kv_head != 0 {
            bail!("Invalid attention dimensions in GGUF metadata");
        }
        let n_ctx_train = meta_u32(&ct, &format!("{prefix}context_length")).unwrap_or(8192);
        let max_ctx = ctx_size.min(n_ctx_train).max(256);
        let device = Device::Cpu;

        // Read token embeddings once; tied models reuse the same storage for lm_head.
        let tok_arc = Arc::new(
            ct.tensor(&mut f, "token_embd.weight", &device)
                .context("GGUF is missing token_embd.weight")?,
        );
        let (vocab, emb_hidden) = tok_arc.shape().dims2()?;
        if emb_hidden != hidden {
            bail!("Embedding width {emb_hidden} does not match hidden size {hidden}");
        }
        let embed = QMatMul::from_arc(tok_arc.clone())?;
        let output = match ct.tensor(&mut f, "output.weight", &device) {
            Ok(q) => QMatMul::from_qtensor(q)?,
            Err(_) => QMatMul::from_arc(tok_arc.clone())?,
        };
        let norm = ct
            .tensor(&mut f, "output_norm.weight", &device)
            .context("GGUF is missing output_norm.weight")?
            .dequantize(&device)?
            .to_dtype(DType::F32)?;

        let mut layers = Vec::with_capacity(n_layer);
        for i in 0..n_layer {
            let p = format!("blk.{i}");
            let wq = ct
                .tensor(&mut f, &format!("{p}.attn_q.weight"), &device)
                .with_context(|| format!("GGUF is missing {p}.attn_q.weight"))?;
            let wk = ct.tensor(&mut f, &format!("{p}.attn_k.weight"), &device)?;
            let wv = ct.tensor(&mut f, &format!("{p}.attn_v.weight"), &device)?;
            let wo = ct.tensor(&mut f, &format!("{p}.attn_output.weight"), &device)?;
            let gate = ct.tensor(&mut f, &format!("{p}.ffn_gate.weight"), &device)?;
            let up = ct.tensor(&mut f, &format!("{p}.ffn_up.weight"), &device)?;
            let down = ct.tensor(&mut f, &format!("{p}.ffn_down.weight"), &device)?;
            let attn_norm = ct
                .tensor(&mut f, &format!("{p}.attn_norm.weight"), &device)?
                .dequantize(&device)?
                .to_dtype(DType::F32)?;
            let ffn_norm = ct
                .tensor(&mut f, &format!("{p}.ffn_norm.weight"), &device)?
                .dequantize(&device)?
                .to_dtype(DType::F32)?;
            layers.push(Layer {
                wq: QMatMul::from_qtensor(wq)?,
                wk: QMatMul::from_qtensor(wk)?,
                wv: QMatMul::from_qtensor(wv)?,
                wo: QMatMul::from_qtensor(wo)?,
                gate: QMatMul::from_qtensor(gate)?,
                up: QMatMul::from_qtensor(up)?,
                down: QMatMul::from_qtensor(down)?,
                attn_norm,
                ffn_norm,
                k_cache: None,
                v_cache: None,
            });
        }

        let half = head_dim / 2;
        let mut cos_data = vec![0f32; max_ctx * half];
        let mut sin_data = vec![0f32; max_ctx * half];
        let inv_freq: Vec<f32> = (0..half)
            .map(|i| 1.0f32 / rope_theta.powf((2 * i) as f32 / head_dim as f32))
            .collect();
        for pos in 0..max_ctx {
            for i in 0..half {
                let a = pos as f32 * inv_freq[i];
                cos_data[pos * half + i] = a.cos();
                sin_data[pos * half + i] = a.sin();
            }
        }
        let cos = Tensor::from_vec(cos_data, (max_ctx, half), &device)?;
        let sin = Tensor::from_vec(sin_data, (max_ctx, half), &device)?;

        let mut eos_ids = Vec::new();
        for t in ["<|im_end|>", "<|endoftext|>", "</s>"] {
            if let Some(id) = tokenizer.token_to_id(t) {
                if !eos_ids.contains(&id) {
                    eos_ids.push(id);
                }
            }
        }

        Ok(Self {
            embed,
            output,
            norm,
            layers,
            n_head,
            n_kv_head,
            head_dim,
            hidden,
            vocab,
            rms_eps,
            max_ctx,
            cos,
            sin,
            eos_ids,
            device,
        })
    }

    fn reset_cache(&mut self) {
        for layer in self.layers.iter_mut() {
            layer.k_cache = None;
            layer.v_cache = None;
        }
    }

}

fn apply_rope_with(x: &Tensor, pos: usize, rope_cos: &Tensor, rope_sin: &Tensor) -> Result<Tensor> {
        let (b, h, seq, hd) = x.dims4()?;
        let half = hd / 2;
        let cos = rope_cos.narrow(0, pos, seq)?.reshape((1, 1, seq, half))?;
        let sin = rope_sin.narrow(0, pos, seq)?.reshape((1, 1, seq, half))?;
        let x1 = x.narrow(D::Minus1, 0, half)?;
        let x2 = x.narrow(D::Minus1, half, half)?;
        let c = cos.broadcast_as((b, h, seq, half))?;
        let s = sin.broadcast_as((b, h, seq, half))?;
        let o1 = (x1.broadcast_mul(&c)? - x2.broadcast_mul(&s)?)?;
        let o2 = (x2.broadcast_mul(&c)? + x1.broadcast_mul(&s)?)?;
        let out = Tensor::cat(&[o1, o2], D::Minus1)?.contiguous()?;
        Ok(out)
}

impl QuantModel {
    fn forward(&mut self, ids: &[u32], index_pos: usize) -> Result<Vec<f32>> {
        let seq = ids.len();
        if seq == 0 {
            bail!("empty input");
        }
        let input = Tensor::from_slice(ids, (1, seq), &self.device)?;
        let mut x = self.embed.embedding(&input)?;
        // [1, seq, hidden]
        let mask = if seq > 1 {
            let kv_len = index_pos + seq;
            let mut data = vec![0f32; seq * kv_len];
            for i in 0..seq {
                let last_allowed = index_pos + i;
                for j in (last_allowed + 1)..kv_len {
                    data[i * kv_len + j] = f32::NEG_INFINITY;
                }
            }
            Some(Tensor::from_vec(data, (1, 1, seq, kv_len), &self.device)?)
        } else {
            None
        };
        let n_rep = self.n_head / self.n_kv_head;
        let inv_sqrt = 1.0 / (self.head_dim as f64).sqrt();
        for layer in self.layers.iter_mut() {
            let h = rms_norm(&x, &layer.attn_norm, self.rms_eps)?;
            let q = linear(&layer.wq, &h)?;
            let k = linear(&layer.wk, &h)?;
            let v = linear(&layer.wv, &h)?;
            let q = q
                .reshape((1, seq, self.n_head, self.head_dim))?
                .transpose(1, 2)?
                .contiguous()?;
            let k = k
                .reshape((1, seq, self.n_kv_head, self.head_dim))?
                .transpose(1, 2)?
                .contiguous()?;
            let v = v
                .reshape((1, seq, self.n_kv_head, self.head_dim))?
                .transpose(1, 2)?
                .contiguous()?;
            let q = apply_rope_with(&q, index_pos, &self.cos, &self.sin)?;
            let k = apply_rope_with(&k, index_pos, &self.cos, &self.sin)?;
            let (k, v) = match (&layer.k_cache, &layer.v_cache) {
                (Some(ck), Some(cv)) => (
                    Tensor::cat(&[ck, &k], 2)?.contiguous()?,
                    Tensor::cat(&[cv, &v], 2)?.contiguous()?,
                ),
                _ => (k, v),
            };
            layer.k_cache = Some(k.clone());
            layer.v_cache = Some(v.clone());
            let k_rep = repeat_kv(&k, n_rep)?;
            let att = q.matmul(&k_rep.t()?)?;
            let att = (att * inv_sqrt)?;
            let att = match &mask {
                Some(m) => att.broadcast_add(m)?,
                None => att,
            };
            let probs = softmax_last_dim(&att)?;
            let v_rep = repeat_kv(&v, n_rep)?;
            let out = probs.matmul(&v_rep)?;
            let out = out
                .transpose(1, 2)?
                .contiguous()?
                .reshape((1, seq, self.hidden))?;
            let out = linear(&layer.wo, &out)?;
            x = (x + out)?;

            let h2 = rms_norm(&x, &layer.ffn_norm, self.rms_eps)?;
            let gate = linear(&layer.gate, &h2)?;
            let up = linear(&layer.up, &h2)?;
            let act = (silu(&gate)? * up)?;
            let down = linear(&layer.down, &act)?;
            x = (x + down)?;
        }
        let last = x.narrow(1, seq - 1, 1)?; // [1, 1, hidden]
        let last = rms_norm(&last, &self.norm, self.rms_eps)?;
        let logits = linear(&self.output, &last)?; // [1, 1, vocab]
        let logits = logits.reshape((self.vocab,))?;
        let out = logits.to_vec1::<f32>()?;
        Ok(out)
    }

    fn generate(
        &mut self,
        tokenizer: &Tokenizer,
        prompt_ids: &[u32],
        max_tokens: usize,
        sampling: &Sampling,
        stop: &AtomicBool,
        on_token: &mut dyn FnMut(String),
    ) -> Result<usize> {
        if self.max_ctx < 64 {
            bail!("Context size is too small");
        }
        self.reset_cache();
        let max_new = max_tokens.min(self.max_ctx.saturating_sub(8)).max(1);
        // Reserve room for the reply; keep the end of the prompt (assistant header).
        let max_prompt = self.max_ctx.saturating_sub(max_new).max(32);
        let prompt: Vec<u32> = if prompt_ids.len() > max_prompt {
            prompt_ids[prompt_ids.len() - max_prompt..].to_vec()
        } else {
            prompt_ids.to_vec()
        };
        // Chunked prefill keeps the attention score matrix small on phones
        // (e.g. 15 heads * 64 tokens * 4096 ctx instead of 4096 * 4096).
        const PREFILL_CHUNK: usize = 64;
        let mut pos = 0usize;
        let mut logits = Vec::new();
        while pos < prompt.len() {
            let end = (pos + PREFILL_CHUNK).min(prompt.len());
            logits = self.forward(&prompt[pos..end], pos)?;
            pos = end;
        }
        let mut generated: Vec<u32> = Vec::with_capacity(max_new);
        let mut recent: Vec<u32> = prompt.clone();
        let mut rng = make_rng(sampling.seed);
        let mut decoded = String::new();
        let mut produced = 0usize;

        for step in 0..max_new {
            if stop.load(Ordering::SeqCst) {
                break;
            }
            let next = sample_token(&logits, &recent, sampling, &mut rng);
            if self.eos_ids.contains(&next) {
                break;
            }
            generated.push(next);
            recent.push(next);
            produced += 1;

            if let Ok(text) = tokenizer.decode(&generated, true) {
                if text != decoded {
                    if text.starts_with(&decoded) {
                        let delta = text[decoded.len()..].to_string();
                        decoded = text;
                        if !delta.is_empty() {
                            on_token(delta);
                        }
                    } else {
                        // Rare UTF-8 boundary rewrite: emit the new full tail conservatively.
                        let common = decoded
                            .chars()
                            .zip(text.chars())
                            .take_while(|(a, b)| a == b)
                            .count();
                        let prefix_bytes: usize =
                            decoded.chars().take(common).map(|c| c.len_utf8()).sum();
                        let delta = text[prefix_bytes..].to_string();
                        decoded = text;
                        if !delta.is_empty() {
                            on_token(delta);
                        }
                    }
                }
            }

            if step + 1 >= max_new || stop.load(Ordering::SeqCst) {
                break;
            }
            if pos >= self.max_ctx {
                break;
            }
            logits = self.forward(&[next], pos)?;
            pos += 1;
        }
        Ok(produced)
    }
}

fn linear(w: &QMatMul, x: &Tensor) -> Result<Tensor> {
    let dims = x.dims().to_vec();
    let hidden = *dims
        .last()
        .ok_or_else(|| anyhow!("linear input without dims"))?;
    let rows: usize = dims[..dims.len() - 1].iter().product::<usize>().max(1);
    let x2 = x.contiguous()?.reshape((rows, hidden))?;
    let y = w.forward(&x2)?;
    let out_dim = y.dims2()?.1;
    let mut out_shape = dims;
    out_shape.pop();
    out_shape.push(out_dim);
    Ok(y.reshape(out_shape)?)
}

fn rms_norm(x: &Tensor, weight: &Tensor, eps: f64) -> Result<Tensor> {
    let x = x.to_dtype(DType::F32)?;
    let hidden = x.dim(D::Minus1)?;
    let var = (x.sqr()?.sum_keepdim(D::Minus1)? / hidden as f64)?;
    let denom = (var + eps)?.sqrt()?;
    let normed = x.broadcast_div(&denom)?;
    Ok(normed.broadcast_mul(weight)?)
}

fn silu(x: &Tensor) -> Result<Tensor> {
    let neg = x.neg()?.exp()?;
    let ones = Tensor::ones_like(&neg)?;
    let denom = (neg + ones)?;
    Ok(x.broadcast_div(&denom)?)
}

fn softmax_last_dim(xs: &Tensor) -> Result<Tensor> {
    let max = xs.max_keepdim(D::Minus1)?;
    let diff = xs.broadcast_sub(&max)?;
    let num = diff.exp()?;
    let den = num.sum_keepdim(D::Minus1)?;
    Ok(num.broadcast_div(&den)?)
}

fn repeat_kv(xs: &Tensor, n_rep: usize) -> Result<Tensor> {
    if n_rep <= 1 {
        Ok(xs.clone())
    } else {
        let (b, heads, seq, dim) = xs.dims4()?;
        let cat = Tensor::cat(&vec![xs; n_rep], 2)?;
        Ok(cat.reshape((b, heads * n_rep, seq, dim))?.contiguous()?)
    }
}

fn make_rng(seed: i64) -> StdRng {
    if seed >= 0 {
        StdRng::seed_from_u64(seed as u64)
    } else {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos() as u64)
            .unwrap_or(0x1234_5678);
        let mix = nanos ^ (std::process::id() as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        StdRng::seed_from_u64(mix)
    }
}

fn sample_token(logits: &[f32], recent: &[u32], p: &Sampling, rng: &mut StdRng) -> u32 {
    let n = logits.len();
    if n == 0 {
        return 0;
    }
    let mut scores: Vec<f32> = logits.to_vec();
    // Repetition penalty (disabled at 1.0).
    if p.repeat_penalty > 1.0 && p.repeat_last_n > 0 {
        let start = recent.len().saturating_sub(p.repeat_last_n);
        for &id in &recent[start..] {
            let idx = id as usize;
            if idx < n {
                if scores[idx] > 0.0 {
                    scores[idx] /= p.repeat_penalty;
                } else {
                    scores[idx] *= p.repeat_penalty;
                }
            }
        }
    }
    let temp = p.temperature;
    if temp <= 0.0 || !temp.is_finite() {
        return argmax(&scores);
    }
    for s in scores.iter_mut() {
        *s /= temp;
        if s.is_nan() {
            *s = f32::NEG_INFINITY;
        }
    }
    // Top-K
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&a, &b| scores[b].total_cmp(&scores[a]));
    let k = if p.top_k == 0 || p.top_k >= n { n } else { p.top_k };
    let kept: Vec<usize> = order[..k].to_vec();
    // Softmax over top-k logits.
    let max_logit = kept
        .iter()
        .map(|&i| scores[i])
        .fold(f32::NEG_INFINITY, f32::max);
    let mut probs: Vec<(usize, f32)> = kept
        .iter()
        .map(|&i| {
            let v = if scores[i].is_finite() {
                (scores[i] - max_logit).exp()
            } else {
                0.0
            };
            (i, v)
        })
        .collect();
    let total: f32 = probs.iter().map(|(_, v)| *v).sum();
    if !(total > 0.0) || !total.is_finite() {
        return order[0] as u32;
    }
    for (_, v) in probs.iter_mut() {
        *v /= total;
    }
    // Top-P (nucleus): keep smallest set of most likely tokens whose cumulative prob >= top_p.
    probs.sort_by(|a, b| b.1.total_cmp(&a.1));
    let top_p = p.top_p.clamp(0.0, 1.0);
    let mut cumulative = 0.0f32;
    let mut keep_count = 0usize;
    if top_p <= 0.0 || top_p >= 1.0 {
        keep_count = probs.len();
    } else {
        for (idx, (_, prob)) in probs.iter().enumerate() {
            cumulative += *prob;
            keep_count = idx + 1;
            if cumulative >= top_p {
                break;
            }
        }
    }
    probs.truncate(keep_count.max(1));
    // Min-P: drop tokens far below the most likely one.
    let max_prob = probs.first().map(|x| x.1).unwrap_or(0.0);
    if p.min_p > 0.0 && p.min_p < 1.0 {
        probs.retain(|(_, prob)| *prob >= p.min_p * max_prob);
        if probs.is_empty() {
            probs.push((order[0], 1.0));
        }
    }
    // Renormalize after truncation.
    let total: f32 = probs.iter().map(|(_, v)| *v).sum();
    if !(total > 0.0) || !total.is_finite() {
        return order[0] as u32;
    }
    let r: f32 = rng.sample::<f32, _>(rand::distributions::Standard) * total;
    let mut acc = 0.0f32;
    for (idx, prob) in &probs {
        acc += *prob;
        if r <= acc {
            return *idx as u32;
        }
    }
    probs.last().map(|(i, _)| *i as u32).unwrap_or(order[0] as u32)
}

fn argmax(xs: &[f32]) -> u32 {
    let mut best = 0usize;
    let mut best_v = f32::NEG_INFINITY;
    for (i, v) in xs.iter().enumerate() {
        if v.total_cmp(&best_v) == std::cmp::Ordering::Greater {
            best_v = *v;
            best = i;
        }
    }
    best as u32
}
