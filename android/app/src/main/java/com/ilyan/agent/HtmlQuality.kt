package com.ilyan.agent

import java.util.Locale

/**
 * HTML/CSS/JS generation helpers mirroring agent/webgen.py.
 *
 * Small local models sometimes truncate pages, drop the viewport meta tag,
 * use undefined CSS classes or leave JavaScript referencing missing IDs.
 * Web-app requests are routed away from tools, given a larger token budget,
 * validated here, and repaired once when necessary.
 */
object HtmlQuality {
    private val VOID = setOf(
        "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"
    )
    private val DOCTYPE = Regex("""^\s*<!doctype\s+html>""", RegexOption.IGNORE_CASE)
    private val CLOSING_HTML = Regex("""</html>\s*$""", RegexOption.IGNORE_CASE)
    private val VIEWPORT = Regex(
        """<meta[^>]+name\s*=\s*["']viewport["'][^>]*>""",
        RegexOption.IGNORE_CASE
    )
    private val FENCE = Regex(
        """```(?:html)?\s*(.*?)```""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val START_DOC = Regex(
        """<!doctype\s+html\b.*""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val START_HTML = Regex(
        """<html\b.*""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val STYLE_BLOCK = Regex(
        """<style[^>]*>(.*?)</style>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val SCRIPT_BLOCK = Regex(
        """<script[^>]*>(.*?)</script>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val COMMENT = Regex(
        """<!--.*?-->""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)
    )
    private val TAG = Regex("""<\s*(/?)\s*([A-Za-z][\w:-]*)\b[^>]*?(/?)>""")
    private val CLASS_DEF = Regex("""\.([A-Za-z][\w-]*)""")
    private val CLASS_ATTR = Regex("""class\s*=\s*["']([^"']+)["']""", RegexOption.IGNORE_CASE)
    private val JS_CLASS_ATTR = Regex("""className\s*=\s*["']([^"']+)["']""", RegexOption.IGNORE_CASE)
    private val JS_CLASS_LIST = Regex("""classList\.(?:add|toggle)\(\s*["']([^"']+)["']""", RegexOption.IGNORE_CASE)
    private val ID_ATTR = Regex("""\bid\s*=\s*["']([^"']+)["']""", RegexOption.IGNORE_CASE)
    private val GET_BY_ID = Regex("""getElementById\(\s*["']([^"']+)["']""", RegexOption.IGNORE_CASE)
    private val DOLLAR_BY_ID = Regex("\\$\\(\\s*[\"']([^\"']+)[\"']")

    private val CREATE_VERB = Regex(
        """\b(?:build|create|make|design|develop|code|write|generate|craft|prototype|clone|draw)\b""",
        RegexOption.IGNORE_CASE
    )
    private val WEB_TERM = Regex(
        """\b(?:html|css|javascript|js|webpage|web\s*page|website|web\s*app|landing\s+page|single[-\s]?file|front[-\s]?end)\b""",
        RegexOption.IGNORE_CASE
    )
    private val UI_TERM = Regex(
        """\b(?:app|application|ui|interface|page|screen|website|dashboard|landing\s+page|form|game|mockup|layout|design|template)\b""",
        RegexOption.IGNORE_CASE
    )
    private val NOT_GENERATION = Regex(
        """^\s*(?:how|what|why|when|where|which|who|explain|show\s+me\s+how|can\s+you\s+explain)\b""",
        RegexOption.IGNORE_CASE
    )

    fun isHtmlDocument(text: String?): Boolean {
        val trimmed = (text ?: "").trimStart()
        return trimmed.startsWith("<!doctype html", ignoreCase = true) ||
            trimmed.startsWith("<html", ignoreCase = true)
    }

    fun isHtmlGenerationRequest(message: String?): Boolean {
        val text = (message ?: "").trim()
        if (text.isEmpty() || NOT_GENERATION.containsMatchIn(text)) return false
        val lower = text.lowercase(Locale.US)
        val create = CREATE_VERB.containsMatchIn(text)
        val web = WEB_TERM.containsMatchIn(text)
        if ("python" in lower && !web) return false
        if (web && (create || "design" in lower)) return true
        return create && UI_TERM.containsMatchIn(text)
    }

    fun extractHtml(text: String?): String? {
        val raw = (text ?: "").trim()
        if (raw.isEmpty()) return null
        val candidates = ArrayList<String>()
        FENCE.find(raw)?.let { match ->
            val value = match.groupValues[1].trim()
            if (value.isNotEmpty()) candidates.add(value)
        }
        START_DOC.find(raw)?.let { candidates.add(it.value.trim()) }
        START_HTML.find(raw)?.let { candidates.add(it.value.trim()) }
        for (candidate in candidates) {
            var value = candidate.trim()
            val end = value.lowercase(Locale.US).lastIndexOf("</html>")
            if (end >= 0) value = value.substring(0, end + 7)
            if (DOCTYPE.containsMatchIn(value) || Regex("""^\s*<html\b""", RegexOption.IGNORE_CASE).containsMatchIn(value)) {
                return value.trim()
            }
        }
        return null
    }

    fun validate(html: String?): List<String> {
        val text = html ?: ""
        val errors = ArrayList<String>()
        if (!DOCTYPE.containsMatchIn(text)) errors.add("missing <!DOCTYPE html>")
        if (!CLOSING_HTML.containsMatchIn(text)) errors.add("missing closing </html>")
        if (!VIEWPORT.containsMatchIn(text)) errors.add("missing responsive viewport meta")

        val style = STYLE_BLOCK.findAll(text).joinToString("\n") { it.groupValues[1] }
        val script = SCRIPT_BLOCK.findAll(text).joinToString("\n") { it.groupValues[1] }
        val withoutCode = SCRIPT_BLOCK.replace(STYLE_BLOCK.replace(COMMENT.replace(text, " "), " "), " ")

        val stack = ArrayList<String>()
        var tagErrors = 0
        for (match in TAG.findAll(withoutCode)) {
            val closing = match.groupValues[1] == "/"
            val name = match.groupValues[2].lowercase(Locale.US)
            val selfClosing = match.groupValues[3] == "/"
            if (name in VOID || selfClosing) continue
            if (!closing) {
                stack.add(name)
            } else if (stack.isEmpty() || stack.last() != name) {
                if (tagErrors < 3) errors.add("unexpected </$name>")
                tagErrors++
            } else {
                stack.removeAt(stack.lastIndex)
            }
        }
        if (stack.isNotEmpty() && tagErrors < 3) {
            errors.add("unclosed " + stack.joinToString(","))
        }

        if (style.count { it == '{' } != style.count { it == '}' }) {
            errors.add("unbalanced CSS braces")
        }
        val defined = CLASS_DEF.findAll(style).map { it.groupValues[1] }.toHashSet()
        val used = LinkedHashSet<String>()
        for (match in CLASS_ATTR.findAll(text)) used.addAll(match.groupValues[1].split(Regex("""\s+""")).filter { it.isNotBlank() })
        for (match in JS_CLASS_ATTR.findAll(text)) used.addAll(match.groupValues[1].split(Regex("""\s+""")).filter { it.isNotBlank() })
        for (match in JS_CLASS_LIST.findAll(script)) used.addAll(match.groupValues[1].split(Regex("""\s+""")).filter { it.isNotBlank() })
        val missingClasses = used.filter { it !in defined }.sorted()
        if (missingClasses.isNotEmpty()) {
            errors.add("undefined CSS classes: " + missingClasses.take(5).joinToString(", "))
        }

        val ids = ID_ATTR.findAll(withoutCode).map { it.groupValues[1] }.toHashSet()
        val refs = LinkedHashSet<String>()
        for (match in GET_BY_ID.findAll(script)) refs.add(match.groupValues[1])
        for (match in DOLLAR_BY_ID.findAll(script)) refs.add(match.groupValues[1])
        val missingIds = refs.filter { it !in ids }.sorted()
        if (missingIds.isNotEmpty()) {
            errors.add("JS references missing ids: " + missingIds.take(5).joinToString(", "))
        }
        if (text.length > 12000) errors.add("HTML is too long")
        return errors
    }
}
