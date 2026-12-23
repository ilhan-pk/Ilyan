package com.ilyan.agent

import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/**
 * Robust parser for Ilyan's one-line `TOOL: {...}` protocol.
 *
 * Mirrors agent/tools.py so the Android app and the Python interface accept the
 * same tool calls, including fenced/multi-line JSON, `<tool_call>` tags,
 * JSON arrays, bare JSON objects, common model-invented aliases and the
 * `TOOL: calculator(17 * 6)` shorthand.
 */
object AgentParser {
    data class ParsedCall(val name: String, val arguments: JSONObject)

    private val TOOL_TAG = Regex(
        """<tool_call>\s*(.*?)\s*</tool_call>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val TOOL_TAG_BLOCK = Regex(
        """<tool_call\b[^>]*>.*?</tool_call>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val TOOL_TAG_OPEN = Regex(
        """<tool_call\b.*""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val TOOL_LINE = Regex("""(?im)^\s*(?:TOOL|ACTION)\s*:\s*(.+?)\s*$""")
    private val TOOL_MARKER = Regex("""(?is)(?:TOOL|ACTION)\s*:""")
    private val TOOL_FUNC = Regex("""(?is)^\s*(?:TOOL|ACTION)\s*:\s*([A-Za-z_][\w-]*)\s*\((.*)\)\s*$""")
    private val FENCE = Regex("""^```(?:json)?\s*|\s*```$""", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE))

    private val PLACEHOLDER_TOOLS = setOf(
        "tool_name", "tool", "system", "function", "none", "null"
    )

    val KNOWN_TOOLS = setOf(
        "calculator", "python", "get_datetime", "web_search", "fetch_url",
        "weather", "remember", "recall", "forget"
    )

    private val ALIASES = mapOf(
        "calculator" to "calculator",
        "calc" to "calculator",
        "calculate" to "calculator",
        "math" to "calculator",
        "arithmetic" to "calculator",
        "python" to "python",
        "run_python" to "python",
        "python_exec" to "python",
        "exec_python" to "python",
        "get_datetime" to "get_datetime",
        "datetime" to "get_datetime",
        "date_time" to "get_datetime",
        "get_date" to "get_datetime",
        "get_time" to "get_datetime",
        "current_time" to "get_datetime",
        "current_date" to "get_datetime",
        "date" to "get_datetime",
        "time" to "get_datetime",
        "clock" to "get_datetime",
        "web_search" to "web_search",
        "websearch" to "web_search",
        "search" to "web_search",
        "search_web" to "web_search",
        "web" to "web_search",
        "browse" to "web_search",
        "google" to "web_search",
        "internet_search" to "web_search",
        "web_lookup" to "web_search",
        "fetch_url" to "fetch_url",
        "fetch" to "fetch_url",
        "open_url" to "fetch_url",
        "read_url" to "fetch_url",
        "visit_url" to "fetch_url",
        "browser" to "fetch_url",
        "url" to "fetch_url",
        "weather" to "weather",
        "forecast" to "weather",
        "get_weather" to "weather",
        "remember" to "remember",
        "save_memory" to "remember",
        "memory_save" to "remember",
        "store_memory" to "remember",
        "recall" to "recall",
        "get_memory" to "recall",
        "memory_recall" to "recall",
        "retrieve_memory" to "recall",
        "search_memory" to "recall",
        "forget" to "forget",
        "delete_memory" to "forget",
        "memory_forget" to "forget"
    )

    fun canonicalToolName(raw: String): String {
        val cleaned = raw.trim().lowercase(Locale.US)
            .replace(Regex("""[-\s]+"""), "_")
            .trim('_')
        return ALIASES[cleaned] ?: cleaned
    }

    fun isKnownTool(raw: String): Boolean = canonicalToolName(raw) in KNOWN_TOOLS

    fun parse(text: String?): ParsedCall? {
        val raw = (text ?: "").trim()
        if (raw.isEmpty()) return null

        val candidates = ArrayList<String>()
        for (match in TOOL_TAG.findAll(raw)) {
            val value = match.groupValues[1].trim()
            if (value.isNotEmpty()) candidates.add(value)
        }
        for (match in TOOL_LINE.findAll(raw)) {
            val line = match.groupValues[1].trim()
            if (line.isNotEmpty()) candidates.add(line)
        }
        if (candidates.isEmpty() && (raw.startsWith("{") || raw.startsWith("["))) {
            candidates.add(raw)
        }
        if (candidates.isEmpty() && raw.startsWith("```")) {
            val fenced = raw.replace(FENCE, "").trim()
            if (fenced.startsWith("{") || fenced.startsWith("[")) {
                candidates.add(fenced)
            }
        }

        for (candidate in candidates) {
            var cand = candidate.trim()
            if (cand.startsWith("```")) {
                cand = cand.replace(FENCE, "").trim()
            }
            val value = parseJsonValue(cand)
            val call = normalize(value)
            if (call != null) return call
        }

        // Pretty-printed / multi-line JSON after a TOOL: marker.
        val marker = TOOL_MARKER.find(raw)
        if (marker != null) {
            val after = raw.substring(marker.range.last + 1)
            if (after.contains("{") || after.contains("[")) {
                val call = normalize(parseJsonValue(after))
                if (call != null) return call
            }
        }

        // TOOL: calculator(17 * 6) fallback.
        val func = TOOL_FUNC.matchEntire(raw)
        if (func != null) {
            val name = canonicalToolName(func.groupValues[1])
            if (name.isEmpty() || name in PLACEHOLDER_TOOLS) return null
            val rawArgs = func.groupValues[2].trim()
            val parsedArgs = try {
                parseArguments(JSONObject(rawArgs))
            } catch (_: Exception) {
                guessArg(name, rawArgs)
            }
            return ParsedCall(name, parsedArgs)
        }
        return null
    }

    fun looksLikeToolCall(reply: String): Boolean =
        parse(reply) != null ||
            reply.contains("TOOL:", ignoreCase = true) ||
            reply.contains("ACTION:", ignoreCase = true) ||
            reply.contains("<tool_call", ignoreCase = true) ||
            reply.contains("\"tool_name\"", ignoreCase = true)

    /** Remove leaked XML tool tags, TOOL/ACTION lines and tool JSON from final text. */
    fun cleanFinalText(text: String?): String {
        var out = text ?: ""
        out = TOOL_TAG_BLOCK.replace(out, " ")
        out = TOOL_TAG_OPEN.replace(out, " ")
        out = removeInlineToolCalls(out)
        val fencedTool = Regex(
            """```(?:json)?\s*(?:\[|\{).*?```""",
            setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
        )
        out = fencedTool.replace(out) { match ->
            val block = match.value
            if (parse(block) != null) " " else block
        }
        val lines = out.lines().filterNot { line ->
            val trimmed = line.trim()
            val upper = trimmed.uppercase(Locale.US)
            upper.startsWith("TOOL:") || upper.startsWith("ACTION:") ||
                upper.startsWith("<TOOL_CALL") ||
                ((trimmed.startsWith("{\"name\"") || trimmed.startsWith("[{\"name\"") ||
                    trimmed.startsWith("{\n") || trimmed.startsWith("[{")) &&
                    trimmed.contains("\"name\"") && trimmed.contains("\"arguments\"") &&
                    (parse(trimmed) != null || trimmed.contains("\"tool_name\"")))
        }
        out = lines.joinToString("\n")
        out = Regex("""(?is)\b(?:TOOL|ACTION)\s*:.*""").replace(out, " ")
        out = Regex("""(?is)<\s*/?\s*tool_call[^>]*>""").replace(out, " ")
        return out
            .replace(Regex("""[ \t]+\n"""), "\n")
            .replace(Regex("""\n{3,}"""), "\n\n")
            .trim()
    }

    /** Remove inline TOOL: {...} markers and leaked tool-call JSON objects. */
    private fun removeInlineToolCalls(text: String): String {
        var out = text
        val marker = Regex("""(?is)\b(?:TOOL|ACTION)\s*:\s*(?=\{|\[)""")
        var guard = 0
        while (guard++ < 20) {
            val m = marker.find(out) ?: break
            val start = m.range.first
            val open = m.range.last + 1
            val end = balancedJsonEnd(out, open)
            if (end > open) {
                out = out.removeRange(start, end)
            } else {
                // Incomplete/truncated tool JSON: drop the rest of that line.
                val newline = out.indexOf('\n', start)
                out = out.removeRange(start, if (newline < 0) out.length else newline)
            }
        }
        // Bare {"name": ..., "arguments": ...} objects without a TOOL marker.
        var searchFrom = 0
        guard = 0
        while (guard++ < 20) {
            val objStart = out.indexOf('{', searchFrom)
            if (objStart < 0) break
            val objEnd = balancedJsonEnd(out, objStart)
            if (objEnd <= objStart) {
                searchFrom = objStart + 1
                continue
            }
            val chunk = out.substring(objStart, objEnd)
            val looksTool = try {
                val json = JSONObject(chunk)
                val hasName = json.has("name") || json.has("tool") || json.has("function")
                val hasArgs = json.has("arguments") || json.has("args") ||
                    json.has("parameters") || json.has("tool_name")
                hasName && hasArgs
            } catch (_: Exception) {
                false
            }
            if (looksTool) {
                out = out.removeRange(objStart, objEnd)
                searchFrom = objStart
            } else {
                searchFrom = objEnd
            }
        }
        return out
    }

    /** Return end index (exclusive) of the balanced {...} or [...] at start, or -1. */
    private fun balancedJsonEnd(text: String, start: Int): Int {
        if (start !in text.indices) return -1
        val open = text[start]
        val close = when (open) {
            '{' -> '}'
            '[' -> ']'
            else -> return -1
        }
        var depth = 0
        var inString = false
        var escaped = false
        for (i in start until text.length) {
            val ch = text[i]
            if (inString) {
                if (escaped) escaped = false
                else if (ch == '\\') escaped = true
                else if (ch == '"') inString = false
                continue
            }
            when (ch) {
                '"' -> inString = true
                open -> depth++
                close -> {
                    depth--
                    if (depth == 0) return i + 1
                }
            }
        }
        return -1
    }

    private fun parseJsonValue(text: String): Any? {
        val trimmed = text.trim()
        try {
            return JSONObject(trimmed)
        } catch (_: Exception) {
            // Continue below.
        }
        try {
            return JSONArray(trimmed)
        } catch (_: Exception) {
            // Continue below.
        }
        val startObj = trimmed.indexOf('{')
        val endObj = trimmed.lastIndexOf('}')
        if (startObj >= 0 && endObj > startObj) {
            try {
                return JSONObject(trimmed.substring(startObj, endObj + 1))
            } catch (_: Exception) {
                // Continue below.
            }
        }
        val startArr = trimmed.indexOf('[')
        val endArr = trimmed.lastIndexOf(']')
        if (startArr >= 0 && endArr > startArr) {
            try {
                return JSONArray(trimmed.substring(startArr, endArr + 1))
            } catch (_: Exception) {
                // Continue below.
            }
        }
        return firstJsonObject(trimmed)
    }

    private fun firstJsonObject(text: String): JSONObject? {
        var start = text.indexOf('{')
        while (start != -1) {
            var depth = 0
            var inString = false
            var escaped = false
            for (i in start until text.length) {
                val ch = text[i]
                if (inString) {
                    if (escaped) {
                        escaped = false
                    } else if (ch == '\\') {
                        escaped = true
                    } else if (ch == '"') {
                        inString = false
                    }
                } else {
                    when (ch) {
                        '"' -> inString = true
                        '{' -> depth++
                        '}' -> {
                            depth--
                            if (depth == 0) {
                                try {
                                    return JSONObject(text.substring(start, i + 1))
                                } catch (_: Exception) {
                                    break
                                }
                            }
                        }
                    }
                }
            }
            start = text.indexOf('{', start + 1)
        }
        return null
    }

    private fun normalize(obj: Any?): ParsedCall? {
        if (obj is JSONArray) {
            for (i in 0 until obj.length()) {
                val call = normalize(obj.opt(i))
                if (call != null) return call
            }
            return null
        }
        val json = obj as? JSONObject ?: return null
        val function = json.optJSONObject("function")
        var rawName: Any? = if (function != null) function.opt("name") else null
        if (rawName == null || rawName == JSONObject.NULL || (rawName as? String)?.isBlank() == true) {
            rawName = firstValue(json, "name", "tool", "function")
        }
        val rawNameText = when (rawName) {
            is String -> rawName
            is JSONObject -> rawName.optString("name", "")
            else -> ""
        }.trim()
        val name = canonicalToolName(rawNameText)
        if (name.isEmpty() || name in PLACEHOLDER_TOOLS) return null

        var rawArgs = firstValue(json, "arguments", "args", "input", "parameters")
        if (rawArgs == null) {
            val rest = JSONObject()
            val keys = json.keys()
            while (keys.hasNext()) {
                val key = keys.next()
                if (key != "name" && key != "tool" && key != "function") {
                    rest.put(key, json.opt(key))
                }
            }
            rawArgs = if (rest.length() > 0) rest else null
        }
        return ParsedCall(name, parseArguments(rawArgs))
    }

    private fun firstValue(json: JSONObject, vararg keys: String): Any? {
        for (key in keys) {
            if (json.has(key) && !json.isNull(key)) return json.opt(key)
        }
        return null
    }

    private fun parseArguments(raw: Any?): JSONObject {
        if (raw == null) return JSONObject()
        if (raw is JSONObject) return raw
        if (raw is JSONArray) return JSONObject().put("input", raw)
        if (raw is String) {
            val text = raw.trim()
            if (text.isEmpty()) return JSONObject()
            return try {
                JSONObject(text)
            } catch (_: Exception) {
                JSONObject().put("input", text)
            }
        }
        return JSONObject().put("input", raw)
    }

    private fun guessArg(tool: String, raw: String): JSONObject {
        val value = raw.trim().trim('"').trim('\'')
        val key = when (tool) {
            "calculator" -> "expression"
            "python" -> "code"
            "get_datetime" -> "timezone"
            "web_search" -> "query"
            "fetch_url" -> "url"
            "weather" -> "location"
            "remember", "forget" -> "text"
            "recall" -> "query"
            else -> "input"
        }
        return JSONObject().put(key, value)
    }
}
