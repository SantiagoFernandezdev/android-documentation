# Wear OS 2: componentes, navegación y modo ambiente

> En el reloj cada toque cuenta. Material 3 para Wear OS trae componentes pensados para **pantallas redondas** y **un dedo**: botones que abrazan el borde, tarjetas, interruptores de fila completa, selectores que se giran con la corona, diálogos de confirmación con animación. En este tema los recorremos, vemos cómo **navegar** entre pantallas con **Navigation 3** y el gesto de **deslizar para volver**, cómo **escribir** en el reloj (voz, teclado, respuestas rápidas) y cómo comportarse en **modo ambiente** (pantalla atenuada siempre encendida).
> Al final, **TatisNela Reloj con detalle**: lista de pedidos → detalle → "Marcar listo" con confirmación, nota por voz, selector de mesa con la corona y un temporizador que sigue visible en modo ambiente.

| Pieza | Dependencia | Versión |
|---|---|---|
| Componentes | `androidx.wear.compose:compose-material3` | 1.7.2 |
| Navigation 3 para Wear | `androidx.wear.compose:compose-navigation3` | 1.7.2 |
| Navigation 3 | `androidx.navigation3:navigation3-runtime` y `-ui` | La de tu proyecto |
| Entrada de texto | `androidx.wear:wear-input` | 1.2.0 |
| Modo ambiente | `androidx.wear:wear` | 1.3.0 |

Antes, el [tema 1 de Wear OS](54-wear-fundamentos.md).

---

## 1. Botones

| Componente | Cuándo |
|---|---|
| `Button` | Acción principal en una lista. Ocupa el ancho y puede llevar icono, etiqueta y texto secundario |
| `FilledTonalButton`, `OutlinedButton`, `ChildButton` | Acciones secundarias, de menos a más discretas |
| `CompactButton` | Botón pequeño (por ejemplo, "Ver más" al final de una lista) |
| `EdgeButton` | **La** acción principal de la pantalla, pegada al borde inferior (va en `ScreenScaffold`) |
| `IconButton`, `TextButton` | Botones redondos solo con icono o texto corto |
| `ButtonGroup` | 2 o 3 botones redondos en fila que se deforman al pulsar |

```kotlin
Button(
    onClick = { },
    icon = { Icon(Icons.Default.Restaurant, contentDescription = null) },
    label = { Text("Marcar en cocina") },
    secondaryLabel = { Text("Mesa 5") },
    modifier = Modifier.fillMaxWidth(),
)

FilledTonalButton(onClick = { }, label = { Text("Llamar al mesero") }, modifier = Modifier.fillMaxWidth())

Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    IconButton(onClick = { }) { Icon(Icons.Default.Close, "Cancelar") }
    IconButton(onClick = { }) { Icon(Icons.Default.Check, "Confirmar") }
}
```

> El **área táctil mínima** en el reloj es de **48 dp**. Los componentes ya la respetan; si haces uno propio, no lo hagas más pequeño.

---

## 2. Tarjetas y listas

| Componente | Aspecto |
|---|---|
| `Card` | Contenido libre |
| `TitleCard` | Título, hora opcional y contenido |
| `AppCard` | Icono y nombre de la app, hora, título y contenido (como una notificación) |
| `OutlinedCard` | Con borde, sin fondo |
| `ListHeader` | Título de la pantalla o sección |
| `ListSubHeader` | Subtítulo de sección dentro de la lista |

```kotlin
AppCard(
    onClick = { },
    appName = { Text("Cocina") },
    appImage = { Icon(Icons.Default.SoupKitchen, null) },
    time = { Text("hace 3 min") },
    title = { Text("Mesa 5") },
) {
    Text("2 Ajiaco, 1 Limonada")
}
```

Recuerda aplicar la transformación de `TransformingLazyColumn` a cada elemento (`transformedHeight` + `SurfaceTransformation`), como en el [tema 1](54-wear-fundamentos.md).

---

## 3. Selecciones

En el reloj, los controles ocupan **toda la fila**: es más fácil acertar con el dedo.

| Componente | Equivale a |
|---|---|
| `SwitchButton` | Una fila con interruptor |
| `CheckboxButton` | Una fila con casilla |
| `RadioButton` | Una fila con botón de opción |
| `SplitSwitchButton` | Fila donde el texto abre algo y el interruptor cambia el valor |

```kotlin
var avisos by rememberSaveable { mutableStateOf(true) }

SwitchButton(
    checked = avisos,
    onCheckedChange = { avisos = it },
    label = { Text("Avisos de pedidos") },
    secondaryLabel = { Text(if (avisos) "Activados" else "Desactivados") },
    modifier = Modifier.fillMaxWidth(),
)
```

---

## 4. Elegir números y valores

### 4.1 `Picker`: girar con la corona

```kotlin
val estado = rememberPickerState(initialNumberOfOptions = 30, initiallySelectedIndex = 4)

Picker(
    state = estado,
    contentDescription = { "Mesa ${estado.selectedOptionIndex + 1}" },
    modifier = Modifier.size(100.dp, 120.dp),
) { i ->
    Text("${i + 1}", style = MaterialTheme.typography.displayMedium)
}
```

El `Picker` responde al dedo **y** a la corona. Para hora y fecha hay `TimePicker` y `DatePicker` listos.

### 4.2 `Stepper`: más y menos

```kotlin
var personas by remember { mutableIntStateOf(2) }

Stepper(
    value = personas,
    onValueChange = { personas = it },
    valueProgression = 1..12,
    decreaseIcon = { Icon(Icons.Default.Remove, "Menos") },
    increaseIcon = { Icon(Icons.Default.Add, "Más") },
) {
    Text("$personas personas")
}
```

`Slider` funciona parecido para valores continuos (volumen, brillo).

### 4.3 Progreso

```kotlin
CircularProgressIndicator(progress = { 0.6f })               // alrededor de la pantalla o de un elemento
LinearProgressIndicator(progress = { 0.6f })
SegmentedCircularProgressIndicator(segmentCount = 5, progress = { 0.6f })   // por pasos
```

> Un `CircularProgressIndicator` a pantalla completa, **siguiendo el borde**, es muy de reloj: úsalo para temporizadores.

---

## 5. Diálogos y confirmaciones

### 5.1 Preguntar

```kotlin
var mostrar by remember { mutableStateOf(false) }

AlertDialog(
    visible = mostrar,
    onDismissRequest = { mostrar = false },
    icon = { Icon(Icons.Default.Delete, null) },
    title = { Text("¿Anular el pedido?") },
    text = { Text("Mesa 5") },
    confirmButton = { AlertDialogDefaults.ConfirmButton(onClick = { anular(); mostrar = false }) },
    dismissButton = { AlertDialogDefaults.DismissButton(onClick = { mostrar = false }) },
)
```

### 5.2 Confirmar que algo salió bien

Una animación breve que se cierra sola:

```kotlin
var hecho by remember { mutableStateOf(false) }

ConfirmationDialog(
    visible = hecho,
    onDismissRequest = { hecho = false },
    curvedText = { confirmationDialogCurvedText("Marcado como listo") },
) {
    Icon(Icons.Default.Check, contentDescription = null)
}
```

También hay variantes listas: `SuccessConfirmationDialog`, `FailureConfirmationDialog` y `OpenOnPhoneDialog` ("Continúa en el teléfono").

### 5.3 Vibración

Acompaña las confirmaciones con un toque de vibración:

```kotlin
val haptics = LocalHapticFeedback.current
haptics.performHapticFeedback(HapticFeedbackType.Confirm)
```

---

## 6. Escribir en el reloj

Escribir en una pantalla de 4 cm es incómodo. Ofrece, por este orden:

1. **Respuestas rápidas** (botones con textos frecuentes: "Listo", "5 minutos", "Falta ingrediente").
2. **Voz**.
3. **Teclado** del reloj (como último recurso).

La entrada del sistema (`RemoteInput`) ofrece voz, teclado y emojis en una sola pantalla:

```kotlin
// wear/build.gradle.kts
implementation("androidx.wear:wear-input:1.2.0")
```

```kotlin
@Composable
fun BotonNotaPorVoz(onNota: (String) -> Unit) {
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        val datos = r.data ?: return@rememberLauncherForActivityResult
        val texto = RemoteInput.getResultsFromIntent(datos)?.getCharSequence("nota")?.toString()
        if (!texto.isNullOrBlank()) onNota(texto)
    }

    Button(
        onClick = {
            val intent = RemoteInputIntentHelper.createActionRemoteInputIntent()
            val entrada = RemoteInput.Builder("nota")
                .setLabel("Nota para la cocina")
                .wearableExtender {
                    setEmojisAllowed(true)
                    setInputActionType(EditorInfo.IME_ACTION_DONE)
                }
                .build()
            RemoteInputIntentHelper.putRemoteInputsExtra(intent, listOf(entrada))
            launcher.launch(intent)
        },
        icon = { Icon(Icons.Default.Mic, null) },
        label = { Text("Añadir nota") },
        modifier = Modifier.fillMaxWidth(),
    )
}
```

---

## 7. Navegación con Navigation 3

### 7.1 Deslizar para volver

En el reloj, el gesto de **volver** es **deslizar de izquierda a derecha**. La pantalla se va con el dedo y aparece la anterior debajo. Además, algunos relojes tienen un **botón físico** de atrás. La librería de navegación de Wear se ocupa de las dos cosas.

### 7.2 Dependencias

```kotlin
implementation(libs.androidx.navigation3.runtime)
implementation(libs.androidx.navigation3.ui)
implementation("androidx.wear.compose:compose-navigation3:1.7.2")
implementation(libs.kotlinx.serialization.json)
```

### 7.3 Rutas y `NavDisplay`

Es el mismo Navigation 3 que usas en el móvil ([Navegación](07-navegacion.md)), con una **estrategia de escena** que añade el gesto de deslizar:

```kotlin
@Serializable sealed interface RutaReloj : NavKey
@Serializable data object ListaPedidos : RutaReloj
@Serializable data class DetallePedidoReloj(val pedidoId: String) : RutaReloj
@Serializable data class ElegirMesa(val pedidoId: String) : RutaReloj
@Serializable data object AjustesReloj : RutaReloj

@Composable
fun NavegacionReloj() {
    val backStack = rememberNavBackStack(ListaPedidos)
    val deslizar = rememberSwipeDismissableSceneStrategy<NavKey>()

    AppScaffold {
        NavDisplay(
            backStack = backStack,
            sceneStrategies = listOf(deslizar),
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator(),
            ),
            entryProvider = entryProvider {
                entry<ListaPedidos> {
                    PedidosWearScreen(
                        onAbrir = { backStack.add(DetallePedidoReloj(it)) },
                        onAjustes = { backStack.add(AjustesReloj) },
                    )
                }
                entry<DetallePedidoReloj> { k ->
                    DetallePedidoRelojScreen(
                        pedidoId = k.pedidoId,
                        onCambiarMesa = { backStack.add(ElegirMesa(k.pedidoId)) },
                        onVolver = { backStack.removeLastOrNull() },
                    )
                }
                entry<ElegirMesa> { k -> ElegirMesaScreen(k.pedidoId, onListo = { backStack.removeLastOrNull() }) }
                entry<AjustesReloj> { AjustesRelojScreen() }
            },
        )
    }
}
```

| Pieza | Qué hace |
|---|---|
| `rememberSwipeDismissableSceneStrategy()` | Envuelve cada pantalla con el gesto de deslizar y su animación |
| `AppScaffold` alrededor del `NavDisplay` | Mantiene el `TimeText` fijo mientras cambian las pantallas |
| Cada pantalla con su `ScreenScaffold` | Su lista, su indicador de scroll y su `EdgeButton` |

> En versiones anteriores de Navigation 3, el parámetro se llamaba `sceneStrategy` (singular, una sola estrategia). Si `sceneStrategies` no compila, usa `sceneStrategy = deslizar`.

> Antes de Navigation 3, en Wear se usaba `SwipeDismissableNavHost` (de `compose-navigation`, basado en Navigation 2). Lo verás en muchos ejemplos.

### 7.4 Reglas de navegación en el reloj

- **Poca profundidad**: lista → detalle → (como mucho) una acción. Más niveles marean.
- La primera pantalla es la que más se usa: muéstrale ya lo importante.
- **No** pongas botones de "Atrás" en pantalla: el gesto y el botón físico ya lo hacen.

---

## 8. Modo ambiente

### 8.1 Qué es

Cuando el usuario baja la muñeca, el reloj entra en **modo ambiente**: la pantalla se atenúa para ahorrar batería. Normalmente se vuelve a la esfera, pero una app puede pedir **seguir visible** en ambiente (un temporizador, un entrenamiento, una lista de la compra).

| | Interactivo | Ambiente |
|---|---|---|
| Colores | Normales | Blanco y gris sobre **negro**; casi nada de color |
| Fondo | Negro | Negro |
| Actualización | Continua | **Una vez por minuto** (o lo que permita el sistema) |
| Animaciones | Sí | **No** |
| Píxeles encendidos | Muchos | Los mínimos (iconos en contorno, texto fino) |

### 8.2 Detectarlo

```kotlin
class AmbienteState { var enAmbiente by mutableStateOf(false) }

@Composable
fun rememberAmbiente(): AmbienteState {
    val activity = LocalActivity.current as ComponentActivity
    val estado = remember { AmbienteState() }
    DisposableEffect(activity) {
        val observador = AmbientLifecycleObserver(activity, object : AmbientLifecycleObserver.AmbientLifecycleCallback {
            override fun onEnterAmbient(details: AmbientLifecycleObserver.AmbientDetails) { estado.enAmbiente = true }
            override fun onExitAmbient() { estado.enAmbiente = false }
            override fun onUpdateAmbient() { /* cada minuto: redibuja lo que cambie */ }
        })
        activity.lifecycle.addObserver(observador)
        onDispose { activity.lifecycle.removeObserver(observador) }
    }
    return estado
}
```

> Registrar el `AmbientLifecycleObserver` hace que tu Activity **se quede visible** en ambiente. Hazlo solo en las pantallas que lo necesiten (el temporizador), no en toda la app.

> En **Compose para Wear 1.6+** hay también `rememberAmbientModeManager()` / `LocalAmbientModeManager`, que da el mismo estado sin escribir el observador. Usa el que prefieras.

### 8.3 Dibujar distinto en ambiente

```kotlin
val ambiente = rememberAmbiente()

Text(
    formatoTiempo(restante),
    style = MaterialTheme.typography.displayLarge,
    color = if (ambiente.enAmbiente) Color.White else MaterialTheme.colorScheme.primary,
    fontWeight = if (ambiente.enAmbiente) FontWeight.Light else FontWeight.Bold,
)
if (!ambiente.enAmbiente) {
    CircularProgressIndicator(progress = { progreso })    // sin anillos de color en ambiente
}
```

> En ambiente, quita botones, fondos y barras de progreso rellenas. Muestra solo el dato.

---

## 9. Proyecto: TatisNela Reloj con detalle

### 9.1 Pantallas

| Pantalla | Contenido |
|---|---|
| **Lista** | `TitleCard` por pedido (la del tema 1, ahora con parámetros `onAbrir` y `onAjustes`) + `EdgeButton` "Actualizar" + `CompactButton` "Ajustes" al final |
| **Detalle** | Mesa, platos, estado, nota; botones "En cocina" / "Listo", "Cambiar mesa", "Añadir nota"; `EdgeButton` con la acción siguiente |
| **Elegir mesa** | `Picker` de 1 a 30 con la corona y `EdgeButton` "Guardar" |
| **Temporizador** | Cuenta atrás de un plato, visible en ambiente |
| **Ajustes** | `SwitchButton` de avisos y vibración |

### 9.2 Detalle del pedido

```kotlin
@Composable
fun DetallePedidoRelojScreen(
    pedidoId: String,
    onCambiarMesa: () -> Unit,
    onVolver: () -> Unit,
    vm: PedidosRelojViewModel = hiltViewModel(),
) {
    val estado by vm.estado.collectAsStateWithLifecycle()
    val p = estado.pedidos.find { it.id == pedidoId } ?: return
    val lista = rememberTransformingLazyColumnState()
    val spec = rememberTransformationSpec()
    var confirmado by remember { mutableStateOf(false) }
    val haptics = LocalHapticFeedback.current

    val siguiente = when (p.estado) {
        EstadoPedido.NUEVO -> "A cocina"
        EstadoPedido.EN_COCINA -> "Listo"
        EstadoPedido.LISTO -> "Entregado"
        EstadoPedido.ENTREGADO -> null
    }

    ScreenScaffold(
        scrollState = lista,
        edgeButton = {
            if (siguiente != null) {
                EdgeButton(onClick = {
                    vm.avanzar(p.id)
                    haptics.performHapticFeedback(HapticFeedbackType.Confirm)
                    confirmado = true
                }) { Text(siguiente) }
            }
        },
    ) { padding ->
        TransformingLazyColumn(state = lista, contentPadding = padding) {
            item { ListHeader { Text("Mesa ${p.mesa}") } }
            item {
                Text(
                    p.resumen,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.fillMaxWidth().transformedHeight(this, spec),
                )
            }
            p.nota?.let { nota ->
                item { Text("“$nota”", style = MaterialTheme.typography.bodySmall, textAlign = TextAlign.Center) }
            }
            item {
                BotonNotaPorVoz(onNota = { vm.ponerNota(p.id, it) })
            }
            item {
                FilledTonalButton(
                    onClick = onCambiarMesa,
                    icon = { Icon(Icons.Default.TableRestaurant, null) },
                    label = { Text("Cambiar mesa") },
                    modifier = Modifier.fillMaxWidth().transformedHeight(this, spec),
                    transformation = SurfaceTransformation(spec),
                )
            }
        }
    }

    ConfirmationDialog(
        visible = confirmado,
        onDismissRequest = { confirmado = false; onVolver() },
        curvedText = { confirmationDialogCurvedText("Actualizado") },
    ) { Icon(Icons.Default.Check, null) }
}
```

> Añade `nota: String? = null` a `PedidoReloj` y las funciones `avanzar(id)` y `ponerNota(id, texto)` al ViewModel (actualizan la lista con `update { }`).

> **Comparte el ViewModel entre lista y detalle** solo si los dos están en la misma "entrada" o si lo creas con el `ViewModelStoreOwner` de la Activity. Con `rememberViewModelStoreNavEntryDecorator()`, cada pantalla tiene **su propio** ViewModel; en ese caso, lo correcto es que ambos lean del mismo **repositorio** (`@Singleton`). Es lo que haremos en el [tema 4](57-wear-datos-salud.md).

### 9.3 Elegir mesa

```kotlin
@Composable
fun ElegirMesaScreen(pedidoId: String, onListo: () -> Unit, vm: PedidosRelojViewModel = hiltViewModel()) {
    val estado = rememberPickerState(initialNumberOfOptions = 30)
    ScreenScaffold(
        edgeButton = {
            EdgeButton(onClick = { vm.cambiarMesa(pedidoId, estado.selectedOptionIndex + 1); onListo() }) {
                Text("Guardar")
            }
        }
    ) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Text("Mesa", style = MaterialTheme.typography.titleMedium)
            Picker(
                state = estado,
                contentDescription = { "Mesa ${estado.selectedOptionIndex + 1}" },
                modifier = Modifier.size(90.dp, 110.dp),
            ) { i -> Text("${i + 1}", style = MaterialTheme.typography.displayMedium) }
        }
    }
}
```

### 9.4 Temporizador que sobrevive al modo ambiente

```kotlin
@Composable
fun TemporizadorScreen(segundos: Int) {
    val ambiente = rememberAmbiente()
    var restante by remember { mutableIntStateOf(segundos) }

    LaunchedEffect(Unit) {
        while (restante > 0) { delay(1_000); restante-- }
    }

    ScreenScaffold { padding ->
        Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
            if (!ambiente.enAmbiente) {
                CircularProgressIndicator(
                    progress = { restante / segundos.toFloat() },
                    modifier = Modifier.fillMaxSize(),
                )
            }
            Text(
                "%d:%02d".format(restante / 60, restante % 60),
                style = MaterialTheme.typography.displayLarge,
                fontWeight = if (ambiente.enAmbiente) FontWeight.Light else FontWeight.Bold,
                color = if (ambiente.enAmbiente) Color.White else MaterialTheme.colorScheme.primary,
            )
        }
    }
}
```

> En ambiente el sistema **no** redibuja cada segundo. Muestra minutos en ambiente (`onUpdateAmbient` llega una vez por minuto) o usa un `AlarmManager` si necesitas más precisión. Para un temporizador "de verdad" que siga aunque cierres la app, usa una **Live Update** (Wear OS 7) o una **actividad en curso** del [tema 4](57-wear-datos-salud.md).

### 9.5 Probarlo

| Prueba | Resultado |
|---|---|
| Tocar un pedido | Se abre el detalle |
| Deslizar a la derecha | Vuelve a la lista con animación |
| Pulsar "Listo" | Vibración + confirmación animada + vuelve a la lista |
| "Añadir nota" | Se abre la entrada por voz/teclado; la nota aparece en el detalle |
| "Cambiar mesa" + corona | El número cambia con la rueda del ratón |
| Temporizador + `adb shell input keyevent KEYCODE_SLEEP` (en un reloj real, tapa la pantalla con la palma) | El texto se vuelve fino y blanco, sin anillo |

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Acción principal | `EdgeButton` en `ScreenScaffold` |
| Botón en lista | `Button(icon, label, secondaryLabel)` |
| Tarjeta | `TitleCard`, `AppCard` |
| Interruptor | `SwitchButton` (fila completa) |
| Elegir un número | `Picker` (corona) o `Stepper` |
| Preguntar | `AlertDialog` |
| Confirmar | `ConfirmationDialog` / `SuccessConfirmationDialog` |
| Vibrar | `LocalHapticFeedback.current.performHapticFeedback(Confirm)` |
| Escribir | `RemoteInput` + `RemoteInputIntentHelper` (voz, teclado, emojis) |
| Navegar | Navigation 3 + `rememberSwipeDismissableSceneStrategy()` |
| Seguir visible al bajar la muñeca | `AmbientLifecycleObserver` |
| Dibujar en ambiente | Negro, blanco/gris, sin animaciones ni rellenos |

---

## Errores comunes

- **Deslizar no vuelve atrás**: falta la `SwipeDismissableSceneStrategy` en el `NavDisplay`.
- **El `TimeText` parpadea o desaparece al navegar**: pusiste un `AppScaffold` dentro de cada pantalla. Solo uno, en la raíz.
- **Botones diminutos difíciles de pulsar**: usa los componentes de Wear o respeta 48 dp.
- **Un `Switch` suelto**: usa `SwitchButton`, toda la fila es pulsable.
- **Texto largo en el detalle cortado en las esquinas**: dentro de `TransformingLazyColumn` y con el `contentPadding` del `ScreenScaffold`.
- **La app sigue en pantalla al bajar la muñeca y gasta batería**: registraste el `AmbientLifecycleObserver` en una pantalla que no lo necesita.
- **En ambiente se ve todo igual**: no cambias el dibujo según `enAmbiente`. Pantallas de color en ambiente pueden dejar marcas en OLED.
- **`RemoteInput` no devuelve nada**: la clave de `getCharSequence("nota")` no coincide con la de `RemoteInput.Builder("nota")`.

---

## Ejercicios

1. **Respuestas rápidas.** En el detalle, añade tres `CompactButton` con "5 min", "Falta ingrediente" y "Listo ya", que se guarden como nota.
2. **Filtro.** Al principio de la lista, un `ButtonGroup` con "Todos", "Nuevos" y "Listos".
3. **Personas en la mesa.** Añade un `Stepper` en el detalle para el número de comensales.
4. **Ajustes.** Pantalla de ajustes con `SwitchButton` para avisos y vibración guardados en [DataStore](06-datastore.md).
5. **Temporizador desde el detalle.** Botón "Temporizador 10 min" que abra `TemporizadorScreen(600)` y lo pruebes en modo ambiente.

---

## Fuentes

- [Compose para Wear OS: componentes de Material 3](https://developer.android.com/training/wearables/compose)
- [Botones en Wear OS](https://developer.android.com/design/ui/wear/guides/components/buttons)
- [Diálogos y confirmaciones](https://developer.android.com/design/ui/wear/guides/components/dialogs)
- [Selectores (Picker)](https://developer.android.com/design/ui/wear/guides/components/pickers)
- [Navigation 3 en Wear OS](https://developer.android.com/training/wearables/compose/navigation3)
- [Migrar a Navigation 3 en Wear OS](https://developer.android.com/training/wearables/compose/migrate-to-navigation3)
- [Entrada de texto en Wear OS](https://developer.android.com/training/wearables/user-input/input)
- [Mantener la app visible (modo ambiente)](https://developer.android.com/training/wearables/views/always-on)
- [Novedades de Wear OS 7](https://android-developers.googleblog.com/2026/05/whats-new-wear-os-7.html)
