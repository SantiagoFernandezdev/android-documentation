# Almacenamiento y permisos

> Cómo guarda archivos una app Android hoy: la carpeta privada de la app, las fotos y descargas del usuario (MediaStore), los archivos que el usuario elige (Storage Access Framework) y el permiso de "todos los archivos". Todo con Jetpack Compose y MVVM, con los permisos que pide cada versión de Android.
> Escrito el 30 de noviembre de 2026 contra la documentación oficial de Android. Para dibujar las imágenes que aquí se guardan, mira el tema de Canvas.

| Pieza | De dónde viene |
|---|---|
| `ContentResolver`, `MediaStore`, `File`, `Environment` | Android (no necesitas dependencias) |
| `rememberLauncherForActivityResult`, `ActivityResultContracts` | `androidx.activity:activity-compose` (ya la tienes en un proyecto Compose) |
| `DocumentFile` (crear carpetas en una carpeta elegida) | `androidx.documentfile:documentfile` 1.1.0 |
| `AsyncImage` para mostrar fotos por `Uri` | Coil, que ya usas desde el tema de Hilt |

---

## 1. El mapa: dónde puede guardar tu app

Piensa en el teléfono como un edificio. Tu app tiene **su propio cuarto** (nadie más entra), un **cuarto en el sótano** que también es suyo, y luego están las **zonas comunes** del usuario: Fotos, Descargas, Documentos.

| Lugar | Ruta típica | ¿Permiso? | ¿Lo ve el usuario? | ¿Se borra al desinstalar? |
|---|---|---|---|---|
| Interno de la app | `/data/data/<paquete>/files` | No | No | Sí |
| Caché interna | `/data/data/<paquete>/cache` | No | No | Sí (y Android puede borrarla si falta espacio) |
| Externo **de la app** | `/storage/emulated/0/Android/data/<paquete>/files` | No | Poco (con un cable o un gestor de archivos, desde Android 11 casi no) | Sí |
| Fotos, videos, música (MediaStore) | `Pictures/`, `DCIM/`, `Movies/`, `Music/` | Para **leer lo de otras apps**, sí. Para **guardar lo tuyo**, no (Android 10+) | Sí, en la Galería | No |
| Descargas y Documentos | `Download/`, `Documents/` | Usa MediaStore (lo tuyo) o el selector del sistema (SAF) | Sí | No |
| Cualquier carpeta que el usuario elija | Lo que él quiera | No: el usuario la elige en el selector | Sí | No |
| Todo el almacenamiento | `/storage/emulated/0/...` | `MANAGE_EXTERNAL_STORAGE` (muy restringido) | Sí | No |

> **"Externo" no significa tarjeta SD.** En Android, "almacenamiento externo" es la parte compartida que ve el usuario (`/storage/emulated/0`), aunque esté dentro del teléfono. La SD, si existe, es un volumen externo **adicional**.

**Regla de oro para elegir:**

1. ¿Solo tu app usa el archivo? → **interno** (`filesDir`).
2. ¿Es una foto, video o audio que el usuario quiere ver en la Galería? → **MediaStore**.
3. ¿El usuario quiere elegir dónde guardarlo o qué archivo abrir? → **SAF** (selector del sistema).
4. ¿Solo quieres que el usuario elija una foto? → **Photo Picker** (sin permisos).
5. ¿Tu app es un gestor de archivos o un antivirus? → recién ahí, `MANAGE_EXTERNAL_STORAGE`.

## 2. Qué cambió en cada versión

Este es el motivo por el que el almacenamiento confunde: las reglas cambiaron mucho.

| Android | API | Qué cambió |
|---|---|---|
| 9 o menos | ≤ 28 | Con `READ_EXTERNAL_STORAGE` y `WRITE_EXTERNAL_STORAGE` leías y escribías **cualquier** archivo con `File("/storage/emulated/0/...")`. |
| 10 | 29 | Llega el **almacenamiento con alcance** (*scoped storage*): cada app ve su carpeta y lo que ella crea. Aparecen `RELATIVE_PATH` e `IS_PENDING` en MediaStore. |
| 11 | 30 | El *scoped storage* es obligatorio. `WRITE_EXTERNAL_STORAGE` **ya no hace nada**. Aparece `MANAGE_EXTERNAL_STORAGE`. Ninguna app (ni con ese permiso) puede entrar en `Android/data` de otra. |
| 13 | 33 | `READ_EXTERNAL_STORAGE` se divide en **`READ_MEDIA_IMAGES`**, **`READ_MEDIA_VIDEO`** y **`READ_MEDIA_AUDIO`**. Para documentos (PDF, txt) no hay permiso: se usa SAF. |
| 14 | 34 | **Acceso parcial**: el usuario puede decir "solo estas fotos". Nuevo permiso `READ_MEDIA_VISUAL_USER_SELECTED`. |
| 15 y 16 | 35, 36 | Sin cambios grandes de permisos. Google Play exige que las apps que solo eligen fotos de vez en cuando usen el **Photo Picker** y no pidan `READ_MEDIA_IMAGES`. |

Conclusión práctica: **escribir lo tuyo casi nunca necesita permisos**. Los permisos son para **leer lo que crearon otras apps**.

## 3. Almacenamiento interno: el cuarto privado de la app

Es el más fácil. No pide permisos y nadie más lo ve. Funciona con `java.io.File` normal.

```kotlin
// Carpetas base (las da el Context)
val archivos: File = context.filesDir      // /data/data/<paquete>/files
val cache: File = context.cacheDir         // /data/data/<paquete>/cache
```

### a) Crear una carpeta

```kotlin
val carpetaNotas = File(context.filesDir, "notas")
if (!carpetaNotas.exists()) {
    carpetaNotas.mkdirs()          // mkdirs crea también las carpetas intermedias
}
```

- `mkdir()` crea **una** carpeta; falla si la de arriba no existe.
- `mkdirs()` crea **toda** la ruta (`notas/2026/noviembre`). Úsala casi siempre.
- Las dos devuelven `false` si la carpeta ya existía; por eso se mira `exists()` antes, o se ignora el resultado.

### b) Escribir y leer un archivo de texto

```kotlin
val archivo = File(carpetaNotas, "compras.txt")

archivo.writeText("Leche\nPan\nHuevos")      // crea o reemplaza
archivo.appendText("\nCafé")                 // agrega al final

val contenido: String = archivo.readText()
val lineas: List<String> = archivo.readLines()
```

### c) Listar y borrar

```kotlin
val nombres: List<String> = carpetaNotas.listFiles()
    ?.filter { it.isFile }
    ?.map { it.name }
    ?: emptyList()

File(carpetaNotas, "compras.txt").delete()
carpetaNotas.deleteRecursively()             // borra la carpeta y todo lo que tenga
```

### d) Atajos del Context

```kotlin
context.openFileOutput("config.txt", Context.MODE_PRIVATE).use { it.write("hola".toByteArray()) }
val texto = context.openFileInput("config.txt").bufferedReader().use { it.readText() }
context.fileList()                           // nombres de archivos en filesDir
context.deleteFile("config.txt")
```

> **Siempre fuera del hilo principal.** Leer o escribir archivos es lento. Hazlo dentro de `withContext(Dispatchers.IO)` (tema de Corrutinas), normalmente en el repositorio.

### e) Ver los archivos en Android Studio

**View → Tool Windows → Device Explorer** → `data/data/com.example.tatisnelaexcercise/files`. Ahí verás tu carpeta `notas`. Clic derecho → **Save As** para bajarte un archivo al Mac.

## 4. Almacenamiento externo de la app

Es como el interno, pero en la parte compartida. Sirve para archivos grandes (videos que descarga la app, por ejemplo). Tampoco pide permisos.

```kotlin
// /storage/emulated/0/Android/data/<paquete>/files/Pictures
val fotosDeLaApp: File? = context.getExternalFilesDir(Environment.DIRECTORY_PICTURES)

// /storage/emulated/0/Android/data/<paquete>/files/exportaciones
val exportaciones: File? = context.getExternalFilesDir("exportaciones")

// Caché externa
val cacheExterna: File? = context.externalCacheDir
```

Devuelven `File?` porque el almacenamiento externo puede no estar disponible. Compruébalo así:

```kotlin
fun externoDisponible(): Boolean =
    Environment.getExternalStorageState() == Environment.MEDIA_MOUNTED
```

> Las fotos guardadas aquí **no aparecen en la Galería** y se borran al desinstalar. Si el usuario debe conservarlas, usa MediaStore (sección 8).

### Ver el espacio libre

```kotlin
fun espacioLibre(carpeta: File): String {
    val stat = StatFs(carpeta.path)
    val libres = stat.availableBytes
    val total = stat.totalBytes
    return "%.1f GB libres de %.1f GB".format(libres / 1e9, total / 1e9)
}

// Uso
espacioLibre(context.filesDir)
espacioLibre(Environment.getExternalStorageDirectory())   // leer el tamaño sí está permitido
```

### Ver los volúmenes (memoria interna, tarjeta SD, USB)

```kotlin
val storageManager = context.getSystemService(StorageManager::class.java)
storageManager.storageVolumes.forEach { volumen ->
    Log.d("Volumenes", "${volumen.getDescription(context)} · extraíble=${volumen.isRemovable} · estado=${volumen.state}")
}
// Memoria interna compartida · extraíble=false · estado=mounted
// Tarjeta SD SanDisk          · extraíble=true  · estado=mounted

// Las carpetas propias de tu app en cada volumen (la [0] es la principal)
val carpetasPorVolumen: Array<File?> = context.getExternalFilesDirs(null)
```

## 5. Permisos: declarar, comprobar y pedir

Un permiso "peligroso" (como leer las fotos de otras apps) se hace en **tres pasos**:

1. **Declararlo** en el `AndroidManifest.xml`.
2. **Comprobar** si ya lo tienes (`checkSelfPermission`).
3. **Pedirlo** con el diálogo del sistema (`rememberLauncherForActivityResult`).

### 5.1 El manifest

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- Android 12 o menos: leer fotos de otras apps -->
    <uses-permission
        android:name="android.permission.READ_EXTERNAL_STORAGE"
        android:maxSdkVersion="32" />

    <!-- Android 9 o menos: guardar en Pictures/Download sin MediaStore moderno -->
    <uses-permission
        android:name="android.permission.WRITE_EXTERNAL_STORAGE"
        android:maxSdkVersion="28" />

    <!-- Android 13+: uno por tipo de medio. Pide solo los que uses -->
    <uses-permission android:name="android.permission.READ_MEDIA_IMAGES" />
    <!-- <uses-permission android:name="android.permission.READ_MEDIA_VIDEO" /> -->
    <!-- <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" /> -->

    <!-- Android 14+: acceso parcial ("solo estas fotos") -->
    <uses-permission android:name="android.permission.READ_MEDIA_VISUAL_USER_SELECTED" />

    <application ...>
    </application>
</manifest>
```

`maxSdkVersion` dice "solo pide esto hasta esa versión". Así, en un Android 15, la app ni siquiera muestra `READ_EXTERNAL_STORAGE`.

### 5.2 Qué permiso toca según la versión

Ponlo en un archivo aparte, por ejemplo `permisos/PermisosAlmacenamiento.kt`:

```kotlin
package com.example.tatisnelaexcercise.permisos

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat

/** Los permisos que hay que pedir para leer fotos, según la versión de Android. */
fun permisosParaLeerFotos(): Array<String> = when {
    Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE -> arrayOf(   // 34
        Manifest.permission.READ_MEDIA_IMAGES,
        Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED
    )
    Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU -> arrayOf(            // 33
        Manifest.permission.READ_MEDIA_IMAGES
    )
    else -> arrayOf(Manifest.permission.READ_EXTERNAL_STORAGE)
}

enum class AccesoFotos { TOTAL, PARCIAL, NINGUNO }

private fun Context.tiene(permiso: String) =
    ContextCompat.checkSelfPermission(this, permiso) == PackageManager.PERMISSION_GRANTED

/** Comprueba qué acceso tenemos ahora mismo. */
fun Context.accesoFotos(): AccesoFotos = when {
    Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
        tiene(Manifest.permission.READ_MEDIA_IMAGES) -> AccesoFotos.TOTAL

    Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE &&
        tiene(Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED) -> AccesoFotos.PARCIAL

    Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU &&
        tiene(Manifest.permission.READ_EXTERNAL_STORAGE) -> AccesoFotos.TOTAL

    else -> AccesoFotos.NINGUNO
}
```

> **¿Por qué se piden los dos en Android 14?** Si pides `READ_MEDIA_IMAGES` junto con `READ_MEDIA_VISUAL_USER_SELECTED`, el diálogo muestra tres opciones: "Permitir todo", "Seleccionar fotos" y "No permitir". Si el usuario elige "Seleccionar fotos", solo recibes `READ_MEDIA_VISUAL_USER_SELECTED`, y MediaStore te devuelve únicamente esas fotos.

### 5.3 Pedirlo desde Compose

`rememberLauncherForActivityResult` crea un "lanzador". Le dices **qué contrato** usar (aquí: pedir varios permisos) y **qué hacer con la respuesta**. Luego, al pulsar un botón, llamas a `launch(...)`.

```kotlin
@Composable
fun PermisoFotosScreen() {
    val context = LocalContext.current
    var acceso by remember { mutableStateOf(context.accesoFotos()) }

    val pedirPermisos = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestMultiplePermissions()
    ) { resultado: Map<String, Boolean> ->
        // resultado = { "android.permission.READ_MEDIA_IMAGES" to false, ...VISUAL_USER_SELECTED to true }
        acceso = context.accesoFotos()
    }

    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(
            when (acceso) {
                AccesoFotos.TOTAL -> "Puedes ver todas las fotos"
                AccesoFotos.PARCIAL -> "Solo ves las fotos que elegiste"
                AccesoFotos.NINGUNO -> "Sin acceso a las fotos"
            }
        )
        if (acceso != AccesoFotos.TOTAL) {
            Button(onClick = { pedirPermisos.launch(permisosParaLeerFotos()) }) {
                Text(if (acceso == AccesoFotos.PARCIAL) "Elegir más fotos" else "Dar acceso a las fotos")
            }
        }
    }
}
```

Para **un solo** permiso usa `ActivityResultContracts.RequestPermission()`; su respuesta es un `Boolean` y lanzas con `launch(Manifest.permission.CAMERA)`.

> **Vuelve a comprobar al regresar a la app.** El usuario puede quitarte el permiso desde Ajustes mientras la app está en segundo plano. Con `LifecycleResumeEffect` (de `lifecycle-runtime-compose`) se recalcula cada vez que la pantalla vuelve:
>
> ```kotlin
> LifecycleResumeEffect(Unit) {
>     acceso = context.accesoFotos()
>     onPauseOrDispose { }
> }
> ```

### 5.4 Cuando el usuario dice que no

Android solo deja mostrar el diálogo **dos veces**. Si el usuario rechaza dos veces, `launch()` ya no muestra nada y la respuesta llega como `false` al instante. Para distinguir los casos usa `shouldShowRequestPermissionRationale`:

| `shouldShowRequestPermissionRationale` | Significa | Qué hacer |
|---|---|---|
| `false` y nunca lo pediste | Primera vez | Pedirlo directamente |
| `true` | Lo rechazó una vez | Explicar **por qué** lo necesitas y volver a pedirlo |
| `false` después de pedirlo | Lo rechazó dos veces (o "No volver a preguntar") | Mandarlo a Ajustes de la app |

```kotlin
@Composable
fun BotonPermisoConExplicacion(onConcedido: () -> Unit) {
    val context = LocalContext.current
    val activity = LocalActivity.current ?: return        // androidx.activity.compose
    var mostrarExplicacion by remember { mutableStateOf(false) }
    var mandarAAjustes by remember { mutableStateOf(false) }

    val pedir = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { resultado ->
        when {
            context.accesoFotos() != AccesoFotos.NINGUNO -> onConcedido()
            permisosParaLeerFotos().any {
                ActivityCompat.shouldShowRequestPermissionRationale(activity, it)
            } -> mostrarExplicacion = true
            else -> mandarAAjustes = true                  // bloqueado
        }
    }

    Button(onClick = { pedir.launch(permisosParaLeerFotos()) }) { Text("Ver mis fotos") }

    if (mostrarExplicacion) {
        AlertDialog(
            onDismissRequest = { mostrarExplicacion = false },
            title = { Text("Necesitamos tus fotos") },
            text = { Text("Las usamos para que elijas la foto de cada plato. No subimos nada a internet.") },
            confirmButton = {
                TextButton(onClick = {
                    mostrarExplicacion = false
                    pedir.launch(permisosParaLeerFotos())
                }) { Text("Intentar de nuevo") }
            },
            dismissButton = { TextButton(onClick = { mostrarExplicacion = false }) { Text("Ahora no") } }
        )
    }

    if (mandarAAjustes) {
        AlertDialog(
            onDismissRequest = { mandarAAjustes = false },
            title = { Text("Permiso bloqueado") },
            text = { Text("Actívalo en Ajustes → Permisos → Fotos y videos.") },
            confirmButton = {
                TextButton(onClick = {
                    mandarAAjustes = false
                    context.startActivity(
                        Intent(
                            Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package", context.packageName, null)
                        )
                    )
                }) { Text("Abrir Ajustes") }
            }
        )
    }
}
```

## 6. Photo Picker: elegir fotos **sin pedir permisos**

Si solo quieres que el usuario elija una foto (foto de perfil, foto de un plato), no pidas permisos: usa el selector de fotos del sistema. La app recibe **solo** las fotos elegidas, como `Uri`. Funciona desde Android 4.4 (en versiones viejas, a través de Google Play).

```kotlin
@Composable
fun ElegirFotoScreen() {
    var foto by remember { mutableStateOf<Uri?>(null) }
    var fotos by remember { mutableStateOf<List<Uri>>(emptyList()) }

    // Una sola foto
    val elegirUna = rememberLauncherForActivityResult(
        ActivityResultContracts.PickVisualMedia()
    ) { uri: Uri? -> if (uri != null) foto = uri }

    // Hasta 5 fotos
    val elegirVarias = rememberLauncherForActivityResult(
        ActivityResultContracts.PickMultipleVisualMedia(maxItems = 5)
    ) { uris: List<Uri> -> fotos = uris }

    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Button(onClick = {
            elegirUna.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
        }) { Text("Elegir una foto") }

        Button(onClick = {
            elegirVarias.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo))
        }) { Text("Elegir varias") }

        foto?.let {
            AsyncImage(model = it, contentDescription = null, modifier = Modifier.size(200.dp))
        }
        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(fotos) { uri ->
                AsyncImage(model = uri, contentDescription = null, modifier = Modifier.size(96.dp))
            }
        }
    }
}
```

Filtros: `ImageOnly`, `VideoOnly`, `ImageAndVideo` o `SingleMimeType("image/gif")`.

> **El `Uri` caduca.** Sirve mientras la app está abierta. Si quieres guardarlo en Room y abrirlo mañana, pide permiso persistente justo al recibirlo:
>
> ```kotlin
> context.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
> ```
>
> O, más seguro, **copia** la foto a tu `filesDir` y guarda esa ruta (sección 10).

## 7. Leer las fotos del teléfono con MediaStore

MediaStore es la **base de datos de medios** de Android: una tabla con todas las fotos, videos y audios. Se consulta con `contentResolver.query(...)` y devuelve un `Cursor` (filas y columnas, como en SQL).

Sin permisos, la consulta devuelve **solo las fotos que creó tu app**. Con `READ_MEDIA_IMAGES` devuelve todas; con acceso parcial, solo las elegidas.

```kotlin
data class FotoDispositivo(
    val uri: Uri,
    val nombre: String,
    val tamanoBytes: Long,
    val carpeta: String
)

suspend fun leerFotos(context: Context): List<FotoDispositivo> = withContext(Dispatchers.IO) {
    val coleccion =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
            MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL)
        else
            MediaStore.Images.Media.EXTERNAL_CONTENT_URI

    val columnas = arrayOf(
        MediaStore.Images.Media._ID,
        MediaStore.Images.Media.DISPLAY_NAME,
        MediaStore.Images.Media.SIZE,
        MediaStore.Images.Media.BUCKET_DISPLAY_NAME      // nombre de la carpeta: "Camera", "TatisNela"…
    )
    val orden = "${MediaStore.Images.Media.DATE_ADDED} DESC"

    val fotos = mutableListOf<FotoDispositivo>()
    context.contentResolver.query(coleccion, columnas, null, null, orden)?.use { cursor ->
        val colId = cursor.getColumnIndexOrThrow(MediaStore.Images.Media._ID)
        val colNombre = cursor.getColumnIndexOrThrow(MediaStore.Images.Media.DISPLAY_NAME)
        val colTamano = cursor.getColumnIndexOrThrow(MediaStore.Images.Media.SIZE)
        val colCarpeta = cursor.getColumnIndexOrThrow(MediaStore.Images.Media.BUCKET_DISPLAY_NAME)

        while (cursor.moveToNext()) {
            val id = cursor.getLong(colId)
            fotos += FotoDispositivo(
                uri = ContentUris.withAppendedId(coleccion, id),   // content://media/external/images/media/42
                nombre = cursor.getString(colNombre),
                tamanoBytes = cursor.getLong(colTamano),
                carpeta = cursor.getString(colCarpeta) ?: ""
            )
        }
    }
    fotos
}
```

### Filtrar: solo las fotos de una carpeta

Igual que un `WHERE` en SQL. `selection` lleva `?` y `selectionArgs` los valores:

```kotlin
// Solo Pictures/TatisNela (Android 10+)
val seleccion = "${MediaStore.Images.Media.RELATIVE_PATH} LIKE ?"
val argumentos = arrayOf("${Environment.DIRECTORY_PICTURES}/TatisNela%")
context.contentResolver.query(coleccion, columnas, seleccion, argumentos, orden)
```

### Mostrarlas en una cuadrícula

```kotlin
LazyVerticalGrid(columns = GridCells.Adaptive(110.dp)) {
    items(fotos, key = { it.uri }) { foto ->
        AsyncImage(
            model = foto.uri,              // Coil abre el content:// sin problema
            contentDescription = foto.nombre,
            contentScale = ContentScale.Crop,
            modifier = Modifier.aspectRatio(1f).padding(2.dp)
        )
    }
}
```

## 8. Crear una imagen y guardarla en la Galería

Aquí unimos dos cosas: **crear** un `Bitmap` (la imagen en memoria) y **guardarlo** en `Pictures/TatisNela` para que aparezca en la Galería. En Android 10+ **no necesitas ningún permiso**.

### 8.1 Crear un Bitmap

Con el `Canvas` de Android (el de `android.graphics`, no el de Compose) dibujas sobre un `Bitmap`:

```kotlin
fun crearTarjeta(texto: String): Bitmap {
    val bitmap = Bitmap.createBitmap(1080, 1080, Bitmap.Config.ARGB_8888)
    val canvas = android.graphics.Canvas(bitmap)

    canvas.drawColor(android.graphics.Color.parseColor("#6750A4"))

    val pincel = android.graphics.Paint().apply {
        color = android.graphics.Color.WHITE
        textSize = 96f
        isAntiAlias = true
        textAlign = android.graphics.Paint.Align.CENTER
    }
    canvas.drawCircle(540f, 400f, 200f, pincel)
    canvas.drawText(texto, 540f, 800f, pincel)
    return bitmap
}
```

> En el tema de Canvas verás cómo dibujar con Compose y cómo convertir lo que dibujas en pantalla en un `ImageBitmap`. Con `imageBitmap.asAndroidBitmap()` lo pasas a esta función de guardar.

### 8.2 Guardarlo con MediaStore

Los pasos son siempre los mismos:

1. **Describir** el archivo con `ContentValues` (nombre, tipo, carpeta).
2. **Insertar** la fila en MediaStore → te devuelve un `Uri` vacío.
3. **Escribir** los bytes en ese `Uri`.
4. **Marcarlo como terminado** (`IS_PENDING = 0`), para que la Galería lo muestre.

```kotlin
suspend fun guardarEnGaleria(
    context: Context,
    bitmap: Bitmap,
    nombre: String,
    carpeta: String = "TatisNela"
): Uri = withContext(Dispatchers.IO) {
    val resolver = context.contentResolver
    val moderno = Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q   // Android 10+

    val coleccion =
        if (moderno) MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY)
        else MediaStore.Images.Media.EXTERNAL_CONTENT_URI

    // 1. Describir
    val datos = ContentValues().apply {
        put(MediaStore.Images.Media.DISPLAY_NAME, "$nombre.png")
        put(MediaStore.Images.Media.MIME_TYPE, "image/png")
        if (moderno) {
            // Pictures/TatisNela: la carpeta se crea sola si no existe
            put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/$carpeta")
            put(MediaStore.Images.Media.IS_PENDING, 1)     // "todavía lo estoy escribiendo"
        }
    }

    // 2. Insertar
    val uri = resolver.insert(coleccion, datos)
        ?: throw IOException("MediaStore no pudo crear el archivo")

    try {
        // 3. Escribir
        resolver.openOutputStream(uri)?.use { salida ->
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, salida)
        } ?: throw IOException("No se pudo abrir el archivo")

        // 4. Terminado
        if (moderno) {
            datos.clear()
            datos.put(MediaStore.Images.Media.IS_PENDING, 0)
            resolver.update(uri, datos, null, null)
        }
        uri
    } catch (e: Exception) {
        resolver.delete(uri, null, null)                   // no dejar un archivo roto
        throw e
    }
}
```

- `PNG` no pierde calidad (bueno para dibujos). Para fotos usa `CompressFormat.JPEG, 90` y `"image/jpeg"`.
- `RELATIVE_PATH` **crea la carpeta** `Pictures/TatisNela`. No hay que llamar a `mkdirs()`.
- Si ya existe `dibujo.png`, Android lo llama `dibujo (1).png`; no lo sobrescribe.
- En Android 9 o menos (`moderno = false`) necesitas `WRITE_EXTERNAL_STORAGE` (ya está en el manifest con `maxSdkVersion="28"`) y la imagen va a la raíz de `Pictures`.

### 8.3 Leer, modificar o borrar lo que guardaste

```kotlin
// Leer los bytes de cualquier Uri (tuyo, del Photo Picker o de SAF)
val bitmap: Bitmap? = context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }

// Renombrar (solo archivos creados por tu app)
context.contentResolver.update(uri, ContentValues().apply {
    put(MediaStore.Images.Media.DISPLAY_NAME, "nuevo-nombre.png")
}, null, null)

// Borrar uno tuyo
context.contentResolver.delete(uri, null, null)
```

Para borrar o modificar fotos **de otras apps** (Android 11+), Android pide confirmación al usuario con `MediaStore.createDeleteRequest(...)` y un `rememberLauncherForActivityResult(ActivityResultContracts.StartIntentSenderForResult())`.

## 9. Guardar un archivo en Descargas

Para PDF, texto, CSV, ZIP… usa la colección `MediaStore.Downloads` (Android 10+). Mismo patrón que las imágenes.

```kotlin
suspend fun guardarEnDescargas(
    context: Context,
    nombre: String,            // "recetas.csv"
    mime: String,              // "text/csv"
    bytes: ByteArray
): Uri = withContext(Dispatchers.IO) {
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
        val resolver = context.contentResolver
        val datos = ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME, nombre)
            put(MediaStore.Downloads.MIME_TYPE, mime)
            put(MediaStore.Downloads.RELATIVE_PATH, "${Environment.DIRECTORY_DOWNLOADS}/TatisNela")
            put(MediaStore.Downloads.IS_PENDING, 1)
        }
        val uri = resolver.insert(
            MediaStore.Downloads.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), datos
        ) ?: throw IOException("No se pudo crear $nombre")

        resolver.openOutputStream(uri)?.use { it.write(bytes) }
        datos.clear()
        datos.put(MediaStore.Downloads.IS_PENDING, 0)
        resolver.update(uri, datos, null, null)
        uri
    } else {
        // Android 9 o menos: File directo + WRITE_EXTERNAL_STORAGE
        @Suppress("DEPRECATION")
        val carpeta = File(
            Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS),
            "TatisNela"
        ).apply { mkdirs() }
        val archivo = File(carpeta, nombre).apply { writeBytes(bytes) }
        Uri.fromFile(archivo)
    }
}

// Uso
guardarEnDescargas(context, "compras.txt", "text/plain", "Leche\nPan".toByteArray())
```

Otras carpetas públicas que acepta MediaStore en `RELATIVE_PATH`: `Documents/`, `DCIM/`, `Movies/`, `Music/`, `Alarms/`, `Ringtones/`, `Podcasts/`, `Audiobooks/`, `Recordings/`. Imágenes van en `Pictures` o `DCIM`; un `.txt` en `Documents` o `Download`.

## 10. Storage Access Framework (SAF): que el usuario elija

SAF abre el **selector de archivos del sistema** (la app "Archivos"). El usuario decide qué abrir o dónde guardar, y tu app recibe un `Uri`. **No pide permisos** y sirve para cualquier tipo de archivo y cualquier lugar: memoria interna, SD, Google Drive…

| Contrato | Para qué | Devuelve |
|---|---|---|
| `CreateDocument("text/plain")` | "Guardar como…": el usuario elige carpeta y nombre | `Uri?` del archivo nuevo |
| `OpenDocument()` | Abrir **un** archivo (PDF, txt, imagen…) | `Uri?` |
| `OpenMultipleDocuments()` | Abrir varios | `List<Uri>` |
| `OpenDocumentTree()` | Elegir una **carpeta** completa | `Uri?` de la carpeta |

### 10.1 "Guardar como…" y "Abrir…"

```kotlin
@Composable
fun NotasConSafScreen(viewModel: ArchivosViewModel = hiltViewModel()) {
    var texto by remember { mutableStateOf("") }

    val guardarComo = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("text/plain")
    ) { uri: Uri? ->
        uri?.let { viewModel.escribirTexto(it, texto) }
    }

    val abrir = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri: Uri? ->
        uri?.let { viewModel.leerTexto(it) { leido -> texto = leido } }
    }

    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(value = texto, onValueChange = { texto = it }, modifier = Modifier.fillMaxWidth().height(200.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { guardarComo.launch("nota.txt") }) { Text("Guardar como…") }    // nombre sugerido
            OutlinedButton(onClick = { abrir.launch(arrayOf("text/plain")) }) { Text("Abrir…") } // tipos MIME
        }
    }
}
```

Escribir y leer un `Uri` siempre se hace con el `contentResolver`, nunca con `File`:

```kotlin
// Escribir ("wt" = escribir y truncar: borra lo que hubiera antes)
context.contentResolver.openOutputStream(uri, "wt")?.use { it.write(texto.toByteArray()) }

// Leer
val texto = context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
```

### 10.2 Saber el nombre y tamaño de un `Uri`

Un `content://` no tiene "ruta". Para saber cómo se llama:

```kotlin
fun Context.nombreYTamano(uri: Uri): Pair<String, Long>? =
    contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE), null, null, null)
        ?.use { c ->
            if (c.moveToFirst()) c.getString(0) to c.getLong(1) else null
        }
```

### 10.3 Elegir una carpeta y crear subcarpetas dentro

Con `OpenDocumentTree` el usuario te da una carpeta entera. Con `DocumentFile` creas carpetas y archivos dentro, como si fuera `File`.

Dependencia:

```toml
[versions]
documentfile = "1.1.0"

[libraries]
androidx-documentfile = { group = "androidx.documentfile", name = "documentfile", version.ref = "documentfile" }
```

```kotlin
implementation(libs.androidx.documentfile)
```

```kotlin
val elegirCarpeta = rememberLauncherForActivityResult(
    ActivityResultContracts.OpenDocumentTree()
) { carpetaUri: Uri? ->
    if (carpetaUri != null) {
        // Para que el permiso sobreviva a reinicios del teléfono
        context.contentResolver.takePersistableUriPermission(
            carpetaUri,
            Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
        )
        viewModel.usarCarpeta(carpetaUri)        // guárdalo en DataStore como String: uri.toString()
    }
}

Button(onClick = { elegirCarpeta.launch(null) }) { Text("Elegir carpeta") }
```

En el repositorio:

```kotlin
suspend fun crearEnCarpetaElegida(
    context: Context,
    carpetaUri: Uri,
    bitmap: Bitmap
): Uri? = withContext(Dispatchers.IO) {
    val raiz = DocumentFile.fromTreeUri(context, carpetaUri) ?: return@withContext null

    // Crear (o reutilizar) la subcarpeta "Dibujos"
    val dibujos = raiz.findFile("Dibujos")?.takeIf { it.isDirectory }
        ?: raiz.createDirectory("Dibujos")
        ?: return@withContext null

    // Crear el archivo: el nombre va SIN extensión, la pone el tipo MIME
    val archivo = dibujos.createFile("image/png", "dibujo-${System.currentTimeMillis()}")
        ?: return@withContext null

    context.contentResolver.openOutputStream(archivo.uri)?.use {
        bitmap.compress(Bitmap.CompressFormat.PNG, 100, it)
    }
    archivo.uri
}

// Listar lo que hay en la carpeta
fun listarCarpeta(context: Context, carpetaUri: Uri): List<String> =
    DocumentFile.fromTreeUri(context, carpetaUri)
        ?.listFiles()
        ?.map { (if (it.isDirectory) "📁 " else "📄 ") + it.name }
        ?: emptyList()
```

Al abrir la app otro día, comprueba que el permiso sigue vivo:

```kotlin
val sigueValido = context.contentResolver.persistedUriPermissions
    .any { it.uri == carpetaUri && it.isWritePermission }
```

> **Límites de `OpenDocumentTree`** (Android 11+): el usuario **no puede** elegir la raíz del almacenamiento, ni `Download/` completa, ni `Android/data`. Sí puede elegir `Download/MiCarpeta` o cualquier otra.

### 10.4 Copiar un archivo elegido a tu carpeta privada

Es la forma más segura de "quedarte" con una foto o un PDF del usuario:

```kotlin
suspend fun copiarAPrivado(context: Context, origen: Uri, nombre: String): File = withContext(Dispatchers.IO) {
    val destino = File(File(context.filesDir, "importados").apply { mkdirs() }, nombre)
    context.contentResolver.openInputStream(origen)!!.use { entrada ->
        destino.outputStream().use { salida -> entrada.copyTo(salida) }
    }
    destino      // guarda destino.absolutePath en Room
}
```

## 11. "Leer rutas de afuera": por qué `File("/storage/...")` falla

Es el error más común al venir de tutoriales viejos:

```kotlin
// ❌ En Android 11+ esto lanza FileNotFoundException (EACCES) o devuelve una lista vacía
val docs = File("/storage/emulated/0/Download").listFiles()
val txt = File("/storage/emulated/0/Documents/notas.txt").readText()
```

Desde Android 10 una app **no puede recorrer** el almacenamiento compartido con rutas. Lo que sí funciona:

| Quieres… | Usa |
|---|---|
| Fotos, videos o audio de otras apps | MediaStore + `READ_MEDIA_*` (o el Photo Picker) |
| Un PDF, txt, zip… que el usuario tenga | `OpenDocument` (SAF) |
| Todos los archivos de una carpeta del usuario | `OpenDocumentTree` (SAF) |
| Archivos que tu app creó en `Pictures` o `Download` | MediaStore (los ves sin permiso) |
| Recorrer **todo** con `File` | `MANAGE_EXTERNAL_STORAGE` (sección 12) |

> Lo que sí está permitido desde Android 11: si tienes `READ_MEDIA_IMAGES`, puedes abrir una **foto** con su ruta (`File("/storage/emulated/0/DCIM/Camera/IMG_1.jpg")`). Pero las rutas solo se obtienen consultando MediaStore, así que en la práctica es mejor usar el `Uri`.

**`Uri` vs ruta:** acostúmbrate a guardar y pasar `Uri` (`content://...`). Coil, `contentResolver`, `Intent` de compartir… todos aceptan `Uri`. Para guardarlo en Room o DataStore: `uri.toString()`; para recuperarlo: `Uri.parse(texto)` (o `texto.toUri()` con core-ktx).

## 12. `MANAGE_EXTERNAL_STORAGE`: acceso a todos los archivos

Este permiso da acceso con `File` a casi todo `/storage/emulated/0`. No se pide con un diálogo: el usuario tiene que activarlo a mano en **Ajustes → Acceso a todos los archivos**.

### Limitaciones (léelas antes de usarlo)

- **Google Play casi nunca lo acepta.** Solo para gestores de archivos, antivirus, apps de copias de seguridad, gestores de documentos y algunas más. Hay que llenar un formulario de declaración y Google revisa la app. Si no cumples, rechazan la publicación.
- Aun con él, **no puedes entrar** en `Android/data/` ni `Android/obb/` de otras apps.
- No da acceso a la memoria **interna** de otras apps (`/data/data/...`).
- Para uso personal (una app solo para ti que no subes a Play), sí puedes usarlo sin problema.

### Cómo usarlo

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission
        android:name="android.permission.MANAGE_EXTERNAL_STORAGE"
        tools:ignore="ScopedStorage" />
```

```kotlin
fun tieneAccesoTotal(): Boolean =
    Build.VERSION.SDK_INT < Build.VERSION_CODES.R || Environment.isExternalStorageManager()

fun abrirAjusteAccesoTotal(context: Context) {
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        val intent = Intent(
            Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
            Uri.parse("package:${context.packageName}")
        )
        context.startActivity(intent)
    }
}
```

```kotlin
@Composable
fun AccesoTotalScreen() {
    val context = LocalContext.current
    var concedido by remember { mutableStateOf(tieneAccesoTotal()) }

    // El usuario vuelve de Ajustes → la pantalla se reanuda → comprobamos
    LifecycleResumeEffect(Unit) {
        concedido = tieneAccesoTotal()
        onPauseOrDispose { }
    }

    if (concedido) {
        val raiz = Environment.getExternalStorageDirectory()       // /storage/emulated/0
        val carpetas = remember { raiz.listFiles()?.filter { it.isDirectory }?.map { it.name }?.sorted() ?: emptyList() }
        LazyColumn { items(carpetas) { Text("📁 $it", Modifier.padding(8.dp)) } }
    } else {
        Button(onClick = { abrirAjusteAccesoTotal(context) }) { Text("Activar acceso a todos los archivos") }
    }
}
```

Con el permiso activo, crear carpetas en cualquier sitio es `File` normal:

```kotlin
val miCarpeta = File(Environment.getExternalStorageDirectory(), "TatisNela/Exportaciones")
miCarpeta.mkdirs()
File(miCarpeta, "datos.csv").writeText("plato,precio\nSopa,12000")
```

## 13. Todo junto con MVVM y Hilt

Toda la lógica de archivos va en el **repositorio** (capa `data`). El ViewModel solo llama y expone el estado. La pantalla solo lanza los selectores y muestra.

```
data/
  archivos/ArchivosRepository.kt
permisos/
  PermisosAlmacenamiento.kt
presentation/
  archivos/ArchivosUiState.kt
  archivos/ArchivosViewModel.kt
  archivos/ArchivosScreen.kt
```

### `data/archivos/ArchivosRepository.kt`

```kotlin
package com.example.tatisnelaexcercise.data.archivos

@Singleton
class ArchivosRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val resolver get() = context.contentResolver

    // --- Interno ---
    suspend fun guardarNota(nombre: String, texto: String) = withContext(Dispatchers.IO) {
        val carpeta = File(context.filesDir, "notas").apply { mkdirs() }
        File(carpeta, nombre).writeText(texto)
    }

    suspend fun listarNotas(): List<String> = withContext(Dispatchers.IO) {
        File(context.filesDir, "notas").listFiles()?.map { it.name }?.sorted() ?: emptyList()
    }

    // --- MediaStore ---
    suspend fun guardarImagen(bitmap: Bitmap, nombre: String): Uri =
        guardarEnGaleria(context, bitmap, nombre)          // la función de la sección 8

    suspend fun fotosDelTelefono(): List<FotoDispositivo> = leerFotos(context)   // sección 7

    // --- SAF ---
    suspend fun escribirTexto(uri: Uri, texto: String) = withContext(Dispatchers.IO) {
        resolver.openOutputStream(uri, "wt")?.use { it.write(texto.toByteArray()) }
            ?: throw IOException("No se pudo escribir")
    }

    suspend fun leerTexto(uri: Uri): String = withContext(Dispatchers.IO) {
        resolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
            ?: throw IOException("No se pudo leer")
    }
}
```

### `presentation/archivos/ArchivosUiState.kt`

```kotlin
data class ArchivosUiState(
    val fotos: List<FotoDispositivo> = emptyList(),
    val notas: List<String> = emptyList(),
    val cargando: Boolean = false,
    val mensaje: String? = null           // "Imagen guardada en Pictures/TatisNela"
)
```

### `presentation/archivos/ArchivosViewModel.kt`

```kotlin
@HiltViewModel
class ArchivosViewModel @Inject constructor(
    private val repo: ArchivosRepository
) : ViewModel() {

    private val _state = MutableStateFlow(ArchivosUiState())
    val state: StateFlow<ArchivosUiState> = _state.asStateFlow()

    init { cargarNotas() }

    fun cargarFotos() = viewModelScope.launch {
        _state.update { it.copy(cargando = true) }
        val fotos = runCatching { repo.fotosDelTelefono() }.getOrElse { emptyList() }
        _state.update { it.copy(fotos = fotos, cargando = false) }
    }

    fun cargarNotas() = viewModelScope.launch {
        _state.update { it.copy(notas = repo.listarNotas()) }
    }

    fun guardarNota(nombre: String, texto: String) = viewModelScope.launch {
        repo.guardarNota(nombre, texto)
        cargarNotas()
    }

    fun guardarTarjeta(texto: String) = viewModelScope.launch {
        runCatching { repo.guardarImagen(crearTarjeta(texto), "tarjeta-${System.currentTimeMillis()}") }
            .onSuccess { _state.update { it.copy(mensaje = "Imagen guardada en Pictures/TatisNela") } }
            .onFailure { e -> _state.update { it.copy(mensaje = "Error: ${e.message}") } }
        cargarFotos()
    }

    fun escribirTexto(uri: Uri, texto: String) = viewModelScope.launch {
        runCatching { repo.escribirTexto(uri, texto) }
            .onSuccess { _state.update { it.copy(mensaje = "Guardado") } }
            .onFailure { e -> _state.update { it.copy(mensaje = "Error: ${e.message}") } }
    }

    fun leerTexto(uri: Uri, alTerminar: (String) -> Unit) = viewModelScope.launch {
        runCatching { repo.leerTexto(uri) }.onSuccess(alTerminar)
    }

    fun mensajeMostrado() = _state.update { it.copy(mensaje = null) }
}
```

### `presentation/archivos/ArchivosScreen.kt`

```kotlin
@Composable
fun ArchivosScreen(viewModel: ArchivosViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val snackbar = remember { SnackbarHostState() }
    var acceso by remember { mutableStateOf(context.accesoFotos()) }

    val pedirPermisos = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) {
        acceso = context.accesoFotos()
        viewModel.cargarFotos()           // con o sin permiso: sin él, solo verá las suyas
    }

    LaunchedEffect(Unit) { viewModel.cargarFotos() }

    LaunchedEffect(state.mensaje) {
        state.mensaje?.let {
            snackbar.showSnackbar(it)
            viewModel.mensajeMostrado()
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(
            Modifier.padding(padding).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { viewModel.guardarTarjeta("Hola") }) { Text("Crear y guardar imagen") }
                if (acceso != AccesoFotos.TOTAL) {
                    OutlinedButton(onClick = { pedirPermisos.launch(permisosParaLeerFotos()) }) {
                        Text("Ver todas las fotos")
                    }
                }
            }

            if (state.cargando) LinearProgressIndicator(Modifier.fillMaxWidth())

            Text("${state.fotos.size} fotos", style = MaterialTheme.typography.titleMedium)
            LazyVerticalGrid(columns = GridCells.Adaptive(100.dp), modifier = Modifier.weight(1f)) {
                items(state.fotos, key = { it.uri }) { foto ->
                    AsyncImage(
                        model = foto.uri,
                        contentDescription = foto.nombre,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.aspectRatio(1f).padding(2.dp)
                    )
                }
            }
        }
    }
}
```

Pruébalo así: abre la pantalla **sin dar permisos** y pulsa "Crear y guardar imagen". La tarjeta aparece en la cuadrícula (es tuya) y en la Galería del emulador, dentro del álbum **TatisNela**. Luego pulsa "Ver todas las fotos", elige "Seleccionar fotos" y verás también las que marques.

## 14. Probar en el emulador

- **Meter fotos al emulador:** arrastra imágenes desde el Finder a la ventana del emulador; quedan en `Download/`. Abre la app Fotos o "Archivos" para que MediaStore las indexe.
- **Ver la carpeta pública:** Device Explorer → `sdcard/Pictures/TatisNela` (o `storage/emulated/0/...`).
- **Quitar un permiso para volver a probar:** Ajustes del emulador → Apps → tu app → Permisos, o en terminal:

```bash
adb shell pm revoke com.example.tatisnelaexcercise android.permission.READ_MEDIA_IMAGES
adb shell pm reset-permissions -p com.example.tatisnelaexcercise
```

- **Dar "todos los archivos" sin ir a Ajustes:**

```bash
adb shell appops set --uid com.example.tatisnelaexcercise MANAGE_EXTERNAL_STORAGE allow
```

## Resumen

| Quiero… | Herramienta | ¿Permiso? |
|---|---|---|
| Guardar datos que solo usa mi app | `context.filesDir` + `File` | No |
| Crear una carpeta en mi espacio | `File(filesDir, "x").mkdirs()` | No |
| Archivos grandes de la app | `getExternalFilesDir(...)` | No |
| Que el usuario elija una foto | Photo Picker (`PickVisualMedia`) | No |
| Ver las fotos del teléfono | MediaStore `query` | `READ_MEDIA_IMAGES` (13+) / `READ_EXTERNAL_STORAGE` (≤12) |
| Guardar una imagen en la Galería | MediaStore `insert` + `RELATIVE_PATH` | No (10+) |
| Guardar un archivo en Descargas | `MediaStore.Downloads` | No (10+) |
| "Guardar como…" / "Abrir…" | SAF `CreateDocument` / `OpenDocument` | No |
| Trabajar en una carpeta del usuario | SAF `OpenDocumentTree` + `DocumentFile` | No (el usuario la elige) |
| Recorrer todo el almacenamiento | `MANAGE_EXTERNAL_STORAGE` | Sí, en Ajustes, y Play casi nunca lo acepta |

## Errores comunes

| Error | Causa | Solución |
|---|---|---|
| `FileNotFoundException ... (Permission denied)` con `/storage/emulated/0/...` | Rutas directas bloqueadas por *scoped storage* | MediaStore o SAF |
| Pido `READ_EXTERNAL_STORAGE` en Android 13 y siempre dice que no | Ese permiso ya no existe en 13+ | Pide `READ_MEDIA_IMAGES` |
| El diálogo de permiso no aparece | Lo rechazaron dos veces, o no está en el manifest | Revisa el manifest; manda a Ajustes |
| Pido `WRITE_EXTERNAL_STORAGE` y no pasa nada | En Android 11+ no tiene efecto | Para guardar lo tuyo no hace falta |
| La imagen guardada no aparece en la Galería | Se quedó con `IS_PENDING = 1` o se guardó en `getExternalFilesDir` | Pon `IS_PENDING = 0` al terminar; usa MediaStore |
| `SecurityException` al abrir un `Uri` guardado ayer | El permiso del `Uri` era temporal | `takePersistableUriPermission` o copia el archivo |
| La app se congela ("App no responde") al guardar | Escritura en el hilo principal | `withContext(Dispatchers.IO)` |
| `createFile("image/png", "foto.png")` crea `foto.png.png` | `DocumentFile` añade la extensión según el MIME | Pasa el nombre sin extensión |
| La app crashea con "IllegalArgumentException: Primary directory ... not allowed" | `RELATIVE_PATH` en una carpeta que no corresponde al tipo (una imagen en `Download`) | Imágenes en `Pictures`/`DCIM`; archivos en `Download`/`Documents` |

## Ejercicios

1. Crea en `filesDir` la carpeta `recetas/postres` y guarda tres archivos `.txt`. Muéstralos en un `LazyColumn` y añade un botón para borrar cada uno.
2. Pide permiso de fotos y muestra el texto correcto en los tres casos: total, parcial y ninguno. Pruébalo en un emulador con Android 14 o superior.
3. Usa el Photo Picker para elegir la foto de un plato, cópiala a `filesDir/importados` y guarda la ruta en tu tabla de Room.
4. Dibuja algo con el tema de Canvas, conviértelo en `Bitmap` y guárdalo en `Pictures/TatisNela` con `guardarEnGaleria`.
5. Exporta tu lista de platos de Room como CSV a `Download/TatisNela/platos.csv`.
6. Con `OpenDocumentTree`, deja que el usuario elija una carpeta, guarda el `Uri` en DataStore y crea dentro una subcarpeta `Backups` con un archivo por día.

## Fuentes

- [Información general sobre el almacenamiento de datos y archivos](https://developer.android.com/training/data-storage)
- [Cómo acceder a archivos específicos de la app](https://developer.android.com/training/data-storage/app-specific)
- [Cómo acceder a archivos multimedia desde el almacenamiento compartido (MediaStore)](https://developer.android.com/training/data-storage/shared/media)
- [Cómo acceder a documentos y otros archivos (SAF)](https://developer.android.com/training/data-storage/shared/documents-files)
- [Selector de fotos](https://developer.android.com/training/data-storage/shared/photopicker)
- [Acceso parcial a fotos y videos (Android 14)](https://developer.android.com/about/versions/14/changes/partial-photo-video-access)
- [Permisos de medios granulares (Android 13)](https://developer.android.com/about/versions/13/behavior-changes-13#granular-media-permissions)
- [Administrar todos los archivos de un dispositivo](https://developer.android.com/training/data-storage/manage-all-files)
- [Solicitar permisos de tiempo de ejecución](https://developer.android.com/training/permissions/requesting)
- [Notas de versión de DocumentFile](https://developer.android.com/jetpack/androidx/releases/documentfile)
