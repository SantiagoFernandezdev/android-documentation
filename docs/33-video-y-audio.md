# Grabar video y audio, y guardarlos

> Segunda parte de la cámara. Aquí aprendemos a **grabar video** con CameraX (con o sin sonido, pausar, reanudar, ver el tiempo), a **grabar audio** con el micrófono (`MediaRecorder`), a **reproducir** lo grabado y, sobre todo, **dónde guardar cada archivo**: en la carpeta privada de la app, en la Galería (*Movies*), en *Music/Recordings* o donde el usuario elija.
> Al final juntamos todo en un **recetario en video** de TatisNelaExcercise: grabar el paso a paso de una receta, añadir notas de voz y verlas en una lista, con MVVM y Hilt.
> Antes de este tema conviene haber visto [Cámara con CameraX: fotos](32-camarax-fotos.md) y [Almacenamiento](24-almacenamiento.md). Siguiente: [Escáner de códigos y documentos](66-escaner-codigos-documentos.md).

| Pieza | De dónde viene |
|---|---|
| `Recorder`, `VideoCapture`, `QualitySelector` | `androidx.camera:camera-video` 1.7.0 |
| `MediaRecorder`, `MediaPlayer` | Android (sin dependencias) |
| `ExoPlayer`, `PlayerSurface` | `androidx.media3:media3-exoplayer` y `media3-ui-compose` 1.11.1 |
| `MediaStore` | Android (ver [Almacenamiento](24-almacenamiento.md)) |

---

## 1. La idea: grabar = un "grabador" + un destino

Grabar cualquier cosa tiene siempre las mismas tres preguntas:

1. **¿Qué grabo?** Video (cámara + micrófono) o solo audio (micrófono).
2. **¿Con qué?** CameraX `Recorder` para video; `MediaRecorder` para audio.
3. **¿Dónde lo guardo?** Esta es la que más dudas da:

| Destino | Lo ve la Galería / Archivos | Se borra al desinstalar | Permiso para escribir | Para |
|---|---|---|---|---|
| `filesDir` (privado) | No | Sí | Ninguno | Notas de voz de la app, archivos temporales |
| `getExternalFilesDir(...)` | No (solo con un PC) | Sí | Ninguno | Archivos grandes de la app |
| `MediaStore` → *Movies/TuApp* | **Sí** | **No** | Ninguno (Android 10+) | Videos que el usuario quiere conservar |
| `MediaStore` → *Music/Recordings* | **Sí** | **No** | Ninguno (Android 10+) | Grabaciones de audio para el usuario |
| Donde elija el usuario (SAF) | Sí | No | Ninguno | "Guardar como…" |

> **Regla práctica:** graba en la carpeta privada; si el usuario pulsa "Guardar en la Galería", copia a `MediaStore`. Así no llenas la Galería de pruebas.

Permisos para grabar:

```xml
<uses-permission android:name="android.permission.CAMERA" />
<uses-permission android:name="android.permission.RECORD_AUDIO" />

<!-- Solo para guardar en la Galería en Android 9 o menos -->
<uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="28" />
```

---

## 2. Grabar video con CameraX

### 2.1 Dependencia

```toml
androidx-camera-video = { group = "androidx.camera", name = "camera-video", version.ref = "camerax" }
```

```kotlin
implementation(libs.androidx.camera.video)
```

### 2.2 El `Recorder` y el caso de uso `VideoCapture`

```kotlin
val recorder = Recorder.Builder()
    .setQualitySelector(
        QualitySelector.from(
            Quality.FHD,                                            // 1080p
            FallbackStrategy.lowerQualityOrHigherThan(Quality.SD)   // si no hay, la más cercana
        )
    )
    .build()

val videoCapture: VideoCapture<Recorder> = VideoCapture.withOutput(recorder)

provider.bindToLifecycle(lifecycleOwner, CameraSelector.DEFAULT_BACK_CAMERA, preview, videoCapture)
```

| Calidad | Resolución |
|---|---|
| `Quality.SD` | 480p |
| `Quality.HD` | 720p |
| `Quality.FHD` | 1080p |
| `Quality.UHD` | 4K |

> Puedes enganchar `Preview` + `ImageCapture` + `VideoCapture` a la vez en la mayoría de teléfonos, pero no en todos. Si falla, haz que el usuario elija modo "Foto" o "Video" y engancha solo uno.

### 2.3 Empezar a grabar

```kotlin
@SuppressLint("MissingPermission")   // RECORD_AUDIO comprobado antes
fun empezar(context: Context, salida: FileOutputOptions, conAudio: Boolean): Recording {
    val pendiente = recorder.prepareRecording(context, salida)
        .let { if (conAudio) it.withAudioEnabled() else it }

    return pendiente.start(ContextCompat.getMainExecutor(context)) { evento: VideoRecordEvent ->
        when (evento) {
            is VideoRecordEvent.Start -> { /* empezó */ }
            is VideoRecordEvent.Status -> {
                val segundos = evento.recordingStats.recordedDurationNanos / 1_000_000_000
                val bytes = evento.recordingStats.numBytesRecorded
            }
            is VideoRecordEvent.Pause -> { }
            is VideoRecordEvent.Resume -> { }
            is VideoRecordEvent.Finalize -> {
                if (evento.hasError()) {
                    Log.e("Video", "Error ${evento.error}", evento.cause)
                } else {
                    val uri = evento.outputResults.outputUri       // ¡aquí está el video!
                }
            }
        }
    }
}
```

`start` devuelve un `Recording`, que es el "mando a distancia":

```kotlin
grabacion.pause()
grabacion.resume()
grabacion.mute(true)        // silenciar el micrófono sin parar
grabacion.stop()            // termina y llega VideoRecordEvent.Finalize
```

### 2.4 Elegir el destino

```kotlin
// a) Carpeta privada de la app
val archivo = File(context.filesDir, "videos/receta_${System.currentTimeMillis()}.mp4")
    .apply { parentFile?.mkdirs() }
val privado = FileOutputOptions.Builder(archivo).build()

// b) Directamente en la Galería: Movies/TatisNela
val datos = ContentValues().apply {
    put(MediaStore.Video.Media.DISPLAY_NAME, "receta_${System.currentTimeMillis()}")
    put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
        put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/TatisNela")
    }
}
val galeria = MediaStoreOutputOptions.Builder(
    context.contentResolver, MediaStore.Video.Media.EXTERNAL_CONTENT_URI
).setContentValues(datos).build()

// Límite opcional de duración o tamaño
val corto = FileOutputOptions.Builder(archivo)
    .setDurationLimitMillis(60_000)          // máximo un minuto
    .setFileSizeLimit(50L * 1024 * 1024)     // o 50 MB
    .build()
```

Cuando se alcanza el límite, la grabación se para sola y `Finalize` llega con `ERROR_DURATION_LIMIT_REACHED` o `ERROR_FILE_SIZE_LIMIT_REACHED` (el archivo **sí** se guarda).

### 2.5 Seguir grabando al girar la pantalla

Si el usuario gira el teléfono, la `Activity` se recrea. Si el `Recording` vive en el **ViewModel**, sobrevive. Lo que se recrea es el enganche de la cámara: como el ViewModel guarda el mismo `VideoCapture`, CameraX sigue grabando en el mismo archivo.

> Para que la grabación **continúe aunque cambies de cámara** (frontal ↔ trasera), usa `PendingRecording.asPersistentRecording()` antes de `start`.

---

## 3. Grabar solo audio: `MediaRecorder`

### 3.1 Grabar

```kotlin
class Grabadora(private val context: Context) {

    private var recorder: MediaRecorder? = null
    var archivoActual: File? = null
        private set

    fun empezar(): File {
        val archivo = File(context.filesDir, "notas/nota_${System.currentTimeMillis()}.m4a")
            .apply { parentFile?.mkdirs() }

        recorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(context)
                    else @Suppress("DEPRECATION") MediaRecorder()).apply {
            setAudioSource(MediaRecorder.AudioSource.MIC)
            setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)     // contenedor .m4a
            setAudioEncoder(MediaRecorder.AudioEncoder.AAC)        // buena calidad, poco peso
            setAudioEncodingBitRate(128_000)
            setAudioSamplingRate(44_100)
            setOutputFile(archivo)
            prepare()
            start()
        }
        archivoActual = archivo
        return archivo
    }

    fun pausar() = recorder?.pause()      // Android 7+
    fun reanudar() = recorder?.resume()

    /** Volumen actual 0..1, para dibujar una barra. Llámalo cada 100 ms. */
    fun volumen(): Float = (recorder?.maxAmplitude ?: 0) / 32_767f

    fun parar(): File? {
        runCatching { recorder?.stop() }      // stop() lanza si se grabó menos de ~1 s
        recorder?.release()
        recorder = null
        return archivoActual
    }
}
```

El **orden** de las llamadas importa: fuente → formato → codificador → archivo → `prepare` → `start`. Si lo cambias, `IllegalStateException`.

| Formato | Extensión | Para |
|---|---|---|
| `MPEG_4` + `AAC` | `.m4a` | Lo normal: notas de voz, música |
| `OGG` + `OPUS` (Android 10+) | `.ogg` | Muy ligero, ideal para voz |
| `THREE_GPP` + `AMR_NB` | `.3gp` | Muy antiguo; evítalo |

### 3.2 Reproducir audio: `MediaPlayer`

Para algo sencillo, `MediaPlayer` basta:

```kotlin
class Reproductor {
    private var player: MediaPlayer? = null

    fun reproducir(archivo: File, alTerminar: () -> Unit) {
        parar()
        player = MediaPlayer().apply {
            setDataSource(archivo.absolutePath)
            setOnCompletionListener { alTerminar(); parar() }
            prepare()
            start()
        }
    }

    fun parar() {
        player?.release()
        player = null
    }
}
```

> Si vas a hacer un reproductor "de verdad" (lista de canciones, seguir sonando con la app cerrada, controles en la pantalla de bloqueo), usa **Media3 ExoPlayer** con un `MediaSessionService` (lo vemos en [Música en segundo plano con Media3](63-media3-segundo-plano.md)). Para notas de voz, `MediaPlayer` es suficiente.

### 3.3 Grabar con la pantalla apagada

Mientras tu `Activity` está visible, puedes grabar sin más. Si el usuario **sale de la app** o apaga la pantalla, Android te quita el micrófono. Para seguir grabando necesitas un **servicio en primer plano** de tipo `microphone`:

```xml
<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />

<service
    android:name=".grabadora.GrabadoraService"
    android:exported="false"
    android:foregroundServiceType="microphone" />
```

El servicio se arranca **mientras la app está visible** (al pulsar "Grabar") y dentro llama a `ServiceCompat.startForeground(..., ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)`. El patrón completo está en [Alarmas y segundo plano](29-alarmas-segundo-plano.md).

---

## 4. Guardar en la Galería o en "Grabaciones"

### 4.1 Copiar un archivo privado a `MediaStore`

```kotlin
enum class TipoMedia(val coleccion: Uri, val carpeta: String, val mime: String) {
    VIDEO(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, "Movies/TatisNela", "video/mp4"),
    AUDIO(
        MediaStore.Audio.Media.EXTERNAL_CONTENT_URI,
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) "Recordings/TatisNela" else "Music/TatisNela",
        "audio/mp4"
    )
}

suspend fun Context.copiarAMediaStore(origen: File, tipo: TipoMedia): Uri? = withContext(Dispatchers.IO) {
    val datos = ContentValues().apply {
        put(MediaStore.MediaColumns.DISPLAY_NAME, origen.name)
        put(MediaStore.MediaColumns.MIME_TYPE, tipo.mime)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            put(MediaStore.MediaColumns.RELATIVE_PATH, tipo.carpeta)
            put(MediaStore.MediaColumns.IS_PENDING, 1)       // "todavía escribiendo"
        }
    }
    val resolver = contentResolver
    val uri = resolver.insert(tipo.coleccion, datos) ?: return@withContext null

    try {
        resolver.openOutputStream(uri)?.use { salida ->
            origen.inputStream().use { it.copyTo(salida) }
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            resolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
        }
        uri
    } catch (e: IOException) {
        resolver.delete(uri, null, null)                    // no dejar un archivo a medias
        null
    }
}
```

| Pieza | Para qué |
|---|---|
| `RELATIVE_PATH` | La carpeta visible: *Movies/TatisNela*, *Recordings/TatisNela* |
| `IS_PENDING = 1` | Mientras copias, otras apps no lo ven |
| `IS_PENDING = 0` | Listo, ya aparece en la Galería |

> `Environment.DIRECTORY_RECORDINGS` ("Recordings") existe desde **Android 12**. En versiones anteriores, usa "Music".

### 4.2 Que el usuario elija dónde (SAF)

Para "Exportar…", usa `CreateDocument`. El usuario elige carpeta y nombre (incluso Google Drive):

```kotlin
val exportar = rememberLauncherForActivityResult(
    ActivityResultContracts.CreateDocument("audio/mp4")
) { destino: Uri? ->
    destino ?: return@rememberLauncherForActivityResult
    scope.launch(Dispatchers.IO) {
        context.contentResolver.openOutputStream(destino)?.use { salida ->
            archivo.inputStream().use { it.copyTo(salida) }
        }
    }
}

Button(onClick = { exportar.launch(archivo.name) }) { Text("Exportar…") }
```

### 4.3 Compartir

```kotlin
fun Context.compartir(archivo: File, mime: String) {
    val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", archivo)
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = mime
        putExtra(Intent.EXTRA_STREAM, uri)
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    startActivity(Intent.createChooser(intent, "Compartir"))
}
```

El `FileProvider` necesita la ruta en `res/xml/rutas_archivos.xml`:

```xml
<paths>
    <files-path name="fotos" path="fotos/" />
    <files-path name="videos" path="videos/" />
    <files-path name="notas" path="notas/" />
</paths>
```

---

## 5. Reproducir video en Compose (Media3)

```toml
[versions]
media3 = "1.11.1"

[libraries]
androidx-media3-exoplayer = { group = "androidx.media3", name = "media3-exoplayer", version.ref = "media3" }
androidx-media3-ui-compose = { group = "androidx.media3", name = "media3-ui-compose", version.ref = "media3" }
```

```kotlin
@Composable
fun ReproductorVideo(uri: Uri, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val player = remember {
        ExoPlayer.Builder(context).build().apply {
            setMediaItem(MediaItem.fromUri(uri))
            prepare()
        }
    }
    DisposableEffect(player) { onDispose { player.release() } }   // ¡liberar!

    var reproduciendo by remember { mutableStateOf(false) }

    Box(modifier.aspectRatio(16f / 9f).background(Color.Black)) {
        PlayerSurface(player = player, modifier = Modifier.fillMaxSize())
        IconButton(
            onClick = {
                if (player.isPlaying) player.pause() else player.play()
                reproduciendo = !reproduciendo
            },
            modifier = Modifier.align(Alignment.Center)
        ) {
            Icon(
                if (reproduciendo) Icons.Default.Pause else Icons.Default.PlayArrow,
                contentDescription = if (reproduciendo) "Pausar" else "Reproducir",
                tint = Color.White, modifier = Modifier.size(56.dp)
            )
        }
    }
}
```

> Las piezas de Compose de Media3 todavía están marcadas como **inestables** (pueden cambiar). Si Android Studio te pide `@OptIn(UnstableApi::class)`, añádelo. La alternativa estable es `PlayerView` dentro de un `AndroidView`.

---

## 6. Proyecto: recetario en video (MVVM + Hilt)

Lo que hace:

- **Pestaña Video:** vista previa, botón grabar/parar, pausa, cronómetro en rojo y límite de 3 minutos. El video se guarda en *Movies/TatisNela*.
- **Pestaña Notas de voz:** botón mantener para grabar, barra de volumen en vivo, lista de notas con reproducir, guardar en *Grabaciones*, compartir y borrar.

```
data/media/
├── NotasRepository.kt
└── VideosRepository.kt
presentation/recetas/
├── GrabarVideoViewModel.kt
├── GrabarVideoScreen.kt
├── NotasVozViewModel.kt
└── NotasVozScreen.kt
```

### `data/media/NotasRepository.kt`

```kotlin
data class NotaVoz(val archivo: File, val fecha: Long, val duracionMs: Long)

@Singleton
class NotasRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val carpeta = File(context.filesDir, "notas").apply { mkdirs() }
    private val _notas = MutableStateFlow(leer())
    val notas: StateFlow<List<NotaVoz>> = _notas

    private fun leer(): List<NotaVoz> =
        carpeta.listFiles { f -> f.extension == "m4a" }.orEmpty()
            .map { NotaVoz(it, it.lastModified(), duracion(it)) }
            .sortedByDescending { it.fecha }

    private fun duracion(f: File): Long = runCatching {
        MediaMetadataRetriever().use { r ->
            r.setDataSource(f.absolutePath)
            r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)?.toLong() ?: 0L
        }
    }.getOrDefault(0L)

    fun recargar() { _notas.value = leer() }

    fun borrar(n: NotaVoz) { n.archivo.delete(); recargar() }

    suspend fun guardarEnGrabaciones(n: NotaVoz): Boolean =
        context.copiarAMediaStore(n.archivo, TipoMedia.AUDIO) != null
}
```

### `presentation/recetas/NotasVozViewModel.kt`

```kotlin
data class NotasVozUiState(
    val notas: List<NotaVoz> = emptyList(),
    val grabando: Boolean = false,
    val volumen: Float = 0f,
    val segundos: Int = 0,
    val sonando: File? = null,
    val mensaje: String? = null
)

@HiltViewModel
class NotasVozViewModel @Inject constructor(
    @ApplicationContext context: Context,
    private val repo: NotasRepository
) : ViewModel() {

    private val grabadora = Grabadora(context)
    private val reproductor = Reproductor()
    private val local = MutableStateFlow(NotasVozUiState())
    private var medidor: Job? = null

    val ui: StateFlow<NotasVozUiState> = combine(repo.notas, local) { notas, s -> s.copy(notas = notas) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), NotasVozUiState())

    fun empezar() {
        if (local.value.grabando) return
        reproductor.parar()
        runCatching { grabadora.empezar() }.onFailure {
            local.update { s -> s.copy(mensaje = "No se pudo usar el micrófono") }
            return
        }
        local.update { it.copy(grabando = true, segundos = 0, sonando = null) }
        medidor = viewModelScope.launch {
            var ticks = 0
            while (isActive) {
                delay(100)
                ticks++
                local.update { it.copy(volumen = grabadora.volumen(), segundos = ticks / 10) }
            }
        }
    }

    fun parar() {
        if (!local.value.grabando) return
        medidor?.cancel()
        grabadora.parar()
        local.update { it.copy(grabando = false, volumen = 0f) }
        repo.recargar()
    }

    fun reproducir(n: NotaVoz) {
        if (local.value.sonando == n.archivo) {
            reproductor.parar(); local.update { it.copy(sonando = null) }; return
        }
        reproductor.reproducir(n.archivo) { local.update { it.copy(sonando = null) } }
        local.update { it.copy(sonando = n.archivo) }
    }

    fun borrar(n: NotaVoz) = repo.borrar(n)

    fun guardarEnGrabaciones(n: NotaVoz) = viewModelScope.launch {
        val ok = repo.guardarEnGrabaciones(n)
        local.update { it.copy(mensaje = if (ok) "Guardada en Grabaciones/TatisNela" else "No se pudo guardar") }
    }

    fun mensajeMostrado() = local.update { it.copy(mensaje = null) }

    override fun onCleared() {
        grabadora.parar()
        reproductor.parar()
    }
}
```

### `presentation/recetas/NotasVozScreen.kt`

```kotlin
@Composable
fun NotasVozScreen(viewModel: NotasVozViewModel = hiltViewModel()) {
    PedirPermisos(
        SolicitudPermiso(listOf(Manifest.permission.RECORD_AUDIO), "Micrófono", "Para grabar notas de voz de tus recetas.")
    ) {
        val ui by viewModel.ui.collectAsStateWithLifecycle()
        val context = LocalContext.current
        val snackbar = remember { SnackbarHostState() }

        LaunchedEffect(ui.mensaje) { ui.mensaje?.let { snackbar.showSnackbar(it); viewModel.mensajeMostrado() } }

        Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
            Column(Modifier.fillMaxSize().padding(padding).padding(16.dp)) {

                // Botón: mantener pulsado para grabar
                Box(
                    Modifier.align(Alignment.CenterHorizontally).size(96.dp).clip(CircleShape)
                        .background(if (ui.grabando) Color(0xFFE53935) else MaterialTheme.colorScheme.primary)
                        .pointerInput(Unit) {
                            detectTapGestures(onPress = {
                                viewModel.empezar()
                                tryAwaitRelease()          // espera a que suelte el dedo
                                viewModel.parar()
                            })
                        },
                    contentAlignment = Alignment.Center
                ) { Icon(Icons.Default.Mic, "Mantén para grabar", tint = Color.White, modifier = Modifier.size(40.dp)) }

                if (ui.grabando) {
                    Text("● %d:%02d".format(ui.segundos / 60, ui.segundos % 60),
                        color = Color(0xFFE53935), modifier = Modifier.align(Alignment.CenterHorizontally).padding(8.dp))
                    LinearProgressIndicator(progress = { ui.volumen }, modifier = Modifier.fillMaxWidth())
                } else {
                    Text("Mantén pulsado para grabar", Modifier.align(Alignment.CenterHorizontally).padding(8.dp))
                }

                HorizontalDivider(Modifier.padding(vertical = 12.dp))

                LazyColumn {
                    items(ui.notas, key = { it.archivo.path }) { n ->
                        val seg = n.duracionMs / 1000
                        ListItem(
                            leadingContent = {
                                IconButton(onClick = { viewModel.reproducir(n) }) {
                                    Icon(if (ui.sonando == n.archivo) Icons.Default.Stop else Icons.Default.PlayArrow, "Reproducir")
                                }
                            },
                            headlineContent = { Text(SimpleDateFormat("d MMM, HH:mm", Locale("es")).format(Date(n.fecha))) },
                            supportingContent = { Text("%d:%02d".format(seg / 60, seg % 60)) },
                            trailingContent = {
                                Row {
                                    IconButton(onClick = { viewModel.guardarEnGrabaciones(n) }) { Icon(Icons.Default.SaveAlt, "Guardar") }
                                    IconButton(onClick = { context.compartir(n.archivo, "audio/mp4") }) { Icon(Icons.Default.Share, "Compartir") }
                                    IconButton(onClick = { viewModel.borrar(n) }) { Icon(Icons.Default.Delete, "Borrar") }
                                }
                            }
                        )
                    }
                }
            }
        }
    }
}
```

### `presentation/recetas/GrabarVideoViewModel.kt`

```kotlin
data class GrabarVideoUiState(
    val surfaceRequest: SurfaceRequest? = null,
    val grabando: Boolean = false,
    val pausado: Boolean = false,
    val segundos: Long = 0,
    val ultimoVideo: Uri? = null,
    val mensaje: String? = null
)

@HiltViewModel
class GrabarVideoViewModel @Inject constructor(
    @ApplicationContext private val context: Context
) : ViewModel() {

    private val _ui = MutableStateFlow(GrabarVideoUiState())
    val ui: StateFlow<GrabarVideoUiState> = _ui.asStateFlow()

    private val preview = Preview.Builder().build().apply {
        setSurfaceProvider { r -> _ui.update { it.copy(surfaceRequest = r) } }
    }
    private val recorder = Recorder.Builder()
        .setQualitySelector(QualitySelector.from(Quality.HD, FallbackStrategy.lowerQualityOrHigherThan(Quality.SD)))
        .build()
    private val videoCapture = VideoCapture.withOutput(recorder)
    private var grabacion: Recording? = null

    suspend fun usarCamara(owner: LifecycleOwner) {
        val provider = ProcessCameraProvider.awaitInstance(context)
        provider.unbindAll()
        provider.bindToLifecycle(owner, CameraSelector.DEFAULT_BACK_CAMERA, preview, videoCapture)
        try { awaitCancellation() } finally {
            if (grabacion == null) provider.unbindAll()     // si está grabando, no cortar al girar
        }
    }

    @SuppressLint("MissingPermission")
    fun grabarOParar() {
        grabacion?.let { it.stop(); grabacion = null; return }

        val datos = ContentValues().apply {
            put(MediaStore.Video.Media.DISPLAY_NAME, "receta_${System.currentTimeMillis()}")
            put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/TatisNela")
        }
        val salida = MediaStoreOutputOptions.Builder(context.contentResolver, MediaStore.Video.Media.EXTERNAL_CONTENT_URI)
            .setContentValues(datos)
            .setDurationLimitMillis(3 * 60_000)
            .build()

        val conAudio = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
            PackageManager.PERMISSION_GRANTED

        grabacion = recorder.prepareRecording(context, salida)
            .apply { if (conAudio) withAudioEnabled() }
            .start(ContextCompat.getMainExecutor(context)) { e -> alEvento(e) }
    }

    fun pausarOReanudar() {
        val g = grabacion ?: return
        if (_ui.value.pausado) g.resume() else g.pause()
    }

    private fun alEvento(e: VideoRecordEvent) {
        when (e) {
            is VideoRecordEvent.Start -> _ui.update { it.copy(grabando = true, pausado = false, segundos = 0) }
            is VideoRecordEvent.Pause -> _ui.update { it.copy(pausado = true) }
            is VideoRecordEvent.Resume -> _ui.update { it.copy(pausado = false) }
            is VideoRecordEvent.Status -> _ui.update {
                it.copy(segundos = e.recordingStats.recordedDurationNanos / 1_000_000_000)
            }
            is VideoRecordEvent.Finalize -> {
                grabacion = null
                val ok = !e.hasError() || e.error == VideoRecordEvent.Finalize.ERROR_DURATION_LIMIT_REACHED
                _ui.update {
                    it.copy(
                        grabando = false, pausado = false,
                        ultimoVideo = if (ok) e.outputResults.outputUri else it.ultimoVideo,
                        mensaje = if (ok) "Video guardado en Movies/TatisNela" else "Error al grabar (${e.error})"
                    )
                }
            }
        }
    }

    fun mensajeMostrado() = _ui.update { it.copy(mensaje = null) }

    override fun onCleared() { grabacion?.stop() }
}
```

### `presentation/recetas/GrabarVideoScreen.kt`

```kotlin
@Composable
fun GrabarVideoScreen(viewModel: GrabarVideoViewModel = hiltViewModel()) {
    PedirPermisos(
        SolicitudPermiso(
            listOf(Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO),
            "Cámara y micrófono", "Para grabar el paso a paso de tus recetas."
        )
    ) {
        val ui by viewModel.ui.collectAsStateWithLifecycle()
        val owner = LocalLifecycleOwner.current
        var verVideo by remember { mutableStateOf(false) }

        LaunchedEffect(owner) { viewModel.usarCamara(owner) }

        Box(Modifier.fillMaxSize().background(Color.Black)) {
            ui.surfaceRequest?.let { CameraXViewfinder(it, Modifier.fillMaxSize()) }

            if (ui.grabando) {
                Text(
                    "● %d:%02d".format(ui.segundos / 60, ui.segundos % 60),
                    color = Color.White,
                    modifier = Modifier.align(Alignment.TopCenter).padding(16.dp)
                        .background(Color(0xFFE53935), RoundedCornerShape(50)).padding(horizontal = 12.dp, vertical = 4.dp)
                )
            }

            Row(
                Modifier.align(Alignment.BottomCenter).padding(32.dp),
                horizontalArrangement = Arrangement.spacedBy(32.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                if (ui.grabando) {
                    IconButton(onClick = viewModel::pausarOReanudar) {
                        Icon(if (ui.pausado) Icons.Default.PlayArrow else Icons.Default.Pause, "Pausar", tint = Color.White)
                    }
                }
                Box(
                    Modifier.size(76.dp).clip(CircleShape).border(4.dp, Color.White, CircleShape)
                        .padding(8.dp).clip(if (ui.grabando) RoundedCornerShape(8.dp) else CircleShape)
                        .background(Color(0xFFE53935)).clickable(onClick = viewModel::grabarOParar)
                        .semantics { contentDescription = if (ui.grabando) "Parar" else "Grabar"; role = Role.Button }
                )
                if (!ui.grabando && ui.ultimoVideo != null) {
                    IconButton(onClick = { verVideo = true }) { Icon(Icons.Default.VideoLibrary, "Ver último", tint = Color.White) }
                }
            }
        }

        if (verVideo && ui.ultimoVideo != null) {
            Dialog(onDismissRequest = { verVideo = false }) {
                ReproductorVideo(ui.ultimoVideo!!, Modifier.fillMaxWidth())
            }
        }
    }
}
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Grabar video | `Recorder` + `VideoCapture.withOutput(recorder)` + `bindToLifecycle` |
| Con sonido | `prepareRecording(...).withAudioEnabled()` + `RECORD_AUDIO` |
| Pausar / parar | `recording.pause()` / `resume()` / `stop()` |
| Saber el tiempo | `VideoRecordEvent.Status.recordingStats.recordedDurationNanos` |
| Video en la Galería | `MediaStoreOutputOptions` + `RELATIVE_PATH = "Movies/MiApp"` |
| Video privado | `FileOutputOptions.Builder(File(filesDir, ...))` |
| Grabar audio | `MediaRecorder`: fuente → formato → codificador → archivo → `prepare` → `start` |
| Volumen en vivo | `mediaRecorder.maxAmplitude` cada 100 ms |
| Reproducir audio | `MediaPlayer` |
| Reproducir video | Media3 `ExoPlayer` + `PlayerSurface` |
| Copiar a la Galería | `contentResolver.insert` + `IS_PENDING` + `openOutputStream` |
| Grabaciones (Android 12+) | `RELATIVE_PATH = "Recordings/MiApp"` |
| "Guardar como…" | `ActivityResultContracts.CreateDocument(mime)` |
| Compartir | `FileProvider` + `Intent.ACTION_SEND` |
| Grabar con la app cerrada | Servicio en primer plano tipo `microphone` |

---

## Errores comunes

- **Video sin sonido**: olvidaste `withAudioEnabled()` o no tienes `RECORD_AUDIO` (CameraX lanza `SecurityException` si llamas a `withAudioEnabled` sin permiso).
- **`MediaRecorder` en orden incorrecto**: `IllegalStateException`. Respeta fuente → formato → codificador → archivo → `prepare` → `start`.
- **`stop()` justo después de `start()`**: lanza `RuntimeException` si no se grabó nada. Envuélvelo en `runCatching`.
- **No liberar** `MediaRecorder`, `MediaPlayer` o `ExoPlayer`: el micrófono queda ocupado y otras apps no pueden usarlo. Llama a `release()`.
- **Guardar en `filesDir` y buscarlo en la Galería**: no aparece; es privado. Copia a `MediaStore`.
- **Dejar `IS_PENDING = 1`**: el archivo nunca aparece en la Galería.
- **Pedir `WRITE_EXTERNAL_STORAGE` en Android 10+**: no sirve ni hace falta. Ponle `maxSdkVersion="28"`.
- **Grabar audio con la app en segundo plano sin servicio**: Android graba silencio.
- **Enganchar Preview + ImageCapture + VideoCapture en un teléfono que no lo soporta**: `IllegalArgumentException`. Ofrece modos separados.

---

## Ejercicios

1. **Calidad.** Añade un menú con SD / HD / FHD y vuelve a crear el `Recorder` con la elegida. Muestra el tamaño del archivo al terminar.
2. **Videos de la app.** Lista los videos de *Movies/TatisNela* (consulta `MediaStore.Video` como en el tema de fotos) con su miniatura (`contentResolver.loadThumbnail`, Android 10+).
3. **Nota en el plato.** Añade a la entidad `Plato` de Room un campo `notaVoz: String?` con la ruta del archivo y un botón para escucharla en el detalle.
4. **Forma de onda.** Guarda los volúmenes en una lista mientras grabas y dibújalos como barras con `Canvas`.
5. **Grabadora con pantalla apagada.** Mueve `Grabadora` a un `GrabadoraService` de tipo `microphone` con una notificación que muestre el tiempo y un botón "Parar".

---

## Fuentes

- [CameraX: grabar video](https://developer.android.com/media/camera/camerax/video-capture)
- [Notas de versión de CameraX](https://developer.android.com/jetpack/androidx/releases/camerax)
- [`MediaRecorder`: grabar audio](https://developer.android.com/media/platform/mediarecorder)
- [Formatos multimedia compatibles](https://developer.android.com/media/platform/supported-formats)
- [`MediaPlayer`](https://developer.android.com/media/platform/mediaplayer)
- [Media3 ExoPlayer](https://developer.android.com/media/media3/exoplayer)
- [Media3 con Compose](https://developer.android.com/media/media3/ui/compose)
- [Notas de versión de Media3](https://developer.android.com/jetpack/androidx/releases/media3)
- [Acceder a archivos multimedia (MediaStore)](https://developer.android.com/training/data-storage/shared/media)
- [Servicios en primer plano: tipo micrófono](https://developer.android.com/develop/background-work/services/fgs/service-types#microphone)
