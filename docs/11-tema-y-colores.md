# Tema y colores en Compose

## 1. Una paleta amarillo anaranjada (claro y oscuro)

### `ui/theme/Color.kt`

```kotlin
// Claro
val Ambar = Color(0xFFF29E0C)
val Amarillo = Color(0xFFFFC94D)
val NaranjaOscuro = Color(0xFFB84E10)
val CremaFondo = Color(0xFFFFF8EE)
val TextoOscuro = Color(0xFF2D1600)

// Oscuro
val AmbarClaro = Color(0xFFFFB84D)
val AmarilloClaro = Color(0xFFFFD77A)
val NaranjaClaro = Color(0xFFFF9A5C)
val CafeFondo = Color(0xFF1C1610)
val TextoClaro = Color(0xFFF2E6D8)
val CafeProfundo = Color(0xFF3D2400)
```

### `ui/theme/Theme.kt`

```kotlin
private val DarkColorScheme = darkColorScheme(
    primary = AmbarClaro,
    onPrimary = CafeProfundo,
    secondary = AmarilloClaro,
    onSecondary = CafeProfundo,
    tertiary = NaranjaClaro,
    onTertiary = CafeProfundo,
    background = CafeFondo,
    onBackground = TextoClaro,
    surface = CafeFondo,
    onSurface = TextoClaro
)

private val LightColorScheme = lightColorScheme(
    primary = Ambar,
    onPrimary = TextoOscuro,
    secondary = Amarillo,
    onSecondary = TextoOscuro,
    tertiary = NaranjaOscuro,
    onTertiary = Color.White,
    background = CremaFondo,
    onBackground = TextoOscuro,
    surface = CremaFondo,
    onSurface = TextoOscuro
)
```

### Lo que hay que entender

- Cada color `on…` es el color del texto o icono que va **encima** del color con su nombre: `onPrimary` es el texto de un botón `primary`. Sobre un amarillo claro el texto va café oscuro, porque en blanco casi no se lee.
- La función del tema trae `dynamicColor: Boolean = true`. En Android 12 o superior eso toma los colores del fondo de pantalla del teléfono e **ignora tu paleta**. Ponlo en `false` para ver tus colores.
- Para usar un color en una pantalla: `MaterialTheme.colorScheme.primary`.

## 2. La barra de estado

Con `targetSdk` 35 o superior (Android 15+), la app siempre va de borde a borde: la barra de estado es **transparente** y se ve lo que haya detrás. `window.statusBarColor` está deprecado y Android 15+ lo ignora. Así que no se le "pone color": se pinta detrás y se eligen los iconos.

### El color: lo pinta el `TopAppBar`

El `TopAppBar` de Material 3 ya extiende su fondo por debajo de la barra de estado. Con `containerColor = MaterialTheme.colorScheme.primary` esa zona queda del mismo color. Solo comprueba que:

- `MainActivity` llame a `enableEdgeToEdge()` antes de `setContent`.
- El `TopAppBar` esté en el `topBar` del `Scaffold` y que no le pongas `padding` arriba al `Scaffold`.

En pantallas sin `TopAppBar` se verá el `background` del tema.

### Los iconos (hora, batería): desde el tema

Si tu `primary` es claro en los dos modos, los iconos deben ser oscuros siempre. En `Theme.kt`, dentro de la función del tema y antes de `MaterialTheme(...)`:

```kotlin
val view = LocalView.current
if (!view.isInEditMode) {
    SideEffect {
        val window = (view.context as Activity).window
        WindowCompat.getInsetsController(window, view)
            .isAppearanceLightStatusBars = true
    }
}
```

Imports: `android.app.Activity`, `androidx.compose.runtime.SideEffect`, `androidx.compose.ui.platform.LocalView`, `androidx.core.view.WindowCompat`.

- `isAppearanceLightStatusBars = true` significa "la barra es clara, pon los iconos **oscuros**". El nombre confunde.
- `SideEffect` lo vuelve a aplicar después de cada recomposición, así que se mantiene si cambia el tema.
- `isInEditMode` evita que falle la vista previa de Android Studio.
