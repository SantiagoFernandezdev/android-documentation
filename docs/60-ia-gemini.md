# IA en la nube con Gemini (Firebase AI Logic)

> Ponemos **inteligencia artificial generativa** en la app: un asistente que conversa, entiende fotos y responde con datos que tu código puede usar. Usamos **Gemini** a través de **Firebase AI Logic**, el SDK oficial para apps móviles, así **no guardas ninguna API key en la app**.
> Vamos de lo básico a lo avanzado: la primera pregunta, configuración, respuestas en vivo (*streaming*), chat con memoria, fotos, **salida estructurada** (JSON), **function calling** (que la IA llame a tus funciones), errores y costos.
> Al final, **Chef Tati**: un asistente de cocina que conversa, mira una foto de tu nevera y te devuelve recetas como datos.
> Antes conviene haber visto [Firebase](46-firebase.md), [Flows](40-kotlin-flows.md) y [Clases y sealed](59-kotlin-clases.md). Siguiente: [IA en el teléfono](61-ia-en-dispositivo.md).

---

## 1. La idea

Un **modelo de lenguaje** (LLM) es un programa entrenado con muchísimo texto. Le das un *prompt* (una instrucción) y genera una respuesta. Gemini, además, es **multimodal**: entiende texto, imágenes, audio, video y PDF.

![La app habla con Gemini en la nube a través de Firebase; Gemini Nano vive dentro del teléfono](../assets/img/ia-nube-telefono.svg)

Tienes dos caminos:

| | Nube: Gemini con Firebase AI Logic | Teléfono: Gemini Nano y ML Kit |
|---|---|---|
| Dónde corre | Servidores de Google | Dentro del teléfono |
| Calidad | La más alta, modelos grandes | Buena para tareas cortas |
| Internet | Obligatorio | No hace falta |
| Privacidad | Los datos salen del teléfono | Los datos **no** salen |
| Costo | Capa gratuita, luego pagas por uso | Gratis |
| Teléfonos | Todos | Solo algunos (Pixel 9+, Galaxy S25…) para Nano |
| Tema | **Este** | [IA en el teléfono](61-ia-en-dispositivo.md) |

### 1.1 ¿Por qué Firebase y no llamar a la API directo?

La API de Gemini necesita una **clave**. Si la metes en la app, cualquiera la saca del APK y gasta tu dinero. Firebase AI Logic hace de **puente**: la app habla con Firebase, Firebase guarda la clave y **App Check** comprueba que la petición viene de tu app real.

> Regla de oro: **nunca** pongas una API key de Gemini en el código de una app Android.

---

## 2. Preparar el proyecto

### 2.1 En la consola de Firebase

1. Abre tu proyecto (si no tienes, mira [Firebase: configurar el proyecto](46-firebase.md)).
2. Ve a **AI Logic** y pulsa **Empezar**.
3. Elige el proveedor:
   - **Gemini Developer API**: tiene **capa gratuita** y no pide tarjeta para los modelos marcados como "billing not required". Ideal para aprender.
   - **Agent Platform Gemini API** (antes *Vertex AI*): para empresas, con más control. Pide el plan Blaze.
4. El asistente activa **App Check**. Desde julio de 2026 App Check es **obligatorio** para AI Logic.

### 2.2 Gradle

```toml
# gradle/libs.versions.toml
[versions]
firebaseBom = "35.2.0"

[libraries]
firebase-bom = { group = "com.google.firebase", name = "firebase-bom", version.ref = "firebaseBom" }
firebase-ai = { group = "com.google.firebase", name = "firebase-ai" }
firebase-appcheck-debug = { group = "com.google.firebase", name = "firebase-appcheck-debug" }
firebase-appcheck-playintegrity = { group = "com.google.firebase", name = "firebase-appcheck-playintegrity" }
```

```kotlin
// app/build.gradle.kts
dependencies {
    implementation(platform(libs.firebase.bom))
    implementation(libs.firebase.ai)
    debugImplementation(libs.firebase.appcheck.debug)             // solo en debug
    releaseImplementation(libs.firebase.appcheck.playintegrity)   // solo en release
}
```

Con la BoM no pones versión a cada librería. Recuerda el plugin `google-services` y el `google-services.json` del tema de [Firebase](46-firebase.md).

### 2.3 App Check en debug y en release

Como cada tipo de build tiene una librería distinta, crea **el mismo archivo en dos carpetas**:

```kotlin
// app/src/debug/java/com/example/tatisnelaexcercise/AppCheckInit.kt
fun instalarAppCheck() {
    Firebase.appCheck.installAppCheckProviderFactory(DebugAppCheckProviderFactory.getInstance())
}
```

```kotlin
// app/src/release/java/com/example/tatisnelaexcercise/AppCheckInit.kt
fun instalarAppCheck() {
    Firebase.appCheck.installAppCheckProviderFactory(PlayIntegrityAppCheckProviderFactory.getInstance())
}
```

```kotlin
// TatisNelaApp.kt
@HiltAndroidApp
class TatisNelaApp : Application() {
    override fun onCreate() {
        super.onCreate()
        instalarAppCheck()
    }
}
```

La primera vez que corras en debug, busca en **Logcat** la línea `DebugAppCheckProvider: Enter this debug secret into the allow list…`, copia el código y pégalo en la consola en **App Check > Apps > Administrar tokens de depuración**. Ese token es como una contraseña: **no lo subas a Git**.

---

## 3. La primera pregunta

```kotlin
val modelo = Firebase.ai(backend = GenerativeBackend.googleAI())
    .generativeModel("gemini-3.8-flash")

viewModelScope.launch {
    val respuesta = modelo.generateContent("Dame una receta corta de ajiaco santafereño")
    println(respuesta.text)
}
```

- `GenerativeBackend.googleAI()` es la Gemini Developer API. Para Agent Platform usarías `GenerativeBackend.vertexAI()`.
- `generateContent` es una función `suspend`: va en una corrutina ([Corrutinas](20-corrutinas.md)).
- `respuesta.text` es `String?`: puede venir `null` si el modelo no devolvió texto (por ejemplo, si lo bloqueó un filtro de seguridad).

### 3.1 ¿Qué modelo elijo?

Los nombres cambian cada pocos meses y los viejos se **apagan**. A diciembre de 2026, en la [lista oficial de modelos](https://firebase.google.com/docs/ai-logic/models):

| Modelo | Para qué | ¿Pide pago? |
|---|---|---|
| `gemini-3.8-flash` | Uso general: rápido y bueno. **El que usamos** | No |
| `gemini-3.5-flash-lite` | Muy rápido y barato, tareas simples | No |
| `gemini-4-…` (hydrogen, neon, argon, carbon) | La familia nueva, más potente | Algunos sí |
| `gemini-3.1-flash-image` | Generar y editar imágenes ("Nano Banana") | Sí |

> Pon el nombre del modelo en **Remote Config** ([Firebase](46-firebase.md)) en vez de escribirlo fijo. Cuando Google apague un modelo, lo cambias desde la consola sin publicar otra versión.

---

## 4. Configurar al modelo

### 4.1 La instrucción de sistema: la "personalidad"

```kotlin
val modelo = Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel(
    modelName = "gemini-3.8-flash",
    systemInstruction = content {
        text(
            """
            Eres Chef Tati, la asistente de cocina del restaurante TatisNela en Bogotá.
            Respondes en español de Colombia, corto y amable.
            Solo hablas de cocina, recetas y del menú. Si te preguntan otra cosa, lo dices con gracia.
            """.trimIndent()
        )
    },
)
```

La instrucción de sistema se aplica a **todas** las preguntas. Es donde pones el tono, el idioma y los límites.

### 4.2 `generationConfig`: cómo responde

```kotlin
val modelo = Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel(
    modelName = "gemini-3.8-flash",
    generationConfig = generationConfig {
        temperature = 0.7f        // 0 = siempre igual y preciso, 2 = muy creativo
        maxOutputTokens = 800     // largo máximo de la respuesta
        topP = 0.95f
    },
)
```

| Parámetro | Qué hace | Para TatisNela |
|---|---|---|
| `temperature` | Creatividad | `0.2` para extraer datos, `0.8` para inventar recetas |
| `maxOutputTokens` | Corta la respuesta (1 token ≈ ¾ de palabra) | Evita respuestas de 5 páginas |
| `topP` / `topK` | Cuántas palabras candidatas considera | Normalmente no lo tocas |
| `stopSequences` | Para cuando aparece ese texto | Raro en apps |

### 4.3 Filtros de seguridad

Gemini bloquea contenido peligroso por defecto. Puedes ajustarlo con `safetySettings`, pero para un restaurante los valores por defecto están bien. Si un prompt se bloquea, recibes una `PromptBlockedException` (sección 10).

---

## 5. Respuestas en vivo: *streaming*

Esperar 6 segundos a que llegue todo se siente lento. Con **streaming**, el texto llega por **pedazos**, como cuando alguien escribe en WhatsApp:

```kotlin
modelo.generateContentStream("Explica paso a paso cómo hacer arepas de choclo")
    .collect { pedazo ->
        texto += pedazo.text.orEmpty()     // vas sumando
    }
```

`generateContentStream` devuelve un `Flow<GenerateContentResponse>`. Lo usas igual que cualquier [Flow](40-kotlin-flows.md).

En un repositorio, conviértelo en un `Flow<String>` de texto acumulado:

```kotlin
fun receta(plato: String): Flow<String> =
    modelo.generateContentStream("Receta corta de $plato")
        .map { it.text.orEmpty() }
        .runningReduce { acumulado, nuevo -> acumulado + nuevo }   // "Ar", "Arepa", "Arepa de…"
```

---

## 6. Chat con memoria

Un modelo **no recuerda nada** entre llamadas. Para conversar, el SDK guarda el historial por ti con `startChat`:

```kotlin
val chat = modelo.startChat(
    history = listOf(
        content(role = "user") { text("Hola, tengo una mesa de 6 personas") },
        content(role = "model") { text("¡Hola! ¿Qué les provoca hoy?") },
    )
)

val r1 = chat.sendMessage("Algo con pollo")
val r2 = chat.sendMessage("¿Y de postre?")     // recuerda que son 6 y que pidieron pollo
```

- `role = "user"` es la persona; `role = "model"` es Gemini.
- `chat.history` tiene toda la conversación. Si quieres que sobreviva al cerrar la app, guárdala en [Room](05-room.md) y pásala en `history` la próxima vez.
- Con streaming: `chat.sendMessageStream("…")`.

> Cada mensaje envía **todo el historial** otra vez. Conversaciones larguísimas cuestan más tokens. Resume o recorta el historial si crece mucho.

---

## 7. Fotos y archivos (multimodal)

```kotlin
val respuesta = modelo.generateContent(
    content {
        image(bitmap)                                         // una foto
        text("¿Qué ingredientes ves? ¿Qué plato colombiano puedo hacer?")
    }
)
```

Para otros archivos (PDF, audio, video corto) usa `inlineData` con su tipo MIME:

```kotlin
val bytes = context.contentResolver.openInputStream(uriPdf)!!.use { it.readBytes() }
val respuesta = modelo.generateContent(
    content {
        inlineData(bytes, "application/pdf")
        text("Resume esta factura del proveedor: total, fecha y productos")
    }
)
```

### 7.1 Del `Uri` de la cámara al `Bitmap`

Si tomaste la foto con [CameraX](32-camarax-fotos.md) o el selector de fotos, conviértela y **redúcela**: una foto de 12 MP es lenta de subir y no mejora la respuesta.

```kotlin
fun Context.bitmapReducido(uri: Uri, ladoMax: Int = 1024): Bitmap {
    val fuente = ImageDecoder.createSource(contentResolver, uri)
    return ImageDecoder.decodeBitmap(fuente) { decoder, info, _ ->
        val escala = ladoMax.toFloat() / maxOf(info.size.width, info.size.height)
        if (escala < 1f) {
            decoder.setTargetSize((info.size.width * escala).toInt(), (info.size.height * escala).toInt())
        }
    }
}
```

---

## 8. Salida estructurada: que responda JSON

El texto libre es para personas. Si tu **código** va a usar la respuesta (pintar una lista, guardar en Room), pide **JSON con un esquema**. Así Gemini **siempre** responde con esa forma.

### 8.1 Definir el esquema

```kotlin
val esquemaRecetas = Schema.obj(
    mapOf(
        "recetas" to Schema.array(
            Schema.obj(
                mapOf(
                    "nombre" to Schema.string(),
                    "minutos" to Schema.integer(),
                    "dificultad" to Schema.enumeration(listOf("facil", "media", "dificil")),
                    "ingredientes" to Schema.array(Schema.string()),
                    "pasos" to Schema.array(Schema.string()),
                    "consejo" to Schema.string(),
                ),
                optionalProperties = listOf("consejo"),   // los demás son obligatorios
            )
        )
    )
)

val modeloRecetas = Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel(
    modelName = "gemini-3.8-flash",
    generationConfig = generationConfig {
        temperature = 0.4f
        responseMimeType = "application/json"
        responseSchema = esquemaRecetas
    },
)
```

En el SDK de Firebase **todos los campos son obligatorios**, salvo los que pongas en `optionalProperties`.

### 8.2 Del JSON a tus `data class`

```kotlin
@Serializable
data class RecetasIA(val recetas: List<RecetaIA>)

@Serializable
data class RecetaIA(
    val nombre: String,
    val minutos: Int,
    val dificultad: String,
    val ingredientes: List<String>,
    val pasos: List<String>,
    val consejo: String? = null,
)

private val json = Json { ignoreUnknownKeys = true }

suspend fun recetasCon(ingredientes: String): List<RecetaIA> {
    val respuesta = modeloRecetas.generateContent("Tres recetas colombianas con: $ingredientes")
    val texto = respuesta.text ?: return emptyList()
    return json.decodeFromString<RecetasIA>(texto).recetas
}
```

### 8.3 Clasificar con un `enum`

Para respuestas de **una sola palabra** de una lista cerrada:

```kotlin
val modeloClasificador = Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel(
    modelName = "gemini-3.5-flash-lite",
    generationConfig = generationConfig {
        responseMimeType = "text/x.enum"
        responseSchema = Schema.enumeration(listOf("felicitacion", "queja", "pregunta", "otro"))
    },
)

val tipo = modeloClasificador.generateContent("Reseña: 'El ajiaco llegó frío'").text   // "queja"
```

---

## 9. Function calling: que la IA use tus funciones

Gemini no sabe qué hay **hoy** en tu menú ni si queda ajiaco. Con **function calling** le describes funciones de tu app, y el modelo te **pide** que las ejecutes cuando las necesita. Tú las ejecutas y le devuelves el resultado.

```
Usuario: "¿Todavía hay ajiaco?"
   ↓
Gemini: "Llama a consultarPlato(nombre = "ajiaco")"      ← no responde, pide datos
   ↓
Tu app: consulta Room → { "disponible": true, "precio": 18000, "porciones": 4 }
   ↓
Gemini: "¡Sí! Quedan 4 porciones de ajiaco a $18.000"
```

### 9.1 Declarar la función

```kotlin
val consultarPlato = FunctionDeclaration(
    name = "consultarPlato",
    description = "Consulta si un plato del menú de hoy está disponible, su precio y cuántas porciones quedan.",
    parameters = mapOf(
        "nombre" to Schema.string("Nombre del plato, por ejemplo 'ajiaco'"),
    ),
)

val modeloMesero = Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel(
    modelName = "gemini-3.8-flash",
    systemInstruction = content { text("Eres el mesero virtual de TatisNela. Usa las funciones para datos reales.") },
    tools = listOf(Tool.functionDeclarations(listOf(consultarPlato))),
)
```

La `description` es **lo más importante**: es lo que el modelo lee para decidir cuándo llamarla.

### 9.2 El ciclo pregunta, función, respuesta

```kotlin
suspend fun preguntarAlMesero(chat: Chat, pregunta: String): String {
    var respuesta = chat.sendMessage(pregunta)

    // Mientras el modelo pida funciones, las ejecutamos y le devolvemos el resultado
    while (respuesta.functionCalls.isNotEmpty()) {
        val partes = respuesta.functionCalls.map { llamada ->
            val resultado: JsonObject = when (llamada.name) {
                "consultarPlato" -> {
                    val nombre = llamada.args["nombre"]?.jsonPrimitive?.content.orEmpty()
                    menuRepository.consultar(nombre)          // tu código: Room, API, lo que sea
                }
                else -> buildJsonObject { put("error", "Función desconocida") }
            }
            FunctionResponsePart(llamada.name, resultado)
        }
        respuesta = chat.sendMessage(content("user") { partes.forEach { part(it) } })
    }
    return respuesta.text.orEmpty()
}
```

```kotlin
// MenuRepository
suspend fun consultar(nombre: String): JsonObject {
    val plato = dao.buscarPorNombre(nombre)
    return buildJsonObject {
        put("disponible", plato != null && plato.porciones > 0)
        plato?.let {
            put("precio", it.precio)
            put("porciones", it.porciones)
        }
    }
}
```

`llamada.args` es un `Map<String, JsonElement>` y la respuesta es un `JsonObject` de `kotlinx.serialization.json`.

> **Seguridad:** el modelo **pide**, tu código **decide**. Para funciones que cambian cosas (cancelar un pedido, cobrar), pide confirmación a la persona antes de ejecutarlas.

---

## 10. Errores, tokens y costos

### 10.1 Atrapar los errores

```kotlin
try {
    val r = modelo.generateContent(prompt)
    r.text ?: "No pude responder eso 🤔"
} catch (e: PromptBlockedException) {
    "Esa pregunta no la puedo responder."
} catch (e: QuotaExceededException) {
    "Mucha gente preguntando. Intenta en un minuto."
} catch (e: FirebaseAIException) {
    "Error con la IA: ${e.message}"
} catch (e: IOException) {
    "Sin internet."
}
```

Todas las excepciones del SDK heredan de `FirebaseAIException` (herencia, como en [Clases](59-kotlin-clases.md)): atrapa primero las concretas y luego la general.

### 10.2 Tokens

Se paga y se limita por **tokens** (pedazos de palabra), de **entrada** (tu prompt, el historial y las imágenes) y de **salida** (la respuesta).

```kotlin
val cuenta = modelo.countTokens("Mi prompt largo…")
println(cuenta.totalTokens)

val r = modelo.generateContent(prompt)
println(r.usageMetadata?.totalTokenCount)      // lo que gastó esta llamada
```

### 10.3 Consejos para no gastar de más

- Usa el modelo **más pequeño** que haga bien la tarea (`flash-lite` para clasificar).
- Limita `maxOutputTokens`.
- **Reduce** las imágenes (sección 7.1).
- **No** llames a la IA en cada letra que escribe la persona: usa un botón o `debounce`.
- Activa los **límites por usuario** en la consola de AI Logic, para que una sola persona no se gaste todo.

---

## 11. Más allá del texto (vistazo)

| Quiero… | Modelo / API |
|---|---|
| Crear o editar imágenes | `gemini-3.1-flash-image` con `responseModalities = listOf(ResponseModality.TEXT, ResponseModality.IMAGE)` |
| Que la app **hable** (texto a voz) | `gemini-3.8-flash-tts` |
| Conversar **por voz** en tiempo real | **Live API** (`gemini-3.1-flash-live-preview`) |
| Usar Nano si existe y la nube si no | AI Logic **híbrido** (ver [IA en el teléfono](61-ia-en-dispositivo.md)) |

---

## 12. Proyecto: Chef Tati

Una pantalla con dos funciones:
1. **Chat** con Chef Tati, con la respuesta escribiéndose en vivo.
2. **"¿Qué cocino?"**: tomas una foto de la nevera y recibes 3 recetas como tarjetas.

### 12.1 Los modelos en Hilt

```kotlin
// di/IAModule.kt
@Module
@InstallIn(SingletonComponent::class)
object IAModule {

    private val ai get() = Firebase.ai(backend = GenerativeBackend.googleAI())
    private const val MODELO = "gemini-3.8-flash"

    @Provides @Singleton @Named("chef")
    fun modeloChef(): GenerativeModel = ai.generativeModel(
        modelName = MODELO,
        generationConfig = generationConfig { temperature = 0.8f; maxOutputTokens = 600 },
        systemInstruction = content {
            text("Eres Chef Tati, asistente de cocina de TatisNela (Bogotá). Español de Colombia, corto y amable. Solo cocina.")
        },
    )

    @Provides @Singleton @Named("recetas")
    fun modeloRecetas(): GenerativeModel = ai.generativeModel(
        modelName = MODELO,
        generationConfig = generationConfig {
            temperature = 0.5f
            responseMimeType = "application/json"
            responseSchema = EsquemasIA.recetas            // el de la sección 8.1
        },
    )
}
```

### 12.2 El repositorio

```kotlin
// domain/repository/ChefRepository.kt
interface ChefRepository {
    fun conversar(mensaje: String): Flow<String>          // texto acumulado
    suspend fun recetasDeFoto(foto: Bitmap): List<RecetaIA>
}
```

```kotlin
// data/repository/ChefRepositoryGemini.kt
class ChefRepositoryGemini @Inject constructor(
    @Named("chef") modeloChef: GenerativeModel,
    @Named("recetas") private val modeloRecetas: GenerativeModel,
) : ChefRepository {

    private val chat = modeloChef.startChat()             // una conversación por sesión
    private val json = Json { ignoreUnknownKeys = true }

    override fun conversar(mensaje: String): Flow<String> =
        chat.sendMessageStream(mensaje)
            .map { it.text.orEmpty() }
            .runningReduce { acumulado, nuevo -> acumulado + nuevo }

    override suspend fun recetasDeFoto(foto: Bitmap): List<RecetaIA> {
        val respuesta = modeloRecetas.generateContent(
            content {
                image(foto)
                text("Mira estos ingredientes y propón 3 recetas colombianas posibles. Si falta algo básico (sal, aceite), asúmelo.")
            }
        )
        val texto = respuesta.text ?: return emptyList()
        return json.decodeFromString<RecetasIA>(texto).recetas
    }
}
```

```kotlin
// di/RepositorioModule.kt (añade el bind)
@Binds @Singleton
abstract fun bindChef(impl: ChefRepositoryGemini): ChefRepository
```

### 12.3 El estado y el ViewModel

```kotlin
data class MensajeChat(val id: Long, val deChef: Boolean, val texto: String)

sealed interface RecetasUi {
    data object Nada : RecetasUi
    data object Pensando : RecetasUi
    data class Listas(val recetas: List<RecetaIA>) : RecetasUi
    data class Error(val mensaje: String) : RecetasUi
}

data class ChefUiState(
    val mensajes: List<MensajeChat> = emptyList(),
    val escribiendo: Boolean = false,
    val recetas: RecetasUi = RecetasUi.Nada,
)
```

```kotlin
@HiltViewModel
class ChefViewModel @Inject constructor(
    private val repo: ChefRepository,
) : ViewModel() {

    private val _estado = MutableStateFlow(ChefUiState())
    val estado: StateFlow<ChefUiState> = _estado.asStateFlow()

    fun enviar(texto: String) {
        if (texto.isBlank() || _estado.value.escribiendo) return
        val idChef = System.nanoTime()
        _estado.update {
            it.copy(
                mensajes = it.mensajes + MensajeChat(idChef - 1, deChef = false, texto) +
                    MensajeChat(idChef, deChef = true, ""),
                escribiendo = true,
            )
        }
        viewModelScope.launch {
            repo.conversar(texto)
                .catch { e -> emit("😕 ${mensajeAmable(e)}") }
                .collect { parcial -> actualizarMensaje(idChef, parcial) }
            _estado.update { it.copy(escribiendo = false) }
        }
    }

    fun recetasDeFoto(foto: Bitmap) {
        _estado.update { it.copy(recetas = RecetasUi.Pensando) }
        viewModelScope.launch {
            val nuevo = try {
                RecetasUi.Listas(repo.recetasDeFoto(foto))
            } catch (e: Exception) {
                if (e is CancellationException) throw e
                RecetasUi.Error(mensajeAmable(e))
            }
            _estado.update { it.copy(recetas = nuevo) }
        }
    }

    private fun actualizarMensaje(id: Long, texto: String) = _estado.update { s ->
        s.copy(mensajes = s.mensajes.map { if (it.id == id) it.copy(texto = texto) else it })
    }

    private fun mensajeAmable(e: Throwable) = when (e) {
        is QuotaExceededException -> "Estoy atendiendo a mucha gente, intenta en un minuto."
        is PromptBlockedException -> "De eso no puedo hablar."
        is IOException -> "Parece que no hay internet."
        else -> "Algo salió mal."
    }
}
```

Fíjate en el `if (e is CancellationException) throw e`: así no "tragamos" la cancelación de la corrutina ([Excepciones](39-kotlin-excepciones.md)).

### 12.4 La pantalla

```kotlin
@Composable
fun ChefScreen(viewModel: ChefViewModel = hiltViewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var texto by rememberSaveable { mutableStateOf("") }

    val elegirFoto = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        uri?.let { viewModel.recetasDeFoto(context.bitmapReducido(it)) }
    }

    Scaffold(
        bottomBar = {
            Row(Modifier.padding(8.dp).imePadding(), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = {
                    elegirFoto.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                }) { Icon(Icons.Default.PhotoCamera, contentDescription = "Foto de la nevera") }
                OutlinedTextField(
                    value = texto,
                    onValueChange = { texto = it },
                    modifier = Modifier.weight(1f),
                    placeholder = { Text("Pregúntale a Chef Tati…") },
                )
                IconButton(
                    onClick = { viewModel.enviar(texto); texto = "" },
                    enabled = !estado.escribiendo,
                ) { Icon(Icons.AutoMirrored.Filled.Send, contentDescription = "Enviar") }
            }
        }
    ) { padding ->
        LazyColumn(Modifier.padding(padding), contentPadding = PaddingValues(12.dp)) {
            item { RecetasSeccion(estado.recetas) }
            items(estado.mensajes, key = { it.id }) { BurbujaChat(it) }
        }
    }
}

@Composable
private fun RecetasSeccion(recetas: RecetasUi) {
    when (recetas) {
        RecetasUi.Nada -> Unit
        RecetasUi.Pensando -> LinearProgressIndicator(Modifier.fillMaxWidth())
        is RecetasUi.Error -> Text(recetas.mensaje, color = MaterialTheme.colorScheme.error)
        is RecetasUi.Listas -> recetas.recetas.forEach { r ->
            ElevatedCard(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                Column(Modifier.padding(12.dp)) {
                    Text(r.nombre, style = MaterialTheme.typography.titleMedium)
                    Text("${r.minutos} min · ${r.dificultad}")
                    Text(r.ingredientes.joinToString(), style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}

@Composable
private fun BurbujaChat(m: MensajeChat) {
    val alineacion = if (m.deChef) Alignment.CenterStart else Alignment.CenterEnd
    val color = if (m.deChef) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.primaryContainer
    Box(Modifier.fillMaxWidth().padding(vertical = 4.dp), contentAlignment = alineacion) {
        Surface(color = color, shape = RoundedCornerShape(16.dp)) {
            Text(m.texto.ifEmpty { "…" }, Modifier.padding(12.dp))
        }
    }
}
```

### 12.5 Probarlo sin gastar

En las [pruebas](47-pruebas.md) del ViewModel **no** llames a Gemini: usa un `ChefRepository` falso.

```kotlin
class ChefRepositoryFalso : ChefRepository {
    override fun conversar(mensaje: String) = flowOf("Hola", "Hola, ¿qué", "Hola, ¿qué cocinamos?")
    override suspend fun recetasDeFoto(foto: Bitmap) =
        listOf(RecetaIA("Arepa", 20, "facil", listOf("masa"), listOf("Amasar", "Asar")))
}
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Crear el modelo | `Firebase.ai(backend = GenerativeBackend.googleAI()).generativeModel("gemini-3.8-flash")` |
| Darle personalidad | `systemInstruction = content { text("…") }` |
| Controlar creatividad y largo | `generationConfig { temperature; maxOutputTokens }` |
| Una respuesta | `generateContent(prompt).text` |
| Respuesta en vivo | `generateContentStream(prompt)` (un `Flow`) |
| Conversación | `startChat(history)` + `sendMessage` / `sendMessageStream` |
| Enviar una foto | `content { image(bitmap); text("…") }` |
| Enviar un PDF o audio | `inlineData(bytes, "application/pdf")` |
| Respuesta como JSON | `responseMimeType = "application/json"` + `responseSchema = Schema.obj(…)` |
| Elegir de una lista | `responseMimeType = "text/x.enum"` + `Schema.enumeration(…)` |
| Que use mis funciones | `tools = listOf(Tool.functionDeclarations(…))` + `functionCalls` + `FunctionResponsePart` |
| Proteger el backend | App Check (debug token / Play Integrity) |
| Contar tokens | `countTokens(…)` y `usageMetadata` |

---

## Errores comunes

- **Poner la API key de Gemini en la app** (en `strings.xml` o `BuildConfig`): la sacan en minutos. Usa Firebase AI Logic.
- **Olvidar App Check**: desde julio de 2026 las peticiones sin App Check válido fallan. En debug, registra el token de Logcat en la consola.
- **Usar un modelo apagado** (por ejemplo `gemini-2.5-flash` en Agent Platform): da error de modelo no encontrado. Revisa la [lista de modelos](https://firebase.google.com/docs/ai-logic/models) y usa Remote Config.
- **Llamar a `generateContent` en el hilo principal sin corrutina**: no compila (es `suspend`). Usa `viewModelScope.launch`.
- **Suponer que `text` nunca es `null`**: si se bloquea, es `null`. Usa `?:`.
- **Pedir JSON solo con palabras** ("responde en JSON"): a veces devuelve texto o JSON con otra forma. Usa `responseSchema`.
- **Olvidar `optionalProperties`** y que el modelo invente un campo que no aplica. Marca como opcional lo que puede faltar.
- **Subir fotos enormes**: lento y caro. Redúcelas a ~1024 px.
- **Tragar la `CancellationException`** con un `catch (e: Exception)`: la corrutina no se cancela bien. Vuelve a lanzarla.
- **Confiar ciegamente en la IA**: puede inventar (*alucinar*). Para datos reales (precios, disponibilidad), usa function calling contra tu base de datos.
- **Ejecutar funciones peligrosas sin confirmar**: el modelo puede pedir `cancelarPedido` por un malentendido.

---

## Ejercicios

1. **Primera respuesta.** Haz un botón "Dato curioso" que pida a Gemini un dato curioso de la cocina colombiana y lo muestre en un `Text`.
2. **Streaming.** Cambia el ejercicio 1 para que el texto aparezca en vivo con `generateContentStream`.
3. **Clasificador.** Crea un modelo con `text/x.enum` que clasifique reseñas en `felicitacion`, `queja`, `pregunta` u `otro`, y pinta un icono distinto para cada una.
4. **JSON.** Pide a Gemini un menú del día con 3 platos (`nombre`, `precio`, `categoria` como enum de `SOPA`, `FUERTE`, `POSTRE`) y muéstralo en una `LazyColumn`.
5. **Function calling.** Añade al mesero virtual una función `platosPorCategoria(categoria)` y prueba con "¿Qué postres tienen?".
6. **Proyecto.** Guarda el historial del chat de Chef Tati en Room y recupéralo al abrir la app pasándolo en `startChat(history = …)`.

---

## Fuentes

- [Gemini en Android: visión general (Android Developers)](https://developer.android.com/ai/gemini)
- [Gemini Developer API en Android](https://developer.android.com/ai/gemini/developer-api)
- [Agent Platform Gemini API en Android](https://developer.android.com/ai/gemini/agent-platform-api)
- [Modelos disponibles en Firebase AI Logic](https://firebase.google.com/docs/ai-logic/models)
- [Salida estructurada (JSON y enums)](https://firebase.google.com/docs/ai-logic/generate-structured-output)
- [Function calling](https://firebase.google.com/docs/ai-logic/function-calling?platform=android)
- [Referencia: FunctionDeclaration](https://firebase.google.com/docs/reference/kotlin/com/google/firebase/ai/type/FunctionDeclaration)
- [Gemini Live API en Android](https://developer.android.com/ai/gemini/live)
- [App Check con Play Integrity](https://firebase.google.com/docs/app-check/android/play-integrity-provider)
