# Navegación adaptable: barra, riel o cajón

> En el teléfono la navegación principal va abajo (barra). En una tablet, abajo queda lejos del pulgar y desperdicia ancho, así que va a un lado (riel). En pantallas muy grandes puede ser un cajón fijo con textos.
> `NavigationSuiteScaffold` elige el componente correcto por ti según la [clase de tamaño de ventana](14-clases-tamano-ventana.md).
> Ejemplo: DogApp con tres secciones, **Perros**, **Favoritos** y **Ajustes**.

| Ventana | Componente que pone | Dónde |
|---|---|---|
| Compacta (< 600 dp) | `NavigationBar` | Abajo |
| Mediana (600–839 dp) | `NavigationRail` | Izquierda |
| Expandida o más (≥ 840 dp) | `NavigationRail` | Izquierda |
| Postura de mesa (plegable) | `NavigationBar` | Abajo |

El cajón (`NavigationDrawer`) **no** se elige solo: lo activas tú (punto 5).

---

## 1. Dependencia

```toml
[versions]
navigation-suite = "1.4.0"

[libraries]
androidx-material3-adaptive-navigation-suite = { group = "androidx.compose.material3", name = "material3-adaptive-navigation-suite", version.ref = "navigation-suite" }
```

```kotlin
implementation(libs.androidx.material3.adaptive.navigation.suite)
```

Ojo con el grupo: es `androidx.compose.material3` (el mismo de Material 3), **no** `androidx.compose.material3.adaptive`. Si usas el BOM de Compose, puedes quitar la versión y que el BOM la ponga.

---

## 2. Las secciones como enum

Primero describimos las secciones una sola vez. Así la barra, el riel y el cajón usan los mismos datos.

```kotlin
enum class Seccion(
    val titulo: String,
    val icono: ImageVector,
) {
    PERROS("Perros", Icons.Default.Pets),
    FAVORITOS("Favoritos", Icons.Default.Favorite),
    AJUSTES("Ajustes", Icons.Default.Settings),
}
```

- `Icons.Default.Pets` está en `material-icons-extended`. Si no la tienes, usa `Icons.Default.Home` o un icono propio con `painterResource`.
- En una app real el texto iría en `strings.xml` (`@StringRes val titulo: Int`), aquí lo dejamos simple.

---

## 3. Lo mínimo: `NavigationSuiteScaffold`

```kotlin
@Composable
fun DogAppNavegacion() {
    var actual by rememberSaveable { mutableStateOf(Seccion.PERROS) }

    NavigationSuiteScaffold(
        navigationSuiteItems = {
            Seccion.entries.forEach { seccion ->
                item(
                    selected = seccion == actual,
                    onClick = { actual = seccion },
                    icon = { Icon(seccion.icono, contentDescription = null) },
                    label = { Text(seccion.titulo) },
                )
            }
        }
    ) {
        // Aquí va el contenido de la sección elegida
        when (actual) {
            Seccion.PERROS -> DogRoute()
            Seccion.FAVORITOS -> FavoritosRoute()
            Seccion.AJUSTES -> AjustesRoute()
        }
    }
}
```

Qué está pasando:

- `navigationSuiteItems = { ... }` **no** es un `@Composable` normal: es una lista de botones. Dentro solo se llama a `item(...)`.
- `rememberSaveable` guarda la sección al girar o al cambiar el tamaño. Si usaras `remember`, al pasar de teléfono a tablet volverías a "Perros".
- `contentDescription = null` porque el `label` ya dice qué es. Si un día quitas el texto, pon la descripción.
- El scaffold se encarga solo de leer el tamaño de ventana: **tú no escribes ningún `if`**.

### Cómo se ve

```
Teléfono (compacta)            Tablet (expandida)
┌──────────────────┐          ┌────┬──────────────────────────┐
│                  │          │ 🐾 │                          │
│  Lista de perros │          │Perr│      Lista de perros     │
│                  │          │ ♥  │                          │
│                  │          │Favo│                          │
├──────────────────┤          │ ⚙  │                          │
│ 🐾    ♥     ⚙    │          │Ajus│                          │
└──────────────────┘          └────┴──────────────────────────┘
   NavigationBar                NavigationRail
```

---

## 4. Opciones de cada botón

`item(...)` acepta más cosas además de las cuatro básicas:

| Parámetro | Para qué | Ejemplo |
|---|---|---|
| `selected` | Si está marcado | `seccion == actual` |
| `onClick` | Qué hacer al tocar | `actual = seccion` |
| `icon` | El icono | `Icon(...)` |
| `label` | El texto | `Text(...)` |
| `badge` | Un globito con número | `Badge { Text("3") }` |
| `enabled` | Desactivar el botón | `false` mientras carga |
| `alwaysShowLabel` | Mostrar el texto aunque no esté marcado | `false` para solo iconos |

### Ejemplo: número de favoritos

```kotlin
item(
    selected = seccion == actual,
    onClick = { actual = seccion },
    icon = {
        if (seccion == Seccion.FAVORITOS && totalFavoritos > 0) {
            BadgedBox(badge = { Badge { Text("$totalFavoritos") } }) {
                Icon(seccion.icono, contentDescription = null)
            }
        } else {
            Icon(seccion.icono, contentDescription = null)
        }
    },
    label = { Text(seccion.titulo) },
)
```

`totalFavoritos` viene del `uiState` de tu ViewModel, igual que en [Estado del ViewModel a la pantalla](10-estado-en-compose.md).

---

## 5. Elegir tú el tipo: cajón en pantallas grandes

Por defecto nunca sale el cajón. Si quieres **cajón fijo** cuando hay mucho ancho (≥ 1200 dp, ventana grande), calcula tú el tipo y pásalo en `layoutType`.

```kotlin
@Composable
fun DogAppNavegacion() {
    var actual by rememberSaveable { mutableStateOf(Seccion.PERROS) }
    val adaptiveInfo = currentWindowAdaptiveInfoV2()

    val tipo = if (
        adaptiveInfo.windowSizeClass.isWidthAtLeastBreakpoint(
            WindowSizeClass.WIDTH_DP_LARGE_LOWER_BOUND  // 1200 dp
        )
    ) {
        NavigationSuiteType.NavigationDrawer
    } else {
        // Lo que habría elegido el scaffold solo
        NavigationSuiteScaffoldDefaults.calculateFromAdaptiveInfo(adaptiveInfo)
    }

    NavigationSuiteScaffold(
        layoutType = tipo,
        navigationSuiteItems = {
            Seccion.entries.forEach { seccion ->
                item(
                    selected = seccion == actual,
                    onClick = { actual = seccion },
                    icon = { Icon(seccion.icono, contentDescription = null) },
                    label = { Text(seccion.titulo) },
                )
            }
        }
    ) {
        ContenidoDe(actual)
    }
}
```

Los tipos que puedes poner:

| `NavigationSuiteType` | Qué es |
|---|---|
| `NavigationBar` | Barra abajo (teléfono) |
| `NavigationRail` | Riel estrecho a la izquierda (tablet) |
| `NavigationDrawer` | Cajón fijo con iconos y textos (pantalla grande) |
| `None` | Sin navegación (por ejemplo, pantalla de reproducción a pantalla completa) |

En la versión 1.4 aparecieron tipos nuevos de Material 3 Expressive (`ShortNavigationBarCompact`, `ShortNavigationBarMedium`, `WideNavigationRailCollapsed`, `WideNavigationRailExpanded`). Los cuatro de la tabla siguen funcionando; si Android Studio te marca alguno como obsoleto, cámbialo por el que te sugiera.

### Ocultar la navegación en una pantalla

```kotlin
val tipo = if (pantallaCompleta) NavigationSuiteType.None else tipoNormal
```

Así no tienes que sacar el contenido del scaffold: solo desaparece la barra o el riel.

---

## 6. Colores

Por defecto usa los colores del tema ([Tema y colores](11-tema-y-colores.md)). Si quieres cambiarlos:

```kotlin
NavigationSuiteScaffold(
    navigationSuiteItems = { /* ... */ },
    navigationSuiteColors = NavigationSuiteDefaults.colors(
        navigationBarContainerColor = MaterialTheme.colorScheme.surfaceContainer,
        navigationRailContainerColor = MaterialTheme.colorScheme.surface,
        navigationDrawerContainerColor = MaterialTheme.colorScheme.surfaceContainerLow,
    ),
    containerColor = MaterialTheme.colorScheme.background,  // fondo del contenido
) { /* ... */ }
```

Hay un color por cada tipo, porque cada uno se ve distinto. Toma siempre colores de `MaterialTheme.colorScheme` para que el modo oscuro funcione solo.

---

## 7. Juntarlo con Navigation 3

En [Navegación (Navigation 3)](07-navegacion.md) vimos pestañas, menús (barra, riel y cajón) y un back stack por pestaña. Aquí la idea es la misma: el scaffold dibuja los botones y `NavDisplay` dibuja la pantalla.

```kotlin
@Serializable data object PerrosKey : NavKey
@Serializable data object FavoritosKey : NavKey
@Serializable data object AjustesKey : NavKey
@Serializable data class DetalleKey(val id: Int) : NavKey

// Cada sección sabe cuál es su pantalla de inicio
val Seccion.inicio: NavKey
    get() = when (this) {
        Seccion.PERROS -> PerrosKey
        Seccion.FAVORITOS -> FavoritosKey
        Seccion.AJUSTES -> AjustesKey
    }

@Composable
fun AppNavigation() {
    val backStack = rememberNavBackStack(PerrosKey)

    // La sección marcada es la del PRIMER elemento de la pila
    val actual = Seccion.entries.first { it.inicio == backStack.first() }

    NavigationSuiteScaffold(
        navigationSuiteItems = {
            Seccion.entries.forEach { seccion ->
                item(
                    selected = seccion == actual,
                    onClick = {
                        // Cambiar de sección: empezamos su pila de cero
                        backStack.clear()
                        backStack.add(seccion.inicio)
                    },
                    icon = { Icon(seccion.icono, contentDescription = null) },
                    label = { Text(seccion.titulo) },
                )
            }
        }
    ) {
        NavDisplay(
            backStack = backStack,
            onBack = { backStack.removeLastOrNull() },
            entryProvider = entryProvider {
                entry<PerrosKey> {
                    DogRoute(onDogClick = { id -> backStack.add(DetalleKey(id)) })
                }
                entry<DetalleKey> { key -> DogDetailRoute(id = key.id) }
                entry<FavoritosKey> { FavoritosRoute() }
                entry<AjustesKey> { AjustesRoute() }
            }
        )
    }
}
```

Puntos clave:

- **Un solo** `NavigationSuiteScaffold` para toda la app, por fuera de `NavDisplay`. No lo pongas dentro de cada pantalla, o se dibujaría una barra encima de otra.
- Al tocar una sección se **reinicia** su pila. Si prefieres que cada pestaña recuerde dónde estaba, usa una pila por sección como en el tema 07.
- Puedes combinarlo con la lista-detalle de [Diseños canónicos](15-disenos-canonicos.md): `NavDisplay(sceneStrategies = listOf(listDetail), ...)` dentro del scaffold. En una tablet verás riel + lista + detalle.

---

## 8. ¿Y si no quiero el scaffold?

Puedes hacerlo a mano con lo que aprendiste en el tema 14:

```kotlin
val ancho = currentWindowAdaptiveInfoV2().windowSizeClass
if (ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND)) {
    Row {
        NavigationRail { /* NavigationRailItem(...) */ }
        Contenido()
    }
} else {
    Scaffold(bottomBar = { NavigationBar { /* NavigationBarItem(...) */ } }) { padding ->
        Contenido(Modifier.padding(padding))
    }
}
```

Funciona, pero tienes que repetir los botones dos veces y cuidar tú los márgenes y la postura de mesa. Usa el scaffold salvo que necesites algo muy especial.

---

## Errores comunes

- **Dependencia con el grupo equivocado** (`material3.adaptive` en vez de `material3`): Gradle no la encuentra.
- **Usar `remember` para la sección**: al girar o cambiar de tamaño vuelves a la primera.
- **Meter un `Scaffold` con `bottomBar` dentro**: tendrás dos barras abajo en el teléfono. El `Scaffold` de cada pantalla solo debe tener `topBar`.
- **Esperar que salga el cajón solo**: hay que pedirlo con `layoutType`.
- **Llamar `Text` o `Icon` sueltos dentro de `navigationSuiteItems`**: ahí solo vale `item(...)`.

---

## Ejercicios

1. Añade `NavigationSuiteScaffold` a DogApp con Perros, Favoritos y Ajustes. Pruébalo en tu teléfono y en el emulador *Pixel Tablet*.
2. Pon un `Badge` con el número de favoritos.
3. Haz que en ventanas ≥ 1200 dp salga el cajón. Pruébalo en el emulador *Desktop* o redimensionando la ventana de un emulador *Resizable*.
4. Oculta la navegación (`NavigationSuiteType.None`) cuando abras una foto a pantalla completa.

---

## Fuentes

- [Crear navegación adaptable](https://developer.android.com/develop/ui/compose/layouts/adaptive/build-adaptive-navigation)
- [Notas de versión de Compose Material 3 (navigation-suite)](https://developer.android.com/jetpack/androidx/releases/compose-material3)
- [Navigation 3](https://developer.android.com/guide/navigation/navigation-3)
