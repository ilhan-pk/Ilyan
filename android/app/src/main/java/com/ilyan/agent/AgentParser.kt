package com.ilyan.agent

import org.json.JSONObject
import java.util.Locale

/**
 * Robust parser for Ilyan's one-line `TOOL: {...}` protocol.
 *
 * Mirrors agent/tools.py so the Android app and the Python interface accept the
 * same tool calls, including fenced/multi-line JSON, `<tool_call>` tags, bare
 * JSON objects and the `TOOL: calculator(17 * 6)` shorthand.
 */
object AgentParser {
    data class ParsedCall(val name: String, val arguments: JSONObject)

    private val TOOL_TAG = Regex("""<tool_call>\s*(\{.*?\})\s*</tool_call>""", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE))
    private val TOOL_LINE = Regex("""(?im)^\s*(?:TOOL|ACTION)\s*:\s*(.+?)\s*$""")
    private val TOOL_MARKER = Regex("""(?is)(?:TOOL|ACTION)\s*:""")
    private val TOOL_FUNC = Regex("""(?is)^\s*(?:TOOL|ACTION)\s*:\s*([A-Za-z_][\w-]*)\s*\((.*)\)\s*$""")
    private val FENCE = Regex("""^```(?:json)?\s*|\s*```$""", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE))

    fun parse(text: String?): ParsedCall? {
        val raw = (text ?: "").trim()
        if (raw.isEmpty()) return null

        val candidates = ArrayList<String>()
        TOOL_TAG.find(raw)?.let { candidates.add(it.groupValues[1]) }
        for (match in TOOL_LINE.findAll(raw)) {
            val line = match.groupValues[1].trim()
            if (line.isNotEmpty()) candidates.add(line)
        }
        if (candidates.isEmpty() && raw.startsWith("{") && raw.endsWith("}")) {
            candidates.add(raw)
        }

        for (candidate in candidates) {
            var cand = candidate.trim()
            if (cand.startsWith("```")) {
                cand = cand.replace(FENCE, "").trim()
            }
            val obj = parseJsonObject(cand)
            val call = normalize(obj)
            if (call != null) return call
        }

        // Pretty-printed / multi-line JSON after a TOOL: marker.
        val marker = TOOL_MARKER.find(raw)
        if (marker != null) {
            val after = raw.substring(marker.range.last + 1)
            if (after.contains("{")) {
                val call = normalize(firstJsonObject(after))
                if (call != null) return call
            }
        }

        // TOOL: calculator(17 * 6) fallback.
        val func = TOOL_FUNC.matchEntire(raw)
        if (func != null) {
            val name = func.groupValues[1].trim().lowercase(Locale.US).replace('-', '_')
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
        parse(reply) != null || reply.contains("TOOL:", ignoreCase = true) ||
            reply.contains("<tool_call", ignoreCase = true)

    private fun parseJsonObject(text: String): Any? {
        try {
            return JSONObject(text)
        } catch (_: Exception) {
            // Continue with extraction below.
        }
        val start = text.indexOf('{')
        val end = text.lastIndexOf('}')
        if (start >= 0 && end > start) {
            try {
                return JSONObject(text.substring(start, end + 1))
            } catch (_: Exception) {
                // Continue with balanced extraction below.
            }
        }
        return firstJsonObject(text)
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
        val json = obj as? JSONObject ?: return null
        val function = json.optJSONObject("function")
        var rawName: Any? = if (function != null) function.opt("name") else null
        if (rawName == null || rawName == JSONObject.NULL || (rawName as? String)?.isBlank() == true) {
            rawName = firstValue(json, "name", "tool", "function")
        }
        val name = when (rawName) {
            is String -> rawName
            is JSONObject -> rawName.optString("name", "")
            else -> ""
        }.trim().lowercase(Locale.US).replace('-', '_')
        if (name.isEmpty()) return null

        val rawArgs = firstValue(json, "arguments", "args", "input", "parameters")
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
            else -> "input"
        }
        return JSONObject().put(key, value)
    }
}
