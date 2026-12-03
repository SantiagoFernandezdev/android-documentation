# Deep links y App Links: abrir tu app desde un enlace

> Un **deep link** es un enlace que abre **una pantalla concreta** de tu app, no solo la portada. Por ejemplo, `https://tatisnela.com/pedido/42` abre el detalle del pedido 42 directamente.
> Vemos los tres tipos (deep link con esquema propio, Web Link y **App Link verificado**), cómo declararlos en el manifest, cómo leerlos y convertirlos en rutas de [Navigation 3](07-navegacion.md), el archivo `assetlinks.json`, cómo probarlos con `adb` y cómo usarlos desde notificaciones.
> Al final, la app del restaurante responde a enlaces de **pedido**, **plato** y **menú**, con una pantalla de "enlace no válido".

| Pieza | De dónde viene |
|---|---|
| `<intent-filter>` con `<data>` | Manifest de Android |
| `Intent.data`, `Uri` | Android (sin dependencias) |
| `assetlinks.json` | Un archivo que subes a **tu sitio web** |
| `DomainVerificationManager` | Android 12+ (sin dependencias) |

Antes de este tema conviene haber leído [Intents](41-intents.md) y [Navegación](07-navegacion.md).

---

## 1. La idea

Cuando alguien toca un enlace, Android crea un **Intent implícito** con:

- acción `ACTION_VIEW`
- datos: el enlace como `Uri`
- categoría `BROWSABLE` (viene de un navegador, un chat, un correo…)

Android busca qué apps declararon que saben abrir ese enlace. Si tu app está en la lista, puede abrirse **directamente en la pantalla correcta**.

```
https://tatisnela.com/pedido/42
└─┬─┘   └─────┬─────┘└───┬───┘
esquema     host        ruta (path)
```

---

## 2. Los tres tipos

| Tipo | Ejemplo | ¿Quién puede abrirlo? | ¿Pregunta "Abrir con"? |
|---|---|---|---|
| **Deep link con esquema propio** | `tatisnela://pedido/42` | Cualquier app que declare ese esquema | Sí, si hay varias |
| **Web Link** | `https://tatisnela.com/pedido/42` sin verificar | Desde Android 12, **solo el navegador** (salvo que el usuario lo active a mano) | — |
| **App Link** (verificado) | `https://tatisnela.com/pedido/42` con `autoVerify` y `assetlinks.json` | **Solo tu app** | **No**, abre tu app directamente |

> **¿Cuál uso?** Para enlaces que la gente comparte (WhatsApp, correo, redes): **App Links**. Si la app no está instalada, el mismo enlace abre tu web. El esquema propio sirve para cosas internas (notificaciones, widgets, pruebas), porque cualquier otra app podría declarar `tatisnela://` también.

> **Firebase Dynamic Links ya no existe.** Google lo apagó en agosto de 2025. Si ves tutoriales con `FirebaseDynamicLinks`, no los sigas: usa App Links.

---

## 3. Deep link con esquema propio (el más fácil)

### 3.1 Manifest

```xml
<activity
    android:name=".MainActivity"
    android:exported="true"
    android:launchMode="singleTop">

    <!-- El de siempre: icono en el launcher -->
    <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
    </intent-filter>

    <!-- tatisnela://pedido/42 , tatisnela://plato/7 , tatisnela://menu -->
    <intent-filter>
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="tatisnela" />
    </intent-filter>
</activity>
```

| Línea | Por qué |
|---|---|
| `exported="true"` | Otras apps (el navegador, WhatsApp) tienen que poder abrir esta Activity |
| `launchMode="singleTop"` | Si la app ya está abierta, el enlace llega a `onNewIntent` en vez de abrir otra copia encima |
| `ACTION_VIEW` | Los enlaces siempre llegan con esta acción |
| `DEFAULT` | Sin ella, los Intents implícitos no te encuentran |
| `BROWSABLE` | Sin ella, **no** se abre desde el navegador ni desde enlaces en otras apps |
| `<data scheme>` | Qué enlaces aceptas |

> Pon cada tipo de enlace en **su propio** `<intent-filter>`. Los `<data>` dentro de un mismo filtro se **mezclan** entre sí (todos los esquemas con todos los hosts), y eso suele aceptar más de lo que querías.

### 3.2 Probarlo sin escribir código

Con el móvil o el emulador conectado:

```bash
adb shell am start -W -a android.intent.action.VIEW \
    -d "tatisnela://pedido/42" com.example.tatisnelaexcercise
```

Si la app se abre, el manifest está bien. Falta leer el enlace.

---

## 4. Leer el enlace y convertirlo en rutas

El enlace llega en `intent.data` (un `Uri`). Sus partes:

```kotlin
val uri = Uri.parse("https://tatisnela.com/pedido/42?origen=whatsapp")

uri.scheme              // "https"
uri.host                // "tatisnela.com"
uri.path                // "/pedido/42"
uri.pathSegments        // ["pedido", "42"]
uri.lastPathSegment     // "42"
uri.getQueryParameter("origen")  // "whatsapp"
```

> Con esquema propio, lo que va después de `://` es el **host**: en `tatisnela://pedido/42`, el host es `pedido` y `pathSegments` es `["42"]`. Por eso abajo juntamos host y segmentos.

### 4.1 Un traductor: de `Uri` a back stack

Con Navigation 3 el back stack es **una lista de claves**. Un deep link solo tiene que decir **qué lista** quieres. Lo ponemos en una función pura, fácil de probar:

```kotlin
object DeepLinks {

    private val hostsWeb = setOf("tatisnela.com", "www.tatisnela.com")

    /** Devuelve la pila de pantallas para ese enlace, o null si no lo entendemos. */
    fun aRutas(uri: Uri?): List<Ruta>? {
        if (uri == null) return null

        val partes: List<String> = when (uri.scheme) {
            "tatisnela" -> listOfNotNull(uri.host) + uri.pathSegments
            "https" -> if (uri.host in hostsWeb) uri.pathSegments else return null
            else -> return null
        }

        return when {
            partes.isEmpty() -> listOf(Main)

            partes[0] == "menu" -> listOf(Main, Menu)

            partes[0] == "pedido" && partes.size == 2 -> {
                val id = partes[1].toLongOrNull() ?: return listOf(Main, EnlaceInvalido)
                listOf(Main, Pedidos, DetallePedido(id))
            }

            partes[0] == "plato" && partes.size == 2 -> {
                val id = partes[1].toIntOrNull() ?: return listOf(Main, EnlaceInvalido)
                listOf(Main, Menu, DetallePlato(id))
            }

            else -> listOf(Main, EnlaceInvalido)
        }
    }
}
```

Fíjate en dos decisiones:

- **Se construye la pila completa** (`Main → Pedidos → DetallePedido`). Así, al pulsar "atrás" el usuario llega a la lista de pedidos y luego al inicio, como si hubiera navegado él. Si solo pusieras `DetallePedido`, "atrás" cerraría la app.
- **Nunca confíes en el enlace.** Cualquiera puede escribir `tatisnela://pedido/hola`. Por eso `toLongOrNull()` y una pantalla `EnlaceInvalido` en vez de un crash.

### 4.2 Recibirlo en la `MainActivity`

Es el mismo patrón que usamos con las [notificaciones](31-notificaciones-push-fcm.md): un `StateFlow` con lo que hay que abrir, y la navegación lo consume.

```kotlin
class MainActivity : ComponentActivity() {

    private val enlacePendiente = MutableStateFlow<List<Ruta>?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Solo la primera vez: al girar la pantalla, el Intent sigue siendo
        // el mismo y no queremos volver a navegar.
        if (savedInstanceState == null) leer(intent)

        setContent {
            val enlace by enlacePendiente.collectAsStateWithLifecycle()
            AppNavigation(
                enlace = enlace,
                onEnlaceAbierto = { enlacePendiente.value = null },
            )
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        leer(intent)
    }

    private fun leer(intent: Intent?) {
        if (intent?.action != Intent.ACTION_VIEW) return
        enlacePendiente.value = DeepLinks.aRutas(intent.data)
    }
}
```

### 4.3 Aplicarlo al back stack

```kotlin
@Composable
fun AppNavigation(enlace: List<Ruta>?, onEnlaceAbierto: () -> Unit) {
    val backStack = rememberNavBackStack(Main)

    LaunchedEffect(enlace) {
        if (enlace != null) {
            backStack.clear()
            backStack.addAll(enlace)
            onEnlaceAbierto()
        }
    }

    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryProvider = entryProvider {
            entry<Main> { InicioScreen(/* ... */) }
            entry<Menu> { MenuScreen(/* ... */) }
            entry<Pedidos> { PedidosScreen(/* ... */) }
            entry<DetallePedido> { clave -> DetallePedidoScreen(clave.pedidoId) }
            entry<DetallePlato> { clave -> DetallePlatoScreen(clave.platoId) }
            entry<EnlaceInvalido> {
                EnlaceInvalidoScreen(onIrAlInicio = {
                    backStack.clear(); backStack.add(Main)
                })
            }
        }
    )
}
```

> **¿Y Navigation 2 (`navDeepLink`)?** En Navigation 2 cada `composable(...)` tenía `deepLinks = listOf(navDeepLink { uriPattern = ... })`. Navigation 3 no trae eso: tú lees el `Uri` y armas la lista. Es más código, pero lo controlas todo y es fácil de probar.

### 4.4 Pantallas con sesión

Si el pedido solo lo puede ver alguien con sesión iniciada (ver [Inicio de sesión](44-inicio-sesion.md)), no abras el detalle directamente. Guarda el enlace y llévalo al login:

```kotlin
val destino = DeepLinks.aRutas(uri)
val pila = if (sesionIniciada) destino else listOf(Login(despues = destino))
```

Cuando el login termina, navegas a `despues`. Es mejor que perder el enlace.

---

## 5. Web Links y App Links (`https`)

### 5.1 Manifest con `autoVerify`

```xml
<intent-filter android:autoVerify="true">
    <action android:name="android.intent.action.VIEW" />
    <category android:name="android.intent.category.DEFAULT" />
    <category android:name="android.intent.category.BROWSABLE" />

    <data android:scheme="https" />
    <data android:host="tatisnela.com" />
    <data android:host="www.tatisnela.com" />
    <data android:pathPrefix="/pedido/" />
    <data android:pathPrefix="/plato/" />
    <data android:path="/menu" />
</intent-filter>
```

| Atributo de `<data>` | Acepta | Ejemplo |
|---|---|---|
| `path` | Exactamente esa ruta | `/menu` |
| `pathPrefix` | Todo lo que empiece así | `/pedido/` → `/pedido/42` |
| `pathPattern` | Un patrón sencillo (`.*`) | `/pedido/.*` |
| `pathSuffix` (API 31+) | Todo lo que termine así | `.pdf` |
| `pathAdvancedPattern` (API 31+) | Un patrón tipo regex | `/pedido/[0-9]+` |

> Si no pones ningún `path`, aceptas **toda** la web, incluido `/blog` o `/contacto`, que quizá tu app no sabe mostrar. Declara solo lo que tienes.

`android:autoVerify="true"` le dice a Android: "al instalar la app, **comprueba** que esa web es mía". Android lo comprueba descargando un archivo de tu web.

### 5.2 El archivo `assetlinks.json`

Debe estar en:

```
https://tatisnela.com/.well-known/assetlinks.json
```

(y también en `www.tatisnela.com` si declaraste ese host).

```json
[
  {
    "relation": ["delegate_permission/common.handle_all_urls"],
    "target": {
      "namespace": "android_app",
      "package_name": "com.example.tatisnelaexcercise",
      "sha256_cert_fingerprints": [
        "AA:BB:CC:...:FF"
      ]
    }
  }
]
```

| Campo | Qué poner |
|---|---|
| `package_name` | El `applicationId` de tu app |
| `sha256_cert_fingerprints` | La huella **SHA-256** del certificado con el que se firma la app. Puedes poner varias |

**¿De dónde saco la huella?** Hay tres certificados posibles, y cada uno tiene la suya:

| Certificado | Para qué | Cómo ver la huella |
|---|---|---|
| **Debug** | La app que instala Android Studio | `./gradlew signingReport` (o `keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android`) |
| **Subida** (upload key) | El que usas para firmar el AAB que subes | `keytool -list -v -keystore tu-clave.jks` |
| **Firma de apps de Play** | El que **de verdad** firma la app que la gente descarga | Play Console → Prueba y lanzamiento → Configuración → **Integridad de la app** → Firma de apps |

> El error más común: poner solo la huella de la clave de subida. La app que baja la gente de Play la firma **Google** con otra clave, y la verificación falla. Pon **la de Play** y, para probar, también **la de debug**. Play Console incluso te muestra un `assetlinks.json` ya hecho en **Vínculos profundos**. Más en [Publicar en Google Play](48-publicar-play.md).

Reglas del servidor:

- Por **HTTPS**, sin redirecciones.
- Con `Content-Type: application/json`.
- Accesible sin login ni bloqueos de bots.

Para comprobarlo, Google tiene una herramienta: `https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://tatisnela.com&relation=delegate_permission/common.handle_all_urls`.

### 5.3 Comprobar la verificación en el móvil

```bash
# Ver el estado de cada dominio
adb shell pm get-app-links com.example.tatisnelaexcercise

# Pedir que lo vuelva a verificar (tras subir el assetlinks.json)
adb shell pm verify-app-links --re-verify com.example.tatisnelaexcercise
```

La salida dice algo así:

```
com.example.tatisnelaexcercise:
    Domain verification state:
      tatisnela.com: verified
      www.tatisnela.com: 1024
```

| Estado | Significa |
|---|---|
| `verified` | Perfecto: los enlaces abren tu app sin preguntar |
| `none` | Aún no se ha comprobado (espera unos segundos o fuerza `--re-verify`) |
| `1024` o mayor | Falló: el archivo no está, la huella no coincide o hay una redirección |

### 5.4 Si no está verificado: que el usuario lo active

Desde Android 12, un enlace `https` **no verificado** abre siempre el navegador. El usuario puede activarlo a mano en Ajustes → Apps → tu app → **Abrir de forma predeterminada**. Puedes comprobarlo y llevarle ahí:

```kotlin
fun dominiosAprobados(context: Context): Boolean {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) return true
    val manager = context.getSystemService(DomainVerificationManager::class.java)
    val estado = manager.getDomainVerificationUserState(context.packageName) ?: return false
    return estado.hostToStateMap.values.any {
        it == DomainVerificationUserState.DOMAIN_STATE_VERIFIED ||
            it == DomainVerificationUserState.DOMAIN_STATE_SELECTED
    }
}

fun abrirAjustesDeEnlaces(context: Context) {
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        val intent = Intent(
            Settings.ACTION_APP_OPEN_BY_DEFAULT_SETTINGS,
            Uri.parse("package:${context.packageName}")
        )
        context.startActivity(intent)
    }
}
```

---

## 6. Deep links desde tu propia app

Los enlaces no solo vienen de fuera. Son una forma cómoda de decir "abre esta pantalla" desde sitios donde no tienes el back stack a mano.

### 6.1 Desde una notificación

En vez de un extra `pedidoId`, manda el enlace. Así **un solo** camino (`DeepLinks.aRutas`) sirve para todo:

```kotlin
val abrir = Intent(
    Intent.ACTION_VIEW,
    Uri.parse("tatisnela://pedido/$pedidoId"),
    context,
    MainActivity::class.java          // explícito: solo tu app lo recibe
)
val pi = PendingIntent.getActivity(
    context, pedidoId.toInt(), abrir,
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
)
```

### 6.2 Desde un widget

Con [Glance](30-widgets-glance.md):

```kotlin
val intent = Intent(Intent.ACTION_VIEW, Uri.parse("tatisnela://menu"), context, MainActivity::class.java)
Button(text = "Ver menú", onClick = actionStartActivity(intent))
```

### 6.3 Desde FCM

En el mensaje push manda `"enlace": "tatisnela://pedido/42"` dentro de `data`, y al crear la notificación usa ese `Uri`.

### 6.4 Compartir un enlace

Cuando el usuario comparte un plato, comparte la versión **https** (funciona tenga o no la app):

```kotlin
fun enlacePlato(id: Int) = "https://tatisnela.com/plato/$id"
```

---

## 7. Probar deep links

### 7.1 Con `adb`

```bash
# Esquema propio
adb shell am start -W -a android.intent.action.VIEW -d "tatisnela://pedido/42"

# App Link
adb shell am start -W -a android.intent.action.VIEW \
    -c android.intent.category.BROWSABLE \
    -d "https://tatisnela.com/pedido/42"
```

> Con `&` en la URL, ponla entre comillas simples dentro de las dobles o escápala: `-d 'https://tatisnela.com/menu?a=1\&b=2'`.

### 7.2 Con Android Studio

**Tools → App Links Assistant**:

1. Ver y añadir los `<intent-filter>`.
2. Generar el `assetlinks.json` con tu huella.
3. Probar una URL en el emulador.

Además, en **Run → Edit Configurations → Launch** puedes elegir **URL** y escribir el enlace: cada vez que pulses Run, la app se abre con él.

### 7.3 Con una prueba unitaria

Como `DeepLinks.aRutas` es una función pura, se prueba sin móvil (más en [Pruebas](47-pruebas.md)):

```kotlin
@Test
fun `pedido con id valido abre el detalle con su pila`() {
    val rutas = DeepLinks.aRutas(Uri.parse("https://tatisnela.com/pedido/42"))
    assertEquals(listOf(Main, Pedidos, DetallePedido(42)), rutas)
}

@Test
fun `pedido con id roto abre enlace invalido`() {
    val rutas = DeepLinks.aRutas(Uri.parse("tatisnela://pedido/hola"))
    assertEquals(listOf(Main, EnlaceInvalido), rutas)
}
```

> `Uri.parse` es una clase de Android. En pruebas de la carpeta `test/` necesitas **Robolectric** o mover el análisis a algo que reciba `String`. En `androidTest/` funciona directamente.

---

## 8. Seguridad

Un deep link es una **puerta de entrada pública**. Cualquiera puede mandarte cualquier cosa.

- **Valida todo**: ids numéricos con `toLongOrNull`, textos con longitud máxima, nada de rutas de archivo.
- **No hagas acciones** solo por abrir un enlace: `tatisnela://pedido/42/cancelar` no debe cancelar nada sin que el usuario pulse un botón.
- **No abras URLs que vienen dentro del enlace** (`?redirigir=https://...`) en un WebView sin comprobarlas.
- **Comprueba permisos y sesión**: que el pedido 42 exista **y sea del usuario**. Eso lo debe comprobar también el servidor.
- Los esquemas propios **no son secretos**: otra app puede registrar `tatisnela://` también. Para enlaces que importan, App Links.

---

## 9. Proyecto: enlaces del restaurante

### 9.1 Qué vamos a hacer

| Enlace | Abre | Pila |
|---|---|---|
| `https://tatisnela.com/menu` | Menú | Inicio → Menú |
| `https://tatisnela.com/plato/7` | Detalle del plato 7 | Inicio → Menú → Plato 7 |
| `https://tatisnela.com/pedido/42` | Detalle del pedido 42 | Inicio → Pedidos → Pedido 42 |
| `tatisnela://...` (los mismos) | Igual, para notificaciones y widgets | Igual |
| Cualquier otro | Pantalla "Enlace no válido" | Inicio → Enlace no válido |

Y un botón **Compartir** en el detalle del plato que manda su enlace https.

### 9.2 Rutas

```kotlin
@Serializable sealed interface Ruta : NavKey

@Serializable data object Main : Ruta
@Serializable data object Menu : Ruta
@Serializable data object Pedidos : Ruta
@Serializable data object EnlaceInvalido : Ruta
@Serializable data class DetallePedido(val pedidoId: Long) : Ruta
@Serializable data class DetallePlato(val platoId: Int) : Ruta
```

### 9.3 Manifest

```xml
<activity
    android:name=".MainActivity"
    android:exported="true"
    android:launchMode="singleTop">

    <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
    </intent-filter>

    <!-- App Links verificados -->
    <intent-filter android:autoVerify="true">
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="https" />
        <data android:host="tatisnela.com" />
        <data android:pathPrefix="/pedido/" />
        <data android:pathPrefix="/plato/" />
        <data android:path="/menu" />
    </intent-filter>

    <!-- Esquema interno -->
    <intent-filter>
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="tatisnela" />
    </intent-filter>
</activity>
```

### 9.4 El traductor

Es el `DeepLinks` de la sección 4.1, sin cambios. Ponlo en `navigation/DeepLinks.kt`.

### 9.5 Construir enlaces en un solo sitio

Para no escribir textos a mano por toda la app:

```kotlin
object Enlaces {
    private const val WEB = "https://tatisnela.com"
    private const val APP = "tatisnela:/"

    fun plato(id: Int, web: Boolean = true) = "${if (web) WEB else APP}/plato/$id"
    fun pedido(id: Long, web: Boolean = false) = "${if (web) WEB else APP}/pedido/$id"
    fun menu(web: Boolean = true) = "${if (web) WEB else APP}/menu"
}
```

> `"tatisnela:/" + "/plato/7"` da `tatisnela://plato/7`. Así el mismo `"/plato/$id"` sirve para los dos.

### 9.6 Pantalla "enlace no válido"

```kotlin
@Composable
fun EnlaceInvalidoScreen(onIrAlInicio: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Icon(Icons.Default.LinkOff, contentDescription = null, modifier = Modifier.size(64.dp))
        Spacer(Modifier.height(16.dp))
        Text("Este enlace no existe o ya no está disponible", style = MaterialTheme.typography.titleMedium, textAlign = TextAlign.Center)
        Spacer(Modifier.height(24.dp))
        Button(onClick = onIrAlInicio) { Text("Ir al inicio") }
    }
}
```

### 9.7 Plato no encontrado

El enlace puede ser válido (`/plato/999`) pero el plato no existir. Eso lo decide el ViewModel del detalle, no el traductor:

```kotlin
data class DetallePlatoUiState(
    val cargando: Boolean = true,
    val plato: Plato? = null,
    val noExiste: Boolean = false,
)

@HiltViewModel(assistedFactory = DetallePlatoViewModel.Factory::class)
class DetallePlatoViewModel @AssistedInject constructor(
    @Assisted private val platoId: Int,
    repo: MenuRepository,
) : ViewModel() {

    val estado: StateFlow<DetallePlatoUiState> = repo.observarPlato(platoId)
        .map { plato ->
            DetallePlatoUiState(cargando = false, plato = plato, noExiste = plato == null)
        }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), DetallePlatoUiState())

    @AssistedFactory
    interface Factory { fun create(platoId: Int): DetallePlatoViewModel }
}
```

En la entrada del `NavDisplay`:

```kotlin
entry<DetallePlato> { clave ->
    val vm = hiltViewModel<DetallePlatoViewModel, DetallePlatoViewModel.Factory> {
        it.create(clave.platoId)
    }
    DetallePlatoScreen(vm, onCompartir = { compartirTexto(context, Enlaces.plato(clave.platoId)) })
}
```

> Para que cada plato tenga **su propio** ViewModel dentro de Navigation 3, añade `rememberViewModelStoreNavEntryDecorator()` a los `entryDecorators` del `NavDisplay`, como vimos en [Navegación](07-navegacion.md).

### 9.8 Notificación con enlace

```kotlin
fun notificarPedidoListo(context: Context, pedidoId: Long) {
    val intent = Intent(Intent.ACTION_VIEW, Uri.parse(Enlaces.pedido(pedidoId)), context, MainActivity::class.java)
    val pi = PendingIntent.getActivity(
        context, pedidoId.toInt(), intent,
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
    )
    val n = NotificationCompat.Builder(context, Canales.PEDIDOS)
        .setSmallIcon(R.drawable.ic_pedido)
        .setContentTitle("Pedido #$pedidoId listo")
        .setContentIntent(pi)
        .setAutoCancel(true)
        .build()
    NotificationManagerCompat.from(context).notify(pedidoId.toInt(), n)
}
```

### 9.9 Probarlo

```bash
adb shell am start -W -a android.intent.action.VIEW -d "https://tatisnela.com/plato/7"
adb shell am start -W -a android.intent.action.VIEW -d "tatisnela://pedido/42"
adb shell am start -W -a android.intent.action.VIEW -d "tatisnela://pedido/abc"   # enlace no válido
```

Comprueba que **atrás** te lleva a la lista correcta y luego al inicio.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Abrir una pantalla desde un enlace | `<intent-filter>` con `VIEW` + `DEFAULT` + `BROWSABLE` + `<data>` |
| Enlace que solo abre **mi** app y sin preguntar | App Link: `https` + `autoVerify="true"` + `assetlinks.json` |
| Enlace interno (notificación, widget) | Esquema propio `tatisnela://` con Intent explícito |
| Leer el enlace | `intent.data` en `onCreate` y `onNewIntent` |
| Que "atrás" funcione bien | Construir la **pila completa** en el back stack |
| No abrir otra copia de la app | `launchMode="singleTop"` |
| Ver si el dominio está verificado | `adb shell pm get-app-links <paquete>` |
| Forzar la verificación | `adb shell pm verify-app-links --re-verify <paquete>` |
| Probar un enlace | `adb shell am start -W -a android.intent.action.VIEW -d "<url>"` |
| Huella de Play | Play Console → Integridad de la app |

---

## Errores comunes

- **El enlace abre el navegador, no la app**: el App Link no está verificado. Mira `pm get-app-links`. Casi siempre es la huella SHA-256 equivocada (pusiste la de subida y no la de Play) o el `assetlinks.json` tiene una redirección.
- **Funciona en debug pero no en la app de Play**: falta la huella de **Firma de apps de Play** en `assetlinks.json`.
- **No se abre desde WhatsApp o el navegador**: falta `BROWSABLE`.
- **"No apps can perform this action" con `adb`**: falta `DEFAULT`, o `exported="false"`.
- **Se abre una segunda copia de la app encima**: falta `launchMode="singleTop"` o no lees `onNewIntent`.
- **Al girar la pantalla vuelve a navegar al enlace**: lees el Intent en cada `onCreate`. Compruébalo solo si `savedInstanceState == null`.
- **"Atrás" cierra la app**: pusiste solo la pantalla de destino. Construye la pila.
- **Crash con `tatisnela://pedido/hola`**: `toLong()` en vez de `toLongOrNull()`.
- **Acepta enlaces que no esperabas**: varios `<data>` mezclados en un solo `<intent-filter>`, o falta un `path`.
- **Usar Firebase Dynamic Links**: ya no existe. App Links.

---

## Ejercicios

1. **Categoría del menú.** Añade `https://tatisnela.com/menu/sopas` que abra el menú filtrado por la categoría "sopas". La pila es Inicio → Menú(categoría).
2. **Parámetro de origen.** Lee `?origen=whatsapp` y regístralo (con un `Log` o en [Firebase Analytics](46-firebase.md)) para saber de dónde vienen las visitas.
3. **Enlace con login.** Haz que `/pedido/42` lleve al login si no hay sesión y, al terminar, abra el pedido.
4. **Pruebas.** Escribe seis pruebas para `DeepLinks.aRutas`: menú, plato válido, plato roto, pedido válido, host ajeno (`https://otra.com/menu`) y esquema desconocido.
5. **Avisar si no está verificado.** En Ajustes de tu app, muestra una tarjeta "Abre los enlaces de TatisNela con la app" con un botón que lleve a `ACTION_APP_OPEN_BY_DEFAULT_SETTINGS`, solo si `dominiosAprobados()` es `false`.

---

## Fuentes

- [Crear deep links (Android Developers)](https://developer.android.com/training/app-links/deep-linking)
- [Acerca de los App Links](https://developer.android.com/training/app-links)
- [Verificar App Links](https://developer.android.com/training/app-links/verify-android-applinks)
- [Configurar el `assetlinks.json`](https://developer.android.com/training/app-links/configure-assetlinks)
- [Probar App Links](https://developer.android.com/training/app-links/verify-android-applinks#testing)
- [App Links Assistant de Android Studio](https://developer.android.com/studio/write/app-link-indexing)
- [`DomainVerificationManager`](https://developer.android.com/reference/android/content/pm/verify/domain/DomainVerificationManager)
- [Elemento `<data>` del manifest](https://developer.android.com/guide/topics/manifest/data-element)
- [Preguntas frecuentes del cierre de Firebase Dynamic Links](https://firebase.google.com/support/dynamic-links-faq)
- [Navigation 3](https://developer.android.com/guide/navigation/navigation-3)
