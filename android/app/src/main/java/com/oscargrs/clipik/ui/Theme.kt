package com.oscargrs.clipik.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import com.oscargrs.clipik.R

/**
 * Cores da família Pulso / Vitrine / Clipik: fundo cinza levemente azulado com superfícies
 * brancas por cima, claro e escuro conforme o celular. O que é só do Clipik é o painel, do
 * ciano ao azul. A versão para Windows (app.py) usa os mesmos valores.
 */
@Immutable
data class Cores(
    val bg: Color, val surface: Color, val surface2: Color, val border: Color,
    val text: Color, val muted: Color, val accent: Color, val onAccent: Color,
    val heroTop: Color, val heroBase: Color, val success: Color, val danger: Color,
    val dangerSoft: Color, val segment: Color,
)

private val Claro = Cores(
    bg = Color(0xFFF2F4F8), surface = Color.White, surface2 = Color(0xFFE7EBF2),
    border = Color(0xFFE2E7EF), text = Color(0xFF0E1726), muted = Color(0xFF5A6476),
    accent = Color(0xFF1570DC), onAccent = Color.White,
    heroTop = Color(0xFF0C93CE), heroBase = Color(0xFF1450C4),
    success = Color(0xFF16803C), danger = Color(0xFFD42A2A), dangerSoft = Color(0xFFFCE8E8), segment = Color.White,
)

private val Escuro = Cores(
    bg = Color(0xFF0A0D12), surface = Color(0xFF161A22), surface2 = Color(0xFF252B36),
    border = Color(0xFF262C37), text = Color(0xFFEEF2F8), muted = Color(0xFF9CA6B5),
    accent = Color(0xFF5AA9FF), onAccent = Color(0xFF06121F),
    heroTop = Color(0xFF0B82B8), heroBase = Color(0xFF1244A6),
    success = Color(0xFF4ADE80), danger = Color(0xFFF87171), dangerSoft = Color(0xFF2A1518), segment = Color(0xFF465062),
)

val LocalCores = staticCompositionLocalOf { Claro }

val Bg @Composable get() = LocalCores.current.bg
val Surface @Composable get() = LocalCores.current.surface
val Surface2 @Composable get() = LocalCores.current.surface2
val Border @Composable get() = LocalCores.current.border
val TextMain @Composable get() = LocalCores.current.text
val Muted @Composable get() = LocalCores.current.muted
val Accent @Composable get() = LocalCores.current.accent
val OnAccent @Composable get() = LocalCores.current.onAccent
val Success @Composable get() = LocalCores.current.success
val Danger @Composable get() = LocalCores.current.danger

/** Fonte arredondada dos títulos, a mesma do Pulso e da Vitrine */
val Nunito = FontFamily(
    Font(R.font.nunito_800, FontWeight.ExtraBold),
)

@Composable
fun ClipikTheme(content: @Composable () -> Unit) {
    val escuro = isSystemInDarkTheme()
    val c = if (escuro) Escuro else Claro
    val base = if (escuro) darkColorScheme() else lightColorScheme()
    CompositionLocalProvider(LocalCores provides c) {
        MaterialTheme(
            colorScheme = base.copy(
                primary = c.accent,
                onPrimary = c.onAccent,
                background = c.bg,
                onBackground = c.text,
                surface = c.surface,
                surfaceVariant = c.surface2,
                surfaceContainer = c.surface,
                surfaceContainerHigh = c.surface,
                surfaceTint = Color.Transparent,
                onSurface = c.text,
                onSurfaceVariant = c.muted,
                outline = c.border,
                outlineVariant = c.border,
                secondaryContainer = c.accent,
                onSecondaryContainer = c.onAccent,
                error = c.danger,
            ),
            content = content,
        )
    }
}
