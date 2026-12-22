package com.ilyan.agent

import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.time.DateTimeException
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

data class ToolResult(val output: String, val isError: Boolean)

/** Android implementations of Ilyan's agent tools. */
object Tools {
    private const val MAX_RESULTS = 4

    fun execute(name: String, arguments: JSONObject, networkAllowed: Boolean = true): ToolResult {
        val tool = name.trim().lowercase(Locale.US).replace('-', '_')
        return try {
            when (tool) {
                "calculator" -> {
                    val expression = stringArg(arguments, "expression", "expr", "input")
                    ToolResult(Calculator.evaluate(expression), false)
                }
                "python" -> ToolResult(
                    "Error: Python execution is not available in the Android app. " +
                        "Use calculator for arithmetic or run the code on a computer.",
                    true
                )
                "get_datetime" -> {
                    val timezone = stringArg(arguments, "timezone", "timezone_name", "tz")
                    ToolResult(getDateTime(timezone), false)
                }
                "web_search" -> {
                    if (!networkAllowed) {
                        ToolResult("Error: Web search is disabled in this UI", true)
                    } else {
                        val query = stringArg(arguments, "query", "q", "input")
                        if (query.isBlank()) {
                            ToolResult("Error: empty query", true)
                        } else {
                            val result = webSearch(query)
                            ToolResult(result, result.startsWith("Error:"))
                        }
                    }
                }
                else -> ToolResult(
                    "Error: unknown tool '$name'; available: calculator, python, get_datetime, web_search",
                    true
                )
            }
        } catch (e: Exception) {
            ToolResult("Error: ${e.message ?: e.javaClass.simpleName}", true)
        }
    }

    fun stringArg(arguments: JSONObject, vararg keys: String): String {
        for (key in keys) {
            if (arguments.has(key) && !arguments.isNull(key)) {
                val value = arguments.opt(key)
                if (value != null && value != JSONObject.NULL) return value.toString()
            }
        }
        return ""
    }

    fun getDateTime(timezoneName: String): String {
        val label = timezoneName.trim()
        val zone = try {
            if (label.isEmpty() || label.equals("local", ignoreCase = true)) {
                ZoneId.systemDefault()
            } else {
                ZoneId.of(label)
            }
        } catch (_: DateTimeException) {
            throw IllegalArgumentException("unknown timezone '$label'; use e.g. UTC or Asia/Kolkata")
        }
        val now = ZonedDateTime.now(zone)
        val shownLabel = if (label.isEmpty() || label.equals("local", ignoreCase = true)) zone.id else label
        val formatter = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss zzz (EEEE) [$shownLabel]", Locale.ENGLISH)
        return now.format(formatter)
    }

    fun webSearch(query: String): String {
        val q = query.trim()
        if (q.isEmpty()) return "Error: empty query"
        val lines = ArrayList<String>()
        try {
            val params = "q=" + enc(q) + "&format=json&no_html=1&skip_disambig=1"
            val data = httpGetJson("https://api.duckduckgo.com/?$params")
            val answer = data.optString("Answer", "").trim()
            if (answer.isNotEmpty()) lines.add(answer)
            val abstractText = data.optString("AbstractText", "").trim()
            if (abstractText.isNotEmpty()) {
                val heading = data.optString("Heading", "").trim()
                lines.add(if (heading.isNotEmpty()) "$heading: $abstractText" else abstractText)
            }
            val related = data.optJSONArray("RelatedTopics")
            if (related != null) {
                for (i in 0 until related.length()) {
                    if (lines.size >= MAX_RESULTS) break
                    val item = related.optJSONObject(i) ?: continue
                    val text = item.optString("Text", "").trim()
                    if (text.isNotEmpty()) {
                        lines.add(text)
                    } else {
                        val topics = item.optJSONArray("Topics") ?: continue
                        for (j in 0 until topics.length()) {
                            if (lines.size >= MAX_RESULTS) break
                            val sub = topics.optJSONObject(j) ?: continue
                            val subText = sub.optString("Text", "").trim()
                            if (subText.isNotEmpty()) lines.add(subText)
                        }
                    }
                }
            }
        } catch (_: Exception) {
            // Fall through to Wikipedia, matching the Python tool.
        }

        if (lines.size < MAX_RESULTS) {
            try {
                val params = "action=query&generator=search&gsrsearch=" + enc(q) +
                    "&gsrlimit=$MAX_RESULTS&prop=extracts&exintro=1&explaintext=1&format=json"
                val data = httpGetJson("https://en.wikipedia.org/w/api.php?$params")
                val pages = data.optJSONObject("query")?.optJSONObject("pages")
                if (pages != null) {
                    val list = ArrayList<JSONObject>()
                    val keys = pages.keys()
                    while (keys.hasNext()) {
                        val page = pages.optJSONObject(keys.next()) ?: continue
                        list.add(page)
                    }
                    list.sortBy { it.optInt("index", 999) }
                    for (page in list) {
                        if (lines.size >= MAX_RESULTS) break
                        val extract = page.optString("extract", "")
                            .replace(Regex("\\s+"), " ").trim()
                        if (extract.isNotEmpty()) {
                            val title = page.optString("title", "").trim()
                            lines.add((if (title.isNotEmpty()) "$title: " else "") + extract.take(700))
                        }
                    }
                }
            } catch (_: Exception) {
                // Return whatever DuckDuckGo gave us, or the offline message below.
            }
        }

        if (lines.isEmpty()) {
            return "No web results found for \"$q\" (web search may be offline)."
        }
        val cleaned = lines.map { it.replace(Regex("\\s+"), " ").trim() }
            .filter { it.isNotEmpty() }
            .take(MAX_RESULTS + 1)
        return cleaned.joinToString("\n") { "- $it" }.take(2500)
    }

    private fun enc(value: String): String = URLEncoder.encode(value, "UTF-8")

    private fun httpGetJson(url: String): JSONObject {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.requestMethod = "GET"
        conn.connectTimeout = 8000
        conn.readTimeout = 8000
        conn.setRequestProperty("User-Agent", "ilyan-agent/1.0")
        conn.setRequestProperty("Accept", "application/json")
        try {
            val code = conn.responseCode
            if (code !in 200..299) throw IOException("HTTP $code")
            val text = conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            return JSONObject(text)
        } finally {
            conn.disconnect()
        }
    }
}
