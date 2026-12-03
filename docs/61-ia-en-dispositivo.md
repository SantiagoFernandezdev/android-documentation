# IA en el teléfono: ML Kit y Gemini Nano

> IA que corre **dentro del teléfono**, sin internet, gratis y sin que los datos salgan del dispositivo. Primero **ML Kit**, las herramientas listas de Google: leer texto de una foto, escanear códigos QR, traducir sin conexión, detectar el idioma y escanear documentos. Después, **Gemini Nano** con la **Prompt API** de ML Kit, un modelo generativo pequeño que vive en el teléfono. Y al final, cómo combinarlo con la nube (**modo híbrido**).
> Proyecto: el **escáner de la cocina**: lee la factura del proveedor, saca los ingredientes con Nano (o con la nube si el teléfono no tiene Nano), traduce el menú al inglés y escanea el QR de cada mesa.
> Tema anterior: [IA en la nube con Gemini](60-ia-gemini.md). Siguiente: [WebSockets y tiempo real](62-websockets.md).

---

## 1. La idea: dos familias de IA en el teléfono

| | ML Kit clásico | Gemini Nano (ML Kit GenAI) |
|---|---|---|
| Qué es | Modelos **especializados**: uno lee texto, otro códigos… | Un modelo **generativo** pequeño: le hablas con un prompt |
| Teléfonos | **Casi todos** (Android 5+ / 6+) | Solo los compatibles con **AICore** (Pixel 9 en adelante, Galaxy S25, otros recientes) |
| Estado | Estable desde hace años | Prompt API en **beta** |
| Ejemplos | OCR, QR, traducción, idioma, documentos | Resumir, extraer datos, reescribir, describir una foto |
| Tamaño | Pequeño (o nada, si lo da Play Services) | Lo descarga el sistema, compartido entre apps |

![La app usa ML Kit y Gemini Nano dentro del teléfono; la nube solo si hace falta](../assets/img/ia-nube-telefono.svg)

### 1.1 "Incluido" o "de Play Services"

Muchos modelos de ML Kit vienen en dos sabores:

- **Incluido** (*bundled*): el modelo va **dentro de tu APK**. Funciona desde el primer segundo, pero la app pesa más.
- **De Google Play Services** (*unbundled*): Play Services lo descarga y lo comparte entre apps. Tu APK no crece, pero la primera vez hay que esperar la descarga.

Para aprender, usa el incluido. Para publicar, el de Play Services suele ser mejor.

### 1.2 Las dependencias

```toml
# gradle/libs.versions.toml
[versions]
mlkitTextRecognition = "16.0.1"
codeScanner = "16.1.0"
mlkitTranslate = "17.0.3"
mlkitLanguageId = "17.0.6"
documentScanner = "16.0.0"
genaiPrompt = "1.0.0-beta5"
coroutinesPlayServices = "1.10.2"

[libraries]
mlkit-text-recognition = { group = "com.google.mlkit", name = "text-recognition", version.ref = "mlkitTextRecognition" }
play-services-code-scanner = { group = "com.google.android.gms", name = "play-services-code-scanner", version.ref = "codeScanner" }
mlkit-translate = { group = "com.google.mlkit", name = "translate", version.ref = "mlkitTranslate" }
mlkit-language-id = { group = "com.google.mlkit", name = "language-id", version.ref = "mlkitLanguageId" }
play-services-document-scanner = { group = "com.google.android.gms", name = "play-services-mlkit-document-scanner", version.ref = "documentScanner" }
mlkit-genai-prompt = { group = "com.google.mlkit", name = "genai-prompt", version.ref = "genaiPrompt" }
kotlinx-coroutines-play-services = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-play-services", version.ref = "coroutinesPlayServices" }
```

Solo añade las que uses. Las APIs clásicas de ML Kit devuelven un `Task`; con `kotlinx-coroutines-play-services` lo esperas con `.await()`, igual que en [Firebase](46-firebase.md).

---

## 2. Leer texto de una foto (OCR)

El reconocimiento de texto convierte una foto (una factura, un letrero, una carta) en `String`.

```kotlin
class LectorTexto @Inject constructor(@ApplicationContext private val context: Context) {

    private val reconocedor = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)

    suspend fun leer(uri: Uri): Text {   // com.google.mlkit.vision.text.Text
        val imagen = InputImage.fromFilePath(context, uri)   // también: fromBitmap(bitmap, rotacion)
        return reconocedor.process(imagen).await()
    }
}
```

El resultado `Text` viene organizado en **bloques**, **líneas** y **elementos** (palabras), cada uno con su posición en la foto:

```kotlin
val resultado = lectorTexto.leer(uri)
println(resultado.text)                          // todo el texto

for (bloque in resultado.textBlocks) {
    for (linea in bloque.lines) {
        println("${linea.text}  @ ${linea.boundingBox}")   // la caja donde está en la foto
    }
}
```

> `DEFAULT_OPTIONS` reconoce alfabeto latino (español, inglés…). Hay opciones para chino, japonés, coreano y devanagari con otras librerías.

### 2.1 En vivo con CameraX

Con el `ImageAnalysis` de [CameraX](32-camarax-fotos.md) puedes leer texto mientras apuntas:

```kotlin
imageAnalysis.setAnalyzer(executor) { proxy ->
    val mediaImage = proxy.image ?: run { proxy.close(); return@setAnalyzer }
    val imagen = InputImage.fromMediaImage(mediaImage, proxy.imageInfo.rotationDegrees)
    reconocedor.process(imagen)
        .addOnSuccessListener { onTexto(it.text) }
        .addOnCompleteListener { proxy.close() }      // ¡siempre cerrar!
}
```

---

## 3. Escanear códigos QR sin pedir permiso de cámara

El **escáner de códigos de Google** abre su propia pantalla de cámara (la de Play Services), así **tu app no necesita el permiso de cámara**.

```kotlin
class EscanerQr @Inject constructor(@ApplicationContext private val context: Context) {

    private val opciones = GmsBarcodeScannerOptions.Builder()
        .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
        .enableAutoZoom()
        .build()

    /** Devuelve el texto del QR o null si la persona cancela. */
    suspend fun escanear(): String? = try {
        GmsBarcodeScanning.getClient(context, opciones).startScan().await().rawValue
    } catch (e: MlKitException) {
        null
    }
}
```

Ejemplo TatisNela: cada mesa tiene un QR con `tatisnela://mesa/4`. El mesero lo escanea y el pedido se asigna a esa mesa (como en [Deep links](42-deep-links.md)).

> Si quieres **tu propia** pantalla de cámara (por ejemplo, escanear muchos códigos seguidos), usa `com.google.mlkit:barcode-scanning` con CameraX. Ahí sí necesitas el permiso de cámara. Lo hacemos paso a paso en [Escáner de códigos y documentos](66-escaner-codigos-documentos.md).

---

## 4. Detectar el idioma y traducir sin internet

### 4.1 ¿En qué idioma está?

```kotlin
val idioma = LanguageIdentification.getClient().identifyLanguage("Where is the bathroom?").await()
// "en"  ("und" si no está seguro)
```

### 4.2 Traducir

La traducción descarga un modelo de ~30 MB **por idioma** la primera vez. Después funciona **sin internet**.

```kotlin
class TraductorMenu @Inject constructor() {

    private val traductor = Translation.getClient(
        TranslatorOptions.Builder()
            .setSourceLanguage(TranslateLanguage.SPANISH)
            .setTargetLanguage(TranslateLanguage.ENGLISH)
            .build()
    )

    suspend fun prepararModelo() {
        val condiciones = DownloadConditions.Builder().requireWifi().build()   // no gastar datos
        traductor.downloadModelIfNeeded(condiciones).await()
    }

    suspend fun traducir(texto: String): String = traductor.translate(texto).await()

    fun cerrar() = traductor.close()
}
```

```kotlin
traductorMenu.prepararModelo()
traductorMenu.traducir("Ajiaco santafereño con mazorca y alcaparras")
// "Santafereño ajiaco with corn on the cob and capers"
```

- Llama a `close()` cuando ya no lo uses (por ejemplo, en `onCleared()` del ViewModel).
- La calidad es buena para frases cortas. Para textos largos y elegantes, la nube ([Gemini](60-ia-gemini.md)) traduce mejor.

---

## 5. Escanear documentos

El **escáner de documentos** abre una pantalla completa de Play Services que detecta los bordes, recorta, endereza y quita sombras. Tampoco pide permiso de cámara.

```kotlin
@Composable
fun BotonEscanearFactura(onEscaneado: (Uri) -> Unit) {
    val activity = LocalActivity.current ?: return
    val opciones = remember {
        GmsDocumentScannerOptions.Builder()
            .setGalleryImportAllowed(true)
            .setPageLimit(3)
            .setResultFormats(GmsDocumentScannerOptions.RESULT_FORMAT_JPEG, GmsDocumentScannerOptions.RESULT_FORMAT_PDF)
            .setScannerMode(GmsDocumentScannerOptions.SCANNER_MODE_FULL)
            .build()
    }
    val lanzador = rememberLauncherForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) { r ->
        if (r.resultCode == Activity.RESULT_OK) {
            val resultado = GmsDocumentScanningResult.fromActivityResultIntent(r.data)
            resultado?.pages?.firstOrNull()?.imageUri?.let(onEscaneado)
        }
    }

    Button(onClick = {
        GmsDocumentScanning.getClient(opciones).getStartScanIntent(activity)
            .addOnSuccessListener { lanzador.launch(IntentSenderRequest.Builder(it).build()) }
    }) { Text("Escanear factura") }
}
```

`resultado.pdf?.uri` te da el PDF con todas las páginas, listo para guardar o compartir.

---

## 6. Gemini Nano: IA generativa dentro del teléfono

**Gemini Nano** es la versión pequeña de Gemini. No la incluyes en tu APK: vive en **AICore**, un servicio del sistema que la descarga y la comparte entre apps. Tú le hablas con la **Prompt API** de ML Kit.

| Bueno para | No tan bueno para |
|---|---|
| Extraer datos de un texto ("¿cuál es el total?") | Respuestas largas (más de ~4.000 tokens de salida) |
| Resumir una reseña o un pedido | Conocimiento del mundo muy específico |
| Reescribir un mensaje con otro tono | Prompts de entrada enormes (máx. ~4.000 tokens de entrada) |
| Describir o clasificar una foto | Teléfonos viejos (no está disponible) |

### 6.1 Requisitos

- `minSdk` 26 o más.
- Un teléfono con **AICore** y Gemini Nano. No funciona en teléfonos con **bootloader desbloqueado**.
- El emulador normal **no** tiene Nano. Prueba en un teléfono real compatible.
- AICore pone una **cuota** por app: no la llames en bucle.

### 6.2 ¿Está disponible?

Antes de mostrar cualquier botón de IA, pregunta:

```kotlin
val modeloNano = Generation.getClient()

when (modeloNano.checkStatus()) {
    FeatureStatus.AVAILABLE -> { /* listo para usar */ }
    FeatureStatus.DOWNLOADABLE -> { /* se puede descargar */ }
    FeatureStatus.DOWNLOADING -> { /* se está descargando */ }
    FeatureStatus.UNAVAILABLE -> { /* este teléfono no tiene Nano: usa la nube o esconde el botón */ }
}
```

### 6.3 Descargar el modelo

```kotlin
modeloNano.download().collect { estado ->
    when (estado) {
        is DownloadStatus.DownloadStarted -> mostrar("Descargando el modelo…")
        is DownloadStatus.DownloadProgress -> mostrar("Descargando…")
        is DownloadStatus.DownloadCompleted -> mostrar("¡Listo!")
        is DownloadStatus.DownloadFailed -> mostrar("No se pudo descargar")
    }
}
```

Fíjate: `DownloadStatus` es una jerarquía **sellada** ([Clases y sealed](59-kotlin-clases.md)), por eso el `when` no necesita `else`.

### 6.4 Preguntar

```kotlin
val respuesta = modeloNano.generateContent("Escribe un saludo corto para un cliente que cumple años")
println(respuesta.candidates.first().text)
```

Con opciones:

```kotlin
val respuesta = modeloNano.generateContent(
    generateContentRequest(TextPart("Resume en una línea: $resena")) {
        temperature = 0.2f      // preciso
        topK = 10
        maxOutputTokens = 100
    }
)
```

En vivo (streaming), con un `Flow`:

```kotlin
modeloNano.generateContentStream("Inventa un nombre para un postre con arequipe").collect { pedazo ->
    texto += pedazo.candidates.first().text
}
```

Con imágenes (hasta 10 por petición):

```kotlin
val respuesta = modeloNano.generateContent(
    generateContentRequest(ImagePart(fotoPlato), TextPart("¿Qué plato es? Responde solo el nombre.")) { }
)
```

> **Calentar** el modelo: `modeloNano.warmup()` lo carga en memoria antes de que la persona pregunte. La primera respuesta llega más rápido.

### 6.5 Contar tokens

```kotlin
val tokens = modeloNano.countTokens(generateContentRequest(TextPart(textoLargo)) { }).totalTokens
if (tokens > 3_500) { /* recorta el texto o usa la nube */ }
```

### 6.6 Las otras APIs de ML Kit GenAI

Además de la Prompt API (libre), hay APIs listas para tareas concretas que también usan Nano. Son más fáciles, pero con menos idiomas:

| API | Qué hace | Artefacto |
|---|---|---|
| Summarization | Resume un texto en viñetas | `genai-summarization` |
| Proofreading | Corrige ortografía y gramática | `genai-proofreading` |
| Rewriting | Reescribe con otro tono (formal, corto, con emojis…) | `genai-rewriting` |
| Image description | Describe una foto en una frase | `genai-image-description` |

Están en `1.0.0-beta1` y soportan pocos idiomas (empezaron por inglés, japonés y coreano). Revisa la [guía de ML Kit GenAI](https://developers.google.com/ml-kit/genai) antes de usarlas en español. Para español, la **Prompt API** con buenas instrucciones suele ir mejor.

---

## 7. Híbrido: Nano si se puede, nube si no

La mayoría de tus clientes **no** tendrán un teléfono con Nano. La solución es una **interfaz** con dos implementaciones (como en [Clases](59-kotlin-clases.md)):

```kotlin
interface ExtractorIA {
    suspend fun extraer(prompt: String): String
}

class ExtractorNano @Inject constructor() : ExtractorIA {
    private val modelo = Generation.getClient()
    suspend fun disponible() = modelo.checkStatus() == FeatureStatus.AVAILABLE
    override suspend fun extraer(prompt: String) =
        modelo.generateContent(generateContentRequest(TextPart(prompt)) { temperature = 0.1f })
            .candidates.first().text.orEmpty()
}

class ExtractorNube @Inject constructor(@Named("extractor") private val modelo: GenerativeModel) : ExtractorIA {
    override suspend fun extraer(prompt: String) = modelo.generateContent(prompt).text.orEmpty()
}

class ExtractorHibrido @Inject constructor(
    private val nano: ExtractorNano,
    private val nube: ExtractorNube,
) : ExtractorIA {
    override suspend fun extraer(prompt: String): String =
        if (nano.disponible()) {
            runCatching { nano.extraer(prompt) }.getOrElse { nube.extraer(prompt) }   // si Nano falla, nube
        } else {
            nube.extraer(prompt)
        }
}
```

El ViewModel solo conoce `ExtractorIA`. No sabe (ni le importa) dónde corre.

### 7.1 La opción de Firebase (experimental)

Firebase AI Logic también tiene un **modo híbrido** que hace esto por ti con `onDeviceConfig = OnDeviceConfig(mode = InferenceMode.PREFER_ON_DEVICE)` y los modos `ONLY_ON_DEVICE`, `PREFER_IN_CLOUD` y `ONLY_IN_CLOUD`. Usa la librería `firebase-ai-ondevice` (en beta) y está marcado como **experimental**: puede cambiar. Vale la pena conocerlo, pero para aprender, la versión manual de arriba te enseña más.

---

## 8. Proyecto: el escáner de la cocina

Una pantalla con tres botones:

1. **Escanear factura** del proveedor → OCR → IA extrae los ingredientes y el total como JSON → lista.
2. **Traducir menú** al inglés, sin internet.
3. **Escanear mesa** (QR) → asigna la mesa.

### 8.1 Los datos

```kotlin
@Serializable
data class LineaFactura(val producto: String, val cantidad: String, val precio: Int)

@Serializable
data class Factura(val proveedor: String, val total: Int, val lineas: List<LineaFactura>)

sealed interface EscanerUi {
    data object Inicio : EscanerUi
    data class Trabajando(val paso: String) : EscanerUi
    data class FacturaLista(val factura: Factura, val usoNano: Boolean) : EscanerUi
    data class MenuTraducido(val lineas: List<Pair<String, String>>) : EscanerUi
    data class MesaAsignada(val mesa: Int) : EscanerUi
    data class Error(val mensaje: String) : EscanerUi
}
```

### 8.2 El repositorio

```kotlin
class CocinaEscanerRepository @Inject constructor(
    private val lector: LectorTexto,
    private val extractor: ExtractorHibrido,
    private val nano: ExtractorNano,
    private val traductor: TraductorMenu,
    private val escanerQr: EscanerQr,
) {
    private val json = Json { ignoreUnknownKeys = true; isLenient = true }

    suspend fun leerFactura(uri: Uri): Pair<Factura, Boolean> {
        val texto = lector.leer(uri).text
        require(texto.isNotBlank()) { "No encontré texto en la foto" }

        val prompt = """
            Del siguiente texto de una factura, extrae los datos.
            Responde SOLO con JSON con esta forma, sin explicaciones ni ```:
            {"proveedor": "texto", "total": numero, "lineas": [{"producto": "texto", "cantidad": "texto", "precio": numero}]}
            Los precios en pesos colombianos, sin puntos ni signos.

            Texto:
            ${texto.take(6_000)}
        """.trimIndent()

        val usoNano = nano.disponible()
        val respuesta = extractor.extraer(prompt)
            .substringAfter("{").substringBeforeLast("}")          // por si el modelo añade texto
        return json.decodeFromString<Factura>("{$respuesta}") to usoNano
    }

    suspend fun traducirMenu(platos: List<String>): List<Pair<String, String>> {
        traductor.prepararModelo()
        return platos.map { it to traductor.traducir(it) }
    }

    suspend fun escanearMesa(): Int? =
        escanerQr.escanear()?.substringAfter("mesa/", "")?.toIntOrNull()
}
```

> Nano no tiene `responseSchema` como la nube, así que pedimos el JSON en el prompt y limpiamos la respuesta. Si el `decodeFromString` falla, el ViewModel muestra un error amable.

### 8.3 El ViewModel

```kotlin
@HiltViewModel
class EscanerViewModel @Inject constructor(
    private val repo: CocinaEscanerRepository,
    private val traductor: TraductorMenu,
) : ViewModel() {

    private val _estado = MutableStateFlow<EscanerUi>(EscanerUi.Inicio)
    val estado: StateFlow<EscanerUi> = _estado.asStateFlow()

    fun factura(uri: Uri) = ejecutar("Leyendo la factura…") {
        val (factura, usoNano) = repo.leerFactura(uri)
        EscanerUi.FacturaLista(factura, usoNano)
    }

    fun traducir() = ejecutar("Traduciendo (sin internet)…") {
        EscanerUi.MenuTraducido(repo.traducirMenu(listOf("Ajiaco santafereño", "Bandeja paisa", "Natas con arequipe")))
    }

    fun mesa() = ejecutar("Abriendo el escáner…") {
        repo.escanearMesa()?.let { EscanerUi.MesaAsignada(it) } ?: EscanerUi.Inicio
    }

    private fun ejecutar(paso: String, bloque: suspend () -> EscanerUi) {
        _estado.value = EscanerUi.Trabajando(paso)
        viewModelScope.launch {
            _estado.value = try {
                bloque()
            } catch (e: CancellationException) {
                throw e
            } catch (e: SerializationException) {
                EscanerUi.Error("No entendí la factura. Prueba con una foto más clara.")
            } catch (e: Exception) {
                EscanerUi.Error(e.message ?: "Algo salió mal")
            }
        }
    }

    override fun onCleared() = traductor.cerrar()
}
```

### 8.4 La pantalla

```kotlin
@Composable
fun EscanerScreen(viewModel: EscanerViewModel = hiltViewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        BotonEscanearFactura(onEscaneado = viewModel::factura)
        OutlinedButton(onClick = viewModel::traducir) { Text("Traducir menú al inglés") }
        OutlinedButton(onClick = viewModel::mesa) { Text("Escanear QR de la mesa") }
        HorizontalDivider()

        when (val e = estado) {
            EscanerUi.Inicio -> Text("Elige una acción")
            is EscanerUi.Trabajando -> Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(Modifier.size(20.dp)); Spacer(Modifier.width(8.dp)); Text(e.paso)
            }
            is EscanerUi.FacturaLista -> {
                AssistChip(onClick = {}, label = { Text(if (e.usoNano) "Hecho en el teléfono 🔒" else "Hecho en la nube ☁️") })
                Text("${e.factura.proveedor}: $${e.factura.total}", style = MaterialTheme.typography.titleMedium)
                e.factura.lineas.forEach { Text("• ${it.cantidad} ${it.producto} — $${it.precio}") }
            }
            is EscanerUi.MenuTraducido -> e.lineas.forEach { (es, en) -> Text("$es → $en") }
            is EscanerUi.MesaAsignada -> Text("Pedido asignado a la mesa ${e.mesa}")
            is EscanerUi.Error -> Text(e.mensaje, color = MaterialTheme.colorScheme.error)
        }
    }
}
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Leer texto de una foto | `TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS).process(imagen)` |
| Crear la imagen de entrada | `InputImage.fromFilePath(context, uri)` / `fromBitmap` / `fromMediaImage` |
| Escanear un QR sin permiso de cámara | `GmsBarcodeScanning.getClient(context, opciones).startScan()` |
| Saber el idioma | `LanguageIdentification.getClient().identifyLanguage(texto)` |
| Traducir sin internet | `Translation.getClient(opciones)` + `downloadModelIfNeeded` + `translate` |
| Escanear un documento | `GmsDocumentScanning.getClient(opciones).getStartScanIntent(activity)` |
| Esperar un `Task` | `.await()` (kotlinx-coroutines-play-services) |
| Usar Gemini Nano | `Generation.getClient()` + `checkStatus()` + `generateContent` |
| Descargar Nano | `download()` (un `Flow<DownloadStatus>`) |
| Opciones de Nano | `generateContentRequest(TextPart(…)) { temperature; topK; maxOutputTokens }` |
| Nano o nube | Interfaz + implementación híbrida (o `OnDeviceConfig` de Firebase, experimental) |

---

## Errores comunes

- **Mostrar el botón de IA sin llamar a `checkStatus()`**: en la mayoría de teléfonos Nano no existe y la función falla. Comprueba siempre y ten plan B.
- **Probar Nano en el emulador**: no está. Usa un teléfono compatible.
- **Prompts de entrada enormes para Nano**: el límite es de unos 4.000 tokens. Recorta (`take(…)`) o usa la nube.
- **Esperar JSON perfecto de Nano**: no tiene esquema estricto. Pide el formato con claridad, limpia la respuesta y atrapa `SerializationException`.
- **No cerrar el `ImageProxy`** en el análisis en vivo: la cámara se congela después del primer cuadro.
- **Traducir sin descargar el modelo antes**: la primera traducción falla o tarda mucho. Llama a `downloadModelIfNeeded`.
- **Descargar modelos con datos móviles** sin avisar: usa `requireWifi()`.
- **Olvidar `close()`** en traductores y detectores: dejan memoria ocupada.
- **Pedir permiso de cámara para el escáner de Google**: no hace falta; ese escáner usa la cámara de Play Services.
- **Fotos rotadas**: con `fromBitmap` pasa la rotación correcta, o el OCR no encuentra nada.

---

## Ejercicios

1. **OCR.** Haz una pantalla que elija una foto con el selector y muestre el texto encontrado, resaltando las líneas que tengan un número con `$`.
2. **QR.** Genera en tu computador un QR con `tatisnela://mesa/7` y haz que la app lo escanee y muestre "Mesa 7".
3. **Idioma + traducción.** Si un cliente escribe una reseña en otro idioma (`identifyLanguage` ≠ `"es"`), tradúcela al español automáticamente antes de mostrarla.
4. **Nano.** Si el teléfono tiene Nano, añade un botón "Resumir reseña" que la deje en una sola línea. Si no lo tiene, escóndelo.
5. **Híbrido.** Añade un contador que muestre cuántas veces se usó Nano y cuántas la nube en el día.
6. **Proyecto.** Guarda las facturas leídas en Room y haz una pantalla con el gasto del mes por proveedor.

---

## Fuentes

- [ML Kit: visión general](https://developers.google.com/ml-kit)
- [ML Kit: versiones de las librerías](https://developers.google.com/ml-kit/release-notes)
- [Reconocimiento de texto v2 en Android](https://developers.google.com/ml-kit/vision/text-recognition/v2/android)
- [Escáner de códigos de Google](https://developers.google.com/ml-kit/vision/barcode-scanning/code-scanner)
- [Traducción en el dispositivo](https://developers.google.com/ml-kit/language/translation/android)
- [Identificación de idioma](https://developers.google.com/ml-kit/language/identification/android)
- [Escáner de documentos](https://developers.google.com/ml-kit/vision/doc-scanner/android)
- [ML Kit GenAI APIs](https://developers.google.com/ml-kit/genai)
- [Prompt API: empezar](https://developers.google.com/ml-kit/genai/prompt/android/get-started)
- [Anuncio de la Prompt API (Android Developers Blog)](https://android-developers.googleblog.com/2025/10/ml-kit-genai-prompt-api-alpha-release.html)
- [Firebase AI Logic: experiencias híbridas en Android](https://firebase.google.com/docs/ai-logic/hybrid/android/generate-structured-output)
