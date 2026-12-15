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
import java.util.UUID

class ChatViewModel(app: Application) : AndroidViewModel(app) {

    private val store = ChatStore(app)
    private val engine = LLamaAndroid.get()

    private var generationJob: Job? = null
    private var generationToken = 0L

    /** Messages of the conversation that is currently open. */
    val messages = mutableStateListOf<ChatMessage>()

    /** Saved conversations, newest first, for the ChatGPT-style drawer. */
    val sessions = mutableStateListOf<ChatSession>()

    var activeId by mutableStateOf(UUID.randomUUID().toString())
        private set
    var themeDark by mutableStateOf(store.darkTheme)
        private set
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
        val saved = store.loadSessions().sortedByDescending { it.updatedAt }
        sessions.addAll(saved)

        if (saved.isEmpty()) {
            val legacy = store.loadLegacyMessages()
            if (legacy.isNotEmpty()) {
                val migrated = ChatSession(
                    id = UUID.randomUUID().toString(),
                    title = titleFor(legacy),
                    updatedAt = System.currentTimeMillis(),
                    messages = legacy,
                )
                sessions.add(migrated)
                store.saveSessions(sessions.toList())
            }
            store.clearLegacyMessages()
        }

        sessions.firstOrNull()?.let { session ->
            activeId = session.id
            messages.addAll(session.messages)
        }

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

    fun toggleTheme() {
        themeDark = !themeDark
        store.darkTheme = themeDark
    }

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
        if (prompt.isEmpty() || !ready) return

        if (generating) stop()

        messages.add(ChatMessage("user", prompt))
        persistActive()
        startGeneration()
    }

    fun regenerate() {
        if (generating || !ready) return
        while (messages.lastOrNull()?.role == "assistant") {
            messages.removeAt(messages.lastIndex)
        }
        if (messages.lastOrNull()?.role == "user") {
            persistActive()
            startGeneration()
        }
    }

    private fun startGeneration() {
        val token = ++generationToken
        val sessionId = activeId
        val answerIndex = messages.size

        messages.add(ChatMessage("assistant", ""))
        generating = true
        error = null

        generationJob = viewModelScope.launch {
            val started = System.currentTimeMillis()
            val history = messages.take(answerIndex)
                .filterNot { it.role == "assistant" && it.content.isBlank() }
                .map { ChatMessage(it.role, ChatStore.clean(it.content)) }
            val withSystem = listOf(ChatMessage("system", systemPrompt)) + history
            val builder = StringBuilder()
            var pieces = 0
            try {
                val formatted = engine.formatChat(withSystem, addAssistant = true)
                if (formatted.isEmpty()) {
                    error = "This model has no usable chat template."
                    if (answerIndex < messages.size) messages.removeAt(answerIndex)
                    return@launch
                }
                engine.generate(formatted, maxTokens, sampling).collect { piece ->
                    if (token != generationToken) return@collect
                    builder.append(piece)
                    pieces++
                    if (answerIndex < messages.size) {
                        messages[answerIndex] = ChatMessage("assistant", builder.toString())
                    }
                }
                if (builder.isEmpty() && token == generationToken && answerIndex < messages.size) {
                    messages[answerIndex] = ChatMessage("assistant", "(the model returned an empty reply)")
                }
            } catch (t: Throwable) {
                if (token == generationToken) {
                    error = t.message ?: "Generation failed"
                    if (builder.isEmpty() && answerIndex < messages.size) messages.removeAt(answerIndex)
                }
            } finally {
                if (token == generationToken) {
                    generating = false
                    val seconds = (System.currentTimeMillis() - started) / 1000.0
                    lastTokenCount = pieces
                    tokensPerSecond = if (seconds > 0) pieces / seconds else 0.0
                    if (activeId == sessionId) persistActive()
                }
            }
        }
    }

    fun stop() {
        if (!generating) return
        generationToken++
        engine.stop()
        generationJob?.cancel()
        generationJob = null
        generating = false
        if (messages.lastOrNull()?.role == "assistant" && messages.last().content.isBlank()) {
            messages.removeAt(messages.lastIndex)
        }
        persistActive()
    }

    fun newChat() {
        if (generating) stop()
        persistActive()
        messages.clear()
        activeId = UUID.randomUUID().toString()
        tokensPerSecond = 0.0
        lastTokenCount = 0
    }

    fun openSession(id: String) {
        if (id == activeId) return
        if (generating) stop()
        persistActive()
        val session = sessions.firstOrNull { it.id == id } ?: return
        messages.clear()
        messages.addAll(session.messages)
        activeId = session.id
        tokensPerSecond = 0.0
        lastTokenCount = 0
    }

    fun deleteSession(id: String) {
        if (id == activeId) {
            generationToken++
            engine.stop()
            generationJob?.cancel()
            generationJob = null
            generating = false
            messages.clear()
            activeId = UUID.randomUUID().toString()
            tokensPerSecond = 0.0
            lastTokenCount = 0
        }
        sessions.removeAll { it.id == id }
        store.saveSessions(sessions.toList())
    }

    private fun persistActive() {
        val snapshot = messages.filterNot { it.role == "assistant" && it.content.isBlank() }
        val index = sessions.indexOfFirst { it.id == activeId }
        if (snapshot.isEmpty()) {
            if (index >= 0) sessions.removeAt(index)
        } else {
            val session = ChatSession(activeId, titleFor(snapshot), System.currentTimeMillis(), snapshot)
            if (index >= 0) sessions[index] = session else sessions.add(0, session)
            val ordered = sessions.sortedByDescending { it.updatedAt }
            if (ordered != sessions.toList()) {
                sessions.clear()
                sessions.addAll(ordered)
            }
        }
        store.saveSessions(sessions.toList())
    }

    private fun titleFor(messages: List<ChatMessage>): String {
        val text = messages.firstOrNull { it.role == "user" }
            ?.content
            ?.replace('\n', ' ')
            ?.trim()
            .orEmpty()
        if (text.isBlank()) return "New chat"
        return if (text.length <= 42) text else text.take(42).trimEnd() + "…"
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
        generationToken++
        engine.stop()
        persistActive()
        super.onCleared()
    }
}
