use std::fs;
use std::path::Path;

use serde::{Deserialize, Serialize};

pub const DEFAULT_SYSTEM: &str = "You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear. If you are not sure about something, say so.";

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct ChatMessage {
    pub role: String,
    pub content: String,
}

impl ChatMessage {
    pub fn new(role: &str, content: &str) -> Self {
        Self {
            role: role.to_string(),
            content: clean(content),
        }
    }
}

/// One saved conversation listed on the home screen.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ChatSession {
    pub id: String,
    pub title: String,
    pub updated_at: u64,
    pub messages: Vec<ChatMessage>,
}

/// Sampling defaults matching Ilyan's recommended LM Playground settings.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Sampling {
    pub temperature: f32,
    pub top_p: f32,
    pub top_k: usize,
    pub min_p: f32,
    pub repeat_penalty: f32,
    pub repeat_last_n: usize,
    pub seed: i64,
}

impl Default for Sampling {
    fn default() -> Self {
        Self {
            temperature: 0.80,
            top_p: 0.95,
            top_k: 40,
            min_p: 0.05,
            repeat_penalty: 1.0,
            repeat_last_n: 64,
            seed: -1,
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct PersistedState {
    #[serde(default)]
    pub model_path: Option<String>,
    #[serde(default)]
    pub model_name: Option<String>,
    #[serde(default = "default_system")]
    pub system_prompt: String,
    #[serde(default = "default_context")]
    pub context_size: usize,
    #[serde(default = "default_max_tokens")]
    pub max_tokens: usize,
    #[serde(default = "default_voice")]
    pub voice_enabled: bool,
    #[serde(default)]
    pub sampling: Sampling,
    #[serde(default)]
    pub sessions: Vec<ChatSession>,
}

pub fn default_system() -> String {
    DEFAULT_SYSTEM.to_string()
}
fn default_context() -> usize {
    4096
}
fn default_max_tokens() -> usize {
    512
}
fn default_voice() -> bool {
    true
}

impl Default for PersistedState {
    fn default() -> Self {
        Self {
            model_path: None,
            model_name: None,
            system_prompt: default_system(),
            context_size: default_context(),
            max_tokens: default_max_tokens(),
            voice_enabled: default_voice(),
            sampling: Sampling::default(),
            sessions: Vec::new(),
        }
    }
}

impl PersistedState {
    pub fn load(path: &Path) -> Self {
        fs::read_to_string(path)
            .ok()
            .and_then(|s| serde_json::from_str::<PersistedState>(&s).ok())
            .map(|mut st| {
                for session in st.sessions.iter_mut() {
                    for m in session.messages.iter_mut() {
                        m.content = clean(&m.content);
                    }
                }
                st
            })
            .unwrap_or_default()
    }

    pub fn save(&self, path: &Path) {
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        if let Ok(json) = serde_json::to_string(self) {
            let tmp = path.with_extension("json.tmp");
            if fs::write(&tmp, json).is_ok() {
                let _ = fs::rename(&tmp, path);
            }
        }
    }
}

/// Old chats or leaked output can carry ChatML markers; never feed them back.
pub fn clean(text: &str) -> String {
    text.replace("<|im_start|>", "")
        .replace("<|im_end|>", "")
        .replace("<|endoftext|>", "")
        .replace("<|end_of_text|>", "")
}

/// Formats a list of chat messages with SmolLM2's ChatML template.
pub fn chatml(messages: &[ChatMessage], add_generation_prompt: bool) -> String {
    let mut s = String::new();
    for m in messages {
        s.push_str("<|im_start|>");
        s.push_str(&m.role);
        s.push('\n');
        s.push_str(&m.content);
        s.push_str("<|im_end|>\n");
    }
    if add_generation_prompt {
        s.push_str("<|im_start|>assistant\n");
    }
    s
}

pub fn title_for(messages: &[ChatMessage]) -> String {
    let text = messages
        .iter()
        .find(|m| m.role == "user")
        .map(|m| m.content.replace('\n', " ").trim().to_string())
        .unwrap_or_default();
    if text.is_empty() {
        return "New chat".to_string();
    }
    let chars: Vec<char> = text.chars().collect();
    if chars.len() <= 42 {
        text
    } else {
        let mut s: String = chars[..42].iter().collect();
        s = s.trim_end().to_string();
        s.push('…');
        s
    }
}
