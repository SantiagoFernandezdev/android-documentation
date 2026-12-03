# Widgets con Jetpack Glance

> Un **widget** es un trozo de tu app que vive en la **pantalla de inicio** del teléfono: el tiempo, un contador, la lista de la compra, un botón para empezar algo.
> **Jetpack Glance** permite hacerlos con un código muy parecido a Compose (`Column`, `Row`, `Text`...), aunque por dentro funciona distinto.
> Empezamos con un widget de "Hola", seguimos con botones, estado, tamaños y tema, y terminamos con un widget de **"Pedidos en cocina"** que lee de Room con Hilt y se actualiza solo.

| Pieza | De dónde viene |
|---|---|
| `GlanceAppWidget`, `GlanceAppWidgetReceiver` | `androidx.glance:glance-appwidget` 1.2.0 |
| `GlanceTheme`, colores de Material 3 | `androidx.glance:glance-material3` 1.2.0 |
| Actualizar cada X tiempo | WorkManager (ver [Alarmas y segundo plano](29-alarmas-segundo-plano.md)) |

---

## 1. La idea: no es Compose, aunque lo parezca

Tu app **no dibuja** el widget. Lo dibuja el *launcher* (la app de la pantalla de inicio), que es otro proceso. Tu app le manda una **descripción** de lo que hay que mostrar (`RemoteViews`) y el launcher la pinta.

Glance hace esa traducción por ti: escribes funciones `@Composable` y Glance las convierte en `RemoteViews`.

Consecuencias importantes:

| En Compose normal | En Glance |
|---|---|
| `androidx.compose.foundation.layout.Column` | `androidx.glance.layout.Column` (**otro import**) |
| `Modifier` | `GlanceModifier` |
| `Text`, `Image`, `Button` de Material 3 | Los de `androidx.glance` |
| Animaciones, `Canvas`, gestos, `TextField` | **No existen** |
| `onClick = { ... }` con cualquier código | `onClick = action...` (acciones especiales) |
| Se redibuja solo cuando cambia el estado | Tú le dices **cuándo** actualizarse (`update`) |
| Vive mientras la app está abierta | La app puede estar **cerrada**; Glance la despierta un momento |

> **El error número uno:** importar `androidx.compose.foundation.layout.Column` en vez de `androidx.glance.layout.Column`. Compila, pero el widget sale con "No se puede cargar el widget". Revisa siempre los imports.

---

## 2. Añadir Glance

```toml
[versions]
glance = "1.2.0"

[libraries]
androidx-glance-appwidget = { group = "androidx.glance", name = "glance-appwidget", version.ref = "glance" }
androidx-glance-material3 = { group = "androidx.glance", name = "glance-material3", version.ref = "glance" }
```

```kotlin
dependencies {
    implementation(libs.androidx.glance.appwidget)
    implementation(libs.androidx.glance.material3)
}
```

---

## 3. Tu primer widget en 4 pasos

### Paso 1: el widget

```kotlin
package com.example.tatisnelaexcercise.widget

import android.content.Context
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.provideContent
import androidx.glance.background
import androidx.glance.layout.Alignment
import androidx.glance.layout.Column
import androidx.glance.layout.fillMaxSize
import androidx.glance.layout.padding
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.text.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.GlanceTheme

class HolaWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        // Aquí puedes cargar datos (es suspend): Room, DataStore...
        provideContent {
            GlanceTheme {
                Column(
                    modifier = GlanceModifier
                        .fillMaxSize()
                        .background(GlanceTheme.colors.background)
                        .padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        "¡Hola desde la cocina!",
                        style = TextStyle(fontWeight = FontWeight.Bold, fontSize = 18.sp,
                            color = GlanceTheme.colors.onBackground)
                    )
                }
            }
        }
    }
}
```

`provideGlance` es `suspend`: primero cargas lo que necesites, luego llamas a `provideContent` con la interfaz.

### Paso 2: el receptor

Android habla con los widgets mediante un `BroadcastReceiver`. Glance ya lo tiene hecho; solo dices qué widget usa:

```kotlin
class HolaWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = HolaWidget()
}
```

### Paso 3: la ficha del widget (XML)

`res/xml/hola_widget_info.xml` describe el tamaño, la vista previa y la descripción que ve el usuario al elegirlo:

```xml
<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/widget_hola_desc"
    android:initialLayout="@layout/glance_default_loading_layout"
    android:minWidth="110dp"
    android:minHeight="40dp"
    android:targetCellWidth="2"
    android:targetCellHeight="1"
    android:minResizeWidth="110dp"
    android:minResizeHeight="40dp"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen"
    android:previewImage="@drawable/preview_hola"
    android:updatePeriodMillis="0" />
```

| Atributo | Significa |
|---|---|
| `targetCellWidth/Height` | Cuántas celdas ocupa al ponerlo (Android 12+) |
| `minWidth/minHeight` | Tamaño mínimo en dp (para Android 11 o menos) |
| `resizeMode` | Si el usuario lo puede estirar |
| `initialLayout` | Lo que se ve mientras carga (Glance trae uno) |
| `previewImage` | Imagen en el selector de widgets |
| `updatePeriodMillis` | Cada cuánto lo actualiza Android solo. Mínimo 30 min; `0` = nunca (mejor usa WorkManager) |

Tamaño aproximado por celdas: **n celdas ≈ 73·n − 16 dp** (1 celda ≈ 57 dp, 2 ≈ 130 dp, 3 ≈ 203 dp, 4 ≈ 276 dp).

### Paso 4: el manifest

```xml
<application ...>
    <receiver
        android:name=".widget.HolaWidgetReceiver"
        android:exported="true">
        <intent-filter>
            <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
        </intent-filter>
        <meta-data
            android:name="android.appwidget.provider"
            android:resource="@xml/hola_widget_info" />
    </receiver>
</application>
```

Ejecuta la app, mantén pulsada la pantalla de inicio → **Widgets** → busca tu app → arrastra el widget.

> **Para depurar:** en Android Studio puedes ejecutar directamente el receptor (*Run → Edit Configurations → Launch: Nothing* y luego poner el widget a mano). Cada vez que cambias código, quita y vuelve a poner el widget, o llama a `updateAll`.

---

## 4. Los componentes de Glance

```kotlin
Column(GlanceModifier.fillMaxSize().padding(12.dp)) {
    Text("Título", style = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.Medium))
    Spacer(GlanceModifier.height(8.dp))

    Row(verticalAlignment = Alignment.CenterVertically) {
        Image(
            provider = ImageProvider(R.drawable.ic_cocina),
            contentDescription = "Cocina",
            modifier = GlanceModifier.size(24.dp),
            colorFilter = ColorFilter.tint(GlanceTheme.colors.primary)
        )
        Spacer(GlanceModifier.width(8.dp))
        Text("3 platos en cocina")
    }

    Button(text = "Abrir", onClick = actionStartActivity<MainActivity>())

    LazyColumn {
        items(platos, itemId = { it.id.toLong() }) { plato ->
            Text(plato.name)
        }
    }
}
```

| Glance | Para |
|---|---|
| `Column`, `Row`, `Box`, `Spacer` | Organizar |
| `Text` | Texto (sin `buildAnnotatedString` complicado) |
| `Image(ImageProvider(...))` | Imágenes de recursos o `Bitmap` |
| `Button`, `CircleIconButton`, `SquareIconButton` | Botones |
| `CheckBox`, `Switch`, `RadioButton` | Controles con estado |
| `LazyColumn`, `LazyVerticalGrid` | Listas con scroll |
| `CircularProgressIndicator`, `LinearProgressIndicator` | Progreso |
| `Scaffold`, `TitleBar` | Esqueleto con título (estilo Material 3) |

`GlanceModifier` tiene `padding`, `size`, `fillMaxWidth`, `background`, `cornerRadius` (Android 12+), `clickable`, `defaultWeight()` (como `weight(1f)`).

> **Imágenes de internet:** no hay `AsyncImage`. Descarga el `Bitmap` en `provideGlance` (con Coil: `context.imageLoader.execute(request)`) y pásalo con `ImageProvider(bitmap)`. Hazlas pequeñas: un widget tiene un límite de memoria.

---

## 5. Tocar el widget: acciones

En Glance no puedes poner cualquier lambda en `onClick`, porque cuando el usuario toca, **tu app puede no estar corriendo**. Se usan **acciones** que Android sabe ejecutar:

| Acción | Hace |
|---|---|
| `actionStartActivity<MainActivity>()` | Abre una pantalla de tu app |
| `actionStartActivity<MainActivity>(actionParametersOf(clave to valor))` | Abre con datos |
| `actionRunCallback<MiAccion>()` | Ejecuta un código tuyo en segundo plano |
| `actionStartService(...)` | Inicia un servicio |
| `actionSendBroadcast(...)` | Envía un broadcast |

### Ejecutar código: `ActionCallback`

```kotlin
class SumarAccion : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        // Aquí puedes usar Room, DataStore, red... (es suspend)
        updateAppWidgetState(context, glanceId) { prefs ->
            prefs[CLAVE_CONTADOR] = (prefs[CLAVE_CONTADOR] ?: 0) + 1
        }
        ContadorWidget().update(context, glanceId)       // ¡redibujar!
    }
}

val CLAVE_CONTADOR = intPreferencesKey("contador")
```

```kotlin
Button(text = "+1", onClick = actionRunCallback<SumarAccion>())
```

### Pasar parámetros

```kotlin
val CLAVE_PLATO = ActionParameters.Key<Int>("plato")

Button(
    text = "Listo",
    onClick = actionRunCallback<MarcarListoAccion>(actionParametersOf(CLAVE_PLATO to plato.id))
)

class MarcarListoAccion : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val id = parameters[CLAVE_PLATO] ?: return
        // ...
    }
}
```

### Abrir una pantalla concreta

Pasa un extra y léelo en la `MainActivity` para navegar (ver [Navegación](07-navegacion.md)):

```kotlin
val CLAVE_DESTINO = ActionParameters.Key<String>("destino")

Button("Ver pedidos", actionStartActivity<MainActivity>(actionParametersOf(CLAVE_DESTINO to "pedidos")))

// En MainActivity.onCreate
val destino = intent.getStringExtra("destino")     // "pedidos"
```

---

## 6. El estado del widget

### 6.1 Estado propio con `currentState`

Cada widget puesto en pantalla tiene su `GlanceId` y puede guardar su propio estado (por defecto, en unas `Preferences` como las de [DataStore](06-datastore.md)):

```kotlin
class ContadorWidget : GlanceAppWidget() {

    override val stateDefinition = PreferencesGlanceStateDefinition    // es el de por defecto

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        provideContent {
            val contador = currentState(CLAVE_CONTADOR) ?: 0
            GlanceTheme {
                Column(
                    GlanceModifier.fillMaxSize().background(GlanceTheme.colors.widgetBackground).padding(12.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("$contador", style = TextStyle(fontSize = 40.sp, color = GlanceTheme.colors.primary))
                    Button("+1", actionRunCallback<SumarAccion>())
                }
            }
        }
    }
}
```

Si pones dos contadores en la pantalla, cada uno lleva su cuenta.

### 6.2 Datos de la app (lo más habitual)

Casi siempre el widget muestra **datos de tu app** (Room, DataStore), no su propio estado. Dentro de `provideContent` puedes **recoger un `Flow`**: mientras el widget esté "despierto", se redibuja cuando cambian los datos.

```kotlin
override suspend fun provideGlance(context: Context, id: GlanceId) {
    val repo = /* obtener el repositorio, ver sección 9 */
    provideContent {
        val platos by repo.platosEnCocina.collectAsState(initial = emptyList())
        ListaPlatos(platos)
    }
}
```

> Glance mantiene viva la sesión unos **45 segundos** después del último cambio. Pasado ese tiempo la cierra para ahorrar batería. Cuando cambien los datos con el widget dormido, avísale con `update`/`updateAll` (siguiente punto).

### 6.3 Pedir que se actualice

```kotlin
// Todos los widgets de este tipo
HolaWidget().updateAll(context)

// Solo los que cumplan algo
HolaWidget().updateIf<Preferences>(context) { prefs -> prefs[CLAVE_CONTADOR] == 0 }

// Uno concreto
HolaWidget().update(context, glanceId)
```

El sitio natural para llamarlo es **el repositorio**, justo después de cambiar los datos.

---

## 7. Tamaños: que se vea bien pequeño y grande

El usuario puede estirar el widget. Con `sizeMode` decides cómo reaccionar:

| `sizeMode` | Qué hace |
|---|---|
| `SizeMode.Single` (por defecto) | Un solo diseño, del tamaño mínimo |
| `SizeMode.Exact` | Se redibuja con el tamaño exacto cada vez que cambia (más coste) |
| `SizeMode.Responsive(setOf(...))` | Le das unos tamaños; Glance elige el que mejor encaja |

```kotlin
class PedidosWidget : GlanceAppWidget() {

    companion object {
        private val PEQUENO = DpSize(110.dp, 50.dp)
        private val MEDIANO = DpSize(200.dp, 110.dp)
        private val GRANDE = DpSize(250.dp, 250.dp)
    }

    override val sizeMode = SizeMode.Responsive(setOf(PEQUENO, MEDIANO, GRANDE))

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        provideContent {
            val tam = LocalSize.current
            when {
                tam.height >= GRANDE.height -> VistaGrande()
                tam.width >= MEDIANO.width -> VistaMediana()
                else -> VistaPequena()
            }
        }
    }
}
```

Es la misma idea que las [clases de tamaño de ventana](14-clases-tamano-ventana.md), en pequeño.

---

## 8. Tema y colores

`GlanceTheme` usa los **colores dinámicos** del fondo de pantalla del usuario (Android 12+). Para usar **tus** colores de Material 3:

```kotlin
import androidx.glance.material3.ColorProviders

object TemaWidget {
    val colores = ColorProviders(
        light = LightColorScheme,     // los de tu ui/theme/Color.kt
        dark = DarkColorScheme
    )
}

provideContent {
    GlanceTheme(colors = TemaWidget.colores) {
        // ...
    }
}
```

Colores útiles: `GlanceTheme.colors.widgetBackground`, `primary`, `onPrimary`, `primaryContainer`, `surface`, `onSurface`, `secondaryContainer`.

> Si quieres que siga el fondo de pantalla en Android 12+ y use tus colores en versiones anteriores: `GlanceTheme(colors = if (Build.VERSION.SDK_INT >= 31) GlanceTheme.colors else TemaWidget.colores)`.

Esquinas redondeadas como el resto de widgets del sistema:

```kotlin
GlanceModifier
    .fillMaxSize()
    .background(GlanceTheme.colors.widgetBackground)
    .appWidgetBackground()          // marca este como el fondo del widget
    .cornerRadius(16.dp)            // en Android 12+ se usa el radio del sistema
```

---

## 9. Widgets con Hilt

`GlanceAppWidget` **no admite** `@AndroidEntryPoint` (no es una Activity, ni un Fragment, ni un Service). La forma de pedir cosas a Hilt es un **`@EntryPoint`**: una puerta para sacar dependencias del grafo de Hilt a mano.

```kotlin
@EntryPoint
@InstallIn(SingletonComponent::class)
interface WidgetEntryPoint {
    fun pedidosRepository(): PedidosRepository
}

fun Context.widgetEntryPoint(): WidgetEntryPoint =
    EntryPointAccessors.fromApplication(applicationContext, WidgetEntryPoint::class.java)
```

```kotlin
override suspend fun provideGlance(context: Context, id: GlanceId) {
    val repo = context.widgetEntryPoint().pedidosRepository()
    provideContent { /* ... */ }
}
```

Lo mismo en un `ActionCallback`. El **receptor** sí acepta `@AndroidEntryPoint`, pero casi nunca lo necesitas.

---

## 10. Actualizar cada cierto tiempo

`updatePeriodMillis` despierta tu app como mínimo cada 30 minutos aunque no haya nada nuevo. Es mejor un worker periódico que solo actualice si hace falta:

```kotlin
@HiltWorker
class ActualizarWidgetWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val repo: PedidosRepository
) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        repo.sincronizar()                         // por ejemplo, traer pedidos del servidor
        PedidosWidget().updateAll(applicationContext)
        return Result.success()
    }
}
```

Prográmalo cuando se pone el primer widget y cancélalo cuando se quita el último:

```kotlin
class PedidosWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget = PedidosWidget()

    override fun onEnabled(context: Context) {            // primer widget en pantalla
        super.onEnabled(context)
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(
            "widget_pedidos", ExistingPeriodicWorkPolicy.KEEP,
            PeriodicWorkRequestBuilder<ActualizarWidgetWorker>(30, TimeUnit.MINUTES).build()
        )
    }

    override fun onDisabled(context: Context) {           // se quitó el último
        super.onDisabled(context)
        WorkManager.getInstance(context).cancelUniqueWork("widget_pedidos")
    }
}
```

---

## 11. Ofrecer el widget desde la app

Un botón "Añadir a la pantalla de inicio" (Android 8+, si el launcher lo permite):

```kotlin
val scope = rememberCoroutineScope()
val context = LocalContext.current

Button(onClick = {
    scope.launch {
        GlanceAppWidgetManager(context).requestPinGlanceAppWidget(PedidosWidgetReceiver::class.java)
    }
}) { Text("Añadir widget") }
```

Y para saber cuántos hay puestos:

```kotlin
val ids = GlanceAppWidgetManager(context).getGlanceIds(PedidosWidget::class.java)
```

> **Vistas previas generadas (Android 15+):** en vez de una imagen fija en `previewImage`, Glance 1.2 permite dibujar la vista previa con tu propio código (`providePreview`) y publicarla con `GlanceAppWidgetManager.setWidgetPreviews`. Así el selector muestra el widget de verdad. Mira la guía oficial de *Generated previews* si quieres usarlo.

---

## 12. Proyecto: widget "Pedidos en cocina" (Room + Hilt)

El widget muestra los platos que se están cocinando en TatisNelaExcercise con su progreso, y un botón **"Siguiente"** que avanza el primero sin abrir la app. Tamaño pequeño: solo el número. Mediano/grande: la lista.

```
widget/
├── WidgetEntryPoint.kt
├── PedidosWidget.kt
├── PedidosWidgetReceiver.kt
└── AvanzarPlatoAccion.kt
res/xml/pedidos_widget_info.xml
```

### El repositorio (lo que ya tienes, más `updateAll`)

```kotlin
@Singleton
class PedidosRepository @Inject constructor(
    private val dao: PlatoDao,
    @ApplicationContext private val context: Context
) {
    val platosEnCocina: Flow<List<Plato>> = dao.enCocina()

    suspend fun avanzar(id: Int) {
        dao.avanzar(id)                                  // tu UPDATE de progreso
        PedidosWidget().updateAll(context)               // el widget se entera
    }
}
```

> Así la app y el widget comparten **una sola fuente de verdad** (Room). Cambies el plato desde la app o desde el widget, los dos se actualizan.

### `widget/PedidosWidget.kt`

```kotlin
class PedidosWidget : GlanceAppWidget() {

    companion object {
        val PEQUENO = DpSize(110.dp, 50.dp)
        val MEDIANO = DpSize(200.dp, 150.dp)
    }

    override val sizeMode = SizeMode.Responsive(setOf(PEQUENO, MEDIANO))

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val repo = context.widgetEntryPoint().pedidosRepository()

        provideContent {
            val platos by repo.platosEnCocina.collectAsState(initial = emptyList())
            GlanceTheme {
                if (LocalSize.current.height < MEDIANO.height) Resumen(platos.size)
                else Lista(platos)
            }
        }
    }

    @Composable
    private fun Resumen(cuantos: Int) {
        Row(
            GlanceModifier.fillMaxSize().appWidgetBackground()
                .background(GlanceTheme.colors.primaryContainer).cornerRadius(16.dp)
                .clickable(actionStartActivity<MainActivity>()).padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Image(ImageProvider(R.drawable.ic_cocina), null,
                colorFilter = ColorFilter.tint(GlanceTheme.colors.onPrimaryContainer),
                modifier = GlanceModifier.size(28.dp))
            Spacer(GlanceModifier.width(8.dp))
            Text("$cuantos en cocina",
                style = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.Bold,
                    color = GlanceTheme.colors.onPrimaryContainer))
        }
    }

    @Composable
    private fun Lista(platos: List<Plato>) {
        Scaffold(
            titleBar = {
                TitleBar(
                    startIcon = ImageProvider(R.drawable.ic_cocina),
                    title = "En cocina (${platos.size})",
                    actions = {
                        CircleIconButton(
                            imageProvider = ImageProvider(R.drawable.ic_abrir),
                            contentDescription = "Abrir app",
                            backgroundColor = null,
                            onClick = actionStartActivity<MainActivity>()
                        )
                    }
                )
            },
            backgroundColor = GlanceTheme.colors.widgetBackground
        ) {
            if (platos.isEmpty()) {
                Box(GlanceModifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text("Nada cocinándose 🍳", style = TextStyle(color = GlanceTheme.colors.onSurface))
                }
            } else {
                LazyColumn(GlanceModifier.fillMaxSize()) {
                    items(platos, itemId = { it.id.toLong() }) { plato ->
                        FilaPlato(plato)
                    }
                }
            }
        }
    }

    @Composable
    private fun FilaPlato(plato: Plato) {
        Row(
            GlanceModifier.fillMaxWidth().padding(vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(GlanceModifier.defaultWeight()) {
                Text(plato.name, style = TextStyle(color = GlanceTheme.colors.onSurface, fontWeight = FontWeight.Medium))
                LinearProgressIndicator(
                    progress = plato.progreso,                       // 0f..1f
                    modifier = GlanceModifier.fillMaxWidth().height(6.dp),
                    color = GlanceTheme.colors.primary,
                    backgroundColor = GlanceTheme.colors.secondaryContainer
                )
            }
            Spacer(GlanceModifier.width(8.dp))
            SquareIconButton(
                imageProvider = ImageProvider(R.drawable.ic_siguiente),
                contentDescription = "Avanzar ${plato.name}",
                onClick = actionRunCallback<AvanzarPlatoAccion>(
                    actionParametersOf(AvanzarPlatoAccion.ID to plato.id)
                )
            )
        }
    }
}
```

### `widget/AvanzarPlatoAccion.kt`

```kotlin
class AvanzarPlatoAccion : ActionCallback {
    companion object { val ID = ActionParameters.Key<Int>("plato_id") }

    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val id = parameters[ID] ?: return
        context.widgetEntryPoint().pedidosRepository().avanzar(id)   // ya llama a updateAll
    }
}
```

### `widget/PedidosWidgetReceiver.kt` y XML

```kotlin
class PedidosWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = PedidosWidget()
}
```

```xml
<!-- res/xml/pedidos_widget_info.xml -->
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/widget_pedidos_desc"
    android:initialLayout="@layout/glance_default_loading_layout"
    android:minWidth="110dp"
    android:minHeight="50dp"
    android:targetCellWidth="3"
    android:targetCellHeight="2"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen"
    android:previewImage="@drawable/preview_pedidos"
    android:updatePeriodMillis="0" />
```

Y el `<receiver>` en el manifest como en el paso 4.

### Qué pasa cuando pulsas "Siguiente"

1. El launcher envía la acción a tu app (aunque esté cerrada).
2. Glance ejecuta `AvanzarPlatoAccion.onAction`.
3. El repositorio actualiza Room y llama a `updateAll`.
4. `provideGlance` vuelve a correr, lee el `Flow` con el progreso nuevo y manda la nueva vista al launcher.
5. Si la app estaba abierta, su pantalla también cambia, porque lee el mismo `Flow`.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Crear el widget | `class X : GlanceAppWidget()` + `provideGlance { provideContent { } }` |
| Registrarlo | `GlanceAppWidgetReceiver` + `<receiver>` + `res/xml/..._info.xml` |
| Organizar | `Column`, `Row`, `Box` **de `androidx.glance.layout`** |
| Abrir la app | `actionStartActivity<MainActivity>()` |
| Ejecutar código al tocar | `actionRunCallback<MiAccion>()` + `ActionCallback` |
| Estado propio de cada widget | `currentState(clave)` + `updateAppWidgetState` |
| Mostrar datos de Room/DataStore | `flow.collectAsState()` dentro de `provideContent` |
| Redibujar | `MiWidget().updateAll(context)` |
| Distintos tamaños | `SizeMode.Responsive` + `LocalSize.current` |
| Colores | `GlanceTheme` + `ColorProviders(light, dark)` |
| Hilt | `@EntryPoint` + `EntryPointAccessors.fromApplication` |
| Actualizar cada X | WorkManager en `onEnabled`, cancelar en `onDisabled` |
| Ponerlo desde la app | `GlanceAppWidgetManager.requestPinGlanceAppWidget` |

---

## Errores comunes

- **Imports de Compose en vez de Glance** (`androidx.compose.foundation.layout.Column`): "No se puede cargar el widget". Usa `androidx.glance.*`.
- **Poner una lambda normal en `onClick`**: no compila o no hace nada. Usa acciones.
- **Cambiar datos y no llamar a `update`/`updateAll`**: el widget se queda con lo viejo.
- **Olvidar el `<meta-data android.appwidget.provider>`**: el widget no aparece en la lista.
- **`updatePeriodMillis` pequeño**: Android lo sube a 30 minutos. Para menos, no se puede (los widgets no son tiempo real).
- **Bitmaps grandes**: el widget falla en silencio por límite de memoria. Redúcelos.
- **`@AndroidEntryPoint` en el `GlanceAppWidget`**: no se puede. Usa `@EntryPoint`.
- **Demasiadas filas en `LazyColumn`**: los widgets tienen un límite de elementos. Muestra los 10-20 primeros.
- **Probar sin quitar el widget viejo**: a veces el launcher guarda la versión anterior. Quítalo y vuelve a ponerlo.

---

## Ejercicios

1. **Frase del día.** Un widget 2×1 que muestre una frase de cocina distinta cada vez que lo tocas (guárdala con `currentState`).
2. **Tema oscuro.** Usa tus colores de [Tema y colores](11-tema-y-colores.md) con `ColorProviders` y comprueba el widget en modo claro y oscuro.
3. **Tres tamaños.** Añade al widget de pedidos un tamaño grande que muestre también el precio total.
4. **Abrir el plato.** Al tocar una fila, abre la app directamente en el detalle de ese plato (pasa el id con `actionParametersOf`).
5. **Configurar.** Investiga `android:configure` en el XML para que, al poner el widget, se abra una pantalla donde el usuario elija qué estado de pedido quiere ver.

---

## Fuentes

- [Crear una app widget con Glance](https://developer.android.com/develop/ui/compose/glance/create-app-widget)
- [Glance: visión general](https://developer.android.com/develop/ui/compose/glance)
- [Componentes de Glance](https://developer.android.com/develop/ui/compose/glance/build-ui)
- [Interacción del usuario (acciones)](https://developer.android.com/develop/ui/compose/glance/user-interaction)
- [Gestionar y actualizar el estado](https://developer.android.com/develop/ui/compose/glance/glance-app-widget)
- [Tema en Glance](https://developer.android.com/develop/ui/compose/glance/theme)
- [Diseños responsivos en widgets](https://developer.android.com/develop/ui/compose/glance/build-ui#sizemode)
- [Vistas previas generadas](https://developer.android.com/develop/ui/compose/glance/generated-previews)
- [Calidad de los widgets](https://developer.android.com/docs/quality-guidelines/widget-quality)
- [Notas de versión de Glance](https://developer.android.com/jetpack/androidx/releases/glance)
