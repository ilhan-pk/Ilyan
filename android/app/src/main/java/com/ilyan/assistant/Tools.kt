package com.ilyan.assistant

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs

/** A built-in tool the assistant can use on the phone. */
data class Tool(val name: String, val description: String)

/**
 * Real on-device tools:
 *  - Calculator: exact +, -, *, /, ^, brackets and "15% of 200"
 *  - Equations: solves simple linear equations like 3x + 2 = 11
 *  - Clock: current date and time, injected into the prompt
 *  - plus the skills Ilyan was trained on (Kerala, coding, Ilhan, writing...)
 */
object Tools {

    val all = listOf(
        Tool("Calculator", "Exact sums, products, powers and percentages"),
        Tool("Equations", "Solves simple linear equations for x"),
        Tool("Clock", "Knows today's date and the time in Kerala"),
        Tool("Kerala", "Facts about Kerala and its districts"),
        Tool("Coding", "HTML, CSS, JavaScript, Node.js, Python, PHP, Java, Kotlin"),
        Tool("Writing", "Messages, emails, captions and ideas"),
        Tool("Translation", "English, Malayalam and Hindi"),
        Tool("Voice", "Talk to Ilyan and hear answers in a male voice"),
    )

    fun clockLine(): String =
        "Current date and time: " +
            SimpleDateFormat("EEEE, d MMMM yyyy, h:mm a", Locale.US).format(Date()) +
            " (IST, Malappuram, Kerala)."

    fun toolPrompt(): String =
        clockLine() + "\nYou have these tools: " +
            all.joinToString(", ") { it.name } + "."

    /** Returns an exact answer when the question is pure maths, otherwise null. */
    fun answer(prompt: String): String? {
        val q = prompt.trim().trimEnd('.', '?', '!', ' ')
        if (q.length > 80) return null
        return solveEquation(q) ?: arithmetic(q)
    }

    // ------------------------------------------------------------ equations

    private val EQUATION = Regex(
        """^(?:solve(?:\s+for\s+x)?[:\s]+)?([+-]?\d*\.?\d*)\s*\*?\s*x\s*([+-]\s*\d*\.?\d+)?\s*=\s*([+-]?\d*\.?\d+)$""",
        RegexOption.IGNORE_CASE,
    )

    private fun solveEquation(raw: String): String? {
        val m = EQUATION.matchEntire(raw) ?: return null
        val a = m.groupValues[1].let {
            when (it) {
                "", "+" -> 1.0
                "-" -> -1.0
                else -> it.toDoubleOrNull() ?: return null
            }
        }
        if (a == 0.0) return null
        val bText = m.groupValues[2].replace(" ", "").replace("+", "")
        val b = if (bText.isEmpty()) 0.0 else bText.toDoubleOrNull() ?: return null
        val c = m.groupValues[3].toDoubleOrNull() ?: return null
        val x = (c - b) / a
        if (!x.isFinite()) return null
        val signB = if (b >= 0) "+ ${fmt(b)}" else "- ${fmt(-b)}"
        val signBNoZero = if (b == 0.0) "" else " $signB"
        val xText = fmt(x)
        val check = a * x + b
        return "x = $xText\n" +
            "Check: ${fmt(a)} × $xText$signBNoZero = ${fmt(check)}"
    }

    // ----------------------------------------------------------- arithmetic

    fun arithmetic(rawInput: String): String? {
        var text = rawInput.trim().lowercase(Locale.US).replace(Regex("""\s+"""), " ")
        val prefixes = listOf(
            "what is", "what's", "whats", "calculate", "compute", "evaluate",
            "how much is", "how many is", "solve", "tell me", "find",
        )
        for (p in prefixes) {
            if (text.startsWith("$p ")) {
                text = text.substring(p.length + 1).trim()
                break
            }
        }
        text = text.trimEnd('?', '.', '!', ' ')
        val hasOperator = text.any { it in "+-*/^%" } ||
            Regex("""\d\s*x\s*\d""").containsMatchIn(text)
        if (!hasOperator) return null

        text = text
            .replace("multiplied by", "*")
            .replace("multiply by", "*")
            .replace("multiply", "*")
            .replace("times", "*")
            .replace("divided by", "/")
            .replace("divide by", "/")
            .replace("plus", "+")
            .replace("minus", "-")
            .replace("percentage of", "% of")
            .replace("percent of", "% of")
            .replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-")
        text = text.replace(Regex("""\bof\b"""), "of")

        // "15% of 200" -> "(15/100)*200"
        text = Regex("""(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)""").replace(text) { m ->
            "((${m.groupValues[1]}/100)*${m.groupValues[2]})"
        }
        // "6 x 7" or "2.5 x 4" -> multiplication
        text = Regex("""(\d)\s*x\s*(?=\d)""").replace(text, "$1*")
        text = text.replace(Regex("""\s+"""), "")

        if (text.isEmpty() || text.length > 80) return null
        if (!text.matches(Regex("""[0-9+\-*/^().%]+"""))) return null
        if (!text.any { it.isDigit() }) return null
        // A trailing % on its own ("50%") means /100.
        text = text.replace(Regex("""(\d+(?:\.\d+)?)%"""), "($1/100)")

        val value = runCatching { Parser(text).parse() }.getOrNull() ?: return null
        if (!value.isFinite()) return null
        return "Answer: ${fmt(value)}"
    }

    private class Parser(private val s: String) {
        private var i = 0

        fun parse(): Double {
            val v = expr()
            if (i != s.length) throw IllegalArgumentException("Unexpected input")
            return v
        }

        private fun peek(): Char = if (i < s.length) s[i] else '\u0000'

        private fun expr(): Double {
            var v = term()
            while (true) {
                when (peek()) {
                    '+' -> { i++; v += term() }
                    '-' -> { i++; v -= term() }
                    else -> return v
                }
            }
        }

        private fun term(): Double {
            var v = power()
            while (true) {
                when (peek()) {
                    '*' -> { i++; v *= power() }
                    '/' -> { i++; v /= power() }
                    else -> return v
                }
            }
        }

        private fun power(): Double {
            val base = unary()
            if (peek() == '^') {
                i++
                return Math.pow(base, power())
            }
            return base
        }

        private fun unary(): Double = when (peek()) {
            '+' -> { i++; unary() }
            '-' -> { i++; -unary() }
            else -> atom()
        }

        private fun atom(): Double {
            if (peek() == '(') {
                i++
                val v = expr()
                if (peek() != ')') throw IllegalArgumentException("Missing )")
                i++
                return v
            }
            val start = i
            while (i < s.length && (s[i].isDigit() || s[i] == '.')) i++
            if (start == i) throw IllegalArgumentException("Expected number")
            return s.substring(start, i).toDouble()
        }
    }

    fun fmt(v: Double): String {
        if (abs(v - Math.rint(v)) < 1e-9 && abs(v) < 1e15) return v.toLong().toString()
        return String.format(Locale.US, "%.4f", v).trimEnd('0').trimEnd('.')
    }
}
