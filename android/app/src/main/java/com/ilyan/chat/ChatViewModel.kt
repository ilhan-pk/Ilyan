package com.ilyan.chat

import android.app.Application
import android.net.Uri
import android.provider.OpenableColumns
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.ilyan.llama.ChatMessage
import com.ilyan.llama.LLamaAndroid
import com.ilyan.llama.Sampling
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

class ChatViewModel(app: Application) : AndroidViewModel(app) {

    private val store = ChatStore(app)
    private val engine = LLamaAndroid.get()
    private var generationJob: Job? = null

    val messages = mutableStateListOf<ChatMessage>()

    var modelName by mutableStateOf<String?>(store.modelName)
        private set
    var loading by mutableStateOf(false)
        private set
    var loadingText by mutableStateOf("")
        private set
    var generating by mutableStateOf(false)
        private set
    var error by mutableStateOf<String?>(null)
        private set
    var backend by mutableStateOf("")
        private set
    var tokensPerSecond by mutableStateOf(0.0)
        private set
    var lastTokenCount by mutableStateOf(0)
        private set
    var contextSize by mutableStateOf(store.contextSize)
        private set
    var maxTokens by mutableStateOf(store.maxTokens)
        private set
    var systemPrompt by mutableStateOf(store.systemPrompt)
        private set
    var sampling by mutableStateOf(store.sampling)
        private set

    val ready: Boolean get() = modelName != null && !loading

    init {
        messages.addAll(store.loadMessages())
        val path = store.modelPath
        if (path != null && File(path).exists()) {
            loadModel(path, store.modelName ?: File(path).name)
        } else if (path != null) {
            error = "The saved model file is gone. Pick it again."
        }
        viewModelScope.launch {
            runCatching { backend = engine.info() }
        }
    }

    fun dismissError() { error = null }

    fun pickModel(uri: Uri) {
        viewModelScope.launch {
            loading = true
            error = null
            loadingText = "Copying model..."
            try {
                val name = (displayName(uri) ?: "model.gguf")
                    .substringAfterLast('/')
                    .substringAfterLast('\\')
                    .take(80)
                    .ifBlank { "model.gguf" }
                val target = File(store.modelsDir, name)
                withContext(Dispatchers.IO) {
                    val input = getApplication<Application>().contentResolver.openInputStream(uri)
                        ?: throw IllegalStateException("Cannot read that file")
                    input.use { source ->
                        target.outputStream().use { sink -> source.copyTo(sink, 1 shl 20) }
                    }
                }
                store.modelPath = target.absolutePath
                store.modelName = name
                modelName = name
                loadModel(target.absolutePath, name)
            } catch (t: Throwable) {
                loading = false
                error = "Could not open model: ${t.message}"
            }
        }
    }

    private fun loadModel(path: String, name: String?) {
        viewModelScope.launch {
            loading = true
            loadingText = "Loading ${name ?: "model"}..."
            try {
                engine.load(path, store.contextSize, store.threads)
                modelName = name ?: File(path).name
                store.modelName = modelName
                backend = engine.info()
            } catch (t: Throwable) {
                error = t.message ?: "Model failed to load"
            } finally {
                loading = false
            }
        }
    }

    fun send(text: String) {
        val prompt = text.trim()
        if (prompt.isEmpty() || generating || !ready) return

        messages.add(ChatMessage("user", prompt))
        val answerIndex = messages.size
        messages.add(ChatMessage("assistant", ""))
        generating = true
        error = null

        generationJob = viewModelScope.launch {
            val started = System.currentTimeMillis()
            val history = messages.take(answerIndex)
                .map { ChatMessage(it.role, ChatStore.clean(it.content)) }
            val withSystem = listOf(ChatMessage("system", store.systemPrompt)) + history
            val builder = StringBuilder()
            var pieces = 0
            try {
                val formatted = engine.formatChat(withSystem, addAssistant = true)
                if (formatted.isEmpty()) {
                    error = "This model has no usable chat template."
                    return@launch
                }
                engine.generate(formatted, store.maxTokens, store.sampling).collect { piece ->
                    builder.append(piece)
                    pieces++
                    // "New chat" may clear the list while the native loop finishes.
                    if (answerIndex < messages.size) {
                        messages[answerIndex] = ChatMessage("assistant", builder.toString())
                    }
                }
            } catch (t: Throwable) {
                error = t.message ?: "Generation failed"
            } finally {
                generating = false
                val seconds = (System.currentTimeMillis() - started) / 1000.0
                lastTokenCount = pieces
                tokensPerSecond = if (seconds > 0) pieces / seconds else 0.0
                store.saveMessages(messages.toList())
            }
        }
    }

    fun stop() {
        engine.stop()
        generationJob?.cancel()
        generating = false
    }

    fun newChat() {
        stop()
        messages.clear()
        store.clearMessages()
        tokensPerSecond = 0.0
        lastTokenCount = 0
    }

    fun updateSampling(value: Sampling) {
        sampling = value
        store.sampling = value
    }

    fun updateMaxTokens(value: Int) {
        maxTokens = value
        store.maxTokens = value
    }

    fun updateSystemPrompt(value: String) {
        systemPrompt = value
        store.systemPrompt = value
    }

    fun updateContextSize(value: Int) {
        contextSize = value
        store.contextSize = value
        val path = store.modelPath
        if (path != null && File(path).exists()) loadModel(path, modelName)
    }

    fun unload() {
        viewModelScope.launch {
            engine.unload()
            modelName = null
            store.modelName = null
        }
    }

    private fun displayName(uri: Uri): String? = runCatching {
        getApplication<Application>().contentResolver
            .query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { cursor ->
                if (cursor.moveToFirst()) cursor.getString(0) else null
            }
    }.getOrNull()

    override fun onCleared() {
        stop()
        super.onCleared()
    }
}
