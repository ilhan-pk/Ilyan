package com.ilyan.chat

import android.os.Bundle
import android.text.format.DateUtils
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TextField
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.material3.rememberDrawerState
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import com.ilyan.llama.ChatMessage
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val viewModel: ChatViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        // Full screen: draw behind the system bars and hide them.
        WindowCompat.setDecorFitsSystemWindows(window, false)
        hideSystemBars()

        setContent {
            IlyanTheme(darkTheme = viewModel.themeDark) {
                val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
                    uri?.let(viewModel::pickModel)
                }
                IlyanApp(viewModel = viewModel, onPickModel = { picker.launch(arrayOf("*/*")) })
            }
        }
    }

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

// ------------------------------------------------------------------ app shell

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun IlyanApp(viewModel: ChatViewModel, onPickModel: () -> Unit) {
    val palette = LocalIlyanPalette.current
    val drawerState = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()
    val clipboard = LocalClipboardManager.current

    var showSettings by remember { mutableStateOf(false) }
    var input by remember { mutableStateOf("") }
    var copiedIndex by remember { mutableStateOf(-1) }

    val messages = viewModel.messages
    val listState = rememberLazyListState()
    val lastLength = messages.lastOrNull()?.content?.length ?: 0
    val view = LocalView.current

    DisposableEffect(viewModel.generating) {
        view.keepScreenOn = viewModel.generating
        onDispose { view.keepScreenOn = false }
    }

    LaunchedEffect(messages.size, lastLength) {
        if (messages.isNotEmpty()) listState.scrollToItem(messages.size)
    }

    LaunchedEffect(copiedIndex) {
        if (copiedIndex >= 0) {
            delay(1400)
            copiedIndex = -1
        }
    }

    ModalNavigationDrawer(
        drawerState = drawerState,
        gesturesEnabled = drawerState.isOpen,
        scrimColor = Color.Black.copy(alpha = 0.18f),
        drawerContent = {
            ModalDrawerSheet(
                modifier = Modifier.width(312.dp),
                drawerShape = RoundedCornerShape(topEnd = 30.dp, bottomEnd = 30.dp),
                drawerContainerColor = palette.glassStrong,
                drawerContentColor = MaterialTheme.colorScheme.onSurface,
                windowInsets = WindowInsets(0, 0, 0, 0),
            ) {
                DrawerContent(
                    sessions = viewModel.sessions,
                    activeId = viewModel.activeId,
                    modelName = viewModel.modelName,
                    themeDark = viewModel.themeDark,
                    palette = palette,
                    onNewChat = {
                        viewModel.newChat()
                        scope.launch { drawerState.close() }
                    },
                    onOpen = { id ->
                        viewModel.openSession(id)
                        scope.launch { drawerState.close() }
                    },
                    onDelete = viewModel::deleteSession,
                    onPickModel = {
                        scope.launch { drawerState.close() }
                        onPickModel()
                    },
                    onSettings = {
                        scope.launch { drawerState.close() }
                        showSettings = true
                    },
                    onToggleTheme = viewModel::toggleTheme,
                )
            }
        },
    ) {
        Box(
            Modifier
                .fillMaxSize()
                .background(Brush.verticalGradient(listOf(palette.backdropTop, palette.backdropBottom))),
        ) {
            AuroraBackground(palette)

            Column(
                Modifier
                    .fillMaxSize()
                    .statusBarsPadding()
                    .windowInsetsPadding(WindowInsets.displayCutout),
            ) {
                TopBar(
                    modelName = viewModel.modelName,
                    generating = viewModel.generating,
                    themeDark = viewModel.themeDark,
                    palette = palette,
                    onMenu = { scope.launch { drawerState.open() } },
                    onNewChat = viewModel::newChat,
                    onToggleTheme = viewModel::toggleTheme,
                    onSettings = { showSettings = true },
                )

                Box(Modifier.weight(1f).fillMaxWidth()) {
                    when {
                        viewModel.loading -> LoadingView(viewModel.loadingText, palette)
                        messages.isEmpty() -> Welcome(
                            modelName = viewModel.modelName,
                            palette = palette,
                            onPickModel = onPickModel,
                            onSuggestion = { input = it },
                        )
                        else -> MessageList(
                            messages = messages,
                            listState = listState,
                            generating = viewModel.generating,
                            copiedIndex = copiedIndex,
                            palette = palette,
                            onCopy = { index, text ->
                                clipboard.setText(AnnotatedString(text))
                                copiedIndex = index
                            },
                            onRetry = viewModel::regenerate,
                        )
                    }

                    AnimatedVisibility(
                        visible = viewModel.error != null,
                        enter = fadeIn(),
                        exit = fadeOut(),
                        modifier = Modifier.align(Alignment.TopCenter),
                    ) {
                        viewModel.error?.let { ErrorBanner(it, viewModel::dismissError, palette) }
                    }
                }

                if (viewModel.modelName != null) {
                    Composer(
                        value = input,
                        onValueChange = { input = it },
                        busy = viewModel.generating,
                        speed = viewModel.tokensPerSecond,
                        palette = palette,
                        onSend = {
                            if (input.isNotBlank()) {
                                viewModel.send(input)
                                input = ""
                            }
                        },
                        onStop = viewModel::stop,
                        onPickModel = onPickModel,
                    )
                } else if (messages.isNotEmpty()) {
                    Box(Modifier.fillMaxWidth().padding(14.dp), contentAlignment = Alignment.Center) {
                        PrimaryButton("Load a GGUF model to continue", onPickModel, palette)
                    }
                }
            }
        }
    }

    if (showSettings) {
        SettingsSheet(viewModel, onPickModel) { showSettings = false }
    }
}

// ------------------------------------------------------------------ background

@Composable
private fun AuroraBackground(palette: IlyanPalette) {
    val transition = rememberInfiniteTransition(label = "aurora")
    val phase by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(26000, easing = LinearEasing), RepeatMode.Reverse),
        label = "phase",
    )

    Canvas(Modifier.fillMaxSize()) {
        val w = size.width
        val h = size.height
        val base = if (palette.dark) 1f else 0.62f

        fun spot(cx: Float, cy: Float, radius: Float, colour: Color, alpha: Float) {
            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(colour.copy(alpha = alpha * base), Color.Transparent),
                    center = Offset(cx, cy),
                    radius = radius,
                ),
                radius = radius,
                center = Offset(cx, cy),
            )
        }

        spot(w * (0.10f + 0.09f * phase), h * 0.06f, w * 0.8f, palette.glowA, 0.30f)
        spot(w * (0.94f - 0.10f * phase), h * 0.32f, w * 0.7f, palette.glowB, 0.24f)
        spot(w * 0.5f, h * (0.99f - 0.06f * phase), w * 0.9f, palette.glowA, 0.14f)
    }
}

// ------------------------------------------------------------------ top bar

@Composable
private fun TopBar(
    modelName: String?,
    generating: Boolean,
    themeDark: Boolean,
    palette: IlyanPalette,
    onMenu: () -> Unit,
    onNewChat: () -> Unit,
    onToggleTheme: () -> Unit,
    onSettings: () -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RoundButton(Icons.Filled.Menu, "Open chats", onMenu, palette)
        Spacer(Modifier.width(10.dp))

        Column(Modifier.weight(1f)) {
            Text("Ilyan", fontSize = 17.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.2.sp)
            Row(verticalAlignment = Alignment.CenterVertically) {
                StatusDot(ready = modelName != null, busy = generating)
                Spacer(Modifier.width(5.dp))
                Text(
                    modelName ?: "no model loaded",
                    fontSize = 10.5.sp,
                    color = palette.muted,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }

        HeaderPill(if (themeDark) "☀" else "☾", onToggleTheme, palette)
        Spacer(Modifier.width(6.dp))
        RoundButton(Icons.Filled.Settings, "Settings", onSettings, palette)
        Spacer(Modifier.width(2.dp))
        RoundButton(Icons.Filled.Add, "New chat", onNewChat, palette)
    }
}

@Composable
private fun RoundButton(icon: ImageVector, label: String, onClick: () -> Unit, palette: IlyanPalette) {
    Box(
        modifier = Modifier
            .size(38.dp)
            .clip(CircleShape)
            .background(palette.glass)
            .border(1.dp, palette.border, CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, contentDescription = label, tint = palette.muted, modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun HeaderPill(text: String, onClick: () -> Unit, palette: IlyanPalette) {
    val shape = RoundedCornerShape(50)
    Box(
        modifier = Modifier
            .clip(shape)
            .background(palette.glass)
            .border(1.dp, palette.border, shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 7.dp),
    ) {
        Text(text, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurface)
    }
}

@Composable
private fun StatusDot(ready: Boolean, busy: Boolean) {
    val colour = when {
        busy -> Color(0xFFFF9F0A)
        ready -> Color(0xFF34C759)
        else -> Color(0xFF8E8E93)
    }
    Box(Modifier.size(7.dp).clip(CircleShape).background(colour))
}

// ------------------------------------------------------------------ drawer

@Composable
private fun DrawerContent(
    sessions: List<ChatSession>,
    activeId: String,
    modelName: String?,
    themeDark: Boolean,
    palette: IlyanPalette,
    onNewChat: () -> Unit,
    onOpen: (String) -> Unit,
    onDelete: (String) -> Unit,
    onPickModel: () -> Unit,
    onSettings: () -> Unit,
    onToggleTheme: () -> Unit,
) {
    Column(
        Modifier
            .fillMaxSize()
            .windowInsetsPadding(WindowInsets.displayCutout)
            .padding(horizontal = 14.dp),
    ) {
        Spacer(Modifier.height(18.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            AppMark(36.dp)
            Spacer(Modifier.width(10.dp))
            Column {
                Text("Ilyan", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                Text("offline assistant", fontSize = 10.sp, color = palette.muted)
            }
        }

        Spacer(Modifier.height(18.dp))
        Button(
            onClick = onNewChat,
            modifier = Modifier.fillMaxWidth().height(48.dp),
            shape = RoundedCornerShape(16.dp),
            colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = Color.White),
            elevation = ButtonDefaults.buttonElevation(defaultElevation = 0.dp, pressedElevation = 0.dp),
        ) {
            Icon(Icons.Filled.Add, contentDescription = null, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
            Text("New chat", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        }

        Spacer(Modifier.height(22.dp))
        Text(
            "RECENT CHATS",
            fontSize = 10.sp,
            fontWeight = FontWeight.SemiBold,
            letterSpacing = 1.4.sp,
            color = palette.muted,
            modifier = Modifier.padding(horizontal = 8.dp),
        )
        Spacer(Modifier.height(8.dp))

        LazyColumn(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            if (sessions.isEmpty()) {
                item {
                    Text(
                        "Your conversations will appear here.",
                        fontSize = 12.sp,
                        color = palette.muted,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 6.dp),
                    )
                }
            }
            items(sessions, key = { it.id }) { session ->
                SessionRow(
                    session = session,
                    active = session.id == activeId,
                    palette = palette,
                    onClick = { onOpen(session.id) },
                    onDelete = { onDelete(session.id) },
                )
            }
        }

        Box(Modifier.fillMaxWidth().height(1.dp).background(palette.border))
        Spacer(Modifier.height(6.dp))

        FooterRow("Model", modelName ?: "choose", onClick = onPickModel, palette = palette)
        FooterRow("Settings", null, onClick = onSettings, palette = palette)
        FooterRow("Appearance", if (themeDark) "Dark" else "Light", onClick = onToggleTheme, palette = palette)

        Spacer(Modifier.height(6.dp))
        Text(
            "Ilyan runs entirely on this device.",
            fontSize = 9.5.sp,
            color = palette.muted,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
        )
    }
}

@Composable
private fun SessionRow(
    session: ChatSession,
    active: Boolean,
    palette: IlyanPalette,
    onClick: () -> Unit,
    onDelete: () -> Unit,
) {
    val shape = RoundedCornerShape(14.dp)
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .background(if (active) palette.accent.copy(alpha = if (palette.dark) 0.18f else 0.10f) else Color.Transparent)
            .clickable(onClick = onClick)
            .padding(start = 12.dp, end = 2.dp, top = 9.dp, bottom = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(7.dp)
                .clip(CircleShape)
                .background(palette.accent.copy(alpha = if (active) 1f else 0.35f)),
        )
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(
                session.title,
                fontSize = 13.sp,
                fontWeight = FontWeight.Medium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                color = MaterialTheme.colorScheme.onSurface,
            )
            Text(
                DateUtils.getRelativeTimeSpanString(session.updatedAt).toString(),
                fontSize = 10.sp,
                color = palette.muted,
            )
        }
        IconButton(onClick = onDelete, modifier = Modifier.size(30.dp)) {
            Icon(Icons.Filled.Delete, contentDescription = "Delete chat", tint = palette.muted, modifier = Modifier.size(15.dp))
        }
    }
}

@Composable
private fun FooterRow(label: String, value: String?, palette: IlyanPalette, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, fontSize = 13.sp, fontWeight = FontWeight.Medium, color = MaterialTheme.colorScheme.onSurface)
        Spacer(Modifier.weight(1f))
        Text(
            value ?: "›",
            fontSize = 11.sp,
            color = palette.muted,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.widthIn(max = 150.dp),
        )
    }
}

// ------------------------------------------------------------------ welcome

@Composable
private fun Welcome(
    modelName: String?,
    palette: IlyanPalette,
    onPickModel: () -> Unit,
    onSuggestion: (String) -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 18.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Spacer(Modifier.height(38.dp))
        AppMark(76.dp)
        Spacer(Modifier.height(22.dp))

        Text(
            text = "Hello, I'm Ilyan",
            style = TextStyle(
                brush = Brush.linearGradient(listOf(palette.accent, palette.accentAlt)),
                fontSize = 34.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = (-0.6f).sp,
            ),
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(8.dp))
        Text(
            "A private assistant that runs entirely on your phone.",
            fontSize = 13.5.sp,
            lineHeight = 19.sp,
            color = palette.muted,
            textAlign = TextAlign.Center,
        )

        Spacer(Modifier.height(30.dp))
        Text(
            "ASK ME ANYTHING",
            fontSize = 10.sp,
            fontWeight = FontWeight.SemiBold,
            letterSpacing = 1.6.sp,
            color = palette.muted,
        )
        Spacer(Modifier.height(12.dp))

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SuggestionCard(
                modifier = Modifier.weight(1f),
                glyph = "◐",
                title = "Design a page",
                subtitle = "A dark landing page for a coffee shop",
                palette = palette,
                onClick = { onSuggestion("Design a dark landing page for a coffee shop") },
            )
            SuggestionCard(
                modifier = Modifier.weight(1f),
                glyph = "✦",
                title = "Draw on canvas",
                subtitle = "A red circle with a soft glow",
                palette = palette,
                onClick = { onSuggestion("Draw a red circle on a canvas") },
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SuggestionCard(
                modifier = Modifier.weight(1f),
                glyph = "അ",
                title = "Learn Malayalam",
                subtitle = "Greetings, numbers and useful phrases",
                palette = palette,
                onClick = { onSuggestion("Teach me some Malayalam greetings") },
            )
            SuggestionCard(
                modifier = Modifier.weight(1f),
                glyph = "✍",
                title = "Write a story",
                subtitle = "A short story about a robot on a beach",
                palette = palette,
                onClick = { onSuggestion("Write a short story about a robot on a beach") },
            )
        }

        if (modelName == null) {
            Spacer(Modifier.height(26.dp))
            PrimaryButton("Choose a GGUF model", onPickModel, palette)
            Spacer(Modifier.height(8.dp))
            Text(
                "Pick ilyan-q4.gguf for the fastest chat on a phone.",
                fontSize = 10.5.sp,
                color = palette.muted,
                textAlign = TextAlign.Center,
            )
        } else {
            Spacer(Modifier.height(20.dp))
            Text(
                modelName,
                fontSize = 10.5.sp,
                color = palette.muted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Spacer(Modifier.height(36.dp))
    }
}

@Composable
private fun SuggestionCard(
    modifier: Modifier,
    glyph: String,
    title: String,
    subtitle: String,
    palette: IlyanPalette,
    onClick: () -> Unit,
) {
    val shape = RoundedCornerShape(20.dp)
    Column(
        modifier = modifier
            .height(118.dp)
            .shadow(if (palette.dark) 0.dp else 10.dp, shape, spotColor = palette.accent.copy(alpha = 0.10f))
            .clip(shape)
            .background(palette.glass)
            .border(1.dp, palette.border, shape)
            .clickable(onClick = onClick)
            .padding(13.dp),
    ) {
        Box(
            Modifier
                .size(30.dp)
                .clip(RoundedCornerShape(10.dp))
                .background(palette.accent.copy(alpha = 0.12f)),
            contentAlignment = Alignment.Center,
        ) {
            Text(glyph, fontSize = 14.sp, color = palette.accent, fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.weight(1f))
        Text(
            title,
            fontSize = 13.sp,
            fontWeight = FontWeight.SemiBold,
            color = MaterialTheme.colorScheme.onSurface,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Spacer(Modifier.height(2.dp))
        Text(
            subtitle,
            fontSize = 10.sp,
            lineHeight = 13.sp,
            color = palette.muted,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun PrimaryButton(text: String, onClick: () -> Unit, palette: IlyanPalette) {
    Button(
        onClick = onClick,
        shape = RoundedCornerShape(18.dp),
        colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = Color.White),
        elevation = ButtonDefaults.buttonElevation(defaultElevation = 0.dp, pressedElevation = 0.dp),
        contentPadding = PaddingValues(horizontal = 24.dp, vertical = 12.dp),
    ) {
        Text(text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun AppMark(size: Dp) {
    val palette = LocalIlyanPalette.current
    val shape = RoundedCornerShape(size * 0.28f)
    Box(
        modifier = Modifier
            .size(size)
            .shadow(if (palette.dark) 0.dp else 18.dp, shape, spotColor = palette.accent.copy(alpha = 0.35f))
            .clip(shape)
            .background(Brush.linearGradient(listOf(palette.accent, palette.accentAlt)))
            .border(1.dp, Color.White.copy(alpha = 0.35f), shape),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            "✦",
            color = Color.White,
            fontSize = with(LocalDensity.current) { (size * 0.42f).toSp() },
        )
    }
}

// ------------------------------------------------------------------ messages

@Composable
private fun MessageList(
    messages: List<ChatMessage>,
    listState: LazyListState,
    generating: Boolean,
    copiedIndex: Int,
    palette: IlyanPalette,
    onCopy: (Int, String) -> Unit,
    onRetry: () -> Unit,
) {
    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
    ) {
        itemsIndexed(messages) { index, message ->
            MessageItem(
                message = message,
                isLast = index == messages.lastIndex,
                generating = generating,
                copied = copiedIndex == index,
                palette = palette,
                onCopy = { onCopy(index, it) },
                onRetry = onRetry,
            )
        }
        item { Spacer(Modifier.height(2.dp)) }
    }
}

@Composable
private fun MessageItem(
    message: ChatMessage,
    isLast: Boolean,
    generating: Boolean,
    copied: Boolean,
    palette: IlyanPalette,
    onCopy: (String) -> Unit,
    onRetry: () -> Unit,
) {
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
        if (message.role == "user") {
            Row(
                modifier = Modifier.widthIn(max = 760.dp).fillMaxWidth(),
                horizontalArrangement = Arrangement.End,
            ) {
                val shape = RoundedCornerShape(20.dp, 20.dp, 6.dp, 20.dp)
                Box(
                    Modifier
                        .widthIn(max = 320.dp)
                        .shadow(if (palette.dark) 0.dp else 6.dp, shape, spotColor = palette.accent.copy(alpha = 0.30f))
                        .clip(shape)
                        .background(Brush.linearGradient(listOf(palette.bubbleStart, palette.bubbleEnd)))
                        .padding(horizontal = 15.dp, vertical = 11.dp),
                ) {
                    SelectionContainer {
                        Text(
                            message.content,
                            color = palette.bubbleText,
                            fontSize = 15.sp,
                            lineHeight = 21.sp,
                        )
                    }
                }
            }
        } else {
            Row(
                modifier = Modifier.widthIn(max = 760.dp).fillMaxWidth(),
                verticalAlignment = Alignment.Top,
            ) {
                AssistantAvatar(animated = isLast && generating)
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Ilyan", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = palette.accent)
                        if (isLast && generating) {
                            Spacer(Modifier.width(8.dp))
                            TypingDots(palette)
                        }
                    }
                    Spacer(Modifier.height(6.dp))

                    if (message.content.isEmpty() && generating) {
                        Text("Thinking…", fontSize = 13.sp, color = palette.muted)
                    } else {
                        SelectionContainer {
                            RichText(message.content, palette)
                        }
                    }

                    if (!generating && message.content.isNotBlank()) {
                        Row(Modifier.padding(top = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                            MessageAction(if (copied) "Copied" else "Copy", palette) { onCopy(message.content) }
                            if (isLast) {
                                Spacer(Modifier.width(2.dp))
                                MessageAction("Retry", palette, onRetry)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AssistantAvatar(animated: Boolean) {
    val palette = LocalIlyanPalette.current
    val transition = rememberInfiniteTransition(label = "avatar")
    val pulse by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(2400), RepeatMode.Reverse),
        label = "pulse",
    )
    val scale = if (animated) 1f + 0.06f * pulse else 1f

    Box(
        modifier = Modifier
            .size(30.dp)
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .clip(CircleShape)
            .background(Brush.linearGradient(listOf(palette.accent, palette.accentAlt)))
            .border(1.dp, Color.White.copy(alpha = 0.45f), CircleShape),
        contentAlignment = Alignment.Center,
    ) {
        Text("✦", color = Color.White, fontSize = 12.sp)
    }
}

@Composable
private fun TypingDots(palette: IlyanPalette) {
    val transition = rememberInfiniteTransition(label = "typing")
    Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
        repeat(3) { index ->
            val alpha by transition.animateFloat(
                initialValue = 0.25f,
                targetValue = 1f,
                animationSpec = infiniteRepeatable(tween(620, delayMillis = index * 120), RepeatMode.Reverse),
                label = "dot$index",
            )
            Box(Modifier.size(4.dp).clip(CircleShape).background(palette.accent.copy(alpha = alpha)))
        }
    }
}

@Composable
private fun MessageAction(label: String, palette: IlyanPalette, onClick: () -> Unit) {
    TextButton(
        onClick = onClick,
        contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp),
    ) {
        Text(label, fontSize = 10.5.sp, color = palette.muted)
    }
}

@Composable
private fun RichText(content: String, palette: IlyanPalette) {
    val parts = remember(content) { content.split("```") }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        parts.forEachIndexed { index, part ->
            if (index % 2 == 1) {
                val body = part.substringAfter('\n', part).trim()
                Surface(
                    color = palette.codeBackground,
                    shape = RoundedCornerShape(14.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, palette.border),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(
                        body,
                        fontFamily = FontFamily.Monospace,
                        fontSize = 11.5.sp,
                        lineHeight = 16.sp,
                        color = MaterialTheme.colorScheme.onSurface,
                        modifier = Modifier.horizontalScroll(rememberScrollState()).padding(12.dp),
                    )
                }
            } else if (part.isNotBlank()) {
                Text(
                    part.trim(),
                    fontSize = 15.sp,
                    lineHeight = 23.sp,
                    color = MaterialTheme.colorScheme.onSurface,
                )
            }
        }
    }
}

// ------------------------------------------------------------------ composer

@Composable
private fun Composer(
    value: String,
    onValueChange: (String) -> Unit,
    busy: Boolean,
    speed: Double,
    palette: IlyanPalette,
    onSend: () -> Unit,
    onStop: () -> Unit,
    onPickModel: () -> Unit,
) {
    Column(
        modifier = Modifier.fillMaxWidth().imePadding().navigationBarsPadding(),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        val shape = RoundedCornerShape(26.dp)
        Row(
            modifier = Modifier
                .widthIn(max = 860.dp)
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 8.dp)
                .shadow(if (palette.dark) 0.dp else 12.dp, shape, spotColor = palette.accent.copy(alpha = 0.16f))
                .clip(shape)
                .background(palette.glass)
                .border(1.dp, if (busy) palette.accent.copy(alpha = 0.45f) else palette.border, shape)
                .padding(start = 4.dp, end = 4.dp, top = 3.dp, bottom = 3.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            Box(
                modifier = Modifier
                    .size(40.dp)
                    .clip(CircleShape)
                    .clickable(onClick = onPickModel),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Filled.Add, contentDescription = "Choose model", tint = palette.muted, modifier = Modifier.size(20.dp))
            }

            TextField(
                value = value,
                onValueChange = onValueChange,
                modifier = Modifier.weight(1f),
                placeholder = { Text("Message Ilyan…", fontSize = 14.5.sp, color = palette.muted) },
                maxLines = 6,
                textStyle = MaterialTheme.typography.bodyLarge.copy(fontSize = 15.sp),
                colors = TextFieldDefaults.colors(
                    focusedContainerColor = Color.Transparent,
                    unfocusedContainerColor = Color.Transparent,
                    focusedIndicatorColor = Color.Transparent,
                    unfocusedIndicatorColor = Color.Transparent,
                    cursorColor = palette.accent,
                ),
            )

            Box(Modifier.size(40.dp), contentAlignment = Alignment.Center) {
                if (busy) {
                    StopButton(palette, onStop)
                } else {
                    SendButton(enabled = value.isNotBlank(), palette = palette, onClick = onSend)
                }
            }
        }

        Text(
            text = if (busy) "${"%.1f".format(speed)} tok/s · Ilyan can make mistakes"
            else "Ilyan runs offline · answers can be wrong",
            fontSize = 9.5.sp,
            color = palette.muted,
            modifier = Modifier.padding(bottom = 6.dp),
        )
    }
}

@Composable
private fun SendButton(enabled: Boolean, palette: IlyanPalette, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .size(36.dp)
            .clip(CircleShape)
            .background(
                if (enabled) Brush.linearGradient(listOf(palette.accent, palette.accentAlt))
                else SolidColor(palette.glassStrong)
            )
            .clickable(enabled = enabled, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(
            Icons.Filled.Send,
            contentDescription = "Send",
            tint = if (enabled) Color.White else palette.muted,
            modifier = Modifier.size(17.dp),
        )
    }
}

@Composable
private fun StopButton(palette: IlyanPalette, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .size(36.dp)
            .clip(CircleShape)
            .background(palette.glassStrong)
            .border(1.dp, palette.accent.copy(alpha = 0.45f), CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Box(Modifier.size(11.dp).clip(RoundedCornerShape(2.5.dp)).background(palette.accent))
    }
}

// ------------------------------------------------------------------ states

@Composable
private fun LoadingView(text: String, palette: IlyanPalette) {
    Column(
        modifier = Modifier.fillMaxSize(),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        CircularProgressIndicator(strokeWidth = 2.5.dp, color = palette.accent)
        Spacer(Modifier.height(16.dp))
        Text(text, fontSize = 12.sp, color = palette.muted)
    }
}

@Composable
private fun ErrorBanner(message: String, onDismiss: () -> Unit, palette: IlyanPalette) {
    Surface(
        color = MaterialTheme.colorScheme.errorContainer,
        shape = RoundedCornerShape(16.dp),
        modifier = Modifier.padding(14.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                message,
                modifier = Modifier.padding(start = 14.dp, top = 10.dp, bottom = 10.dp).widthIn(max = 270.dp),
                fontSize = 12.sp,
                color = MaterialTheme.colorScheme.onErrorContainer,
            )
            TextButton(onClick = onDismiss) {
                Text("Dismiss", fontSize = 11.sp, color = MaterialTheme.colorScheme.onErrorContainer)
            }
        }
    }
}

// ------------------------------------------------------------------ settings

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SettingsSheet(viewModel: ChatViewModel, onPickModel: () -> Unit, onClose: () -> Unit) {
    val palette = LocalIlyanPalette.current
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)

    var temp by remember { mutableStateOf(viewModel.sampling.temperature) }
    var topP by remember { mutableStateOf(viewModel.sampling.topP) }
    var topK by remember { mutableStateOf(viewModel.sampling.topK.toFloat()) }
    var repeat by remember { mutableStateOf(viewModel.sampling.repeatPenalty) }
    var maxTokens by remember { mutableStateOf(viewModel.maxTokens.toFloat()) }
    var system by remember { mutableStateOf(viewModel.systemPrompt) }

    ModalBottomSheet(
        onDismissRequest = onClose,
        sheetState = sheetState,
        containerColor = palette.glassStrong,
        contentColor = MaterialTheme.colorScheme.onSurface,
        shape = RoundedCornerShape(topStart = 30.dp, topEnd = 30.dp),
        dragHandle = {
            Box(
                Modifier
                    .padding(top = 10.dp, bottom = 8.dp)
                    .size(width = 38.dp, height = 4.dp)
                    .clip(RoundedCornerShape(50))
                    .background(palette.muted.copy(alpha = 0.30f)),
            )
        },
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 18.dp)
                .padding(bottom = 30.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Settings", fontSize = 24.sp, fontWeight = FontWeight.Bold, letterSpacing = (-0.3f).sp)
                Spacer(Modifier.weight(1f))
                RoundButton(Icons.Filled.Close, "Close settings", onClose, palette)
            }

            Spacer(Modifier.height(18.dp))
            SectionLabel("APPEARANCE", palette)
            SettingsCard(palette) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Dark theme", fontSize = 14.sp, fontWeight = FontWeight.Medium)
                        Text("Switch between light and dark", fontSize = 10.5.sp, color = palette.muted)
                    }
                    Switch(checked = viewModel.themeDark, onCheckedChange = { viewModel.toggleTheme() })
                }
            }

            Spacer(Modifier.height(18.dp))
            SectionLabel("MODEL", palette)
            SettingsCard(palette) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Current model", fontSize = 10.5.sp, color = palette.muted)
                        Text(
                            viewModel.modelName ?: "No model loaded",
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Medium,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    TextButton(onClick = { onPickModel(); onClose() }) {
                        Text("Change", fontSize = 12.sp)
                    }
                }
                if (viewModel.modelName != null) {
                    Box(Modifier.fillMaxWidth().height(1.dp).background(palette.border))
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("Unload from memory", fontSize = 13.sp)
                        Spacer(Modifier.weight(1f))
                        TextButton(onClick = { viewModel.unload(); onClose() }) {
                            Text("Unload", fontSize = 12.sp, color = palette.muted)
                        }
                    }
                }
            }

            Spacer(Modifier.height(18.dp))
            SectionLabel("GENERATION", palette)
            SettingsCard(palette) {
                Column(Modifier.padding(horizontal = 14.dp, vertical = 4.dp)) {
                    SliderRow("Temperature", temp, 0f, 1.5f, palette) {
                        temp = it
                        viewModel.updateSampling(viewModel.sampling.copy(temperature = it))
                    }
                    SliderRow("Top-p", topP, 0.1f, 1f, palette) {
                        topP = it
                        viewModel.updateSampling(viewModel.sampling.copy(topP = it))
                    }
                    SliderRow("Top-k", topK, 0f, 100f, palette, decimals = 0) {
                        topK = it
                        viewModel.updateSampling(viewModel.sampling.copy(topK = it.toInt()))
                    }
                    SliderRow("Repeat penalty", repeat, 1f, 1.5f, palette) {
                        repeat = it
                        viewModel.updateSampling(viewModel.sampling.copy(repeatPenalty = it))
                    }
                    SliderRow("Max reply tokens", maxTokens, 128f, 2048f, palette, decimals = 0) {
                        maxTokens = it
                        viewModel.updateMaxTokens(it.toInt())
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("Context", fontSize = 13.sp)
                        Spacer(Modifier.weight(1f))
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf(1024, 2048, 4096).forEach { size ->
                                val selected = viewModel.contextSize == size
                                Box(
                                    Modifier
                                        .clip(RoundedCornerShape(50))
                                        .background(if (selected) palette.accent else palette.glass)
                                        .border(1.dp, if (selected) palette.accent else palette.border, RoundedCornerShape(50))
                                        .clickable { viewModel.updateContextSize(size) }
                                        .padding(horizontal = 10.dp, vertical = 5.dp),
                                ) {
                                    Text(
                                        "$size",
                                        fontSize = 11.sp,
                                        color = if (selected) Color.White else palette.muted,
                                    )
                                }
                            }
                        }
                    }
                }
            }

            Spacer(Modifier.height(18.dp))
            SectionLabel("SYSTEM PROMPT", palette)
            OutlinedTextField(
                value = system,
                onValueChange = {
                    system = it
                    viewModel.updateSystemPrompt(it)
                },
                modifier = Modifier.fillMaxWidth(),
                minLines = 3,
                maxLines = 5,
                shape = RoundedCornerShape(16.dp),
                textStyle = MaterialTheme.typography.bodyMedium,
                label = { Text("How Ilyan should behave") },
            )

            Spacer(Modifier.height(16.dp))
            Text(
                "Ilyan 1.1 · ${viewModel.backend.ifBlank { "llama.cpp" }}",
                fontSize = 9.5.sp,
                lineHeight = 13.sp,
                color = palette.muted,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun SectionLabel(text: String, palette: IlyanPalette) {
    Text(
        text,
        fontSize = 10.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = 1.4.sp,
        color = palette.muted,
        modifier = Modifier.padding(start = 6.dp, bottom = 8.dp),
    )
}

@Composable
private fun SettingsCard(palette: IlyanPalette, content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(18.dp)
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .shadow(if (palette.dark) 0.dp else 6.dp, shape, spotColor = palette.accent.copy(alpha = 0.07f))
            .clip(shape)
            .background(palette.glass)
            .border(1.dp, palette.border, shape),
        content = content,
    )
}

@Composable
private fun SliderRow(
    label: String,
    value: Float,
    from: Float,
    to: Float,
    palette: IlyanPalette,
    decimals: Int = 2,
    onChange: (Float) -> Unit,
) {
    Column(Modifier.fillMaxWidth().padding(vertical = 2.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(label, fontSize = 13.sp)
            Text(
                if (decimals == 0) value.toInt().toString() else "%.2f".format(value),
                fontSize = 12.sp,
                color = palette.muted,
            )
        }
        Slider(value = value, onValueChange = onChange, valueRange = from..to)
    }
}
