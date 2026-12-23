package com.ilyan.agent

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import net.ladenthin.llama.LlamaIterable
import net.ladenthin.llama.LlamaModel
import net.ladenthin.llama.parameters.InferenceParameters
import net.ladenthin.llama.parameters.ModelParameters
import kotlin.math.max
import kotlin.math.min

/**
 * On-device llama.cpp engine wrapping net.ladenthin:llama-android.
 *
 * Prompt formatting is done manually in Ilyan's ChatML format so the same GGUF
 * works with the exact template used during training and by agent/core.py.
 */
class LlamaEngine {
    private val mutex = Mutex()
    @Volatile private var model: LlamaModel? = null
    @Volatile private var activeIterable: LlamaIterable? = null
    @Volatile var loadedPath: String? = null
        private set
    @Volatile var loadedContextSize: Int = DEFAULT_CONTEXT
        private set

    val isLoaded: Boolean get() = model != null

    suspend fun load(
        modelPath: String,
        contextSize: Int = DEFAULT_CONTEXT,
        threads: Int = defaultThreads(),
        onProgress: (Float) -> Unit
    ) = mutex.withLock {
        withContext(Dispatchers.IO) {
            cancelInternal()
            model?.let { old ->
                try { old.close() } catch (_: Throwable) {}
            }
            model = null
            loadedPath = null

            val params = ModelParameters()
                .setModel(modelPath)
                .setCtxSize(contextSize)
                .setThreads(threads)
                .setThreadsBatch(threads)
                .setGpuLayers(0)
                .setParallel(1)
                .setFit(false)
                .setOffline(true)

            try {
                val loaded = LlamaModel(params) { progress ->
                    try {
                        onProgress(progress.coerceIn(0f, 1f))
                    } catch (_: Throwable) {
                        // Progress UI errors must not abort model loading.
                    }
                    true
                }
                model = loaded
                loadedPath = modelPath
                loadedContextSize = contextSize
            } catch (t: Throwable) {
                onProgress(0f)
                throw RuntimeException(t.message ?: t.javaClass.simpleName, t)
            }
        }
    }

    suspend fun unload() = mutex.withLock {
        withContext(Dispatchers.IO) {
            cancelInternal()
            model?.let { old ->
                try { old.close() } catch (_: Throwable) {}
            }
            model = null
            loadedPath = null
        }
    }

    /** Cancel the currently running generation from any thread. */
    fun cancel() {
        cancelInternal()
    }

    private fun cancelInternal() {
        val iterable = activeIterable
        activeIterable = null
        try { iterable?.close() } catch (_: Throwable) {}
    }

    /**
     * Generate a reply from chat messages, streaming cumulative text to [onText].
     * Returns the final trimmed answer.
     */
    suspend fun generate(
        messages: List<ChatTurn>,
        settings: AppSettings,
        temperatureOverride: Float? = null,
        maxTokensOverride: Int? = null,
        onText: (String) -> Unit
    ): String = mutex.withLock {
        withContext(Dispatchers.IO) {
            val current = model ?: throw IllegalStateException("No model is loaded.")
            val contextSize = loadedContextSize
            val requestedMax = (maxTokensOverride ?: settings.maxTokens).coerceIn(32, 1536)
            // Keep room for the system prompt and ChatML markers inside n_ctx.
            // Long agent prompt -> smaller output cap; short HTML prompt -> full budget.
            val systemChars = messages.filter { it.role == "system" }.sumOf { it.content.length }
            val reserveTokens = ((systemChars + 1) / 2.3).toInt() + 160
            val maxTokens = requestedMax.coerceAtMost(
                (contextSize - reserveTokens).coerceIn(128, 1536)
            )
            val fitted = fitMessages(messages, contextSize, maxTokens)
            val prompt = formatChatML(fitted)
            val params = InferenceParameters.of(prompt)
                .withNPredict(maxTokens)
                .withTopK(40)
                .withTopP(0.9f)
                .withTemperature((temperatureOverride ?: settings.temperature).coerceIn(0f, 1.5f))
                .withRepeatPenalty(1.1f)
                .withRepeatLastN(64)
                .withStopStrings("<|im_end|>", "<|endoftext|>")
                // Reuse the KV cache for the shared system/history prefix between
                // agent steps, follow-up turns and HTML repair attempts. This
                // avoids re-processing the whole prompt on every request.
                .withCachePrompt(true)
                .withSlotId(0)

            val buffer = StringBuilder()
            val iterable = current.generate(params)
            var lastEmitNs = 0L
            try {
                activeIterable = iterable
                for (output in iterable) {
                    val piece = output.text
                    if (!piece.isNullOrEmpty()) {
                        buffer.append(piece)
                        // Throttle engine -> UI callbacks too; the ViewModel
                        // also batches Compose updates.
                        val nowNs = System.nanoTime()
                        if (nowNs - lastEmitNs >= STREAM_EMIT_INTERVAL_NS) {
                            lastEmitNs = nowNs
                            onText(buffer.toString())
                        }
                    }
                }
            } finally {
                activeIterable = null
                try { iterable.close() } catch (_: Throwable) {}
            }
            cleanGenerated(buffer.toString())
        }
    }

    companion object {
        const val DEFAULT_CONTEXT = 2048
        const val MAX_HISTORY_MESSAGES = 6
        const val MAX_OBSERVATION_CHARS = 1600
        private const val STREAM_EMIT_INTERVAL_NS = 45_000_000L
        private const val CHARS_PER_TOKEN = 2.3
        private const val MIN_KEEP_CHARS = 200
        private const val TRUNCATION_MARKER = "\n...[truncated]"
        private const val BASE_SYSTEM =
            "You are Ilyan, a small helpful AI assistant created by Ilhan. " +
                "Be friendly, honest and clear. If you are not sure about something, say so."
        private val DEFAULT_STOP = listOf("<|im_end|>", "<|endoftext|>")

        fun defaultThreads(): Int {
            val cores = Runtime.getRuntime().availableProcessors()
            // Phones mix fast big cores with slow little cores. Using every core
            // can make llama.cpp slower because it waits for the little cores, so
            // prefer the fast cluster (detected from cpufreq) capped at 6 threads.
            return try {
                val cpuDir = java.io.File("/sys/devices/system/cpu")
                val freqs = cpuDir.listFiles { file -> file.name.matches(Regex("cpu[0-9]+")) }
                    ?.mapNotNull { cpu ->
                        try {
                            java.io.File(cpu, "cpufreq/cpuinfo_max_freq")
                                .readText()
                                .trim()
                                .toLongOrNull()
                        } catch (_: Throwable) {
                            null
                        }
                    }
                    .orEmpty()
                if (freqs.size >= 2) {
                    val maxFreq = freqs.maxOrNull() ?: 0L
                    val fast = if (maxFreq > 0L) {
                        freqs.count { it * 10 >= maxFreq * 7 }
                    } else {
                        0
                    }
                    if (fast >= 2) fast.coerceAtMost(6) else cores.coerceIn(2, 4)
                } else {
                    cores.coerceIn(2, 4)
                }
            } catch (_: Throwable) {
                cores.coerceIn(2, 4)
            }
        }

        fun formatChatML(messages: List<ChatTurn>): String {
            val builder = StringBuilder()
            for (message in messages) {
                val role = message.role.ifBlank { "user" }
                builder.append("<|im_start|>").append(role).append('\n')
                    .append(message.content).append("<|im_end|>\n")
            }
            builder.append("<|im_start|>assistant\n")
            return builder.toString()
        }

        /**
         * Drop oldest non-system turns (and shrink huge ones) so the ChatML prompt
         * fits inside the model's context window. Mirrors agent/core.py.
         *
         * Safe against over-long system prompts: truncation always makes strict
         * progress, so a nearly-full prompt can never spin forever.
         */
        fun fitMessages(messages: List<ChatTurn>, contextSize: Int, maxTokens: Int): List<ChatTurn> {
            val msgs = messages.map { ChatTurn(it.role, it.content) }.toMutableList()
            if (msgs.isEmpty()) {
                return listOf(ChatTurn("system", BASE_SYSTEM))
            }
            val budget = max(
                512,
                ((max(192, contextSize - maxTokens - 32)) * CHARS_PER_TOKEN).toInt()
            )

            fun totalChars(): Int = formatChatML(msgs).length

            while (totalChars() > budget && msgs.size > 2) {
                val dropIndex = msgs.indexOfFirst { it.role != "system" }
                if (dropIndex < 0 || dropIndex >= msgs.size - 1) break
                msgs.removeAt(dropIndex)
            }

            while (totalChars() > budget) {
                var bestLength = -1
                var bestIndex = -1
                for (i in msgs.indices) {
                    if (msgs[i].role == "system") continue
                    val len = msgs[i].content.length
                    if (len > bestLength) {
                        bestLength = len
                        bestIndex = i
                    }
                }
                if (bestIndex < 0 || bestLength <= MIN_KEEP_CHARS + TRUNCATION_MARKER.length) break
                val content = msgs[bestIndex].content
                val target = max(MIN_KEEP_CHARS, content.length / 2)
                if (target >= content.length) break
                // Keep the head and the end of the message (useful for a long
                // request whose final lines contain the actual instruction).
                val headLength = (target * 2) / 3
                val tailLength = target - headLength
                val truncated = content.take(headLength) + TRUNCATION_MARKER +
                    if (tailLength > 0) content.takeLast(tailLength) else ""
                if (truncated.length >= content.length) break
                msgs[bestIndex] = ChatTurn(msgs[bestIndex].role, truncated)
            }
            return msgs
        }

        fun cleanGenerated(raw: String): String {
            var text = raw
            var cut = text.length
            for (stop in DEFAULT_STOP) {
                val idx = text.indexOf(stop)
                if (idx >= 0) cut = min(cut, idx)
            }
            return text.substring(0, cut).trim()
        }
    }
}
