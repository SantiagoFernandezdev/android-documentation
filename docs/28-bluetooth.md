# Bluetooth: clásico y BLE

> Cómo habla tu app con otros aparatos por Bluetooth: encender el Bluetooth, ver los dispositivos emparejados, buscar nuevos, conectarse y enviar datos.
> Vemos los **dos tipos**: el **Bluetooth clásico** (para enviar mucho dato seguido, como un chat o una impresora) y el **Bluetooth de baja energía (BLE)** (para pulseras, sensores, básculas, luces).
> Al final hacemos un **lector de ritmo cardiaco BLE** con MVVM, Hilt y `callbackFlow`, que puedes probar con otro teléfono.
> Todo viene con Android (`android.bluetooth`). No hay que añadir dependencias.

---

## 1. La idea: dos Bluetooth distintos

| | Bluetooth clásico | Bluetooth Low Energy (BLE) |
|---|---|---|
| Para qué | Mucho dato continuo: audio, impresoras, chat, módulos HC-05 | Datos pequeños de vez en cuando: sensores, relojes, luces, ESP32 |
| Gasto de batería | Alto | Muy bajo |
| Cómo se habla | Un **socket**: un tubo por el que mandas bytes (como un archivo) | **GATT**: el aparato publica *servicios* con *características* que lees, escribes o escuchas |
| Clases de Android | `BluetoothSocket`, `BluetoothServerSocket` | `BluetoothLeScanner`, `BluetoothGatt` |

Las piezas comunes a los dos:

| Pieza | Qué es |
|---|---|
| `BluetoothManager` | El servicio del sistema. Lo pides con `getSystemService`. |
| `BluetoothAdapter` | La antena de **tu** teléfono: está encendida, buscar, emparejados. |
| `BluetoothDevice` | **El otro** aparato: nombre, dirección MAC (`AA:BB:CC:11:22:33`). |

> **El emulador no tiene Bluetooth.** Para este tema necesitas un teléfono real (y, para el proyecto, un segundo teléfono o una placa como ESP32).

---

## 2. Permisos (lo más importante del tema)

Los permisos de Bluetooth cambiaron en **Android 12 (API 31)**. Antes había que pedir **ubicación** para buscar dispositivos; ahora hay permisos propios.

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- Hasta Android 11 -->
    <uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />

    <!-- Android 12 en adelante -->
    <uses-permission android:name="android.permission.BLUETOOTH_SCAN"
        android:usesPermissionFlags="neverForLocation" />
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />

    <!-- Solo si tu app se anuncia para que otros la encuentren -->
    <!-- <uses-permission android:name="android.permission.BLUETOOTH_ADVERTISE" /> -->

    <!-- Si la app funciona también sin Bluetooth, pon required="false" -->
    <uses-feature android:name="android.hardware.bluetooth" android:required="true" />
    <uses-feature android:name="android.hardware.bluetooth_le" android:required="true" />
```

| Permiso | Para | Pide diálogo |
|---|---|---|
| `BLUETOOTH_SCAN` | Buscar dispositivos | Sí ("Dispositivos cercanos") |
| `BLUETOOTH_CONNECT` | Conectarse, leer el nombre, ver emparejados, encender el Bluetooth | Sí (mismo diálogo) |
| `BLUETOOTH_ADVERTISE` | Que tu teléfono se anuncie | Sí |
| `ACCESS_FINE_LOCATION` (≤ API 30) | Buscar en Android 11 o menos | Sí |

`neverForLocation` le promete a Android que **no usas** el escaneo para saber dónde está el usuario. Así no te hace falta pedir ubicación en Android 12+. (Si lo pones, algunos *beacons* se filtran de los resultados; para apps normales no importa).

```kotlin
fun permisosBluetooth(): Array<String> =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
    } else {
        arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
    }
```

Se piden con el gestor del tema [Permisos](27-permisos.md):

```kotlin
PedirPermisos(
    SolicitudPermiso(
        permisos = permisosBluetooth().toList(),
        titulo = "Dispositivos cercanos",
        porQue = "Para encontrar y conectar tu pulsera."
    )
) { PantallaBluetooth() }
```

> Casi todas las funciones de Bluetooth están marcadas con `@RequiresPermission`. Android Studio te subraya en rojo si no compruebas el permiso. En los ejemplos ponemos `@SuppressLint("MissingPermission")` en funciones que **solo se llaman después** de haber comprobado el permiso.

---

## 3. Encender el Bluetooth

```kotlin
val bluetoothManager = context.getSystemService(BluetoothManager::class.java)
val adapter: BluetoothAdapter? = bluetoothManager.adapter   // null = el aparato no tiene Bluetooth

val encendido = adapter?.isEnabled == true
```

Tu app **no puede** encender el Bluetooth sola (desde Android 13 `adapter.enable()` ya no funciona). Le pides al usuario que lo active con un diálogo del sistema:

```kotlin
val pedirEncender = rememberLauncherForActivityResult(
    ActivityResultContracts.StartActivityForResult()
) { resultado ->
    if (resultado.resultCode == Activity.RESULT_OK) { /* encendido */ }
}

Button(onClick = {
    pedirEncender.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))
}) { Text("Encender Bluetooth") }
```

### Saber si lo apagan mientras usas la app

Android avisa con un **broadcast**. En Compose lo escuchas con un `DisposableEffect` (se registra al entrar y se quita al salir):

```kotlin
@Composable
fun rememberBluetoothEncendido(adapter: BluetoothAdapter?): State<Boolean> {
    val context = LocalContext.current
    val estado = remember { mutableStateOf(adapter?.isEnabled == true) }

    DisposableEffect(Unit) {
        val receptor = object : BroadcastReceiver() {
            override fun onReceive(c: Context, intent: Intent) {
                val nuevo = intent.getIntExtra(BluetoothAdapter.EXTRA_STATE, BluetoothAdapter.ERROR)
                estado.value = nuevo == BluetoothAdapter.STATE_ON
            }
        }
        ContextCompat.registerReceiver(
            context, receptor,
            IntentFilter(BluetoothAdapter.ACTION_STATE_CHANGED),
            ContextCompat.RECEIVER_EXPORTED      // el aviso viene del sistema
        )
        onDispose { context.unregisterReceiver(receptor) }
    }
    return estado
}
```

---

## 4. Bluetooth clásico

### 4.1 Los dispositivos emparejados

Los que el usuario ya emparejó en *Ajustes → Bluetooth* están en `bondedDevices`. No hace falta buscar.

```kotlin
@SuppressLint("MissingPermission")   // ya comprobamos BLUETOOTH_CONNECT
fun BluetoothAdapter.emparejados(): List<DispositivoBt> =
    bondedDevices.map { DispositivoBt(nombre = it.name ?: "Sin nombre", direccion = it.address) }

data class DispositivoBt(val nombre: String, val direccion: String)
```

### 4.2 Buscar dispositivos nuevos

La búsqueda clásica (*discovery*) dura unos **12 segundos**. Cada aparato encontrado llega como un broadcast `ACTION_FOUND`:

```kotlin
@SuppressLint("MissingPermission")
@Composable
fun BuscarDispositivos(adapter: BluetoothAdapter) {
    val context = LocalContext.current
    val encontrados = remember { mutableStateListOf<DispositivoBt>() }
    var buscando by remember { mutableStateOf(false) }

    DisposableEffect(Unit) {
        val receptor = object : BroadcastReceiver() {
            override fun onReceive(c: Context, intent: Intent) {
                when (intent.action) {
                    BluetoothDevice.ACTION_FOUND -> {
                        val device = IntentCompat.getParcelableExtra(
                            intent, BluetoothDevice.EXTRA_DEVICE, BluetoothDevice::class.java
                        ) ?: return
                        val nuevo = DispositivoBt(device.name ?: "Sin nombre", device.address)
                        if (encontrados.none { it.direccion == nuevo.direccion }) encontrados += nuevo
                    }
                    BluetoothAdapter.ACTION_DISCOVERY_FINISHED -> buscando = false
                }
            }
        }
        val filtro = IntentFilter().apply {
            addAction(BluetoothDevice.ACTION_FOUND)
            addAction(BluetoothAdapter.ACTION_DISCOVERY_FINISHED)
        }
        ContextCompat.registerReceiver(context, receptor, filtro, ContextCompat.RECEIVER_EXPORTED)
        onDispose {
            adapter.cancelDiscovery()
            context.unregisterReceiver(receptor)
        }
    }

    Column {
        Button(enabled = !buscando, onClick = {
            encontrados.clear()
            buscando = adapter.startDiscovery()
        }) { Text(if (buscando) "Buscando…" else "Buscar") }

        LazyColumn {
            items(encontrados, key = { it.direccion }) { d ->
                ListItem(headlineContent = { Text(d.nombre) }, supportingContent = { Text(d.direccion) })
            }
        }
    }
}
```

> `IntentCompat.getParcelableExtra` (de `androidx.core`) evita el aviso de "deprecated" de `getParcelableExtra` en Android 13+.

### 4.3 Emparejar

```kotlin
@SuppressLint("MissingPermission")
fun emparejar(device: BluetoothDevice) {
    device.createBond()   // Android muestra el diálogo del PIN
}
// El resultado llega por el broadcast BluetoothDevice.ACTION_BOND_STATE_CHANGED
```

> **Alternativa moderna:** `CompanionDeviceManager` muestra un selector del sistema con los aparatos cercanos que coinciden con un filtro. El usuario elige uno y **no necesitas `BLUETOOTH_SCAN`**. Recomendado si tu app trabaja con "su" aparato (una pulsera, una impresora).

### 4.4 Conectarse y enviar texto: `BluetoothSocket`

El Bluetooth clásico funciona como un **tubo**: abres un socket, y tienes un `InputStream` para leer y un `OutputStream` para escribir. Para módulos como HC-05/HC-06 o impresoras térmicas se usa el perfil **SPP** (puerto serie), que tiene un UUID fijo:

```kotlin
val UUID_SPP: UUID = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
```

Conectar **bloquea el hilo** varios segundos, así que siempre va en `Dispatchers.IO`:

```kotlin
class ConexionClasica(private val adapter: BluetoothAdapter) {

    private var socket: BluetoothSocket? = null

    @SuppressLint("MissingPermission")
    suspend fun conectar(direccion: String) = withContext(Dispatchers.IO) {
        adapter.cancelDiscovery()                         // buscar hace lenta la conexión
        val device = adapter.getRemoteDevice(direccion)
        socket = device.createRfcommSocketToServiceRecord(UUID_SPP).also { it.connect() }
    }

    suspend fun enviar(texto: String) = withContext(Dispatchers.IO) {
        socket?.outputStream?.apply {
            write((texto + "\n").toByteArray())
            flush()
        } ?: error("No conectado")
    }

    /** Un Flow con cada línea que llega. Termina si se corta la conexión. */
    fun mensajes(): Flow<String> = flow {
        val lector = socket?.inputStream?.bufferedReader() ?: error("No conectado")
        while (currentCoroutineContext().isActive) {
            val linea = lector.readLine() ?: break        // null = el otro lado cerró
            emit(linea)
        }
    }.flowOn(Dispatchers.IO)

    fun cerrar() {
        runCatching { socket?.close() }
        socket = null
    }
}
```

Desde el ViewModel:

```kotlin
fun conectar(direccion: String) {
    viewModelScope.launch {
        _ui.update { it.copy(estado = "Conectando…") }
        try {
            conexion.conectar(direccion)
            _ui.update { it.copy(estado = "Conectado") }
            conexion.mensajes().collect { msg -> _ui.update { it.copy(mensajes = it.mensajes + "Él: $msg") } }
            _ui.update { it.copy(estado = "Desconectado") }
        } catch (e: IOException) {
            _ui.update { it.copy(estado = "No se pudo conectar: ${e.message}") }
        }
    }
}

override fun onCleared() = conexion.cerrar()
```

### 4.5 Ser el servidor (para un chat entre dos teléfonos)

Un teléfono **escucha** y el otro **se conecta**. El que escucha usa `listenUsingRfcommWithServiceRecord` con un UUID inventado por ti (el mismo en los dos teléfonos):

```kotlin
val UUID_CHAT: UUID = UUID.fromString("8ce255c0-200a-11e0-ac64-0800200c9a66")

@SuppressLint("MissingPermission")
suspend fun esperarConexion(adapter: BluetoothAdapter): BluetoothSocket = withContext(Dispatchers.IO) {
    val servidor = adapter.listenUsingRfcommWithServiceRecord("ChatCocina", UUID_CHAT)
    try {
        servidor.accept()          // bloquea hasta que alguien se conecta
    } finally {
        servidor.close()           // solo aceptamos un cliente
    }
}
```

El otro teléfono usa `createRfcommSocketToServiceRecord(UUID_CHAT)` como en el punto 4.4. Después, los dos leen y escriben por sus streams igual.

---

## 5. Bluetooth Low Energy (BLE)

### 5.1 Cómo está organizado un aparato BLE (GATT)

Un aparato BLE (el *periférico*) es como una pequeña base de datos:

```
Pulsera (periférico)
├── Servicio "Heart Rate" (0x180D)
│   ├── Característica "Heart Rate Measurement" (0x2A37)  → notify
│   │   └── Descriptor CCCD (0x2902)  → activar avisos
│   └── Característica "Body Sensor Location" (0x2A38)    → read
└── Servicio "Battery" (0x180F)
    └── Característica "Battery Level" (0x2A19)           → read, notify
```

| Palabra | Qué es |
|---|---|
| **Servicio** | Un grupo de datos con un UUID (por ejemplo, batería). |
| **Característica** | Un dato concreto. Se puede **leer**, **escribir** o **notificar** (te avisa cuando cambia). |
| **Descriptor** | Configuración de una característica. El más usado es el **CCCD** (`0x2902`), que activa las notificaciones. |
| **UUID corto** | Los servicios estándar usan 16 bits: `0x180D` es en realidad `0000180D-0000-1000-8000-00805F9B34FB`. |

```kotlin
fun uuidCorto(corto: Int): UUID =
    UUID.fromString("0000%04X-0000-1000-8000-00805F9B34FB".format(corto))

val SERVICIO_PULSO = uuidCorto(0x180D)
val CARACT_PULSO = uuidCorto(0x2A37)
val CCCD = uuidCorto(0x2902)
val SERVICIO_BATERIA = uuidCorto(0x180F)
val CARACT_BATERIA = uuidCorto(0x2A19)
```

### 5.2 Escanear

```kotlin
val scanner = adapter.bluetoothLeScanner

val callback = object : ScanCallback() {
    override fun onScanResult(callbackType: Int, result: ScanResult) {
        val nombre = result.scanRecord?.deviceName ?: "Sin nombre"
        val mac = result.device.address
        val rssi = result.rssi              // fuerza de la señal: -40 cerca, -90 lejos
    }
    override fun onScanFailed(errorCode: Int) { /* 1 = ya escaneando, 2 = demasiados escaneos */ }
}

scanner.startScan(callback)
// ... ¡acuérdate de parar!
scanner.stopScan(callback)
```

**Filtrar** para recibir solo lo que te interesa, y gastar menos batería:

```kotlin
val filtros = listOf(
    ScanFilter.Builder().setServiceUuid(ParcelUuid(SERVICIO_PULSO)).build()
)
val ajustes = ScanSettings.Builder()
    .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)   // rápido mientras la pantalla está abierta
    .build()

scanner.startScan(filtros, ajustes, callback)
```

> **Límite de Android:** si empiezas y paras el escaneo **más de 5 veces en 30 segundos**, Android deja de darte resultados un rato (sin error). Escanea durante 10-15 segundos y para.

### 5.3 Escanear con un `Flow` (`callbackFlow`)

Los callbacks son incómodos en MVVM. `callbackFlow` convierte un callback en un `Flow`: cada resultado se emite con `trySend`, y `awaitClose` para el escaneo cuando alguien deja de escuchar.

```kotlin
@SuppressLint("MissingPermission")
fun BluetoothLeScanner.escanear(filtros: List<ScanFilter> = emptyList()): Flow<ScanResult> = callbackFlow {
    val callback = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            trySend(result)
        }
        override fun onScanFailed(errorCode: Int) {
            close(IllegalStateException("Error de escaneo $errorCode"))
        }
    }
    val ajustes = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build()
    startScan(filtros, ajustes, callback)

    awaitClose { stopScan(callback) }          // se ejecuta al cancelar el collect
}
```

Ahora en el ViewModel puedes hacer `escanear().take(...)`, `timeout`, `distinctBy`... y al cancelar el `Job`, el escaneo se para solo.

### 5.4 Conectarse: `connectGatt`

```kotlin
val gatt: BluetoothGatt = device.connectGatt(
    context,
    false,                          // autoConnect: false = conectar ya
    gattCallback,
    BluetoothDevice.TRANSPORT_LE
)
```

Todo lo que pasa llega al `BluetoothGattCallback`, en orden:

```kotlin
val gattCallback = object : BluetoothGattCallback() {

    // 1. Conectado o desconectado
    override fun onConnectionStateChange(gatt: BluetoothGatt, status: Int, newState: Int) {
        if (newState == BluetoothProfile.STATE_CONNECTED) {
            gatt.discoverServices()            // 2. Preguntar qué servicios tiene
        } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
            gatt.close()                       // liberar SIEMPRE
        }
    }

    // 3. Ya conocemos los servicios
    override fun onServicesDiscovered(gatt: BluetoothGatt, status: Int) {
        val pulso = gatt.getService(SERVICIO_PULSO)?.getCharacteristic(CARACT_PULSO)
    }

    // 4. Respuesta a una lectura (Android 13+)
    override fun onCharacteristicRead(
        gatt: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray, status: Int
    ) { }

    // 5. Llega una notificación (Android 13+)
    override fun onCharacteristicChanged(
        gatt: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray
    ) { }
}
```

> **Android 13 cambió las firmas.** Los métodos nuevos reciben `value: ByteArray` directamente. Los viejos (sin `value`, leyendo `characteristic.value`) siguen llamándose en Android 12 o menos. Si tu `minSdk` es menor que 33, **implementa los dos** y que ambos llamen a la misma función.

### 5.5 Leer, escribir y activar notificaciones

```kotlin
@SuppressLint("MissingPermission")
fun leerBateria(gatt: BluetoothGatt) {
    val c = gatt.getService(SERVICIO_BATERIA)?.getCharacteristic(CARACT_BATERIA) ?: return
    gatt.readCharacteristic(c)            // la respuesta llega a onCharacteristicRead
}

@SuppressLint("MissingPermission")
fun escribir(gatt: BluetoothGatt, c: BluetoothGattCharacteristic, datos: ByteArray) {
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
        gatt.writeCharacteristic(c, datos, BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT)
    } else {
        @Suppress("DEPRECATION")
        c.value = datos
        @Suppress("DEPRECATION")
        gatt.writeCharacteristic(c)
    }
}

@SuppressLint("MissingPermission")
fun activarNotificaciones(gatt: BluetoothGatt, c: BluetoothGattCharacteristic) {
    gatt.setCharacteristicNotification(c, true)                 // 1. en tu teléfono
    val cccd = c.getDescriptor(CCCD) ?: return
    val valor = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
        gatt.writeDescriptor(cccd, valor)                       // 2. en el aparato
    } else {
        @Suppress("DEPRECATION")
        cccd.value = valor
        @Suppress("DEPRECATION")
        gatt.writeDescriptor(cccd)
    }
}
```

> **Una operación cada vez.** GATT no acepta dos lecturas/escrituras a la vez: si lanzas la segunda antes de que llegue la respuesta de la primera, se pierde (devuelve `false` o un error 201). En apps grandes se usa una **cola** de operaciones o un `Mutex` + esperar al callback.

### 5.6 Leer los bytes

Los datos BLE llegan como `ByteArray`. Cada característica estándar tiene su formato. El ritmo cardiaco (`0x2A37`):

- **Byte 0 (flags):** si el bit 0 vale 0, el pulso ocupa 1 byte; si vale 1, ocupa 2 bytes.
- **Byte 1 (y 2):** el pulso en latidos por minuto.

```kotlin
fun leerPulso(valor: ByteArray): Int {
    val flags = valor[0].toInt()
    val dosBytes = flags and 0x01 != 0
    return if (dosBytes) {
        (valor[1].toInt() and 0xFF) or ((valor[2].toInt() and 0xFF) shl 8)   // little endian
    } else {
        valor[1].toInt() and 0xFF
    }
}

fun leerBateria(valor: ByteArray): Int = valor[0].toInt() and 0xFF   // 0..100
```

> `and 0xFF` es necesario porque en Kotlin `Byte` va de -128 a 127. Un byte `0xC8` (200) se leería como -56 sin él.

---

## 6. Proyecto: monitor de ritmo cardiaco BLE (MVVM + Hilt)

Una app que busca pulseras o sensores con el servicio de ritmo cardiaco, se conecta, muestra las pulsaciones en vivo y el nivel de batería.

**¿No tienes una pulsera?** Instala **nRF Connect** (de Nordic) en otro teléfono. En la pestaña *Advertiser* / *Server* puedes crear un servidor GATT con el servicio *Heart Rate* y enviar valores. También sirve un ESP32 con el ejemplo `BLE_server`.

```
data/bluetooth/
├── BleRepository.kt
└── BleModule.kt
presentation/pulso/
├── PulsoUiState.kt
├── PulsoViewModel.kt
└── PulsoScreen.kt
```

### `data/bluetooth/BleRepository.kt`

El repositorio esconde todo lo de GATT y expone `Flow` y funciones `suspend`.

```kotlin
data class DispositivoBle(val nombre: String, val direccion: String, val rssi: Int)

sealed interface EventoBle {
    data object Conectado : EventoBle
    data object Desconectado : EventoBle
    data class Pulso(val bpm: Int) : EventoBle
    data class Bateria(val porcentaje: Int) : EventoBle
}

@Singleton
@SuppressLint("MissingPermission")     // la pantalla solo llega aquí con permisos concedidos
class BleRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val adapter = context.getSystemService(BluetoothManager::class.java)?.adapter

    val disponible: Boolean get() = adapter != null
    val encendido: Boolean get() = adapter?.isEnabled == true

    fun buscar(): Flow<DispositivoBle> {
        val scanner = adapter?.bluetoothLeScanner ?: return emptyFlow()
        val filtro = ScanFilter.Builder().setServiceUuid(ParcelUuid(SERVICIO_PULSO)).build()
        return scanner.escanear(listOf(filtro)).map {
            DispositivoBle(
                nombre = it.scanRecord?.deviceName ?: "Sensor sin nombre",
                direccion = it.device.address,
                rssi = it.rssi
            )
        }
    }

    /** Conecta y emite eventos mientras alguien escuche. Al cancelar, desconecta. */
    fun conectar(direccion: String): Flow<EventoBle> = callbackFlow {
        val device = adapter?.getRemoteDevice(direccion) ?: run { close(); return@callbackFlow }

        val callback = object : BluetoothGattCallback() {
            override fun onConnectionStateChange(gatt: BluetoothGatt, status: Int, newState: Int) {
                when (newState) {
                    BluetoothProfile.STATE_CONNECTED -> {
                        trySend(EventoBle.Conectado)
                        gatt.discoverServices()
                    }
                    BluetoothProfile.STATE_DISCONNECTED -> {
                        trySend(EventoBle.Desconectado)
                        close()
                    }
                }
            }

            override fun onServicesDiscovered(gatt: BluetoothGatt, status: Int) {
                // Primero leemos la batería; al responder, activamos el pulso (una cosa cada vez)
                val bateria = gatt.getService(SERVICIO_BATERIA)?.getCharacteristic(CARACT_BATERIA)
                if (bateria != null) gatt.readCharacteristic(bateria) else activarPulso(gatt)
            }

            override fun onCharacteristicRead(
                gatt: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray, status: Int
            ) {
                if (c.uuid == CARACT_BATERIA && value.isNotEmpty()) trySend(EventoBle.Bateria(leerBateria(value)))
                activarPulso(gatt)
            }

            override fun onCharacteristicChanged(
                gatt: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray
            ) {
                if (c.uuid == CARACT_PULSO) trySend(EventoBle.Pulso(leerPulso(value)))
            }

            // Android 12 o menos: los métodos viejos
            @Deprecated("API < 33")
            override fun onCharacteristicRead(gatt: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
                @Suppress("DEPRECATION") onCharacteristicRead(gatt, c, c.value ?: byteArrayOf(), status)
            }

            @Deprecated("API < 33")
            override fun onCharacteristicChanged(gatt: BluetoothGatt, c: BluetoothGattCharacteristic) {
                @Suppress("DEPRECATION") onCharacteristicChanged(gatt, c, c.value ?: byteArrayOf())
            }
        }

        val gatt = device.connectGatt(context, false, callback, BluetoothDevice.TRANSPORT_LE)

        awaitClose {
            gatt.disconnect()
            gatt.close()
        }
    }

    private fun activarPulso(gatt: BluetoothGatt) {
        val c = gatt.getService(SERVICIO_PULSO)?.getCharacteristic(CARACT_PULSO) ?: return
        activarNotificaciones(gatt, c)
    }
}
```

### `presentation/pulso/PulsoUiState.kt`

```kotlin
data class PulsoUiState(
    val buscando: Boolean = false,
    val encontrados: List<DispositivoBle> = emptyList(),
    val conectadoA: String? = null,
    val conectando: Boolean = false,
    val bpm: Int? = null,
    val historial: List<Int> = emptyList(),      // para una gráfica con Canvas
    val bateria: Int? = null,
    val error: String? = null
)
```

### `presentation/pulso/PulsoViewModel.kt`

```kotlin
@HiltViewModel
class PulsoViewModel @Inject constructor(
    private val ble: BleRepository
) : ViewModel() {

    private val _ui = MutableStateFlow(PulsoUiState())
    val ui: StateFlow<PulsoUiState> = _ui.asStateFlow()

    private var busqueda: Job? = null
    private var conexion: Job? = null

    fun buscar() {
        if (!ble.encendido) {
            _ui.update { it.copy(error = "Enciende el Bluetooth") }
            return
        }
        busqueda?.cancel()
        _ui.update { it.copy(buscando = true, encontrados = emptyList(), error = null) }
        busqueda = viewModelScope.launch {
            withTimeoutOrNull(15_000) {                         // buscar solo 15 segundos
                ble.buscar().collect { d ->
                    _ui.update { s ->
                        val lista = (s.encontrados.filterNot { it.direccion == d.direccion } + d)
                            .sortedByDescending { it.rssi }   // los más cercanos arriba
                        s.copy(encontrados = lista)
                    }
                }
            }
            _ui.update { it.copy(buscando = false) }
        }
    }

    fun conectar(d: DispositivoBle) {
        busqueda?.cancel()
        conexion?.cancel()
        _ui.update { it.copy(buscando = false, conectando = true, conectadoA = d.nombre) }
        conexion = viewModelScope.launch {
            ble.conectar(d.direccion).collect { evento ->
                _ui.update { s ->
                    when (evento) {
                        EventoBle.Conectado -> s.copy(conectando = false)
                        EventoBle.Desconectado -> s.copy(conectadoA = null, bpm = null, conectando = false)
                        is EventoBle.Bateria -> s.copy(bateria = evento.porcentaje)
                        is EventoBle.Pulso -> s.copy(bpm = evento.bpm, historial = (s.historial + evento.bpm).takeLast(60))
                    }
                }
            }
        }
    }

    fun desconectar() {
        conexion?.cancel()                // awaitClose cierra el GATT
        _ui.update { PulsoUiState() }
    }

    fun errorMostrado() = _ui.update { it.copy(error = null) }
}
```

Fíjate: **cancelar el `Job`** es todo lo que hay que hacer para parar el escaneo o desconectar. `awaitClose` se encarga del resto. Y cuando el ViewModel se destruye, `viewModelScope` cancela todo solo.

### `presentation/pulso/PulsoScreen.kt`

```kotlin
@Composable
fun PulsoRoute(viewModel: PulsoViewModel = hiltViewModel()) {
    PedirPermisos(
        SolicitudPermiso(permisosBluetooth().toList(), "Dispositivos cercanos", "Para encontrar tu sensor de pulso.")
    ) {
        val ui by viewModel.ui.collectAsStateWithLifecycle()
        PulsoScreen(ui, viewModel::buscar, viewModel::conectar, viewModel::desconectar)
    }
}

@Composable
fun PulsoScreen(
    ui: PulsoUiState,
    onBuscar: () -> Unit,
    onConectar: (DispositivoBle) -> Unit,
    onDesconectar: () -> Unit
) {
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        if (ui.conectadoA == null) {
            Button(onClick = onBuscar, enabled = !ui.buscando, modifier = Modifier.fillMaxWidth()) {
                Text(if (ui.buscando) "Buscando…" else "Buscar sensores")
            }
            if (ui.buscando) LinearProgressIndicator(Modifier.fillMaxWidth())
            ui.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }

            LazyColumn {
                items(ui.encontrados, key = { it.direccion }) { d ->
                    ListItem(
                        headlineContent = { Text(d.nombre) },
                        supportingContent = { Text("${d.direccion} · ${d.rssi} dBm") },
                        leadingContent = { Icon(Icons.Default.Bluetooth, null) },
                        modifier = Modifier.clickable { onConectar(d) }
                    )
                }
            }
        } else {
            Text(ui.conectadoA, style = MaterialTheme.typography.titleLarge)
            if (ui.conectando) CircularProgressIndicator()
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Default.Favorite, null, tint = Color(0xFFE53935), modifier = Modifier.size(48.dp))
                Spacer(Modifier.width(12.dp))
                Text(ui.bpm?.toString() ?: "--", style = MaterialTheme.typography.displayLarge)
                Text(" lpm", style = MaterialTheme.typography.titleMedium)
            }
            ui.bateria?.let { Text("Batería del sensor: $it %") }
            GraficaPulso(ui.historial, Modifier.fillMaxWidth().height(160.dp))
            OutlinedButton(onClick = onDesconectar) { Text("Desconectar") }
        }
    }
}

@Composable
fun GraficaPulso(valores: List<Int>, modifier: Modifier = Modifier) {
    val color = MaterialTheme.colorScheme.primary
    Canvas(modifier) {
        if (valores.size < 2) return@Canvas
        val min = 40f; val max = 200f
        val paso = size.width / (valores.size - 1)
        val camino = Path()
        valores.forEachIndexed { i, v ->
            val x = i * paso
            val y = size.height - (v - min) / (max - min) * size.height
            if (i == 0) camino.moveTo(x, y) else camino.lineTo(x, y)
        }
        drawPath(camino, color, style = Stroke(width = 4f, cap = StrokeCap.Round))
    }
}
```

> La gráfica usa lo que viste en [Canvas](23-canvas.md).

---

## 7. Qué hacer si quieres seguir conectado con la app cerrada

Una conexión BLE vive mientras vive tu proceso. Si el usuario sale de la app, Android puede matarla. Para mantenerla (por ejemplo, registrar el pulso durante una carrera) necesitas un **servicio en primer plano** de tipo `connectedDevice`. Lo explica el tema [Alarmas y segundo plano](29-alarmas-segundo-plano.md).

---

## Resumen en una tabla

| Quiero… | Clásico | BLE |
|---|---|---|
| Permisos (Android 12+) | `BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT` | Los mismos |
| Permisos (Android 11−) | `ACCESS_FINE_LOCATION` | El mismo |
| Encender | `Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE)` | El mismo |
| Ver emparejados | `adapter.bondedDevices` | (normalmente no se empareja) |
| Buscar | `adapter.startDiscovery()` + broadcast `ACTION_FOUND` | `bluetoothLeScanner.startScan(callback)` |
| Conectar | `device.createRfcommSocketToServiceRecord(uuid).connect()` | `device.connectGatt(context, false, callback)` |
| Enviar | `socket.outputStream.write(bytes)` | `gatt.writeCharacteristic(c, bytes, tipo)` |
| Recibir | `socket.inputStream.read()` | Notificaciones: `setCharacteristicNotification` + CCCD |
| Cerrar | `socket.close()` | `gatt.disconnect()` + `gatt.close()` |
| Llevarlo a MVVM | `flow { }` + `Dispatchers.IO` | `callbackFlow { ... awaitClose { } }` |

---

## Errores comunes

- **Probar en el emulador**: no tiene Bluetooth. Usa un teléfono real.
- **Faltan permisos en una versión**: en Android 11 o menos necesitas `ACCESS_FINE_LOCATION` **y** tener la ubicación del teléfono activada; si no, el escaneo no da resultados y tampoco da error.
- **No parar el escaneo**: gasta batería y, si arrancas otro, `onScanFailed(1)`. Usa `awaitClose { stopScan() }`.
- **Escanear y parar muchas veces seguidas**: más de 5 en 30 segundos y Android te ignora en silencio.
- **Conectar el socket en el hilo principal**: la app se congela o da `NetworkOnMainThread`-like ANR. Usa `Dispatchers.IO`.
- **No llamar a `gatt.close()`**: Android tiene un número limitado de conexiones GATT (unas 7). Si no cierras, a la octava falla con `status 133`.
- **Lanzar dos operaciones GATT seguidas**: la segunda se pierde. Espera al callback de la primera.
- **Olvidar el `and 0xFF`** al leer bytes: valores negativos raros.
- **Leer `characteristic.value` en Android 13+**: viene vacío. Usa el parámetro `value` del callback.
- **`status 133` al conectar**: error genérico. Suele arreglarse cerrando el GATT anterior, esperando un segundo y reintentando, o con `autoConnect = true`.

---

## Ejercicios

1. **Mis aparatos.** Haz una pantalla que liste los dispositivos emparejados con su nombre, dirección y tipo (`device.type`: clásico, LE o dual).
2. **Señal.** En el escáner BLE, muestra la señal (`rssi`) con 1, 2 o 3 rayitas según la distancia y actualízala en vivo.
3. **Chat.** Con el punto 4.5, haz un chat entre dos teléfonos: uno pulsa "Esperar" y el otro "Conectar".
4. **Batería en vivo.** En el proyecto, activa también las notificaciones de la batería (`0x2A19`) para que se actualice sola. Recuerda: una operación GATT cada vez.
5. **Luz LED.** Con un ESP32, crea una característica escribible y enciende/apaga un LED desde un `Switch` en Compose.
6. **Reconectar.** Si llega `Desconectado` sin que el usuario lo pidiera, reintenta conectar 3 veces con `delay(2_000)` entre intentos (pista: `retryWhen`).

---

## Fuentes

- [Bluetooth: visión general](https://developer.android.com/develop/connectivity/bluetooth)
- [Permisos de Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Configurar Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/setup)
- [Buscar dispositivos (clásico)](https://developer.android.com/develop/connectivity/bluetooth/find-bluetooth-devices)
- [Conectar dispositivos (clásico)](https://developer.android.com/develop/connectivity/bluetooth/connect-bluetooth-devices)
- [Bluetooth Low Energy: visión general](https://developer.android.com/develop/connectivity/bluetooth/ble/ble-overview)
- [Buscar dispositivos BLE](https://developer.android.com/develop/connectivity/bluetooth/ble/find-ble-devices)
- [Conectar a un servidor GATT](https://developer.android.com/develop/connectivity/bluetooth/ble/connect-gatt-server)
- [Transferir datos BLE](https://developer.android.com/develop/connectivity/bluetooth/ble/transfer-ble-data)
- [Companion Device Manager](https://developer.android.com/develop/connectivity/bluetooth/companion-device-pairing)
- [Especificación de servicios GATT (Bluetooth SIG)](https://www.bluetooth.com/specifications/specs/)
