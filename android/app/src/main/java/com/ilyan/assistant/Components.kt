package com.ilyan.assistant

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.abs

/**
 * The voice orb: a white core on black with pulsing rings while listening or
 * speaking, waveform bars inside the core, and a black microphone glyph when idle.
 */
@Composable
fun VoiceOrb(
    listening: Boolean,
    speaking: Boolean,
    level: Float,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    diameter: Dp = 196.dp,
) {
    val transition = rememberInfiniteTransition(label = "orb")
    val ring by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1600, easing = LinearEasing)),
        label = "ring",
    )
    val wave by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(700, easing = LinearEasing)),
        label = "wave",
    )
    val active = listening || speaking

    Canvas(
        modifier
            .size(diameter)
            .clip(CircleShape)
            .clickable(onClick = onClick),
    ) {
        val c = Offset(size.width / 2f, size.height / 2f)
        val minSide = size.minDimension
        val core = minSide * 0.21f

        if (active) {
            for (k in 0..2) {
                val phase = (ring + k / 3f) % 1f
                val r = core + phase * minSide * 0.29f
                drawCircle(
                    color = Color.White,
                    radius = r,
                    center = c,
                    alpha = (1f - phase) * 0.45f,
                    style = Stroke(width = 1.4.dp.toPx()),
                )
            }
        }

        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    Color.White.copy(alpha = if (active) 0.22f else 0.10f),
                    Color.Transparent,
                ),
                center = c,
                radius = core * 2.4f,
            ),
            radius = core * 2.4f,
            center = c,
        )

        drawCircle(color = Color.White, radius = core, center = c)

        if (active) {
            val bars = 5
            val gap = core * 0.17f
            val barW = core * 0.14f
            val total = bars * barW + (bars - 1) * gap
            for (i in 0 until bars) {
                val ph = (wave + i * 0.19f) % 1f
                val tri = 1f - abs(ph * 2f - 1f)
                val loud = if (listening) (0.45f + 0.55f * level) else 0.8f
                val h = core * (0.35f + 1.0f * tri * loud)
                val x = c.x - total / 2f + i * (barW + gap)
                drawRoundRect(
                    color = Color.Black,
                    topLeft = Offset(x, c.y - h / 2f),
                    size = Size(barW, h),
                    cornerRadius = CornerRadius(barW / 2f, barW / 2f),
                )
            }
        } else {
            val capsuleW = core * 0.44f
            val capsuleH = core * 0.92f
            drawRoundRect(
                color = Color.Black,
                topLeft = Offset(c.x - capsuleW / 2f, c.y - core * 0.62f),
                size = Size(capsuleW, capsuleH),
                cornerRadius = CornerRadius(capsuleW / 2f, capsuleW / 2f),
            )
            val arcW = core * 0.86f
            drawArc(
                color = Color.Black,
                startAngle = 0f,
                sweepAngle = 180f,
                useCenter = false,
                topLeft = Offset(c.x - arcW / 2f, c.y - core * 0.18f),
                size = Size(arcW, arcW),
                style = Stroke(width = core * 0.11f),
            )
            drawLine(
                color = Color.Black,
                start = Offset(c.x, c.y + core * 0.42f),
                end = Offset(c.x, c.y + core * 0.74f),
                strokeWidth = core * 0.11f,
            )
        }
    }
}

@Composable
fun PrimaryPill(text: String, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(50))
            .background(Mono.White)
            .clickable(onClick = onClick)
            .padding(horizontal = 34.dp, vertical = 14.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(text, color = Mono.Black, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
fun SmallPill(text: String, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(50))
            .background(Mono.Panel)
            .border(1.dp, Mono.Line, RoundedCornerShape(50))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(text, color = Mono.Soft, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}

@Composable
fun Chip(text: String, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(50))
            .background(Mono.Panel)
            .border(1.dp, Mono.Line, RoundedCornerShape(50))
            .clickable(onClick = onClick)
            .padding(horizontal = 13.dp, vertical = 9.dp),
    ) {
        Text(text, color = Mono.White, fontSize = 13.sp)
    }
}

@Composable
fun SelectPill(text: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(if (selected) Mono.White else Mono.Panel)
            .border(1.dp, if (selected) Mono.White else Mono.Line, RoundedCornerShape(50))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
    ) {
        Text(
            text,
            color = if (selected) Mono.Black else Mono.Soft,
            fontSize = 12.sp,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal,
        )
    }
}

/** Round microphone button used next to the composer. */
@Composable
fun CircleMicButton(listening: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .size(46.dp)
            .clip(CircleShape)
            .background(if (listening) Mono.White else Mono.Panel)
            .border(1.dp, if (listening) Mono.White else Mono.Line, CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        val tint = if (listening) Color.Black else Color.White
        Canvas(Modifier.size(22.dp)) {
            val w = size.width
            val h = size.height
            val cw = w * 0.34f
            val ch = h * 0.52f
            drawRoundRect(
                color = tint,
                topLeft = Offset((w - cw) / 2f, h * 0.04f),
                size = Size(cw, ch),
                cornerRadius = CornerRadius(cw / 2f, cw / 2f),
            )
            drawArc(
                color = tint,
                startAngle = 0f,
                sweepAngle = 180f,
                useCenter = false,
                topLeft = Offset(w * 0.16f, h * 0.18f),
                size = Size(w * 0.68f, w * 0.68f),
                style = Stroke(width = w * 0.09f),
            )
            drawLine(
                color = tint,
                start = Offset(w / 2f, h * 0.78f),
                end = Offset(w / 2f, h * 0.98f),
                strokeWidth = w * 0.09f,
            )
        }
    }
}
