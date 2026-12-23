package com.ilyan.agent

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** Small JSON/prefs persistence layer for chat sessions, settings and the last model. */
class Persistence(context: Context) {
    private val appContext = context.applicationContext
    private val prefs = appContext.getSharedPreferences("ilyan_prefs", Context.MODE_PRIVATE)
    private val chatFile = File(appContext.filesDir, "chats.json")

    fun loadSessions(): List<ChatSession> {
        if (!chatFile.exists()) return emptyList()
        return try {
            val array = JSONArray(chatFile.readText(Charsets.UTF_8))
            val sessions = ArrayList<ChatSession>()
            for (i in 0 until array.length()) {
                val obj = array.optJSONObject(i) ?: continue
                sessions.add(parseSession(obj))
            }
            sessions.sortedByDescending { it.updatedAt }
        } catch (_: Exception) {
            emptyList()
        }
    }

    fun saveSessions(sessions: List<ChatSession>) {
        try {
            val array = JSONArray()
            for (session in sessions) array.put(sessionToJson(session))
            val temp = File(appContext.filesDir, "chats.json.tmp")
            temp.writeText(array.toString(), Charsets.UTF_8)
            if (!temp.renameTo(chatFile)) {
                chatFile.writeText(array.toString(), Charsets.UTF_8)
                temp.delete()
            }
        } catch (_: Exception) {
            // Chat persistence is best-effort; never crash the UI over it.
        }
    }

    private fun parseSession(obj: JSONObject): ChatSession {
        val messages = ArrayList<ChatMessage>()
        val array = obj.optJSONArray("messages") ?: JSONArray()
        for (i in 0 until array.length()) {
            val msg = array.optJSONObject(i) ?: continue
            val traces = ArrayList<ToolTrace>()
            val traceArray = msg.optJSONArray("traces") ?: JSONArray()
            for (j in 0 until traceArray.length()) {
                val trace = traceArray.optJSONObject(j) ?: continue
                traces.add(
                    ToolTrace(
                        name = trace.optString("name", ""),
                        argumentsJson = trace.optString("arguments", ""),
                        result = trace.optString("result", ""),
                        isError = trace.optBoolean("isError", false),
                        isParseError = trace.optBoolean("isParseError", false)
                    )
                )
            }
            messages.add(
                ChatMessage(
                    id = msg.optString("id", newId()),
                    role = msg.optString("role", "assistant"),
                    content = msg.optString("content", ""),
                    traces = traces,
                    streaming = false
                )
            )
        }
        return ChatSession(
            id = obj.optString("id", newId()),
            title = obj.optString("title", "New chat"),
            createdAt = obj.optLong("createdAt", System.currentTimeMillis()),
            updatedAt = obj.optLong("updatedAt", System.currentTimeMillis()),
            messages = messages
        )
    }

    private fun sessionToJson(session: ChatSession): JSONObject {
        val obj = JSONObject()
        obj.put("id", session.id)
        obj.put("title", session.title)
        obj.put("createdAt", session.createdAt)
        obj.put("updatedAt", session.updatedAt)
        val array = JSONArray()
        for (message in session.messages) {
            val msg = JSONObject()
            msg.put("id", message.id)
            msg.put("role", message.role)
            msg.put("content", message.content)
            val traces = JSONArray()
            for (trace in message.traces) {
                val t = JSONObject()
                t.put("name", trace.name)
                t.put("arguments", trace.argumentsJson)
                t.put("result", trace.result)
                t.put("isError", trace.isError)
                t.put("isParseError", trace.isParseError)
                traces.put(t)
            }
            msg.put("traces", traces)
            array.put(msg)
        }
        obj.put("messages", array)
        return obj
    }

    fun loadSettings(): AppSettings = AppSettings(
        agentEnabled = prefs.getBoolean("agent_enabled", true),
        webSearchEnabled = prefs.getBoolean("web_search_enabled", true),
        themeMode = try {
            ThemeMode.valueOf(prefs.getString("theme_mode", ThemeMode.DARK.name) ?: ThemeMode.DARK.name)
        } catch (_: Exception) {
            ThemeMode.DARK
        },
        temperature = prefs.getFloat("temperature", 0.7f).coerceIn(0f, 1.5f),
        maxTokens = prefs.getInt("max_tokens", 512).coerceIn(128, 1024)
    )

    fun saveSettings(settings: AppSettings) {
        prefs.edit()
            .putBoolean("agent_enabled", settings.agentEnabled)
            .putBoolean("web_search_enabled", settings.webSearchEnabled)
            .putString("theme_mode", settings.themeMode.name)
            .putFloat("temperature", settings.temperature)
            .putInt("max_tokens", settings.maxTokens)
            .apply()
    }

    var activeModelPath: String?
        get() = prefs.getString("active_model_path", null)
        set(value) {
            prefs.edit().apply {
                if (value == null) remove("active_model_path") else putString("active_model_path", value)
            }.apply()
        }

    var activeSessionId: String?
        get() = prefs.getString("active_session_id", null)
        set(value) {
            prefs.edit().apply {
                if (value == null) remove("active_session_id") else putString("active_session_id", value)
            }.apply()
        }

    companion object {
        fun newId(): String = java.util.UUID.randomUUID().toString()
    }
}
