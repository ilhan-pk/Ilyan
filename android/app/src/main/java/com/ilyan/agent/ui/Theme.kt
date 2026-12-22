package com.ilyan.agent.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Black = Color(0xFF000000)
private val White = Color(0xFFFFFFFF)
private val Ink = Color(0xFF111111)
private val Paper = Color(0xFFF7F7F7)
private val MutedLight = Color(0xFF6B6B6B)
private val LineLight = Color(0xFFDADADA)
private val Night = Color(0xFF0A0A0A)
private val NightSurface = Color(0xFF161616)
private val NightLine = Color(0xFF303030)
private val MutedDark = Color(0xFFB8B8B8)

private val LightColors = lightColorScheme(
    primary = Ink,
    onPrimary = White,
    primaryContainer = Color(0xFFEDEDED),
    onPrimaryContainer = Ink,
    secondary = Color(0xFF444444),
    onSecondary = White,
    secondaryContainer = Paper,
    onSecondaryContainer = Ink,
    tertiary = Color(0xFF5A5A5A),
    onTertiary = White,
    background = White,
    onBackground = Ink,
    surface = White,
    onSurface = Ink,
    surfaceVariant = Paper,
    onSurfaceVariant = MutedLight,
    outline = LineLight,
    outlineVariant = Color(0xFFEAEAEA),
    error = Color(0xFFB3261E),
    onError = White
)

private val DarkColors = darkColorScheme(
    primary = White,
    onPrimary = Black,
    primaryContainer = NightSurface,
    onPrimaryContainer = White,
    secondary = Color(0xFFD0D0D0),
    onSecondary = Black,
    secondaryContainer = NightSurface,
    onSecondaryContainer = White,
    tertiary = Color(0xFFB0B0B0),
    onTertiary = Black,
    background = Night,
    onBackground = White,
    surface = Night,
    onSurface = White,
    surfaceVariant = NightSurface,
    onSurfaceVariant = MutedDark,
    outline = NightLine,
    outlineVariant = Color(0xFF222222),
    error = Color(0xFFFF8A80),
    onError = Black
)

@Composable
fun IlyanTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content
    )
}
