# NFC: leer y escribir etiquetas

> **NFC** (Near Field Communication) es una radio de muy corto alcance, unos 4 cm. Es lo que usas al pagar con el móvil o al acercarlo a una tarjeta de transporte. Con NFC tu app puede **leer** y **escribir** pequeñas etiquetas (stickers, llaveros, tarjetas) y reaccionar cuando el usuario acerca el teléfono.
> Vemos cómo saber si hay NFC, el formato **NDEF**, las tres formas de recibir una etiqueta (al abrir la app, en primer plano con **reader mode** y por Intent), cómo **leer** texto y enlaces, cómo **escribir**, los errores típicos y una mención a la emulación de tarjetas (HCE).
> Al final, **mesas con NFC**: un sticker en cada mesa del restaurante. El cliente acerca el móvil y se abre la carta de su mesa; el administrador graba las etiquetas desde la app.

| Pieza | De dónde viene |
|---|---|
| `NfcAdapter`, `Tag`, `Ndef`, `NdefMessage`, `NdefRecord` | Android (`android.nfc`, sin dependencias) |
| `LifecycleResumeEffect` | `androidx.lifecycle:lifecycle-runtime-compose` (ya la tienes) |
| `LocalActivity` | `androidx.activity:activity-compose` (ya la tienes) |

> **Necesitas un móvil real con NFC** y alguna etiqueta. El emulador no lee etiquetas. Las más comunes y baratas son las **NTAG213** (144 bytes), **NTAG215** (504 bytes) y **NTAG216** (888 bytes).

---

## 1. Conceptos

| Palabra | Qué es |
|---|---|
| **Etiqueta** (tag) | El chip pasivo: no tiene batería, se alimenta con el campo del móvil |
| **Tecnología** | Cómo habla el chip: `NfcA`, `NfcB`, `NfcF`, `NfcV`, `IsoDep`, `MifareUltralight`… |
| **NDEF** | Un **formato estándar** de datos encima de cualquier tecnología. Es el que usarás casi siempre |
| **`NdefMessage`** | Lo que hay guardado en la etiqueta: una lista de registros |
| **`NdefRecord`** | Un registro: un texto, un enlace, un tipo MIME, el paquete de una app… |
| **UID** | El identificador de fábrica del chip (`tag.id`). No se puede cambiar, pero **no es secreto** |

```
NdefMessage
├── NdefRecord: URI  → https://tatisnela.com/mesa/5
├── NdefRecord: Text → "Mesa 5 - Terraza"
└── NdefRecord: AAR  → com.example.tatisnelaexcercise
```

### Tipos de registro más usados

| Registro | Cómo se crea | Para qué |
|---|---|---|
| **URI** | `NdefRecord.createUri("https://...")` | Abrir una web o un deep link |
| **Texto** | `NdefRecord.createTextRecord("es", "Mesa 5")` | Guardar un texto con su idioma |
| **MIME** | `NdefRecord.createMime("application/vnd.tatisnela.mesa", bytes)` | Datos propios de tu app |
| **AAR** (Android Application Record) | `NdefRecord.createApplicationRecord("com.example...")` | Obliga a abrir **tu app** (o su ficha en Play si no está) |

---

## 2. Preparar la app

### 2.1 Manifest

```xml
<uses-permission android:name="android.permission.NFC" />

<!-- required="false": la app también se instala en móviles sin NFC -->
<uses-feature android:name="android.hardware.nfc" android:required="false" />
```

El permiso `NFC` es **normal**: no hay que pedirlo en tiempo de ejecución (ver [Permisos](27-permisos.md)).

### 2.2 ¿Hay NFC? ¿Está encendido?

```kotlin
enum class EstadoNfc { NO_DISPONIBLE, APAGADO, LISTO }

fun estadoNfc(context: Context): EstadoNfc {
    val adapter = NfcAdapter.getDefaultAdapter(context) ?: return EstadoNfc.NO_DISPONIBLE
    return if (adapter.isEnabled) EstadoNfc.LISTO else EstadoNfc.APAGADO
}

fun abrirAjustesNfc(context: Context) {
    context.startActivity(Intent(Settings.ACTION_NFC_SETTINGS))
}
```

| Estado | Qué mostrar |
|---|---|
| `NO_DISPONIBLE` | "Tu móvil no tiene NFC". Oculta la función |
| `APAGADO` | Botón "Activar NFC" que abre los ajustes. Tu app **no** puede encenderlo |
| `LISTO` | "Acerca el móvil a la etiqueta" |

> El usuario puede apagar el NFC mientras usas la app. Si quieres enterarte al momento, escucha el broadcast `NfcAdapter.ACTION_ADAPTER_STATE_CHANGED`. Para la mayoría de apps basta con comprobarlo en cada `onResume`.

---

## 3. Tres formas de recibir una etiqueta

| Forma | Cuándo | La app… |
|---|---|---|
| **Intent filter** en el manifest | El usuario acerca el móvil **con la app cerrada** | Se abre sola |
| **Reader mode** (`enableReaderMode`) | La app está **abierta** en una pantalla que espera etiquetas | Recibe el `Tag` directamente, sin Intents ni sonidos raros |
| **Foreground dispatch** (`enableForegroundDispatch`) | Lo mismo, a la antigua | Recibe un Intent en `onNewIntent` |

> **Recomendación:** reader mode para la app abierta e intent filter para abrir la app. El foreground dispatch funciona, pero tiene más piezas y el sistema sigue mostrando su propio comportamiento por encima. Lo verás en tutoriales viejos.

### 3.1 Cómo decide Android quién abre una etiqueta

Cuando acercas una etiqueta y **ninguna app tiene reader mode activo**, Android prueba en este orden:

1. **`ACTION_NDEF_DISCOVERED`**: si la etiqueta tiene NDEF y una app declaró ese tipo (ese esquema, host o MIME).
2. **`ACTION_TECH_DISCOVERED`**: si una app declaró esas tecnologías.
3. **`ACTION_TAG_DISCOVERED`**: el último recurso.

Si la etiqueta tiene un **AAR**, Android abre esa app sí o sí (o su ficha de Play). Si tiene un registro URI y nadie lo reclama, abre el enlace con `ACTION_VIEW`, como un [deep link](42-deep-links.md).

---

## 4. Abrir la app al acercar una etiqueta

```xml
<activity android:name=".MainActivity" android:exported="true" android:launchMode="singleTop">

    <!-- Etiquetas con un enlace https://tatisnela.com/mesa/... -->
    <intent-filter>
        <action android:name="android.nfc.action.NDEF_DISCOVERED" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:scheme="https"
              android:host="tatisnela.com"
              android:pathPrefix="/mesa/" />
    </intent-filter>

    <!-- O etiquetas con un tipo MIME propio -->
    <intent-filter>
        <action android:name="android.nfc.action.NDEF_DISCOVERED" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="application/vnd.tatisnela.mesa" />
    </intent-filter>
</activity>
```

Al llegar, el Intent trae la etiqueta y sus mensajes como extras:

```kotlin
private fun leerIntentNfc(intent: Intent) {
    if (intent.action != NfcAdapter.ACTION_NDEF_DISCOVERED) return

    // El enlace del primer registro URI ya viene en intent.data
    val uri: Uri? = intent.data

    // Todos los mensajes, si quieres más
    val mensajes = IntentCompat.getParcelableArrayExtra(
        intent, NfcAdapter.EXTRA_NDEF_MESSAGES, NdefMessage::class.java
    )

    // La etiqueta en sí (para leer el UID o escribir)
    val tag = IntentCompat.getParcelableExtra(intent, NfcAdapter.EXTRA_TAG, Tag::class.java)
}
```

Llámalo desde `onCreate` y `onNewIntent`, igual que con los [deep links](42-deep-links.md).

> Si la etiqueta guarda `https://tatisnela.com/mesa/5`, puedes reutilizar tu traductor `DeepLinks.aRutas(intent.data)`: el mismo código sirve para un enlace de WhatsApp y para una etiqueta NFC.

---

## 5. Reader mode: la app abierta escucha etiquetas

### 5.1 La idea

```kotlin
adapter.enableReaderMode(activity, callback, flags, extras)
adapter.disableReaderMode(activity)
```

- Solo funciona con la Activity **en primer plano** (entre `onResume` y `onPause`).
- El `callback` recibe el `Tag` en un **hilo secundario** (no el principal).
- Mientras está activo, Android **no** lanza Intents de NFC para otras apps.

| Flag | Para qué |
|---|---|
| `FLAG_READER_NFC_A`, `_B`, `_F`, `_V` | Qué tecnologías escuchar. Pon las cuatro para leer cualquier etiqueta |
| `FLAG_READER_SKIP_NDEF_CHECK` | No comprueba NDEF (más rápido). **No** lo pongas si vas a leer NDEF |
| `FLAG_READER_NO_PLATFORM_SOUNDS` | Quita el pitido del sistema (pon tu propio sonido o vibración) |

### 5.2 En Compose

`LifecycleResumeEffect` ejecuta un bloque en cada `onResume` y su limpieza en `onPause`. Justo lo que pide el reader mode:

```kotlin
@Composable
fun EscucharEtiquetas(onEtiqueta: (Tag) -> Unit) {
    val activity = LocalActivity.current ?: return
    val adapter = remember { NfcAdapter.getDefaultAdapter(activity) } ?: return
    val alLeer by rememberUpdatedState(onEtiqueta)

    LifecycleResumeEffect(adapter) {
        val flags = NfcAdapter.FLAG_READER_NFC_A or
            NfcAdapter.FLAG_READER_NFC_B or
            NfcAdapter.FLAG_READER_NFC_F or
            NfcAdapter.FLAG_READER_NFC_V

        adapter.enableReaderMode(activity, { tag -> alLeer(tag) }, flags, null)

        onPauseOrDispose { adapter.disableReaderMode(activity) }
    }
}
```

Úsalo en la pantalla que espera etiquetas:

```kotlin
@Composable
fun LectorScreen(viewModel: LectorViewModel = hiltViewModel()) {
    EscucharEtiquetas(onEtiqueta = viewModel::etiquetaDetectada)
    // ... resto de la pantalla
}
```

> El `Tag` llega en otro hilo. El ViewModel lo recibe y hace la lectura en `Dispatchers.IO` (ver [Corrutinas](20-corrutinas.md)). Nunca toques la UI desde el callback.

---

## 6. Leer

### 6.1 El UID

```kotlin
fun Tag.uidHex(): String = id.joinToString(":") { "%02X".format(it) }   // "04:A2:3B:..."
```

> El UID sirve para **identificar** una etiqueta ("esta es la de la mesa 5"), pero **no** para seguridad: se puede copiar. Nunca abras una puerta o confirmes un pago solo por el UID.

### 6.2 El mensaje NDEF

```kotlin
suspend fun leerNdef(tag: Tag): NdefMessage? = withContext(Dispatchers.IO) {
    val ndef = Ndef.get(tag) ?: return@withContext null   // no es NDEF
    ndef.use {
        it.connect()
        it.ndefMessage           // null si la etiqueta está vacía
    }
}
```

| Llamada | Qué hace |
|---|---|
| `Ndef.get(tag)` | Devuelve el "enchufe" NDEF, o `null` si la etiqueta no habla NDEF |
| `connect()` | Abre la conexión. **Bloquea**: siempre en `Dispatchers.IO` |
| `ndefMessage` | Lee el mensaje actual |
| `cachedNdefMessage` | El mensaje que Android leyó al detectar la etiqueta, sin volver a conectar |
| `close()` (con `use`) | Cierra la conexión. Imprescindible |

### 6.3 Entender cada registro

```kotlin
sealed interface ContenidoNfc {
    data class Enlace(val uri: Uri) : ContenidoNfc
    data class Texto(val texto: String, val idioma: String) : ContenidoNfc
    data class Mime(val tipo: String, val datos: ByteArray) : ContenidoNfc
    data class App(val paquete: String) : ContenidoNfc
    data object Desconocido : ContenidoNfc
}

fun NdefRecord.aContenido(): ContenidoNfc {
    // 1. Enlaces (sirve para URI "bien conocidas" y absolutas)
    toUri()?.let { return ContenidoNfc.Enlace(it) }

    return when (tnf) {
        NdefRecord.TNF_WELL_KNOWN ->
            if (type.contentEquals(NdefRecord.RTD_TEXT)) leerTexto() else ContenidoNfc.Desconocido

        NdefRecord.TNF_MIME_MEDIA ->
            ContenidoNfc.Mime(String(type, Charsets.US_ASCII), payload)

        NdefRecord.TNF_EXTERNAL_TYPE ->
            if (String(type, Charsets.US_ASCII) == "android.com:pkg")
                ContenidoNfc.App(String(payload, Charsets.US_ASCII))
            else ContenidoNfc.Desconocido

        else -> ContenidoNfc.Desconocido
    }
}

/** Un registro de texto empieza con: [estado][idioma...][texto...] */
private fun NdefRecord.leerTexto(): ContenidoNfc.Texto {
    val estado = payload[0].toInt()
    val esUtf16 = (estado and 0x80) != 0
    val largoIdioma = estado and 0x3F
    val idioma = String(payload, 1, largoIdioma, Charsets.US_ASCII)
    val texto = String(
        payload, 1 + largoIdioma, payload.size - 1 - largoIdioma,
        if (esUtf16) Charsets.UTF_16 else Charsets.UTF_8
    )
    return ContenidoNfc.Texto(texto, idioma)
}
```

> **TNF** (Type Name Format) dice **cómo** interpretar el campo `type`. Es un número del 0 al 7; las constantes `TNF_*` te ahorran recordarlos.

---

## 7. Escribir

### 7.1 Crear el mensaje

```kotlin
val mensaje = NdefMessage(
    NdefRecord.createUri("https://tatisnela.com/mesa/5"),
    NdefRecord.createTextRecord("es", "Mesa 5 - Terraza"),
)
```

> **¿Pongo AAR?** Con AAR, quien no tenga tu app va a **Play Store**. Sin AAR, el enlace `https` abre tu **web** (o tu app, si es un [App Link](42-deep-links.md) verificado). Para clientes de un restaurante, que quizá no tienen la app, mejor **sin AAR**.

### 7.2 Grabar

Una etiqueta nueva puede venir **sin formatear** (no es NDEF todavía). En ese caso se usa `NdefFormatable`:

```kotlin
class EtiquetaNoCompatible : Exception("Esta etiqueta no admite NDEF")
class EtiquetaSoloLectura : Exception("La etiqueta está bloqueada")
class EtiquetaPequena(val necesita: Int, val cabe: Int) :
    Exception("El mensaje ocupa $necesita bytes y la etiqueta admite $cabe")

suspend fun escribirNdef(tag: Tag, mensaje: NdefMessage) = withContext(Dispatchers.IO) {
    val ndef = Ndef.get(tag)
    if (ndef != null) {
        ndef.use {
            it.connect()
            if (!it.isWritable) throw EtiquetaSoloLectura()
            val tamano = mensaje.byteArrayLength
            if (tamano > it.maxSize) throw EtiquetaPequena(tamano, it.maxSize)
            it.writeNdefMessage(mensaje)
        }
    } else {
        val formateable = NdefFormatable.get(tag) ?: throw EtiquetaNoCompatible()
        formateable.use {
            it.connect()
            it.format(mensaje)          // formatea y escribe a la vez
        }
    }
}
```

### 7.3 Bloquear (para siempre)

```kotlin
ndef.makeReadOnly()
```

> **No se puede deshacer.** Una etiqueta bloqueada ya no se puede volver a grabar nunca. Úsalo solo en etiquetas definitivas (por ejemplo, pegadas en un lugar público, para que nadie las regrabe con otro enlace) y pide confirmación antes.

### 7.4 Errores al leer o escribir

| Excepción | Causa típica | Mensaje al usuario |
|---|---|---|
| `TagLostException` | Se apartó el móvil antes de terminar | "Mantén el móvil quieto sobre la etiqueta" |
| `IOException` | Fallo de comunicación | "No se pudo leer, inténtalo otra vez" |
| `FormatException` | Datos NDEF corruptos | "La etiqueta tiene datos dañados" |
| `EtiquetaPequena` (nuestra) | El mensaje no cabe | "Usa una etiqueta más grande (NTAG215)" |
| `EtiquetaSoloLectura` (nuestra) | Está bloqueada | "Esta etiqueta no se puede regrabar" |

Atrápalas en el ViewModel, como vimos en [Excepciones](39-kotlin-excepciones.md).

---

## 8. Más allá de NDEF

### 8.1 Hablar con la tecnología directamente

Algunas tarjetas (transporte, identificación) no usan NDEF. Se habla con ellas mandando bytes (comandos APDU):

```kotlin
IsoDep.get(tag)?.use { iso ->
    iso.connect()
    val respuesta: ByteArray = iso.transceive(comando)
}
```

Necesitas la documentación del fabricante. Además, muchas están **cifradas** a propósito.

### 8.2 HCE: que el móvil **sea** la tarjeta

**Host-based Card Emulation** hace que tu app responda como una tarjeta cuando el móvil se acerca a un lector. Es lo que usan las apps de pago, de transporte o de llaves de hotel. Se implementa con un `HostApduService` y unos identificadores (AID) registrados en el manifest. Es un tema avanzado y, para pagos, requiere certificaciones del banco o de la red de tarjetas.

### 8.3 Android Beam ya no existe

Android Beam (pasar datos entre dos móviles juntándolos) se quitó en **Android 14**. Para compartir entre móviles usa **Quick Share** con un Intent `ACTION_SEND` (ver [Intents](41-intents.md)) o [Bluetooth](28-bluetooth.md).

---

## 9. Proyecto: mesas con NFC

### 9.1 Qué vamos a hacer

- Un sticker NFC en cada mesa con `https://tatisnela.com/mesa/5`.
- **Cliente con la app:** acerca el móvil (con la app cerrada o abierta) y se abre la carta con "Mesa 5" ya elegida.
- **Cliente sin la app:** se abre la web de la mesa.
- **Administrador:** una pantalla "Grabar mesas" donde elige el número, acerca la etiqueta y la graba.

### 9.2 Repositorio de NFC

```kotlin
interface NfcRepository {
    fun estado(): EstadoNfc
    suspend fun leer(tag: Tag): List<ContenidoNfc>
    suspend fun escribirMesa(tag: Tag, mesa: Int)
}

class NfcRepositoryImpl @Inject constructor(
    @ApplicationContext private val context: Context,
) : NfcRepository {

    override fun estado() = estadoNfc(context)

    override suspend fun leer(tag: Tag): List<ContenidoNfc> =
        leerNdef(tag)?.records?.map { it.aContenido() }.orEmpty()

    override suspend fun escribirMesa(tag: Tag, mesa: Int) {
        val mensaje = NdefMessage(
            NdefRecord.createUri("https://tatisnela.com/mesa/$mesa"),
            NdefRecord.createTextRecord("es", "Mesa $mesa"),
        )
        escribirNdef(tag, mensaje)
    }
}

@Module @InstallIn(SingletonComponent::class)
abstract class NfcModule {
    @Binds abstract fun bindNfc(impl: NfcRepositoryImpl): NfcRepository
}
```

> Las funciones `leerNdef`, `escribirNdef` y `aContenido` son las de las secciones 6 y 7. Ponlas en `data/nfc/`.

### 9.3 Estado de la pantalla

```kotlin
sealed interface ModoNfc {
    data object Leer : ModoNfc
    data class Grabar(val mesa: Int) : ModoNfc
}

data class MesasNfcUiState(
    val nfc: EstadoNfc = EstadoNfc.LISTO,
    val modo: ModoNfc = ModoNfc.Leer,
    val ocupado: Boolean = false,
    val ultimaMesaLeida: Int? = null,
    val ultimoUid: String? = null,
    val mensaje: String? = null,
)
```

### 9.4 ViewModel

```kotlin
@HiltViewModel
class MesasNfcViewModel @Inject constructor(
    private val repo: NfcRepository,
) : ViewModel() {

    private val _estado = MutableStateFlow(MesasNfcUiState(nfc = repo.estado()))
    val estado: StateFlow<MesasNfcUiState> = _estado.asStateFlow()

    fun revisarNfc() = _estado.update { it.copy(nfc = repo.estado()) }

    fun modoLeer() = _estado.update { it.copy(modo = ModoNfc.Leer) }
    fun modoGrabar(mesa: Int) = _estado.update { it.copy(modo = ModoNfc.Grabar(mesa)) }

    /** Llega desde el hilo del lector NFC. */
    fun etiquetaDetectada(tag: Tag) {
        if (_estado.value.ocupado) return
        _estado.update { it.copy(ocupado = true, ultimoUid = tag.uidHex()) }

        viewModelScope.launch {
            val mensaje = try {
                when (val modo = _estado.value.modo) {
                    ModoNfc.Leer -> {
                        val mesa = repo.leer(tag)
                            .filterIsInstance<ContenidoNfc.Enlace>()
                            .firstNotNullOfOrNull { mesaDesde(it.uri) }
                        _estado.update { it.copy(ultimaMesaLeida = mesa) }
                        if (mesa != null) "Mesa $mesa" else "Esta etiqueta no es de una mesa"
                    }
                    is ModoNfc.Grabar -> {
                        repo.escribirMesa(tag, modo.mesa)
                        "Etiqueta de la mesa ${modo.mesa} grabada"
                    }
                }
            } catch (e: TagLostException) {
                "Mantén el móvil quieto sobre la etiqueta"
            } catch (e: EtiquetaPequena) {
                "No cabe: ${e.necesita} de ${e.cabe} bytes"
            } catch (e: EtiquetaSoloLectura) {
                "Esta etiqueta está bloqueada"
            } catch (e: EtiquetaNoCompatible) {
                "Esta etiqueta no es compatible"
            } catch (e: IOException) {
                "No se pudo leer, inténtalo otra vez"
            } catch (e: FormatException) {
                "La etiqueta tiene datos dañados"
            }
            _estado.update { it.copy(ocupado = false, mensaje = mensaje) }
        }
    }

    fun mensajeMostrado() = _estado.update { it.copy(mensaje = null) }

    private fun mesaDesde(uri: Uri): Int? =
        if (uri.host == "tatisnela.com" && uri.pathSegments.firstOrNull() == "mesa")
            uri.pathSegments.getOrNull(1)?.toIntOrNull()
        else null
}
```

> `TagLostException` es hija de `IOException`, por eso va **antes** en los `catch`.

### 9.5 Pantalla

```kotlin
@Composable
fun MesasNfcScreen(
    viewModel: MesasNfcViewModel = hiltViewModel(),
    onAbrirMesa: (Int) -> Unit,
) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val snackbar = remember { SnackbarHostState() }

    // Revisa el NFC cada vez que volvemos (por si lo activó en Ajustes)
    LifecycleResumeEffect(Unit) {
        viewModel.revisarNfc()
        onPauseOrDispose { }
    }

    if (estado.nfc == EstadoNfc.LISTO) {
        EscucharEtiquetas(onEtiqueta = viewModel::etiquetaDetectada)
    }

    LaunchedEffect(estado.mensaje) {
        estado.mensaje?.let {
            snackbar.showSnackbar(it)
            viewModel.mensajeMostrado()
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(
            Modifier.padding(padding).fillMaxSize().padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            when (estado.nfc) {
                EstadoNfc.NO_DISPONIBLE -> Text("Este móvil no tiene NFC")
                EstadoNfc.APAGADO -> {
                    Text("El NFC está apagado")
                    Button(onClick = { abrirAjustesNfc(context) }) { Text("Activar NFC") }
                }
                EstadoNfc.LISTO -> {
                    SelectorModo(
                        modo = estado.modo,
                        onLeer = viewModel::modoLeer,
                        onGrabar = viewModel::modoGrabar,
                    )
                    Spacer(Modifier.height(32.dp))
                    Icon(Icons.Default.Nfc, null, Modifier.size(96.dp))
                    Text(
                        when (val m = estado.modo) {
                            ModoNfc.Leer -> "Acerca el móvil a la etiqueta de la mesa"
                            is ModoNfc.Grabar -> "Acerca una etiqueta para grabar la mesa ${m.mesa}"
                        },
                        textAlign = TextAlign.Center,
                    )
                    if (estado.ocupado) LinearProgressIndicator(Modifier.padding(top = 16.dp))

                    estado.ultimaMesaLeida?.let { mesa ->
                        Spacer(Modifier.height(24.dp))
                        Button(onClick = { onAbrirMesa(mesa) }) { Text("Abrir carta de la mesa $mesa") }
                    }
                    estado.ultimoUid?.let { Text("UID: $it", style = MaterialTheme.typography.bodySmall) }
                }
            }
        }
    }
}

@Composable
private fun SelectorModo(modo: ModoNfc, onLeer: () -> Unit, onGrabar: (Int) -> Unit) {
    var mesa by rememberSaveable { mutableIntStateOf(1) }
    SingleChoiceSegmentedButtonRow {
        SegmentedButton(
            selected = modo is ModoNfc.Leer, onClick = onLeer,
            shape = SegmentedButtonDefaults.itemShape(0, 2),
        ) { Text("Leer") }
        SegmentedButton(
            selected = modo is ModoNfc.Grabar, onClick = { onGrabar(mesa) },
            shape = SegmentedButtonDefaults.itemShape(1, 2),
        ) { Text("Grabar") }
    }
    if (modo is ModoNfc.Grabar) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = { if (mesa > 1) { mesa--; onGrabar(mesa) } }) { Icon(Icons.Default.Remove, "Menos") }
            Text("Mesa $mesa", style = MaterialTheme.typography.titleLarge)
            IconButton(onClick = { mesa++; onGrabar(mesa) }) { Icon(Icons.Default.Add, "Más") }
        }
    }
}
```

### 9.6 Abrir la app con la etiqueta

Añade el intent filter `NDEF_DISCOVERED` de la sección 4 y, en el traductor de [deep links](42-deep-links.md), una ruta más:

```kotlin
partes[0] == "mesa" && partes.size == 2 -> {
    val mesa = partes[1].toIntOrNull() ?: return listOf(Main, EnlaceInvalido)
    listOf(Main, Menu, CartaMesa(mesa))
}
```

Y en `MainActivity.leer(intent)` acepta las dos acciones:

```kotlin
if (intent?.action == Intent.ACTION_VIEW ||
    intent?.action == NfcAdapter.ACTION_NDEF_DISCOVERED
) {
    enlacePendiente.value = DeepLinks.aRutas(intent.data)
}
```

### 9.7 Probarlo

1. Abre "Grabar mesas", elige la mesa 5, acerca una etiqueta NTAG. Debe decir "Etiqueta de la mesa 5 grabada".
2. Cambia a "Leer" y acércala: "Mesa 5".
3. Cierra la app y acerca la etiqueta: se abre en la carta de la mesa 5.
4. Desinstala la app (o usa otro móvil) y acércala: se abre la web.
5. Aparta el móvil a mitad de grabar: debe salir "Mantén el móvil quieto…", no un crash.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Saber si hay NFC | `NfcAdapter.getDefaultAdapter(context)` (`null` = no hay) |
| Saber si está encendido | `adapter.isEnabled` |
| Mandar a encenderlo | `Settings.ACTION_NFC_SETTINGS` |
| Abrir la app al acercar una etiqueta | `<intent-filter>` con `NDEF_DISCOVERED` |
| Leer con la app abierta | `enableReaderMode` en `LifecycleResumeEffect` |
| Leer el mensaje | `Ndef.get(tag)` → `connect()` → `ndefMessage`, en `Dispatchers.IO` |
| Leer un enlace | `record.toUri()` |
| Escribir | `Ndef.writeNdefMessage(...)` o `NdefFormatable.format(...)` |
| Identificar la etiqueta | `tag.id` (UID, no es secreto) |
| Que solo abra mi app | Registro AAR |
| Ser una tarjeta | HCE con `HostApduService` |

---

## Errores comunes

- **No pasa nada al acercar la etiqueta**: el NFC está apagado, la antena del móvil está en otro sitio (prueba por toda la parte de atrás) o la funda es metálica.
- **La UI se congela o salta un ANR**: hiciste `connect()` o `writeNdefMessage()` en el hilo principal. Son llamadas que bloquean: usa `Dispatchers.IO`.
- **El reader mode no recibe nada**: lo activaste antes de `onResume` o no lo vuelves a activar al regresar a la app. Usa `LifecycleResumeEffect`. (Con `enableForegroundDispatch` fuera de `onResume`, la app se cae con `IllegalStateException`.)
- **Se abre otra app al acercar la etiqueta con tu app abierta**: no activaste el reader mode en esa pantalla.
- **`TagLostException`** todo el rato: el usuario mueve el móvil. Pide que lo deje quieto y vuelve a intentarlo.
- **`ndefMessage` es `null`**: la etiqueta está vacía. No es un error.
- **`Ndef.get(tag)` es `null`**: la etiqueta no está formateada (usa `NdefFormatable`) o no es compatible con NDEF.
- **El texto sale con caracteres raros al principio**: leíste `payload` entero sin saltarte el byte de estado y el idioma.
- **Usar el UID como contraseña**: se puede clonar. Nunca.
- **`makeReadOnly()` por error**: no tiene vuelta atrás. Pide confirmación.

---

## Ejercicios

1. **Lector universal.** Haz una pantalla que muestre **todos** los registros de cualquier etiqueta con su tipo (enlace, texto, MIME, app) y el UID.
2. **Vibrar al leer.** Activa `FLAG_READER_NO_PLATFORM_SOUNDS` y haz vibrar el móvil tú mismo (ver [Sensores](35-sensores.md) y `Vibrator`).
3. **Etiqueta de Wi-Fi.** Escribe un registro MIME `application/vnd.wfa.wsc` investigando el formato, o más fácil: un registro de texto con la contraseña del Wi-Fi del restaurante que la app copie al portapapeles.
4. **Inventario.** Pega etiquetas en los botes de la despensa. Al acercar el móvil, guarda en [Room](05-room.md) la fecha y el UID para saber cuándo se revisó cada producto.
5. **Bloquear con confirmación.** Añade "Bloquear etiqueta" con un `AlertDialog` que explique que no se puede deshacer.

---

## Fuentes

- [Introducción a NFC (Android Developers)](https://developer.android.com/develop/connectivity/nfc)
- [NFC básico: NDEF, intents y tag dispatch](https://developer.android.com/develop/connectivity/nfc/nfc)
- [NFC avanzado: tecnologías, foreground dispatch](https://developer.android.com/develop/connectivity/nfc/advanced-nfc)
- [`NfcAdapter.enableReaderMode`](https://developer.android.com/reference/android/nfc/NfcAdapter#enableReaderMode(android.app.Activity,%20android.nfc.NfcAdapter.ReaderCallback,%20int,%20android.os.Bundle))
- [`NdefRecord`](https://developer.android.com/reference/android/nfc/NdefRecord)
- [Host-based Card Emulation](https://developer.android.com/develop/connectivity/nfc/hce)
- [`LifecycleResumeEffect`](https://developer.android.com/topic/libraries/architecture/compose#lifecycle-effects)
- [Cambios de Android 14 (eliminación de Android Beam)](https://developer.android.com/about/versions/14/behavior-changes-all)
