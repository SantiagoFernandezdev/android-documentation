# Wear OS 4: datos, teléfono, notificaciones y salud

> El reloj casi nunca trabaja solo: recibe **datos del móvil**, se conecta a **internet**, muestra **notificaciones**, mantiene algo **en curso** en la esfera (un temporizador, un entrenamiento) y lee **sensores de salud** como el ritmo cardiaco o los pasos.
> Vemos cómo sale a **internet** el reloj, la **Data Layer API** para hablar con la app del móvil (mensajes, datos sincronizados, capacidades), **abrir algo en el móvil** desde el reloj, cómo llegan las **notificaciones** y cómo evitar duplicados, las **Live Updates** de Wear OS 7 y las **actividades en curso** de versiones anteriores, y **Health Services** para sensores (con los permisos nuevos de Wear OS 6).
> Al final, **la cocina conectada**: el móvil del jefe de cocina envía los pedidos al reloj, el reloj marca "Listo" y avisa al móvil, un temporizador de plato aparece en la esfera, y el reloj cuenta los **pasos del turno** del mesero.

| Pieza | Dependencia | Versión |
|---|---|---|
| Data Layer (móvil ↔ reloj) | `com.google.android.gms:play-services-wearable` | 19.0.0 |
| `await()` para `Task` | `org.jetbrains.kotlinx:kotlinx-coroutines-play-services` | 1.10.2 |
| Abrir cosas en el móvil | `androidx.wear:wear-remote-interactions` | 1.1.0 |
| Actividades en curso (hasta Wear OS 6) | `androidx.wear:wear-ongoing` | 1.1.0 |
| Sensores de salud | `androidx.health:health-services-client` | Consulta la última en sus notas de versión |

Antes, los temas [1](54-wear-fundamentos.md), [2](55-wear-interfaz-navegacion.md) y [3](56-wear-widgets-tiles-complicaciones.md) de Wear OS.

---

## 1. Internet en el reloj

El reloj tiene tres caminos a internet, y el sistema elige solo:

| Camino | Cuándo | Velocidad |
|---|---|---|
| **Bluetooth a través del móvil** | El móvil está cerca | Lenta |
| **Wi-Fi** | Hay una red conocida | Rápida |
| **LTE** | Relojes con SIM | Media, gasta batería |

Para tu código es **transparente**: [Retrofit](03-retrofit.md), [Firebase](46-firebase.md) y Coil funcionan igual que en el móvil.

Reglas en el reloj:

- **Pide poco y pocas veces**: cada conexión despierta la radio y gasta batería.
- Para **descargas grandes** (un podcast), pide una red rápida con `ConnectivityManager.requestNetwork` (Wi-Fi) y suéltala al terminar.
- Para tareas periódicas, [WorkManager](29-alarmas-segundo-plano.md) con restricciones (`NetworkType.CONNECTED`, `requiresCharging` para lo pesado).

> **¿Firestore directo en el reloj o a través del móvil?** Si el reloj es **independiente**, lo normal es que use Firestore o tu API **directamente** con su propia sesión. La Data Layer es para cuando quieres que **el móvil** sea la fuente (por ejemplo, porque el reloj no tiene sesión o para ahorrar batería).

---

## 2. Data Layer API: hablar con el móvil

### 2.1 Requisitos

- La app del móvil y la del reloj tienen **el mismo `applicationId`**.
- Están **firmadas con la misma clave** (en debug, la misma `debug.keystore`; en Play, ambas por Play).
- Los dos dispositivos están **emparejados**.

```kotlin
// En los dos módulos: app (móvil) y wear (reloj)
implementation("com.google.android.gms:play-services-wearable:19.0.0")
implementation("org.jetbrains.kotlinx:kotlinx-coroutines-play-services:1.10.2")
```

### 2.2 Los clientes

| Cliente | Para | Parecido a |
|---|---|---|
| **`MessageClient`** | Mensajes cortos de "dispara y olvida" ("pedido 42 listo") | Un SMS |
| **`DataClient`** | Datos **sincronizados** que los dos ven (la lista de pedidos). Se guardan y llegan aunque el otro esté desconectado | Una carpeta compartida |
| **`ChannelClient`** | Archivos grandes o flujos (audio, fotos) | Una transferencia de archivo |
| **`CapabilityClient`** | Saber **qué dispositivo** tiene tu app instalada | Preguntar "¿quién está?" |
| **`NodeClient`** | Ver los dispositivos conectados | — |

Se obtienen con `Wearable.getMessageClient(context)`, `Wearable.getDataClient(context)`, etc.

### 2.3 Capacidades: encontrar al otro

Cada app **anuncia** lo que sabe hacer en `res/values/wear.xml`:

```xml
<!-- app/src/main/res/values/wear.xml (móvil) -->
<resources>
    <string-array name="android_wear_capabilities" translatable="false">
        <item>tatisnela_movil</item>
    </string-array>
</resources>

<!-- wear/src/main/res/values/wear.xml (reloj) -->
<resources>
    <string-array name="android_wear_capabilities" translatable="false">
        <item>tatisnela_reloj</item>
    </string-array>
</resources>
```

Y el otro lado lo busca:

```kotlin
suspend fun nodosConMovil(context: Context): Set<Node> =
    Wearable.getCapabilityClient(context)
        .getCapability("tatisnela_movil", CapabilityClient.FILTER_REACHABLE)
        .await()
        .nodes
```

> Si la lista está **vacía**, el móvil no tiene tu app instalada (o no está cerca). Muestra "Instala TatisNela en tu teléfono" con un botón que abra Play en el móvil (sección 3).

### 2.4 Enviar un mensaje

```kotlin
suspend fun avisarPedidoListo(context: Context, pedidoId: String) {
    val nodos = nodosConMovil(context)
    val cliente = Wearable.getMessageClient(context)
    nodos.forEach { nodo ->
        cliente.sendMessage(nodo.id, "/pedido/listo", pedidoId.encodeToByteArray()).await()
    }
}
```

| Parte | Qué es |
|---|---|
| `nodo.id` | A qué dispositivo |
| `"/pedido/listo"` | Una **ruta** que tú inventas, para saber qué tipo de mensaje es |
| `ByteArray` | El contenido. Para objetos, usa JSON con [kotlinx.serialization](03-retrofit.md) |

> Los mensajes **no se guardan**: si el otro no está conectado, se pierden. Para eso está el `DataClient`.

### 2.5 Sincronizar datos

```kotlin
@Serializable
data class PedidoSync(val id: String, val mesa: Int, val resumen: String, val estado: String, val creadoEn: Long)

suspend fun publicarPedidos(context: Context, pedidos: List<PedidoSync>) {
    val request = PutDataMapRequest.create("/pedidos").apply {
        dataMap.putString("json", Json.encodeToString(pedidos))
        dataMap.putLong("actualizado", System.currentTimeMillis())   // fuerza el cambio aunque el JSON sea igual
    }.asPutDataRequest().setUrgent()

    Wearable.getDataClient(context).putDataItem(request).await()
}
```

| Detalle | Por qué |
|---|---|
| Ruta `/pedidos` | Identifica el dato; publicar otra vez en la misma ruta **lo reemplaza** |
| `actualizado` | Si el contenido es idéntico, la Data Layer no avisa de cambios. El tiempo lo evita |
| `setUrgent()` | Se envía ya; sin ella, puede esperar varios minutos para ahorrar batería |
| Tamaño | Un `DataItem` admite hasta **100 KB**. Para más, `Asset` o `ChannelClient` |

### 2.6 Escuchar mientras la app está abierta

Como un `Flow`, con el patrón de [callbackFlow](40-kotlin-flows.md):

```kotlin
fun pedidosDesdeMovil(context: Context): Flow<List<PedidoSync>> = callbackFlow {
    val cliente = Wearable.getDataClient(context)

    // 1. Lo que ya hay guardado
    cliente.dataItems.await().use { items ->
        items.firstOrNull { it.uri.path == "/pedidos" }?.let { trySend(leer(it)) }
    }

    // 2. Los cambios
    val listener = DataClient.OnDataChangedListener { eventos ->
        eventos.filter { it.type == DataEvent.TYPE_CHANGED && it.dataItem.uri.path == "/pedidos" }
            .forEach { trySend(leer(it.dataItem)) }
    }
    cliente.addListener(listener)
    awaitClose { cliente.removeListener(listener) }
}

private fun leer(item: DataItem): List<PedidoSync> {
    val json = DataMapItem.fromDataItem(item).dataMap.getString("json") ?: return emptyList()
    return Json.decodeFromString(json)
}
```

> `DataEventBuffer` y `DataItemBuffer` deben **liberarse** (`use { }` o `release()`), o se filtra memoria.

### 2.7 Escuchar con la app cerrada: `WearableListenerService`

Para enterarte aunque la app no esté abierta (por ejemplo, para actualizar el tile):

```kotlin
@AndroidEntryPoint
class EscuchaMovilService : WearableListenerService() {

    @Inject lateinit var repo: PedidosRelojRepository
    @Inject lateinit var superficies: SuperficiesReloj

    override fun onDataChanged(eventos: DataEventBuffer) {
        eventos.forEach { e ->
            if (e.type == DataEvent.TYPE_CHANGED && e.dataItem.uri.path == "/pedidos") {
                repo.guardarDesdeMovil(leer(e.dataItem))
                superficies.actualizarTodo()       // tile, widget y complicación (tema 3)
            }
        }
    }

    override fun onMessageReceived(m: MessageEvent) {
        if (m.path == "/temporizador/iniciar") { /* ... */ }
    }
}
```

```xml
<service android:name=".datos.EscuchaMovilService" android:exported="true">
    <intent-filter>
        <action android:name="com.google.android.gms.wearable.DATA_CHANGED" />
        <data android:scheme="wear" android:host="*" android:pathPrefix="/pedidos" />
    </intent-filter>
    <intent-filter>
        <action android:name="com.google.android.gms.wearable.MESSAGE_RECEIVED" />
        <data android:scheme="wear" android:host="*" android:pathPrefix="/temporizador" />
    </intent-filter>
</service>
```

> Filtra siempre con `pathPrefix`: así el sistema solo despierta tu servicio para **tus** rutas, no para cualquier cambio.

En el **móvil**, el mismo tipo de servicio recibe `/pedido/listo` del reloj.

---

## 3. Abrir algo en el móvil desde el reloj

Para tareas largas (pagar, leer una receta entera), lleva al usuario al móvil:

```kotlin
// wear/build.gradle.kts
implementation("androidx.wear:wear-remote-interactions:1.1.0")
```

```kotlin
suspend fun abrirEnMovil(context: Context, uri: Uri) {
    val nodo = nodosConMovil(context).firstOrNull()
    val intent = Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)
    RemoteActivityHelper(context).startRemoteActivity(intent, nodo?.id).await()
}

// Por ejemplo, un deep link a la receta (tema de Deep links)
abrirEnMovil(context, Uri.parse("https://tatisnela.com/plato/7"))

// O la ficha de Play si no tiene la app
abrirEnMovil(context, Uri.parse("market://details?id=com.example.tatisnelaexcercise"))
```

Muestra a la vez el `OpenOnPhoneDialog` del [tema 2](55-wear-interfaz-navegacion.md) para que el usuario sepa que tiene que mirar el móvil.

---

## 4. Iniciar sesión en el reloj

| Opción | Cómo |
|---|---|
| **Pasar el token desde el móvil** | El móvil, ya con sesión, publica el token por la Data Layer (o mejor, un token **específico** para el reloj) |
| **Credential Manager** | En relojes recientes existe Credential Manager con passkeys, contraseñas y Google, con la misma API que en el móvil ([Inicio de sesión](44-inicio-sesion.md)) |
| **OAuth en el móvil** | `RemoteAuthClient` (de `wear-phone-interactions`) abre la página de login en el móvil y devuelve el resultado al reloj |
| Escribir contraseña en el reloj | Último recurso |

> Nunca obligues a escribir una contraseña en el reloj si hay otra opción.

---

## 5. Notificaciones

### 5.1 Las del móvil llegan solas

Si tu app del móvil muestra una notificación, **aparece también en el reloj** (se "puentea"). Con acciones incluidas: si el usuario pulsa "Marcar listo" en el reloj, el `PendingIntent` se ejecuta **en el móvil**.

Ajustes útiles al crearla en el móvil ([Notificaciones](31-notificaciones-push-fcm.md)):

```kotlin
NotificationCompat.Builder(context, Canales.PEDIDOS)
    // ...
    .extend(
        NotificationCompat.WearableExtender()
            .addAction(accionSoloReloj)                    // acción que solo se ve en el reloj
    )
```

### 5.2 Evitar duplicados

Si el **reloj** también muestra su propia notificación del mismo pedido, el usuario la verá **dos veces**. Opciones:

| Opción | Dónde |
|---|---|
| `.setLocalOnly(true)` en la notificación del **móvil** | No se puentea al reloj |
| Misma etiqueta de puente (`setBridgeTag`) en ambas | El sistema sabe que son la misma y muestra una |
| Desactivar el puente para toda la app | `meta-data` `com.google.android.wearable.notificationBridgeMode = NO_BRIDGING` en el manifest del **reloj** |

> Regla práctica: si el reloj es **independiente** y recibe sus propias push de [FCM](31-notificaciones-push-fcm.md), desactiva el puente; si no, deja que el móvil haga el trabajo.

---

## 6. Algo en curso: Live Updates y actividades en curso

Cuando algo está **pasando ahora** (un temporizador, una entrega en camino, un entrenamiento), el usuario quiere verlo **sin abrir la app**: un icono en la esfera, un indicador en el carrusel.

| Wear OS | API |
|---|---|
| **Wear OS 7** | **Live Updates**: las notificaciones "promovidas" de Android 16+ con progreso (`Notification.ProgressStyle`, `setRequestPromotedOngoing(true)`). Funcionan en local en el reloj, y algunos fabricantes **pasan** al reloj las Live Updates del móvil |
| Wear OS 3 a 6 | **Ongoing Activity API** (`androidx.wear:wear-ongoing`) |

### 6.1 Actividad en curso (relojes hasta Wear OS 6)

Va **unida** a la notificación de un **servicio en primer plano** ([Alarmas y segundo plano](29-alarmas-segundo-plano.md)):

```kotlin
fun iniciarTemporizadorEnCurso(service: Service, plato: String, terminaEn: Long) {
    val abrir = PendingIntent.getActivity(
        service, 0, Intent(service, WearActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
    )

    val notificacion = NotificationCompat.Builder(service, Canales.TEMPORIZADOR)
        .setSmallIcon(R.drawable.ic_olla)
        .setContentTitle(plato)
        .setCategory(NotificationCompat.CATEGORY_STOPWATCH)
        .setOngoing(true)
        .setContentIntent(abrir)

    val estado = Status.Builder()
        .addTemplate("#plato# · #tiempo#")
        .addPart("plato", Status.TextPart(plato))
        .addPart("tiempo", Status.TimerPart(terminaEn))     // cuenta atrás que dibuja el sistema
        .build()

    OngoingActivity.Builder(service, ID_TEMPORIZADOR, notificacion)
        .setStaticIcon(R.drawable.ic_olla)
        .setTouchIntent(abrir)
        .setStatus(estado)
        .build()
        .apply(service)

    service.startForeground(ID_TEMPORIZADOR, notificacion.build())
}
```

El icono de la olla aparece en la esfera y en el lanzador de apps; tocarlo vuelve a tu temporizador.

### 6.2 Live Update (Wear OS 7)

En Wear OS 7, Google recomienda **Live Updates** en vez de la Ongoing Activity API. Es una notificación con estilo de progreso que el sistema "promueve" a un lugar destacado:

```kotlin
if (Build.VERSION.SDK_INT >= 37) {
    val estilo = Notification.ProgressStyle()
        .setProgress(transcurridos)
        .setProgressSegments(listOf(Notification.ProgressStyle.Segment(total)))

    val n = Notification.Builder(context, Canales.TEMPORIZADOR)
        .setSmallIcon(R.drawable.ic_olla)
        .setContentTitle("Ajiaco")
        .setContentText("Faltan 8 min")
        .setStyle(estilo)
        .setOngoing(true)
        .setRequestPromotedOngoing(true)      // pide ser Live Update
        .build()
    notificationManager.notify(ID_TEMPORIZADOR, n)
}
```

> Las Live Updates tienen **reglas** (deben ser algo en curso, iniciado por el usuario, con un final claro). El sistema puede no promoverlas si no las cumplen. Revisa la guía de Live Updates antes de usarlas.

---

## 7. Salud: Health Services

### 7.1 Qué ofrece

**Health Services** es la forma oficial de leer los sensores de salud del reloj, con buena batería (el sistema junta las lecturas):

| Cliente | Para | Ejemplo |
|---|---|---|
| `MeasureClient` | Medir **ahora**, con la app abierta | Ritmo cardiaco en pantalla |
| `PassiveMonitoringClient` | Datos **en segundo plano** todo el día | Pasos diarios, objetivos |
| `ExerciseClient` | Un **entrenamiento** completo (con GPS, pausas, vueltas) | Correr, andar |

> En **Wear OS 7** llega el **Wear Workout Tracker**, una experiencia estándar de entrenamientos del sistema. Si tu app es de deporte, mira si te conviene integrarte con ella en vez de hacer todo con `ExerciseClient`.

> En el **móvil**, los datos de salud de todas las apps se juntan en **Health Connect**. Puedes escribir allí lo que mide tu reloj.

### 7.2 Permisos (cambiaron en Wear OS 6)

| Wear OS | Ritmo cardiaco | En segundo plano |
|---|---|---|
| Hasta 5.1 (API 35) | `BODY_SENSORS` | `BODY_SENSORS_BACKGROUND` (Wear OS 4 a 5.1) |
| **6 o más (API 36+)** | `android.permission.health.READ_HEART_RATE` | `android.permission.health.READ_HEALTH_DATA_IN_BACKGROUND` |
| Todas | Pasos, calorías, distancia: `ACTIVITY_RECOGNITION` | Ubicación en ejercicio: `ACCESS_FINE_LOCATION` |

```xml
<uses-permission android:name="android.permission.BODY_SENSORS" android:maxSdkVersion="35" />
<uses-permission android:name="android.permission.health.READ_HEART_RATE" />
<uses-permission android:name="android.permission.ACTIVITY_RECOGNITION" />
```

```kotlin
val permisos = buildList {
    add(Manifest.permission.ACTIVITY_RECOGNITION)
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.BAKLAVA) add(HealthPermissions.READ_HEART_RATE)
    else add(Manifest.permission.BODY_SENSORS)
}
```

Se piden en tiempo de ejecución como en [Permisos](27-permisos.md).

### 7.3 ¿Lo tiene este reloj?

```kotlin
suspend fun tieneRitmoCardiaco(context: Context): Boolean {
    val measure = HealthServices.getClient(context).measureClient
    return DataType.HEART_RATE_BPM in measure.getCapabilitiesAsync().await().supportedDataTypesMeasure
}
```

### 7.4 Medir el ritmo cardiaco en pantalla

```kotlin
sealed interface LecturaPulso {
    data class Valor(val bpm: Double) : LecturaPulso
    data class Disponibilidad(val disponible: Boolean) : LecturaPulso
}

fun pulsoEnVivo(context: Context): Flow<LecturaPulso> = callbackFlow {
    val measure = HealthServices.getClient(context).measureClient
    val callback = object : MeasureCallback {
        override fun onAvailabilityChanged(dataType: DeltaDataType<*, *>, availability: Availability) {
            if (availability is DataTypeAvailability) {
                trySend(LecturaPulso.Disponibilidad(availability == DataTypeAvailability.AVAILABLE))
            }
        }
        override fun onDataReceived(data: DataPointContainer) {
            data.getData(DataType.HEART_RATE_BPM).lastOrNull()?.let { trySend(LecturaPulso.Valor(it.value)) }
        }
    }
    measure.registerMeasureCallback(DataType.HEART_RATE_BPM, callback)
    awaitClose { measure.unregisterMeasureCallbackAsync(DataType.HEART_RATE_BPM, callback) }
}
```

> Recolecta este Flow **solo mientras la pantalla está visible** (`collectAsStateWithLifecycle` o `WhileSubscribed`). El sensor de pulso con la luz verde encendida gasta mucha batería.

### 7.5 Pasos en segundo plano

Con `PassiveMonitoringClient` el sistema te envía datos aunque tu app esté cerrada, a un servicio:

```kotlin
// Registrar una vez (por ejemplo, al activar la opción en Ajustes)
suspend fun registrarPasos(context: Context) {
    val config = PassiveListenerConfig.builder()
        .setDataTypes(setOf(DataType.STEPS_DAILY))
        .build()
    HealthServices.getClient(context).passiveMonitoringClient
        .setPassiveListenerServiceAsync(PasosService::class.java, config)
        .await()
}

class PasosService : PassiveListenerService() {
    override fun onNewDataPointsReceived(dataPoints: DataPointContainer) {
        val pasos = dataPoints.getData(DataType.STEPS_DAILY).lastOrNull()?.value ?: return
        // Guardar en DataStore/Room y actualizar la complicación
    }
}
```

```xml
<service
    android:name=".salud.PasosService"
    android:exported="true"
    android:permission="com.google.android.wearable.healthservices.permission.PASSIVE_DATA_BINDING" />
```

---

## 8. Proyecto: la cocina conectada

### 8.1 Qué vamos a hacer

| Lado | Hace |
|---|---|
| **Móvil** (jefe de cocina) | Cada vez que cambian los pedidos (Firestore), los publica en `/pedidos` por la Data Layer |
| **Reloj** | Escucha `/pedidos`, los guarda en su repositorio y actualiza la lista, el tile y la complicación |
| **Reloj → móvil** | Al marcar "Listo", envía `/pedido/listo` con el id; el móvil actualiza Firestore |
| **Reloj** | "Temporizador 10 min" crea una actividad en curso (o Live Update en Wear OS 7) |
| **Reloj** | Cuenta los pasos del turno del mesero |

### 8.2 Móvil: publicar los pedidos

```kotlin
// En el módulo app (móvil)
class PuenteReloj @Inject constructor(
    @ApplicationContext private val context: Context,
    private val pedidos: PedidosRepository,           // el de Firestore (tema 46)
    @AppScope private val scope: CoroutineScope,
) {
    fun iniciar() {
        pedidos.observarActivos()
            .map { lista -> lista.map { PedidoSync(it.id, it.mesa, it.cliente, it.estado.name, it.creado?.toEpochMilli() ?: 0) } }
            .distinctUntilChanged()
            .debounce(500)
            .onEach { runCatching { publicarPedidos(context, it) } }
            .launchIn(scope)
    }
}
```

Llama a `puenteReloj.iniciar()` en `Application.onCreate()` del móvil (solo si hay sesión).

### 8.3 Móvil: recibir "Listo"

```kotlin
@AndroidEntryPoint
class EscuchaRelojService : WearableListenerService() {
    @Inject lateinit var pedidos: PedidosRepository
    @Inject @AppScope lateinit var scope: CoroutineScope

    override fun onMessageReceived(m: MessageEvent) {
        if (m.path == "/pedido/listo") {
            val id = m.data.decodeToString()
            scope.launch { pedidos.cambiarEstado(id, EstadoPedido.LISTO) }
        }
    }
}
```

```xml
<!-- app/src/main/AndroidManifest.xml (móvil) -->
<service android:name=".reloj.EscuchaRelojService" android:exported="true">
    <intent-filter>
        <action android:name="com.google.android.gms.wearable.MESSAGE_RECEIVED" />
        <data android:scheme="wear" android:host="*" android:pathPrefix="/pedido" />
    </intent-filter>
</service>
```

### 8.4 Reloj: el repositorio

```kotlin
@Singleton
class PedidosRelojRepositoryImpl @Inject constructor(
    @ApplicationContext private val context: Context,
) : PedidosRelojRepository {

    private val cache = MutableStateFlow<List<PedidoReloj>>(emptyList())

    override fun observarActivos(): Flow<List<PedidoReloj>> =
        merge(cache, pedidosDesdeMovil(context).map { it.map(PedidoSync::aReloj) }.onEach { cache.value = it })
            .distinctUntilChanged()

    fun guardarDesdeMovil(lista: List<PedidoSync>) { cache.value = lista.map(PedidoSync::aReloj) }

    suspend fun marcarListo(id: String) {
        cache.update { l -> l.map { if (it.id == id) it.copy(estado = EstadoPedido.LISTO) else it } }   // optimista
        avisarPedidoListo(context, id)
    }

    override suspend fun totalHoy() = cache.value.size
}

private fun PedidoSync.aReloj() = PedidoReloj(id, mesa, resumen, EstadoPedido.valueOf(estado), creadoEn)
```

> La actualización **optimista** (cambiar la lista antes de que el móvil confirme) hace que el reloj responda al instante. Cuando el móvil actualice Firestore y vuelva a publicar `/pedidos`, todo queda en orden.

### 8.5 Reloj: ViewModel

```kotlin
@HiltViewModel
class PedidosRelojViewModel @Inject constructor(
    private val repo: PedidosRelojRepositoryImpl,
    @ApplicationContext private val context: Context,
) : ViewModel() {

    val estado: StateFlow<PedidosRelojUiState> = repo.observarActivos()
        .map { PedidosRelojUiState(cargando = false, pedidos = it) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), PedidosRelojUiState())

    val hayMovil: StateFlow<Boolean> = flow { emit(nodosConMovil(context).isNotEmpty()) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), true)

    fun avanzar(id: String) = viewModelScope.launch { repo.marcarListo(id) }
}
```

Si `hayMovil` es `false`, la lista muestra una tarjeta "Abre TatisNela en tu teléfono".

### 8.6 Pasos del turno

```kotlin
@HiltViewModel
class TurnoViewModel @Inject constructor(private val store: TurnoStore) : ViewModel() {
    // Pasos del día al empezar el turno y los actuales (los guarda PasosService)
    val pasosTurno: StateFlow<Long> = combine(store.pasosInicioTurno, store.pasosHoy) { inicio, hoy -> (hoy - inicio).coerceAtLeast(0) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), 0)

    fun empezarTurno() = viewModelScope.launch { store.marcarInicioTurno() }
}
```

Muéstralos en una pantalla grande y en una complicación `GOAL_PROGRESS` (objetivo: 8.000 pasos por turno).

### 8.7 Probarlo

1. Empareja un emulador de **móvil** con uno de **reloj** (Device Manager → Pair Wearable).
2. Instala las dos apps (`:app:installDebug` y `:wear:installDebug`) con la **misma** clave de debug.
3. Crea un pedido en el móvil: aparece en el reloj en uno o dos segundos.
4. Pulsa "Listo" en el reloj: el móvil y Firestore se actualizan.
5. Cierra la app del reloj y crea otro pedido: el tile y la complicación cambian igual (gracias al `WearableListenerService`).
6. Inicia un temporizador: aparece el icono en la esfera.
7. En el emulador, **Extended controls → Virtual sensors → Health Services** (o el panel de sensores) para simular pasos y pulso.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Internet en el reloj | Igual que en el móvil (Retrofit, Firebase); pide poco |
| Encontrar la app del móvil | `CapabilityClient` + `android_wear_capabilities` |
| Mensaje corto | `MessageClient.sendMessage(nodo, ruta, bytes)` |
| Datos sincronizados | `DataClient.putDataItem(PutDataMapRequest...setUrgent())` |
| Escuchar con la app abierta | `addListener` en un `callbackFlow` |
| Escuchar con la app cerrada | `WearableListenerService` + `pathPrefix` |
| Abrir algo en el móvil | `RemoteActivityHelper.startRemoteActivity` |
| Notificaciones | Las del móvil llegan solas; `setLocalOnly` o `NO_BRIDGING` para evitar duplicados |
| Algo en curso (Wear OS 7) | Live Update (`setRequestPromotedOngoing`) |
| Algo en curso (hasta Wear OS 6) | `OngoingActivity` + servicio en primer plano |
| Pulso en pantalla | `MeasureClient` + `DataType.HEART_RATE_BPM` |
| Pasos en segundo plano | `PassiveMonitoringClient` + `PassiveListenerService` |
| Permiso de pulso en Wear OS 6+ | `android.permission.health.READ_HEART_RATE` |

---

## Errores comunes

- **El reloj no encuentra el móvil**: `applicationId` distinto, firmas distintas o falta `android_wear_capabilities` en el móvil.
- **Los mensajes no llegan**: el otro dispositivo no estaba conectado (los mensajes no se guardan). Usa `DataClient` para lo importante.
- **El `DataClient` no avisa del cambio**: publicaste exactamente el mismo contenido. Añade una marca de tiempo.
- **Los datos tardan minutos en llegar**: falta `setUrgent()`.
- **`WearableListenerService` nunca se llama**: falta el `intent-filter` con `scheme="wear"` y `pathPrefix`, o el servicio no está `exported`.
- **Fugas de memoria**: no liberas `DataEventBuffer`/`DataItemBuffer`.
- **Notificaciones duplicadas en el reloj**: la del móvil se puentea y el reloj crea la suya.
- **`SecurityException` al medir el pulso en Wear OS 6**: pediste `BODY_SENSORS` en vez de `READ_HEART_RATE`.
- **Batería agotada**: medir el pulso con la pantalla apagada o publicar en la Data Layer cada segundo.
- **La actividad en curso no aparece**: no está unida a la notificación de un servicio en primer plano.

---

## Ejercicios

1. **Foto del plato.** Envía la foto del plato del día del móvil al reloj con un `Asset` dentro de un `DataItem` y muéstrala en el tile.
2. **Abrir la receta en el móvil.** En el detalle del pedido del reloj, un botón "Ver en el teléfono" que abra el plato con `RemoteActivityHelper` y muestre `OpenOnPhoneDialog`.
3. **Sin teléfono.** Si `hayMovil` es `false`, usa Firestore directamente desde el reloj (modo independiente).
4. **Pulso en el descanso.** Pantalla "Descanso" que muestre el ritmo cardiaco en vivo y deje de medir al salir.
5. **Live Update.** Haz que el temporizador use Live Updates en Wear OS 7 y la Ongoing Activity API en versiones anteriores, con un solo punto de entrada.

---

## Fuentes

- [Enviar y sincronizar datos en Wear OS (Data Layer)](https://developer.android.com/training/wearables/data/data-layer)
- [Intercambiar mensajes](https://developer.android.com/training/wearables/data/messages)
- [Sincronizar elementos de datos](https://developer.android.com/training/wearables/data/data-items)
- [Escuchar eventos de la Data Layer](https://developer.android.com/training/wearables/data/events)
- [Red en Wear OS](https://developer.android.com/training/wearables/data/network-access)
- [Abrir actividades en el teléfono](https://developer.android.com/training/wearables/apps/standalone-apps#detecting-your-app)
- [Autenticación en Wear OS](https://developer.android.com/training/wearables/apps/auth-wear)
- [Notificaciones en Wear OS](https://developer.android.com/training/wearables/notifications)
- [Actividades en curso](https://developer.android.com/training/wearables/ongoing-activity)
- [Live Updates](https://developer.android.com/develop/ui/views/notifications/live-update)
- [Health Services en Wear OS](https://developer.android.com/health-and-fitness/health-services)
- [Permisos de Health Services](https://developer.android.com/health-and-fitness/health-services/permissions)
- [Novedades de Wear OS 7](https://android-developers.googleblog.com/2026/05/whats-new-wear-os-7.html)
