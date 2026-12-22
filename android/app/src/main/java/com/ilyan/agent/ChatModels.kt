package com.ilyan.agent

/** A single user/assistant chat turn (internal prompt format). */
data class ChatTurn(val role: String, val content: String)

/** One tool call plus its observation, shown under an assistant message. */
data class ToolTrace(
    val name: String,
    val argumentsJson: String,
    val result: String,
    val isError: Boolean = false,
    val isParseError: Boolean = false
)

data class ChatMessage(
    val id: String,
    val role: String,
    val content: String,
    val traces: List<ToolTrace> = emptyList(),
    val streaming: Boolean = false
)

data class ChatSession(
    val id: String,
    val title: String,
    val createdAt: Long,
    val updatedAt: Long,
    val messages: List<ChatMessage>
)

data class ModelInfo(
    val path: String,
    val name: String,
    val sizeBytes: Long,
    val architecture: String? = null,
    val parameterCount: Long? = null,
    val contextLength: Int? = null
)

data class AppSettings(
    val agentEnabled: Boolean = true,
    val webSearchEnabled: Boolean = true,
    val temperature: Float = 0.7f,
    val maxTokens: Int = 384
)

enum class Screen { CHAT, MODELS, SETTINGS }
