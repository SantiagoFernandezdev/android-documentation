# Navegación con Navigation 3: de cero a avanzado

> Tu app ya usa **Navigation 3** (`Routes/AppNavigation.kt` y `Routes/Routes.kt`). Aquí está explicado desde cero y con tu código. Primero lo básico (claves, back stack, `NavDisplay`). Después lo que más se usa en apps reales:
> - pasar argumentos a un **ViewModel**;
> - navegar cuando el ViewModel lo decide;
> - **mantener el estado** (qué sobrevive a girar, a cambiar de pestaña o a que Android mate la app);
> - **devolver un resultado** con la API de resultados de Navigation 3 1.2;
> - los **menús**: barra inferior, riel, cajón (modal y fijo) y menú de tres puntos, cada uno con su código e imagen.
>
> Al final montamos la navegación completa de TatisNela.
> Revisado contra la documentación oficial el 7 de diciembre de 2026.

| Librería | Versión |
|---|---|
| `androidx.navigation3:navigation3-runtime` y `navigation3-ui` | **1.2.2** (estable, 18 nov 2026). Tú tienes 1.2.0: sube a 1.2.2 |
| `androidx.lifecycle:lifecycle-viewmodel-navigation3` | 2.11.0 (estable) |
| `androidx.hilt:hilt-lifecycle-viewmodel-compose` | La de tu proyecto (ver [Hilt](04-hilt.md)) |
| `androidx.compose.material3:material3` | La del BOM de Compose (menús, barra, riel y cajón) |

> **Navigation 3 vs Navigation 2.** Casi todos los tutoriales usan Navigation 2 (`NavHost`, `navController.navigate("ruta")`). Navigation 3 es distinto y más simple: **tú** tienes la lista de pantallas (el *back stack*) y la cambias como cualquier lista. Si un tutorial habla de `NavController`, `NavHost` o `savedStateHandle.getLiveData("resultado")`, es Navigation 2.

---

## 1. La idea: el back stack es una lista

![El back stack es una lista: NavDisplay pinta siempre la última clave](../assets/img/nav-backstack.svg)

```
backStack = [Main]                    → se ve Main
backStack.add(Pedidos)                → [Main, Pedidos]          → se ve Pedidos
backStack.add(DetallePedido(7))       → [Main, Pedidos, Detalle(7)] → se ve el detalle del pedido 7
backStack.removeLastOrNull()          → [Main, Pedidos]          → atrás: se ve Pedidos
```

`NavDisplay` siempre muestra **el último** elemento de la lista. Navegar = cambiar la lista.

Las 3 piezas:

| Pieza | Qué es | En tu app |
|---|---|---|
| **Key** (clave) | Identifica una pantalla y lleva sus argumentos | `Main`, `Pedidos`, `Settings`… en `Routes.kt` |
| **Back stack** | La lista de claves | `rememberNavBackStack(Main)` |
| **NavDisplay** + `entryProvider` | Dibuja la pantalla de la última clave | `NavDisplay(...) { entry<Main> { ... } }` |

## 2. Dependencias

```toml
[versions]
navigation3 = "1.2.2"
lifecycle = "2.11.0"

[libraries]
androidx-navigation3-runtime = { module = "androidx.navigation3:navigation3-runtime", version.ref = "navigation3" }
androidx-navigation3-ui = { module = "androidx.navigation3:navigation3-ui", version.ref = "navigation3" }
androidx-lifecycle-viewmodel-navigation3 = { module = "androidx.lifecycle:lifecycle-viewmodel-navigation3", version.ref = "lifecycle" }
```

```kotlin
implementation(libs.androidx.navigation3.runtime)
implementation(libs.androidx.navigation3.ui)
implementation(libs.androidx.lifecycle.viewmodel.navigation3)
implementation(libs.androidx.hilt.lifecycle.viewmodel.compose)   // hiltViewModel()
implementation(libs.androidx.compose.material3)                   // menús
```

También necesitas el plugin de **kotlinx.serialization** (ya lo tienes: `jetbrains-kotlin-serialization`), porque las claves se guardan serializadas.

> Detalle de tu `libs.versions.toml`: la versión se llama `navgiation` (typo). Funciona, pero renómbrala a `navigation3` en los tres sitios donde aparece.

## 3. Las claves

`Routes/Routes.kt`

```kotlin
@Serializable
sealed interface Ruta : NavKey

// Pestañas (pantallas de primer nivel)
@Serializable data object Main : Ruta
@Serializable data object Pedidos : Ruta
@Serializable data object Domiciliario : Ruta
@Serializable data object Settings : Ruta

// Pantallas internas
@Serializable data object Http : Ruta
@Serializable data object NuevoPedido : Ruta
@Serializable data object ElegirMesa : Ruta

// Con argumentos: data class
@Serializable data class DetallePedido(val pedidoId: Long) : Ruta
@Serializable data class DetalleCliente(val clienteId: Long) : Ruta
@Serializable data class DetallePokemon(val id: Int, val nombre: String) : Ruta
```

Reglas:

- Toda clave implementa **`NavKey`** y lleva **`@Serializable`**. Así `rememberNavBackStack` puede guardar la lista al girar el teléfono o si Android mata el proceso.
- Sin argumentos → `data object`. Con argumentos → `data class`.
- Pasa **ids**, no objetos enteros (`DetallePedido(7)`, no `DetallePedido(pedidoCompleto)`). La pantalla de destino carga el resto desde el repositorio. Así los datos nunca quedan desactualizados y la clave es pequeña.
- El `sealed interface Ruta` es opcional, pero ordena: todas tus pantallas en un solo tipo.

## 4. `NavDisplay` completo

`Routes/AppNavigation.kt`

```kotlin
@Composable
fun AppNavigation() {
    val backStack = rememberNavBackStack(Main)

    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),   // 1.º siempre este
            rememberViewModelStoreNavEntryDecorator()         // 2.º este
        ),
        entryProvider = entryProvider {

            entry<Main> {
                MainLayout(
                    onNavigatePedidos = { backStack.add(Pedidos) },
                    onNavigateDomiciliario = { backStack.add(Domiciliario) },
                    onNavigateSetting = { backStack.add(Settings) },
                    onNavigateHttp = { backStack.add(Http) }
                )
            }

            entry<Pedidos> {
                PedidosLayout(
                    onBack = { backStack.removeLastOrNull() },
                    onAbrirPedido = { id -> backStack.add(DetallePedido(id)) }
                )
            }

            entry<DetallePedido> { key ->
                DetallePedidoScreen(
                    pedidoId = key.pedidoId,
                    onBack = { backStack.removeLastOrNull() }
                )
            }

            entry<Settings> { SettingsLayout(onBack = { backStack.removeLastOrNull() }) }
            entry<Domiciliario> { DomiciliariosLayout(onBack = { backStack.removeLastOrNull() }) }
            entry<Http> { HttpScreen(onBack = { backStack.removeLastOrNull() }) }
        }
    )
}
```

Qué hace cada parte:

- **`onBack`**: qué hacer con el botón o gesto atrás del sistema. Ponlo explícito.
- **`entryDecorators`**: los dos de la documentación oficial. El **orden importa**: primero el de estado guardable y después el de ViewModels.
  - `rememberSaveableStateHolderNavEntryDecorator()`: cada pantalla conserva su `rememberSaveable` (scroll, texto escrito) mientras esté en el back stack.
  - `rememberViewModelStoreNavEntryDecorator()` (de `lifecycle-viewmodel-navigation3`): cada pantalla tiene **sus propios ViewModels**, que se destruyen al salir con atrás. Sin esto, tu `CocinaViewModel` vive lo que la Activity. Ver [ViewModel](02-viewmodel.md).
- **`entry<DetallePedido> { key -> }`**: el lambda recibe la clave, y de ahí sacas los argumentos (`key.pedidoId`).

### Las pantallas no conocen el back stack

Fíjate que `PedidosLayout` recibe `onAbrirPedido: (Long) -> Unit`, no el `backStack`. Así:

- la pantalla se puede previsualizar y reutilizar,
- toda la navegación está en un solo archivo (`AppNavigation`),
- el ViewModel nunca toca la navegación (en el punto 7 vemos cómo avisa).

## 5. Operaciones típicas con el back stack

```kotlin
// Ir a una pantalla
backStack.add(Settings)

// Atrás
backStack.removeLastOrNull()

// Reemplazar la pantalla actual (no se puede volver a ella). Ej.: Login → Main
backStack.removeLastOrNull()
backStack.add(Main)

// Volver al inicio, borrando todo lo demás
backStack.retainAll { it == Main }    // o: while (backStack.size > 1) backStack.removeLastOrNull()

// No abrir dos veces la misma pantalla seguida
if (backStack.lastOrNull() != Settings) backStack.add(Settings)

// Volver hasta una pantalla concreta
val i = backStack.indexOfLast { it is Pedidos }
if (i >= 0) while (backStack.size > i + 1) backStack.removeLastOrNull()
```

Es una lista normal: `add`, `remove`, `clear`, `retainAll`… Todo lo que sabes de listas en Kotlin sirve.

### Un `Navegador` para no repetir código

Cuando las operaciones crecen, júntalas en una clase pequeña. Las pantallas siguen sin conocerla: solo `AppNavigation` la usa.

```kotlin
class Navegador(private val backStack: NavBackStack<NavKey>) {

    fun ir(ruta: NavKey) {
        if (backStack.lastOrNull() != ruta) backStack.add(ruta)   // evita duplicados por doble toque
    }

    fun atras() { backStack.removeLastOrNull() }

    fun reemplazar(ruta: NavKey) {
        backStack.removeLastOrNull()
        backStack.add(ruta)
    }

    fun alInicio() { backStack.retainAll { it == backStack.first() } }
}

@Composable
fun rememberNavegador(backStack: NavBackStack<NavKey>) = remember(backStack) { Navegador(backStack) }
```

> **Doble toque.** Si el usuario toca muy rápido "Abrir pedido", se pueden apilar dos detalles. La receta oficial usa `dropUnlessResumed { ... }` (de `androidx.lifecycle.compose`) en los `onClick`: ignora el toque si la pantalla ya no está activa.
>
> ```kotlin
> onAbrirPedido = { id -> backStack.add(DetallePedido(id)) }
> // en el botón de la pantalla:
> Button(onClick = dropUnlessResumed { onAbrirPedido(pedido.id) }) { Text("Ver") }
> ```

## 6. Argumentos al ViewModel

El caso más común: la pantalla `DetallePedido(7)` necesita un ViewModel que cargue el pedido 7. El argumento viaja **en la clave**, la clave llega al `entry`, y el `entry` se la entrega al ViewModel **al crearlo**.

![La clave DetallePedido(7) llega al entry, que crea el ViewModel con ella; Hilt pone el repositorio](../assets/img/nav-argumentos-vm.svg)

### Opción A: sin Hilt (factory a mano)

```kotlin
class DetallePedidoViewModel(
    private val ruta: DetallePedido,
    repository: PedidoRepository
) : ViewModel() {

    val pedido: StateFlow<Pedido?> = repository.observarPedido(ruta.pedidoId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
}

entry<DetallePedido> { key ->
    val vm = viewModel { DetallePedidoViewModel(key, PedidoRepository.instancia) }
    DetallePedidoScreen(vm, onBack = { backStack.removeLastOrNull() })
}
```

`viewModel { ... }` (de `lifecycle-viewmodel-compose`) recibe un lambda que crea el ViewModel. Solo se ejecuta **la primera vez**: al girar, recibes el mismo ViewModel.

### Opción B: con Hilt (*assisted injection*), la receta oficial

La clave viene de la navegación y el repositorio viene de Hilt. Hilt los junta con `@Assisted`. La receta oficial de Navigation 3 pasa **la clave entera** (no solo el id), así si mañana añades un argumento no tocas la factory:

```kotlin
@HiltViewModel(assistedFactory = DetallePedidoViewModel.Factory::class)
class DetallePedidoViewModel @AssistedInject constructor(
    @Assisted val ruta: DetallePedido,
    private val repository: PedidoRepository
) : ViewModel() {

    val pedido: StateFlow<Pedido?> = repository.observarPedido(ruta.pedidoId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    fun marcarEntregado() = viewModelScope.launch {
        repository.marcarEntregado(ruta.pedidoId)
    }

    @AssistedFactory
    interface Factory {
        fun create(ruta: DetallePedido): DetallePedidoViewModel
    }
}
```

```kotlin
entry<DetallePedido> { key ->
    val vm = hiltViewModel<DetallePedidoViewModel, DetallePedidoViewModel.Factory>(
        creationCallback = { factory -> factory.create(key) }
    )
    DetallePedidoScreen(vm, onBack = { backStack.removeLastOrNull() })
}
```

Imports: `dagger.assisted.Assisted`, `dagger.assisted.AssistedInject`, `dagger.assisted.AssistedFactory` y `androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel`.

Gracias a `rememberViewModelStoreNavEntryDecorator()`, el detalle del pedido 7 y el del pedido 8 tienen **cada uno su ViewModel**. Si abres `[Pedidos, Detalle(7), Detalle(8)]` y vuelves atrás, el ViewModel del 8 se destruye y el del 7 sigue ahí con sus datos.

> **Con Koin** es igual de corto: `koinViewModel<DetallePedidoViewModel> { parametersOf(key) }`.

### Opción C: ViewModel compartido entre varias pantallas

A veces dos pantallas trabajan sobre lo mismo (por ejemplo, un asistente de pedido en tres pasos). Crea el ViewModel **fuera** del `NavDisplay`, en `AppNavigation`, y pásalo a las pantallas que lo necesiten:

```kotlin
@Composable
fun AppNavigation() {
    val carrito: CarritoViewModel = hiltViewModel()   // vive lo que la Activity
    // ...
    entry<NuevoPedido> { NuevoPedidoScreen(carrito, ...) }
    entry<ElegirMesa> { ElegirMesaScreen(carrito, ...) }
}
```

Úsalo poco: un ViewModel que vive toda la app acaba guardando de todo. Para "esta pantalla le devuelve un dato a la anterior" usa la API de resultados del punto 9.

## 7. Navegar cuando el ViewModel lo decide

Ejemplo: en el detalle, al tocar "Marcar entregado", el ViewModel guarda en la base de datos y **solo si salió bien** hay que volver atrás. El ViewModel no tiene el back stack (y no debe tenerlo). Hay dos formas.

### Forma 1 (la más simple): un estado que la pantalla observa

```kotlin
data class DetalleUiState(
    val pedido: Pedido? = null,
    val guardando: Boolean = false,
    val terminado: Boolean = false      // true → hay que salir
)

// En la pantalla
val ui by vm.ui.collectAsStateWithLifecycle()
LaunchedEffect(ui.terminado) {
    if (ui.terminado) onBack()
}
```

### Forma 2: eventos de una sola vez con `Channel`

Sirve cuando el ViewModel puede pedir **varias** navegaciones distintas.

```kotlin
sealed interface EventoDetalle {
    data object Volver : EventoDetalle
    data class AbrirCliente(val clienteId: Long) : EventoDetalle
}

// En el ViewModel
private val _eventos = Channel<EventoDetalle>(Channel.BUFFERED)
val eventos = _eventos.receiveAsFlow()

fun marcarEntregado() = viewModelScope.launch {
    repository.marcarEntregado(ruta.pedidoId)
    _eventos.send(EventoDetalle.Volver)
}
```

```kotlin
// En AppNavigation: el entry traduce eventos a cambios del back stack
entry<DetallePedido> { key ->
    val vm = hiltViewModel<DetallePedidoViewModel, DetallePedidoViewModel.Factory>(
        creationCallback = { it.create(key) }
    )
    val lifecycleOwner = LocalLifecycleOwner.current
    LaunchedEffect(vm, lifecycleOwner) {
        lifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
            vm.eventos.collect { evento ->
                when (evento) {
                    EventoDetalle.Volver -> backStack.removeLastOrNull()
                    is EventoDetalle.AbrirCliente -> backStack.add(DetalleCliente(evento.clienteId))
                }
            }
        }
    }
    DetallePedidoScreen(vm)
}
```

- `Channel` + `receiveAsFlow()`: cada evento lo recibe **un solo** colector y **una sola vez**. Con `StateFlow` el evento se repetiría al girar.
- `repeatOnLifecycle(STARTED)`: no navega si la app está en segundo plano. El `Channel` guarda el evento hasta que vuelvas.
- Más sobre `Channel` y flows: [Flows en Kotlin](40-kotlin-flows.md).

## 8. Mantener el estado: qué sobrevive a qué

Esta tabla es la que más dudas resuelve. Columnas: lo que le pasa a la app. Filas: dónde guardas el dato.

![Tabla de qué estado sobrevive a girar, salir de la pantalla, cambiar de pestaña y a que Android mate la app](../assets/img/nav-estado.svg)

| Dónde guardas el dato | Girar el teléfono | Salir con atrás y volver a entrar | Cambiar de pestaña (punto 10) | Android mata la app en segundo plano |
|---|---|---|---|---|
| Back stack con `rememberNavBackStack` | Sobrevive | — | Sobrevive | **Sobrevive** (se guarda serializado) |
| `remember { }` en la pantalla | Se pierde | Se pierde | Se pierde | Se pierde |
| `rememberSaveable { }` + decorador de estado | Sobrevive | Se pierde (pantalla nueva) | Sobrevive | Sobrevive |
| ViewModel + decorador de ViewModels | Sobrevive | Se pierde (ViewModel nuevo) | Sobrevive | Se pierde (se crea otro) |
| `SavedStateHandle` dentro del ViewModel | Sobrevive | Se pierde | Sobrevive | **Sobrevive** |
| Room / DataStore (repositorio) | Sobrevive | Sobrevive | Sobrevive | Sobrevive |

Reglas prácticas:

- **Lo que el usuario escribió** y no quieres que pierda (un comentario a medio escribir) → `rememberSaveable` en la pantalla o `SavedStateHandle` en el ViewModel.
- **Datos que vienen de la base de datos o internet** → ViewModel. Si Android mata la app, se vuelven a cargar solos.
- **Lo que importa de verdad** (el pedido) → Room. Nunca confíes solo en la memoria.

### `SavedStateHandle` con Navigation 3

Funciona igual que siempre, por pantalla, gracias a los dos decoradores (por eso el de estado va primero):

```kotlin
@HiltViewModel(assistedFactory = NotaPedidoViewModel.Factory::class)
class NotaPedidoViewModel @AssistedInject constructor(
    @Assisted val ruta: DetallePedido,
    private val savedState: SavedStateHandle
) : ViewModel() {

    // Sobrevive a que Android mate la app
    val nota: StateFlow<String> = savedState.getStateFlow("nota", "")
    fun escribir(texto: String) { savedState["nota"] = texto }

    @AssistedFactory interface Factory { fun create(ruta: DetallePedido): NotaPedidoViewModel }
}
```

### Cómo probar que Android mata la app

1. Abre TatisNela, entra en un pedido y escribe una nota.
2. Pulsa Inicio (la app queda en segundo plano).
3. En la terminal: `adb shell am kill com.tatisnela.app` (cambia por tu `applicationId`).
4. Vuelve a abrir la app desde Recientes. Debe aparecer el mismo pedido con la nota.

> Si el back stack vuelve a `[Main]`, falta `@Serializable` en alguna clave o usaste `remember { mutableStateListOf(Main) }` en vez de `rememberNavBackStack(Main)`.

## 9. Devolver un resultado a la pantalla anterior

Ejemplo de TatisNela: en "Nuevo pedido" tocas **Elegir mesa**, eliges la mesa 4 y vuelves con ese número.

Desde **Navigation 3 1.2** hay una API oficial para esto: un **bus de resultados** (*result event bus*). La pantalla que elige **envía** el resultado con una clave de texto, y la que lo espera lo **recibe** con la misma clave.

![Nuevo pedido abre Elegir mesa; Elegir mesa envía la mesa 4 por el bus de resultados y vuelve atrás; Nuevo pedido la recibe en ResultEffect](../assets/img/nav-resultado.svg)

### Paso 1: añadir el decorador

```kotlin
import androidx.navigation3.runtime.result.LocalResultEventBus
import androidx.navigation3.runtime.result.ResultEffect
import androidx.navigation3.runtime.result.rememberResultEventBusNavEntryDecorator

NavDisplay(
    backStack = backStack,
    onBack = { backStack.removeLastOrNull() },
    entryDecorators = listOf(
        rememberSaveableStateHolderNavEntryDecorator(),
        rememberViewModelStoreNavEntryDecorator(),
        rememberResultEventBusNavEntryDecorator()        // nuevo
    ),
    entryProvider = entryProvider { /* ... */ }
)
```

### Paso 2: enviar desde la pantalla que elige

```kotlin
entry<ElegirMesa> {
    val bus = LocalResultEventBus.current
    ElegirMesaScreen(
        onElegida = { mesa: Int ->
            bus.sendResult(resultKey = "mesa", result = mesa)
            backStack.removeLastOrNull()
        },
        onCancelar = { backStack.removeLastOrNull() }   // no envía nada
    )
}
```

### Paso 3: recibir en la pantalla que espera

```kotlin
entry<NuevoPedido> {
    val vm: NuevoPedidoViewModel = hiltViewModel()

    ResultEffect<Int>(resultKey = "mesa") { mesa ->
        vm.asignarMesa(mesa)          // se ejecuta una vez por cada resultado
    }

    NuevoPedidoScreen(vm, onElegirMesa = { backStack.add(ElegirMesa) })
}
```

Cómo funciona:

- `ResultEffect` es un efecto, como `LaunchedEffect`: cuando llega un resultado con esa clave, ejecuta tu bloque (puede llamar funciones `suspend`) y lo **consume**. Si llegan varios, los procesa en orden.
- Lo normal es pasarle el resultado **al ViewModel** (`vm.asignarMesa(mesa)`). Así queda guardado aunque gires el teléfono.
- Si prefieres **un estado** en vez de un efecto, existe `bus.conflateAsState<Int?>(resultKey = "mesa", defaultValue = null)`: te da siempre el último valor recibido.
- `bus.removeResult(resultKey = "mesa")` borra un resultado que nadie recogió.

> **Ojo:** los resultados viven **en memoria**. Si Android mata la app justo entre enviar y recibir, el resultado se pierde. Para algo crítico (un pago), guárdalo en Room y lee de ahí.

### ¿Y si no quiero la API de resultados?

Las dos alternativas clásicas siguen valiendo:

| Forma | Cuándo |
|---|---|
| **Bus de resultados** (este punto) | Una pantalla le devuelve un dato a la anterior. La opción recomendada desde 1.2 |
| **ViewModel compartido** (punto 6, opción C) | Varias pantallas editan lo mismo (un asistente de varios pasos) |
| **Repositorio / Room** | El dato debe sobrevivir a todo |

## 10. Menús: barra inferior, riel y cajón

![Los cuatro menús de TatisNela: barra inferior en el teléfono, riel en tablet vertical, cajón modal que se abre con el botón de menú, y cajón fijo en pantallas grandes](../assets/img/nav-menus-tipos.svg)

| Menú | Componente de Material 3 | Cuándo |
|---|---|---|
| **Barra inferior** | `NavigationBar` + `NavigationBarItem` | Teléfono. 3 a 5 secciones principales |
| **Riel** (*rail*) | `NavigationRail` + `NavigationRailItem` | Tablet, plegable abierto, teléfono horizontal. 3 a 7 secciones |
| **Cajón modal** (*drawer*) | `ModalNavigationDrawer` + `ModalDrawerSheet` + `NavigationDrawerItem` | Muchas secciones, o secciones que se usan poco (Ajustes, Ayuda). Se abre con ☰ |
| **Cajón fijo** | `PermanentNavigationDrawer` + `PermanentDrawerSheet` | Pantallas muy anchas (escritorio, tablet horizontal) |
| **Menú de tres puntos** | `DropdownMenu` + `DropdownMenuItem` en `TopAppBar` | Acciones de **una** pantalla (Compartir, Ajustes, Cerrar sesión) |

> ¿Te parece mucho? Empieza por [Menús de navegación: versión básica](68-menus-navegacion-basico.md): un solo back stack, cada menú paso a paso y cómo manejar el estado. Aquí está la versión completa.

Los cuatro primeros menús hacen lo mismo: cambiar de **sección**. Por eso compartimos el código: una lista de pestañas y un back stack por pestaña. Solo cambia el componente que dibuja los botones.

### 10.1 Las pestañas como enum

```kotlin
enum class Pestana(val ruta: Ruta, val titulo: String, val icono: ImageVector) {
    INICIO(Main, "Inicio", Icons.Default.Home),
    PEDIDOS(Pedidos, "Pedidos", Icons.AutoMirrored.Filled.List),
    DOMICILIOS(Domiciliario, "Domicilios", Icons.Default.LocationOn),
    AJUSTES(Settings, "Ajustes", Icons.Default.Settings)
}
```

### 10.2 Un back stack por pestaña

Si usas **un solo** back stack y al cambiar de pestaña haces `clear()`, el usuario pierde lo que tenía abierto: estaba en el detalle del pedido 7, va a Domicilios, vuelve a Pedidos… y el detalle ya no está. Las apps buenas recuerdan **el historial de cada pestaña**. La documentación oficial tiene una receta (*multiple back stacks*); esta es una versión adaptada y comentada.

![Cada pestaña tiene su propio back stack; NavDisplay pinta la pila de Inicio más la de la pestaña elegida](../assets/img/nav-pestanas-pilas.svg)

```kotlin
/** Guarda qué pestaña está elegida y un back stack para cada una. */
class EstadoNavegacion(
    val pestanas: List<Ruta>,
    private val indice: MutableIntState,
    val pilas: Map<Ruta, NavBackStack<NavKey>>
) {
    val inicio: Ruta get() = pestanas.first()

    var pestanaActual: Ruta
        get() = pestanas[indice.intValue]
        set(valor) { indice.intValue = pestanas.indexOf(valor) }

    /** Las pilas que se pintan: la de Inicio y, si es otra, la actual. */
    val pilasVisibles: List<Ruta>
        get() = if (pestanaActual == inicio) listOf(inicio) else listOf(inicio, pestanaActual)
}

@Composable
fun rememberEstadoNavegacion(pestanas: List<Ruta>): EstadoNavegacion {
    val indice = rememberSaveable { mutableIntStateOf(0) }          // sobrevive a todo
    val pilas = pestanas.associateWith { rememberNavBackStack(it) } // una pila por pestaña
    return remember(pestanas) { EstadoNavegacion(pestanas, indice, pilas) }
}
```

Las **entradas** que recibe `NavDisplay` se construyen decorando cada pila por separado. Así cada pestaña conserva su scroll y sus ViewModels:

```kotlin
@Composable
fun EstadoNavegacion.entradas(
    entryProvider: (NavKey) -> NavEntry<NavKey>
): List<NavEntry<NavKey>> {
    val resultados = rememberResultEventBusNavEntryDecorator()   // un solo bus para toda la app
    val porPestana = pilas.mapValues { (_, pila) ->
        rememberDecoratedNavEntries(
            backStack = pila,
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator(),
                resultados
            ),
            entryProvider = entryProvider
        )
    }
    return pilasVisibles.flatMap { porPestana.getValue(it) }
}
```

El `Navegador` ahora sabe de pestañas:

```kotlin
class Navegador(private val estado: EstadoNavegacion) {

    private val pilaActual get() = estado.pilas.getValue(estado.pestanaActual)

    /** Toque en un botón del menú. */
    fun irAPestana(ruta: Ruta) {
        if (ruta == estado.pestanaActual) {
            // Tocar la pestaña en la que ya estás: vuelve a su primera pantalla
            pilaActual.retainAll { it == ruta }
        } else {
            estado.pestanaActual = ruta
        }
    }

    /** Ir a una pantalla interna dentro de la pestaña actual. */
    fun ir(ruta: Ruta) {
        if (pilaActual.lastOrNull() != ruta) pilaActual.add(ruta)
    }

    /** Atrás: primero dentro de la pestaña; en su raíz, vuelve a Inicio. */
    fun atras() {
        if (pilaActual.size > 1) pilaActual.removeLastOrNull()
        else estado.pestanaActual = estado.inicio
    }
}
```

Cómo se comporta el botón atrás (es lo que esperan los usuarios de Android):

1. Estás en `Pedidos → Detalle(7)`: atrás vuelve a `Pedidos`.
2. Estás en la raíz de `Pedidos`: atrás va a `Inicio`.
3. Estás en la raíz de `Inicio`: solo hay una entrada, así que `NavDisplay` deja pasar el gesto y **la app se cierra**.

Todos los menús usan el mismo `NavDisplay`:

```kotlin
@Composable
fun ContenidoNavegable(
    estado: EstadoNavegacion,
    navegador: Navegador,
    modifier: Modifier = Modifier
) {
    NavDisplay(
        entries = estado.entradas(entryProvider {
            entry<Main> { MainLayout(onAbrirHttp = { navegador.ir(Http) }) }
            entry<Pedidos> {
                PedidosLayout(
                    onAbrirPedido = { id -> navegador.ir(DetallePedido(id)) },
                    onNuevo = { navegador.ir(NuevoPedido) }
                )
            }
            entry<DetallePedido> { key ->
                val vm = hiltViewModel<DetallePedidoViewModel, DetallePedidoViewModel.Factory>(
                    creationCallback = { it.create(key) }
                )
                DetallePedidoScreen(vm, onBack = navegador::atras)
            }
            entry<NuevoPedido> {
                val vm: NuevoPedidoViewModel = hiltViewModel()
                ResultEffect<Int>(resultKey = "mesa") { vm.asignarMesa(it) }
                NuevoPedidoScreen(vm, onElegirMesa = { navegador.ir(ElegirMesa) })
            }
            entry<ElegirMesa> {
                val bus = LocalResultEventBus.current
                ElegirMesaScreen(onElegida = { mesa ->
                    bus.sendResult(resultKey = "mesa", result = mesa)
                    navegador.atras()
                })
            }
            entry<Domiciliario> { DomiciliariosLayout() }
            entry<Settings> { SettingsLayout() }
            entry<Http> { HttpScreen(onBack = navegador::atras) }
        }),
        onBack = navegador::atras,
        modifier = modifier
    )
}
```

### 10.3 Barra inferior (`NavigationBar`)

```kotlin
@Composable
fun AppConBarraInferior(pendientes: Int) {
    val estado = rememberEstadoNavegacion(Pestana.entries.map { it.ruta })
    val navegador = remember(estado) { Navegador(estado) }

    Scaffold(
        bottomBar = {
            NavigationBar {
                Pestana.entries.forEach { p ->
                    NavigationBarItem(
                        selected = estado.pestanaActual == p.ruta,
                        onClick = { navegador.irAPestana(p.ruta) },
                        icon = {
                            BadgedBox(badge = {
                                if (p == Pestana.PEDIDOS && pendientes > 0) Badge { Text("$pendientes") }
                            }) {
                                Icon(p.icono, contentDescription = null)
                            }
                        },
                        label = { Text(p.titulo) }
                    )
                }
            }
        }
    ) { padding ->
        ContenidoNavegable(estado, navegador, Modifier.padding(padding))
    }
}
```

- `selected`: qué botón se pinta activo (con la "pastilla" de color detrás del icono).
- `BadgedBox` + `Badge`: el numerito rojo (pedidos pendientes). `Badge()` sin texto pinta solo un punto.
- `contentDescription = null` en el icono porque el `label` ya lo describe para TalkBack.
- `alwaysShowLabel = false` en `NavigationBarItem` muestra el texto solo en el botón elegido.

> **Ocultar la barra en el detalle.** Muchas apps esconden la barra dentro de una pantalla interna. Con pilas por pestaña es fácil: `val mostrarBarra = estado.pilas.getValue(estado.pestanaActual).size == 1` y envuelve la barra en `if (mostrarBarra)` (o en `AnimatedVisibility`).

### 10.4 Riel (`NavigationRail`)

El riel es la misma barra pero vertical, a la izquierda. Va en un `Row` junto al contenido:

```kotlin
@Composable
fun AppConRiel(onNuevoPedido: () -> Unit) {
    val estado = rememberEstadoNavegacion(Pestana.entries.map { it.ruta })
    val navegador = remember(estado) { Navegador(estado) }

    Row(Modifier.fillMaxSize()) {
        NavigationRail(
            header = {
                FloatingActionButton(onClick = onNuevoPedido) {
                    Icon(Icons.Default.Add, contentDescription = "Nuevo pedido")
                }
            }
        ) {
            Spacer(Modifier.weight(1f))                 // centra los botones en vertical
            Pestana.entries.forEach { p ->
                NavigationRailItem(
                    selected = estado.pestanaActual == p.ruta,
                    onClick = { navegador.irAPestana(p.ruta) },
                    icon = { Icon(p.icono, contentDescription = null) },
                    label = { Text(p.titulo) }
                )
            }
            Spacer(Modifier.weight(1f))
        }
        ContenidoNavegable(estado, navegador, Modifier.weight(1f))
    }
}
```

- `header`: un sitio arriba para el botón de acción principal (FAB) o el logo.
- Los `Spacer(Modifier.weight(1f))` centran los botones. Quítalos para dejarlos arriba.
- El contenido lleva `Modifier.weight(1f)` para ocupar el resto del ancho.

### 10.5 Cajón modal (`ModalNavigationDrawer`)

El cajón se abre desde la izquierda con el botón ☰ o deslizando desde el borde. Tapa el contenido con una sombra.

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppConCajon(pendientes: Int, onCerrarSesion: () -> Unit) {
    val estado = rememberEstadoNavegacion(Pestana.entries.map { it.ruta })
    val navegador = remember(estado) { Navegador(estado) }
    val drawerState = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()

    // Si el cajón está abierto, atrás lo cierra (y no navega)
    BackHandler(enabled = drawerState.isOpen) {
        scope.launch { drawerState.close() }
    }

    ModalNavigationDrawer(
        drawerState = drawerState,
        drawerContent = {
            ModalDrawerSheet {
                Text(
                    "TatisNela",
                    style = MaterialTheme.typography.titleLarge,
                    modifier = Modifier.padding(horizontal = 28.dp, vertical = 20.dp)
                )
                HorizontalDivider()
                Pestana.entries.forEach { p ->
                    NavigationDrawerItem(
                        label = { Text(p.titulo) },
                        icon = { Icon(p.icono, contentDescription = null) },
                        selected = estado.pestanaActual == p.ruta,
                        badge = {
                            if (p == Pestana.PEDIDOS && pendientes > 0) Text("$pendientes")
                        },
                        onClick = {
                            navegador.irAPestana(p.ruta)
                            scope.launch { drawerState.close() }
                        },
                        modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding)
                    )
                }
                Spacer(Modifier.weight(1f))
                NavigationDrawerItem(
                    label = { Text("Cerrar sesión") },
                    icon = { Icon(Icons.AutoMirrored.Filled.ExitToApp, contentDescription = null) },
                    selected = false,
                    onClick = onCerrarSesion,
                    modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding)
                )
            }
        }
    ) {
        Scaffold(
            topBar = {
                TopAppBar(
                    title = { Text(Pestana.entries.first { it.ruta == estado.pestanaActual }.titulo) },
                    navigationIcon = {
                        IconButton(onClick = { scope.launch { drawerState.open() } }) {
                            Icon(Icons.Default.Menu, contentDescription = "Abrir menú")
                        }
                    }
                )
            }
        ) { padding ->
            ContenidoNavegable(estado, navegador, Modifier.padding(padding))
        }
    }
}
```

- `drawerState.open()` y `close()` son funciones `suspend` (animan el cajón), por eso van en `scope.launch`.
- Cierra el cajón **después** de navegar: el usuario ve el cambio al cerrarse.
- `NavigationDrawerItemDefaults.ItemPadding` deja el margen que pide Material 3.
- `badge` en el cajón es un texto a la derecha, no un círculo.
- `gesturesEnabled = false` en `ModalNavigationDrawer` desactiva abrirlo deslizando (útil si la pantalla tiene un mapa o un carrusel horizontal).
- Existe también `DismissibleNavigationDrawer`: empuja el contenido en vez de taparlo.

### 10.6 Cajón fijo (`PermanentNavigationDrawer`)

En pantallas muy anchas el cajón se queda siempre visible:

```kotlin
@Composable
fun AppConCajonFijo() {
    val estado = rememberEstadoNavegacion(Pestana.entries.map { it.ruta })
    val navegador = remember(estado) { Navegador(estado) }

    PermanentNavigationDrawer(
        drawerContent = {
            PermanentDrawerSheet(Modifier.width(260.dp)) {
                Text("TatisNela", style = MaterialTheme.typography.titleLarge,
                    modifier = Modifier.padding(24.dp))
                Pestana.entries.forEach { p ->
                    NavigationDrawerItem(
                        label = { Text(p.titulo) },
                        icon = { Icon(p.icono, contentDescription = null) },
                        selected = estado.pestanaActual == p.ruta,
                        onClick = { navegador.irAPestana(p.ruta) },
                        modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding)
                    )
                }
            }
        }
    ) {
        ContenidoNavegable(estado, navegador)
    }
}
```

No tiene `drawerState` ni botón ☰: nunca se cierra.

### 10.7 Menú de tres puntos en la barra superior

No cambia de sección: ofrece **acciones** de la pantalla actual.

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BarraPedidos(onAjustes: () -> Unit, onCompartir: () -> Unit, onCerrarSesion: () -> Unit) {
    var abierto by remember { mutableStateOf(false) }

    TopAppBar(
        title = { Text("Pedidos") },
        actions = {
            Box {   // el Box ancla el menú al botón
                IconButton(onClick = { abierto = true }) {
                    Icon(Icons.Default.MoreVert, contentDescription = "Más opciones")
                }
                DropdownMenu(expanded = abierto, onDismissRequest = { abierto = false }) {
                    DropdownMenuItem(
                        text = { Text("Compartir") },
                        leadingIcon = { Icon(Icons.Default.Share, contentDescription = null) },
                        onClick = { abierto = false; onCompartir() }
                    )
                    DropdownMenuItem(
                        text = { Text("Ajustes") },
                        leadingIcon = { Icon(Icons.Default.Settings, contentDescription = null) },
                        onClick = { abierto = false; onAjustes() }
                    )
                    HorizontalDivider()
                    DropdownMenuItem(
                        text = { Text("Cerrar sesión") },
                        leadingIcon = { Icon(Icons.AutoMirrored.Filled.ExitToApp, contentDescription = null) },
                        onClick = { abierto = false; onCerrarSesion() }
                    )
                }
            }
        }
    )
}
```

Cierra el menú (`abierto = false`) **antes** de ejecutar la acción, o quedará abierto al volver.

### 10.8 Elegir el menú según el ancho de la pantalla

Con la misma `EstadoNavegacion` puedes cambiar de menú al girar o al abrir un plegable **sin perder** dónde estaba el usuario, porque el estado no depende del menú:

```kotlin
@Composable
fun AppTatisNela(pendientes: Int, onCerrarSesion: () -> Unit) {
    val ancho = currentWindowAdaptiveInfoV2().windowSizeClass
    when {
        ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_LARGE_LOWER_BOUND) ->
            AppConCajonFijo()                                       // ≥ 1200 dp
        ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND) ->
            AppConRiel(onNuevoPedido = { /* ... */ })               // ≥ 600 dp
        else ->
            AppConBarraInferior(pendientes)                         // teléfono
    }
}
```

> Para que el estado sea **el mismo** al pasar de un menú a otro, crea `estado` y `navegador` en `AppTatisNela` y pásalos como parámetros a `AppConBarraInferior`, `AppConRiel`… (en los ejemplos de arriba cada uno los crea para que se lean solos).
>
> Si no quieres escribir esto a mano, `NavigationSuiteScaffold` elige solo entre barra, riel y cajón. Está explicado en [Navegación adaptable](16-navegacion-adaptable.md).

## 11. Proyecto: la navegación completa de TatisNela

Juntamos todo en `Routes/AppNavigation.kt`:

- 4 pestañas con **historial propio** (Inicio, Pedidos, Domicilios, Ajustes).
- **Barra inferior** en teléfono, **riel** en tablet y **cajón fijo** en pantallas grandes, sin perder el estado al cambiar.
- **Detalle del pedido** con ViewModel que recibe la clave por Hilt.
- **Nuevo pedido → Elegir mesa** con resultado.
- El detalle **vuelve solo** cuando el ViewModel termina de guardar.

```kotlin
@Composable
fun AppNavigation(vm: AppViewModel = hiltViewModel()) {
    val pendientes by vm.pendientes.collectAsStateWithLifecycle()
    val estado = rememberEstadoNavegacion(Pestana.entries.map { it.ruta })
    val navegador = remember(estado) { Navegador(estado) }
    val ancho = currentWindowAdaptiveInfoV2().windowSizeClass

    val contenido = @Composable { modifier: Modifier ->
        ContenidoNavegable(estado, navegador, modifier)
    }

    when {
        ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_LARGE_LOWER_BOUND) ->
            PermanentNavigationDrawer(drawerContent = {
                PermanentDrawerSheet(Modifier.width(260.dp)) {
                    ItemsCajon(estado, navegador, pendientes)
                }
            }) { contenido(Modifier) }

        ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND) ->
            Row(Modifier.fillMaxSize()) {
                NavigationRail {
                    Pestana.entries.forEach { p ->
                        NavigationRailItem(
                            selected = estado.pestanaActual == p.ruta,
                            onClick = { navegador.irAPestana(p.ruta) },
                            icon = { IconoConContador(p, pendientes) },
                            label = { Text(p.titulo) }
                        )
                    }
                }
                contenido(Modifier.weight(1f))
            }

        else ->
            Scaffold(bottomBar = {
                NavigationBar {
                    Pestana.entries.forEach { p ->
                        NavigationBarItem(
                            selected = estado.pestanaActual == p.ruta,
                            onClick = { navegador.irAPestana(p.ruta) },
                            icon = { IconoConContador(p, pendientes) },
                            label = { Text(p.titulo) }
                        )
                    }
                }
            }) { padding -> contenido(Modifier.padding(padding)) }
    }
}

@Composable
private fun IconoConContador(p: Pestana, pendientes: Int) {
    BadgedBox(badge = {
        if (p == Pestana.PEDIDOS && pendientes > 0) Badge { Text("$pendientes") }
    }) { Icon(p.icono, contentDescription = null) }
}

@Composable
private fun ColumnScope.ItemsCajon(estado: EstadoNavegacion, navegador: Navegador, pendientes: Int) {
    Text("TatisNela", style = MaterialTheme.typography.titleLarge, modifier = Modifier.padding(24.dp))
    Pestana.entries.forEach { p ->
        NavigationDrawerItem(
            label = { Text(p.titulo) },
            icon = { Icon(p.icono, contentDescription = null) },
            badge = { if (p == Pestana.PEDIDOS && pendientes > 0) Text("$pendientes") },
            selected = estado.pestanaActual == p.ruta,
            onClick = { navegador.irAPestana(p.ruta) },
            modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding)
        )
    }
}
```

`ContenidoNavegable` es el del punto 10.2, con el `entry<DetallePedido>` del punto 7 (forma 2, eventos) para volver solo al guardar.

Prueba final:

1. En el teléfono: Pedidos → pedido 7 → Domicilios → Pedidos. Debe seguir abierto el pedido 7.
2. Gira el teléfono (o abre el emulador de tablet): aparece el riel con el pedido 7 todavía abierto.
3. Nuevo pedido → Elegir mesa → mesa 4. Vuelve y muestra "Mesa 4".
4. `adb shell am kill …` con la app en segundo plano: al volver, la pestaña y el pedido abierto siguen ahí.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Ir a una pantalla | `backStack.add(Ruta)` |
| Volver | `backStack.removeLastOrNull()` |
| Pasar un argumento | `data class Ruta(val id: Long) : NavKey` y `entry<Ruta> { key -> }` |
| Darle la clave al ViewModel | `hiltViewModel<VM, VM.Factory>(creationCallback = { it.create(key) })` |
| Un ViewModel por pantalla | `rememberViewModelStoreNavEntryDecorator()` |
| Conservar scroll y texto | `rememberSaveableStateHolderNavEntryDecorator()` (va primero) |
| Que el ViewModel pida navegar | Estado `terminado` o `Channel` de eventos recogido en el `entry` |
| Devolver un resultado | `rememberResultEventBusNavEntryDecorator()` + `sendResult` + `ResultEffect` |
| Historial por pestaña | Un `NavBackStack` por pestaña + `rememberDecoratedNavEntries` |
| Barra inferior | `NavigationBar` + `NavigationBarItem` |
| Riel | `NavigationRail` + `NavigationRailItem` |
| Cajón | `ModalNavigationDrawer` / `PermanentNavigationDrawer` + `NavigationDrawerItem` |
| Menú de tres puntos | `TopAppBar(actions = { DropdownMenu { DropdownMenuItem } })` |
| Que elija solo el menú | `NavigationSuiteScaffold` ([Navegación adaptable](16-navegacion-adaptable.md)) |

## Errores comunes

| Problema | Causa |
|---|---|
| La app se cierra al navegar a una pantalla nueva | Hiciste `backStack.add(X)` pero no hay `entry<X>` en el `entryProvider` |
| Crash al girar o al volver a la app | Una clave sin `@Serializable` o sin `NavKey` |
| El ViewModel conserva datos viejos al volver a entrar | Falta `rememberViewModelStoreNavEntryDecorator()` |
| El scroll de una lista se pierde al volver | Falta `rememberSaveableStateHolderNavEntryDecorator()` |
| `SavedStateHandle` no guarda nada | Los decoradores están al revés: el de estado guardable va **antes** que el de ViewModels |
| El detalle 7 y el 8 muestran lo mismo | Creaste el ViewModel sin la clave (`hiltViewModel()` sin `creationCallback`) |
| Atrás cierra la app aunque hay pantallas | `onBack` no hace `removeLastOrNull()` (o `navegador.atras()`) |
| Al cambiar de pestaña se pierde lo abierto | Usas un solo back stack con `clear()`. Usa una pila por pestaña (punto 10.2) |
| `ResultEffect` nunca recibe nada | Falta `rememberResultEventBusNavEntryDecorator()`, o las claves de texto no coinciden (`"mesa"` vs `"Mesa"`) |
| El resultado llega a otra pestaña | Creaste un bus de resultados por pestaña. Créalo una vez y compártelo |
| La navegación ocurre dos veces al girar | Mandas el evento con `StateFlow`/`SharedFlow(replay = 1)`. Usa `Channel` o un estado que se consume |
| El cajón queda abierto tras elegir | Falta `scope.launch { drawerState.close() }` en el `onClick` |
| El menú de tres puntos aparece en una esquina | El `DropdownMenu` no está en un `Box` junto al `IconButton` |
| Un tutorial usa `navController.navigate(...)` | Es Navigation 2 |

## Ejercicios

1. **Decoradores.** Añade los dos `entryDecorators` a tu `AppNavigation`. Entra en Pedidos, cocina un plato, sal y vuelve a entrar. ¿El progreso sigue ahí? ¿Y sin los decoradores?
2. **Argumentos.** Crea `DetallePokemon(id, nombre)` y su ViewModel con `@Assisted val ruta: DetallePokemon`. Al tocar un Pokémon en `HttpScreen`, abre una pantalla que muestre su nombre y su imagen (`AsyncImage` con `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${id}.png`).
3. **El ViewModel decide.** En el detalle del pedido, haz que "Marcar entregado" vuelva atrás solo cuando Room termine de guardar. Hazlo primero con el estado `terminado` y luego con `Channel`.
4. **Resultado.** Crea `ElegirCliente` que devuelva un `Long` (id del cliente) a `NuevoPedido` con `sendResult` / `ResultEffect`. ¿Qué pasa si vuelves con atrás sin elegir?
5. **Pestañas con historial.** Monta la barra inferior del punto 10.3. Abre el pedido 7, cambia a Domicilios y vuelve. Después quita las pilas por pestaña (un solo back stack con `clear()`) y compara.
6. **Riel y cajón.** Cambia la barra por un riel con un FAB de "Nuevo pedido" en el `header`. Luego por un cajón modal con "Cerrar sesión" abajo del todo.
7. **Proceso muerto.** Escribe una nota en un pedido, manda la app a segundo plano y ejecuta `adb shell am kill`. ¿Sobrevive la nota? Muévela a `SavedStateHandle` y repite.

## Fuentes

- [Navigation 3: conceptos básicos](https://developer.android.com/guide/navigation/navigation-3/basics)
- [Guardar y administrar el estado de navegación](https://developer.android.com/guide/navigation/navigation-3/save-state)
- [Devolver resultados (Results API)](https://developer.android.com/guide/navigation/navigation-3/return-results)
- [Receta: varios back stacks](https://developer.android.com/guide/navigation/navigation-3/recipes/multiple-backstacks)
- [Receta: pasar argumentos al ViewModel](https://developer.android.com/guide/navigation/navigation-3/recipes/passingarguments)
- [Notas de versión de Navigation 3](https://developer.android.com/jetpack/androidx/releases/navigation3) (1.2.2)
- [Notas de versión de Lifecycle](https://developer.android.com/jetpack/androidx/releases/lifecycle) (`lifecycle-viewmodel-navigation3` 2.11.0)
- [Material 3 en Compose: barra de navegación](https://developer.android.com/develop/ui/compose/components/navigation-bar), [riel](https://developer.android.com/develop/ui/compose/components/navigation-rail), [cajón](https://developer.android.com/develop/ui/compose/components/drawer) y [menús](https://developer.android.com/develop/ui/compose/components/menu)
