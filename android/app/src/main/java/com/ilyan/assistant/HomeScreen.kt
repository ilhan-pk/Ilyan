package com.ilyan.assistant

import android.text.format.DateUtils
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun HomeScreen(
    vm: IlyanViewModel,
    voice: VoiceIo,
    onPickModel: () -> Unit,
    onStartVoice: () -> Unit,
    onStopVoice: () -> Unit,
    onNewChat: () -> Unit,
    onOpenSession: (String) -> Unit,
    onSkill: (String) -> Unit,
) {
    Column(
        Modifier
            .fillMaxSize()
            .background(Mono.Black)
            .statusBarsPadding()
            .navigationBarsPadding()
            .padding(horizontal = 22.dp),
    ) {
        Spacer(Modifier.height(14.dp))

        // Voice orb at the top: tap to talk, tap again to stop.
        Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
            VoiceOrb(
                listening = voice.listening,
                speaking = voice.speaking,
                level = voice.level,
                diameter = 190.dp,
                onClick = { if (voice.listening) onStopVoice() else onStartVoice() },
            )
        }

        Spacer(Modifier.height(4.dp))
        Text(
            text = "Ilyan Assistant",
            color = Mono.White,
            fontSize = 26.sp,
            fontWeight = FontWeight.SemiBold,
            letterSpacing = 0.4.sp,
            textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth(),
        )
        Spacer(Modifier.height(6.dp))

        val subtitle = when {
            voice.listening -> if (voice.partial.isNotBlank()) voice.partial else "Listening… tap the orb to stop"
            vm.generating -> "Thinking…"
            voice.speaking -> "Speaking…"
            vm.loading -> vm.loadingText.ifBlank { "Loading model…" }
            vm.modelName == null -> "Upload a model to start"
            else -> "Tap the orb and ask anything"
        }
        Text(
            text = subtitle,
            color = if (voice.listening) Mono.White else Mono.Mute,
            fontSize = 14.sp,
            textAlign = TextAlign.Center,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.fillMaxWidth(),
        )

        (voice.lastError ?: vm.error)?.let { err ->
            Spacer(Modifier.height(4.dp))
            Text(
                text = err,
                color = Mono.Error,
                fontSize = 12.sp,
                textAlign = TextAlign.Center,
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable {
                        voice.clearError()
                        vm.dismissError()
                    },
            )
        }

        Spacer(Modifier.height(10.dp))

        // Small upload-model button + current model name.
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            SmallPill(
                text = if (vm.loading) "Loading…" else "Upload model",
                onClick = onPickModel,
            )
        }
        vm.modelName?.let { name ->
            Spacer(Modifier.height(6.dp))
            Text(
                text = name,
                color = Mono.Faint,
                fontSize = 11.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth(),
            )
        }

        Spacer(Modifier.height(12.dp))
        Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
            PrimaryPill(text = "New chat", onClick = onNewChat)
        }

        Spacer(Modifier.height(16.dp))
        Text("SKILLS", color = Mono.Mute, fontSize = 10.sp, letterSpacing = 1.4.sp)
        Spacer(Modifier.height(7.dp))
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Skills.all.forEach { skill ->
                Chip(text = skill.title, onClick = { onSkill(skill.prompt) })
            }
        }

        Spacer(Modifier.height(16.dp))
        Text("RECENT CHATS", color = Mono.Mute, fontSize = 10.sp, letterSpacing = 1.4.sp)
        Spacer(Modifier.height(2.dp))

        LazyColumn(Modifier.weight(1f).fillMaxWidth()) {
            if (vm.sessions.isEmpty()) {
                item {
                    Text(
                        text = "No chats yet. Tap the orb or start a new chat.",
                        color = Mono.Faint,
                        fontSize = 13.sp,
                        modifier = Modifier.padding(vertical = 16.dp),
                    )
                }
            } else {
                items(vm.sessions, key = { it.id }) { session ->
                    HistoryRow(
                        session = session,
                        onClick = { onOpenSession(session.id) },
                        onDelete = { vm.deleteSession(session.id) },
                    )
                }
            }
        }
    }
}

@Composable
private fun HistoryRow(session: ChatSession, onClick: () -> Unit, onDelete: () -> Unit) {
    Column(
        Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(top = 12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(
                    text = session.title,
                    color = Mono.White,
                    fontSize = 15.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Spacer(Modifier.height(2.dp))
                val whenText = remember(session.updatedAt) {
                    runCatching {
                        DateUtils.getRelativeTimeSpanString(session.updatedAt).toString()
                    }.getOrDefault("")
                }
                val count = session.messages.count { it.role == "user" }
                Text(
                    text = "$count messages · $whenText",
                    color = Mono.Mute,
                    fontSize = 12.sp,
                )
            }
            Box(
                Modifier
                    .size(36.dp)
                    .clip(CircleShape)
                    .clickable(onClick = onDelete),
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    imageVector = Icons.Filled.Delete,
                    contentDescription = "Delete chat",
                    tint = Mono.Faint,
                    modifier = Modifier.size(18.dp),
                )
            }
        }
        Spacer(Modifier.height(11.dp))
        Box(
            Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(Mono.Line),
        )
    }
}
