# Android TV 5: integración con la tele y publicación

> Una buena app de TV no vive solo dentro de sí misma: su contenido aparece en el **inicio del televisor** ("Seguir viendo"), se abre desde allí en el punto exacto, se controla con la **voz**, deja **iniciar sesión** sin teclear contraseñas con el mando y cumple las **normas de calidad** que Google revisa antes de aceptarla en Play.
> Vemos el **Engage SDK** para la fila "Seguir viendo" de Google TV, los **canales** del Android TV clásico, abrir la app desde el inicio con un **deep link**, **iniciar sesión con el móvil** (código QR), un uso especial: la **pantalla de cocina** del restaurante, la **lista de calidad de TV** y cómo **publicar** la app de TV en Play.
> Al final, **TatisNela TV lista para publicar**: publica su "Seguir viendo", abre la receta exacta desde el inicio y cumple la lista de calidad.

| Pieza | Dependencia | Versión |
|---|---|---|
| "Seguir viendo" en Google TV | `com.google.android.engage:engage-tv` | 1.1.0 |
| Publicar en segundo plano | `androidx.work:work-runtime-ktx` | 2.12.0 |
| Código QR (opcional) | `com.google.zxing:core` | 3.5.x |

Antes, los temas [1](49-tv-fundamentos.md) a [4](52-tv-reproduccion.md) de TV.

---

## 1. El inicio del televisor

| Sistema | Qué muestra de tu app | Cómo se integra |
|---|---|---|
| **Google TV** | Fila **"Seguir viendo"** (con todas las apps mezcladas) y recomendaciones | **Engage SDK** |
| **Android TV** clásico | **Canales**: una fila propia de tu app, y la fila "Play Next" | `androidx.tvprovider` (API `TvContractCompat`) |

> La mayoría de teles nuevas usan Google TV. Si solo vas a hacer uno, empieza por el **Engage SDK**.

---

## 2. "Seguir viendo" con el Engage SDK

### 2.1 La idea

Tu app le dice al sistema **qué está viendo el usuario a medias**. Google TV lo muestra en su fila "Seguir viendo", junto a Netflix o YouTube. Al pulsarlo, abre **tu app** en ese vídeo y en ese minuto.

```
Tu app ──[publica lista de "a medias"]──► Engage ──► Fila "Seguir viendo" de Google TV
                                                     │ el usuario pulsa
Tu app ◄──────────[deep link tatisnela://reproducir/1]┘
```

### 2.2 Preparar

```kotlin
// tv/build.gradle.kts
implementation("com.google.android.engage:engage-tv:1.1.0")
```

```xml
<!-- tv/src/main/AndroidManifest.xml -->
<uses-permission android:name="com.android.providers.tv.permission.WRITE_EPG_DATA" />

<application ...>
    <!-- Solo en la versión que publicas (no en pruebas con la app de verificación) -->
    <meta-data
        android:name="com.google.android.engage.service.ENV"
        android:value="PRODUCTION" />
</application>
```

> Para que tu contenido aparezca de verdad en Google TV, tu app tiene que estar **aprobada** en el programa de integración de Google TV. Mientras tanto, Google ofrece una **app de verificación** para comprobar que publicas bien. Mira la guía oficial del Engage SDK.

### 2.3 Comprobar que el servicio existe

```kotlin
val cliente = AppEngagePublishClient(context)

suspend fun engageDisponible(): Boolean {
    val req = ServiceAvailabilityRequest.Builder()
        .addIntendedClusterType(ClusterType.TYPE_CONTINUATION)
        .build()
    return runCatching { cliente.isServiceAvailable(req).await()[ClusterType.TYPE_CONTINUATION] == true }
        .getOrDefault(false)
}
```

### 2.4 Crear los elementos

Cada receta a medias es un `VideoClipEntity` (para clips) o `MovieEntity` (para películas). Para TatisNela, clips:

```kotlin
fun Progreso.aEntidad(receta: Receta): VideoClipEntity {
    val uri = Uri.parse("tatisnela://reproducir/${receta.id}")
    return VideoClipEntity.Builder()
        .setWatchNextType(WatchNextType.TYPE_CONTINUE)
        .setName(receta.titulo)
        .addPlatformSpecificPlaybackUri(PlatformSpecificUri(uri, PlatformType.TYPE_ANDROID_TV))
        .addPlatformSpecificPlaybackUri(PlatformSpecificUri(uri, PlatformType.TYPE_ANDROID_MOBILE))
        .addPosterImage(
            Image.Builder()
                .setImageUri(Uri.parse(receta.fondoUrl))
                .setImageWidthInPixel(1280)
                .setImageHeightInPixel(720)
                .build()
        )
        .setLastEngagementTimeMillis(actualizado)
        .setDurationMillis(duracionMs)
        .setLastPlayBackPositionTimeMillis(posicionMs)
        .setCallToActionText("Continuar")
        .build()
}
```

| Campo | Regla |
|---|---|
| `WatchNextType.TYPE_CONTINUE` | Es algo **a medias** |
| URIs de TV **y** de móvil | Las dos son obligatorias (aunque sean iguales) |
| Imagen | **16:9**, al menos **200 px** de alto |
| Posición y duración | En milisegundos |

> Los nombres de los métodos para clips (`addPlatformSpecificPlaybackUri`, `addPosterImage`) siguen el mismo patrón que `MovieEntity` en la guía oficial. Si tu versión del SDK los nombra distinto, el autocompletado te lo dirá.

### 2.5 Publicar la lista completa

```kotlin
suspend fun publicarSeguirViendo(cuenta: AccountProfile, elementos: List<VideoClipEntity>) {
    val cluster = ContinuationCluster.Builder()
        .setAccountProfile(cuenta)
        .apply { elementos.take(10).forEach { addEntity(it) } }
        .setSyncAcrossDevices(true)
        .build()

    cliente.publishContinuationCluster(
        PublishContinuationClusterRequest.Builder()
            .setContinuationCluster(cluster)
            .build()
    ).await()
}
```

| Regla del Engage SDK | Por qué |
|---|---|
| Cada publicación **sustituye** la lista entera | Manda siempre todos los elementos (hasta 10) |
| Es atómica | Si falla, se queda la lista anterior |
| No hagas "borrar y luego publicar" | Publicar ya reemplaza |
| Solo perfiles **adultos** | No publiques el historial de perfiles infantiles |
| Al **cerrar sesión**, borra | `deleteClusters` con `DELETE_REASON_USER_LOG_OUT` |

```kotlin
val cuenta = AccountProfile.Builder()
    .setAccountId(usuarioId)                // necesario para sincronizar entre dispositivos
    .setLocale(Locale.getDefault().toLanguageTag())
    .build()
```

### 2.6 Cuándo publicar

| Momento | |
|---|---|
| Al **pausar** o **salir** del reproductor | Sí |
| Al **iniciar sesión** o **cambiar de perfil** | Sí |
| Al volver al inicio de tu app | Sí |
| Cada pocos segundos mientras reproduce | **No** |

Hazlo con [WorkManager](29-alarmas-segundo-plano.md) para que se publique aunque la app se cierre:

```kotlin
@HiltWorker
class PublicarEngageWorker @AssistedInject constructor(
    @Assisted ctx: Context,
    @Assisted params: WorkerParameters,
    private val progreso: ProgresoRepository,
    private val recetas: RecetasRepository,
    private val sesion: SesionTv,
) : CoroutineWorker(ctx, params) {

    override suspend fun doWork(): Result {
        val cliente = AppEngagePublishClient(applicationContext)
        val usuario = sesion.usuarioId() ?: return Result.success()
        val enCurso = progreso.observarEnCurso().first().filterNot { it.terminado }
        val entidades = enCurso.mapNotNull { p -> recetas.porId(p.recetaId)?.let { p.aEntidad(it) } }
        return runCatching { publicarSeguirViendo(cuentaDe(usuario), entidades) }
            .fold({ Result.success() }, { Result.retry() })
    }
}

fun programarPublicacion(context: Context) {
    WorkManager.getInstance(context).enqueueUniqueWork(
        "engage-seguir-viendo",
        ExistingWorkPolicy.REPLACE,
        OneTimeWorkRequestBuilder<PublicarEngageWorker>()
            .setConstraints(Constraints(requiredNetworkType = NetworkType.CONNECTED))
            .build()
    )
}
```

Llama a `programarPublicacion(context)` en el `ON_STOP` del reproductor del [tema 4](52-tv-reproduccion.md).

---

## 3. Android TV clásico: canales y "Play Next"

En teles sin Google TV, cada app puede tener **su propia fila** (canal) en el inicio, y añadir elementos a la fila del sistema **"Play Next"**. Se hace con la librería `androidx.tvprovider:tvprovider` y las clases `PreviewChannelHelper`, `PreviewProgram` y `WatchNextProgram`.

| Clase | Para |
|---|---|
| `PreviewChannel` | Tu fila en el inicio (logo, nombre, deep link) |
| `PreviewProgram` | Un elemento de tu fila |
| `WatchNextProgram` | Un elemento en la fila "Play Next" del sistema |

> Es la API "antigua" y Google TV la ignora. Inclúyela solo si tus usuarios usan teles con el Android TV clásico (hoteles, operadores, algunas marcas). Para la mayoría, el Engage SDK basta.

---

## 4. Abrir la app desde el inicio

El elemento de "Seguir viendo" abre `tatisnela://reproducir/1`. Es un [deep link](42-deep-links.md) normal:

```xml
<activity android:name=".TvActivity" android:launchMode="singleTask" ...>
    <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LEANBACK_LAUNCHER" />
    </intent-filter>
    <intent-filter>
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="tatisnela" />
    </intent-filter>
</activity>
```

Y un traductor de enlaces de TV, como el del móvil:

```kotlin
object DeepLinksTv {
    fun aRutas(uri: Uri?): List<RutaTv>? {
        if (uri?.scheme != "tatisnela") return null
        val id = uri.pathSegments.firstOrNull()?.toIntOrNull()
        return when (uri.host) {
            "receta" -> id?.let { listOf(InicioTv, DetalleTv(it)) }
            "reproducir" -> id?.let { listOf(InicioTv, DetalleTv(it), ReproductorTv(it)) }
            else -> listOf(InicioTv)
        }
    }
}
```

> Así, al pulsar **Atrás** desde el reproductor abierto desde el inicio, el usuario llega al **detalle** y luego al **inicio** de tu app: la navegación tiene sentido aunque no haya entrado por la puerta principal.

---

## 5. Voz y Asistente de Google

| Qué | Cómo | Esfuerzo |
|---|---|---|
| "Ok Google, **pausa**", "**adelanta** 30 segundos" | Ya funciona con la `MediaSession` del [tema 4](52-tv-reproduccion.md) | Ninguno |
| Buscar **dentro** de tu app con el micrófono | `RecognizerIntent` del [tema 3](51-tv-pantallas.md) | Bajo |
| "Ok Google, pon **la receta de ajiaco** en TatisNela" (desde fuera de la app) | Integración de catálogo con Google TV (programa de socios) | Alto |

Para la tercera, tu contenido debe estar en el catálogo de Google TV (un *feed* de contenido). Es un proceso con Google, pensado para servicios de streaming grandes.

---

## 6. Iniciar sesión en la tele

Escribir un correo y una contraseña con el mando es una tortura. Las opciones, de mejor a peor:

| Opción | Cómo se ve |
|---|---|
| **Iniciar sesión con el móvil** (código QR o código corto) | La tele muestra un QR y un código `ABCD-1234`; el usuario los abre en su móvil, donde ya tiene sesión, y aprueba |
| **Credenciales compartidas** | Si el usuario tiene la misma cuenta de Google en la tele, Credential Manager (ver [Inicio de sesión](44-inicio-sesion.md)) puede ofrecer sus credenciales guardadas |
| Teclado en pantalla | Último recurso |

### 6.1 El flujo del código (OAuth "device flow")

```
Tele                         Tu servidor                    Móvil del usuario
 │ pedir código ───────────────►│                                │
 │◄──── código ABCD-1234 + URL ─│                                │
 │ muestra QR y código          │                                │
 │                              │◄──── abre tatisnela.com/tv ────│ (ya tiene sesión)
 │                              │◄──── escribe ABCD-1234, aprueba│
 │ pregunta cada 5 s ──────────►│                                │
 │◄──────────────── token ──────│                                │
```

En la tele, el ViewModel pregunta periódicamente hasta que el usuario aprueba o caduca:

```kotlin
@HiltViewModel
class LoginTvViewModel @Inject constructor(private val api: AuthTvApi, private val sesion: SesionTv) : ViewModel() {

    data class Estado(val codigo: String? = null, val url: String? = null, val caducado: Boolean = false)
    private val _estado = MutableStateFlow(Estado())
    val estado = _estado.asStateFlow()

    init { empezar() }

    fun empezar() = viewModelScope.launch {
        val r = api.pedirCodigo()                         // { codigo, url, intervalo, expiraEn }
        _estado.value = Estado(codigo = r.codigo, url = "${r.url}?code=${r.codigo}")
        val limite = SystemClock.elapsedRealtime() + r.expiraEn * 1000
        while (SystemClock.elapsedRealtime() < limite) {
            delay(r.intervalo * 1000L)
            val token = api.consultar(r.codigoDispositivo).token
            if (token != null) { sesion.guardar(token); return@launch }
        }
        _estado.update { it.copy(caducado = true) }
    }
}
```

Y el QR, con ZXing, dibujado en un `Canvas` o convertido en `ImageBitmap`:

```kotlin
fun qr(texto: String, tamano: Int = 512): ImageBitmap {
    val matriz = QRCodeWriter().encode(texto, BarcodeFormat.QR_CODE, tamano, tamano)
    val bmp = Bitmap.createBitmap(tamano, tamano, Bitmap.Config.RGB_565)
    for (x in 0 until tamano) for (y in 0 until tamano)
        bmp.setPixel(x, y, if (matriz[x, y]) android.graphics.Color.BLACK else android.graphics.Color.WHITE)
    return bmp.asImageBitmap()
}
```

> Si usas [Firebase Auth](46-firebase.md), no trae el "device flow" hecho: necesitas una pequeña Cloud Function que genere códigos y entregue un *custom token* cuando el móvil apruebe.

---

## 7. Un uso distinto: la pantalla de cocina

La tele no es solo para vídeos. En el restaurante, una tele en la cocina puede mostrar los **pedidos en tiempo real** (el `CocinaViewModel` de [Firebase](46-firebase.md) sirve tal cual):

| Diferencia con una app de vídeo | Cómo |
|---|---|
| Siempre encendida | `keepScreenOn = true` mientras la pantalla está visible |
| Nadie la toca | No hace falta foco salvo para un botón "Marcar listo" |
| Arranca sola al encender la tele | Un `BroadcastReceiver` de `BOOT_COMPLETED` que abra la app (algunas teles lo limitan) |
| Letra muy grande | Títulos de 40-60 sp; legible desde los fogones |
| Sonido al llegar un pedido | `ToneGenerator` o un `MediaPlayer` corto |

> Para pantallas "de kiosco" de verdad (que no se pueda salir de la app), Android tiene el **modo de tareas bloqueadas** (`startLockTask`) para dispositivos gestionados.

---

## 8. Calidad: la lista de Google para TV

Google revisa **a mano** las apps de TV antes de aceptarlas en la tele. Si no cumples estos puntos, la rechaza (aunque esté publicada para móviles):

| Código | Requisito |
|---|---|
| TV-LM | Tiene una Activity con `LEANBACK_LAUNCHER` |
| TV-LB | Tiene **banner** de 320 × 180 px con el nombre de la app |
| TV-LG | Si es un juego, `android:isGame="true"` |
| TV-TS | **No** exige pantalla táctil (`touchscreen required="false"`) |
| TV-DP | Toda la app se puede usar **solo con la cruceta** (sin ratón ni táctil) |
| TV-DB | El botón **Atrás** vuelve a la pantalla anterior y sale desde la principal |
| TV-LO | Funciona en **horizontal** |
| TV-TC | Los textos y controles son **legibles** desde lejos y caben en pantalla |
| TV-OV | Respeta los **márgenes seguros** (overscan) |
| TV-PP | Si reproduce vídeo, **pausa** al salir y al pulsar Inicio |
| TV-AU | Sin sonido inesperado al volver al inicio |
| TV-AD | Los anuncios se pueden cerrar con la cruceta |
| TV-WB | No abre un **navegador web** (las teles no suelen tenerlo) |
| TV-IA | Las compras dentro de la app usan **Google Play Billing** |

> **TV-WB es una trampa común**: un enlace a "Política de privacidad" o "Ayuda" que abre el navegador. En la tele, muestra el texto dentro de la app o un **QR** que el usuario abra en el móvil.

---

## 9. Publicar la app de TV en Play

### 9.1 Un solo `applicationId` o dos

| | Mismo id que el móvil | Id distinto (`...tv`) |
|---|---|---|
| Ficha de Play | **Una** ficha con móvil y TV | Dos fichas |
| Valoraciones y compras | Compartidas | Separadas |
| Cómo se sube | **Dos AAB** con `versionCode` distintos en la misma app de Play Console | Cada app por separado |

Con el mismo id, usa rangos de `versionCode` para no chocar:

```kotlin
// app (móvil)
versionCode = 1_000_000 + 7     // 1000007
// tv
versionCode = 2_000_000 + 7     // 2000007
```

Play entrega a cada dispositivo el AAB **compatible** según el manifest (la tele recibe el que tiene `leanback` y no exige táctil).

### 9.2 Activar Android TV en Play Console

1. **Prueba y lanzamiento → Configuración avanzada → Formatos** → **Añadir formato → Android TV**.
2. Opcional: crea un **canal exclusivo de TV** ("Android TV only") para lanzar la versión de TV por separado.
3. Acepta que la app pase la **revisión de calidad de TV**.

### 9.3 Ficha para TV

| Recurso | Tamaño |
|---|---|
| **Banner de TV** (para la tienda) | 1280 × 720 px, JPG o PNG sin transparencia |
| **Capturas de TV** | Al menos 1, en 1920 × 1080 (o 3840 × 2160) |
| Vídeo | Opcional, YouTube |

> Haz las capturas en el emulador de TV 1080p: **Extended controls → Snapshot** o `adb exec-out screencap -p > captura.png`.

### 9.4 La revisión de TV

- Tarda más que la de móvil (días).
- Si falla, Play Console muestra los **códigos** de la sección 8 que incumples, normalmente con una captura.
- Mientras tanto, la versión de móvil sigue publicada sin problemas.

Todo lo demás (firma, R8, seguridad de los datos, canales de prueba) es igual que en [Publicar en Google Play](48-publicar-play.md).

---

## 10. Proyecto: TatisNela TV lista para publicar

### 10.1 Tareas

1. **Progreso en Room** (`ProgresoEntity`, DAO y `ProgresoRepository` del [tema 4](52-tv-reproduccion.md)).
2. **`PublicarEngageWorker`** que publica las recetas a medias; se programa al salir del reproductor y al iniciar sesión.
3. **Deep links** `tatisnela://receta/{id}` y `tatisnela://reproducir/{id}` con `DeepLinksTv`, leídos en `onCreate` y `onNewIntent`.
4. **Fila "Seguir viendo"** también **dentro** de tu app: primera fila del inicio, con una barra de progreso bajo cada tarjeta.
5. **Login con el móvil**: pantalla con QR y código (puedes simular el servidor con un fake que apruebe a los 15 s).
6. **Política de privacidad** dentro de la app (texto) en vez de un enlace web.
7. Revisar la **lista de calidad** de la sección 8 con el mando en el emulador.
8. Capturas 1920 × 1080 y banner de tienda 1280 × 720.
9. `versionCode` en el rango de TV y `./gradlew :tv:bundleRelease`.

### 10.2 Fila "Seguir viendo" dentro de la app

```kotlin
@Composable
fun TarjetaContinuar(receta: Receta, progreso: Progreso, onClick: () -> Unit) {
    Column(Modifier.width(240.dp)) {
        RecetaCard(receta, onClick = onClick, onEnfocada = { })
        LinearProgressIndicator(
            progress = { progreso.porcentaje },
            modifier = Modifier.fillMaxWidth().padding(top = 6.dp).height(4.dp),
        )
    }
}
```

`LinearProgressIndicator` es de `androidx.compose.material3` (tv-material no lo tiene) y no recibe foco, así que no molesta.

### 10.3 Probar "Seguir viendo"

1. Reproduce una receta 1 minuto y sal.
2. `adb logcat | grep -i engage` para ver que el worker publicó.
3. Con la **app de verificación** del Engage SDK, comprueba que el elemento aparece con su imagen y su progreso.
4. Desde el inicio (o con `adb shell am start -a android.intent.action.VIEW -d "tatisnela://reproducir/1"`), la app abre el reproductor en ese minuto.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Aparecer en "Seguir viendo" de Google TV | Engage SDK: `ContinuationCluster` + `publishContinuationCluster` |
| Publicar aunque se cierre la app | WorkManager (`OneTimeWorkRequest` único) |
| Borrar al cerrar sesión | `deleteClusters(DELETE_REASON_USER_LOG_OUT)` |
| Fila propia en Android TV clásico | `androidx.tvprovider` (canales y Play Next) |
| Abrir en el vídeo exacto | Deep link `tatisnela://reproducir/{id}` + pila completa |
| "Ok Google, pausa" | `MediaSession` |
| Iniciar sesión sin teclear | Código QR + "device flow" |
| Pasar la revisión de TV | Lista de calidad: cruceta, Atrás, banner, sin táctil, sin navegador |
| Publicar en la tele | Play Console → Formatos → Android TV |
| Mismo id que el móvil | Dos AAB con rangos de `versionCode` |

---

## Errores comunes

- **"Seguir viendo" no muestra nada**: la app no está aprobada en la integración de Google TV (usa la app de verificación), falta `WRITE_EPG_DATA`, la imagen mide menos de 200 px de alto, o no hay `AccountProfile`.
- **Se publica cada segundo**: el worker se lanza en cada actualización de posición. Publica solo al pausar o salir.
- **El deep link abre el inicio de la app y no la receta**: no lees `intent.data` en `onNewIntent` (la app ya estaba abierta).
- **Rechazo TV-DP**: alguna pantalla (un diálogo, un `WebView`, un formulario) no se puede usar con la cruceta.
- **Rechazo TV-WB**: un enlace abre el navegador.
- **Rechazo TV-TS**: una librería pide un permiso que implica una función obligatoria. Revisa el manifest final (**Merged Manifest** en Android Studio).
- **"El código de versión ya se ha usado"** al subir el AAB de TV: el mismo `versionCode` que el de móvil. Usa rangos.
- **La tele no recibe la actualización**: el AAB de TV tiene un `versionCode` menor que el de móvil y Play entrega el mayor compatible; revisa los rangos.

---

## Ejercicios

1. **Recomendaciones.** Además de "Seguir viendo", publica un `RecommendationCluster` con las 5 recetas más vistas.
2. **Pantalla de cocina.** Crea una variante del módulo de TV (o una sección) que muestre los pedidos de Firestore en tres columnas gigantes, con sonido al llegar uno nuevo.
3. **Login con QR.** Implementa el flujo completo con un servidor falso en el repositorio que apruebe el código a los 15 segundos.
4. **Política en QR.** En Ajustes, sustituye el enlace de privacidad por un QR a la página web y el texto completo en un `LazyColumn` enfocable.
5. **Auditoría.** Recorre toda la app solo con `adb shell input keyevent` (sin tocar el ratón) y anota cualquier pantalla donde te quedes "atrapado".

---

## Fuentes

- [Engage SDK para TV: primeros pasos](https://developer.android.com/guide/playcore/engage/tv/getting-started)
- [Integrar "Seguir viendo" en Android TV](https://developer.android.com/guide/playcore/engage/tv/continue-watching/client)
- [Preguntas frecuentes del Engage SDK](https://developer.android.com/guide/playcore/engage/faq)
- [Canales en la pantalla de inicio (Android TV)](https://developer.android.com/training/tv/discovery/recommendations-channel)
- [Deep links en TV](https://developer.android.com/training/tv/discovery/in-app-search)
- [Autenticación en TV](https://developer.android.com/training/tv/accessibility/sign-in)
- [Calidad de las apps de TV](https://developer.android.com/docs/quality-guidelines/tv-app-quality)
- [Distribuir apps para Android TV](https://developer.android.com/training/tv/publishing/distribute)
- [Recursos gráficos para TV en Play](https://support.google.com/googleplay/android-developer/answer/9866151)
- [OAuth 2.0 para dispositivos de entrada limitada](https://developers.google.com/identity/protocols/oauth2/limited-input-device)
