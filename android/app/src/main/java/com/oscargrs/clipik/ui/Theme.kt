package com.oscargrs.clipik.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// Mesma paleta do Clipik para Windows
val Bg = Color(0xFF0B0F17)
val Surface = Color(0xFF121826)
val Surface2 = Color(0xFF1A2233)
val Border = Color(0xFF253045)
val TextMain = Color(0xFFE8ECF3)
val Muted = Color(0xFF8A94A8)
val Accent = Color(0xFF2D84FF)
val AccentSoft = Color(0xFF16294A)
val Success = Color(0xFF22C55E)
val Danger = Color(0xFFF87171)

@Composable
fun ClipikTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Accent,
            onPrimary = Color.White,
            background = Bg,
            surface = Surface,
            surfaceVariant = Surface2,
            surfaceContainer = Surface2,
            surfaceContainerHigh = Surface2,
            onSurface = TextMain,
            onSurfaceVariant = Muted,
            outline = Border,
            outlineVariant = Border,
            secondaryContainer = Accent,
            onSecondaryContainer = Color.White,
            error = Danger,
        ),
        content = content,
    )
}
