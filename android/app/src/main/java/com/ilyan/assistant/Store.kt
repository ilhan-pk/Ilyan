package com.ilyan.assistant

import android.content.Context
import android.content.SharedPreferences
import com.ilyan.llama.ChatMessage
import com.ilyan.llama.Sampling
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** One saved conversation listed on the home screen. */
data class ChatSession(
    val id: String,
    val title: String,
    val updatedAt: Long,
    val messages: List<ChatMessage>,
)

/** Plain-file storage for chats, model path and sampler settings. No Room, no extra deps. */
class HistoryStore(context: Context) {

    private val prefs: SharedPreferences =
        context.getSharedPreferences("ilyan_assistant", Context.MODE_PRIVATE)
    private val sessionsFile = File(context.filesDir, "assistant_chats.json")
    val modelsDir: File = File(context.filesDir, "models").apply { mkdirs() }

    var modelPath: String?
        get() = prefs.getString("model_path", null)
        set(value) = prefs.edit().putString("model_path", value).apply()

    var modelName: String?
        get() = prefs.getString("model_name", null)
        set(value) = prefs.edit().putString("model_name", value).apply()

    var systemPrompt: String
        get() = prefs.getString("system_prompt", DEFAULT_SYSTEM) ?: DEFAULT_SYSTEM
        set(value) = prefs.edit().putString("system_prompt", value).apply()

    var contextSize: Int
        get() = prefs.getInt("context_size", 4096)
        set(value) = prefs.edit().putInt("context_size", value).apply()

    var maxTokens: Int
        get() = prefs.getInt("max_tokens", 512)
        set(value) = prefs.edit().putInt("max_tokens", value).apply()

    var threads: Int
        get() = prefs.getInt("threads", 0)
        set(value) = prefs.edit().putInt("threads", value).apply()

    var voiceEnabled: Boolean
        get() = prefs.getBoolean("voice_enabled", true)
        set(value) = prefs.edit().putBoolean("voice_enabled", value).apply()

    var sampling: Sampling
        get() = Sampling(
            temperature = prefs.getFloat("temp", 0.80f),
            topP = prefs.getFloat("top_p", 0.95f),
            topK = prefs.getInt("top_k", 40),
            minP = prefs.getFloat("min_p", 0.05f),
            repeatPenalty = prefs.getFloat("repeat_penalty", 1.00f),
            repeatLastN = prefs.getInt("repeat_last_n", 64),
            seed = prefs.getLong("seed", -1L),
        )
        set(value) = prefs.edit()
            .putFloat("temp", value.temperature)
            .putFloat("top_p", value.topP)
            .putInt("top_k", value.topK)
            .putFloat("min_p", value.minP)
            .putFloat("repeat_penalty", value.repeatPenalty)
            .putInt("repeat_last_n", value.repeatLastN)
            .putLong("seed", value.seed)
            .apply()

    fun loadSessions(): List<ChatSession> {
        if (!sessionsFile.exists()) return emptyList()
        return runCatching {
            val array = JSONArray(sessionsFile.readText())
            (0 until array.length()).mapNotNull { i ->
                val row = array.optJSONObject(i) ?: return@mapNotNull null
                val messages = row.optJSONArray("messages") ?: JSONArray()
                val list = (0 until messages.length()).mapNotNull inner@{ j ->
                    val m = messages.optJSONObject(j) ?: return@inner null
                    ChatMessage(
                        m.optString("role", "user"),
                        clean(m.optString("content", "")),
                    )
                }
                if (list.isEmpty()) return@mapNotNull null
                ChatSession(
                    id = row.optString("id").ifBlank { "session-$i" },
                    title = row.optString("title").ifBlank { "Chat" },
                    updatedAt = row.optLong("updated"),
                    messages = list,
                )
            }
        }.getOrDefault(emptyList())
    }

    fun saveSessions(sessions: List<ChatSession>) {
        runCatching {
            val array = JSONArray()
            sessions.forEach { session ->
                val messages = JSONArray()
                session.messages.forEach { message ->
                    messages.put(JSONObject().put("role", message.role).put("content", message.content))
                }
                array.put(
                    JSONObject()
                        .put("id", session.id)
                        .put("title", session.title)
                        .put("updated", session.updatedAt)
                        .put("messages", messages),
                )
            }
            sessionsFile.writeText(array.toString())
        }
    }

    companion object {
        /** Old chats or leaked output can carry ChatML markers; never feed them back. */
        fun clean(text: String): String = text
            .replace("<|im_start|>", "")
            .replace("<|im_end|>", "")
            .replace("<|endoftext|>", "")
            .replace("<|end_of_text|>", "")

        const val DEFAULT_SYSTEM =
            "You are Ilyan, a small helpful AI assistant created by Ilhan. " +
                "Be friendly, honest and clear. If you are not sure about something, say so."
    }
}
