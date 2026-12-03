# Android TV 4: reproducir vídeo en la tele

> La tele existe para **ver cosas**. En este tema convertimos lo que viste de Media3 en [Vídeo y audio](33-video-y-audio.md) en un **reproductor de verdad para TV**: pantalla completa, controles que aparecen y desaparecen, todo manejable con el **mando** (cruceta y botones de reproducción), que no se apague la pantalla, que siga donde lo dejaste, con **subtítulos**, **MediaSession** para que funcionen el mando y el Asistente de Google, y **imagen en imagen** (PiP).
> Al final, el **reproductor de TatisNela TV**: abre el vídeo de la receta, recuerda la posición, se controla entero con el mando y guarda el progreso para la fila "Seguir viendo" del siguiente tema.

| Pieza | Dependencia | Versión |
|---|---|---|
| `ExoPlayer` | `androidx.media3:media3-exoplayer` | 1.11.1 |
| `PlayerSurface`, estados de botones | `androidx.media3:media3-ui-compose` | 1.11.1 |
| `MediaSession` | `androidx.media3:media3-session` | 1.11.1 |
| Streaming adaptativo (HLS / DASH) | `media3-exoplayer-hls`, `media3-exoplayer-dash` | 1.11.1 |
| Botones y textos con foco | `androidx.tv:tv-material` | 1.1.0 |

Antes, los temas [1](49-tv-fundamentos.md), [2](50-tv-foco-componentes.md) y [3](51-tv-pantallas.md) de TV.

---

## 1. Qué espera el usuario de un reproductor de TV

| Acción en el mando | Debe… |
|---|---|
| Al abrir | Empezar a reproducir solo, a pantalla completa, **sin** controles encima |
| Cualquier tecla | Mostrar los controles |
| 5 s sin tocar nada | Ocultar los controles |
| **OK** con los controles ocultos | Pausar o reanudar (y mostrar los controles) |
| **← →** con los controles ocultos | Retroceder o adelantar 10 s |
| Botón **⏯** del mando | Pausar o reanudar, siempre |
| Botones **⏪ ⏩** del mando | Retroceder o adelantar |
| **Atrás** con controles visibles | Ocultar los controles |
| **Atrás** con controles ocultos | Salir del reproductor (guardando la posición) |
| "Ok Google, pausa" | Pausar (gracias a MediaSession) |

---

## 2. Dependencias

```toml
[versions]
media3 = "1.11.1"

[libraries]
androidx-media3-exoplayer = { group = "androidx.media3", name = "media3-exoplayer", version.ref = "media3" }
androidx-media3-exoplayer-hls = { group = "androidx.media3", name = "media3-exoplayer-hls", version.ref = "media3" }
androidx-media3-ui-compose = { group = "androidx.media3", name = "media3-ui-compose", version.ref = "media3" }
androidx-media3-session = { group = "androidx.media3", name = "media3-session", version.ref = "media3" }
```

```kotlin
// tv/build.gradle.kts
implementation(libs.androidx.media3.exoplayer)
implementation(libs.androidx.media3.exoplayer.hls)    // si tus vídeos son .m3u8
implementation(libs.androidx.media3.ui.compose)
implementation(libs.androidx.media3.session)
```

> Las APIs de Compose de Media3 pueden pedir `@OptIn(UnstableApi::class)`. Es normal.

### 2.1 Formatos

| Formato | Ejemplo | Necesitas |
|---|---|---|
| MP4 progresivo | `receta.mp4` | Solo `media3-exoplayer` |
| **HLS** (lo más común en streaming) | `playlist.m3u8` | `media3-exoplayer-hls` |
| **DASH** | `manifest.mpd` | `media3-exoplayer-dash` |

HLS y DASH cambian de calidad solos según la conexión (**streaming adaptativo**). En una tele, donde la gente ve vídeos largos y en grande, es lo recomendable.

---

## 3. El reproductor en el ViewModel

En la tele el reproductor vive lo que dura la pantalla. Lo creamos en el **ViewModel**: así sobrevive a cambios de configuración y se libera en `onCleared`.

```kotlin
@HiltViewModel(assistedFactory = ReproductorTvViewModel.Factory::class)
class ReproductorTvViewModel @AssistedInject constructor(
    @Assisted private val recetaId: Int,
    @ApplicationContext context: Context,
    private val recetas: RecetasRepository,
    private val progreso: ProgresoRepository,
) : ViewModel() {

    val player: ExoPlayer = ExoPlayer.Builder(context)
        .setAudioAttributes(AudioAttributes.DEFAULT, /* handleAudioFocus = */ true)
        .setSeekBackIncrementMs(10_000)
        .setSeekForwardIncrementMs(10_000)
        .build()

    private val session: MediaSession = MediaSession.Builder(context, player)
        .setId("receta-$recetaId")
        .build()

    private val _titulo = MutableStateFlow("")
    val titulo: StateFlow<String> = _titulo.asStateFlow()

    init {
        viewModelScope.launch {
            val receta = recetas.porId(recetaId) ?: return@launch
            _titulo.value = receta.titulo
            val item = MediaItem.Builder()
                .setUri(receta.videoUrl)
                .setMediaId(receta.id.toString())
                .setMediaMetadata(
                    MediaMetadata.Builder()
                        .setTitle(receta.titulo)
                        .setArtworkUri(Uri.parse(receta.imagenUrl))
                        .build()
                )
                .build()
            val desde = progreso.posicion(recetaId)          // dónde lo dejó
            player.setMediaItem(item, desde)
            player.prepare()
            player.playWhenReady = true
        }
        // Guardar la posición cada 10 s mientras reproduce
        viewModelScope.launch {
            while (isActive) {
                delay(10_000)
                if (player.isPlaying) guardar()
            }
        }
    }

    fun guardar() {
        val pos = player.currentPosition
        val dur = player.duration.takeIf { it > 0 } ?: return
        viewModelScope.launch { progreso.guardar(recetaId, pos, dur) }
    }

    override fun onCleared() {
        guardar()
        session.release()
        player.release()
    }

    @AssistedFactory interface Factory { fun create(recetaId: Int): ReproductorTvViewModel }
}
```

| Pieza | Para qué |
|---|---|
| `handleAudioFocus = true` | Si otra app empieza a sonar, la tuya se pausa (y al revés) |
| `setSeek...IncrementMs` | Lo que avanzan `seekForward()` / `seekBack()` |
| `MediaSession` | Conecta el reproductor con el **sistema**: mando, Asistente, "Ahora suena" |
| `setMediaItem(item, desde)` | Empieza en la posición guardada |
| `onCleared` | Guarda y **libera**. Un `ExoPlayer` sin liberar sigue gastando memoria y decodificador |

> **¿Y `guardar()` en `onCleared` con `viewModelScope`?** En `onCleared` el `viewModelScope` ya está cancelado. Para que la última posición se guarde, `ProgresoRepository.guardar` debe usar un scope de aplicación (por ejemplo, un `CoroutineScope` `@Singleton` inyectado) o ser una escritura síncrona rápida. Lo resolvemos en la sección 9.

---

## 4. La superficie de vídeo

```kotlin
@OptIn(UnstableApi::class)
@Composable
fun VideoPantallaCompleta(player: Player, modifier: Modifier = Modifier) {
    val presentacion = rememberPresentationState(player)

    Box(modifier.fillMaxSize().background(Color.Black), contentAlignment = Alignment.Center) {
        PlayerSurface(
            player = player,
            surfaceType = SURFACE_TYPE_SURFACE_VIEW,
            modifier = Modifier.resizeWithContentScale(ContentScale.Fit, presentacion.videoSizeDp),
        )
        if (presentacion.coverSurface) {
            Box(Modifier.fillMaxSize().background(Color.Black))   // tapa el negro/verde del primer fotograma
        }
    }
}
```

| Detalle | Por qué |
|---|---|
| `SURFACE_TYPE_SURFACE_VIEW` | El más eficiente; imprescindible para vídeo **protegido** (DRM) y HDR en teles |
| `resizeWithContentScale(Fit, ...)` | Mantiene la proporción del vídeo con bandas negras si hace falta |
| `coverSurface` | Evita un parpadeo antes del primer fotograma |

---

## 5. Controles manejables con el mando

### 5.1 Estado: visibles u ocultos

```kotlin
class ControlesTv {
    var visibles by mutableStateOf(true)
        private set
    var toques by mutableIntStateOf(0)       // sube con cada tecla: reinicia el contador
        private set

    fun mostrar() { visibles = true; toques++ }
    fun ocultar() { visibles = false }
}

@OptIn(UnstableApi::class)
@Composable
fun rememberControlesTv(player: Player): ControlesTv {
    val controles = remember { ControlesTv() }
    val reproduciendo = !rememberPlayPauseButtonState(player).showPlay

    // Se ocultan 5 s después de la última tecla, solo si está reproduciendo
    LaunchedEffect(controles.visibles, controles.toques, reproduciendo) {
        if (controles.visibles && reproduciendo) {
            delay(5_000)
            controles.ocultar()
        }
    }
    return controles
}
```

> Si el vídeo está **en pausa**, los controles se quedan: el usuario necesita ver que está pausado.

### 5.2 Teclas cuando los controles están ocultos

```kotlin
Modifier
    .onPreviewKeyEvent { e ->
        if (e.type != KeyEventType.KeyDown) return@onPreviewKeyEvent false
        when (e.key) {
            // Botones de reproducción: siempre
            Key.MediaPlayPause -> { if (player.isPlaying) player.pause() else player.play(); mostrar(); true }
            Key.MediaPlay -> { player.play(); true }
            Key.MediaPause -> { player.pause(); mostrar(); true }
            Key.MediaFastForward -> { player.seekForward(); mostrar(); true }
            Key.MediaRewind -> { player.seekBack(); mostrar(); true }

            // Cruceta: solo cuando los controles están ocultos
            Key.DirectionCenter, Key.Enter ->
                if (!visibles) { if (player.isPlaying) player.pause() else player.play(); mostrar(); true } else false
            Key.DirectionLeft -> if (!visibles) { player.seekBack(); mostrar(); true } else false
            Key.DirectionRight -> if (!visibles) { player.seekForward(); mostrar(); true } else false
            Key.DirectionUp, Key.DirectionDown -> if (!visibles) { mostrar(); true } else false
            else -> false
        }
    }
    .focusable()
```

> Usamos `onPreviewKeyEvent` en el contenedor para **interceptar** las teclas antes que los botones. Con los controles visibles devolvemos `false` y la cruceta mueve el foco entre los botones con normalidad.

### 5.3 Los botones

Media3 trae **estados** listos para cada botón: `rememberPlayPauseButtonState`, `rememberSeekBackButtonState`, `rememberSeekForwardButtonState`, `rememberNextButtonState`… Les pones tu propio diseño con `tv-material`:

```kotlin
@OptIn(UnstableApi::class)
@Composable
fun BotonesReproduccion(player: Player, focoInicial: FocusRequester) {
    val playPause = rememberPlayPauseButtonState(player)
    val atras = rememberSeekBackButtonState(player)
    val adelante = rememberSeekForwardButtonState(player)

    Row(
        Modifier.focusGroup(),
        horizontalArrangement = Arrangement.spacedBy(16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconButton(onClick = atras::onClick, enabled = atras.isEnabled) {
            Icon(Icons.Default.Replay10, contentDescription = "Retroceder 10 segundos")
        }
        IconButton(
            onClick = playPause::onClick,
            enabled = playPause.isEnabled,
            modifier = Modifier.size(64.dp).focusRequester(focoInicial),
        ) {
            Icon(
                if (playPause.showPlay) Icons.Default.PlayArrow else Icons.Default.Pause,
                contentDescription = if (playPause.showPlay) "Reproducir" else "Pausar",
                modifier = Modifier.size(40.dp),
            )
        }
        IconButton(onClick = adelante::onClick, enabled = adelante.isEnabled) {
            Icon(Icons.Default.Forward10, contentDescription = "Adelantar 10 segundos")
        }
    }
}
```

### 5.4 Barra de progreso enfocable

Una barra que se mueve con ← → cuando tiene el foco:

```kotlin
@Composable
fun BarraProgreso(player: Player) {
    var posicion by remember { mutableLongStateOf(0L) }
    var duracion by remember { mutableLongStateOf(0L) }
    var enfocada by remember { mutableStateOf(false) }

    // Actualiza cada medio segundo
    LaunchedEffect(player) {
        while (true) {
            posicion = player.currentPosition
            duracion = player.duration.coerceAtLeast(0)
            delay(500)
        }
    }

    Column {
        Row {
            Text(formatoTiempo(posicion), style = MaterialTheme.typography.labelLarge)
            Spacer(Modifier.weight(1f))
            Text(formatoTiempo(duracion), style = MaterialTheme.typography.labelLarge)
        }
        Spacer(Modifier.height(8.dp))
        val color = MaterialTheme.colorScheme.primary
        Canvas(
            Modifier
                .fillMaxWidth()
                .height(if (enfocada) 10.dp else 4.dp)
                .onFocusChanged { enfocada = it.isFocused }
                .onKeyEvent { e ->
                    if (e.type != KeyEventType.KeyDown) return@onKeyEvent false
                    when (e.key) {
                        Key.DirectionLeft -> { player.seekBack(); true }
                        Key.DirectionRight -> { player.seekForward(); true }
                        else -> false
                    }
                }
                .focusable()
        ) {
            val progreso = if (duracion > 0) posicion.toFloat() / duracion else 0f
            drawRoundRect(Color.White.copy(alpha = 0.3f), cornerRadius = CornerRadius(size.height / 2))
            drawRoundRect(color, size = size.copy(width = size.width * progreso), cornerRadius = CornerRadius(size.height / 2))
            if (enfocada) drawCircle(color, radius = size.height, center = Offset(size.width * progreso, size.height / 2))
        }
    }
}

fun formatoTiempo(ms: Long): String {
    val s = ms / 1000
    return if (s >= 3600) "%d:%02d:%02d".format(s / 3600, (s % 3600) / 60, s % 60)
    else "%d:%02d".format(s / 60, s % 60)
}
```

`Canvas` lo viste en [Canvas](23-canvas.md).

---

## 6. Que la pantalla no se apague

Con `PlayerSurface` tienes que hacerlo tú. Si no, a los pocos minutos la tele pone el **salvapantallas** en mitad de la receta:

```kotlin
@Composable
fun MantenerPantallaEncendida(player: Player) {
    val vista = LocalView.current
    val playPause = rememberPlayPauseButtonState(player)
    val reproduciendo = !playPause.showPlay
    DisposableEffect(reproduciendo) {
        vista.keepScreenOn = reproduciendo
        onDispose { vista.keepScreenOn = false }
    }
}
```

> Solo mientras **reproduce**. Si el usuario pausa y se va, deja que la tele entre en reposo.

---

## 7. Pausar al salir

Si el usuario pulsa **Inicio** en el mando, tu Activity pasa a segundo plano. El vídeo debe **pausarse**:

```kotlin
LifecycleEventEffect(Lifecycle.Event.ON_STOP) {
    player.pause()
    vm.guardar()
}
```

> Excepción: si estás en **imagen en imagen** (sección 10), el vídeo debe seguir.

---

## 8. Subtítulos e idiomas de audio

### 8.1 Añadir subtítulos a un vídeo

```kotlin
val subtitulos = MediaItem.SubtitleConfiguration.Builder(Uri.parse(receta.subtitulosUrl))
    .setMimeType(MimeTypes.TEXT_VTT)
    .setLanguage("es")
    .setSelectionFlags(C.SELECTION_FLAG_DEFAULT)
    .build()

val item = MediaItem.Builder()
    .setUri(receta.videoUrl)
    .setSubtitleConfigurations(listOf(subtitulos))
    .build()
```

(Los vídeos HLS y DASH suelen traer sus subtítulos dentro; no hace falta esto.)

### 8.2 Activar o desactivar

```kotlin
fun ExoPlayer.subtitulos(activos: Boolean, idioma: String = "es") {
    trackSelectionParameters = trackSelectionParameters.buildUpon()
        .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, !activos)
        .setPreferredTextLanguage(idioma)
        .build()
}
```

### 8.3 Mostrarlos en Compose

Media3 dibuja los subtítulos con su `SubtitleView` (de `media3-ui`). Con Compose puedes escuchar `Player.Listener.onCues` y dibujarlos tú:

```kotlin
var cues by remember { mutableStateOf<List<Cue>>(emptyList()) }
DisposableEffect(player) {
    val l = object : Player.Listener { override fun onCues(c: CueGroup) { cues = c.cues } }
    player.addListener(l)
    onDispose { player.removeListener(l) }
}
Text(
    cues.joinToString("\n") { it.text ?: "" },
    style = MaterialTheme.typography.titleLarge.copy(shadow = Shadow(Color.Black, blurRadius = 8f)),
    textAlign = TextAlign.Center,
    modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 64.dp),
)
```

### 8.4 Idioma del audio

```kotlin
player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
    .setPreferredAudioLanguage("es")
    .build()
```

Para listar las pistas disponibles y dejar elegir: `player.currentTracks.groups` filtrando por `type == C.TRACK_TYPE_AUDIO`.

---

## 9. Recordar dónde lo dejó

### 9.1 Repositorio de progreso

```kotlin
data class Progreso(val recetaId: Int, val posicionMs: Long, val duracionMs: Long, val actualizado: Long) {
    val porcentaje get() = if (duracionMs > 0) posicionMs.toFloat() / duracionMs else 0f
    val terminado get() = porcentaje > 0.95f
}

interface ProgresoRepository {
    suspend fun posicion(recetaId: Int): Long
    suspend fun guardar(recetaId: Int, posicionMs: Long, duracionMs: Long)
    fun observarEnCurso(): Flow<List<Progreso>>     // para "Seguir viendo"
}
```

Guárdalo en [Room](05-room.md) (una tabla `progreso`) o en [DataStore](06-datastore.md). Reglas habituales:

| Situación | Qué hacer |
|---|---|
| Vio menos de 30 s | No guardar (no le interesó) |
| Vio más del 95 % | Marcar como **terminado**; la próxima vez empieza desde 0 |
| Entre medias | Guardar la posición |

```kotlin
override suspend fun posicion(recetaId: Int): Long {
    val p = dao.porId(recetaId) ?: return 0L
    return if (p.terminado) 0L else p.posicionMs
}

override suspend fun guardar(recetaId: Int, posicionMs: Long, duracionMs: Long) {
    if (posicionMs < 30_000) return
    appScope.launch {        // scope @Singleton: sobrevive al ViewModel
        dao.guardar(ProgresoEntity(recetaId, posicionMs, duracionMs, System.currentTimeMillis()))
    }
}
```

> `appScope` es un `CoroutineScope(SupervisorJob() + Dispatchers.IO)` que provees con Hilt como `@Singleton`. Así la escritura de `onCleared` no se cancela.

---

## 10. Imagen en imagen (PiP)

Algunas teles permiten seguir viendo el vídeo en una ventanita mientras se usa otra app.

```xml
<activity
    android:name=".TvActivity"
    android:supportsPictureInPicture="true"
    android:configChanges="screenSize|smallestScreenSize|screenLayout|orientation"
    ... />
```

```kotlin
fun Activity.entrarEnPip() {
    if (!packageManager.hasSystemFeature(PackageManager.FEATURE_PICTURE_IN_PICTURE)) return
    enterPictureInPictureMode(
        PictureInPictureParams.Builder()
            .setAspectRatio(Rational(16, 9))
            .build()
    )
}
```

Llámalo cuando el usuario pulse **Inicio** mientras reproduce (`onUserLeaveHint()` en la Activity) o desde un botón "Ventana flotante". En PiP:

- **Oculta** los controles (la ventanita es diminuta).
- **No** pauses en `ON_STOP` si estás en PiP (`activity.isInPictureInPictureMode`).

> No todas las teles soportan PiP. Comprueba siempre `FEATURE_PICTURE_IN_PICTURE`.

---

## 11. Calidad de imagen en la tele

| Tema | Qué hacer |
|---|---|
| **Frecuencia de la pantalla** | Las películas van a 24 fps y las teles a 60 Hz: hay tirones. Media3 puede pedir a la tele que cambie de frecuencia: `player.videoChangeFrameRateStrategy = C.VIDEO_CHANGE_FRAME_RATE_STRATEGY_ONLY_IF_SEAMLESS` (por defecto) o pide al usuario permiso para cambios que no son "sin cortes" |
| **4K y HDR** | Ofrece esas versiones solo si la tele las soporta: `display.mode.physicalWidth` y `display.hdrCapabilities` (Android 14+: `display.mode.supportedHdrTypes`) |
| **DRM** (contenido protegido) | Media3 soporta **Widevine**; necesitas un servidor de licencias. Se configura en `MediaItem.DrmConfiguration` |
| **Sonido envolvente** | Media3 usa passthrough de Dolby/DTS si la tele o la barra de sonido lo soportan |

---

## 12. Proyecto: el reproductor de TatisNela TV

### 12.1 La pantalla completa

```kotlin
@OptIn(UnstableApi::class)
@Composable
fun ReproductorTvScreen(recetaId: Int, onSalir: () -> Unit) {
    val vm = hiltViewModel<ReproductorTvViewModel, ReproductorTvViewModel.Factory> { it.create(recetaId) }
    val player = vm.player
    val titulo by vm.titulo.collectAsStateWithLifecycle()

    val controles = rememberControlesTv(player)
    val visibles = controles.visibles
    val focoPlay = remember { FocusRequester() }
    val raiz = remember { FocusRequester() }

    MantenerPantallaEncendida(player)
    LifecycleEventEffect(Lifecycle.Event.ON_STOP) { player.pause(); vm.guardar() }

    // Al mostrar los controles, el foco va a Play/Pausa; al ocultarlos, a la raíz
    LaunchedEffect(visibles) { if (visibles) focoPlay.requestFocus() else raiz.requestFocus() }

    BackHandler {
        if (visibles) controles.ocultar()
        else { vm.guardar(); onSalir() }
    }

    Box(
        Modifier
            .fillMaxSize()
            .focusRequester(raiz)
            .onPreviewKeyEvent { e -> manejarTeclas(e, player, visibles, mostrar = controles::mostrar) }
            .focusable()
    ) {
        VideoPantallaCompleta(player)

        AnimatedVisibility(visible = visibles, enter = fadeIn(), exit = fadeOut()) {
            Box(
                Modifier.fillMaxSize().background(
                    Brush.verticalGradient(0.5f to Color.Transparent, 1f to Color.Black.copy(alpha = 0.85f))
                )
            ) {
                Column(
                    Modifier
                        .align(Alignment.BottomStart)
                        .fillMaxWidth()
                        .padding(horizontal = TvMargenes.horizontal, vertical = TvMargenes.vertical + 8.dp)
                ) {
                    Text(titulo, style = MaterialTheme.typography.headlineMedium, color = Color.White)
                    Spacer(Modifier.height(16.dp))
                    BarraProgreso(player)
                    Spacer(Modifier.height(20.dp))
                    BotonesReproduccion(player, focoPlay)
                }
            }
        }
    }
}

private fun manejarTeclas(e: KeyEvent, player: Player, visibles: Boolean, mostrar: () -> Unit): Boolean {
    if (e.type != KeyEventType.KeyDown) return false
    return when (e.key) {
        Key.MediaPlayPause -> { if (player.isPlaying) player.pause() else player.play(); mostrar(); true }
        Key.MediaFastForward -> { player.seekForward(); mostrar(); true }
        Key.MediaRewind -> { player.seekBack(); mostrar(); true }
        Key.DirectionCenter, Key.Enter ->
            if (!visibles) { if (player.isPlaying) player.pause() else player.play(); mostrar(); true } else { mostrar(); false }
        Key.DirectionLeft -> if (!visibles) { player.seekBack(); mostrar(); true } else { mostrar(); false }
        Key.DirectionRight -> if (!visibles) { player.seekForward(); mostrar(); true } else { mostrar(); false }
        Key.DirectionUp, Key.DirectionDown -> if (!visibles) { mostrar(); true } else { mostrar(); false }
        else -> false
    }
}
```

> Con los controles **visibles**, cada tecla vuelve a llamar a `mostrar()` (que sube `toques` y así reinicia el contador de 5 s) pero devuelve `false` para que el foco se mueva normalmente entre los botones.

### 12.2 Conectarlo

En `TvNavegacion` del [tema 3](51-tv-pantallas.md):

```kotlin
entry<ReproductorTv> { k -> ReproductorTvScreen(k.recetaId, onSalir = { backStack.removeLastOrNull() }) }
```

Y en el detalle, si hay progreso guardado, cambia el botón a **"Continuar (12:30)"** y añade **"Desde el principio"**.

### 12.3 Probarlo

| Prueba | Resultado esperado |
|---|---|
| Pulsar Reproducir en el detalle | Vídeo a pantalla completa, controles 5 s y se ocultan |
| OK | Pausa y aparecen los controles (que no se ocultan mientras esté en pausa) |
| ← → con los controles ocultos | Retrocede o adelanta 10 s |
| ↓ con controles visibles | El foco pasa de la barra a los botones |
| `adb shell input keyevent KEYCODE_MEDIA_PLAY_PAUSE` | Pausa o reanuda |
| Inicio del mando y volver | El vídeo está en pausa |
| Atrás dos veces | Oculta controles y sale; al volver a entrar, sigue donde lo dejó |
| Dejarlo 20 minutos reproduciendo | No aparece el salvapantallas |

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Reproducir | `ExoPlayer` en el ViewModel, `release()` en `onCleared` |
| Mostrar el vídeo | `PlayerSurface(SURFACE_TYPE_SURFACE_VIEW)` + `resizeWithContentScale` |
| Botones con su estado | `rememberPlayPauseButtonState`, `rememberSeekBack/ForwardButtonState` |
| Teclas del mando | `onPreviewKeyEvent` en el contenedor |
| Mando y Asistente del sistema | `MediaSession.Builder(context, player)` |
| Que no se apague | `view.keepScreenOn = reproduciendo` |
| Pausar al salir | `LifecycleEventEffect(ON_STOP)` |
| Empezar donde lo dejó | `setMediaItem(item, posicion)` + repositorio de progreso |
| Subtítulos | `SubtitleConfiguration` + `setTrackTypeDisabled(TEXT, ...)` |
| Ventana flotante | `supportsPictureInPicture` + `enterPictureInPictureMode` |
| Streaming | HLS (`media3-exoplayer-hls`) o DASH |

---

## Errores comunes

- **Pantalla negra con sonido**: usaste `SURFACE_TYPE_TEXTURE_VIEW` con contenido protegido, o el `PlayerSurface` tiene tamaño 0.
- **El vídeo sigue sonando al salir**: no liberas el `ExoPlayer` o no pausas en `ON_STOP`.
- **Fuga de memoria o "no hay decodificador disponible"** tras abrir varios vídeos: reproductores sin `release()`.
- **El salvapantallas interrumpe el vídeo**: falta `keepScreenOn`.
- **El botón ⏯ del mando no hace nada**: no hay `MediaSession` y tu pantalla no intercepta `Key.MediaPlayPause`.
- **La cruceta no mueve el foco entre los botones**: tu `onPreviewKeyEvent` devuelve `true` también con los controles visibles.
- **Los controles nunca se ocultan**: el temporizador se reinicia aunque no haya teclas, o el vídeo está en pausa (a propósito se quedan).
- **No se guarda la última posición**: `onCleared` usa `viewModelScope`, que ya está cancelado. Usa un scope de aplicación.
- **`.m3u8` no reproduce**: falta `media3-exoplayer-hls`.
- **Tirones en películas**: frecuencia de la tele distinta a la del vídeo. Revisa la estrategia de cambio de frecuencia.

---

## Ejercicios

1. **Siguiente receta.** Al terminar el vídeo (`Player.STATE_ENDED`), muestra una tarjeta "Siguiente: Sancocho en 10 s" con cuenta atrás y botón "Cancelar".
2. **Menú de subtítulos.** Añade un botón con un `ListItem` por idioma disponible y una opción "Desactivados".
3. **Velocidad.** Botón de velocidad: 1×, 1.25×, 1.5× (`player.setPlaybackSpeed`). Útil para recetas largas.
4. **Miniaturas al buscar.** Investiga cómo mostrar una miniatura del fotograma sobre la barra de progreso al mantener → (pista: *trick play* e imágenes en el manifiesto DASH/HLS).
5. **PiP.** Activa la ventana flotante al pulsar Inicio y comprueba que el vídeo sigue sonando.

---

## Fuentes

- [Media3 ExoPlayer](https://developer.android.com/media/media3/exoplayer)
- [Media3 con Compose](https://developer.android.com/media/media3/ui/compose)
- [Controles de reproducción en TV](https://developer.android.com/training/tv/playback/controls)
- [Crear apps de vídeo para TV](https://developer.android.com/training/tv/playback)
- [MediaSession con Media3](https://developer.android.com/media/media3/session/control-playback)
- [Seleccionar pistas (subtítulos y audio)](https://developer.android.com/media/media3/exoplayer/track-selection)
- [Mantener la pantalla encendida](https://developer.android.com/develop/background-work/background-tasks/awake/screen-on)
- [Imagen en imagen](https://developer.android.com/develop/ui/views/picture-in-picture)
- [Frecuencia de fotogramas en TV](https://developer.android.com/media/optimize/performance/frame-rate)
- [Notas de versión de Media3](https://developer.android.com/jetpack/androidx/releases/media3)
