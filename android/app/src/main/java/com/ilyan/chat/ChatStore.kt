package com.ilyan.chat

import android.content.Context
import com.ilyan.llama.ChatMessage
import com.ilyan.llama.Sampling
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** Small settings + chat-history store. Uses plain files so the app has no heavy deps. */
class ChatStore(private val context: Context) {

    private val prefs = context.getSharedPreferences("ilyan", Context.MODE_PRIVATE)
    private val historyFile = File(context.filesDir, "chat.json")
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
        get() = prefs.getInt("context_size", 2048)
        set(value) = prefs.edit().putInt("context_size", value).apply()

    var maxTokens: Int
        get() = prefs.getInt("max_tokens", 512)
        set(value) = prefs.edit().putInt("max_tokens", value).apply()

    var threads: Int
        get() = prefs.getInt("threads", 0)
        set(value) = prefs.edit().putInt("threads", value).apply()

    var sampling: Sampling
        get() = Sampling(
            temperature = prefs.getFloat("temp", 0.7f),
            topP = prefs.getFloat("top_p", 0.9f),
            topK = prefs.getInt("top_k", 40),
            repeatPenalty = prefs.getFloat("repeat_penalty", 1.1f),
            repeatLastN = prefs.getInt("repeat_last_n", 64),
        )
        set(value) = prefs.edit()
            .putFloat("temp", value.temperature)
            .putFloat("top_p", value.topP)
            .putInt("top_k", value.topK)
            .putFloat("repeat_penalty", value.repeatPenalty)
            .putInt("repeat_last_n", value.repeatLastN)
            .apply()

    fun loadMessages(): List<ChatMessage> {
        if (!historyFile.exists()) return emptyList()
        return runCatching {
            val array = JSONArray(historyFile.readText())
            (0 until array.length()).map { i ->
                val row = array.getJSONObject(i)
                ChatMessage(row.getString("role"), clean(row.getString("content")))
            }
        }.getOrDefault(emptyList())
    }

    fun saveMessages(messages: List<ChatMessage>) {
        runCatching {
            val array = JSONArray()
            messages.forEach { message ->
                array.put(JSONObject().put("role", message.role).put("content", message.content))
            }
            historyFile.writeText(array.toString())
        }
    }

    fun clearMessages() {
        historyFile.delete()
    }

    companion object {
        /** Old chats can contain leaked ChatML markers; never feed them back. */
        fun clean(text: String): String = text
            .replace("<|im_start|>", "")
            .replace("<|im_end|>", "")
            .replace("<|endoftext|>", "")

        const val DEFAULT_SYSTEM =
            "You are Ilyan, a small helpful AI assistant created by Ilhan. " +
                "Be friendly, honest and clear. If you are not sure about something, say so."
    }
}
