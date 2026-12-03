# Android TV 1: fundamentos y primer proyecto

> **Android TV** es Android en la tele: televisores con Google TV, el Chromecast con Google TV, el Google TV Streamer y muchas cajas de otras marcas. Es el mismo Android que conoces, con **otra forma de usarse**: no hay pantalla táctil, el usuario está a **3 metros** y lo controla todo con un **mando de cruceta** (D-pad).
> En este primer tema vemos qué cambia respecto al móvil, Android TV frente a Google TV, cómo preparar el **manifest** (launcher de TV, banner, funciones opcionales), las librerías de **Compose para TV**, el diseño "a 3 metros" (tamaños, márgenes seguros, tema oscuro), el **emulador** y cómo instalar en una tele real con `adb`.
> Al final, el **esqueleto de "TatisNela TV"**: un módulo nuevo que se instala en la tele, aparece en el inicio con su banner y muestra una primera pantalla navegable con el mando. Lo iremos completando en los siguientes temas de TV.

| Pieza | Dependencia | Versión |
|---|---|---|
| Componentes de TV (Material 3 con foco) | `androidx.tv:tv-material` | 1.1.0 |
| Compose (lo de siempre) | BoM de Compose, `activity-compose` | Las de tu proyecto |
| Imágenes | Coil 3 | 3.6.3 (ya la tienes) |

**La ruta de Android TV**

| Tema | Qué aprendes |
|---|---|
| **1. Fundamentos** (este) | Manifest, banner, Compose para TV, emulador, diseño a 3 metros |
| [2. Foco y componentes](50-tv-foco-componentes.md) | Cómo se mueve el foco con el mando y los componentes de `tv-material` |
| [3. Pantallas de catálogo](51-tv-pantallas.md) | Menú lateral, carrusel, filas de contenido, detalle, búsqueda y ajustes |
| [4. Reproducir vídeo](52-tv-reproduccion.md) | Media3 en la tele, controles con el mando, MediaSession y PiP |
| [5. Integración y publicación](53-tv-integracion-publicar.md) | "Seguir viendo" en el inicio, voz, calidad y publicar en Play |

---

## 1. Qué cambia en la tele

| | Móvil | Tele |
|---|---|---|
| Distancia | 30 cm | **3 metros** ("interfaz de 10 pies") |
| Entrada | Dedo | **Mando con cruceta**: arriba, abajo, izquierda, derecha, OK, Atrás, Inicio |
| Táctil | Siempre | **Nunca** |
| Cámara, GPS, sensores, NFC, teléfono | Casi siempre | **Casi nunca** |
| Orientación | Vertical u horizontal | **Siempre horizontal** |
| Uso típico | Tareas cortas | Ver contenido: vídeos, música, juegos |
| Pantalla | 360 × 800 dp aprox. | **960 × 540 dp** (una tele 1080p con densidad 2.0) |
| Quién la usa | Una persona | Toda la familia |

La consecuencia más importante: **siempre hay un elemento con el foco**. El usuario no toca: mueve un "resaltado" con las flechas y pulsa OK. Si tu app no deja claro **dónde está el foco**, es inusable. Lo vemos a fondo en el [tema 2](50-tv-foco-componentes.md).

---

## 2. Android TV y Google TV

| | Android TV | Google TV |
|---|---|---|
| Qué es | El sistema operativo | Una **interfaz** de Google encima de Android TV |
| Pantalla de inicio | Filas de apps y "canales" de cada app | Recomendaciones de todas las apps juntas, perfiles, "Seguir viendo" |
| Dónde | Teles y cajas de varias marcas (muchas en hoteles, operadores) | Teles Sony, TCL, Hisense, Chromecast, Google TV Streamer… |
| Para tu app | Lo mismo: **una sola app** funciona en las dos | Lo mismo |

> Para ti, como desarrollador, son la misma plataforma. Las diferencias aparecen en cómo tu contenido llega al **inicio** del televisor, que vemos en el [tema 5](53-tv-integracion-publicar.md).

### 2.1 ¿Leanback o Compose?

Durante años, las apps de TV se hacían con **Leanback** (Fragments y Views). Hoy Google recomienda **Compose para TV** (`androidx.tv`), y Leanback solo recibe mantenimiento. Si ves tutoriales con `BrowseSupportFragment`, `Presenter` o `ArrayObjectAdapter`, son de Leanback: no empieces por ahí.

---

## 3. Organizar el proyecto

Tienes dos opciones:

| Opción | Cómo | Cuándo |
|---|---|---|
| **Una app para todo** | Mismo módulo `app`, la interfaz cambia según el dispositivo | Apps sencillas, pocos cambios |
| **Un módulo para TV** | Módulo `tv` (una app aparte) que comparte con el móvil los módulos de datos | Lo habitual: la UI de TV es muy distinta |

Recomendado para TatisNela:

```
TatisNelaExcercise/
├── app/            ← móvil (lo que ya tienes)
├── tv/             ← app de TV (nueva)
├── wear/           ← reloj (temas de Wear OS)
└── core/
    ├── data/       ← repositorios, Retrofit, Room (compartido)
    └── model/      ← clases Plato, Receta, Pedido (compartido)
```

> Los dos módulos de app pueden tener **el mismo `applicationId`** y subirse a Play en la misma ficha (Play entrega a cada dispositivo el AAB que le corresponde), o ids distintos. Con el mismo id, compartes valoraciones, compras y la ficha. Lo vemos en el [tema 5](53-tv-integracion-publicar.md).

Si todavía no quieres separar en `core/`, empieza con el módulo `tv` solo y copia lo que necesites. Separar en módulos lo puedes hacer después.

### 3.1 Crear el módulo

**File → New → New Module → Television (Android TV) → Empty Activity** (la plantilla ya usa Compose para TV). Ponle nombre `tv` y el paquete `com.example.tatisnelaexcercise` (o `.tv` si quieres id distinto).

---

## 4. El manifest de TV

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- 1. Es una app de TV, pero no la excluyas de otros dispositivos -->
    <uses-feature android:name="android.software.leanback" android:required="false" />

    <!-- 2. La tele NO tiene pantalla táctil: declárala opcional -->
    <uses-feature android:name="android.hardware.touchscreen" android:required="false" />

    <!-- 3. Otras funciones que una tele no tiene, si alguna librería las pide -->
    <uses-feature android:name="android.hardware.camera" android:required="false" />
    <uses-feature android:name="android.hardware.location.gps" android:required="false" />
    <uses-feature android:name="android.hardware.microphone" android:required="false" />

    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:name=".TvApp"
        android:banner="@drawable/banner_tv"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:theme="@style/Theme.TatisNelaTv">

        <activity
            android:name=".TvActivity"
            android:exported="true"
            android:screenOrientation="landscape">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <!-- 4. Lo que hace que aparezca en el inicio de la tele -->
                <category android:name="android.intent.category.LEANBACK_LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

| Punto | Si lo olvidas |
|---|---|
| `android.software.leanback` | Play no la ofrece como app de TV |
| `touchscreen required="false"` | **Play no la muestra en teles** (todas las apps piden táctil por defecto) |
| Otras funciones `required="false"` | Una sola función obligatoria que la tele no tenga oculta la app en Play |
| `LEANBACK_LAUNCHER` | La app se instala pero **no aparece** en el inicio de la tele |
| `android:banner` | Aparece un icono pequeño y feo, o Play la rechaza |

> **Cuidado con los permisos que implican funciones.** Pedir `CAMERA` hace que Android asuma `android.hardware.camera` obligatorio. Por eso declaramos esas funciones como opcionales aunque no las uses directamente: alguna librería podría pedir el permiso.

> Si tu app de TV y la de móvil están en **un solo módulo**, añade también la categoría `LAUNCHER` normal en el mismo `intent-filter` (o en otra Activity) para que aparezca en el móvil.

### 4.1 El banner

Es la imagen rectangular que se ve en la fila de apps del inicio.

| Requisito | Valor |
|---|---|
| Tamaño | **320 × 180 px** en `drawable-xhdpi` (es decir, 160 × 90 dp) |
| Contenido | Logo **y** nombre de la app, legibles |
| Fondo | Opaco (sin transparencias) |
| Idiomas | Si el nombre cambia por idioma, un banner por idioma (`drawable-es-xhdpi`) |

### 4.2 Tema sin barra de acciones

```xml
<!-- res/values/themes.xml del módulo tv -->
<style name="Theme.TatisNelaTv" parent="@android:style/Theme.DeviceDefault.NoActionBar">
    <item name="android:windowBackground">@android:color/black</item>
</style>
```

---

## 5. Compose para TV

### 5.1 Dependencias

```toml
# libs.versions.toml
[versions]
tvMaterial = "1.1.0"

[libraries]
androidx-tv-material = { group = "androidx.tv", name = "tv-material", version.ref = "tvMaterial" }
```

```kotlin
// tv/build.gradle.kts
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt)
}

android {
    namespace = "com.example.tatisnelaexcercise.tv"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.example.tatisnelaexcercise"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
    }
    buildFeatures { compose = true }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.tv.material)            // componentes de TV
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.coil.compose)
    implementation(libs.coil.network.okhttp)
    debugImplementation(libs.androidx.compose.ui.tooling)
}
```

### 5.2 Qué librería usar para cada cosa

| Necesito | Uso | Por qué |
|---|---|---|
| Botones, tarjetas, listas, pestañas, menú lateral, carrusel | **`androidx.tv.material3`** | Saben reaccionar al **foco**: se agrandan, cambian de color, tienen borde |
| Listas y filas (`LazyRow`, `LazyColumn`, `LazyVerticalGrid`) | **`androidx.compose.foundation`** (las normales) | Ya funcionan bien con el foco |
| Layouts (`Row`, `Column`, `Box`), `Modifier`, `Image` | Compose normal | Igual que en el móvil |
| Material 3 del móvil (`androidx.compose.material3`) | **Evítalo** en la tele | Sus componentes no muestran bien el foco |

> **`tv-foundation` ya no hace falta.** Antes traía `TvLazyRow` y `TvLazyColumn`; se quitaron porque las listas normales de Compose ya manejan el foco. Si un tutorial los usa, cámbialos por `LazyRow` y `LazyColumn`.

> **Ojo con los imports.** `Text`, `Button`, `Card`, `Surface`, `MaterialTheme`, `Icon`… existen en los dos paquetes. En el módulo de TV importa los de `androidx.tv.material3`. Si mezclas, verás elementos que no se resaltan al recibir el foco.

### 5.3 La Activity

```kotlin
@AndroidEntryPoint
class TvActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            TatisNelaTvTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    shape = RectangleShape,
                ) {
                    TvApp()
                }
            }
        }
    }
}
```

> El `Surface` de `androidx.tv.material3` sin `onClick` es el fondo (no recibe foco). Con `onClick` se convierte en algo pulsable que sí recibe foco.

### 5.4 El tema

Las teles se ven casi siempre a oscuras y en salón: el tema **oscuro** es la norma.

```kotlin
import androidx.tv.material3.MaterialTheme
import androidx.tv.material3.darkColorScheme

private val Verde = Color(0xFF3DDC84)

private val EsquemaTv = darkColorScheme(
    primary = Verde,
    onPrimary = Color(0xFF00390F),
    secondary = Color(0xFFFFB86B),
    background = Color(0xFF101412),
    surface = Color(0xFF1A1F1C),
    onSurface = Color(0xFFE2E3DF),
    border = Color(0xFF8B938A),
)

@Composable
fun TatisNelaTvTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = EsquemaTv,
        typography = MaterialTheme.typography,   // la tipografía de TV ya viene a escala de tele
        content = content,
    )
}
```

> Evita el **blanco puro** de fondo y los colores muy saturados: en una tele grande deslumbran y "sangran". Usa grises oscuros y un color de acento.

---

## 6. Diseñar para 3 metros

### 6.1 Tamaños

| Elemento | En la tele |
|---|---|
| Texto de cuerpo | **Mínimo 14 sp**, mejor 16-18 sp |
| Títulos | 24-36 sp |
| Botones y tarjetas | Grandes, con mucho espacio entre ellos |
| Cantidad de texto | **Poca**. Nadie lee párrafos en la tele |
| Elementos por fila | Que quepan 4-6 tarjetas, y se vea que hay **más** a la derecha (la última asoma cortada) |

La tipografía de `androidx.tv.material3.MaterialTheme` ya está pensada para la distancia; úsala (`MaterialTheme.typography.headlineMedium`, `titleLarge`, `bodyLarge`…).

### 6.2 Márgenes seguros (overscan)

Algunas teles **recortan los bordes** de la imagen. Deja un margen alrededor de todo lo importante:

```kotlin
object TvMargenes {
    val horizontal = 48.dp
    val vertical = 27.dp
}

Box(Modifier.fillMaxSize().padding(horizontal = TvMargenes.horizontal, vertical = TvMargenes.vertical)) {
    // contenido importante
}
```

> Los **fondos** (imágenes, colores) sí deben llegar hasta el borde. Solo el **contenido** (textos, botones) va dentro del margen.

### 6.3 Previews de TV

```kotlin
@Preview(device = Devices.TV_1080p, showBackground = true, backgroundColor = 0xFF101412)
@Composable
private fun InicioPreview() {
    TatisNelaTvTheme { InicioTv() }
}
```

`Devices.TV_1080p` y `Devices.TV_720p` dan el tamaño correcto (960 × 540 dp y 640 × 360 dp).

---

## 7. Probar: emulador y tele real

### 7.1 Emulador

**Device Manager → Create Virtual Device → TV → "Television (1080p)"** y una imagen de sistema **Google TV** (para ver la interfaz moderna) o **Android TV**.

Con el emulador abierto, usa las **flechas del teclado** como cruceta, **Enter** como OK y **Esc** como Atrás. También tienes un mando virtual en los controles extendidos.

### 7.2 Una tele o un Chromecast reales

1. En la tele: **Ajustes → Sistema → Información → Compilación del SO de Android TV**, pulsa OK **7 veces** para activar las opciones de desarrollador.
2. **Ajustes → Sistema → Opciones para desarrolladores → Depuración por USB** (y, si existe, **Depuración inalámbrica**).
3. Busca la IP de la tele en **Ajustes → Red**.
4. En tu ordenador:

```bash
adb connect 192.168.1.50:5555          # la IP de tu tele
adb devices                            # debe aparecer
./gradlew :tv:installDebug             # instala el módulo tv
```

La primera vez, la tele pide **permitir la depuración**: acepta con el mando.

> En el Chromecast con Google TV y el Google TV Streamer la depuración inalámbrica usa **emparejamiento** como en los móviles: `adb pair IP:PUERTO` con el código que muestra la tele, y luego `adb connect`.

### 7.3 Simular el mando desde la terminal

```bash
adb shell input keyevent KEYCODE_DPAD_RIGHT
adb shell input keyevent KEYCODE_DPAD_CENTER   # OK
adb shell input keyevent KEYCODE_BACK
adb shell input keyevent KEYCODE_MEDIA_PLAY_PAUSE
```

---

## 8. Proyecto: esqueleto de TatisNela TV

### 8.1 Qué vamos a hacer

TatisNela TV será una app de **recetas en vídeo** del restaurante: el cliente o el personal de cocina la abre en la tele, navega por categorías (sopas, platos fuertes, postres), ve el detalle de una receta y reproduce el vídeo. En este tema:

- Módulo `tv` con manifest, banner y tema.
- Aparece en el inicio de la tele.
- Una pantalla de bienvenida con tres botones navegables con el mando.

### 8.2 Modelo compartido

```kotlin
// core/model (o, por ahora, dentro de tv/)
data class Receta(
    val id: Int,
    val titulo: String,
    val categoria: String,
    val descripcion: String,
    val minutos: Int,
    val imagenUrl: String,
    val fondoUrl: String,
    val videoUrl: String,
)
```

### 8.3 Datos de prueba

```kotlin
object RecetasDemo {
    private const val VIDEO = "https://storage.googleapis.com/exoplayer-test-media-0/BigBuckBunny_320x180.mp4"

    val todas = listOf(
        Receta(1, "Ajiaco santafereño", "Sopas", "Tres papas, pollo y guascas.", 90,
            "https://picsum.photos/seed/ajiaco/400/225", "https://picsum.photos/seed/ajiaco/1280/720", VIDEO),
        Receta(2, "Sancocho de gallina", "Sopas", "Gallina criolla, yuca y mazorca.", 120,
            "https://picsum.photos/seed/sancocho/400/225", "https://picsum.photos/seed/sancocho/1280/720", VIDEO),
        Receta(3, "Bandeja paisa", "Platos fuertes", "Frijoles, chicharrón, arepa y más.", 75,
            "https://picsum.photos/seed/bandeja/400/225", "https://picsum.photos/seed/bandeja/1280/720", VIDEO),
        Receta(4, "Posta negra", "Platos fuertes", "Carne en salsa de panela.", 150,
            "https://picsum.photos/seed/posta/400/225", "https://picsum.photos/seed/posta/1280/720", VIDEO),
        Receta(5, "Arroz con leche", "Postres", "Canela, clavos y leche condensada.", 45,
            "https://picsum.photos/seed/arroz/400/225", "https://picsum.photos/seed/arroz/1280/720", VIDEO),
        Receta(6, "Postre de natas", "Postres", "Clásico bogotano.", 60,
            "https://picsum.photos/seed/natas/400/225", "https://picsum.photos/seed/natas/1280/720", VIDEO),
    )
}
```

> En el [tema 3](51-tv-pantallas.md) lo cambiaremos por un repositorio con Hilt que puede leer de Retrofit o de [Firebase](46-firebase.md).

### 8.4 Primera pantalla

```kotlin
@Composable
fun TvApp() {
    Box(
        Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(horizontal = TvMargenes.horizontal, vertical = TvMargenes.vertical)
    ) {
        Column(Modifier.align(Alignment.CenterStart)) {
            Text("TatisNela TV", style = MaterialTheme.typography.displayMedium)
            Spacer(Modifier.height(8.dp))
            Text(
                "Recetas en vídeo de nuestra cocina",
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f),
            )
            Spacer(Modifier.height(32.dp))

            val primero = remember { FocusRequester() }
            LaunchedEffect(Unit) { primero.requestFocus() }   // el foco empieza aquí

            Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Button(onClick = { /* tema 3 */ }, modifier = Modifier.focusRequester(primero)) {
                    Text("Ver recetas")
                }
                OutlinedButton(onClick = { }) { Text("Buscar") }
                OutlinedButton(onClick = { }) { Text("Ajustes") }
            }
        }
    }
}
```

Instala con `./gradlew :tv:installDebug`, abre la app desde el inicio de la tele y muévete con las flechas: el botón con foco se agranda y cambia de color. Eso lo hace `tv-material` sin que escribas nada.

### 8.5 Comprobar que Play la vería como app de TV

```bash
./gradlew :tv:bundleRelease
# En Android Studio: Build → Analyze APK… sobre el AAB y revisa el manifest:
# - leanback, touchscreen required="false"
# - LEANBACK_LAUNCHER
# - android:banner
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Que aparezca en el inicio de la tele | `LEANBACK_LAUNCHER` en el `intent-filter` |
| Que Play la ofrezca en teles | `android.software.leanback` + `touchscreen required="false"` |
| Banner del inicio | `android:banner`, 320 × 180 px en `drawable-xhdpi` |
| Componentes que muestran el foco | `androidx.tv:tv-material` (`androidx.tv.material3.*`) |
| Listas | `LazyRow` / `LazyColumn` normales |
| Tema | `darkColorScheme` de `androidx.tv.material3` |
| Márgenes seguros | ~48 dp a los lados y ~27 dp arriba y abajo |
| Preview | `@Preview(device = Devices.TV_1080p)` |
| Instalar en la tele | `adb connect IP` + `./gradlew :tv:installDebug` |
| Simular el mando | `adb shell input keyevent KEYCODE_DPAD_*` |

---

## Errores comunes

- **La app se instala pero no aparece en el inicio**: falta `LEANBACK_LAUNCHER`.
- **Play dice que la app no es compatible con teles**: falta `touchscreen required="false"`, o hay un permiso (cámara, ubicación) que implica una función obligatoria.
- **Los botones no se resaltan al moverse**: importaste `androidx.compose.material3.Button` en vez de `androidx.tv.material3.Button`.
- **Nada tiene foco al abrir la pantalla**: pide el foco inicial con un `FocusRequester` (lo vemos a fondo en el tema 2).
- **El texto se corta por los bordes en algunas teles**: no respetaste los márgenes seguros.
- **Todo se ve diminuto**: usaste tamaños de móvil. Usa la tipografía de `tv.material3` y tarjetas grandes.
- **`TvLazyRow` no existe**: se quitó de `tv-foundation`. Usa `LazyRow`.
- **No conecta `adb connect`**: la tele y el ordenador deben estar en la misma red y la depuración activada; en Google TV moderno hay que **emparejar** primero.

---

## Ejercicios

1. **Banner propio.** Diseña un banner de 320 × 180 px para TatisNela TV con logo y nombre, y ponlo en `drawable-xhdpi`.
2. **Dos idiomas.** Añade `values-en/strings.xml` y un banner en inglés. Cambia el idioma de la tele y comprueba que ambos cambian.
3. **Preview 720p.** Añade una preview con `Devices.TV_720p` y comprueba que la pantalla de bienvenida cabe.
4. **Tele real.** Instala la app en una tele o un Chromecast con `adb connect` y navega con el mando de verdad.
5. **Módulo `core`.** Mueve `Receta` y `RecetasDemo` a un módulo `core:model` y úsalo desde `tv`.

---

## Fuentes

- [Empezar con apps de TV](https://developer.android.com/training/tv/start)
- [Crear y ejecutar una app de TV](https://developer.android.com/training/tv/start/start)
- [Manejar las funciones de hardware de la TV](https://developer.android.com/training/tv/start/hardware)
- [Usar Jetpack Compose en Android TV](https://developer.android.com/training/tv/playback/compose)
- [Notas de versión de Compose para TV](https://developer.android.com/jetpack/androidx/releases/tv)
- [Diseño para TV (Material para TV)](https://developer.android.com/design/ui/tv)
- [Calidad de las apps de TV](https://developer.android.com/docs/quality-guidelines/tv-app-quality)
- [Depurar en Android TV con adb](https://developer.android.com/training/tv/start/start#run)
