# Sonidos del sistema: clics, teclado y navegación

> Los **sonidos cortos de la interfaz**: el "tic" al tocar un botón, el sonido de la tecla **Enter**, el de borrar, el de una tecla inválida, el de **volver atrás** y los que suenan al **moverte con el teclado o el control** entre elementos. Veremos cuáles pone Compose solo, cómo sonarlos a mano, cómo **respetar el ajuste "Sonidos al tocar"** del teléfono y cómo usar tus propios sonidos con `SoundPool`.
> Proyecto: el **buscador de Pokémon con sonidos**: Enter o "Buscar" suena, una búsqueda vacía suena a error y vibra, Esc borra con su sonido y volver atrás suena distinto.
> Las acciones del teclado de un `OutlinedTextField` con `TextFieldState` (`onKeyboardAction`) están explicadas paso a paso en [Componentes de Material 3](09-componentes-material3.md#16-acciones-del-teclado-con-textfieldstate). La vibración que acompaña a estos sonidos está en [Vibración y respuesta háptica](65-vibracion.md).

---

## 1. La idea: qué sonidos tiene Android

Android trae un juego de **sonidos del sistema** muy cortos (menos de un segundo). Suenan por el volumen del **sistema**, no por el de la música, y solo si la persona tiene activado **Ajustes → Sonido y vibración → Sonidos al tocar** (el nombre cambia un poco según la marca).

Hay varias formas de usarlos. Igual que con la vibración, usa **la más alta que te sirva**:

| Capa | Cómo | ¿Respeta "Sonidos al tocar"? | Para qué |
|---|---|---|---|
| **Automático en Compose** (Compose UI 1.12+) | Nada: `Button`, `clickable`, `Checkbox`… suenan solos | Sí | Clics y moverse con el teclado o el control |
| **`LocalSoundEffect`** (Compose UI 1.12+) | `LocalSoundEffect.current.playClickSound()` | Sí | Un clic a mano en un gesto propio |
| **`View.playSoundEffect`** | `LocalView.current.playSoundEffect(SoundEffectConstants.CLICK)` | Sí | Clic y navegación, en cualquier versión |
| **`AudioManager.playSoundEffect`** | `audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN)` | Sí (la versión sin volumen) | Teclas: Enter, borrar, espacio, inválida, atrás |
| **`SoundPool`** | Tus archivos en `res/raw` | **No**: lo decides tú | Sonidos propios de tu app |

Ninguna de estas capas necesita **permisos**.

![Del toque al altavoz: Compose o tu código piden el sonido, Android revisa el ajuste Sonidos al tocar y el volumen del sistema, y solo entonces suena](../assets/img/sonidos-flujo.svg)

> Los sonidos de la interfaz deben ser **discretos y opcionales**. Mucha gente los tiene apagados, y está bien: tu app tiene que funcionar igual sin ellos. Por eso casi siempre van **acompañados** de algo visual (y a veces de una vibración).

---

## 2. El ajuste "Sonidos al tocar" y el volumen

Dos cosas deciden si un sonido del sistema se oye:

1. **El interruptor "Sonidos al tocar"**. Si está apagado, `View.playSoundEffect` y `AudioManager.playSoundEffect(efecto)` **no suenan**, sin error. No tienes que comprobarlo tú.
2. **El volumen del sistema** (y el modo silencio o vibración). Si el teléfono está en silencio, tampoco suena.

Si quieres **saber** si el interruptor está activado (por ejemplo, para mostrarlo en tu pantalla de ajustes), puedes leerlo:

```kotlin
import android.provider.Settings

fun sonidosAlTocarActivos(context: Context): Boolean =
    Settings.System.getInt(
        context.contentResolver,
        Settings.System.SOUND_EFFECTS_ENABLED,
        1                                    // valor si no se puede leer
    ) == 1
```

Solo leerlo: una app normal **no puede cambiarlo** (eso es cosa de la persona).

> En el **emulador** este ajuste a veces viene apagado. Si "no suena nada", revisa primero **Ajustes → Sonido → Sonidos al tocar** y sube el volumen del sistema (punto 10).

---

## 3. Sonidos automáticos en Compose (UI 1.12 o más)

Desde **Compose UI 1.12** (agosto de 2026), Compose suena **igual que las Views de siempre**:

- **Clics**: todo lo que usa `clickable` por dentro suena con el clic del sistema: `Button`, `IconButton`, `Card(onClick = …)`, `Checkbox`, `Switch`, `RadioButton`, `NavigationBarItem`, `Modifier.clickable`, `Modifier.selectable`, `Modifier.toggleable`… También al "hacer clic" con Enter o la tecla central del control remoto.
- **Navegación por foco**: cuando mueves el foco con las **flechas** de un teclado físico, el **D-pad** de un control de TV o `Tab`, suena `NAVIGATION_LEFT`, `NAVIGATION_UP`, etc. Si mantienes pulsada la flecha, en Android 12+ suena la versión "repetida", más suave.

No tienes que escribir nada. Basta con estar en una versión nueva.

### 3.1 ¿Mi proyecto ya lo tiene?

Mira tu `gradle/libs.versions.toml`. Tus proyectos (TatisNelaExcercise, Pokedex2, DogApp…) usan:

```toml
composeBom = "2026.02.01"
```

Ese BOM trae una versión de Compose **anterior** a la 1.12, así que **todavía no suenan solos**. Tienes dos caminos:

- **Subir el BOM** a uno que traiga Compose UI 1.12 o más, por ejemplo:
  ```toml
  composeBom = "2026.11.01"   # Compose 1.13 y Material 3 1.5
  ```
  Haz *Sync*, ejecuta la app y prueba (puede pedirte subir también `compileSdk`; Android Studio te lo dice).
- **Quedarte** donde estás y sonar a mano con `View.playSoundEffect` (punto 4). Funciona en todas las versiones.

> Si subes el BOM **y** dejas llamadas a mano a `playSoundEffect(CLICK)` dentro de un `onClick`, el clic sonará **dos veces**. Cuando actualices, busca esas llamadas y quítalas.

### 3.2 Silenciar una parte de la pantalla

A veces un botón **no** debe sonar: un teclado numérico que ya tiene su propio sonido, un juego, un botón que mantienes pulsado mucho rato… Envuelve esa parte en `SoundEffectOnInteraction`:

```kotlin
import androidx.compose.ui.platform.SoundEffectOnInteraction

SoundEffectOnInteraction(enabled = false) {
    // Nada de lo que hay aquí dentro suena al tocarlo
    TecladoNumerico(onTecla = { /* … */ })
}
```

`enabled = true` vuelve a encenderlos dentro de una zona silenciada. Ojo: esto solo afecta a **los clics de Compose**; no apaga los sonidos que tú pidas con `AudioManager` o `SoundPool`.

Un truco útil: conecta el `enabled` a un ajuste de tu app guardado en [DataStore](06-datastore.md), y pon el envoltorio **arriba del todo**, en `MainActivity`:

```kotlin
setContent {
    val sonidosApp by settingsViewModel.sonidos.collectAsStateWithLifecycle()

    TatisNelaExcerciseTheme {
        SoundEffectOnInteraction(enabled = sonidosApp) {
            AppNavigation()
        }
    }
}
```

### 3.3 Un clic a mano: `LocalSoundEffect`

Si haces un gesto propio que **no** usa `clickable` (por ejemplo con `pointerInput` y `detectTapGestures`), puedes pedir el clic tú:

```kotlin
import androidx.compose.ui.platform.LocalSoundEffect

@Composable
fun PlatoTocable(plato: Plato, onToque: () -> Unit) {
    val sonido = LocalSoundEffect.current

    Box(
        Modifier.pointerInput(Unit) {
            detectTapGestures(onTap = {
                sonido.playClickSound()    // respeta el ajuste y SoundEffectOnInteraction
                onToque()
            })
        }
    ) { Text(plato.name) }
}
```

`SoundEffect` solo tiene **un** método, `playClickSound()`. Para los demás sonidos (Enter, borrar, atrás) usa `AudioManager` (punto 5).

---

## 4. `View.playSoundEffect`: clic y navegación en cualquier versión

Compose vive dentro de una `View` de Android. La consigues con `LocalView.current`, y esa `View` sabe sonar:

```kotlin
import android.view.SoundEffectConstants
import androidx.compose.ui.platform.LocalView

@Composable
fun BotonConClic(onClick: () -> Unit) {
    val view = LocalView.current

    Button(onClick = {
        view.playSoundEffect(SoundEffectConstants.CLICK)   // quítalo si ya estás en Compose 1.12+
        onClick()
    }) { Text("Pedir") }
}
```

Los sonidos que acepta están en `SoundEffectConstants`:

| Constante | Suena como |
|---|---|
| `CLICK` | El clic normal de un botón |
| `NAVIGATION_LEFT` / `NAVIGATION_UP` / `NAVIGATION_RIGHT` / `NAVIGATION_DOWN` | Mover el foco en esa dirección |
| `NAVIGATION_REPEAT_LEFT` / `_UP` / `_RIGHT` / `_DOWN` | Lo mismo, pero mantenida la tecla (más suave) |

Para no elegir a mano, Android te da la constante según la dirección del foco:

```kotlin
val efecto = SoundEffectConstants.getConstantForFocusDirection(
    View.FOCUS_RIGHT,
    /* repeating = */ false
)
view.playSoundEffect(efecto)
```

`getConstantForFocusDirection(dirección, repetida)` es de Android 12 (API 31). En versiones anteriores existe `getContantForFocusDirection(dirección)` (sí, con la errata "Contant" en el nombre oficial).

Dos detalles:

- `playSoundEffect` **ya respeta** "Sonidos al tocar". Si la persona lo apagó, no hace nada.
- Una `View` puede tener sus sonidos apagados con `view.isSoundEffectsEnabled = false`. En Compose casi nunca lo vas a tocar; para eso está `SoundEffectOnInteraction` (punto 3.2).

---

## 5. `AudioManager.playSoundEffect`: los sonidos de las teclas

`AudioManager` tiene más sonidos que `View`, entre ellos los de un **teclado**. Son los que buscas para "sonó Enter" o "esa tecla no vale":

```kotlin
import android.media.AudioManager

val audio = context.getSystemService(AudioManager::class.java)

audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN)   // Enter
```

| Constante | Cuándo usarla |
|---|---|
| `FX_KEY_CLICK` | Clic genérico (el mismo que `CLICK`) |
| `FX_KEYPRESS_STANDARD` | Una tecla normal |
| `FX_KEYPRESS_SPACEBAR` | La barra espaciadora |
| `FX_KEYPRESS_DELETE` | Borrar |
| `FX_KEYPRESS_RETURN` | **Enter**, enviar, buscar |
| `FX_KEYPRESS_INVALID` | Una tecla o acción que **no** vale (búsqueda vacía, límite alcanzado) |
| `FX_FOCUS_NAVIGATION_UP` / `_DOWN` / `_LEFT` / `_RIGHT` | El foco se movió |
| `FX_BACK` | **Volver atrás** |

Hay **dos** versiones del método, y la diferencia importa:

```kotlin
audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN)        // 1. respeta "Sonidos al tocar"
audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN, 0.5f)  // 2. con volumen propio
```

1. **Sin volumen**: usa los ajustes del sistema. Si "Sonidos al tocar" está apagado, no suena. **Es la que debes usar casi siempre.**
2. **Con volumen**: la documentación dice que es para apps que tienen **su propio panel de ajustes** de sonido. Es decir, si la usas, **tú** te encargas de ofrecer un interruptor para apagarlos. Con `-1f` usa el volumen de la música menos 3 dB.

> Cada fabricante puede cambiar o quitar algunos de estos sonidos. En unos teléfonos `FX_KEYPRESS_RETURN` y `FX_KEY_CLICK` suenan igual. No construyas nada que **dependa** de que se oiga un sonido concreto.

> `FX_BACK` es de las constantes más nuevas. Si tu `minSdk` es más bajo que la versión donde apareció, Android Studio lo marcará en amarillo (*Lint*). En ese caso envuélvelo en un `if (Build.VERSION.SDK_INT >= …)` con el número que te proponga Android Studio.

---

## 6. Un ayudante reutilizable: `SonidosUi`

Para no repetir `getSystemService` en cada pantalla, junta todo en una clase pequeña, igual que hicimos con `Hapticos` en [Vibración](65-vibracion.md#102-el-servicio-de-hapticos):

```kotlin
// ui/sonidos/SonidosUi.kt
package com.example.pokedex2.ui.sonidos

import android.media.AudioManager
import android.view.SoundEffectConstants
import android.view.View
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalView

class SonidosUi(
    private val view: View,
    private val activos: Boolean = true,      // el interruptor de TU app
) {
    private val audio = view.context.getSystemService(AudioManager::class.java)

    private fun sonar(efecto: Int) {
        if (activos) audio.playSoundEffect(efecto)   // la versión que respeta el ajuste
    }

    fun clic()     { if (activos) view.playSoundEffect(SoundEffectConstants.CLICK) }
    fun enter()    = sonar(AudioManager.FX_KEYPRESS_RETURN)
    fun tecla()    = sonar(AudioManager.FX_KEYPRESS_STANDARD)
    fun borrar()   = sonar(AudioManager.FX_KEYPRESS_DELETE)
    fun invalido() = sonar(AudioManager.FX_KEYPRESS_INVALID)
    fun atras()    = sonar(AudioManager.FX_BACK)
}

@Composable
fun rememberSonidosUi(activos: Boolean = true): SonidosUi {
    val view = LocalView.current
    return remember(view, activos) { SonidosUi(view, activos) }
}
```

Uso en cualquier pantalla:

```kotlin
val sonidos = rememberSonidosUi()

IconButton(onClick = {
    sonidos.borrar()
    viewModel.limpiarCarrito()
}) { Icon(painterResource(R.drawable.ic_delete), contentDescription = "Vaciar") }
```

> ¿Por qué no en el ViewModel? El ViewModel **no debe conocer** `View` ni `Context` de pantalla (ver [ViewModel](02-viewmodel.md)). El sonido es "cómo se siente la interfaz", así que vive en la capa de UI. Si el ViewModel decide **cuándo** sonar (por ejemplo, "la búsqueda falló"), que mande un **evento** y la pantalla lo convierte en sonido (punto 9.3).

---

## 7. Sonidos al navegar entre pantallas

Android **no** pone sonido al cambiar de pantalla. Lo que sí suena es el **clic** del botón que tocaste para ir (automático en Compose 1.12+). Así que lo único que suele faltar es el sonido de **volver atrás**.

Con [Navigation 3](07-navegacion.md), el sitio natural es el `onBack` de `NavDisplay`, que se llama tanto con la flecha de tu barra superior como con el **gesto o botón atrás** del sistema:

```kotlin
@Composable
fun AppNavigation() {
    val backStack = rememberNavBackStack(Lista)
    val sonidos = rememberSonidosUi()

    NavDisplay(
        backStack = backStack,
        onBack = {
            sonidos.atras()
            backStack.removeLastOrNull()
        },
        entryProvider = entryProvider {
            entry<Lista> {
                ListaPokemon(onAbrir = { id -> backStack.add(Detalle(id)) })   // el clic suena solo
            }
            entry<Detalle> { clave ->
                DetallePokemon(id = clave.id, onVolver = {
                    sonidos.atras()
                    backStack.removeLastOrNull()
                })
            }
        }
    )
}
```

En los menús de [navegación básica](68-menus-navegacion-basico.md) (`NavigationBar`, `NavigationRail`, cajón), cada `NavigationBarItem` ya es un `selectable`, así que **ya suena** el clic al cambiar de pestaña en Compose 1.12+. No le agregues otro.

Y para la **navegación por foco** (teclado físico, Chromebook, Android TV), Compose ya suena solo al mover el foco con las flechas (punto 3). Si estás en una versión anterior y haces tu propio movimiento de foco, puedes sonar a mano:

```kotlin
val focusManager = LocalFocusManager.current
val view = LocalView.current

fun mover(direccion: FocusDirection, vista: Int) {
    if (focusManager.moveFocus(direccion)) {        // true si de verdad se movió
        view.playSoundEffect(SoundEffectConstants.getConstantForFocusDirection(vista, false))
    }
}

// mover(FocusDirection.Right, View.FOCUS_RIGHT)
```

Sobre TV y foco, ver también [Android TV: foco y componentes](50-tv-foco-componentes.md).

---

## 8. Tus propios sonidos con `SoundPool`

Los sonidos del sistema son pocos y suenan distinto en cada marca. Si quieres **tu** sonido (una burbuja al añadir un Pokémon a favoritos, una campanita cuando un pedido está listo), usa `SoundPool`: carga archivos cortos en memoria y los dispara al instante.

1. Copia el archivo en `app/src/main/res/raw/` (por ejemplo `burbuja.ogg`). Nombre en minúsculas, sin espacios ni tildes. `.ogg` o `.wav` cortos (menos de 1 o 2 segundos).
2. Crea el `SoundPool` una vez por pantalla y **libéralo** al salir:

```kotlin
import android.media.AudioAttributes
import android.media.SoundPool

@Composable
fun rememberSoundPool(): Pair<SoundPool, Int> {
    val context = LocalContext.current
    val pool = remember {
        SoundPool.Builder()
            .setMaxStreams(3)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)   // "sonido de interfaz"
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build()
            )
            .build()
    }
    val burbuja = remember { pool.load(context, R.raw.burbuja, 1) }

    DisposableEffect(Unit) {
        onDispose { pool.release() }          // sin esto, se queda ocupando memoria
    }
    return pool to burbuja
}

// En la pantalla:
val (pool, burbuja) = rememberSoundPool()

IconButton(onClick = {
    pool.play(burbuja, /* izq */ 1f, /* der */ 1f, /* prioridad */ 1, /* repetir */ 0, /* velocidad */ 1f)
    viewModel.marcarFavorito(pokemon)
}) { Icon(painterResource(R.drawable.ic_favorite), contentDescription = "Favorito") }
```

- `load` es **asíncrono**: si llamas a `play` en el mismo instante en que la pantalla se abre, puede que aún no haya cargado y no suene. Para estar seguro, usa `setOnLoadCompleteListener`.
- Con el uso de sonificación (`USAGE_ASSISTANCE_SONIFICATION`) Android sabe que es un sonido de interfaz, no música.
- `SoundPool` **no** mira "Sonidos al tocar". Si lo usas para sonidos de interfaz, respeta tú el ajuste (con `sonidosAlTocarActivos(context)` del punto 2) **o** ofrece tu propio interruptor.
- Para canciones, audios largos o música de fondo, `SoundPool` no sirve: usa ExoPlayer/Media3 ([Video y audio](33-video-y-audio.md), [Media3 en segundo plano](63-media3-segundo-plano.md)).

---

## 9. Teclado: Enter y otras teclas

Aquí se juntan los sonidos con el teclado. Hay **dos** caminos según de dónde venga la tecla.

### 9.1 El botón de acción del teclado en pantalla (y Enter físico)

El teclado de la pantalla (Gboard, Samsung…) tiene un botón de acción abajo a la derecha: "Listo", "Siguiente", "Buscar", "Enviar"… En un campo con `TextFieldState`, ese botón llama a **`onKeyboardAction`**. Y en un campo de **una sola línea**, la tecla **Enter de un teclado físico** llama al mismo `onKeyboardAction`.

```kotlin
val sonidos = rememberSonidosUi()

OutlinedTextField(
    state = viewModel.textState,
    label = { Text("Buscar Pokémon") },
    lineLimits = TextFieldLineLimits.SingleLine,
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
    onKeyboardAction = { accionPorDefecto ->
        sonidos.enter()
        viewModel.buscar()
        accionPorDefecto()      // para Search no hace nada; para Done cierra el teclado
    }
)
```

> El **teclado en pantalla** tiene sus **propios** sonidos de tecla, que se activan en los ajustes del teclado (no en tu app). No intentes sonar en cada letra: se oiría doble. Tu sonido es para la **acción** (buscar, enviar), no para cada tecla.

Todo lo de `onKeyboardAction` (qué hace la acción por defecto de cada `ImeAction`, cómo pasar al siguiente campo, cómo cerrar el teclado) está en [Componentes de Material 3, punto 1.6](09-componentes-material3.md#16-acciones-del-teclado-con-textfieldstate).

### 9.2 Teclas físicas: `onPreviewKeyEvent`

Con un **teclado físico** (Bluetooth, una tablet con funda, un Chromebook o el teclado de tu computador en el emulador) puedes reaccionar a **cualquier** tecla: Esc, flechas, F5, combinaciones con Ctrl…

```kotlin
import androidx.compose.ui.input.key.*

OutlinedTextField(
    state = viewModel.textState,
    modifier = Modifier.onPreviewKeyEvent { evento ->
        if (evento.type != KeyEventType.KeyDown) return@onPreviewKeyEvent false

        when {
            evento.key == Key.Escape -> {               // Esc: borrar el texto
                sonidos.borrar()
                viewModel.textState.clearText()
                true                                     // true = "ya la manejé"
            }
            evento.isCtrlPressed && evento.key == Key.R -> {   // Ctrl+R: recargar
                sonidos.clic()
                viewModel.getPokemons()
                true
            }
            else -> false                                // false = que siga su camino
        }
    },
    // …
)
```

- `onPreviewKeyEvent` recibe la tecla **antes** que el campo. Si devuelves `true`, el campo ya no la ve.
- Mira **solo `KeyDown`**. Cada tecla manda dos eventos (bajar y subir); si no filtras, sonaría dos veces.
- El **teclado en pantalla casi nunca manda eventos de tecla**: escribe directamente el texto. Por eso `onPreviewKeyEvent` es para teclados **físicos**. Para el botón de acción del teclado en pantalla usa `onKeyboardAction` (9.1).
- Para Enter **no** hace falta `onPreviewKeyEvent` en un campo de una línea: ya llega a `onKeyboardAction`. Úsalo solo si quieres algo especial, como Shift+Enter.

### 9.3 Cuando el ViewModel decide el sonido

Muchas veces el sonido depende del **resultado**: "encontré el Pokémon" o "no existe". El ViewModel no debe sonar (punto 6), así que manda un **evento** de una sola vez y la pantalla lo traduce:

```kotlin
// En el ViewModel
sealed interface EventoBusqueda {
    data object Vacia : EventoBusqueda
    data object NoEncontrado : EventoBusqueda
}

private val _eventos = Channel<EventoBusqueda>(Channel.BUFFERED)
val eventos = _eventos.receiveAsFlow()

// En la pantalla
LaunchedEffect(Unit) {
    viewModel.eventos.collect { evento ->
        when (evento) {
            EventoBusqueda.Vacia, EventoBusqueda.NoEncontrado -> sonidos.invalido()
        }
    }
}
```

Es el mismo patrón de eventos de [Kotlin: Flows](40-kotlin-flows.md).

---

## 10. Probar

- **Activa "Sonidos al tocar"** en el emulador o el teléfono: *Ajustes → Sonido y vibración → Sonidos al tocar*. También puedes hacerlo por `adb`:
  ```bash
  adb shell settings put system sound_effects_enabled 1    # 0 para apagarlo
  ```
- **Sube el volumen del sistema** (no el de multimedia) y quita el modo silencio.
- **Teclado físico en el emulador**: en *Extended controls → Settings* o en la configuración del dispositivo virtual, activa "Enable keyboard input". Así el teclado de tu computador llega como teclado físico y puedes probar Enter, Esc y las flechas.
- **Prueba con el ajuste apagado**: la app debe funcionar exactamente igual, solo que en silencio.
- En un **teléfono real** suena mejor que en el emulador, y cada marca tiene sus propios sonidos.

---

## 11. Sonido y vibración juntos

El sonido y la vibración son dos caras de lo mismo: confirmar que algo pasó. Reglas sencillas:

| Momento | Sonido | Vibración |
|---|---|---|
| Tocar un botón | Clic (automático) | Normalmente nada |
| Enter o "Buscar" | `FX_KEYPRESS_RETURN` | Opcional: `HapticFeedbackType.Confirm` |
| Acción inválida | `FX_KEYPRESS_INVALID` | `HapticFeedbackType.Reject` |
| Borrar | `FX_KEYPRESS_DELETE` | Opcional |
| Volver atrás | `FX_BACK` | Nada |
| Algo importante (pedido listo) | Tu sonido con `SoundPool` | Un patrón (ver [Vibración](65-vibracion.md)) |

Lo bueno: la **vibración** se siente aunque el teléfono esté en silencio, y el **sonido** se oye aunque la vibración esté apagada. Por eso en los errores conviene usar **los dos**. Y siempre algo **visual** (un mensaje, un color de error), porque hay personas que no oyen ni sienten la vibración.

---

## 12. Proyecto: el buscador de Pokémon con sonidos

Partimos de tu `Pokedex2`: el `MainViewModel` tiene `val textState = TextFieldState("")` y `MainFilter` dibuja el `OutlinedTextField(state = …)` con `TextFieldLineLimits.SingleLine`. Le añadimos:

- **Enter o "Buscar"** → suena Enter, busca y cierra el teclado.
- **Búsqueda vacía** → sonido de tecla inválida + vibración de error + mensaje.
- **Esc** (teclado físico) → borra el texto con su sonido.
- **Volver atrás** desde el detalle → sonido de atrás.

### 12.1 El ViewModel

```kotlin
@HiltViewModel
class MainViewModel @Inject constructor(
    private val repository: PokemonRepository
) : ViewModel() {

    private val _state = MutableStateFlow<UiStatePokemon>(UiStatePokemon.Loading)
    val state = _state.asStateFlow()

    val textState = TextFieldState("")

    private var todos: List<Pokemon> = emptyList()

    private val _eventos = Channel<EventoBusqueda>(Channel.BUFFERED)
    val eventos = _eventos.receiveAsFlow()

    init { getPokemons() }

    fun getPokemons() { /* igual que ahora; al terminar bien: todos = response */ }

    fun buscar() {
        val texto = textState.text.toString().trim()
        if (texto.isEmpty()) {
            _eventos.trySend(EventoBusqueda.Vacia)
            return
        }
        val encontrados = todos.filter {
            it.name.contains(texto, ignoreCase = true) || it.id.toString() == texto
        }
        if (encontrados.isEmpty()) _eventos.trySend(EventoBusqueda.NoEncontrado)
        _state.value = UiStatePokemon.Success(data = encontrados)
    }

    fun limpiar() {
        textState.clearText()
        _state.value = UiStatePokemon.Success(data = todos)
    }
}

sealed interface EventoBusqueda {
    data object Vacia : EventoBusqueda
    data object NoEncontrado : EventoBusqueda
}
```

(Ajusta `it.name` e `it.id` a como se llamen en tu modelo `Pokemon`.)

### 12.2 El campo de búsqueda

```kotlin
@Composable
fun MainFilter(
    state: TextFieldState,
    onBuscar: () -> Unit,
    onLimpiar: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val sonidos = rememberSonidosUi()
    val teclado = LocalSoftwareKeyboardController.current

    OutlinedTextField(
        state = state,
        modifier = modifier
            .fillMaxWidth()
            .padding(20.dp)
            .onPreviewKeyEvent { evento ->
                if (evento.type == KeyEventType.KeyDown && evento.key == Key.Escape) {
                    sonidos.borrar()
                    onLimpiar()
                    true
                } else false
            },
        label = { Text("Buscar Pokémon por ID o nombre") },
        shape = RoundedCornerShape(20.dp),
        lineLimits = TextFieldLineLimits.SingleLine,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),   // lupa en el teclado
        onKeyboardAction = {
            sonidos.enter()
            onBuscar()
            teclado?.hide()       // Search no cierra el teclado por defecto
        },
        trailingIcon = {
            if (state.text.isNotEmpty()) {
                IconButton(onClick = onLimpiar) {      // el clic suena solo (Compose 1.12+)
                    Icon(painterResource(R.drawable.ic_close), contentDescription = "Borrar")
                }
            }
        }
    )
}
```

### 12.3 La pantalla: eventos, sonido de error y vibración

```kotlin
@Composable
fun MainLayout(viewModel: MainViewModel = hiltViewModel()) {
    val sonidos = rememberSonidosUi()
    val haptica = LocalHapticFeedback.current
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(Unit) {
        viewModel.eventos.collect { evento ->
            sonidos.invalido()
            haptica.performHapticFeedback(HapticFeedbackType.Reject)
            snackbar.showSnackbar(
                when (evento) {
                    EventoBusqueda.Vacia -> "Escribe un nombre o un número"
                    EventoBusqueda.NoEncontrado -> "No encontré ese Pokémon"
                }
            )
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(Modifier.padding(padding)) {
            MainFilter(
                state = viewModel.textState,
                onBuscar = viewModel::buscar,
                onLimpiar = viewModel::limpiar,
            )
            // … tu MainContent con la grilla
        }
    }
}
```

### 12.4 Volver atrás con sonido

En tu navegación, en el `onBack` de `NavDisplay` (o donde hagas `removeLastOrNull()`), añade `sonidos.atras()` como en el punto 7.

Pruébalo así: escribe "pika" y pulsa la lupa (suena Enter), borra todo y pulsa la lupa otra vez (suena inválido, vibra y sale el mensaje), activa el teclado físico del emulador y pulsa Esc (suena borrar). Después apaga "Sonidos al tocar": todo debe seguir funcionando, en silencio.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Que los botones suenen solos | Compose UI 1.12+ (por ejemplo BOM `2026.11.01`) |
| Silenciar una zona | `SoundEffectOnInteraction(enabled = false) { … }` |
| Un clic a mano (Compose 1.12+) | `LocalSoundEffect.current.playClickSound()` |
| Un clic en cualquier versión | `LocalView.current.playSoundEffect(SoundEffectConstants.CLICK)` |
| Sonido de mover el foco | `SoundEffectConstants.getConstantForFocusDirection(dir, repetida)` |
| Sonido de Enter | `audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN)` |
| Borrar / inválido / atrás | `FX_KEYPRESS_DELETE` / `FX_KEYPRESS_INVALID` / `FX_BACK` |
| Respetar el ajuste del sistema | `playSoundEffect(efecto)` **sin** volumen |
| Saber si "Sonidos al tocar" está activo | `Settings.System.getInt(…, SOUND_EFFECTS_ENABLED, 1) == 1` |
| Reaccionar a "Buscar" o Enter en un `TextFieldState` | `keyboardOptions = KeyboardOptions(imeAction = …)` + `onKeyboardAction` |
| Reaccionar a Esc, flechas, Ctrl+… | `Modifier.onPreviewKeyEvent` + `KeyEventType.KeyDown` |
| Mi propio sonido | `SoundPool` + `res/raw` + `release()` al salir |

---

## Errores comunes

- **"No suena nada"**: "Sonidos al tocar" está apagado, el volumen del **sistema** está en cero o el teléfono está en silencio. Revísalo antes de tocar el código.
- **El clic suena dos veces**: actualizaste a Compose 1.12+ y dejaste un `playSoundEffect(CLICK)` a mano en el `onClick`.
- **Mis botones no suenan aunque el ajuste está activo**: tu BOM es anterior a Compose UI 1.12 (como `2026.02.01`). Sube el BOM o suena a mano.
- **Sonar en el cuerpo de un `@Composable`**: suena en cada recomposición. Hazlo en `onClick`, en `onKeyboardAction`, en un `LaunchedEffect` o al recibir un evento.
- **`onPreviewKeyEvent` suena dos veces**: no filtraste por `KeyEventType.KeyDown`.
- **`onPreviewKeyEvent` no se entera de nada con el teclado en pantalla**: es normal, ese teclado escribe texto, no manda teclas. Usa `onKeyboardAction`.
- **Buscar con la lupa no cierra el teclado**: `ImeAction.Search` no tiene acción por defecto. Llama a `LocalSoftwareKeyboardController.current?.hide()`.
- **Usar `playSoundEffect(efecto, volumen)` sin un interruptor propio**: esa versión no mira el ajuste del sistema, así que suena aunque la persona lo haya apagado.
- **`SoundPool` sin `release()`**: deja memoria ocupada cada vez que entras a la pantalla.
- **Sonar desde el ViewModel con un `Context`**: rompe MVVM. Manda un evento y que la pantalla suene.
- **Poner sonido a todo**: cansa. Clic, Enter, error y atrás son suficientes para casi cualquier app.

---

## Ejercicios

1. **¿Mi versión suena sola?** Crea una pantalla con un `Button` y un `Card(onClick = …)`. Ejecútala con tu BOM actual y después con `2026.11.01`. ¿Cuándo suena el clic?
2. **Zona silenciosa.** Haz un teclado numérico (botones del 0 al 9) envuelto en `SoundEffectOnInteraction(enabled = false)`, y que cada número suene con `FX_KEYPRESS_STANDARD` y el botón de borrar con `FX_KEYPRESS_DELETE`.
3. **Interruptor propio.** Añade "Sonidos de la app" en `SettingsLayout` de TatisNelaExcercise, guárdalo en DataStore y pásalo a `SoundEffectOnInteraction` y a `rememberSonidosUi(activos = …)`.
4. **Pedido listo.** Con `SoundPool`, haz que suene una campanita (tu archivo en `res/raw`) cuando un plato llegue al 100 % en la cocina, junto con la vibración `PedidoListo` de [Vibración](65-vibracion.md).
5. **Teclado físico.** En el buscador de Pokémon, haz que la flecha abajo (`Key.DirectionDown`) mueva el foco a la grilla con su sonido de navegación.
6. **Atrás.** Añade `FX_BACK` al `onBack` de tu `NavDisplay` y comprueba que suena con el gesto del sistema y con la flecha de tu barra superior.

---

## Fuentes

- [Compose UI: notas de versión (1.12, sonidos automáticos de clic y navegación)](https://developer.android.com/jetpack/androidx/releases/compose-ui)
- [`SoundEffect` (Compose)](https://developer.android.com/reference/kotlin/androidx/compose/ui/platform/SoundEffect)
- [`SoundEffectOnInteraction`](https://developer.android.com/reference/kotlin/androidx/compose/ui/platform/SoundEffectOnInteraction.composable)
- [`View.playSoundEffect`](https://developer.android.com/reference/android/view/View#playSoundEffect(int))
- [`SoundEffectConstants`](https://developer.android.com/reference/android/view/SoundEffectConstants)
- [`AudioManager.playSoundEffect` y las constantes `FX_*`](https://developer.android.com/reference/android/media/AudioManager#playSoundEffect(int))
- [`Settings.System.SOUND_EFFECTS_ENABLED`](https://developer.android.com/reference/android/provider/Settings.System#SOUND_EFFECTS_ENABLED)
- [`SoundPool`](https://developer.android.com/reference/android/media/SoundPool)
- [`KeyboardActionHandler`](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/input/KeyboardActionHandler)
- [Manejar acciones del teclado en Compose](https://developer.android.com/develop/ui/compose/touch-input/keyboard-input/commands)
- [Código fuente de Compose: `Clickable.kt` y `AndroidSoundEffect`](https://github.com/androidx/androidx/tree/androidx-main/compose/ui/ui/src/androidMain/kotlin/androidx/compose/ui/platform)
