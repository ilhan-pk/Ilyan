use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use eframe::egui::{
    self, Align, Align2, Color32, CursorIcon, FontId, Frame, Layout, Margin, Pos2,
    Rect, RichText, ScrollArea, Sense, Stroke, StrokeKind, Ui, Vec2, pos2, vec2,
};

use crate::bridge::BridgeClient;
use crate::engine::{EngineClient, EngineEvent, spawn_engine};
use crate::store::{
    ChatMessage, ChatSession, PersistedState, chatml, clean, title_for,
};
use crate::tools;

const BLACK: Color32 = Color32::from_rgb(0, 0, 0);
const NEAR: Color32 = Color32::from_rgb(11, 11, 12);
const PANEL: Color32 = Color32::from_rgb(22, 22, 23);
const LINE: Color32 = Color32::from_rgb(38, 38, 40);
const WHITE: Color32 = Color32::WHITE;
const SOFT: Color32 = Color32::from_rgb(204, 204, 204);
const MUTE: Color32 = Color32::from_rgb(142, 142, 147);
const FAINT: Color32 = Color32::from_rgb(90, 90, 94);
const ERROR: Color32 = Color32::from_rgb(255, 107, 107);

static ID_COUNTER: AtomicU64 = AtomicU64::new(1);

fn now_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

fn new_id() -> String {
    let n = ID_COUNTER.fetch_add(1, Ordering::Relaxed);
    format!("{:x}-{:x}-{:x}", now_ms(), std::process::id(), n)
}

fn rel_time(updated_ms: u64) -> String {
    let now = now_ms();
    if updated_ms == 0 || updated_ms > now {
        return "just now".to_string();
    }
    let s = (now - updated_ms) / 1000;
    if s < 60 {
        "just now".to_string()
    } else if s < 3600 {
        format!("{}m ago", s / 60)
    } else if s < 86400 {
        format!("{}h ago", s / 3600)
    } else {
        format!("{}d ago", s / 86400)
    }
}

#[derive(Clone, Copy, PartialEq)]
enum Screen {
    Home,
    Chat,
}

pub struct IlyanApp {
    bridge: Option<BridgeClient>,
    state_file: PathBuf,
    state: PersistedState,
    state_dirty: bool,
    last_save: Instant,

    screen: Screen,
    show_settings: bool,
    input: String,
    active_id: String,
    messages: Vec<ChatMessage>,
    error: Option<String>,
    voice_error: Option<String>,

    // model loading
    engine: EngineClient,
    model_loaded: bool,
    loading: bool,
    loading_text: String,
    pending_model_name: String,
    picker_was_busy: bool,

    // generation
    generating: bool,
    active_gen: u64,
    gen_counter: u64,
    gen_answer_index: usize,
    gen_started: Instant,
    gen_tokens: usize,
    tokens_per_second: f64,

    // voice
    listening: bool,
    partial: String,
    level: f32,
    speaking: bool,
    pending_voice_start: bool,
    permission_wait_started: Option<Instant>,
    spoken_index: Option<usize>,
    spoken_up_to: usize,
}

impl IlyanApp {
    pub fn new(bridge: Option<BridgeClient>, state_dir: PathBuf) -> Self {
        let _ = std::fs::create_dir_all(&state_dir);
        let state_file = state_dir.join("assistant_state.json");
        let mut state = PersistedState::load(&state_file);
        state.sessions.sort_by(|a, b| b.updated_at.cmp(&a.updated_at));
        let engine = spawn_engine();
        let mut app = Self {
            bridge,
            state_file,
            state,
            state_dirty: false,
            last_save: Instant::now(),
            screen: Screen::Home,
            show_settings: false,
            input: String::new(),
            active_id: new_id(),
            messages: Vec::new(),
            error: None,
            voice_error: None,
            engine,
            model_loaded: false,
            loading: false,
            loading_text: String::new(),
            pending_model_name: String::new(),
            picker_was_busy: false,
            generating: false,
            active_gen: 0,
            gen_counter: 0,
            gen_answer_index: 0,
            gen_started: Instant::now(),
            gen_tokens: 0,
            tokens_per_second: 0.0,
            listening: false,
            partial: String::new(),
            level: 0.0,
            speaking: false,
            pending_voice_start: false,
            permission_wait_started: None,
            spoken_index: None,
            spoken_up_to: 0,
        };
        // Auto-load the previously chosen model.
        if let Some(path) = app.state.model_path.clone() {
            if std::path::Path::new(&path).exists() {
                let name = app
                    .state
                    .model_name
                    .clone()
                    .unwrap_or_else(|| file_name(&path));
                app.begin_load_model(path, name);
            }
        }
        app
    }

    pub fn configure(&mut self, ctx: &egui::Context) {
        ctx.set_theme(egui::Theme::Dark);
        let mut style = (*ctx.style_of(egui::Theme::Dark)).clone();
        let mut visuals = egui::Visuals::dark();
        visuals.panel_fill = BLACK;
        visuals.window_fill = BLACK;
        visuals.extreme_bg_color = PANEL;
        visuals.faint_bg_color = NEAR;
        visuals.override_text_color = Some(WHITE);
        visuals.window_stroke = Stroke::new(1.0, LINE);
        visuals.widgets.noninteractive.bg_fill = PANEL;
        visuals.widgets.noninteractive.bg_stroke = Stroke::new(1.0, LINE);
        visuals.widgets.noninteractive.fg_stroke = Stroke::new(1.0, WHITE);
        visuals.widgets.inactive.bg_fill = LINE;
        visuals.widgets.inactive.weak_bg_fill = PANEL;
        visuals.widgets.inactive.bg_stroke = Stroke::new(1.0, LINE);
        visuals.widgets.inactive.fg_stroke = Stroke::new(1.0, WHITE);
        visuals.widgets.hovered.bg_fill = Color32::from_rgb(48, 48, 52);
        visuals.widgets.hovered.weak_bg_fill = Color32::from_rgb(32, 32, 34);
        visuals.widgets.hovered.bg_stroke = Stroke::new(1.0, MUTE);
        visuals.widgets.hovered.fg_stroke = Stroke::new(1.0, WHITE);
        visuals.widgets.active.bg_fill = WHITE;
        visuals.widgets.active.weak_bg_fill = WHITE;
        visuals.widgets.active.bg_stroke = Stroke::new(1.0, WHITE);
        visuals.widgets.active.fg_stroke = Stroke::new(1.0, BLACK);
        visuals.selection.bg_fill = Color32::from_rgb(80, 80, 86);
        visuals.selection.stroke = Stroke::new(1.0, WHITE);
        visuals.text_cursor.stroke = Stroke::new(2.0, WHITE);
        style.visuals = visuals;
        style.spacing.item_spacing = vec2(8.0, 6.0);
        style.spacing.button_padding = vec2(12.0, 8.0);
        style.spacing.slider_width = 200.0;
        ctx.set_style_of(egui::Theme::Dark, style);
    }

    fn save_state(&mut self) {
        self.state.save(&self.state_file);
        self.state_dirty = false;
        self.last_save = Instant::now();
    }

    fn ready(&self) -> bool {
        self.model_loaded && !self.loading && !self.picker_was_busy
    }

    fn persist_active(&mut self) {
        let snapshot: Vec<ChatMessage> = self
            .messages
            .iter()
            .filter(|m| !(m.role == "assistant" && m.content.trim().is_empty()))
            .cloned()
            .collect();
        if snapshot.is_empty() {
            self.state.sessions.retain(|s| s.id != self.active_id);
        } else {
            let title = title_for(&snapshot);
            let updated = now_ms();
            if let Some(s) = self.state.sessions.iter_mut().find(|s| s.id == self.active_id) {
                s.title = title;
                s.updated_at = updated;
                s.messages = snapshot;
            } else {
                self.state.sessions.push(ChatSession {
                    id: self.active_id.clone(),
                    title,
                    updated_at: updated,
                    messages: snapshot,
                });
            }
            self.state.sessions.sort_by(|a, b| b.updated_at.cmp(&a.updated_at));
        }
        self.state_dirty = true;
        self.save_state();
    }

    // ------------------------------------------------------------ model load

    fn open_picker(&mut self) {
        if let Some(b) = &self.bridge {
            if self.picker_was_busy {
                return;
            }
            self.picker_was_busy = true;
            self.error = None;
            b.pick_model();
        } else {
            self.error = Some("Model upload is only available on the phone app.".to_string());
        }
    }

    fn begin_load_model(&mut self, path: String, name: String) {
        if self.generating {
            self.stop_generation();
        }
        self.loading = true;
        self.loading_text = format!("Loading {name}…");
        self.model_loaded = false;
        self.error = None;
        self.pending_model_name = name.clone();
        self.state.model_path = Some(path.clone());
        self.state.model_name = Some(name);
        self.state_dirty = true;
        self.engine.load(&path, self.state.context_size);
    }

    fn reload_model(&mut self) {
        if let Some(path) = self.state.model_path.clone() {
            if std::path::Path::new(&path).exists() {
                if self.generating {
                    self.stop_generation();
                }
                let name = self
                    .state
                    .model_name
                    .clone()
                    .unwrap_or_else(|| file_name(&path));
                self.loading = true;
                self.loading_text = format!("Reloading {name}…");
                self.model_loaded = false;
                self.engine.load(&path, self.state.context_size);
            }
        }
    }

    // ------------------------------------------------------------- generation

    fn send_text(&mut self, text: String) {
        let prompt = text.trim().to_string();
        if prompt.is_empty() {
            return;
        }
        if !self.ready() {
            if self.loading {
                self.error = Some("The model is still loading. Please wait.".to_string());
            } else {
                self.error = Some("Upload a model to start.".to_string());
            }
            return;
        }
        if self.generating {
            self.stop_generation();
        }
        let cleaned = clean(&prompt);
        self.messages.push(ChatMessage::new("user", &cleaned));
        // Built-in tools answer exact maths instantly.
        if let Some(ans) = tools::answer(&cleaned) {
            self.messages.push(ChatMessage::new("assistant", &ans));
            self.persist_active();
            return;
        }
        self.persist_active();
        self.start_generation();
    }

    fn start_generation(&mut self) {
        if !self.ready() {
            return;
        }
        let history: Vec<ChatMessage> = self
            .messages
            .iter()
            .filter(|m| !(m.role == "assistant" && m.content.trim().is_empty()))
            .map(|m| ChatMessage::new(&m.role, &m.content))
            .collect();
        if history.last().map(|m| m.role.as_str()) != Some("user") {
            return;
        }
        let system = format!(
            "{}\n\n{}",
            self.state.system_prompt.trim(),
            tools::tool_prompt()
        );
        let mut with_system = Vec::with_capacity(history.len() + 1);
        with_system.push(ChatMessage::new("system", &system));
        with_system.extend(history);
        let formatted = chatml(&with_system, true);

        self.messages.push(ChatMessage::new("assistant", ""));
        let answer_index = self.messages.len() - 1;
        self.gen_counter = self.gen_counter.wrapping_add(1).max(1);
        let id = self.gen_counter;
        self.active_gen = id;
        self.gen_answer_index = answer_index;
        self.gen_started = Instant::now();
        self.gen_tokens = 0;
        self.generating = true;
        self.error = None;
        self.engine.generate(
            id,
            formatted,
            self.state.max_tokens,
            self.state.sampling.clone(),
        );
    }

    fn stop_generation(&mut self) {
        if !self.generating {
            return;
        }
        self.active_gen = 0;
        self.engine.stop();
        self.generating = false;
        if let Some(last) = self.messages.last() {
            if last.role == "assistant" && last.content.trim().is_empty() {
                self.messages.pop();
            }
        }
        self.persist_active();
    }

    fn regenerate(&mut self) {
        if self.generating || !self.ready() {
            return;
        }
        while self
            .messages
            .last()
            .map(|m| m.role == "assistant")
            .unwrap_or(false)
        {
            self.messages.pop();
        }
        if self
            .messages
            .last()
            .map(|m| m.role == "user")
            .unwrap_or(false)
        {
            self.persist_active();
            self.start_generation();
        }
    }

    // --------------------------------------------------------------- sessions

    fn new_chat(&mut self) {
        if self.generating {
            self.stop_generation();
        }
        self.persist_active();
        self.messages.clear();
        self.active_id = new_id();
        self.tokens_per_second = 0.0;
        self.spoken_index = None;
        self.spoken_up_to = 0;
        self.stop_speaking();
        self.stop_voice();
    }

    fn open_session(&mut self, id: String) {
        if self.generating {
            self.stop_generation();
        }
        self.persist_active();
        if let Some(session) = self.state.sessions.iter().find(|s| s.id == id) {
            self.active_id = session.id.clone();
            self.messages = session.messages.clone();
            for m in self.messages.iter_mut() {
                m.content = clean(&m.content);
            }
            self.tokens_per_second = 0.0;
            self.spoken_index = None;
            self.spoken_up_to = 0;
            self.stop_speaking();
            self.stop_voice();
            self.screen = Screen::Chat;
        }
    }

    fn delete_session(&mut self, id: String) {
        if id == self.active_id {
            self.active_gen = 0;
            self.engine.stop();
            self.generating = false;
            self.messages.clear();
            self.active_id = new_id();
            self.tokens_per_second = 0.0;
            self.spoken_index = None;
            self.spoken_up_to = 0;
            self.stop_speaking();
        }
        self.state.sessions.retain(|s| s.id != id);
        self.state_dirty = true;
        self.save_state();
    }

    fn on_skill(&mut self, prompt: String) {
        if self.generating {
            self.stop_generation();
        }
        self.persist_active();
        self.messages.clear();
        self.active_id = new_id();
        self.spoken_index = None;
        self.spoken_up_to = 0;
        self.screen = Screen::Chat;
        self.stop_voice();
        if self.ready() {
            self.send_text(prompt.clone());
        } else {
            self.input = prompt;
        }
    }

    // ------------------------------------------------------------------ voice

    fn start_voice(&mut self) {
        if self.bridge.is_none() {
            return;
        }
        self.stop_speaking();
        self.voice_error = None;
        let has_mic = self
            .bridge
            .as_ref()
            .map(|b| b.has_mic_permission())
            .unwrap_or(false);
        if has_mic {
            self.partial.clear();
            self.listening = true;
            self.pending_voice_start = false;
            self.permission_wait_started = None;
            if let Some(b) = &self.bridge {
                b.start_listening();
            }
        } else {
            self.pending_voice_start = true;
            self.permission_wait_started = Some(Instant::now());
            if let Some(b) = &self.bridge {
                b.request_mic_permission();
            }
        }
    }

    fn stop_voice(&mut self) {
        if let Some(b) = &self.bridge {
            b.stop_listening();
        }
        self.listening = false;
        self.partial.clear();
        self.level = 0.0;
        self.pending_voice_start = false;
        self.permission_wait_started = None;
    }

    fn stop_speaking(&mut self) {
        if let Some(b) = &self.bridge {
            b.stop_speaking();
        }
        self.speaking = false;
        if let Some(last) = self.messages.last() {
            self.spoken_up_to = last.content.len();
        }
    }

    // ------------------------------------------------------------------ polls

    fn poll(&mut self) {
        self.poll_engine();
        self.poll_bridge();
        self.tts_step();
    }

    fn poll_engine(&mut self) {
        let events: Vec<EngineEvent> = self.engine.evt_rx.try_iter().collect();
        for ev in events {
            match ev {
                EngineEvent::Loaded { ok, error, path } => {
                    self.loading = false;
                    self.loading_text.clear();
                    if ok {
                        self.model_loaded = true;
                        self.error = None;
                        if self.state.model_path.is_none() && !path.is_empty() {
                            self.state.model_path = Some(path);
                            if self.state.model_name.is_none() {
                                self.state.model_name =
                                    Some(self.pending_model_name.clone());
                            }
                        }
                        self.state_dirty = true;
                        self.save_state();
                    } else {
                        self.model_loaded = false;
                        self.error = Some(error.unwrap_or_else(|| "Model failed to load".into()));
                    }
                }
                EngineEvent::Token { id, text } => {
                    if !self.generating || id != self.active_gen {
                        continue;
                    }
                    if self.gen_answer_index < self.messages.len() {
                        self.messages[self.gen_answer_index].content.push_str(&text);
                        self.gen_tokens += 1;
                    }
                }
                EngineEvent::Done {
                    id,
                    tokens,
                    seconds,
                } => {
                    if !self.generating || id != self.active_gen {
                        continue;
                    }
                    self.generating = false;
                    self.active_gen = 0;
                    self.tokens_per_second = if seconds > 0.0 {
                        tokens as f64 / seconds
                    } else {
                        0.0
                    };
                    if let Some(m) = self.messages.get_mut(self.gen_answer_index) {
                        if m.content.is_empty() {
                            m.content = "(the model returned an empty reply)".to_string();
                        }
                    }
                    self.persist_active();
                }
                EngineEvent::Error { id, message } => {
                    if !self.generating || id != self.active_gen {
                        continue;
                    }
                    self.generating = false;
                    self.active_gen = 0;
                    self.error = Some(message);
                    if let Some(m) = self.messages.get(self.gen_answer_index) {
                        if m.content.is_empty() {
                            self.messages.remove(self.gen_answer_index);
                        }
                    }
                    self.persist_active();
                }
            }
        }
    }

    fn poll_bridge(&mut self) {
        let Some(b) = &self.bridge else { return };
        let listening = b.is_listening();
        let level = b.level();
        let partial = b.partial();
        let speaking = b.is_speaking();
        let speech_result = b.take_speech_result();
        let speech_error = b.take_speech_error();
        let picked_path = b.take_picked_path();
        let picked_name = b.picked_name();
        let picked_error = b.take_picked_error();
        let picker_busy = b.picker_busy();
        let has_mic = b.has_mic_permission();

        self.listening = listening;
        self.level = level;
        if !partial.is_empty() {
            self.partial = partial;
        }
        self.speaking = speaking;

        if self.pending_voice_start {
            if has_mic {
                self.pending_voice_start = false;
                self.permission_wait_started = None;
                self.voice_error = None;
                self.partial.clear();
                self.listening = true;
                b.start_listening();
            } else if let Some(t) = self.permission_wait_started {
                if t.elapsed() > Duration::from_secs(4) {
                    // Keep waiting silently if the dialog is still up; clear flag so the
                    // next tap re-requests cleanly.
                    self.pending_voice_start = false;
                    self.permission_wait_started = None;
                    self.voice_error =
                        Some("Microphone permission is needed for voice.".to_string());
                }
            }
        }

        if !speech_result.is_empty() {
            self.listening = false;
            self.partial.clear();
            self.level = 0.0;
            if self.screen == Screen::Home {
                self.persist_active();
                self.messages.clear();
                self.active_id = new_id();
                self.spoken_index = None;
                self.spoken_up_to = 0;
                self.screen = Screen::Chat;
            }
            self.input.clear();
            self.send_text(speech_result);
        }
        if !speech_error.is_empty() {
            self.listening = false;
            self.partial.clear();
            self.level = 0.0;
            self.voice_error = Some(speech_error);
        }
        let got_path = !picked_path.is_empty();
        let got_error = !picked_error.is_empty();
        if got_path {
            self.picker_was_busy = false;
            let name = if picked_name.is_empty() {
                file_name(&picked_path)
            } else {
                picked_name
            };
            self.begin_load_model(picked_path, name);
        }
        if got_error {
            self.picker_was_busy = false;
            self.loading = false;
            self.error = Some(picked_error);
        }
        if !got_path && !got_error {
            // Authoritative busy flag from the Java bridge (set synchronously on open
            // and cleared when the picker returns, is cancelled or errors).
            self.picker_was_busy = picker_busy;
        }
    }

    /// Streams assistant answers into the phone's TTS voice sentence by sentence.
    fn tts_step(&mut self) {
        let Some(b) = &self.bridge else { return };
        let Some(last) = self.messages.last() else {
            self.spoken_index = None;
            self.spoken_up_to = 0;
            return;
        };
        if last.role != "assistant" || last.content.is_empty() {
            if last.role != "assistant" {
                self.spoken_index = None;
                self.spoken_up_to = 0;
            }
            return;
        }
        let last_idx = self.messages.len() - 1;
        if self.spoken_index != Some(last_idx) {
            self.spoken_index = Some(last_idx);
            self.spoken_up_to = 0;
            b.stop_speaking();
        }
        let content = self.messages[last_idx].content.clone();
        if !self.state.voice_enabled {
            self.spoken_up_to = content.len();
            return;
        }
        if self.spoken_up_to > content.len() {
            self.spoken_up_to = 0;
        }
        let start = self.spoken_up_to;
        let mut cut = start;
        for (i, c) in content[start..].char_indices() {
            let abs = start + i;
            if c == '\n' {
                cut = abs + 1;
                break;
            }
            if c == '.' || c == '!' || c == '?' {
                let mut next_chars = content[abs + c.len_utf8()..].chars();
                match next_chars.next() {
                    None => {
                        cut = abs + c.len_utf8();
                        break;
                    }
                    Some(' ') | Some('\n') => {
                        cut = abs + c.len_utf8();
                        break;
                    }
                    _ => {}
                }
            }
        }
        if cut > start {
            let chunk = content[start..cut].trim().to_string();
            self.spoken_up_to = cut;
            if !chunk.is_empty() {
                b.speak(&chunk);
            }
        } else if !self.generating && start < content.len() {
            let tail = content[start..].trim().to_string();
            self.spoken_up_to = content.len();
            if !tail.is_empty() {
                b.speak(&tail);
            }
        }
    }

    // ------------------------------------------------------------- UI screens

    fn subtitle_home(&self) -> String {
        if self.listening {
            if !self.partial.is_empty() {
                self.partial.clone()
            } else {
                "Listening… tap the orb to stop".to_string()
            }
        } else if self.generating {
            "Thinking…".to_string()
        } else if self.speaking {
            "Speaking…".to_string()
        } else if self.loading {
            if self.loading_text.is_empty() {
                "Loading model…".to_string()
            } else {
                self.loading_text.clone()
            }
        } else if self.picker_was_busy {
            "Choose a model file…".to_string()
        } else if self.state.model_name.is_none() || !self.model_loaded {
            "Upload a model to start".to_string()
        } else {
            "Tap the orb and ask anything".to_string()
        }
    }

    fn subtitle_chat(&self) -> String {
        if self.listening {
            "Listening…".to_string()
        } else if self.generating {
            "Thinking…".to_string()
        } else if self.speaking {
            "Speaking…".to_string()
        } else if self.loading {
            if self.loading_text.is_empty() {
                "Loading…".to_string()
            } else {
                self.loading_text.clone()
            }
        } else if self.state.model_name.is_none() || !self.model_loaded {
            "No model loaded".to_string()
        } else {
            "Ilyan Assistant".to_string()
        }
    }

    fn render_home(&mut self, ui: &mut Ui) {
        let time = ui.input(|i| i.time) as f32;
        let mut action: Option<HomeAction> = None;
        Frame::new()
            .fill(BLACK)
            .inner_margin(Margin {
                left: 22,
                right: 22,
                top: 10,
                bottom: 8,
            })
            .show(ui, |ui| {
                ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        ui.add_space(8.0);
                        ui.vertical_centered(|ui| {
                            let orb = voice_orb(
                                ui,
                                180.0,
                                self.listening,
                                self.speaking,
                                self.level,
                                time,
                            );
                            if orb.clicked() {
                                if self.listening {
                                    self.stop_voice();
                                } else {
                                    self.start_voice();
                                }
                            }
                            ui.add_space(2.0);
                            ui.label(
                                RichText::new("Ilyan Assistant")
                                    .size(26.0)
                                    .strong()
                                    .color(WHITE),
                            );
                            ui.add_space(2.0);
                            let subtitle = self.subtitle_home();
                            ui.label(
                                RichText::new(subtitle)
                                    .size(14.0)
                                    .color(if self.listening { WHITE } else { MUTE }),
                            );
                            if let Some(err) = self.voice_error.clone().or_else(|| self.error.clone()) {
                                ui.add_space(4.0);
                                if ui
                                    .add(
                                        egui::Label::new(
                                            RichText::new(err).size(12.0).color(ERROR),
                                        )
                                        .sense(Sense::click()),
                                    )
                                    .clicked()
                                {
                                    self.voice_error = None;
                                    self.error = None;
                                }
                            }
                            ui.add_space(10.0);
                            let upload_label = if self.loading || self.picker_was_busy {
                                if self.picker_was_busy {
                                    "Choose file…"
                                } else {
                                    "Loading…"
                                }
                            } else {
                                "Upload model"
                            };
                            let up = small_pill(ui, upload_label, 128.0, 36.0);
                            if up.clicked() && !self.picker_was_busy {
                                self.open_picker();
                            }
                            if let Some(name) = self.state.model_name.clone() {
                                ui.add_space(4.0);
                                ui.add(
                                    egui::Label::new(
                                        RichText::new(name).size(11.0).color(FAINT),
                                    )
                                    .truncate(),
                                );
                            }
                            ui.add_space(10.0);
                            let nc = primary_pill(ui, "New chat", 124.0, 48.0);
                            if nc.clicked() {
                                self.new_chat();
                                self.screen = Screen::Chat;
                            }
                        });

                        ui.add_space(16.0);
                        ui.label(
                            RichText::new("SKILLS")
                                .size(10.0)
                                .color(MUTE),
                        );
                        ui.add_space(2.0);
                        ScrollArea::horizontal()
                            .id_salt("skills-scroll")
                            .auto_shrink([false, true])
                            .show(ui, |ui| {
                                ui.horizontal(|ui| {
                                    ui.spacing_mut().item_spacing.x = 8.0;
                                    for skill in tools::SKILLS {
                                        if chip(ui, skill.title).clicked() {
                                            action = Some(HomeAction::Skill(skill.prompt.to_string()));
                                        }
                                    }
                                });
                            });

                        ui.add_space(14.0);
                        ui.label(
                            RichText::new("RECENT CHATS")
                                .size(10.0)
                                .color(MUTE),
                        );
                        ui.add_space(2.0);
                        if self.state.sessions.is_empty() {
                            ui.add_space(10.0);
                            ui.label(
                                RichText::new(
                                    "No chats yet. Tap the orb or start a new chat.",
                                )
                                .size(13.0)
                                .color(FAINT),
                            );
                            ui.add_space(10.0);
                        } else {
                            let sessions = self.state.sessions.clone();
                            for session in sessions {
                                let count = session
                                    .messages
                                    .iter()
                                    .filter(|m| m.role == "user")
                                    .count();
                                let sub = format!(
                                    "{} messages · {}",
                                    count,
                                    rel_time(session.updated_at)
                                );
                                match history_row(ui, &session.title, &sub, &session.id) {
                                    RowAction::Open => {
                                        action = Some(HomeAction::Open(session.id.clone()))
                                    }
                                    RowAction::Delete => {
                                        action = Some(HomeAction::Delete(session.id.clone()))
                                    }
                                    RowAction::None => {}
                                }
                            }
                        }
                        ui.add_space(8.0);
                    });
            });
        match action {
            Some(HomeAction::Skill(prompt)) => self.on_skill(prompt),
            Some(HomeAction::Open(id)) => self.open_session(id),
            Some(HomeAction::Delete(id)) => self.delete_session(id),
            None => {}
        }
    }

    fn render_chat_top(&mut self, ui: &mut Ui) {
        Frame::new()
            .fill(BLACK)
            .inner_margin(Margin {
                left: 6,
                right: 8,
                top: 6,
                bottom: 4,
            })
            .show(ui, |ui| {
                ui.horizontal(|ui| {
                    ui.spacing_mut().item_spacing.x = 4.0;
                    if icon_back(ui).clicked() {
                        self.stop_voice();
                        self.stop_speaking();
                        self.screen = Screen::Home;
                    }
                    let title = self
                        .messages
                        .iter()
                        .find(|m| m.role == "user")
                        .map(|m| {
                            let t = m.content.replace('\n', " ");
                            let chars: Vec<char> = t.chars().take(30).collect();
                            chars.into_iter().collect::<String>()
                        })
                        .unwrap_or_else(|| "New chat".to_string());
                    let track_w = (ui.available_width() - 180.0).max(80.0);
                    ui.allocate_ui_with_layout(
                        vec2(track_w, 42.0),
                        Layout::top_down(Align::Min),
                        |ui| {
                            ui.spacing_mut().item_spacing.y = 0.0;
                            ui.add(
                                egui::Label::new(
                                    RichText::new(title).size(15.0).strong().color(WHITE),
                                )
                                .truncate(),
                            );
                            ui.label(
                                RichText::new(self.subtitle_chat())
                                    .size(11.0)
                                    .color(MUTE),
                            );
                        },
                    );
                    let voice_text = if self.state.voice_enabled {
                        "Voice on"
                    } else {
                        "Voice off"
                    };
                    if small_pill(ui, voice_text, 76.0, 32.0).clicked() {
                        self.state.voice_enabled = !self.state.voice_enabled;
                        self.state_dirty = true;
                        if !self.state.voice_enabled {
                            self.stop_speaking();
                        }
                    }
                    if small_pill(ui, "Settings", 70.0, 32.0).clicked() {
                        self.show_settings = true;
                    }
                });
            });
    }

    fn render_chat_bottom(&mut self, ui: &mut Ui) {
        Frame::new()
            .fill(BLACK)
            .inner_margin(Margin {
                left: 12,
                right: 12,
                top: 8,
                bottom: 12,
            })
            .show(ui, |ui| {
                if let Some(err) = self.voice_error.clone().or_else(|| self.error.clone()) {
                    let resp = ui.add(
                        egui::Label::new(RichText::new(err).size(12.0).color(ERROR))
                            .sense(Sense::click()),
                    );
                    if resp.clicked() {
                        self.voice_error = None;
                        self.error = None;
                    }
                    ui.add_space(4.0);
                }
                ui.horizontal(|ui| {
                    ui.spacing_mut().item_spacing.x = 8.0;
                    let total_w = ui.available_width();
                    let box_w = (total_w - 46.0 - 46.0 - 16.0).max(80.0);
                    Frame::new()
                        .fill(PANEL)
                        .stroke(Stroke::new(1.0, LINE))
                        .corner_radius(24.0)
                        .inner_margin(Margin {
                            left: 14,
                            right: 10,
                            top: 6,
                            bottom: 6,
                        })
                        .show(ui, |ui| {
                            ui.set_width(box_w);
                            let te = egui::TextEdit::multiline(&mut self.input)
                                .hint_text(
                                    RichText::new("Message Ilyan…").size(15.0).color(FAINT),
                                )
                                .font(FontId::proportional(15.0))
                                .text_color(WHITE)
                                .frame(Frame::NONE)
                                .desired_rows(1)
                                .desired_width(f32::INFINITY)
                                .margin(Margin::same(0));
                            ui.add_sized([box_w, 34.0], te);
                        });
                    if mic_circle_button(ui, self.listening).clicked() {
                        if self.listening {
                            self.stop_voice();
                        } else {
                            self.start_voice();
                        }
                    }
                    let can_send =
                        self.generating || (self.ready() && !self.input.trim().is_empty());
                    if send_circle_button(ui, self.generating, can_send).clicked() {
                        if self.generating {
                            self.stop_generation();
                        } else if can_send {
                            let text = self.input.trim().to_string();
                            self.input.clear();
                            self.send_text(text);
                        }
                    }
                });
            });
    }

    fn render_chat_body(&mut self, ui: &mut Ui) {
        if self.loading {
            ui.vertical_centered(|ui| {
                ui.add_space(120.0);
                ui.label(RichText::new(self.loading_text.clone()).size(14.0).color(MUTE));
            });
            return;
        }
        if self.messages.is_empty() {
            let time = ui.input(|i| i.time) as f32;
            ui.vertical_centered(|ui| {
                ui.add_space(70.0);
                let orb = voice_orb(
                    ui,
                    150.0,
                    self.listening,
                    self.speaking,
                    self.level,
                    time,
                );
                if orb.clicked() {
                    if self.listening {
                        self.stop_voice();
                    } else {
                        self.start_voice();
                    }
                }
                ui.add_space(12.0);
                let message = if self.state.model_name.is_none() || !self.model_loaded {
                    "Upload the Ilyan model to start talking"
                } else {
                    "Tap the orb to talk, or type a message below"
                };
                ui.label(RichText::new(message).size(14.0).color(MUTE));
                if self.state.model_name.is_none() || !self.model_loaded {
                    ui.add_space(12.0);
                    if small_pill(ui, "Upload model", 130.0, 36.0).clicked() {
                        self.open_pick_action();
                    }
                }
            });
            return;
        }
        let mut retry = false;
        let mut copy_text: Option<String> = None;
        let messages = self.messages.clone();
        let generating = self.generating;
        let time = ui.input(|i| i.time) as f32;
        let streaming_index = if generating {
            Some(messages.len() - 1)
        } else {
            None
        };
        ScrollArea::vertical()
            .stick_to_bottom(true)
            .auto_shrink([false, false])
            .show(ui, |ui| {
                Frame::new()
                    .fill(BLACK)
                    .inner_margin(Margin {
                        left: 16,
                        right: 16,
                        top: 8,
                        bottom: 12,
                    })
                    .show(ui, |ui| {
                        ui.spacing_mut().item_spacing.y = 16.0;
                        for (i, msg) in messages.iter().enumerate() {
                            if msg.role == "user" {
                                user_bubble(ui, &msg.content);
                            } else {
                                let streaming = streaming_index == Some(i);
                                let can_retry = !generating && i == messages.len() - 1;
                                let (copy, retry_clicked) = assistant_block(
                                    ui,
                                    &msg.content,
                                    streaming,
                                    can_retry,
                                    time,
                                );
                                if copy {
                                    copy_text = Some(msg.content.clone());
                                }
                                if retry_clicked {
                                    retry = true;
                                }
                            }
                        }
                    });
            });
        if let Some(text) = copy_text {
            ui.ctx().copy_text(text);
        }
        if retry {
            self.regenerate();
        }
    }

    fn open_pick_action(&mut self) {
        self.open_picker();
    }

    fn render_settings(&mut self, ui: &mut Ui) {
        let mut close = false;
        Frame::new()
            .fill(NEAR)
            .inner_margin(Margin {
                left: 22,
                right: 22,
                top: 14,
                bottom: 16,
            })
            .show(ui, |ui| {
                ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        ui.horizontal(|ui| {
                            ui.label(
                                RichText::new("Settings").size(20.0).strong().color(WHITE),
                            );
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                                if small_pill(ui, "Done", 64.0, 32.0).clicked() {
                                    close = true;
                                }
                            });
                        });
                        ui.add_space(12.0);

                        ui.horizontal(|ui| {
                            ui.vertical(|ui| {
                                ui.label(RichText::new("Voice replies").size(15.0).color(WHITE));
                                ui.label(
                                    RichText::new("Speaks answers out loud clearly")
                                        .size(12.0)
                                        .color(MUTE),
                                );
                            });
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                                if toggle(ui, self.state.voice_enabled) {
                                    self.state.voice_enabled = !self.state.voice_enabled;
                                    self.state_dirty = true;
                                    if !self.state.voice_enabled {
                                        self.stop_speaking();
                                    }
                                }
                            });
                        });
                        ui.add_space(12.0);

                        // Temperature
                        let mut t = self.state.sampling.temperature;
                        ui.label(
                            RichText::new(format!("Temperature · {:.2}", t))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(
                                egui::Slider::new(&mut t, 0.0..=1.5)
                                    .show_value(false),
                            )
                            .changed()
                        {
                            self.state.sampling.temperature = t;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        let mut p = self.state.sampling.top_p;
                        ui.label(
                            RichText::new(format!("Top-P · {:.2}", p))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(egui::Slider::new(&mut p, 0.1..=1.0).show_value(false))
                            .changed()
                        {
                            self.state.sampling.top_p = p;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        let mut k = self.state.sampling.top_k as f32;
                        ui.label(
                            RichText::new(format!("Top-K · {}", self.state.sampling.top_k))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(egui::Slider::new(&mut k, 1.0..=100.0).show_value(false))
                            .changed()
                        {
                            self.state.sampling.top_k = k.round().clamp(1.0, 100.0) as usize;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        let mut mp = self.state.sampling.min_p;
                        ui.label(
                            RichText::new(format!("Min-P · {:.2}", mp))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(egui::Slider::new(&mut mp, 0.0..=0.5).show_value(false))
                            .changed()
                        {
                            self.state.sampling.min_p = mp;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        let mut rp = self.state.sampling.repeat_penalty;
                        let rp_suffix = if rp <= 1.0 { " (disabled)" } else { "" };
                        ui.label(
                            RichText::new(format!("Repetition penalty · {:.2}{}", rp, rp_suffix))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(egui::Slider::new(&mut rp, 1.0..=1.5).show_value(false))
                            .changed()
                        {
                            self.state.sampling.repeat_penalty = rp;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        let seed_label = if self.state.sampling.seed < 0 {
                            "Seed · Random".to_string()
                        } else {
                            format!("Seed · {}", self.state.sampling.seed)
                        };
                        ui.label(RichText::new(seed_label).size(14.0).color(WHITE));
                        ui.add_space(4.0);
                        ui.horizontal(|ui| {
                            if select_pill(ui, "Random", self.state.sampling.seed < 0).clicked()
                            {
                                self.state.sampling.seed = -1;
                                self.state_dirty = true;
                            }
                            if select_pill(ui, "42", self.state.sampling.seed == 42).clicked() {
                                self.state.sampling.seed = 42;
                                self.state_dirty = true;
                            }
                        });
                        ui.add_space(8.0);
                        let mut mt = self.state.max_tokens as f32;
                        ui.label(
                            RichText::new(format!("Max reply tokens · {}", self.state.max_tokens))
                                .size(14.0)
                                .color(WHITE),
                        );
                        if ui
                            .add(egui::Slider::new(&mut mt, 128.0..=1024.0).show_value(false))
                            .changed()
                        {
                            self.state.max_tokens = mt.round().clamp(128.0, 1024.0) as usize;
                            self.state_dirty = true;
                        }
                        ui.add_space(8.0);
                        ui.label(RichText::new("Context size").size(14.0).color(WHITE));
                        ui.add_space(4.0);
                        let mut new_ctx: Option<usize> = None;
                        ui.horizontal(|ui| {
                            for size in [1024usize, 2048, 4096, 8192] {
                                if select_pill(
                                    ui,
                                    &size.to_string(),
                                    self.state.context_size == size,
                                )
                                .clicked()
                                {
                                    new_ctx = Some(size);
                                }
                            }
                        });
                        if let Some(size) = new_ctx {
                            if size != self.state.context_size {
                                self.state.context_size = size;
                                self.state_dirty = true;
                                self.reload_model();
                            }
                        }
                        ui.label(
                            RichText::new("Changing context reloads the model.")
                                .size(12.0)
                                .color(MUTE),
                        );
                        ui.add_space(16.0);
                        ui.label(RichText::new("TOOLS").size(10.0).color(MUTE));
                        ui.add_space(4.0);
                        for tool in tools::all_tools() {
                            ui.horizontal(|ui| {
                                ui.allocate_ui_with_layout(
                                    vec2(105.0, 20.0),
                                    Layout::left_to_right(Align::Center),
                                    |ui| {
                                        ui.label(
                                            RichText::new(tool.name)
                                                .size(13.0)
                                                .color(WHITE),
                                        );
                                    },
                                );
                                ui.label(
                                    RichText::new(tool.description)
                                        .size(12.0)
                                        .color(MUTE),
                                );
                            });
                        }
                        ui.add_space(14.0);
                        ui.label(RichText::new("System prompt").size(14.0).color(WHITE));
                        ui.add_space(4.0);
                        ui.add(
                            egui::TextEdit::multiline(&mut self.state.system_prompt)
                                .desired_rows(3)
                                .desired_width(f32::INFINITY)
                                .font(FontId::proportional(13.0))
                                .text_color(WHITE)
                                .frame(
                                    Frame::new()
                                        .fill(PANEL)
                                        .stroke(Stroke::new(1.0, LINE))
                                        .corner_radius(10.0)
                                        .inner_margin(Margin::same(8)),
                                ),
                        );
                        if ui
                            .input(|i| i.events.iter().any(|e| matches!(e, egui::Event::Text(_))))
                        {
                            self.state_dirty = true;
                        }
                        ui.add_space(18.0);
                        ui.vertical_centered(|ui| {
                            if primary_pill(ui, "Done", 120.0, 46.0).clicked() {
                                close = true;
                            }
                        });
                        ui.add_space(16.0);
                    });
            });
        if close {
            self.show_settings = false;
            self.save_state();
        }
    }
}

enum HomeAction {
    Skill(String),
    Open(String),
    Delete(String),
}

#[derive(PartialEq)]
enum RowAction {
    None,
    Open,
    Delete,
}

impl eframe::App for IlyanApp {
    fn ui(&mut self, ui: &mut Ui, _frame: &mut eframe::Frame) {
        self.poll();
        if self.state_dirty && self.last_save.elapsed() > Duration::from_secs(1) {
            self.save_state();
        }
        ui.painter().rect_filled(ui.max_rect(), 0.0, BLACK);

        if self.show_settings {
            self.render_settings(ui);
        } else {
            match self.screen {
                Screen::Home => self.render_home(ui),
                Screen::Chat => {
                    egui::Panel::top("chat-top")
                        .frame(Frame::NONE)
                        .show_separator_line(false)
                        .show(ui, |ui| self.render_chat_top(ui));
                    egui::Panel::bottom("chat-bottom")
                        .frame(Frame::NONE)
                        .show_separator_line(false)
                        .show(ui, |ui| self.render_chat_bottom(ui));
                    egui::CentralPanel::default()
                        .frame(Frame::NONE.fill(BLACK))
                        .show(ui, |ui| self.render_chat_body(ui));
                }
            }
        }

        let busy = self.listening
            || self.speaking
            || self.generating
            || self.loading
            || self.picker_was_busy
            || self.pending_voice_start;
        if busy {
            ui.ctx().request_repaint_after(Duration::from_millis(16));
        } else {
            ui.ctx().request_repaint_after(Duration::from_millis(80));
        }
    }

    fn on_exit(&mut self, _gl: Option<&eframe::glow::Context>) {
        self.save_state();
        self.engine.stop();
    }
}

fn file_name(path: &str) -> String {
    std::path::Path::new(path)
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "model.gguf".to_string())
}

// ------------------------------------------------------------- custom widgets

fn galley_size(ui: &Ui, text: &str, size: f32) -> Vec2 {
    let galley = ui
        .painter()
        .layout_no_wrap(text.to_string(), FontId::proportional(size), Color32::WHITE);
    galley.size()
}

fn pill(ui: &mut Ui, text: &str, width: f32, height: f32, primary: bool, size: f32) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(vec2(width, height), Sense::click());
    let p = ui.painter_at(rect);
    let radius = height / 2.0;
    let hovered = resp.hovered();
    if primary {
        let fill = if hovered {
            Color32::from_rgb(236, 236, 238)
        } else {
            WHITE
        };
        p.rect_filled(rect, radius, fill);
        p.text(
            rect.center(),
            Align2::CENTER_CENTER,
            text,
            FontId::proportional(size),
            BLACK,
        );
    } else {
        let fill = if hovered {
            Color32::from_rgb(32, 32, 34)
        } else {
            PANEL
        };
        p.rect_filled(rect, radius, fill);
        p.rect_stroke(
            rect,
            radius,
            Stroke::new(1.0, LINE),
            StrokeKind::Inside,
        );
        p.text(
            rect.center(),
            Align2::CENTER_CENTER,
            text,
            FontId::proportional(size),
            SOFT,
        );
    }
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn primary_pill(ui: &mut Ui, text: &str, width: f32, height: f32) -> egui::Response {
    pill(ui, text, width, height, true, 15.0)
}

fn small_pill(ui: &mut Ui, text: &str, width: f32, height: f32) -> egui::Response {
    pill(ui, text, width, height, false, 12.0)
}

fn chip(ui: &mut Ui, text: &str) -> egui::Response {
    let sz = galley_size(ui, text, 13.0);
    let (rect, resp) = ui.allocate_exact_size(vec2(sz.x + 26.0, 36.0), Sense::click());
    let p = ui.painter_at(rect);
    let fill = if resp.hovered() {
        Color32::from_rgb(32, 32, 34)
    } else {
        PANEL
    };
    p.rect_filled(rect, 18.0, fill);
    p.rect_stroke(rect, 18.0, Stroke::new(1.0, LINE), StrokeKind::Inside);
    p.text(
        rect.center(),
        Align2::CENTER_CENTER,
        text,
        FontId::proportional(13.0),
        WHITE,
    );
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn select_pill(ui: &mut Ui, text: &str, selected: bool) -> egui::Response {
    let sz = galley_size(ui, text, 12.0);
    let (rect, resp) = ui.allocate_exact_size(vec2((sz.x + 28.0).max(44.0), 32.0), Sense::click());
    let p = ui.painter_at(rect);
    let radius = 16.0;
    if selected {
        p.rect_filled(rect, radius, WHITE);
    } else {
        p.rect_filled(rect, radius, PANEL);
        p.rect_stroke(rect, radius, Stroke::new(1.0, LINE), StrokeKind::Inside);
    }
    p.text(
        rect.center(),
        Align2::CENTER_CENTER,
        text,
        FontId::proportional(12.0),
        if selected { BLACK } else { SOFT },
    );
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn toggle(ui: &mut Ui, on: bool) -> bool {
    let (rect, resp) = ui.allocate_exact_size(vec2(48.0, 28.0), Sense::click());
    let p = ui.painter_at(rect);
    if on {
        p.rect_filled(rect, 14.0, WHITE);
        p.circle_filled(pos2(rect.right() - 14.0, rect.center().y), 11.0, BLACK);
    } else {
        p.rect_filled(rect, 14.0, PANEL);
        p.rect_stroke(rect, 14.0, Stroke::new(1.0, LINE), StrokeKind::Inside);
        p.circle_filled(pos2(rect.left() + 14.0, rect.center().y), 11.0, MUTE);
    }
    resp.on_hover_cursor(CursorIcon::PointingHand).clicked()
}

fn voice_orb(
    ui: &mut Ui,
    diameter: f32,
    listening: bool,
    speaking: bool,
    level: f32,
    time: f32,
) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(vec2(diameter, diameter), Sense::click());
    let p = ui.painter_at(rect);
    let c = rect.center();
    let min_side = diameter;
    let core = min_side * 0.21;
    let active = listening || speaking;

    if active {
        for k in 0..3 {
            let phase = ((time / 1.6) + k as f32 / 3.0).rem_euclid(1.0);
            let r = core + phase * min_side * 0.29;
            let alpha = ((1.0 - phase) * 0.45 * 255.0) as u8;
            p.circle_stroke(
                c,
                r,
                Stroke::new(1.4, Color32::from_rgba_unmultiplied(255, 255, 255, alpha)),
            );
        }
    }

    // Soft radial glow built from translucent circles.
    p.circle_filled(
        c,
        core * 2.4,
        Color32::from_rgba_unmultiplied(255, 255, 255, if active { 5 } else { 3 }),
    );
    p.circle_filled(
        c,
        core * 1.75,
        Color32::from_rgba_unmultiplied(255, 255, 255, if active { 9 } else { 5 }),
    );
    p.circle_filled(
        c,
        core * 1.2,
        Color32::from_rgba_unmultiplied(255, 255, 255, if active { 14 } else { 7 }),
    );
    p.circle_filled(c, core, WHITE);

    if active {
        let bars = 5usize;
        let gap = core * 0.17;
        let bar_w = core * 0.14;
        let total = bars as f32 * bar_w + (bars as f32 - 1.0) * gap;
        let wave = (time / 0.7).rem_euclid(1.0);
        let loud = if listening {
            0.45 + 0.55 * level.clamp(0.0, 1.0)
        } else {
            0.8
        };
        for i in 0..bars {
            let ph = (wave + i as f32 * 0.19).rem_euclid(1.0);
            let tri = 1.0 - (ph * 2.0 - 1.0).abs();
            let h = core * (0.35 + 1.0 * tri * loud);
            let x = c.x - total / 2.0 + i as f32 * (bar_w + gap);
            let bar = Rect::from_min_size(pos2(x, c.y - h / 2.0), vec2(bar_w, h));
            p.rect_filled(bar, bar_w / 2.0, BLACK);
        }
    } else {
        // Microphone glyph.
        let capsule_w = core * 0.44;
        let capsule_h = core * 0.92;
        let cap = Rect::from_min_size(
            pos2(c.x - capsule_w / 2.0, c.y - core * 0.62),
            vec2(capsule_w, capsule_h),
        );
        p.rect_filled(cap, capsule_w / 2.0, BLACK);
        let arc_w = core * 0.90;
        let r = arc_w / 2.0;
        let arc_c = pos2(c.x, c.y - core * 0.14);
        let stroke_w = core * 0.11;
        let mut prev: Option<Pos2> = None;
        for i in 0..=12 {
            let a = std::f32::consts::PI * (i as f32 / 12.0);
            let pt = pos2(arc_c.x + a.cos() * r, arc_c.y + a.sin() * r);
            if let Some(pp) = prev {
                p.line_segment([pp, pt], Stroke::new(stroke_w, BLACK));
            }
            prev = Some(pt);
        }
        p.line_segment(
            [
                pos2(c.x, arc_c.y + r),
                pos2(c.x, c.y + core * 0.76),
            ],
            Stroke::new(stroke_w, BLACK),
        );
    }
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn icon_back(ui: &mut Ui) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(vec2(38.0, 42.0), Sense::click());
    let p = ui.painter_at(rect);
    let c = rect.center();
    let col = if resp.hovered() { WHITE } else { SOFT };
    let s = Stroke::new(2.2, col);
    p.line_segment([pos2(c.x + 4.0, c.y - 8.0), pos2(c.x - 4.0, c.y)], s);
    p.line_segment([pos2(c.x - 4.0, c.y), pos2(c.x + 4.0, c.y + 8.0)], s);
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn mic_circle_button(ui: &mut Ui, listening: bool) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(vec2(46.0, 46.0), Sense::click());
    let p = ui.painter_at(rect);
    if listening {
        p.circle_filled(rect.center(), 23.0, WHITE);
    } else {
        p.circle_filled(rect.center(), 23.0, PANEL);
        p.circle_stroke(rect.center(), 22.5, Stroke::new(1.0, LINE));
    }
    let tint = if listening { BLACK } else { WHITE };
    let c = rect.center();
    let w = 22.0;
    let h = 22.0;
    let cw = w * 0.34;
    let ch = h * 0.52;
    let cap = Rect::from_min_size(
        pos2(c.x - cw / 2.0, c.y - h / 2.0 + h * 0.04),
        vec2(cw, ch),
    );
    p.rect_filled(cap, cw / 2.0, tint);
    let r = w * 0.34;
    let arc_c = pos2(c.x, c.y - h / 2.0 + h * 0.18 + r);
    let mut prev: Option<Pos2> = None;
    for i in 0..=10 {
        let a = std::f32::consts::PI * (i as f32 / 10.0);
        let pt = pos2(arc_c.x + a.cos() * r, arc_c.y + a.sin() * r);
        if let Some(pp) = prev {
            p.line_segment([pp, pt], Stroke::new(w * 0.09, tint));
        }
        prev = Some(pt);
    }
    p.line_segment(
        [
            pos2(c.x, arc_c.y + r),
            pos2(c.x, c.y + h * 0.48),
        ],
        Stroke::new(w * 0.09, tint),
    );
    resp.on_hover_cursor(CursorIcon::PointingHand)
}

fn send_circle_button(ui: &mut Ui, generating: bool, enabled: bool) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(vec2(46.0, 46.0), Sense::click());
    let p = ui.painter_at(rect);
    let c = rect.center();
    if enabled {
        p.circle_filled(c, 23.0, if resp.hovered() { Color32::from_rgb(236, 236, 238) } else { WHITE });
    } else {
        p.circle_filled(c, 23.0, PANEL);
        p.circle_stroke(c, 22.5, Stroke::new(1.0, LINE));
    }
    if generating {
        let sq = Rect::from_center_size(c, vec2(13.0, 13.0));
        p.rect_filled(sq, 2.5, if enabled { BLACK } else { FAINT });
    } else {
        let tint = if enabled { BLACK } else { FAINT };
        // Paper-plane-ish upward arrow.
        p.line_segment([pos2(c.x, c.y + 7.0), pos2(c.x, c.y - 7.0)], Stroke::new(2.2, tint));
        p.line_segment([pos2(c.x - 6.0, c.y - 1.0), pos2(c.x, c.y - 7.0)], Stroke::new(2.2, tint));
        p.line_segment([pos2(c.x + 6.0, c.y - 1.0), pos2(c.x, c.y - 7.0)], Stroke::new(2.2, tint));
    }
    resp.on_hover_cursor(if enabled {
        CursorIcon::PointingHand
    } else {
        CursorIcon::Default
    })
}

fn history_row(ui: &mut Ui, title: &str, subtitle: &str, id: &str) -> RowAction {
    let full_w = ui.available_width();
    let height = 62.0;
    let (rect, _) = ui.allocate_exact_size(vec2(full_w, height), Sense::hover());
    let p = ui.painter_at(rect);
    let del_center = pos2(rect.right() - 18.0, rect.center().y);
    let del_rect = Rect::from_center_size(del_center, vec2(36.0, 36.0));
    let row_resp = ui.interact(rect, ui.scope_id().with(("open-chat", id)), Sense::click());
    let del_resp = ui.interact(del_rect, ui.scope_id().with(("del-chat", id)), Sense::click());

    p.text(
        pos2(rect.left(), rect.top() + 14.0),
        Align2::LEFT_CENTER,
        title,
        FontId::proportional(15.0),
        WHITE,
    );
    p.text(
        pos2(rect.left(), rect.top() + 35.0),
        Align2::LEFT_CENTER,
        subtitle,
        FontId::proportional(12.0),
        MUTE,
    );
    p.line_segment(
        [
            pos2(rect.left(), rect.bottom() - 0.5),
            pos2(rect.right(), rect.bottom() - 0.5),
        ],
        Stroke::new(1.0, LINE),
    );
    // Delete glyph (×).
    let dc = if del_resp.hovered() { WHITE } else { FAINT };
    if del_resp.hovered() {
        p.circle_filled(del_center, 16.0, PANEL);
    }
    p.line_segment(
        [
            pos2(del_center.x - 5.0, del_center.y - 5.0),
            pos2(del_center.x + 5.0, del_center.y + 5.0),
        ],
        Stroke::new(1.8, dc),
    );
    p.line_segment(
        [
            pos2(del_center.x + 5.0, del_center.y - 5.0),
            pos2(del_center.x - 5.0, del_center.y + 5.0),
        ],
        Stroke::new(1.8, dc),
    );

    if del_resp.clicked() {
        RowAction::Delete
    } else if row_resp.clicked() {
        RowAction::Open
    } else {
        RowAction::None
    }
}

fn user_bubble(ui: &mut Ui, text: &str) {
    ui.with_layout(Layout::right_to_left(Align::TOP), |ui| {
        Frame::new()
            .fill(WHITE)
            .corner_radius(22.0)
            .inner_margin(Margin {
                left: 16,
                right: 16,
                top: 10,
                bottom: 10,
            })
            .show(ui, |ui| {
                ui.set_max_width(300.0);
                ui.add(
                    egui::Label::new(RichText::new(text).size(15.0).color(BLACK))
                        .wrap(),
                );
            });
    });
}

/// Returns (copy_clicked, retry_clicked).
fn assistant_block(
    ui: &mut Ui,
    text: &str,
    streaming: bool,
    can_retry: bool,
    time: f32,
) -> (bool, bool) {
    let mut copy = false;
    let mut retry = false;
    ui.vertical(|ui| {
        ui.spacing_mut().item_spacing.y = 4.0;
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 6.0;
            ui.label(RichText::new("ILYAN").size(10.0).color(FAINT));
            if streaming {
                let (rect, _) = ui.allocate_exact_size(vec2(8.0, 12.0), Sense::hover());
                let p = ui.painter_at(rect);
                let alpha = ((time * 5.0).sin() * 0.5 + 0.5) * 0.8 + 0.2;
                let a = (alpha.clamp(0.0, 1.0) * 255.0) as u8;
                p.circle_filled(rect.center(), 3.0, Color32::from_rgba_unmultiplied(255, 255, 255, a));
            }
        });
        if streaming && text.is_empty() {
            ui.label(RichText::new("…").size(16.0).color(WHITE));
        } else {
            ui.add(
                egui::Label::new(RichText::new(text).size(16.0).color(WHITE)).wrap(),
            );
        }
        if !streaming && !text.trim().is_empty() {
            ui.horizontal(|ui| {
                ui.spacing_mut().item_spacing.x = 16.0;
                let copy_resp = ui.add(
                    egui::Label::new(RichText::new("Copy").size(11.0).color(FAINT))
                        .sense(Sense::click()),
                );
                if copy_resp.on_hover_cursor(CursorIcon::PointingHand).clicked() {
                    copy = true;
                }
                if can_retry {
                    let r = ui.add(
                        egui::Label::new(RichText::new("Retry").size(11.0).color(FAINT))
                            .sense(Sense::click()),
                    );
                    if r.on_hover_cursor(CursorIcon::PointingHand).clicked() {
                        retry = true;
                    }
                }
            });
        }
    });
    (copy, retry)
}
