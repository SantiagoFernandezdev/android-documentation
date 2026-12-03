# Wear OS 1: fundamentos y primera app de reloj

> **Wear OS** es Android en el **reloj**: Pixel Watch, Galaxy Watch, relojes de Mobvoi, OnePlus, Fossil… La pantalla mide unos 4 cm, casi siempre es **redonda**, se usa con **un dedo**, con la **corona giratoria** y en sesiones de **pocos segundos**. La batería es lo más valioso.
> En este primer tema vemos qué cambia respecto al móvil, las versiones de Wear OS, app **independiente** o **acompañante**, el módulo `wear` y su manifest, **Compose para Wear OS** con Material 3 (`AppScaffold`, `ScreenScaffold`, `TimeText`, `TransformingLazyColumn`, `EdgeButton`), la **corona** (rotary), las previews de pantallas redondas y el **emulador** emparejado con un móvil.
> Al final, el **esqueleto de "TatisNela Reloj"**: una app para el personal de cocina que muestra la lista de pedidos activos en el reloj y se desplaza con la corona. La iremos completando en los siguientes temas de Wear OS.

| Pieza | Dependencia | Versión |
|---|---|---|
| Material 3 para Wear | `androidx.wear.compose:compose-material3` | 1.7.2 |
| Base de Compose para Wear | `androidx.wear.compose:compose-foundation` | 1.7.2 |
| Previews de reloj | `androidx.wear.compose:compose-ui-tooling` | 1.7.2 |
| Utilidades del reloj | `androidx.wear:wear` | 1.3.0 |

> Todas las librerías `androidx.wear.compose:*` salen juntas con **la misma versión**. Si actualizas una, actualiza todas.

**La ruta de Wear OS**

| Tema | Qué aprendes |
|---|---|
| **1. Fundamentos** (este) | Manifest, Compose para Wear, listas, corona, emulador |
| [2. Interfaz y navegación](55-wear-interfaz-navegacion.md) | Componentes de Material 3, diálogos, selectores, Navigation 3, modo ambiente |
| [3. Widgets, tiles y complicaciones](56-wear-widgets-tiles-complicaciones.md) | Lo que se ve **fuera** de tu app: carrusel del reloj y esfera |
| [4. Datos, teléfono y salud](57-wear-datos-salud.md) | Hablar con el móvil, red, notificaciones, Live Updates y sensores de salud |
| [5. Esferas, calidad y publicación](58-wear-esferas-publicar.md) | Watch Face Format, batería, pruebas y publicar en Play |

---

## 1. Qué cambia en el reloj

| | Móvil | Reloj |
|---|---|---|
| Pantalla | 6-7 pulgadas, rectangular | ~1,2-1,5 pulgadas, **redonda** (casi siempre) |
| Tamaño en dp | 360 × 800 aprox. | **192 × 192** a 240 × 240 dp aprox. |
| Sesión típica | Minutos | **2 a 5 segundos** ("de un vistazo") |
| Entrada | Táctil y teclado | Táctil con **un dedo**, **corona giratoria**, botones físicos, voz |
| Texto | Párrafos | **Pocas palabras** |
| Batería | Un día | Un día con suerte: cada animación cuenta |
| Red | Siempre | A veces solo a través del móvil por Bluetooth |
| Siempre encendido | No | Sí: **modo ambiente** (pantalla atenuada) |

**Regla de diseño:** si algo tarda más de 5 segundos en el reloj, hazlo en el móvil. El reloj sirve para **ver** un dato, **responder** con un toque y **avisar**.

### 1.1 Superficies del reloj

Tu app no es lo único que el usuario ve. Wear OS tiene varias "puertas":

| Superficie | Qué es | Tema |
|---|---|---|
| **App** | Lo que se abre desde la lista de apps | 1 y 2 |
| **Widgets** (Wear OS 7) y **tiles** | Tarjetas en el carrusel al deslizar desde la esfera | [3](56-wear-widgets-tiles-complicaciones.md) |
| **Complicaciones** | Datos pequeños **dentro** de la esfera (pasos, siguiente pedido) | [3](56-wear-widgets-tiles-complicaciones.md) |
| **Notificaciones** | Las del móvil se pasan solas al reloj | [4](57-wear-datos-salud.md) |
| **Live Updates / actividades en curso** | Un icono en la esfera mientras algo está en marcha (un temporizador, un entrenamiento) | [4](57-wear-datos-salud.md) |
| **Esfera** (watch face) | La pantalla principal con la hora | [5](58-wear-esferas-publicar.md) |

---

## 2. Versiones de Wear OS

| Wear OS | Basado en Android | API |
|---|---|---|
| Wear OS 3 | 11 | 30 |
| Wear OS 4 | 13 | 33 |
| Wear OS 5 | 14 | 34 |
| Wear OS 6 | 16 | 36 |
| Wear OS 7 | 17 | 37 |

> Un `minSdk = 30` (Wear OS 3) cubre prácticamente todos los relojes activos. Algunas funciones nuevas (widgets, Live Updates) solo existen en Wear OS 7: compruébalas con `Build.VERSION.SDK_INT`.

---

## 3. Independiente o acompañante

| Tipo | Funciona sin el móvil | Ejemplo |
|---|---|---|
| **Independiente** (standalone) | **Sí**: tiene su propia red (Wi-Fi o LTE del reloj) y su login | Spotify, Strava |
| **No independiente** | Necesita la app del móvil para funcionar | Apps de control de cámara, mandos |

Google recomienda **independiente** siempre que sea posible: muchos usuarios tienen el reloj emparejado con un iPhone (Wear OS lo permite en algunos modelos) o lo usan sin el móvil cerca.

```xml
<meta-data
    android:name="com.google.android.wearable.standalone"
    android:value="true" />
```

---

## 4. El módulo `wear`

### 4.1 Crear el módulo

**File → New → New Module → Wear OS → Empty Wear App** (la plantilla usa Compose para Wear). Nombre `wear`.

```
TatisNelaExcercise/
├── app/        ← móvil
├── tv/         ← tele
├── wear/       ← reloj (nuevo)
└── core/       ← datos y modelos compartidos
```

> **Mismo `applicationId` que el móvil** si quieres que hablen entre ellos con la Data Layer API ([tema 4](57-wear-datos-salud.md)): el móvil y el reloj solo se "ven" si tienen el **mismo paquete** y la **misma firma**.

### 4.2 Manifest

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- Es una app de reloj -->
    <uses-feature android:name="android.hardware.type.watch" />

    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:theme="@android:style/Theme.DeviceDefault">

        <uses-library android:name="com.google.android.wearable" android:required="false" />

        <meta-data
            android:name="com.google.android.wearable.standalone"
            android:value="true" />

        <activity
            android:name=".WearActivity"
            android:exported="true"
            android:taskAffinity=""
            android:theme="@style/Theme.TatisNelaWear.Splash">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

| Línea | Para qué |
|---|---|
| `android.hardware.type.watch` | Play solo la ofrece a relojes |
| `standalone = true` | Se puede instalar y usar sin la app del móvil |
| `taskAffinity=""` | Evita que la app se mezcle con otras tareas al volver desde notificaciones |
| Icono **redondo** | En el reloj los iconos se recortan en círculo |

### 4.3 Gradle

```toml
[versions]
wearCompose = "1.7.2"
wear = "1.3.0"

[libraries]
wear-compose-material3 = { group = "androidx.wear.compose", name = "compose-material3", version.ref = "wearCompose" }
wear-compose-foundation = { group = "androidx.wear.compose", name = "compose-foundation", version.ref = "wearCompose" }
wear-compose-ui-tooling = { group = "androidx.wear.compose", name = "compose-ui-tooling", version.ref = "wearCompose" }
androidx-wear = { group = "androidx.wear", name = "wear", version.ref = "wear" }
```

```kotlin
// wear/build.gradle.kts
android {
    namespace = "com.example.tatisnelaexcercise.wear"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.example.tatisnelaexcercise"   // el mismo que el móvil
        minSdk = 30
        targetSdk = 36
        versionCode = 3_000_001                             // rango propio (ver tema 5)
        versionName = "1.0.0"
    }
    buildFeatures { compose = true }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.activity.compose)
    implementation(libs.wear.compose.material3)
    implementation(libs.wear.compose.foundation)
    implementation(libs.androidx.wear)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.wear.compose.ui.tooling)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.androidx.lifecycle.runtime.compose)
}
```

> **No uses** `androidx.compose.material3` (el del móvil) ni `androidx.wear.compose:compose-material` (el Material 2 de Wear) en el reloj. Solo `androidx.wear.compose:compose-material3`. Sus `Button`, `Text`, `Card` y `MaterialTheme` tienen los mismos nombres: **revisa los imports**.

---

## 5. Compose para Wear OS: la estructura

Una app de reloj se construye en tres capas:

```
AppScaffold                       ← una vez, en la raíz: TimeText (la hora arriba), transiciones
└── ScreenScaffold                ← una por pantalla: indicador de scroll, EdgeButton, márgenes
    └── TransformingLazyColumn    ← la lista que se curva y escala con la pantalla redonda
        ├── ListHeader
        ├── Button / Card ...
        └── ...
```

### 5.1 La Activity y el tema

```kotlin
@AndroidEntryPoint
class WearActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        setContent {
            TatisNelaWearTheme {
                AppScaffold {
                    PedidosWearScreen()
                }
            }
        }
    }
}

@Composable
fun TatisNelaWearTheme(content: @Composable () -> Unit) {
    val context = LocalContext.current
    MaterialTheme(
        // En Wear OS 6+ usa los colores dinámicos del reloj del usuario si existen
        colorScheme = dynamicColorScheme(context) ?: ColorScheme(
            primary = Color(0xFF3DDC84),
            onPrimary = Color(0xFF00390F),
        ),
        content = content,
    )
}
```

> Los relojes usan **fondo negro** siempre: ahorra batería en pantallas OLED (un píxel negro está apagado). No pongas fondos de color en las pantallas.

### 5.2 `AppScaffold` y `TimeText`

`AppScaffold` muestra por defecto un **`TimeText`**: la hora curvada en la parte de arriba. En el reloj el usuario **siempre** debe ver la hora. Si quieres añadir algo junto a la hora:

```kotlin
AppScaffold(
    timeText = { TimeText { time() } }     // por defecto ya es esto
) { /* pantallas */ }
```

### 5.3 `ScreenScaffold` y `TransformingLazyColumn`

```kotlin
@Composable
fun PedidosWearScreen() {
    val estadoLista = rememberTransformingLazyColumnState()
    val transformacion = rememberTransformationSpec()

    ScreenScaffold(
        scrollState = estadoLista,
        edgeButton = {
            EdgeButton(onClick = { /* recargar */ }) { Text("Actualizar") }
        },
    ) { padding ->
        TransformingLazyColumn(
            state = estadoLista,
            contentPadding = padding,
        ) {
            item { ListHeader { Text("Pedidos") } }
            items(pedidos, key = { it.id }) { p ->
                TitleCard(
                    onClick = { },
                    title = { Text("Mesa ${p.mesa}") },
                    time = { Text(p.hace) },
                    modifier = Modifier
                        .fillMaxWidth()
                        .transformedHeight(this, transformacion),
                    transformation = SurfaceTransformation(transformacion),
                ) {
                    Text(p.resumen)
                }
            }
        }
    }
}
```

| Pieza | Qué hace |
|---|---|
| `rememberTransformingLazyColumnState()` | El estado de la lista (posición del scroll) |
| `ScreenScaffold(scrollState = …)` | Muestra el **indicador de scroll** curvo en el borde y oculta el `TimeText` al bajar |
| `contentPadding = padding` | Márgenes correctos para la pantalla redonda (arriba, abajo y para el `EdgeButton`) |
| `TransformingLazyColumn` | Los elementos se **encogen y se difuminan** al acercarse a los bordes, como en un globo |
| `transformedHeight(this, spec)` + `SurfaceTransformation(spec)` | Aplican esa transformación a cada elemento |
| `EdgeButton` | Botón principal que **abraza el borde inferior** de la pantalla redonda |

> En tutoriales anteriores verás **`ScalingLazyColumn`**. Sigue existiendo, pero en Material 3 la recomendada es `TransformingLazyColumn`.

### 5.4 Pantallas que no son listas

Para una pantalla de un solo dato (un número grande, un botón), usa `ScreenScaffold` sin `scrollState` y un `Box` centrado:

```kotlin
ScreenScaffold { padding ->
    Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
        Text("3 pedidos", style = MaterialTheme.typography.displayMedium)
    }
}
```

---

## 6. La corona (rotary)

Muchos relojes tienen una **corona** o un **bisel** giratorio. Girarlo debe **desplazar** la lista que estás viendo.

- `TransformingLazyColumn` y `ScalingLazyColumn` **ya lo hacen** (con un pequeño "tacto" de vibración en relojes compatibles).
- Para un `Column` con scroll propio:

```kotlin
val scroll = rememberScrollState()
Column(
    Modifier
        .verticalScroll(scroll)
        .rotaryScrollable(RotaryScrollableDefaults.behavior(scroll), focusRequester = rememberActiveFocusRequester())
) { /* ... */ }
```

> La corona envía eventos al elemento con **foco**. `rememberActiveFocusRequester()` hace que la pantalla visible lo tenga.

Para leer la corona tú mismo (por ejemplo, para cambiar un número):

```kotlin
Modifier.onRotaryScrollEvent { evento ->
    valor += evento.verticalScrollPixels / 50f
    true
}.focusable()
```

---

## 7. Formas y tamaños

### 7.1 Redondo o cuadrado

Casi todos los relojes actuales son redondos, pero existen cuadrados. Los componentes de Material 3 para Wear ya se adaptan. Si necesitas saberlo:

```kotlin
val redondo = LocalConfiguration.current.isScreenRound
```

### 7.2 Tamaños de pantalla

| Tamaño | Ancho aprox. | Ejemplo |
|---|---|---|
| Pequeño | 192 dp | Relojes de 40 mm |
| Grande | 225 dp o más | Relojes de 45 mm |

Para adaptar algo según el tamaño:

```kotlin
val ancho = LocalConfiguration.current.screenWidthDp
val grande = ancho >= 225
```

### 7.3 Previews

```kotlin
@WearPreviewDevices          // pequeño redondo, grande redondo, cuadrado
@WearPreviewFontScales       // varios tamaños de letra
@Composable
private fun PedidosPreview() {
    TatisNelaWearTheme { AppScaffold { PedidosWearScreen() } }
}
```

Están en `compose-ui-tooling` de Wear. Revisa **siempre** el tamaño pequeño y la letra grande: es donde se cortan los textos.

---

## 8. Emulador y reloj real

### 8.1 Emulador

**Device Manager → Create Virtual Device → Wear OS → "Wear OS Large Round"** (o Small Round) y una imagen de Wear OS 6 o 7.

- Arrastra con el ratón para deslizar.
- La **rueda del ratón** sobre el emulador simula la **corona**.
- Los botones laterales están en la barra del emulador.

### 8.2 Emparejar con un móvil (emulado o real)

Para probar notificaciones y la comunicación con el móvil:

1. Inicia un emulador de **móvil** con Google Play.
2. **Device Manager →** menú del reloj → **Pair Wearable** y elige el móvil.
3. Android Studio instala la app compañera de **Wear OS** en el móvil y los empareja.

### 8.3 Un reloj real

1. En el reloj: **Ajustes → Sistema → Información → Número de compilación**, pulsa 7 veces.
2. **Ajustes → Opciones de desarrollador → Depuración ADB** y **Depurar por Wi-Fi**.
3. En **Depurar por Wi-Fi** aparece la IP y un botón **Emparejar nuevo dispositivo** con código:

```bash
adb pair 192.168.1.60:37000     # el puerto de emparejamiento, con el código
adb connect 192.168.1.60:5555   # el puerto de conexión
./gradlew :wear:installDebug
```

> La depuración por Wi-Fi gasta mucha batería del reloj. Desactívala al terminar.

---

## 9. Proyecto: esqueleto de TatisNela Reloj

### 9.1 Qué vamos a hacer

Una app para **cocineros y meseros**: en el reloj ven los **pedidos activos** y su estado. En este tema:

- Módulo `wear` con manifest independiente.
- Tema con color dinámico.
- Lista de pedidos con `TransformingLazyColumn`, cada uno en una `TitleCard`.
- Un `EdgeButton` "Actualizar".
- Datos de prueba desde un ViewModel.

### 9.2 Modelo y ViewModel

```kotlin
data class PedidoReloj(
    val id: String,
    val mesa: Int,
    val resumen: String,       // "2 Ajiaco, 1 Limonada"
    val estado: EstadoPedido,
    val creadoEn: Long,
)

data class PedidosRelojUiState(
    val cargando: Boolean = true,
    val pedidos: List<PedidoReloj> = emptyList(),
)

@HiltViewModel
class PedidosRelojViewModel @Inject constructor() : ViewModel() {

    private val _estado = MutableStateFlow(PedidosRelojUiState())
    val estado = _estado.asStateFlow()

    init { recargar() }

    fun recargar() = viewModelScope.launch {
        _estado.update { it.copy(cargando = true) }
        delay(500)
        val ahora = System.currentTimeMillis()
        _estado.value = PedidosRelojUiState(
            cargando = false,
            pedidos = listOf(
                PedidoReloj("a", 5, "2 Ajiaco, 1 Limonada", EstadoPedido.EN_COCINA, ahora - 6 * 60_000),
                PedidoReloj("b", 2, "1 Bandeja paisa", EstadoPedido.NUEVO, ahora - 2 * 60_000),
                PedidoReloj("c", 8, "3 Arroz con leche", EstadoPedido.LISTO, ahora - 15 * 60_000),
            ),
        )
    }
}
```

> En el [tema 4](57-wear-datos-salud.md) estos datos llegarán de [Firestore](46-firebase.md) o del móvil.

### 9.3 Pantalla

```kotlin
@Composable
fun PedidosWearScreen(vm: PedidosRelojViewModel = hiltViewModel()) {
    val estado by vm.estado.collectAsStateWithLifecycle()
    val lista = rememberTransformingLazyColumnState()
    val spec = rememberTransformationSpec()

    ScreenScaffold(
        scrollState = lista,
        edgeButton = {
            EdgeButton(onClick = vm::recargar, enabled = !estado.cargando) {
                Icon(Icons.Default.Refresh, contentDescription = "Actualizar")
            }
        },
    ) { padding ->
        TransformingLazyColumn(state = lista, contentPadding = padding) {
            item { ListHeader { Text("Pedidos activos") } }

            if (estado.cargando && estado.pedidos.isEmpty()) {
                item { CircularProgressIndicator() }
            }

            items(estado.pedidos, key = { it.id }) { p ->
                TitleCard(
                    onClick = { /* detalle en el tema 2 */ },
                    title = { Text("Mesa ${p.mesa}") },
                    time = { Text(haceMinutos(p.creadoEn)) },
                    subtitle = { Text(p.estado.texto(), color = p.estado.color()) },
                    modifier = Modifier.fillMaxWidth().transformedHeight(this, spec),
                    transformation = SurfaceTransformation(spec),
                ) {
                    Text(p.resumen, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
            }
        }
    }
}

private fun haceMinutos(t: Long): String {
    val min = ((System.currentTimeMillis() - t) / 60_000).toInt()
    return if (min < 1) "ahora" else "$min min"
}

@Composable
private fun EstadoPedido.color() = when (this) {
    EstadoPedido.NUEVO -> MaterialTheme.colorScheme.tertiary
    EstadoPedido.EN_COCINA -> MaterialTheme.colorScheme.secondary
    EstadoPedido.LISTO -> MaterialTheme.colorScheme.primary
    EstadoPedido.ENTREGADO -> MaterialTheme.colorScheme.onSurfaceVariant
}

private fun EstadoPedido.texto() = when (this) {
    EstadoPedido.NUEVO -> "Nuevo"
    EstadoPedido.EN_COCINA -> "En cocina"
    EstadoPedido.LISTO -> "Listo"
    EstadoPedido.ENTREGADO -> "Entregado"
}
```

### 9.4 Probarlo

1. `./gradlew :wear:installDebug` con el emulador de reloj abierto.
2. La hora aparece arriba, curvada.
3. Gira la rueda del ratón: la lista se desplaza y las tarjetas se encogen al llegar a los bordes.
4. Al bajar, la hora se oculta y aparece el indicador de scroll en el borde derecho.
5. Prueba las previews en tamaño pequeño y con letra grande.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Que Play la ofrezca a relojes | `<uses-feature android:name="android.hardware.type.watch" />` |
| Que funcione sin el móvil | `meta-data` `com.google.android.wearable.standalone = true` |
| Hablar con la app del móvil | Mismo `applicationId` y misma firma |
| Estructura de la app | `AppScaffold` → `ScreenScaffold` → contenido |
| La hora arriba | `TimeText` (ya viene en `AppScaffold`) |
| Lista para pantalla redonda | `TransformingLazyColumn` + `transformedHeight` + `SurfaceTransformation` |
| Botón principal abajo | `EdgeButton` en `ScreenScaffold(edgeButton = …)` |
| Corona | Ya funciona en las listas; `rotaryScrollable` u `onRotaryScrollEvent` para lo demás |
| Colores del usuario | `dynamicColorScheme(context)` |
| Previews | `@WearPreviewDevices`, `@WearPreviewFontScales` |
| Probar con el móvil | Device Manager → **Pair Wearable** |

---

## Errores comunes

- **Play no muestra la app en relojes**: falta `android.hardware.type.watch`.
- **Los textos se cortan en las esquinas**: no usaste el `contentPadding` del `ScreenScaffold`, o usaste un `LazyColumn` normal en vez de `TransformingLazyColumn`.
- **No se ve la hora**: falta `AppScaffold`, o tapaste el `TimeText` con un fondo.
- **La corona no hace nada**: tu contenedor no tiene foco o no es una lista de Wear. Usa `rotaryScrollable` con `rememberActiveFocusRequester()`.
- **Componentes con aspecto de móvil**: importaste `androidx.compose.material3` en vez de `androidx.wear.compose.material3`.
- **El móvil y el reloj no se comunican**: `applicationId` o firma distintos.
- **Batería agotada en pruebas**: dejaste la depuración por Wi-Fi activada.
- **Un fondo de color en toda la pantalla**: gasta batería en OLED. Fondo negro.

---

## Ejercicios

1. **Previews.** Añade `@WearPreviewDevices` y `@WearPreviewFontScales` a la pantalla de pedidos y arregla lo que se corte.
2. **Contador grande.** Crea una pantalla sin lista que muestre el número de pedidos "En cocina" en grande, centrado.
3. **Corona para cambiar un número.** Una pantalla "Mesa" donde la corona sube o baja el número de mesa (1-30) con `onRotaryScrollEvent`.
4. **Color por estado.** Haz que la tarjeta de un pedido **listo** tenga un borde verde.
5. **Reloj real.** Instala la app en un reloj real con `adb pair` y `adb connect`.

---

## Fuentes

- [Empezar con Wear OS](https://developer.android.com/training/wearables)
- [Crear y ejecutar una app para Wear OS](https://developer.android.com/training/wearables/get-started/creating)
- [Apps independientes y no independientes](https://developer.android.com/training/wearables/apps/standalone-apps)
- [Compose para Wear OS](https://developer.android.com/training/wearables/compose)
- [Listas en Wear OS (TransformingLazyColumn)](https://developer.android.com/training/wearables/compose/lists)
- [Entrada giratoria (corona)](https://developer.android.com/training/wearables/compose/rotary-input)
- [Notas de versión de Wear Compose](https://developer.android.com/jetpack/androidx/releases/wear-compose)
- [Previews de Wear OS](https://developer.android.com/training/wearables/compose/previews)
- [Depurar una app de Wear OS](https://developer.android.com/training/wearables/get-started/debugging)
- [Diseño para Wear OS (Material 3 Expressive)](https://developer.android.com/design/ui/wear)
