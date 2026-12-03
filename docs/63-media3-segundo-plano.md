# Música en segundo plano con Media3

> Un reproductor **de verdad**: sigue sonando con la app cerrada o el teléfono bloqueado, muestra controles en la **notificación** y en la **pantalla de bloqueo**, responde a los audífonos Bluetooth y al reloj, y se pausa solo si desconectas los audífonos o entra una llamada.
> Usamos **Media3**: `ExoPlayer` reproduce, `MediaSession` cuenta al sistema qué suena, `MediaSessionService` lo mantiene vivo en segundo plano, y `MediaController` conecta tu pantalla Compose con todo eso. Es también la base para [Android Auto](64-android-auto.md).
> Proyecto: **Radio TatisNela**, un pódcast de recetas con lista de episodios, mini reproductor y botones de ±15 segundos.
> Antes conviene haber visto [Video y audio](33-video-y-audio.md) (ExoPlayer básico) y [Flows](40-kotlin-flows.md). Tema anterior: [WebSockets](62-websockets.md). Siguiente: [Android Auto](64-android-auto.md).

---

## 1. La idea: el reproductor vive fuera de la pantalla

Si el `ExoPlayer` vive en tu pantalla o en el ViewModel, la música **se corta** cuando la persona sale de la app: Android destruye la Activity y, después de un rato, el proceso. Para que siga sonando, el reproductor tiene que vivir en un **servicio**.

![La pantalla controla el reproductor a través de un MediaController; el servicio vive aparte y el sistema muestra los controles](../assets/img/media3-sesion.svg)

| Pieza | Qué hace | Dónde vive |
|---|---|---|
| `ExoPlayer` | Reproduce el audio | Dentro del servicio |
| `MediaSession` | Cuenta al sistema **qué** suena y **qué** se puede hacer (play, pausa, siguiente…) | Dentro del servicio |
| `MediaSessionService` | Mantiene todo vivo en segundo plano y crea la **notificación** sola | Un servicio de Android |
| `MediaController` | El "control remoto" que usa tu pantalla | En tu ViewModel o pantalla |

Lo bonito: el sistema (notificación, pantalla de bloqueo, audífonos, reloj, Android Auto) y tu pantalla usan **la misma sesión**. Si pausas desde la notificación, tu pantalla se entera sola.

---

## 2. Dependencias

```toml
# gradle/libs.versions.toml
[versions]
media3 = "1.11.1"
coroutinesGuava = "1.10.2"

[libraries]
androidx-media3-exoplayer = { group = "androidx.media3", name = "media3-exoplayer", version.ref = "media3" }
androidx-media3-session = { group = "androidx.media3", name = "media3-session", version.ref = "media3" }
androidx-media3-ui-compose = { group = "androidx.media3", name = "media3-ui-compose", version.ref = "media3" }
kotlinx-coroutines-guava = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-guava", version.ref = "coroutinesGuava" }
```

```kotlin
dependencies {
    implementation(libs.androidx.media3.exoplayer)
    implementation(libs.androidx.media3.session)
    implementation(libs.androidx.media3.ui.compose)
    implementation(libs.kotlinx.coroutines.guava)    // para .await() en ListenableFuture
}
```

Media3 usa `ListenableFuture` (de Guava) en muchas APIs. Con `kotlinx-coroutines-guava` las esperas con `.await()`, como haces con los `Task` de Firebase.

---

## 3. El catálogo de audio

Empezamos por los datos: los episodios del pódcast. Lo usarán el servicio, la pantalla y, en el próximo tema, Android Auto.

```kotlin
// data/audio/CatalogoAudio.kt
data class Episodio(
    val id: String,
    val titulo: String,
    val cocinero: String,
    val url: String,
    val portada: String,
)

object CatalogoAudio {
    private const val AUDIO_PRUEBA = "https://storage.googleapis.com/exoplayer-test-media-0/play.mp3"

    val episodios = listOf(
        Episodio("ep1", "El secreto del ajiaco", "Tati", AUDIO_PRUEBA, "https://picsum.photos/seed/ajiaco/512"),
        Episodio("ep2", "Arepas que no se rompen", "Nela", AUDIO_PRUEBA, "https://picsum.photos/seed/arepa/512"),
        Episodio("ep3", "Postres con arequipe", "Tati", AUDIO_PRUEBA, "https://picsum.photos/seed/arequipe/512"),
    )

    fun buscar(id: String): Episodio? = episodios.find { it.id == id }

    fun Episodio.aMediaItem(): MediaItem = MediaItem.Builder()
        .setMediaId(id)
        .setUri(url)
        .setMediaMetadata(
            MediaMetadata.Builder()
                .setTitle(titulo)
                .setArtist(cocinero)
                .setAlbumTitle("Radio TatisNela")
                .setArtworkUri(portada.toUri())
                .setIsPlayable(true)
                .setIsBrowsable(false)
                .setMediaType(MediaMetadata.MEDIA_TYPE_PODCAST_EPISODE)
                .build()
        )
        .build()
}
```

Los **metadatos** (`MediaMetadata`) son lo que el sistema muestra en la notificación y en la pantalla de bloqueo: título, artista, portada. Si no los pones, la notificación sale vacía.

> El audio de prueba es de Google. Cambia las URL por las de tus episodios (o usa archivos en `res/raw`).

---

## 4. El servicio

```kotlin
// playback/RadioService.kt
class RadioService : MediaSessionService() {

    private var sesion: MediaSession? = null

    override fun onCreate() {
        super.onCreate()

        val reproductor = ExoPlayer.Builder(this)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(C.USAGE_MEDIA)
                    .setContentType(C.AUDIO_CONTENT_TYPE_SPEECH)   // es un pódcast (MUSIC para música)
                    .build(),
                /* handleAudioFocus = */ true,                      // se pausa si entra una llamada
            )
            .setHandleAudioBecomingNoisy(true)                      // se pausa si quitas los audífonos
            .setWakeMode(C.WAKE_MODE_NETWORK)                       // no se duerme mientras descarga
            .setSeekBackIncrementMs(15_000)
            .setSeekForwardIncrementMs(15_000)
            .build()

        val abrirApp = PendingIntent.getActivity(
            this, 0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )

        sesion = MediaSession.Builder(this, reproductor)
            .setSessionActivity(abrirApp)                            // tocar la notificación abre la app
            .setCallback(RadioCallback())
            .build()
    }

    // El sistema y tu pantalla piden la sesión aquí
    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo): MediaSession? = sesion

    // La persona quitó la app de "recientes"
    override fun onTaskRemoved(rootIntent: Intent?) {
        pauseAllPlayersAndStopSelf()
    }

    override fun onDestroy() {
        sesion?.run {
            player.release()
            release()
        }
        sesion = null
        super.onDestroy()
    }
}
```

Lo que te da `MediaSessionService` **gratis**:

- La **notificación** con portada, título, play/pausa y anterior/siguiente.
- Pasar a **foreground service** cuando suena y salir cuando se pausa.
- Los controles en la **pantalla de bloqueo**, los **audífonos Bluetooth**, el **reloj** y el **Asistente**.

### 4.1 El callback: de `mediaId` a URL

Cuando tu pantalla (o Android Auto) pide reproducir algo, solo manda el **`mediaId`** y los metadatos. El servicio busca la URL real. Así nadie de fuera puede inyectar una URL cualquiera.

```kotlin
// playback/RadioCallback.kt
class RadioCallback : MediaSession.Callback {

    override fun onAddMediaItems(
        mediaSession: MediaSession,
        controller: MediaSession.ControllerInfo,
        mediaItems: MutableList<MediaItem>,
    ): ListenableFuture<MutableList<MediaItem>> {
        val resueltos = mediaItems.mapNotNull { item ->
            CatalogoAudio.buscar(item.mediaId)?.let { with(CatalogoAudio) { it.aMediaItem() } }
        }.toMutableList()
        return Futures.immediateFuture(resueltos)
    }
}
```

`Futures.immediateFuture` (de Guava, viene con Media3) devuelve un resultado ya listo. Si tuvieras que buscar en Room o en internet, usarías `SuspendToFutureAdapter.launchFuture { … }` de `androidx.concurrent:concurrent-futures-ktx:1.3.0` para escribir código `suspend`.

---

## 5. El manifiesto

```xml
<manifest ...>
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />

    <application ...>
        <service
            android:name=".playback.RadioService"
            android:foregroundServiceType="mediaPlayback"
            android:exported="true">
            <intent-filter>
                <action android:name="androidx.media3.session.MediaSessionService" />
            </intent-filter>
        </service>
    </application>
</manifest>
```

- `exported="true"` permite que el sistema, los audífonos o el reloj se conecten.
- `foregroundServiceType="mediaPlayback"` y su permiso son **obligatorios** desde Android 14.
- Las notificaciones de **sesiones multimedia** no necesitan el permiso `POST_NOTIFICATIONS` de Android 13+ para aparecer en la sección de medios. Si quieres que la notificación de tu app salga también en la lista normal, pídelo como en [Notificaciones](31-notificaciones-push-fcm.md).

---

## 6. Conectar la pantalla: `MediaController`

### 6.1 Construir el control remoto

```kotlin
val token = SessionToken(context, ComponentName(context, RadioService::class.java))
val controlador: MediaController = MediaController.Builder(context, token).buildAsync().await()
```

Al conectarse, si el servicio no estaba corriendo, **Android lo arranca**. `MediaController` implementa la interfaz `Player`, así que lo usas igual que un `ExoPlayer`: `play()`, `pause()`, `seekTo()`, `setMediaItems()`...

> Usa el `MediaController` siempre desde el **hilo principal**. `viewModelScope` ya corre ahí.

### 6.2 Del `Player` a un `Flow` de estado

La pantalla necesita saber qué suena, si está pausado y en qué segundo va. Lo convertimos en `Flow` con `callbackFlow` ([Flows](40-kotlin-flows.md)):

```kotlin
data class EstadoReproductor(
    val episodioId: String? = null,
    val titulo: String = "",
    val cocinero: String = "",
    val portada: Uri? = null,
    val sonando: Boolean = false,
    val cargando: Boolean = false,
    val duracionMs: Long = 0,
    val hayAnterior: Boolean = false,
    val haySiguiente: Boolean = false,
)

fun Player.estadoFlow(): Flow<EstadoReproductor> = callbackFlow {
    fun publicar() {
        val meta = mediaMetadata
        trySend(
            EstadoReproductor(
                episodioId = currentMediaItem?.mediaId,
                titulo = meta.title?.toString().orEmpty(),
                cocinero = meta.artist?.toString().orEmpty(),
                portada = meta.artworkUri,
                sonando = isPlaying,
                cargando = playbackState == Player.STATE_BUFFERING,
                duracionMs = duration.coerceAtLeast(0),
                hayAnterior = hasPreviousMediaItem(),
                haySiguiente = hasNextMediaItem(),
            )
        )
    }
    val escucha = object : Player.Listener {
        override fun onEvents(player: Player, events: Player.Events) = publicar()
    }
    publicar()
    addListener(escucha)
    awaitClose { removeListener(escucha) }
}

/** La posición no tiene evento propio: la leemos cada medio segundo. */
fun Player.posicionFlow(): Flow<Long> = flow {
    while (true) {
        emit(currentPosition)
        delay(500)
    }
}
```

`onEvents` se llama cuando cambia **cualquier** cosa (play, pausa, canción, metadatos…). Publicar el estado completo cada vez es más simple que escuchar cada evento por separado.

---

## 7. Botones extra en la notificación

### 7.1 ±15 segundos con comandos del reproductor

Como configuramos `setSeekBackIncrementMs(15_000)` en el `ExoPlayer`, basta con pedir al sistema que muestre esos botones:

```kotlin
val atras15 = CommandButton.Builder(CommandButton.ICON_SKIP_BACK_15)
    .setDisplayName("Atrás 15 s")
    .setPlayerCommand(Player.COMMAND_SEEK_BACK)
    .build()

val adelante15 = CommandButton.Builder(CommandButton.ICON_SKIP_FORWARD_15)
    .setDisplayName("Adelante 15 s")
    .setPlayerCommand(Player.COMMAND_SEEK_FORWARD)
    .build()

sesion = MediaSession.Builder(this, reproductor)
    .setSessionActivity(abrirApp)
    .setCallback(RadioCallback())
    .setMediaButtonPreferences(listOf(atras15, adelante15))
    .build()
```

Las **preferencias** son eso: preferencias. Cada sistema (notificación, reloj, carro) decide cuántos botones caben y dónde.

### 7.2 Un botón propio: "Favorito"

Para algo que no es del reproductor, defines un **comando de sesión**:

```kotlin
class RadioCallback(private val favoritos: MutableSet<String> = mutableSetOf()) : MediaSession.Callback {

    companion object {
        val FAVORITO = SessionCommand("tatisnela.FAVORITO", Bundle.EMPTY)
    }

    override fun onConnect(
        session: MediaSession,
        controller: MediaSession.ControllerInfo,
    ): MediaSession.ConnectionResult {
        val comandos = MediaSession.ConnectionResult.DEFAULT_SESSION_COMMANDS.buildUpon()
            .add(FAVORITO)
            .build()
        return MediaSession.ConnectionResult.AcceptedResultBuilder(session)
            .setAvailableSessionCommands(comandos)
            .build()
    }

    override fun onCustomCommand(
        session: MediaSession,
        controller: MediaSession.ControllerInfo,
        customCommand: SessionCommand,
        args: Bundle,
    ): ListenableFuture<SessionResult> {
        if (customCommand.customAction == FAVORITO.customAction) {
            session.player.currentMediaItem?.mediaId?.let { id ->
                if (!favoritos.add(id)) favoritos.remove(id)          // alterna
            }
            return Futures.immediateFuture(SessionResult(SessionResult.RESULT_SUCCESS))
        }
        return super.onCustomCommand(session, controller, customCommand, args)
    }

    // … onAddMediaItems de la sección 4.1
}
```

```kotlin
val favorito = CommandButton.Builder(CommandButton.ICON_HEART_UNFILLED)
    .setDisplayName("Favorito")
    .setSessionCommand(RadioCallback.FAVORITO)
    .build()
```

> **Media3 1.11** es más estricto con la seguridad: si no sobrescribes `onConnect` (ni `onConnectAsync`), las apps de terceros sin acceso a notificaciones no ven tu sesión. Si sobrescribes `onConnect`, **tú** decides a quién aceptar. Puedes revisar `controller.packageName` o usar `session.isMediaNotificationController(controller)` para dar comandos especiales solo a quien corresponde.

---

## 8. Cosas que el reproductor hace bien solo (si se lo pides)

| Situación | Qué pasa | Cómo |
|---|---|---|
| Entra una llamada o suena otra app | Se pausa y luego sigue | `handleAudioFocus = true` |
| Desconectas los audífonos | Se pausa (no grita por el parlante) | `setHandleAudioBecomingNoisy(true)` |
| Pantalla apagada con descarga por wifi | No se duerme el wifi | `setWakeMode(C.WAKE_MODE_NETWORK)` |
| Quitas la app de recientes | Se pausa y se cierra el servicio | `pauseAllPlayersAndStopSelf()` en `onTaskRemoved` |
| Botones del Bluetooth o el reloj | Play, pausa, siguiente | Automático con `MediaSession` |
| Guardar dónde ibas | **No** es automático | Guarda `mediaId` y posición en [DataStore](06-datastore.md) |

---

## 9. Proyecto: Radio TatisNela

### 9.1 El repositorio del reproductor

```kotlin
// data/audio/RadioRepository.kt
@Singleton
class RadioRepository @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    private var futuro: ListenableFuture<MediaController>? = null

    /** Conecta la primera vez y reutiliza después. */
    suspend fun controlador(): MediaController {
        val f = futuro ?: MediaController.Builder(
            context,
            SessionToken(context, ComponentName(context, RadioService::class.java)),
        ).buildAsync().also { futuro = it }
        return f.await()
    }

    fun estado(): Flow<EstadoReproductor> = flow { emitAll(controlador().estadoFlow()) }
    fun posicion(): Flow<Long> = flow { emitAll(controlador().posicionFlow()) }

    suspend fun reproducir(episodios: List<Episodio>, inicio: Int) {
        val c = controlador()
        // Solo mediaId y metadatos: el servicio resuelve la URL en onAddMediaItems
        val items = episodios.map { ep ->
            MediaItem.Builder()
                .setMediaId(ep.id)
                .setMediaMetadata(MediaMetadata.Builder().setTitle(ep.titulo).setArtist(ep.cocinero).build())
                .build()
        }
        c.setMediaItems(items, inicio, /* startPositionMs = */ 0L)
        c.prepare()
        c.play()
    }

    suspend fun alternar() = controlador().run { if (isPlaying) pause() else play() }
    suspend fun siguiente() = controlador().seekToNext()
    suspend fun anterior() = controlador().seekToPrevious()
    suspend fun ir(ms: Long) = controlador().seekTo(ms)
    suspend fun atras15() = controlador().seekBack()
    suspend fun adelante15() = controlador().seekForward()

    fun liberar() {
        futuro?.let { MediaController.releaseFuture(it) }
        futuro = null
    }
}
```

`MediaController.releaseFuture` libera el controlador (y cancela la conexión si aún no terminaba). Como el repositorio es `@Singleton`, se libera cuando ya no lo necesites (por ejemplo, al cerrar sesión).

### 9.2 El ViewModel

```kotlin
data class RadioUi(
    val episodios: List<Episodio> = CatalogoAudio.episodios,
    val reproductor: EstadoReproductor = EstadoReproductor(),
    val posicionMs: Long = 0,
)

@HiltViewModel
class RadioViewModel @Inject constructor(
    private val radio: RadioRepository,
) : ViewModel() {

    val estado: StateFlow<RadioUi> = combine(radio.estado(), radio.posicion()) { rep, pos ->
        RadioUi(reproductor = rep, posicionMs = pos)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), RadioUi())

    fun tocar(indice: Int) = viewModelScope.launch { radio.reproducir(CatalogoAudio.episodios, indice) }
    fun alternar() = viewModelScope.launch { radio.alternar() }
    fun siguiente() = viewModelScope.launch { radio.siguiente() }
    fun anterior() = viewModelScope.launch { radio.anterior() }
    fun ir(ms: Long) = viewModelScope.launch { radio.ir(ms) }
    fun atras15() = viewModelScope.launch { radio.atras15() }
    fun adelante15() = viewModelScope.launch { radio.adelante15() }
}
```

Fíjate: cuando la pantalla deja de verse, `WhileSubscribed` deja de recolectar (y de preguntar la posición cada 500 ms), **pero la música sigue**, porque vive en el servicio.

### 9.3 La pantalla

```kotlin
@Composable
fun RadioScreen(viewModel: RadioViewModel = hiltViewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()

    Scaffold(
        bottomBar = {
            if (estado.reproductor.episodioId != null) {
                MiniReproductor(
                    estado = estado,
                    onAlternar = viewModel::alternar,
                    onIr = viewModel::ir,
                    onAtras15 = viewModel::atras15,
                    onAdelante15 = viewModel::adelante15,
                    onSiguiente = viewModel::siguiente,
                    onAnterior = viewModel::anterior,
                )
            }
        }
    ) { padding ->
        LazyColumn(contentPadding = padding) {
            itemsIndexed(estado.episodios, key = { _, ep -> ep.id }) { i, ep ->
                val esActual = ep.id == estado.reproductor.episodioId
                ListItem(
                    headlineContent = { Text(ep.titulo) },
                    supportingContent = { Text("con ${ep.cocinero}") },
                    leadingContent = {
                        AsyncImage(model = ep.portada, contentDescription = null, modifier = Modifier.size(56.dp).clip(RoundedCornerShape(8.dp)))
                    },
                    trailingContent = {
                        if (esActual && estado.reproductor.sonando) Icon(Icons.Default.GraphicEq, "Sonando")
                    },
                    modifier = Modifier.clickable { viewModel.tocar(i) },
                )
            }
        }
    }
}
```

> `AsyncImage` es de **Coil** (`io.coil-kt.coil3:coil-compose` + `coil-network-okhttp`). Si no lo tienes, usa un icono.

```kotlin
@Composable
private fun MiniReproductor(
    estado: RadioUi,
    onAlternar: () -> Unit,
    onIr: (Long) -> Unit,
    onAtras15: () -> Unit,
    onAdelante15: () -> Unit,
    onSiguiente: () -> Unit,
    onAnterior: () -> Unit,
) {
    val r = estado.reproductor
    var arrastrando by remember { mutableStateOf<Float?>(null) }   // mientras arrastras, no saltes

    Surface(tonalElevation = 3.dp) {
        Column(Modifier.padding(12.dp).navigationBarsPadding()) {
            Text(r.titulo, style = MaterialTheme.typography.titleSmall, maxLines = 1)
            Text(r.cocinero, style = MaterialTheme.typography.bodySmall)

            if (r.duracionMs > 0) {
                Slider(
                    value = arrastrando ?: (estado.posicionMs.toFloat() / r.duracionMs),
                    onValueChange = { arrastrando = it },
                    onValueChangeFinished = {
                        arrastrando?.let { onIr((it * r.duracionMs).toLong()) }
                        arrastrando = null
                    },
                )
                Row {
                    Text(estado.posicionMs.comoTiempo(), style = MaterialTheme.typography.labelSmall)
                    Spacer(Modifier.weight(1f))
                    Text(r.duracionMs.comoTiempo(), style = MaterialTheme.typography.labelSmall)
                }
            }

            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = onAnterior, enabled = r.hayAnterior) { Icon(Icons.Default.SkipPrevious, "Anterior") }
                IconButton(onClick = onAtras15) { Icon(Icons.Default.Replay10, "Atrás 15 segundos") }
                FilledIconButton(onClick = onAlternar, modifier = Modifier.size(56.dp)) {
                    when {
                        r.cargando -> CircularProgressIndicator(Modifier.size(24.dp), strokeWidth = 2.dp)
                        r.sonando -> Icon(Icons.Default.Pause, "Pausar")
                        else -> Icon(Icons.Default.PlayArrow, "Reproducir")
                    }
                }
                IconButton(onClick = onAdelante15) { Icon(Icons.Default.Forward10, "Adelante 15 segundos") }
                IconButton(onClick = onSiguiente, enabled = r.haySiguiente) { Icon(Icons.Default.SkipNext, "Siguiente") }
            }
        }
    }
}

private fun Long.comoTiempo(): String {
    val s = this / 1000
    return "%d:%02d".format(s / 60, s % 60)
}
```

> Los iconos `Replay10`, `Forward10` y `GraphicEq` están en `material-icons-extended`. También puedes usar iconos propios.

> **Atajo:** Media3 1.11 trae en `media3-ui-compose-material3` un `MiniController` ya hecho (título, artista, portada, progreso y play/pausa). Construirlo tú, como aquí, te enseña cómo funciona por dentro.

### 9.4 Probarlo

1. Toca un episodio y sal de la app: sigue sonando y aparece la notificación.
2. Bloquea el teléfono: los controles están en la pantalla de bloqueo.
3. Pausa desde la notificación y vuelve: la pantalla muestra "pausado".
4. Conecta audífonos Bluetooth, dale play y desconéctalos: se pausa.
5. Para ver las sesiones activas desde la terminal:

```bash
adb shell dumpsys media_session
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Que suene con la app cerrada | `MediaSessionService` + `MediaSession` + `ExoPlayer` |
| Que el sistema sepa qué suena | `MediaMetadata` (título, artista, portada) en cada `MediaItem` |
| Pausar con llamadas y audífonos | `setAudioAttributes(…, true)` + `setHandleAudioBecomingNoisy(true)` |
| Cerrar al quitar la app | `pauseAllPlayersAndStopSelf()` en `onTaskRemoved` |
| Resolver la URL de forma segura | `onAddMediaItems` en el `MediaSession.Callback` |
| Declararlo | `<service foregroundServiceType="mediaPlayback">` + permisos `FOREGROUND_SERVICE*` |
| Controlarlo desde la UI | `MediaController.Builder(context, token).buildAsync().await()` |
| Estado para Compose | `callbackFlow` con `Player.Listener.onEvents` |
| Botones ±15 s | `setSeekBackIncrementMs` + `CommandButton` con `COMMAND_SEEK_BACK` / `FORWARD` |
| Botón propio | `SessionCommand` + `onConnect` + `onCustomCommand` |
| Liberar | `MediaController.releaseFuture(futuro)` |
| Ver sesiones activas | `adb shell dumpsys media_session` |

---

## Errores comunes

- **Poner el `ExoPlayer` en el ViewModel** y esperar que siga sonando con la app cerrada: muere con el proceso. Va en un servicio.
- **Olvidar `foregroundServiceType="mediaPlayback"`** o su permiso: en Android 14+ la app se cierra con `MissingForegroundServiceTypeException` o `SecurityException`.
- **Olvidar el `intent-filter`** del servicio: el `MediaController` no lo encuentra y la notificación no aparece.
- **No poner metadatos**: notificación vacía y pantalla de bloqueo sin título.
- **Pasar la URL desde el controlador sin `onAddMediaItems`**: la reproducción falla o no suena nada. El servicio debe resolver el `mediaId`.
- **Usar el `MediaController` desde otro hilo**: `IllegalStateException`. Siempre en el hilo principal.
- **No liberar el controlador ni el reproductor**: fugas de memoria y un servicio que no se cierra.
- **Leer `currentPosition` solo en `onEvents`**: la barra no avanza; la posición no tiene evento. Pregúntala cada medio segundo mientras se ve la pantalla.
- **No probar en un teléfono real** con audífonos y llamadas: el emulador no muestra todos los casos.

---

## Ejercicios

1. **Retomar.** Guarda en DataStore el último `mediaId` y la posición cuando se pausa, y al abrir la app ofrece "Seguir escuchando".
2. **Temporizador.** Añade "Apagar en 15 minutos" que pause la reproducción pasado ese tiempo (pista: `delay` en una corrutina del servicio o del ViewModel).
3. **Velocidad.** Añade botones 1x, 1.25x y 1.5x con `setPlaybackSpeed`.
4. **Favoritos.** Muestra en la lista un corazón en los episodios marcados como favoritos desde la notificación (pista: guarda el conjunto en DataStore desde `onCustomCommand`).
5. **Descargas.** Investiga `DownloadService` de Media3 para escuchar episodios sin internet.
6. **Proyecto.** Prepara el servicio para el siguiente tema: cámbialo a `MediaLibraryService` y crea una lista "Recetas" y otra "Postres".

---

## Fuentes

- [Reproducción en segundo plano con MediaSessionService](https://developer.android.com/media/media3/session/background-playback)
- [Controlar y anunciar la reproducción con MediaSession](https://developer.android.com/media/media3/session/control-playback)
- [Conectarse con MediaController](https://developer.android.com/media/media3/session/connect-to-media-app)
- [Servir contenido con MediaLibraryService](https://developer.android.com/media/media3/session/serve-content)
- [Novedades de Media3 1.11](https://developer.android.com/blog/posts/media3-1-11-whats-new)
- [Notas de versión de Media3](https://developer.android.com/jetpack/androidx/releases/media3)
- [Tipos de servicio en primer plano: mediaPlayback](https://developer.android.com/develop/background-work/services/fgs/service-types#media)
- [SuspendToFutureAdapter](https://developer.android.com/reference/kotlin/androidx/concurrent/futures/SuspendToFutureAdapter)
