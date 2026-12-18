package com.ilyan.assistant

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Modifier
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

class MainActivity : ComponentActivity() {
    private val viewModel: IlyanViewModel by viewModels()
    private lateinit var voice: VoiceIo

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        voice = VoiceIo(applicationContext)

        // Full screen, pure black behind the system bars.
        WindowCompat.setDecorFitsSystemWindows(window, false)
        hideSystemBars()

        setContent {
            IlyanTheme {
                val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
                    uri?.let(viewModel::pickModel)
                }
                IlyanRoot(
                    vm = viewModel,
                    voice = voice,
                    onPickModel = { picker.launch(arrayOf("*/*")) },
                )
            }
        }
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemBars()
    }

    override fun onDestroy() {
        if (isFinishing && ::voice.isInitialized) voice.shutdown()
        super.onDestroy()
    }

    private fun hideSystemBars() {
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }
}

@Composable
fun IlyanRoot(vm: IlyanViewModel, voice: VoiceIo, onPickModel: () -> Unit) {
    val context = androidx.compose.ui.platform.LocalContext.current
    var screen by remember { mutableStateOf("home") }   // "home" | "chat"
    var input by remember { mutableStateOf("") }
    var showSettings by remember { mutableStateOf(false) }

    val sendVoiceText: (String) -> Unit = { text ->
        if (text.isNotBlank()) {
            if (screen == "home") {
                vm.newChat()
                screen = "chat"
            }
            vm.send(text)
            input = ""
        }
    }

    val permLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { granted ->
        if (granted) {
            voice.stopSpeaking()
            voice.listen { text -> sendVoiceText(text) }
        } else {
            voice.reportError("Microphone permission is needed for voice")
        }
    }

    val requestVoice: () -> Unit = {
        val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
            PackageManager.PERMISSION_GRANTED
        if (granted) {
            voice.stopSpeaking()
            voice.listen { text -> sendVoiceText(text) }
        } else {
            permLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }
    }

    // Stream the answer into the male voice: speak every sentence as soon as it
    // is complete, and flush the tail when generation stops.
    val messages = vm.messages
    LaunchedEffect(vm) {
        var spokenIndex = -1
        var spokenUpTo = 0
        snapshotFlow {
            val last = messages.lastOrNull()
            Triple(messages.size, vm.generating, (last?.role ?: "") to (last?.content ?: ""))
        }.collect { snap ->
            val size = snap.first
            val generating = snap.second
            val role = snap.third.first
            val content = snap.third.second
            if (role != "assistant" || content.isEmpty()) {
                if (role != "assistant") {
                    spokenIndex = -1
                    spokenUpTo = 0
                }
                return@collect
            }
            if (size != spokenIndex) {
                spokenIndex = size
                spokenUpTo = 0
                voice.stopSpeaking()
            }
            if (!vm.voiceEnabled) {
                spokenUpTo = content.length
                return@collect
            }
            var cut = spokenUpTo
            var i = spokenUpTo
            while (i < content.length) {
                val c = content[i]
                if (c == '\n') {
                    cut = i + 1
                    break
                }
                if ((c == '.' || c == '!' || c == '?') &&
                    (i + 1 == content.length || content[i + 1] == ' ' || content[i + 1] == '\n')
                ) {
                    cut = i + 1
                    break
                }
                i++
            }
            if (cut > spokenUpTo) {
                val chunk = content.substring(spokenUpTo, cut).trim()
                spokenUpTo = cut
                if (chunk.isNotEmpty()) voice.speak(chunk)
            } else if (!generating && spokenUpTo < content.length) {
                val tail = content.substring(spokenUpTo).trim()
                spokenUpTo = content.length
                if (tail.isNotEmpty()) voice.speak(tail)
            }
        }
    }

    if (screen == "chat") {
        BackHandler {
            voice.stopListening()
            screen = "home"
        }
    }

    Box(Modifier.fillMaxSize().background(Mono.Black)) {
        if (screen == "home") {
            HomeScreen(
                vm = vm,
                voice = voice,
                onPickModel = onPickModel,
                onStartVoice = requestVoice,
                onStopVoice = { voice.stopListening() },
                onNewChat = {
                    voice.stopListening()
                    vm.newChat()
                    screen = "chat"
                },
                onOpenSession = { id ->
                    voice.stopListening()
                    vm.openSession(id)
                    screen = "chat"
                },
                onSkill = { prompt ->
                    voice.stopListening()
                    vm.newChat()
                    screen = "chat"
                    if (vm.ready) {
                        vm.send(prompt)
                        input = ""
                    } else {
                        input = prompt
                    }
                },
            )
        } else {
            ChatScreen(
                vm = vm,
                voice = voice,
                input = input,
                onInput = { input = it },
                onBack = {
                    voice.stopListening()
                    screen = "home"
                },
                onStartVoice = requestVoice,
                onStopVoice = { voice.stopListening() },
                onOpenSettings = { showSettings = true },
                onPickModel = onPickModel,
            )
        }

        if (showSettings) {
            SettingsSheet(vm = vm, voice = voice, onClose = { showSettings = false })
        }
    }
}
