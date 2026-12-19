package com.ilyan.assistant;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Thin Android platform bridge for the pure-Rust Ilyan app.
 * Speech recognition, text-to-speech, permissions and the system file picker
 * need Android framework callbacks, so this small helper owns them and exposes
 * plain polled state to Rust over JNI. All app logic and UI live in Rust.
 */
public final class Bridge {
    private static Activity activity;
    private static Context app;
    private static Handler main;
    private static boolean initialized = false;

    // ---------------------------------------------------------------- speech in
    private static volatile boolean listening = false;
    private static volatile float level = 0f;
    private static volatile String partial = "";
    private static volatile String speechResult = null;
    private static volatile String speechError = null;
    private static SpeechRecognizer recognizer = null;
    private static int listenSeq = 0;

    // --------------------------------------------------------------- speech out
    private static TextToSpeech tts = null;
    private static volatile boolean ttsReady = false;
    private static volatile boolean speaking = false;
    private static volatile String voiceName = "";
    private static final AtomicInteger pendingUtterances = new AtomicInteger(0);
    private static int utteranceSeq = 0;

    // ------------------------------------------------------------------ picker
    private static volatile boolean pickerBusy = false;
    private static volatile String pickedPath = null;
    private static volatile String pickedName = null;
    private static volatile String pickedError = null;

    private Bridge() {}

    public static synchronized void init(Activity a) {
        if (initialized) return;
        initialized = true;
        activity = a;
        app = a.getApplicationContext();
        main = new Handler(Looper.getMainLooper());
        // Constructed on the Android main looper: init() is called from the Rust
        // native thread, which has no Java Looper of its own.
        main.post(new Runnable() {
            @Override public void run() {
                try {
                    tts = new TextToSpeech(app, new TextToSpeech.OnInitListener() {
                        @Override
                        public void onInit(int status) {
                            if (status == TextToSpeech.SUCCESS) {
                                main.post(new Runnable() {
                                    @Override public void run() { configureTts(); }
                                });
                            }
                        }
                    });
                } catch (Throwable t) {
                    tts = null;
                }
            }
        });
    }

    public static String filesDir() {
        return app == null ? "" : app.getFilesDir().getAbsolutePath();
    }

    // ------------------------------------------------------------ permissions
    public static boolean hasMicPermission() {
        if (app == null) return false;
        return app.checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                == PackageManager.PERMISSION_GRANTED;
    }

    public static void requestMicPermission() {
        if (main == null || activity == null) return;
        main.post(new Runnable() {
            @Override public void run() {
                try {
                    activity.requestPermissions(
                            new String[] { Manifest.permission.RECORD_AUDIO }, 77);
                } catch (Throwable t) {
                    speechError = "Microphone permission is needed for voice.";
                }
            }
        });
    }

    // ---------------------------------------------------------------- speech in
    public static void startListening() {
        if (main == null) return;
        main.post(new Runnable() {
            @Override public void run() { startListeningOnMain(); }
        });
    }

    private static void releaseRecognizer() {
        SpeechRecognizer r = recognizer;
        recognizer = null;
        if (r != null) {
            try { r.stopListening(); } catch (Throwable ignored) {}
            try { r.cancel(); } catch (Throwable ignored) {}
            try { r.destroy(); } catch (Throwable ignored) {}
        }
    }

    private static void startListeningOnMain() {
        listenSeq++;
        final int seq = listenSeq;
        releaseRecognizer();
        listening = false;
        level = 0f;
        partial = "";
        speechResult = null;
        speechError = null;
        if (!hasMicPermission()) {
            speechError = "Microphone permission is needed for voice.";
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(app)) {
            speechError = "Speech recognition is not available on this phone";
            return;
        }
        try {
            SpeechRecognizer r = SpeechRecognizer.createSpeechRecognizer(app);
            recognizer = r;
            r.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(android.os.Bundle params) {
                    if (seq == listenSeq) listening = true;
                }
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {
                    if (seq != listenSeq) return;
                    float v = (rmsdB + 2f) / 10f;
                    if (v < 0f) v = 0f;
                    if (v > 1f) v = 1f;
                    level = v;
                }
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {}
                @Override public void onError(int error) {
                    if (seq != listenSeq) return;
                    listening = false;
                    level = 0f;
                    partial = "";
                    releaseRecognizer();
                    if (error == SpeechRecognizer.ERROR_NO_MATCH
                            || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
                        speechError = "I did not catch that. Tap the orb and try again.";
                    } else if (error == SpeechRecognizer.ERROR_AUDIO) {
                        speechError = "Microphone error. Check that another app is not using it.";
                    } else if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        speechError = "Microphone permission is needed for voice.";
                    } else if (error == SpeechRecognizer.ERROR_NETWORK
                            || error == SpeechRecognizer.ERROR_NETWORK_TIMEOUT) {
                        speechError = "Speech recognition needs a network on this phone.";
                    } else if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) {
                        speechError = "Speech recognition is busy. Try again.";
                    } else {
                        speechError = "Speech recognition error (" + error + ")";
                    }
                }
                @Override public void onResults(android.os.Bundle results) {
                    if (seq != listenSeq) return;
                    listening = false;
                    level = 0f;
                    partial = "";
                    String text = "";
                    if (results != null) {
                        ArrayList<String> list =
                                results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                        if (list != null && !list.isEmpty() && list.get(0) != null) {
                            text = list.get(0);
                        }
                    }
                    releaseRecognizer();
                    if (text.trim().length() > 0) {
                        speechResult = text.trim();
                    } else {
                        speechError = "I did not catch that. Tap the orb and try again.";
                    }
                }
                @Override public void onPartialResults(android.os.Bundle results) {
                    if (seq != listenSeq) return;
                    if (results != null) {
                        ArrayList<String> list =
                                results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                        if (list != null && !list.isEmpty() && list.get(0) != null) {
                            String t = list.get(0);
                            if (t.trim().length() > 0) partial = t;
                        }
                    }
                }
                @Override public void onEvent(int eventType, android.os.Bundle params) {}
            });
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                    RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-IN");
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "en-IN");
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, app.getPackageName());
            r.startListening(intent);
            listening = true;
        } catch (Throwable t) {
            releaseRecognizer();
            listening = false;
            speechError = "Could not start the microphone";
        }
    }

    public static void stopListening() {
        if (main == null) return;
        main.post(new Runnable() {
            @Override public void run() {
                listenSeq++;
                releaseRecognizer();
                listening = false;
                level = 0f;
                partial = "";
            }
        });
    }

    public static boolean isListening() { return listening; }
    public static float getLevel() { return level; }
    public static String getPartial() { return partial; }

    public static String takeSpeechResult() {
        String s = speechResult;
        speechResult = null;
        return s == null ? "" : s;
    }

    public static String takeSpeechError() {
        String s = speechError;
        speechError = null;
        return s == null ? "" : s;
    }

    // --------------------------------------------------------------- speech out
    private static void configureTts() {
        TextToSpeech t = tts;
        if (t == null) return;
        try {
            Voice picked = pickVoice(t);
            if (picked != null) {
                t.setVoice(picked);
                voiceName = picked.getName();
            } else {
                t.setLanguage(new Locale("en", "IN"));
            }
            t.setPitch(1.0f);
            t.setSpeechRate(1.0f);
            t.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String utteranceId) {}
                @Override public void onDone(String utteranceId) { utteranceFinished(); }
                @Override @Deprecated public void onError(String utteranceId) { utteranceFinished(); }
                @Override public void onError(String utteranceId, int errorCode) { utteranceFinished(); }
            });
            ttsReady = true;
        } catch (Throwable ignored) {}
    }

    /** Clear English voice, preferring en-IN; female voices when labelled, else the phone default. */
    private static Voice pickVoice(TextToSpeech t) {
        Set<Voice> all = null;
        try { all = t.getVoices(); } catch (Throwable ignored) {}
        if (all == null) return null;
        List<Voice> english = new ArrayList<Voice>();
        List<Voice> indian = new ArrayList<Voice>();
        for (Voice v : all) {
            if (v == null || v.getLocale() == null) continue;
            if (!"en".equalsIgnoreCase(v.getLocale().getLanguage())) continue;
            english.add(v);
            if ("IN".equalsIgnoreCase(v.getLocale().getCountry())) indian.add(v);
        }
        List<Voice> pool = indian.isEmpty() ? english : indian;
        if (pool.isEmpty()) return null;
        for (Voice v : pool) {
            String n = v.getName() == null ? "" : v.getName().toLowerCase(Locale.US);
            if (n.contains("female") || n.contains("woman")) return v;
        }
        for (Voice v : pool) {
            if ("IN".equalsIgnoreCase(v.getLocale().getCountry())) return v;
        }
        return pool.get(0);
    }

    public static void speak(final String text) {
        if (main == null) return;
        main.post(new Runnable() {
            @Override public void run() {
                TextToSpeech t = tts;
                if (t == null || !ttsReady) return;
                String clean = forSpeech(text);
                if (clean.length() == 0) return;
                pendingUtterances.incrementAndGet();
                speaking = true;
                int result = TextToSpeech.ERROR;
                try {
                    result = t.speak(clean, TextToSpeech.QUEUE_ADD, null,
                            "ilyan-" + (utteranceSeq++));
                } catch (Throwable ignored) {}
                if (result != TextToSpeech.SUCCESS) {
                    int left = pendingUtterances.decrementAndGet();
                    if (left <= 0) {
                        pendingUtterances.set(0);
                        speaking = false;
                    }
                }
            }
        });
    }

    public static void stopSpeaking() {
        pendingUtterances.set(0);
        speaking = false;
        if (main == null) return;
        main.post(new Runnable() {
            @Override public void run() {
                try { if (tts != null) tts.stop(); } catch (Throwable ignored) {}
            }
        });
    }

    private static void utteranceFinished() {
        int left = pendingUtterances.decrementAndGet();
        if (left <= 0) {
            pendingUtterances.set(0);
            speaking = false;
        }
    }

    public static boolean isSpeaking() { return speaking; }
    public static boolean isTtsReady() { return ttsReady; }
    public static String getVoiceName() { return voiceName; }

    private static String forSpeech(String text) {
        if (text == null) return "";
        String s = text.replace("**", "").replace("`", "").replace("#", "")
                .replace("_", " ").replace(">", " ").replace("*", " ");
        StringBuilder sb = new StringBuilder();
        boolean lastSpace = false;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\n' || (c >= 32 && c <= 126)) {
                if (c == '\n' || c == ' ' || c == '\t') {
                    if (!lastSpace && sb.length() > 0) sb.append(' ');
                    lastSpace = true;
                } else {
                    sb.append(c);
                    lastSpace = false;
                }
            }
        }
        return sb.toString().trim();
    }

    // ------------------------------------------------------------------ picker
    public static void pickModel() {
        if (pickerBusy) return;
        pickerBusy = true;
        pickedPath = null;
        pickedName = null;
        pickedError = null;
        if (main == null) {
            pickerBusy = false;
            return;
        }
        main.post(new Runnable() {
            @Override public void run() {
                try {
                    Intent i = new Intent(app, PickerActivity.class);
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    app.startActivity(i);
                } catch (Throwable t) {
                    pickerBusy = false;
                    pickedError = "Could not open file picker: " + t.getMessage();
                }
            }
        });
    }

    public static boolean isPickerBusy() { return pickerBusy; }

    public static String takePickedPath() {
        String s = pickedPath;
        pickedPath = null;
        return s == null ? "" : s;
    }

    public static String takePickedError() {
        String s = pickedError;
        pickedError = null;
        return s == null ? "" : s;
    }

    public static String getPickedName() {
        String s = pickedName;
        return s == null ? "" : s;
    }

    /** Called by PickerActivity when it finishes (success, cancel, or error). */
    public static void onPicked(String path, String name, String error) {
        if (error != null) pickedError = error;
        if (path != null) {
            pickedPath = path;
            pickedName = name;
        }
        pickerBusy = false;
    }

    /** Copies the chosen content Uri into app-private files/models. Returns {path, name}. */
    public static String[] copyUri(Context ctx, Uri uri) throws Exception {
        String name = "model.gguf";
        Cursor cursor = null;
        try {
            cursor = ctx.getContentResolver().query(uri,
                    new String[] { OpenableColumns.DISPLAY_NAME }, null, null, null);
            if (cursor != null && cursor.moveToFirst()) {
                int idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (idx >= 0) {
                    String n = cursor.getString(idx);
                    if (n != null && n.trim().length() > 0) name = n.trim();
                }
            }
        } catch (Throwable ignored) {
        } finally {
            if (cursor != null) try { cursor.close(); } catch (Throwable ignored) {}
        }
        int slash = Math.max(name.lastIndexOf('/'), name.lastIndexOf('\\'));
        if (slash >= 0) name = name.substring(slash + 1);
        if (name.length() > 80) name = name.substring(name.length() - 80);
        if (name.length() == 0) name = "model.gguf";

        File dir = new File(ctx.getFilesDir(), "models");
        if (!dir.exists()) dir.mkdirs();
        File target = new File(dir, name);
        File tmp = new File(dir, name + ".part");
        InputStream in = ctx.getContentResolver().openInputStream(uri);
        if (in == null) throw new IllegalStateException("Cannot read that file");
        try {
            FileOutputStream out = new FileOutputStream(tmp);
            try {
                byte[] buf = new byte[1 << 20];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                out.flush();
            } finally {
                out.close();
            }
        } finally {
            in.close();
        }
        if (target.exists()) target.delete();
        if (!tmp.renameTo(target)) {
            throw new IllegalStateException("Could not save model file");
        }
        return new String[] { target.getAbsolutePath(), name };
    }
}
