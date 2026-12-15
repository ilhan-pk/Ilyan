package com.ilyan.chat

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.ilyan.llama.ChatMessage
import com.ilyan.llama.Sampling

class MainActivity : ComponentActivity() {
    private val viewModel: ChatViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        setContent {
            IlyanTheme {
                val picker = androidx.activity.compose.rememberLauncherForActivityResult(
                    ActivityResultContracts.OpenDocument()
                ) { uri -> uri?.let(viewModel::pickModel) }

                ChatScreen(
                    viewModel = viewModel,
                    onPickModel = { picker.launch(arrayOf("*/*")) },
                )
            }
        }
    }
}

private val IlyanColors = darkColorScheme(
    primary = Color(0xFF8B9DFF),
    onPrimary = Color(0xFF0B1020),
    primaryContainer = Color(0xFF2A3566),
    onPrimaryContainer = Color(0xFFE3E7FF),
    secondary = Color(0xFF9FD3C7),
    background = Color(0xFF0D1017),
    onBackground = Color(0xFFE6E8EF),
    surface = Color(0xFF141926),
    onSurface = Color(0xFFE6E8EF),
    surfaceVariant = Color(0xFF1D2435),
    onSurfaceVariant = Color(0xFFC3C9DB),
)

@Composable
fun IlyanTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = IlyanColors, content = content)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChatScreen(viewModel: ChatViewModel, onPickModel: () -> Unit) {
    var showSettings by remember { mutableStateOf(false) }
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    var input by remember { mutableStateOf("") }
    val listState = rememberLazyListState()

    val messages = viewModel.messages
    val lastLength = messages.lastOrNull()?.content?.length ?: 0

    LaunchedEffect(messages.size, lastLength) {
        if (messages.isNotEmpty()) {
            listState.scrollToItem(messages.lastIndex)
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("Ilyan", fontWeight = FontWeight.SemiBold)
                        Text(
                            text = when {
                                viewModel.loading -> viewModel.loadingText
                                viewModel.modelName == null -> "no model loaded"
                                viewModel.generating ->
                                    "generating · ${"%.1f".format(viewModel.tokensPerSecond)} tok/s"
                                viewModel.lastTokenCount > 0 ->
                                    "${viewModel.modelName} · ${"%.1f".format(viewModel.tokensPerSecond)} tok/s"
                                else -> viewModel.modelName ?: ""
                            },
                            fontSize = 11.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            maxLines = 1,
                        )
                    }
                },
                actions = {
                    TextButton(onClick = viewModel::newChat, enabled = messages.isNotEmpty()) {
                        Text("New")
                    }
                    TextButton(onClick = { showSettings = true }) { Text("Settings") }
                },
            )
        },
        bottomBar = {
            if (viewModel.modelName != null) {
                InputBar(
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
        },
    ) { padding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .background(MaterialTheme.colorScheme.background)
        ) {
            when {
                viewModel.loading -> LoadingState(viewModel.loadingText)
                viewModel.modelName == null -> EmptyState(onPickModel, viewModel.error)
                messages.isEmpty() -> EmptyChat(onPickModel)
                else -> LazyColumn(
                    state = listState,
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    itemsIndexed(messages) { _, message ->
                        MessageBubble(message)
                    }
                }
            }

            viewModel.error?.let { message ->
                Surface(
                    color = MaterialTheme.colorScheme.errorContainer,
                    modifier = Modifier.align(Alignment.TopCenter).padding(12.dp),
                    shape = RoundedCornerShape(10.dp),
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            message,
                            modifier = Modifier.padding(12.dp).widthIn(max = 280.dp),
                            fontSize = 13.sp,
                            color = MaterialTheme.colorScheme.onErrorContainer,
                        )
                        TextButton(onClick = viewModel::dismissError) { Text("OK") }
                    }
                }
            }
        }
    }

    if (showSettings) {
        ModalBottomSheet(onDismissRequest = { showSettings = false }, sheetState = sheetState) {
            SettingsSheet(viewModel = viewModel, onPickModel = onPickModel, onClose = { showSettings = false })
        }
    }
}

@Composable
private fun LoadingState(text: String) {
    Column(
        modifier = Modifier.fillMaxSize(),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        CircularProgressIndicator()
        Spacer(Modifier.height(14.dp))
        Text(text, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun EmptyState(onPickModel: () -> Unit, error: String?) {
    Column(
        modifier = Modifier.fillMaxSize().padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Ilyan", fontSize = 30.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(6.dp))
        Text(
            "A small offline assistant. Pick a GGUF file to start.",
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Spacer(Modifier.height(20.dp))
        Button(onClick = onPickModel) { Text("Choose GGUF file") }
        Spacer(Modifier.height(16.dp))
        Text(
            "ilyan-q4.gguf is 259 MB and runs fastest on a phone.",
            fontSize = 12.sp,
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
        modifier = Modifier.fillMaxSize().padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Ask anything", fontWeight = FontWeight.Medium)
        Spacer(Modifier.height(6.dp))
        Text(
            "Try \"draw a red circle on canvas\" or \"who is the best actor in Malayalam\".",
            fontSize = 12.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Spacer(Modifier.height(14.dp))
        TextButton(onClick = onPickModel) { Text("Change model") }
    }
}

@Composable
private fun MessageBubble(message: ChatMessage) {
    val isUser = message.role == "user"
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start,
    ) {
        Surface(
            color = if (isUser) MaterialTheme.colorScheme.primaryContainer
            else MaterialTheme.colorScheme.surfaceVariant,
            shape = RoundedCornerShape(
                topStart = 14.dp,
                topEnd = 14.dp,
                bottomStart = if (isUser) 14.dp else 4.dp,
                bottomEnd = if (isUser) 4.dp else 14.dp,
            ),
            modifier = Modifier.widthIn(max = 330.dp),
        ) {
            SelectionContainer {
                Column(modifier = Modifier.padding(11.dp)) {
                    if (message.content.isEmpty() && !isUser) {
                        Text("…", fontSize = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else {
                        RichText(message.content)
                    }
                }
            }
        }
    }
}

/** Renders plain text plus ``` fenced code blocks in a monospace surface. */
@Composable
private fun RichText(content: String) {
    val parts = remember(content) { content.split("```") }
    Column {
        parts.forEachIndexed { index, part ->
            val isCode = index % 2 == 1
            when {
                isCode -> {
                    val body = part.substringAfter('\n', part).trim()
                    Surface(
                        color = Color(0xFF0A0E16),
                        shape = RoundedCornerShape(8.dp),
                        modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                    ) {
                        Text(
                            body,
                            fontFamily = FontFamily.Monospace,
                            fontSize = 11.sp,
                            modifier = Modifier
                                .horizontalScroll(rememberScrollState())
                                .padding(9.dp),
                        )
                    }
                }
                part.isNotBlank() -> Text(part.trim(), fontSize = 15.sp)
            }
        }
    }
}

@Composable
private fun InputBar(
    value: String,
    onValueChange: (String) -> Unit,
    busy: Boolean,
    onSend: () -> Unit,
    onStop: () -> Unit,
) {
    Surface(color = MaterialTheme.colorScheme.surface, tonalElevation = 3.dp) {
        Row(
            modifier = Modifier.fillMaxWidth().imePadding().padding(10.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            OutlinedTextField(
                value = value,
                onValueChange = onValueChange,
                modifier = Modifier.weight(1f),
                placeholder = { Text("Message Ilyan", fontSize = 14.sp) },
                maxLines = 5,
                textStyle = MaterialTheme.typography.bodyMedium,
            )
            Spacer(Modifier.width(8.dp))
            Button(onClick = if (busy) onStop else onSend, enabled = busy || value.isNotBlank()) {
                Text(if (busy) "Stop" else "Send")
            }
        }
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
        modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp).padding(bottom = 24.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text("Settings", fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(6.dp))

        SliderRow("Temperature", temp, 0f, 1.5f) { temp = it; viewModel.updateSampling(viewModel.sampling.copy(temperature = it)) }
        SliderRow("Top-p", topP, 0.1f, 1f) { topP = it; viewModel.updateSampling(viewModel.sampling.copy(topP = it)) }
        SliderRow("Top-k", topK, 0f, 100f, decimals = 0) {
            topK = it
            viewModel.updateSampling(viewModel.sampling.copy(topK = it.toInt()))
        }
        SliderRow("Repeat penalty", repeat, 1f, 1.5f) {
            repeat = it
            viewModel.updateSampling(viewModel.sampling.copy(repeatPenalty = it))
        }
        SliderRow("Max reply tokens", maxTokens, 128f, 2048f, decimals = 0) {
            maxTokens = it
            viewModel.updateMaxTokens(it.toInt())
        }

        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Context", fontSize = 13.sp, modifier = Modifier.width(120.dp))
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

        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { onPickModel(); onClose() }) { Text("Load another GGUF") }
            TextButton(onClick = { viewModel.unload(); onClose() }) { Text("Unload") }
        }

        viewModel.backend.takeIf { it.isNotBlank() }?.let {
            Spacer(Modifier.height(6.dp))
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
    Column(modifier = Modifier.fillMaxWidth()) {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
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
