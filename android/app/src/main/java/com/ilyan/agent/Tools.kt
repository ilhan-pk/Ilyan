package com.ilyan.agent

import android.text.Html
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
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
    const val TOOL_LIST =
        "calculator, python, get_datetime, web_search, fetch_url, weather, remember, recall, forget"

    fun execute(
        name: String,
        arguments: JSONObject,
        networkAllowed: Boolean = true,
        memoryPath: String? = null
    ): ToolResult {
        val tool = AgentParser.canonicalToolName(name)
        return try {
            when (tool) {
                "calculator" -> {
                    val expression = stringArg(arguments, "expression", "expr", "input")
                    ToolResult(Calculator.evaluate(expression), false)
                }
                "python" -> {
                    val code = stringArg(arguments, "code", "input", "expression")
                    if (code.isBlank()) {
                        ToolResult("Error: empty code", true)
                    } else {
                        val output = PythonBridge.run(code)
                        ToolResult(output, output.startsWith("Error:"))
                    }
                }
                "get_datetime" -> {
                    val timezone = stringArg(arguments, "timezone", "timezone_name", "tz")
                    ToolResult(getDateTime(timezone), false)
                }
                "web_search" -> {
                    if (!networkAllowed) {
                        ToolResult("Error: Web search is disabled in this UI", true)
                    } else {
                        val query = stringArg(
                            arguments, "query", "q", "input", "location", "state", "city", "place"
                        )
                        if (query.isBlank()) {
                            ToolResult("Error: empty query", true)
                        } else {
                            val result = webSearch(query)
                            ToolResult(result, result.startsWith("Error:") || isWebSearchFailure(result))
                        }
                    }
                }
                "fetch_url" -> {
                    if (!networkAllowed) {
                        ToolResult("Error: Web access is disabled in this UI", true)
                    } else {
                        val url = stringArg(arguments, "url", "link", "input", "query")
                        if (url.isBlank()) {
                            ToolResult("Error: url must start with http:// or https://", true)
                        } else {
                            ToolResult(fetchUrl(url), false)
                        }
                    }
                }
                "weather" -> {
                    if (!networkAllowed) {
                        ToolResult("Error: Web access is disabled in this UI", true)
                    } else {
                        val location = stringArg(
                            arguments, "location", "city", "place", "state", "query", "input"
                        )
                        if (location.isBlank()) {
                            ToolResult("Error: location required", true)
                        } else {
                            ToolResult(getWeather(location), false)
                        }
                    }
                }
                "remember" -> {
                    val text = stringArg(arguments, "text", "fact", "content", "memory", "input")
                    ToolResult(remember(text, memoryPath), false)
                }
                "recall" -> {
                    val query = stringArg(arguments, "query", "about", "topic", "input")
                    val limit = arguments.optInt("limit", 5)
                    ToolResult(recall(query, limit, memoryPath), false)
                }
                "forget" -> {
                    val query = stringArg(arguments, "query", "text", "fact", "input")
                    ToolResult(forget(query, memoryPath), false)
                }
                else -> ToolResult(
                    "Error: unknown tool '$name'; available: $TOOL_LIST",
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

    private val TIMEZONE_ALIASES = mapOf(
        "kerala" to "Asia/Kolkata",
        "malappuram" to "Asia/Kolkata",
        "kolkata" to "Asia/Kolkata",
        "delhi" to "Asia/Kolkata",
        "mumbai" to "Asia/Kolkata",
        "india" to "Asia/Kolkata",
        "ist" to "Asia/Kolkata",
        "tokyo" to "Asia/Tokyo",
        "japan" to "Asia/Tokyo",
        "london" to "Europe/London",
        "uk" to "Europe/London",
        "new york" to "America/New_York",
        "newyork" to "America/New_York",
        "dubai" to "Asia/Dubai",
        "singapore" to "Asia/Singapore",
        "sydney" to "Australia/Sydney",
        "utc" to "UTC",
        "gmt" to "UTC"
    )

    fun getDateTime(timezoneName: String): String {
        val rawLabel = timezoneName.trim()
        val label = TIMEZONE_ALIASES[rawLabel.lowercase(Locale.US).replace("_", " ")] ?: rawLabel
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

    private val WEB_QUERY_STOPWORDS = setOf(
        "who", "what", "which", "when", "where", "why", "how", "is", "are", "was",
        "were", "the", "a", "an", "of", "in", "on", "for", "to", "and", "or", "about",
        "does", "do", "did", "can", "could", "please", "tell", "me", "current", "biggest",
        "most", "that", "this", "with", "from", "by", "at", "as", "be", "has", "have"
    )
    private val DDG_LITE_LINK = Regex(
        """<a[^>]+class=["']result-link["'][^>]*>(.*?)</a>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val DDG_LITE_SNIPPET = Regex(
        """<td[^>]+class=["']result-snippet["'][^>]*>(.*?)</td>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )

    /** True when a web_search observation contains no usable results. */
    fun isWebSearchFailure(result: String): Boolean {
        val text = result.trim()
        if (text.isEmpty()) return true
        if (text.startsWith("Error:") || text.startsWith("No web results") ||
            text.startsWith("No relevant web results")
        ) return true
        return text.lowercase(Locale.US).contains("web search may be offline")
    }

    private fun stripHtmlFragment(fragment: String): String {
        val text = Html.fromHtml(fragment, Html.FROM_HTML_MODE_LEGACY).toString()
        return text.replace(Regex("""\s+"""), " ").trim()
    }

    private fun duckduckgoLiteSearch(query: String, limit: Int): List<String> {
        val url = "https://lite.duckduckgo.com/lite/?q=" + enc(query)
        val raw = try {
            httpGetText(url, timeoutMs = 8000, maxBytes = 260000)
        } catch (_: Exception) {
            return emptyList()
        }
        val titles = DDG_LITE_LINK.findAll(raw).map { stripHtmlFragment(it.groupValues[1]) }.toList()
        val snippets = DDG_LITE_SNIPPET.findAll(raw).map { stripHtmlFragment(it.groupValues[1]) }.toList()
        val results = ArrayList<String>()
        val seen = HashSet<String>()
        for (idx in titles.indices) {
            val title = titles[idx]
            val snippet = if (idx < snippets.size) snippets[idx] else ""
            if (title.isEmpty() && snippet.isEmpty()) continue
            val line = if (title.isNotEmpty() && snippet.isNotEmpty()) "$title: $snippet"
                else if (title.isNotEmpty()) title else snippet
            if (line.isEmpty()) continue
            val key = line.lowercase(Locale.US).take(120)
            if (!seen.add(key)) continue
            results.add(line)
            if (results.size >= limit) break
        }
        return results
    }

    private fun queryTerms(query: String): List<String> {
        val terms = ArrayList<String>()
        val matches = Regex("""[a-z0-9]+""").findAll(query.lowercase(Locale.US))
        for (m in matches) {
            var token = m.value
            if (token.length <= 1 || token in WEB_QUERY_STOPWORDS) continue
            if (token.endsWith("s") && token.length > 3) token = token.dropLast(1)
            if (token !in terms) terms.add(token)
        }
        return terms
    }

    private fun rankResults(query: String, lines: List<String>, limit: Int): List<String> {
        val terms = queryTerms(query)
        fun score(line: String): Int {
            val low = line.lowercase(Locale.US)
            return terms.count { low.contains(it) } * 2
        }
        val ranked = lines.withIndex().sortedWith(
            compareByDescending<IndexedValue<String>> { score(it.value) }.thenBy { it.index }
        )
        val out = ArrayList<String>()
        val seen = HashSet<String>()
        for ((_, line) in ranked) {
            val key = line.lowercase(Locale.US).take(120)
            if (!seen.add(key)) continue
            out.add(line)
            if (out.size >= limit) break
        }
        return out
    }

    fun webSearch(query: String): String {
        val q = query.trim()
        if (q.isEmpty()) return "Error: empty query"
        val lines = ArrayList<String>()
        lines.addAll(duckduckgoLiteSearch(q, MAX_RESULTS))

        // Fallback / supplement: DuckDuckGo Instant Answer API + Wikipedia
        // extracts when the HTML endpoint is unavailable or very sparse.
        if (lines.size < 2) {
            val fallback = ArrayList<String>()
            try {
                val params = "q=" + enc(q) + "&format=json&no_html=1&skip_disambig=1"
                val data = httpGetJson("https://api.duckduckgo.com/?$params")
                val answer = data.optString("Answer", "").trim()
                if (answer.isNotEmpty()) fallback.add(answer)
                val abstractText = data.optString("AbstractText", "").trim()
                if (abstractText.isNotEmpty()) {
                    val heading = data.optString("Heading", "").trim()
                    fallback.add(if (heading.isNotEmpty()) "$heading: $abstractText" else abstractText)
                }
                val related = data.optJSONArray("RelatedTopics")
                if (related != null) {
                    for (i in 0 until related.length()) {
                        if (fallback.size + lines.size >= MAX_RESULTS) break
                        val item = related.optJSONObject(i) ?: continue
                        val text = item.optString("Text", "").trim()
                        if (text.isNotEmpty()) {
                            fallback.add(text)
                        } else {
                            val topics = item.optJSONArray("Topics") ?: continue
                            for (j in 0 until topics.length()) {
                                if (fallback.size + lines.size >= MAX_RESULTS) break
                                val sub = topics.optJSONObject(j) ?: continue
                                val subText = sub.optString("Text", "").trim()
                                if (subText.isNotEmpty()) fallback.add(subText)
                            }
                        }
                    }
                }
            } catch (_: Exception) {
                // Continue to Wikipedia below.
            }

            if (fallback.size + lines.size < MAX_RESULTS) {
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
                            if (fallback.size + lines.size >= MAX_RESULTS) break
                            val extract = page.optString("extract", "")
                                .replace(Regex("\\s+"), " ").trim()
                            if (extract.isNotEmpty()) {
                                val title = page.optString("title", "").trim()
                                fallback.add(
                                    (if (title.isNotEmpty()) "$title: " else "") + extract.take(700)
                                )
                            }
                        }
                    }
                } catch (_: Exception) {
                    // Return whatever DuckDuckGo gave us, or the offline message below.
                }
            }

            if (fallback.isNotEmpty()) {
                lines.addAll(rankResults(q, fallback, MAX_RESULTS - lines.size))
            }
        }

        if (lines.isEmpty()) {
            return "No web results found for \"$q\" (web search may be offline)."
        }
        val cleaned = rankResults(q, lines, MAX_RESULTS + 1)
            .map { it.replace(Regex("\\s+"), " ").trim() }
            .filter { it.isNotEmpty() }
            .take(MAX_RESULTS + 1)
        if (cleaned.isEmpty()) {
            return "No web results found for \"$q\" (web search may be offline)."
        }
        return cleaned.joinToString("\n") { "- $it" }.take(2500)
    }

    fun fetchUrl(rawUrl: String, maxChars: Int = 2200): String {
        var u = rawUrl.trim().trim('<', '>', '"', '\'')
        if (!Regex("""^https?://""", RegexOption.IGNORE_CASE).containsMatchIn(u)) {
            if (Regex("""^[\w.-]+\.[A-Za-z]{2,}(?:/.*)?\z""").matches(u)) {
                u = "https://$u"
            } else {
                throw IllegalArgumentException("url must start with http:// or https://")
            }
        }
        val conn = URL(u).openConnection() as HttpURLConnection
        conn.requestMethod = "GET"
        conn.connectTimeout = 8000
        conn.readTimeout = 8000
        conn.setRequestProperty(
            "User-Agent",
            "Mozilla/5.0 (Linux; Android 14) ilyan-agent/1.0"
        )
        conn.setRequestProperty("Accept", "text/html,application/xhtml+xml,text/plain,*/*")
        val raw = try {
            val code = conn.responseCode
            if (code !in 200..299) throw IOException("could not fetch URL: HTTP $code")
            val buffer = ByteArrayOutputStream()
            conn.inputStream.use { input ->
                val chunk = ByteArray(8192)
                var total = 0
                while (total < 250000) {
                    val read = input.read(chunk)
                    if (read < 0) break
                    val allowed = minOf(read, 250000 - total)
                    buffer.write(chunk, 0, allowed)
                    total += allowed
                }
            }
            buffer.toString("UTF-8")
        } catch (e: IOException) {
            throw IOException(e.message ?: "could not fetch URL")
        } finally {
            conn.disconnect()
        }

        val titleMatch = Regex("""(?is)<title[^>]*>(.*?)</title>""").find(raw)
        val title = titleMatch?.groupValues?.get(1)?.let { fragment ->
            Html.fromHtml(fragment, Html.FROM_HTML_MODE_LEGACY).toString()
        }?.replace(Regex("""\s+"""), " ")?.trim() ?: ""
        var text = raw.replace(
            Regex("""(?is)<(script|style|noscript|svg|template)[^>]*>.*?</\1>"""),
            " "
        )
        text = text.replace(Regex("""(?is)<!--.*?-->"""), " ")
        text = text.replace(Regex("""(?s)<[^>]+>"""), " ")
        text = Html.fromHtml(text, Html.FROM_HTML_MODE_LEGACY).toString()
        text = text.replace(Regex("""\s+"""), " ").trim()
        if (text.isEmpty()) return "Fetched $u but no readable text was found."
        val header = if (title.isNotEmpty()) "Title: $title\nURL: $u\n" else "URL: $u\n"
        val limit = maxChars.coerceIn(300, 6000)
        return (header + text).take(limit + header.length)
    }

    fun getWeather(location: String): String {
        val loc = location.trim()
        if (loc.isEmpty()) throw IllegalArgumentException("location required")
        val url = "https://wttr.in/" + enc(loc) + "?format=j1"
        val data = try {
            httpGetJson(url, timeoutMs = 10000)
        } catch (e: Exception) {
            throw IOException("weather service unavailable: ${e.message ?: e.javaClass.simpleName}")
        }
        try {
            val current = data.optJSONArray("current_condition")?.optJSONObject(0) ?: JSONObject()
            val desc = current.optJSONArray("weatherDesc")
                ?.optJSONObject(0)
                ?.optString("value", "")
                ?.trim()
                ?: ""
            val parts = ArrayList<String>()
            parts.add("$loc now: ${current.optString("temp_C", "?")}°C")
            parts.add("feels like ${current.optString("FeelsLikeC", "?")}°C")
            if (desc.isNotEmpty()) parts.add(desc)
            parts.add("humidity ${current.optString("humidity", "?")}%")
            parts.add("wind ${current.optString("windspeedKmph", "?")} km/h")
            val lines = ArrayList<String>()
            lines.add(parts.joinToString(", "))
            val days = data.optJSONArray("weather")
            if (days != null) {
                for (i in 0 until minOf(days.length(), 3)) {
                    val day = days.optJSONObject(i) ?: continue
                    var line = "${day.optString("date", "")}: " +
                        "${day.optString("mintempC", "?")}°C to ${day.optString("maxtempC", "?")}°C"
                    val hourly = day.optJSONArray("hourly")
                    if (hourly != null && hourly.length() > 0) {
                        val mid = hourly.optJSONObject(hourly.length() / 2)
                        val hdesc = mid?.optJSONArray("weatherDesc")
                            ?.optJSONObject(0)
                            ?.optString("value", "")
                            ?.trim()
                            ?: ""
                        if (hdesc.isNotEmpty()) line += ", $hdesc"
                    }
                    lines.add(line)
                }
            }
            if (lines.size == 1) throw IOException("weather service returned no forecast")
            return lines.joinToString("\n").take(1200)
        } catch (e: Exception) {
            throw IOException("invalid weather response: ${e.message ?: e.javaClass.simpleName}")
        }
    }

    private fun memoryFile(memoryPath: String?): File {
        if (!memoryPath.isNullOrBlank()) return File(memoryPath)
        val tmp = System.getProperty("java.io.tmpdir") ?: "."
        return File(tmp, "ilyan_agent_memory.json")
    }

    private fun loadMemory(memoryPath: String?): MutableList<String> {
        val file = memoryFile(memoryPath)
        if (!file.exists()) return ArrayList()
        return try {
            val array = JSONArray(file.readText(Charsets.UTF_8))
            val items = ArrayList<String>()
            for (i in 0 until array.length()) {
                val item = array.optString(i, "").trim()
                if (item.isNotEmpty()) items.add(item)
            }
            items
        } catch (_: Exception) {
            ArrayList()
        }
    }

    private fun saveMemory(items: List<String>, memoryPath: String?) {
        try {
            val file = memoryFile(memoryPath)
            file.parentFile?.mkdirs()
            val array = JSONArray()
            for (item in items) array.put(item)
            val temp = File(file.absolutePath + ".tmp")
            temp.writeText(array.toString(), Charsets.UTF_8)
            if (!temp.renameTo(file)) {
                file.writeText(array.toString(), Charsets.UTF_8)
                temp.delete()
            }
        } catch (e: Exception) {
            throw IOException("could not save memory: ${e.message ?: e.javaClass.simpleName}")
        }
    }

    fun remember(rawText: String, memoryPath: String? = null): String {
        val fact = rawText.replace(Regex("""\s+"""), " ").trim()
        if (fact.isEmpty()) throw IllegalArgumentException("nothing to remember")
        val items = loadMemory(memoryPath)
        if (items.any { it.lowercase(Locale.US) == fact.lowercase(Locale.US) }) {
            return "Already remembered: $fact"
        }
        items.add(fact.take(1000))
        val trimmed = if (items.size > 200) items.takeLast(200) else items
        saveMemory(trimmed, memoryPath)
        return "Remembered: $fact"
    }

    fun recall(rawQuery: String = "", rawLimit: Int = 5, memoryPath: String? = null): String {
        val items = loadMemory(memoryPath)
        if (items.isEmpty()) return "No memories stored yet."
        val count = rawLimit.coerceIn(1, 10)
        val query = rawQuery.trim()
        if (query.isNotEmpty()) {
            val words = Regex("""[\w'-]+""").findAll(query.lowercase(Locale.US))
                .map { it.value }
                .filter { it.length > 1 }
                .toList()
            val scored = ArrayList<Pair<Int, Int>>()
            for ((idx, item) in items.withIndex()) {
                val low = item.lowercase(Locale.US)
                var score = 0
                if (low.contains(query.lowercase(Locale.US))) score += 2
                score += words.count { low.contains(it) }
                if (score > 0) scored.add(score to idx)
            }
            if (scored.isEmpty()) return "No matching memories for \"$query\"."
            scored.sortWith(compareByDescending<Pair<Int, Int>> { it.first }.thenByDescending { it.second })
            val lines = ArrayList<String>()
            lines.add("Memories matching \"$query\":")
            for (pair in scored.take(count)) lines.add("- " + items[pair.second])
            return lines.joinToString("\n").take(1600)
        }
        val selected = items.takeLast(count)
        val lines = ArrayList<String>()
        lines.add("Stored memories:")
        for (item in selected) lines.add("- $item")
        return lines.joinToString("\n").take(1600)
    }

    fun forget(rawQuery: String, memoryPath: String? = null): String {
        val query = rawQuery.trim()
        if (query.isEmpty()) throw IllegalArgumentException("memory query required")
        val items = loadMemory(memoryPath)
        val queryLower = query.lowercase(Locale.US)
        val keep = if (queryLower in setOf(
                "everything", "all", "all memories", "my memories", "all of my memories"
            )
        ) {
            emptyList()
        } else {
            items.filterNot { it.lowercase(Locale.US).contains(queryLower) }
        }
        val removed = items.size - keep.size
        if (removed == 0) return "No memories matched \"$query\"."
        saveMemory(keep, memoryPath)
        return "Forgot $removed memory item(s) matching \"$query\"."
    }

    private fun enc(value: String): String =
        URLEncoder.encode(value, "UTF-8").replace("+", "%20")

    private fun httpGetText(
        url: String,
        timeoutMs: Int = 8000,
        maxBytes: Int = 260000
    ): String {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.requestMethod = "GET"
        conn.connectTimeout = timeoutMs
        conn.readTimeout = timeoutMs
        conn.setRequestProperty(
            "User-Agent",
            "Mozilla/5.0 (Linux; Android 14) ilyan-agent/1.0"
        )
        conn.setRequestProperty("Accept", "text/html,application/xhtml+xml,text/plain,*/*")
        try {
            val code = conn.responseCode
            if (code !in 200..299) throw IOException("HTTP $code")
            val out = ByteArrayOutputStream()
            conn.inputStream.use { input ->
                val chunk = ByteArray(8192)
                var total = 0
                while (total < maxBytes) {
                    val read = input.read(chunk)
                    if (read < 0) break
                    val allowed = minOf(read, maxBytes - total)
                    out.write(chunk, 0, allowed)
                    total += allowed
                }
            }
            return out.toString("UTF-8")
        } finally {
            conn.disconnect()
        }
    }

    private fun httpGetJson(url: String, timeoutMs: Int = 8000): JSONObject {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.requestMethod = "GET"
        conn.connectTimeout = timeoutMs
        conn.readTimeout = timeoutMs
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
