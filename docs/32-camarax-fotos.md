# Cámara con CameraX: fotos

> Cómo usar la cámara desde tu app. Empezamos por lo más fácil (pedirle una foto a la app de cámara del teléfono) y pasamos a **CameraX**, la librería de Jetpack para tener la cámara **dentro** de tu pantalla de Compose: vista previa, cambiar de cámara, flash, zoom, enfocar tocando y analizar cada fotograma.
> Al final hacemos la **cámara de los platos** de TatisNelaExcercise con MVVM y Hilt: tomar la foto, guardarla en la Galería (carpeta *Pictures/TatisNela*) y verla en una cuadrícula.
> El video y el audio están en el siguiente tema: [Grabar video y audio](33-video-y-audio.md).

| Pieza | De dónde viene |
|---|---|
| `ActivityResultContracts.TakePicture` | `androidx.activity:activity-compose` (ya la tienes) |
| `FileProvider` | `androidx.core` (ya la tienes) |
| `ProcessCameraProvider`, `Preview`, `ImageCapture`, `ImageAnalysis` | `androidx.camera:camera-core`, `camera-camera2`, `camera-lifecycle` 1.7.0 |
| `CameraXViewfinder` (vista previa en Compose) | `androidx.camera:camera-compose` 1.7.0 |
| Guardar en la Galería | `MediaStore` (ver [Almacenamiento](24-almacenamiento.md)) |

---

## 1. La idea: dos caminos

| | Pedírsela a la app de cámara | CameraX |
|---|---|---|
| Cómo se ve | Se abre la cámara del teléfono; al terminar vuelves a tu app | La cámara está **dentro** de tu pantalla |
| Código | 15 líneas | Bastante más |
| Permiso `CAMERA` | **No hace falta** (si no lo declaras) | Sí |
| Control | Ninguno: lo que haga esa app | Total: botones, filtros, zoom, analizar fotogramas |
| Cuándo | "Adjuntar una foto" y listo | Escanear códigos, cámara con tu diseño, varias fotos seguidas |

> Ojo: si **declaras** `CAMERA` en el manifest (porque usas CameraX en otra pantalla), entonces también tienes que **concederlo** para usar `TakePicture`. Si no, `SecurityException`.

---

## 2. Camino fácil: `TakePicture`

La app de cámara necesita **dónde guardar** la foto. Le damos un `Uri` de un archivo de nuestra app, compartido con un `FileProvider`.

### 2.1 El `FileProvider`

```xml
<!-- AndroidManifest.xml, dentro de <application> -->
<provider
    android:name="androidx.core.content.FileProvider"
    android:authorities="${applicationId}.fileprovider"
    android:exported="false"
    android:grantUriPermissions="true">
    <meta-data
        android:name="android.support.FILE_PROVIDER_PATHS"
        android:resource="@xml/rutas_archivos" />
</provider>
```

```xml
<!-- res/xml/rutas_archivos.xml -->
<paths>
    <files-path name="fotos" path="fotos/" />
    <cache-path name="temporales" path="." />
</paths>
```

### 2.2 Tomar la foto

```kotlin
fun Context.nuevoUriFoto(): Uri {
    val carpeta = File(filesDir, "fotos").apply { mkdirs() }
    val archivo = File(carpeta, "plato_${System.currentTimeMillis()}.jpg")
    return FileProvider.getUriForFile(this, "$packageName.fileprovider", archivo)
}

@Composable
fun FotoRapida() {
    val context = LocalContext.current
    var uriPendiente by rememberSaveable { mutableStateOf<Uri?>(null) }
    var foto by rememberSaveable { mutableStateOf<Uri?>(null) }

    val tomarFoto = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        if (ok) foto = uriPendiente
    }

    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Button(onClick = {
            val uri = context.nuevoUriFoto()
            uriPendiente = uri
            tomarFoto.launch(uri)
        }) { Text("Tomar foto") }

        foto?.let {
            AsyncImage(                       // Coil
                model = it, contentDescription = "Foto del plato",
                modifier = Modifier.size(240.dp).clip(RoundedCornerShape(16.dp)),
                contentScale = ContentScale.Crop
            )
        }
    }
}
```

> `rememberSaveable` es importante: mientras está abierta la cámara, Android puede **destruir tu Activity** para liberar memoria. Al volver, el `Uri` pendiente sigue ahí.

Para **video** existe `ActivityResultContracts.CaptureVideo()`, que funciona igual.

---

## 3. CameraX: las piezas

CameraX funciona con **casos de uso** (*use cases*). Eliges los que necesitas y los "enganchas" a la cámara:

| Caso de uso | Para |
|---|---|
| `Preview` | Ver lo que ve la cámara |
| `ImageCapture` | Tomar fotos |
| `ImageAnalysis` | Recibir cada fotograma para analizarlo (códigos QR, colores, caras) |
| `VideoCapture` | Grabar video (siguiente tema) |

Y estas clases:

| Clase | Qué es |
|---|---|
| `ProcessCameraProvider` | El acceso a las cámaras del teléfono. Uno por app. |
| `CameraSelector` | Qué cámara: `DEFAULT_BACK_CAMERA` o `DEFAULT_FRONT_CAMERA` |
| `bindToLifecycle(...)` | Engancha los casos de uso a la cámara **y al ciclo de vida**: la cámara se apaga sola cuando sales de la pantalla |
| `Camera` | Lo que devuelve `bindToLifecycle`: con él controlas zoom, flash, enfoque |

### 3.1 Dependencias

```toml
[versions]
camerax = "1.7.0"

[libraries]
androidx-camera-core = { group = "androidx.camera", name = "camera-core", version.ref = "camerax" }
androidx-camera-camera2 = { group = "androidx.camera", name = "camera-camera2", version.ref = "camerax" }
androidx-camera-lifecycle = { group = "androidx.camera", name = "camera-lifecycle", version.ref = "camerax" }
androidx-camera-compose = { group = "androidx.camera", name = "camera-compose", version.ref = "camerax" }
```

```kotlin
dependencies {
    implementation(libs.androidx.camera.core)
    implementation(libs.androidx.camera.camera2)
    implementation(libs.androidx.camera.lifecycle)
    implementation(libs.androidx.camera.compose)
}
```

```xml
<uses-permission android:name="android.permission.CAMERA" />
<uses-feature android:name="android.hardware.camera.any" android:required="false" />
```

> **El emulador sí tiene cámara**: una escena virtual en 3D (te mueves con Alt + WASD) para la trasera y la webcam del ordenador para la frontal. Se configura en *Device Manager → Edit → Advanced → Camera*.

---

## 4. La vista previa en Compose

`camera-compose` trae `CameraXViewfinder`, un composable que muestra la imagen de la cámara. Funciona así:

1. Creas un caso de uso `Preview`.
2. Cuando la cámara está lista, `Preview` te entrega un **`SurfaceRequest`** ("dame dónde pintar").
3. Guardas ese `SurfaceRequest` en un `StateFlow`.
4. `CameraXViewfinder(surfaceRequest)` lo pinta.

### 4.1 Lo mínimo

```kotlin
class CamaraSencillaViewModel : ViewModel() {

    private val _surfaceRequest = MutableStateFlow<SurfaceRequest?>(null)
    val surfaceRequest: StateFlow<SurfaceRequest?> = _surfaceRequest

    private val preview = Preview.Builder().build().apply {
        setSurfaceProvider { request -> _surfaceRequest.value = request }
    }

    /** Se queda suspendida mientras la cámara esté en uso. Al cancelarla, la libera. */
    suspend fun usarCamara(context: Context, lifecycleOwner: LifecycleOwner) {
        val provider = ProcessCameraProvider.awaitInstance(context)
        provider.unbindAll()
        provider.bindToLifecycle(lifecycleOwner, CameraSelector.DEFAULT_BACK_CAMERA, preview)
        try {
            awaitCancellation()                 // esperar para siempre...
        } finally {
            provider.unbindAll()                // ...hasta que se cancela
        }
    }
}

@Composable
fun CamaraSencilla(viewModel: CamaraSencillaViewModel = viewModel()) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val request by viewModel.surfaceRequest.collectAsStateWithLifecycle()

    LaunchedEffect(lifecycleOwner) {
        viewModel.usarCamara(context.applicationContext, lifecycleOwner)
    }

    request?.let {
        CameraXViewfinder(surfaceRequest = it, modifier = Modifier.fillMaxSize())
    }
}
```

`LaunchedEffect` lanza la corrutina al entrar en pantalla y la **cancela** al salir, así que `finally { unbindAll() }` apaga la cámara. No hay que recordar nada más.

> Recuerda envolver la pantalla en el gestor de [Permisos](27-permisos.md) para pedir `CAMERA` antes.

### 4.2 Cambiar de cámara

Vuelves a enganchar con otro `CameraSelector`. Comprueba antes que existe:

```kotlin
val tieneFrontal = provider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)
```

En el proyecto (sección 8) lo hacemos con un `StateFlow<Boolean>` de "frontal" y `collectLatest`, que **cancela** el enganche anterior y crea uno nuevo cada vez que cambia.

---

## 5. Tomar la foto: `ImageCapture`

```kotlin
val imageCapture = ImageCapture.Builder()
    .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)   // rápida (o MAXIMIZE_QUALITY)
    .setFlashMode(ImageCapture.FLASH_MODE_AUTO)
    .build()

provider.bindToLifecycle(lifecycleOwner, selector, preview, imageCapture)
```

### 5.1 Guardar directamente en la Galería

`OutputFileOptions` con `MediaStore` guarda la foto en *Pictures/TatisNela*. Desde Android 10 **no necesitas permiso** para guardar tus propias fotos en la Galería:

```kotlin
fun opcionesGaleria(context: Context): ImageCapture.OutputFileOptions {
    val nombre = "plato_" + SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
    val datos = ContentValues().apply {
        put(MediaStore.Images.Media.DISPLAY_NAME, nombre)
        put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/TatisNela")
        }
    }
    return ImageCapture.OutputFileOptions.Builder(
        context.contentResolver,
        MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
        datos
    ).build()
}
```

> En Android 9 o menos sí hace falta `WRITE_EXTERNAL_STORAGE` con `android:maxSdkVersion="28"`. Lo tienes explicado en [Almacenamiento](24-almacenamiento.md).

### 5.2 O en la carpeta privada de la app

Si las fotos son **solo de tu app** (no deben aparecer en la Galería):

```kotlin
val archivo = File(context.filesDir, "fotos/plato_${System.currentTimeMillis()}.jpg")
    .apply { parentFile?.mkdirs() }
val opciones = ImageCapture.OutputFileOptions.Builder(archivo).build()
```

### 5.3 De callback a `suspend`

`takePicture` avisa con un callback. Lo convertimos en una función `suspend` para usarla cómodamente en el ViewModel:

```kotlin
suspend fun ImageCapture.tomarFoto(
    opciones: ImageCapture.OutputFileOptions,
    executor: Executor
): Uri = suspendCancellableCoroutine { cont ->
    takePicture(opciones, executor, object : ImageCapture.OnImageSavedCallback {
        override fun onImageSaved(resultado: ImageCapture.OutputFileResults) {
            cont.resume(resultado.savedUri ?: Uri.EMPTY)
        }
        override fun onError(e: ImageCaptureException) {
            cont.resumeWithException(e)
        }
    })
}

// Uso
val uri = imageCapture.tomarFoto(opcionesGaleria(context), ContextCompat.getMainExecutor(context))
```

### 5.4 La foto en memoria (sin guardarla)

Si solo quieres el `Bitmap` (para subirlo o procesarlo):

```kotlin
imageCapture.takePicture(executor, object : ImageCapture.OnImageCapturedCallback() {
    override fun onCaptureSuccess(imagen: ImageProxy) {
        val bitmap = imagen.toBitmap()
        val giro = imagen.imageInfo.rotationDegrees       // gírala esto para verla derecha
        imagen.close()                                    // ¡obligatorio!
    }
})
```

---

## 6. Flash, zoom y enfocar tocando

`bindToLifecycle` devuelve un `Camera`. Con él:

```kotlin
val camara: Camera = provider.bindToLifecycle(lifecycleOwner, selector, preview, imageCapture)

// ¿Tiene flash?
val tieneFlash = camara.cameraInfo.hasFlashUnit()

// Linterna encendida (no solo al disparar)
camara.cameraControl.enableTorch(true)

// Zoom: 0f (sin zoom) a 1f (el máximo)
camara.cameraControl.setLinearZoom(0.5f)

// O por factor: 1x, 2x...
camara.cameraControl.setZoomRatio(2f)

// Leer el zoom actual (LiveData -> Flow)
val zoom: Flow<Float> = camara.cameraInfo.zoomState.asFlow().map { it.zoomRatio }
```

### 6.1 Pellizcar para hacer zoom

```kotlin
Modifier.pointerInput(Unit) {
    detectTransformGestures { _, _, factor, _ ->
        onZoom(factor)        // el ViewModel multiplica el zoom actual por el factor
    }
}
```

### 6.2 Tocar para enfocar

La pantalla y el sensor de la cámara tienen **coordenadas distintas**. `CameraXViewfinder` te da un traductor (`MutableCoordinateTransformer`) para pasar de una a otra:

```kotlin
val traductor = remember { MutableCoordinateTransformer() }

CameraXViewfinder(
    surfaceRequest = request,
    coordinateTransformer = traductor,
    modifier = Modifier
        .fillMaxSize()
        .pointerInput(Unit) {
            detectTapGestures { toque ->
                val enSensor = with(traductor) { toque.transform() }
                onEnfocar(enSensor)
            }
        }
)
```

Y en el ViewModel:

```kotlin
fun enfocar(punto: Offset) {
    val req = _surfaceRequest.value ?: return
    val fabrica = SurfaceOrientedMeteringPointFactory(
        req.resolution.width.toFloat(), req.resolution.height.toFloat()
    )
    val accion = FocusMeteringAction.Builder(fabrica.createPoint(punto.x, punto.y)).build()
    camara?.cameraControl?.startFocusAndMetering(accion)
}
```

---

## 7. Analizar cada fotograma: `ImageAnalysis`

`ImageAnalysis` te pasa cada imagen que ve la cámara. Sirve para escanear códigos QR, detectar caras, leer texto o medir colores.

```kotlin
val analisis = ImageAnalysis.Builder()
    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)   // si vas lento, salta fotogramas
    .build()

analisis.setAnalyzer(Executors.newSingleThreadExecutor()) { imagen: ImageProxy ->
    // Ejemplo: brillo medio con el plano Y (luminancia)
    val buffer = imagen.planes[0].buffer
    val bytes = ByteArray(buffer.remaining()).also { buffer.get(it) }
    val brillo = bytes.map { it.toInt() and 0xFF }.average()
    Log.d("Analisis", "Brillo: $brillo")

    imagen.close()        // si no lo cierras, no llega el siguiente fotograma
}

provider.bindToLifecycle(lifecycleOwner, selector, preview, analisis)
```

### Escanear códigos QR con ML Kit

```kotlin
// build.gradle.kts
implementation("com.google.mlkit:barcode-scanning:17.3.0")   // usa la que sugiera Android Studio
```

```kotlin
val lector = BarcodeScanning.getClient(
    BarcodeScannerOptions.Builder().setBarcodeFormats(Barcode.FORMAT_QR_CODE).build()
)

analisis.setAnalyzer(executor) { imagen ->
    val media = imagen.image ?: run { imagen.close(); return@setAnalyzer }
    val entrada = InputImage.fromMediaImage(media, imagen.imageInfo.rotationDegrees)
    lector.process(entrada)
        .addOnSuccessListener { codigos -> codigos.firstOrNull()?.rawValue?.let(onCodigo) }
        .addOnCompleteListener { imagen.close() }       // cerrar cuando ML Kit termina
}
```

> Un escáner completo (marco, modos, cédula, tarjeta de identidad y registro civil) está en [Escáner de códigos y documentos](66-escaner-codigos-documentos.md).

> Si solo quieres escanear y no necesitas tu propia pantalla, existe el **Google code scanner** (`play-services-code-scanner`): abre un escáner del sistema y **no necesita permiso de cámara**.

---

## 8. Proyecto: la cámara de los platos (MVVM + Hilt)

Lo que hace:

- Vista previa a pantalla completa con **enfocar tocando** y **pellizcar para zoom**.
- Botones: **disparar**, **cambiar de cámara**, **flash** (apagado / automático / siempre).
- Cada foto se guarda en **Pictures/TatisNela** y aparece una miniatura abajo.
- Una segunda pantalla con la **cuadrícula** de todas las fotos de la carpeta.

```
data/camara/
├── FotosRepository.kt
presentation/camara/
├── CamaraUiState.kt
├── CamaraViewModel.kt
├── CamaraScreen.kt
└── GaleriaScreen.kt
```

### `data/camara/FotosRepository.kt`

Guarda y lee de la Galería con `MediaStore`. Leer **nuestras propias** fotos no necesita permiso en Android 10+.

```kotlin
data class Foto(val uri: Uri, val nombre: String, val fecha: Long)

@Singleton
class FotosRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val _cambios = MutableStateFlow(0)        // se incrementa al guardar una foto

    fun opcionesNuevaFoto(): ImageCapture.OutputFileOptions = opcionesGaleria(context)

    fun fotoGuardada() = _cambios.update { it + 1 }

    /** Las fotos de Pictures/TatisNela, la más nueva primero. Se recarga al guardar. */
    val fotos: Flow<List<Foto>> = _cambios.map { leerFotos() }.flowOn(Dispatchers.IO)

    private fun leerFotos(): List<Foto> {
        val columnas = arrayOf(
            MediaStore.Images.Media._ID,
            MediaStore.Images.Media.DISPLAY_NAME,
            MediaStore.Images.Media.DATE_ADDED
        )
        val (seleccion, args) =
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
                "${MediaStore.Images.Media.RELATIVE_PATH} LIKE ?" to arrayOf("Pictures/TatisNela%")
            else
                "${MediaStore.Images.Media.DISPLAY_NAME} LIKE ?" to arrayOf("plato_%")

        val lista = mutableListOf<Foto>()
        context.contentResolver.query(
            MediaStore.Images.Media.EXTERNAL_CONTENT_URI, columnas, seleccion, args,
            "${MediaStore.Images.Media.DATE_ADDED} DESC"
        )?.use { c ->
            val colId = c.getColumnIndexOrThrow(MediaStore.Images.Media._ID)
            val colNombre = c.getColumnIndexOrThrow(MediaStore.Images.Media.DISPLAY_NAME)
            val colFecha = c.getColumnIndexOrThrow(MediaStore.Images.Media.DATE_ADDED)
            while (c.moveToNext()) {
                val id = c.getLong(colId)
                lista += Foto(
                    uri = ContentUris.withAppendedId(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, id),
                    nombre = c.getString(colNombre),
                    fecha = c.getLong(colFecha)
                )
            }
        }
        return lista
    }

    suspend fun borrar(foto: Foto) = withContext(Dispatchers.IO) {
        context.contentResolver.delete(foto.uri, null, null)     // nuestras fotos: sin permiso
        fotoGuardada()
    }
}
```

### `presentation/camara/CamaraUiState.kt`

```kotlin
enum class Flash(val modo: Int, val icono: ImageVector) {
    APAGADO(ImageCapture.FLASH_MODE_OFF, Icons.Default.FlashOff),
    AUTO(ImageCapture.FLASH_MODE_AUTO, Icons.Default.FlashAuto),
    SIEMPRE(ImageCapture.FLASH_MODE_ON, Icons.Default.FlashOn);

    fun siguiente() = entries[(ordinal + 1) % entries.size]
}

data class CamaraUiState(
    val surfaceRequest: SurfaceRequest? = null,
    val frontal: Boolean = false,
    val hayFrontal: Boolean = false,
    val flash: Flash = Flash.AUTO,
    val tieneFlash: Boolean = false,
    val zoom: Float = 1f,
    val disparando: Boolean = false,
    val ultimaFoto: Uri? = null,
    val error: String? = null
)
```

### `presentation/camara/CamaraViewModel.kt`

```kotlin
@HiltViewModel
class CamaraViewModel @Inject constructor(
    @ApplicationContext private val context: Context,
    private val fotos: FotosRepository
) : ViewModel() {

    private val _ui = MutableStateFlow(CamaraUiState())
    val ui: StateFlow<CamaraUiState> = _ui.asStateFlow()

    private val preview = Preview.Builder().build().apply {
        setSurfaceProvider { req -> _ui.update { it.copy(surfaceRequest = req) } }
    }
    private val captura = ImageCapture.Builder()
        .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
        .build()

    private var camara: Camera? = null

    /** Llamada desde un LaunchedEffect. Vuelve a enganchar cada vez que cambia la cámara elegida. */
    suspend fun usarCamara(lifecycleOwner: LifecycleOwner) {
        val provider = ProcessCameraProvider.awaitInstance(context)
        _ui.update { it.copy(hayFrontal = provider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)) }

        _ui.map { it.frontal }.distinctUntilChanged().collectLatest { frontal ->
            val selector = if (frontal) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
            provider.unbindAll()
            try {
                val cam = provider.bindToLifecycle(lifecycleOwner, selector, preview, captura)
                camara = cam
                _ui.update { it.copy(tieneFlash = cam.cameraInfo.hasFlashUnit(), zoom = 1f) }
                awaitCancellation()
            } catch (e: IllegalArgumentException) {
                _ui.update { it.copy(error = "Esta cámara no está disponible") }
            } finally {
                provider.unbindAll()
                camara = null
            }
        }
    }

    fun cambiarCamara() = _ui.update { it.copy(frontal = !it.frontal) }

    fun cambiarFlash() = _ui.update {
        val nuevo = it.flash.siguiente()
        captura.flashMode = nuevo.modo
        it.copy(flash = nuevo)
    }

    fun zoomPorFactor(factor: Float) {
        val cam = camara ?: return
        val estado = cam.cameraInfo.zoomState.value ?: return
        val nuevo = (estado.zoomRatio * factor).coerceIn(estado.minZoomRatio, estado.maxZoomRatio)
        cam.cameraControl.setZoomRatio(nuevo)
        _ui.update { it.copy(zoom = nuevo) }
    }

    fun enfocar(punto: Offset) {
        val req = _ui.value.surfaceRequest ?: return
        val fabrica = SurfaceOrientedMeteringPointFactory(
            req.resolution.width.toFloat(), req.resolution.height.toFloat()
        )
        camara?.cameraControl?.startFocusAndMetering(
            FocusMeteringAction.Builder(fabrica.createPoint(punto.x, punto.y)).build()
        )
    }

    fun disparar() {
        if (_ui.value.disparando) return
        _ui.update { it.copy(disparando = true) }
        viewModelScope.launch {
            try {
                val uri = captura.tomarFoto(fotos.opcionesNuevaFoto(), ContextCompat.getMainExecutor(context))
                fotos.fotoGuardada()
                _ui.update { it.copy(ultimaFoto = uri) }
            } catch (e: ImageCaptureException) {
                _ui.update { it.copy(error = "No se pudo guardar: ${e.message}") }
            } finally {
                _ui.update { it.copy(disparando = false) }
            }
        }
    }

    fun errorMostrado() = _ui.update { it.copy(error = null) }
}
```

Fíjate en `collectLatest`: cada vez que cambia `frontal`, **cancela** el bloque anterior (su `finally` hace `unbindAll`) y empieza uno nuevo con la otra cámara.

### `presentation/camara/CamaraScreen.kt`

```kotlin
@Composable
fun CamaraRoute(onVerGaleria: () -> Unit) {
    PedirPermisos(
        SolicitudPermiso(
            permisos = listOf(Manifest.permission.CAMERA),
            titulo = "Cámara",
            porQue = "Para tomar la foto de cada plato. Se guardan en tu Galería, en la carpeta TatisNela."
        )
    ) {
        CamaraScreen(onVerGaleria = onVerGaleria)
    }
}

@Composable
fun CamaraScreen(viewModel: CamaraViewModel = hiltViewModel(), onVerGaleria: () -> Unit) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val lifecycleOwner = LocalLifecycleOwner.current
    val snackbar = remember { SnackbarHostState() }
    val traductor = remember { MutableCoordinateTransformer() }
    var destello by remember { mutableStateOf(false) }

    LaunchedEffect(lifecycleOwner) { viewModel.usarCamara(lifecycleOwner) }

    LaunchedEffect(ui.error) {
        ui.error?.let { snackbar.showSnackbar(it); viewModel.errorMostrado() }
    }

    // Pequeño destello blanco al disparar
    LaunchedEffect(ui.ultimaFoto) {
        if (ui.ultimaFoto != null) { destello = true; delay(120); destello = false }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbar) }, containerColor = Color.Black) { padding ->
        Box(Modifier.fillMaxSize().padding(padding)) {

            ui.surfaceRequest?.let { req ->
                CameraXViewfinder(
                    surfaceRequest = req,
                    coordinateTransformer = traductor,
                    modifier = Modifier
                        .fillMaxSize()
                        .pointerInput(Unit) {
                            detectTapGestures { toque -> viewModel.enfocar(with(traductor) { toque.transform() }) }
                        }
                        .pointerInput(Unit) {
                            detectTransformGestures { _, _, factor, _ -> viewModel.zoomPorFactor(factor) }
                        }
                )
            }

            if (destello) Box(Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.6f)))

            // Barra superior: flash y zoom
            Row(
                Modifier.align(Alignment.TopCenter).fillMaxWidth().padding(12.dp),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                if (ui.tieneFlash) {
                    IconButton(onClick = viewModel::cambiarFlash) {
                        Icon(ui.flash.icono, "Flash", tint = Color.White)
                    }
                } else Spacer(Modifier.size(48.dp))
                Text("%.1fx".format(ui.zoom), color = Color.White, modifier = Modifier.padding(12.dp))
            }

            // Barra inferior: miniatura, disparar, girar
            Row(
                Modifier.align(Alignment.BottomCenter).fillMaxWidth().padding(24.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                AsyncImage(
                    model = ui.ultimaFoto, contentDescription = "Ver fotos",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.size(56.dp).clip(CircleShape)
                        .border(2.dp, Color.White, CircleShape)
                        .clickable(onClick = onVerGaleria)
                )

                Box(
                    Modifier.size(76.dp).clip(CircleShape).background(Color.White)
                        .border(4.dp, Color.LightGray, CircleShape)
                        .clickable(enabled = !ui.disparando, onClick = viewModel::disparar)
                        .semantics { contentDescription = "Tomar foto"; role = Role.Button }
                )

                if (ui.hayFrontal) {
                    IconButton(onClick = viewModel::cambiarCamara) {
                        Icon(Icons.Default.Cameraswitch, "Cambiar cámara", tint = Color.White, modifier = Modifier.size(32.dp))
                    }
                } else Spacer(Modifier.size(48.dp))
            }
        }
    }
}
```

### `presentation/camara/GaleriaScreen.kt`

```kotlin
@HiltViewModel
class GaleriaViewModel @Inject constructor(private val repo: FotosRepository) : ViewModel() {
    val fotos = repo.fotos.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    fun borrar(f: Foto) = viewModelScope.launch { repo.borrar(f) }
}

@Composable
fun GaleriaScreen(viewModel: GaleriaViewModel = hiltViewModel()) {
    val fotos by viewModel.fotos.collectAsStateWithLifecycle()
    LazyVerticalGrid(
        columns = GridCells.Adaptive(110.dp),
        contentPadding = PaddingValues(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        items(fotos, key = { it.uri }) { foto ->
            AsyncImage(
                model = foto.uri, contentDescription = foto.nombre, contentScale = ContentScale.Crop,
                modifier = Modifier.aspectRatio(1f).clip(RoundedCornerShape(8.dp))
                    .combinedClickable(onClick = {}, onLongClick = { viewModel.borrar(foto) })
            )
        }
    }
}
```

> `GridCells.Adaptive` hace que la cuadrícula tenga más columnas en tablets, como en [Diseños responsivos](08-disenos-responsivos.md).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Una foto rápida sin pantalla propia | `ActivityResultContracts.TakePicture()` + `FileProvider` |
| La cámara en mi pantalla | CameraX: `Preview` + `CameraXViewfinder(surfaceRequest)` |
| Engancharla al ciclo de vida | `ProcessCameraProvider.awaitInstance` + `bindToLifecycle` + `awaitCancellation` |
| Tomar una foto | `ImageCapture.takePicture(opciones, executor, callback)` |
| Guardarla en la Galería | `OutputFileOptions` con `MediaStore` y `RELATIVE_PATH = "Pictures/MiApp"` |
| Guardarla solo para mi app | `OutputFileOptions.Builder(File(filesDir, ...))` |
| Cambiar de cámara | Otro `CameraSelector` y volver a `bindToLifecycle` |
| Flash / linterna | `captura.flashMode` / `cameraControl.enableTorch(true)` |
| Zoom | `cameraControl.setZoomRatio()` o `setLinearZoom()` |
| Enfocar tocando | `MutableCoordinateTransformer` + `FocusMeteringAction` |
| Analizar fotogramas | `ImageAnalysis.setAnalyzer` (y **cerrar** cada `ImageProxy`) |
| Leer QR | ML Kit `barcode-scanning` o Google code scanner |

---

## Errores comunes

- **Pantalla negra en la vista previa**: falta el permiso `CAMERA`, o no llamaste a `bindToLifecycle` con el `Preview`.
- **"`SecurityException`" con `TakePicture`**: declaraste `CAMERA` en el manifest y no lo pediste.
- **Perder el `Uri` al volver de la cámara**: guárdalo en `rememberSaveable` o en `SavedStateHandle`.
- **No cerrar el `ImageProxy`** en el análisis: la vista previa se congela tras unos fotogramas.
- **Enganchar con `LocalLifecycleOwner` de una pantalla de Navigation y no desenganchar**: la cámara se queda ocupada. Usa `unbindAll` en el `finally`.
- **Usar las coordenadas del toque directamente** para enfocar: enfoca en otro sitio. Tradúcelas con `CoordinateTransformer`.
- **Fotos giradas** al procesar el `Bitmap`: aplica `imageInfo.rotationDegrees`. (Las fotos guardadas en archivo ya llevan la orientación en sus datos EXIF).
- **No comprobar si hay cámara frontal**: en algunas tablets o TV no existe y `bindToLifecycle` lanza `IllegalArgumentException`.
- **Pedir `READ_MEDIA_IMAGES` para ver tus propias fotos**: no hace falta en Android 10+. Solo para ver fotos de otras apps.

---

## Ejercicios

1. **Foto del plato.** En el formulario de un plato de TatisNelaExcercise, añade un botón que use `TakePicture` y guarde el `Uri` en el modelo (campo `foto: String?` en Room).
2. **Temporizador.** Añade a la cámara un botón de **cuenta atrás de 3 segundos** antes de disparar, mostrando el número grande en el centro.
3. **Cuadrícula.** Dibuja encima de la vista previa las líneas de la "regla de tercios" con un `Canvas` (ver [Canvas](23-canvas.md)), activables con un botón.
4. **Escáner de mesas.** Con ML Kit, escanea un QR que contenga `mesa:5` y navega a la pantalla de pedidos de esa mesa.
5. **Compartir.** En la galería, al pulsar una foto ábrela a pantalla completa con un botón **Compartir** (`Intent.ACTION_SEND` con el `Uri`).

---

## Fuentes

- [CameraX: visión general](https://developer.android.com/media/camera/camerax)
- [Arquitectura de CameraX (casos de uso)](https://developer.android.com/media/camera/camerax/architecture)
- [Vista previa con Compose (`camera-compose`)](https://developer.android.com/media/camera/camerax/preview)
- [Tomar fotos (`ImageCapture`)](https://developer.android.com/media/camera/camerax/take-photo)
- [Opciones de captura (flash, zoom, enfoque)](https://developer.android.com/media/camera/camerax/configuration)
- [Analizar imágenes](https://developer.android.com/media/camera/camerax/analyze)
- [Notas de versión de CameraX](https://developer.android.com/jetpack/androidx/releases/camerax)
- [Tomar fotos con la app de cámara (`TakePicture`)](https://developer.android.com/media/camera/camera-intents)
- [`FileProvider`](https://developer.android.com/reference/androidx/core/content/FileProvider)
- [ML Kit: escanear códigos de barras](https://developers.google.com/ml-kit/vision/barcode-scanning/android)
- [Google code scanner](https://developers.google.com/ml-kit/vision/barcode-scanning/code-scanner)
