package com.ilyan.chat

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TextField
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import com.ilyan.llama.ChatMessage

class MainActivity : ComponentActivity() {
    private val viewModel: ChatViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        // full screen: draw behind the system bars and hide them
        WindowCompat.setDecorFitsSystemWindows(window, false)
        hideSystemBars()

        setContent {
            IlyanTheme {
                val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
                    uri?.let(viewModel::pickModel)
                }
                ChatScreen(viewModel = viewModel, onPickModel = { picker.launch(arrayOf("*/*")) })
            }
        }
    }

    /** The file picker can bring the system bars back, so hide them again on focus. */
    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemBars()
    }

    private fun hideSystemBars() {
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }
}

private val IlyanColors = darkColorScheme(
    primary = Color(0xFFA5B4FC),
    onPrimary = Color(0xFF12141A),
    primaryContainer = Color(0xFF232A3D),
    onPrimaryContainer = Color(0xFFE4E7F5),
    secondary = Color(0xFF8FD8C4),
    background = Color(0xFF0F1115),
    onBackground = Color(0xFFE7E9EE),
    surface = Color(0xFF12151B),
    onSurface = Color(0xFFE7E9EE),
    surfaceVariant = Color(0xFF1A1F28),
    onSurfaceVariant = Color(0xFF9AA2B1),
    outline = Color(0xFF2A3040),
    error = Color(0xFFFFB4AB),
    errorContainer = Color(0xFF3B1F22),
    onErrorContainer = Color(0xFFFFDAD6),
)

@Composable
fun IlyanTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = IlyanColors, content = content)
}

/** Web-chat style layout: narrow centred column, role labels, composer pinned at the bottom. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChatScreen(viewModel: ChatViewModel, onPickModel: () -> Unit) {
    var showSettings by remember { mutableStateOf(false) }
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    var input by remember { mutableStateOf("") }
    val listState = rememberLazyListState()
    val messages = viewModel.messages
    val lastLength = messages.lastOrNull()?.content?.length ?: 0
    val view = LocalView.current

    DisposableEffect(viewModel.generating) {
        view.keepScreenOn = viewModel.generating
        onDispose { view.keepScreenOn = false }
    }

    LaunchedEffect(messages.size, lastLength) {
        if (messages.isNotEmpty()) listState.scrollToItem(messages.size)
    }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .statusBarsPadding()
            .windowInsetsPadding(WindowInsets.displayCutout),
    ) {
        Column(Modifier.fillMaxSize()) {
            AppHeader(
                viewModel = viewModel,
                onNewChat = viewModel::newChat,
                onSettings = { showSettings = true },
            )

            Box(Modifier.weight(1f).fillMaxWidth()) {
                when {
                    viewModel.loading -> Centered { LoadingBlock(viewModel.loadingText) }
                    viewModel.modelName == null -> Centered { NoModelBlock(onPickModel, viewModel.error) }
                    messages.isEmpty() -> Centered { EmptyChat(onPickModel) }
                    else -> LazyColumn(
                        state = listState,
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 18.dp, vertical = 18.dp),
                        verticalArrangement = Arrangement.spacedBy(22.dp),
                    ) {
                        itemsIndexed(messages) { _, message -> MessageRow(message) }
                        item { Spacer(Modifier.height(1.dp)) }
                    }
                }

                viewModel.error?.let { message ->
                    Surface(
                        color = MaterialTheme.colorScheme.errorContainer,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.align(Alignment.TopCenter).padding(16.dp),
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                message,
                                modifier = Modifier.padding(start = 14.dp, top = 10.dp, bottom = 10.dp)
                                    .widthIn(max = 260.dp),
                                fontSize = 12.sp,
                                color = MaterialTheme.colorScheme.onErrorContainer,
                            )
                            TextButton(onClick = viewModel::dismissError) { Text("OK", fontSize = 12.sp) }
                        }
                    }
                }
            }

            if (viewModel.modelName != null) {
                Composer(
                    value = input,
                    onValueChange = { input = it },
                    busy = viewModel.generating,
                    onSend = {
                        if (input.isNotBlank()) {
                            viewModel.send(input)
                            input = ""
                        }
                    },
                    onStop = viewModel::stop,
                )
            }
        }
    }

    if (showSettings) {
        ModalBottomSheet(
            onDismissRequest = { showSettings = false },
            sheetState = sheetState,
            containerColor = MaterialTheme.colorScheme.surface,
        ) {
            SettingsSheet(viewModel, onPickModel) { showSettings = false }
        }
    }
}

@Composable
private fun AppHeader(viewModel: ChatViewModel, onNewChat: () -> Unit, onSettings: () -> Unit) {
    Column {
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("Ilyan", fontSize = 19.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.width(10.dp))

            Surface(
                color = MaterialTheme.colorScheme.surfaceVariant,
                shape = RoundedCornerShape(20.dp),
                onClick = onSettings,
            ) {
                Text(
                    text = (viewModel.modelName ?: "choose model") + "  ▾",
                    fontSize = 11.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                    maxLines = 1,
                )
            }

            Spacer(Modifier.weight(1f))

            if (viewModel.generating) {
                Text(
                    "${"%.1f".format(viewModel.tokensPerSecond)} tok/s",
                    fontSize = 11.sp,
                    color = MaterialTheme.colorScheme.secondary,
                )
                Spacer(Modifier.width(8.dp))
            }

            TextButton(onClick = onNewChat, enabled = viewModel.messages.isNotEmpty()) {
                Text("New", fontSize = 13.sp)
            }
            TextButton(onClick = onSettings) { Text("Settings", fontSize = 13.sp) }
        }
        Box(
            Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(MaterialTheme.colorScheme.outline)
        )
    }
}

@Composable
private fun MessageRow(message: ChatMessage) {
    val isUser = message.role == "user"
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .widthIn(max = 720.dp)
                .padding(horizontal = 2.dp),
        ) {
            Text(
                text = if (isUser) "You" else "Ilyan",
                fontSize = 11.sp,
                fontWeight = FontWeight.SemiBold,
                color = if (isUser) MaterialTheme.colorScheme.primary
                else MaterialTheme.colorScheme.secondary,
                modifier = Modifier.padding(bottom = 6.dp),
            )
            SelectionContainer {
                if (message.content.isEmpty() && !isUser) {
                    Text("…", fontSize = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                } else {
                    RichText(message.content)
                }
            }
        }
    }
}

/** Plain text plus ``` fenced code blocks rendered in a monospace panel. */
@Composable
private fun RichText(content: String) {
    val parts = remember(content) { content.split("```") }
    Column {
        parts.forEachIndexed { index, part ->
            if (index % 2 == 1) {
                val body = part.substringAfter('\n', part).trim()
                Surface(
                    color = Color(0xFF0A0D12),
                    shape = RoundedCornerShape(10.dp),
                    modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
                ) {
                    Text(
                        body,
                        fontFamily = FontFamily.Monospace,
                        fontSize = 11.5.sp,
                        lineHeight = 16.sp,
                        modifier = Modifier.horizontalScroll(rememberScrollState()).padding(11.dp),
                    )
                }
            } else if (part.isNotBlank()) {
                Text(part.trim(), fontSize = 15.sp, lineHeight = 22.sp)
            }
        }
    }
}

@Composable
private fun Composer(
    value: String,
    onValueChange: (String) -> Unit,
    busy: Boolean,
    onSend: () -> Unit,
    onStop: () -> Unit,
) {
    Box(
        modifier = Modifier.fillMaxWidth().navigationBarsPadding().imePadding(),
        contentAlignment = Alignment.Center,
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .widthIn(max = 860.dp)
                .padding(horizontal = 14.dp, vertical = 10.dp)
                .background(MaterialTheme.colorScheme.surfaceVariant, RoundedCornerShape(24.dp))
                .padding(start = 6.dp, end = 6.dp, top = 2.dp, bottom = 2.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            TextField(
                value = value,
                onValueChange = onValueChange,
                modifier = Modifier.weight(1f),
                placeholder = { Text("Send a message…", fontSize = 14.sp) },
                maxLines = 6,
                textStyle = MaterialTheme.typography.bodyMedium,
                colors = TextFieldDefaults.colors(
                    focusedContainerColor = Color.Transparent,
                    unfocusedContainerColor = Color.Transparent,
                    focusedIndicatorColor = Color.Transparent,
                    unfocusedIndicatorColor = Color.Transparent,
                ),
            )
            Spacer(Modifier.width(6.dp))
            Button(
                onClick = if (busy) onStop else onSend,
                enabled = busy || value.isNotBlank(),
                shape = CircleShape,
                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
                modifier = Modifier.padding(bottom = 6.dp, end = 2.dp),
            ) {
                Text(if (busy) "Stop" else "Send", fontSize = 13.sp)
            }
        }
    }
}

@Composable
private fun Centered(content: @Composable () -> Unit) {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { content() }
}

@Composable
private fun LoadingBlock(text: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        CircularProgressIndicator(strokeWidth = 2.dp)
        Spacer(Modifier.height(14.dp))
        Text(text, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun NoModelBlock(onPickModel: () -> Unit, error: String?) {
    Column(
        modifier = Modifier.fillMaxWidth().padding(28.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Ilyan", fontSize = 30.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(8.dp))
        Text(
            "A small offline assistant. Pick a GGUF file to start.",
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(22.dp))
        Button(onClick = onPickModel) { Text("Choose GGUF file") }
        Spacer(Modifier.height(14.dp))
        Text(
            "ilyan-q4.gguf is 259 MB and the fastest on a phone.",
            fontSize = 11.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        error?.let {
            Spacer(Modifier.height(10.dp))
            Text(it, fontSize = 12.sp, color = MaterialTheme.colorScheme.error)
        }
    }
}

@Composable
private fun EmptyChat(onPickModel: () -> Unit) {
    Column(
        modifier = Modifier.fillMaxWidth().padding(28.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("How can I help?", fontSize = 17.sp, fontWeight = FontWeight.Medium)
        Spacer(Modifier.height(10.dp))
        Text(
            "Try \"draw a red circle on canvas\"\nor \"who is the best actor in Malayalam?\"",
            fontSize = 12.sp,
            lineHeight = 18.sp,
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Spacer(Modifier.height(16.dp))
        TextButton(onClick = onPickModel) { Text("Change model", fontSize = 12.sp) }
    }
}

@Composable
private fun SettingsSheet(viewModel: ChatViewModel, onPickModel: () -> Unit, onClose: () -> Unit) {
    var temp by remember { mutableStateOf(viewModel.sampling.temperature) }
    var topP by remember { mutableStateOf(viewModel.sampling.topP) }
    var topK by remember { mutableStateOf(viewModel.sampling.topK.toFloat()) }
    var repeat by remember { mutableStateOf(viewModel.sampling.repeatPenalty) }
    var maxTokens by remember { mutableStateOf(viewModel.maxTokens.toFloat()) }
    var system by remember { mutableStateOf(viewModel.systemPrompt) }

    Column(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp).padding(bottom = 26.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Text("Settings", fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(8.dp))

        SliderRow("Temperature", temp, 0f, 1.5f) {
            temp = it; viewModel.updateSampling(viewModel.sampling.copy(temperature = it))
        }
        SliderRow("Top-p", topP, 0.1f, 1f) {
            topP = it; viewModel.updateSampling(viewModel.sampling.copy(topP = it))
        }
        SliderRow("Top-k", topK, 0f, 100f, decimals = 0) {
            topK = it; viewModel.updateSampling(viewModel.sampling.copy(topK = it.toInt()))
        }
        SliderRow("Repeat penalty", repeat, 1f, 1.5f) {
            repeat = it; viewModel.updateSampling(viewModel.sampling.copy(repeatPenalty = it))
        }
        SliderRow("Max reply tokens", maxTokens, 128f, 2048f, decimals = 0) {
            maxTokens = it; viewModel.updateMaxTokens(it.toInt())
        }

        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Context", fontSize = 13.sp, modifier = Modifier.width(110.dp))
            listOf(1024, 2048, 4096).forEach { size ->
                TextButton(onClick = { viewModel.updateContextSize(size) }) {
                    Text(
                        "$size",
                        fontSize = 12.sp,
                        fontWeight = if (viewModel.contextSize == size) FontWeight.Bold else FontWeight.Normal,
                    )
                }
            }
        }

        OutlinedTextField(
            value = system,
            onValueChange = { system = it; viewModel.updateSystemPrompt(it) },
            label = { Text("System prompt") },
            minLines = 2,
            maxLines = 4,
            modifier = Modifier.fillMaxWidth(),
        )

        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { onPickModel(); onClose() }) { Text("Load another GGUF") }
            TextButton(onClick = { viewModel.unload(); onClose() }) { Text("Unload") }
        }

        viewModel.backend.takeIf { it.isNotBlank() }?.let {
            Spacer(Modifier.height(8.dp))
            Text(it, fontSize = 10.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3)
        }
    }
}

@Composable
private fun SliderRow(
    label: String,
    value: Float,
    from: Float,
    to: Float,
    decimals: Int = 2,
    onChange: (Float) -> Unit,
) {
    Column(Modifier.fillMaxWidth()) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(label, fontSize = 13.sp)
            Text(
                if (decimals == 0) value.toInt().toString() else "%.2f".format(value),
                fontSize = 12.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        Slider(value = value, onValueChange = onChange, valueRange = from..to)
    }
}
