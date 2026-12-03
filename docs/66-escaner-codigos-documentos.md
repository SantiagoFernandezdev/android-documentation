# Escáner de códigos y documentos

> Un escáner **hecho por ti, desde cero**: tú configuras la cámara, eliges qué códigos leer, dibujas el marco y decides qué hacer con cada lectura. Vamos de lo básico a lo avanzado: la cámara con `LifecycleCameraController`, el análisis con **ML Kit** (`MlKitAnalyzer`), los **códigos QR**, los **códigos de barras** de productos, y los documentos de Colombia: la **cédula** (el PDF417 de la amarilla y la zona **MRZ** de la digital), la **tarjeta de identidad** y el **registro civil** (con OCR). Al final, cómo personalizar todo: el marco, la línea animada, la linterna, el zoom, el sonido, la vibración y tus propios lectores.
> Proyecto: la **recepción TatisNela**: el mesero escanea el QR de la mesa, la bodega escanea los productos y la caja verifica la mayoría de edad antes de vender licor, todo con MVVM y Hilt.
> Antes de este tema conviene haber visto [Cámara con CameraX: fotos](32-camarax-fotos.md), [Permisos](27-permisos.md) y [IA en el teléfono](61-ia-en-dispositivo.md). Tema anterior: [Grabar video y audio](33-video-y-audio.md).

| Pieza | De dónde viene |
|---|---|
| `LifecycleCameraController`, `PreviewView` | `androidx.camera:camera-view` 1.7.0 |
| `MlKitAnalyzer` | `androidx.camera:camera-mlkit-vision` 1.7.0 |
| `BarcodeScanning` (QR, PDF417, EAN…) | `com.google.mlkit:barcode-scanning` 17.3.0 (incluido en la app) |
| `TextRecognition` (OCR para MRZ y registro civil) | `com.google.mlkit:text-recognition` 16.0.1 |
| `QRCodeWriter` (crear tus propios QR) | `com.google.zxing:core` 3.5.3 |

---

## 1. La idea: tres caminos para escanear

| Camino | Cuándo usarlo | Permiso de cámara | Personalizable |
|---|---|---|---|
| **Escáner de Google** (`GmsBarcodeScanner`, en [IA en el teléfono](61-ia-en-dispositivo.md#3-escanear-codigos-qr-sin-pedir-permiso-de-camara)) | Leer un QR de vez en cuando | No | Casi nada: es la pantalla de Google |
| **CameraX + ML Kit con el controlador** (este tema) | Tu propia pantalla: marco, modos, documentos, lecturas seguidas | Sí | **Todo** |
| CameraX "a mano" (`ProcessCameraProvider` + `ImageAnalysis`) | Cuando necesitas varias cámaras, efectos o control fino de cada caso de uso | Sí | Todo, con más código |

Usamos el segundo camino porque nos da tres cosas gratis:

1. `PreviewView` + `LifecycleCameraController` ya traen **pellizcar para zoom** y **tocar para enfocar**.
2. `MlKitAnalyzer` **cierra cada fotograma** por ti (adiós al error de olvidar `imagen.close()`).
3. Con `COORDINATE_SYSTEM_VIEW_REFERENCED`, los rectángulos de ML Kit llegan **en píxeles de la pantalla**. Así sabes si el código está **dentro de tu marco** sin hacer cuentas de rotación.

![Flujo del escáner: la cámara entrega fotogramas a ML Kit, se filtran por el marco, el interpretador los convierte en lecturas y el ViewModel actualiza la pantalla](../assets/img/escaner-flujo.svg)

Cada pieza hace una sola cosa:

- **`EscanerCamara`**: la cámara y los detectores de ML Kit. Habla con Android.
- **`Interpretador`**: recibe datos simples (`Deteccion`) y devuelve una `Lectura`. Es **Kotlin puro**, así que lo pruebas sin teléfono.
- **`EscanerViewModel`**: decide cuándo una lectura es "firme", evita repetidos y guarda el estado.
- **`EscanerScreen`**: dibuja la cámara, el marco y la tarjeta con el resultado.

---

## 2. Configuración inicial

### 2.1 Dependencias

```toml
# gradle/libs.versions.toml
[versions]
camerax = "1.7.0"
mlkitBarcode = "17.3.0"
mlkitTextRecognition = "16.0.1"
zxing = "3.5.3"
coroutinesPlayServices = "1.10.2"

[libraries]
androidx-camera-camera2 = { group = "androidx.camera", name = "camera-camera2", version.ref = "camerax" }
androidx-camera-lifecycle = { group = "androidx.camera", name = "camera-lifecycle", version.ref = "camerax" }
androidx-camera-view = { group = "androidx.camera", name = "camera-view", version.ref = "camerax" }
androidx-camera-mlkit-vision = { group = "androidx.camera", name = "camera-mlkit-vision", version.ref = "camerax" }
mlkit-barcode-scanning = { group = "com.google.mlkit", name = "barcode-scanning", version.ref = "mlkitBarcode" }
mlkit-text-recognition = { group = "com.google.mlkit", name = "text-recognition", version.ref = "mlkitTextRecognition" }
zxing-core = { group = "com.google.zxing", name = "core", version.ref = "zxing" }
kotlinx-coroutines-play-services = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-play-services", version.ref = "coroutinesPlayServices" }
```

```kotlin
// app/build.gradle.kts
dependencies {
    implementation(libs.androidx.camera.camera2)
    implementation(libs.androidx.camera.lifecycle)
    implementation(libs.androidx.camera.view)
    implementation(libs.androidx.camera.mlkit.vision)
    implementation(libs.mlkit.barcode.scanning)
    implementation(libs.mlkit.text.recognition)
    implementation(libs.zxing.core)                        // solo si vas a CREAR códigos QR
    implementation(libs.kotlinx.coroutines.play.services)  // .await() para analizar fotos de la galería
}
```

> Usa la misma versión para todos los `androidx.camera:*`. Si mezclas versiones, la app compila pero falla al abrir la cámara.

`barcode-scanning` y `text-recognition` son las versiones **incluidas** (el modelo va dentro del APK, unos 2 a 4 MB cada uno) y funcionan **sin internet** desde el primer segundo. Existen variantes de Play Services (`play-services-mlkit-barcode-scanning`) que pesan menos pero descargan el modelo la primera vez. Para una caja registradora que debe funcionar ya, elige la incluida.

### 2.2 El manifest

```xml
<uses-permission android:name="android.permission.CAMERA" />
<uses-feature android:name="android.hardware.camera.any" android:required="false" />
```

`required="false"` deja instalar la app en tablets sin cámara trasera. En ese caso escondes el botón del escáner y ofreces "analizar una foto" (sección 9).

### 2.3 El permiso

Reutiliza el gestor de [Permisos](27-permisos.md#11-proyecto-un-gestor-de-permisos-reutilizable-mvvm):

```kotlin
PedirPermisos(
    solicitud = SolicitudPermiso(
        permisos = listOf(Manifest.permission.CAMERA),
        titulo = "Cámara",
        porQue = "La usamos solo para leer códigos y documentos. No guardamos fotos."
    )
) {
    EscanerScreen()
}
```

---

## 3. La cámara desde cero: `LifecycleCameraController`

### 3.1 Lo mínimo: ver la cámara en Compose

`PreviewView` es una `View` clásica, así que la metemos en Compose con `AndroidView`:

```kotlin
@Composable
fun VistaCamara(controller: LifecycleCameraController, modifier: Modifier = Modifier) {
    val lifecycleOwner = LocalLifecycleOwner.current

    AndroidView(
        factory = { ctx ->
            PreviewView(ctx).apply {
                this.controller = controller
                scaleType = PreviewView.ScaleType.FILL_CENTER          // llena la pantalla, recorta lo que sobra
                implementationMode = PreviewView.ImplementationMode.COMPATIBLE
            }
        },
        modifier = modifier
    )

    DisposableEffect(lifecycleOwner) {
        controller.bindToLifecycle(lifecycleOwner)     // se enciende con la pantalla
        onDispose { controller.unbind() }              // y se apaga al salir
    }
}
```

Y el controlador:

```kotlin
val context = LocalContext.current
val controller = remember { LifecycleCameraController(context) }
VistaCamara(controller, Modifier.fillMaxSize())
```

Con eso ya ves la cámara trasera, puedes **pellizcar para hacer zoom** y **tocar para enfocar**. El controlador sigue el ciclo de vida: si la app pasa a segundo plano, apaga la cámara solo.

> ¿Por qué `PreviewView` y no `CameraXViewfinder` como en [Fotos](32-camarax-fotos.md)? Porque `MlKitAnalyzer` sabe traducir coordenadas a `PreviewView` (sección 4.3). Con `CameraXViewfinder` tendrías que hacer esa traducción tú.

### 3.2 Configurar la cámara para escanear

Un escáner necesita cosas distintas a una cámara de fotos:

```kotlin
val controller = LifecycleCameraController(context).apply {
    // 1. Solo vista previa + análisis. Sin foto ni video: menos memoria, más rápido.
    setEnabledUseCases(CameraController.IMAGE_ANALYSIS)

    // 2. Cámara trasera (para un kiosco donde el cliente pone el QR, usa la frontal)
    cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA

    // 3. Si el análisis va lento, salta fotogramas viejos (nunca hagas cola)
    imageAnalysisBackpressureStrategy = ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST

    // 4. Resolución del análisis: 1080p para que el PDF417 y la MRZ se lean bien
    imageAnalysisResolutionSelector = ResolutionSelector.Builder()
        .setResolutionStrategy(
            ResolutionStrategy(
                Size(1920, 1080),
                ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER
            )
        )
        .build()

    // 5. Gestos (vienen activados; aquí se ve cómo apagarlos)
    isPinchToZoomEnabled = true
    isTapToFocusEnabled = true
}
```

¿Qué resolución elegir?

| Qué escaneas | Resolución de análisis | Por qué |
|---|---|---|
| QR grande (mesa, menú) | 1280 × 720 | Pocos módulos, se lee de lejos. Ahorra batería |
| Código de barras de producto | 1280 × 720 o 1920 × 1080 | Las barras finas necesitan algo más |
| PDF417 de la cédula, MRZ, registro civil | **1920 × 1080** | Mucho detalle en poco espacio |

> Más resolución no siempre es mejor: cada fotograma tarda más en analizarse. 1080p es el punto dulce para documentos.

### 3.3 Linterna, zoom y estado

```kotlin
controller.enableTorch(true)                              // linterna
controller.setZoomRatio(2f)                               // zoom x2
controller.setLinearZoom(0.3f)                            // o de 0 a 1

val tieneFlash = controller.cameraInfo?.hasFlashUnit() == true   // null hasta que la cámara arranca
val zoom: LiveData<ZoomState> = controller.zoomState
val linterna: LiveData<Int> = controller.torchState        // TorchState.ON / OFF
```

> Un truco para documentos: los teléfonos no enfocan bien a menos de 8 a 10 cm. Un zoom de **1.5x a 2x** te deja alejar el documento y enfocar mejor. ML Kit puede pedir ese zoom solo (sección 8.4).

---

## 4. Analizar: `MlKitAnalyzer`

### 4.1 Leer un QR

```kotlin
val lector = BarcodeScanning.getClient(
    BarcodeScannerOptions.Builder()
        .setBarcodeFormats(Barcode.FORMAT_QR_CODE)        // solo lo que necesitas: más rápido y menos falsos
        .build()
)
val principal = ContextCompat.getMainExecutor(context)

controller.setImageAnalysisAnalyzer(
    principal,
    MlKitAnalyzer(
        listOf(lector),
        ImageAnalysis.COORDINATE_SYSTEM_VIEW_REFERENCED,
        principal
    ) { resultado: MlKitAnalyzer.Result ->
        val codigos: List<Barcode>? = resultado.getValue(lector)
        codigos?.firstOrNull()?.rawValue?.let { texto -> Log.d("Escaner", "QR: $texto") }
    }
)
```

No hay `imagen.close()`: `MlKitAnalyzer` lo hace por ti cuando todos los detectores terminan.

### 4.2 Qué trae un `Barcode`

| Propiedad | Qué es |
|---|---|
| `rawValue` | El contenido como texto (`"tatisnela://mesa/4"`) |
| `rawBytes` | El contenido **en bytes**, sin tocar. Imprescindible para el PDF417 de la cédula |
| `displayValue` | Versión "bonita" para mostrar |
| `format` | `FORMAT_QR_CODE`, `FORMAT_PDF417`, `FORMAT_EAN_13`… |
| `valueType` | Qué parece ser: `TYPE_URL`, `TYPE_WIFI`, `TYPE_PHONE`, `TYPE_CONTACT_INFO`, `TYPE_TEXT`… |
| `url`, `wifi`, `phone`, `contactInfo`… | Los datos ya separados según `valueType` |
| `boundingBox`, `cornerPoints` | Dónde está en la imagen (en píxeles de la vista con `VIEW_REFERENCED`) |

```kotlin
when (codigo.valueType) {
    Barcode.TYPE_URL -> abrir(codigo.url?.url)
    Barcode.TYPE_WIFI -> conectar(codigo.wifi?.ssid, codigo.wifi?.password)
    Barcode.TYPE_PHONE -> llamar(codigo.phone?.number)
    else -> mostrar(codigo.rawValue)
}
```

Los formatos que más vas a usar:

| Formato | Dónde lo ves |
|---|---|
| `FORMAT_QR_CODE` | Mesas, menús, pagos, la cédula digital |
| `FORMAT_EAN_13`, `FORMAT_EAN_8`, `FORMAT_UPC_A` | Productos del supermercado (en Colombia empiezan por **770**) |
| `FORMAT_CODE_128`, `FORMAT_CODE_39` | Guías de envío, etiquetas de bodega |
| `FORMAT_PDF417` | Reverso de la **cédula amarilla** (la de hologramas) |
| `FORMAT_DATA_MATRIX` | Medicamentos, piezas pequeñas |

### 4.3 El sistema de coordenadas

`MlKitAnalyzer` acepta tres sistemas:

| Constante | Las cajas llegan en… | Úsalo cuando… |
|---|---|---|
| `COORDINATE_SYSTEM_VIEW_REFERENCED` | Píxeles de la `PreviewView` | Dibujas encima de la cámara o filtras por un marco (**nuestro caso**) |
| `COORDINATE_SYSTEM_ORIGINAL` | Píxeles de la imagen del sensor | No dibujas nada, solo lees el contenido |
| `COORDINATE_SYSTEM_SENSOR` | Coordenadas normalizadas del sensor | Enfocar o medir en un punto |

> Con `VIEW_REFERENCED` el controlador **tiene** que estar conectado a una `PreviewView` (`previewView.controller = controller`). Si no, no hay a qué referir las coordenadas y el resultado llega vacío.

### 4.4 Leer texto a la vez (OCR)

Puedes pasar **varios detectores** y `MlKitAnalyzer` los ejecuta sobre el mismo fotograma:

```kotlin
val textos = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)

MlKitAnalyzer(listOf(lector, textos), ImageAnalysis.COORDINATE_SYSTEM_VIEW_REFERENCED, principal) { r ->
    val codigos = r.getValue(lector)          // List<Barcode>?
    val texto: Text? = r.getValue(textos)     // bloques → líneas → elementos
    r.getThrowable(textos)?.let { Log.w("Escaner", "OCR falló", it) }
}
```

> Cada detector cuesta tiempo. Activa el OCR **solo** en los modos que lo necesitan (documentos). Para un QR, un solo detector.

---

## 5. Leer solo lo que está dentro del marco

Si hay tres QR en la mesa, el escáner debe leer **el que está en el marco**, no el primero que encuentre.

### 5.1 Un solo cálculo para dibujar y filtrar

El mismo `Rect` sirve para pintar el marco y para filtrar. Así nunca se desalinean:

```kotlin
/** El marco en píxeles, centrado y un poco hacia arriba. */
fun marcoPara(modo: ModoEscaneo, lienzo: Size): Rect {
    if (lienzo.width == 0f) return Rect.Zero
    val ancho = lienzo.width * modo.anchoRelativo
    val alto = ancho / modo.proporcion
    val izquierda = (lienzo.width - ancho) / 2
    val arriba = (lienzo.height - alto) / 2 - lienzo.height * 0.06f
    return Rect(izquierda, arriba, izquierda + ancho, arriba + alto)
}
```

`Rect` y `Size` son los de Compose (`androidx.compose.ui.geometry`). Como la `PreviewView` y el `Canvas` del marco ocupan la misma `Box` con `fillMaxSize()`, sus píxeles son los mismos.

### 5.2 El filtro

```kotlin
/** ¿El centro del código (en píxeles de la vista) cae dentro del marco? */
fun android.graphics.Rect?.dentroDe(marco: Rect?): Boolean =
    this != null && (marco == null || marco.contains(Offset(exactCenterX(), exactCenterY())))
```

Usamos el **centro** y no "toda la caja dentro" porque al acercar el documento sus bordes se salen un poco del marco y queremos que siga leyendo.

---

## 6. Los documentos de Colombia

| Documento | Qué tiene para leer | Cómo lo leemos |
|---|---|---|
| **Cédula amarilla** (hologramas, desde 2000) | **PDF417** en el reverso con número, apellidos, nombres, sexo, nacimiento y RH | `FORMAT_PDF417` + `rawBytes` |
| **Cédula digital** (policarbonato, desde 2020) | **Zona MRZ** de 3 líneas en el reverso, y un **QR** | OCR + MRZ con dígitos de control |
| **Tarjeta de identidad digital** (7 a 17 años) | Igual diseño que la cédula digital: MRZ y QR | El mismo lector MRZ |
| **Tarjeta de identidad anterior** | Varía según el año de expedición | Prueba PDF417; si no, OCR o digitación |
| **Registro civil de nacimiento** | Papel. Trae **NUIP** (los nuevos) e **indicativo serial** | OCR + expresiones regulares |
| **Pasaporte** y documentos de otros países | MRZ estándar (TD3 en pasaportes, TD1 en muchas cédulas) | El lector MRZ (ejercicio 4) |

> **Leer no es verificar.** Leer el código te da los datos que el documento dice tener, pero no prueba que el documento sea auténtico ni que sea de quien lo presenta. La verificación oficial contra la Registraduría se hace con operadores autorizados y convenios, no con una API pública. Para un restaurante, leer y mirar la foto basta. Para un banco, no.

### 6.1 El modelo de datos

```kotlin
enum class TipoDocumento(val nombre: String) {
    CEDULA_CIUDADANIA("Cédula de ciudadanía"),
    TARJETA_IDENTIDAD("Tarjeta de identidad"),
    REGISTRO_CIVIL("Registro civil"),
    OTRO("Documento de identidad"),
}

enum class Fuente { PDF417, MRZ, OCR }

data class DocumentoIdentidad(
    val tipo: TipoDocumento,
    val numero: String,
    val apellidos: String,
    val nombres: String,
    val sexo: String? = null,
    val nacimiento: LocalDate? = null,
    val vence: LocalDate? = null,
    val rh: String? = null,
    val serial: String? = null,          // indicativo serial del registro civil
    val fuente: Fuente,
) {
    fun edad(hoy: LocalDate = LocalDate.now()): Int? = nacimiento?.let { Period.between(it, hoy).years }
    fun esMayorDeEdad(hoy: LocalDate = LocalDate.now()): Boolean = (edad(hoy) ?: 0) >= 18

    // Nunca dejes datos personales en el Logcat por accidente
    override fun toString() = "DocumentoIdentidad(tipo=$tipo, numero=***${numero.takeLast(3)}, fuente=$fuente)"
}
```

> `java.time` (`LocalDate`, `Period`) funciona desde Android 8. Si tu `minSdk` es menor, activa el *desugaring* (`isCoreLibraryDesugaringEnabled = true`).

### 6.2 Cédula amarilla: el PDF417

El código del reverso guarda los datos en **posiciones fijas** (no hay separadores). Los nombres se rellenan con el byte `0x00`. La Registraduría no publica el formato oficialmente: las posiciones de abajo son las que usa la comunidad (ver Fuentes) y funcionan con las cédulas que se han probado.

| Campo | Posición (desde 0, fin sin incluir) | Ejemplo |
|---|---|---|
| Número de cédula | 48 a 58 (con ceros a la izquierda) | `0051907053` |
| Primer apellido | 58 a 81 | `GONZALEZ` |
| Segundo apellido | 81 a 104 | `MARIN` |
| Primer nombre | 104 a 127 | `MARIA` |
| Segundo nombre | 127 a 150 | `GABRIELA` |
| Sexo | 151 | `F` o `M` |
| Fecha de nacimiento | 152 a 160 (`AAAAMMDD`) | `19670128` |
| Municipio y departamento | 160 a 165 | códigos DIVIPOLA |
| RH | 166 a 168 | `O+` |

```kotlin
object CedulaPdf417 {

    fun parsear(bytes: ByteArray?): DocumentoIdentidad? {
        if (bytes == null || bytes.size < 168) return null
        // ISO-8859-1: 1 byte = 1 carácter, así las posiciones no se corren
        val s = String(bytes, Charsets.ISO_8859_1)
        fun campo(desde: Int, hasta: Int) = s.substring(desde, hasta).replace('\u0000', ' ').trim()

        val numero = campo(48, 58).trimStart('0')
        val sexo = campo(151, 152)
        val nacimiento = runCatching {
            LocalDate.parse(campo(152, 160), DateTimeFormatter.BASIC_ISO_DATE)
        }.getOrNull()

        // Validar: si algo no cuadra, no adivinamos
        if (numero.length !in 6..10 || !numero.all(Char::isDigit)) return null
        if (sexo !in setOf("M", "F") || nacimiento == null) return null

        return DocumentoIdentidad(
            tipo = TipoDocumento.CEDULA_CIUDADANIA,
            numero = numero,
            apellidos = listOf(campo(58, 81), campo(81, 104)).filter { it.isNotEmpty() }.joinToString(" "),
            nombres = listOf(campo(104, 127), campo(127, 150)).filter { it.isNotEmpty() }.joinToString(" "),
            sexo = sexo,
            nacimiento = nacimiento,
            rh = campo(166, 168).takeIf { it.matches(Regex("(A|B|AB|O)[+-]")) },
            fuente = Fuente.PDF417,
        )
    }
}
```

Tres reglas de oro:

1. **Usa `rawBytes`, no `rawValue`.** Al convertir a texto, algunos bytes `0x00` se pierden y todas las posiciones se corren.
2. **Valida y devuelve `null`** si algo no cuadra. Una lectura mala es peor que ninguna.
3. **Prueba con tu propia cédula** en modo debug. Si alguna posición no coincide, ajústala ahí, sin guardar ni subir los datos.

### 6.3 Cédula digital y tarjeta de identidad: la zona MRZ

La MRZ (*Machine Readable Zone*) es el bloque de letras raras del reverso. Sigue el estándar **ICAO 9303** (el de los pasaportes), en el formato **TD1**: 3 líneas de 30 caracteres.

![Zona MRZ TD1 de una cédula: línea 1 con tipo, país, número y datos opcionales; línea 2 con nacimiento, sexo, vencimiento, nacionalidad y NUIP; línea 3 con apellidos y nombres](../assets/img/mrz-td1.svg)

```
ICCOL000123456511001<<<<<<<<<<
9504121F3504129COL1012345678<2
PEREZ<GOMEZ<<ANA<MARIA<<<<<<<<
```

| Línea | Posiciones | Qué es |
|---|---|---|
| 1 | 0–1 | Tipo de documento (`IC` en la cédula colombiana) |
| 1 | 2–4 | País que lo expide (`COL`) |
| 1 | 5–13 | Número del documento, y en la 14 su **dígito de control** |
| 1 | 15–29 | Datos opcionales (en Colombia, el código del lugar de expedición) |
| 2 | 0–5 + 6 | Nacimiento `AAMMDD` + control |
| 2 | 7 | Sexo (`M`, `F` o `<`) |
| 2 | 8–13 + 14 | Vencimiento `AAMMDD` + control |
| 2 | 15–17 | Nacionalidad |
| 2 | 18–28 | Opcional: en la cédula digital, el **NUIP** (el número que conoces) |
| 2 | 29 | Control **compuesto**: protege todo lo anterior |
| 3 | 0–29 | `APELLIDOS<<NOMBRES`, con `<` entre palabras |

El ejemplo es ficticio. Fíjate en que el número de la línea 1 no es el de la cédula: el NUIP va en la línea 2.

**El dígito de control** es lo que hace la MRZ tan fiable. Cada carácter vale un número (`0`–`9` su valor, `A`=10 … `Z`=35, `<`=0), se multiplica por los pesos 7, 3, 1, 7, 3, 1… y se toma el último dígito de la suma:

```kotlin
object Mrz {

    private val PESOS = intArrayOf(7, 3, 1)

    private fun valor(c: Char) = when (c) {
        in '0'..'9' -> c - '0'
        in 'A'..'Z' -> c - 'A' + 10
        else -> 0                                   // '<'
    }

    fun digitoControl(s: String): Char =
        ('0' + s.foldIndexed(0) { i, suma, c -> suma + valor(c) * PESOS[i % 3] } % 10)
}
```

Ejemplo: `950412` → 9·7 + 5·3 + 0·1 + 4·7 + 1·3 + 2·1 = 63 + 15 + 0 + 28 + 3 + 2 = 111 → **1**. En la línea 2, después de `950412`, viene un `1`. ✓

#### Limpiar lo que lee el OCR

El OCR no es perfecto: confunde `0` con `O`, `1` con `I`, lee `<<` como `«` o mete espacios. Lo arreglamos **solo en las posiciones que deben ser números**, y después los dígitos de control dicen si quedó bien:

```kotlin
object Mrz {
    // … (lo de arriba)

    private val A_DIGITO = mapOf('O' to '0', 'Q' to '0', 'D' to '0', 'I' to '1', 'L' to '1',
                                 'Z' to '2', 'S' to '5', 'G' to '6', 'B' to '8')

    private fun normalizar(linea: String) = linea.uppercase()
        .replace(" ", "")
        .replace("«", "<<")
        .filter { it in 'A'..'Z' || it in '0'..'9' || it == '<' }

    /** Rellena con '<' si el OCR se comió el final, y corta si sobra. */
    private fun a30(l: String) = l.padEnd(30, '<').take(30)

    private fun corregirDigitos(l: String, rangos: List<IntRange>): String {
        val c = l.toCharArray()
        rangos.forEach { r -> r.forEach { i -> c[i] = A_DIGITO[c[i]] ?: c[i] } }
        return String(c)
    }

    /** Busca 3 líneas seguidas que formen una MRZ TD1 válida. */
    fun buscarTd1(lineasOcr: List<String>): DocumentoIdentidad? {
        val candidatas = lineasOcr.map(::normalizar).filter { it.length in 27..32 }.map(::a30)
        return candidatas.windowed(3).firstNotNullOfOrNull { (a, b, c) -> parsearTd1(a, b, c) }
    }

    fun parsearTd1(l1Ocr: String, l2Ocr: String, l3: String): DocumentoIdentidad? {
        if (l1Ocr.first() !in "IAC") return null                        // TD1 empieza por I, A o C
        val colombiano = l1Ocr.substring(2, 5).replace('0', 'O') == "COL"
        val l1 = corregirDigitos(l1Ocr, if (colombiano) listOf(5..14) else listOf(14..14))
        val l2 = corregirDigitos(l2Ocr, listOf(0..6, 8..14, 29..29) + if (colombiano) listOf(18..27) else emptyList())

        // Los cuatro dígitos de control: si uno falla, la lectura no sirve
        val numero = l1.substring(5, 14)
        val compuesto = l1.substring(5, 30) + l2.substring(0, 7) + l2.substring(8, 15) + l2.substring(18, 29)
        val ok = digitoControl(numero) == l1[14] &&
                 digitoControl(l2.substring(0, 6)) == l2[6] &&
                 digitoControl(l2.substring(8, 14)) == l2[14] &&
                 digitoControl(compuesto) == l2[29]
        if (!ok) return null

        val nombre = l3.split("<<", limit = 2)
        val nacimiento = fecha(l2.substring(0, 6), futuro = false)
        val nuip = l2.substring(18, 29).trimEnd('<').takeIf { it.length in 6..10 && it.all(Char::isDigit) }
        val doc = DocumentoIdentidad(
            tipo = TipoDocumento.OTRO,
            numero = nuip ?: numero.trimStart('0', '<'),
            apellidos = nombre[0].replace('<', ' ').trim(),
            nombres = nombre.getOrNull(1)?.replace('<', ' ')?.trim().orEmpty(),
            sexo = l2[7].takeIf { it in "MF" }?.toString(),
            nacimiento = nacimiento,
            vence = fecha(l2.substring(8, 14), futuro = true),
            fuente = Fuente.MRZ,
        )
        val tipo = when {
            !colombiano -> TipoDocumento.OTRO
            (doc.edad() ?: 99) < 18 -> TipoDocumento.TARJETA_IDENTIDAD     // menor de edad: TI
            else -> TipoDocumento.CEDULA_CIUDADANIA
        }
        return doc.copy(tipo = tipo)
    }

    /** AAMMDD → fecha. Nacimiento: si el año "es del futuro", es del siglo pasado. */
    private fun fecha(aammdd: String, futuro: Boolean): LocalDate? = runCatching {
        val aa = aammdd.take(2).toInt()
        val siglo = when {
            futuro -> 2000
            aa > LocalDate.now().year % 100 -> 1900
            else -> 2000
        }
        LocalDate.of(siglo + aa, aammdd.substring(2, 4).toInt(), aammdd.substring(4, 6).toInt())
    }.getOrNull()
}
```

> Los **nombres no tienen dígito de control**. Si el OCR lee `ANA<MARlA`, nadie lo detecta. Por eso, en la tarjeta de resultado, la persona **confirma o corrige** nombres y apellidos antes de guardar.

> El tipo (cédula o TI) lo deducimos por la edad, porque no hay documentación pública del código de tipo de cada documento. Si tienes una tarjeta de identidad digital a mano, mira sus dos primeras letras y ajusta el `when`.

### 6.4 El QR de la cédula digital

La cédula digital también trae un QR. Su contenido está pensado para verificarse con las herramientas de la Registraduría y **no tiene un formato público** que puedas separar en campos con seguridad. Por eso usamos la MRZ para sacar los datos. Si lees ese QR, muéstralo tal cual o ignóralo. No intentes "adivinar" su estructura.

### 6.5 Registro civil de nacimiento: OCR

El registro civil es papel, y su diseño cambia según el año y la notaría. Lo realista es sacar lo que tiene un patrón claro (el **NUIP**, de 10 dígitos, y el **indicativo serial**) y dejar que la persona complete el resto:

```kotlin
object RegistroCivil {

    private val NUIP = Regex("""NUIP\D{0,15}(\d{10})""")
    private val SERIAL = Regex("""SERIAL\D{0,15}(\d{8,11})""")

    fun parsear(lineasOcr: List<String>): DocumentoIdentidad? {
        val texto = lineasOcr.joinToString(" ").uppercase()
        if ("REGISTRO CIVIL" !in texto && "NACIMIENTO" !in texto) return null

        val nuip = NUIP.find(texto)?.groupValues?.get(1)
        val serial = SERIAL.find(texto)?.groupValues?.get(1)
        if (nuip == null && serial == null) return null

        return DocumentoIdentidad(
            tipo = TipoDocumento.REGISTRO_CIVIL,
            numero = nuip.orEmpty(),
            apellidos = "", nombres = "",            // los completa la persona
            serial = serial,
            fuente = Fuente.OCR,
        )
    }
}
```

> Los registros civiles antiguos no tienen NUIP (solo el indicativo serial). En ese caso `numero` llega vacío y el formulario lo pide.

> El texto de un registro civil cambia mucho entre una notaría y otra. Antes de confiar en las expresiones regulares, pruébalas con varios registros (el tuyo, el de tu familia, con permiso) y ajústalas.

---

## 7. Lecturas "firmes": estabilizar y no repetir

ML Kit analiza unas 15 a 30 imágenes por segundo. Sin control, el mismo QR dispara 30 veces el pitido, y un OCR a medio enfocar da un dato raro una vez.

### 7.1 Dos lecturas iguales seguidas

```kotlin
/** Solo deja pasar un valor cuando llega [necesarias] veces seguidas. */
class Estabilizador<T>(private val necesarias: Int = 2) {
    private var ultimo: T? = null
    private var veces = 0

    fun confirmar(valor: T): T? {
        if (valor == ultimo) veces++ else { ultimo = valor; veces = 1 }
        return if (veces == necesarias) valor else null      // solo una vez, justo al llegar
    }

    fun reiniciar() { ultimo = null; veces = 0 }
}
```

Con la MRZ ya hay dígitos de control, pero los nombres no los tienen: pedir dos lecturas iguales elimina la mayoría de errores del OCR.

### 7.2 Antirrebote

En modo continuo (productos), mientras el mismo código siga frente a la cámara no cuenta otra vez. Si lo retiras más de 2 segundos y lo vuelves a apuntar, cuenta como otra unidad. Lo vemos en el ViewModel (sección 10.5).

---

## 8. Personalizar todo

### 8.1 El marco con agujero, esquinas y línea animada

```kotlin
@Composable
fun MarcoEscaner(
    modo: ModoEscaneo,
    activo: Boolean,
    onMarco: (Rect) -> Unit,
    modifier: Modifier = Modifier,
    color: Color = MaterialTheme.colorScheme.primary,
) {
    var lienzo by remember { mutableStateOf(Size.Zero) }
    val marco = remember(modo, lienzo) { marcoPara(modo, lienzo) }
    LaunchedEffect(marco) { onMarco(marco) }                // el filtro usa el mismo rectángulo

    val transicion = rememberInfiniteTransition(label = "linea")
    val avance by transicion.animateFloat(
        initialValue = 0f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1800, easing = LinearEasing), RepeatMode.Reverse),
        label = "avance"
    )

    Canvas(modifier.onSizeChanged { lienzo = it.toSize() }) {
        if (marco.isEmpty) return@Canvas
        val agujero = Path().apply { addRoundRect(RoundRect(marco, CornerRadius(20.dp.toPx()))) }

        // 1. Oscurecer todo MENOS el marco
        clipPath(agujero, clipOp = ClipOp.Difference) {
            drawRect(Color.Black.copy(alpha = 0.6f))
        }
        // 2. Las cuatro esquinas
        esquinas(marco, color, largo = 28.dp.toPx(), grosor = 5.dp.toPx())

        // 3. La guía de la zona MRZ en documentos (tercio de abajo)
        if (modo == ModoEscaneo.DOCUMENTO) {
            val arribaMrz = marco.bottom - marco.height * 0.32f
            drawLine(color.copy(alpha = 0.5f), Offset(marco.left, arribaMrz), Offset(marco.right, arribaMrz),
                strokeWidth = 2.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(16f, 12f)))
        }
        // 4. La línea que sube y baja mientras escanea
        if (activo) {
            val y = marco.top + marco.height * avance
            val margen = 12.dp.toPx()
            drawLine(color, Offset(marco.left + margen, y), Offset(marco.right - margen, y),
                strokeWidth = 3.dp.toPx(), cap = StrokeCap.Round)
        }
    }
}

private fun DrawScope.esquinas(r: Rect, color: Color, largo: Float, grosor: Float) {
    val trazo = Stroke(width = grosor, cap = StrokeCap.Round)
    listOf(
        Triple(r.topLeft, Offset(largo, 0f), Offset(0f, largo)),
        Triple(r.topRight, Offset(-largo, 0f), Offset(0f, largo)),
        Triple(r.bottomLeft, Offset(largo, 0f), Offset(0f, -largo)),
        Triple(r.bottomRight, Offset(-largo, 0f), Offset(0f, -largo)),
    ).forEach { (punto, horizontal, vertical) ->
        val camino = Path().apply {
            moveTo(punto.x + horizontal.x, punto.y + horizontal.y)
            lineTo(punto.x, punto.y)
            lineTo(punto.x + vertical.x, punto.y + vertical.y)
        }
        drawPath(camino, color, style = trazo)
    }
}
```

Lo que aprendiste en [Canvas](23-canvas.md) y [Animaciones](19-animaciones-compose.md), aplicado. Ideas para personalizar:

- **Color por estado:** verde cuando hay lectura, rojo si el documento está vencido.
- **Forma por modo:** cuadrado para QR, alargado para productos, proporción de tarjeta (85,6 × 54 mm = 1,586) para la cédula.
- **Resaltar el código encontrado:** dibuja su `boundingBox` (ya viene en píxeles de la vista).

### 8.2 Los modos

```kotlin
enum class ModoEscaneo(
    val titulo: String,
    val pista: String,
    val formatos: List<Int>,
    val usaTexto: Boolean,
    val proporcion: Float,          // ancho / alto del marco
    val anchoRelativo: Float,       // qué parte del ancho de la pantalla ocupa
    val continuo: Boolean,          // ¿sigue escaneando después de leer?
) {
    QR("Mesa", "Apunta al QR de la mesa",
        listOf(Barcode.FORMAT_QR_CODE), false, 1f, 0.7f, false),
    PRODUCTO("Producto", "Código de barras del empaque",
        listOf(Barcode.FORMAT_EAN_13, Barcode.FORMAT_EAN_8, Barcode.FORMAT_UPC_A, Barcode.FORMAT_CODE_128),
        false, 2.2f, 0.85f, true),
    DOCUMENTO("Cédula / TI", "Pon el reverso del documento dentro del marco",
        listOf(Barcode.FORMAT_PDF417), true, 1.586f, 0.92f, false),
    REGISTRO_CIVIL("Registro civil", "La parte de arriba del registro, con buena luz",
        emptyList(), true, 0.8f, 0.92f, false),
}
```

Para añadir un modo nuevo (por ejemplo, las guías de envío con `FORMAT_CODE_128`), solo agregas una línea aquí.

### 8.3 Sonido propio y vibración

Un pitido corto con un sonido tuyo (`res/raw/escaner_ok.ogg`, las mismas reglas de nombres que en [Notificaciones](31-notificaciones-push-fcm.md#28-sonidos-personalizados)):

```kotlin
@Singleton
class Pitido @Inject constructor(@ApplicationContext context: Context) {

    private val pool = SoundPool.Builder()
        .setMaxStreams(1)
        .setAudioAttributes(
            AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build()
        )
        .build()
    private val sonido = pool.load(context, R.raw.escaner_ok, 1)

    fun sonar() {
        pool.play(sonido, 0.6f, 0.6f, 1, 0, 1f)
    }
}
```

`SoundPool` carga el sonido en memoria una vez y lo reproduce al instante (con `MediaPlayer` se nota el retraso). Si no quieres un archivo, `ToneGenerator(AudioManager.STREAM_NOTIFICATION, 70).startTone(ToneGenerator.TONE_PROP_BEEP, 120)` da el pitido clásico.

La vibración la pone el `Hapticos` de [Vibración](65-vibracion.md): `Sensacion.Exito` al leer y `Sensacion.Error` si el documento está vencido o la persona es menor de edad.

### 8.4 Zoom automático de ML Kit

ML Kit puede decirte "acércate": si ve un código pequeño, pide más zoom:

```kotlin
val maximo = controller.zoomState.value?.maxZoomRatio ?: 1f

val opciones = BarcodeScannerOptions.Builder()
    .setBarcodeFormats(Barcode.FORMAT_PDF417)
    .setZoomSuggestionOptions(
        ZoomSuggestionOptions.Builder { ratio ->
            controller.setZoomRatio(ratio)
            true                                    // "sí, lo apliqué"
        }
            .setMaxSupportedZoomRatio(maximo)
            .build()
    )
    .build()
```

### 8.5 Otras perillas

| Quiero… | Cómo |
|---|---|
| Cámara frontal (kiosco) | `controller.cameraSelector = CameraSelector.DEFAULT_FRONT_CAMERA` |
| Que no gire la pantalla | `android:screenOrientation="portrait"` en la actividad o `LockScreenOrientation` |
| Pausar sin cerrar la cámara | `controller.clearImageAnalysisAnalyzer()` (la vista previa sigue) |
| Leer códigos en negativo (blanco sobre negro) | ML Kit ya los lee. Si no, invierte el fotograma en tu propio `Analyzer` |
| Que la pantalla no se apague | `Modifier.keepScreenOn()` (o `view.keepScreenOn = true`) mientras escaneas |
| Que nadie haga captura de los datos | `FLAG_SECURE` en la ventana (sección 11) |

---

## 9. Leer una foto de la galería

Para cuando no hay cámara o la persona ya tiene la foto del QR:

```kotlin
class AnalizadorFotos @Inject constructor(@ApplicationContext private val context: Context) {

    suspend fun codigos(uri: Uri, formatos: List<Int>): List<Barcode> {
        val imagen = InputImage.fromFilePath(context, uri)
        val lector = BarcodeScanning.getClient(
            BarcodeScannerOptions.Builder()
                .setBarcodeFormats(formatos.first(), *formatos.drop(1).toIntArray())
                .build()
        )
        return lector.use { it.process(imagen).await() }      // .use cierra el lector al terminar
    }
}
```

```kotlin
val elegir = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
    uri?.let(viewModel::analizarFoto)
}
TextButton(onClick = { elegir.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }) {
    Text("Leer desde una foto")
}
```

El selector de fotos **no necesita permiso**. Aquí no hay marco, así que no filtras por posición.

---

## 10. Proyecto: la recepción TatisNela (MVVM + Hilt)

Tres usos en una sola pantalla:

- **Mesero:** escanea el QR de la mesa (`tatisnela://mesa/4`) y abre el pedido de esa mesa.
- **Bodega:** escanea productos seguidos y suma unidades al inventario.
- **Caja:** escanea la cédula o la TI antes de vender licor. La ley colombiana prohíbe vender bebidas alcohólicas a menores de edad, así que la app solo guarda **"mayor de edad: sí/no"**, nunca la cédula.

```
data/escaner/
    EscanerCamara.kt      ← cámara + ML Kit (Android)
    AnalizadorFotos.kt
    Pitido.kt
domain/escaner/
    Deteccion.kt, Lectura.kt, ModoEscaneo.kt, DocumentoIdentidad.kt
    lectores/ (Lector, LectorMesa, LectorProducto, LectorDocumento, LectorRegistroCivil, LectorGenerico)
    Mrz.kt, CedulaPdf417.kt, RegistroCivil.kt
    Interpretador.kt, Estabilizador.kt
presentation/escaner/
    EscanerViewModel.kt, EscanerScreen.kt, MarcoEscaner.kt, TarjetaLectura.kt
di/EscanerModule.kt
```

### 10.1 Detecciones y lecturas

`Deteccion` es lo que sale de ML Kit, pero **en tipos nuestros**, sin clases de Google. Así el `Interpretador` y el ViewModel se prueban sin cámara:

```kotlin
sealed interface Deteccion {
    class Codigo(val formato: Int, val tipo: Int, val texto: String?, val bytes: ByteArray?) : Deteccion
    data class Texto(val lineas: List<String>) : Deteccion
}

sealed interface Lectura {
    data class Mesa(val numero: Int) : Lectura
    data class Producto(val codigo: String, val colombiano: Boolean) : Lectura
    data class Documento(val datos: DocumentoIdentidad) : Lectura
    data class Enlace(val url: String) : Lectura
    data class Texto(val valor: String) : Lectura
}
```

> `Codigo` es `class` y no `data class` porque tiene un `ByteArray`: en una `data class`, `equals` compararía la referencia del arreglo, no su contenido, y el `Estabilizador` nunca vería dos iguales. Por eso comparamos `Lectura`, que sí son `data class` con tipos simples.

### 10.2 Los lectores: tu punto de personalización

Cada lector sabe leer **una cosa**. Para soportar algo nuevo (el carné de los empleados, las guías de envío), escribes un lector y lo registras. No tocas nada más:

```kotlin
interface Lector {
    val modos: Set<ModoEscaneo>
    val prioridad: Int                  // el número más bajo va primero
    fun leer(d: Deteccion): Lectura?
}

class LectorMesa @Inject constructor() : Lector {
    override val modos = setOf(ModoEscaneo.QR)
    override val prioridad = 0
    private val patron = Regex("""^tatisnela://mesa/(\d{1,3})$""")

    override fun leer(d: Deteccion): Lectura? {
        val texto = (d as? Deteccion.Codigo)?.texto ?: return null
        val numero = patron.find(texto)?.groupValues?.get(1)?.toInt() ?: return null
        return Lectura.Mesa(numero)
    }
}

class LectorProducto @Inject constructor() : Lector {
    override val modos = setOf(ModoEscaneo.PRODUCTO)
    override val prioridad = 0

    override fun leer(d: Deteccion): Lectura? {
        val c = d as? Deteccion.Codigo ?: return null
        val codigo = c.texto ?: return null
        if (c.formato == Barcode.FORMAT_CODE_128) return Lectura.Producto(codigo, colombiano = false)
        if (!eanValido(codigo)) return null
        return Lectura.Producto(codigo, colombiano = codigo.length == 13 && codigo.startsWith("770"))
    }

    /** Dígito de control EAN-8, UPC-A y EAN-13: pesos 3 y 1 empezando por la derecha. */
    private fun eanValido(c: String): Boolean {
        if (c.length !in setOf(8, 12, 13) || !c.all(Char::isDigit)) return false
        val digitos = c.map { it - '0' }
        val suma = digitos.dropLast(1).reversed().mapIndexed { i, d -> if (i % 2 == 0) d * 3 else d }.sum()
        return (10 - suma % 10) % 10 == digitos.last()
    }
}

class LectorDocumento @Inject constructor() : Lector {
    override val modos = setOf(ModoEscaneo.DOCUMENTO)
    override val prioridad = 0

    override fun leer(d: Deteccion): Lectura? = when (d) {
        is Deteccion.Codigo ->
            if (d.formato == Barcode.FORMAT_PDF417) CedulaPdf417.parsear(d.bytes)?.let(Lectura::Documento) else null
        is Deteccion.Texto -> Mrz.buscarTd1(d.lineas)?.let(Lectura::Documento)
    }
}

class LectorRegistroCivil @Inject constructor() : Lector {
    override val modos = setOf(ModoEscaneo.REGISTRO_CIVIL)
    override val prioridad = 0
    override fun leer(d: Deteccion) = (d as? Deteccion.Texto)?.let { RegistroCivil.parsear(it.lineas) }?.let(Lectura::Documento)
}

/** El último recurso: cualquier QR que nadie más entendió. */
class LectorGenerico @Inject constructor() : Lector {
    override val modos = setOf(ModoEscaneo.QR)
    override val prioridad = 100

    override fun leer(d: Deteccion): Lectura? {
        val codigo = d as? Deteccion.Codigo ?: return null
        val texto = codigo.texto ?: return null
        return if (codigo.tipo == Barcode.TYPE_URL) Lectura.Enlace(texto) else Lectura.Texto(texto)
    }
}
```

Hilt los junta en un `Set` con *multibinding*:

```kotlin
@Module
@InstallIn(SingletonComponent::class)
abstract class EscanerModule {
    @Binds @IntoSet abstract fun mesa(l: LectorMesa): Lector
    @Binds @IntoSet abstract fun producto(l: LectorProducto): Lector
    @Binds @IntoSet abstract fun documento(l: LectorDocumento): Lector
    @Binds @IntoSet abstract fun registroCivil(l: LectorRegistroCivil): Lector
    @Binds @IntoSet abstract fun generico(l: LectorGenerico): Lector
}
```

```kotlin
class Interpretador @Inject constructor(lectores: Set<@JvmSuppressWildcards Lector>) {

    private val ordenados = lectores.sortedBy { it.prioridad }

    fun interpretar(d: Deteccion, modo: ModoEscaneo): Lectura? =
        ordenados.asSequence()
            .filter { modo in it.modos }
            .firstNotNullOfOrNull { it.leer(d) }
}
```

> `@JvmSuppressWildcards` es obligatorio: sin él, Kotlin le pasa a Hilt un `Set<? extends Lector>` y Hilt no lo encuentra.

### 10.3 La cámara y ML Kit: `EscanerCamara`

```kotlin
class EscanerCamara(
    context: Context,
    private val onDeteccion: (Deteccion) -> Unit,
) : AutoCloseable {

    val controller = LifecycleCameraController(context).apply {
        setEnabledUseCases(CameraController.IMAGE_ANALYSIS)
        imageAnalysisBackpressureStrategy = ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST
        imageAnalysisResolutionSelector = ResolutionSelector.Builder()
            .setResolutionStrategy(
                ResolutionStrategy(Size(1920, 1080), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)
            )
            .build()
    }

    /** El marco en píxeles de la vista. Lo actualiza la pantalla. */
    var marco: Rect? = null

    private val principal = ContextCompat.getMainExecutor(context)
    private val textos = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
    private var codigos: BarcodeScanner? = null

    fun configurar(modo: ModoEscaneo) {
        detener()
        val lector = modo.formatos.takeIf { it.isNotEmpty() }?.let { f ->
            BarcodeScanning.getClient(
                BarcodeScannerOptions.Builder()
                    .setBarcodeFormats(f.first(), *f.drop(1).toIntArray())
                    .build()
            )
        }
        codigos = lector
        val detectores = buildList<Detector<*>> {
            lector?.let(::add)
            if (modo.usaTexto) add(textos)
        }

        controller.setImageAnalysisAnalyzer(
            principal,
            MlKitAnalyzer(detectores, ImageAnalysis.COORDINATE_SYSTEM_VIEW_REFERENCED, principal) { r ->
                lector?.let { l ->
                    r.getValue(l).orEmpty()
                        .filter { it.boundingBox.dentroDe(marco) }
                        .forEach { onDeteccion(Deteccion.Codigo(it.format, it.valueType, it.rawValue, it.rawBytes)) }
                }
                if (modo.usaTexto) {
                    val lineas = r.getValue(textos)?.textBlocks.orEmpty()
                        .flatMap { it.lines }
                        .filter { it.boundingBox.dentroDe(marco) }
                        .map { it.text }
                    if (lineas.isNotEmpty()) onDeteccion(Deteccion.Texto(lineas))
                }
            }
        )
    }

    fun detener() {
        controller.clearImageAnalysisAnalyzer()
        codigos?.close()
        codigos = null
    }

    override fun close() {
        detener()
        textos.close()
    }
}
```

Por qué está aquí y no en el ViewModel: el controlador necesita un `Context` y vive mientras la pantalla está abierta. Un ViewModel que guarda la cámara la mantendría encendida al rotar o al irse a otra pantalla.

### 10.4 El estado

```kotlin
data class EscanerUi(
    val modo: ModoEscaneo = ModoEscaneo.QR,
    val pausado: Boolean = false,
    val linterna: Boolean = false,
    val lectura: Lectura? = null,
    val unidades: Map<String, Int> = emptyMap(),        // inventario: código → cuántas
)
```

### 10.5 El ViewModel

```kotlin
@HiltViewModel
class EscanerViewModel @Inject constructor(
    private val interpretador: Interpretador,
    private val analizadorFotos: AnalizadorFotos,
    private val hapticos: Hapticos,
    private val pitido: Pitido,
) : ViewModel() {

    private val _ui = MutableStateFlow(EscanerUi())
    val ui: StateFlow<EscanerUi> = _ui.asStateFlow()

    private val estabilizador = Estabilizador<Lectura>(necesarias = 2)
    private var ultima: Lectura? = null
    private var cuando = 0L

    fun onDeteccion(d: Deteccion) {
        val estado = _ui.value
        if (estado.pausado) return
        val lectura = interpretador.interpretar(d, estado.modo) ?: return

        // Antirrebote: mientras el mismo código siga frente a la cámara, no cuenta otra vez
        val ahora = SystemClock.elapsedRealtime()
        if (lectura == ultima && ahora - cuando < 2_000) {
            cuando = ahora                                   // sigue ahí: alargamos la espera
            return
        }

        val firme = estabilizador.confirmar(lectura) ?: return
        ultima = firme
        cuando = ahora
        estabilizador.reiniciar()                            // listo para la siguiente
        aceptar(firme)
    }

    private fun aceptar(lectura: Lectura) {
        val alerta = lectura is Lectura.Documento && (
            lectura.datos.vence?.isBefore(LocalDate.now()) == true ||
            (_ui.value.modo == ModoEscaneo.DOCUMENTO && !lectura.datos.esMayorDeEdad())
        )
        _ui.update { s ->
            s.copy(
                lectura = lectura,
                pausado = !s.modo.continuo,
                unidades = if (lectura is Lectura.Producto)
                    s.unidades + (lectura.codigo to (s.unidades[lectura.codigo] ?: 0) + 1)
                else s.unidades,
            )
        }
        pitido.sonar()
        viewModelScope.launch { hapticos.sentir(if (alerta) Sensacion.Error else Sensacion.Exito) }
    }

    fun cambiarModo(modo: ModoEscaneo) {
        estabilizador.reiniciar()
        _ui.update { it.copy(modo = modo, lectura = null, pausado = false) }
    }

    fun alternarLinterna() = _ui.update { it.copy(linterna = !it.linterna) }

    /** "Escanear otro": limpia la lectura (y los datos personales) de la memoria. */
    fun seguir() {
        estabilizador.reiniciar()
        ultima = null
        _ui.update { it.copy(lectura = null, pausado = false) }
    }

    fun analizarFoto(uri: Uri) = viewModelScope.launch {
        val modo = _ui.value.modo
        if (modo.formatos.isEmpty()) return@launch
        runCatching { analizadorFotos.codigos(uri, modo.formatos) }
            .getOrDefault(emptyList())
            .firstNotNullOfOrNull { b ->
                interpretador.interpretar(Deteccion.Codigo(b.format, b.valueType, b.rawValue, b.rawBytes), modo)
            }
            ?.let(::aceptar)
            ?: hapticos.sentir(Sensacion.Error)
    }
}
```

### 10.6 La pantalla

```kotlin
@Composable
fun EscanerScreen(viewModel: EscanerViewModel = hiltViewModel(), onMesa: (Int) -> Unit = {}) {
    PedirPermisos(
        solicitud = SolicitudPermiso(
            permisos = listOf(Manifest.permission.CAMERA),
            titulo = "Cámara",
            porQue = "La usamos solo para leer códigos y documentos. No guardamos fotos."
        )
    ) {
        val ui by viewModel.ui.collectAsStateWithLifecycle()
        EscanerContenido(
            ui = ui,
            onDeteccion = viewModel::onDeteccion,
            onModo = viewModel::cambiarModo,
            onLinterna = viewModel::alternarLinterna,
            onSeguir = viewModel::seguir,
            onFoto = viewModel::analizarFoto,
            onMesa = onMesa,
        )
    }
}

@Composable
private fun EscanerContenido(
    ui: EscanerUi,
    onDeteccion: (Deteccion) -> Unit,
    onModo: (ModoEscaneo) -> Unit,
    onLinterna: () -> Unit,
    onSeguir: () -> Unit,
    onFoto: (Uri) -> Unit,
    onMesa: (Int) -> Unit,
) {
    val context = LocalContext.current
    val alDetectar by rememberUpdatedState(onDeteccion)
    val escaner = remember { EscanerCamara(context) { alDetectar(it) } }
    DisposableEffect(Unit) { onDispose { escaner.close() } }

    // Encender o apagar el análisis según el modo y la pausa
    LaunchedEffect(ui.modo, ui.pausado) {
        if (ui.pausado) escaner.detener() else escaner.configurar(ui.modo)
    }
    LaunchedEffect(ui.linterna) { escaner.controller.enableTorch(ui.linterna) }   // si la cámara aún no arrancó, no hace nada

    // Un documento en pantalla: sin capturas
    if (ui.lectura is Lectura.Documento) PantallaSegura()

    val elegir = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        uri?.let(onFoto)
    }

    Box(Modifier.fillMaxSize().background(Color.Black).keepScreenOn()) {
        VistaCamara(escaner.controller, Modifier.fillMaxSize())
        MarcoEscaner(
            modo = ui.modo,
            activo = !ui.pausado,
            onMarco = { escaner.marco = it },
            modifier = Modifier.fillMaxSize(),
        )

        // Arriba: la pista y la linterna
        Row(
            Modifier.fillMaxWidth().statusBarsPadding().padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(ui.modo.pista, color = Color.White, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            FilledTonalButton(onClick = onLinterna) { Text(if (ui.linterna) "Linterna: sí" else "Linterna: no") }
        }

        // Abajo: el resultado o los modos
        Column(Modifier.align(Alignment.BottomCenter).navigationBarsPadding().padding(16.dp)) {
            ui.lectura?.let { lectura ->
                TarjetaLectura(lectura, unidades = ui.unidades, onSeguir = onSeguir, onMesa = onMesa)
                Spacer(Modifier.height(12.dp))
            }
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                ModoEscaneo.entries.forEach { m ->
                    FilterChip(selected = m == ui.modo, onClick = { onModo(m) }, label = { Text(m.titulo) })
                }
                AssistChip(
                    onClick = { elegir.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
                    label = { Text("Desde una foto") }
                )
            }
        }
    }
}

@Composable
private fun PantallaSegura() {
    val activity = LocalActivity.current
    DisposableEffect(activity) {
        activity?.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        onDispose { activity?.window?.clearFlags(WindowManager.LayoutParams.FLAG_SECURE) }
    }
}
```

`rememberUpdatedState` evita que `EscanerCamara` se quede con una lambda vieja si el `onDeteccion` cambia, sin tener que recrear la cámara.

### 10.7 La tarjeta del resultado

```kotlin
@Composable
fun TarjetaLectura(lectura: Lectura, unidades: Map<String, Int>, onSeguir: () -> Unit, onMesa: (Int) -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            when (lectura) {
                is Lectura.Mesa -> {
                    Text("Mesa ${lectura.numero}", style = MaterialTheme.typography.headlineSmall)
                    Button(onClick = { onMesa(lectura.numero) }) { Text("Abrir pedido") }
                }
                is Lectura.Producto -> {
                    Text(lectura.codigo, style = MaterialTheme.typography.titleLarge, fontFamily = FontFamily.Monospace)
                    Text("Unidades: ${unidades[lectura.codigo] ?: 0}" + if (lectura.colombiano) " · Hecho en Colombia" else "")
                }
                is Lectura.Documento -> DatosDocumento(lectura.datos)
                is Lectura.Enlace -> Text(lectura.url)
                is Lectura.Texto -> Text(lectura.valor)
            }
            if (lectura !is Lectura.Producto) {
                OutlinedButton(onClick = onSeguir) { Text("Escanear otro") }
            }
        }
    }
}

@Composable
private fun DatosDocumento(d: DocumentoIdentidad) {
    val hoy = LocalDate.now()
    val vencido = d.vence?.isBefore(hoy) == true
    Text(d.tipo.nombre, style = MaterialTheme.typography.labelLarge)
    Text("${d.nombres} ${d.apellidos}".trim().ifEmpty { "Completa el nombre" }, style = MaterialTheme.typography.titleLarge)
    Text("Número: ${d.numero.ifEmpty { "—" }}")
    d.edad(hoy)?.let { edad ->
        val mayor = d.esMayorDeEdad(hoy)
        Text(
            if (mayor) "$edad años · Mayor de edad ✓" else "$edad años · Menor de edad: no vender licor",
            color = if (mayor) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error,
        )
    }
    if (vencido) Text("Documento vencido", color = MaterialTheme.colorScheme.error)
    Text("Leído con ${d.fuente}. Revisa el nombre antes de guardar.", style = MaterialTheme.typography.bodySmall)
}
```

### 10.8 Probar sin teléfono

Lo mejor de separar `Interpretador`, `Mrz` y `CedulaPdf417`: se prueban con JUnit en milisegundos ([Pruebas](47-pruebas.md)).

```kotlin
class MrzTest {

    private val l1 = "ICCOL000123456511001<<<<<<<<<<"
    private val l2 = "9504121F3504129COL1012345678<2"
    private val l3 = "PEREZ<GOMEZ<<ANA<MARIA<<<<<<<<"

    @Test fun `digito de control`() {
        assertEquals('1', Mrz.digitoControl("950412"))
    }

    @Test fun `lee una MRZ colombiana`() {
        val doc = Mrz.parsearTd1(l1, l2, l3)!!
        assertEquals("1012345678", doc.numero)
        assertEquals("PEREZ GOMEZ", doc.apellidos)
        assertEquals("ANA MARIA", doc.nombres)
        assertEquals(LocalDate.of(1995, 4, 12), doc.nacimiento)
    }

    @Test fun `corrige la O que el OCR confundio con cero`() {
        val conErrores = l2.replaceFirst('0', 'O')                     // "95O412…"
        assertNotNull(Mrz.parsearTd1(l1, conErrores, l3))
    }

    @Test fun `rechaza si un digito cambia`() {
        val mala = l2.replaceRange(0, 1, "8")                           // 850412: el control ya no cuadra
        assertNull(Mrz.parsearTd1(l1, mala, l3))
    }
}
```

Para el PDF417, arma un `ByteArray` de prueba con los campos en sus posiciones:

```kotlin
private fun cedulaFalsa(): ByteArray {
    val b = ByteArray(531)                                              // todo 0x00
    fun poner(desde: Int, texto: String) = texto.toByteArray(Charsets.ISO_8859_1).copyInto(b, desde)
    poner(48, "0001234567"); poner(58, "PEREZ"); poner(81, "GOMEZ")
    poner(104, "ANA"); poner(127, "MARIA"); poner(151, "F")
    poner(152, "19950412"); poner(166, "O+")
    return b
}

@Test fun `lee el PDF417 de la cedula amarilla`() {
    val doc = CedulaPdf417.parsear(cedulaFalsa())!!
    assertEquals("1234567", doc.numero)
    assertEquals("O+", doc.rh)
}
```

> Usa **datos inventados** en las pruebas. Nunca subas a Git la lectura de una cédula real, ni la tuya.

---

## 11. Datos personales: lo que exige la ley

En Colombia, la **Ley 1581 de 2012** (*habeas data*) protege los datos personales. Un número de cédula, una fecha de nacimiento o un RH son datos personales, y los de un menor de edad tienen protección especial. En la práctica, para tu app:

1. **Autorización:** antes de escanear un documento, informa para qué lo usas y pide aceptación (un texto claro y una casilla basta en muchos casos).
2. **Finalidad:** usa el dato solo para lo que dijiste. Si es para verificar la edad, guarda `mayorDeEdad = true` y descarta el resto.
3. **Mínimo necesario:** no guardes la foto del documento. `MlKitAnalyzer` trabaja en memoria y no escribe nada en disco.
4. **Nada en el Logcat:** por eso `DocumentoIdentidad.toString()` oculta el número. Revisa también Crashlytics y tus `Log.d`.
5. **Si tienes que guardar,** cifra la base de datos y define cuándo se borra.
6. **Sin capturas:** `FLAG_SECURE` mientras se ven los datos (sección 10.6).
7. **Google Play:** declara los "identificadores personales" en la sección *Seguridad de los datos* y explica el uso de la cámara ([Publicar](48-publicar-play.md)).

> Esto es una guía práctica, no asesoría legal. Si tu app guarda documentos de clientes, consulta con alguien que conozca la norma.

---

## 12. Extra: crear tus propios códigos QR

TatisNela imprime un QR por mesa. Con `zxing-core` lo generas en la app:

```kotlin
fun qrBitmap(texto: String, lado: Int = 512): Bitmap {
    val matriz = QRCodeWriter().encode(
        texto, BarcodeFormat.QR_CODE, lado, lado,
        mapOf(
            EncodeHintType.MARGIN to 1,
            EncodeHintType.ERROR_CORRECTION to ErrorCorrectionLevel.M,     // aguanta ~15 % de daño
            EncodeHintType.CHARACTER_SET to "UTF-8",
        )
    )
    val pixeles = IntArray(lado * lado) { i ->
        if (matriz[i % lado, i / lado]) android.graphics.Color.BLACK else android.graphics.Color.WHITE
    }
    return Bitmap.createBitmap(pixeles, lado, lado, Bitmap.Config.ARGB_8888)
}

@Composable
fun QrMesa(numero: Int) {
    val imagen = remember(numero) { qrBitmap("tatisnela://mesa/$numero").asImageBitmap() }
    Image(imagen, contentDescription = "Código QR de la mesa $numero", modifier = Modifier.size(240.dp))
}
```

Consejos para tus QR:

- **Un esquema propio** (`tatisnela://…`) hace que tu `LectorMesa` reconozca los suyos y descarte los demás. Y sirve como [deep link](42-deep-links.md).
- **Corrección `H`** (30 %) si vas a poner el logo en el centro.
- **No confíes en el contenido.** Cualquiera puede imprimir un QR que diga `tatisnela://cupon/GRATIS`. Si el QR vale dinero, que lleve un identificador y que el **servidor** decida si es válido.

---

## 13. Sin el controlador: CameraX "a mano"

Si necesitas más control (varias cámaras, efectos, `VideoCapture` a la vez), armas los casos de uso tú mismo como en [Fotos](32-camarax-fotos.md):

```kotlin
val analisis = ImageAnalysis.Builder()
    .setResolutionSelector(selector1080p)
    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
    .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_YUV_420_888)    // el que ML Kit lee mejor
    .build()
    .apply {
        setAnalyzer(
            executor,
            MlKitAnalyzer(listOf(lector), ImageAnalysis.COORDINATE_SYSTEM_ORIGINAL, executor) { r -> /* … */ }
        )
    }

provider.bindToLifecycle(lifecycleOwner, CameraSelector.DEFAULT_BACK_CAMERA, preview, analisis)
```

La diferencia: sin `PreviewView`, no hay `VIEW_REFERENCED`. Las cajas llegan en píxeles del sensor (`ORIGINAL`) y para filtrar por el marco tienes que traducir tú las coordenadas (rotación + escala + recorte). Por eso, para un escáner, el controlador es la opción cómoda.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Cámara lista con zoom y enfoque | `LifecycleCameraController` + `PreviewView` (en `AndroidView`) |
| Solo análisis, sin foto ni video | `setEnabledUseCases(CameraController.IMAGE_ANALYSIS)` |
| Buena resolución para documentos | `imageAnalysisResolutionSelector` con 1920 × 1080 |
| No hacer cola de fotogramas | `STRATEGY_KEEP_ONLY_LATEST` |
| Analizar con ML Kit sin cerrar imágenes a mano | `MlKitAnalyzer(detectores, VIEW_REFERENCED, executor) { … }` |
| Leer QR, PDF417, EAN… | `BarcodeScanning.getClient(opciones con setBarcodeFormats)` |
| Leer texto | `TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)` |
| Leer solo lo del marco | Mismo `Rect` para dibujar y para `boundingBox.dentroDe(marco)` |
| Cédula amarilla | PDF417 + `rawBytes` + posiciones fijas |
| Cédula digital y TI digital | OCR + MRZ TD1 + dígitos de control (7, 3, 1) |
| Registro civil | OCR + `Regex` para NUIP e indicativo serial |
| Evitar lecturas falsas y repetidas | `Estabilizador` (2 iguales) + antirrebote de 2 s |
| Marco con agujero y línea | `clipPath(…, ClipOp.Difference)` + `rememberInfiniteTransition` |
| Sonido y vibración propios | `SoundPool` con `res/raw` + `Hapticos` |
| Zoom automático | `setZoomSuggestionOptions(ZoomSuggestionOptions…)` |
| Leer de una foto | `PickVisualMedia` + `InputImage.fromFilePath` |
| Crear un QR | `QRCodeWriter().encode(…)` de `zxing-core` |
| Nuevos tipos de código | Un `Lector` más con `@Binds @IntoSet` |

---

## Errores comunes

| Error | Qué pasa | Solución |
|---|---|---|
| Usar `rawValue` para el PDF417 | Las posiciones se corren y los nombres salen cortados | `rawBytes` + `Charsets.ISO_8859_1` |
| `VIEW_REFERENCED` sin `previewView.controller = controller` | Las detecciones llegan vacías | Conecta el controlador a la `PreviewView` |
| Marco dibujado con un cálculo y filtro con otro | Lee códigos fuera del marco o no lee los de dentro | Una sola función `marcoPara()` para los dos |
| Activar todos los formatos | Más lento y más lecturas falsas | `setBarcodeFormats` con solo los que usas |
| OCR encendido en el modo QR | El teléfono se calienta y va lento | Activa `TextRecognizer` solo en documentos |
| Aceptar la primera lectura del OCR | Nombres con letras cambiadas | Dígitos de control + `Estabilizador` + confirmar nombres |
| Guardar la `LifecycleCameraController` en el ViewModel | Fuga de memoria y cámara encendida al salir | Créalo en la pantalla con `remember` y ciérralo en `onDispose` |
| No cerrar el `BarcodeScanner` al cambiar de modo | Fuga de memoria del detector | `detener()` cierra el anterior antes de crear el nuevo |
| `data class` con `ByteArray` | `equals` nunca da `true` | `class` para la detección, `data class` para la lectura |
| Imprimir el documento en el Logcat | Datos personales en los registros y en Crashlytics | `toString()` que oculta el número |
| Creer que leer el código verifica la identidad | Aceptas documentos falsos | Leer ≠ verificar. Mira la foto o usa un servicio autorizado |
| Documento muy cerca de la cámara | Borroso, no enfoca | Aléjalo y usa zoom 1,5x a 2x |

---

## Ejercicios

1. **Resaltar el código.** Dibuja el `boundingBox` del código detectado encima de la cámara, en verde si está dentro del marco y en gris si está fuera.
2. **Guías de envío.** Añade el modo `GUIA` con `FORMAT_CODE_128` y un `LectorGuia` que acepte solo códigos que empiecen por `TN-`. Regístralo con `@IntoSet` sin tocar el `Interpretador`.
3. **Wi-Fi del restaurante.** Genera con `zxing` un QR `WIFI:T:WPA;S:TatisNela;P:clave;;` y haz que el escáner muestre la red y la clave cuando lee un `TYPE_WIFI`.
4. **Pasaportes.** Implementa `Mrz.buscarTd3()` para pasaportes: 2 líneas de 44. Línea 2: número 0–8 + control 9, nacionalidad 10–12, nacimiento 13–18 + control 19, sexo 20, vencimiento 21–26 + control 27, número personal 28–41 + control 42, y el compuesto en 43 (sobre 0–9, 13–19 y 21–42).
5. **Verificar edad sin guardar nada.** Haz que la caja guarde en Room solo `fecha`, `mayorDeEdad` y `fuente`. Comprueba con el *Database Inspector* que no queda ningún número de documento.
6. **Pruebas.** Escribe pruebas para `LectorProducto` con un EAN-13 válido (`7702004003508`) y uno con el último dígito cambiado.
7. **Autorización.** Antes de abrir el modo documento por primera vez, muestra un diálogo con la finalidad (Ley 1581) y guarda la aceptación en [DataStore](06-datastore.md).

---

## Fuentes

- [ML Kit: escanear códigos de barras en Android](https://developers.google.com/ml-kit/vision/barcode-scanning/android)
- [ML Kit: reconocer texto en Android](https://developers.google.com/ml-kit/vision/text-recognition/v2/android)
- [CameraX: ML Kit Analyzer](https://developer.android.com/media/camera/camerax/mlkitanalyzer)
- [CameraX: analizar imágenes](https://developer.android.com/media/camera/camerax/analyze)
- [`LifecycleCameraController`](https://developer.android.com/reference/androidx/camera/view/LifecycleCameraController)
- [`MlKitAnalyzer`](https://developer.android.com/reference/androidx/camera/mlkit/vision/MlKitAnalyzer)
- [Ejemplo oficial CameraX + ML Kit](https://github.com/android/camera-samples/tree/main/CameraX-MLKit)
- [Notas de versión de CameraX](https://developer.android.com/jetpack/androidx/releases/camerax)
- [ICAO Doc 9303: documentos de viaje de lectura mecánica (MRZ)](https://www.icao.int/publications/pages/publication.aspx?docnum=9303)
- [Lector de la MRZ de la cédula colombiana (comunidad)](https://github.com/Eitol/colombian_cedula_mrz_reader)
- [Lector del PDF417 de la cédula colombiana (comunidad)](https://github.com/Eitol/colombian-cedula-reader)
- [Registraduría: folleto de la cédula digital](https://www.registraduria.gov.co/IMG/pdf/20210521_folleto-cedula-digital.pdf)
- [ZXing (generar códigos)](https://github.com/zxing/zxing)
- [Ley 1581 de 2012 (protección de datos personales)](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981)
- [GS1 Colombia (códigos 770)](https://www.gs1co.org/)
