package com.ilyan.assistant

import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun ChatScreen(
    vm: IlyanViewModel,
    voice: VoiceIo,
    input: String,
    onInput: (String) -> Unit,
    onBack: () -> Unit,
    onStartVoice: () -> Unit,
    onStopVoice: () -> Unit,
    onOpenSettings: () -> Unit,
    onPickModel: () -> Unit,
) {
    val listState = rememberLazyListState()
    val clipboard = LocalClipboardManager.current
    val messages = vm.messages
    val lastLength = messages.lastOrNull()?.content?.length ?: 0

    LaunchedEffect(messages.size, lastLength) {
        if (messages.isNotEmpty()) listState.scrollToItem(messages.size)
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(Mono.Black)
            .statusBarsPadding()
            .navigationBarsPadding()
            .imePadding(),
    ) {
        // ---------------------------------------------------------- top bar
        Row(
            Modifier
                .fillMaxWidth()
                .padding(start = 4.dp, end = 8.dp, top = 6.dp, bottom = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(
                    imageVector = Icons.Filled.ArrowBack,
                    contentDescription = "Home",
                    tint = Mono.White,
                )
            }
            Column(Modifier.weight(1f)) {
                Text(
                    text = messages.firstOrNull { it.role == "user" }
                        ?.content
                        ?.replace('\n', ' ')
                        ?.take(30)
                        ?: "New chat",
                    color = Mono.White,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = when {
                        voice.listening -> "Listening…"
                        vm.generating -> "Thinking…"
                        voice.speaking -> "Speaking…"
                        vm.loading -> vm.loadingText.ifBlank { "Loading…" }
                        vm.modelName == null -> "No model loaded"
                        else -> "Ilyan Assistant"
                    },
                    color = Mono.Mute,
                    fontSize = 11.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            SmallPill(
                text = if (vm.voiceEnabled) "Voice on" else "Voice off",
                onClick = {
                    val next = !vm.voiceEnabled
                    vm.changeVoiceEnabled(next)
                    if (!next) voice.stopSpeaking()
                },
            )
            IconButton(onClick = onOpenSettings) {
                Icon(
                    imageVector = Icons.Filled.Settings,
                    contentDescription = "Settings",
                    tint = Mono.White,
                )
            }
        }

        // -------------------------------------------------------- messages
        Box(Modifier.weight(1f).fillMaxWidth()) {
            when {
                vm.loading -> Column(
                    Modifier.fillMaxSize(),
                    verticalArrangement = Arrangement.Center,
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    CircularProgressIndicator(color = Mono.White, strokeWidth = 2.dp)
                    Spacer(Modifier.height(12.dp))
                    Text(
                        text = vm.loadingText.ifBlank { "Loading…" },
                        color = Mono.Mute,
                        fontSize = 13.sp,
                    )
                }

                messages.isEmpty() -> Column(
                    Modifier.fillMaxSize().padding(28.dp),
                    verticalArrangement = Arrangement.Center,
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    VoiceOrb(
                        listening = voice.listening,
                        speaking = voice.speaking,
                        level = voice.level,
                        diameter = 150.dp,
                        onClick = { if (voice.listening) onStopVoice() else onStartVoice() },
                    )
                    Spacer(Modifier.height(14.dp))
                    Text(
                        text = if (vm.modelName == null) {
                            "Upload the Ilyan model to start talking"
                        } else {
                            "Tap the orb to talk, or type a message below"
                        },
                        color = Mono.Mute,
                        fontSize = 14.sp,
                        textAlign = TextAlign.Center,
                    )
                    if (vm.modelName == null) {
                        Spacer(Modifier.height(14.dp))
                        SmallPill(text = "Upload model", onClick = onPickModel)
                    }
                }

                else -> LazyColumn(
                    state = listState,
                    modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp),
                    contentPadding = PaddingValues(top = 10.dp, bottom = 16.dp),
                ) {
                    itemsIndexed(messages) { index, message ->
                        if (message.role == "user") {
                            UserBubble(message.content)
                        } else {
                            AssistantBlock(
                                text = message.content,
                                streaming = vm.generating && index == messages.lastIndex,
                                canRetry = !vm.generating && index == messages.lastIndex,
                                onCopy = { clipboard.setText(AnnotatedString(message.content)) },
                                onRetry = vm::regenerate,
                            )
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------------ error
        (vm.error ?: voice.lastError)?.let { err ->
            Text(
                text = err,
                color = Mono.Error,
                fontSize = 12.sp,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 18.dp, vertical = 4.dp)
                    .clickable {
                        vm.dismissError()
                        voice.clearError()
                    },
            )
        }

        // --------------------------------------------------------- composer
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            Box(
                Modifier
                    .weight(1f)
                    .clip(RoundedCornerShape(24.dp))
                    .background(Mono.Panel)
                    .border(1.dp, Mono.Line, RoundedCornerShape(24.dp))
                    .padding(horizontal = 16.dp),
            ) {
                BasicTextField(
                    value = input,
                    onValueChange = onInput,
                    modifier = Modifier.fillMaxWidth(),
                    textStyle = TextStyle(color = Mono.White, fontSize = 15.sp, lineHeight = 21.sp),
                    cursorBrush = SolidColor(Color.White),
                    maxLines = 4,
                    decorationBox = { innerTextField ->
                        Box(Modifier.padding(vertical = 12.dp)) {
                            if (input.isEmpty()) {
                                Text("Message Ilyan…", color = Mono.Faint, fontSize = 15.sp)
                            }
                            innerTextField()
                        }
                    },
                )
            }
            Spacer(Modifier.width(8.dp))
            CircleMicButton(
                listening = voice.listening,
                onClick = { if (voice.listening) onStopVoice() else onStartVoice() },
            )
            Spacer(Modifier.width(8.dp))
            val canSend = vm.generating || (vm.ready && input.isNotBlank())
            Box(
                Modifier
                    .size(46.dp)
                    .clip(CircleShape)
                    .background(if (canSend) Mono.White else Mono.Panel)
                    .border(1.dp, if (canSend) Mono.White else Mono.Line, CircleShape)
                    .clickable(enabled = canSend) {
                        if (vm.generating) {
                            vm.stop()
                        } else {
                            val text = input.trim()
                            if (text.isNotEmpty()) {
                                vm.send(text)
                                onInput("")
                            }
                        }
                    },
                contentAlignment = Alignment.Center,
            ) {
                if (vm.generating) {
                    Box(
                        Modifier
                            .size(14.dp)
                            .clip(RoundedCornerShape(3.dp))
                            .background(Mono.Black),
                    )
                } else {
                    Icon(
                        imageVector = Icons.Filled.Send,
                        contentDescription = "Send",
                        tint = if (canSend) Mono.Black else Mono.Faint,
                        modifier = Modifier.size(19.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun UserBubble(text: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
        Text(
            text = text,
            color = Mono.Black,
            fontSize = 15.sp,
            lineHeight = 21.sp,
            modifier = Modifier
                .widthIn(max = 300.dp)
                .clip(RoundedCornerShape(22.dp))
                .background(Mono.White)
                .padding(horizontal = 16.dp, vertical = 10.dp),
        )
    }
}

@Composable
private fun AssistantBlock(
    text: String,
    streaming: Boolean,
    canRetry: Boolean,
    onCopy: () -> Unit,
    onRetry: () -> Unit,
) {
    Column(Modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("ILYAN", color = Mono.Faint, fontSize = 10.sp, letterSpacing = 1.4.sp)
            if (streaming) BlinkDot()
        }
        Spacer(Modifier.height(5.dp))
        Text(
            text = text.ifEmpty { if (streaming) "…" else "" },
            color = Mono.White,
            fontSize = 16.sp,
            lineHeight = 24.sp,
        )
        if (!streaming && text.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Text(
                    text = "Copy",
                    color = Mono.Faint,
                    fontSize = 11.sp,
                    modifier = Modifier.clickable(onClick = onCopy),
                )
                if (canRetry) {
                    Text(
                        text = "Retry",
                        color = Mono.Faint,
                        fontSize = 11.sp,
                        modifier = Modifier.clickable(onClick = onRetry),
                    )
                }
            }
        }
    }
}

@Composable
private fun BlinkDot() {
    val transition = rememberInfiniteTransition(label = "dot")
    val alpha by transition.animateFloat(
        initialValue = 0.2f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(600), RepeatMode.Reverse),
        label = "alpha",
    )
    Box(
        Modifier
            .padding(start = 6.dp)
            .size(6.dp)
            .alpha(alpha)
            .clip(CircleShape)
            .background(Mono.White),
    )
}
