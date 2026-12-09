# Splash Screen desde cero

> La **pantalla de inicio** (*splash screen*) es lo primero que ve el usuario al tocar el icono de tu app: un fondo de color con tu logo en el centro, mientras la app arranca. Desde Android 12 **todas** las apps tienen una, aunque no hagas nada. En este tema aprendes a configurarla desde cero con la librería oficial `core-splashscreen`. Verás:
> - fondo, icono y colores (claro y oscuro);
> - un **icono animado**;
> - mantenerla en pantalla **mientras cargas datos** (sesión, ajustes de DataStore);
> - una **animación de salida** propia;
> - cómo migrar si ya tienes una `SplashActivity` vieja.
>
> Al final montamos la splash de TatisNela: logo de olla animado, espera a saber si hay sesión y decide si abrir el login o el menú.
> Revisado contra la documentación oficial el 9 de diciembre de 2026.

| Librería | Versión |
|---|---|
| `androidx.core:core-splashscreen` | **1.2.0** (estable). Funciona desde **API 23** (Android 6) |

Antes conviene haber leído [Tema y colores](11-tema-y-colores.md) y [ViewModel](02-viewmodel.md).

---

## 1. Qué es y cuándo aparece

![Línea de tiempo de un arranque en frío: el sistema pinta la splash, la app hace onCreate y carga datos, y la splash se va con su animación de salida cuando la app está lista](../assets/img/splash-linea-tiempo.svg)

La splash **no es una pantalla de tu app**. Es una **ventana que pinta el sistema** encima de tu Activity, con los colores e icono que le digas en el tema. Por eso aparece al instante, antes incluso de que se ejecute tu código.

Cuándo se ve:

| Tipo de arranque | Qué pasa | ¿Se ve la splash? |
|---|---|---|
| **En frío** (*cold start*) | La app no estaba abierta: Android crea el proceso desde cero | Sí |
| **Templado** (*warm start*) | El proceso existía, pero la Activity se había destruido | Sí |
| **En caliente** (*hot start*) | La app estaba en segundo plano y vuelves a ella | **No** |

Cuándo se va: por defecto, **en cuanto tu app pinta su primer frame**. Si ese frame es un círculo de carga, el usuario ve logo → círculo → contenido. Con `setKeepOnScreenCondition` (punto 5) haces que el logo se quede hasta que todo esté listo.

> **Android 12+ ya pone una splash.** Si no configuras nada, el sistema usa tu icono del launcher y el color de fondo del tema. Por eso, si tienes una `SplashActivity` propia de antes, en Android 12 el usuario ve **dos** splashes seguidas. En el punto 8 vemos cómo arreglarlo.

## 2. Partes de la splash

![Anatomía de la splash: fondo de un solo color, icono centrado dentro de un círculo, fondo opcional del icono y una imagen de marca opcional abajo](../assets/img/splash-anatomia.svg)

| Parte | Atributo del tema | Notas |
|---|---|---|
| **Fondo** | `windowSplashScreenBackground` | Un solo color, sin transparencia |
| **Icono** | `windowSplashScreenAnimatedIcon` | Un vector (estático o animado). Por defecto, el icono del launcher |
| **Fondo del icono** | `windowSplashScreenIconBackgroundColor` | Un círculo detrás del icono. Útil si el icono no contrasta con el fondo |
| **Imagen de marca** | `android:windowSplashScreenBrandingImage` | Abajo del todo, 200 × 80 dp. Google **recomienda no usarla** |
| **Tema de después** | `postSplashScreenTheme` | El tema normal de tu app, que se aplica al quitar la splash |

### Tamaños del icono

El icono sigue las mismas medidas que el **icono adaptable** del launcher. Solo se ve lo que cae dentro de un círculo; lo de fuera se recorta:

| Caso | Tamaño del lienzo | Círculo visible |
|---|---|---|
| Sin fondo de icono | 288 × 288 dp | 192 dp de diámetro |
| Con fondo de icono | 240 × 240 dp | 160 dp de diámetro |

En la práctica: usa el **mismo vector** que la capa de delante de tu icono adaptable (`ic_launcher_foreground`, de 108 × 108 dp) y deja el dibujo dentro del centro. Si el logo se ve cortado, hazlo más pequeño dentro del vector.

> Tiene que ser un **vector** (`VectorDrawable` o `AnimatedVectorDrawable`). Un PNG no sirve como icono de la splash.

## 3. Configuración paso a paso

### Paso 1: la dependencia

```toml
[versions]
splashscreen = "1.2.0"

[libraries]
androidx-core-splashscreen = { module = "androidx.core:core-splashscreen", version.ref = "splashscreen" }
```

```kotlin
// app/build.gradle.kts
implementation(libs.androidx.core.splashscreen)
```

### Paso 2: los colores

`res/values/colors.xml`

```xml
<resources>
    <color name="splash_fondo">#FF188038</color>       <!-- verde TatisNela -->
    <color name="splash_fondo_icono">#FFFFFFFF</color>
</resources>
```

`res/values-night/colors.xml` (modo oscuro)

```xml
<resources>
    <color name="splash_fondo">#FF0B1F14</color>
    <color name="splash_fondo_icono">#FF1E3A2A</color>
</resources>
```

Android elige el archivo según el modo del teléfono. No tienes que escribir ningún `if`.

### Paso 3: el tema de la splash

`res/values/themes.xml`

```xml
<resources>
    <!-- 1. El tema normal de tu app (Compose usa muy poco de aquí) -->
    <style name="Theme.TatisNela" parent="android:Theme.Material.Light.NoActionBar" />

    <!-- 2. El tema de la splash -->
    <style name="Theme.TatisNela.Splash" parent="Theme.SplashScreen">
        <item name="windowSplashScreenBackground">@color/splash_fondo</item>
        <item name="windowSplashScreenAnimatedIcon">@drawable/ic_launcher_foreground</item>
        <item name="postSplashScreenTheme">@style/Theme.TatisNela</item>
    </style>
</resources>
```

- **`parent="Theme.SplashScreen"`**: viene de la librería. Es lo que hace funcionar la splash también en Android 6 a 11.
- **Los atributos van sin `android:`** (`windowSplashScreenBackground`, no `android:windowSplashScreenBackground`). Así la librería los lee en todas las versiones.
- **`postSplashScreenTheme`** es obligatorio: si falta, la app se cae al arrancar.

Si quieres el **círculo de fondo** detrás del icono, cambia el padre:

```xml
<style name="Theme.TatisNela.Splash" parent="Theme.SplashScreen.IconBackground">
    <item name="windowSplashScreenBackground">@color/splash_fondo</item>
    <item name="windowSplashScreenIconBackgroundColor">@color/splash_fondo_icono</item>
    <item name="windowSplashScreenAnimatedIcon">@drawable/ic_launcher_foreground</item>
    <item name="postSplashScreenTheme">@style/Theme.TatisNela</item>
</style>
```

### Paso 4: el manifest

La splash se configura en el tema de la **Activity que arranca la app** (la del `LAUNCHER`), o en el de toda la aplicación:

```xml
<application
    android:theme="@style/Theme.TatisNela.Splash"
    ... >

    <activity
        android:name=".MainActivity"
        android:exported="true"
        android:theme="@style/Theme.TatisNela.Splash">
        <intent-filter>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent-filter>
    </activity>
</application>
```

### Paso 5: `installSplashScreen()` en la Activity

```kotlin
class MainActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()                    // 1.º: ANTES de super.onCreate
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        setContent {
            TatisNelaTheme { AppNavigation() }
        }
    }
}
```

Import: `androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen`.

`installSplashScreen()` hace dos cosas: en Android 6 a 11 dibuja la splash compatible, y cuando termina cambia el tema por `postSplashScreenTheme`. Si la llamas **después** de `super.onCreate`, la app se cae o el tema no cambia.

Con esto ya tienes splash: fondo verde y tu logo. Prueba cerrando la app del todo (quítala de Recientes) y abriéndola desde el icono.

> **No se ve el icono al ejecutar desde Android Studio.** Es un comportamiento conocido: cuando Android Studio lanza la app, a veces la splash sale sin icono. Ciérrala y ábrela **desde el launcher** del teléfono para ver la de verdad.

## 4. Icono animado

El icono puede ser un **`AnimatedVectorDrawable`** (AVD): un vector con una animación encima. Por ejemplo, la olla de TatisNela que aparece creciendo con un pequeño rebote.

![El icono animado: la olla empieza pequeña y transparente, crece con un rebote y queda en su tamaño final en unos 800 ms](../assets/img/splash-icono-animado.svg)

`res/drawable/splash_icono_animado.xml`

```xml
<animated-vector
    xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt">

    <!-- El dibujo: un vector de 108 × 108 dp, como el icono adaptable -->
    <aapt:attr name="android:drawable">
        <vector
            android:width="108dp"
            android:height="108dp"
            android:viewportWidth="108"
            android:viewportHeight="108">
            <!-- El grupo "olla" gira y escala alrededor del centro (54, 54) -->
            <group
                android:name="olla"
                android:pivotX="54"
                android:pivotY="54">
                <!-- tapa -->
                <path android:fillColor="#FFFFFF"
                      android:pathData="M38,44 h32 a4,4 0 0 1 0,6 h-32 a4,4 0 0 1 0,-6 z M50,38 h8 v6 h-8 z" />
                <!-- cuerpo -->
                <path android:fillColor="#FFFFFF"
                      android:pathData="M36,52 h36 v14 a10,10 0 0 1 -10,10 h-16 a10,10 0 0 1 -10,-10 z" />
            </group>
        </vector>
    </aapt:attr>

    <!-- La animación del grupo "olla" -->
    <target android:name="olla">
        <aapt:attr name="android:animation">
            <set android:ordering="together">
                <objectAnimator
                    android:propertyName="scaleX"
                    android:valueFrom="0.4" android:valueTo="1"
                    android:duration="800"
                    android:interpolator="@android:anim/overshoot_interpolator" />
                <objectAnimator
                    android:propertyName="scaleY"
                    android:valueFrom="0.4" android:valueTo="1"
                    android:duration="800"
                    android:interpolator="@android:anim/overshoot_interpolator" />
                <objectAnimator
                    android:propertyName="rotation"
                    android:valueFrom="-20" android:valueTo="0"
                    android:duration="800"
                    android:interpolator="@android:anim/overshoot_interpolator" />
            </set>
        </aapt:attr>
    </target>
</animated-vector>
```

Y en el tema:

```xml
<item name="windowSplashScreenAnimatedIcon">@drawable/splash_icono_animado</item>
<item name="windowSplashScreenAnimationDuration">800</item>
```

Cómo se lee:

- **`<animated-vector>`** junta un **dibujo** (`android:drawable`) y una o varias **animaciones** (`<target>`).
- **`<group android:name="olla">`**: le pones nombre a una parte del dibujo para poder animarla. `pivotX`/`pivotY` es el punto alrededor del cual escala y gira (el centro).
- **`<target android:name="olla">`**: anima ese grupo. Las propiedades de un grupo que se pueden animar son `scaleX`, `scaleY`, `rotation`, `translateX`, `translateY`. De un `path` se pueden animar `fillColor`, `fillAlpha`, `strokeColor`, `trimPathEnd` (para "dibujar" una línea) y `pathData`.
- **`overshoot_interpolator`**: se pasa un poco del final y vuelve (el rebote).
- **`windowSplashScreenAnimationDuration`**: solo hace falta si tu app apunta a API 32. Desde Android 13 el sistema lo saca del propio AVD. **No** cambia cuánto dura la splash, solo informa la duración del icono.

Reglas de Google para el icono animado:

- Duración **recomendada: 1000 ms como máximo** en teléfonos.
- El retraso antes de empezar no puede pasar de **166 ms**.
- La animación puede **cortarse** si la app está lista antes. Que no cuente nada importante: es decoración.
- En Android 6 a 11 (con la librería compat) el icono **no se anima**: se ve el primer frame quieto.

> **Herramientas.** Escribir `pathData` a mano es difícil. Dibuja el logo en Figma o Inkscape, expórtalo como SVG, impórtalo en Android Studio (**File → New → Vector Asset**) y luego envuélvelo en el `<animated-vector>`. Para animaciones complejas existe [Shape Shifter](https://shapeshifter.design/), que exporta el AVD listo.

## 5. Mantener la splash mientras carga la app

Lo más útil de la librería. Ejemplo: al arrancar, TatisNela tiene que leer de DataStore si hay sesión. Si no esperas, el usuario ve la splash, luego el **login medio segundo**, y luego salta al menú. Con `setKeepOnScreenCondition` la splash se queda hasta saberlo.

![La splash se queda mientras el estado es Cargando; cuando el ViewModel pasa a Listo con o sin sesión, la splash se va y se ve directamente el menú o el login](../assets/img/splash-keep-condicion.svg)

### El ViewModel

```kotlin
sealed interface EstadoInicio {
    data object Cargando : EstadoInicio
    data class Listo(val haySesion: Boolean) : EstadoInicio
}

@HiltViewModel
class InicioViewModel @Inject constructor(
    sesionStore: SesionStore            // DataStore, ver el tema de Inicio de sesión
) : ViewModel() {

    val estado: StateFlow<EstadoInicio> = sesionStore.sesion
        .map { sesion -> EstadoInicio.Listo(haySesion = sesion != null) }
        .stateIn(viewModelScope, SharingStarted.Eagerly, EstadoInicio.Cargando)
}
```

- Empieza en `Cargando` (el `initialValue` de `stateIn`).
- Cuando DataStore responde, pasa a `Listo`.
- `SharingStarted.Eagerly`: empieza a leer **ya**, sin esperar a que la pantalla lo observe. Así la lectura arranca mientras se ve la splash.

### La Activity

```kotlin
@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    private val inicioVm: InicioViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)

        splash.setKeepOnScreenCondition {
            inicioVm.estado.value is EstadoInicio.Cargando    // true = sigue la splash
        }

        enableEdgeToEdge()
        setContent {
            TatisNelaTheme {
                val estado by inicioVm.estado.collectAsStateWithLifecycle()
                when (val e = estado) {
                    EstadoInicio.Cargando -> Unit                 // no se ve: la tapa la splash
                    is EstadoInicio.Listo ->
                        if (e.haySesion) AppNavigation() else LoginScreen()
                }
            }
        }
    }
}
```

Cómo funciona:

- El sistema llama a tu lambda **antes de cada frame**. Mientras devuelva `true`, la splash sigue.
- Por eso la lambda tiene que ser **rapidísima**: solo leer un valor (`.value`). Nunca leer de la base de datos ni hacer red ahí dentro.
- El ViewModel se crea con `by viewModels()` porque estás en la Activity (no en un composable). Con Hilt, la Activity necesita `@AndroidEntryPoint`.
- Mientras está en `Cargando` no pintas nada (`Unit`). No hace falta un círculo de carga: el usuario ve el logo.

> **Ponle un límite.** Si DataStore o el servidor tardan mucho, el usuario se queda mirando el logo. Si cargas algo de red, usa un tiempo máximo:
> ```kotlin
> val estado = flow {
>     val sesion = withTimeoutOrNull(3_000) { sesionStore.sesion.first() }
>     emit(EstadoInicio.Listo(haySesion = sesion != null))
> }.stateIn(viewModelScope, SharingStarted.Eagerly, EstadoInicio.Cargando)
> ```
> Para leer la sesión de DataStore no hace falta: responde en milisegundos.

### Con Navigation 3

Si usas un back stack ([Navegación](07-navegacion.md)), la idea es la misma: decide **la primera ruta** cuando el estado ya es `Listo`.

```kotlin
is EstadoInicio.Listo -> {
    val inicio: Ruta = if (e.haySesion) Main else Login
    AppNavigation(inicio = inicio)     // rememberNavBackStack(inicio)
}
```

## 6. Animación de salida propia

Por defecto la splash se va con un fundido corto. Puedes poner tu propia animación con `setOnExitAnimationListener`. Recibes la vista de la splash y la animas como quieras. **Al terminar tienes que llamar a `remove()`**, o la splash se queda pegada.

```kotlin
splash.setOnExitAnimationListener { proveedor ->
    val vista = proveedor.view            // toda la splash
    val icono = proveedor.iconView        // solo el icono

    // El icono se hace grande y transparente; el fondo se desliza hacia arriba
    icono.animate()
        .scaleX(1.6f).scaleY(1.6f)
        .alpha(0f)
        .setDuration(300L)
        .start()

    vista.animate()
        .translationY(-vista.height.toFloat())
        .setInterpolator(AnticipateInterpolator())
        .setStartDelay(150L)
        .setDuration(350L)
        .withEndAction { proveedor.remove() }     // ← obligatorio
        .start()
}
```

- `proveedor.view`: la splash entera (fondo + icono).
- `proveedor.iconView`: solo el icono, para animarlo aparte.
- `animate()` es la forma corta de animar una `View`: encadenas lo que cambia y `start()`.
- `AnticipateInterpolator`: retrocede un poco antes de salir (se ve "elástico").
- `withEndAction { proveedor.remove() }`: quita la splash cuando acaba.

### Esperar a que termine el icono animado

Si la app carga muy rápido, el icono puede estar a mitad de su animación cuando empieza la salida. Puedes calcular cuánto le falta y esperar:

```kotlin
splash.setOnExitAnimationListener { proveedor ->
    val falta = (proveedor.iconAnimationDurationMillis -
        (System.currentTimeMillis() - proveedor.iconAnimationStartMillis))
        .coerceAtLeast(0L)

    proveedor.view.animate()
        .alpha(0f)
        .setStartDelay(falta)          // espera a que la olla termine de rebotar
        .setDuration(250L)
        .withEndAction { proveedor.remove() }
        .start()
}
```

- `iconAnimationStartMillis`: cuándo empezó la animación del icono (milisegundos desde 1970).
- `iconAnimationDurationMillis`: cuánto dura.
- `coerceAtLeast(0L)`: si ya terminó, no espera nada.

> **Que sea corta.** El usuario quiere usar la app, no ver tu logo. Entre 200 y 500 ms de salida es suficiente.

## 7. Probar la splash

Como solo aparece en arranque en frío o templado, para verla tienes que **matar la app** antes:

```bash
# Arranque en frío: mata la app y ábrela (cambia por tu applicationId)
adb shell am force-stop com.tatisnela.app
adb shell am start -W -n com.tatisnela.app/.MainActivity
```

`-W` espera a que la app pinte y te muestra `TotalTime`: lo que tardó en arrancar. Si pasa de 1 segundo, la splash se verá mucho rato. Revisa qué haces en `Application.onCreate()` y en el `onCreate` de la Activity.

Para ver el modo oscuro: **Ajustes → Pantalla → Tema oscuro** y vuelve a matar y abrir.

Para ver la versión compat (Android 6 a 11), crea un emulador con API 30 y prueba ahí: la splash debe verse con el icono quieto.

## 8. Migrar una `SplashActivity` vieja

Antes de Android 12 se hacía una Activity aparte que mostraba el logo y, tras un `Handler().postDelayed(...)`, abría la principal. En Android 12+ eso produce **dos splashes** y alarga el arranque.

Cómo migrar:

1. **Borra** `SplashActivity` y su layout.
2. En el manifest, mueve el `intent-filter` de `LAUNCHER` a `MainActivity`.
3. Pon el tema `Theme.TatisNela.Splash` a `MainActivity` (punto 3).
4. Llama a `installSplashScreen()` en `MainActivity`.
5. Lo que hacía la `SplashActivity` mientras esperaba (leer la sesión, cargar ajustes) pásalo a un ViewModel + `setKeepOnScreenCondition` (punto 5).
6. **Nunca** uses un `delay` fijo "para que se vea el logo". La splash debe irse en cuanto la app esté lista.

| Antes (SplashActivity) | Ahora (Splash Screen API) |
|---|---|
| `SplashActivity` con layout y logo | Tema `Theme.SplashScreen` + `installSplashScreen()` |
| `Handler().postDelayed({ ... }, 2000)` | `setKeepOnScreenCondition { estado == Cargando }` |
| `startActivity(MainActivity)` + `finish()` | Decides la primera ruta en `MainActivity` |
| Animación con `ImageView` | `AnimatedVectorDrawable` + `setOnExitAnimationListener` |

> Si necesitas una pantalla de bienvenida de verdad (un tutorial, elegir idioma la primera vez), hazla como **una ruta más** de tu navegación, **después** de la splash. No como splash.

## 9. Proyecto: la splash de TatisNela

Juntamos todo:

- Fondo verde (oscuro en modo noche) con la olla blanca.
- La olla aparece con rebote (`splash_icono_animado.xml`).
- La splash espera a leer la sesión de DataStore (máximo 3 segundos).
- Sale con la olla agrandándose y desvaneciéndose, esperando a que termine su rebote.
- Abre el menú si hay sesión, o el login si no.

`res/values/themes.xml`

```xml
<resources>
    <style name="Theme.TatisNela" parent="android:Theme.Material.Light.NoActionBar" />

    <style name="Theme.TatisNela.Splash" parent="Theme.SplashScreen">
        <item name="windowSplashScreenBackground">@color/splash_fondo</item>
        <item name="windowSplashScreenAnimatedIcon">@drawable/splash_icono_animado</item>
        <item name="windowSplashScreenAnimationDuration">800</item>
        <item name="postSplashScreenTheme">@style/Theme.TatisNela</item>
    </style>
</resources>
```

`InicioViewModel.kt`

```kotlin
sealed interface EstadoInicio {
    data object Cargando : EstadoInicio
    data class Listo(val haySesion: Boolean) : EstadoInicio
}

@HiltViewModel
class InicioViewModel @Inject constructor(
    private val sesionStore: SesionStore
) : ViewModel() {

    val estado: StateFlow<EstadoInicio> = flow {
        val sesion = withTimeoutOrNull(3_000) { sesionStore.sesion.first() }
        emit(EstadoInicio.Listo(haySesion = sesion != null))
    }.stateIn(viewModelScope, SharingStarted.Eagerly, EstadoInicio.Cargando)
}
```

`MainActivity.kt`

```kotlin
@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    private val inicioVm: InicioViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)

        // 1. Mantener mientras carga
        splash.setKeepOnScreenCondition {
            inicioVm.estado.value is EstadoInicio.Cargando
        }

        // 2. Salida: la olla crece y se desvanece cuando termina su rebote
        splash.setOnExitAnimationListener { proveedor ->
            val falta = (proveedor.iconAnimationDurationMillis -
                (System.currentTimeMillis() - proveedor.iconAnimationStartMillis))
                .coerceAtLeast(0L)

            proveedor.iconView.animate()
                .scaleX(1.5f).scaleY(1.5f)
                .setStartDelay(falta)
                .setDuration(300L)
                .start()

            proveedor.view.animate()
                .alpha(0f)
                .setStartDelay(falta + 100L)
                .setDuration(300L)
                .withEndAction { proveedor.remove() }
                .start()
        }

        // 3. Contenido
        enableEdgeToEdge()
        setContent {
            TatisNelaTheme {
                val estado by inicioVm.estado.collectAsStateWithLifecycle()
                when (val e = estado) {
                    EstadoInicio.Cargando -> Unit
                    is EstadoInicio.Listo -> AppNavigation(inicio = if (e.haySesion) Main else Login)
                }
            }
        }
    }
}
```

Prueba final:

1. Inicia sesión, cierra la app desde Recientes y ábrela desde el icono: logo con rebote y entra **directo al menú**, sin ver el login.
2. Cierra sesión, mata la app y ábrela: entra al login.
3. Activa el modo oscuro y repite: el fondo es verde oscuro.
4. Vuelve a la app desde Recientes sin matarla (arranque en caliente): **no** debe salir la splash.
5. Prueba en un emulador con API 30: la splash sale con la olla quieta.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Añadir la librería | `androidx.core:core-splashscreen:1.2.0` |
| Color de fondo | `windowSplashScreenBackground` |
| Icono (estático o animado) | `windowSplashScreenAnimatedIcon` (un vector o AVD) |
| Círculo detrás del icono | Padre `Theme.SplashScreen.IconBackground` + `windowSplashScreenIconBackgroundColor` |
| Tema de la app después | `postSplashScreenTheme` (obligatorio) |
| Activarla | `installSplashScreen()` antes de `super.onCreate()` |
| Modo oscuro | `res/values-night/colors.xml` |
| Mantenerla mientras carga | `setKeepOnScreenCondition { vm.estado.value is Cargando }` |
| Animación de salida | `setOnExitAnimationListener { ... proveedor.remove() }` |
| Saber cuánto le falta al icono | `iconAnimationDurationMillis` y `iconAnimationStartMillis` |
| Probar arranque en frío | `adb shell am force-stop` + `adb shell am start -W -n …` |

## Errores comunes

| Problema | Causa |
|---|---|
| La app se cae al arrancar o se queda con el fondo de la splash | Falta `postSplashScreenTheme`, o apunta a un tema que no existe |
| La splash sale sin icono | Lanzaste desde Android Studio. Ábrela desde el launcher |
| El logo sale cortado | El dibujo se sale del círculo visible. Hazlo más pequeño dentro del vector |
| Se ven dos splashes seguidas | Todavía tienes una `SplashActivity` propia. Migra (punto 8) |
| El icono no se anima | Estás en Android 11 o menos (normal), o usaste un PNG en vez de un AVD |
| La splash no se va nunca | Tu `setOnExitAnimationListener` no llama a `proveedor.remove()`, o el estado nunca sale de `Cargando` |
| Se ve el login medio segundo antes del menú | No usas `setKeepOnScreenCondition`, o el `initialValue` no es `Cargando` |
| Los cambios del tema no se ven | La Activity del `LAUNCHER` no tiene el tema de la splash en el manifest |
| La splash no se comporta bien o el tema no cambia | Llamaste a `installSplashScreen()` después de `super.onCreate()` |
| La app tarda mucho en arrancar | Trabajo pesado en `onCreate` o en la lambda de `setKeepOnScreenCondition`. La lambda solo debe leer un valor |
| La splash no aparece al volver a la app | Es un arranque en caliente: es lo normal |

## Ejercicios

1. **Lo mínimo.** Añade la librería, el tema y `installSplashScreen()` a tu app con fondo verde y el icono del launcher. Ábrela desde el launcher.
2. **Modo oscuro.** Crea `values-night/colors.xml` con otro fondo. Pruébalo cambiando el tema del teléfono.
3. **Círculo de fondo.** Cambia el padre a `Theme.SplashScreen.IconBackground` y pon un círculo blanco detrás del logo.
4. **Icono animado.** Crea `splash_icono_animado.xml` con la olla. Cambia la animación para que la tapa baje desde arriba (`translateY` en un grupo solo para la tapa).
5. **Esperar la sesión.** Conecta `InicioViewModel` con la sesión de [Inicio de sesión](44-inicio-sesion.md). Comprueba que ya no se ve el login medio segundo.
6. **Salida.** Haz que la splash salga deslizándose hacia arriba con `AnticipateInterpolator`. Luego que espere a que termine el rebote de la olla.
7. **Medir.** Con `adb shell am start -W`, anota el `TotalTime` de tu app. Mete un `Thread.sleep(2000)` en `onCreate`, mídelo otra vez y quítalo. ¿Qué ve el usuario mientras tanto?

## Fuentes

- [Pantallas de inicio (Splash Screen API)](https://developer.android.com/develop/ui/views/launch/splash-screen)
- [Migrar tu splash screen a Android 12](https://developer.android.com/develop/ui/views/launch/splash-screen/migrate)
- [Notas de versión de AndroidX Core](https://developer.android.com/jetpack/androidx/releases/core) (`core-splashscreen` 1.2.0)
- [Tiempo de inicio de la app](https://developer.android.com/topic/performance/vitals/launch-time)
- [AnimatedVectorDrawable](https://developer.android.com/develop/ui/views/animations/drawable-animation#AnimVector)
- [Iconos adaptables](https://developer.android.com/develop/ui/views/launch/icon_design_adaptive)
