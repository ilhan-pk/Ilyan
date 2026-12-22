package com.ilyan.agent

import java.math.BigDecimal
import java.math.RoundingMode
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.asin
import kotlin.math.atan
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.ln
import kotlin.math.log10
import kotlin.math.log2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.round
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.math.tan

/** Safe arithmetic evaluator for the calculator tool (no script engine, no eval). */
object Calculator {
    private const val MAX_EXPR_LEN = 300

    fun evaluate(expression: String): String {
        val raw = expression.trim()
        if (raw.isEmpty()) throw IllegalArgumentException("empty expression")
        if (raw.length > MAX_EXPR_LEN) throw IllegalArgumentException("expression is too long")
        val value = Parser(raw).parse()
        if (value.isNaN()) throw IllegalArgumentException("math domain error")
        if (value.isInfinite()) throw IllegalArgumentException("result is not a finite number")
        return format(value)
    }

    private fun format(value: Double): String {
        if (value == 0.0) return "0"
        if (value == floor(value) && abs(value) < 1e18) return value.toLong().toString()
        return try {
            BigDecimal.valueOf(value).setScale(12, RoundingMode.HALF_UP).stripTrailingZeros().toPlainString()
        } catch (_: Exception) {
            value.toString()
        }
    }

    private class Parser(input: String) {
        private val s: String = input.filterNot { it.isWhitespace() }
        private var pos = 0

        fun parse(): Double {
            if (s.isEmpty()) throw IllegalArgumentException("empty expression")
            val value = parseExpr()
            if (pos != s.length) throw IllegalArgumentException("invalid expression near '${s.substring(pos).take(16)}'")
            return value
        }

        private fun peek(): Char? = if (pos < s.length) s[pos] else null
        private fun peekNext(): Char? = if (pos + 1 < s.length) s[pos + 1] else null

        private fun take(c: Char): Boolean {
            if (peek() == c) {
                pos++
                return true
            }
            return false
        }

        private fun expect(c: Char) {
            if (!take(c)) throw IllegalArgumentException("invalid expression: expected '$c'")
        }

        private fun parseExpr(): Double {
            var value = parseTerm()
            while (true) {
                value = when {
                    take('+') -> value + parseTerm()
                    take('-') -> value - parseTerm()
                    else -> return value
                }
            }
        }

        private fun parseTerm(): Double {
            var value = parseUnary()
            while (true) {
                val c = peek()
                val n = peekNext()
                value = when {
                    c == '*' && n == '*' -> return value
                    take('*') -> value * parseUnary()
                    c == '/' && n == '/' -> {
                        pos += 2
                        val right = parseUnary()
                        if (right == 0.0) throw IllegalArgumentException("division by zero")
                        floor(value / right)
                    }
                    take('/') -> {
                        val right = parseUnary()
                        if (right == 0.0) throw IllegalArgumentException("division by zero")
                        value / right
                    }
                    take('%') -> {
                        val right = parseUnary()
                        if (right == 0.0) throw IllegalArgumentException("division by zero")
                        value % right
                    }
                    else -> return value
                }
            }
        }

        private fun parseUnary(): Double {
            if (take('+')) return parseUnary()
            if (take('-')) return -parseUnary()
            return parsePower()
        }

        private fun parsePower(): Double {
            val base = parsePrimary()
            if (take('^')) return checkedPow(base, parseUnary())
            if (peek() == '*' && peekNext() == '*') {
                pos += 2
                return checkedPow(base, parseUnary())
            }
            return base
        }

        private fun checkedPow(base: Double, exponent: Double): Double {
            if (abs(exponent) > 1000.0) throw IllegalArgumentException("exponent is too large")
            return base.pow(exponent)
        }

        private fun parsePrimary(): Double {
            if (take('(')) {
                val value = parseExpr()
                expect(')')
                return value
            }
            val c = peek() ?: throw IllegalArgumentException("invalid expression")
            if (c.isDigit() || c == '.') return parseNumber()
            if (c.isLetter() || c == '_') {
                val start = pos
                while (peek()?.let { it.isLetterOrDigit() || it == '_' } == true) pos++
                val name = s.substring(start, pos)
                if (take('(')) {
                    val args = ArrayList<Double>()
                    if (!take(')')) {
                        while (true) {
                            args.add(parseExpr())
                            if (take(')')) break
                            expect(',')
                            if (args.size > 4) throw IllegalArgumentException("too many arguments")
                        }
                    }
                    return callFunction(name, args)
                }
                return when (name.lowercase()) {
                    "pi" -> Math.PI
                    "e" -> Math.E
                    "tau" -> Math.PI * 2.0
                    else -> throw IllegalArgumentException("unknown name '$name'")
                }
            }
            throw IllegalArgumentException("invalid expression")
        }

        private fun parseNumber(): Double {
            val start = pos
            var seenDot = false
            while (true) {
                val c = peek() ?: break
                if (c.isDigit()) {
                    pos++
                } else if (c == '.' && !seenDot) {
                    seenDot = true
                    pos++
                } else {
                    break
                }
            }
            if (peek() == 'e' || peek() == 'E') {
                val save = pos
                pos++
                if (peek() == '+' || peek() == '-') pos++
                if (peek()?.isDigit() == true) {
                    while (peek()?.isDigit() == true) pos++
                } else {
                    pos = save
                }
            }
            return s.substring(start, pos).toDoubleOrNull()
                ?: throw IllegalArgumentException("invalid number")
        }

        private fun arity(args: List<Double>, n: Int, name: String) {
            if (args.size != n) throw IllegalArgumentException("$name expects $n argument(s)")
        }

        private fun callFunction(name: String, args: List<Double>): Double {
            if (args.size > 4) throw IllegalArgumentException("too many arguments")
            return when (name.lowercase()) {
                "abs" -> { arity(args, 1, name); abs(args[0]) }
                "sqrt" -> { arity(args, 1, name); sqrt(args[0]) }
                "sin" -> { arity(args, 1, name); sin(args[0]) }
                "cos" -> { arity(args, 1, name); cos(args[0]) }
                "tan" -> { arity(args, 1, name); tan(args[0]) }
                "asin" -> { arity(args, 1, name); asin(args[0]) }
                "acos" -> { arity(args, 1, name); acos(args[0]) }
                "atan" -> { arity(args, 1, name); atan(args[0]) }
                "log" -> { arity(args, 1, name); ln(args[0]) }
                "log2" -> { arity(args, 1, name); log2(args[0]) }
                "log10" -> { arity(args, 1, name); log10(args[0]) }
                "exp" -> { arity(args, 1, name); exp(args[0]) }
                "floor" -> { arity(args, 1, name); floor(args[0]) }
                "ceil" -> { arity(args, 1, name); ceil(args[0]) }
                "degrees" -> { arity(args, 1, name); Math.toDegrees(args[0]) }
                "radians" -> { arity(args, 1, name); Math.toRadians(args[0]) }
                "round" -> {
                    if (args.isEmpty() || args.size > 2) throw IllegalArgumentException("round expects 1 or 2 arguments")
                    val digits = if (args.size == 2) args[1].toInt() else 0
                    val factor = 10.0.pow(digits)
                    round(args[0] * factor) / factor
                }
                "min" -> {
                    if (args.isEmpty()) throw IllegalArgumentException("min expects arguments")
                    var v = args[0]
                    for (i in 1 until args.size) v = min(v, args[i])
                    v
                }
                "max" -> {
                    if (args.isEmpty()) throw IllegalArgumentException("max expects arguments")
                    var v = args[0]
                    for (i in 1 until args.size) v = max(v, args[i])
                    v
                }
                "factorial" -> {
                    arity(args, 1, name)
                    val x = args[0]
                    if (x < 0 || x != floor(x) || x > 170) throw IllegalArgumentException("factorial needs a whole number from 0 to 170")
                    var result = 1.0
                    var i = 2
                    while (i <= x.toInt()) {
                        result *= i
                        i++
                    }
                    result
                }
                else -> throw IllegalArgumentException("unknown function '$name'")
            }
        }
    }
}
