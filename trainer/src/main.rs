mod data;
mod model;
mod save;

use std::env;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{anyhow, Context, Result};
use candle_core::{Device, Tensor, D};
use candle_nn::optim::{AdamW, Optimizer, ParamsAdamW};
use candle_core::Var;

use data::{Example, Probe, SYSTEM};
use model::{Cache, Config, HfConfig, Model};

fn env_or(name: &str, default: &str) -> String {
    env::var(name).unwrap_or_else(|_| default.to_string())
}

fn env_usize(name: &str, default: usize) -> usize {
    env::var(name)
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}

fn env_f64(name: &str, default: f64) -> f64 {
    env::var(name)
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}

fn sample_example<'a>(
    rng: &mut rand::rngs::StdRng,
    pools: &'a [(Vec<Example>, f64)],
    default: &'a [Example],
) -> &'a Example {
    use rand::Rng;
    let r: f64 = rng.gen();
    let mut acc = 0.0;
    for (pool, weight) in pools {
        acc += *weight;
        if r < acc {
            let idx = rng.gen_range(0..pool.len());
            return &pool[idx];
        }
    }
    &default[rng.gen_range(0..default.len())]
}

fn generate_greedy(
    model: &Model,
    tok: &tokenizers::Tokenizer,
    prompt_ids: &[u32],
    max_new: usize,
) -> Result<Vec<u32>> {
    let mut cache = Cache::new(&model.cfg, &model.device)?;
    cache.use_kv_cache = true;
    let mut out = Vec::new();
    let mut logits = model.forward_eval_last(prompt_ids, 0, &mut cache)?; // [vocab]
    let mut next = logits.argmax(D::Minus1)?.to_scalar::<u32>()?;
    let mut pos = prompt_ids.len();
    for step in 0..max_new {
        if next == model.cfg.eos_token_id {
            break;
        }
        out.push(next);
        if step + 1 >= max_new {
            break;
        }
        logits = model.forward_eval_last(&[next], pos, &mut cache)?;
        pos += 1;
        next = logits.argmax(D::Minus1)?.to_scalar::<u32>()?;
    }
    let _ = tok;
    Ok(out)
}

fn probe_score(
    model: &Model,
    tok: &tokenizers::Tokenizer,
    probes: &[Probe],
) -> Result<(usize, Vec<String>)> {
    let mut ok = 0usize;
    let mut failed = Vec::new();
    for probe in probes {
        let msgs = vec![
            ("system".to_string(), SYSTEM.to_string()),
            ("user".to_string(), probe.user.clone()),
        ];
        let prompt = data::chatml(&msgs, true);
        let ids = data::encode(tok, &prompt)?;
        let out = generate_greedy(model, tok, &ids, 40)?;
        let ans = tok
            .decode(&out, true)
            .map_err(|e| anyhow!("decode: {e}"))?
            .to_lowercase();
        let hit = probe
            .expect
            .iter()
            .any(|k| ans.contains(&k.to_lowercase()));
        if hit {
            ok += 1;
        } else {
            failed.push(probe.user.clone());
        }
    }
    Ok((ok, failed))
}

fn rss_mb() -> f64 {
    if let Ok(s) = fs::read_to_string("/proc/self/statm") {
        if let Some(pages) = s.split_whitespace().nth(1).and_then(|v| v.parse::<f64>().ok()) {
            return pages * 4096.0 / (1024.0 * 1024.0);
        }
    }
    0.0
}

fn deep_copy(t: &Tensor) -> Result<Tensor> {
    let dims = t.dims().to_vec();
    let data = t.flatten_all()?.to_vec1::<f32>()?;
    Ok(Tensor::from_vec(data, dims, t.device())?)
}

fn main() -> Result<()> {
    let base_dir = PathBuf::from(env_or("BASE_DIR", "/tmp/base"));
    let data_dir = PathBuf::from(env_or("DATA_DIR", "."));
    let prep_dir = PathBuf::from(env_or("PREPARED_DIR", "trainer/prepared"));
    let prev_adapter = env_or("PREV_ADAPTER", "");
    let steps = env_usize("STEPS", 1200);
    let batch = env_usize("BATCH", 4).max(1);
    let l2 = env_f64("L2_ANCHOR", 0.02);
    let lr = env_f64("LR", 4e-4);

    println!(
        "ilyan-trainer (Rust + Candle): steps={steps} batch={batch} l2={l2} lr={lr}"
    );

    // ---------------------------------------------------------------- model
    let cfg_path = base_dir.join("config.json");
    let hf_cfg: HfConfig = serde_json::from_str(
        &fs::read_to_string(&cfg_path).with_context(|| format!("read {}", cfg_path.display()))?,
    )?;
    let cfg = Config::from(&hf_cfg);
    let tensors_path = base_dir.join("model.safetensors");
    let tensors = candle_core::safetensors::load(&tensors_path, &Device::Cpu)
        .with_context(|| format!("load {}", tensors_path.display()))?;
    let prev = model::load_prev_adapter(&prev_adapter, &cfg);
    let model = Model::load(cfg, &tensors, &prev)?;
    drop(tensors);
    let tok = data::load_tokenizer(&base_dir)?;

    // ----------------------------------------------------------------- data
    let mut data_rng = data::seeded_rng(1);
    let replay = data::load_lesson_pool(&data_dir.join("data.jsonl"), &tok, 2, &mut data_rng)?;
    println!("replay lessons: {}", replay.len());
    let kerala = data::load_lesson_pool(&data_dir.join("kerala.jsonl"), &tok, 1, &mut data_rng)?;
    println!("kerala lessons: {}", kerala.len());
    let maths = data::load_lesson_pool(&data_dir.join("math.jsonl"), &tok, 1, &mut data_rng)?;
    println!("math lessons: {}", maths.len());

    let gsm8k = data::load_chat_pool(&prep_dir.join("gsm8k.jsonl"), &tok, true, data::MAX_LEN)?;
    println!("gsm8k lessons: {}", gsm8k.len());
    let mut metamath =
        data::load_chat_pool(&prep_dir.join("metamath.jsonl"), &tok, true, data::MAX_LEN)?;
    metamath.truncate(8000);
    println!("metamathqa lessons: {}", metamath.len());
    let mut chats = data::load_chat_pool(&prep_dir.join("chats.jsonl"), &tok, false, data::MAX_LEN)?;
    chats.truncate(2500);
    println!("replay instruct chats: {}", chats.len());
    let mut new_docs = data::load_text_pool(&prep_dir.join("fineweb.jsonl"), &tok)?;
    new_docs.truncate(6000);
    println!("fineweb-edu documents: {}", new_docs.len());

    let load_web = |name: &str| -> Result<Vec<Example>> {
        data::load_chat_pool(&prep_dir.join(name), &tok, true, data::MAX_LEN_WEB)
    };
    let mut web = load_web("web.jsonl")?;
    let mut web_css = load_web("web_css.jsonl")?;
    let mut web2 = load_web("web2.jsonl")?;
    let mut web3 = load_web("web3.jsonl")?;
    let mut webfix = load_web("webfix.jsonl")?;
    let mut sites = load_web("sites.jsonl")?;
    web.truncate(3000);
    web_css.truncate(1200);
    web2.truncate(2000);
    web3.truncate(600);
    webfix.truncate(200);
    sites.truncate(6000);
    println!(
        "web pools: full={} css={} web2={} web3={} fix={} sites={}",
        web.len(),
        web_css.len(),
        web2.len(),
        web3.len(),
        webfix.len(),
        sites.len()
    );

    let (n_new_docs, n_kerala, n_maths, n_gsm, n_mm) = (
        new_docs.len(),
        kerala.len(),
        maths.len(),
        gsm8k.len(),
        metamath.len(),
    );
    let (n_web, n_css, n_w2, n_w3, n_fix, n_sites) = (
        web.len(),
        web_css.len(),
        web2.len(),
        web3.len(),
        webfix.len(),
        sites.len(),
    );
    let raw_pools: Vec<(Vec<Example>, f64)> = vec![
        (replay, 0.26),
        (chats, 0.11),
        (kerala, 0.14),
        (maths, 0.19),
        (gsm8k, 0.06),
        (metamath, 0.08),
        (new_docs, 0.05),
        (web, 0.04),
        (web_css, 0.02),
        (web2, 0.02),
        (web3, 0.01),
        (webfix, 0.01),
        (sites, 0.01),
    ];
    let mut pools: Vec<(Vec<Example>, f64)> = raw_pools
        .into_iter()
        .filter(|(p, _)| !p.is_empty())
        .collect();
    let total_w: f64 = pools.iter().map(|(_, w)| *w).sum();
    for (_, w) in pools.iter_mut() {
        *w /= total_w;
    }
    println!(
        "mix (size, share): {:?}",
        pools
            .iter()
            .map(|(p, w)| (p.len(), (w * 100.0).round() / 100.0))
            .collect::<Vec<_>>()
    );
    let default_pool = pools[0].0.clone();

    // ---------------------------------------------------------------- probes
    let probes = data::load_probes(&data_dir.join("probe.jsonl"))?;
    let t0 = Instant::now();
    let (before_ok, _) = probe_score(&model, &tok, &probes)?;
    let before_n = probes.len();
    println!(
        "probe score before: {}/{} ({:.1}s)",
        before_ok,
        before_n,
        t0.elapsed().as_secs_f64()
    );

    // -------------------------------------------------------------- training
    let lora = model.lora_vars();
    let mut vars: Vec<Var> = Vec::with_capacity(lora.len() * 2);
    let mut var_names: Vec<String> = Vec::with_capacity(lora.len() * 2);
    for (name, a, b) in &lora {
        let pa_name = name.replace(".lora_A.weight", ".lora_B.weight");
        vars.push(a.clone());
        var_names.push(name.clone());
        vars.push(b.clone());
        var_names.push(pa_name);
    }
    let anchors: Vec<Tensor> = vars.iter().map(|v| deep_copy(v.as_tensor())).collect::<Result<_>>()?;
    let mut opt = AdamW::new(
        vars.iter().cloned().collect(),
        ParamsAdamW {
            lr,
            beta1: 0.9,
            beta2: 0.999,
            eps: 1e-8,
            weight_decay: 0.01,
        },
    )?;

    let mut rng = data::seeded_rng(1);
    let mut last_loss = 0.0f64;
    let mut last_reg = 0.0f64;
    let train_start = Instant::now();
    for step in 1..=steps {
        let mut acc: Vec<Option<Tensor>> = vec![None; vars.len()];
        let mut loss_total = 0.0f64;
        for _ in 0..batch {
            let ex = sample_example(&mut rng, &pools, &default_pool);
            let Some((loss_val, grads)) = model.loss_checkpointed(&ex.ids, &ex.labels)? else {
                continue;
            };
            loss_total += loss_val;
            for (i, g) in grads.into_iter().enumerate() {
                if let Some(g) = g {
                    let g = (g / batch as f64)?.detach();
                    acc[i] = Some(match acc[i].take() {
                        Some(a) => (&a + &g)?.detach(),
                        None => g,
                    });
                }
            }
        }

        // L2-SP: stay near the weights this run started from.
        let mut reg = 0.0f64;
        for (i, v) in vars.iter().enumerate() {
            let p = v.as_tensor();
            let diff = (p - &anchors[i])?;
            let mse = diff.sqr()?.mean_all()?;
            reg += mse.to_scalar::<f32>()? as f64;
            let numel = p.elem_count() as f64;
            let g_l2 = diff.affine(2.0 * l2 / numel, 0.0)?;
            acc[i] = Some(match acc[i].take() {
                Some(a) => (&a + &g_l2)?,
                None => g_l2,
            });
        }

        let mut gs = candle_core::backprop::GradStore::default();
        for (i, v) in vars.iter().enumerate() {
            if let Some(g) = acc[i].take() {
                gs.insert(v.as_tensor(), g);
            }
        }
        opt.step(&gs)?;
        last_loss = loss_total / batch as f64;
        last_reg = reg;
        if step % 25 == 0 || step == 1 {
            println!(
                "step {step}/{steps} loss {:.3} l2 {:.5} rss {:.0}MB elapsed {:.0}s",
                last_loss,
                last_reg,
                rss_mb(),
                train_start.elapsed().as_secs_f64()
            );
            let _ = std::io::stdout().flush();
        }
    }
    println!("training done in {:.0}s", train_start.elapsed().as_secs_f64());

    // ---------------------------------------------------------- probe again
    let t1 = Instant::now();
    let (after_ok, after_failed) = probe_score(&model, &tok, &probes)?;
    let after_n = probes.len();
    println!(
        "probe score after: {}/{after_n} ({:.1}s)",
        after_ok,
        t1.elapsed().as_secs_f64()
    );

    // ------------------------------------------------------------- report
    let mix_repr: Vec<(usize, f64)> = pools
        .iter()
        .map(|(p, w)| (p.len(), (w * 100.0).round() / 100.0))
        .collect();
    let report = format!(
        "# Ilyan continual-learning report (Rust trainer)\n\n\
- FineWeb-Edu documents: **{n_new_docs}**\n\
- Kerala lessons: **{n_kerala}**\n\
- Math lessons: **{n_maths}**\n\
- GSM8K lessons: **{n_gsm}**\n\
- MetaMathQA lessons: **{n_mm}**\n\
- Vulcan full pages: **{n_web}**\n\
- Vulcan CSS snippets: **{n_css}**\n\
- Real web pages (sections + CSS): **{n_w2}**\n\
- Section specs: **{n_w3}**\n\
- Loop-fix examples: **{n_fix}**\n\
- 1000s-websites examples: **{n_sites}**\n\
- Batch mix (size, share): **{mix_repr:?}**\n\
- Training steps: **{steps}**\n\
- Probe score before: **{before_ok}/{before_n}**\n\
- Probe score after: **{after_ok}/{after_n}**\n\
- Failed probes after: **{}**\n\n\
Probes are held out and never trained on. A lower score after training means forgetting happened; the workflow prints a warning in that case.\n",
        if after_failed.is_empty() {
            "none".to_string()
        } else {
            after_failed.join(", ")
        }
    );
    fs::write("probe_report.md", &report)?;
    if let Ok(path) = env::var("GITHUB_STEP_SUMMARY") {
        let _ = fs::OpenOptions::new().append(true).create(true).open(path).and_then(|mut f| f.write_all(report.as_bytes()));
    }
    let tolerance = (before_n / 20).max(1);
    let ok = after_ok + tolerance >= before_ok;
    fs::write("probe_ok.txt", if ok { "1" } else { "0" })?;
    if !ok {
        println!("WARNING: forgetting detected ({before_ok} -> {after_ok})");
    }

    // ---------------------------------------------------- save adapter + merged
    let adapter_dir = Path::new("adapter");
    let adapter = model::adapter_tensors(&model)?;
    save::save_safetensors(&adapter_dir.join("adapter_model.safetensors"), &adapter)?;
    save::write_adapter_config(adapter_dir)?;
    println!("saved adapter");

    let merged_dir = Path::new("merged");
    let merged = model.merged_tensors(&hf_cfg)?;
    save::save_safetensors(&merged_dir.join("model.safetensors"), &merged)?;
    save::copy_metadata(&base_dir, merged_dir)?;
    println!("saved merged model");

    let _ = var_names;
    let _ = lora;
    Ok(())
}
