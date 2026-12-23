package com.ilyan.agent

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.Locale
import kotlin.math.max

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
            val answer = engine.generate(messages, settings) { text ->
                onUpdate(AgentParser.cleanFinalText(text), emptyList())
            }
            return RunResult(
                AgentParser.cleanFinalText(answer).ifBlank { "Sorry, I could not generate an answer." },
                emptyList()
            )
        }

        val messages = ArrayList<ChatTurn>()
        messages.add(ChatTurn("system", AgentPrompt.SYSTEM_PROMPT))
        messages.addAll(cleanHistory)
        messages.add(ChatTurn("user", message))

        // Web-app / HTML generation is a direct-output task, not a tool task.
        // It gets the full output budget and one repair pass when needed.
        if (HtmlQuality.isHtmlGenerationRequest(message)) {
            return runHtmlGeneration(cleanHistory, message, settings, onUpdate)
        }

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
                    "OBSERVATION (${call.name}):\n$observed" +
                        if (planned.isNotEmpty()) AgentPrompt.ANSWER_NOW_SUFFIX
                        else AgentPrompt.OBSERVATION_SUFFIX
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
                onText = { text -> onUpdate(AgentParser.cleanFinalText(text), traces.toList()) }
            )
            temperatureOverride = null

            val call = AgentParser.parse(reply)
            if (call != null) {
                if (planned.isNotEmpty()) {
                    // The deterministic planner already ran the required tools.
                    // Small models often echo example tool calls or repeat the
                    // search; finalize from the real observations instead of
                    // running extra slow tool/LLM rounds.
                    val answer = finalizeAnswer(
                        AgentParser.cleanFinalText(reply),
                        successfulTools,
                        traces
                    )
                    return RunResult(
                        answer.ifBlank { "Sorry, I could not complete that request." },
                        traces.toList()
                    )
                }
                if (!AgentParser.isKnownTool(call.name)) {
                    // Never execute invented tools or show error-loop cards. Ask the
                    // model once to answer directly, then stop with a clean answer.
                    parseFailures++
                    if (parseFailures >= 2) {
                        val answer = finalizeAnswer(
                            AgentParser.cleanFinalText(reply),
                            successfulTools,
                            traces
                        )
                        return RunResult(
                            answer.ifBlank {
                                "Sorry, I could not select a valid tool. Please try rephrasing your request."
                            },
                            traces.toList()
                        )
                    }
                    messages.add(ChatTurn("assistant", reply))
                    messages.add(ChatTurn("user", AgentPrompt.unknownToolReply(call.name)))
                    temperatureOverride = 0f
                    onUpdate("", traces.toList())
                    continue
                }

                if (toolCalls >= MAX_TOOL_ROUNDS) {
                    messages.add(ChatTurn("assistant", reply))
                    messages.add(ChatTurn("user", AgentPrompt.TOOL_LIMIT_REPLY))
                    val finalReply = engine.generate(
                        messages = messages,
                        settings = settings,
                        temperatureOverride = 0f,
                        onText = { text -> onUpdate(AgentParser.cleanFinalText(text), traces.toList()) }
                    )
                    val answer = finalizeAnswer(
                        AgentParser.cleanFinalText(finalReply),
                        successfulTools,
                        traces
                    )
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
                if (planned.isNotEmpty()) {
                    val answer = finalizeAnswer(
                        AgentParser.cleanFinalText(reply),
                        successfulTools,
                        traces
                    )
                    return RunResult(
                        answer.ifBlank { "Sorry, I could not complete that request." },
                        traces.toList()
                    )
                }
                parseFailures++
                traces.add(
                    ToolTrace(
                        name = "parse_error",
                        argumentsJson = "",
                        result = "Malformed tool call — asking the model to retry.",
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
                temperatureOverride = 0f
                onUpdate("", traces.toList())
                continue
            }

            val answer = finalizeAnswer(
                AgentParser.cleanFinalText(reply),
                successfulTools,
                traces
            )
            return RunResult(
                answer.ifBlank { "Sorry, I could not generate an answer." },
                traces.toList()
            )
        }

        val fallback = finalizeAnswer("", successfulTools, traces)
        return RunResult(
            fallback.ifBlank { "Sorry, I could not finish that request. Please try again." },
            traces.toList()
        )
    }

    /** Generate a complete HTML document with a generous budget and one repair pass. */
    private suspend fun runHtmlGeneration(
        history: List<ChatTurn>,
        userMessage: String,
        settings: AppSettings,
        onUpdate: (String, List<ToolTrace>) -> Unit
    ): RunResult {
        // Use a compact HTML-only system prompt (no long tool instructions) so
        // the full output budget fits inside the 2048-token context window.
        val recentHistory = history
            .filterNot { it.role == "assistant" && HtmlQuality.isHtmlDocument(it.content) }
            .takeLast(2)
            .map { ChatTurn(it.role, it.content.take(400)) }
        val system = AgentPrompt.HTML_SYSTEM
        val budget = max(settings.maxTokens, MAX_HTML_TOKENS)

        val context = ArrayList<ChatTurn>()
        context.add(ChatTurn("system", system))
        context.addAll(recentHistory)
        context.add(ChatTurn("user", userMessage.take(1000)))

        val firstReply = engine.generate(
            messages = context,
            settings = settings,
            temperatureOverride = 0.2f,
            maxTokensOverride = budget,
            onText = { text ->
                // Stream the raw HTML while building; AgentParser's tool-cleanup
                // regexes are not safe for HTML/CSS/JS (they can remove code
                // containing TOOL: or JSON-looking objects).
                onUpdate(text, emptyList())
            }
        )
        val firstClean = firstReply.trim()
        val firstHtml = HtmlQuality.autoFix(HtmlQuality.extractHtml(firstClean) ?: firstClean)
        val firstErrors = if (firstHtml.isBlank()) {
            listOf("no HTML document was returned")
        } else {
            HtmlQuality.validate(firstHtml)
        }
        if (firstErrors.isEmpty()) return RunResult(firstHtml, emptyList())

        // Keep the first page visible while repairing. Never clear the message
        // to an empty streaming state (which looked like an endless "Thinking...").
        var bestHtml = firstHtml
        var bestErrors = firstErrors
        // Replace any raw/fenced partial stream with the cleaned first page
        // while keeping it visible during repair. Never clear to an empty
        // streaming state (which looked like an endless "Thinking...").
        if (firstHtml.isNotBlank()) {
            onUpdate(firstHtml, emptyList())
        }
        val repairContext = ArrayList<ChatTurn>()
        repairContext.add(ChatTurn("system", system))
        repairContext.addAll(recentHistory)
        repairContext.add(
            ChatTurn(
                "user",
                "The previous attempt had these problems: " +
                    firstErrors.joinToString("; ") +
                    ". Write the corrected complete HTML page from scratch, compact, " +
                    "with every CSS class defined, ending with </html>.\n\n" +
                    "User request: " + userMessage.take(550)
            )
        )
        try {
            val secondReply = engine.generate(
                messages = repairContext,
                settings = settings,
                temperatureOverride = 0f,
                maxTokensOverride = budget,
                // Suppress token streaming during the repair pass so the already
                // generated page stays on screen until the corrected one is ready.
                onText = { }
            )
            val secondClean = secondReply.trim()
            val secondHtml = HtmlQuality.autoFix(HtmlQuality.extractHtml(secondClean) ?: secondClean)
            if (secondHtml.isNotBlank()) {
                val secondErrors = HtmlQuality.validate(secondHtml)
                if (secondErrors.isEmpty() || secondErrors.size < bestErrors.size) {
                    bestHtml = secondHtml
                    bestErrors = secondErrors
                }
            }
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Throwable) {
            // Keep the first HTML attempt if the repair pass fails.
        }
        if (bestErrors.isNotEmpty() && bestHtml.isBlank()) {
            return RunResult("Sorry, I could not generate valid HTML. Please try again.", emptyList())
        }
        return RunResult(bestHtml, emptyList())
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
        val normalized = text.lowercase(Locale.US).replace(Regex("""\s+"""), " ")
            .trim(' ', '.', '!', '?', ',', ':', ';', '-')
        val refusal = text.isEmpty() ||
            REFUSAL_PHRASES.any { normalized.contains(it) } ||
            isGenericAnswer(normalized)

        if (refusal && successfulTools.isNotEmpty()) {
            if (successfulTools.size == 1) {
                val last = successfulTools[0]
                return toolResultAnswer(last.first, last.second)
            }
            return successfulTools.joinToString("\n\n") {
                toolResultAnswer(it.first, it.second)
            }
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

    private fun isGenericAnswer(normalized: String): Boolean {
        if (normalized.isEmpty()) return true
        if (normalized.length <= 20 && normalized in setOf("ok", "okay", "sure", "yes", "no", "done")) {
            return true
        }
        return normalized.length <= 140 && GENERIC_FILLERS.any {
            normalized == it || normalized.startsWith(it)
        }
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
        const val MAX_HTML_TOKENS = 1280

        private val REFUSAL_PHRASES = listOf(
            "no live", "no internet", "no real-time", "no real time",
            "cannot access the internet", "can't access the internet",
            "cannot access live", "can't access live",
            "cannot provide real-time", "can't provide real-time",
            "cannot provide real time", "can't provide real time",
            "do not have access", "don't have access",
            "do not have real-time", "don't have real-time",
            "do not have live", "don't have live",
            "i am offline", "i'm offline", "unable to access live",
            "unable to access real-time", "unable to browse",
            "i don't know", "i do not know", "i couldn't find", "i could not find",
            "i'm not sure", "i am not sure"
        )

        private val GENERIC_FILLERS = listOf(
            "do you need further assistance", "do you need any further assistance",
            "is there anything else", "anything else i can help",
            "how can i help you", "how may i help you", "how can i assist you",
            "let me know if you need anything else", "let me know if you need more help",
            "i hope this helps", "hope this helps", "feel free to ask"
        )
    }
}
