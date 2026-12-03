# Clases de tamaño de ventana

> La herramienta principal para decidir **qué diseño mostrar**. Ejemplo: la lista de perros de DogApp.
> Antes lee [Fundamentos](13-adaptables-fundamentos.md). Lo básico (modifiers, grids, `BoxWithConstraints`) está en [Diseños responsivos](08-disenos-responsivos.md).

---

## 1. ¿Qué son?

Son **cortes de tamaño** (en dp) que Android define para que no tengas que inventar números. En cada momento tu app tiene **dos** clases: una para el **ancho** y otra para el **alto**.

### Ancho (la más importante)

| Clase | Ancho de la ventana | Dónde la ves |
|---|---|---|
| **Compacta** | menos de 600 dp | Casi todos los teléfonos en vertical |
| **Mediana** | 600 a 839 dp | Tablets en vertical, plegables grandes abiertos en vertical |
| **Expandida** | 840 a 1199 dp | Tablets en horizontal, plegables abiertos en horizontal |
| **Grande** | 1200 a 1599 dp | Tablets grandes |
| **Extra grande** | 1600 dp o más | Monitores y modo escritorio |

### Alto

| Clase | Alto de la ventana | Dónde la ves |
|---|---|---|
| **Compacta** | menos de 480 dp | Teléfonos en horizontal |
| **Mediana** | 480 a 899 dp | Teléfonos en vertical, tablets en horizontal |
| **Expandida** | 900 dp o más | Tablets en vertical |

**El ancho importa más** porque casi todo se desplaza hacia abajo (scroll vertical). El alto lo usas para casos concretos, como un teléfono girado, donde hay muy poca altura.

> Las clases dependen de la **ventana**, no del dispositivo. Una tablet en pantalla dividida puede ser "compacta". Un teléfono nunca será "expandido" en vertical, pero una ventana de escritorio puede ser cualquier cosa.

---

## 2. Dependencia

Ya la tienes si hiciste el paso 5 de [Diseños responsivos](08-disenos-responsivos.md):

```toml
[versions]
adaptive = "1.3.0"

[libraries]
androidx-adaptive = { group = "androidx.compose.material3.adaptive", name = "adaptive", version.ref = "adaptive" }
```

```kotlin
implementation(libs.androidx.adaptive)
```

---

## 3. Leer la clase de tamaño

```kotlin
import androidx.compose.material3.adaptive.currentWindowAdaptiveInfoV2
import androidx.window.core.layout.WindowSizeClass

@Composable
fun DogRoute() {
    val windowSizeClass = currentWindowAdaptiveInfoV2().windowSizeClass

    val esMediana = windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND)
    val esExpandida = windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND)
}
```

- `currentWindowAdaptiveInfoV2()` devuelve un `WindowAdaptiveInfo` con dos cosas: `windowSizeClass` (el tamaño) y `windowPosture` (la postura del plegable, que ves en [Plegables](17-plegables.md)).
- **Se actualiza sola**: al girar, dividir pantalla o abrir el plegable, Compose vuelve a dibujar con la clase nueva.
- La versión `V2` ya incluye las clases **grande** y **extra grande**. La versión vieja, `currentWindowAdaptiveInfo()`, está deprecada.

### Las constantes

No se pregunta "¿es mediana?", sino **"¿es al menos mediana?"**. Por eso la función se llama `isWidthAtLeastBreakpoint` ("¿el ancho llega al menos a este corte?").

| Constante | Valor |
|---|---|
| `WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND` | 600 |
| `WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND` | 840 |
| `WindowSizeClass.WIDTH_DP_LARGE_LOWER_BOUND` | 1200 |
| `WindowSizeClass.WIDTH_DP_EXTRA_LARGE_LOWER_BOUND` | 1600 |
| `WindowSizeClass.HEIGHT_DP_MEDIUM_LOWER_BOUND` | 480 |
| `WindowSizeClass.HEIGHT_DP_EXPANDED_LOWER_BOUND` | 900 |

Para el alto existe `isHeightAtLeastBreakpoint(...)`.

### Elegir entre varias opciones con `when`

Pregunta **de la más grande a la más pequeña**:

```kotlin
val columnas = when {
    windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND) -> 3
    windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND) -> 2
    else -> 1
}
```

Si preguntas primero por "mediana", una ventana expandida también cumple y nunca llegarías a la rama de 3 columnas.

---

## 4. Dónde leerla: arriba, una sola vez

Android distingue tres niveles de composables:

| Nivel | Qué es | ¿Lee la clase de tamaño? |
|---|---|---|
| **App** | El composable raíz (tu `AppNavigation`) | Sí: decide barra o riel lateral |
| **Contenido** | Una pantalla (`DogRoute`) | Sí: decide uno o dos paneles |
| **Componente** | Una tarjeta, un botón (`DogCard`) | **No**: recibe lo que necesita por parámetro |

La regla: **lee la clase arriba y pasa hacia abajo un `Boolean` o un número**.

```kotlin
@Composable
fun DogRoute(vm: DogViewModel = hiltViewModel()) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    val windowSizeClass = currentWindowAdaptiveInfoV2().windowSizeClass
    val columnas = when {
        windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND) -> 3
        windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND) -> 2
        else -> 1
    }

    DogScreen(state = state, columnas = columnas)
}

@Composable
fun DogScreen(state: UiStateDog, columnas: Int) {
    when (state) {
        is UiStateDog.LoadingDog -> DogLoading()
        is UiStateDog.ErrorDog -> DogError(state.error)
        is UiStateDog.SuccessDog -> LazyVerticalGrid(
            columns = GridCells.Fixed(columnas),
            contentPadding = PaddingValues(16.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            items(state.listDogs, key = { it.id }) { dog -> DogCard(dog) }
        }
    }
}
```

¿Por qué así?

- `DogScreen` no sabe nada de ventanas: recibe `columnas`. En una preview le pasas `1` o `3` y ves las dos versiones.
- Un componente que está dentro de un panel **no tiene el ancho de la ventana**: le quitaron espacio el riel lateral, los márgenes o el otro panel. Por eso los componentes no deben leer la ventana. Si un componente necesita saber cuánto espacio tiene **él**, usa `BoxWithConstraints` (punto 6).

> Para una lista simple, `GridCells.Adaptive(minSize = 180.dp)` de [Diseños responsivos](08-disenos-responsivos.md) hace esto **sin** clases de tamaño. Úsalas cuando cambia la **estructura** (uno o dos paneles, barra o riel), no para todo.

---

## 5. Ejemplo con el alto: el teléfono girado

En un teléfono en horizontal hay muy poca altura (compacta). Una `TopAppBar` grande se come media pantalla. Puedes esconderla:

```kotlin
@Composable
fun DogApp() {
    val windowSizeClass = currentWindowAdaptiveInfoV2().windowSizeClass
    val mostrarBarraSuperior = windowSizeClass.isHeightAtLeastBreakpoint(WindowSizeClass.HEIGHT_DP_MEDIUM_LOWER_BOUND)

    DogAppScreen(mostrarBarraSuperior = mostrarBarraSuperior)
}

@Composable
fun DogAppScreen(mostrarBarraSuperior: Boolean) {
    Scaffold(
        topBar = { if (mostrarBarraSuperior) TopAppBar(title = { Text("DogApp") }) }
    ) { padding ->
        // contenido
    }
}
```

Es el mismo ejemplo que da Android en su documentación oficial.

---

## 6. Componentes que se adaptan a **su** espacio

Recordatorio de [Diseños responsivos](08-disenos-responsivos.md), con dos reglas que añade la documentación oficial:

```kotlin
@Composable
fun DogCard(
    nombre: String,
    raza: String,
    descripcion: String,
    imagenUrl: String,
    modifier: Modifier = Modifier
) {
    var verMas by rememberSaveable { mutableStateOf(false) }

    BoxWithConstraints(modifier) {
        if (maxWidth < 400.dp) {
            // Estrecha: foto arriba, nombre abajo
            Column {
                AsyncImage(model = imagenUrl, contentDescription = nombre, modifier = Modifier.fillMaxWidth().aspectRatio(4f / 3f))
                Text(nombre, style = MaterialTheme.typography.titleMedium)
            }
        } else {
            // Ancha: texto a la izquierda, foto a la derecha, con descripción
            Row {
                Column(Modifier.weight(1f)) {
                    Text(nombre, style = MaterialTheme.typography.titleMedium)
                    Text(raza)
                    Text(descripcion, maxLines = if (verMas) Int.MAX_VALUE else 2)
                    TextButton(onClick = { verMas = !verMas }) { Text(if (verMas) "Ver menos" else "Ver más") }
                }
                AsyncImage(model = imagenUrl, contentDescription = nombre, modifier = Modifier.size(120.dp))
            }
        }
    }
}
```

1. **Pásale todos los datos siempre**, aunque en la versión estrecha no use la `descripcion`. No cargues datos "solo si es ancha": eso rompe el flujo de datos de MVVM.
2. **El estado va fuera del `if`** (`verMas`). Así, si la tarjeta pasa de ancha a estrecha y vuelve, no pierde lo que el usuario abrió.

`BoxWithConstraints` cuesta un poco más (espera a medir antes de decidir). Úsalo para cambiar **qué** se muestra. Para cambiar solo **dónde** va algo, basta con modifiers.

---

## 7. Optimiza primero la ventana grande

Si tu app ya funciona en el teléfono (compacta), la recomendación oficial es:

1. Diseña primero la **expandida**, que es la que tiene más espacio (por ejemplo, lista + detalle).
2. Después decide la **mediana**: ¿se parece más a la compacta o a la expandida? A veces necesita su propio diseño (por ejemplo, 2 columnas).
3. Prueba en los tres cortes: 600, 840 y 1200 dp.

---

## 8. Lo que **no** debes usar

| ❌ No uses | Por qué | ✅ Usa |
|---|---|---|
| `LocalConfiguration.current.screenWidthDp` | Puede no coincidir con tu ventana en pantalla dividida | `currentWindowAdaptiveInfoV2()` |
| `Display.getSize()`, `getMetrics()` | Deprecados (API 30) | `WindowManager.getCurrentWindowMetrics()` |
| `getRealSize()`, `getRealMetrics()` | Deprecados (API 31) | Lo mismo |
| `if (esTablet)` | Una tablet dividida es compacta | La clase de tamaño |

---

## 9. Nuevo y experimental: `mediaQuery`

Compose está probando una forma de preguntar por la ventana inspirada en las *media queries* de CSS. Es **experimental**: la API puede cambiar. Te la muestro para que la reconozcas.

Hay que activarla en tu clase `Application`:

```kotlin
@HiltAndroidApp
class DogApplication : Application() {
    override fun onCreate() {
        ComposeUiFlags.isMediaQueryIntegrationEnabled = true
        super.onCreate()
    }
}
```

Y se usa así:

```kotlin
// Para el ancho o el alto usa derivedMediaQuery (cambian muy seguido)
val masEstrechaQueMediana by derivedMediaQuery {
    windowWidth < WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND.dp
}

// Para lo demás, mediaQuery
if (mediaQuery { pointerPrecision == UiMediaScope.PointerPrecision.Blunt }) {
    BotonGrande()   // se usa con el dedo: botones más grandes
} else {
    BotonNormal()   // hay mouse: botones normales
}
```

Qué puedes preguntar dentro de las llaves:

| Propiedad | Ejemplo de valores |
|---|---|
| `windowWidth`, `windowHeight` | en dp |
| `windowPosture` | `Tabletop`, `Book`, `Flat` |
| `pointerPrecision` | `Fine` (mouse), `Coarse`, `Blunt` (dedo), `None` |
| `keyboardKind` | `Physical`, `Virtual`, `None` |
| `hasCamera`, `hasMicrophone` | `true` / `false` |
| `viewingDistance` | `Near`, `Medium`, `Far` |

Mientras sea experimental, **para tus apps usa `currentWindowAdaptiveInfoV2()`**.

---

## 10. Probar todos los tamaños

**Previews** (Android Studio):

```kotlin
@PreviewScreenSizes          // teléfono, plegable, tablet y escritorio
@PreviewFontScale            // letra pequeña, normal y grande
@PreviewLightDark            // tema claro y oscuro
@Composable
fun DogScreenPreview() {
    DogAppTheme {
        DogScreen(state = UiStateDog.SuccessDog(perrosDePrueba), columnas = 2)
    }
}
```

**Emuladores**: *Resizable (Experimental)*, *Pixel Fold*, *Pixel Tablet* y *Desktop*. Con el Resizable cambias de teléfono a tablet con la app abierta.

**Tests**: `DeviceConfigurationOverride` (Compose 1.7+) simula un tamaño, tamaño de letra, idioma o tema dentro de un test, sin cambiar de emulador.

---

## Errores comunes

- **Preguntar de pequeño a grande en el `when`**: la rama de la clase grande nunca se ejecuta.
- **Leer la clase de tamaño en cada componente**: léela en la pantalla y pasa un parámetro.
- **Usar las clases para todo**: si solo quieres más columnas, `GridCells.Adaptive` es más simple.
- **Olvidar el alto**: un teléfono girado tiene ancho "mediano" pero alto "compacto". Dos paneles ahí pueden quedar apretados.

---

## Ejercicios

1. En DogApp, crea `DogRoute` como en el punto 4 y muestra 1, 2 o 3 columnas. Pruébalo con `@PreviewScreenSizes`.
2. Esconde la `TopAppBar` cuando el alto sea compacto (punto 5). Gira el teléfono para comprobarlo.
3. Pregunta: un teléfono en horizontal mide 850 × 390 dp. ¿Qué clase de ancho tiene? ¿Y de alto? ¿Mostrarías dos paneles?

---

## Fuentes

- [Usar clases de tamaño de ventana](https://developer.android.com/develop/ui/compose/layouts/adaptive/use-window-size-classes)
- [Admitir distintos tamaños de pantalla](https://developer.android.com/develop/ui/compose/layouts/adaptive/support-different-display-sizes)
- [Consultar información para diseños adaptables (mediaQuery)](https://developer.android.com/develop/ui/compose/layouts/adaptive/mediaquery)
- [Notas de versión de Material 3 Adaptive](https://developer.android.com/jetpack/androidx/releases/compose-material3-adaptive)
