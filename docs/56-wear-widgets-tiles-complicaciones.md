# Wear OS 3: widgets, tiles y complicaciones

> La mayoría de las veces el usuario **no abre tu app**: mira la **esfera** o desliza el dedo para ver el **carrusel** de tarjetas. Ahí es donde tu app tiene que estar. En Wear OS hay tres formas de aparecer fuera de la app: **complicaciones** (un dato pequeño dentro de la esfera), **tiles** (tarjetas a pantalla completa en el carrusel) y los nuevos **widgets** de Wear OS 7 (tarjetas pequeñas y grandes, como los del móvil).
> Vemos para qué sirve cada una, cómo hacer un **tile** con Material 3 (`Material3TileService`, `primaryLayout`, botón del borde), cómo actualizarlo, cómo hacer un **widget** de Wear OS 7 con Glance y Remote Compose, cómo ofrecer una **complicación** (texto corto, valor en rango) y cómo probar todo con `adb`.
> Al final, **TatisNela en la muñeca sin abrir la app**: un tile y un widget con los pedidos en cocina, y una complicación con el número de pedidos activos que se pone en cualquier esfera.

| Pieza | Dependencia | Versión |
|---|---|---|
| Tiles | `androidx.wear.tiles:tiles` | 1.6.2 |
| Diseño de tiles (Material 3) | `androidx.wear.protolayout:protolayout-material3` | 1.4.2 |
| Base de diseño de tiles | `androidx.wear.protolayout:protolayout`, `protolayout-expression` | 1.4.2 |
| Previews y pruebas de tiles | `androidx.wear.tiles:tiles-renderer`, `tiles-tooling-preview`, `tiles-testing` | 1.6.2 |
| Widgets (Wear OS 7) | `androidx.glance.wear:wear`, `androidx.compose.remote:remote-*`, `androidx.wear.compose.remote:remote-material3` | **alpha** (ver sección 4) |
| Complicaciones | `androidx.wear.watchface:watchface-complications-data-source-ktx` | 1.3.0 |

Antes, los temas [1](54-wear-fundamentos.md) y [2](55-wear-interfaz-navegacion.md) de Wear OS.

---

## 1. Tres formas de estar en la muñeca

![Complicación dentro de la esfera, tile a pantalla completa y widget en el carrusel](../assets/img/wear-superficies.svg)

| | Complicación | Tile | Widget (Wear OS 7) |
|---|---|---|---|
| Dónde | Dentro de la **esfera** | Carrusel, **pantalla completa** | Carrusel, tarjeta **pequeña** (2×1) o **grande** (2×2) |
| Tamaño | Diminuto: un número, un icono, un texto corto | Toda la pantalla | Media o un cuarto de pantalla |
| Quién dibuja | **La esfera** (tú solo das los datos) | Tú, con ProtoLayout | Tú, con Glance + Remote Compose |
| Interacción | Un toque abre algo | Botones | Botones |
| Wear OS | Todos | Todos | **Wear OS 7** |
| Uso típico | "3 pedidos", pasos, batería | Resumen + acción rápida | Lo mismo que un tile, ocupando menos |

> **Widgets frente a tiles.** Google presenta los widgets como **la evolución de los tiles**: más parecidos a Compose y a los widgets del móvil. Los tiles siguen soportados "durante un tiempo" y son **lo único que funciona en relojes anteriores a Wear OS 7**. Recomendación hoy: haz un **tile**, y si tus usuarios tienen Wear OS 7, añade el **widget** reutilizando el diseño del `mainSlot`.

### 1.1 Por qué no son Compose normal

Los tiles y los widgets **no se ejecutan dentro de tu app**: los dibuja el **sistema**. Tu app solo envía una **descripción** del diseño (como un plano). Por eso:

- No hay `remember`, `LaunchedEffect` ni estados de Compose.
- Para cambiar lo que se ve, **pides una actualización** y el sistema vuelve a pedirte el diseño.
- Las animaciones y los valores que cambian solos (la hora, el ritmo cardiaco) se describen con **expresiones dinámicas** que evalúa el sistema.

---

## 2. Tiles con Material 3

### 2.1 Dependencias

```toml
[versions]
wearTiles = "1.6.2"
protolayout = "1.4.2"

[libraries]
wear-tiles = { group = "androidx.wear.tiles", name = "tiles", version.ref = "wearTiles" }
wear-tiles-renderer = { group = "androidx.wear.tiles", name = "tiles-renderer", version.ref = "wearTiles" }
wear-tiles-tooling-preview = { group = "androidx.wear.tiles", name = "tiles-tooling-preview", version.ref = "wearTiles" }
wear-tiles-testing = { group = "androidx.wear.tiles", name = "tiles-testing", version.ref = "wearTiles" }
wear-protolayout = { group = "androidx.wear.protolayout", name = "protolayout", version.ref = "protolayout" }
wear-protolayout-expression = { group = "androidx.wear.protolayout", name = "protolayout-expression", version.ref = "protolayout" }
wear-protolayout-material3 = { group = "androidx.wear.protolayout", name = "protolayout-material3", version.ref = "protolayout" }
```

```kotlin
implementation(libs.wear.tiles)
implementation(libs.wear.protolayout)
implementation(libs.wear.protolayout.expression)
implementation(libs.wear.protolayout.material3)
implementation(libs.wear.tiles.tooling.preview)
debugImplementation(libs.wear.tiles.renderer)
testImplementation(libs.wear.tiles.testing)
```

### 2.2 El servicio más simple

Desde Tiles 1.6, `Material3TileService` deja escribir el tile con una función `suspend`:

```kotlin
class HolaTileService : Material3TileService() {

    override suspend fun MaterialScope.tileResponse(requestParams: TileRequest): Tile =
        tile(
            timeline = Timeline.fromLayoutElement(
                primaryLayout(
                    mainSlot = { text("Hola, cocina".layoutString, typography = BODY_LARGE) }
                )
            )
        )
}
```

```xml
<!-- wear/src/main/AndroidManifest.xml, dentro de <application> -->
<service
    android:name=".tile.HolaTileService"
    android:label="@string/tile_pedidos"
    android:description="@string/tile_pedidos_desc"
    android:icon="@mipmap/ic_launcher"
    android:exported="true"
    android:permission="com.google.android.wearable.permission.BIND_TILE_PROVIDER">
    <intent-filter>
        <action android:name="androidx.wear.tiles.action.BIND_TILE_PROVIDER" />
    </intent-filter>
    <meta-data
        android:name="androidx.wear.tiles.PREVIEW"
        android:resource="@drawable/tile_preview" />
</service>
```

| Pieza | Para qué |
|---|---|
| `BIND_TILE_PROVIDER` | Solo el sistema puede conectarse a tu servicio |
| `androidx.wear.tiles.PREVIEW` | La imagen que se ve al elegir tiles (400 × 400 px) |
| `label` y `description` | Nombre y descripción en el selector de tiles |

### 2.3 La estructura: `primaryLayout`

Todos los tiles de Material 3 siguen la misma plantilla, que ya se adapta a pantallas redondas y a cada tamaño:

```
   ┌─────────────────┐
   │   titleSlot     │   ← título (opcional)
   │                 │
   │    mainSlot     │   ← lo importante (obligatorio)
   │                 │
   │  ╰bottomSlot╯   │   ← botón del borde o texto (opcional)
   └─────────────────┘
```

```kotlin
primaryLayout(
    titleSlot = { text("Cocina".layoutString) },
    mainSlot = {
        text("3 pedidos".layoutString, typography = DISPLAY_SMALL)
    },
    bottomSlot = {
        textEdgeButton(
            onClick = clickable(),                       // sin acción = refrescar el tile
            labelContent = { text("Actualizar".layoutString) },
        )
    },
)
```

Componentes disponibles dentro de `MaterialScope`: `text`, `icon`, `button`, `iconButton`, `textButton`, `iconEdgeButton`, `textEdgeButton`, `titleCard`, `appCard`, `dataCard`, `textDataCard`, `circularProgressIndicator`, `segmentedCircularProgressIndicator`, `buttonGroup`…

### 2.4 Abrir la app desde el tile

```kotlin
val abrirApp = clickable(
    id = "abrir",
    action = launchAction(ComponentName(context, WearActivity::class.java)),
)

textEdgeButton(onClick = abrirApp, labelContent = { text("Abrir".layoutString) })
```

> Los nombres exactos de estas funciones de ayuda (`clickable`, `launchAction`) están en `androidx.wear.protolayout.modifiers` y `androidx.wear.protolayout.ActionBuilders`. Si el autocompletado te sugiere una variante, úsala: la idea es la misma.

### 2.5 Datos reales: Hilt y actualización

Los tiles son **servicios**, así que Hilt los puede inyectar:

```kotlin
@AndroidEntryPoint
class PedidosTileService : Material3TileService() {

    @Inject lateinit var repo: PedidosRelojRepository

    override suspend fun MaterialScope.tileResponse(requestParams: TileRequest): Tile {
        val activos = repo.activosUnaVez()           // una lectura, no un Flow
        return tile(
            timeline = Timeline.fromLayoutElement(layoutPedidos(activos)),
            freshnessIntervalMillis = 15 * 60_000L,  // pide refrescar cada 15 min como mucho
        )
    }
}
```

| Cuándo se actualiza | Cómo |
|---|---|
| Cuando el sistema quiera (al mostrarse) | Solo |
| Cada X minutos | `freshnessIntervalMillis` (el sistema puede tardar más) |
| Cuando **tú** sabes que cambió algo | `TileService.getUpdater(context).requestUpdate(PedidosTileService::class.java)` |
| Al pulsar un botón sin acción | `clickable()` vacío = recarga |

```kotlin
// Por ejemplo, cuando llega un pedido nuevo (push o Data Layer)
TileService.getUpdater(context).requestUpdate(PedidosTileService::class.java)
```

> **No** actualices cada pocos segundos: gasta batería y el sistema lo limita. Para algo que cambia solo (un contador de tiempo), usa **expresiones dinámicas** de ProtoLayout (`DynamicInstant`, `DynamicDuration`), que el sistema anima sin despertar tu app.

### 2.6 Previews de tiles

```kotlin
@Preview(device = WearDevices.SMALL_ROUND)
@Preview(device = WearDevices.LARGE_ROUND)
fun pedidosTilePreview(context: Context) = TilePreviewData { request ->
    TilePreviewHelper.singleTimelineEntryTileBuilder(
        materialScope(context, request.deviceConfiguration) {
            layoutPedidos(listOf(/* datos de ejemplo */))
        }
    ).build()
}
```

> Las previews de tiles son **funciones** que devuelven `TilePreviewData` (no `@Composable`). Necesitan `tiles-tooling-preview` y `tiles-renderer`.

### 2.7 Probarlo en el emulador o el reloj

```bash
./gradlew :wear:installDebug

# Añadir el tile al carrusel
adb shell am broadcast \
  -a com.google.android.wearable.app.DEBUG_SURFACE \
  --es operation add-tile \
  --ecn component com.example.tatisnelaexcercise/.tile.PedidosTileService

# Mostrarlo (índice 0 = el primero del carrusel)
adb shell am broadcast \
  -a com.google.android.wearable.app.DEBUG_SYSUI \
  --es operation show-tile --ei index 0
```

O a mano: en la esfera, desliza a la izquierda hasta el final, **+ Añadir tile** y elige el tuyo.

---

## 3. Diseño de un buen tile

- **Un solo propósito**: "pedidos en cocina", no "todo el restaurante".
- **Lo más importante, grande**: el número de pedidos en `DISPLAY_SMALL` o mayor.
- **Una acción principal** en el botón del borde.
- **Datos que se entiendan sin contexto**: "3 en cocina" mejor que "3".
- **Estado vacío** útil: "Sin pedidos ✓" y un botón para abrir la app.
- **Sin sesión**: "Abre la app para iniciar sesión" con un botón que la abra.

---

## 4. Widgets de Wear OS 7

### 4.1 Qué son

Son tarjetas **pequeñas** (como un widget 2×1 del móvil) o **grandes** (2×2) en el carrusel del reloj. Se construyen con **Jetpack Glance** y **Remote Compose**: se escriben con funciones parecidas a Compose (`RemoteBox`, `RemoteText`) que generan un documento que el sistema dibuja.

> **Todo esto está en alpha** (finales de 2026). Las APIs pueden cambiar entre versiones. Úsalo para aprender y prueba con cuidado antes de publicar. Los tiles son la opción estable.

### 4.2 Requisitos

| Requisito | Valor |
|---|---|
| Reloj | **Wear OS 7** (emulador de Wear OS 7) |
| `compileSdk` y `targetSdk` | **37** o más |
| Renderizador en el reloj | `com.google.android.wearable.protolayout.renderer` 1.6.1 o más (se actualiza por Play) |

```bash
# Comprobar el renderizador
adb shell dumpsys package com.google.android.wearable.protolayout.renderer | grep -m 1 versionName
```

### 4.3 Dependencias (versiones de la guía oficial a finales de 2026)

```kotlin
implementation("androidx.compose.remote:remote-creation-compose:1.0.0-alpha24")
implementation("androidx.compose.remote:remote-core:1.0.0-alpha24")
implementation("androidx.glance.wear:wear:1.0.0-alpha23")
implementation("androidx.glance.wear:wear-core:1.0.0-alpha23")
implementation("androidx.wear.compose.remote:remote-material3:1.0.0-alpha16")

// Previews
implementation("androidx.compose.remote:remote-tooling-preview:1.0.0-alpha24")
implementation("androidx.wear.compose:compose-ui-tooling:1.7.2")
implementation("androidx.wear.tiles:tiles-tooling-preview:1.6.2")
debugImplementation("androidx.wear.tiles:tiles-renderer:1.6.2")
```

### 4.4 Las tres piezas

```kotlin
// 1. El servicio que el sistema llama
@AssociateWithGlanceWearWidget(PedidosWidget::class)
class PedidosWidgetService : GlanceWearWidgetService() {
    override val widget: GlanceWearWidget = PedidosWidget()
}

// 2. El widget: da los datos y el diseño
class PedidosWidget : GlanceWearWidget() {
    override suspend fun provideWidgetData(context: Context, params: WearWidgetParams): WearWidgetData {
        val activos = PedidosRelojRepository.desde(context).activosUnaVez()
        return WearWidgetDocument(
            background = WearWidgetBrush.color(Color(0xFF1A1F1C).rc),
        ) {
            PedidosWidgetContenido(activos.size)
        }
    }
}

// 3. El contenido, con Remote Compose
@RemoteComposable
@Composable
fun PedidosWidgetContenido(enCocina: Int) {
    RemoteBox(
        modifier = RemoteModifier.fillMaxSize(),
        contentAlignment = RemoteAlignment.Center,
    ) {
        RemoteText(
            text = (if (enCocina == 0) "Sin pedidos" else "$enCocina en cocina").rs,
            color = Color.White.rc,
        )
    }
}
```

| Detalle | Por qué |
|---|---|
| `.rs`, `.rc` | Convierten un `String` y un `Color` a sus versiones "remotas" |
| `background` en `WearWidgetDocument` | **Siempre** el fondo ahí. Dibujar tu propio contenedor redondeado causa bordes raros en algunos relojes |
| `RemoteModifier.fillMaxSize()` en la raíz | Tamaños fijos o márgenes exteriores se recortan en algunos modelos |

> Un widget no tiene Hilt por constructor (lo crea el servicio). Para acceder al repositorio, usa un `EntryPoint` de Hilt o una función `desde(context)` como en el ejemplo.

### 4.5 Configuración y manifest

```xml
<!-- res/xml/widget_pedidos_info.xml -->
<wearwidget-provider
    description="@string/widget_pedidos_desc"
    icon="@mipmap/ic_launcher"
    label="@string/widget_pedidos"
    preferredType="SMALL">
    <container type="SMALL" previewImage="@drawable/widget_pedidos_small" />
    <container type="LARGE" previewImage="@drawable/widget_pedidos_large" />
</wearwidget-provider>
```

```xml
<service
    android:name=".widget.PedidosWidgetService"
    android:exported="true"
    android:icon="@mipmap/ic_launcher"
    android:label="@string/widget_pedidos"
    android:permission="com.google.android.wearable.permission.BIND_TILE_PROVIDER">
    <intent-filter>
        <action android:name="androidx.glance.wear.action.BIND_WIDGET_PROVIDER" />
        <!-- Si NO tienes ya un tile, esta línea hace que en relojes antiguos se comporte como tile -->
        <action android:name="androidx.wear.tiles.action.BIND_TILE_PROVIDER" />
    </intent-filter>
    <meta-data
        android:name="androidx.glance.wear.widget.provider"
        android:resource="@xml/widget_pedidos_info" />
    <meta-data
        android:name="androidx.wear.tiles.PREVIEW"
        android:resource="@drawable/tile_preview" />
</service>
```

> Como ya tenemos `PedidosTileService` para relojes antiguos, en TatisNela **quitamos** la acción `BIND_TILE_PROVIDER` del widget.

### 4.6 Actualizar y probar

```kotlin
PedidosWidget().triggerUpdateAll(context)     // todos los widgets de este tipo
```

```bash
# Añadir como widget pequeño (--ei type: 0 pantalla completa, 1 grande, 2 pequeño)
adb shell am broadcast \
  -a com.google.android.wearable.app.DEBUG_SURFACE \
  --es operation add-tile --ei type 2 \
  --ecn component com.example.tatisnelaexcercise/.widget.PedidosWidgetService

adb shell am broadcast -a com.google.android.wearable.app.DEBUG_SYSUI --es operation show-tile --ei index 0
```

Previews en Android Studio:

```kotlin
@Preview
@Composable
fun PedidosWidgetPreview(
    @PreviewParameter(SquircleAllWidgetPreviewParams::class) params: WearWidgetParams,
) {
    WearWidgetPreview(widget = PedidosWidget(), params = params)
}
```

---

## 5. Complicaciones

### 5.1 Qué son

Una **complicación** es un hueco de la esfera donde el usuario elige qué dato ver: pasos, el tiempo, la batería… o **tu dato**. Tú eres un **proveedor de datos** (*data source*): das el valor y **la esfera decide cómo dibujarlo**.

### 5.2 Tipos

| Tipo | Muestra | Ejemplo |
|---|---|---|
| `SHORT_TEXT` | Texto de hasta ~7 caracteres + icono/título opcional | "3" con icono de olla |
| `LONG_TEXT` | Una frase | "Mesa 5 lista" |
| `RANGED_VALUE` | Un valor en un rango (anillo de progreso) | 3 de 10 pedidos |
| `GOAL_PROGRESS` | Progreso hacia un objetivo | 34 de 50 pedidos del día |
| `MONOCHROMATIC_IMAGE` | Un icono | Estado de la cocina |
| `SMALL_IMAGE`, `PHOTO_IMAGE` | Imagen | Foto del plato del día |

Declara **varios** tipos: así tu complicación cabe en más esferas.

### 5.3 Dependencia

```kotlin
implementation("androidx.wear.watchface:watchface-complications-data-source-ktx:1.3.0")
```

> Las APIs de **esferas** de esta librería están obsoletas (ahora se usa el Watch Face Format, [tema 5](58-wear-esferas-publicar.md)), pero las de **complicaciones** **no**: siguen siendo la forma de ofrecer datos.

### 5.4 El servicio

```kotlin
@AndroidEntryPoint
class PedidosComplicacionService : SuspendingComplicationDataSourceService() {

    @Inject lateinit var repo: PedidosRelojRepository

    // Lo que se ve en el selector de complicaciones (sin datos reales)
    override fun getPreviewData(type: ComplicationType): ComplicationData? = crear(type, activos = 3, total = 10)

    override suspend fun onComplicationRequest(request: ComplicationRequest): ComplicationData? {
        val activos = repo.activosUnaVez().size
        val totalHoy = repo.totalHoy()
        return crear(request.complicationType, activos, totalHoy.coerceAtLeast(activos))
    }

    private fun crear(type: ComplicationType, activos: Int, total: Int): ComplicationData? {
        val texto = PlainComplicationText.Builder("$activos").build()
        val descripcion = PlainComplicationText.Builder("$activos pedidos activos").build()
        val icono = MonochromaticImage.Builder(Icon.createWithResource(this, R.drawable.ic_olla)).build()

        return when (type) {
            ComplicationType.SHORT_TEXT -> ShortTextComplicationData.Builder(texto, descripcion)
                .setTitle(PlainComplicationText.Builder("Cocina").build())
                .setMonochromaticImage(icono)
                .setTapAction(abrirApp())
                .build()

            ComplicationType.RANGED_VALUE -> RangedValueComplicationData.Builder(
                value = activos.toFloat(), min = 0f, max = total.toFloat(), contentDescription = descripcion,
            )
                .setText(texto)
                .setMonochromaticImage(icono)
                .setTapAction(abrirApp())
                .build()

            else -> null
        }
    }

    private fun abrirApp(): PendingIntent = PendingIntent.getActivity(
        this, 0, Intent(this, WearActivity::class.java),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
    )
}
```

### 5.5 Manifest

```xml
<service
    android:name=".complicacion.PedidosComplicacionService"
    android:exported="true"
    android:icon="@drawable/ic_olla"
    android:label="@string/complicacion_pedidos"
    android:permission="com.google.android.wearable.permission.BIND_COMPLICATION_PROVIDER">
    <intent-filter>
        <action android:name="android.support.wearable.complications.ACTION_COMPLICATION_UPDATE_REQUEST" />
    </intent-filter>
    <meta-data
        android:name="android.support.wearable.complications.SUPPORTED_TYPES"
        android:value="SHORT_TEXT,RANGED_VALUE" />
    <!-- Cada cuánto pedir datos. 0 = solo cuando tú lo pidas -->
    <meta-data
        android:name="android.support.wearable.complications.UPDATE_PERIOD_SECONDS"
        android:value="0" />
</service>
```

> Con `UPDATE_PERIOD_SECONDS` mayor que 0, el sistema te despierta periódicamente (mínimo unos minutos). Si sabes cuándo cambian los datos, mejor `0` y avisa tú.

### 5.6 Avisar de que cambió

```kotlin
ComplicationDataSourceUpdateRequester
    .create(context, ComponentName(context, PedidosComplicacionService::class.java))
    .requestUpdateAll()
```

### 5.7 Probarla

En el reloj o emulador: mantén pulsada la esfera → **Personalizar** → **Complicaciones** → elige un hueco → busca "Cocina" (tu app). Si no aparece, revisa `SUPPORTED_TYPES`: la esfera solo ofrece proveedores con tipos que ella acepta en ese hueco.

---

## 6. Proyecto: TatisNela en la muñeca sin abrir la app

### 6.1 Repositorio compartido

Tile, widget, complicación y app leen del **mismo** repositorio `@Singleton`:

```kotlin
interface PedidosRelojRepository {
    fun observarActivos(): Flow<List<PedidoReloj>>
    suspend fun activosUnaVez(): List<PedidoReloj> = observarActivos().first()
    suspend fun totalHoy(): Int
}
```

Y una función que avisa a **todas** las superficies cuando cambian los pedidos:

```kotlin
class SuperficiesReloj @Inject constructor(@ApplicationContext private val context: Context) {
    fun actualizarTodo() {
        TileService.getUpdater(context).requestUpdate(PedidosTileService::class.java)
        ComplicationDataSourceUpdateRequester
            .create(context, ComponentName(context, PedidosComplicacionService::class.java))
            .requestUpdateAll()
        if (Build.VERSION.SDK_INT >= 37) {
            CoroutineScope(Dispatchers.Default).launch { PedidosWidget().triggerUpdateAll(context) }
        }
    }
}
```

Llámala cada vez que el repositorio reciba datos nuevos (en el [tema 4](57-wear-datos-salud.md) los datos llegan del móvil o de Firestore).

### 6.2 El tile de pedidos

```kotlin
fun MaterialScope.layoutPedidos(pedidos: List<PedidoReloj>, abrir: Clickable): LayoutElement {
    val enCocina = pedidos.count { it.estado == EstadoPedido.EN_COCINA }
    val listos = pedidos.count { it.estado == EstadoPedido.LISTO }

    return primaryLayout(
        titleSlot = { text("Cocina".layoutString) },
        mainSlot = {
            if (pedidos.isEmpty()) {
                text("Sin pedidos".layoutString, typography = TITLE_MEDIUM)
            } else {
                buttonGroup {
                    buttonGroupItem { textDataCard(onClick = abrir, title = { text("$enCocina".layoutString) }, content = { text("En cocina".layoutString) }) }
                    buttonGroupItem { textDataCard(onClick = abrir, title = { text("$listos".layoutString) }, content = { text("Listos".layoutString) }) }
                }
            }
        },
        bottomSlot = {
            textEdgeButton(onClick = abrir, labelContent = { text("Abrir".layoutString) })
        },
    )
}
```

> Si `buttonGroup` o `textDataCard` tienen otra firma en tu versión, empieza con dos `text` grandes en una fila (`row`) y ve añadiendo componentes con el autocompletado.

### 6.3 Comprobar

| Prueba | Resultado |
|---|---|
| Añadir el tile con `adb` | "Cocina", dos tarjetas con números y botón "Abrir" |
| Pulsar "Abrir" | Se abre la app en la lista de pedidos |
| Marcar un pedido como listo en la app | Tile y complicación cambian (por `actualizarTodo()`) |
| Poner la complicación en una esfera | Muestra el número con el icono de la olla |
| Emulador Wear OS 7 + widget pequeño | "3 en cocina" en una tarjeta 2×1 |
| Sin pedidos | Tile "Sin pedidos", complicación "0" |

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Dato en la esfera | Complicación: `SuspendingComplicationDataSourceService` |
| Avisar a la complicación | `ComplicationDataSourceUpdateRequester.requestUpdateAll()` |
| Tarjeta a pantalla completa (todas las versiones) | Tile: `Material3TileService` + `primaryLayout` |
| Botón del borde en el tile | `textEdgeButton` / `iconEdgeButton` en `bottomSlot` |
| Refrescar el tile | `TileService.getUpdater(ctx).requestUpdate(...)` |
| Tarjeta pequeña o grande (Wear OS 7) | Widget: `GlanceWearWidget` + Remote Compose |
| Refrescar widgets | `MiWidget().triggerUpdateAll(context)` |
| Probar tiles y widgets | `adb shell am broadcast ... DEBUG_SURFACE add-tile` |
| Valores que cambian solos sin gastar batería | Expresiones dinámicas de ProtoLayout |

---

## Errores comunes

- **El tile no aparece en la lista**: falta el `intent-filter` `BIND_TILE_PROVIDER` o el `permission` del servicio.
- **El tile muestra datos viejos**: nadie llama a `requestUpdate`. Y recuerda que el sistema puede retrasar las actualizaciones.
- **Tile en blanco**: excepción en `tileResponse`. Mira Logcat filtrando por el nombre de tu servicio.
- **Sobrescribir `onTileResourcesRequest` en `Material3TileService`**: es `final`; los recursos se registran solos.
- **Widget recortado o con bordes extraños**: fondo dibujado a mano en vez de `background` en `WearWidgetDocument`, o raíz sin `fillMaxSize()`.
- **El widget no se instala**: el reloj no es Wear OS 7, el renderizador es viejo, o `compileSdk`/`targetSdk` son menores que 37.
- **La complicación no aparece en una esfera**: la esfera no acepta ninguno de tus `SUPPORTED_TYPES` en ese hueco.
- **La complicación devuelve `null`**: el tipo pedido no está en tu `when`.
- **Batería que baja rápido**: `UPDATE_PERIOD_SECONDS` muy bajo o tiles que se actualizan cada pocos segundos.

---

## Ejercicios

1. **Complicación de texto largo.** Añade `LONG_TEXT` con "Mesa 5 lista" (el último pedido listo).
2. **Objetivo del día.** Complicación `GOAL_PROGRESS` con los pedidos entregados hoy frente a un objetivo de 50.
3. **Tile sin sesión.** Si no hay sesión, el tile muestra "Inicia sesión en la app" y un botón que la abre.
4. **Tiempo que corre solo.** En el tile, muestra "hace X min" del pedido más antiguo usando una expresión dinámica (`DynamicInstant`), sin actualizar el tile cada minuto.
5. **Widget grande.** Crea la versión `LARGE` del widget con los tres pedidos más antiguos.

---

## Fuentes

- [Acerca de los tiles](https://developer.android.com/training/wearables/tiles)
- [Empezar con tiles](https://developer.android.com/training/wearables/tiles/get_started)
- [Notas de versión de Wear Tiles](https://developer.android.com/jetpack/androidx/releases/wear-tiles)
- [Notas de versión de ProtoLayout](https://developer.android.com/jetpack/androidx/releases/wear-protolayout)
- [Wear Widgets](https://developer.android.com/training/wearables/widgets)
- [Empezar con Wear Widgets](https://developer.android.com/training/wearables/widgets/get_started)
- [Migrar de tiles a widgets](https://developer.android.com/training/wearables/widgets/migration)
- [Proveedores de datos de complicaciones](https://developer.android.com/training/wearables/tiles/complications)
- [Notas de versión de Wear Watch Face (complicaciones)](https://developer.android.com/jetpack/androidx/releases/wear-watchface)
- [Novedades de Wear OS 7](https://android-developers.googleblog.com/2026/05/whats-new-wear-os-7.html)
