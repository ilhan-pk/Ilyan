package com.ilyan.agent.ui

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.systemBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.core.content.ContextCompat
import com.ilyan.agent.HtmlQuality
import com.ilyan.agent.UiState
import java.util.Locale

private enum class VoicePhase { Starting, Idle, Listening, Thinking, Speaking, Error }

/** Full-screen, Gemini Live-style hands-free voice conversation. */
@Composable
fun VoiceModeDialog(
    state: UiState,
    onSend: (String) -> Unit,
    onStop: () -> Unit,
    onDismiss: () -> Unit
) {
    val context = LocalContext.current
    var granted by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
                PackageManager.PERMISSION_GRANTED
        )
    }
    var denied by rememberSaveable { mutableStateOf(false) }
    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { allowed ->
        granted = allowed
        denied = !allowed
    }
    LaunchedEffect(Unit) {
        if (!granted) permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
    }

    Dialog(
        onDismissRequest = onDismiss,
        properties = DialogProperties(usePlatformDefaultWidth = false)
    ) {
        Surface(
            modifier = Modifier.fillMaxSize(),
            color = MaterialTheme.colorScheme.background
        ) {
            if (granted) {
                VoiceSessionContent(
                    state = state,
                    onSend = onSend,
                    onStop = onStop,
                    onDismiss = onDismiss
                )
            } else {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .systemBarsPadding()
                        .padding(28.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Filled.Mic,
                        contentDescription = null,
                        modifier = Modifier.size(54.dp),
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(Modifier.height(18.dp))
                    Text(
                        "Voice mode needs the microphone",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        textAlign = TextAlign.Center
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(
                        if (denied) {
                            "Microphone permission was denied. Allow it to talk with Ilyan hands-free."
                        } else {
                            "Allow microphone access so Ilyan can hear you."
                        },
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        textAlign = TextAlign.Center
                    )
                    Spacer(Modifier.height(22.dp))
                    Button(
                        onClick = {
                            denied = false
                            permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                        },
                        shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = MaterialTheme.colorScheme.primary,
                            contentColor = MaterialTheme.colorScheme.onPrimary
                        )
                    ) {
                        Text("Allow microphone", fontWeight = FontWeight.SemiBold)
                    }
                    Spacer(Modifier.height(8.dp))
                    TextButton(onClick = onDismiss) {
                        Text("Not now", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}

@Composable
private fun VoiceSessionContent(
    state: UiState,
    onSend: (String) -> Unit,
    onStop: () -> Unit,
    onDismiss: () -> Unit
) {
    val context = LocalContext.current
    val controller = remember { VoiceController(context) }
    val latestOnSend by rememberUpdatedState(onSend)
    val latestOnStop by rememberUpdatedState(onStop)

    var phase by remember { mutableStateOf(VoicePhase.Starting) }
    var userText by remember { mutableStateOf("") }
    var errorText by remember { mutableStateOf<String?>(null) }
    val awaitingRef = remember { booleanArrayOf(false) }
    var spokenId by remember { mutableStateOf(state.messages.lastOrNull()?.id) }

    controller.onListening = {
        if (!awaitingRef[0]) {
            phase = VoicePhase.Listening
            errorText = null
        }
    }
    controller.onPartial = { text ->
        if (!awaitingRef[0]) userText = text
    }
    controller.onResult = { text ->
        if (!awaitingRef[0]) {
            userText = text
            errorText = null
            awaitingRef[0] = true
            phase = VoicePhase.Thinking
            latestOnSend(text)
        }
    }
    controller.onRecognitionError = { code ->
        if (!awaitingRef[0]) {
            errorText = voiceErrorMessage(code)
            phase = VoicePhase.Error
        }
    }
    controller.onSpeakingDone = {
        if (!awaitingRef[0]) {
            phase = VoicePhase.Listening
            controller.startListening()
        }
    }

    DisposableEffect(Unit) {
        controller.start()
        controller.startListening()
        onDispose { controller.shutdown() }
    }

    val lastMessage = state.messages.lastOrNull()
    LaunchedEffect(state.generating, lastMessage?.id, lastMessage?.streaming) {
        if (awaitingRef[0] && !state.generating && lastMessage != null &&
            lastMessage.role == "assistant" && !lastMessage.streaming &&
            lastMessage.id != spokenId
        ) {
            spokenId = lastMessage.id
            awaitingRef[0] = false
            val answer = lastMessage.content.trim()
            if (answer.isEmpty() || answer.equals("Stopped.", ignoreCase = true)) {
                phase = VoicePhase.Listening
                controller.startListening()
            } else {
                val spoken = VoiceText.forSpeech(answer)
                if (spoken.isBlank()) {
                    phase = VoicePhase.Listening
                    controller.startListening()
                } else {
                    phase = VoicePhase.Speaking
                    controller.speak(spoken)
                }
            }
        }
    }

    // Black-and-white pulsing orb, like a live voice assistant.
    val transition = rememberInfiniteTransition(label = "voice-pulse")
    val pulse by transition.animateFloat(
        initialValue = 0.94f,
        targetValue = 1.08f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 850),
            repeatMode = RepeatMode.Reverse
        ),
        label = "voice-pulse-scale"
    )
    val active = phase == VoicePhase.Listening ||
        phase == VoicePhase.Speaking ||
        phase == VoicePhase.Thinking
    val scale = if (active) pulse else 1f
    val assistantText = lastMessage
        ?.takeIf { it.role == "assistant" && it.content.isNotBlank() }
        ?.content
        ?: ""

    Column(
        modifier = Modifier
            .fillMaxSize()
            .systemBarsPadding()
            .padding(horizontal = 22.dp, vertical = 14.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f)) {
                Text(
                    "Voice mode",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    "Live conversation with Ilyan",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            IconButton(onClick = onDismiss) {
                Icon(
                    Icons.Filled.Close,
                    contentDescription = "Close voice mode",
                    tint = MaterialTheme.colorScheme.onBackground
                )
            }
        }

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            if (userText.isNotBlank()) {
                Text(
                    "\u201c$userText\u201d",
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center,
                    maxLines = 3,
                    overflow = TextOverflow.Ellipsis
                )
                Spacer(Modifier.height(22.dp))
            }
            Box(contentAlignment = Alignment.Center) {
                Surface(
                    shape = CircleShape,
                    color = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary,
                    modifier = Modifier
                        .size(154.dp)
                        .scale(scale)
                ) {
                    IconButton(
                        onClick = {
                            when (phase) {
                                VoicePhase.Listening -> {
                                    controller.stopListening()
                                    phase = VoicePhase.Idle
                                }
                                VoicePhase.Idle, VoicePhase.Error -> {
                                    errorText = null
                                    controller.startListening()
                                }
                                VoicePhase.Speaking -> {
                                    controller.stopSpeaking()
                                    phase = VoicePhase.Listening
                                    controller.startListening()
                                }
                                VoicePhase.Thinking -> {
                                    awaitingRef[0] = false
                                    latestOnStop()
                                    phase = VoicePhase.Listening
                                    controller.startListening()
                                }
                                VoicePhase.Starting -> Unit
                            }
                        },
                        modifier = Modifier.fillMaxSize()
                    ) {
                        Icon(
                            imageVector = when (phase) {
                                VoicePhase.Thinking, VoicePhase.Speaking -> Icons.Filled.Stop
                                else -> Icons.Filled.Mic
                            },
                            contentDescription = "Voice control",
                            modifier = Modifier.size(54.dp)
                        )
                    }
                }
            }
            Spacer(Modifier.height(18.dp))
            Text(
                when (phase) {
                    VoicePhase.Starting -> "Starting microphone\u2026"
                    VoicePhase.Listening -> "Listening\u2026"
                    VoicePhase.Thinking -> "Thinking\u2026"
                    VoicePhase.Speaking -> "Speaking\u2026"
                    VoicePhase.Idle -> "Paused \u00b7 tap to talk"
                    VoicePhase.Error -> errorText ?: "Tap to try again"
                },
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                textAlign = TextAlign.Center,
                color = if (phase == VoicePhase.Error) {
                    MaterialTheme.colorScheme.error
                } else {
                    MaterialTheme.colorScheme.onSurface
                }
            )
            if (phase == VoicePhase.Listening) {
                Spacer(Modifier.height(4.dp))
                Text(
                    "Speak naturally, or tap the circle to pause.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center
                )
            }
            if ((phase == VoicePhase.Thinking || phase == VoicePhase.Speaking) &&
                assistantText.isNotBlank()
            ) {
                Spacer(Modifier.height(18.dp))
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = MaterialTheme.colorScheme.surfaceVariant,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        VoiceText.displayCaption(assistantText),
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurface,
                        modifier = Modifier.padding(14.dp),
                        maxLines = 5,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }

        OutlinedButton(
            onClick = {
                controller.stopListening()
                controller.stopSpeaking()
                onDismiss()
            },
            modifier = Modifier.fillMaxWidth().height(48.dp),
            shape = RoundedCornerShape(14.dp)
        ) {
            Icon(
                Icons.Filled.Close,
                contentDescription = null,
                modifier = Modifier.size(18.dp),
                tint = MaterialTheme.colorScheme.onBackground
            )
            Spacer(Modifier.width(8.dp))
            Text("End voice mode", color = MaterialTheme.colorScheme.onBackground)
        }
    }
}

private fun voiceErrorMessage(code: Int): String = when (code) {
    -1000 -> "Speech recognition is not available on this device."
    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Microphone permission is required."
    SpeechRecognizer.ERROR_NETWORK,
    SpeechRecognizer.ERROR_NETWORK_TIMEOUT -> "Speech recognition needs a connection right now."
    SpeechRecognizer.ERROR_AUDIO -> "The microphone is busy or unavailable."
    SpeechRecognizer.ERROR_SERVER -> "The speech service had a problem. Tap to try again."
    else -> "I couldn't hear that. Tap the circle to try again."
}

/** Speaks replies through the device TTS engine and listens via SpeechRecognizer. */
private class VoiceController(private val context: Context) {
    var onListening: () -> Unit = {}
    var onPartial: (String) -> Unit = {}
    var onResult: (String) -> Unit = {}
    var onRecognitionError: (Int) -> Unit = {}
    var onSpeakingDone: () -> Unit = {}

    private val main = Handler(Looper.getMainLooper())
    private val retryRunnable = Runnable { startListeningNow() }
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private var ttsFailed = false
    private var pendingSpeech: String? = null
    private var active = true
    private var listening = false
    private var accepting = false

    private val listener = object : RecognitionListener {
        override fun onReadyForSpeech(params: Bundle?) {
            if (active && accepting) onListening()
        }

        override fun onBeginningOfSpeech() {}
        override fun onRmsChanged(rmsdB: Float) {}
        override fun onBufferReceived(buffer: ByteArray?) {}

        override fun onEndOfSpeech() {
            listening = false
        }

        override fun onError(error: Int) {
            listening = false
            if (!active || !accepting) return
            accepting = false
            when (error) {
                SpeechRecognizer.ERROR_NO_MATCH,
                SpeechRecognizer.ERROR_SPEECH_TIMEOUT,
                SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> scheduleRetry(500L)
                else -> onRecognitionError(error)
            }
        }

        override fun onResults(results: Bundle?) {
            listening = false
            if (!active) return
            val accepted = accepting
            accepting = false
            if (!accepted) return
            val text = results
                ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                ?.firstOrNull()
                ?.trim()
                .orEmpty()
            if (text.isNotEmpty()) onResult(text) else scheduleRetry(500L)
        }

        override fun onPartialResults(partialResults: Bundle?) {
            if (!active || !accepting) return
            val text = partialResults
                ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                ?.firstOrNull()
                ?.trim()
                .orEmpty()
            if (text.isNotEmpty()) onPartial(text)
        }

        override fun onEvent(eventType: Int, params: Bundle?) {}
    }

    fun start() {
        active = true
        if (tts == null && !ttsFailed) {
            try {
                var created: TextToSpeech? = null
                val engine = TextToSpeech(context.applicationContext) { status ->
                    val engineRef = created
                    if (status == TextToSpeech.SUCCESS && engineRef != null) {
                        configureLanguage(engineRef)
                        engineRef.setOnUtteranceProgressListener(
                            object : UtteranceProgressListener() {
                                override fun onStart(utteranceId: String?) {}
                                override fun onDone(utteranceId: String?) {
                                    main.post { if (active) onSpeakingDone() }
                                }

                                @Deprecated("Deprecated in Java")
                                override fun onError(utteranceId: String?) {
                                    main.post { if (active) onSpeakingDone() }
                                }

                                override fun onError(utteranceId: String?, errorCode: Int) {
                                    main.post { if (active) onSpeakingDone() }
                                }
                            }
                        )
                        ttsReady = true
                        val pending = pendingSpeech
                        pendingSpeech = null
                        if (pending != null) speak(pending)
                    } else {
                        ttsFailed = true
                        val pending = pendingSpeech
                        pendingSpeech = null
                        if (pending != null) {
                            main.postDelayed({ if (active) onSpeakingDone() }, 400L)
                        }
                    }
                }
                created = engine
                tts = engine
            } catch (_: Throwable) {
                ttsFailed = true
            }
        }
    }

    private fun configureLanguage(engine: TextToSpeech) {
        try {
            val language = Locale.getDefault()
            val result = engine.setLanguage(language)
            if (result == TextToSpeech.LANG_MISSING_DATA ||
                result == TextToSpeech.LANG_NOT_SUPPORTED
            ) {
                engine.setLanguage(Locale.US)
            }
        } catch (_: Throwable) {
            // Keep the engine's default language.
        }
    }

    fun startListening() {
        if (!active) return
        main.removeCallbacks(retryRunnable)
        startListeningNow()
    }

    private fun scheduleRetry(delayMs: Long) {
        if (!active) return
        main.removeCallbacks(retryRunnable)
        main.postDelayed(retryRunnable, delayMs)
    }

    private fun createRecognizer(): SpeechRecognizer? {
        return try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
                SpeechRecognizer.isOnDeviceRecognitionAvailable(context)
            ) {
                SpeechRecognizer.createOnDeviceSpeechRecognizer(context)
            } else if (SpeechRecognizer.isRecognitionAvailable(context)) {
                SpeechRecognizer.createSpeechRecognizer(context)
            } else {
                null
            }
        } catch (_: Throwable) {
            try {
                if (SpeechRecognizer.isRecognitionAvailable(context)) {
                    SpeechRecognizer.createSpeechRecognizer(context)
                } else {
                    null
                }
            } catch (_: Throwable) {
                null
            }
        }
    }

    private fun startListeningNow() {
        if (!active || listening) return
        if (recognizer == null) {
            val available = SpeechRecognizer.isRecognitionAvailable(context) ||
                (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
                    SpeechRecognizer.isOnDeviceRecognitionAvailable(context))
            if (!available) {
                accepting = false
                onRecognitionError(-1000)
                return
            }
            val created = createRecognizer()
            if (created == null) {
                accepting = false
                onRecognitionError(-1000)
                return
            }
            created.setRecognitionListener(listener)
            recognizer = created
        }
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
            )
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault().toLanguageTag())
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, context.packageName)
        }
        listening = true
        accepting = true
        try {
            recognizer?.startListening(intent)
        } catch (_: Throwable) {
            listening = false
            accepting = false
            onRecognitionError(-1000)
        }
    }

    fun stopListening() {
        listening = false
        accepting = false
        main.removeCallbacks(retryRunnable)
        try {
            recognizer?.cancel()
        } catch (_: Throwable) {
            // Recognizer may already be gone.
        }
    }

    fun speak(text: String) {
        if (!active) return
        if (text.isBlank()) {
            main.post { if (active) onSpeakingDone() }
            return
        }
        if (ttsFailed) {
            main.postDelayed({ if (active) onSpeakingDone() }, 400L)
            return
        }
        if (!ttsReady) {
            pendingSpeech = text
            if (tts == null) start()
            return
        }
        try {
            val result = tts?.speak(
                text,
                TextToSpeech.QUEUE_FLUSH,
                null,
                "ilyan-${System.nanoTime()}"
            )
            if (result == null || result == TextToSpeech.ERROR) {
                main.postDelayed({ if (active) onSpeakingDone() }, 300L)
            }
        } catch (_: Throwable) {
            main.postDelayed({ if (active) onSpeakingDone() }, 300L)
        }
    }

    fun stopSpeaking() {
        pendingSpeech = null
        try {
            tts?.stop()
        } catch (_: Throwable) {
            // TTS may not be ready.
        }
    }

    fun shutdown() {
        active = false
        listening = false
        accepting = false
        pendingSpeech = null
        main.removeCallbacks(retryRunnable)
        try {
            recognizer?.cancel()
            recognizer?.destroy()
        } catch (_: Throwable) {
            // Ignore teardown errors.
        }
        recognizer = null
        try {
            tts?.stop()
            tts?.shutdown()
        } catch (_: Throwable) {
            // Ignore teardown errors.
        }
        tts = null
        ttsReady = false
        ttsFailed = false
    }
}

/** Converts chat/HTML replies into text that sounds natural when spoken. */
object VoiceText {
    private val HTML_TAG = Regex("(?is)<!doctype\\s+html|<html\\b")
    private val FENCED_CODE = Regex("(?s)```.*?```")
    private val INLINE_CODE = Regex("`([^`]*)`")
    private val HEADING = Regex("(?m)^\\s{0,3}#{1,6}\\s*")
    private val EMPHASIS = Regex("[*_~]{1,3}")
    private val LINK = Regex("\\[([^\\]]+)\\]\\([^)]+\\)")
    private val SPACES = Regex("\\s+")

    fun forSpeech(content: String): String {
        var text = content.trim()
        if (text.isEmpty()) return ""
        if (HtmlQuality.isHtmlDocument(text) || HTML_TAG.containsMatchIn(text)) {
            return "I've created the HTML page. You can preview it in the chat."
        }
        text = FENCED_CODE.replace(text, " code block ")
        text = INLINE_CODE.replace(text, "$1")
        text = HEADING.replace(text, "")
        text = EMPHASIS.replace(text, "")
        text = LINK.replace(text, "$1")
        text = SPACES.replace(text, " ").trim()
        if (text.length > 800) {
            val searchTo = 799
            val cut = text.lastIndexOfAny(charArrayOf('.', '!', '?'), searchTo)
            text = if (cut > 200) text.substring(0, cut + 1) else text.take(800) + "\u2026"
        }
        return text
    }

    fun displayCaption(content: String): String {
        val trimmed = content.trim()
        if (HtmlQuality.isHtmlDocument(trimmed)) {
            return "HTML page ready \u00b7 preview it in the chat."
        }
        return trimmed.replace(SPACES, " ")
    }
}
