package it.magazzino.filamenti.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Schema = darkColorScheme(
    primary = Arancione,
    onPrimary = Color.White,
    primaryContainer = ArancioneScuro,
    onPrimaryContainer = Color.White,
    secondary = Arancione,
    background = Sfondo,
    onBackground = Color(0xFFEEEEEE),
    surface = Sfondo,
    onSurface = Color(0xFFEEEEEE),
    surfaceVariant = Card,
    onSurfaceVariant = Color(0xFFCCCCCC),
    surfaceContainer = Card,
    surfaceContainerHigh = Card2,
    surfaceContainerHighest = Card2,
    surfaceContainerLow = Card,
    secondaryContainer = ArancioneScuro,
    onSecondaryContainer = Color.White,
)

@Composable
fun MagazzinoFilamentiTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Schema, typography = Typography, content = content)
}
