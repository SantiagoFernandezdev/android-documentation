# Animaciones en Compose: entrar, salir y cambiar

> Compose trae animaciones listas para usar: con una línea un plato **aparece** deslizándose, **desaparece** desvaneciéndose o su barra de progreso **avanza suave**.
> Ejemplo: la app de cocina (`Plato`, `CocinaViewModel`, `CocinaUiState`).
> No necesitas ninguna dependencia nueva: todo está en `androidx.compose.animation`, que ya viene con Compose.

¿Cuál uso? Esta tabla es el mapa de todo el tema:

| Quiero… | Usa | Punto |
|---|---|---|
| Que algo **aparezca o desaparezca** | `AnimatedVisibility` | 1 |
| Que los elementos de una **lista** entren, salgan o se reordenen | `Modifier.animateItem()` | 3 |
| **Cambiar** un contenido por otro (texto, pantalla, icono) | `AnimatedContent` / `Crossfade` | 4 |
| Que **un valor** cambie suave (progreso, color, tamaño) | `animate*AsState` | 5 |
| Que un bloque **crezca o encoja** suave | `Modifier.animateContentSize()` | 6 |
| Algo que se **repite** sin parar (latido, parpadeo) | `rememberInfiniteTransition` | 7 |
| Una animación que **lanzo yo** (sacudir un botón) | `Animatable` | 8 |

---

## 1. Entrada y salida: `AnimatedVisibility`

Es como un `if`, pero animado. Cuando `visible` pasa de `false` a `true`, el contenido **entra**; al revés, **sale**.

```kotlin
@Composable
fun BotonBandejaLista(bandejaLista: Boolean, onEntregar: () -> Unit) {
    AnimatedVisibility(visible = bandejaLista) {
        Button(onClick = onEntregar, modifier = Modifier.fillMaxWidth()) {
            Text("¡Bandeja lista! Entregar")
        }
    }
}
```

Sin decir nada más, entra con **aparecer + crecer** y sale con **desvanecer + encoger**. Compara con un `if (bandejaLista) { Button(...) }`: ahí el botón aparece de golpe.

### Elegir cómo entra y cómo sale

```kotlin
AnimatedVisibility(
    visible = bandejaLista,
    enter = slideInVertically { alto -> alto } + fadeIn(),      // sube desde abajo
    exit = slideOutVertically { alto -> alto } + fadeOut(),     // baja y se va
) {
    Button(onClick = onEntregar) { Text("¡Bandeja lista! Entregar") }
}
```

- Las animaciones se **suman** con `+`: `slideInVertically() + fadeIn()` = sube y aparece a la vez.
- `{ alto -> alto }` dice desde dónde empieza: `alto` = desde abajo (su propia altura), `-alto` = desde arriba. Para la mitad: `{ it / 2 }`.

### Todas las entradas y salidas

| Entrada (`enter`) | Salida (`exit`) | Efecto |
|---|---|---|
| `fadeIn()` | `fadeOut()` | Aparece / desaparece (transparencia) |
| `slideInVertically { }` | `slideOutVertically { }` | Se desliza arriba o abajo |
| `slideInHorizontally { }` | `slideOutHorizontally { }` | Se desliza a los lados |
| `scaleIn()` | `scaleOut()` | Crece / encoge desde el centro (zoom) |
| `expandVertically()` | `shrinkVertically()` | Se despliega como una persiana (empuja lo de abajo) |
| `expandHorizontally()` | `shrinkHorizontally()` | Igual, a lo ancho |
| `expandIn()` | `shrinkOut()` | Se despliega desde una esquina |

Diferencia clave: `slideIn` **mueve** el contenido, pero el espacio ya está reservado. `expandVertically` hace **crecer el espacio**, así que lo de abajo se aparta suave. En listas y tarjetas casi siempre quieres `expandVertically` + `fadeIn`.

### Ejemplo: la descripción del plato se despliega

```kotlin
@Composable
fun PlatoCard(plato: Plato) {
    var verDescripcion by rememberSaveable { mutableStateOf(false) }

    Card(onClick = { verDescripcion = !verDescripcion }) {
        Column(Modifier.padding(16.dp)) {
            Text(plato.name, style = MaterialTheme.typography.titleMedium)

            AnimatedVisibility(
                visible = verDescripcion,
                enter = expandVertically() + fadeIn(),
                exit = shrinkVertically() + fadeOut(),
            ) {
                Text(
                    plato.description,
                    style = MaterialTheme.typography.bodyMedium,
                    modifier = Modifier.padding(top = 8.dp),
                )
            }
        }
    }
}
```

### Animar al aparecer la pantalla por primera vez

`AnimatedVisibility(visible = true)` **no** anima al abrir la pantalla, porque ya empieza en `true` y no hay cambio. Para que entre animado desde el principio usa `MutableTransitionState`:

```kotlin
val estado = remember { MutableTransitionState(false).apply { targetState = true } }

AnimatedVisibility(
    visibleState = estado,
    enter = slideInVertically { it / 2 } + fadeIn(),
) {
    Text("Pedidos de hoy", style = MaterialTheme.typography.headlineSmall)
}
```

Empieza en `false` y enseguida se le pide `true`: eso es un cambio, así que anima.

### Animar cada hijo distinto

Dentro de `AnimatedVisibility` puedes darle a cada hijo su propia animación con `Modifier.animateEnterExit`:

```kotlin
AnimatedVisibility(visible = bandejaLista, enter = fadeIn(), exit = fadeOut()) {
    // El fondo solo aparece; la tarjeta además sube
    Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.4f))) {
        Card(
            Modifier
                .align(Alignment.BottomCenter)
                .animateEnterExit(
                    enter = slideInVertically { it },
                    exit = slideOutVertically { it },
                )
        ) {
            Text("Bandeja lista", Modifier.padding(24.dp))
        }
    }
}
```

---

## 2. Velocidad y forma: las *specs*

Casi todas las funciones aceptan un `animationSpec` que dice **cuánto dura** y **cómo acelera**.

```kotlin
fadeIn(animationSpec = tween(durationMillis = 500))
slideInVertically(animationSpec = spring(dampingRatio = Spring.DampingRatioMediumBouncy)) { it }
```

| Spec | Qué hace | Cuándo |
|---|---|---|
| `tween(300)` | Dura exactamente 300 ms, con aceleración suave | Aparecer y desaparecer, colores |
| `tween(300, easing = LinearEasing)` | Velocidad constante | Barras de progreso |
| `tween(300, delayMillis = 100)` | Espera 100 ms antes de empezar | Escalonar varios elementos |
| `spring()` | Física de muelle: no tiene duración fija y se siente natural | Por defecto en casi todo; movimientos |
| `spring(dampingRatio = Spring.DampingRatioMediumBouncy)` | Muelle con rebote | Algo "divertido": un plato que llega |
| `spring(stiffness = Spring.StiffnessLow)` | Muelle más lento | Movimientos suaves y largos |
| `keyframes { }` | Tú marcas valores en momentos concretos | Animaciones a medida |

Regla práctica: si no sabes cuál elegir, **no pongas nada** (Compose usa `spring`, que casi siempre queda bien). Para fades y colores, `tween(300)`.

### Escalonar: platos que entran uno detrás de otro

```kotlin
listPedidos.forEachIndexed { i, plato ->
    val estado = remember { MutableTransitionState(false).apply { targetState = true } }
    AnimatedVisibility(
        visibleState = estado,
        enter = fadeIn(tween(300, delayMillis = i * 80)) +
                slideInVertically(tween(300, delayMillis = i * 80)) { it / 3 },
    ) {
        PlatoCard(plato)
    }
}
```

Cada plato espera 80 ms más que el anterior: entran "en cascada".

---

## 3. Listas: `Modifier.animateItem()`

En una `LazyColumn` no envuelvas cada elemento en `AnimatedVisibility`. Usa `animateItem()` y Compose anima solo cuando un elemento **se añade**, **se quita** o **cambia de posición**.

```kotlin
@Composable
fun ListaPedidos(platos: List<Plato>, onCancelar: (Int) -> Unit) {
    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        items(
            items = platos,
            key = { it.id },        // ¡obligatorio para que sepa quién es quién!
        ) { plato ->
            PlatoFila(
                plato = plato,
                onCancelar = { onCancelar(plato.id) },
                modifier = Modifier.animateItem(),
            )
        }
    }
}
```

- **Sin `key` no funciona bien**: Compose no sabe que el plato 2 sigue siendo el plato 2 cuando cambia de posición.
- El `modifier` se lo pasas al composable del elemento, y este lo pone en su contenedor de fuera (como siempre hacemos con `modifier`).
- Si ordenas la lista (por ejemplo, los terminados al final), los platos **se deslizan** a su nuevo sitio.

Para cambiar cómo entra, sale o se mueve:

```kotlin
Modifier.animateItem(
    fadeInSpec = tween(250),
    placementSpec = spring(stiffness = Spring.StiffnessMediumLow),
    fadeOutSpec = tween(150),
)
```

Pon `null` en uno de ellos para desactivarlo (por ejemplo, `fadeOutSpec = null`).

---

## 4. Cambiar un contenido por otro: `AnimatedContent`

Cuando lo que se muestra **cambia según un valor** (estado del pedido, número, pantalla), `AnimatedContent` saca lo viejo y mete lo nuevo animado.

```kotlin
@Composable
fun EtiquetaEstado(estado: StatusPedido) {
    AnimatedContent(targetState = estado, label = "estado") { e ->
        when (e) {
            StatusPedido.CREADO -> AssistChip(onClick = {}, label = { Text("Creado") })
            StatusPedido.PREPARANDO -> AssistChip(onClick = {}, label = { Text("Preparando…") })
            StatusPedido.TERMINADO -> AssistChip(onClick = {}, label = { Text("Listo ✓") })
            StatusPedido.CANCELADO -> AssistChip(onClick = {}, label = { Text("Cancelado") })
        }
    }
}
```

Muy importante: usa **el parámetro de la lambda** (`e`), no `estado`. Si usas `estado`, el contenido viejo se dibujaría con el valor nuevo mientras sale.

### Elegir la animación: `transitionSpec`

Un contador de platos que **sube** cuando aumenta y **baja** cuando disminuye:

```kotlin
@Composable
fun ContadorPlatos(cantidad: Int) {
    AnimatedContent(
        targetState = cantidad,
        transitionSpec = {
            if (targetState > initialState) {
                // aumenta: el nuevo entra desde abajo y el viejo se va por arriba
                (slideInVertically { it } + fadeIn()) togetherWith (slideOutVertically { -it } + fadeOut())
            } else {
                // disminuye: al revés
                (slideInVertically { -it } + fadeIn()) togetherWith (slideOutVertically { it } + fadeOut())
            }.using(SizeTransform(clip = false))
        },
        label = "contador",
    ) { n ->
        Text("$n platos", style = MaterialTheme.typography.titleLarge)
    }
}
```

- `entrada togetherWith salida`: las dos ocurren a la vez.
- `targetState` es el valor nuevo e `initialState` el viejo. Así decides la dirección.
- `SizeTransform(clip = false)` anima el cambio de tamaño y deja que el texto se vea al salir del recuadro.

### Cargando → contenido → error

```kotlin
AnimatedContent(targetState = uiState, label = "pantalla") { estado ->
    when (estado) {
        is UiState.Cargando -> CircularProgressIndicator()
        is UiState.Exito -> ListaPedidos(estado.platos, onCancelar)
        is UiState.Error -> Text(estado.mensaje)
    }
}
```

Por defecto hace un **fundido** entre uno y otro. Es el uso más común de todos.

Ojo: aquí `targetState = uiState` anima **cada vez que cambia algo** del estado (también al avanzar el progreso). Si solo quieres animar cuando cambia el **tipo**, usa `contentKey`:

```kotlin
AnimatedContent(
    targetState = uiState,
    contentKey = { it::class },   // solo anima cuando pasa de Cargando a Exito, etc.
    label = "pantalla",
) { estado -> /* ... */ }
```

### `Crossfade`: la versión simple

Si solo quieres un fundido, sin elegir nada más:

```kotlin
Crossfade(targetState = plato.listo, label = "icono") { listo ->
    Icon(
        if (listo) Icons.Default.CheckCircle else Icons.Default.Restaurant,
        contentDescription = null,
    )
}
```

---

## 5. Un valor que cambia suave: `animate*AsState`

Es la animación más usada. Tú cambias el valor de golpe y Compose **lo recorre suave** hasta el nuevo.

### La barra de progreso del plato

En tu app, `progreso` sube de 2 en 2 cada 100 ms y la barra va a saltitos. Así queda fluida:

```kotlin
@Composable
fun ProgresoPlato(plato: Plato) {
    val progresoAnimado by animateFloatAsState(
        targetValue = plato.factor,                     // 0f..1f
        animationSpec = tween(durationMillis = 100, easing = LinearEasing),
        label = "progreso",
    )

    LinearProgressIndicator(
        progress = { progresoAnimado },
        modifier = Modifier.fillMaxWidth(),
    )
}
```

- `progress = { }` recibe una **lambda**: así solo se redibuja la barra, no toda la tarjeta.
- La duración (100 ms) coincide con el `delay(100)` del ViewModel, así que cada paso llega justo cuando empieza el siguiente.

### Color según el estado

```kotlin
val colorFondo by animateColorAsState(
    targetValue = when {
        plato.listo -> MaterialTheme.colorScheme.primaryContainer
        plato.cocinando -> MaterialTheme.colorScheme.tertiaryContainer
        else -> MaterialTheme.colorScheme.surfaceContainer
    },
    animationSpec = tween(400),
    label = "colorPlato",
)

Card(colors = CardDefaults.cardColors(containerColor = colorFondo)) { /* ... */ }
```

### Tamaño, giro y transparencia

```kotlin
// Al tocar "favorito", el corazón crece un poco con rebote
val escala by animateFloatAsState(
    targetValue = if (favorito) 1.2f else 1f,
    animationSpec = spring(dampingRatio = Spring.DampingRatioHighBouncy),
    label = "escala",
)
Icon(Icons.Default.Favorite, null, Modifier.graphicsLayer { scaleX = escala; scaleY = escala })

// La flecha de "ver más" gira 180°
val giro by animateFloatAsState(if (abierto) 180f else 0f, label = "giro")
Icon(Icons.Default.ExpandMore, null, Modifier.rotate(giro))

// Un plato cancelado se ve medio transparente
val alfa by animateFloatAsState(if (cancelado) 0.4f else 1f, label = "alfa")
Row(Modifier.alpha(alfa)) { /* ... */ }

// Margen que cambia
val margen by animateDpAsState(if (seleccionado) 24.dp else 8.dp, label = "margen")
```

| Función | Tipo |
|---|---|
| `animateFloatAsState` | `Float` (progreso, escala, giro, alfa) |
| `animateDpAsState` | `Dp` (márgenes, tamaños, esquinas) |
| `animateColorAsState` | `Color` |
| `animateIntAsState` | `Int` (un número que "cuenta") |
| `animateOffsetAsState` | `Offset` (posición) |
| `animateIntOffsetAsState` | `IntOffset` (para `Modifier.offset { }`) |

### El precio que "cuenta" hasta el total

```kotlin
val total by animateIntAsState(
    targetValue = platos.sumOf { it.price }.toInt(),
    animationSpec = tween(600),
    label = "total",
)
Text("Total: $ $total")
```

Al añadir un plato, el total va subiendo número a número hasta el nuevo valor.

---

## 6. Crecer y encoger suave: `animateContentSize`

Si un `Text` o un `Column` cambia de tamaño (más líneas, más hijos), añade un modifier y el cambio es suave:

```kotlin
var expandido by remember { mutableStateOf(false) }

Text(
    text = plato.description,
    maxLines = if (expandido) Int.MAX_VALUE else 2,
    overflow = TextOverflow.Ellipsis,
    modifier = Modifier
        .animateContentSize()          // ← ponlo ANTES de padding o size
        .clickable { expandido = !expandido },
)
```

Diferencia con `AnimatedVisibility`: `animateContentSize` anima el **tamaño** de algo que ya está. `AnimatedVisibility` hace **entrar o salir** algo que no estaba.

El orden importa: `animateContentSize()` va antes de `padding`/`size` para que mida bien.

---

## 7. Repetir sin parar: `rememberInfiniteTransition`

Para un indicador de "cocinando…" que late mientras el plato está en el fuego:

```kotlin
@Composable
fun IndicadorCocinando() {
    val infinita = rememberInfiniteTransition(label = "cocinando")
    val alfa by infinita.animateFloat(
        initialValue = 0.3f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(600),
            repeatMode = RepeatMode.Reverse,   // va y vuelve
        ),
        label = "latido",
    )

    Row(verticalAlignment = Alignment.CenterVertically) {
        Icon(Icons.Default.LocalFireDepartment, null, Modifier.alpha(alfa))
        Spacer(Modifier.width(4.dp))
        Text("Cocinando…")
    }
}

// Uso: solo existe mientras cocina, así que solo late mientras cocina
if (plato.cocinando) IndicadorCocinando()
```

`RepeatMode.Restart` vuelve a empezar desde el principio; `Reverse` va y vuelve (mejor para latidos).

---

## 8. Animaciones que lanzas tú: `Animatable`

Las anteriores reaccionan a un **estado**. A veces quieres disparar una animación **por un evento**, por ejemplo **sacudir** el botón si intentas cocinar un plato cancelado. Para eso existe `Animatable`, que se anima dentro de una corrutina.

```kotlin
@Composable
fun BotonCocinar(cancelado: Boolean, onCocinar: () -> Unit) {
    val desplazamiento = remember { Animatable(0f) }
    val scope = rememberCoroutineScope()

    Button(
        onClick = {
            if (cancelado) {
                scope.launch {
                    // izquierda, derecha, izquierda… y al centro
                    for (x in listOf(-20f, 20f, -12f, 12f, -6f, 0f)) {
                        desplazamiento.animateTo(x, tween(50))
                    }
                }
            } else {
                onCocinar()
            }
        },
        modifier = Modifier.offset { IntOffset(desplazamiento.value.roundToInt(), 0) },
    ) { Text("Cocinar") }
}
```

- `animateTo` es `suspend`: espera a que termine cada paso. Por eso los pasos van en orden.
- Necesita una corrutina: `rememberCoroutineScope()` en un `onClick`, o `LaunchedEffect` si reacciona a un cambio. Lo vemos a fondo en [Corrutinas](20-corrutinas.md).
- `snapTo(valor)` salta sin animar (para reiniciar).

---

## 9. Animar entre pantallas (Navigation 3)

`NavDisplay` ya hace un fundido entre pantallas. Para cambiarlo:

```kotlin
NavDisplay(
    backStack = backStack,
    onBack = { backStack.removeLastOrNull() },
    // Ir hacia delante: la nueva entra por la derecha
    transitionSpec = {
        slideInHorizontally { it } togetherWith slideOutHorizontally { -it / 3 }
    },
    // Volver: la anterior entra por la izquierda
    popTransitionSpec = {
        slideInHorizontally { -it / 3 } togetherWith slideOutHorizontally { it }
    },
    entryProvider = entryProvider { /* ... */ },
)
```

Es la misma idea `entrada togetherWith salida` de `AnimatedContent`. También existe `predictivePopTransitionSpec` para el gesto de atrás predictivo. Ver [Navegación](07-navegacion.md).

**Siguiente nivel:** las *transiciones de elemento compartido* (`SharedTransitionLayout` + `Modifier.sharedElement`) hacen que la foto de un plato "vuele" de la lista al detalle. Son más avanzadas; empieza por dominar lo de este tema.

---

## 10. Reglas para que se vea bien

| Haz | No hagas |
|---|---|
| Duraciones cortas: 150–400 ms | Animaciones de 1 segundo o más para cosas comunes |
| Una animación con sentido (el plato listo cambia de color) | Animar todo a la vez |
| `key = { it.id }` en listas animadas | Usar `animateItem()` sin `key` |
| `label = "..."` en cada animación | Dejarlas sin nombre (el inspector de Android Studio las muestra por su label) |
| Lambdas en `progress = { }` y `graphicsLayer { }` | Leer valores animados en el cuerpo del composable si puedes evitarlo |
| Probar con *Escala de animación* a 5x en Opciones de desarrollador | Probar solo a velocidad normal (no ves los fallos) |

**Accesibilidad:** algunas personas desactivan las animaciones en *Ajustes → Accesibilidad → Quitar animaciones*. Las animaciones de Compose se vuelven instantáneas solas, así que nunca escondas información **solo** dentro de una animación.

**Ver las animaciones despacio:** en Android Studio, en la Preview, el botón *Start Animation Preview* deja mover cada animación fotograma a fotograma (por eso sirve el `label`).

---

## Errores comunes

- **Usar el valor de fuera en `AnimatedContent`** en vez del parámetro de la lambda: el contenido que sale se ve con datos nuevos.
- **`AnimatedVisibility(visible = true)` y esperar que anime al abrir**: no hay cambio. Usa `MutableTransitionState`.
- **Listas sin `key`**: los elementos se animan "cambiados" o no se animan.
- **Meter `AnimatedVisibility` dentro de `LazyColumn` para quitar elementos**: el elemento sigue ocupando su sitio. Quítalo de la lista y usa `animateItem()`.
- **`animateContentSize()` después de `padding`**: mide mal y salta.
- **Cambiar `progreso` con `var` dentro del objeto** en vez de `copy`: el estado no cambia y no hay nada que animar. Ver [Estado del ViewModel a la pantalla](10-estado-en-compose.md).

---

## Ejercicios

1. **Entrada y salida.** Haz que el botón "¡Bandeja lista!" entre deslizándose desde abajo cuando `bandejaLista` sea `true`.
2. **Progreso fluido.** Cambia la barra de cada plato por la versión con `animateFloatAsState`. Compara con la de antes.
3. **Color.** La tarjeta cambia a `primaryContainer` cuando el plato está listo, con `animateColorAsState`.
4. **Lista.** Añade un botón "Cancelar" que quite el plato de la lista con `animateItem()`. ¿Qué pasa si quitas el `key`?
5. **Estado.** Muestra el `StatusPedido` con `AnimatedContent`, y que "Listo ✓" entre con rebote (`spring`).
6. **Reto.** Haz el indicador "Cocinando…" que late y sacude el botón de un plato cancelado.

---

## Fuentes

- [Animaciones en Compose (inicio)](https://developer.android.com/develop/ui/compose/animation/introduction)
- [Elegir una API de animación](https://developer.android.com/develop/ui/compose/animation/choose-api)
- [Animaciones de valores (`animate*AsState`)](https://developer.android.com/develop/ui/compose/animation/value-based)
- [Animaciones de composables (`AnimatedVisibility`, `AnimatedContent`)](https://developer.android.com/develop/ui/compose/animation/composables-modifiers)
- [Animar elementos de listas](https://developer.android.com/develop/ui/compose/lists#item-animations)
- [Personalizar animaciones (specs)](https://developer.android.com/develop/ui/compose/animation/customize)
- [Transiciones de elemento compartido](https://developer.android.com/develop/ui/compose/animation/shared-elements)
