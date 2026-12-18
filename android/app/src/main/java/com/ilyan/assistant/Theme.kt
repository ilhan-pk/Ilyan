package com.ilyan.assistant

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

/** Black-and-white Apple-inspired palette. Nothing but greys. */
object Mono {
    val Black = Color(0xFF000000)
    val Near = Color(0xFF0B0B0C)
    val Panel = Color(0xFF161617)
    val Line = Color(0xFF262628)
    val White = Color(0xFFFFFFFF)
    val Soft = Color(0xCCFFFFFF)
    val Mute = Color(0xFF8E8E93)
    val Faint = Color(0xFF5A5A5E)
    val Error = Color(0xFFFF6B6B)
}

private val MonoColors = darkColorScheme(
    primary = Color(0xFFFFFFFF),
    onPrimary = Color(0xFF000000),
    secondary = Color(0xFFBFBFBF),
    onSecondary = Color(0xFF000000),
    background = Mono.Black,
    onBackground = Mono.White,
    surface = Mono.Near,
    onSurface = Mono.White,
    surfaceVariant = Mono.Panel,
    onSurfaceVariant = Mono.Mute,
    outline = Mono.Line,
    error = Mono.Error,
    onError = Color.Black,
    errorContainer = Color(0xFF2A1414),
    onErrorContainer = Color(0xFFFFD6D6),
)

@Composable
fun IlyanTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = MonoColors, content = content)
}
