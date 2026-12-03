# Mapas y seguimiento de ubicación

> Cómo saber **dónde está** el teléfono y cómo **mostrarlo en un mapa**. Empezamos por la ubicación (una vez y en vivo), seguimos con Google Maps en Compose (marcadores, rutas, círculos, cámara) y terminamos con el **seguimiento del domiciliario**: grabar la ruta aunque la app esté en segundo plano, dibujarla en el mapa y calcular la distancia.
> Todo con MVVM, Hilt y `Flow`.

| Pieza | De dónde viene |
|---|---|
| `FusedLocationProviderClient`, `LocationRequest`, `Priority` | `com.google.android.gms:play-services-location` 21.3.0 |
| `GoogleMap`, `Marker`, `Polyline`... en Compose | `com.google.maps.android:maps-compose` 9.0.1 |
| Clave de la API escondida | Secrets Gradle Plugin 2.0.1 |
| `.await()` para tareas de Google Play | `kotlinx-coroutines-play-services` |
| Seguir con la app cerrada | Servicio en primer plano (ver [Alarmas y segundo plano](29-alarmas-segundo-plano.md)) |

---

## 1. La idea: ubicación y mapa son cosas distintas

| | Ubicación | Mapa |
|---|---|---|
| Qué es | Un par de números: latitud y longitud | Un dibujo del mundo donde pones cosas |
| Librería | `play-services-location` | `maps-compose` (Maps SDK) |
| Necesita clave de Google | No | **Sí** (API key) |
| Necesita permiso | Sí (`ACCESS_FINE_LOCATION` / `COARSE`) | No (solo para el punto azul de "mi ubicación") |

Puedes usar uno sin el otro: una app de deporte puede guardar tu ruta sin mostrar mapa, y una app de restaurantes puede mostrar un mapa sin saber dónde estás.

Coordenadas en Kotlin:

```kotlin
val restaurante = LatLng(4.6097, -74.0817)   // Bogotá: latitud, longitud
```

- **Latitud**: norte (+) / sur (−). Va de −90 a 90.
- **Longitud**: este (+) / oeste (−). Va de −180 a 180.

---

## 2. Dependencias

```toml
[versions]
playServicesLocation = "21.3.0"      # usa la que sugiera Android Studio
mapsCompose = "9.0.1"
secretsPlugin = "2.0.1"

[libraries]
play-services-location = { group = "com.google.android.gms", name = "play-services-location", version.ref = "playServicesLocation" }
maps-compose = { group = "com.google.maps.android", name = "maps-compose", version.ref = "mapsCompose" }
maps-compose-utils = { group = "com.google.maps.android", name = "maps-compose-utils", version.ref = "mapsCompose" }

[plugins]
secrets = { id = "com.google.android.libraries.mapsplatform.secrets-gradle-plugin", version.ref = "secretsPlugin" }
```

```kotlin
// app/build.gradle.kts
plugins {
    // ...
    alias(libs.plugins.secrets)
}

dependencies {
    implementation(libs.play.services.location)
    implementation(libs.maps.compose)
    implementation(libs.maps.compose.utils)        // agrupar marcadores (clustering), opcional
    implementation(libs.kotlinx.coroutines.play.services)
}
```

Y en el `build.gradle.kts` de la raíz: `alias(libs.plugins.secrets) apply false`.

---

## 3. Ubicación

### 3.1 Permisos

```xml
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
```

| Permiso | Precisión | Cuándo |
|---|---|---|
| `ACCESS_COARSE_LOCATION` | ~ 1-3 km (barrio) | El tiempo, restaurantes cerca |
| `ACCESS_FINE_LOCATION` | ~ 3-10 m (calle) | Navegación, seguimiento, domicilios |
| `ACCESS_BACKGROUND_LOCATION` | La que tengas, **con la app cerrada** | Geocercas, seguimiento sin servicio |

Desde Android 12 hay que pedir **las dos** (`FINE` y `COARSE`) y el usuario puede elegir "Aproximada". Tu app debe funcionar también con la aproximada (o explicar por qué necesita la exacta):

```kotlin
PedirPermisos(
    SolicitudPermiso(
        permisos = listOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION),
        titulo = "Ubicación",
        porQue = "Para mostrar tu posición y calcular la ruta del domicilio."
    )
) { MapaScreen() }
```

> El gestor `PedirPermisos` está en el tema de [Permisos](27-permisos.md). Concede `CONCEDIDO` solo si están **todos**; si quieres aceptar "solo aproximada", compruébalo con `checkSelfPermission(COARSE)` por separado.

### 3.2 El cliente de ubicación

Google Play Services trae el **Fused Location Provider**: mezcla GPS, Wi-Fi, red móvil y sensores para darte la mejor ubicación con el menor gasto de batería.

```kotlin
val cliente: FusedLocationProviderClient = LocationServices.getFusedLocationProviderClient(context)
```

### 3.3 Una sola vez

```kotlin
@SuppressLint("MissingPermission")   // ya comprobado
suspend fun ubicacionActual(cliente: FusedLocationProviderClient): Location? =
    cliente.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, CancellationTokenSource().token).await()
```

| Método | Qué devuelve |
|---|---|
| `getCurrentLocation(...)` | Una ubicación **nueva** (puede tardar unos segundos). La recomendada. |
| `lastLocation` | La **última conocida** (instantánea, pero puede ser vieja o `null`). |

| `Priority` | Precisión | Batería |
|---|---|---|
| `PRIORITY_HIGH_ACCURACY` | GPS, metros | Alta |
| `PRIORITY_BALANCED_POWER_ACCURACY` | ~100 m | Media |
| `PRIORITY_LOW_POWER` | ~10 km | Baja |
| `PRIORITY_PASSIVE` | Solo si otra app la pide | Ninguna |

### 3.4 En vivo, como `Flow`

`requestLocationUpdates` usa un callback. Con `callbackFlow` lo convertimos en un `Flow` que se **apaga solo** cuando nadie escucha:

```kotlin
@SuppressLint("MissingPermission")
fun FusedLocationProviderClient.ubicaciones(
    cadaMs: Long = 5_000,
    minMetros: Float = 10f
): Flow<Location> = callbackFlow {
    val peticion = LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, cadaMs)
        .setMinUpdateDistanceMeters(minMetros)     // no avisar si se movió menos de 10 m
        .setWaitForAccurateLocation(true)          // esperar al GPS al principio
        .build()

    val callback = object : LocationCallback() {
        override fun onLocationResult(resultado: LocationResult) {
            resultado.locations.forEach { trySend(it) }
        }
    }

    requestLocationUpdates(peticion, callback, Looper.getMainLooper())
        .addOnFailureListener { close(it) }

    awaitClose { removeLocationUpdates(callback) }
}
```

En el ViewModel:

```kotlin
val miPosicion: StateFlow<LatLng?> = cliente.ubicaciones()
    .map { LatLng(it.latitude, it.longitude) }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
```

Con `WhileSubscribed(5_000)`, al salir de la pantalla las actualizaciones se paran a los 5 segundos. Ahorro de batería gratis.

### 3.5 ¿Está activado el GPS?

El usuario puede tener la **ubicación del teléfono desactivada** aunque tu app tenga permiso. `SettingsClient` lo comprueba y, si hace falta, muestra el diálogo "¿Activar ubicación?":

```kotlin
@Composable
fun rememberActivarGps(onResultado: (Boolean) -> Unit): (LocationRequest) -> Unit {
    val context = LocalContext.current
    val lanzador = rememberLauncherForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) {
        onResultado(it.resultCode == Activity.RESULT_OK)
    }
    return { peticion ->
        LocationServices.getSettingsClient(context)
            .checkLocationSettings(LocationSettingsRequest.Builder().addLocationRequest(peticion).build())
            .addOnSuccessListener { onResultado(true) }
            .addOnFailureListener { e ->
                if (e is ResolvableApiException) {
                    lanzador.launch(IntentSenderRequest.Builder(e.resolution).build())
                } else onResultado(false)
            }
    }
}
```

### 3.6 De coordenadas a dirección (y al revés): `Geocoder`

```kotlin
suspend fun Context.direccionDe(lat: Double, lng: Double): String? = withContext(Dispatchers.IO) {
    if (!Geocoder.isPresent()) return@withContext null
    val geocoder = Geocoder(this@direccionDe, Locale("es", "CO"))
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
        suspendCancellableCoroutine { cont ->
            geocoder.getFromLocation(lat, lng, 1) { lista -> cont.resume(lista.firstOrNull()?.getAddressLine(0)) }
        }
    } else {
        @Suppress("DEPRECATION")
        geocoder.getFromLocation(lat, lng, 1)?.firstOrNull()?.getAddressLine(0)
    }
}
// "Cra. 7 #24-89, Bogotá, Colombia"
```

`getFromLocationName("Plaza de Bolívar, Bogotá", 1)` hace lo contrario. Necesita internet y no es perfecto; para búsquedas serias está la **Places API**.

---

## 4. La clave de Google Maps (API key)

Para que el mapa se dibuje, Google necesita saber **qué app** lo pide.

1. Entra en [console.cloud.google.com](https://console.cloud.google.com) → crea un proyecto (o usa el de Firebase).
2. **APIs y servicios → Biblioteca → Maps SDK for Android → Habilitar**. (Pide una cuenta de facturación, pero el uso del mapa en Android es gratuito.)
3. **Credenciales → Crear credenciales → Clave de API**.
4. **Restringe la clave**: *Aplicaciones de Android* → añade tu paquete (`com.example.tatisnelaexcercise`) y la **huella SHA-1**. Así nadie más puede usarla.

La SHA-1 de depuración la sacas con:

```bash
./gradlew signingReport
# o en Android Studio: Gradle → app → Tasks → android → signingReport
```

### Esconder la clave con el Secrets Gradle Plugin

**Nunca** escribas la clave en el código ni en el manifest directamente: acabaría en GitHub.

```properties
# secrets.properties  (en la raíz del proyecto, y en .gitignore)
MAPS_API_KEY=AIzaSy...tu_clave
```

```properties
# local.defaults.properties  (sí se sube: valor de relleno para que compile en otro ordenador)
MAPS_API_KEY=DEFAULT_API_KEY
```

```kotlin
// app/build.gradle.kts
secrets {
    propertiesFileName = "secrets.properties"
    defaultPropertiesFileName = "local.defaults.properties"
}
```

```xml
<!-- AndroidManifest.xml, dentro de <application> -->
<meta-data
    android:name="com.google.android.geo.API_KEY"
    android:value="${MAPS_API_KEY}" />
```

```gitignore
# .gitignore
secrets.properties
```

> Si el mapa sale **gris con el logo de Google**, el problema es la clave: no está habilitada la API, la SHA-1 no coincide o no está puesta. Mira el Logcat filtrando por `Google Maps`.

---

## 5. El mapa en Compose

### 5.1 Lo mínimo

```kotlin
@Composable
fun MapaBasico() {
    val bogota = LatLng(4.6097, -74.0817)
    val camara = rememberCameraPositionState {
        position = CameraPosition.fromLatLngZoom(bogota, 14f)
    }

    GoogleMap(
        modifier = Modifier.fillMaxSize(),
        cameraPositionState = camara
    ) {
        Marker(
            state = rememberUpdatedMarkerState(position = bogota),
            title = "TatisNela Cocina",
            snippet = "Abierto de 11 a 22"
        )
    }
}
```

| Zoom | Se ve |
|---|---|
| 1 | El mundo |
| 5 | Un continente |
| 10 | Una ciudad |
| 15 | Calles |
| 20 | Edificios |

### 5.2 Propiedades y controles

```kotlin
var tipo by remember { mutableStateOf(MapType.NORMAL) }

GoogleMap(
    cameraPositionState = camara,
    properties = MapProperties(
        mapType = tipo,                         // NORMAL, SATELLITE, HYBRID, TERRAIN
        isMyLocationEnabled = tengoPermiso,     // el punto azul (necesita permiso)
        isTrafficEnabled = false
    ),
    uiSettings = MapUiSettings(
        zoomControlsEnabled = false,
        myLocationButtonEnabled = true,
        compassEnabled = true
    ),
    onMapClick = { latLng -> /* tocó el mapa */ },
    onMapLongClick = { latLng -> /* mantuvo pulsado */ }
)
```

> `isMyLocationEnabled = true` **sin permiso** hace que la app se caiga con `SecurityException`. Pásale el estado del permiso.

### 5.3 Marcadores

```kotlin
GoogleMap(cameraPositionState = camara) {
    pedidos.forEach { p ->
        Marker(
            state = rememberUpdatedMarkerState(position = p.posicion),
            title = p.cliente,
            snippet = p.direccion,
            icon = BitmapDescriptorFactory.defaultMarker(
                if (p.entregado) BitmapDescriptorFactory.HUE_GREEN else BitmapDescriptorFactory.HUE_ORANGE
            ),
            onClick = { onPedidoTocado(p); false }     // false = también mostrar la ventanita
        )
    }

    // Un marcador con tu propio composable
    MarkerComposable(state = rememberUpdatedMarkerState(posicionMoto)) {
        Box(Modifier.size(40.dp).background(Color(0xFF3DDC84), CircleShape), contentAlignment = Alignment.Center) {
            Text("🛵", fontSize = 20.sp)
        }
    }
}
```

| Marcador | Para |
|---|---|
| `Marker` | El pin normal (puedes cambiar color con `defaultMarker(HUE_...)` o poner una imagen) |
| `MarkerComposable` | Dibujar el marcador con Compose (se convierte en imagen) |
| `MarkerInfoWindow` | Pin con una ventanita personalizada |

`rememberUpdatedMarkerState(position)` crea el estado del marcador y lo **mueve** cuando cambia la posición. Si en cambio quieres que el usuario lo **arrastre** (`draggable = true`), usa `rememberMarkerState()` y lee `state.position`.

### 5.4 Líneas, polígonos y círculos

```kotlin
GoogleMap(cameraPositionState = camara) {
    // La ruta recorrida
    Polyline(points = ruta, color = Color(0xFF1E88E5), width = 12f, jointType = JointType.ROUND)

    // La zona de reparto
    Polygon(
        points = zonaReparto,
        fillColor = Color(0x333DDC84),
        strokeColor = Color(0xFF3DDC84),
        strokeWidth = 4f
    )

    // 2 km alrededor del restaurante
    Circle(
        center = restaurante,
        radius = 2_000.0,                   // metros
        fillColor = Color(0x22E53935),
        strokeColor = Color(0xFFE53935)
    )
}
```

### 5.5 Mover la cámara

```kotlin
val scope = rememberCoroutineScope()

// Ir a un punto con animación
scope.launch {
    camara.animate(CameraUpdateFactory.newLatLngZoom(destino, 16f), durationMs = 800)
}

// Que se vean todos los puntos de la ruta
val limites = LatLngBounds.builder().apply { ruta.forEach(::include) }.build()
scope.launch { camara.animate(CameraUpdateFactory.newLatLngBounds(limites, 100 /* padding px */)) }

// Seguir al usuario mientras se mueve
LaunchedEffect(miPosicion) {
    miPosicion?.let { camara.animate(CameraUpdateFactory.newLatLng(it)) }
}
```

Para saber si el **usuario** está moviendo el mapa (y no seguirlo mientras tanto): `camara.isMoving` y `camara.cameraMoveStartedReason == CameraMoveStartedReason.GESTURE`.

### 5.6 Muchos marcadores: agrupar

Con cientos de pines, el mapa se vuelve lento e ilegible. `maps-compose-utils` los agrupa por cercanía:

```kotlin
data class PuntoPedido(val pedido: Pedido) : ClusterItem {
    override fun getPosition() = pedido.posicion
    override fun getTitle() = pedido.cliente
    override fun getSnippet() = pedido.direccion
    override fun getZIndex() = 0f
}

GoogleMap(cameraPositionState = camara) {
    Clustering(items = pedidos.map(::PuntoPedido))
}
```

---

## 6. Distancias

```kotlin
// Entre dos puntos, en metros
val resultado = FloatArray(1)
Location.distanceBetween(a.latitude, a.longitude, b.latitude, b.longitude, resultado)
val metros = resultado[0]

// O con objetos Location
val metros2 = locA.distanceTo(locB)

// Largo total de una ruta
fun List<LatLng>.longitudMetros(): Double =
    zipWithNext().sumOf { (a, b) ->
        val r = FloatArray(1)
        Location.distanceBetween(a.latitude, a.longitude, b.latitude, b.longitude, r)
        r[0].toDouble()
    }
```

---

## 7. Seguir la ubicación con la app en segundo plano

Cuando el usuario sale de tu app, Android **deja de darte ubicaciones** al poco rato (o te da muy pocas). Hay dos caminos:

| Camino | Cuándo | Qué necesitas |
|---|---|---|
| **Servicio en primer plano** tipo `location` | El usuario **empezó** algo y sabe que está pasando: una carrera, un reparto | `FOREGROUND_SERVICE` + `FOREGROUND_SERVICE_LOCATION` + permiso de ubicación normal |
| **Ubicación en segundo plano** | Geocercas, avisar al llegar a un sitio, sin que el usuario haga nada | `ACCESS_BACKGROUND_LOCATION` (Google Play lo revisa con lupa) |

**Para seguir una ruta, usa el servicio.** No necesitas `ACCESS_BACKGROUND_LOCATION`, porque mientras el servicio está en primer plano, tu app cuenta como "en uso".

```xml
<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_LOCATION" />
<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

<service
    android:name=".seguimiento.SeguimientoService"
    android:exported="false"
    android:foregroundServiceType="location" />
```

> El servicio se debe arrancar **mientras la app está visible** (al pulsar "Empezar reparto"). Desde segundo plano no se puede.

### Si de verdad necesitas `ACCESS_BACKGROUND_LOCATION`

Se pide **después** de tener la ubicación normal, en un paso aparte. En Android 11+ no sale un diálogo: Android abre Ajustes para que el usuario elija **"Permitir todo el tiempo"**. Explícale antes por qué.

---

## 8. Proyecto: seguimiento del domiciliario (MVVM + Hilt)

Lo que hace:

- El mapa muestra el **restaurante**, los **pedidos** a entregar y **tu posición**.
- **Empezar reparto** arranca un servicio en primer plano que va guardando la ruta, aunque el domiciliario bloquee el teléfono.
- La ruta se dibuja en azul, con **distancia** y **tiempo** en una tarjeta.
- Tocar un pedido muestra su dirección y un botón **Cómo llegar** (abre Google Maps).
- **Terminar** para el servicio y encuadra toda la ruta.

```
data/ubicacion/
├── UbicacionRepository.kt
└── RutaRepository.kt
seguimiento/
└── SeguimientoService.kt
presentation/mapa/
├── MapaUiState.kt
├── MapaViewModel.kt
└── MapaScreen.kt
```

### `data/ubicacion/UbicacionRepository.kt`

```kotlin
@Singleton
class UbicacionRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val cliente = LocationServices.getFusedLocationProviderClient(context)

    fun tienePermiso(): Boolean =
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED ||
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED

    fun enVivo(cadaMs: Long = 4_000, minMetros: Float = 8f): Flow<Location> =
        if (tienePermiso()) cliente.ubicaciones(cadaMs, minMetros) else emptyFlow()

    @SuppressLint("MissingPermission")
    suspend fun actual(): LatLng? =
        if (!tienePermiso()) null
        else cliente.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null).await()
            ?.let { LatLng(it.latitude, it.longitude) }
}
```

### `data/ubicacion/RutaRepository.kt`

Comparte la ruta entre el **servicio** (que escribe) y el **ViewModel** (que lee). Como es `@Singleton`, los dos ven el mismo objeto mientras el proceso vive. (Para que sobreviva a que Android mate la app, guárdala en [Room](05-room.md)).

```kotlin
data class Ruta(
    val puntos: List<LatLng> = emptyList(),
    val inicio: Long? = null,
    val activa: Boolean = false
) {
    val metros: Double get() = puntos.longitudMetros()
}

@Singleton
class RutaRepository @Inject constructor() {
    private val _ruta = MutableStateFlow(Ruta())
    val ruta: StateFlow<Ruta> = _ruta.asStateFlow()

    fun empezar() { _ruta.value = Ruta(inicio = System.currentTimeMillis(), activa = true) }

    fun agregar(p: LatLng) = _ruta.update { r ->
        if (!r.activa) r else r.copy(puntos = r.puntos + p)
    }

    fun terminar() = _ruta.update { it.copy(activa = false) }
}
```

### `seguimiento/SeguimientoService.kt`

```kotlin
@AndroidEntryPoint
class SeguimientoService : Service() {

    @Inject lateinit var ubicacion: UbicacionRepository
    @Inject lateinit var rutas: RutaRepository

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var seguimiento: Job? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACCION_PARAR) {
            detener()
            return START_NOT_STICKY
        }

        ServiceCompat.startForeground(
            this, ID, notificacion("Empezando…"),
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION else 0
        )

        if (seguimiento == null) {
            rutas.empezar()
            seguimiento = scope.launch {
                ubicacion.enVivo().collect { loc ->
                    rutas.agregar(LatLng(loc.latitude, loc.longitude))
                    val km = rutas.ruta.value.metros / 1000
                    actualizar("Recorrido: %.2f km".format(km))
                }
            }
        }
        return START_STICKY
    }

    private fun notificacion(texto: String): Notification {
        val parar = PendingIntent.getService(
            this, 0, Intent(this, SeguimientoService::class.java).setAction(ACCION_PARAR),
            PendingIntent.FLAG_IMMUTABLE
        )
        val abrir = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CANAL)
            .setSmallIcon(R.drawable.ic_moto)
            .setContentTitle("Reparto en curso")
            .setContentText(texto)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(abrir)
            .addAction(0, "Terminar", parar)
            .build()
    }

    @SuppressLint("MissingPermission")
    private fun actualizar(texto: String) {
        val nm = NotificationManagerCompat.from(this)
        if (nm.areNotificationsEnabled()) nm.notify(ID, notificacion(texto))
    }

    private fun detener() {
        seguimiento?.cancel(); seguimiento = null
        rutas.terminar()
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() { scope.cancel(); super.onDestroy() }

    companion object {
        const val ID = 21
        const val CANAL = "reparto"
        const val ACCION_PARAR = "parar"

        fun empezar(context: Context) =
            ContextCompat.startForegroundService(context, Intent(context, SeguimientoService::class.java))

        fun parar(context: Context) =
            context.startService(Intent(context, SeguimientoService::class.java).setAction(ACCION_PARAR))
    }
}
```

(Crea el canal `"reparto"` con importancia `LOW` en tu `Application`, como en [Notificaciones](31-notificaciones-push-fcm.md).)

### `presentation/mapa/MapaUiState.kt`

```kotlin
data class Pedido(val id: Int, val cliente: String, val direccion: String, val posicion: LatLng, val entregado: Boolean = false)

data class MapaUiState(
    val restaurante: LatLng = LatLng(4.6097, -74.0817),
    val pedidos: List<Pedido> = emptyList(),
    val miPosicion: LatLng? = null,
    val ruta: Ruta = Ruta(),
    val seleccionado: Pedido? = null,
    val seguirme: Boolean = true
) {
    val distanciaTexto: String get() = "%.2f km".format(ruta.metros / 1000)
    fun tiempoTexto(ahora: Long): String {
        val s = ((ahora - (ruta.inicio ?: ahora)) / 1000).coerceAtLeast(0)
        return "%d:%02d".format(s / 60, s % 60)
    }
}
```

### `presentation/mapa/MapaViewModel.kt`

```kotlin
@HiltViewModel
class MapaViewModel @Inject constructor(
    private val ubicacion: UbicacionRepository,
    private val rutas: RutaRepository,
    // private val pedidosRepo: PedidosRepository,
) : ViewModel() {

    private val local = MutableStateFlow(
        MapaUiState(
            pedidos = listOf(           // en la app real vienen de Room/Retrofit
                Pedido(1, "Tatiana", "Cra. 7 #45-10", LatLng(4.6320, -74.0660)),
                Pedido(2, "Nela", "Cl. 26 #13-19", LatLng(4.6135, -74.0705)),
                Pedido(3, "Santiago", "Av. Jiménez #4-49", LatLng(4.6018, -74.0700))
            )
        )
    )

    private val posicion: Flow<LatLng?> = ubicacion.enVivo(cadaMs = 3_000, minMetros = 5f)
        .map<Location, LatLng?> { LatLng(it.latitude, it.longitude) }
        .onStart {
            emit(null)                          // para que combine emita ya, sin esperar al GPS
            ubicacion.actual()?.let { emit(it) }
        }

    val ui: StateFlow<MapaUiState> =
        combine(local, posicion, rutas.ruta) { s, p, r ->
            s.copy(miPosicion = p ?: s.miPosicion, ruta = r)
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), local.value)

    fun seleccionar(p: Pedido?) = local.update { it.copy(seleccionado = p) }
    fun seguirme(si: Boolean) = local.update { it.copy(seguirme = si) }

    fun marcarEntregado(p: Pedido) = local.update { s ->
        s.copy(pedidos = s.pedidos.map { if (it.id == p.id) it.copy(entregado = true) else it }, seleccionado = null)
    }
}
```

> `combine` no emite hasta que **todos** los flows han emitido al menos una vez. Por eso la posición empieza con `onStart`: así el mapa se pinta aunque el GPS tarde.

### `presentation/mapa/MapaScreen.kt`

```kotlin
@Composable
fun MapaRoute() {
    PedirPermisos(
        SolicitudPermiso(
            listOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION),
            "Ubicación", "Para mostrar tu posición y guardar la ruta del reparto."
        )
    ) { MapaScreen() }
}

@Composable
fun MapaScreen(viewModel: MapaViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val camara = rememberCameraPositionState {
        position = CameraPosition.fromLatLngZoom(ui.restaurante, 14f)
    }

    // Reloj para el tiempo del reparto
    var ahora by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(ui.ruta.activa) {
        while (ui.ruta.activa) { ahora = System.currentTimeMillis(); delay(1_000) }
    }

    // Seguir al domiciliario, salvo que el usuario esté moviendo el mapa
    LaunchedEffect(ui.miPosicion, ui.seguirme) {
        val p = ui.miPosicion ?: return@LaunchedEffect
        if (ui.seguirme && ui.ruta.activa) camara.animate(CameraUpdateFactory.newLatLng(p))
    }
    LaunchedEffect(camara.isMoving) {
        if (camara.isMoving && camara.cameraMoveStartedReason == CameraMoveStartedReason.GESTURE) {
            viewModel.seguirme(false)
        }
    }

    val pedirNotif = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { }

    Box(Modifier.fillMaxSize()) {
        GoogleMap(
            modifier = Modifier.fillMaxSize(),
            cameraPositionState = camara,
            properties = MapProperties(isMyLocationEnabled = true),
            uiSettings = MapUiSettings(zoomControlsEnabled = false, myLocationButtonEnabled = false),
            onMapClick = { viewModel.seleccionar(null) }
        ) {
            Marker(
                state = rememberUpdatedMarkerState(ui.restaurante),
                title = "TatisNela Cocina",
                icon = BitmapDescriptorFactory.defaultMarker(BitmapDescriptorFactory.HUE_GREEN)
            )
            ui.pedidos.forEach { p ->
                Marker(
                    state = rememberUpdatedMarkerState(p.posicion),
                    title = p.cliente,
                    icon = BitmapDescriptorFactory.defaultMarker(
                        if (p.entregado) BitmapDescriptorFactory.HUE_AZURE else BitmapDescriptorFactory.HUE_ORANGE
                    ),
                    onClick = { viewModel.seleccionar(p); true }
                )
            }
            if (ui.ruta.puntos.size >= 2) {
                Polyline(points = ui.ruta.puntos, color = Color(0xFF1E88E5), width = 14f, jointType = JointType.ROUND)
            }
            Circle(center = ui.restaurante, radius = 3_000.0, strokeColor = Color(0x553DDC84), fillColor = Color(0x113DDC84))
        }

        // Tarjeta de arriba: distancia y tiempo
        if (ui.ruta.activa || ui.ruta.puntos.isNotEmpty()) {
            Card(Modifier.align(Alignment.TopCenter).padding(16.dp)) {
                Row(Modifier.padding(horizontal = 20.dp, vertical = 12.dp), horizontalArrangement = Arrangement.spacedBy(24.dp)) {
                    Column { Text("Distancia", style = MaterialTheme.typography.labelSmall); Text(ui.distanciaTexto, style = MaterialTheme.typography.titleLarge) }
                    Column { Text("Tiempo", style = MaterialTheme.typography.labelSmall); Text(ui.tiempoTexto(ahora), style = MaterialTheme.typography.titleLarge) }
                }
            }
        }

        // Botones laterales
        Column(Modifier.align(Alignment.CenterEnd).padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            SmallFloatingActionButton(onClick = {
                viewModel.seguirme(true)
                ui.miPosicion?.let { scope.launch { camara.animate(CameraUpdateFactory.newLatLngZoom(it, 16f)) } }
            }) { Icon(Icons.Default.MyLocation, "Mi ubicación") }
            SmallFloatingActionButton(onClick = {
                val puntos = ui.pedidos.map { it.posicion } + ui.restaurante + ui.ruta.puntos
                val limites = LatLngBounds.builder().apply { puntos.forEach(::include) }.build()
                scope.launch { camara.animate(CameraUpdateFactory.newLatLngBounds(limites, 120)) }
            }) { Icon(Icons.Default.ZoomOutMap, "Ver todo") }
        }

        // Abajo: pedido seleccionado o botón de reparto
        Column(Modifier.align(Alignment.BottomCenter).fillMaxWidth().padding(16.dp)) {
            ui.seleccionado?.let { p ->
                Card(Modifier.fillMaxWidth().padding(bottom = 12.dp)) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text(p.cliente, style = MaterialTheme.typography.titleMedium)
                        Text(p.direccion)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = {
                                val uri = Uri.parse("google.navigation:q=${p.posicion.latitude},${p.posicion.longitude}&mode=d")
                                context.startActivity(Intent(Intent.ACTION_VIEW, uri).setPackage("com.google.android.apps.maps"))
                            }) { Text("Cómo llegar") }
                            Button(onClick = { viewModel.marcarEntregado(p) }, enabled = !p.entregado) { Text("Entregado") }
                        }
                    }
                }
            }

            Button(
                modifier = Modifier.fillMaxWidth().height(56.dp),
                colors = if (ui.ruta.activa) ButtonDefaults.buttonColors(MaterialTheme.colorScheme.error) else ButtonDefaults.buttonColors(),
                onClick = {
                    if (ui.ruta.activa) {
                        SeguimientoService.parar(context)
                    } else {
                        if (Build.VERSION.SDK_INT >= 33) pedirNotif.launch(Manifest.permission.POST_NOTIFICATIONS)
                        SeguimientoService.empezar(context)
                        viewModel.seguirme(true)
                    }
                }
            ) { Text(if (ui.ruta.activa) "Terminar reparto" else "Empezar reparto") }
        }
    }
}
```

### Probarlo sin salir a la calle

En el emulador: **⋮ (Extended controls) → Location**.

- **Single points**: busca una dirección y pulsa *Set location*.
- **Routes**: elige origen y destino, pulsa *Save route* y luego *Play route*. El emulador "se mueve" por la ruta y verás cómo se dibuja la línea azul. Puedes acelerar la velocidad (1x, 2x, 5x).
- También puedes cargar un archivo **GPX** o **KML**.

Bloquea el emulador durante la ruta: la notificación sigue actualizando la distancia, y al desbloquear el mapa tiene toda la línea.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Permiso | `ACCESS_FINE_LOCATION` + `ACCESS_COARSE_LOCATION` (pedir los dos) |
| Ubicación una vez | `fused.getCurrentLocation(Priority..., token).await()` |
| Ubicación en vivo | `requestLocationUpdates` dentro de `callbackFlow` + `awaitClose { removeLocationUpdates }` |
| ¿GPS activado? | `SettingsClient.checkLocationSettings` + `ResolvableApiException` |
| Dirección de unas coordenadas | `Geocoder.getFromLocation` |
| Clave del mapa | Google Cloud + restringir por paquete y SHA-1 + Secrets Gradle Plugin |
| Mostrar el mapa | `GoogleMap(cameraPositionState = rememberCameraPositionState { })` |
| Un pin | `Marker(state = rememberUpdatedMarkerState(pos))` |
| Pin con Compose | `MarkerComposable` |
| Ruta / zona / radio | `Polyline` / `Polygon` / `Circle` |
| Mover la cámara | `camara.animate(CameraUpdateFactory.newLatLngZoom(...))` |
| Encuadrar varios puntos | `LatLngBounds` + `newLatLngBounds` |
| Distancia | `Location.distanceBetween` / `location.distanceTo` |
| Seguir con la app cerrada | Servicio en primer plano tipo `location` |
| Abrir Google Maps para navegar | `Intent(ACTION_VIEW, "google.navigation:q=lat,lng")` |

---

## Errores comunes

- **Mapa gris con el logo de Google**: clave mal configurada (API no habilitada, SHA-1 o paquete distinto). Revisa el Logcat.
- **Subir la clave a GitHub**: cualquiera puede usarla y gastar tu cuota. Usa `secrets.properties` y restringe la clave.
- **`isMyLocationEnabled = true` sin permiso**: `SecurityException`.
- **Pedir solo `FINE`** en Android 12+: el diálogo no aparece. Pide `FINE` y `COARSE`.
- **No quitar las actualizaciones** (`removeLocationUpdates`): el GPS sigue encendido y se gasta la batería. Con `callbackFlow` + `awaitClose` no se te olvida.
- **`lastLocation` es `null`**: pasa si el teléfono no ha pedido ubicación hace tiempo (o en emulador recién iniciado). Usa `getCurrentLocation`.
- **El seguimiento se para al bloquear la pantalla**: falta el servicio en primer plano tipo `location`.
- **Arrancar el servicio desde segundo plano**: `ForegroundServiceStartNotAllowedException`. Arráncalo con un botón.
- **Pedir `ACCESS_BACKGROUND_LOCATION` junto con los demás**: en Android 11+ se ignora. Y casi nunca lo necesitas si usas un servicio.
- **Marcadores que "saltan" o no se mueven**: usa `rememberUpdatedMarkerState(position)` para posiciones que cambian.
- **`combine` que nunca emite**: uno de los flows aún no ha emitido. Dale un valor inicial con `onStart`.

---

## Ejercicios

1. **¿Dónde estoy?** Un botón que obtenga la ubicación actual y muestre la dirección con `Geocoder` en un `Text`.
2. **Elegir dirección.** Un mapa donde el usuario mantiene pulsado para poner un pin (`onMapLongClick`) y un botón "Usar esta dirección" que devuelve el `LatLng` a la pantalla anterior.
3. **Zona de reparto.** Dibuja un `Polygon` con la zona de reparto y, al elegir una dirección, avisa si está fuera (pista: `PolyUtil.containsLocation` de `android-maps-utils`).
4. **Guardar rutas.** Guarda cada reparto terminado en Room (fecha, distancia, lista de puntos como JSON) y haz una pantalla de historial que, al tocar uno, dibuje su ruta.
5. **Velocidad.** Muestra la velocidad actual en km/h con `location.speed * 3.6f` en la tarjeta de arriba.
6. **Llegó.** Cuando el domiciliario esté a menos de 50 m de un pedido, muestra una notificación "Estás llegando a casa de Tatiana".

---

## Fuentes

- [Ubicación en Android: visión general](https://developer.android.com/develop/sensors-and-location/location)
- [Permisos de ubicación](https://developer.android.com/develop/sensors-and-location/location/permissions)
- [Obtener la última ubicación conocida](https://developer.android.com/develop/sensors-and-location/location/retrieve-current)
- [Recibir actualizaciones de ubicación](https://developer.android.com/develop/sensors-and-location/location/request-updates)
- [Cambiar la configuración de ubicación](https://developer.android.com/develop/sensors-and-location/location/change-location-settings)
- [Ubicación en segundo plano](https://developer.android.com/develop/sensors-and-location/location/background)
- [Maps Compose (Google Maps Platform)](https://developers.google.com/maps/documentation/android-sdk/maps-compose)
- [Repositorio y notas de versión de android-maps-compose](https://github.com/googlemaps/android-maps-compose/releases)
- [Usar una clave de API](https://developers.google.com/maps/documentation/android-sdk/get-api-key)
- [Secrets Gradle Plugin](https://developers.google.com/maps/documentation/android-sdk/secrets-gradle-plugin)
- [Servicios en primer plano tipo `location`](https://developer.android.com/develop/background-work/services/fgs/service-types#location)
- [Probar ubicación en el emulador](https://developer.android.com/studio/run/emulator-extended-controls#location)
