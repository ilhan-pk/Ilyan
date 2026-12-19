use candle_core::{DType, Device, Result, Tensor, Var, D};
use candle_nn::ops;
use serde::Deserialize;

#[derive(Debug, Clone, Deserialize)]
pub struct HfConfig {
    pub hidden_size: usize,
    pub intermediate_size: usize,
    pub vocab_size: usize,
    pub num_hidden_layers: usize,
    pub num_attention_heads: usize,
    pub num_key_value_heads: Option<usize>,
    pub rms_norm_eps: f64,
    #[serde(default = "default_rope_theta")]
    pub rope_theta: f32,
    pub max_position_embeddings: usize,
    pub tie_word_embeddings: Option<bool>,
    pub eos_token_id: Option<u32>,
    pub bos_token_id: Option<u32>,
}

fn default_rope_theta() -> f32 {
    10_000.0
}

#[derive(Debug, Clone)]
pub struct Config {
    pub hidden_size: usize,
    pub intermediate_size: usize,
    pub vocab_size: usize,
    pub num_hidden_layers: usize,
    pub num_attention_heads: usize,
    pub num_key_value_heads: usize,
    pub rms_norm_eps: f64,
    pub rope_theta: f32,
    pub max_position_embeddings: usize,
    pub tie_word_embeddings: bool,
    pub eos_token_id: u32,
    pub bos_token_id: u32,
}

impl From<&HfConfig> for Config {
    fn from(h: &HfConfig) -> Self {
        Self {
            hidden_size: h.hidden_size,
            intermediate_size: h.intermediate_size,
            vocab_size: h.vocab_size,
            num_hidden_layers: h.num_hidden_layers,
            num_attention_heads: h.num_attention_heads,
            num_key_value_heads: h.num_key_value_heads.unwrap_or(h.num_attention_heads),
            rms_norm_eps: h.rms_norm_eps,
            rope_theta: h.rope_theta,
            max_position_embeddings: h.max_position_embeddings,
            tie_word_embeddings: h.tie_word_embeddings.unwrap_or(false),
            eos_token_id: h.eos_token_id.unwrap_or(2),
            bos_token_id: h.bos_token_id.unwrap_or(1),
        }
    }
}

pub const LORA_R: usize = 16;
pub const LORA_ALPHA: f64 = 32.0;

/// A frozen linear layer plus a trainable low-rank adapter (LoRA).
#[derive(Debug, Clone)]
pub struct LoraLinear {
    /// Frozen base weight `[out, in]` (plain Tensor, never a Var).
    pub base: Tensor,
    /// Trainable A `[r, in]`.
    pub a: Var,
    /// Trainable B `[out, r]`.
    pub b: Var,
    pub scale: f64,
}

impl LoraLinear {
    pub fn new(base: Tensor, prev: Option<(Tensor, Tensor)>, device: &Device) -> Result<Self> {
        let (out_dim, in_dim) = base.dims2()?;
        let (a_data, b_data) = match prev {
            Some((a, b)) => (a, b),
            None => {
                let bound = 1.0 / (in_dim as f64).sqrt();
                let a = Var::rand_f64(-bound, bound, (LORA_R, in_dim), DType::F32, device)?;
                let b = Var::zeros((out_dim, LORA_R), DType::F32, device)?;
                return Ok(Self {
                    base,
                    a,
                    b,
                    scale: LORA_ALPHA / LORA_R as f64,
                });
            }
        };
        Ok(Self {
            base,
            a: Var::from_tensor(&a_data)?,
            b: Var::from_tensor(&b_data)?,
            scale: LORA_ALPHA / LORA_R as f64,
        })
    }

    pub fn forward(&self, x: &Tensor) -> Result<Tensor> {
        let base = linear(x, &self.base)?;
        let a = linear(x, self.a.as_tensor())?;
        let b = linear(&a, self.b.as_tensor())?;
        let b = b.affine(self.scale, 0.0)?;
        base.add(&b)
    }
}

/// Matrix multiply the last dimension of `x` by weight^T (weight is `[out, in]`).
fn linear(x: &Tensor, weight: &Tensor) -> Result<Tensor> {
    let dims = x.dims().to_vec();
    let rank = dims.len();
    if rank < 2 || weight.rank() != 2 {
        candle_core::bail!("linear: bad shapes {:?} and {:?}", x.shape(), weight.shape());
    }
    let in_dim = dims[rank - 1];
    let out_dim = weight.dim(0)?;
    let rows: usize = dims[..rank - 1].iter().product();
    let x2 = x.contiguous()?.reshape((rows, in_dim))?;
    let y = x2.matmul(&weight.t()?)?; // [rows, out_dim]
    let mut out_dims = dims[..rank - 1].to_vec();
    out_dims.push(out_dim);
    y.reshape(out_dims)
}

fn rms_norm_slow(x: &Tensor, weight: &Tensor, eps: f64) -> Result<Tensor> {
    let hidden = x.dim(D::Minus1)?;
    let var = (x.sqr()?.sum_keepdim(D::Minus1)? / hidden as f64)?;
    let denom = (var + eps)?.sqrt()?;
    let normed = x.broadcast_div(&denom)?;
    normed.broadcast_mul(weight)
}

pub struct Cache {
    pub kvs: Vec<Option<(Tensor, Tensor)>>,
    pub cos: Tensor,
    pub sin: Tensor,
    pub use_kv_cache: bool,
}

impl Cache {
    pub fn new(cfg: &Config, device: &Device) -> Result<Self> {
        let head_dim = cfg.hidden_size / cfg.num_attention_heads;
        let inv_freq: Vec<f32> = (0..head_dim)
            .step_by(2)
            .map(|i| 1f32 / cfg.rope_theta.powf(i as f32 / head_dim as f32))
            .collect();
        let theta = Tensor::new(inv_freq.as_slice(), device)?;
        let idx = Tensor::arange(0u32, cfg.max_position_embeddings as u32, device)?
            .to_dtype(DType::F32)?
            .reshape((cfg.max_position_embeddings, 1))?;
        let idx_theta = idx.matmul(&theta.reshape((1, theta.elem_count()))?)?;
        let cos = idx_theta.cos()?;
        let sin = idx_theta.sin()?;
        Ok(Self {
            kvs: vec![None; cfg.num_hidden_layers],
            cos,
            sin,
            use_kv_cache: false,
        })
    }
}

fn softmax_last_dim(xs: &Tensor) -> Result<Tensor> {
    let max = xs.max_keepdim(D::Minus1)?;
    let diff = xs.broadcast_sub(&max)?;
    let num = diff.exp()?;
    let den = num.sum_keepdim(D::Minus1)?;
    num.broadcast_div(&den)
}

fn repeat_kv(xs: &Tensor, n_rep: usize) -> Result<Tensor> {
    if n_rep == 1 {
        Ok(xs.clone())
    } else {
        let (b, heads, seq, dim) = xs.dims4()?;
        Tensor::cat(&vec![xs; n_rep], 2)?.reshape((b, heads * n_rep, seq, dim))
    }
}

fn rotate_half(x: &Tensor) -> Result<Tensor> {
    let last_dim = x.dim(D::Minus1)?;
    let x1 = x.narrow(D::Minus1, 0, last_dim / 2)?;
    let x2 = x.narrow(D::Minus1, last_dim / 2, last_dim - last_dim / 2)?;
    Tensor::cat(&[&x2.neg()?, &x1], D::Minus1)
}

/// Differentiable RoPE matching HF's non-interleaved llama rotation.
fn rope_diff(x: &Tensor, cos: &Tensor, sin: &Tensor) -> Result<Tensor> {
    let (_b, _h, seq_len, _d) = x.dims4()?;
    let cos = Tensor::cat(&[cos, cos], D::Minus1)?;
    let sin = Tensor::cat(&[sin, sin], D::Minus1)?;
    let cos = cos.narrow(0, 0, seq_len)?.unsqueeze(0)?.unsqueeze(0)?;
    let sin = sin.narrow(0, 0, seq_len)?.unsqueeze(0)?.unsqueeze(0)?;
    let a = x.broadcast_mul(&cos)?;
    let b = rotate_half(x)?.broadcast_mul(&sin)?;
    a + b
}

fn causal_mask(seq_len: usize, kv_len: usize, past: usize, device: &Device) -> Result<Tensor> {
    // Additive mask broadcastable to [b, heads, seq_len, kv_len].
    let mut data = vec![0f32; seq_len * kv_len];
    for i in 0..seq_len {
        for j in 0..kv_len {
            if j > past + i {
                data[i * kv_len + j] = -1e9f32;
            }
        }
    }
    Tensor::from_vec(data, (1, 1, seq_len, kv_len), device)
}

pub struct Attn {
    pub q: LoraLinear,
    pub k: LoraLinear,
    pub v: LoraLinear,
    pub o: LoraLinear,
    pub n_heads: usize,
    pub n_kv_heads: usize,
    pub head_dim: usize,
}

impl Attn {
    fn forward(
        &self,
        x: &Tensor,
        index_pos: usize,
        block_idx: usize,
        cache: &mut Cache,
    ) -> Result<Tensor> {
        let (b, seq, _hidden) = x.dims3()?;
        let q = self.q.forward(x)?;
        let k = self.k.forward(x)?;
        let v = self.v.forward(x)?;

        let q = q
            .reshape((b, seq, self.n_heads, self.head_dim))?
            .transpose(1, 2)?
            .contiguous()?;
        let k = k
            .reshape((b, seq, self.n_kv_heads, self.head_dim))?
            .transpose(1, 2)?
            .contiguous()?;
        let v = v
            .reshape((b, seq, self.n_kv_heads, self.head_dim))?
            .transpose(1, 2)?
            .contiguous()?;

        let cos = cache.cos.narrow(0, index_pos, seq)?;
        let sin = cache.sin.narrow(0, index_pos, seq)?;
        let q = rope_diff(&q, &cos, &sin)?;
        let k = rope_diff(&k, &cos, &sin)?;
        let (q, k, v, kv_len) = if cache.use_kv_cache {
            let (k, v) = match &cache.kvs[block_idx] {
                Some((ck, cv)) => {
                    let k = Tensor::cat(&[ck, &k], 2)?.contiguous()?;
                    let v = Tensor::cat(&[cv, &v], 2)?.contiguous()?;
                    (k, v)
                }
                None => (k, v),
            };
            cache.kvs[block_idx] = Some((k.clone(), v.clone()));
            let kv_len = k.dim(2)?;
            (q, k, v, kv_len)
        } else {
            (q, k, v, seq)
        };

        let k = repeat_kv(&k, self.n_heads / self.n_kv_heads)?;
        let v = repeat_kv(&v, self.n_heads / self.n_kv_heads)?;

        let att = (q.matmul(&k.t()?)? / (self.head_dim as f64).sqrt())?;
        let att = if seq > 1 {
            let past = kv_len - seq;
            let mask = causal_mask(seq, kv_len, past, x.device())?;
            att.broadcast_add(&mask)?
        } else {
            att
        };
        // NB: candle_nn::ops::softmax_last_dim is a custom op with no backward
        // pass, which would silently detach the q/k gradient path. Build the
        // softmax out of differentiable primitives instead.
        let att = softmax_last_dim(&att)?;
        let y = att.matmul(&v.contiguous()?)?;
        let y = y.transpose(1, 2)?.reshape((b, seq, self.n_heads * self.head_dim))?;
        self.o.forward(&y)
    }
}

pub struct Mlp {
    pub gate: LoraLinear,
    pub up: LoraLinear,
    pub down: LoraLinear,
}

impl Mlp {
    fn forward(&self, x: &Tensor) -> Result<Tensor> {
        let gate = self.gate.forward(x)?;
        let gate = ops::silu(&gate)?;
        let up = self.up.forward(x)?;
        let down = (&gate * &up)?;
        self.down.forward(&down)
    }
}

pub struct Layer {
    pub input_norm: Tensor,
    pub post_norm: Tensor,
    pub attn: Attn,
    pub mlp: Mlp,
}

pub struct Model {
    pub cfg: Config,
    pub device: Device,
    pub embed: Tensor,
    pub layers: Vec<Layer>,
    pub norm: Tensor,
    pub lm_head: Tensor,
}

fn get_f32(map: &std::collections::HashMap<String, Tensor>, name: &str) -> Result<Tensor> {
    let t = map
        .get(name)
        .ok_or_else(|| candle_core::Error::Msg(format!("missing tensor {name}")))?;
    t.to_dtype(DType::F32)
}

/// Load the PEFT adapter safetensors from an earlier Python or Rust run.
pub fn load_prev_adapter(
    dir: &str,
    cfg: &Config,
) -> Option<std::collections::HashMap<String, (Tensor, Tensor)>> {
    if dir.is_empty() {
        return None;
    }
    let path = std::path::Path::new(dir).join("adapter_model.safetensors");
    if !path.exists() {
        return None;
    }
    let tensors = match candle_core::safetensors::load(&path, &Device::Cpu) {
        Ok(t) => t,
        Err(e) => {
            eprintln!("could not load previous adapter: {e}");
            return None;
        }
    };
    let mut out = std::collections::HashMap::new();
    for i in 0..cfg.num_hidden_layers {
        for (mod_name, prefix) in module_names() {
            let base = format!("base_model.model.model.layers.{i}.{mod_name}");
            let a_name = format!("{base}{prefix}.lora_A.weight");
            let b_name = format!("{base}{prefix}.lora_B.weight");
            if let (Some(a), Some(b)) = (tensors.get(&a_name), tensors.get(&b_name)) {
                let (a, b) = match (a.to_dtype(DType::F32), b.to_dtype(DType::F32)) {
                    (Ok(a), Ok(b)) => (a, b),
                    _ => continue,
                };
                // Validate shapes against what this layer expects.
                let in_dim = match mod_name {
                    "mlp.down_proj" => cfg.intermediate_size,
                    _ => cfg.hidden_size,
                };
                let out_dim = match mod_name {
                    "mlp.down_proj" => cfg.hidden_size,
                    "mlp.gate_proj" | "mlp.up_proj" => cfg.intermediate_size,
                    "self_attn.k_proj" | "self_attn.v_proj" => {
                        cfg.num_key_value_heads * (cfg.hidden_size / cfg.num_attention_heads)
                    }
                    _ => cfg.hidden_size,
                };
                let a_shape = a.dims().to_vec();
                let b_shape = b.dims().to_vec();
                if a_shape == vec![LORA_R, in_dim] && b_shape == vec![out_dim, LORA_R] {
                    out.insert(mod_name.to_string() + &i.to_string(), (a, b));
                } else {
                    eprintln!("shape mismatch for {a_name}: {a_shape:?} {b_shape:?}");
                }
            }
        }
    }
    if out.is_empty() {
        None
    } else {
        eprintln!("restored {} adapter matrices from {}", out.len(), path.display());
        Some(out)
    }
}

fn module_names() -> [(&'static str, &'static str); 7] {
    [
        ("self_attn.q_proj", ""),
        ("self_attn.k_proj", ""),
        ("self_attn.v_proj", ""),
        ("self_attn.o_proj", ""),
        ("mlp.gate_proj", ""),
        ("mlp.up_proj", ""),
        ("mlp.down_proj", ""),
    ]
}

fn lora_linear(
    w: &Tensor,
    layer: usize,
    mod_name: &str,
    prev: &Option<std::collections::HashMap<String, (Tensor, Tensor)>>,
    device: &Device,
) -> Result<LoraLinear> {
    let key = format!("{mod_name}{layer}");
    let p = prev.as_ref().and_then(|m| m.get(&key)).cloned();
    LoraLinear::new(w.clone(), p, device)
}

impl Model {
    pub fn load(
        cfg: Config,
        tensors: &std::collections::HashMap<String, Tensor>,
        prev: &Option<std::collections::HashMap<String, (Tensor, Tensor)>>,
    ) -> Result<Self> {
        let device = Device::Cpu;
        let embed = get_f32(tensors, "model.embed_tokens.weight")?;
        let norm = get_f32(tensors, "model.norm.weight")?;
        let lm_head = match tensors.get("lm_head.weight") {
            Some(t) => t.to_dtype(DType::F32)?,
            None => embed.clone(),
        };
        let mut layers = Vec::with_capacity(cfg.num_hidden_layers);
        for i in 0..cfg.num_hidden_layers {
            let p = format!("model.layers.{i}");
            let input_norm = get_f32(tensors, &format!("{p}.input_layernorm.weight"))?;
            let post_norm = get_f32(tensors, &format!("{p}.post_attention_layernorm.weight"))?;
            let q = lora_linear(
                &get_f32(tensors, &format!("{p}.self_attn.q_proj.weight"))?,
                i,
                "self_attn.q_proj",
                prev,
                &device,
            )?;
            let k = lora_linear(
                &get_f32(tensors, &format!("{p}.self_attn.k_proj.weight"))?,
                i,
                "self_attn.k_proj",
                prev,
                &device,
            )?;
            let v = lora_linear(
                &get_f32(tensors, &format!("{p}.self_attn.v_proj.weight"))?,
                i,
                "self_attn.v_proj",
                prev,
                &device,
            )?;
            let o = lora_linear(
                &get_f32(tensors, &format!("{p}.self_attn.o_proj.weight"))?,
                i,
                "self_attn.o_proj",
                prev,
                &device,
            )?;
            let gate = lora_linear(
                &get_f32(tensors, &format!("{p}.mlp.gate_proj.weight"))?,
                i,
                "mlp.gate_proj",
                prev,
                &device,
            )?;
            let up = lora_linear(
                &get_f32(tensors, &format!("{p}.mlp.up_proj.weight"))?,
                i,
                "mlp.up_proj",
                prev,
                &device,
            )?;
            let down = lora_linear(
                &get_f32(tensors, &format!("{p}.mlp.down_proj.weight"))?,
                i,
                "mlp.down_proj",
                prev,
                &device,
            )?;
            layers.push(Layer {
                input_norm,
                post_norm,
                attn: Attn {
                    q,
                    k,
                    v,
                    o,
                    n_heads: cfg.num_attention_heads,
                    n_kv_heads: cfg.num_key_value_heads,
                    head_dim: cfg.hidden_size / cfg.num_attention_heads,
                },
                mlp: Mlp { gate, up, down },
            });
        }
        Ok(Self {
            cfg,
            device,
            embed,
            layers,
            norm,
            lm_head,
        })
    }

    /// Trainable LoRA variables in a fixed order, with PEFT-compatible names.
    pub fn lora_vars(&self) -> Vec<(String, Var, Var)> {
        let mut out = Vec::new();
        for (i, layer) in self.layers.iter().enumerate() {
            for (mod_name, var_pair) in module_pairs(layer) {
                let base = format!("base_model.model.model.layers.{i}.{mod_name}");
                out.push((
                    format!("{base}.lora_A.weight"),
                    var_pair.0.clone(),
                    var_pair.1.clone(),
                ));
            }
        }
        out
    }

    fn hidden_train(&self, ids: &[u32]) -> Result<Tensor> {
        let seq = ids.len();
        let dev = &self.device;
        let input = Tensor::from_slice(ids, (1, seq), dev)?;
        let emb = self.embed.index_select(&input.flatten_all()?, 0)?.reshape((1, seq, self.cfg.hidden_size))?;
        let mut x = emb;
        // KV cache disabled: apply RoPE and causal attention over the whole
        // sequence, exactly as in training. The cache tables are reused by all
        // layers of this forward pass.
        let mut rope_cache = Cache::new(&self.cfg, &self.device)?;
        for layer in &self.layers {
            let residual = x.clone();
            let h = rms_norm_slow(&x, &layer.input_norm, self.cfg.rms_norm_eps)?;
            let a = layer.attn.forward(&h, 0, 0, &mut rope_cache)?;
            x = (residual + a)?;
            let residual = x.clone();
            let h = rms_norm_slow(&x, &layer.post_norm, self.cfg.rms_norm_eps)?;
            let m = layer.mlp.forward(&h)?;
            x = (residual + m)?;
        }
        rms_norm_slow(&x, &self.norm, self.cfg.rms_norm_eps)
    }

    /// Training loss: mean cross-entropy over positions whose label != -100.
    pub fn loss(&self, ids: &[u32], labels: &[i64]) -> Result<Option<Tensor>> {
        // Causal LM shift: hidden at position i predicts label at position i + 1.
        let selected: Vec<(usize, u32)> = labels
            .iter()
            .enumerate()
            .skip(1)
            .filter(|(_, l)| **l >= 0)
            .map(|(i, l)| (i - 1, *l as u32))
            .collect();
        if selected.is_empty() {
            return Ok(None);
        }
        let hidden = self.hidden_train(ids)?; // [1, seq, hidden]
        let idx: Vec<u32> = selected.iter().map(|(i, _)| *i as u32).collect();
        let idx_t = Tensor::from_slice(&idx, idx.len(), &self.device)?;
        let sel = hidden.index_select(&idx_t, 1)?; // [1, n, hidden]
        let n = sel.dim(1)?;
        let sel = sel.reshape((n, self.cfg.hidden_size))?;
        let logits = sel.matmul(&self.lm_head.t()?)?; // [n, vocab]
        let log_probs = ops::log_softmax(&logits, D::Minus1)?;
        let targets: Vec<u32> = selected.iter().map(|(_, l)| *l).collect();
        let t = Tensor::from_slice(&targets, n, &self.device)?.unsqueeze(1)?;
        let picked = log_probs.gather(&t, 1)?; // [n, 1]
        let loss = (picked.sum_all()? / -(n as f64))?;
        Ok(Some(loss))
    }

    /// One cached eval forward pass; returns logits for the last position.
    pub fn forward_eval_last(&self, ids: &[u32], index_pos: usize, cache: &mut Cache) -> Result<Tensor> {
        let seq = ids.len();
        let input = Tensor::from_slice(ids, (1, seq), &self.device)?;
        let emb = self
            .embed
            .index_select(&input.flatten_all()?, 0)?
            .reshape((1, seq, self.cfg.hidden_size))?;
        let mut x = emb;
        for (bi, layer) in self.layers.iter().enumerate() {
            let residual = x.clone();
            let h = rms_norm_slow(&x, &layer.input_norm, self.cfg.rms_norm_eps)?;
            let a = layer.attn.forward(&h, index_pos, bi, cache)?;
            x = (residual + a)?;
            let residual = x.clone();
            let h = rms_norm_slow(&x, &layer.post_norm, self.cfg.rms_norm_eps)?;
            let m = layer.mlp.forward(&h)?;
            x = (residual + m)?;
        }
        let last = x.narrow(1, seq - 1, 1)?; // [1,1,hidden]
        let h = rms_norm_slow(&last, &self.norm, self.cfg.rms_norm_eps)?;
        let logits = h
            .reshape((1, self.cfg.hidden_size))?
            .matmul(&self.lm_head.t()?)?; // [1, vocab]
        logits.squeeze(0)
    }

    /// Merged tensors for export: base weights with LoRA merged in.
    pub fn merged_tensors(&self, cfg: &HfConfig) -> Result<Vec<(String, (Vec<usize>, Vec<f32>))>> {
        let mut out = Vec::new();
        let mut add = |name: String, t: &Tensor| -> Result<()> {
            let dims = t.dims().to_vec();
            let data = t
                .to_dtype(DType::F32)?
                .flatten_all()?
                .to_vec1::<f32>()?;
            out.push((name, (dims, data)));
            Ok(())
        };
        add("model.embed_tokens.weight".into(), &self.embed)?;
        add("model.norm.weight".into(), &self.norm)?;
        if !cfg.tie_word_embeddings.unwrap_or(false) {
            add("lm_head.weight".into(), &self.lm_head)?;
        }
        for (i, layer) in self.layers.iter().enumerate() {
            let p = format!("model.layers.{i}");
            add(format!("{p}.input_layernorm.weight"), &layer.input_norm)?;
            add(format!("{p}.post_attention_layernorm.weight"), &layer.post_norm)?;
            for (mod_name, w) in [
                ("self_attn.q_proj", &layer.attn.q),
                ("self_attn.k_proj", &layer.attn.k),
                ("self_attn.v_proj", &layer.attn.v),
                ("self_attn.o_proj", &layer.attn.o),
                ("mlp.gate_proj", &layer.mlp.gate),
                ("mlp.up_proj", &layer.mlp.up),
                ("mlp.down_proj", &layer.mlp.down),
            ] {
                add(format!("{p}.{mod_name}.weight"), &merge_lora(w)?)?;
            }
        }
        Ok(out)
    }
}

pub fn merge_lora(l: &LoraLinear) -> Result<Tensor> {
    // base [out, in] + (b [out, r] @ a [r, in]) * scale
    let ba = l.b.as_tensor().matmul(&l.a.as_tensor().contiguous()?)?;
    let ba = ba.affine(l.scale, 0.0)?;
    l.base.add(&ba)
}

fn module_pairs(layer: &Layer) -> Vec<(&'static str, (Var, Var))> {
    vec![
        ("self_attn.q_proj", (layer.attn.q.a.clone(), layer.attn.q.b.clone())),
        ("self_attn.k_proj", (layer.attn.k.a.clone(), layer.attn.k.b.clone())),
        ("self_attn.v_proj", (layer.attn.v.a.clone(), layer.attn.v.b.clone())),
        ("self_attn.o_proj", (layer.attn.o.a.clone(), layer.attn.o.b.clone())),
        ("mlp.gate_proj", (layer.mlp.gate.a.clone(), layer.mlp.gate.b.clone())),
        ("mlp.up_proj", (layer.mlp.up.a.clone(), layer.mlp.up.b.clone())),
        ("mlp.down_proj", (layer.mlp.down.a.clone(), layer.mlp.down.b.clone())),
    ]
}

/// One LoRA module matrix pair for saving (A and B values).
pub fn adapter_tensors(model: &Model) -> Result<Vec<(String, (Vec<usize>, Vec<f32>))>> {
    let mut out = Vec::new();
    for (i, layer) in model.layers.iter().enumerate() {
        for (mod_name, (a, b)) in module_pairs(layer) {
            let base = format!("base_model.model.model.layers.{i}.{mod_name}");
            for (suffix, var) in [(".lora_A.weight", a), (".lora_B.weight", b)] {
                let dims = var.as_tensor().dims().to_vec();
                let data = var
                    .as_tensor()
                    .to_dtype(DType::F32)?
                    .flatten_all()?
                    .to_vec1::<f32>()?;
                out.push((format!("{base}{suffix}"), (dims, data)));
            }
        }
    }
    Ok(out)
}


