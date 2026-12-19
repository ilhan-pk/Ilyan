package com.ilyan.assistant

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.util.Locale

/**
 * Voice in and voice out.
 *
 * Input: Android SpeechRecognizer (free-form English, partial results shown live).
 * Output: TextToSpeech in a clear voice (no male voice selection; default
 * English voice, preferring en-IN, with a gentle pitch if a female voice is listed).
 */
class VoiceIo(context: Context) {

    private val appContext = context.applicationContext
    private val main = Handler(Looper.getMainLooper())

    // ------------------------------------------------------------ speech in
    var listening by mutableStateOf(false)
        private set
    var partial by mutableStateOf("")
        private set
    var level by mutableStateOf(0f)          // 0..1 microphone loudness for the orb
        private set
    var lastError by mutableStateOf<String?>(null)
        private set

    private var recognizer: SpeechRecognizer? = null
    private var onFinalResult: ((String) -> Unit)? = null
    private var listenSeq = 0

    fun clearError() { lastError = null }

    fun reportError(message: String) { lastError = message }

    fun listen(onResult: (String) -> Unit) {
        stopListening()
        if (!SpeechRecognizer.isRecognitionAvailable(appContext)) {
            lastError = "Speech recognition is not available on this phone"
            return
        }
        val seq = ++listenSeq
        onFinalResult = onResult
        lastError = null
        partial = ""
        level = 0f

        val r = try {
            SpeechRecognizer.createSpeechRecognizer(appContext)
        } catch (t: Throwable) {
            lastError = "Could not start speech recognition"
            return
        }
        recognizer = r
        r.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {
                if (seq == listenSeq) listening = true
            }

            override fun onBeginningOfSpeech() {}

            override fun onRmsChanged(rmsdB: Float) {
                if (seq != listenSeq) return
                level = ((rmsdB + 2f) / 10f).coerceIn(0f, 1f)
            }

            override fun onBufferReceived(buffer: ByteArray?) {}

            override fun onEndOfSpeech() {}

            override fun onError(error: Int) {
                if (seq != listenSeq) return
                listening = false
                level = 0f
                partial = ""
                releaseRecognizer()
                lastError = when (error) {
                    SpeechRecognizer.ERROR_NO_MATCH,
                    SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "I did not catch that. Tap the orb and try again."
                    SpeechRecognizer.ERROR_AUDIO -> "Microphone error. Check that another app is not using it."
                    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Microphone permission is needed for voice."
                    SpeechRecognizer.ERROR_NETWORK,
                    SpeechRecognizer.ERROR_NETWORK_TIMEOUT -> "Speech recognition needs a network on this phone."
                    SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> "Speech recognition is busy. Try again."
                    else -> "Speech recognition error ($error)"
                }
            }

            override fun onResults(results: Bundle?) {
                if (seq != listenSeq) return
                listening = false
                level = 0f
                partial = ""
                val text = results
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull()
                    .orEmpty()
                releaseRecognizer()
                if (text.isNotBlank()) {
                    onFinalResult?.invoke(text)
                } else {
                    lastError = "I did not catch that. Tap the orb and try again."
                }
            }

            override fun onPartialResults(partialResults: Bundle?) {
                if (seq != listenSeq) return
                val text = partialResults
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull()
                    .orEmpty()
                if (text.isNotBlank()) partial = text
            }

            override fun onEvent(eventType: Int, params: Bundle?) {}
        })

        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-IN")
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "en-IN")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, appContext.packageName)
        }
        try {
            r.startListening(intent)
            listening = true
        } catch (t: Throwable) {
            releaseRecognizer()
            listening = false
            lastError = "Could not start the microphone"
        }
    }

    fun stopListening() {
        listenSeq++
        onFinalResult = null
        releaseRecognizer()
        listening = false
        partial = ""
        level = 0f
    }

    private fun releaseRecognizer() {
        val r = recognizer
        recognizer = null
        if (r != null) {
            runCatching { r.stopListening() }
            runCatching { r.cancel() }
            runCatching { r.destroy() }
        }
    }

    // ----------------------------------------------------------- speech out
    var speaking by mutableStateOf(false)
        private set
    var voiceName by mutableStateOf("")
        private set

    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private var pendingUtterances = 0
    private var utteranceSeq = 0

    init {
        val engine = TextToSpeech(appContext) { status -> onTtsInit(status) }
        tts = engine
    }

    private fun onTtsInit(status: Int) {
        if (status != TextToSpeech.SUCCESS) return
        // Posted so the constructor has returned and `tts` is assigned.
        main.post { configureTts() }
    }

    private fun configureTts() {
        val t = tts ?: return
        val picked = pickVoice(t)
        if (picked != null) {
            runCatching { t.voice = picked }
            voiceName = picked.name
        } else {
            runCatching { t.language = Locale("en", "IN") }
        }
        runCatching { t.setPitch(1.0f) }
        runCatching { t.setSpeechRate(1.0f) }
        t.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(utteranceId: String?) {}

            override fun onDone(utteranceId: String?) = utteranceFinished()

            @Deprecated("Deprecated in Java")
            override fun onError(utteranceId: String?) = utteranceFinished()

            override fun onError(utteranceId: String?, errorCode: Int) = utteranceFinished()
        })
        ttsReady = true
    }

    /** Picks a natural English voice, preferring en-IN. Female voices are used
     *  when the engine labels them; otherwise the phone's default voice. */
    private fun pickVoice(t: TextToSpeech): Voice? {
        val voices = runCatching { t.voices }.getOrNull().orEmpty()
        val english = voices.filter { it.locale.language.equals("en", ignoreCase = true) }
        if (english.isEmpty()) return null
        val indian = english.filter { it.locale.country.equals("IN", ignoreCase = true) }
        val pool = indian.ifEmpty { english }
        val female = pool.filter { v ->
            val n = runCatching { v.name.lowercase(Locale.US) }.getOrDefault("")
            n.contains("female") || n.contains("woman")
        }
        return female.firstOrNull()
            ?: pool.firstOrNull { it.locale.country.equals("IN", ignoreCase = true) }
            ?: pool.firstOrNull()
    }

    /** Queues one sentence; sentences are added while the answer streams in. */
    fun speak(text: String) {
        val t = tts ?: return
        if (!ttsReady) return
        val clean = forSpeech(text)
        if (clean.isEmpty()) return
        pendingUtterances++
        speaking = true
        val result = runCatching {
            t.speak(clean, TextToSpeech.QUEUE_ADD, null, "ilyan-${utteranceSeq++}")
        }.getOrDefault(TextToSpeech.ERROR)
        if (result != TextToSpeech.SUCCESS) {
            pendingUtterances = (pendingUtterances - 1).coerceAtLeast(0)
            if (pendingUtterances == 0) speaking = false
        }
    }

    fun stopSpeaking() {
        runCatching { tts?.stop() }
        pendingUtterances = 0
        speaking = false
    }

    private fun utteranceFinished() {
        pendingUtterances = (pendingUtterances - 1).coerceAtLeast(0)
        if (pendingUtterances == 0) {
            main.post { if (pendingUtterances == 0) speaking = false }
        }
    }

    private fun forSpeech(text: String): String {
        val noMarkup = text
            .replace("**", "")
            .replace("`", "")
            .replace("#", "")
            .replace("_", " ")
            .replace(">", " ")
            .replace("*", " ")
        val ascii = noMarkup.filter { it == '\n' || it.code in 32..126 || it == '₹' }
        return ascii.replace(Regex("\\s+"), " ").trim()
    }

    fun shutdown() {
        stopListening()
        stopSpeaking()
        ttsReady = false
        runCatching { tts?.shutdown() }
        tts = null
    }
}
