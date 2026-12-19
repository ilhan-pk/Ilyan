use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::Path;

use anyhow::{anyhow, Result};
use rand::seq::SliceRandom;
use rand::{Rng, SeedableRng};
use rand::rngs::StdRng;
use serde_json::Value;
use tokenizers::Tokenizer;

pub const SYSTEM: &str = "You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear. If you are not sure about something, say so.";
pub const MAX_LEN: usize = 512;
pub const MAX_LEN_WEB: usize = 768;

#[derive(Clone, Debug)]
pub struct Example {
    pub ids: Vec<u32>,
    pub labels: Vec<i64>,
}

#[derive(Clone, Debug)]
pub struct Probe {
    pub user: String,
    pub expect: Vec<String>,
}

pub type Msg = (String, String); // (role, content)

pub fn load_tokenizer(dir: &Path) -> Result<Tokenizer> {
    let p = dir.join("tokenizer.json");
    Tokenizer::from_file(&p).map_err(|e| anyhow!("tokenizer.json: {e}"))
}

pub fn encode(tok: &Tokenizer, text: &str) -> Result<Vec<u32>> {
    let enc = tok
        .encode(text, false)
        .map_err(|e| anyhow!("tokenize: {e}"))?;
    Ok(enc.get_ids().to_vec())
}

pub fn chatml(msgs: &[Msg], add_generation_prompt: bool) -> String {
    let mut s = String::new();
    for (role, content) in msgs {
        s.push_str("<|im_start|>");
        s.push_str(role);
        s.push('\n');
        s.push_str(content);
        s.push_str("<|im_end|>\n");
    }
    if add_generation_prompt {
        s.push_str("<|im_start|>assistant\n");
    }
    s
}

pub fn encode_turns(
    tok: &Tokenizer,
    turns: &[Msg],
    strict: bool,
    max_len: usize,
) -> Result<Option<Example>> {
    let mut msgs: Vec<Msg> = Vec::with_capacity(turns.len() + 1);
    msgs.push(("system".to_string(), SYSTEM.to_string()));
    msgs.extend_from_slice(turns);

    let mut result: Option<Example> = None;
    for i in 0..msgs.len() {
        if msgs[i].0 != "assistant" {
            continue;
        }
        let prompt = chatml(&msgs[..i], true);
        let full = chatml(&msgs[..=i], false);
        let p_ids = encode(tok, &prompt)?;
        let f_ids = encode(tok, &full)?;
        let n = p_ids.len().min(f_ids.len());
        let mut ids = f_ids;
        if strict && ids.len() > max_len {
            return Ok(None);
        }
        ids.truncate(max_len);
        let mut labels: Vec<i64> = vec![-100; n];
        labels.extend(ids[n.min(ids.len())..].iter().map(|x| *x as i64));
        labels.resize(ids.len(), -100);
        result = Some(Example { ids, labels });
    }
    Ok(result)
}

pub fn encode_text(tok: &Tokenizer, text: &str) -> Result<Option<Example>> {
    let mut ids = encode(tok, text)?;
    ids.truncate(MAX_LEN);
    if ids.is_empty() {
        return Ok(None);
    }
    let labels = ids.iter().map(|x| *x as i64).collect();
    Ok(Some(Example { ids, labels }))
}

fn read_rows(path: &Path) -> Result<Vec<Value>> {
    if !path.exists() {
        return Ok(Vec::new());
    }
    let f = File::open(path)?;
    let reader = BufReader::new(f);
    let mut rows = Vec::new();
    for line in reader.lines() {
        let line = line?;
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        if let Ok(v) = serde_json::from_str::<Value>(line) {
            rows.push(v);
        }
    }
    Ok(rows)
}

fn messages_from_row(row: &Value) -> Option<Vec<Msg>> {
    let arr = row.get("messages")?.as_array()?;
    let mut msgs = Vec::new();
    for m in arr {
        let role = m.get("role")?.as_str()?.to_string();
        let content = m.get("content")?.as_str()?.to_string();
        msgs.push((role, content));
    }
    if msgs.len() >= 2 {
        Some(msgs)
    } else {
        None
    }
}

fn typo(text: &str, rng: &mut StdRng) -> String {
    if text.contains('\n') || text.chars().count() > 200 {
        return text.to_string();
    }
    let mut chars: Vec<char> = text.chars().collect();
    let idx: Vec<usize> = chars
        .iter()
        .enumerate()
        .filter(|(_, c)| c.is_alphabetic())
        .map(|(i, _)| i)
        .collect();
    if idx.len() < 4 {
        return text.to_string();
    }
    let n_ops = [1usize, 1, 2][rng.gen_range(0..3)];
    for _ in 0..n_ops {
        let i = idx[rng.gen_range(1..idx.len() - 1)];
        let op = rng.gen_range(0..4);
        match op {
            0 => {
                if i + 1 < chars.len() {
                    chars.swap(i, i + 1);
                }
            }
            1 => chars[i] = '\0',
            2 => {
                let c = chars[i];
                chars[i] = c;
                chars.insert(i, c);
            }
            _ => chars[i] = (b'a' + rng.gen_range(0..26u8)) as char,
        }
    }
    chars.into_iter().filter(|c| *c != '\0').collect()
}

/// Ilyan's own lessons: base + typo-augmented copies (data.jsonl, kerala.jsonl, math.jsonl).
pub fn load_lesson_pool(
    path: &Path,
    tok: &Tokenizer,
    typo_copies: usize,
    rng: &mut StdRng,
) -> Result<Vec<Example>> {
    let rows = read_rows(path)?;
    let mut pool = Vec::new();
    for row in rows {
        let user = row.get("user").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
        let answer = row
            .get("assistant")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .trim()
            .to_string();
        if user.is_empty() || answer.is_empty() {
            continue;
        }
        let base = vec![
            ("user".to_string(), user.clone()),
            ("assistant".to_string(), answer.clone()),
        ];
        if let Some(ex) = encode_turns(tok, &base, false, MAX_LEN)? {
            pool.push(ex);
        }
        let chars = user.chars().count();
        if (8..=200).contains(&chars) && !user.contains('\n') {
            for _ in 0..typo_copies {
                let t = typo(&user, rng);
                let turns = vec![
                    ("user".to_string(), t),
                    ("assistant".to_string(), answer.clone()),
                ];
                if let Some(ex) = encode_turns(tok, &turns, false, MAX_LEN)? {
                    pool.push(ex);
                }
            }
        }
    }
    Ok(pool)
}

pub fn load_chat_pool(
    path: &Path,
    tok: &Tokenizer,
    strict: bool,
    max_len: usize,
) -> Result<Vec<Example>> {
    let rows = read_rows(path)?;
    let mut pool = Vec::new();
    for row in rows {
        let Some(msgs) = messages_from_row(&row) else {
            continue;
        };
        if let Some(ex) = encode_turns(tok, &msgs, strict, max_len)? {
            if ex.labels.iter().any(|l| *l >= 0) {
                pool.push(ex);
            }
        }
    }
    Ok(pool)
}

pub fn load_text_pool(path: &Path, tok: &Tokenizer) -> Result<Vec<Example>> {
    let rows = read_rows(path)?;
    let mut pool = Vec::new();
    for row in rows {
        let Some(text) = row.get("text").and_then(|v| v.as_str()) else {
            continue;
        };
        if let Some(ex) = encode_text(tok, text.trim())? {
            if ex.ids.len() >= 64 {
                pool.push(ex);
            }
        }
    }
    Ok(pool)
}

pub fn load_probes(path: &Path) -> Result<Vec<Probe>> {
    let rows = read_rows(path)?;
    let mut out = Vec::new();
    for row in rows {
        let user = row.get("user").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let expect: Vec<String> = row
            .get("expect")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect())
            .unwrap_or_default();
        if !user.is_empty() {
            out.push(Probe { user, expect });
        }
    }
    Ok(out)
}

pub fn shuffle_seeded<T>(v: &mut [T], rng: &mut StdRng) {
    v.shuffle(rng);
}

pub fn seeded_rng(seed: u64) -> StdRng {
    StdRng::seed_from_u64(seed)
}
