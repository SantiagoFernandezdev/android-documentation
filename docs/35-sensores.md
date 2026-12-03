# Sensores

> El teléfono está lleno de sensores: **acelerómetro**, **giroscopio**, **magnetómetro** (brújula), **luz**, **proximidad**, **barómetro**, **contador de pasos**...
> Aprendemos a ver cuáles tiene el aparato, a **escucharlos** sin gastar batería (con `callbackFlow` y el ciclo de vida), a entender sus números y a usarlos para cosas reales: detectar que agitan el teléfono, una **brújula**, un **nivel de burbuja** y un **contador de pasos**.
> Al final, un **panel de herramientas** con MVVM, Hilt y Canvas.
> Siguiente: [Vibración y respuesta háptica](65-vibracion.md).
> Todo viene con Android (`android.hardware`). No hay que añadir dependencias.

---

## 1. La idea: el `SensorManager`

| Pieza | Qué es |
|---|---|
| `SensorManager` | El servicio del sistema que da acceso a los sensores |
| `Sensor` | Un sensor concreto (el acelerómetro de **este** teléfono) |
| `SensorEventListener` | Tu código que recibe los datos |
| `SensorEvent` | Un dato: `values` (array de números), `timestamp` y `accuracy` |

Los sensores se agrupan en tres familias:

| Familia | Sensores | Para |
|---|---|---|
| **Movimiento** | Acelerómetro, giroscopio, gravedad, aceleración lineal, vector de rotación, pasos | Agitar, inclinar, juegos, contar pasos |
| **Posición** | Magnetómetro, proximidad, orientación (vector de rotación) | Brújula, saber si el teléfono está en la oreja |
| **Ambiente** | Luz, presión, temperatura, humedad | Brillo automático, altura, el tiempo |

Algunos son **físicos** (un chip) y otros son **de software**: Android los calcula combinando varios. Por ejemplo, el *vector de rotación* mezcla acelerómetro, giroscopio y magnetómetro. Los de software suelen dar mejores datos; úsalos cuando existan.

---

## 2. Ver qué sensores hay

No todos los teléfonos tienen todos los sensores. Pregunta siempre:

```kotlin
val sm = context.getSystemService(SensorManager::class.java)

// Todos
val todos: List<Sensor> = sm.getSensorList(Sensor.TYPE_ALL)
todos.forEach { Log.d("Sensores", "${it.name} · ${it.vendor} · tipo ${it.type}") }

// Uno concreto (null si no existe)
val acelerometro: Sensor? = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
```

Si tu app **necesita** un sensor para funcionar, decláralo para que Google Play no la muestre en teléfonos sin él:

```xml
<uses-feature android:name="android.hardware.sensor.compass" android:required="true" />
<uses-feature android:name="android.hardware.sensor.stepcounter" android:required="false" />
```

---

## 3. Escuchar un sensor

### 3.1 Lo básico

```kotlin
val escucha = object : SensorEventListener {
    override fun onSensorChanged(evento: SensorEvent) {
        val x = evento.values[0]
        val y = evento.values[1]
        val z = evento.values[2]
    }
    override fun onAccuracyChanged(sensor: Sensor, precision: Int) { }
}

sm.registerListener(escucha, acelerometro, SensorManager.SENSOR_DELAY_UI)

// ¡IMPORTANTE! Cuando ya no lo necesites:
sm.unregisterListener(escucha)
```

| Velocidad | Cada cuánto (aprox.) | Para |
|---|---|---|
| `SENSOR_DELAY_NORMAL` | 200 ms (5 por segundo) | Girar la pantalla, cosas lentas |
| `SENSOR_DELAY_UI` | 60 ms (~16 por segundo) | Mostrar valores en pantalla |
| `SENSOR_DELAY_GAME` | 20 ms (50 por segundo) | Juegos, nivel de burbuja |
| `SENSOR_DELAY_FASTEST` | Lo más rápido posible | Casi nunca (gasta mucha batería) |

> **Desde Android 12**, si pides más de **200 datos por segundo** necesitas el permiso `HIGH_SAMPLING_RATE_SENSORS`. Con `GAME` o menos no hace falta.

> **Un sensor que no se desregistra sigue funcionando** con la pantalla apagada y se come la batería. Es el error número uno de este tema.

### 3.2 Como `Flow` (la forma limpia)

```kotlin
fun SensorManager.lecturas(
    tipo: Int,
    velocidad: Int = SensorManager.SENSOR_DELAY_UI
): Flow<SensorEvent> {
    val sensor = getDefaultSensor(tipo) ?: return emptyFlow()
    return callbackFlow {
        val escucha = object : SensorEventListener {
            override fun onSensorChanged(e: SensorEvent) { trySend(e) }
            override fun onAccuracyChanged(s: Sensor, a: Int) { }
        }
        registerListener(escucha, sensor, velocidad)
        awaitClose { unregisterListener(escucha) }       // se desregistra SOLO
    }.conflate()                                          // si vamos lentos, quedarse con el último
}
```

> **Cuidado:** Android **reutiliza** el objeto `SensorEvent` para el siguiente dato. Si lo guardas y lo lees más tarde, sus `values` habrán cambiado. Copia los números (`evento.values.clone()`) o conviértelos a tu propia `data class` antes de guardarlos. En el proyecto lo hacemos con `map` en el repositorio.

Ahora en el ViewModel, con `stateIn(WhileSubscribed(5_000))`, el sensor se apaga solo cuando la pantalla deja de verse. Igual que con la ubicación en [Mapas](34-mapas-ubicacion.md).

### 3.3 Directamente en Compose (para pruebas rápidas)

```kotlin
@Composable
fun rememberLuz(): State<Float?> {
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    return produceState<Float?>(initialValue = null, lifecycle) {
        val sm = context.getSystemService(SensorManager::class.java)
        lifecycle.repeatOnLifecycle(Lifecycle.State.STARTED) {    // solo mientras se ve
            sm.lecturas(Sensor.TYPE_LIGHT).collect { value = it.values[0] }
        }
    }
}

@Composable
fun MedidorLuz() {
    val lux by rememberLuz()
    Text(lux?.let { "Luz: %.0f lux".format(it) } ?: "Sin sensor de luz")
}
```

---

## 4. Los ejes del teléfono

Todos los sensores de movimiento usan los mismos ejes, con el teléfono en **vertical** y la pantalla mirándote:

```
            +Y (arriba)
             ▲
             │
             │
   ──────────┼──────────▶ +X (derecha)
            ╱
           ╱
          ▼ +Z (sale de la pantalla, hacia ti)
```

Los ejes son **del teléfono**, no de la pantalla: si giras a horizontal, X e Y **no** cambian. Si tu pantalla rota, tendrás que convertir (sección 7.3).

---

## 5. Acelerómetro: inclinar y agitar

`TYPE_ACCELEROMETER` mide la aceleración en m/s² en cada eje, **incluida la gravedad** (9,81 m/s²).

| Posición del teléfono | X | Y | Z |
|---|---|---|---|
| Plano en la mesa, pantalla arriba | 0 | 0 | +9,8 |
| De pie (vertical) | 0 | +9,8 | 0 |
| Tumbado sobre su lado izquierdo | +9,8 | 0 | 0 |
| Cayendo (caída libre) | 0 | 0 | 0 |

### 5.1 Suavizar los datos (filtro paso bajo)

Los datos crudos tiemblan mucho. Un **filtro paso bajo** mezcla el valor nuevo con el anterior para que se mueva suave:

```kotlin
class Suavizador(private val alfa: Float = 0.15f) {        // 0 = muy suave y lento, 1 = sin filtro
    private var anterior: FloatArray? = null

    fun filtrar(nuevo: FloatArray): FloatArray {
        val prev = anterior ?: return nuevo.clone().also { anterior = it }
        val r = FloatArray(nuevo.size) { i -> prev[i] + alfa * (nuevo[i] - prev[i]) }
        anterior = r
        return r
    }
}
```

### 5.2 Inclinación en grados

```kotlin
fun inclinacion(x: Float, y: Float, z: Float): Pair<Float, Float> {
    val g = sqrt(x * x + y * y + z * z)
    val haciaLados = Math.toDegrees(asin((x / g).coerceIn(-1f, 1f)).toDouble()).toFloat()     // rotar izquierda/derecha
    val haciaDelante = Math.toDegrees(asin((y / g).coerceIn(-1f, 1f)).toDouble()).toFloat()   // inclinar adelante/atrás
    return haciaLados to haciaDelante
}
```

### 5.3 Detectar que agitan el teléfono

Agitar = la fuerza total se aleja mucho de la gravedad varias veces seguidas:

```kotlin
fun SensorManager.agitones(umbral: Float = 13f, separacionMs: Long = 600): Flow<Unit> =
    lecturas(Sensor.TYPE_ACCELEROMETER, SensorManager.SENSOR_DELAY_GAME)
        .map { e -> sqrt(e.values[0].pow(2) + e.values[1].pow(2) + e.values[2].pow(2)) }
        .filter { fuerza -> fuerza > umbral }                  // la gravedad sola da ~9,8
        .map { System.currentTimeMillis() }
        .runningFold(0L to false) { (ultimo, _), ahora ->
            if (ahora - ultimo > separacionMs) ahora to true else ultimo to false
        }
        .filter { it.second }
        .map { }
```

Uso: "agita para deshacer" en el editor de pedidos.

```kotlin
LaunchedEffect(Unit) {
    sm.agitones().collect { viewModel.deshacer() }
}
```

### 5.4 Sin la gravedad: `TYPE_LINEAR_ACCELERATION`

Si solo quieres el **movimiento** (no la inclinación), usa `TYPE_LINEAR_ACCELERATION`: es el acelerómetro con la gravedad ya restada. Y `TYPE_GRAVITY` te da **solo** la gravedad (perfecto para niveles).

---

## 6. Giroscopio: qué tan rápido gira

`TYPE_GYROSCOPE` mide la **velocidad de giro** en radianes por segundo alrededor de cada eje. Quieto = 0, aunque esté inclinado.

```kotlin
sm.lecturas(Sensor.TYPE_GYROSCOPE, SensorManager.SENSOR_DELAY_GAME).collect { e ->
    val giroZ = e.values[2]           // girar el teléfono sobre la mesa, como un volante
    if (abs(giroZ) > 3f) Log.d("Giro", "¡Giro rápido!")
}
```

Para saber **hacia dónde apunta** (no qué tan rápido gira), no sumes el giroscopio a mano: usa el **vector de rotación**.

---

## 7. Orientación y brújula

### 7.1 El vector de rotación

`TYPE_ROTATION_VECTOR` combina acelerómetro, giroscopio y magnetómetro y te da la orientación completa del teléfono. Android trae funciones para convertirlo en tres ángulos:

```kotlin
data class Orientacion(val azimut: Float, val cabeceo: Float, val alabeo: Float)

fun SensorEvent.aOrientacion(): Orientacion {
    val matriz = FloatArray(9)
    SensorManager.getRotationMatrixFromVector(matriz, values)
    val angulos = FloatArray(3)
    SensorManager.getOrientation(matriz, angulos)          // en radianes
    return Orientacion(
        azimut = ((Math.toDegrees(angulos[0].toDouble()) + 360) % 360).toFloat(),   // 0 = norte
        cabeceo = Math.toDegrees(angulos[1].toDouble()).toFloat(),
        alabeo = Math.toDegrees(angulos[2].toDouble()).toFloat()
    )
}
```

| Ángulo | Qué mide | Rango |
|---|---|---|
| **Azimut** | Hacia qué punto cardinal apunta la parte de arriba del teléfono | 0° (N) … 90° (E) … 180° (S) … 270° (O) |
| **Cabeceo** (*pitch*) | Inclinación adelante/atrás | −90° … 90° |
| **Alabeo** (*roll*) | Inclinación izquierda/derecha | −180° … 180° |

> Para una brújula sin gastar mucho, existe `TYPE_GEOMAGNETIC_ROTATION_VECTOR` (sin giroscopio): menos preciso pero más barato.

### 7.2 Norte magnético y norte verdadero

El azimut apunta al **norte magnético**. En Colombia la diferencia es pequeña (unos −7° a −9°), pero en otros lugares es mayor. Para corregir, necesitas la ubicación:

```kotlin
val campo = GeomagneticField(lat.toFloat(), lng.toFloat(), altitud.toFloat(), System.currentTimeMillis())
val norteVerdadero = (azimutMagnetico + campo.declination + 360) % 360
```

### 7.3 Si la pantalla está girada

Los ejes son del teléfono. Si tu app está en horizontal, re-mapea antes de `getOrientation`:

```kotlin
val rotacion = context.display.rotation        // Surface.ROTATION_0, 90, 180, 270
val (ejeX, ejeY) = when (rotacion) {
    Surface.ROTATION_90 -> SensorManager.AXIS_Y to SensorManager.AXIS_MINUS_X
    Surface.ROTATION_180 -> SensorManager.AXIS_MINUS_X to SensorManager.AXIS_MINUS_Y
    Surface.ROTATION_270 -> SensorManager.AXIS_MINUS_Y to SensorManager.AXIS_X
    else -> SensorManager.AXIS_X to SensorManager.AXIS_Y
}
val ajustada = FloatArray(9)
SensorManager.remapCoordinateSystem(matriz, ejeX, ejeY, ajustada)
SensorManager.getOrientation(ajustada, angulos)
```

### 7.4 Calibrar la brújula

`onAccuracyChanged` te avisa de la calidad del magnetómetro. Si llega `SENSOR_STATUS_UNRELIABLE` o `ACCURACY_LOW`, muestra "Mueve el teléfono haciendo un 8 para calibrar".

---

## 8. Sensores de ambiente y proximidad

Un solo número en `values[0]`:

| Tipo | Unidad | Ejemplos |
|---|---|---|
| `TYPE_LIGHT` | lux | Oscuridad: 0 · Casa: 100-300 · Oficina: 500 · Sol: 10 000-100 000 |
| `TYPE_PROXIMITY` | cm | Casi siempre solo dos valores: `0` (algo cerca) o el máximo (`sensor.maximumRange`) |
| `TYPE_PRESSURE` | hPa | Nivel del mar: 1013 · Bogotá (2600 m): ~750 |
| `TYPE_AMBIENT_TEMPERATURE` | °C | Pocos teléfonos lo tienen |
| `TYPE_RELATIVE_HUMIDITY` | % | Pocos teléfonos lo tienen |

```kotlin
// ¿Está algo tapando el sensor (la oreja, un bolsillo)?
val cerca = e.values[0] < sensor.maximumRange

// Altura aproximada con el barómetro
val altura = SensorManager.getAltitude(SensorManager.PRESSURE_STANDARD_ATMOSPHERE, e.values[0])
```

---

## 9. Contar pasos

Dos sensores de software:

| Tipo | Qué da |
|---|---|
| `TYPE_STEP_COUNTER` | **Pasos totales desde que se encendió el teléfono** (un número que solo sube). Funciona aunque tu app esté cerrada. |
| `TYPE_STEP_DETECTOR` | Un evento **por cada paso**, en el momento. Solo mientras escuchas. |

Desde Android 10 necesitan el permiso **`ACTIVITY_RECOGNITION`** (con diálogo, ver [Permisos](27-permisos.md)):

```xml
<uses-permission android:name="android.permission.ACTIVITY_RECOGNITION" />
```

### Pasos de hoy

Como `STEP_COUNTER` cuenta desde el arranque, guarda el valor del **inicio del día** en [DataStore](06-datastore.md) y resta:

```kotlin
// pasosHoy = contadorActual - contadorAlEmpezarElDia
val total = e.values[0].toLong()
val base = baseGuardada ?: total.also { guardarBase(it) }
val hoy = (total - base).coerceAtLeast(0)
// Si el teléfono se reinició, total < base: guarda la nueva base = 0
```

> Para algo serio (historial, otras apps, relojes), usa **Health Connect**: es la base de datos de salud del sistema y te da los pasos ya calculados por día.

---

## 10. Probar en el emulador

**⋮ (Extended controls) → Virtual sensors**:

- **Device Pose**: giras un teléfono en 3D con el ratón y ves cómo cambian acelerómetro, giroscopio y magnetómetro.
- **Additional sensors**: deslizadores para luz, proximidad, presión, temperatura y humedad.

Para pasos y agitar, mejor un teléfono real.

---

## 11. Proyecto: panel de herramientas (MVVM + Hilt + Canvas)

Una pantalla con tres herramientas:

1. **Nivel de burbuja**: una burbuja que se mueve según la inclinación (para nivelar la sartén o la mesa). Vibra cuando está a nivel.
2. **Brújula**: una rosa de los vientos que gira y el texto "N 12°".
3. **Pasos de hoy** del domiciliario.

```
data/sensores/
├── LecturasSensor.kt
└── SensoresRepository.kt
presentation/herramientas/
├── HerramientasUiState.kt
├── HerramientasViewModel.kt
└── HerramientasScreen.kt
```

### `data/sensores/SensoresRepository.kt`

El repositorio convierte los `SensorEvent` (que Android reutiliza) en nuestras propias `data class`, y ya aplica el filtro.

```kotlin
data class Inclinacion(val x: Float, val y: Float)     // grados

@Singleton
class SensoresRepository @Inject constructor(
    @ApplicationContext private val context: Context,
    private val dataStore: DataStore<Preferences>
) {
    private val sm = context.getSystemService(SensorManager::class.java)

    val hayBrujula = sm.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR) != null
    val hayPasos = sm.getDefaultSensor(Sensor.TYPE_STEP_COUNTER) != null

    /** Inclinación suavizada a partir de la gravedad (o del acelerómetro si no hay sensor de gravedad). */
    fun inclinacion(): Flow<Inclinacion> {
        val tipo = if (sm.getDefaultSensor(Sensor.TYPE_GRAVITY) != null) Sensor.TYPE_GRAVITY else Sensor.TYPE_ACCELEROMETER
        val suave = Suavizador(0.12f)
        return sm.lecturas(tipo, SensorManager.SENSOR_DELAY_GAME).map { e ->
            val (x, y, z) = suave.filtrar(e.values)
            val (lados, delante) = inclinacion(x, y, z)
            Inclinacion(lados, delante)
        }
    }

    /** Azimut en grados (0 = norte magnético), suavizado teniendo en cuenta el salto 359 → 0. */
    fun rumbo(): Flow<Float> {
        var anterior: Float? = null
        return sm.lecturas(Sensor.TYPE_ROTATION_VECTOR, SensorManager.SENSOR_DELAY_UI).map { e ->
            val nuevo = e.aOrientacion().azimut
            val prev = anterior ?: nuevo
            val diferencia = ((nuevo - prev + 540) % 360) - 180          // camino más corto
            val suave = (prev + 0.2f * diferencia + 360) % 360
            anterior = suave
            suave
        }
    }

    private object Claves {
        val BASE = longPreferencesKey("pasos_base")
        val DIA = stringPreferencesKey("pasos_dia")
    }

    fun pasosHoy(): Flow<Long> = sm.lecturas(Sensor.TYPE_STEP_COUNTER, SensorManager.SENSOR_DELAY_NORMAL)
        .map { e ->
            val total = e.values[0].toLong()
            val hoy = LocalDate.now().toString()
            val prefs = dataStore.data.first()
            val base = prefs[Claves.BASE]
            if (prefs[Claves.DIA] != hoy || base == null || total < base) {   // día nuevo o reinicio
                dataStore.edit { it[Claves.BASE] = total; it[Claves.DIA] = hoy }
                0L
            } else total - base
        }
}
```

(El `Suavizador`, `inclinacion()`, `aOrientacion()` y `lecturas()` son los de las secciones anteriores; ponlos en `LecturasSensor.kt`.)

### `presentation/herramientas/HerramientasUiState.kt`

```kotlin
data class HerramientasUiState(
    val inclinacion: Inclinacion = Inclinacion(0f, 0f),
    val rumbo: Float? = null,
    val pasos: Long? = null,
    val hayBrujula: Boolean = true,
    val hayPasos: Boolean = true
) {
    val aNivel: Boolean get() = abs(inclinacion.x) < 1f && abs(inclinacion.y) < 1f

    val puntoCardinal: String get() {
        val r = rumbo ?: return "--"
        val nombres = listOf("N", "NE", "E", "SE", "S", "SO", "O", "NO")
        return nombres[((r + 22.5f) / 45f).toInt() % 8]
    }
}
```

### `presentation/herramientas/HerramientasViewModel.kt`

```kotlin
@HiltViewModel
class HerramientasViewModel @Inject constructor(
    private val sensores: SensoresRepository
) : ViewModel() {

    private val permisoPasos = MutableStateFlow(false)

    @OptIn(ExperimentalCoroutinesApi::class)
    private val pasos: Flow<Long?> = permisoPasos.flatMapLatest { ok ->
        if (ok && sensores.hayPasos) sensores.pasosHoy() else flowOf(null)
    }

    val ui: StateFlow<HerramientasUiState> = combine(
        sensores.inclinacion().onStart { emit(Inclinacion(0f, 0f)) },
        sensores.rumbo().map<Float, Float?> { it }.onStart { emit(null) },
        pasos.onStart { emit(null) }
    ) { inc, rumbo, pasos ->
        HerramientasUiState(inc, rumbo, pasos, sensores.hayBrujula, sensores.hayPasos)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), HerramientasUiState())

    fun permisoPasosConcedido(ok: Boolean) { permisoPasos.value = ok }
}
```

`WhileSubscribed(5_000)` hace que, al salir de la pantalla, **los tres sensores se desregistren solos** a los 5 segundos (por el `awaitClose` de `lecturas`).

### `presentation/herramientas/HerramientasScreen.kt`

```kotlin
@Composable
fun HerramientasScreen(viewModel: HerramientasViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current

    // Permiso de pasos (solo Android 10+)
    val pedirPasos = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        viewModel.permisoPasosConcedido(it)
    }
    LaunchedEffect(Unit) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val ok = context.tienePermiso(Manifest.permission.ACTIVITY_RECOGNITION)
            if (ok) viewModel.permisoPasosConcedido(true) else pedirPasos.launch(Manifest.permission.ACTIVITY_RECOGNITION)
        } else viewModel.permisoPasosConcedido(true)
    }

    // Vibrar una vez al quedar a nivel
    val haptic = LocalHapticFeedback.current
    LaunchedEffect(ui.aNivel) { if (ui.aNivel) haptic.performHapticFeedback(HapticFeedbackType.Confirm) }

    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        item {
            Tarjeta("Nivel") {
                NivelBurbuja(ui.inclinacion, ui.aNivel, Modifier.size(220.dp).align(Alignment.CenterHorizontally))
                Text(
                    "X %.1f°  ·  Y %.1f°".format(ui.inclinacion.x, ui.inclinacion.y),
                    Modifier.align(Alignment.CenterHorizontally)
                )
            }
        }
        item {
            Tarjeta("Brújula") {
                if (!ui.hayBrujula) Text("Este teléfono no tiene brújula")
                else {
                    Brujula(ui.rumbo ?: 0f, Modifier.size(220.dp).align(Alignment.CenterHorizontally))
                    Text(
                        "${ui.puntoCardinal} ${ui.rumbo?.roundToInt() ?: "--"}°",
                        style = MaterialTheme.typography.headlineMedium,
                        modifier = Modifier.align(Alignment.CenterHorizontally)
                    )
                }
            }
        }
        item {
            Tarjeta("Pasos de hoy") {
                Text(
                    when {
                        !ui.hayPasos -> "Sin contador de pasos"
                        ui.pasos == null -> "Da permiso de actividad física"
                        else -> "%,d".format(ui.pasos)
                    },
                    style = MaterialTheme.typography.displaySmall
                )
            }
        }
    }
}

@Composable
private fun Tarjeta(titulo: String, contenido: @Composable ColumnScope.() -> Unit) {
    ElevatedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(titulo, style = MaterialTheme.typography.titleMedium)
            contenido()
        }
    }
}

@Composable
fun NivelBurbuja(inc: Inclinacion, aNivel: Boolean, modifier: Modifier = Modifier) {
    val verde = Color(0xFF3DDC84)
    val borde = MaterialTheme.colorScheme.outline
    // Animar la burbuja para que se mueva suave
    val bx by animateFloatAsState(inc.x.coerceIn(-15f, 15f), label = "bx")
    val by by animateFloatAsState(inc.y.coerceIn(-15f, 15f), label = "by")

    Canvas(modifier) {
        val r = size.minDimension / 2
        drawCircle(borde, r, style = Stroke(4f))
        drawCircle(borde, r * 0.15f, style = Stroke(2f))       // la diana del centro
        drawLine(borde, Offset(center.x - r, center.y), Offset(center.x + r, center.y))
        drawLine(borde, Offset(center.x, center.y - r), Offset(center.x, center.y + r))

        // La burbuja va al lado contrario de la inclinación (sube, como en un nivel real)
        val pos = Offset(center.x - bx / 15f * r * 0.8f, center.y + by / 15f * r * 0.8f)
        drawCircle(if (aNivel) verde else Color(0xFFFFC107), r * 0.13f, pos)
    }
}

@Composable
fun Brujula(rumbo: Float, modifier: Modifier = Modifier) {
    val texto = rememberTextMeasurer()
    val color = MaterialTheme.colorScheme.onSurface
    Canvas(modifier) {
        val r = size.minDimension / 2
        drawCircle(color, r, style = Stroke(3f))

        rotate(-rumbo) {                                  // girar la rosa al revés del rumbo
            listOf("N" to 0f, "E" to 90f, "S" to 180f, "O" to 270f).forEach { (letra, ang) ->
                rotate(ang) {
                    val medida = texto.measure(letra, TextStyle(fontSize = 20.sp, fontWeight = FontWeight.Bold))
                    drawText(
                        medida,
                        color = if (letra == "N") Color(0xFFE53935) else color,
                        topLeft = Offset(center.x - medida.size.width / 2, center.y - r + 8f)
                    )
                }
            }
            // Aguja: roja al norte
            val aguja = Path().apply {
                moveTo(center.x, center.y - r * 0.6f)
                lineTo(center.x - 14f, center.y)
                lineTo(center.x + 14f, center.y)
                close()
            }
            drawPath(aguja, Color(0xFFE53935))
        }
        // Marca fija arriba: hacia donde apunta el teléfono
        drawLine(color, Offset(center.x, 0f), Offset(center.x, 24f), strokeWidth = 6f)
    }
}
```

> El dibujo usa lo que viste en [Canvas](23-canvas.md) y las animaciones de [Animaciones](19-animaciones-compose.md).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| El gestor | `context.getSystemService(SensorManager::class.java)` |
| Saber si existe | `getDefaultSensor(Sensor.TYPE_X) != null` |
| Escuchar | `registerListener(escucha, sensor, SENSOR_DELAY_UI)` |
| Dejar de escuchar | `unregisterListener(escucha)` (o `awaitClose` en `callbackFlow`) |
| Que se apague solo | `callbackFlow` + `stateIn(WhileSubscribed(5_000))` |
| Inclinación | `TYPE_GRAVITY` o `TYPE_ACCELEROMETER` + `asin(x / g)` |
| Agitar | Fuerza total `> ~13 m/s²` varias veces |
| Velocidad de giro | `TYPE_GYROSCOPE` |
| Brújula / orientación | `TYPE_ROTATION_VECTOR` + `getRotationMatrixFromVector` + `getOrientation` |
| Pantalla girada | `remapCoordinateSystem` |
| Luz, proximidad, presión | `TYPE_LIGHT`, `TYPE_PROXIMITY`, `TYPE_PRESSURE` (`values[0]`) |
| Pasos | `TYPE_STEP_COUNTER` + `ACTIVITY_RECOGNITION` + base del día |
| Datos suaves | Filtro paso bajo |

---

## Errores comunes

- **No desregistrar**: el sensor sigue funcionando con la pantalla apagada. Usa `awaitClose` o `onPause`.
- **Guardar el `SensorEvent`**: Android lo reutiliza y sus valores cambian. Copia los números.
- **Dar por hecho que existe un sensor**: `getDefaultSensor` puede devolver `null` (sobre todo luz, barómetro, temperatura, pasos).
- **`SENSOR_DELAY_FASTEST` "para que vaya mejor"**: gasta batería y en Android 12+ necesita permiso. `GAME` es suficiente para juegos.
- **Brújula que salta de 359° a 0°** al suavizar: calcula la diferencia por el camino más corto (como en `rumbo()`).
- **Brújula girada 90°** en horizontal: falta `remapCoordinateSystem`.
- **Pasos en 0** en Android 10+: falta `ACTIVITY_RECOGNITION`.
- **Pasos gigantes**: `STEP_COUNTER` cuenta desde que se encendió el teléfono; resta una base.
- **Hacer cálculos pesados en `onSensorChanged`**: se llama decenas de veces por segundo. Usa `conflate()` y calcula poco.

---

## Ejercicios

1. **Inventario.** Una pantalla que liste todos los sensores del teléfono con su nombre, fabricante, rango máximo y consumo (`sensor.power` en mA).
2. **Modo bolsillo.** Con el sensor de proximidad, pausa el cronómetro de cocina cuando el teléfono esté tapado.
3. **Brillo.** Cambia el tema de la app a oscuro automáticamente cuando haya menos de 10 lux.
4. **Juego.** Una bola en un `Canvas` que rueda al inclinar el teléfono y rebota en los bordes (usa velocidad y aceleración, no la posición directa).
5. **Agitar para deshacer.** En la lista de pedidos, al agitar muestra un `Snackbar` "¿Deshacer el último cambio?".
6. **Altímetro.** Con el barómetro, muestra la altura aproximada. Compárala con la de tu ciudad (Bogotá ~2600 m).

---

## Fuentes

- [Sensores: visión general](https://developer.android.com/develop/sensors-and-location/sensors/sensors_overview)
- [Sensores de movimiento](https://developer.android.com/develop/sensors-and-location/sensors/sensors_motion)
- [Sensores de posición](https://developer.android.com/develop/sensors-and-location/sensors/sensors_position)
- [Sensores de ambiente](https://developer.android.com/develop/sensors-and-location/sensors/sensors_environment)
- [Tipos de sensores (AOSP)](https://source.android.com/docs/core/interaction/sensors/sensor-types)
- [`SensorManager`](https://developer.android.com/reference/android/hardware/SensorManager)
- [Límite de frecuencia de sensores (Android 12)](https://developer.android.com/about/versions/12/behavior-changes-12#motion-sensor-rate-limiting)
- [Health Connect](https://developer.android.com/health-and-fitness/guides/health-connect)
- [Sensores virtuales del emulador](https://developer.android.com/studio/run/emulator-extended-controls#virtualsensors)
