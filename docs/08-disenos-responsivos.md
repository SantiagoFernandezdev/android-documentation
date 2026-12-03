# Diseños responsivos en Jetpack Compose

> Objetivo: que tus pantallas se vean bien en un teléfono, girado, en una tablet, en un plegable y en pantalla dividida.
> Uso como ejemplo la lista de Pokémon de [05-room.md](05-room.md) y tu pantalla de pedidos.

Versiones verificadas el 18 de octubre de 2026:

| Librería | Versión |
|---|---|
| Material 3 Adaptive (`androidx.compose.material3.adaptive:adaptive`) | 1.3.0 (estable) |
| El resto (`foundation`, `material3`) | las que ya trae tu Compose BOM |

---

## 0. La regla de oro

**No preguntes "¿es una tablet?". Pregunta "¿cuánto espacio tengo?".**

Una tablet en pantalla dividida tiene el ancho de un teléfono. Un plegable abierto tiene el ancho de una tablet. Y el espacio cambia mientras la app está abierta (giras, divides pantalla, despliegas). Por eso Android usa **clases de tamaño de ventana** según el ancho disponible:

| Clase | Ancho | Ejemplo típico |
|---|---|---|
| Compacta | < 600 dp | Teléfono en vertical |
| Mediana | 600 – 839 dp | Tablet en vertical, plegable abierto |
| Expandida | 840 – 1199 dp | Tablet en horizontal |
| Grande / Extra grande | ≥ 1200 dp | Tablets grandes, escritorio |

Hay dos niveles de herramientas, y casi siempre empiezas por el primero:

1. **Componentes flexibles** (pasos 1–4): se adaptan solos, sin preguntar el tamaño. No necesitan dependencias.
2. **Cambiar la estructura** (pasos 5–6): una columna en el teléfono, dos paneles en la tablet. Ahí sí preguntas la clase de tamaño.

---

## 1. Modifiers que se adaptan

```kotlin
Row(Modifier.fillMaxWidth()) {
    Text("Ajiaco", Modifier.weight(1f))   // toma todo el espacio que sobre
    Text("$18.000")                         // solo lo que necesita
}
```

| Modifier | Qué hace | Cuándo usarlo |
|---|---|---|
| `weight(1f)` | Reparte el espacio sobrante en `Row`/`Column` | Un texto largo junto a un precio o botón |
| `fillMaxWidth(0.5f)` | La mitad del ancho del padre | Raro; mejor `weight` |
| `widthIn(max = 600.dp)` | Crece hasta 600 dp y no más | Formularios y textos en tablets |
| `aspectRatio(16f / 9f)` | Alto proporcional al ancho | Imágenes y tarjetas con foto |
| `padding(horizontal = 16.dp)` | Margen fijo | Siempre en dp, nunca en px |

**El error más común** es poner tamaños fijos grandes: `Modifier.width(380.dp)` se corta en un teléfono pequeño y se ve diminuto en una tablet.

### Contenido centrado con ancho máximo

En una tablet, un formulario a todo el ancho queda feo (líneas de 1000 dp). Lo centras y lo limitas:

```kotlin
Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
    Column(
        Modifier
            .widthIn(max = 600.dp)
            .fillMaxWidth()
            .padding(16.dp)
    ) {
        // tus campos de ajustes, por ejemplo SettingsLayout
    }
}
```

El orden importa: `widthIn(max)` primero pone el límite, y `fillMaxWidth()` después llena *hasta* ese límite.

---

## 2. Cuadrícula que decide sola cuántas columnas caben

Cambia la `LazyColumn` de Pokémon por esto:

```kotlin
LazyVerticalGrid(
    columns = GridCells.Adaptive(minSize = 160.dp),
    contentPadding = PaddingValues(16.dp),
    horizontalArrangement = Arrangement.spacedBy(12.dp),
    verticalArrangement = Arrangement.spacedBy(12.dp)
) {
    items(state.pokemones, key = { it.id }) { pokemon ->
        Card(Modifier.fillMaxWidth()) {
            Text("#${pokemon.id} ${pokemon.nombre}", Modifier.padding(16.dp))
        }
    }
}
```

- `GridCells.Adaptive(minSize = 160.dp)`: "cada celda mide al menos 160 dp; mete todas las columnas que quepan". Teléfono vertical ≈ 2 columnas, girado ≈ 4, tablet ≈ 5–6. **Sin un solo `if`.**
- `GridCells.Fixed(2)`: siempre 2 columnas. Úsalo solo si de verdad quieres eso.
- Imports: `androidx.compose.foundation.lazy.grid.*`. Ojo: `items` de grid es `androidx.compose.foundation.lazy.grid.items`, no el de `LazyColumn`.

---

## 3. Elementos que bajan de línea: `FlowRow`

Para filtros, etiquetas o botones que no caben en una fila:

```kotlin
FlowRow(
    horizontalArrangement = Arrangement.spacedBy(8.dp),
    verticalArrangement = Arrangement.spacedBy(8.dp)
) {
    listOf("Todos", "Pendientes", "Cocinando", "Listos", "Entregados").forEach { filtro ->
        FilterChip(selected = filtro == "Todos", onClick = { }, label = { Text(filtro) })
    }
}
```

Es un `Row` que, cuando se acaba el ancho, sigue en la línea de abajo. En el teléfono quedan dos líneas; en la tablet, una.

---

## 4. Un componente que se adapta a **su** espacio: `BoxWithConstraints`

A veces lo que importa no es la ventana, sino cuánto espacio le dieron a *este* componente (por ejemplo, una tarjeta dentro de un panel).

```kotlin
@Composable
fun TarjetaPlato(plato: Plato, modifier: Modifier = Modifier) {
    BoxWithConstraints(modifier) {
        if (maxWidth < 400.dp) {
            // estrecho: todo en columna
            Column {
                Text(plato.name, style = MaterialTheme.typography.titleMedium)
                Text("$${plato.price}")
                LinearProgressIndicator(progress = { plato.progreso })
            }
        } else {
            // ancho: nombre y precio en fila
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(plato.name, Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
                LinearProgressIndicator(progress = { plato.progreso }, modifier = Modifier.width(120.dp))
                Spacer(Modifier.width(16.dp))
                Text("$${plato.price}")
            }
        }
    }
}
```

- Dentro de `BoxWithConstraints` tienes `maxWidth` y `maxHeight` en dp.
- Úsalo para componentes. Para decidir la estructura de **toda la pantalla**, usa la clase de tamaño (paso 5).
- Ajusta `plato.progreso` al tipo que tengas (`LinearProgressIndicator` espera un `Float` de 0 a 1).

---

## 5. Clases de tamaño de ventana

### Dependencia

`gradle/libs.versions.toml`:

```toml
[versions]
adaptive = "1.3.0"

[libraries]
androidx-adaptive = { group = "androidx.compose.material3.adaptive", name = "adaptive", version.ref = "adaptive" }
```

`app/build.gradle.kts`:

```kotlin
implementation(libs.androidx.adaptive)
```

### Leer la clase de tamaño

```kotlin
import androidx.compose.material3.adaptive.currentWindowAdaptiveInfoV2
import androidx.window.core.layout.WindowSizeClass

@Composable
fun PedidosRoute() {
    val windowSizeClass = currentWindowAdaptiveInfoV2().windowSizeClass
    val esAncha = windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND)

    PedidosScreen(dosPaneles = esAncha)
}
```

- `WIDTH_DP_MEDIUM_LOWER_BOUND` = 600 dp, `WIDTH_DP_EXPANDED_LOWER_BOUND` = 840 dp.
- Se recalcula sola al girar, dividir pantalla o desplegar.
- **Léela una vez, arriba**, y pasa un `Boolean` (o la clase) hacia abajo. Así los composables de abajo son fáciles de previsualizar y no leen la ventana cada uno por su lado.

> Usa `currentWindowAdaptiveInfoV2()`: la versión sin `V2` está deprecada desde Material 3 Adaptive 1.3. Todo sobre las clases de tamaño (alto, ancho, grande y extra grande) está en [Clases de tamaño de ventana](14-clases-tamano-ventana.md).

---

## 6. Lista y detalle: una columna o dos paneles

El patrón responsivo más útil. En el teléfono: tocas un pedido y se abre su detalle en otra pantalla. En la tablet: lista a la izquierda, detalle a la derecha.

```kotlin
@Composable
fun PedidosScreen(
    dosPaneles: Boolean,
    platos: List<Plato>,
    onAbrirDetalle: (Int) -> Unit   // navegación en teléfono
) {
    var seleccionado by rememberSaveable { mutableStateOf<Int?>(null) }

    if (dosPaneles) {
        Row(Modifier.fillMaxSize()) {
            ListaPlatos(
                platos = platos,
                onClick = { seleccionado = it.id },
                modifier = Modifier.weight(0.4f)
            )
            VerticalDivider()
            Box(Modifier.weight(0.6f).fillMaxHeight(), contentAlignment = Alignment.Center) {
                val plato = platos.find { it.id == seleccionado }
                if (plato != null) DetallePlato(plato) else Text("Elige un plato")
            }
        }
    } else {
        ListaPlatos(
            platos = platos,
            onClick = { onAbrirDetalle(it.id) },
            modifier = Modifier.fillMaxSize()
        )
    }
}
```

- `ListaPlatos` y `DetallePlato` son **los mismos composables** en los dos casos. Solo cambia cómo se acomodan. Por eso conviene que reciban `modifier` como parámetro.
- `rememberSaveable`: el plato seleccionado sobrevive al giro de pantalla. Con `remember` se perdería.
- Material 3 tiene un componente que hace esto con animaciones y el botón atrás incluido. Lo ves paso a paso en [Diseños canónicos](15-disenos-canonicos.md). Entender esta versión manual primero te ayuda a usarlo.

### Bonus: la barra de navegación que cambia de lugar

En el teléfono, la navegación va abajo (`NavigationBar`); en la tablet, a un lado (`NavigationRail`). Con el mismo `esAncha`:

```kotlin
if (esAncha) {
    Row {
        NavigationRail { /* items */ }
        Contenido(Modifier.weight(1f))
    }
} else {
    Scaffold(bottomBar = { NavigationBar { /* items */ } }) { padding ->
        Contenido(Modifier.padding(padding))
    }
}
```

`NavigationSuiteScaffold` hace este cambio solo. Lo ves en [Navegación adaptable](16-navegacion-adaptable.md).

---

## 7. Probar en varios tamaños sin tener varios dispositivos

### Previews

```kotlin
@PreviewScreenSizes
@Composable
fun PedidosPreview() {
    TatisNelaExcerciseTheme {
        PedidosScreen(dosPaneles = false, platos = platosDePrueba, onAbrirDetalle = {})
    }
}

@Preview(name = "Tablet", device = "spec:width=1280dp,height=800dp,dpi=240")
@Composable
fun PedidosTabletPreview() {
    TatisNelaExcerciseTheme {
        PedidosScreen(dosPaneles = true, platos = platosDePrueba, onAbrirDetalle = {})
    }
}
```

`@PreviewScreenSizes` dibuja la pantalla en teléfono, plegable, tablet y escritorio de una vez. Por eso es útil pasar `dosPaneles` como parámetro: en la preview lo controlas tú.

### Emulador

En **Device Manager → Create Virtual Device**, elige **Resizable (Experimental)**. Desde la barra del emulador cambias entre teléfono, plegable y tablet con la app abierta, y ves cómo reacciona.

### Prueba rápida en tu teléfono

Gira la pantalla y abre la app en pantalla dividida. Si algo se corta o se ve vacío, ahí tienes tu siguiente arreglo.

---

## Errores comunes

- **Bloquear la orientación** (`android:screenOrientation="portrait"`) para "no tener que pensar en horizontal": desde Android 16, en pantallas grandes el sistema ignora ese bloqueo. Detalles en [Fundamentos](13-adaptables-fundamentos.md).
- **Usar `LocalConfiguration.current.screenWidthDp`** para decidir el diseño: da el tamaño de la pantalla, no el de tu ventana. Usa la clase de tamaño.
- **Tamaños fijos en dp grandes** (`width(380.dp)`, `height(600.dp)`): usa `weight`, `fillMaxWidth` o `widthIn(max = ...)`.
- **Perder el estado al girar**: lo que el usuario escribió o seleccionó va en `rememberSaveable` o en el ViewModel, no en `remember`.

---

## Ejercicios

1. **Grid de Pokémon.** Cambia la `LazyColumn` de `HttpScreen` por el `LazyVerticalGrid` del paso 2. Gira el teléfono. ¿Cuántas columnas ves en cada orientación? Prueba con `minSize = 120.dp` y `200.dp`.
2. **Ajustes centrados.** Envuelve el contenido de `SettingsLayout` con el patrón del paso 1 (`widthIn(max = 600.dp)`). Míralo en la preview de tablet antes y después.
3. **Pedidos en dos paneles.** Implementa el paso 6 con tus platos de `CocinaViewModel`. En la tablet, al tocar un plato a la izquierda, a la derecha se ve su progreso con los botones de cocinar y pausar. Pregunta: si giras la tablet a vertical (≈ 800 dp), ¿se ven dos paneles o uno? ¿Por qué?

---

## Fuentes

- [Usar clases de tamaño de ventana](https://developer.android.com/develop/ui/compose/layouts/adaptive/use-window-size-classes)
- [Notas de versión de Material 3 Adaptive](https://developer.android.com/jetpack/androidx/releases/compose-material3-adaptive) (1.3.0, 12 ago 2026)
- [Referencia del paquete `androidx.compose.material3.adaptive`](https://developer.android.com/reference/kotlin/androidx/compose/material3/adaptive/package-summary)
