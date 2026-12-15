package com.ilyan.chat

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** Colours used by the gradients, frosted glass and glow that Material3 does not model. */
@Immutable
data class IlyanPalette(
    val dark: Boolean,
    val backdropTop: Color,
    val backdropBottom: Color,
    val glowA: Color,
    val glowB: Color,
    val glass: Color,
    val glassStrong: Color,
    val border: Color,
    val bubbleStart: Color,
    val bubbleEnd: Color,
    val bubbleText: Color,
    val accent: Color,
    val accentAlt: Color,
    val muted: Color,
    val codeBackground: Color,
)

/** Apple-inspired light theme: airy whites, system blue, soft indigo glass. */
val IlyanLightPalette = IlyanPalette(
    dark = false,
    backdropTop = Color(0xFFFCFDFF),
    backdropBottom = Color(0xFFEDF1FA),
    glowA = Color(0xFF6E8BFF),
    glowB = Color(0xFFC08CFF),
    glass = Color(0xE6FFFFFF),
    glassStrong = Color(0xFFF4F6FC),
    border = Color(0x14000000),
    bubbleStart = Color(0xFF0A84FF),
    bubbleEnd = Color(0xFF5E5CE6),
    bubbleText = Color(0xFFFFFFFF),
    accent = Color(0xFF0A84FF),
    accentAlt = Color(0xFF5E5CE6),
    muted = Color(0xFF868C9C),
    codeBackground = Color(0xFFF1F4FA),
)

/** Futuristic dark alternative, still using the same shapes and spacing. */
val IlyanDarkPalette = IlyanPalette(
    dark = true,
    backdropTop = Color(0xFF07080D),
    backdropBottom = Color(0xFF0C0F18),
    glowA = Color(0xFF7C8CFF),
    glowB = Color(0xFFB78CFF),
    glass = Color(0xCC12151F),
    glassStrong = Color(0xFF171B27),
    border = Color(0x1FFFFFFF),
    bubbleStart = Color(0xFF2B3350),
    bubbleEnd = Color(0xFF3A2F63),
    bubbleText = Color(0xFFF2F4FB),
    accent = Color(0xFF8B9CFF),
    accentAlt = Color(0xFFB79CFF),
    muted = Color(0xFF8B93A7),
    codeBackground = Color(0xFF090B12),
)

val LocalIlyanPalette = staticCompositionLocalOf { IlyanLightPalette }

private val LightScheme = lightColorScheme(
    primary = Color(0xFF0A84FF),
    onPrimary = Color.White,
    secondary = Color(0xFF5E5CE6),
    background = Color(0xFFFCFDFF),
    onBackground = Color(0xFF15171E),
    surface = Color.White,
    onSurface = Color(0xFF15171E),
    surfaceVariant = Color(0xFFF0F3FC),
    onSurfaceVariant = Color(0xFF697086),
    outline = Color(0xFFD9DEEB),
    error = Color(0xFFD70015),
    errorContainer = Color(0xFFFFE5E5),
    onErrorContainer = Color(0xFF5C0011),
)

private val DarkScheme = darkColorScheme(
    primary = Color(0xFF8B9CFF),
    onPrimary = Color(0xFF0B0916),
    secondary = Color(0xFFB79CFF),
    background = Color(0xFF07080D),
    onBackground = Color(0xFFEFF1F8),
    surface = Color(0xFF12151F),
    onSurface = Color(0xFFEFF1F8),
    surfaceVariant = Color(0xFF171B27),
    onSurfaceVariant = Color(0xFF8B93A7),
    outline = Color(0xFF2A3042),
    error = Color(0xFFFF8A8A),
    errorContainer = Color(0xFF3A1B1F),
    onErrorContainer = Color(0xFFFFDAD6),
)

@Composable
fun IlyanTheme(darkTheme: Boolean = false, content: @Composable () -> Unit) {
    val palette = if (darkTheme) IlyanDarkPalette else IlyanLightPalette
    CompositionLocalProvider(LocalIlyanPalette provides palette) {
        MaterialTheme(
            colorScheme = if (darkTheme) DarkScheme else LightScheme,
            content = content,
        )
    }
}
