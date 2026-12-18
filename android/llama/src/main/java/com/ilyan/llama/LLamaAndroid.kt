package com.ilyan.llama

import android.util.Log
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.withContext
import java.util.concurrent.Executors
import kotlin.concurrent.thread

/** One chat turn handed to llama.cpp. */
data class ChatMessage(val role: String, val content: String)

/** Sampling settings mirrored in the app's settings sheet. */
data class Sampling(
    val temperature: Float = 0.8f,
    val topP: Float = 0.95f,
    val topK: Int = 40,
    val minP: Float = 0.05f,
    val repeatPenalty: Float = 1.0f,   // 1.0 = disabled
    val repeatLastN: Int = 64,
    val seed: Long = -1L,              // -1 = random each reply
)

/**
 * Single instance wrapper around llama.cpp. All native calls run on one dedicated
 * thread, which keeps the KV cache and model state consistent.
 */
class LLamaAndroid private constructor() {
    private val tag = "LLamaAndroid"

    private val runLoop: CoroutineDispatcher = Executors.newSingleThreadExecutor { runnable ->
        thread(start = false, name = "ilyan-native") {
            System.loadLibrary("ilyan-llama")
            logToAndroid()
            backendInit()
            Log.i(tag, "native backend ready")
            runnable.run()
        }.apply {
            uncaughtExceptionHandler = Thread.UncaughtExceptionHandler { _, error ->
                Log.e(tag, "native thread crashed", error)
            }
        }
    }.asCoroutineDispatcher()

    private var modelPtr = 0L
    private var contextPtr = 0L
    private var batchPtr = 0L
    private var nCtx = 2048

    val isLoaded: Boolean get() = modelPtr != 0L && contextPtr != 0L

    private external fun logToAndroid()
    private external fun backendInit()
    private external fun backendFree()
    private external fun systemInfo(): String

    private external fun loadModel(path: String): Long
    private external fun freeModel(model: Long)
    private external fun newContext(model: Long, nCtx: Int, nThreads: Int): Long
    private external fun freeContext(context: Long)
    private external fun newBatch(nTokens: Int): Long
    private external fun freeBatch(batch: Long)
    private external fun newSampler(
        model: Long, temp: Float, topP: Float, topK: Int,
        repeatPenalty: Float, repeatLastN: Int, seed: Long, minP: Float,
    ): Long
    private external fun freeSampler(sampler: Long)

    private external fun applyTemplate(
        model: Long, template: String?, roles: Array<String>,
        contents: Array<String>, addAssistant: Boolean,
    ): String

    private external fun requestStop()
    private external fun completionInit(context: Long, batch: Long, text: String, maxTokens: Int): Int
    private external fun completionLoop(
        context: Long, batch: Long, sampler: Long, maxTokens: Int, nCur: Int,
    ): String?
    private external fun kvCacheClear(context: Long)

    suspend fun load(path: String, contextSize: Int = 2048, threads: Int = 0) = withContext(runLoop) {
        unloadInternal()

        // Phones report all cores, but the little ones only slow llama.cpp down.
        val nThreads = if (threads > 0) threads
        else (Runtime.getRuntime().availableProcessors() - 1).coerceIn(2, 4)

        val model = loadModel(path)
        if (model == 0L) throw IllegalStateException("Could not load model")
        val context = newContext(model, contextSize, nThreads)
        if (context == 0L) {
            freeModel(model)
            throw IllegalStateException("Could not create context")
        }
        val batch = newBatch(512)
        if (batch == 0L) {
            freeContext(context)
            freeModel(model)
            throw IllegalStateException("Could not create batch")
        }

        modelPtr = model
        contextPtr = context
        batchPtr = batch
        nCtx = contextSize
        Log.i(tag, "model loaded: $path")
    }

    suspend fun formatChat(
        messages: List<ChatMessage>,
        addAssistant: Boolean = true,
        template: String? = null,
    ): String = withContext(runLoop) {
        if (modelPtr == 0L) return@withContext ""
        applyTemplate(
            modelPtr,
            template,
            messages.map { it.role }.toTypedArray(),
            messages.map { it.content }.toTypedArray(),
            addAssistant,
        )
    }

    /** Streams generated pieces for [prompt] (already formatted with the chat template). */
    fun generate(prompt: String, maxTokens: Int, sampling: Sampling): Flow<String> = flow {
        if (modelPtr == 0L || contextPtr == 0L) return@flow

        val seed = if (sampling.seed >= 0) sampling.seed else System.nanoTime().toUInt().toLong()
        val sampler = newSampler(
            modelPtr, sampling.temperature, sampling.topP, sampling.topK,
            sampling.repeatPenalty, sampling.repeatLastN, seed, sampling.minP,
        )
        try {
            val start = completionInit(contextPtr, batchPtr, prompt, maxTokens)
            if (start < 0) return@flow
            var generated = 0
            while (generated < maxTokens) {
                val piece = completionLoop(contextPtr, batchPtr, sampler, maxTokens, start + generated)
                    ?: break
                if (piece.isNotEmpty()) emit(piece)
                generated++
            }
        } finally {
            freeSampler(sampler)
            kvCacheClear(contextPtr)
        }
    }.flowOn(runLoop)

    fun stop() {
        requestStop()
    }

    suspend fun unload() = withContext(runLoop) { unloadInternal() }

    suspend fun info(): String = withContext(runLoop) { systemInfo() }

    fun contextSize(): Int = nCtx

    private fun unloadInternal() {
        if (batchPtr != 0L) { freeBatch(batchPtr); batchPtr = 0L }
        if (contextPtr != 0L) { freeContext(contextPtr); contextPtr = 0L }
        if (modelPtr != 0L) { freeModel(modelPtr); modelPtr = 0L }
    }

    companion object {
        private val instance: LLamaAndroid by lazy { LLamaAndroid() }

        fun get(): LLamaAndroid = instance
    }
}
