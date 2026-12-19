use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::Path;

use anyhow::{anyhow, Result};

pub type NamedTensor = (String, (Vec<usize>, Vec<f32>));

/// Minimal safetensors writer (F32 only).
pub fn save_safetensors(path: &Path, tensors: &[NamedTensor]) -> Result<()> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let mut header = String::from("{");
    let mut offset = 0usize;
    for (i, (name, (shape, data))) in tensors.iter().enumerate() {
        let end = offset + data.len() * 4;
        let shape_s: Vec<String> = shape.iter().map(|d| d.to_string()).collect();
        let entry = format!(
            "\"{}\":{{\"dtype\":\"F32\",\"shape\":[{}],\"data_offsets\":[{},{}]}}",
            name,
            shape_s.join(","),
            offset,
            end
        );
        if i > 0 {
            header.push(',');
        }
        header.push_str(&entry);
        offset = end;
    }
    header.push('}');
    let header_bytes = header.as_bytes();
    let mut f = BufWriter::new(File::create(path)?);
    f.write_all(&(header_bytes.len() as u64).to_le_bytes())?;
    f.write_all(header_bytes)?;
    for (_, (_, data)) in tensors {
        let mut buf = Vec::with_capacity(data.len() * 4);
        for v in data {
            buf.extend_from_slice(&v.to_le_bytes());
        }
        f.write_all(&buf)?;
    }
    f.flush()?;
    println!(
        "wrote {} ({:.1} MB)",
        path.display(),
        (8 + header_bytes.len() + offset) as f64 / 1e6
    );
    Ok(())
}

pub fn write_adapter_config(dir: &Path) -> Result<()> {
    fs::create_dir_all(dir)?;
    let cfg = serde_json::json!({
        "peft_type": "LORA",
        "task_type": "CAUSAL_LM",
        "r": crate::model::LORA_R,
        "lora_alpha": crate::model::LORA_ALPHA,
        "lora_dropout": 0.0,
        "bias": "none",
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        "base_model_name_or_path": "HuggingFaceTB/SmolLM2-360M-Instruct",
        "trainer": "ilyan-trainer (Rust + Candle)"
    });
    fs::write(
        dir.join("adapter_config.json"),
        serde_json::to_string_pretty(&cfg)?,
    )?;
    Ok(())
}

/// Copy every top-level .json metadata file (config, tokenizer, ...) into the merged dir.
pub fn copy_metadata(base_dir: &Path, merged_dir: &Path) -> Result<()> {
    fs::create_dir_all(merged_dir)?;
    let entries = fs::read_dir(base_dir).map_err(|e| anyhow!("read {}: {e}", base_dir.display()))?;
    for entry in entries {
        let entry = entry?;
        let path = entry.path();
        if path.extension().and_then(|e| e.to_str()) == Some("json") {
            let name = path.file_name().ok_or_else(|| anyhow!("bad file name"))?;
            fs::copy(&path, merged_dir.join(name))?;
        }
    }
    Ok(())
}
