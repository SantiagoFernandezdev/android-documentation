# WebSockets y tiempo real con Ktor

> Hasta ahora la app **pregunta** al servidor ("¿hay pedidos nuevos?") con [Retrofit](03-retrofit.md). Con **WebSockets** la conexión se queda **abierta** y el servidor **avisa** en cuanto pasa algo: un pedido nuevo, un plato listo, un mensaje de chat.
> Usamos **Ktor Client** (de JetBrains, 100 % Kotlin y corrutinas). Vamos de lo básico a lo avanzado: conectar, enviar y recibir texto, mensajes tipados con `kotlinx.serialization`, convertirlo en un `Flow`, **reconexión automática**, estado de la conexión, autenticación, ciclo de vida y pruebas. También montamos un **servidor Ktor pequeño** para probar en tu computador.
> Proyecto: **Cocina en vivo**: la tablet de la cocina y los celulares de los meseros ven los pedidos cambiar al instante.
> Tema anterior: [IA en el teléfono](61-ia-en-dispositivo.md). Siguiente: [Música en segundo plano con Media3](63-media3-segundo-plano.md).

---

## 1. La idea: dejar la línea abierta

![Con HTTP la app pregunta una y otra vez; con WebSocket el servidor avisa por una conexión abierta](../assets/img/websocket-vs-http.svg)

Con HTTP normal es como llamar a la cocina cada 5 segundos: "¿Ya está el ajiaco?". Con WebSocket es un **walkie-talkie**: la línea queda abierta y cualquiera de los dos habla cuando quiere.

| | HTTP (Retrofit) | *Polling* (preguntar cada X s) | WebSocket | Push (FCM) |
|---|---|---|---|---|
| Quién empieza | La app | La app, en bucle | **Los dos** | El servidor |
| Retraso | — | Hasta X segundos | **Casi cero** | Segundos |
| Batería y datos | Bajo | Alto | Medio (mientras esté abierta) | Muy bajo |
| App cerrada | No | No | **No** | **Sí** |
| Ejemplo | Cargar el menú | (Evítalo) | Chat, pedidos en vivo, juego | "Tu pedido está listo" con la app cerrada |

> WebSocket es para cuando **la pantalla está abierta**. Para avisar con la app cerrada, usa [notificaciones push con FCM](31-notificaciones-push-fcm.md). En la vida real se usan **juntos**.

### 1.1 Cómo funciona por dentro

1. La app hace una petición HTTP especial: "quiero cambiar a WebSocket" (*handshake*).
2. El servidor responde `101 Switching Protocols`.
3. Desde ahí, la conexión TCP queda abierta y viajan **frames** (mensajes) en ambas direcciones.
4. Cada cierto tiempo se mandan **ping/pong** para comprobar que la línea sigue viva.

Las URL empiezan por `ws://` (sin cifrar) o `wss://` (cifrado, como `https`). **En producción, siempre `wss://`.**

---

## 2. Preparar el proyecto

### 2.1 Gradle

```toml
# gradle/libs.versions.toml
[versions]
ktor = "3.6.2"

[libraries]
ktor-client-okhttp = { group = "io.ktor", name = "ktor-client-okhttp", version.ref = "ktor" }
ktor-client-websockets = { group = "io.ktor", name = "ktor-client-websockets", version.ref = "ktor" }
ktor-serialization-kotlinx-json = { group = "io.ktor", name = "ktor-serialization-kotlinx-json", version.ref = "ktor" }
ktor-client-logging = { group = "io.ktor", name = "ktor-client-logging", version.ref = "ktor" }
```

```kotlin
// app/build.gradle.kts
plugins {
    alias(libs.plugins.kotlin.serialization)   // el mismo de Retrofit con kotlinx.serialization
}

dependencies {
    implementation(libs.ktor.client.okhttp)            // el "motor" que hace la conexión en Android
    implementation(libs.ktor.client.websockets)
    implementation(libs.ktor.serialization.kotlinx.json)
    implementation(libs.ktor.client.logging)
}
```

Ktor separa el **cliente** (la API que usas) del **motor** (*engine*, quien hace la conexión). En Android usamos **OkHttp**, el mismo que usa Retrofit por dentro.

### 2.2 Permiso y `ws://` en desarrollo

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

Android bloquea las conexiones sin cifrar (`http://`, `ws://`). Para probar con el servidor de tu computador, permítelo **solo** para esa dirección:

```xml
<!-- res/xml/network_security_config.xml -->
<network-security-config>
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">10.0.2.2</domain>   <!-- tu PC visto desde el emulador -->
    </domain-config>
</network-security-config>
```

```xml
<application
    android:networkSecurityConfig="@xml/network_security_config"
    ... >
```

---

## 3. La primera conexión

### 3.1 Crear el cliente

```kotlin
val cliente = HttpClient(OkHttp) {
    install(WebSockets)
}
```

### 3.2 Conectar, enviar y recibir

Para probar sin servidor propio, usa un servidor **eco** público, que te devuelve lo que le mandes:

```kotlin
viewModelScope.launch {
    cliente.webSocket("wss://echo.websocket.org") {        // this = la sesión
        send("Hola cocina 👋")                             // enviar texto

        for (frame in incoming) {                          // recibir, uno por uno
            if (frame is Frame.Text) {
                println("Llegó: ${frame.readText()}")
            }
        }
    }   // al salir del bloque, la conexión se cierra
}
```

- `webSocket(…) { }` abre la conexión y ejecuta el bloque **mientras esté abierta**.
- `incoming` es un `Channel` de frames: el `for` se queda esperando hasta que llegue algo o se cierre.
- `send("…")` manda un `Frame.Text`.
- Al salir del bloque (o al cancelar la corrutina) se cierra. También puedes cerrarla tú con `close(CloseReason(CloseReason.Codes.NORMAL, "Adiós"))`.

### 3.3 Tipos de frame

| Frame | Para qué |
|---|---|
| `Frame.Text` | Texto (casi siempre JSON). `readText()` |
| `Frame.Binary` | Bytes (una imagen, audio). `readBytes()` |
| `Frame.Close` | La otra parte cierra |
| `Frame.Ping` / `Frame.Pong` | "¿Sigues ahí?" (Ktor los maneja solo) |

---

## 4. Mensajes tipados con `kotlinx.serialization`

Mandar textos sueltos se vuelve un caos. Lo profesional es definir **todos los mensajes posibles** como una `sealed interface` ([Clases y sealed](59-kotlin-clases.md)):

```kotlin
// Lo que el servidor manda a la app
@Serializable
sealed interface MensajeServidor {
    @Serializable @SerialName("inicial")
    data class Inicial(val pedidos: List<PedidoVivo>) : MensajeServidor

    @Serializable @SerialName("nuevo")
    data class PedidoNuevo(val pedido: PedidoVivo) : MensajeServidor

    @Serializable @SerialName("estado")
    data class CambioEstado(val pedidoId: Int, val estado: EstadoVivo) : MensajeServidor

    @Serializable @SerialName("aviso")
    data class Aviso(val texto: String) : MensajeServidor
}

// Lo que la app manda al servidor
@Serializable
sealed interface MensajeCliente {
    @Serializable @SerialName("crear")
    data class CrearPedido(val mesa: Int, val platos: List<String>) : MensajeCliente

    @Serializable @SerialName("avanzar")
    data class Avanzar(val pedidoId: Int) : MensajeCliente
}

@Serializable
data class PedidoVivo(val id: Int, val mesa: Int, val platos: List<String>, val estado: EstadoVivo)

@Serializable
enum class EstadoVivo { PENDIENTE, EN_COCINA, LISTO, ENTREGADO }
```

Con una `sealed interface` serializable, el JSON lleva un campo `"type"` que dice qué caso es:

```json
{"type":"estado","pedidoId":7,"estado":"LISTO"}
```

### 4.1 Enseñarle JSON a la conexión

```kotlin
val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

val cliente = HttpClient(OkHttp) {
    install(WebSockets) {
        contentConverter = KotlinxWebsocketSerializationConverter(json)
    }
}
```

Y ahora envías y recibes **objetos**:

```kotlin
cliente.webSocket("ws://10.0.2.2:8080/cocina") {
    sendSerialized<MensajeCliente>(MensajeCliente.CrearPedido(mesa = 4, platos = listOf("Ajiaco")))

    while (true) {
        when (val m = receiveDeserialized<MensajeServidor>()) {
            is MensajeServidor.Inicial -> println("Hay ${m.pedidos.size} pedidos")
            is MensajeServidor.PedidoNuevo -> println("Nuevo: mesa ${m.pedido.mesa}")
            is MensajeServidor.CambioEstado -> println("Pedido ${m.pedidoId} → ${m.estado}")
            is MensajeServidor.Aviso -> println(m.texto)
        }
    }
}
```

Fíjate en `sendSerialized<MensajeCliente>(…)`: indicamos el tipo **padre** para que el JSON incluya el `"type"`. `receiveDeserialized` lanza una excepción cuando la conexión se cierra, y eso termina el `while`.

---

## 5. Convertir la conexión en un `Flow`

En MVVM, la pantalla no debería saber de sockets. El repositorio expone un **`Flow` de mensajes** ([Flows](40-kotlin-flows.md)):

```kotlin
class CocinaSocket @Inject constructor(
    private val cliente: HttpClient,
) {
    private val salida = Channel<MensajeCliente>(Channel.BUFFERED)   // cola de envíos

    /** Mientras alguien lo recolecte, la conexión está abierta. */
    fun mensajes(): Flow<MensajeServidor> = channelFlow {
        cliente.webSocket(URL) {
            val envios = launch {
                for (m in salida) sendSerialized<MensajeCliente>(m)      // lo que pidamos enviar
            }
            try {
                while (true) send(receiveDeserialized<MensajeServidor>())  // lo que llegue → al Flow
            } finally {
                envios.cancel()
            }
        }
    }

    suspend fun enviar(m: MensajeCliente) = salida.send(m)

    private companion object {
        const val URL = "ws://10.0.2.2:8080/cocina"
    }
}
```

- `channelFlow` permite emitir desde dentro de la sesión del WebSocket.
- El `Flow` es **frío**: la conexión se abre cuando alguien llama a `collect` y se cierra cuando deja de hacerlo.
- Los envíos pasan por un `Channel` para poder enviar desde fuera (desde el ViewModel) mientras otra corrutina escucha.

---

## 6. Reconexión automática y estado de la conexión

Los celulares pierden señal todo el tiempo: el mesero entra a la cámara fría, el wifi se cae... La conexión **se va a cortar**. Hay que reconectar solo, esperando cada vez un poco más (*backoff*).

### 6.1 Estado de la conexión

```kotlin
sealed interface Conexion {
    data object Conectando : Conexion
    data object Conectada : Conexion
    data class Reintentando(val intento: Long, val enSegundos: Int) : Conexion
}
```

### 6.2 `retryWhen` con espera creciente

```kotlin
class CocinaSocket @Inject constructor(private val cliente: HttpClient) {

    private val salida = Channel<MensajeCliente>(Channel.BUFFERED)
    private val _conexion = MutableStateFlow<Conexion>(Conexion.Conectando)
    val conexion: StateFlow<Conexion> = _conexion.asStateFlow()

    fun mensajes(): Flow<MensajeServidor> = channelFlow {
        _conexion.value = Conexion.Conectando
        cliente.webSocket(URL) {
            _conexion.value = Conexion.Conectada
            val envios = launch { for (m in salida) sendSerialized<MensajeCliente>(m) }
            try {
                while (true) send(receiveDeserialized<MensajeServidor>())
            } finally {
                envios.cancel()
            }
        }
        throw IOException("El servidor cerró la conexión")    // un cierre normal también reintenta
    }.retryWhen { causa, intento ->
        if (causa is CancellationException) return@retryWhen false
        val espera = minOf(30, 1 shl intento.toInt().coerceAtMost(5))   // 1, 2, 4, 8, 16, 30 s
        _conexion.value = Conexion.Reintentando(intento + 1, espera)
        delay(espera * 1_000L)
        true
    }

    suspend fun enviar(m: MensajeCliente) = salida.send(m)

    private companion object { const val URL = "ws://10.0.2.2:8080/cocina" }
}
```

`retryWhen` vuelve a ejecutar **todo** el `channelFlow` (una conexión nueva) cada vez que hay un error, y espera 1, 2, 4, 8… hasta 30 segundos entre intentos. Así no saturas el servidor cuando está caído.

> Al reconectar, el servidor debería mandar de nuevo el **estado completo** (`Inicial`), porque mientras estabas desconectado pudieron pasar cosas.

### 6.3 Mantener viva la línea: ping

Con OkHttp, el intervalo de ping se configura en el motor:

```kotlin
val cliente = HttpClient(OkHttp) {
    engine {
        preconfigured = OkHttpClient.Builder()
            .pingInterval(20, TimeUnit.SECONDS)   // si no hay pong, la conexión se da por muerta
            .build()
    }
    install(WebSockets) { contentConverter = KotlinxWebsocketSerializationConverter(json) }
}
```

Sin ping, una conexión "zombi" (el wifi cambió, el servidor se reinició) puede tardar minutos en notarse.

---

## 7. Autenticación

El WebSocket **no** usa tu sesión de Retrofit automáticamente. Manda el token al conectar:

```kotlin
cliente.webSocket(
    urlString = URL,
    request = {
        header(HttpHeaders.Authorization, "Bearer ${sesion.token()}")
    },
) { /* … */ }
```

Si el servidor rechaza el token, la conexión falla en el *handshake* con una excepción. No reintentes infinitamente en ese caso: lleva al login.

> Nunca mandes el token en la URL (`?token=…`): queda guardado en los logs de los servidores.

---

## 8. El ciclo de vida: abrir solo mientras se ve la pantalla

Gracias a que el `Flow` es frío, el ViewModel controla cuándo se abre:

```kotlin
val pedidos: StateFlow<List<PedidoVivo>> = socket.mensajes()
    .scan(emptyList<PedidoVivo>()) { lista, m -> aplicar(lista, m) }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
```

Con `collectAsStateWithLifecycle()` en la pantalla:

- La pantalla se ve → se recolecta → **se abre la conexión**.
- La app va a segundo plano → se deja de recolectar → a los 5 s **se cierra**.
- Si giras el teléfono, esos 5 s evitan cerrar y abrir de nuevo.

Es exactamente lo que quieres para no gastar batería. Si de verdad necesitas la conexión con la app en segundo plano (rara vez), necesitarías un *foreground service* ([Alarmas y segundo plano](29-alarmas-segundo-plano.md)). Casi siempre, FCM es mejor para eso.

---

## 9. Un servidor de prueba con Ktor

Para practicar, monta un servidor pequeño en tu computador. Crea un proyecto **Kotlin JVM** aparte en IntelliJ IDEA (o usa el generador de [start.ktor.io](https://start.ktor.io)).

```kotlin
// build.gradle.kts del servidor
plugins {
    kotlin("jvm") version "2.4.21"
    kotlin("plugin.serialization") version "2.4.21"
    application
}

application { mainClass.set("ServidorKt") }

dependencies {
    implementation("io.ktor:ktor-server-netty:3.6.2")
    implementation("io.ktor:ktor-server-websockets:3.6.2")
    implementation("io.ktor:ktor-serialization-kotlinx-json:3.6.2")
    implementation("ch.qos.logback:logback-classic:1.5.18")
}
```

> Usa la misma versión de Kotlin que tu app. Copia también los archivos de mensajes (`MensajeServidor`, `MensajeCliente`, `PedidoVivo`, `EstadoVivo`) al servidor. Con [Kotlin Multiplatform](https://kotlinlang.org/docs/multiplatform.html) podrías compartirlos en un solo módulo.

```kotlin
// src/main/kotlin/Servidor.kt
fun main() {
    val json = Json { encodeDefaults = true; ignoreUnknownKeys = true }
    val pedidos = MutableStateFlow<List<PedidoVivo>>(emptyList())
    val eventos = MutableSharedFlow<MensajeServidor>()          // lo que se manda a TODOS
    var siguienteId = 1

    embeddedServer(Netty, port = 8080) {
        install(WebSockets) {
            contentConverter = KotlinxWebsocketSerializationConverter(json)
            pingPeriod = 15.seconds
            timeout = 15.seconds
        }
        routing {
            webSocket("/cocina") {
                sendSerialized<MensajeServidor>(MensajeServidor.Inicial(pedidos.value))   // el estado completo
                val reenvio = launch { eventos.collect { sendSerialized<MensajeServidor>(it) } }

                try {
                    while (true) {
                        when (val m = receiveDeserialized<MensajeCliente>()) {
                            is MensajeCliente.CrearPedido -> {
                                val nuevo = PedidoVivo(siguienteId++, m.mesa, m.platos, EstadoVivo.PENDIENTE)
                                pedidos.update { it + nuevo }
                                eventos.emit(MensajeServidor.PedidoNuevo(nuevo))
                            }
                            is MensajeCliente.Avanzar -> {
                                val actual = pedidos.value.find { it.id == m.pedidoId } ?: continue
                                val siguiente = EstadoVivo.entries.getOrNull(actual.estado.ordinal + 1) ?: continue
                                pedidos.update { lista -> lista.map { if (it.id == m.pedidoId) it.copy(estado = siguiente) else it } }
                                eventos.emit(MensajeServidor.CambioEstado(m.pedidoId, siguiente))
                            }
                        }
                    }
                } catch (e: ClosedReceiveChannelException) {
                    // el cliente se fue
                } finally {
                    reenvio.cancel()
                }
            }
        }
    }.start(wait = true)
}
```

Ejecuta `./gradlew run` y el servidor queda en `ws://localhost:8080/cocina`, que desde el emulador es `ws://10.0.2.2:8080/cocina`. Desde un celular real, usa la IP de tu PC en el wifi (por ejemplo `ws://192.168.1.20:8080/cocina`) y añádela al `network_security_config`.

> Este servidor guarda todo en memoria y no tiene seguridad: es solo para aprender. `siguienteId++` no es seguro con muchas conexiones a la vez; en uno real usarías una base de datos.

---

## 10. Alternativa: OkHttp directo

Si ya tienes OkHttp y no quieres Ktor, OkHttp trae WebSockets con *listeners*. Lo envuelves en un `callbackFlow` ([Flows](40-kotlin-flows.md)):

```kotlin
fun OkHttpClient.mensajes(url: String): Flow<String> = callbackFlow {
    val socket = newWebSocket(
        Request.Builder().url(url).build(),
        object : WebSocketListener() {
            override fun onMessage(webSocket: WebSocket, text: String) { trySend(text) }
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) { close(t) }
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) { close() }
        }
    )
    awaitClose { socket.close(1000, "Adiós") }
}
```

Funciona igual de bien. Ktor gana en que todo es `suspend` y en que sirve también para el servidor y para Kotlin Multiplatform.

---

## 11. Proyecto: Cocina en vivo

- La **tablet de la cocina** ve todos los pedidos y los avanza: Pendiente → En cocina → Listo.
- Los **celulares de los meseros** crean pedidos y ven al instante cuando uno queda **Listo**.
- Arriba, un aviso dice si la conexión está bien o reintentando.

### 11.1 El cliente en Hilt

```kotlin
// di/RedModule.kt
@Module
@InstallIn(SingletonComponent::class)
object RedModule {

    @Provides @Singleton
    fun json(): Json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    @Provides @Singleton
    fun clienteKtor(json: Json): HttpClient = HttpClient(OkHttp) {
        engine {
            preconfigured = OkHttpClient.Builder().pingInterval(20, TimeUnit.SECONDS).build()
        }
        install(WebSockets) { contentConverter = KotlinxWebsocketSerializationConverter(json) }
        install(Logging) { level = LogLevel.INFO }
    }
}
```

`CocinaSocket` (sección 6.2) lleva `@Inject constructor`, y lo marcamos `@Singleton` para que toda la app comparta la misma cola de envíos.

### 11.2 El ViewModel

```kotlin
data class CocinaVivoUi(
    val pedidos: List<PedidoVivo> = emptyList(),
    val conexion: Conexion = Conexion.Conectando,
)

@HiltViewModel
class CocinaVivoViewModel @Inject constructor(
    private val socket: CocinaSocket,
) : ViewModel() {

    private val avisos = MutableSharedFlow<String>()
    val eventos: SharedFlow<String> = avisos.asSharedFlow()

    private val pedidos = socket.mensajes()
        .onEach { m -> if (m is MensajeServidor.CambioEstado && m.estado == EstadoVivo.LISTO) avisos.emit("Pedido ${m.pedidoId} listo 🔔") }
        .scan(emptyList<PedidoVivo>()) { lista, m -> aplicar(lista, m) }

    val estado: StateFlow<CocinaVivoUi> = combine(pedidos, socket.conexion) { lista, con ->
        CocinaVivoUi(lista.sortedBy { it.estado.ordinal }, con)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), CocinaVivoUi())

    fun crear(mesa: Int, platos: List<String>) = viewModelScope.launch {
        socket.enviar(MensajeCliente.CrearPedido(mesa, platos))
    }

    fun avanzar(id: Int) = viewModelScope.launch { socket.enviar(MensajeCliente.Avanzar(id)) }

    private fun aplicar(lista: List<PedidoVivo>, m: MensajeServidor): List<PedidoVivo> = when (m) {
        is MensajeServidor.Inicial -> m.pedidos
        is MensajeServidor.PedidoNuevo -> lista + m.pedido
        is MensajeServidor.CambioEstado -> lista.map { if (it.id == m.pedidoId) it.copy(estado = m.estado) else it }
        is MensajeServidor.Aviso -> lista
    }
}
```

`scan` va construyendo la lista a partir de cada mensaje: es como un `fold` que emite cada paso. El `when` sin `else` nos obliga a manejar cada mensaje nuevo que añadamos.

### 11.3 La pantalla

```kotlin
@Composable
fun CocinaVivoScreen(viewModel: CocinaVivoViewModel = hiltViewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(Unit) {
        viewModel.eventos.collect { snackbar.showSnackbar(it) }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = {
            ExtendedFloatingActionButton(
                onClick = { viewModel.crear(mesa = (1..20).random(), platos = listOf("Ajiaco", "Limonada")) },
                icon = { Icon(Icons.Default.Add, null) },
                text = { Text("Pedido") },
            )
        },
    ) { padding ->
        Column(Modifier.padding(padding)) {
            BarraConexion(estado.conexion)
            LazyColumn(contentPadding = PaddingValues(12.dp)) {
                items(estado.pedidos, key = { it.id }) { p ->
                    ListItem(
                        headlineContent = { Text("Mesa ${p.mesa} · ${p.platos.joinToString()}") },
                        supportingContent = { Text(p.estado.name.replace('_', ' ')) },
                        trailingContent = {
                            if (p.estado != EstadoVivo.ENTREGADO) {
                                FilledTonalButton(onClick = { viewModel.avanzar(p.id) }) { Text("Avanzar") }
                            }
                        },
                        modifier = Modifier.animateItem(),
                    )
                }
            }
        }
    }
}

@Composable
private fun BarraConexion(conexion: Conexion) {
    val (texto, color) = when (conexion) {
        Conexion.Conectada -> "En vivo" to MaterialTheme.colorScheme.primaryContainer
        Conexion.Conectando -> "Conectando…" to MaterialTheme.colorScheme.surfaceVariant
        is Conexion.Reintentando -> "Sin conexión. Reintento ${conexion.intento} en ${conexion.enSegundos} s" to
            MaterialTheme.colorScheme.errorContainer
    }
    Surface(color = color, modifier = Modifier.fillMaxWidth()) {
        Text(texto, Modifier.padding(8.dp), textAlign = TextAlign.Center)
    }
}
```

Abre la app en **dos emuladores** a la vez: cuando avanzas un pedido en uno, el otro cambia al instante.

### 11.4 Probarlo

El ViewModel depende de `CocinaSocket`. Para las [pruebas](47-pruebas.md), extrae una interfaz `FuenteCocina` con `mensajes()`, `conexion` y `enviar()`, y crea una implementación falsa que emita mensajes con `flowOf(…)`. Con **Turbine** compruebas que `estado` termina con la lista correcta.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Cliente para Android | `HttpClient(OkHttp) { install(WebSockets) }` |
| Conectar | `cliente.webSocket("wss://…") { … }` |
| Enviar / recibir texto | `send("…")` / `for (frame in incoming)` + `Frame.Text.readText()` |
| Mensajes tipados | `sealed interface` `@Serializable` + `KotlinxWebsocketSerializationConverter` |
| Enviar / recibir objetos | `sendSerialized<Padre>(obj)` / `receiveDeserialized<Padre>()` |
| Exponerlo a MVVM | `channelFlow { cliente.webSocket { … send(…) } }` |
| Reconectar solo | `.retryWhen { causa, intento -> delay(backoff); true }` |
| Detectar conexiones muertas | `OkHttpClient.Builder().pingInterval(…)` |
| Mandar el token | `request = { header(HttpHeaders.Authorization, "Bearer …") }` |
| Abrir solo con la pantalla visible | `stateIn(WhileSubscribed(5_000))` + `collectAsStateWithLifecycle` |
| Servidor de prueba | Ktor Server: `embeddedServer(Netty) { install(WebSockets); routing { webSocket("/…") { } } }` |

---

## Errores comunes

- **`CLEARTEXT communication not permitted`**: usas `ws://` sin el `network_security_config`. En producción usa `wss://`.
- **`localhost` desde el emulador**: `localhost` es el propio emulador. Tu PC es `10.0.2.2`.
- **Olvidar el `install(WebSockets)`**: la conexión falla al hacer el *handshake*.
- **Usar un motor sin WebSockets**: no todos los motores de Ktor lo soportan. En Android usa **OkHttp**.
- **`sendSerialized(MensajeCliente.Avanzar(…))` sin el tipo padre**: el JSON sale sin `"type"` y el servidor no sabe qué es. Usa `sendSerialized<MensajeCliente>(…)`.
- **No reconectar**: el primer túnel o ascensor deja la pantalla "muerta" para siempre.
- **Reconectar sin espera**: cientos de intentos por segundo cuando el servidor está caído. Usa *backoff*.
- **Dejar la conexión abierta en segundo plano**: gasta batería y Android la puede matar. Ciérrala con `WhileSubscribed` y usa FCM.
- **Tocar el estado de la UI desde la corrutina del socket sin `StateFlow`**: condiciones de carrera. Todo pasa por el `Flow` y `scan`.
- **No pedir el estado completo al reconectar**: te pierdes lo que pasó mientras estabas desconectado.

---

## Ejercicios

1. **Eco.** Conéctate a `wss://echo.websocket.org`, escribe un mensaje en un `TextField` y muestra la respuesta del eco en una lista.
2. **Servidor.** Monta el servidor de la sección 9 y añade un mensaje `Aviso` que se mande a todos cuando un pedido pasa a `LISTO`.
3. **Reconexión.** Apaga el servidor con la app abierta, mira la barra de "Reintentando" y vuelve a encenderlo.
4. **Chat de cocina.** Añade a los mensajes `ChatCocina(autor, texto)` en ambos sentidos y una pestaña de chat entre la cocina y los meseros.
5. **Pruebas.** Extrae la interfaz `FuenteCocina`, crea una falsa y prueba con Turbine que `CambioEstado` actualiza el pedido correcto.
6. **Proyecto.** Cuando llegue un pedido `LISTO` y la app esté en segundo plano, que el servidor también mande una push con [FCM](31-notificaciones-push-fcm.md).

---

## Fuentes

- [Ktor Client: WebSockets](https://ktor.io/docs/client-websockets.html)
- [Ktor Server: WebSockets](https://ktor.io/docs/server-websockets.html)
- [Ktor 3.6.0: novedades](https://blog.jetbrains.com/ktor/2026/09/18/ktor-3-6-0-is-now-available/)
- [Ktor: lanzamientos](https://ktor.io/docs/releases.html)
- [ktor-client-websockets en Maven Central](https://central.sonatype.com/artifact/io.ktor/ktor-client-websockets/3.5.1)
- [Configuración de seguridad de red (Android Developers)](https://developer.android.com/privacy-and-security/security-config)
- [OkHttp WebSocket](https://square.github.io/okhttp/)
- [RFC 6455: el protocolo WebSocket](https://datatracker.ietf.org/doc/html/rfc6455)
