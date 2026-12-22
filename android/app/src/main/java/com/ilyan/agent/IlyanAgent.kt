package com.ilyan.agent

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Tool-calling agent loop for the app. The GGUF itself remains a normal LLM;
 * this loop supplies the agent system prompt and tools only when agent mode is
 * enabled in the Ilyan interface.
 */
class IlyanAgent(private val engine: LlamaEngine) {
    data class RunResult(val answer: String, val traces: List<ToolTrace>)

    suspend fun run(
        userMessage: String,
        history: List<ChatTurn>,
        settings: AppSettings,
        onUpdate: (content: String, traces: List<ToolTrace>) -> Unit
    ): RunResult {
        val message = userMessage.trim()
        if (message.isEmpty()) return RunResult("Please type a message.", emptyList())

        val cleanHistory = history
            .filter { (it.role == "user" || it.role == "assistant") && it.content.isNotBlank() }
            .takeLast(LlamaEngine.MAX_HISTORY_MESSAGES)
            .map { ChatTurn(it.role, it.content.take(2000)) }

        if (!settings.agentEnabled) {
            val messages = ArrayList<ChatTurn>()
            messages.add(ChatTurn("system", AgentPrompt.BASE_SYSTEM))
            messages.addAll(cleanHistory)
            messages.add(ChatTurn("user", message))
            val answer = engine.generate(messages, settings) { text -> onUpdate(text, emptyList()) }
            return RunResult(answer.ifBlank { "Sorry, I could not generate an answer." }, emptyList())
        }

        val messages = ArrayList<ChatTurn>()
        messages.add(ChatTurn("system", AgentPrompt.SYSTEM_PROMPT))
        messages.addAll(cleanHistory)
        messages.add(ChatTurn("user", message))

        val traces = ArrayList<ToolTrace>()
        var toolCalls = 0
        var parseFailures = 0
        var temperatureOverride: Float? = null
        var guard = 0

        while (guard++ < 12) {
            val reply = engine.generate(
                messages = messages,
                settings = settings,
                temperatureOverride = temperatureOverride,
                onText = { text -> onUpdate(text, traces.toList()) }
            )
            temperatureOverride = null

            val call = AgentParser.parse(reply)
            if (call != null) {
                if (toolCalls >= MAX_TOOL_ROUNDS) {
                    messages.add(ChatTurn("assistant", reply))
                    messages.add(ChatTurn("user", AgentPrompt.TOOL_LIMIT_REPLY))
                    val finalReply = engine.generate(
                        messages = messages,
                        settings = settings,
                        temperatureOverride = 0f,
                        onText = { text -> onUpdate(text, traces.toList()) }
                    )
                    return RunResult(
                        finalReply.ifBlank { "I could not complete that request." },
                        traces.toList()
                    )
                }

                toolCalls++
                val result = withContext(Dispatchers.IO) {
                    Tools.execute(call.name, call.arguments, settings.webSearchEnabled)
                }
                val observed = if (result.output.length > LlamaEngine.MAX_OBSERVATION_CHARS) {
                    result.output.take(LlamaEngine.MAX_OBSERVATION_CHARS) + "\n[truncated]"
                } else {
                    result.output
                }
                traces.add(
                    ToolTrace(
                        name = call.name,
                        argumentsJson = call.arguments.toString(),
                        result = observed,
                        isError = result.isError
                    )
                )
                messages.add(ChatTurn("assistant", reply))
                messages.add(
                    ChatTurn(
                        "user",
                        "OBSERVATION (${call.name}):\n$observed${AgentPrompt.OBSERVATION_SUFFIX}"
                    )
                )
                onUpdate("", traces.toList())
                continue
            }

            if (AgentParser.looksLikeToolCall(reply)) {
                parseFailures++
                traces.add(
                    ToolTrace(
                        name = "parse_error",
                        argumentsJson = "",
                        result = reply.take(400),
                        isError = true,
                        isParseError = true
                    )
                )
                if (parseFailures >= 2) {
                    val finalText = reply.lineSequence()
                        .filterNot { line ->
                            val trimmed = line.trim().uppercase()
                            trimmed.startsWith("TOOL:") || trimmed.startsWith("ACTION:")
                        }
                        .joinToString("\n")
                        .trim()
                    return RunResult(
                        finalText.ifBlank { "Sorry, I could not format that tool call correctly." },
                        traces.toList()
                    )
                }
                messages.add(ChatTurn("assistant", reply))
                messages.add(ChatTurn("user", AgentPrompt.INVALID_CALL_RETRY))
                onUpdate("", traces.toList())
                continue
            }

            val answer = reply.trim()
            return RunResult(answer.ifBlank { "Sorry, I could not generate an answer." }, traces.toList())
        }

        return RunResult(
            "Sorry, I could not finish that request. Please try again.",
            traces.toList()
        )
    }

    companion object {
        const val MAX_TOOL_ROUNDS = 3
    }
}
