# Notificaciones y push con Firebase Cloud Messaging

> Primero aprendemos a mostrar **notificaciones locales** (las que crea tu propia app): canales, permiso, estilos, botones, abrir una pantalla al tocarlas y **sonidos y vibración personalizados**.
> Después pasamos a las **notificaciones push**: mensajes que envía un **servidor** y llegan al teléfono aunque la app esté cerrada, con **Firebase Cloud Messaging (FCM)**.
> Al final montamos los avisos de **"Tu pedido está listo"** de TatisNelaExcercise: la app guarda su token, un pequeño script hace de servidor y, al tocar la notificación, se abre el detalle del pedido.

| Pieza | De dónde viene |
|---|---|
| `NotificationCompat`, `NotificationManagerCompat` | `androidx.core` (ya la tienes) |
| Firebase BoM | `com.google.firebase:firebase-bom` 35.2.0 |
| `FirebaseMessaging`, `FirebaseMessagingService` | `com.google.firebase:firebase-messaging` (versión del BoM) |
| Plugin de Google Services | `com.google.gms.google-services` 4.6.0 |
| `.await()` para tareas de Firebase | `org.jetbrains.kotlinx:kotlinx-coroutines-play-services` |

---

## 1. La idea: local o push

| | Notificación local | Notificación push |
|---|---|---|
| Quién la decide | Tu app, en el teléfono | Un servidor, en internet |
| Ejemplo | "Tu ajiaco está listo" (temporizador) | "El repartidor salió con tu pedido" |
| Necesita internet | No | Sí |
| Llega con la app cerrada | Si la programaste (alarma, WorkManager) | Sí, Google Play Services la entrega |

Una push siempre **termina** siendo una notificación local: llega el mensaje y se muestra con las mismas herramientas. Por eso empezamos por lo local.

---

## 2. Notificaciones locales

### 2.1 El permiso (Android 13+)

```xml
<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
```

En Android 13 o más hay que pedirlo (ver [Permisos](27-permisos.md)). En versiones anteriores las notificaciones están activadas por defecto. Para saber si puedes mostrar:

```kotlin
val puedo = NotificationManagerCompat.from(context).areNotificationsEnabled()
```

> Desde Android 13, si tu app **apunta** a API 33+, el diálogo **solo aparece cuando tú lo pides**. Pídelo en un momento con sentido: después del primer pedido, por ejemplo, no al abrir la app.

### 2.2 Canales

Desde Android 8 cada notificación pertenece a un **canal**. El usuario puede silenciar un canal sin silenciar los demás (en *Ajustes → Apps → tu app → Notificaciones*).

```kotlin
object Canales {
    const val PEDIDOS = "pedidos"
    const val PROMOS = "promociones"

    fun crear(context: Context) {
        val pedidos = NotificationChannel(PEDIDOS, "Estado de pedidos", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Cuando tu pedido cambia de estado"
            enableVibration(true)
        }
        val promos = NotificationChannel(PROMOS, "Promociones", NotificationManager.IMPORTANCE_DEFAULT).apply {
            description = "Ofertas y platos nuevos"
        }
        context.getSystemService(NotificationManager::class.java)
            .createNotificationChannels(listOf(pedidos, promos))
    }
}
```

Llama a `Canales.crear(this)` en `Application.onCreate`. Crear un canal que ya existe no hace nada.

| Importancia | Qué hace |
|---|---|
| `IMPORTANCE_HIGH` | Suena y aparece arriba como *heads-up* |
| `IMPORTANCE_DEFAULT` | Suena, no aparece arriba |
| `IMPORTANCE_LOW` | Sin sonido |
| `IMPORTANCE_MIN` | Sin sonido y solo en la parte de abajo del panel |

> **Después de crear un canal, no puedes cambiar su importancia ni su sonido** desde el código: manda el usuario. Si te equivocaste, borra el canal (`deleteNotificationChannel`) y crea uno con **otro id**.

### 2.3 Mostrar una notificación

```kotlin
@SuppressLint("MissingPermission")   // comprobado con areNotificationsEnabled
fun mostrarPedidoListo(context: Context, pedidoId: Int, plato: String) {
    val n = NotificationCompat.Builder(context, Canales.PEDIDOS)
        .setSmallIcon(R.drawable.ic_notificacion)       // icono blanco con fondo transparente
        .setContentTitle("¡Pedido listo!")
        .setContentText("Tu $plato ya está listo para recoger")
        .setPriority(NotificationCompat.PRIORITY_HIGH)  // para Android 7 o menos
        .setAutoCancel(true)                            // se quita al tocarla
        .build()

    val nm = NotificationManagerCompat.from(context)
    if (nm.areNotificationsEnabled()) nm.notify(pedidoId, n)
}
```

- El **id** (`pedidoId`) identifica la notificación. Si llamas a `notify` con el mismo id, **se reemplaza** (útil para actualizar el estado del mismo pedido).
- `setSmallIcon` es **obligatorio**. Debe ser un icono de una sola tinta (blanco sobre transparente). Créalo con *New → Vector Asset*.

### 2.4 Abrir una pantalla al tocarla

Al tocar, Android abre un `PendingIntent`. Le pasamos el id del pedido como extra:

```kotlin
val abrir = Intent(context, MainActivity::class.java).apply {
    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
    putExtra("pedidoId", pedidoId)
}
val pi = PendingIntent.getActivity(
    context, pedidoId, abrir,
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
)

NotificationCompat.Builder(context, Canales.PEDIDOS)
    // ...
    .setContentIntent(pi)
```

En la `MainActivity` lees el extra y navegas. Con [Navigation 3](07-navegacion.md), el back stack es una lista, así que basta con añadir la ruta:

```kotlin
class MainActivity : ComponentActivity() {

    private val pedidoAbierto = MutableStateFlow<Int?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        leerIntent(intent)
        setContent {
            val pedido by pedidoAbierto.collectAsStateWithLifecycle()
            AppNavigation(pedidoInicial = pedido, onPedidoAbierto = { pedidoAbierto.value = null })
        }
    }

    // Si la app ya estaba abierta, el Intent nuevo llega aquí
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        leerIntent(intent)
    }

    private fun leerIntent(intent: Intent?) {
        val id = intent?.getIntExtra("pedidoId", -1) ?: -1
        if (id != -1) pedidoAbierto.value = id
    }
}

// Dentro de AppNavigation
LaunchedEffect(pedidoInicial) {
    pedidoInicial?.let {
        backStack.add(Routes.DetallePedido(it))
        onPedidoAbierto()
    }
}
```

> Con `android:launchMode="singleTop"` en la `MainActivity` del manifest, tocar la notificación con la app abierta llama a `onNewIntent` en vez de crear otra pantalla encima.

### 2.5 Estilos

```kotlin
// Texto largo
.setStyle(NotificationCompat.BigTextStyle().bigText("Tu pedido de ajiaco con arroz, aguacate y alcaparras..."))

// Imagen grande (por ejemplo, la foto del plato)
.setLargeIcon(bitmapPlato)
.setStyle(NotificationCompat.BigPictureStyle().bigPicture(bitmapPlato).bigLargeIcon(null as Bitmap?))

// Varias líneas
.setStyle(
    NotificationCompat.InboxStyle()
        .addLine("Ajiaco: listo")
        .addLine("Arepa: en el horno")
        .setSummaryText("2 pedidos")
)

// Barra de progreso
.setProgress(100, 45, false)      // máximo, actual, indeterminada
.setOnlyAlertOnce(true)           // que no suene en cada actualización
```

### 2.6 Botones

```kotlin
val llamarRepartidor = PendingIntent.getActivity(
    context, 1,
    Intent(Intent.ACTION_DIAL, Uri.parse("tel:3001234567")),
    PendingIntent.FLAG_IMMUTABLE
)

NotificationCompat.Builder(context, Canales.PEDIDOS)
    // ...
    .addAction(R.drawable.ic_telefono, "Llamar", llamarRepartidor)
```

Hasta **3 botones**. Para que un botón haga algo **sin abrir la app** (marcar como recibido), apunta a un `BroadcastReceiver` con `PendingIntent.getBroadcast`, como en [Alarmas y segundo plano](29-alarmas-segundo-plano.md).

### 2.7 Agrupar

Si llegan muchas, agrúpalas para que no llenen el panel:

```kotlin
const val GRUPO = "com.example.tatisnelaexcercise.PEDIDOS"

// Cada notificación
.setGroup(GRUPO)

// Y una de resumen
val resumen = NotificationCompat.Builder(context, Canales.PEDIDOS)
    .setSmallIcon(R.drawable.ic_notificacion)
    .setStyle(NotificationCompat.InboxStyle().setSummaryText("Pedidos"))
    .setGroup(GRUPO)
    .setGroupSummary(true)
    .build()
nm.notify(0, resumen)
```

### 2.8 Sonidos personalizados

Un sonido propio hace que reconozcas la app **sin mirar el teléfono**: en la cocina, una campanita es "pedido listo" y no un mensaje de WhatsApp.

**Paso 1: el archivo.** Ponlo en `app/src/main/res/raw/`. Debe cumplir:

- Nombre en **minúsculas**, sin espacios ni tildes: `campana_listo.ogg`.
- Formato **`.ogg`** (recomendado), `.mp3` o `.wav`.
- **Corto**: de 1 a 3 segundos. Un sonido largo se corta o molesta.
- Volumen normalizado: ni muy bajo ni distorsionado.

**Paso 2: su `Uri`.**

```kotlin
fun Context.sonidoRaw(@RawRes id: Int): Uri =
    Uri.Builder()
        .scheme(ContentResolver.SCHEME_ANDROID_RESOURCE)    // "android.resource"
        .authority(packageName)
        .appendPath(id.toString())
        .build()
// android.resource://com.example.tatisnelaexcercise/2131820544
```

**Paso 3: el canal con ese sonido** (Android 8+). En Android 8 y superiores **el sonido es del canal**, no de cada notificación. Esta versión de `Canales` **reemplaza** la de la sección 2.2:

```kotlin
object Canales {
    const val PEDIDOS = "pedidos_campana_v1"      // la versión en el id: ver 2.10
    const val PROMOS = "promociones"
    const val ALERTAS_COCINA = "alertas_cocina_v1"

    fun crear(context: Context) {
        val atributos = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()

        val pedidos = NotificationChannel(PEDIDOS, "Estado de pedidos", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Cuando tu pedido cambia de estado"
            setSound(context.sonidoRaw(R.raw.campana_listo), atributos)
            enableVibration(true)
            vibrationPattern = longArrayOf(0, 250, 150, 250)       // dos toques
            enableLights(true)
            lightColor = Color.GREEN                               // en teléfonos con LED
        }

        val promos = NotificationChannel(PROMOS, "Promociones", NotificationManager.IMPORTANCE_DEFAULT).apply {
            description = "Ofertas y platos nuevos"
            // sin setSound: usa el sonido de notificación del teléfono
            enableVibration(false)                                 // las promos no vibran
        }

        val alertas = NotificationChannel(ALERTAS_COCINA, "Alertas de cocina", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Temporizadores y pedidos atrasados"
            setSound(
                context.sonidoRaw(R.raw.alarma_cocina),
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ALARM)          // suena con el volumen de alarma
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build(),
            )
            vibrationPattern = longArrayOf(0, 600, 300, 600, 300, 600)
            enableVibration(true)
        }

        context.getSystemService(NotificationManager::class.java)
            .createNotificationChannels(listOf(pedidos, promos, alertas))
    }
}
```

| Quiero… | En el canal |
|---|---|
| Sonido propio | `setSound(uri, audioAttributes)` |
| Sonido del sistema (el que eligió la persona) | No llames a `setSound` |
| Sin sonido | `setSound(null, null)` o importancia `LOW` |
| Que suene con el volumen de **alarma** | `AudioAttributes.USAGE_ALARM` |

### 2.9 Vibración de la notificación

También es del **canal** en Android 8+:

```kotlin
enableVibration(true)
vibrationPattern = longArrayOf(0, 250, 150, 250)   // espera, vibra, espera, vibra (en ms)
```

- El patrón funciona igual que `createWaveform` (ver [Vibración](65-vibracion.md)): la primera posición es una **espera**.
- Si pones un `vibrationPattern`, no hace falta `enableVibration(true)`, pero ponerlo deja claro qué quieres.
- Para **no** vibrar: `enableVibration(false)`.

> No necesitas el permiso `VIBRATE` para que una notificación vibre: lo hace el sistema.

### 2.10 La regla de oro: el canal no se puede cambiar

Una vez creado el canal, **la persona manda**. Si cambias `setSound` o `vibrationPattern` en el código y vuelves a llamar a `createNotificationChannel`, **no pasa nada**: Android ignora el cambio.

Para cambiar el sonido en una nueva versión de la app:

```kotlin
fun crear(context: Context) {
    val nm = context.getSystemService(NotificationManager::class.java)
    nm.deleteNotificationChannel("pedidos")               // el viejo (sin campana)
    nm.deleteNotificationChannel("pedidos_campana_v1")    // si cambias a v2
    // …crear "pedidos_campana_v2" con el sonido nuevo
}
```

- Borrar un canal es visible: en los ajustes del teléfono aparece "X categorías eliminadas". No lo hagas en cada versión.
- Por eso ponemos la **versión en el id** (`_v1`): cuando cambies el sonido, pasas a `_v2` y borras la `_v1`.

### 2.11 Que la persona elija el sonido

**Opción A: mandarla a los ajustes del canal.** Es lo más simple y lo que Google recomienda:

```kotlin
fun Context.abrirAjustesCanal(canalId: String) {
    startActivity(
        Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS)
            .putExtra(Settings.EXTRA_APP_PACKAGE, packageName)
            .putExtra(Settings.EXTRA_CHANNEL_ID, canalId)
    )
}
```

Ahí puede cambiar el sonido, la vibración y la importancia.

**Opción B: un selector dentro de la app**, con el selector de tonos del sistema:

```kotlin
@Composable
fun ElegirSonidoPedidos(onElegido: (Uri?) -> Unit) {
    val lanzador = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        if (r.resultCode == Activity.RESULT_OK) {
            val uri = IntentCompat.getParcelableExtra(r.data!!, RingtoneManager.EXTRA_RINGTONE_PICKED_URI, Uri::class.java)
            onElegido(uri)          // null = "Silencio"
        }
    }
    OutlinedButton(onClick = {
        lanzador.launch(
            Intent(RingtoneManager.ACTION_RINGTONE_PICKER)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_TYPE, RingtoneManager.TYPE_NOTIFICATION)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_TITLE, "Sonido de pedidos")
                .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_SILENT, true)
                .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_DEFAULT, true)
        )
    }) { Text("Cambiar sonido") }
}
```

Como el canal no se puede cambiar, al elegir un sonido creas **un canal nuevo** con ese sonido y borras el anterior. Guarda el id del canal actual en [DataStore](06-datastore.md):

```kotlin
class CanalPedidos @Inject constructor(
    @ApplicationContext private val context: Context,
    private val ajustes: AjustesRepository,     // DataStore: "canalPedidosId"
) {
    private val nm = context.getSystemService(NotificationManager::class.java)

    suspend fun idActual(): String = ajustes.canalPedidosId.first() ?: Canales.PEDIDOS

    suspend fun cambiarSonido(uri: Uri?) {
        val viejo = idActual()
        val nuevo = "pedidos_${System.currentTimeMillis()}"
        val canal = NotificationChannel(nuevo, "Estado de pedidos", NotificationManager.IMPORTANCE_HIGH).apply {
            setSound(uri, AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION).build())
            vibrationPattern = longArrayOf(0, 250, 150, 250)
        }
        nm.createNotificationChannel(canal)
        nm.deleteNotificationChannel(viejo)
        ajustes.guardarCanalPedidos(nuevo)
    }
}
```

Y el `Notificador` usa `canalPedidos.idActual()` en vez de la constante.

### 2.12 Comportamiento de cada notificación

Algunas cosas sí se deciden por notificación:

| Quiero… | En el `NotificationCompat.Builder` |
|---|---|
| Que al **actualizar** la misma notificación no vuelva a sonar ni vibrar | `.setOnlyAlertOnce(true)` |
| Una notificación **silenciosa** aunque el canal suene | `.setSilent(true)` |
| Sonido y vibración en **Android 7 o menos** | `.setSound(uri)` y `.setVibrate(longArrayOf(…))` |
| Usar sonido, vibración y luz por defecto (Android 7 o menos) | `.setDefaults(NotificationCompat.DEFAULT_ALL)` |
| Que el sonido se repita hasta que la toquen | `.build().apply { flags = flags or Notification.FLAG_INSISTENT }` (con moderación) |

`setOnlyAlertOnce(true)` es clave para el estado de un pedido: Pendiente → En cocina → Listo actualiza **la misma** notificación, y solo debería sonar la primera vez (o solo en "Listo", si cambias de canal).

> En Android 8+ los `setSound`, `setVibrate` y `setDefaults` del builder **se ignoran**: manda el canal. Ponlos solo si tu `minSdk` es menor que 26.

### 2.13 Saber cómo dejó la persona el canal

```kotlin
val canal = nm.getNotificationChannel(Canales.PEDIDOS)
when {
    canal == null -> { /* aún no se creó */ }
    canal.importance == NotificationManager.IMPORTANCE_NONE -> { /* lo bloqueó: muestra un aviso con abrirAjustesCanal */ }
    canal.sound == null -> { /* lo dejó en silencio */ }
    else -> { /* suena con canal.sound */ }
}
```

Úsalo en tu pantalla de ajustes para mostrar "Pedidos: campanita 🔔" o "Pedidos: silenciado".

---

## 3. Cómo funciona una push

```
 Tu servidor ──(1) "envía esto al token X"──▶ Firebase (FCM)
                                                │
                                   (2) por la conexión de Google Play Services
                                                ▼
                                        Teléfono del usuario
                                                │
                                   (3) tu FirebaseMessagingService
                                                ▼
                                     Notificación en pantalla
```

| Palabra | Qué es |
|---|---|
| **Token** | Un texto largo que identifica **esta instalación** de tu app en **este** teléfono. El servidor lo usa como "dirección". Cambia a veces. |
| **Topic (tema)** | Un canal al que se suscriben muchos teléfonos ("promos"). Envías una vez y llega a todos. |
| **Mensaje de notificación** | Lleva `title` y `body`. Si la app está en segundo plano, **Android lo muestra solo**. |
| **Mensaje de datos** | Solo lleva `data` (clave-valor). **Siempre** llega a tu código y tú decides qué mostrar. |

> Los teléfonos **sin Google Play Services** (por ejemplo, Huawei recientes) no reciben FCM.

---

## 4. Configurar Firebase en el proyecto

### Paso 1: crear el proyecto en Firebase

1. Entra en [console.firebase.google.com](https://console.firebase.google.com) → **Crear proyecto**.
2. **Añadir app → Android**. Escribe el **nombre del paquete** exacto (`com.example.tatisnelaexcercise`, el `applicationId` de tu `build.gradle.kts`).
3. Descarga **`google-services.json`** y ponlo en la carpeta **`app/`** (al lado de `build.gradle.kts` del módulo, no en la raíz).

> Android Studio también tiene un asistente: *Tools → Firebase → Cloud Messaging*. Hace estos pasos por ti.

### Paso 2: Gradle

```toml
[versions]
firebaseBom = "35.2.0"
googleServices = "4.6.0"
coroutinesPlayServices = "1.10.2"   # la misma versión que tus corrutinas

[libraries]
firebase-bom = { group = "com.google.firebase", name = "firebase-bom", version.ref = "firebaseBom" }
firebase-messaging = { group = "com.google.firebase", name = "firebase-messaging" }
kotlinx-coroutines-play-services = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-play-services", version.ref = "coroutinesPlayServices" }

[plugins]
google-services = { id = "com.google.gms.google-services", version.ref = "googleServices" }
```

En el `build.gradle.kts` **de la raíz**:

```kotlin
plugins {
    // ... los que ya tienes
    alias(libs.plugins.google.services) apply false
}
```

En `app/build.gradle.kts`:

```kotlin
plugins {
    // ...
    alias(libs.plugins.google.services)
}

dependencies {
    implementation(platform(libs.firebase.bom))      // el BoM fija las versiones
    implementation(libs.firebase.messaging)          // sin versión
    implementation(libs.kotlinx.coroutines.play.services)
}
```

> El **BoM** (*Bill of Materials*) es una lista de versiones que funcionan juntas. Con él no pones versión a cada librería de Firebase.

### Paso 3: el servicio

```kotlin
class MensajesService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        // Se llama al instalar la app y cada vez que el token cambia.
        // Aquí se envía el token a tu servidor.
        Log.d("FCM", "Token nuevo: $token")
    }

    override fun onMessageReceived(mensaje: RemoteMessage) {
        // Llega un mensaje (ver la tabla de la sección 5)
        Log.d("FCM", "De: ${mensaje.from} datos: ${mensaje.data} notif: ${mensaje.notification?.title}")
    }
}
```

```xml
<application ...>
    <service
        android:name=".push.MensajesService"
        android:exported="false">
        <intent-filter>
            <action android:name="com.google.firebase.MESSAGING_EVENT" />
        </intent-filter>
    </service>

    <!-- Icono, color y canal para las notificaciones que Android muestra solo -->
    <meta-data
        android:name="com.google.firebase.messaging.default_notification_icon"
        android:resource="@drawable/ic_notificacion" />
    <meta-data
        android:name="com.google.firebase.messaging.default_notification_color"
        android:resource="@color/verde" />
    <meta-data
        android:name="com.google.firebase.messaging.default_notification_channel_id"
        android:value="pedidos" />
</application>
```

### Paso 4: ver el token y enviar una prueba

```kotlin
// En un ViewModel o un LaunchedEffect
val token = FirebaseMessaging.getInstance().token.await()
Log.d("FCM", token)
```

1. Ejecuta la app, pide el permiso de notificaciones y copia el token del Logcat.
2. **Pon la app en segundo plano** (botón de inicio).
3. En la consola de Firebase: **Messaging → Nueva campaña → Notificaciones**. Escribe título y texto → **Enviar mensaje de prueba** → pega el token.
4. Llega la notificación. 🎉

---

## 5. Notificación o datos: qué pasa en cada caso

Este es el punto que más confunde:

| Tipo de mensaje | App en primer plano | App en segundo plano o cerrada |
|---|---|---|
| **Notificación** (`notification`) | Llega a `onMessageReceived`. **No se muestra sola**: la muestras tú. | **Android la muestra solo**. `onMessageReceived` **no** se llama. Al tocar, se abre la Activity principal con los `data` como extras. |
| **Datos** (`data`) | Llega a `onMessageReceived` | Llega a `onMessageReceived` (tienes ~20 s) |
| **Notificación + datos** | `onMessageReceived` con las dos cosas | Android muestra la notificación; los `data` van en los extras del Intent al tocarla |

**Recomendación:** para notificaciones importantes de tu app usa **solo datos**. Así siempre pasan por tu código y siempre las muestras igual (con tu canal, tu estilo, tu `PendingIntent`). Usa mensajes de **notificación** para campañas de marketing desde la consola.

> Los mensajes de datos con prioridad **alta** despiertan al teléfono en reposo. Si los usas para cosas que no muestran nada al usuario, Android te baja la prioridad. Cada mensaje de alta prioridad debería terminar en una notificación.

---

## 6. Recibir mensajes de datos y mostrarlos

```kotlin
@AndroidEntryPoint                          // los Service sí aceptan Hilt
class MensajesService : FirebaseMessagingService() {

    @Inject lateinit var tokens: TokenRepository

    override fun onNewToken(token: String) {
        tokens.guardarYEnviar(token)        // ver el proyecto
    }

    override fun onMessageReceived(mensaje: RemoteMessage) {
        val datos = mensaje.data
        when (datos["tipo"]) {
            "estado_pedido" -> {
                val id = datos["pedidoId"]?.toIntOrNull() ?: return
                val estado = datos["estado"] ?: return
                Notificador.estadoPedido(this, id, datos["plato"] ?: "Tu pedido", estado)
            }
            "promo" -> Notificador.promo(this, datos["titulo"].orEmpty(), datos["texto"].orEmpty())
        }
    }
}
```

> `onMessageReceived` corre en un hilo de fondo y tiene poco tiempo. Si necesitas trabajo largo (descargar una imagen grande, sincronizar), lanza un worker de [WorkManager](29-alarmas-segundo-plano.md) desde aquí.

---

## 7. Temas (topics)

Para enviar a muchos teléfonos a la vez sin guardar sus tokens:

```kotlin
// En la app: suscribirse
FirebaseMessaging.getInstance().subscribeToTopic("promos").await()

// Cancelar
FirebaseMessaging.getInstance().unsubscribeFromTopic("promos").await()
```

Un `Switch` en ajustes "Recibir promociones" que llame a una u otra es perfecto, guardando la elección en [DataStore](06-datastore.md).

En la consola de Firebase, al crear la campaña eliges **Tema → promos**.

---

## 8. Enviar desde tu servidor (API HTTP v1)

La consola sirve para probar. En una app real, **tu servidor** envía cuando pasa algo (el cocinero marca el pedido como listo).

> La **API antigua** (`fcm.googleapis.com/fcm/send` con "clave del servidor") **se apagó en 2024**. Ahora solo existe la **API HTTP v1**, que se autentica con una **cuenta de servicio**.

1. Consola de Firebase → ⚙️ **Configuración del proyecto → Cuentas de servicio → Generar nueva clave privada**. Se descarga un `.json`.
2. **Ese archivo es una contraseña.** Nunca lo pongas dentro de la app ni lo subas a GitHub. Vive solo en el servidor.

### Un servidor mínimo en Python

```bash
pip install firebase-admin
```

```python
# enviar.py  (en tu ordenador o servidor, NO en la app)
import sys
import firebase_admin
from firebase_admin import credentials, messaging

firebase_admin.initialize_app(credentials.Certificate("clave-servicio.json"))

def estado_pedido(token: str, pedido_id: int, plato: str, estado: str):
    mensaje = messaging.Message(
        token=token,
        data={                      # solo datos: siempre pasa por onMessageReceived
            "tipo": "estado_pedido",
            "pedidoId": str(pedido_id),   # los valores de data son SIEMPRE texto
            "plato": plato,
            "estado": estado,
        },
        android=messaging.AndroidConfig(priority="high"),
    )
    print("Enviado:", messaging.send(mensaje))

def promo_a_todos(titulo: str, texto: str):
    messaging.send(messaging.Message(
        topic="promos",
        notification=messaging.Notification(title=titulo, body=texto),
    ))

if __name__ == "__main__":
    # python enviar.py <token> 42 Ajiaco LISTO
    estado_pedido(sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4])
```

### Lo mismo con `curl` (para ver qué viaja)

```bash
# Un token de acceso de corta duración (requiere gcloud con la cuenta de servicio)
ACCESS_TOKEN=$(gcloud auth print-access-token)

curl -X POST \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  https://fcm.googleapis.com/v1/projects/TU-PROYECTO/messages:send \
  -d '{
    "message": {
      "token": "TOKEN_DEL_TELEFONO",
      "data": { "tipo": "estado_pedido", "pedidoId": "42", "plato": "Ajiaco", "estado": "LISTO" },
      "android": { "priority": "high" }
    }
  }'
```

### Sonido y canal en mensajes de **notificación**

Si envías mensajes de tipo `notification` (los que Android muestra solo con la app cerrada), indica **qué canal** usar. En Android 8+ el sonido y la vibración salen de ese canal:

```python
messaging.Message(
    token=token,
    notification=messaging.Notification(title="¡Pedido listo! ✅", body="Tu ajiaco ya está listo"),
    android=messaging.AndroidConfig(
        priority="high",
        notification=messaging.AndroidNotification(
            channel_id="pedidos_campana_v1",   # el canal con la campanita
            sound="campana_listo",             # nombre en res/raw SIN extensión (solo Android 7 o menos)
        ),
    ),
)
```

Si no mandas `channel_id`, Android usa el canal por defecto del `meta-data` `default_notification_channel_id` del manifiesto (o uno genérico de Firebase). Con mensajes **solo de datos** no hace falta: tu `Notificador` elige el canal.

> **Sin servidor propio:** con **Cloud Functions for Firebase** puedes escribir una función que se dispare cuando cambia un documento de **Firestore** (el pedido pasa a "LISTO") y envíe el mensaje. Es la forma más común cuando ya usas Firebase.

---

## 9. Proyecto: "Tu pedido está listo" (MVVM + Hilt)

Objetivo:

1. Al abrir la app se pide el permiso (Android 13+) y se obtiene el token.
2. El token se guarda en DataStore y se muestra en ajustes con un botón **Copiar** (en una app real, se enviaría a tu servidor con [Retrofit](03-retrofit.md)).
3. El script `enviar.py` manda el estado de un pedido.
4. Llega la notificación con el canal **Estado de pedidos**, la foto del plato y un botón **Llamar**.
5. Al tocarla, se abre el **detalle de ese pedido**.
6. En ajustes, un `Switch` para suscribirse a **promociones**.

```
push/
├── Canales.kt
├── Notificador.kt
└── MensajesService.kt
data/push/
└── TokenRepository.kt
presentation/ajustes/
├── NotificacionesViewModel.kt
└── NotificacionesScreen.kt
```

### `data/push/TokenRepository.kt`

```kotlin
@Singleton
class TokenRepository @Inject constructor(
    private val dataStore: DataStore<Preferences>,
    // private val api: PedidosApi,   // en una app real
) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private object Claves {
        val TOKEN = stringPreferencesKey("fcm_token")
        val PROMOS = booleanPreferencesKey("promos")
    }

    val token: Flow<String?> = dataStore.data.map { it[Claves.TOKEN] }
    val promos: Flow<Boolean> = dataStore.data.map { it[Claves.PROMOS] ?: false }

    /** Pide el token actual a Firebase (por si onNewToken nunca se llamó con la app abierta). */
    suspend fun refrescar(): String {
        val t = FirebaseMessaging.getInstance().token.await()
        guardar(t)
        return t
    }

    /** Desde el servicio (no es suspend): lanza en su propio scope. */
    fun guardarYEnviar(token: String) {
        scope.launch { guardar(token) }
    }

    private suspend fun guardar(token: String) {
        dataStore.edit { it[Claves.TOKEN] = token }
        // api.registrarToken(token)
    }

    suspend fun cambiarPromos(activar: Boolean) {
        val fm = FirebaseMessaging.getInstance()
        if (activar) fm.subscribeToTopic("promos").await() else fm.unsubscribeFromTopic("promos").await()
        dataStore.edit { it[Claves.PROMOS] = activar }
    }
}
```

> Necesitas un `DataStore<Preferences>` en Hilt. Si no lo tienes, añade un `@Provides` en tu módulo como en [DataStore](06-datastore.md).

### `push/Notificador.kt`

```kotlin
object Notificador {

    @SuppressLint("MissingPermission")
    fun estadoPedido(context: Context, pedidoId: Int, plato: String, estado: String) {
        val nm = NotificationManagerCompat.from(context)
        if (!nm.areNotificationsEnabled()) return

        val (titulo, texto) = when (estado) {
            "EN_COCINA" -> "Cocinando 🍳" to "Estamos preparando tu $plato"
            "LISTO" -> "¡Pedido listo! ✅" to "Tu $plato ya está listo"
            "EN_CAMINO" -> "En camino 🛵" to "El repartidor salió con tu $plato"
            else -> "Pedido actualizado" to plato
        }

        val abrir = PendingIntent.getActivity(
            context, pedidoId,
            Intent(context, MainActivity::class.java)
                .putExtra("pedidoId", pedidoId)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val builder = NotificationCompat.Builder(context, Canales.PEDIDOS)
            .setSmallIcon(R.drawable.ic_notificacion)
            .setContentTitle(titulo)
            .setContentText(texto)
            .setCategory(NotificationCompat.CATEGORY_STATUS)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setContentIntent(abrir)
            .setAutoCancel(true)
            .setGroup("pedidos")

        if (estado == "EN_CAMINO") {
            val llamar = PendingIntent.getActivity(
                context, pedidoId + 100_000,
                Intent(Intent.ACTION_DIAL, Uri.parse("tel:3001234567")),
                PendingIntent.FLAG_IMMUTABLE
            )
            builder.addAction(R.drawable.ic_telefono, "Llamar", llamar)
        }

        nm.notify(pedidoId, builder.build())       // mismo id = se actualiza la del mismo pedido
    }

    @SuppressLint("MissingPermission")
    fun promo(context: Context, titulo: String, texto: String) {
        val nm = NotificationManagerCompat.from(context)
        if (!nm.areNotificationsEnabled()) return
        nm.notify(
            titulo.hashCode(),
            NotificationCompat.Builder(context, Canales.PROMOS)
                .setSmallIcon(R.drawable.ic_notificacion)
                .setContentTitle(titulo)
                .setContentText(texto)
                .setStyle(NotificationCompat.BigTextStyle().bigText(texto))
                .setAutoCancel(true)
                .build()
        )
    }
}
```

### `push/MensajesService.kt`

El de la sección 6.

### `presentation/ajustes/NotificacionesViewModel.kt`

```kotlin
data class NotificacionesUiState(
    val token: String? = null,
    val promos: Boolean = false,
    val cargando: Boolean = false,
    val error: String? = null
)

@HiltViewModel
class NotificacionesViewModel @Inject constructor(
    private val repo: TokenRepository
) : ViewModel() {

    private val extra = MutableStateFlow(NotificacionesUiState())

    val ui: StateFlow<NotificacionesUiState> =
        combine(repo.token, repo.promos, extra) { token, promos, e -> e.copy(token = token, promos = promos) }
            .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), NotificacionesUiState())

    init { refrescarToken() }

    fun refrescarToken() = viewModelScope.launch {
        extra.update { it.copy(cargando = true, error = null) }
        try {
            repo.refrescar()
        } catch (e: Exception) {
            extra.update { it.copy(error = "Sin conexión con Firebase: ${e.message}") }
        } finally {
            extra.update { it.copy(cargando = false) }
        }
    }

    fun cambiarPromos(activar: Boolean) = viewModelScope.launch {
        runCatching { repo.cambiarPromos(activar) }
            .onFailure { e -> extra.update { it.copy(error = e.message) } }
    }
}
```

### `presentation/ajustes/NotificacionesScreen.kt`

```kotlin
@Composable
fun NotificacionesScreen(viewModel: NotificacionesViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val portapapeles = LocalClipboardManager.current

    var permitido by remember { mutableStateOf(NotificationManagerCompat.from(context).areNotificationsEnabled()) }
    val pedir = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { permitido = it }

    LifecycleResumeEffect(Unit) {
        permitido = NotificationManagerCompat.from(context).areNotificationsEnabled()
        onPauseOrDispose { }
    }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("Notificaciones", style = MaterialTheme.typography.headlineSmall)

        if (!permitido) {
            Card {
                Column(Modifier.padding(16.dp)) {
                    Text("Activa las notificaciones para saber cuándo está listo tu pedido.")
                    Button(onClick = {
                        if (Build.VERSION.SDK_INT >= 33) pedir.launch(Manifest.permission.POST_NOTIFICATIONS)
                        else context.abrirAjustesDeLaApp()
                    }) { Text("Activar") }
                }
            }
        }

        ListItem(
            headlineContent = { Text("Promociones") },
            supportingContent = { Text("Ofertas y platos nuevos") },
            trailingContent = { Switch(checked = ui.promos, onCheckedChange = viewModel::cambiarPromos) }
        )

        HorizontalDivider()
        Text("Token de este teléfono (para pruebas)", style = MaterialTheme.typography.titleSmall)
        if (ui.cargando) LinearProgressIndicator(Modifier.fillMaxWidth())
        SelectionContainer {
            Text(ui.token ?: "—", style = MaterialTheme.typography.bodySmall, maxLines = 4)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(enabled = ui.token != null, onClick = {
                portapapeles.setText(AnnotatedString(ui.token!!))
            }) { Text("Copiar") }
            TextButton(onClick = viewModel::refrescarToken) { Text("Refrescar") }
        }
        ui.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
    }
}
```

### Probarlo de punta a punta

```bash
python enviar.py "<token copiado>" 42 Ajiaco EN_COCINA
python enviar.py "<token copiado>" 42 Ajiaco LISTO        # reemplaza la anterior (mismo id 42)
python enviar.py "<token copiado>" 42 Ajiaco EN_CAMINO    # con botón Llamar
```

Prueba con la app **abierta**, **en segundo plano** y **cerrada** (deslizándola de recientes). Con mensajes de datos, las tres se ven igual. Al tocar, se abre el detalle del pedido 42.

> Si cierras la app con **"Forzar detención"** desde Ajustes, Android **no entrega** mensajes hasta que el usuario vuelva a abrirla. Es a propósito.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Permiso (Android 13+) | `POST_NOTIFICATIONS` + `RequestPermission()` |
| Crear un canal | `NotificationChannel(id, nombre, importancia)` en `Application.onCreate` |
| Mostrar | `NotificationCompat.Builder(context, canal)` + `NotificationManagerCompat.notify(id, n)` |
| Actualizar la misma | `notify` con el **mismo id** |
| Abrir una pantalla | `setContentIntent(PendingIntent.getActivity(...))` + leer el extra en `onCreate`/`onNewIntent` |
| Botones | `addAction(icono, texto, pendingIntent)` |
| Sonido propio | Archivo en `res/raw` + `channel.setSound(uri, audioAttributes)` |
| Vibración propia | `channel.vibrationPattern = longArrayOf(…)` |
| Cambiar el sonido de un canal | Crear un canal con **otro id** y borrar el viejo |
| Que la persona elija | `Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS` o `RingtoneManager.ACTION_RINGTONE_PICKER` |
| No volver a sonar al actualizar | `setOnlyAlertOnce(true)` |
| Configurar Firebase | `google-services.json` en `app/` + plugin + BoM + `firebase-messaging` |
| Recibir push | `FirebaseMessagingService.onMessageReceived` + `<service>` con `MESSAGING_EVENT` |
| El token | `FirebaseMessaging.getInstance().token.await()` y `onNewToken` |
| Enviar a muchos | `subscribeToTopic("promos")` |
| Enviar desde servidor | API HTTP v1 con cuenta de servicio (`firebase-admin`) |
| Que siempre pase por mi código | Mensajes **solo de datos** |

---

## Errores comunes

- **`google-services.json` en la carpeta equivocada**: error *"File google-services.json is missing"*. Va en `app/`.
- **El nombre de paquete no coincide** con el registrado en Firebase: el plugin falla al compilar.
- **"No me llega la notificación con la app abierta"**: los mensajes de **notificación** no se muestran solos en primer plano. Muéstralos tú en `onMessageReceived` o usa mensajes de datos.
- **"`onMessageReceived` no se llama con la app cerrada"**: era un mensaje de **notificación**; Android lo mostró sin pasar por tu código. Usa datos.
- **Icono gris o cuadrado blanco**: `setSmallIcon` necesita un icono de una sola tinta con transparencia.
- **No crear el canal**: en Android 8+ la notificación no aparece (y en el Logcat sale *"No Channel found"*).
- **Intentar cambiar la importancia de un canal existente**: no se puede. Crea uno con otro id.
- **Cambiar `setSound` del canal y no oír el sonido nuevo**: el canal ya existía con el sonido viejo. Desinstala la app para probar, o crea el canal con otro id (`_v2`).
- **Sonido en `res/raw` con mayúsculas, espacios o tildes**: no compila (*"invalid resource name"*). Usa `campana_listo.ogg`.
- **Usar `setSound` del builder en Android 8+**: se ignora; el sonido es del canal.
- **Que una notificación que se actualiza suene en cada cambio**: añade `setOnlyAlertOnce(true)`.
- **`USAGE_ALARM` para todo**: suena aunque el teléfono esté en silencio de notificaciones y molesta. Úsalo solo para alertas de verdad.
- **Poner la clave de la cuenta de servicio en la app**: cualquiera podría enviar notificaciones a todos tus usuarios. Solo en el servidor.
- **Usar la API antigua** con "Server key": ya no funciona. Usa HTTP v1.
- **Guardar el token una vez para siempre**: cambia al reinstalar, al borrar datos o cuando Firebase lo renueva. Envíalo en cada `onNewToken`.
- **Valores no texto en `data`**: todo lo de `data` es `String`. Convierte con `toIntOrNull()`.

---

## Ejercicios

1. **Progreso.** Muestra una notificación local con barra de progreso que avance mientras se cocina un plato en `CocinaViewModel` (actualiza con el mismo id).
2. **Foto del plato.** En `Notificador.estadoPedido`, descarga la foto del plato con Coil y muéstrala con `BigPictureStyle`.
3. **Respuesta rápida.** Investiga `RemoteInput` y añade un botón "Responder" que permita escribir un mensaje al restaurante desde la propia notificación.
4. **Silenciar promos.** Cuando el usuario apaga el `Switch`, además de cancelar el tema, borra las notificaciones de promos visibles (`nm.cancel(id)`).
5. **Campanita.** Añade `campana_listo.ogg` en `res/raw`, crea el canal `pedidos_campana_v1` con ese sonido y un patrón de dos toques, y comprueba que el pedido "Listo" suena distinto a las promos.
6. **Elegir sonido.** En la pantalla de ajustes, añade "Sonido de pedidos" con el selector de tonos (sección 2.11) y muestra el nombre del tono elegido con `RingtoneManager.getRingtone(context, uri).getTitle(context)`.
7. **Firestore + Functions.** Si ya usas Firebase, crea una Cloud Function que envíe el mensaje cuando un documento `pedidos/{id}` cambie su campo `estado`.

---

## Fuentes

- [Notificaciones en Android: visión general](https://developer.android.com/develop/ui/views/notifications)
- [Crear una notificación](https://developer.android.com/develop/ui/views/notifications/build-notification)
- [Canales de notificación](https://developer.android.com/develop/ui/views/notifications/channels)
- [NotificationChannel: setSound y vibrationPattern](https://developer.android.com/reference/android/app/NotificationChannel)
- [RingtoneManager](https://developer.android.com/reference/android/media/RingtoneManager)
- [AndroidNotification en el SDK de Admin de Firebase](https://firebase.google.com/docs/reference/admin/python/firebase_admin.messaging#androidnotification)
- [Permiso de notificaciones (Android 13)](https://developer.android.com/develop/ui/views/notifications/notification-permission)
- [Abrir una Activity desde una notificación](https://developer.android.com/develop/ui/views/notifications/navigation)
- [Firebase Cloud Messaging en Android](https://firebase.google.com/docs/cloud-messaging/android/client)
- [Recibir mensajes en Android](https://firebase.google.com/docs/cloud-messaging/android/receive)
- [Tipos de mensajes FCM](https://firebase.google.com/docs/cloud-messaging/concept-options)
- [Enviar mensajes con la API HTTP v1](https://firebase.google.com/docs/cloud-messaging/send-message)
- [Migrar de la API antigua a HTTP v1](https://firebase.google.com/docs/cloud-messaging/migrate-v1)
- [Notas de versión de Firebase para Android](https://firebase.google.com/support/release-notes/android)
