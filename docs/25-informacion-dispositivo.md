# Información del dispositivo

> Cómo sabe tu app **en qué aparato está corriendo**: la versión de Android, la marca, el modelo, si es un teléfono, una tablet, un televisor, un reloj o un coche, y datos de pantalla, memoria, almacenamiento y batería.
> Al final juntamos todo en una pantalla **"Acerca de este dispositivo"** con MVVM y Hilt.
> Todo viene con Android (`android.os.Build`, `PackageManager`, `UiModeManager`...). No hay que añadir dependencias.

---

## 1. La idea: preguntarle a Android

Android guarda los datos del aparato en varios sitios. Cada uno responde a una pregunta distinta:

| Pregunta | Dónde se lee |
|---|---|
| ¿Qué versión de Android tiene? | `Build.VERSION` |
| ¿Qué marca y modelo es? | `Build` |
| ¿Es teléfono, TV, reloj, coche? | `UiModeManager` y `PackageManager` |
| ¿Es tablet? | El ancho de la pantalla (`Configuration`) |
| ¿Cuánta pantalla, memoria, disco y batería? | `DisplayMetrics`, `ActivityManager`, `StatFs`, `BatteryManager` |
| ¿Qué versión tiene **mi app**? | `PackageManager.getPackageInfo` |

`Build` y `Build.VERSION` son **constantes**: se leen sin `Context` y sin permisos. Para lo demás hace falta un `Context`.

---

## 2. La versión de Android: `Build.VERSION`

```kotlin
import android.os.Build

val version = Build.VERSION.RELEASE        // "15"   -> lo que ve el usuario
val api = Build.VERSION.SDK_INT            // 35     -> el número que usas en el código
val parche = Build.VERSION.SECURITY_PATCH  // "2026-11-05" (desde API 23)
val codigo = Build.VERSION.CODENAME        // "REL" en versiones finales
```

La diferencia importante:

- **`RELEASE`** es un **texto** para mostrar ("14", "15", "16"). Algunos fabricantes ponen cosas raras, así que **no lo uses para comparar**.
- **`SDK_INT`** es un **número entero** (el *nivel de API*). Es el que usas en los `if`.

### Tabla de versiones

| Android | API (`SDK_INT`) | Constante en `Build.VERSION_CODES` | Nombre |
|---|---|---|---|
| 6 | 23 | `M` | Marshmallow |
| 7 | 24 / 25 | `N` / `N_MR1` | Nougat |
| 8 | 26 / 27 | `O` / `O_MR1` | Oreo |
| 9 | 28 | `P` | Pie |
| 10 | 29 | `Q` | — |
| 11 | 30 | `R` | — |
| 12 | 31 / 32 | `S` / `S_V2` | — (12L es la 32) |
| 13 | 33 | `TIRAMISU` | Tiramisu |
| 14 | 34 | `UPSIDE_DOWN_CAKE` | Upside Down Cake |
| 15 | 35 | `VANILLA_ICE_CREAM` | Vanilla Ice Cream |
| 16 | 36 | `BAKLAVA` | Baklava |
| 17 | 37 | (compara con el número si tu `compileSdk` no la trae) | — |

Desde Android 10 Google ya no usa postres en público, pero **las constantes del código sí los siguen usando**.

### Comprobar la versión antes de usar algo nuevo

Si llamas a una función que no existe en una versión vieja, la app **se cae** en ese teléfono. Por eso se pregunta antes:

```kotlin
if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
    // Android 13 o más: aquí sí existe el permiso de notificaciones
    pedirPermiso(Manifest.permission.POST_NOTIFICATIONS)
} else {
    // Android 12 o menos: no hace falta pedirlo
}
```

Truco: si haces una función de ayuda, márcala con `@ChecksSdkIntAtLeast` para que Android Studio entienda que ya comprobaste la versión y no te pinte avisos:

```kotlin
import androidx.annotation.ChecksSdkIntAtLeast

@ChecksSdkIntAtLeast(api = Build.VERSION_CODES.TIRAMISU)
fun esAndroid13oMas(): Boolean = Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
```

### Del número al nombre

```kotlin
fun nombreAndroid(api: Int = Build.VERSION.SDK_INT): String = when (api) {
    23 -> "Android 6 (Marshmallow)"
    24, 25 -> "Android 7 (Nougat)"
    26, 27 -> "Android 8 (Oreo)"
    28 -> "Android 9 (Pie)"
    29 -> "Android 10"
    30 -> "Android 11"
    31 -> "Android 12"
    32 -> "Android 12L"
    33 -> "Android 13"
    34 -> "Android 14"
    35 -> "Android 15"
    36 -> "Android 16"
    37 -> "Android 17"
    else -> if (api > 37) "Android nuevo (API $api)" else "Android antiguo (API $api)"
}
```

---

## 3. Marca, modelo y fabricante: `Build`

```kotlin
Build.MANUFACTURER   // "samsung"       -> quién lo fabricó
Build.BRAND          // "samsung"       -> la marca comercial (Xiaomi fabrica "Redmi", "POCO"...)
Build.MODEL          // "SM-S921B"      -> el modelo que ve el usuario (a veces un código)
Build.DEVICE         // "e1s"           -> nombre interno del aparato
Build.PRODUCT        // "e1sxeea"       -> nombre del producto
Build.HARDWARE       // "s5e9945"       -> la placa / chip
Build.BOARD          // "s5e9945"
Build.SUPPORTED_ABIS // ["arm64-v8a", ...] -> tipos de procesador soportados
Build.FINGERPRINT    // "samsung/e1sxeea/e1s:15/..." -> identifica la compilación exacta
Build.DISPLAY        // número de compilación que se ve en Ajustes
```

Desde Android 12 (API 31) también tienes el chip:

```kotlin
if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
    Build.SOC_MANUFACTURER  // "Samsung", "Qualcomm", "Google"...
    Build.SOC_MODEL         // "s5e9945", "SM8650"...
}
```

### Un nombre bonito para mostrar

`MODEL` a veces ya incluye la marca ("Pixel 9" frente a "SM-S921B"). Esta función evita escribir "Google Google Pixel 9":

```kotlin
fun nombreDispositivo(): String {
    val fabricante = Build.MANUFACTURER.replaceFirstChar { it.uppercase() }
    val modelo = Build.MODEL
    return if (modelo.startsWith(Build.MANUFACTURER, ignoreCase = true)) modelo
    else "$fabricante $modelo"
}
// "Samsung SM-S921B", "Pixel 9"
```

El nombre que el usuario le puso al teléfono ("Teléfono de Santiago") se lee así (API 25+; algunos fabricantes no lo rellenan):

```kotlin
val nombreUsuario = Settings.Global.getString(context.contentResolver, Settings.Global.DEVICE_NAME)
```

### ¿Estoy en un emulador?

No hay una forma oficial. Esta comprobación sirve para depurar, **no para seguridad**:

```kotlin
fun esEmulador(): Boolean =
    Build.FINGERPRINT.startsWith("generic") ||
    Build.FINGERPRINT.contains("emulator") ||
    Build.HARDWARE in setOf("goldfish", "ranchu") ||
    Build.MODEL.contains("sdk_gphone", ignoreCase = true)
```

### Lo que ya NO puedes leer

Desde Android 10 las apps normales **no pueden** leer el IMEI ni el número de serie (`Build.getSerial()` lanza `SecurityException`). Si necesitas identificar la instalación:

- Lo recomendable: genera un `UUID.randomUUID()` la primera vez y guárdalo en [DataStore](06-datastore.md).
- `Settings.Secure.ANDROID_ID`: es distinto por app y por usuario, y cambia si se restablece el teléfono.

---

## 4. ¿Teléfono, tablet, televisor, reloj o coche?

Hay dos herramientas y conviene usar las dos:

### `UiModeManager`: cómo se está usando ahora

```kotlin
import android.app.UiModeManager
import android.content.res.Configuration

val uiModeManager = context.getSystemService(Context.UI_MODE_SERVICE) as UiModeManager

when (uiModeManager.currentModeType) {
    Configuration.UI_MODE_TYPE_TELEVISION -> "Televisor"
    Configuration.UI_MODE_TYPE_WATCH -> "Reloj"
    Configuration.UI_MODE_TYPE_CAR -> "Coche (Android Auto / Automotive)"
    Configuration.UI_MODE_TYPE_DESK -> "En una base de escritorio"
    Configuration.UI_MODE_TYPE_APPLIANCE -> "Electrodoméstico (sin pantalla)"
    Configuration.UI_MODE_TYPE_VR_HEADSET -> "Gafas de realidad virtual"
    else -> "Normal (teléfono o tablet)" // UI_MODE_TYPE_NORMAL
}
```

En Compose lo tienes sin pedir el servicio:

```kotlin
val configuration = LocalConfiguration.current
val tipo = configuration.uiMode and Configuration.UI_MODE_TYPE_MASK
val esTele = tipo == Configuration.UI_MODE_TYPE_TELEVISION
```

### `PackageManager`: qué sabe hacer el aparato

Cada aparato declara sus **features** (capacidades). Son fijas: no cambian aunque lo conectes a algo.

```kotlin
val pm = context.packageManager

val esReloj = pm.hasSystemFeature(PackageManager.FEATURE_WATCH)            // Wear OS
val esTele = pm.hasSystemFeature(PackageManager.FEATURE_LEANBACK)          // Android TV / Google TV
val esCoche = pm.hasSystemFeature(PackageManager.FEATURE_AUTOMOTIVE)       // Android Automotive
val puedeLlamar = pm.hasSystemFeature(PackageManager.FEATURE_TELEPHONY)    // tiene SIM / red móvil
val esPC = pm.hasSystemFeature(PackageManager.FEATURE_PC)                  // ChromeOS y escritorio (API 27+)
val tieneBisagra = pm.hasSystemFeature(PackageManager.FEATURE_SENSOR_HINGE_ANGLE) // plegable (API 30+)
val tieneCamara = pm.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY)
val tieneNfc = pm.hasSystemFeature(PackageManager.FEATURE_NFC)
```

> `FEATURE_TELEVISION` existe pero está **obsoleta**. Usa `FEATURE_LEANBACK`.

### ¿Y la tablet?

Android **no tiene** una feature "tablet". Se decide por el tamaño: si el **lado más corto** de la pantalla mide 600 dp o más, es una tablet (o un plegable abierto).

```kotlin
val esTablet = context.resources.configuration.smallestScreenWidthDp >= 600
```

> No uses `FEATURE_TELEPHONY` para separar teléfono de tablet: hay tablets con SIM y teléfonos sin ella. Y para **decidir el diseño** de la pantalla no preguntes "¿es tablet?": usa las [clases de tamaño de ventana](14-clases-tamano-ventana.md), porque una tablet en pantalla dividida es tan estrecha como un teléfono.

### Todo junto: un `enum` con el tipo

```kotlin
enum class TipoDispositivo(val nombre: String) {
    TELEFONO("Teléfono"), TABLET("Tablet"), PLEGABLE("Plegable"), TELEVISOR("Televisor"),
    RELOJ("Reloj"), COCHE("Coche"), ORDENADOR("Ordenador / ChromeOS")
}

fun detectarTipo(context: Context): TipoDispositivo {
    val pm = context.packageManager
    val uiMode = (context.getSystemService(Context.UI_MODE_SERVICE) as UiModeManager).currentModeType
    return when {
        pm.hasSystemFeature(PackageManager.FEATURE_WATCH) ||
            uiMode == Configuration.UI_MODE_TYPE_WATCH -> TipoDispositivo.RELOJ
        pm.hasSystemFeature(PackageManager.FEATURE_LEANBACK) ||
            uiMode == Configuration.UI_MODE_TYPE_TELEVISION -> TipoDispositivo.TELEVISOR
        pm.hasSystemFeature(PackageManager.FEATURE_AUTOMOTIVE) ||
            uiMode == Configuration.UI_MODE_TYPE_CAR -> TipoDispositivo.COCHE
        Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1 &&
            pm.hasSystemFeature(PackageManager.FEATURE_PC) -> TipoDispositivo.ORDENADOR
        Build.VERSION.SDK_INT >= Build.VERSION_CODES.R &&
            pm.hasSystemFeature(PackageManager.FEATURE_SENSOR_HINGE_ANGLE) -> TipoDispositivo.PLEGABLE
        context.resources.configuration.smallestScreenWidthDp >= 600 -> TipoDispositivo.TABLET
        else -> TipoDispositivo.TELEFONO
    }
}
```

El orden importa: primero lo más específico (reloj, tele, coche) y al final lo genérico (teléfono).

### Si tu app también va en TV o reloj

Declara en el `AndroidManifest.xml` que esas cosas **no son obligatorias**, o Google Play no te la dejará instalar allí:

```xml
<uses-feature android:name="android.hardware.touchscreen" android:required="false" />
<uses-feature android:name="android.software.leanback" android:required="false" />
<uses-feature android:name="android.hardware.telephony" android:required="false" />
```

---

## 5. La pantalla

```kotlin
val metrics = context.resources.displayMetrics
metrics.widthPixels      // 1080  píxeles reales de ancho
metrics.heightPixels     // 2340
metrics.density          // 2.625 (1 dp = 2.625 px)
metrics.densityDpi       // 420   puntos por pulgada

val config = context.resources.configuration
config.screenWidthDp     // 411   ancho en dp de la ventana
config.screenHeightDp    // 891
config.smallestScreenWidthDp // 411
config.orientation       // ORIENTATION_PORTRAIT o ORIENTATION_LANDSCAPE
```

En Compose:

```kotlin
val config = LocalConfiguration.current
val density = LocalDensity.current
val anchoDp = config.screenWidthDp
val tamanoVentanaPx = LocalWindowInfo.current.containerSize // IntSize en píxeles
```

La **tasa de refresco** (60, 90, 120 Hz), desde API 30:

```kotlin
val hz = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) context.display?.refreshRate else null
```

> `displayMetrics` y `screenWidthDp` hablan de **la ventana de tu app**, no de la pantalla física. En multiventana salen números más pequeños, y eso es lo correcto para dibujar.

---

## 6. Memoria, almacenamiento, procesador y batería

### Memoria RAM

```kotlin
val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
val info = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }

info.totalMem        // RAM total en bytes
info.availMem        // RAM libre ahora mismo
info.lowMemory       // true si el sistema anda justo
am.isLowRamDevice    // true en teléfonos de gama baja (Android Go): carga menos imágenes
am.memoryClass       // MB que puede usar TU app (p. ej. 256)
```

### Almacenamiento interno

```kotlin
val stat = StatFs(Environment.getDataDirectory().path)
val total = stat.totalBytes
val libre = stat.availableBytes
```

Para pasarlo a algo legible, Android ya trae una función:

```kotlin
Formatter.formatFileSize(context, libre) // "48,3 GB"   (android.text.format.Formatter)
```

### Procesador

```kotlin
val nucleos = Runtime.getRuntime().availableProcessors() // 8
val abi = Build.SUPPORTED_ABIS.first()                   // "arm64-v8a"
```

### Batería

```kotlin
val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
val porcentaje = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) // 0..100
val cargando = bm.isCharging                                                  // API 23+
```

Ninguno de estos datos necesita permisos.

---

## 7. Idioma, tema y la versión de tu app

```kotlin
// Idioma del sistema
val idioma = LocalConfiguration.current.locales[0]      // es_CO
idioma.displayName                                       // "español (Colombia)"

// Modo oscuro (Compose)
val oscuro = isSystemInDarkTheme()

// Versión de TU app (la del build.gradle: versionName y versionCode)
val info = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
    context.packageManager.getPackageInfo(context.packageName, PackageManager.PackageInfoFlags.of(0))
} else {
    @Suppress("DEPRECATION")
    context.packageManager.getPackageInfo(context.packageName, 0)
}
val versionApp = info.versionName                         // "1.2.0"
val codigoApp = PackageInfoCompat.getLongVersionCode(info) // 12  (androidx.core)
```

Más fácil todavía: activa `buildConfig = true` en `buildFeatures` del `build.gradle.kts` y usa `BuildConfig.VERSION_NAME`.

---

## 8. Ejemplo completo: pantalla "Acerca de este dispositivo" (MVVM + Hilt)

Siguiendo la [estructura MVVM](01-estructura-mvvm.md):

```
data/
  DeviceInfoRepository.kt
domain/
  DeviceInfo.kt
presentation/
  deviceinfo/
    DeviceInfoViewModel.kt
    DeviceInfoScreen.kt
```

### El modelo

```kotlin
data class DeviceInfo(
    val nombre: String,
    val fabricante: String,
    val marca: String,
    val modelo: String,
    val tipo: TipoDispositivo,
    val versionAndroid: String,
    val api: Int,
    val parcheSeguridad: String,
    val pantalla: String,
    val ram: String,
    val almacenamiento: String,
    val nucleos: Int,
    val bateria: Int,
    val esEmulador: Boolean
)
```

### El repositorio

Necesita un `Context`. Con Hilt pedimos el de la **aplicación** (`@ApplicationContext`), nunca el de una Activity, para no provocar fugas de memoria (lo vemos en [Singleton](26-poo-singleton.md)).

```kotlin
@Singleton
class DeviceInfoRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    fun leer(): DeviceInfo {
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val mem = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
        val stat = StatFs(Environment.getDataDirectory().path)
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val dm = context.resources.displayMetrics

        return DeviceInfo(
            nombre = nombreDispositivo(),
            fabricante = Build.MANUFACTURER,
            marca = Build.BRAND,
            modelo = Build.MODEL,
            tipo = detectarTipo(context),
            versionAndroid = nombreAndroid(),
            api = Build.VERSION.SDK_INT,
            parcheSeguridad = Build.VERSION.SECURITY_PATCH,
            pantalla = "${dm.widthPixels} × ${dm.heightPixels} px · ${dm.densityDpi} dpi",
            ram = Formatter.formatFileSize(context, mem.totalMem),
            almacenamiento = "${Formatter.formatFileSize(context, stat.availableBytes)} libres de " +
                Formatter.formatFileSize(context, stat.totalBytes),
            nucleos = Runtime.getRuntime().availableProcessors(),
            bateria = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY),
            esEmulador = esEmulador()
        )
    }
}
```

### El ViewModel

```kotlin
@HiltViewModel
class DeviceInfoViewModel @Inject constructor(
    private val repository: DeviceInfoRepository
) : ViewModel() {

    private val _info = MutableStateFlow<DeviceInfo?>(null)
    val info: StateFlow<DeviceInfo?> = _info.asStateFlow()

    init { refrescar() }

    fun refrescar() {
        viewModelScope.launch(Dispatchers.Default) {
            _info.value = repository.leer()
        }
    }
}
```

### La pantalla

```kotlin
@Composable
fun DeviceInfoScreen(viewModel: DeviceInfoViewModel = hiltViewModel()) {
    val info by viewModel.info.collectAsStateWithLifecycle()

    when (val d = info) {
        null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            CircularProgressIndicator()
        }
        else -> LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Text(d.nombre, style = MaterialTheme.typography.headlineSmall)
                Text("${d.tipo.nombre} · ${d.versionAndroid}", color = MaterialTheme.colorScheme.primary)
            }
            item {
                TarjetaInfo("Sistema", listOf(
                    "Android" to d.versionAndroid,
                    "Nivel de API" to d.api.toString(),
                    "Parche de seguridad" to d.parcheSeguridad
                ))
            }
            item {
                TarjetaInfo("Aparato", listOf(
                    "Fabricante" to d.fabricante,
                    "Marca" to d.marca,
                    "Modelo" to d.modelo,
                    "Tipo" to d.tipo.nombre,
                    "Emulador" to if (d.esEmulador) "Sí" else "No"
                ))
            }
            item {
                TarjetaInfo("Hardware", listOf(
                    "Pantalla" to d.pantalla,
                    "RAM" to d.ram,
                    "Almacenamiento" to d.almacenamiento,
                    "Núcleos" to d.nucleos.toString(),
                    "Batería" to "${d.bateria} %"
                ))
            }
            item {
                OutlinedButton(onClick = viewModel::refrescar) { Text("Actualizar") }
            }
        }
    }
}

@Composable
private fun TarjetaInfo(titulo: String, filas: List<Pair<String, String>>) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp)) {
            Text(titulo, style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            filas.forEach { (etiqueta, valor) ->
                Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Text(etiqueta, Modifier.weight(1f), color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(valor, fontWeight = FontWeight.Medium)
                }
            }
        }
    }
}
```

---

## 9. Usar el tipo de dispositivo para cambiar la app

Un ejemplo real: en la TV no hay pantalla táctil y se navega con el mando, así que muestras botones grandes; en el reloj, una lista corta.

```kotlin
@Composable
fun PantallaInicio() {
    val context = LocalContext.current
    val tipo = remember { detectarTipo(context) }

    when (tipo) {
        TipoDispositivo.TELEVISOR -> InicioTele()     // botones grandes, foco con el mando
        TipoDispositivo.RELOJ -> InicioReloj()        // lo mínimo
        else -> InicioNormal()                        // teléfono, tablet, plegable...
    }
}
```

`remember` hace que solo se calcule una vez y no en cada recomposición.

---

## Resumen en una tabla

| Quiero saber | Código |
|---|---|
| Versión para mostrar | `Build.VERSION.RELEASE` |
| Versión para comparar | `Build.VERSION.SDK_INT >= Build.VERSION_CODES.X` |
| Parche de seguridad | `Build.VERSION.SECURITY_PATCH` |
| Fabricante / marca / modelo | `Build.MANUFACTURER` / `Build.BRAND` / `Build.MODEL` |
| ¿Es reloj? | `hasSystemFeature(FEATURE_WATCH)` |
| ¿Es TV? | `hasSystemFeature(FEATURE_LEANBACK)` o `UI_MODE_TYPE_TELEVISION` |
| ¿Es coche? | `hasSystemFeature(FEATURE_AUTOMOTIVE)` o `UI_MODE_TYPE_CAR` |
| ¿Es tablet? | `smallestScreenWidthDp >= 600` |
| ¿Es plegable? | `hasSystemFeature(FEATURE_SENSOR_HINGE_ANGLE)` |
| Pantalla | `resources.displayMetrics`, `LocalConfiguration` |
| RAM | `ActivityManager.MemoryInfo` |
| Disco | `StatFs(Environment.getDataDirectory().path)` |
| Batería | `BatteryManager.BATTERY_PROPERTY_CAPACITY` |
| Versión de mi app | `getPackageInfo(...).versionName` o `BuildConfig.VERSION_NAME` |

---

## Errores comunes

- **Comparar `RELEASE` como texto** (`if (Build.VERSION.RELEASE >= "10")`): "9" es mayor que "10" como texto. Usa `SDK_INT`.
- **Llamar a una API nueva sin comprobar la versión**: la app se cae con `NoSuchMethodError` en teléfonos viejos. Envuelve con `if (SDK_INT >= ...)`.
- **Decidir el diseño con "¿es tablet?"**: usa clases de tamaño de ventana; la tablet puede estar en pantalla dividida.
- **Separar teléfono y tablet con `FEATURE_TELEPHONY`**: hay tablets con SIM.
- **Guardar el `Context` de una Activity** en un repositorio `@Singleton`: fuga de memoria. Usa `@ApplicationContext`.
- **Intentar leer IMEI o número de serie**: desde Android 10 lanza `SecurityException`. Usa un UUID propio.
- **Confiar en `esEmulador()` para seguridad**: es fácil de engañar; solo sirve para depurar.

---

## Ejercicios

1. **Tu teléfono.** Muestra en un `Text` `Build.MANUFACTURER`, `Build.MODEL`, `Build.VERSION.RELEASE` y `Build.VERSION.SDK_INT`. Compara con *Ajustes → Acerca del teléfono*.
2. **Emuladores.** Crea en Android Studio un emulador de TV, uno de Wear OS y una tablet. Ejecuta `detectarTipo()` en cada uno.
3. **Versión.** Haz un botón que pida el permiso de notificaciones **solo** si el teléfono es Android 13 o más.
4. **Pantalla completa.** Monta la pantalla del punto 8 en TatisNelaExcercise y añádela a la [navegación](07-navegacion.md).
5. **Batería en vivo.** Investiga `Intent.ACTION_BATTERY_CHANGED` y haz que el porcentaje se actualice solo con un `Flow` (pista: `callbackFlow`).

---

## Fuentes

- [`Build`](https://developer.android.com/reference/android/os/Build) y [`Build.VERSION`](https://developer.android.com/reference/android/os/Build.VERSION)
- [`Build.VERSION_CODES`](https://developer.android.com/reference/android/os/Build.VERSION_CODES)
- [`UiModeManager`](https://developer.android.com/reference/android/app/UiModeManager)
- [`PackageManager` (features)](https://developer.android.com/reference/android/content/pm/PackageManager)
- [Filtros de Google Play y `<uses-feature>`](https://developer.android.com/guide/topics/manifest/uses-feature-element)
- [Identificadores únicos: buenas prácticas](https://developer.android.com/identity/user-data-ids)
- [`ActivityManager.MemoryInfo`](https://developer.android.com/reference/android/app/ActivityManager.MemoryInfo)
- [`BatteryManager`](https://developer.android.com/reference/android/os/BatteryManager)
