package com.ilyan.agent

import androidx.compose.runtime.Immutable

/** A single user/assistant chat turn (internal prompt format). */
data class ChatTurn(val role: String, val content: String)

/** One tool call plus its observation, shown under an assistant message. */
@Immutable
data class ToolTrace(
    val name: String,
    val argumentsJson: String,
    val result: String,
    val isError: Boolean = false,
    val isParseError: Boolean = false
)

@Immutable
data class ChatMessage(
    val id: String,
    val role: String,
    val content: String,
    val traces: List<ToolTrace> = emptyList(),
    val streaming: Boolean = false
)

@Immutable
data class ChatSession(
    val id: String,
    val title: String,
    val createdAt: Long,
    val updatedAt: Long,
    val messages: List<ChatMessage>
)

@Immutable
data class ModelInfo(
    val path: String,
    val name: String,
    val sizeBytes: Long,
    val architecture: String? = null,
    val parameterCount: Long? = null,
    val contextLength: Int? = null
)

/** One exchange in the Ask Anything screen, where Ilyan asks and the user answers. */
@Immutable
data class AskTurn(
    val id: String,
    val question: String,
    val answer: String? = null,
    val skipped: Boolean = false
)

enum class ThemeMode { DARK, LIGHT, CLAUDE }

@Immutable
data class AppSettings(
    val agentEnabled: Boolean = true,
    val webSearchEnabled: Boolean = true,
    val themeMode: ThemeMode = ThemeMode.DARK,
    val temperature: Float = 0.7f,
    val maxTokens: Int = 512
)

enum class Screen { CHAT, ASK, MODELS, SETTINGS }
