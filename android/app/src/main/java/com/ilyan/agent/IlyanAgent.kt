package com.ilyan.agent

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.Locale

/**
 * Tool-calling agent loop for the app. The GGUF itself remains a normal LLM;
 * this loop supplies the agent system prompt and tools only when agent mode is
 * enabled in the Ilyan interface.
 */
class IlyanAgent(
    private val engine: LlamaEngine,
    private val memoryPath: String? = null
) {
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
        val successfulTools = ArrayList<Pair<String, String>>()
        var toolCalls = 0
        var parseFailures = 0
        var temperatureOverride: Float? = null
        var guard = 0

        // Deterministic intent routing: clear tool requests are executed first so
        // a small model cannot invent names (search/weather/tool_name) or skip
        // a needed tool. The model then phrases the answer from the observation.
        val planned = AgentPlanner.plan(message).take(MAX_TOOL_ROUNDS)
        for (call in planned) {
            if (toolCalls >= MAX_TOOL_ROUNDS) break
            toolCalls++
            val result = withContext(Dispatchers.IO) {
                Tools.execute(call.name, call.arguments, settings.webSearchEnabled, memoryPath)
            }
            val observed = truncateObservation(result.output)
            traces.add(
                ToolTrace(
                    name = call.name,
                    argumentsJson = call.arguments.toString(),
                    result = observed,
                    isError = result.isError
                )
            )
            if (!result.isError) successfulTools.add(call.name to observed)
            messages.add(ChatTurn("assistant", AgentPlanner.toolLine(call)))
            messages.add(
                ChatTurn(
                    "user",
                    "OBSERVATION (${call.name}):\n$observed${AgentPrompt.OBSERVATION_SUFFIX}"
                )
            )
        }
        if (planned.isNotEmpty()) {
            temperatureOverride = 0f
            onUpdate("", traces.toList())
        }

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
                    val cleaned = AgentParser.cleanFinalText(finalReply)
                    val answer = finalizeAnswer(cleaned, successfulTools, traces)
                    return RunResult(
                        answer.ifBlank { "I could not complete that request." },
                        traces.toList()
                    )
                }

                toolCalls++
                val result = withContext(Dispatchers.IO) {
                    Tools.execute(call.name, call.arguments, settings.webSearchEnabled, memoryPath)
                }
                val observed = truncateObservation(result.output)
                traces.add(
                    ToolTrace(
                        name = call.name,
                        argumentsJson = call.arguments.toString(),
                        result = observed,
                        isError = result.isError
                    )
                )
                if (!result.isError) successfulTools.add(call.name to observed)
                messages.add(ChatTurn("assistant", reply))
                messages.add(
                    ChatTurn(
                        "user",
                        "OBSERVATION (${call.name}):\n$observed${AgentPrompt.OBSERVATION_SUFFIX}"
                    )
                )
                temperatureOverride = 0f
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
                    val finalText = AgentParser.cleanFinalText(reply)
                    val answer = finalizeAnswer(finalText, successfulTools, traces)
                    return RunResult(
                        answer.ifBlank { "Sorry, I could not format that tool call correctly." },
                        traces.toList()
                    )
                }
                messages.add(ChatTurn("assistant", reply))
                messages.add(ChatTurn("user", AgentPrompt.INVALID_CALL_RETRY))
                onUpdate("", traces.toList())
                continue
            }

            val answer = finalizeAnswer(AgentParser.cleanFinalText(reply), successfulTools, traces)
            return RunResult(answer.ifBlank { "Sorry, I could not generate an answer." }, traces.toList())
        }

        return RunResult(
            "Sorry, I could not finish that request. Please try again.",
            traces.toList()
        )
    }

    private fun truncateObservation(output: String): String =
        if (output.length > LlamaEngine.MAX_OBSERVATION_CHARS) {
            output.take(LlamaEngine.MAX_OBSERVATION_CHARS) + "\n[truncated]"
        } else {
            output
        }

    private fun finalizeAnswer(
        raw: String,
        successfulTools: List<Pair<String, String>>,
        traces: List<ToolTrace>
    ): String {
        val text = raw.trim()
        val lower = text.lowercase(Locale.US)
        val refusalPhrases = listOf(
            "no live", "no internet", "no real-time", "no real time",
            "cannot access the internet", "can't access the internet",
            "cannot access live", "can't access live",
            "cannot provide real-time", "can't provide real-time",
            "cannot provide real time", "can't provide real time",
            "do not have access", "don't have access",
            "do not have real-time", "don't have real-time",
            "do not have live", "don't have live",
            "i am offline", "i'm offline", "unable to access live",
            "unable to access real-time", "unable to browse"
        )
        val refusal = text.isEmpty() || refusalPhrases.any { lower.contains(it) }

        if (refusal && successfulTools.isNotEmpty()) {
            if (successfulTools.size == 1) {
                val last = successfulTools[0]
                return toolResultAnswer(last.first, last.second)
            }
            return successfulTools.joinToString("\n\n") { toolResultAnswer(it.first, it.second) }
        }

        val lastCalc = successfulTools.lastOrNull { it.first == "calculator" }
        if (lastCalc != null) {
            val value = lastCalc.second.trim()
            if (value.isNotEmpty() && value.length <= 80 && !answerMentions(text, value)) {
                val calcAnswer = "The answer is $value."
                if (successfulTools.size <= 1 || text.isEmpty()) return calcAnswer
                return text + "\n\n" + calcAnswer
            }
        }
        return text
    }

    private fun toolResultAnswer(name: String, result: String): String = when (name) {
        "get_datetime" -> "The current date and time is $result."
        "web_search" -> "Here is what I found:\n$result"
        "weather" -> "Here is the weather:\n$result"
        "fetch_url" -> "Here is what the page says:\n$result"
        "calculator" -> "The answer is $result."
        else -> result
    }

    private fun answerMentions(text: String, value: String): Boolean {
        if (text.contains(value)) return true
        if (!value.contains('.')) return false
        val short = value.substringBefore('.').take(4) + "."
        return short.length > 1 && text.contains(short)
    }

    companion object {
        const val MAX_TOOL_ROUNDS = 4
    }
}
