package com.ilyan.agent

import org.json.JSONObject
import java.util.Locale

/**
 * Deterministic tool-intent routing for the app UI.
 *
 * The small GGUF model sometimes invents tool names or forgets to call a tool.
 * Clear requests for arithmetic, date/time, weather, URLs, memory and web
 * search are therefore routed to the real tools before the model phrases the
 * final answer from the observation. The GGUF itself stays a normal LLM.
 */
object AgentPlanner {
    data class PlannedCall(val name: String, val arguments: JSONObject)

    private val DATETIME_INTENT = Regex(
        """\b(?:what\s+time\s+is\s+it|what\s+(?:is\s+)?the\s+(?:current\s+)?time(?:\s+(?:now|in)\b|\s*\??)|""" +
            """what\s+(?:is\s+)?the\s+(?:current\s+)?date(?:\s+(?:and\s+time|today|now)\b|\s*\??)|""" +
            """what\s+(?:is\s+)?today'?s?\s+date|today'?s?\s+(?:date|time)|current\s+(?:date|time|day)|""" +
            """date\s+and\s+time|what\s+day\s+is\s+it(?:\s+today)?|(?:time|date)\s+right\s+now)\b""",
        RegexOption.IGNORE_CASE
    )

    private val EXPLICIT_SEARCH = Regex(
        """(?ix)\b(?:search\s+(?:the\s+)?(?:web|internet|online)\b|search\s+(?:for|about)\b|look\s+up\b|google\b|browse\s+(?:the\s+)?(?:web|internet)\b|find\s+out\s+online\b)"""
    )
    private val EXPLICIT_SEARCH_CMD = Regex(
        """(?is)^\s*(?:(?:please|can\s+you|could\s+you|would\s+you)\s+)*(?:search|google|look\s+up)\b(?!\s+(?:bar|box|input|app|engine|tool|function|feature|results?|field|button|page)\b)"""
    )

    private val FRESH_SEARCH = Regex(
        """\b(?:latest|breaking|most\s+recent|recent\s+news|news\s+about|today'?s\s+news|""" +
            """current\s+(?:price|news|score|temperature|weather)|""" +
            """weather(?:\s+(?:today|tomorrow|forecast|in))?|forecast|who\s+won|winner\s+of|""" +
            """live\s+score|stock\s+price)\b""",
        RegexOption.IGNORE_CASE
    )

    private val URL_RE = Regex("""https?://[^\s<>()"']+""", RegexOption.IGNORE_CASE)
    private val WEATHER_INTENT = Regex(
        """\b(?:weather|forecast|temperature|humidity|rain(?:ing)?|how\s+(?:hot|cold)\s+is\s+it)\b""",
        RegexOption.IGNORE_CASE
    )
    private val WEATHER_LOCATION = Regex(
        """\b(?:weather|forecast|temperature|humidity|rain(?:ing)?|how\s+(?:hot|cold)\s+is\s+it)\b""" +
            """(?:\s+like)?(?:\s+(?:today|tomorrow|tonight|right\s+now|now|this\s+week))?""" +
            """(?:\s+(?:in|for|at|of))?\s+([A-Za-z][A-Za-z .'-]{1,60})""",
        setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL)
    )
    private val WEATHER_LOCATION_SPLIT = Regex(
        """(?i)\s+(?:today|tomorrow|tonight|right\s+now|now|please|this\s+week|and|then|""" +
            """on\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b"""
    )
    private val RECALL_INTENT = Regex(
        """\b(?:what\s+(?:do\s+you|did\s+you)\s+remember|do\s+you\s+remember|recall|""" +
            """what\s+have\s+you\s+(?:saved|stored)|what\s+is\s+in\s+(?:your\s+)?memor(?:y|ies)|""" +
            """show\s+(?:your\s+)?memor(?:y|ies))\b""",
        RegexOption.IGNORE_CASE
    )
    private val FORGET_INTENT = Regex(
        """(?is)^\s*(?:please\s+)?forget\s+(?:that\s+)?(.+)\z"""
    )
    private val REMEMBER_INTENT = Regex(
        """(?is)^\s*(?:please\s+)?(?:remember(?:\s+that)?|save\s+(?:this|that)|store\s+this|note\s+that)\b[:\s,-]*(.+)\z"""
    )
    private val RECALL_QUERY = Regex(
        """(?is)\b(?:what\s+(?:do\s+you|did\s+you)\s+remember|do\s+you\s+remember|remember|recall)\s+(?:about\s+)?(.+)\z"""
    )

    private val SEARCH_PREFIX = Regex(
        """^(?:(?:please|can\s+you|could\s+you|would\s+you)\s+)*""" +
            """(?:search(?:\s+(?:the\s+)?(?:web|internet|online))?|look\s+up|google|""" +
            """browse(?:\s+(?:the\s+)?(?:web|internet))?|find\s+out|find)\s+""" +
            """(?:(?:for|about)\s+)?(?:the\s+)?""",
        RegexOption.IGNORE_CASE
    )
    private val SEARCH_TRAILING = Regex(
        """\s*\b(?:please\s+)?(?:search(?:\s+(?:the\s+)?(?:web|online))?|look\s+it\s+up)\s*[.!?]*\z""",
        RegexOption.IGNORE_CASE
    )
    private val SEARCH_ONLINE_SUFFIX = Regex(
        """\s*\b(?:on\s+the\s+web|on\s+the\s+internet|online|for\s+me)\s*[.!?]*\z""",
        RegexOption.IGNORE_CASE
    )

    private val TIMEZONES = listOf(
        "kerala" to "Asia/Kolkata",
        "malappuram" to "Asia/Kolkata",
        "kolkata" to "Asia/Kolkata",
        "delhi" to "Asia/Kolkata",
        "india" to "Asia/Kolkata",
        "ist" to "Asia/Kolkata",
        "tokyo" to "Asia/Tokyo",
        "japan" to "Asia/Tokyo",
        "london" to "Europe/London",
        "new york" to "America/New_York",
        "dubai" to "Asia/Dubai",
        "singapore" to "Asia/Singapore",
        "sydney" to "Australia/Sydney",
        "utc" to "UTC",
        "gmt" to "UTC"
    )

    private val ARITH_TRIGGER = Regex(
        """^\s*(?:(?:please|also)\s+)*(?:calculate|compute|evaluate|what\s+is|what's|how\s+much\s+is|solve)\s+""",
        RegexOption.IGNORE_CASE
    )
    private val ARITH_DECIMAL_SUFFIX = Regex(
        """\s*(?:as\s+a\s+decimal|as\s+a\s+fraction|as\s+a\s+number|please)\s*\??\s*\z""",
        RegexOption.IGNORE_CASE
    )
    private val ARITH_ALLOWED = Regex("""^[0-9\s+\-*/().,%^*]+\z""")
    private val HAS_OPERATOR = Regex("""[+\-*/^%]|sqrt|\)""")
    private val PERCENT_OF = Regex(
        """(\d+(?:\.\d+)?)\s*(?:%|percent)\s*of\s*(\d+(?:\.\d+)?)""",
        RegexOption.IGNORE_CASE
    )
    private val SQUARE_ROOT = Regex(
        """\bsquare\s+root\s+of\s+(\d+(?:\.\d+)?)\b""",
        RegexOption.IGNORE_CASE
    )
    private val SQUARED = Regex("""\b(\d+(?:\.\d+)?)\s+squared\b""", RegexOption.IGNORE_CASE)
    private val CUBED = Regex("""\b(\d+(?:\.\d+)?)\s+cubed\b""", RegexOption.IGNORE_CASE)
    private val POWER_OF = Regex("""\bto\s+the\s+power\s+of\b""", RegexOption.IGNORE_CASE)
    private val TIMES_WORD = Regex("""\b(?:times|multiplied\s+by)\b""", RegexOption.IGNORE_CASE)
    private val PLUS_WORD = Regex("""\bplus\b""", RegexOption.IGNORE_CASE)
    private val MINUS_WORD = Regex("""\bminus\b""", RegexOption.IGNORE_CASE)
    private val DIVIDED_BY_WORD = Regex("""\bdivided\s+by\b""", RegexOption.IGNORE_CASE)
    private val OVER_WORD = Regex("""\bover\b""", RegexOption.IGNORE_CASE)
    private val THEN_SPLIT = Regex("""(?is),?\s*\bthen\b""")
    private val THEN_OP = Regex(
        """(?is)\b(divide|multiply|add|subtract)\s+(?:the\s+result\s+|the\s+answer\s+|it\s+|that\s+)?(?:by\s+)?(\d+(?:\.\d+)?)\b"""
    )
    private val CLAUSE_SPLIT = Regex("""(?is)\s+\band\b\s+|[,;]+""")
    private val TOKEN_RE = Regex("""[a-z']+""")
    private val LEADING_FILLER = Regex(
        """(?i)^(?:(?:be|is|will|to|like|in|for|at|of|the|it|please|tell|show|give|get|check|me)\b[\s,]*)+"""
    )

    private val WEATHER_STOPWORDS = setOf(
        "today", "tomorrow", "tomorrow's", "tomorrows", "tonight", "right", "now",
        "please", "this", "week", "and", "then", "on", "monday", "tuesday",
        "wednesday", "thursday", "friday", "saturday", "sunday", "for", "the",
        "next", "in", "at", "of", "like", "weather", "forecast", "temperature",
        "humidity", "rain", "raining", "what", "what's", "whats", "is", "it",
        "how", "hot", "cold", "current", "latest", "news", "about", "state",
        "city", "place", "search", "web", "internet", "online", "look", "up",
        "google", "find", "out", "me", "a", "an", "be", "will", "there",
        "tell", "show", "give", "get", "check", "know", "can", "could", "would",
        "you", "how's", "hows", "much", "many", "degrees", "degree", "wind",
        "windy", "sunny", "cloudy", "climate", "conditions", "condition"
    )

    private val WORD_PROBLEMS: List<Pair<Regex, (MatchResult) -> String>> = listOf(
        Regex(
            """(?is)^\s*(?:if\s+)?(?:a|an|the|one|each)\s+[\w\s-]+?\bcosts?\s+(?:is\s+|of\s+)?""" +
                """(?:₹|rs\.?|rupees?|\$)?\s*(\d+(?:\.\d+)?)\b.*""" +
                """\b(?:what\s+do|how\s+much\s+do|how\s+much\s+for|what\s+is\s+the\s+cost\s+of|""" +
                """what\s+is\s+the\s+price\s+of)\s+(\d+(?:\.\d+)?)\b"""
        ) to { m -> "${m.groupValues[1]} * ${m.groupValues[2]}" },
        Regex(
            """(?is)\bhas\s+(\d+(?:\.\d+)?)\s+\w+.*\bhow\s+many\b.*\bin\s+(\d+(?:\.\d+)?)\s+\w+"""
        ) to { m -> "${m.groupValues[1]} * ${m.groupValues[2]}" },
        Regex(
            """(?is)\b(\d+(?:\.\d+)?)\s+\w+\s+split\s+(?:equally\s+)?into\s+(\d+(?:\.\d+)?)\s+\w+"""
        ) to { m -> "${m.groupValues[1]} / ${m.groupValues[2]}" },
        Regex(
            """(?is)\b(\d+(?:\.\d+)?)\s*(?:km/h|km\s+per\s+hour|mph)\s+for\s+(\d+(?:\.\d+)?)\s*hours?"""
        ) to { m -> "${m.groupValues[1]} * ${m.groupValues[2]}" }
    )

    private fun isCapabilityOrMeta(text: String): Boolean {
        val lower = text.trim().lowercase(Locale.US)
        if (Regex("""^(?:what|which|list|tell\s+me\s+(?:about\s+)?)(?:\s+all)?(?:\s+your)?\s*(?:tools|capabilities|features|functions)\b""").containsMatchIn(lower)) {
            return true
        }
        if (Regex("""^(?:what\s+can\s+you\s+do|what\s+are\s+you\s+able\s+to\s+do|how\s+(?:can|do)\s+you\s+help|what\s+do\s+you\s+support)\b""").containsMatchIn(lower)) {
            return true
        }
        if (Regex("""\btools?\b""").containsMatchIn(lower) &&
            Regex("""\b(?:do\s+you\s+have|have\s+you\s+got|can\s+you\s+use|are\s+you\s+able\s+to\s+use|how\s+do\s+i\s+use|how\s+do\s+you\s+use|what\s+tools|which\s+tools|list\s+(?:your\s+)?tools|available\s+tools|your\s+tools|use\s+any\s+tools|using\s+tools|can\s+you\s+access)\b""").containsMatchIn(lower)
        ) {
            return true
        }
        if (Regex("""^(?:can\s+you|do\s+you)\s+(?:search|browse|access)\s+(?:the\s+)?(?:web|internet|online)\s*\??\s*$""").containsMatchIn(lower)) {
            return true
        }
        if (Regex("""^(?:do\s+you\s+have|can\s+you\s+access|can\s+you\s+use|are\s+you\s+able\s+to\s+use)\s+(?:a\s+|an\s+|any\s+)?(?:web|internet|online|weather|calculator|python|memory|search|browsing|fetching)\b[^?]*\??\s*$""").containsMatchIn(lower)) {
            return true
        }
        return false
    }

    private fun hasExplicitSearch(text: String): Boolean =
        EXPLICIT_SEARCH.containsMatchIn(text) || EXPLICIT_SEARCH_CMD.containsMatchIn(text)

    fun plan(message: String): List<PlannedCall> {
        val text = message.trim()
        if (text.isEmpty()) return emptyList()
        val lower = text.lowercase(Locale.US)

        // Capability/meta questions and web-app generation requests are
        // answered directly by the model, never routed to a tool.
        if (isCapabilityOrMeta(text) || HtmlQuality.isHtmlGenerationRequest(text)) {
            return emptyList()
        }

        if (RECALL_INTENT.containsMatchIn(text)) {
            return listOf(
                PlannedCall("recall", JSONObject().put("query", recallQuery(text)))
            )
        }
        val forgetMatch = FORGET_INTENT.matchEntire(text)
        if (forgetMatch != null) {
            val query = letMatches(forgetMatch, 1).trim().trim('?', '.', '!', ' ').take(500)
            if (query.isNotEmpty()) {
                return listOf(
                    PlannedCall("forget", JSONObject().put("text", query))
                )
            }
        }
        val rememberMatch = REMEMBER_INTENT.matchEntire(text)
        if (rememberMatch != null) {
            val fact = letMatches(rememberMatch, 1).trim().trim('?', '.', '!', ' ').take(1000)
            if (fact.isNotEmpty()) {
                return listOf(
                    PlannedCall("remember", JSONObject().put("text", fact))
                )
            }
        }

        val calls = ArrayList<PlannedCall>()

        val urlMatch = URL_RE.find(text)
        if (urlMatch != null) {
            val url = urlMatch.value.trimEnd('.', ',', ';', '!', '?', ')', ']')
            calls.add(PlannedCall("fetch_url", JSONObject().put("url", url)))
        }

        var hasWeather = false
        if (WEATHER_INTENT.containsMatchIn(text)) {
            val location = extractWeatherLocation(text)
            if (location.isNotEmpty()) {
                calls.add(PlannedCall("weather", JSONObject().put("location", location)))
                hasWeather = true
            }
        }

        if (!lower.contains("time complexity") && !lower.contains("time zone") &&
            DATETIME_INTENT.containsMatchIn(text)
        ) {
            calls.add(
                PlannedCall("get_datetime", JSONObject().put("timezone", detectTimezone(text)))
            )
        }

        if (needsWebSearch(text)) {
            calls.add(
                PlannedCall(
                    "web_search",
                    JSONObject().put("query", cleanSearchQuery(searchQuerySource(text)))
                )
            )
        }

        val expr = extractMathAny(text)
        if (expr != null) {
            calls.add(PlannedCall("calculator", JSONObject().put("expression", expr)))
        }

        val unique = LinkedHashMap<String, PlannedCall>()
        for (call in calls) {
            val key = call.name + ":" + call.arguments.toString()
            if (!unique.containsKey(key)) unique[key] = call
        }
        return unique.values.take(4).toList()
    }

    fun toolLine(call: PlannedCall): String {
        val payload = JSONObject()
        payload.put("name", call.name)
        payload.put("arguments", call.arguments)
        return "TOOL: $payload"
    }

    fun detectTimezone(text: String): String {
        for ((name, zone) in TIMEZONES) {
            if (Regex("""\b${Regex.escape(name)}\b""", RegexOption.IGNORE_CASE).containsMatchIn(text)) {
                return zone
            }
        }
        return ""
    }

    fun cleanSearchQuery(text: String): String {
        var q = text.trim()
        q = SEARCH_PREFIX.replaceFirst(q, "")
        q = SEARCH_TRAILING.replace(q, "").trim()
        q = SEARCH_ONLINE_SUFFIX.replace(q, "").trim()
        q = q.trim('"', '\'').trimEnd('?', '.', '!', ',', ' ').trim()
        q = q.replace(Regex("""\s+"""), " ")
        if (q.isEmpty()) {
            q = text.replace(Regex("""\s+"""), " ").trim()
                .trimEnd('?', '.', '!', ',', ' ')
        }
        return if (q.length > 180) q.take(180) else q
    }

    private fun letMatches(match: MatchResult, index: Int): String =
        if (index < match.groupValues.size) match.groupValues[index] else ""

    private fun valid(expr: String): Boolean = try {
        Calculator.evaluate(expr)
        true
    } catch (_: Exception) {
        false
    }

    private fun parseArithmeticPhrase(text: String): String? {
        var s = ARITH_TRIGGER.replaceFirst(text.trim(), "").trim()
        s = ARITH_DECIMAL_SUFFIX.replace(s, "").trim()
        s = s.trimEnd('?', ' ').trim()
        if (!Regex("""\d""").containsMatchIn(s)) return null

        s = PERCENT_OF.replace(s) { m -> "${m.groupValues[1]} / 100 * ${m.groupValues[2]}" }
        s = SQUARE_ROOT.replace(s) { m -> "sqrt(${m.groupValues[1]})" }
        s = SQUARED.replace(s) { m -> "(${m.groupValues[1]} ** 2)" }
        s = CUBED.replace(s) { m -> "(${m.groupValues[1]} ** 3)" }
        s = POWER_OF.replace(s, "**")
        s = TIMES_WORD.replace(s, "*")
        s = PLUS_WORD.replace(s, "+")
        s = MINUS_WORD.replace(s, "-")
        s = DIVIDED_BY_WORD.replace(s, "/")
        s = OVER_WORD.replace(s, "/")
        s = s.replace("×", "*").replace("÷", "/").replace("^", "**")
        s = s.replace(Regex("""\s+"""), " ").trim().trimEnd('.', ',', ';', ':', '!', '?', ' ')
        if (s.isEmpty() || !ARITH_ALLOWED.matches(s)) return null
        s = s.replace("=", "")
        if (!HAS_OPERATOR.containsMatchIn(s)) return null
        if (Regex("""\d{1,4}[-/]\d{1,2}[-/]\d{1,4}""").matches(s)) return null
        return if (valid(s)) s else null
    }

    private fun wordProblemExpr(text: String): String? {
        for ((pattern, build) in WORD_PROBLEMS) {
            val m = pattern.find(text) ?: continue
            val expr = build(m)
            if (valid(expr)) return expr
        }
        return null
    }

    private fun inferMath(text: String): String? {
        val parts = THEN_SPLIT.split(text, limit = 2)
        val head = parts[0].trim()
        var expr = parseArithmeticPhrase(head) ?: wordProblemExpr(head)
        if (expr == null) return null
        if (parts.size > 1) {
            val m = THEN_OP.find(parts[1])
            if (m != null) {
                val op = when (m.groupValues[1].lowercase(Locale.US)) {
                    "divide" -> "/"
                    "multiply" -> "*"
                    "add" -> "+"
                    else -> "-"
                }
                val combined = "($expr) $op ${m.groupValues[2]}"
                if (valid(combined)) expr = combined
            }
        }
        return expr
    }

    private fun extractMathAny(text: String): String? {
        val direct = inferMath(text)
        if (direct != null) return direct
        val clauses = CLAUSE_SPLIT.split(text)
        if (clauses.size > 1) {
            for (clause in clauses) {
                val expr = inferMath(clause.trim())
                if (expr != null) return expr
            }
        }
        return null
    }

    fun extractWeatherLocation(text: String): String {
        val m = WEATHER_LOCATION.find(text) ?: return ""
        var loc = m.groupValues[1]
        loc = WEATHER_LOCATION_SPLIT.split(loc)[0]
        loc = LEADING_FILLER.replace(loc.trim(), "").trim()
        loc = loc.trim(' ', '.', ',', '!', '?', '-').take(80)
        if (loc.isEmpty() || loc.lowercase(Locale.US) in setOf(
                "of", "in", "for", "at", "the", "a", "an", "like"
            )
        ) {
            return ""
        }
        return loc
    }

    private fun weatherOnlyQuery(text: String): Boolean {
        var query = cleanSearchQuery(text).lowercase(Locale.US)
        val loc = extractWeatherLocation(text).lowercase(Locale.US)
        if (loc.isNotEmpty()) query = query.replace(loc, " ")
        val tokens = TOKEN_RE.findAll(query).map { it.value }.toList()
        return tokens.isEmpty() || tokens.all { it in WEATHER_STOPWORDS }
    }

    private fun needsWebSearch(text: String): Boolean {
        val clauses = text.split(Regex("""(?is)(?<=[.!?])\s+|\s+\band\b\s+|\s+\balso\b\s+"""))
            .map { it.trim() }
            .filter { it.isNotEmpty() }
        for (clause in clauses) {
            if (weatherOnlyQuery(clause)) continue
            if (isCapabilityOrMeta(clause)) continue
            if (hasExplicitSearch(clause) || FRESH_SEARCH.containsMatchIn(clause)) {
                return true
            }
        }
        return false
    }

    fun searchQuerySource(text: String): String {
        val clauses = text.split(Regex("""(?is)(?<=[.!?])\s+|\s+\band\b\s+|\s+\balso\b\s+"""))
            .map { it.trim() }
            .filter { it.isNotEmpty() }

        fun pick(skipWeatherOnly: Boolean): String? {
            for (clause in clauses) {
                if (skipWeatherOnly && weatherOnlyQuery(clause)) continue
                if (isCapabilityOrMeta(clause)) continue
                if (hasExplicitSearch(clause) || FRESH_SEARCH.containsMatchIn(clause)) {
                    val q = cleanSearchQuery(clause)
                    if (q.isNotEmpty() && q.lowercase(Locale.US) !in setOf(
                            "search the web", "search online", "web", "search"
                        )
                    ) {
                        return clause
                    }
                }
            }
            return null
        }

        if (clauses.any { WEATHER_INTENT.containsMatchIn(it) }) {
            val nonWeather = pick(skipWeatherOnly = true)
            if (nonWeather != null) return nonWeather
        }
        return pick(skipWeatherOnly = false) ?: text
    }

    private fun recallQuery(text: String): String {
        val m = RECALL_QUERY.find(text) ?: return ""
        val q = m.groupValues[1].trim().trimEnd('?', '.', '!', ' ')
        if (q.lowercase(Locale.US) in setOf("me", "myself", "i", "anything")) return ""
        return q.take(120)
    }
}
