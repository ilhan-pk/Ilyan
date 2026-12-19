//! Ilyan Assistant — pure-Rust Android app (UI + engine + logic).
//!
//! * UI: `eframe` / `egui` (glow, black-and-white Apple-inspired).
//! * Inference: `candle-core` quantized GGUF Llama (SmolLM2-360M-Instruct Q4_K_M).
//! * The tiny Java `Bridge` only wraps Android speech recognition, TTS,
//!   runtime permission and the system document picker.

pub mod app;
pub mod bridge;
pub mod engine;
pub mod store;
pub mod tools;

use std::path::PathBuf;

use eframe::egui;

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
pub fn android_main(app: winit::platform::android::activity::AndroidApp) {
    use std::ffi::c_void;

    android_logger::init_once(
        android_logger::Config::default()
            .with_max_level(log::LevelFilter::Info)
            .with_tag("IlyanRust"),
    );

    let vm_ptr = app.vm_as_ptr();
    let activity_ptr = app.activity_as_ptr();
    let bridge = if vm_ptr.is_null() || activity_ptr.is_null() {
        log::error!("Android VM/activity pointers are null");
        None
    } else {
        // SAFETY: both pointers come from the live android-activity NativeActivity.
        match unsafe {
            bridge::BridgeClient::new(vm_ptr as *mut c_void, activity_ptr as *mut c_void)
        } {
            Ok(b) => Some(b),
            Err(e) => {
                log::error!("Bridge init failed: {e:?}");
                None
            }
        }
    };

    let files_dir = bridge
        .as_ref()
        .map(|b| b.files_dir())
        .filter(|s| !s.is_empty())
        .or_else(|| {
            app.internal_data_path()
                .map(|p| p.to_string_lossy().into_owned())
        })
        .unwrap_or_else(|| "/data/local/tmp".to_string());
    let state_dir = PathBuf::from(&files_dir);

    let options = eframe::NativeOptions {
        android_app: Some(app),
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([420.0, 900.0])
            .with_min_inner_size([300.0, 420.0]),
        ..Default::default()
    };

    let result = eframe::run_native(
        "Ilyan Assistant",
        options,
        Box::new(move |cc| {
            let mut app = app::IlyanApp::new(bridge, state_dir);
            app.configure(&cc.egui_ctx);
            Ok(Box::new(app))
        }),
    );
    if let Err(e) = result {
        log::error!("eframe exited with error: {e}");
    }
}

/// Desktop runner used for host-side development (`cargo run`).
#[cfg(not(target_os = "android"))]
pub fn run_desktop() -> eframe::Result<()> {
    let state_dir = std::env::var("ILYAN_STATE_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|_| std::env::temp_dir().join("ilyan-assistant"));
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([420.0, 900.0])
            .with_min_inner_size([320.0, 480.0]),
        ..Default::default()
    };
    eframe::run_native(
        "Ilyan Assistant",
        options,
        Box::new(move |cc| {
            let mut app = app::IlyanApp::new(None, state_dir.clone());
            app.configure(&cc.egui_ctx);
            Ok(Box::new(app))
        }),
    )
}
