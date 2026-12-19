#[cfg(target_os = "android")]
use anyhow::anyhow;
#[cfg(target_os = "android")]
use anyhow::Result;
#[cfg(target_os = "android")]
use jni::objects::{GlobalRef, JClass, JObject, JString, JValue};
#[cfg(target_os = "android")]
use jni::sys::jobject;
#[cfg(target_os = "android")]
use jni::{JNIEnv, JavaVM};

/// JNI client for the small Java platform bridge (speech/TTS/picker/permissions).
/// The bridge only exposes polled state; all app logic lives in Rust.
pub struct BridgeClient {
    #[cfg(target_os = "android")]
    vm: JavaVM,
    #[cfg(target_os = "android")]
    activity: GlobalRef,
    #[cfg(target_os = "android")]
    class: GlobalRef,
}

#[cfg(target_os = "android")]
impl BridgeClient {
    pub unsafe fn new(vm_ptr: *mut std::ffi::c_void, activity_ptr: *mut std::ffi::c_void) -> Result<Self> {
        let vm = unsafe { JavaVM::from_raw(vm_ptr as *mut jni::sys::JavaVM) }
            .map_err(|e| anyhow!("JavaVM::from_raw: {e}"))?;
        let mut env = vm
            .attach_current_thread_permanently()
            .map_err(|e| anyhow!("attach current thread: {e}"))?;
        let (class, activity) = env
            .with_local_frame(16, |env| -> Result<(GlobalRef, GlobalRef)> {
                let act = unsafe { JObject::from_raw(activity_ptr as jobject) };
                let loader = env
                    .call_method(&act, "getClassLoader", "()Ljava/lang/ClassLoader;", &[])
                    .map_err(|e| anyhow!("getClassLoader: {e}"))?
                    .l()
                    .map_err(|e| anyhow!("getClassLoader result: {e}"))?;
                let name = env
                    .new_string("com.ilyan.assistant.Bridge")
                    .map_err(|e| anyhow!("new_string: {e}"))?;
                let cls = env
                    .call_method(
                        &loader,
                        "loadClass",
                        "(Ljava/lang/String;)Ljava/lang/Class;",
                        &[JValue::Object(&name)],
                    )
                    .map_err(|e| anyhow!("loadClass: {e}"))?
                    .l()
                    .map_err(|e| anyhow!("loadClass result: {e}"))?;
                let class = env
                    .new_global_ref(cls)
                    .map_err(|e| anyhow!("new_global_ref class: {e}"))?;
                let activity = env
                    .new_global_ref(&act)
                    .map_err(|e| anyhow!("new_global_ref activity: {e}"))?;
                Ok((class, activity))
            })
            .map_err(|e: anyhow::Error| e)?;
        drop(env);

        let client = Self {
            vm,
            activity,
            class,
        };
        client.init_activity()?;
        Ok(client)
    }

    fn with_env<R>(&self, f: impl FnOnce(&mut JNIEnv<'_>) -> Result<R>) -> Result<R> {
        let mut env = self
            .vm
            .attach_current_thread_permanently()
            .map_err(|e| anyhow!("attach current thread: {e}"))?;
        env.with_local_frame(16, |env| f(env))
    }

    fn call_void(&self, name: &str) -> Result<()> {
        let name_owned = name.to_string();
        self.with_env(move |env| {
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            env.call_static_method(&cls, name_owned.as_str(), "()V", &[])
                .map_err(|e| anyhow!("JNI call failed: {e}"))?;
            Ok(())
        })
    }

    fn call_bool(&self, name: &str) -> Result<bool> {
        let name_owned = name.to_string();
        self.with_env(move |env| {
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            let v = env
                .call_static_method(&cls, name_owned.as_str(), "()Z", &[])
                .map_err(|e| anyhow!("JNI call failed: {e}"))?;
            v.z().map_err(|e| anyhow!("expected boolean: {e}"))
        })
    }

    fn call_float(&self, name: &str) -> Result<f32> {
        let name_owned = name.to_string();
        self.with_env(move |env| {
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            let v = env
                .call_static_method(&cls, name_owned.as_str(), "()F", &[])
                .map_err(|e| anyhow!("JNI call failed: {e}"))?;
            v.f().map_err(|e| anyhow!("expected float: {e}"))
        })
    }

    fn call_string(&self, name: &str) -> Result<String> {
        let name_owned = name.to_string();
        self.with_env(move |env| {
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            let val = env
                .call_static_method(
                    &cls,
                    name_owned.as_str(),
                    "()Ljava/lang/String;",
                    &[],
                )
                .map_err(|e| anyhow!("JNI call failed: {e}"))?
                .l()
                .map_err(|e| anyhow!("expected string: {e}"))?;
            if val.is_null() {
                return Ok(String::new());
            }
            let jstr = JString::from(val);
            let s = env
                .get_string(&jstr)
                .map_err(|e| anyhow!("get_string: {e}"))?;
            Ok(s.to_string_lossy().into_owned())
        })
    }

    fn call_with_string(&self, name: &str, arg: &str) -> Result<()> {
        let name = name.to_string();
        let arg = arg.to_string();
        self.with_env(move |env| {
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            let jarg = env
                .new_string(arg)
                .map_err(|e| anyhow!("new_string arg: {e}"))?;
            env.call_static_method(
                &cls,
                name.as_str(),
                "(Ljava/lang/String;)V",
                &[JValue::Object(&jarg)],
            )
            .map_err(|e| anyhow!("JNI call failed: {e}"))?;
            Ok(())
        })
    }

    fn init_activity(&self) -> Result<()> {
        self.with_env(|env| {
            let act = env
                .new_local_ref(&self.activity)
                .map_err(|e| anyhow!("new_local_ref activity: {e}"))?;
            let class_obj = env
                .new_local_ref(&self.class)
                .map_err(|e| anyhow!("new_local_ref class: {e}"))?;
            let cls = JClass::from(class_obj);
            env.call_static_method(
                &cls,
                "init",
                "(Landroid/app/Activity;)V",
                &[JValue::Object(&act)],
            )
            .map_err(|e| anyhow!("Bridge.init: {e}"))?;
            Ok(())
        })
    }

    pub fn files_dir(&self) -> String {
        self.call_string("filesDir").unwrap_or_default()
    }

    pub fn has_mic_permission(&self) -> bool {
        self.call_bool("hasMicPermission").unwrap_or(false)
    }
    pub fn request_mic_permission(&self) {
        let _ = self.call_void("requestMicPermission");
    }
    pub fn start_listening(&self) {
        let _ = self.call_void("startListening");
    }
    pub fn stop_listening(&self) {
        let _ = self.call_void("stopListening");
    }
    pub fn is_listening(&self) -> bool {
        self.call_bool("isListening").unwrap_or(false)
    }
    pub fn level(&self) -> f32 {
        self.call_float("getLevel").unwrap_or(0.0)
    }
    pub fn partial(&self) -> String {
        self.call_string("getPartial").unwrap_or_default()
    }
    pub fn take_speech_result(&self) -> String {
        self.call_string("takeSpeechResult").unwrap_or_default()
    }
    pub fn take_speech_error(&self) -> String {
        self.call_string("takeSpeechError").unwrap_or_default()
    }
    pub fn speak(&self, text: &str) {
        let _ = self.call_with_string("speak", text);
    }
    pub fn stop_speaking(&self) {
        let _ = self.call_void("stopSpeaking");
    }
    pub fn is_speaking(&self) -> bool {
        self.call_bool("isSpeaking").unwrap_or(false)
    }
    pub fn pick_model(&self) {
        let _ = self.call_void("pickModel");
    }
    pub fn picker_busy(&self) -> bool {
        self.call_bool("isPickerBusy").unwrap_or(false)
    }
    pub fn take_picked_path(&self) -> String {
        self.call_string("takePickedPath").unwrap_or_default()
    }
    pub fn take_picked_error(&self) -> String {
        self.call_string("takePickedError").unwrap_or_default()
    }
    pub fn picked_name(&self) -> String {
        self.call_string("getPickedName").unwrap_or_default()
    }
}

#[cfg(not(target_os = "android"))]
impl BridgeClient {
    pub fn files_dir(&self) -> String { String::new() }
    pub fn has_mic_permission(&self) -> bool { false }
    pub fn request_mic_permission(&self) {}
    pub fn start_listening(&self) {}
    pub fn stop_listening(&self) {}
    pub fn is_listening(&self) -> bool { false }
    pub fn level(&self) -> f32 { 0.0 }
    pub fn partial(&self) -> String { String::new() }
    pub fn take_speech_result(&self) -> String { String::new() }
    pub fn take_speech_error(&self) -> String { String::new() }
    pub fn speak(&self, _text: &str) {}
    pub fn stop_speaking(&self) {}
    pub fn is_speaking(&self) -> bool { false }
    pub fn pick_model(&self) {}
    pub fn picker_busy(&self) -> bool { false }
    pub fn take_picked_path(&self) -> String { String::new() }
    pub fn take_picked_error(&self) -> String { String::new() }
    pub fn picked_name(&self) -> String { String::new() }
}
