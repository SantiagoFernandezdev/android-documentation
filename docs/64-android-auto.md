# Android Auto: la app en el carro

> **Android Auto** muestra apps del teléfono en la pantalla del carro. Pero **no** cualquier app: por seguridad, Google solo deja ciertos tipos y **tú no dibujas la pantalla**. Mandas datos (listas, botones, metadatos) y el carro los pinta con sus propias plantillas, grandes y fáciles de usar sin distraerse.
> Vemos qué se permite, y lo hacemos con TatisNela de dos formas: **Radio TatisNela** en el carro (el reproductor del [tema anterior](63-media3-segundo-plano.md) convertido en biblioteca navegable con `MediaLibraryService`, búsqueda por voz incluida) y **mensajes para el domiciliario** ("Pedido 12 listo para recoger") que el carro lee en voz alta y que se responden hablando. También un vistazo a la **Car App Library** (plantillas para navegación, puntos de interés y más), cómo probar con el **Desktop Head Unit** y cómo publicar.
> Tema anterior: [Música en segundo plano con Media3](63-media3-segundo-plano.md).

---

## 1. La idea: el carro pinta, tú das los datos

![El teléfono manda datos al carro; el carro decide cómo mostrarlos con sus plantillas](../assets/img/android-auto.svg)

### 1.1 Android Auto vs Android Automotive OS

| | **Android Auto** | **Android Automotive OS** (AAOS) |
|---|---|---|
| Dónde corre la app | En el **teléfono**; el carro es una pantalla externa | **Dentro del carro**, que ya tiene Android |
| Conexión | Cable USB o inalámbrica | No necesita teléfono |
| Cómo se instala | Con tu app normal del teléfono | Desde Play Store del carro (otro APK/módulo) |
| Ejemplos | La mayoría de carros modernos | Volvo, Polestar, algunos GM, Renault… |

Este tema es sobre **Android Auto**. Casi todo (sobre todo lo de música) sirve también para AAOS.

### 1.2 Qué tipos de app se permiten

| Tipo | Cómo se hace | ¿TatisNela? |
|---|---|---|
| **Audio** (música, pódcast, radio, audiolibros) | `MediaLibraryService` de Media3 | ✅ Radio TatisNela |
| **Mensajes** | Notificaciones `MessagingStyle` con responder y marcar leído | ✅ Avisos al domiciliario |
| Navegación | Car App Library (plantillas + mapa) | — |
| Puntos de interés (parqueaderos, carga eléctrica, gasolina) | Car App Library | — |
| Internet de las cosas (abrir el garaje…) | Car App Library | — |
| Clima | Car App Library | — |
| Video y juegos | Solo **estacionado**, y solo en AAOS | — |

Un restaurante **no** es una categoría por sí mismo: no puedes hacer "la carta de TatisNela" en el carro. Pero sí puedes entrar por **audio** y **mensajes**, que es lo que hacemos.

> Las apps para carros pasan por una **revisión extra** en Play. Si no cumplen las reglas de calidad y distracción, no se publican para el carro.

---

## 2. Radio TatisNela en el carro

En el teléfono, la persona ve **tu** pantalla. En el carro, ve una **lista** que el sistema arma pidiéndole a tu servicio: "¿qué hay en la raíz?", "¿qué hay dentro de *Recetas*?". Eso es un **árbol de contenido**.

```
raíz
├── 🍲 Recetas        (navegable)
│   ├── El secreto del ajiaco     (reproducible)
│   └── Arepas que no se rompen   (reproducible)
├── 🍮 Postres        (navegable)
│   └── Postres con arequipe      (reproducible)
└── ⭐ Favoritos      (navegable)
```

- **Navegable** (*browsable*): una carpeta, al tocarla muestra sus hijos.
- **Reproducible** (*playable*): al tocarlo, suena.

### 2.1 De `MediaSessionService` a `MediaLibraryService`

`MediaLibraryService` es un `MediaSessionService` que, además, **sirve un catálogo**. Cambia el servicio del tema anterior:

```kotlin
// playback/RadioService.kt
class RadioService : MediaLibraryService() {

    private var sesion: MediaLibrarySession? = null

    override fun onCreate() {
        super.onCreate()
        val reproductor = ExoPlayer.Builder(this)
            .setAudioAttributes(
                AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_SPEECH).build(),
                true,
            )
            .setHandleAudioBecomingNoisy(true)
            .setWakeMode(C.WAKE_MODE_NETWORK)
            .build()

        sesion = MediaLibrarySession.Builder(this, reproductor, RadioLibreria())
            .setSessionActivity(
                PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
            )
            .build()
    }

    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo): MediaLibrarySession? = sesion

    override fun onTaskRemoved(rootIntent: Intent?) = pauseAllPlayersAndStopSelf()

    override fun onDestroy() {
        sesion?.run { player.release(); release() }
        sesion = null
        super.onDestroy()
    }
}
```

### 2.2 El árbol en el catálogo

Ampliamos `CatalogoAudio` con categorías y carpetas:

```kotlin
// data/audio/CatalogoAudio.kt
enum class CategoriaAudio(val id: String, val titulo: String) {
    RECETAS("cat_recetas", "Recetas"),
    POSTRES("cat_postres", "Postres"),
}

data class Episodio(
    val id: String,
    val titulo: String,
    val cocinero: String,
    val url: String,
    val portada: String,
    val categoria: CategoriaAudio,
)

object CatalogoAudio {
    const val RAIZ = "raiz"
    const val FAVORITOS = "cat_favoritos"
    private const val AUDIO = "https://storage.googleapis.com/exoplayer-test-media-0/play.mp3"

    val episodios = listOf(
        Episodio("ep1", "El secreto del ajiaco", "Tati", AUDIO, "https://picsum.photos/seed/ajiaco/512", CategoriaAudio.RECETAS),
        Episodio("ep2", "Arepas que no se rompen", "Nela", AUDIO, "https://picsum.photos/seed/arepa/512", CategoriaAudio.RECETAS),
        Episodio("ep3", "Postres con arequipe", "Tati", AUDIO, "https://picsum.photos/seed/arequipe/512", CategoriaAudio.POSTRES),
    )

    val favoritos = mutableSetOf("ep1")

    fun buscar(id: String) = episodios.find { it.id == id }

    fun buscarTexto(consulta: String): List<Episodio> = episodios.filter {
        it.titulo.contains(consulta, ignoreCase = true) || it.cocinero.contains(consulta, ignoreCase = true)
    }

    fun raiz(): MediaItem = carpeta(RAIZ, "Radio TatisNela")

    fun hijos(padreId: String): List<MediaItem>? = when (padreId) {
        RAIZ -> CategoriaAudio.entries.map { carpeta(it.id, it.titulo) } + carpeta(FAVORITOS, "Favoritos")
        FAVORITOS -> episodios.filter { it.id in favoritos }.map { it.aMediaItem() }
        else -> CategoriaAudio.entries.find { it.id == padreId }
            ?.let { cat -> episodios.filter { it.categoria == cat }.map { it.aMediaItem() } }
    }

    private fun carpeta(id: String, titulo: String) = MediaItem.Builder()
        .setMediaId(id)
        .setMediaMetadata(
            MediaMetadata.Builder()
                .setTitle(titulo)
                .setIsBrowsable(true)
                .setIsPlayable(false)
                .setMediaType(MediaMetadata.MEDIA_TYPE_FOLDER_PODCASTS)
                .build()
        )
        .build()

    fun Episodio.aMediaItem(): MediaItem = MediaItem.Builder()
        .setMediaId(id)
        .setUri(url)
        .setMediaMetadata(
            MediaMetadata.Builder()
                .setTitle(titulo)
                .setArtist(cocinero)
                .setAlbumTitle(categoria.titulo)
                .setArtworkUri(portada.toUri())
                .setIsBrowsable(false)
                .setIsPlayable(true)
                .setMediaType(MediaMetadata.MEDIA_TYPE_PODCAST_EPISODE)
                .build()
        )
        .build()
}
```

### 2.3 El callback de la biblioteca

```kotlin
// playback/RadioLibreria.kt
class RadioLibreria : MediaLibraryService.MediaLibrarySession.Callback {

    // 1. El carro se conecta y pide la raíz
    override fun onGetLibraryRoot(
        session: MediaLibraryService.MediaLibrarySession,
        browser: MediaSession.ControllerInfo,
        params: MediaLibraryService.LibraryParams?,
    ): ListenableFuture<LibraryResult<MediaItem>> {
        val estilos = Bundle().apply {
            putInt(MediaConstants.EXTRAS_KEY_CONTENT_STYLE_BROWSABLE, MediaConstants.EXTRAS_VALUE_CONTENT_STYLE_GRID_ITEM)
            putInt(MediaConstants.EXTRAS_KEY_CONTENT_STYLE_PLAYABLE, MediaConstants.EXTRAS_VALUE_CONTENT_STYLE_LIST_ITEM)
        }
        val paramsRaiz = MediaLibraryService.LibraryParams.Builder().setExtras(estilos).build()
        return Futures.immediateFuture(LibraryResult.ofItem(CatalogoAudio.raiz(), paramsRaiz))
    }

    // 2. El carro abre una carpeta
    override fun onGetChildren(
        session: MediaLibraryService.MediaLibrarySession,
        browser: MediaSession.ControllerInfo,
        parentId: String,
        page: Int,
        pageSize: Int,
        params: MediaLibraryService.LibraryParams?,
    ): ListenableFuture<LibraryResult<ImmutableList<MediaItem>>> {
        val hijos = CatalogoAudio.hijos(parentId)
            ?: return Futures.immediateFuture(LibraryResult.ofError(SessionError.ERROR_BAD_VALUE))
        val pagina = hijos.drop(page * pageSize).take(pageSize)
        return Futures.immediateFuture(LibraryResult.ofItemList(pagina, params))
    }

    // 3. Piden un elemento concreto (por ejemplo, al retomar)
    override fun onGetItem(
        session: MediaLibraryService.MediaLibrarySession,
        browser: MediaSession.ControllerInfo,
        mediaId: String,
    ): ListenableFuture<LibraryResult<MediaItem>> {
        val item = CatalogoAudio.buscar(mediaId)?.let { with(CatalogoAudio) { it.aMediaItem() } }
            ?: return Futures.immediateFuture(LibraryResult.ofError(SessionError.ERROR_BAD_VALUE))
        return Futures.immediateFuture(LibraryResult.ofItem(item, null))
    }

    // 4. Tocar un episodio, o pedirlo por voz
    override fun onAddMediaItems(
        mediaSession: MediaSession,
        controller: MediaSession.ControllerInfo,
        mediaItems: MutableList<MediaItem>,
    ): ListenableFuture<MutableList<MediaItem>> {
        val resueltos = mediaItems.flatMap { item ->
            val consulta = item.requestMetadata.searchQuery
            when {
                item.mediaId.isNotEmpty() -> listOfNotNull(CatalogoAudio.buscar(item.mediaId))
                consulta != null -> CatalogoAudio.buscarTexto(consulta).ifEmpty { CatalogoAudio.episodios }
                else -> emptyList()
            }
        }.map { with(CatalogoAudio) { it.aMediaItem() } }
        return Futures.immediateFuture(resueltos.toMutableList())
    }

    // 5. Buscar desde la pantalla del carro
    override fun onSearch(
        session: MediaLibraryService.MediaLibrarySession,
        browser: MediaSession.ControllerInfo,
        query: String,
        params: MediaLibraryService.LibraryParams?,
    ): ListenableFuture<LibraryResult<Void>> {
        session.notifySearchResultChanged(browser, query, CatalogoAudio.buscarTexto(query).size, params)
        return Futures.immediateFuture(LibraryResult.ofVoid())
    }

    override fun onGetSearchResult(
        session: MediaLibraryService.MediaLibrarySession,
        browser: MediaSession.ControllerInfo,
        query: String,
        page: Int,
        pageSize: Int,
        params: MediaLibraryService.LibraryParams?,
    ): ListenableFuture<LibraryResult<ImmutableList<MediaItem>>> {
        val resultados = CatalogoAudio.buscarTexto(query).map { with(CatalogoAudio) { it.aMediaItem() } }
        return Futures.immediateFuture(LibraryResult.ofItemList(resultados.drop(page * pageSize).take(pageSize), params))
    }
}
```

Cómo se usa cada uno:

| Pasa en el carro | Método |
|---|---|
| Abres la app | `onGetLibraryRoot` y luego `onGetChildren("raiz")` |
| Tocas *Recetas* | `onGetChildren("cat_recetas")` |
| Tocas un episodio | `onAddMediaItems` con su `mediaId` |
| "Ok Google, pon el ajiaco en Radio TatisNela" | `onAddMediaItems` con `requestMetadata.searchQuery = "el ajiaco"` |
| Buscas con la lupa | `onSearch` y luego `onGetSearchResult` |

`EXTRAS_KEY_CONTENT_STYLE_*` le sugiere al carro cómo pintar: carpetas como **cuadrícula** y episodios como **lista**.

> **Límites del carro:** la raíz se muestra como **pestañas** (unas 4 como máximo) y las listas profundas distraen. Mantén el árbol **ancho y poco profundo**: raíz → categoría → episodio.

### 2.4 El manifiesto

```xml
<application ...>
    <!-- 1. Avisar que la app es para el carro -->
    <meta-data
        android:name="com.google.android.gms.car.application"
        android:resource="@xml/automotive_app_desc" />

    <!-- 2. El servicio, ahora como biblioteca -->
    <service
        android:name=".playback.RadioService"
        android:foregroundServiceType="mediaPlayback"
        android:exported="true">
        <intent-filter>
            <action android:name="androidx.media3.session.MediaLibraryService" />
            <action android:name="android.media.browse.MediaBrowserService" />
        </intent-filter>
    </service>
</application>
```

```xml
<!-- res/xml/automotive_app_desc.xml -->
<automotiveApp>
    <uses name="media" />
    <uses name="notification" />   <!-- para los mensajes de la sección 3 -->
</automotiveApp>
```

- La acción `android.media.browse.MediaBrowserService` es la que **Android Auto** busca. Media3 la soporta sola.
- La acción de Media3 es la "moderna". Pon **las dos**.
- El icono que se ve en el carro es el de la app (`android:icon`). Puedes poner otro solo para el servicio con `android:icon` en el `<service>`.

### 2.5 Retomar con "Ok Google, play"

Si la persona sube al carro y dice "reproduce" sin abrir tu app, el sistema puede pedirte **lo último que sonaba**:

```kotlin
override fun onPlaybackResumption(
    mediaSession: MediaSession,
    controller: MediaSession.ControllerInfo,
): ListenableFuture<MediaSession.MediaItemsWithStartPosition> {
    // Lo ideal: leer de DataStore el último mediaId y la posición
    val ultimo = CatalogoAudio.episodios.first()
    return Futures.immediateFuture(
        MediaSession.MediaItemsWithStartPosition(listOf(with(CatalogoAudio) { ultimo.aMediaItem() }), 0, 0L)
    )
}
```

> Si Android Studio marca la firma en rojo, deja que genere el `override` por ti: en versiones recientes de Media3 este método recibe además un parámetro `isForPlayback`.

### 2.6 Portadas en el carro

Si las portadas no aparecen en el carro, revisa la guía oficial de [estilos de contenido y carátulas](https://developer.android.com/training/cars/media/create-media-browser/content-styles): el carro prefiere `content://` servidas por un `ContentProvider` de tu app, que descargue y guarde en caché las imágenes de internet. Para empezar, prueba primero con URLs `https://` y revisa en el Desktop Head Unit.

> **Seguridad (Media3 1.11):** si sobrescribes `onConnect` para aceptar comandos propios (como el "Favorito" del tema anterior), recuerda aceptar también a Android Auto. Si no lo sobrescribes, Media3 confía por defecto en los controladores del sistema.

---

## 3. Mensajes para el domiciliario

El domiciliario de TatisNela va manejando. Cuando la cocina marca un domicilio como listo, le llega una notificación de **mensaje**. Android Auto la **lee en voz alta** y él puede **responder hablando**: "Voy en cinco minutos".

Android Auto solo acepta notificaciones de mensajes si cumplen **todo** esto:

1. Usan `MessagingStyle` con personas (`Person`).
2. Tienen una acción **Responder** con `SEMANTIC_ACTION_REPLY`, **un** `RemoteInput`, que **no** abre pantalla y con `PendingIntent` `FLAG_MUTABLE`.
3. Tienen una acción **Marcar como leído** con `SEMANTIC_ACTION_MARK_AS_READ`, que no abre pantalla.
4. Las acciones las procesa un componente **en segundo plano** (un `BroadcastReceiver` o un servicio), **nunca** una Activity.

### 3.1 Construir la notificación

```kotlin
// notificaciones/AvisosDomicilio.kt
class AvisosDomicilio @Inject constructor(@ApplicationContext private val context: Context) {

    companion object {
        const val CANAL = "domicilios"
        const val CLAVE_RESPUESTA = "respuesta"
        const val EXTRA_PEDIDO = "pedidoId"
    }

    private val yo = Person.Builder().setName("Yo").setKey("domiciliario").build()
    private val cocina = Person.Builder()
        .setName("Cocina TatisNela")
        .setKey("cocina")
        .setIcon(IconCompat.createWithResource(context, R.drawable.ic_cocina))
        .build()

    fun pedidoListo(pedidoId: Int, direccion: String) {
        val estilo = NotificationCompat.MessagingStyle(yo)
            .setConversationTitle("Pedido $pedidoId")
            .setGroupConversation(false)
            .addMessage("El pedido $pedidoId está listo para recoger. Va para $direccion.", System.currentTimeMillis(), cocina)

        val notificacion = NotificationCompat.Builder(context, CANAL)
            .setSmallIcon(R.drawable.ic_moto)
            .setStyle(estilo)
            .setCategory(NotificationCompat.CATEGORY_MESSAGE)
            .addAction(accionResponder(pedidoId))
            .addInvisibleAction(accionLeido(pedidoId))   // no se ve en el teléfono, pero Auto la necesita
            .build()

        NotificationManagerCompat.from(context).notify(pedidoId, notificacion)
    }

    private fun accionResponder(pedidoId: Int): NotificationCompat.Action {
        val intent = Intent(context, RespuestaDomicilioReceiver::class.java)
            .setAction("RESPONDER")
            .putExtra(EXTRA_PEDIDO, pedidoId)
        val pending = PendingIntent.getBroadcast(
            context, pedidoId, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,   // MUTABLE: Auto mete el texto aquí
        )
        return NotificationCompat.Action.Builder(R.drawable.ic_responder, "Responder", pending)
            .setSemanticAction(NotificationCompat.Action.SEMANTIC_ACTION_REPLY)
            .setShowsUserInterface(false)
            .addRemoteInput(RemoteInput.Builder(CLAVE_RESPUESTA).setLabel("Respuesta").build())
            .build()
    }

    private fun accionLeido(pedidoId: Int): NotificationCompat.Action {
        val intent = Intent(context, RespuestaDomicilioReceiver::class.java)
            .setAction("LEIDO")
            .putExtra(EXTRA_PEDIDO, pedidoId)
        val pending = PendingIntent.getBroadcast(
            context, pedidoId + 100_000, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        return NotificationCompat.Action.Builder(R.drawable.ic_leido, "Marcar como leído", pending)
            .setSemanticAction(NotificationCompat.Action.SEMANTIC_ACTION_MARK_AS_READ)
            .setShowsUserInterface(false)
            .build()
    }
}
```

Recuerda crear el canal `domicilios` y pedir `POST_NOTIFICATIONS` como en [Notificaciones](31-notificaciones-push-fcm.md).

### 3.2 Recibir la respuesta

```kotlin
// notificaciones/RespuestaDomicilioReceiver.kt
@AndroidEntryPoint
class RespuestaDomicilioReceiver : BroadcastReceiver() {

    @Inject lateinit var socket: CocinaSocket                 // del tema de WebSockets (o tu API)
    @Inject @AppScope lateinit var appScope: CoroutineScope    // un scope que vive con la app

    override fun onReceive(context: Context, intent: Intent) {
        val pedidoId = intent.getIntExtra(AvisosDomicilio.EXTRA_PEDIDO, -1)
        val gestor = NotificationManagerCompat.from(context)

        when (intent.action) {
            "RESPONDER" -> {
                val texto = RemoteInput.getResultsFromIntent(intent)
                    ?.getCharSequence(AvisosDomicilio.CLAVE_RESPUESTA)?.toString() ?: return
                val pendiente = goAsync()                       // nos da unos segundos para trabajar
                appScope.launch {
                    try {
                        socket.enviar(MensajeCliente.RespuestaDomiciliario(pedidoId, texto))
                    } finally {
                        gestor.cancel(pedidoId)
                        pendiente.finish()
                    }
                }
            }
            "LEIDO" -> gestor.cancel(pedidoId)
        }
    }
}
```

```xml
<receiver android:name=".notificaciones.RespuestaDomicilioReceiver" android:exported="false" />
```

- `goAsync()` permite terminar trabajo corto (un envío) después de `onReceive`. Para trabajo largo, usa WorkManager ([Alarmas y segundo plano](29-alarmas-segundo-plano.md)).
- `MensajeCliente.RespuestaDomiciliario` es un mensaje nuevo que añades a la `sealed interface` de [WebSockets](62-websockets.md).
- `@AppScope` es un `CoroutineScope` que proporcionas con Hilt (`CoroutineScope(SupervisorJob() + Dispatchers.Default)` como `@Singleton`).

---

## 4. Car App Library (vistazo)

Para **navegación, puntos de interés, IoT y clima**, Google tiene la **Car App Library**: construyes pantallas con **plantillas** (`ListTemplate`, `GridTemplate`, `PaneTemplate`, `MapWithContentTemplate`…) y el carro las dibuja.

```toml
[versions]
carApp = "1.7.0"     # estable; 1.8.0 está en RC y 1.9.0 en alpha

[libraries]
androidx-car-app = { group = "androidx.car.app", name = "app", version.ref = "carApp" }
androidx-car-app-projected = { group = "androidx.car.app", name = "app-projected", version.ref = "carApp" }
androidx-car-app-testing = { group = "androidx.car.app", name = "app-testing", version.ref = "carApp" }
```

Las piezas:

```kotlin
class ParqueaderosCarService : CarAppService() {
    override fun createHostValidator(): HostValidator =
        if (BuildConfig.DEBUG) HostValidator.ALLOW_ALL_HOSTS_VALIDATOR
        else HostValidator.Builder(applicationContext)
            .addAllowedHosts(androidx.car.app.R.array.hosts_allowlist_sample)
            .build()

    override fun onCreateSession(): Session = object : Session() {
        override fun onCreateScreen(intent: Intent): Screen = ParqueaderosScreen(carContext)
    }
}

class ParqueaderosScreen(carContext: CarContext) : Screen(carContext) {
    override fun onGetTemplate(): Template {
        val lista = ItemList.Builder()
            .addItem(Row.Builder().setTitle("Parqueadero Calle 85").addText("A 200 m · 12 cupos").build())
            .addItem(Row.Builder().setTitle("Parqueadero Zona T").addText("A 450 m · 3 cupos").build())
            .build()
        return ListTemplate.Builder()
            .setSingleList(lista)
            .setHeader(Header.Builder().setTitle("Parqueaderos cerca").setStartHeaderAction(Action.APP_ICON).build())
            .build()
    }
}
```

```xml
<service
    android:name=".car.ParqueaderosCarService"
    android:exported="true">
    <intent-filter>
        <action android:name="androidx.car.app.CarAppService" />
        <category android:name="androidx.car.app.category.POI" />
    </intent-filter>
</service>

<meta-data android:name="androidx.car.app.minCarApiLevel" android:value="1" />
```

Y en `automotive_app_desc.xml`, `<uses name="template" />`.

Reglas importantes de las plantillas:

- Pocas filas (normalmente máximo 6 en la lista mientras se maneja).
- Pocos pasos: el sistema limita cuántas pantallas seguidas puedes apilar.
- Nada de texto largo ni de teclado mientras el carro se mueve.

> Aunque TatisNela no encaja en estas categorías, aprender las plantillas te sirve si algún día haces una app de parqueaderos, carga eléctrica o domótica. Las versiones nuevas (1.8 y 1.9) añaden plantillas para medios, secciones y pestañas.

---

## 5. Probar con el Desktop Head Unit (DHU)

El **DHU** es un "carro de mentiras" en tu computador.

1. En Android Studio: **SDK Manager → SDK Tools → Android Auto Desktop Head Unit Emulator**.
2. En el teléfono, abre la app **Android Auto** (en Ajustes → Dispositivos conectados → Android Auto). Toca varias veces la **versión** hasta activar el **modo desarrollador**.
3. En el menú de tres puntos, elige **Iniciar servidor de unidad principal** (*Start head unit server*).
4. Conecta el teléfono por USB y ejecuta:

```bash
adb forward tcp:5277 tcp:5277
cd $ANDROID_SDK_ROOT/extras/google/auto
./desktop-head-unit          # en Windows: desktop-head-unit.exe
```

En macOS o Linux, la primera vez: `chmod +x ./desktop-head-unit`. Las versiones 2.x también se conectan con `./desktop-head-unit --usb`.

Qué probar:

| Prueba | Qué debe pasar |
|---|---|
| Abrir Radio TatisNela | Pestañas Recetas, Postres y Favoritos |
| Tocar un episodio | Suena y aparece la pantalla de reproducción |
| Comando de voz en el DHU: `mic` y luego "pon el ajiaco" | `onAddMediaItems` recibe la búsqueda |
| Mandar un `pedidoListo(12, "Cra 15 # 85-20")` | El carro muestra el mensaje y ofrece leerlo |
| Responder | Llega la respuesta al `RespuestaDomicilioReceiver` |

> Para **Android Automotive OS** hay un emulador aparte en el Device Manager de Android Studio (perfiles "Automotive").

---

## 6. Publicar para el carro

1. Cumple las [pautas de calidad para carros](https://developer.android.com/docs/quality-guidelines/car-app-quality) (por ejemplo: la reproducción debe responder a la voz, nada de anuncios que distraigan, mensajes de error claros).
2. En **Play Console**, en **Configuración avanzada → Factores de forma**, añade **Android Auto** y acepta las condiciones.
3. Sube la versión. Google la revisa **también en el carro**; si rechazan algo, te dicen qué regla falló.

Más sobre publicar en [Publicar en Google Play](48-publicar-play.md).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Que mi app de audio salga en el carro | `MediaLibraryService` + `MediaLibrarySession` |
| Mostrar la raíz | `onGetLibraryRoot` → `LibraryResult.ofItem(raiz, params)` |
| Mostrar una carpeta | `onGetChildren` → `LibraryResult.ofItemList(…)` |
| Carpeta o episodio | `setIsBrowsable(true)` / `setIsPlayable(true)` |
| Cuadrícula o lista | `MediaConstants.EXTRAS_KEY_CONTENT_STYLE_*` en los extras de la raíz |
| Reproducir por voz | `onAddMediaItems` con `requestMetadata.searchQuery` |
| Buscar | `onSearch` + `notifySearchResultChanged` + `onGetSearchResult` |
| Retomar sin abrir la app | `onPlaybackResumption` |
| Declarar la app para el carro | `com.google.android.gms.car.application` + `automotive_app_desc.xml` |
| Mensajes en el carro | `MessagingStyle` + responder (`SEMANTIC_ACTION_REPLY`, `RemoteInput`, `FLAG_MUTABLE`) + leído |
| Navegación, POI, IoT, clima | Car App Library (`CarAppService`, `Screen`, plantillas) |
| Probar | Desktop Head Unit + `adb forward tcp:5277 tcp:5277` |

---

## Errores comunes

- **No aparece en el carro**: falta el `meta-data` `com.google.android.gms.car.application`, el `automotive_app_desc.xml` o la acción `android.media.browse.MediaBrowserService`.
- **La lista sale vacía**: `onGetChildren` devuelve `null` o un error para la raíz. Revisa que el `mediaId` de la raíz coincida.
- **Al tocar un episodio no suena**: no implementaste `onAddMediaItems`, y el carro solo manda el `mediaId`.
- **"Ok Google, pon…" no hace nada**: no manejas `requestMetadata.searchQuery`. Si no encuentras nada, reproduce algo razonable en vez de fallar.
- **El mensaje no aparece en el carro**: falta la acción de marcar leído, la de responder no tiene `SEMANTIC_ACTION_REPLY`, o el `PendingIntent` no es `FLAG_MUTABLE`.
- **Manejar la respuesta en una Activity**: Android Auto puede bloquear la app. Usa un `BroadcastReceiver` o un servicio.
- **Árboles muy profundos** o listas enormes: el carro los corta y la revisión de Play lo rechaza por distracción.
- **Probar solo en el teléfono**: muchas cosas (pestañas, voz, portadas) solo se ven en el DHU.
- **Usar `ALLOW_ALL_HOSTS_VALIDATOR` en release** (Car App Library): cualquiera podría conectarse. Úsalo solo en debug.

---

## Ejercicios

1. **Biblioteca.** Añade una categoría "Bebidas" con dos episodios y comprueba en el DHU que aparece como pestaña.
2. **Favoritos.** Haz que el botón "Favorito" del tema anterior actualice la carpeta Favoritos y llama a `session.notifyChildrenChanged(…)` para que el carro la refresque.
3. **Voz.** Prueba con el DHU: "pon postres en Radio TatisNela" y haz que reproduzca toda la categoría Postres.
4. **Retomar.** Guarda en DataStore el último episodio y la posición, y úsalos en `onPlaybackResumption`.
5. **Mensajes.** Cuando el domiciliario responda "voy", cambia el estado del pedido a `EN_CAMINO` y avisa a la cocina por WebSocket.
6. **Car App Library.** Haz una pantalla de prueba con `PaneTemplate` que muestre el resumen de un pedido con dos botones ("Recogido", "Llamar").

---

## Fuentes

- [Extender tu app de medios a Android para carros](https://developer.android.com/media/implement/surfaces/cars)
- [Apps de medios para carros: visión general](https://developer.android.com/training/cars/media)
- [Configurar el manifiesto](https://developer.android.com/training/cars/media/configure-manifest)
- [Estilos de contenido](https://developer.android.com/training/cars/media/create-media-browser/content-styles)
- [Acciones de voz](https://developer.android.com/training/cars/media/voice-actions)
- [Servir contenido con MediaLibraryService](https://developer.android.com/media/media3/session/serve-content)
- [Mensajes en Android Auto](https://developer.android.com/training/cars/communication/notification-messaging)
- [Car App Library](https://developer.android.com/training/cars/apps)
- [Notas de versión de Car App](https://developer.android.com/jetpack/androidx/releases/car-app)
- [Probar con el Desktop Head Unit](https://developer.android.com/training/cars/testing/dhu)
- [Calidad de apps para carros](https://developer.android.com/docs/quality-guidelines/car-app-quality)
