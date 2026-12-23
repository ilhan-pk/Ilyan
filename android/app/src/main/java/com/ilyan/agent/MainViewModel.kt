package com.ilyan.agent

import android.app.Application
import android.net.Uri
import android.os.SystemClock
import androidx.compose.runtime.Immutable
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.isActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.Locale

@Immutable
data class UiState(
    val ready: Boolean = false,
    val models: List<ModelInfo> = emptyList(),
    val activeModel: ModelInfo? = null,
    val loadingModel: Boolean = false,
    val loadingModelName: String? = null,
    val loadProgress: Float = 0f,
    val importing: Boolean = false,
    val importProgress: Float = 0f,
    val sessions: List<ChatSession> = emptyList(),
    val currentSessionId: String? = null,
    val messages: List<ChatMessage> = emptyList(),
    val generating: Boolean = false,
    val askTurns: List<AskTurn> = emptyList(),
    val askPending: Boolean = false,
    val settings: AppSettings = AppSettings(),
    val errorMessage: String? = null,
    val freeBytes: Long = 0L,
    val screen: Screen = Screen.CHAT
)

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val persistence = Persistence(application)
    private val repository = ModelRepository(application)
    private val engine = LlamaEngine()
    private val agent = IlyanAgent(
        engine,
        java.io.File(application.filesDir, "agent_memory.json").absolutePath
    )
    private val cleanupScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var generationJob: Job? = null
    private var importJob: Job? = null
    private var askJob: Job? = null
    private var askGeneration = 0

    private val _ui = MutableStateFlow(UiState(settings = persistence.loadSettings()))
    val ui: StateFlow<UiState> = _ui.asStateFlow()

    init {
        val sessions = persistence.loadSessions()
        val savedId = persistence.activeSessionId
        val session = sessions.firstOrNull { it.id == savedId } ?: sessions.firstOrNull()
        _ui.update {
            it.copy(
                sessions = sessions,
                currentSessionId = session?.id,
                messages = session?.messages ?: emptyList()
            )
        }
        viewModelScope.launch {
            val models = repository.listModels()
            val activePath = persistence.activeModelPath
            val active = models.firstOrNull { it.path == activePath }
            _ui.update { it.copy(ready = true, models = models, freeBytes = repository.availableBytes()) }
            if (active != null) {
                loadModel(active)
            } else if (activePath != null) {
                persistence.activeModelPath = null
            }
        }
    }

    fun clearError() {
        _ui.update { it.copy(errorMessage = null) }
    }

    fun setScreen(screen: Screen) {
        _ui.update { it.copy(screen = screen, errorMessage = null) }
        if (screen == Screen.MODELS) refreshModels()
    }

    private fun refreshModels() {
        viewModelScope.launch {
            val models = repository.listModels()
            _ui.update { it.copy(models = models, freeBytes = repository.availableBytes()) }
        }
    }

    fun importModel(uri: Uri) {
        val state = _ui.value
        if (state.importing || state.loadingModel) return
        if (state.generating) stopGeneration()
        _ui.update { it.copy(importing = true, importProgress = 0f, errorMessage = null) }
        importJob = viewModelScope.launch {
            try {
                val info = repository.importModel(uri) { progress ->
                    _ui.update { it.copy(importProgress = progress) }
                }
                val models = repository.listModels()
                _ui.update {
                    it.copy(
                        importing = false,
                        importProgress = 1f,
                        models = models,
                        freeBytes = repository.availableBytes()
                    )
                }
                loadModel(info)
            } catch (e: CancellationException) {
                _ui.update {
                    it.copy(
                        importing = false,
                        importProgress = 0f,
                        errorMessage = null
                    )
                }
                throw e
            } catch (t: Throwable) {
                _ui.update {
                    it.copy(
                        importing = false,
                        importProgress = 0f,
                        freeBytes = repository.availableBytes(),
                        errorMessage = "Import failed: ${t.message ?: t.javaClass.simpleName}"
                    )
                }
            }
        }
    }

    fun cancelImport() {
        importJob?.cancel()
        importJob = null
    }

    fun loadModel(info: ModelInfo) {
        val state = _ui.value
        if (state.loadingModel || state.importing) return
        if (state.generating) stopGeneration()
        askJob?.cancel()
        persistence.activeModelPath = info.path
        _ui.update {
            it.copy(
                loadingModel = true,
                loadingModelName = info.name,
                loadProgress = 0f,
                activeModel = null,
                errorMessage = null
            )
        }
        viewModelScope.launch {
            try {
                engine.load(
                    modelPath = info.path,
                    contextSize = LlamaEngine.DEFAULT_CONTEXT,
                    threads = LlamaEngine.defaultThreads()
                ) { progress ->
                    _ui.update { it.copy(loadProgress = progress) }
                }
                _ui.update {
                    it.copy(
                        loadingModel = false,
                        loadingModelName = null,
                        loadProgress = 1f,
                        activeModel = info,
                        screen = Screen.CHAT
                    )
                }
            } catch (e: CancellationException) {
                throw e
            } catch (t: Throwable) {
                persistence.activeModelPath = null
                _ui.update {
                    it.copy(
                        loadingModel = false,
                        loadingModelName = null,
                        loadProgress = 0f,
                        activeModel = null,
                        errorMessage = "Could not load model: ${t.message ?: t.javaClass.simpleName}"
                    )
                }
            }
        }
    }

    fun deleteModel(info: ModelInfo) {
        viewModelScope.launch {
            if (_ui.value.generating) stopGeneration()
            if (engine.loadedPath == info.path || _ui.value.activeModel?.path == info.path) {
                engine.unload()
                persistence.activeModelPath = null
                _ui.update {
                    it.copy(
                        activeModel = null,
                        loadingModel = false,
                        loadingModelName = null,
                        loadProgress = 0f
                    )
                }
            }
            repository.deleteModel(info)
            val models = repository.listModels()
            _ui.update {
                it.copy(models = models, freeBytes = repository.availableBytes())
            }
        }
    }

    // ------------------------------------------------------- Ask Anything
    fun openAskAnything() {
        if (_ui.value.generating) stopGeneration()
        _ui.update { it.copy(screen = Screen.ASK, errorMessage = null) }
        if (_ui.value.askTurns.isEmpty() && !_ui.value.askPending) {
            askNextQuestion()
        }
    }

    fun answerAsk(raw: String) {
        val content = raw.trim()
        val state = _ui.value
        if (content.isEmpty() || state.askPending) return
        val turns = state.askTurns.toMutableList()
        val index = turns.indexOfLast { it.answer == null && !it.skipped }
        if (index < 0) return
        turns[index] = turns[index].copy(answer = content)
        _ui.update { it.copy(askTurns = turns) }
        askNextQuestion()
    }

    fun skipAsk() {
        if (_ui.value.askPending) return
        val turns = _ui.value.askTurns.toMutableList()
        val index = turns.indexOfLast { it.answer == null && !it.skipped }
        if (index < 0) return
        turns[index] = turns[index].copy(skipped = true)
        _ui.update { it.copy(askTurns = turns) }
        askNextQuestion()
    }

    fun restartAsk() {
        askGeneration++
        askJob?.cancel()
        _ui.update { it.copy(askTurns = emptyList(), askPending = false) }
        askNextQuestion()
    }

    private fun askNextQuestion() {
        if (!engine.isLoaded) return
        val turns = _ui.value.askTurns
        val generation = ++askGeneration
        askJob?.cancel()
        _ui.update { it.copy(askPending = true) }
        askJob = viewModelScope.launch {
            val reply = try {
                engine.generate(
                    messages = buildAskPrompt(turns),
                    settings = _ui.value.settings,
                    temperatureOverride = 0.9f
                ) { }
            } catch (e: CancellationException) {
                throw e
            } catch (_: Throwable) {
                ""
            }
            if (!isActive || generation != askGeneration) return@launch
            val question = extractAskQuestion(reply)
            _ui.update {
                it.copy(
                    askPending = false,
                    askTurns = it.askTurns + AskTurn(Persistence.newId(), question)
                )
            }
        }
    }

    private fun buildAskPrompt(turns: List<AskTurn>): List<ChatTurn> {
        val messages = ArrayList<ChatTurn>()
        messages.add(ChatTurn("system", AgentPrompt.askMeSystem()))
        if (turns.isEmpty()) {
            messages.add(
                ChatTurn("user", "Ask me anything. Start with one short, interesting question.")
            )
            return messages
        }
        for (turn in turns) {
            messages.add(ChatTurn("assistant", turn.question))
            turn.answer?.let { messages.add(ChatTurn("user", it)) }
            if (turn.skipped) messages.add(ChatTurn("user", "(skipped)"))
        }
        messages.add(
            ChatTurn(
                "user",
                "Ask your next question now - just one short question, no list, no tools."
            )
        )
        return messages
    }

    private fun extractAskQuestion(raw: String): String {
        var text = AgentParser.cleanFinalText(raw).trim()
        text = text.lines()
            .filterNot { it.trim().uppercase(Locale.US).startsWith("TOOL:") }
            .joinToString(" ")
            .trim()
        text = text.removePrefix("Question:").trim().trim('"', '\'')
        if (text.isEmpty()) return FALLBACK_ASK_QUESTIONS.first()
        val mark = text.indexOf('?')
        text = if (mark >= 0) {
            text.substring(0, mark + 1)
        } else {
            text.lineSequence().firstOrNull().orEmpty().trim().trimEnd('.', '!') + "?"
        }
        text = text.replace(Regex("""^[\s\-*•\d.)]+"""), "").trim()
        if (text.length > 220) text = text.take(217).trimEnd() + "…"
        return text.ifBlank { FALLBACK_ASK_QUESTIONS.first() }
    }

    fun newChat() {
        if (_ui.value.generating) stopGeneration()
        persistence.activeSessionId = null
        _ui.update {
            it.copy(
                currentSessionId = null,
                messages = emptyList(),
                screen = Screen.CHAT,
                errorMessage = null
            )
        }
    }

    fun selectSession(id: String) {
        if (_ui.value.generating) stopGeneration()
        val session = _ui.value.sessions.firstOrNull { it.id == id } ?: return
        persistence.activeSessionId = id
        _ui.update {
            it.copy(
                currentSessionId = id,
                messages = session.messages,
                screen = Screen.CHAT,
                errorMessage = null
            )
        }
    }

    fun deleteSession(id: String) {
        if (_ui.value.currentSessionId == id && _ui.value.generating) stopGeneration()
        _ui.update { state ->
            val deletingCurrent = state.currentSessionId == id
            state.copy(
                sessions = state.sessions.filterNot { it.id == id },
                currentSessionId = if (deletingCurrent) null else state.currentSessionId,
                messages = if (deletingCurrent) emptyList() else state.messages
            )
        }
        val state = _ui.value
        persistence.saveSessions(state.sessions)
        if (state.currentSessionId == null) persistence.activeSessionId = null
    }

    fun clearAllChats() {
        if (_ui.value.generating) stopGeneration()
        persistence.saveSessions(emptyList())
        persistence.activeSessionId = null
        _ui.update {
            it.copy(
                sessions = emptyList(),
                currentSessionId = null,
                messages = emptyList()
            )
        }
    }

    fun updateSettings(settings: AppSettings) {
        persistence.saveSettings(settings)
        _ui.update { it.copy(settings = settings) }
    }

    fun sendMessage(raw: String) {
        val content = raw.trim()
        val state = _ui.value
        if (content.isEmpty() || state.generating) return
        if (state.importing || state.loadingModel) return
        if (state.activeModel == null || !engine.isLoaded) {
            _ui.update { it.copy(errorMessage = "Please load a GGUF model first.") }
            return
        }

        val history = state.messages
            .filter { !it.streaming && (it.role == "user" || it.role == "assistant") && it.content.isNotBlank() }
            .map { ChatTurn(it.role, it.content) }

        val now = System.currentTimeMillis()
        val currentId = state.currentSessionId ?: Persistence.newId()
        val existingSession = state.sessions.firstOrNull { it.id == currentId }
        val title = content.replace(Regex("""\s+"""), " ").trim().take(44).ifBlank { "New chat" }
        val session = existingSession?.copy(updatedAt = now)
            ?: ChatSession(currentId, title, now, now, emptyList())

        val userMessage = ChatMessage(Persistence.newId(), "user", content)
        val assistantId = Persistence.newId()
        val assistantMessage = ChatMessage(assistantId, "assistant", "", emptyList(), streaming = true)

        val sessions = (state.sessions.filterNot { it.id == currentId } + session)
            .sortedByDescending { it.updatedAt }
        persistence.activeSessionId = currentId

        _ui.update {
            it.copy(
                currentSessionId = currentId,
                sessions = sessions,
                messages = state.messages + userMessage + assistantMessage,
                generating = true,
                errorMessage = null
            )
        }

        val settings = _ui.value.settings
        generationJob = viewModelScope.launch {
            var lastPublish = 0L
            var lastTraces: List<ToolTrace> = emptyList()
            try {
                val result = agent.run(content, history, settings) { partial, traces ->
                    // Batch streaming updates so fast token loops don't force a
                    // full list copy + Compose recomposition for every token.
                    val now = SystemClock.uptimeMillis()
                    if (traces != lastTraces || partial.isBlank() ||
                        now - lastPublish >= STREAM_UPDATE_INTERVAL_MS
                    ) {
                        lastPublish = now
                        lastTraces = traces
                        updateAssistant(assistantId) {
                            it.copy(content = partial, traces = traces, streaming = true)
                        }
                    }
                }
                updateAssistant(assistantId) {
                    it.copy(
                        content = result.answer.ifBlank { "Sorry, I could not generate an answer." },
                        traces = result.traces,
                        streaming = false
                    )
                }
            } catch (e: CancellationException) {
                updateAssistant(assistantId) { msg ->
                    val text = if (msg.content.isBlank()) "Stopped." else msg.content
                    msg.copy(content = text, streaming = false)
                }
            } catch (t: Throwable) {
                updateAssistant(assistantId) { msg ->
                    val error = "Error: ${t.message ?: t.javaClass.simpleName}"
                    msg.copy(
                        content = if (msg.content.isBlank()) error else msg.content + "\n\n" + error,
                        streaming = false
                    )
                }
            } finally {
                _ui.update { it.copy(generating = false) }
                persistCurrentSession()
            }
        }
    }

    fun regenerateLast() {
        val state = _ui.value
        if (state.generating) return
        val messages = state.messages.toMutableList()
        val lastAssistant = messages.indexOfLast { it.role == "assistant" }
        if (lastAssistant < 0) return
        val lastUser = (lastAssistant - 1 downTo 0).firstOrNull { messages[it].role == "user" } ?: return
        val content = messages[lastUser].content
        _ui.update { it.copy(messages = messages.subList(0, lastUser)) }
        sendMessage(content)
    }

    fun stopGeneration() {
        engine.cancel()
        generationJob?.cancel()
    }

    private fun updateAssistant(id: String, transform: (ChatMessage) -> ChatMessage) {
        _ui.update { state ->
            val index = state.messages.indexOfFirst { it.id == id }
            if (index < 0) {
                state
            } else {
                val messages = state.messages.toMutableList()
                messages[index] = transform(messages[index])
                state.copy(messages = messages)
            }
        }
    }

    private fun persistCurrentSession() {
        val state = _ui.value
        val id = state.currentSessionId ?: return
        val messages = state.messages
            .filterNot { it.streaming && it.content.isBlank() && it.traces.isEmpty() }
            .map { it.copy(streaming = false) }
        if (messages.isEmpty()) return
        val now = System.currentTimeMillis()
        val existing = state.sessions.firstOrNull { it.id == id }
        val title = existing?.title?.takeIf { it.isNotBlank() }
            ?: messages.firstOrNull { it.role == "user" }?.content
                ?.replace(Regex("""\s+"""), " ")?.trim()?.take(44)
            ?: "New chat"
        val updated = ChatSession(
            id = id,
            title = title.ifBlank { "New chat" },
            createdAt = existing?.createdAt ?: now,
            updatedAt = now,
            messages = messages
        )
        val sessions = (state.sessions.filterNot { it.id == id } + updated)
            .sortedByDescending { it.updatedAt }
        _ui.update { it.copy(sessions = sessions) }
        persistence.saveSessions(sessions)
    }

    override fun onCleared() {
        super.onCleared()
        generationJob?.cancel()
        askJob?.cancel()
        engine.cancel()
        cleanupScope.launch { engine.unload() }
    }

    companion object {
        private const val STREAM_UPDATE_INTERVAL_MS = 80L
        private val FALLBACK_ASK_QUESTIONS = listOf(
            "What's something you've been curious about lately?",
            "If you could learn any skill instantly, what would it be?",
            "What's a small thing that made your day better recently?"
        )
    }
}
