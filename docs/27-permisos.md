# Permisos en tiempo de ejecución

> Cómo pide permiso una app Android para usar la cámara, el micrófono, la ubicación, el Bluetooth, las notificaciones o los sensores del cuerpo.
> Empezamos por la idea (qué es un permiso y por qué hay que pedirlo), seguimos con el código en Compose y terminamos con un **gestor de permisos reutilizable** con MVVM que usaremos en los temas de cámara, mapas, Bluetooth y notificaciones.
> No hace falta añadir dependencias: todo viene en `androidx.activity:activity-compose`, que ya tienes en cualquier proyecto Compose.

---

## 1. La idea: el manifest declara, el usuario decide

Un permiso tiene **dos partes**:

1. **Declararlo** en `AndroidManifest.xml`. Sin esa línea, Android ni siquiera te deja pedirlo.
2. **Pedirlo** mientras la app está abierta (en *tiempo de ejecución*). Aparece el diálogo del sistema y el usuario dice que sí o que no.

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.INTERNET" />

    <application ...>
```

No todos los permisos se piden con diálogo. Android los clasifica por lo peligrosos que son:

| Tipo | Ejemplos | ¿Diálogo? |
|---|---|---|
| **Normales** (install-time) | `INTERNET`, `VIBRATE`, `ACCESS_NETWORK_STATE`, `FOREGROUND_SERVICE` | No. Basta con el manifest. |
| **Peligrosos** (runtime) | `CAMERA`, `RECORD_AUDIO`, `ACCESS_FINE_LOCATION`, `POST_NOTIFICATIONS`, `BLUETOOTH_SCAN`, `READ_MEDIA_IMAGES` | **Sí**. Hay que pedirlos con código. |
| **Especiales** | `SCHEDULE_EXACT_ALARM`, `SYSTEM_ALERT_WINDOW`, `MANAGE_EXTERNAL_STORAGE` | No hay diálogo: se manda al usuario a una pantalla de **Ajustes**. |

> **Desde Android 6 (API 23)** los permisos peligrosos se piden en tiempo de ejecución. Antes se aceptaban todos al instalar. Como tu `minSdk` seguro es 24 o más, **siempre** tendrás que pedirlos.

---

## 2. Los permisos peligrosos vienen en grupos

Android agrupa los permisos para mostrar un solo diálogo. Esta tabla es la que más vas a consultar:

| Para… | Permiso(s) | Desde |
|---|---|---|
| Tomar fotos o video | `CAMERA` | API 23 |
| Grabar audio | `RECORD_AUDIO` | API 23 |
| Ubicación aproximada | `ACCESS_COARSE_LOCATION` | API 23 |
| Ubicación exacta | `ACCESS_FINE_LOCATION` (siempre junto con `COARSE`) | API 23 |
| Ubicación con la app cerrada | `ACCESS_BACKGROUND_LOCATION` | API 29 |
| Mostrar notificaciones | `POST_NOTIFICATIONS` | API 33 (Android 13) |
| Buscar dispositivos Bluetooth | `BLUETOOTH_SCAN` | API 31 (Android 12) |
| Conectarse a un Bluetooth | `BLUETOOTH_CONNECT` | API 31 |
| Leer fotos y videos del usuario | `READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO` | API 33 |
| Leer audio del usuario | `READ_MEDIA_AUDIO` | API 33 |
| Contar pasos | `ACTIVITY_RECOGNITION` | API 29 |
| Sensores del cuerpo (ritmo cardiaco) | `BODY_SENSORS` (en Android 16: `health.READ_HEART_RATE`) | API 20 |
| Contactos, calendario, llamadas, SMS | `READ_CONTACTS`, `READ_CALENDAR`, `CALL_PHONE`, `SEND_SMS`... | API 23 |

> En el tema de [Almacenamiento](24-almacenamiento.md) ves con detalle los permisos de fotos y archivos, que cambiaron mucho entre Android 10 y 14.

---

## 3. Comprobar si ya lo tienes

Antes de pedir, **mira si ya está concedido**. Así no molestas al usuario:

```kotlin
import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import androidx.core.content.ContextCompat

fun Context.tienePermiso(permiso: String): Boolean =
    ContextCompat.checkSelfPermission(this, permiso) == PackageManager.PERMISSION_GRANTED

// Uso
if (context.tienePermiso(Manifest.permission.CAMERA)) {
    abrirCamara()
}
```

Un permiso que no existía en una versión vieja **no se puede pedir** en esa versión. Por ejemplo, `POST_NOTIFICATIONS` no existe antes de Android 13: allí las notificaciones están permitidas por defecto.

```kotlin
import android.os.Build

fun Context.puedeNotificar(): Boolean =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
        tienePermiso(Manifest.permission.POST_NOTIFICATIONS)
    } else {
        true   // antes de Android 13 no hacía falta
    }
```

---

## 4. Pedir un permiso desde Compose

En Compose se usa `rememberLauncherForActivityResult` con un **contrato**. Un contrato dice qué pides y qué tipo de respuesta recibes:

| Contrato | Pides | Recibes |
|---|---|---|
| `RequestPermission()` | Un `String` | `Boolean` |
| `RequestMultiplePermissions()` | Un `Array<String>` | `Map<String, Boolean>` |

### Un solo permiso

```kotlin
@Composable
fun BotonCamara(onConcedido: () -> Unit) {
    val context = LocalContext.current

    val pedirCamara = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { concedido: Boolean ->
        if (concedido) onConcedido()
        else Toast.makeText(context, "Sin cámara no podemos tomar la foto", Toast.LENGTH_SHORT).show()
    }

    Button(onClick = {
        if (context.tienePermiso(Manifest.permission.CAMERA)) onConcedido()
        else pedirCamara.launch(Manifest.permission.CAMERA)
    }) {
        Text("Tomar foto")
    }
}
```

Lo que pasa paso a paso:

1. El usuario pulsa **Tomar foto**.
2. Si ya hay permiso, abrimos la cámara directamente.
3. Si no, `launch` muestra el diálogo del sistema.
4. Cuando el usuario responde, se ejecuta la lambda con `true` o `false`.

### Varios permisos a la vez

La ubicación exacta **siempre** se pide junto con la aproximada. El usuario puede elegir "aproximada" aunque pidas las dos:

```kotlin
val pedirUbicacion = rememberLauncherForActivityResult(
    ActivityResultContracts.RequestMultiplePermissions()
) { respuesta: Map<String, Boolean> ->
    when {
        respuesta[Manifest.permission.ACCESS_FINE_LOCATION] == true -> { /* exacta */ }
        respuesta[Manifest.permission.ACCESS_COARSE_LOCATION] == true -> { /* solo aproximada */ }
        else -> { /* ninguna */ }
    }
}

Button(onClick = {
    pedirUbicacion.launch(
        arrayOf(
            Manifest.permission.ACCESS_FINE_LOCATION,
            Manifest.permission.ACCESS_COARSE_LOCATION
        )
    )
}) { Text("Usar mi ubicación") }
```

> **Regla:** `launch` solo se llama desde un evento (un `onClick`) o desde un efecto (`LaunchedEffect`). **Nunca** directamente en el cuerpo de un composable, porque se llamaría en cada recomposición.

---

## 5. Pedirlo al abrir la pantalla

A veces la pantalla entera no sirve sin el permiso (por ejemplo, la cámara). Entonces lo pides en cuanto aparece:

```kotlin
@Composable
fun CamaraScreen() {
    val context = LocalContext.current
    var concedido by remember { mutableStateOf(context.tienePermiso(Manifest.permission.CAMERA)) }

    val pedir = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        concedido = it
    }

    LaunchedEffect(Unit) {
        if (!concedido) pedir.launch(Manifest.permission.CAMERA)
    }

    if (concedido) {
        VistaPreviaCamara()          // ver el tema de CameraX
    } else {
        Text("Necesitamos la cámara para continuar")
    }
}
```

> Google recomienda **pedir en contexto**: justo cuando el usuario va a usar la función, no todos al arrancar la app. Un diálogo de "¿permites la ubicación?" nada más abrir la app suele terminar en "No".

---

## 6. Cuando el usuario dice que no

Android solo muestra el diálogo **dos veces**. Si el usuario rechaza dos veces, el sistema deja de mostrarlo y la respuesta llega como `false` al instante, sin diálogo.

Para saber en qué situación estás, usa `shouldShowRequestPermissionRationale` (necesita la `Activity`):

| Situación | `concedido` | `shouldShowRationale` | Qué hacer |
|---|---|---|---|
| Nunca lo pediste | `false` | `false` | Pedirlo |
| Lo rechazó una vez | `false` | `true` | Explicar **por qué** y volver a pedir |
| Lo rechazó dos veces | `false` | `false` (después de pedirlo) | Mandar a **Ajustes** |
| Lo aceptó | `true` | — | Usarlo |

El truco: "nunca lo pediste" y "bloqueado" dan lo mismo (`false`, `false`). Para distinguirlos, guarda si ya lo pediste alguna vez (en un `rememberSaveable`, o en [DataStore](06-datastore.md) si quieres que dure entre sesiones).

### Abrir los ajustes de tu app

```kotlin
fun Context.abrirAjustesDeLaApp() {
    val intent = Intent(
        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
        Uri.fromParts("package", packageName, null)
    ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    startActivity(intent)
}
```

### El estado de un permiso como `enum`

```kotlin
enum class EstadoPermiso {
    CONCEDIDO,          // se puede usar
    EXPLICAR,           // lo rechazó una vez: mostrar por qué
    BLOQUEADO,          // rechazó dos veces: ir a Ajustes
    SIN_PEDIR           // todavía no se ha pedido
}

fun Activity.estadoDe(permisos: List<String>, yaPedido: Boolean): EstadoPermiso = when {
    permisos.all { ContextCompat.checkSelfPermission(this, it) == PackageManager.PERMISSION_GRANTED } ->
        EstadoPermiso.CONCEDIDO
    permisos.any { ActivityCompat.shouldShowRequestPermissionRationale(this, it) } ->
        EstadoPermiso.EXPLICAR
    yaPedido -> EstadoPermiso.BLOQUEADO
    else -> EstadoPermiso.SIN_PEDIR
}
```

---

## 7. Volver a comprobar al regresar a la app

El usuario puede ir a Ajustes, quitarte (o darte) el permiso y volver. También existen los **permisos de una sola vez** ("Solo esta vez"): duran mientras la app está abierta y Android los revoca poco después de que la cierras.

Por eso conviene **recalcular cada vez que la pantalla vuelve** a primer plano. `LifecycleResumeEffect` viene en `androidx.lifecycle:lifecycle-runtime-compose`:

```kotlin
var concedido by remember { mutableStateOf(false) }

LifecycleResumeEffect(Unit) {
    concedido = context.tienePermiso(Manifest.permission.CAMERA)
    onPauseOrDispose { }
}
```

> Android también **revoca solo** los permisos de las apps que no se usan en meses (*auto-reset*, desde Android 11). Otra razón para no dar por hecho que el permiso sigue ahí.

---

## 8. Permisos que dependen de la versión

Este es el punto donde más se equivoca la gente. Cada tema tiene su tabla:

### Bluetooth

```xml
<!-- Android 11 y anteriores -->
<uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" />
<uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30" />
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />

<!-- Android 12 y posteriores -->
<uses-permission android:name="android.permission.BLUETOOTH_SCAN"
    android:usesPermissionFlags="neverForLocation" />
<uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
```

```kotlin
fun permisosBluetooth(): Array<String> =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
    } else {
        arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
    }
```

`android:maxSdkVersion="30"` significa "este permiso solo existe hasta Android 11". En teléfonos más nuevos se ignora.

### Notificaciones

```xml
<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
```

```kotlin
fun permisosNotificaciones(): Array<String> =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU)
        arrayOf(Manifest.permission.POST_NOTIFICATIONS)
    else emptyArray()   // nada que pedir
```

### Ubicación en segundo plano

`ACCESS_BACKGROUND_LOCATION` es especial: **desde Android 11 no se puede pedir junto con los demás**. Primero pides la ubicación normal; cuando la tengas, pides la de segundo plano, y Android manda al usuario a Ajustes para elegir "Permitir todo el tiempo". Lo ves completo en [Mapas y ubicación](34-mapas-ubicacion.md).

### Pasos y actividad física

```kotlin
val permisoPasos =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) Manifest.permission.ACTIVITY_RECOGNITION
    else null   // antes de Android 10 no hacía falta
```

---

## 9. Permisos especiales: ir a Ajustes

Algunos permisos no tienen diálogo. Se comprueban con su propia API y se pide al usuario que los active en una pantalla de Ajustes:

| Permiso | Comprobar | Pantalla de Ajustes |
|---|---|---|
| Alarmas exactas | `alarmManager.canScheduleExactAlarms()` | `Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM` |
| Mostrar sobre otras apps | `Settings.canDrawOverlays(context)` | `Settings.ACTION_MANAGE_OVERLAY_PERMISSION` |
| Todos los archivos | `Environment.isExternalStorageManager()` | `Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION` |
| Ignorar optimización de batería | `powerManager.isIgnoringBatteryOptimizations(pkg)` | `Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` |

```kotlin
// Ejemplo: alarmas exactas (lo usas en el tema de Alarmas)
val alarmManager = context.getSystemService(AlarmManager::class.java)
if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !alarmManager.canScheduleExactAlarms()) {
    context.startActivity(
        Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:${context.packageName}"))
    )
}
```

---

## 10. Hardware opcional: `<uses-feature>`

Si pides `CAMERA`, Google Play da por hecho que **tu app necesita cámara** y no la muestra en aparatos sin cámara (algunas tablets, TV). Si la cámara es opcional, dilo:

```xml
<uses-feature android:name="android.hardware.camera" android:required="false" />
<uses-feature android:name="android.hardware.bluetooth_le" android:required="false" />
<uses-feature android:name="android.hardware.location.gps" android:required="false" />
```

Y en el código comprueba que existe antes de usarla:

```kotlin
val tieneCamara = context.packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY)
```

> Más sobre `hasSystemFeature` en [Información del dispositivo](25-informacion-dispositivo.md).

---

## 11. Proyecto: un gestor de permisos reutilizable (MVVM)

Vamos a hacer una pieza que puedas copiar en cualquier pantalla: un composable `PedirPermisos` que muestra el diálogo, la explicación o el botón de Ajustes según el caso, y un ViewModel que recuerda si ya lo pediste.

```
presentation/permisos/
├── EstadoPermiso.kt
├── PermisosViewModel.kt
└── PedirPermisos.kt
```

### `EstadoPermiso.kt`

```kotlin
package com.example.tatisnelaexcercise.presentation.permisos

enum class EstadoPermiso { CONCEDIDO, EXPLICAR, BLOQUEADO, SIN_PEDIR }

/** Lo que necesita la pantalla para pedir un grupo de permisos. */
data class SolicitudPermiso(
    val permisos: List<String>,
    val titulo: String,          // "Cámara"
    val porQue: String           // "La usamos para la foto de cada plato."
)
```

### `PermisosViewModel.kt`

El ViewModel solo recuerda qué permisos ya se pidieron, con `SavedStateHandle` para que sobreviva a la rotación. Si quieres que dure aunque se cierre la app, cámbialo por [DataStore](06-datastore.md).

```kotlin
@HiltViewModel
class PermisosViewModel @Inject constructor(
    private val estadoGuardado: SavedStateHandle
) : ViewModel() {

    private val _pedidos = estadoGuardado.getStateFlow("pedidos", emptyList<String>())
    val pedidos: StateFlow<List<String>> = _pedidos

    fun marcarPedidos(permisos: List<String>) {
        estadoGuardado["pedidos"] = (_pedidos.value + permisos).distinct()
    }
}
```

### `PedirPermisos.kt`

```kotlin
@Composable
fun PedirPermisos(
    solicitud: SolicitudPermiso,
    viewModel: PermisosViewModel = hiltViewModel(),
    contenido: @Composable () -> Unit           // lo que se ve cuando hay permiso
) {
    val context = LocalContext.current
    val activity = LocalActivity.current ?: return
    val pedidos by viewModel.pedidos.collectAsStateWithLifecycle()

    fun calcular() = activity.estadoDe(
        permisos = solicitud.permisos,
        yaPedido = solicitud.permisos.any { it in pedidos }
    )

    var estado by remember { mutableStateOf(calcular()) }

    val lanzador = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) {
        viewModel.marcarPedidos(solicitud.permisos)
        estado = activity.estadoDe(solicitud.permisos, yaPedido = true)
    }

    // Cada vez que vuelve a la pantalla (por si cambió en Ajustes)
    LifecycleResumeEffect(pedidos) {
        estado = calcular()
        onPauseOrDispose { }
    }

    // La primera vez, lo pedimos solo
    LaunchedEffect(Unit) {
        if (estado == EstadoPermiso.SIN_PEDIR) lanzador.launch(solicitud.permisos.toTypedArray())
    }

    when (estado) {
        EstadoPermiso.CONCEDIDO -> contenido()

        EstadoPermiso.SIN_PEDIR, EstadoPermiso.EXPLICAR -> TarjetaPermiso(
            titulo = "Necesitamos: ${solicitud.titulo}",
            texto = solicitud.porQue,
            boton = "Dar permiso",
            onClick = { lanzador.launch(solicitud.permisos.toTypedArray()) }
        )

        EstadoPermiso.BLOQUEADO -> TarjetaPermiso(
            titulo = "${solicitud.titulo} bloqueado",
            texto = "Lo rechazaste dos veces. Actívalo en Ajustes → Permisos.",
            boton = "Abrir Ajustes",
            onClick = { context.abrirAjustesDeLaApp() }
        )
    }
}

@Composable
private fun TarjetaPermiso(titulo: String, texto: String, boton: String, onClick: () -> Unit) {
    Card(Modifier.fillMaxWidth().padding(16.dp)) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Icon(Icons.Outlined.Lock, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
            Text(titulo, style = MaterialTheme.typography.titleMedium)
            Text(texto, style = MaterialTheme.typography.bodyMedium)
            Button(onClick = onClick) { Text(boton) }
        }
    }
}
```

### Usarlo en cualquier pantalla

```kotlin
@Composable
fun FotoDelPlatoScreen() {
    PedirPermisos(
        solicitud = SolicitudPermiso(
            permisos = listOf(Manifest.permission.CAMERA),
            titulo = "Cámara",
            porQue = "La usamos para tomar la foto de cada plato. Las fotos se quedan en tu teléfono."
        )
    ) {
        VistaPreviaCamara()
    }
}
```

Y para el mapa:

```kotlin
PedirPermisos(
    solicitud = SolicitudPermiso(
        permisos = listOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION),
        titulo = "Ubicación",
        porQue = "Para mostrar dónde va el domiciliario."
    )
) { MapaDomicilio() }
```

### Por qué está hecho así

- **El composable** pide los permisos, porque el lanzador y la `Activity` son cosas de la interfaz.
- **El ViewModel** solo guarda datos (qué se pidió). No recibe un `Context` ni una `Activity`.
- **`LifecycleResumeEffect`** corrige el estado si el usuario lo cambió en Ajustes.
- La pantalla que lo usa no sabe nada de permisos: solo le pasa el contenido.

---

## 12. Probar los permisos con adb

Para repetir el flujo sin desinstalar la app:

```bash
# Quitar un permiso
adb shell pm revoke com.example.tatisnelaexcercise android.permission.CAMERA

# Darlo
adb shell pm grant com.example.tatisnelaexcercise android.permission.CAMERA

# Borrar todo: vuelve a "nunca pedido" (también borra los datos de la app)
adb shell pm clear com.example.tatisnelaexcercise
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Declarar un permiso | `<uses-permission>` en el manifest |
| Saber si lo tengo | `ContextCompat.checkSelfPermission(...) == PERMISSION_GRANTED` |
| Pedir uno | `rememberLauncherForActivityResult(RequestPermission())` + `launch(permiso)` |
| Pedir varios | `RequestMultiplePermissions()` + `launch(arrayOf(...))` |
| Saber si explicar | `ActivityCompat.shouldShowRequestPermissionRationale(activity, permiso)` |
| Mandar a Ajustes | `Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, ...)` |
| Comprobar al volver | `LifecycleResumeEffect` |
| Permiso solo en algunas versiones | `android:maxSdkVersion` + `if (Build.VERSION.SDK_INT >= ...)` |
| Hardware opcional | `<uses-feature android:required="false">` + `hasSystemFeature` |

---

## Errores comunes

- **Olvidar el `<uses-permission>`**: `launch` responde `false` al instante sin mostrar nada. Revisa el manifest primero.
- **Llamar a `launch` en el cuerpo del composable**: se ejecuta en cada recomposición. Hazlo en un `onClick` o en un `LaunchedEffect`.
- **Pedir `POST_NOTIFICATIONS` en Android 12 o menos**: no existe y la respuesta es `false`. Comprueba `SDK_INT >= 33`.
- **Pedir `ACCESS_BACKGROUND_LOCATION` junto con la ubicación normal**: desde Android 11 el sistema lo ignora. Pídelo después, por separado.
- **Pedir solo `ACCESS_FINE_LOCATION`**: en Android 12+ hay que pedir también `COARSE`, o el diálogo no aparece.
- **Guardar "ya tengo permiso" para siempre**: el usuario puede quitarlo, puede ser "solo esta vez" y Android lo revoca en apps sin uso. Compruébalo cada vez.
- **Pedir todos los permisos al abrir la app**: el usuario no entiende para qué y dice que no. Pide justo antes de usar la función.
- **Pasar la `Activity` al ViewModel** para pedir permisos: fuga de memoria. Los permisos se piden desde la interfaz.

---

## Ejercicios

1. **Linterna.** Haz un botón que pida `CAMERA` y, si se concede, encienda la linterna con `CameraManager.setTorchMode`.
2. **Los cuatro casos.** Con `adb shell pm revoke` y rechazando dos veces, haz que tu pantalla pase por `SIN_PEDIR`, `EXPLICAR`, `BLOQUEADO` y `CONCEDIDO`. Muestra el estado en un `Text`.
3. **Que dure.** Cambia `PermisosViewModel` para guardar la lista de permisos pedidos en DataStore (`stringSetPreferencesKey`).
4. **Notificaciones.** En TatisNelaExcercise, cuando un plato termine de cocinarse, pide `POST_NOTIFICATIONS` solo si es Android 13+ y aún no se ha concedido.
5. **Pantalla de permisos.** Haz una pantalla de ajustes que liste cámara, micrófono, ubicación y notificaciones con un icono verde o rojo según estén concedidos, y un botón para ir a Ajustes.

---

## Fuentes

- [Permisos en Android (visión general)](https://developer.android.com/guide/topics/permissions/overview)
- [Solicitar permisos en tiempo de ejecución](https://developer.android.com/training/permissions/requesting)
- [Permisos especiales](https://developer.android.com/training/permissions/requesting-special)
- [Lista de permisos (`Manifest.permission`)](https://developer.android.com/reference/android/Manifest.permission)
- [Buenas prácticas de permisos](https://developer.android.com/privacy-and-security/minimize-permission-requests)
- [Permisos de ubicación](https://developer.android.com/develop/sensors-and-location/location/permissions)
- [Permisos de Bluetooth](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Permiso de notificaciones](https://developer.android.com/develop/ui/views/notifications/notification-permission)
- [`<uses-feature>`](https://developer.android.com/guide/topics/manifest/uses-feature-element)
