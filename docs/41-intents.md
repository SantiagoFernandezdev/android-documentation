# Intents: hablar con otras apps y con Android

> Un **Intent** es un **mensaje** que le dice a Android "quiero hacer esto". Con ellos abres otra pantalla de tu app, llamas por teléfono, abres WhatsApp, compartes una foto, abres Google Maps, mandas un correo, eliges un contacto o abres los Ajustes.
> Vemos qué es un Intent, los dos tipos (**explícito** e **implícito**), cómo pasar datos, cómo recibir una respuesta, un **catálogo** de los Intents más útiles con su significado, cómo hacer que **tu app** reciba Intents de otras, qué es un `PendingIntent` y las reglas de seguridad.
> Al final, una **pantalla de contacto del restaurante** con botones para llamar, WhatsApp, cómo llegar, correo, compartir y añadir al calendario.

| Pieza | De dónde viene |
|---|---|
| `Intent`, `PendingIntent`, `Uri` | Android (sin dependencias) |
| `rememberLauncherForActivityResult`, `ActivityResultContracts` | `androidx.activity:activity-compose` (ya la tienes) |
| `ShareCompat`, `IntentCompat` | `androidx.core` (ya la tienes) |

---

## 1. La idea: un mensaje con una intención

Un Intent tiene, como mucho, estas partes:

| Parte | Qué dice | Ejemplo |
|---|---|---|
| **Acción** (`action`) | **Qué** quieres hacer | `Intent.ACTION_VIEW` ("ver"), `ACTION_SEND` ("enviar"), `ACTION_DIAL` ("marcar") |
| **Datos** (`data`) | **Sobre qué**, como un `Uri` | `tel:3001234567`, `https://...`, `geo:4.6,-74.08` |
| **Tipo** (`type`) | El tipo MIME de los datos | `text/plain`, `image/*`, `application/pdf` |
| **Componente** | **Quién** exactamente lo hace | `DetalleActivity::class.java` |
| **Extras** | Datos adicionales (clave → valor) | `putExtra("pedidoId", 42)` |
| **Categoría** | Información extra para elegir la app | `CATEGORY_BROWSABLE` |
| **Flags** | Cómo abrirlo | `FLAG_ACTIVITY_NEW_TASK` |

Android lee el mensaje y busca **quién** puede atenderlo. Si hay varias apps, muestra el selector "Abrir con…".

---

## 2. Explícitos e implícitos

| | Explícito | Implícito |
|---|---|---|
| Dice… | "Que lo haga **esta clase**" | "Que lo haga **quien sepa**" |
| Para | Abrir pantallas o servicios **de tu app** | Pedir algo a **otras apps** (cámara, mapas, teléfono) |
| Ejemplo | `Intent(context, DetalleActivity::class.java)` | `Intent(Intent.ACTION_VIEW, Uri.parse("https://..."))` |

### 2.1 Explícito

```kotlin
val intent = Intent(context, DetalleActivity::class.java)
    .putExtra("pedidoId", 42)
context.startActivity(intent)
```

> Con Compose y [Navigation 3](07-navegacion.md) casi nunca abrirás otra `Activity` de tu app: navegas entre pantallas dentro de una sola. Los Intents explícitos los usarás sobre todo para **servicios**, **receptores** y **notificaciones**.

### 2.2 Implícito

```kotlin
val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://tatisnela.com/menu"))
context.startActivity(intent)        // se abre el navegador
```

---

## 3. Pasar y leer datos (extras)

```kotlin
// Enviar
val i = Intent(context, DetalleActivity::class.java).apply {
    putExtra("pedidoId", 42)
    putExtra("plato", "Ajiaco")
    putExtra("urgente", true)
    putStringArrayListExtra("ingredientes", arrayListOf("papa", "pollo"))
}

// Leer (en la otra Activity)
val id = intent.getIntExtra("pedidoId", -1)              // -1 si no viene
val plato = intent.getStringExtra("plato") ?: "?"
val urgente = intent.getBooleanExtra("urgente", false)
```

Para objetos, haz tu clase `Parcelable` con el plugin `kotlin-parcelize`:

```kotlin
@Parcelize
data class Pedido(val id: Int, val plato: String) : Parcelable

i.putExtra("pedido", Pedido(42, "Ajiaco"))

val p = IntentCompat.getParcelableExtra(intent, "pedido", Pedido::class.java)
```

> Los extras viajan por el sistema y tienen un límite (unos **500 KB** en total). Pasa **ids**, no listas enormes ni imágenes. Para eso está la base de datos.

---

## 4. Comprobar que alguien puede abrirlo

Si ninguna app sabe atender un Intent implícito, `startActivity` lanza `ActivityNotFoundException` y tu app se cierra. Atrápalo:

```kotlin
fun Context.abrir(intent: Intent, siNoHay: String = "No hay ninguna app para esto") {
    try {
        startActivity(intent)
    } catch (e: ActivityNotFoundException) {
        Toast.makeText(this, siNoHay, Toast.LENGTH_SHORT).show()
    }
}
```

### Visibilidad de paquetes (Android 11+)

Desde Android 11, tu app **no ve** qué otras apps hay instalada salvo que lo declares. `startActivity` funciona igual, pero si quieres **preguntar antes** (`resolveActivity`, `queryIntentActivities`) o saber si WhatsApp está instalado, declara en el manifest:

```xml
<manifest ...>
    <queries>
        <package android:name="com.whatsapp" />
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="geo" />
        </intent>
    </queries>
</manifest>
```

---

## 5. Recibir una respuesta: Activity Result

Algunos Intents **devuelven** algo (una foto, un contacto, un archivo). En Compose se usa `rememberLauncherForActivityResult` con un **contrato**:

```kotlin
val elegirImagen = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
    uri?.let { foto = it }
}

Button(onClick = { elegirImagen.launch("image/*") }) { Text("Elegir imagen") }
```

Contratos ya hechos:

| Contrato | Hace | Devuelve |
|---|---|---|
| `PickVisualMedia()` | Selector de fotos y videos del sistema (sin permisos) | `Uri?` |
| `PickMultipleVisualMedia(5)` | Hasta 5 fotos | `List<Uri>` |
| `GetContent()` | Elegir un archivo de un tipo | `Uri?` |
| `OpenDocument()` / `CreateDocument(mime)` | Abrir / "Guardar como…" (SAF) | `Uri?` |
| `OpenDocumentTree()` | Elegir una carpeta | `Uri?` |
| `TakePicture()` / `CaptureVideo()` | Cámara del sistema | `Boolean` |
| `PickContact()` | Elegir un contacto | `Uri?` |
| `RequestPermission()` / `RequestMultiplePermissions()` | Permisos | `Boolean` / `Map` |
| `StartActivityForResult()` | Cualquier Intent con respuesta | `ActivityResult` |
| `StartIntentSenderForResult()` | Diálogos de Google Play Services | `ActivityResult` |

Los ves en acción en [Almacenamiento](24-almacenamiento.md), [CameraX](32-camarax-fotos.md) y [Permisos](27-permisos.md).

---

## 6. Catálogo: lo que puedes hacer con Intents

Cada uno con lo que **significa** y cuándo usarlo. Ninguno necesita permisos, salvo donde se indica.

### 6.1 Teléfono, SMS y WhatsApp

```kotlin
// Abrir el marcador con el número escrito (el usuario pulsa llamar). SIN permiso.
Intent(Intent.ACTION_DIAL, Uri.parse("tel:3001234567"))

// Llamar directamente. Necesita CALL_PHONE (peligroso). Casi nunca hace falta: usa DIAL.
Intent(Intent.ACTION_CALL, Uri.parse("tel:3001234567"))

// SMS con texto preparado
Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:3001234567")).putExtra("sms_body", "Hola, quiero reservar")

// WhatsApp con mensaje (número con código de país, sin + ni espacios)
Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/573001234567?text=" + Uri.encode("Hola, ¿tienen ajiaco hoy?")))
```

| Acción | Significa |
|---|---|
| `ACTION_DIAL` | "Marca este número, pero déjame decidir si llamo" |
| `ACTION_CALL` | "Llama ya" (requiere permiso) |
| `ACTION_SENDTO` + `smsto:` | "Escribe un SMS a este número" |

### 6.2 Navegador y mapas

```kotlin
// Página web
Intent(Intent.ACTION_VIEW, Uri.parse("https://tatisnela.com"))

// Un punto en el mapa con etiqueta
Intent(Intent.ACTION_VIEW, Uri.parse("geo:0,0?q=4.6097,-74.0817(TatisNela Cocina)"))

// Buscar un lugar
Intent(Intent.ACTION_VIEW, Uri.parse("geo:0,0?q=" + Uri.encode("restaurantes cerca")))

// Navegación paso a paso en Google Maps (d = carro, w = caminando, b = bici)
Intent(Intent.ACTION_VIEW, Uri.parse("google.navigation:q=4.6097,-74.0817&mode=d"))
    .setPackage("com.google.android.apps.maps")

// Cómo llegar, funciona aunque no tenga Google Maps (abre el navegador)
Intent(Intent.ACTION_VIEW, Uri.parse("https://www.google.com/maps/dir/?api=1&destination=4.6097,-74.0817"))
```

> Para abrir una web **dentro** de tu app con la barra de Chrome, usa **Custom Tabs** (`androidx.browser`): `CustomTabsIntent.Builder().build().launchUrl(context, uri)`. Se ve integrado y comparte las sesiones del navegador.

### 6.3 Correo

```kotlin
Intent(Intent.ACTION_SENDTO).apply {
    data = Uri.parse("mailto:")                          // solo apps de correo
    putExtra(Intent.EXTRA_EMAIL, arrayOf("reservas@tatisnela.com"))
    putExtra(Intent.EXTRA_SUBJECT, "Reserva para el sábado")
    putExtra(Intent.EXTRA_TEXT, "Hola, somos 6 personas…")
}
```

### 6.4 Compartir

```kotlin
// Texto
val enviar = Intent(Intent.ACTION_SEND).apply {
    type = "text/plain"
    putExtra(Intent.EXTRA_TEXT, "¡Prueba el ajiaco de TatisNela! https://tatisnela.com")
}
context.startActivity(Intent.createChooser(enviar, "Compartir con…"))

// Una imagen de tu app (con FileProvider, ver CameraX)
val compartirFoto = Intent(Intent.ACTION_SEND).apply {
    type = "image/jpeg"
    putExtra(Intent.EXTRA_STREAM, uriDeLaFoto)
    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
}

// Varias
Intent(Intent.ACTION_SEND_MULTIPLE).apply {
    type = "image/*"
    putParcelableArrayListExtra(Intent.EXTRA_STREAM, ArrayList(uris))
    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
}
```

`Intent.createChooser` muestra **siempre** la hoja de compartir del sistema, aunque el usuario haya elegido una app "siempre".

### 6.5 Calendario, alarmas y contactos

```kotlin
// Añadir un evento al calendario (el usuario confirma). SIN permiso.
Intent(Intent.ACTION_INSERT).apply {
    data = CalendarContract.Events.CONTENT_URI
    putExtra(CalendarContract.Events.TITLE, "Reserva en TatisNela")
    putExtra(CalendarContract.Events.EVENT_LOCATION, "Cra. 7 #24-89, Bogotá")
    putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME, inicioMillis)
    putExtra(CalendarContract.EXTRA_EVENT_END_TIME, inicioMillis + 2 * 3_600_000)
}

// Poner una alarma en el reloj del teléfono (permiso normal SET_ALARM)
Intent(AlarmClock.ACTION_SET_ALARM).apply {
    putExtra(AlarmClock.EXTRA_HOUR, 7)
    putExtra(AlarmClock.EXTRA_MINUTES, 30)
    putExtra(AlarmClock.EXTRA_MESSAGE, "Sacar el pan")
}

// Temporizador del reloj
Intent(AlarmClock.ACTION_SET_TIMER).apply {
    putExtra(AlarmClock.EXTRA_LENGTH, 20 * 60)          // segundos
    putExtra(AlarmClock.EXTRA_MESSAGE, "Ajiaco")
    putExtra(AlarmClock.EXTRA_SKIP_UI, false)
}

// Crear un contacto con datos rellenados
Intent(ContactsContract.Intents.Insert.ACTION).apply {
    type = ContactsContract.RawContacts.CONTENT_TYPE
    putExtra(ContactsContract.Intents.Insert.NAME, "TatisNela Cocina")
    putExtra(ContactsContract.Intents.Insert.PHONE, "3001234567")
}
```

### 6.6 Ajustes del sistema

```kotlin
// Ajustes de TU app (permisos, notificaciones, almacenamiento)
Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null))

// Notificaciones de tu app (Android 8+)
Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)

// Otros
Intent(Settings.ACTION_WIFI_SETTINGS)
Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS)
Intent(Settings.ACTION_NFC_SETTINGS)
Intent(Settings.ACTION_SECURITY_SETTINGS)                 // para configurar la huella
Intent(Settings.ACTION_BIOMETRIC_ENROLL)                  // Android 11+: registrar huella/rostro
Intent(Settings.ACTION_APP_LOCALE_SETTINGS, Uri.fromParts("package", context.packageName, null))  // idioma de la app (13+)

// Panel flotante de internet (Android 10+)
Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY)
```

### 6.7 Google Play y otras apps

```kotlin
// Ficha de tu app en Play (para "Califícanos")
Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=${context.packageName}"))
// Si no hay Play Store, cae al navegador:
Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=${context.packageName}"))

// Abrir otra app por su paquete
context.packageManager.getLaunchIntentForPackage("com.instagram.android")?.let(context::startActivity)

// Abrir un PDF con el visor que tenga el usuario
Intent(Intent.ACTION_VIEW).apply {
    setDataAndType(uriDelPdf, "application/pdf")
    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
}
```

### 6.8 Tabla rápida

| Quiero… | Acción | Datos |
|---|---|---|
| Ver una web | `ACTION_VIEW` | `https://...` |
| Ver un mapa | `ACTION_VIEW` | `geo:lat,lng?q=...` |
| Navegar | `ACTION_VIEW` | `google.navigation:q=lat,lng` |
| Marcar | `ACTION_DIAL` | `tel:numero` |
| SMS | `ACTION_SENDTO` | `smsto:numero` |
| Correo | `ACTION_SENDTO` | `mailto:` + extras |
| Compartir | `ACTION_SEND` | `type` + `EXTRA_TEXT` / `EXTRA_STREAM` |
| Evento de calendario | `ACTION_INSERT` | `CalendarContract.Events.CONTENT_URI` |
| Alarma / temporizador | `AlarmClock.ACTION_SET_ALARM` / `ACTION_SET_TIMER` | extras |
| Abrir un archivo | `ACTION_VIEW` | `setDataAndType(uri, mime)` |
| Ajustes de mi app | `Settings.ACTION_APPLICATION_DETAILS_SETTINGS` | `package:` |
| Ficha en Play | `ACTION_VIEW` | `market://details?id=...` |

---

## 7. Que tu app reciba Intents: `<intent-filter>`

Hasta ahora **enviamos**. Para que **otras apps** puedan enviarte cosas a ti (por ejemplo, que tu app aparezca en "Compartir con…"), declara un **filtro** en el manifest:

```xml
<activity android:name=".CompartirActivity" android:exported="true">
    <!-- Aparecer al compartir texto o imágenes -->
    <intent-filter>
        <action android:name="android.intent.action.SEND" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="text/plain" />
        <data android:mimeType="image/*" />
    </intent-filter>
</activity>
```

```kotlin
class CompartirActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        when {
            intent.type == "text/plain" -> {
                val texto = intent.getStringExtra(Intent.EXTRA_TEXT)    // p. ej. una receta compartida desde Chrome
            }
            intent.type?.startsWith("image/") == true -> {
                val uri = IntentCompat.getParcelableExtra(intent, Intent.EXTRA_STREAM, Uri::class.java)
            }
        }
        setContent { /* pantalla para guardar la receta */ }
    }
}
```

El filtro que ya tienes en tu `MainActivity` es también uno de estos: `MAIN` + `LAUNCHER` significa "ponme un icono en el cajón de apps".

```xml
<intent-filter>
    <action android:name="android.intent.action.MAIN" />
    <category android:name="android.intent.category.LAUNCHER" />
</intent-filter>
```

Un filtro con `ACTION_VIEW` + `https` + tu dominio es un **deep link**: lo ves en el siguiente tema, [Deep links y App Links](42-deep-links.md).

> **`android:exported`** es obligatorio desde Android 12 en todo componente con `<intent-filter>`. `true` = otras apps pueden abrirlo; `false` = solo tu app. Pon `false` a todo lo que no tenga por qué recibir nada de fuera.

---

## 8. `PendingIntent`: un Intent para más tarde

Un `PendingIntent` es un Intent **envuelto** que le das a **otro** (el sistema de notificaciones, `AlarmManager`, un widget) para que lo ejecute **en tu nombre** más tarde, aunque tu app esté cerrada.

| Creado con | Al dispararse… | Ejemplo |
|---|---|---|
| `PendingIntent.getActivity(...)` | Abre una pantalla | Tocar una notificación |
| `PendingIntent.getBroadcast(...)` | Llama a un `BroadcastReceiver` | Una alarma, un botón "Posponer" |
| `PendingIntent.getService(...)` | Arranca un servicio | Botón "Parar" de un cronómetro |

```kotlin
val pi = PendingIntent.getActivity(
    context,
    42,                                     // requestCode: identifica este PendingIntent
    Intent(context, MainActivity::class.java).putExtra("pedidoId", 42),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
)
```

| Flag | Significa |
|---|---|
| `FLAG_IMMUTABLE` | Nadie puede cambiar el Intent de dentro. **Úsalo siempre** (obligatorio indicar uno de los dos en Android 12+) |
| `FLAG_MUTABLE` | Otro puede rellenarlo (solo para respuestas en notificaciones con `RemoteInput`, burbujas…) |
| `FLAG_UPDATE_CURRENT` | Si ya existe uno igual, actualiza sus extras |
| `FLAG_NO_CREATE` | Si no existe, devuelve `null` (sirve para saber si hay una alarma) |
| `FLAG_ONE_SHOT` | Solo se puede usar una vez |

> Dos `PendingIntent` son "el mismo" si tienen el mismo `requestCode` y el mismo Intent (acción, datos, componente). **Los extras no cuentan.** Por eso, para varias notificaciones con distinto pedido, cambia el `requestCode`.

Lo usas en [Notificaciones](31-notificaciones-push-fcm.md), [Alarmas](29-alarmas-segundo-plano.md) y [Widgets](30-widgets-glance.md).

---

## 9. Broadcasts: Intents a muchos

Un **broadcast** es un Intent que Android envía **a todas las apps que escuchen**: "se apagó el Bluetooth", "batería baja", "cambió el idioma". Lo recibes con un `BroadcastReceiver`:

```kotlin
DisposableEffect(Unit) {
    val receptor = object : BroadcastReceiver() {
        override fun onReceive(c: Context, i: Intent) {
            val nivel = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
        }
    }
    ContextCompat.registerReceiver(
        context, receptor, IntentFilter(Intent.ACTION_BATTERY_CHANGED), ContextCompat.RECEIVER_NOT_EXPORTED
    )
    onDispose { context.unregisterReceiver(receptor) }
}
```

| Broadcast | Cuándo |
|---|---|
| `ACTION_BOOT_COMPLETED` | El teléfono terminó de encender (en el manifest) |
| `ACTION_BATTERY_LOW` / `ACTION_POWER_CONNECTED` | Batería baja / se conectó el cargador |
| `ACTION_AIRPLANE_MODE_CHANGED` | Modo avión |
| `ACTION_LOCALE_CHANGED` | Cambió el idioma |
| `BluetoothAdapter.ACTION_STATE_CHANGED` | Encendieron o apagaron el Bluetooth |
| `ACTION_TIMEZONE_CHANGED` | Cambió la zona horaria |

> Desde Android 8, casi ningún broadcast del sistema se puede recibir declarándolo en el manifest (la excepción más usada es `BOOT_COMPLETED`). Regístralos en código mientras tu pantalla está viva.

---

## 10. Seguridad con Intents

- **`FLAG_IMMUTABLE`** en todos los `PendingIntent` que no necesiten ser mutables.
- **`exported="false"`** en todo lo que no deba recibir Intents de fuera.
- **No te fíes de los extras** que llegan de otras apps: valídalos como si los escribiera un desconocido (`toIntOrNull`, longitudes, rangos).
- **No pases datos sensibles** (tokens, contraseñas) en Intents implícitos: cualquier app con el filtro adecuado podría recibirlos.
- **Para dar acceso a un archivo**, usa un `Uri` de `FileProvider` con `FLAG_GRANT_READ_URI_PERMISSION`, nunca una ruta `file://` (desde Android 7 da `FileUriExposedException`).
- **Intents explícitos** para tus propios servicios y receptores: así nadie más los intercepta.

---

## 11. Proyecto: pantalla de contacto del restaurante

Una pantalla con botones que lanzan Intents implícitos, todo desde un ViewModel que **no** conoce el `Context`: emite "acciones" y la pantalla las convierte en Intents.

```
presentation/contacto/
├── AccionContacto.kt
├── ContactoViewModel.kt
└── ContactoScreen.kt
```

### `AccionContacto.kt`

```kotlin
data class Restaurante(
    val nombre: String = "TatisNela Cocina",
    val telefono: String = "3001234567",
    val whatsapp: String = "573001234567",
    val correo: String = "reservas@tatisnela.com",
    val web: String = "https://tatisnela.com",
    val lat: Double = 4.6097,
    val lng: Double = -74.0817,
    val direccion: String = "Cra. 7 #24-89, Bogotá"
)

/** Lo que el usuario quiere hacer. No sabe nada de Android. */
sealed interface AccionContacto {
    data object Llamar : AccionContacto
    data class WhatsApp(val mensaje: String) : AccionContacto
    data object ComoLlegar : AccionContacto
    data class Correo(val asunto: String, val cuerpo: String) : AccionContacto
    data object Compartir : AccionContacto
    data class Reservar(val inicio: Long) : AccionContacto
    data object Web : AccionContacto
    data object Calificar : AccionContacto
}

/** Traduce cada acción a un Intent. Aquí sí hay Android. */
fun AccionContacto.aIntent(r: Restaurante, paquete: String): Intent = when (this) {
    AccionContacto.Llamar -> Intent(Intent.ACTION_DIAL, Uri.parse("tel:${r.telefono}"))
    is AccionContacto.WhatsApp -> Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/${r.whatsapp}?text=${Uri.encode(mensaje)}"))
    AccionContacto.ComoLlegar -> Intent(Intent.ACTION_VIEW,
        Uri.parse("https://www.google.com/maps/dir/?api=1&destination=${r.lat},${r.lng}"))
    is AccionContacto.Correo -> Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:")).apply {
        putExtra(Intent.EXTRA_EMAIL, arrayOf(r.correo))
        putExtra(Intent.EXTRA_SUBJECT, asunto)
        putExtra(Intent.EXTRA_TEXT, cuerpo)
    }
    AccionContacto.Compartir -> Intent.createChooser(
        Intent(Intent.ACTION_SEND).setType("text/plain")
            .putExtra(Intent.EXTRA_TEXT, "¡Come en ${r.nombre}! ${r.direccion} · ${r.web}"),
        "Recomendar a un amigo"
    )
    is AccionContacto.Reservar -> Intent(Intent.ACTION_INSERT, CalendarContract.Events.CONTENT_URI).apply {
        putExtra(CalendarContract.Events.TITLE, "Reserva en ${r.nombre}")
        putExtra(CalendarContract.Events.EVENT_LOCATION, r.direccion)
        putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME, inicio)
        putExtra(CalendarContract.EXTRA_EVENT_END_TIME, inicio + 2 * 3_600_000)
    }
    AccionContacto.Web -> Intent(Intent.ACTION_VIEW, Uri.parse(r.web))
    AccionContacto.Calificar -> Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$paquete"))
}
```

### `ContactoViewModel.kt`

```kotlin
data class ContactoUiState(
    val restaurante: Restaurante = Restaurante(),
    val accionPendiente: AccionContacto? = null,       // se consume una vez
    val error: String? = null
)

@HiltViewModel
class ContactoViewModel @Inject constructor() : ViewModel() {
    private val _ui = MutableStateFlow(ContactoUiState())
    val ui: StateFlow<ContactoUiState> = _ui.asStateFlow()

    fun pedir(a: AccionContacto) = _ui.update { it.copy(accionPendiente = a) }
    fun accionHecha() = _ui.update { it.copy(accionPendiente = null) }
    fun sinApp() = _ui.update { it.copy(accionPendiente = null, error = "No hay una app para esto") }
    fun errorMostrado() = _ui.update { it.copy(error = null) }

    fun reservarSabado() {
        val sabado = LocalDate.now().with(TemporalAdjusters.next(DayOfWeek.SATURDAY))
            .atTime(13, 0).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
        pedir(AccionContacto.Reservar(sabado))
    }
}
```

### `ContactoScreen.kt`

```kotlin
@Composable
fun ContactoScreen(viewModel: ContactoViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val snackbar = remember { SnackbarHostState() }

    // Convertir la acción en Intent y lanzarla UNA vez
    LaunchedEffect(ui.accionPendiente) {
        val accion = ui.accionPendiente ?: return@LaunchedEffect
        try {
            context.startActivity(accion.aIntent(ui.restaurante, context.packageName))
            viewModel.accionHecha()
        } catch (e: ActivityNotFoundException) {
            viewModel.sinApp()
        }
    }
    LaunchedEffect(ui.error) { ui.error?.let { snackbar.showSnackbar(it); viewModel.errorMostrado() } }

    val r = ui.restaurante
    Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        LazyVerticalGrid(
            columns = GridCells.Adaptive(150.dp),
            contentPadding = PaddingValues(16.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            modifier = Modifier.padding(padding)
        ) {
            item(span = { GridItemSpan(maxLineSpan) }) {
                Column {
                    Text(r.nombre, style = MaterialTheme.typography.headlineSmall)
                    Text(r.direccion, style = MaterialTheme.typography.bodyMedium)
                }
            }
            item { Boton(Icons.Default.Call, "Llamar") { viewModel.pedir(AccionContacto.Llamar) } }
            item { Boton(Icons.AutoMirrored.Filled.Chat, "WhatsApp") {
                viewModel.pedir(AccionContacto.WhatsApp("Hola, ¿tienen ajiaco hoy?")) } }
            item { Boton(Icons.Default.Directions, "Cómo llegar") { viewModel.pedir(AccionContacto.ComoLlegar) } }
            item { Boton(Icons.Default.Email, "Correo") {
                viewModel.pedir(AccionContacto.Correo("Reserva", "Hola, quisiera reservar para…")) } }
            item { Boton(Icons.Default.Event, "Reservar el sábado") { viewModel.reservarSabado() } }
            item { Boton(Icons.Default.Share, "Recomendar") { viewModel.pedir(AccionContacto.Compartir) } }
            item { Boton(Icons.Default.Language, "Web") { viewModel.pedir(AccionContacto.Web) } }
            item { Boton(Icons.Default.Star, "Califícanos") { viewModel.pedir(AccionContacto.Calificar) } }
        }
    }
}

@Composable
private fun Boton(icono: ImageVector, texto: String, onClick: () -> Unit) {
    ElevatedCard(onClick = onClick, modifier = Modifier.fillMaxWidth().height(96.dp)) {
        Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
            Icon(icono, null, tint = MaterialTheme.colorScheme.primary)
            Spacer(Modifier.height(8.dp))
            Text(texto, style = MaterialTheme.typography.labelLarge)
        }
    }
}
```

Por qué así: el ViewModel se puede **probar** sin Android (solo comprueba que `pedir(Llamar)` deja `accionPendiente = Llamar`), y la traducción a Intents queda en un solo sitio.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Abrir una pantalla de mi app | `Intent(context, X::class.java)` |
| Pedir algo a otra app | `Intent(ACTION_..., Uri.parse(...))` |
| Pasar datos | `putExtra(clave, valor)` / `getXxxExtra(clave, defecto)` |
| Evitar que se cierre si no hay app | `try { startActivity } catch (ActivityNotFoundException)` |
| Recibir un resultado | `rememberLauncherForActivityResult(contrato)` |
| Compartir | `ACTION_SEND` + `Intent.createChooser` |
| Que otras apps me envíen cosas | `<intent-filter>` + `exported="true"` |
| Un Intent para más tarde | `PendingIntent.getActivity/Broadcast/Service` + `FLAG_IMMUTABLE` |
| Escuchar eventos del sistema | `BroadcastReceiver` + `registerReceiver` |
| Ver si otra app está instalada | `<queries>` en el manifest |

---

## Errores comunes

- **`ActivityNotFoundException`**: no hay app para ese Intent (por ejemplo, un emulador sin app de correo). Atrápalo.
- **`FileUriExposedException`**: compartiste un `file://`. Usa `FileProvider`.
- **La otra app no puede abrir tu archivo**: falta `FLAG_GRANT_READ_URI_PERMISSION`.
- **Todas las notificaciones abren el mismo pedido**: mismo `requestCode` en el `PendingIntent`. Los extras no los distinguen.
- **Olvidar `FLAG_IMMUTABLE`/`FLAG_MUTABLE`**: la app se cae en Android 12+.
- **`resolveActivity` devuelve `null` aunque la app está**: falta `<queries>` (Android 11+). O simplemente usa `try/catch`.
- **Extras enormes**: `TransactionTooLargeException`. Pasa ids.
- **`ACTION_CALL` sin permiso**: `SecurityException`. Usa `ACTION_DIAL`.
- **Llamar a `startActivity` en el cuerpo de un composable**: se lanza en cada recomposición. Hazlo en un `onClick` o en un `LaunchedEffect` que consuma la acción.

---

## Ejercicios

1. **Llamar al domiciliario.** En la lista de pedidos, añade un botón que abra el marcador con el teléfono del cliente.
2. **Compartir el pedido.** Un botón que comparta el resumen del pedido como texto ("2 × Ajiaco, total $ 36.000").
3. **Recibir recetas.** Haz que tu app aparezca en "Compartir con…" para texto y guarda lo recibido como una receta nueva.
4. **Temporizador del reloj.** Junto a cada plato en cocina, un botón que cree un temporizador en la app Reloj con `ACTION_SET_TIMER`.
5. **PDF.** Genera un PDF del pedido en `cacheDir` (investiga `PdfDocument`) y ábrelo con `ACTION_VIEW` y `FileProvider`.

---

## Fuentes

- [Intents e intent filters](https://developer.android.com/guide/components/intents-filters)
- [Intents comunes (catálogo oficial)](https://developer.android.com/guide/components/intents-common)
- [Enviar datos a otras apps (compartir)](https://developer.android.com/training/sharing/send)
- [Recibir datos de otras apps](https://developer.android.com/training/sharing/receive)
- [Obtener un resultado de una Activity](https://developer.android.com/training/basics/intents/result)
- [`PendingIntent`](https://developer.android.com/reference/android/app/PendingIntent)
- [Broadcasts](https://developer.android.com/develop/background-work/background-tasks/broadcasts)
- [Visibilidad de paquetes (Android 11)](https://developer.android.com/training/package-visibility)
- [Riesgos de seguridad con Intents](https://developer.android.com/privacy-and-security/risks/pending-intent)
- [Custom Tabs](https://developer.chrome.com/docs/android/custom-tabs)
