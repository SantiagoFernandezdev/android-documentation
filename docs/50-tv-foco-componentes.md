# Android TV 2: el foco y los componentes de TV

> En la tele no hay dedo: hay **foco**. Siempre hay un elemento "seleccionado", y el mando lo mueve arriba, abajo, izquierda o derecha. Dominar el foco es **la** habilidad de un desarrollador de TV: dónde empieza, a dónde va con cada flecha, qué recuerda al volver y cómo se ve.
> Vemos cómo decide Compose a dónde va el foco, cómo **pedirlo**, **saber quién lo tiene**, **recordarlo** al volver a una fila (`focusRestorer`), **agrupar** y **redirigir** (`focusGroup`, `focusProperties`), **atrapar** teclas del mando, y el catálogo de componentes de `tv-material`: `Surface`, botones, tarjetas, listas, chips, pestañas y controles.
> Al final, la **fila de recetas** de TatisNela TV: tarjetas que crecen al enfocarlas, el fondo de la pantalla cambia según la receta enfocada, y la fila recuerda dónde estabas.

| Pieza | Paquete |
|---|---|
| `FocusRequester`, `focusRestorer`, `focusGroup`, `focusProperties`, `onFocusChanged` | `androidx.compose.ui.focus` |
| `onKeyEvent`, `onPreviewKeyEvent`, `Key` | `androidx.compose.ui.input.key` |
| Componentes con foco | `androidx.tv.material3` (`tv-material` 1.1.0) |

Antes, el [tema 1 de TV](49-tv-fundamentos.md).

---

## 1. Cómo se mueve el foco

![La tarjeta con foco crece y se ilumina; las flechas del mando la mueven](../assets/img/tv-foco.svg)


### 1.1 Quién puede tener foco

Solo los elementos **enfocables**:

- Todo lo que tenga `onClick` en `tv-material` (`Button`, `Card`, `Surface(onClick = …)`, `ListItem`…).
- Cualquier cosa con `Modifier.clickable { }` o `Modifier.focusable()`.

Un `Text`, una `Image` o un `Box` normales **no** reciben foco.

### 1.2 A dónde va con cada flecha

Compose busca el elemento enfocable **más cercano en esa dirección**, mirando la posición en pantalla. Por eso, en layouts ordenados (filas y columnas), funciona solo:

```
 [Ajiaco] [Sancocho] [Bandeja]      ← → se mueve en la fila
     ↓
 [Arroz]  [Natas]                   ↓ baja al más cercano de abajo
```

Problemas típicos cuando el layout **no** está alineado: al bajar, el foco salta a un elemento que el usuario no esperaba. Lo arreglamos con las herramientas de las secciones siguientes.

### 1.3 Saber si algo tiene el foco

```kotlin
var enfocado by remember { mutableStateOf(false) }

Box(
    Modifier
        .onFocusChanged { enfocado = it.isFocused }     // it.hasFocus: él o algún hijo
        .focusable()
        .background(if (enfocado) Color.White else Color.Gray)
)
```

| Propiedad | Significa |
|---|---|
| `isFocused` | **Este** elemento tiene el foco |
| `hasFocus` | Este elemento **o uno de sus hijos** lo tiene |
| `isCaptured` | Capturó el foco y no lo suelta (raro) |

> `onFocusChanged` debe ir **antes** del `focusable()`/`clickable` en la cadena de modificadores para enterarse de su foco.

Otra forma, con la `interactionSource` que ya traen los componentes:

```kotlin
val interaccion = remember { MutableInteractionSource() }
val enfocado by interaccion.collectIsFocusedAsState()

Button(onClick = { }, interactionSource = interaccion) {
    Text(if (enfocado) "¡Púlsame!" else "Botón")
}
```

---

## 2. Pedir el foco: dónde empieza

Al abrir una pantalla, **algo debe tener el foco**. Si no, el usuario pulsa una flecha y no pasa nada (o aparece en un sitio raro).

```kotlin
val primero = remember { FocusRequester() }

LaunchedEffect(Unit) { primero.requestFocus() }

Button(onClick = { }, modifier = Modifier.focusRequester(primero)) { Text("Reproducir") }
```

| Regla | Por qué |
|---|---|
| El `FocusRequester` debe estar **unido** a un elemento que ya se compuso | Si no, `requestFocus()` lanza `IllegalStateException` |
| Pídelo en un `LaunchedEffect` | Se ejecuta después de la primera composición |
| Si el elemento aparece **después** (datos que llegan de la red) | Pídelo cuando los datos estén: `LaunchedEffect(lista.isNotEmpty())` |

```kotlin
LaunchedEffect(estado.recetas.isNotEmpty()) {
    if (estado.recetas.isNotEmpty()) primero.requestFocus()
}
```

> Desde Compose 1.8 hay también `requestFocus()` sin `FocusRequester` desde un `FocusRequesterModifierNode`, pero el patrón de arriba es el más claro para empezar.

---

## 3. Recordar el foco: `focusRestorer`

Escenario: estás en la **quinta** tarjeta de una fila, bajas a otra fila y vuelves a subir. ¿Dónde aparece el foco? Sin hacer nada, en la tarjeta **más cercana** geométricamente (que puede ser la primera). Lo que el usuario espera es volver a la **quinta**.

```kotlin
LazyRow(
    modifier = Modifier.focusRestorer(),        // recuerda el último hijo enfocado
    horizontalArrangement = Arrangement.spacedBy(16.dp),
) {
    items(recetas, key = { it.id }) { receta -> RecetaCard(receta) }
}
```

Con un **fallback** (a quién dar el foco la primera vez):

```kotlin
val primeraTarjeta = remember { FocusRequester() }

LazyRow(Modifier.focusRestorer(primeraTarjeta)) {
    itemsIndexed(recetas, key = { _, r -> r.id }) { i, receta ->
        RecetaCard(
            receta,
            modifier = if (i == 0) Modifier.focusRequester(primeraTarjeta) else Modifier,
        )
    }
}
```

> **`key` en los `items` es obligatoria** para que `focusRestorer` funcione bien: así sabe qué elemento era aunque la lista cambie.

---

## 4. Agrupar y redirigir

### 4.1 `focusGroup`: tratar varias cosas como un bloque

```kotlin
Row(Modifier.focusGroup()) {
    Button(onClick = { }) { Text("Reproducir") }
    Button(onClick = { }) { Text("Tráiler") }
    Button(onClick = { }) { Text("Favorito") }
}
```

Al entrar en el grupo desde fuera, el foco va **dentro** del grupo primero, y al recorrer con las flechas Compose da prioridad a los elementos del mismo grupo. Útil cuando el layout no está perfectamente alineado.

> `focusRestorer()` ya incluye el comportamiento de `focusGroup`.

### 4.2 `focusProperties`: decidir a dónde va cada flecha

```kotlin
val botonBuscar = remember { FocusRequester() }

Card(
    onClick = { },
    modifier = Modifier.focusProperties {
        up = botonBuscar            // al pulsar ↑ desde aquí, ir a "Buscar"
        left = FocusRequester.Cancel // ← no hace nada (es la primera tarjeta)
    }
) { /* ... */ }
```

| Propiedad | Significa |
|---|---|
| `up`, `down`, `left`, `right` | A dónde va con esa flecha |
| `next`, `previous` | Con Tab / Shift+Tab (teclado) |
| `canFocus = false` | Este elemento no recibe foco (por ejemplo, desactivado temporalmente) |
| `FocusRequester.Cancel` | Esa flecha no mueve el foco |
| `FocusRequester.Default` | Comportamiento normal |

### 4.3 Controlar la entrada y salida de un bloque

`onEnter` y `onExit` se ejecutan cuando el foco **entra** o **sale** de un contenedor. Dentro puedes redirigir o cancelar:

```kotlin
Column(
    Modifier
        .focusProperties {
            onEnter = {
                // Al entrar en el menú, ir siempre a la opción seleccionada
                seleccionada.requestFocus()
            }
            onExit = {
                // No dejar salir por la izquierda (es el borde de la pantalla)
                if (requestedFocusDirection == FocusDirection.Left) cancelFocusChange()
            }
        }
        .focusGroup()
) { /* opciones del menú */ }
```

> En versiones viejas de Compose estas propiedades se llamaban `enter` y `exit`, y `cancelFocusChange()` era `cancelFocus()`. Si un tutorial no compila, es por eso.

---

## 5. Teclas del mando

### 5.1 El mando y su `Key`

| Botón | `Key` en Compose | `KEYCODE_` |
|---|---|---|
| Flechas | `Key.DirectionUp`, `DirectionDown`, `DirectionLeft`, `DirectionRight` | `DPAD_UP`… |
| OK (centro) | `Key.DirectionCenter` (y `Key.Enter`) | `DPAD_CENTER` |
| Atrás | `Key.Back` | `BACK` |
| Reproducir/pausa | `Key.MediaPlayPause` | `MEDIA_PLAY_PAUSE` |
| Adelantar / retroceder | `Key.MediaFastForward`, `MediaRewind` | `MEDIA_FAST_FORWARD`… |
| Menú / Ajustes | `Key.Menu` | `MENU` |
| Inicio | — | Lo gestiona el sistema, tu app no lo recibe |

### 5.2 Escuchar teclas

```kotlin
Modifier.onKeyEvent { evento ->
    if (evento.type != KeyEventType.KeyDown) return@onKeyEvent false
    when (evento.key) {
        Key.MediaPlayPause -> { alternarReproduccion(); true }   // true = la consumí
        Key.MediaFastForward -> { adelantar(10); true }
        else -> false                                            // false = que siga su camino
    }
}
```

| Modificador | Cuándo se ejecuta |
|---|---|
| `onPreviewKeyEvent` | **Antes** que los hijos (de fuera hacia dentro). Para interceptar |
| `onKeyEvent` | **Después** de los hijos, si ninguno la consumió |

> El elemento con el modificador (o uno de sus hijos) debe tener el **foco** para recibir teclas.

### 5.3 Atrás

Usa `BackHandler` como en el móvil:

```kotlin
BackHandler(enabled = menuAbierto) { menuAbierto = false }
```

> Regla de oro de la tele: **Atrás siempre debe funcionar** y llevar a la pantalla anterior. En la pantalla principal, Atrás sale de la app. No lo bloquees nunca para mostrar "¿Seguro que quieres salir?".

### 5.4 Pulsación larga

Los componentes de `tv-material` tienen `onLongClick`:

```kotlin
Card(onClick = { abrir(receta) }, onLongClick = { mostrarOpciones(receta) }) { /* ... */ }
```

---

## 6. Componentes de `tv-material`

Todos tienen versiones de color, forma, borde y **escala** para cada estado: normal, **enfocado**, pulsado, seleccionado y desactivado.

### 6.1 `Surface`: la base de todo

```kotlin
Surface(
    onClick = { },
    shape = ClickableSurfaceDefaults.shape(shape = RoundedCornerShape(12.dp)),
    scale = ClickableSurfaceDefaults.scale(focusedScale = 1.08f),
    border = ClickableSurfaceDefaults.border(
        focusedBorder = Border(BorderStroke(3.dp, MaterialTheme.colorScheme.primary))
    ),
    colors = ClickableSurfaceDefaults.colors(
        containerColor = MaterialTheme.colorScheme.surface,
        focusedContainerColor = MaterialTheme.colorScheme.primary,
        focusedContentColor = MaterialTheme.colorScheme.onPrimary,
    ),
    glow = ClickableSurfaceDefaults.glow(
        focusedGlow = Glow(elevationColor = MaterialTheme.colorScheme.primary, elevation = 12.dp)
    ),
) {
    Text("Hazme lo que quieras", Modifier.padding(16.dp))
}
```

| Parámetro | Qué cambia con el foco |
|---|---|
| `scale` | Tamaño (1.0 = igual, 1.1 = 10 % más grande) |
| `border` | Borde alrededor |
| `colors` | Fondo y color del contenido |
| `glow` | Brillo alrededor |
| `shape` | Forma (puede cambiar al enfocar) |

Hay tres variantes: `Surface(onClick)` (pulsable), `Surface(selected, onClick)` (seleccionable, como un chip) y `Surface(checked, onCheckedChange)` (alternable).

### 6.2 Botones

| Componente | Para |
|---|---|
| `Button` | Acción principal ("Reproducir") |
| `OutlinedButton` | Acción secundaria |
| `IconButton`, `OutlinedIconButton` | Solo icono (con `contentDescription`) |
| `WideButton` | Botón ancho con título y subtítulo (menús de ajustes) |

```kotlin
Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
    Button(onClick = onReproducir) {
        Icon(Icons.Default.PlayArrow, contentDescription = null)
        Spacer(Modifier.width(8.dp))
        Text("Reproducir")
    }
    OutlinedButton(onClick = onFavorito) { Text("Añadir a favoritos") }
}

WideButton(
    onClick = { },
    title = { Text("Calidad de vídeo") },
    subtitle = { Text("Automática") },
    icon = { Icon(Icons.Default.HighQuality, null) },
)
```

### 6.3 Tarjetas

| Componente | Aspecto |
|---|---|
| `Card` | Una superficie con foco; tú pones el contenido |
| `ClassicCard` | Imagen arriba, título y subtítulo **debajo** |
| `CompactCard` | Título y subtítulo **encima** de la imagen (degradado) |
| `WideClassicCard` | Imagen a la izquierda, textos a la derecha |
| `StandardCardContainer` / `WideCardContainer` | La imagen se enfoca y los textos van fuera |

```kotlin
ClassicCard(
    onClick = { abrir(receta) },
    image = {
        AsyncImage(
            model = receta.imagenUrl,
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.aspectRatio(16f / 9f),
        )
    },
    title = { Text(receta.titulo, maxLines = 1, overflow = TextOverflow.Ellipsis) },
    subtitle = { Text("${receta.minutos} min") },
    modifier = Modifier.width(220.dp),
)
```

> En la tele, la proporción **16:9** es la estándar para imágenes de contenido. Para pósteres de películas, 2:3.

### 6.4 Listas

```kotlin
LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    items(opciones) { op ->
        ListItem(
            selected = op == seleccionada,
            onClick = { seleccionada = op },
            headlineContent = { Text(op.titulo) },
            supportingContent = { Text(op.descripcion) },
            leadingContent = { Icon(op.icono, null) },
            trailingContent = { if (op == seleccionada) Icon(Icons.Default.Check, null) },
        )
    }
}
```

`DenseListItem` es la versión compacta.

### 6.5 Chips

```kotlin
Row(Modifier.focusRestorer(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    categorias.forEach { cat ->
        FilterChip(
            selected = cat == actual,
            onClick = { actual = cat },
        ) { Text(cat) }
    }
}
```

También hay `AssistChip`, `SuggestionChip` e `InputChip`.

### 6.6 Pestañas

```kotlin
var seleccionada by remember { mutableIntStateOf(0) }
val pestanas = listOf("Inicio", "Recetas", "Favoritos")

TabRow(selectedTabIndex = seleccionada) {
    pestanas.forEachIndexed { i, titulo ->
        Tab(
            selected = i == seleccionada,
            onFocus = { seleccionada = i },   // en TV se cambia al ENFOCAR, no al pulsar
        ) {
            Text(titulo, Modifier.padding(horizontal = 16.dp, vertical = 6.dp))
        }
    }
}
```

> En la tele, las pestañas cambian con solo **mover el foco** encima (`onFocus`). Así el usuario ve el contenido sin pulsar OK. Si prefieres que cambie al pulsar, usa `onClick`.

### 6.7 Controles

`Checkbox`, `RadioButton` y `Switch` existen en `tv-material`. En la tele, mejor ponlos **dentro** de un `ListItem` para que toda la fila sea enfocable y no solo el control diminuto:

```kotlin
ListItem(
    selected = false,
    onClick = { subtitulos = !subtitulos },
    headlineContent = { Text("Subtítulos") },
    trailingContent = { Switch(checked = subtitulos, onCheckedChange = null) },
)
```

### 6.8 Menú lateral y carrusel

`NavigationDrawer`, `ModalNavigationDrawer` y `Carousel` son las piezas grandes de una pantalla de TV. Los vemos en el [tema 3](51-tv-pantallas.md).

---

## 7. Accesibilidad en la tele

Android TV tiene **TalkBack**. Lee el elemento con foco:

- Pon `contentDescription` en todos los iconos que sean botones.
- Para tarjetas con imagen y texto, TalkBack lee los textos; si la tarjeta es solo imagen, añade `Modifier.semantics { contentDescription = receta.titulo }`.
- No dependas solo del color para mostrar el foco: la **escala** y el **borde** ayudan a quien ve mal los colores.

---

## 8. Proyecto: la fila de recetas

### 8.1 Qué vamos a hacer

- Una tarjeta de receta que crece y muestra un borde verde al enfocarla.
- Varias filas (una por categoría) con `focusRestorer`.
- Un **fondo** a pantalla completa que cambia, con un fundido, a la imagen de la receta enfocada.
- Encima de las filas, el título y la descripción de la receta enfocada.

### 8.2 La tarjeta

```kotlin
@Composable
fun RecetaCard(
    receta: Receta,
    onClick: () -> Unit,
    onEnfocada: () -> Unit,
    modifier: Modifier = Modifier,
) {
    StandardCardContainer(
        modifier = modifier
            .width(240.dp)
            .onFocusChanged { if (it.hasFocus) onEnfocada() },
        imageCard = { interaccion ->
            Card(
                onClick = onClick,
                interactionSource = interaccion,
                scale = CardDefaults.scale(focusedScale = 1.08f),
                border = CardDefaults.border(
                    focusedBorder = Border(BorderStroke(3.dp, MaterialTheme.colorScheme.primary))
                ),
            ) {
                AsyncImage(
                    model = receta.imagenUrl,
                    contentDescription = receta.titulo,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.aspectRatio(16f / 9f),
                )
            }
        },
        title = {
            Text(
                receta.titulo,
                style = MaterialTheme.typography.titleMedium,
                maxLines = 1, overflow = TextOverflow.Ellipsis,
                modifier = Modifier.padding(top = 8.dp),
            )
        },
        subtitle = { Text("${receta.minutos} min", style = MaterialTheme.typography.bodySmall) },
    )
}
```

### 8.3 Una fila

```kotlin
@Composable
fun FilaRecetas(
    titulo: String,
    recetas: List<Receta>,
    onAbrir: (Receta) -> Unit,
    onEnfocada: (Receta) -> Unit,
    modifier: Modifier = Modifier,
    primeraFocus: FocusRequester? = null,
) {
    Column(modifier) {
        Text(
            titulo,
            style = MaterialTheme.typography.headlineSmall,
            modifier = Modifier.padding(start = TvMargenes.horizontal, bottom = 12.dp),
        )
        LazyRow(
            modifier = Modifier.focusRestorer(),
            contentPadding = PaddingValues(horizontal = TvMargenes.horizontal),
            horizontalArrangement = Arrangement.spacedBy(20.dp),
        ) {
            itemsIndexed(recetas, key = { _, r -> r.id }) { i, r ->
                RecetaCard(
                    receta = r,
                    onClick = { onAbrir(r) },
                    onEnfocada = { onEnfocada(r) },
                    modifier = if (i == 0 && primeraFocus != null) Modifier.focusRequester(primeraFocus) else Modifier,
                )
            }
        }
    }
}
```

> El `contentPadding` horizontal hace que la primera tarjeta respete el margen seguro, pero las demás **sí** se deslicen hasta el borde de la pantalla al hacer scroll. Así se ve que hay más contenido.

### 8.4 El fondo que cambia

```kotlin
@Composable
fun FondoReceta(receta: Receta?) {
    Crossfade(targetState = receta?.fondoUrl, label = "fondo") { url ->
        Box(Modifier.fillMaxSize()) {
            if (url != null) {
                AsyncImage(
                    model = url, contentDescription = null,
                    contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize(),
                )
            }
            // Degradado para que el texto se lea
            Box(
                Modifier.fillMaxSize().background(
                    Brush.verticalGradient(
                        0f to Color.Black.copy(alpha = 0.2f),
                        0.5f to Color.Black.copy(alpha = 0.7f),
                        1f to MaterialTheme.colorScheme.background,
                    )
                )
            )
        }
    }
}
```

### 8.5 La pantalla

```kotlin
@Composable
fun RecetasTv(recetas: List<Receta>, onAbrir: (Receta) -> Unit) {
    var enfocada by remember { mutableStateOf(recetas.firstOrNull()) }
    val porCategoria = remember(recetas) { recetas.groupBy { it.categoria } }
    val primera = remember { FocusRequester() }

    LaunchedEffect(recetas.isNotEmpty()) { if (recetas.isNotEmpty()) primera.requestFocus() }

    Box(Modifier.fillMaxSize()) {
        FondoReceta(enfocada)

        Column(Modifier.fillMaxSize()) {
            // Cabecera con la receta enfocada
            Column(
                Modifier
                    .padding(horizontal = TvMargenes.horizontal, vertical = TvMargenes.vertical)
                    .fillMaxWidth(0.5f)
                    .height(200.dp)
            ) {
                enfocada?.let {
                    Text(it.titulo, style = MaterialTheme.typography.displaySmall)
                    Spacer(Modifier.height(8.dp))
                    Text(it.descripcion, style = MaterialTheme.typography.bodyLarge, maxLines = 3)
                }
            }

            LazyColumn(
                verticalArrangement = Arrangement.spacedBy(28.dp),
                contentPadding = PaddingValues(bottom = 48.dp),
            ) {
                porCategoria.entries.forEachIndexed { i, (categoria, lista) ->
                    item(key = categoria) {
                        FilaRecetas(
                            titulo = categoria,
                            recetas = lista,
                            onAbrir = onAbrir,
                            onEnfocada = { enfocada = it },
                            primeraFocus = if (i == 0) primera else null,
                        )
                    }
                }
            }
        }
    }
}
```

Úsala en `TvApp()` con `RecetasTv(RecetasDemo.todas, onAbrir = { })`.

### 8.6 Probarlo

1. Al abrir, el foco está en la primera receta y el fondo es su imagen.
2. Muévete a la derecha: el fondo y la cabecera cambian con un fundido.
3. Ve a la tercera receta de "Sopas", baja a "Platos fuertes" y vuelve a subir: el foco vuelve a la **tercera**, no a la primera.
4. Pulsa Atrás: sales de la app (todavía no hay otras pantallas).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Saber si tiene foco | `Modifier.onFocusChanged { it.isFocused }` o `collectIsFocusedAsState()` |
| Elegir el foco inicial | `FocusRequester` + `LaunchedEffect { requestFocus() }` |
| Que una fila recuerde el último | `Modifier.focusRestorer()` + `key` en los items |
| Tratar un bloque como grupo | `Modifier.focusGroup()` |
| Forzar a dónde va una flecha | `focusProperties { up = otro }` |
| Bloquear una dirección | `focusProperties { left = FocusRequester.Cancel }` |
| Redirigir al entrar o salir | `focusProperties { onEnter = { }; onExit = { cancelFocusChange() } }` |
| Teclas del mando | `onKeyEvent` / `onPreviewKeyEvent` con `Key.*` |
| Atrás | `BackHandler` |
| Superficie personalizada | `Surface(onClick)` con `ClickableSurfaceDefaults` |
| Tarjeta de contenido | `ClassicCard`, `CompactCard`, `StandardCardContainer` |
| Pestañas que cambian al enfocar | `Tab(onFocus = { })` |

---

## Errores comunes

- **`FocusRequester is not initialized`**: llamaste a `requestFocus()` antes de que el elemento existiera. Hazlo en `LaunchedEffect`, y si depende de datos, cuando lleguen.
- **El foco "se pierde" (nada resaltado)**: el elemento enfocado desapareció (por ejemplo, al recargar la lista). Usa `key` estables y vuelve a pedir el foco.
- **Al volver a una fila, el foco va a la primera**: falta `focusRestorer()` o los `items` no tienen `key`.
- **Al bajar, el foco salta a un sitio raro**: el layout no está alineado. Usa `focusGroup` o `focusProperties { down = ... }`.
- **`onFocusChanged` nunca se llama**: está **después** del `focusable()`/componente en la cadena, o lo pusiste en un elemento que no puede tener foco.
- **Las teclas no llegan**: el elemento con `onKeyEvent` (o un hijo) no tiene el foco.
- **Atrás no hace nada**: un `BackHandler` con `enabled = true` siempre. Actívalo solo cuando tenga sentido.
- **Se usa `enter`/`exit` y no compila**: ahora son `onEnter`/`onExit` con `cancelFocusChange()`.
- **El control (`Switch`, `Checkbox`) es difícil de enfocar**: ponlo dentro de un `ListItem`.

---

## Ejercicios

1. **Tarjeta favorita.** Añade `onLongClick` a `RecetaCard` que marque la receta como favorita y muestre un corazón en la esquina.
2. **Chips de categorías.** Encima de las filas, añade `FilterChip` por categoría que, al enfocarlos, hagan scroll a esa fila (`LazyListState.animateScrollToItem`).
3. **Menú rápido.** Haz que la tecla `Menu` del mando abra un diálogo de ajustes rápidos.
4. **Bordes.** Haz que en la última tarjeta de cada fila la flecha derecha no haga nada (`FocusRequester.Cancel`).
5. **TalkBack.** Activa TalkBack en el emulador de TV y recorre la pantalla. Corrige lo que no se lea bien.

---

## Fuentes

- [Foco en Compose](https://developer.android.com/develop/ui/compose/touch-input/focus)
- [Cambiar el recorrido del foco](https://developer.android.com/develop/ui/compose/touch-input/focus/change-focus-traversal-order)
- [Reaccionar al foco](https://developer.android.com/develop/ui/compose/touch-input/focus/react-to-focus)
- [Eventos de teclado en Compose](https://developer.android.com/develop/ui/compose/touch-input/keyboard-input/commands)
- [Usar Jetpack Compose en Android TV](https://developer.android.com/training/tv/playback/compose)
- [Referencia de `androidx.tv.material3`](https://developer.android.com/reference/kotlin/androidx/tv/material3/package-summary)
- [Diseño para TV: componentes](https://developer.android.com/design/ui/tv/guides/components)
- [Navegación con D-pad en TV](https://developer.android.com/training/tv/get-started/navigation)
