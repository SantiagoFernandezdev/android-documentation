# Menús de navegación: versión básica

> Este tema enseña los tres menús principales **lo más simple posible**: la **barra inferior**, el **riel** y el **cajón**. Usamos **un solo back stack**, el mismo código de pantallas para los tres menús y, al final, cómo **manejar el estado** para que no se pierda lo que el usuario escribió al cambiar de sección.
> Antes conviene haber leído los puntos 1 a 4 de [Navegación (Navigation 3)](07-navegacion.md): claves, back stack y `NavDisplay`. La versión completa, con un back stack por pestaña, está en el punto 10 de ese tema.

![Los menús de navegación de Material 3: barra inferior, cajón modal, menú de tres puntos, riel y cajón fijo](../assets/img/nav-menus-tipos.svg)

| Menú | Componente | Cuándo |
|---|---|---|
| **Barra inferior** | `NavigationBar` + `NavigationBarItem` | Teléfono, de 3 a 5 secciones |
| **Riel** | `NavigationRail` + `NavigationRailItem` | Tablet o teléfono en horizontal |
| **Cajón** | `ModalNavigationDrawer` + `NavigationDrawerItem` | Muchas secciones o poco usadas. Se abre con ☰ |

---

## 1. Dependencias

Las mismas de [Navegación](07-navegacion.md) más Material 3:

```kotlin
implementation(libs.androidx.navigation3.runtime)
implementation(libs.androidx.navigation3.ui)
implementation(libs.androidx.lifecycle.viewmodel.navigation3)
implementation(libs.androidx.lifecycle.viewmodel.compose)     // viewModel()
implementation(libs.androidx.compose.material3)
```

> Si `Icons.Default.Home` sale en rojo, añade también `androidx.compose.material:material-icons-core` (las versiones nuevas de Material 3 ya no la traen incluida).

## 2. Las piezas comunes (se escriben una vez)

Los tres menús comparten todo menos el componente que dibuja los botones. Primero escribimos lo común.

### 2.1 Las rutas

```kotlin
@Serializable sealed interface Ruta : NavKey

@Serializable data object Main : Ruta                      // Inicio
@Serializable data object Pedidos : Ruta
@Serializable data object Settings : Ruta                  // Ajustes
@Serializable data class DetallePedido(val pedidoId: Long) : Ruta
```

`Main`, `Pedidos` y `Settings` son **secciones** (salen en el menú). `DetallePedido` es una pantalla **interna**: se abre desde Pedidos.

### 2.2 Las opciones del menú

```kotlin
data class Opcion(val ruta: Ruta, val titulo: String, val icono: ImageVector)

val opciones = listOf(
    Opcion(Main, "Inicio", Icons.Default.Home),
    Opcion(Pedidos, "Pedidos", Icons.AutoMirrored.Filled.List),
    Opcion(Settings, "Ajustes", Icons.Default.Settings)
)
```

Una lista normal. Los tres menús la recorren con `forEach` y dibujan un botón por opción.

### 2.3 Cambiar de sección: `irA`

```kotlin
fun NavBackStack<NavKey>.irA(ruta: Ruta) {
    clear()        // borra lo que había
    add(ruta)      // pone la sección elegida
}
```

Es una **función de extensión** (ver [Funciones en Kotlin](38-kotlin-funciones.md)): se usa como si fuera del back stack, `backStack.irA(Pedidos)`.

![Al tocar una sección, irA vacía el back stack y pone la sección elegida; abrir un pedido lo añade encima y atrás lo quita](../assets/img/menus-basico-ira.svg)

Y para saber **qué botón se pinta activo**, no hace falta otra variable: la sección es **la primera** del back stack.

```kotlin
val seccionActual = backStack.first()     // Main, Pedidos o Settings
```

> **Una sola fuente de verdad.** Si guardaras la sección elegida en otra variable (`var seleccionada by remember { ... }`), podría quedar distinta del back stack y el menú marcaría una sección mientras se ve otra. Sacarla del back stack evita ese error.

### 2.4 Las pantallas

```kotlin
@Composable
fun Pantallas(backStack: NavBackStack<NavKey>, modifier: Modifier = Modifier) {
    NavDisplay(
        backStack = backStack,
        modifier = modifier,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator()
        ),
        entryProvider = entryProvider {
            entry<Main> { Text("Inicio", Modifier.padding(16.dp)) }
            entry<Pedidos> {
                ListaPedidos(onAbrirPedido = { id -> backStack.add(DetallePedido(id)) })
            }
            entry<DetallePedido> { key ->
                Text("Pedido ${key.pedidoId}", Modifier.padding(16.dp))
            }
            entry<Settings> { Text("Ajustes", Modifier.padding(16.dp)) }
        }
    )
}

@Composable
fun ListaPedidos(onAbrirPedido: (Long) -> Unit) {
    Column(Modifier.padding(16.dp)) {
        listOf(7L, 8L, 9L).forEach { id ->
            TextButton(onClick = { onAbrirPedido(id) }) { Text("Pedido $id") }
        }
    }
}
```

### 2.5 El botón atrás en una sección

Con un solo back stack, en la raíz de Pedidos solo hay una pantalla (`[Pedidos]`), así que atrás **cerraría la app**. Lo que esperan los usuarios de Android es volver a Inicio primero. Se arregla con un `BackHandler` que solo se activa en ese caso:

```kotlin
@Composable
fun AtrasVuelveAInicio(backStack: NavBackStack<NavKey>) {
    BackHandler(enabled = backStack.size == 1 && backStack.first() != Main) {
        backStack.irA(Main)
    }
}
```

| Estás en | Atrás hace |
|---|---|
| `[Pedidos, DetallePedido(7)]` | Vuelve a `[Pedidos]` (lo hace `NavDisplay`) |
| `[Pedidos]` | Va a `[Main]` (lo hace `AtrasVuelveAInicio`) |
| `[Main]` | Cierra la app |

## 3. Barra inferior

```kotlin
@Composable
fun AppBarra() {
    val backStack = rememberNavBackStack(Main)              // 1. el back stack
    AtrasVuelveAInicio(backStack)

    Scaffold(
        bottomBar = {
            NavigationBar {                                  // 2. la barra
                opciones.forEach { opcion ->                 // 3. un botón por opción
                    NavigationBarItem(
                        selected = backStack.first() == opcion.ruta,
                        onClick = { backStack.irA(opcion.ruta) },
                        icon = { Icon(opcion.icono, contentDescription = null) },
                        label = { Text(opcion.titulo) }
                    )
                }
            }
        }
    ) { padding ->
        Pantallas(backStack, Modifier.padding(padding))     // 4. las pantallas
    }
}
```

Paso a paso:

1. `rememberNavBackStack(Main)`: la app empieza en Inicio. Se guarda solo al girar el teléfono.
2. `Scaffold(bottomBar = { ... })`: el `Scaffold` pone la barra abajo y le pasa a las pantallas un `padding` para que no queden tapadas.
3. `NavigationBarItem`:
   - `selected`: se pinta activo si la sección actual (`backStack.first()`) es la de este botón.
   - `onClick`: cambia de sección con `irA`.
   - `icon` y `label`: el dibujo y el texto. `contentDescription = null` porque el `label` ya lo lee TalkBack.
4. `Pantallas(..., Modifier.padding(padding))`: dibuja la pantalla de arriba del back stack.

Prueba: toca Pedidos → Pedido 7 → atrás → atrás. Debes acabar en Inicio. Atrás otra vez cierra la app.

## 4. Riel

El riel es la misma barra, pero **vertical, a la izquierda**. En vez de `Scaffold` usa un `Row`:

```kotlin
@Composable
fun AppRiel() {
    val backStack = rememberNavBackStack(Main)
    AtrasVuelveAInicio(backStack)

    Row(Modifier.fillMaxSize()) {
        NavigationRail {
            opciones.forEach { opcion ->
                NavigationRailItem(
                    selected = backStack.first() == opcion.ruta,
                    onClick = { backStack.irA(opcion.ruta) },
                    icon = { Icon(opcion.icono, contentDescription = null) },
                    label = { Text(opcion.titulo) }
                )
            }
        }
        Pantallas(backStack, Modifier.weight(1f))
    }
}
```

Cambia solo esto respecto a la barra:

| Barra inferior | Riel |
|---|---|
| `Scaffold(bottomBar = ...)` | `Row { ... }` |
| `NavigationBar` | `NavigationRail` |
| `NavigationBarItem` | `NavigationRailItem` |
| `Modifier.padding(padding)` | `Modifier.weight(1f)` (ocupa el resto del ancho) |

## 5. Cajón

El cajón está escondido a la izquierda. Se abre con el botón ☰ de la barra superior o deslizando desde el borde.

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppCajon() {
    val backStack = rememberNavBackStack(Main)
    val drawerState = rememberDrawerState(DrawerValue.Closed)   // abierto o cerrado
    val scope = rememberCoroutineScope()                         // para abrir y cerrar
    AtrasVuelveAInicio(backStack)

    ModalNavigationDrawer(
        drawerState = drawerState,
        drawerContent = {
            ModalDrawerSheet {
                Text("TatisNela", Modifier.padding(24.dp), style = MaterialTheme.typography.titleLarge)
                opciones.forEach { opcion ->
                    NavigationDrawerItem(
                        label = { Text(opcion.titulo) },
                        icon = { Icon(opcion.icono, contentDescription = null) },
                        selected = backStack.first() == opcion.ruta,
                        onClick = {
                            backStack.irA(opcion.ruta)
                            scope.launch { drawerState.close() }
                        },
                        modifier = Modifier.padding(NavigationDrawerItemDefaults.ItemPadding)
                    )
                }
            }
        }
    ) {
        Scaffold(
            topBar = {
                TopAppBar(
                    title = { Text("TatisNela") },
                    navigationIcon = {
                        IconButton(onClick = { scope.launch { drawerState.open() } }) {
                            Icon(Icons.Default.Menu, contentDescription = "Abrir menú")
                        }
                    }
                )
            }
        ) { padding ->
            Pantallas(backStack, Modifier.padding(padding))
        }
    }
}
```

Lo nuevo:

- **`drawerState`** guarda si el cajón está abierto o cerrado.
- **`drawerState.open()` y `close()`** son funciones `suspend` (animan el cajón), por eso van dentro de `scope.launch { }`. Ver [Corrutinas](20-corrutinas.md).
- **Cerrar al elegir**: si no llamas a `close()`, el cajón se queda abierto tapando la pantalla nueva.
- **`ModalDrawerSheet`** es la hoja blanca del cajón. Dentro pones lo que quieras: un título, las opciones, un separador (`HorizontalDivider()`), "Cerrar sesión" abajo…
- `@OptIn(ExperimentalMaterial3Api::class)` es por `TopAppBar`.

## 6. Elegir el menú según la pantalla

Con las tres funciones listas, elegir es un `when`. Los anchos se explican en [Clases de tamaño de ventana](14-clases-tamano-ventana.md):

```kotlin
@Composable
fun App() {
    val ancho = currentWindowAdaptiveInfoV2().windowSizeClass
    if (ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND)) {
        AppRiel()      // tablet, plegable abierto, teléfono horizontal (≥ 600 dp)
    } else {
        AppBarra()     // teléfono
    }
}
```

> Así como está, cada función tiene su propio `backStack`. Si giras el teléfono y cambia de barra a riel, vuelves a Inicio. En el proyecto (punto 8) lo arreglamos creando el back stack **una vez** en `App` y pasándolo a los dos.

## 7. Manejar el estado

Ahora lo importante: **¿qué pasa con lo que el usuario escribió cuando cambia de sección?**

Vamos a poner en Pedidos un buscador y una casilla "Solo pendientes":

```kotlin
@Composable
fun ListaPedidos(onAbrirPedido: (Long) -> Unit) {
    var busqueda by remember { mutableStateOf("") }
    var soloPendientes by remember { mutableStateOf(false) }

    Column(Modifier.padding(16.dp)) {
        OutlinedTextField(value = busqueda, onValueChange = { busqueda = it }, label = { Text("Buscar") })
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = soloPendientes, onCheckedChange = { soloPendientes = it })
            Text("Solo pendientes")
        }
        listOf(7L, 8L, 9L).forEach { id ->
            TextButton(onClick = { onAbrirPedido(id) }) { Text("Pedido $id") }
        }
    }
}
```

Escribe "ajiaco" y prueba tres cosas: girar el teléfono, abrir el pedido 7 y volver, e ir a Ajustes y volver a Pedidos.

![Tres niveles de estado: remember en la pantalla, rememberSaveable con el decorador, y un ViewModel en App que sobrevive al cambio de sección](../assets/img/menus-basico-estado.svg)

### 7.1 Nivel 1: `remember` → se pierde casi siempre

| Girar | Abrir pedido y volver | Cambiar de sección |
|---|---|---|
| Se pierde | Se pierde | Se pierde |

`remember` solo vive mientras la pantalla está **en pantalla**. Al girar se crea todo de nuevo, y al abrir el detalle Pedidos deja de dibujarse.

### 7.2 Nivel 2: `rememberSaveable` → sobrevive mientras la pantalla está en el back stack

Cambia `remember` por `rememberSaveable`:

```kotlin
var busqueda by rememberSaveable { mutableStateOf("") }
var soloPendientes by rememberSaveable { mutableStateOf(false) }
```

| Girar | Abrir pedido y volver | Cambiar de sección |
|---|---|---|
| Sobrevive | **Sobrevive** | Se pierde |

- Al abrir el detalle, Pedidos **sigue en el back stack** (`[Pedidos, DetallePedido(7)]`). El decorador `rememberSaveableStateHolderNavEntryDecorator()` le guarda su `rememberSaveable`.
- Al cambiar de sección, `irA` hace `clear()`: Pedidos **sale** del back stack y su estado se borra. Es lo correcto: Navigation 3 limpia lo que ya no está en la lista.

### 7.3 Nivel 3: ViewModel en `App` → sobrevive al cambio de sección

Si quieres que el buscador **siga ahí** al volver de Ajustes, el estado tiene que vivir **más arriba** que la pantalla: en un ViewModel creado en `App`, fuera del `NavDisplay`. Eso se llama **subir el estado** (*state hoisting*).

```kotlin
data class EstadoPedidos(
    val busqueda: String = "",
    val soloPendientes: Boolean = false
)

class AppViewModel : ViewModel() {

    private val _pedidos = MutableStateFlow(EstadoPedidos())
    val pedidos: StateFlow<EstadoPedidos> = _pedidos.asStateFlow()

    private val _pendientes = MutableStateFlow(3)          // en tu app vendría de Room
    val pendientes: StateFlow<Int> = _pendientes.asStateFlow()

    fun buscar(texto: String) = _pedidos.update { it.copy(busqueda = texto) }
    fun cambiarSoloPendientes(valor: Boolean) = _pedidos.update { it.copy(soloPendientes = valor) }
}
```

La pantalla ya no guarda nada: **recibe** el estado y **avisa** de los cambios.

```kotlin
@Composable
fun ListaPedidos(
    estado: EstadoPedidos,
    onBuscar: (String) -> Unit,
    onSoloPendientes: (Boolean) -> Unit,
    onAbrirPedido: (Long) -> Unit
) {
    Column(Modifier.padding(16.dp)) {
        OutlinedTextField(value = estado.busqueda, onValueChange = onBuscar, label = { Text("Buscar") })
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = estado.soloPendientes, onCheckedChange = onSoloPendientes)
            Text("Solo pendientes")
        }
        listOf(7L, 8L, 9L).forEach { id ->
            TextButton(onClick = { onAbrirPedido(id) }) { Text("Pedido $id") }
        }
    }
}
```

Y `Pantallas` recibe el ViewModel y conecta las dos cosas:

```kotlin
@Composable
fun Pantallas(backStack: NavBackStack<NavKey>, appVm: AppViewModel, modifier: Modifier = Modifier) {
    val estadoPedidos by appVm.pedidos.collectAsStateWithLifecycle()

    NavDisplay(
        backStack = backStack,
        modifier = modifier,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator()
        ),
        entryProvider = entryProvider {
            entry<Main> { Text("Inicio", Modifier.padding(16.dp)) }
            entry<Pedidos> {
                ListaPedidos(
                    estado = estadoPedidos,
                    onBuscar = appVm::buscar,
                    onSoloPendientes = appVm::cambiarSoloPendientes,
                    onAbrirPedido = { id -> backStack.add(DetallePedido(id)) }
                )
            }
            entry<DetallePedido> { key -> Text("Pedido ${key.pedidoId}", Modifier.padding(16.dp)) }
            entry<Settings> { Text("Ajustes", Modifier.padding(16.dp)) }
        }
    )
}
```

| Girar | Abrir pedido y volver | Cambiar de sección |
|---|---|---|
| Sobrevive | Sobrevive | **Sobrevive** |

¿Por qué? `AppViewModel` se crea en `App` con `viewModel()`, **fuera** del `NavDisplay`. Vive lo que vive la Activity, sin importar qué pantallas entren o salgan del back stack.

> **Con Hilt** es igual: pon `@HiltViewModel` y `@Inject constructor(...)` en `AppViewModel` y créalo con `hiltViewModel()`. Ver [Hilt](04-hilt.md).

### 7.4 ¿Qué nivel uso?

| Dato | Dónde |
|---|---|
| Algo pequeño de la pantalla que da igual perder (un menú desplegado) | `remember` |
| Lo que el usuario escribió en esa pantalla | `rememberSaveable` |
| Lo que debe seguir al cambiar de sección (filtros, buscador, carrito) | ViewModel en `App` |
| Lo que muestra el menú (contador de pendientes) | ViewModel en `App` |
| Lo que no se puede perder nunca (el pedido) | Room, a través del ViewModel |
| Qué sección está elegida | Ninguna variable: `backStack.first()` |

> No subas **todo** a `AppViewModel`: crecería sin control. Sube solo lo que de verdad debe sobrevivir al cambio de sección. Lo demás, en el ViewModel de cada pantalla o en `rememberSaveable`.

### 7.5 Bonus: el contador en el menú

Como `pendientes` vive en `AppViewModel`, el menú también puede leerlo. En la barra se usa `BadgedBox`:

```kotlin
val pendientes by appVm.pendientes.collectAsStateWithLifecycle()

NavigationBarItem(
    selected = backStack.first() == opcion.ruta,
    onClick = { backStack.irA(opcion.ruta) },
    icon = {
        BadgedBox(badge = {
            if (opcion.ruta == Pedidos && pendientes > 0) Badge { Text("$pendientes") }
        }) {
            Icon(opcion.icono, contentDescription = null)
        }
    },
    label = { Text(opcion.titulo) }
)
```

En el cajón es más fácil: `NavigationDrawerItem` tiene el parámetro `badge = { Text("$pendientes") }`.

## 8. Proyecto: TatisNela con barra en teléfono y riel en tablet

Juntamos todo. El back stack y el ViewModel se crean **una sola vez** en `App`, y se pasan al menú que toque. Así, al girar el teléfono o abrir un plegable, cambia el menú pero **no se pierde nada**.

```kotlin
@Composable
fun App(appVm: AppViewModel = viewModel()) {
    val backStack = rememberNavBackStack(Main)
    val pendientes by appVm.pendientes.collectAsStateWithLifecycle()
    val ancho = currentWindowAdaptiveInfoV2().windowSizeClass

    AtrasVuelveAInicio(backStack)

    if (ancho.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_MEDIUM_LOWER_BOUND)) {
        Row(Modifier.fillMaxSize()) {
            NavigationRail {
                opciones.forEach { opcion ->
                    NavigationRailItem(
                        selected = backStack.first() == opcion.ruta,
                        onClick = { backStack.irA(opcion.ruta) },
                        icon = { IconoMenu(opcion, pendientes) },
                        label = { Text(opcion.titulo) }
                    )
                }
            }
            Pantallas(backStack, appVm, Modifier.weight(1f))
        }
    } else {
        Scaffold(
            bottomBar = {
                NavigationBar {
                    opciones.forEach { opcion ->
                        NavigationBarItem(
                            selected = backStack.first() == opcion.ruta,
                            onClick = { backStack.irA(opcion.ruta) },
                            icon = { IconoMenu(opcion, pendientes) },
                            label = { Text(opcion.titulo) }
                        )
                    }
                }
            }
        ) { padding ->
            Pantallas(backStack, appVm, Modifier.padding(padding))
        }
    }
}

@Composable
fun IconoMenu(opcion: Opcion, pendientes: Int) {
    BadgedBox(badge = {
        if (opcion.ruta == Pedidos && pendientes > 0) Badge { Text("$pendientes") }
    }) {
        Icon(opcion.icono, contentDescription = null)
    }
}
```

Y en la `MainActivity`:

```kotlin
setContent {
    TatisNelaTheme { App() }
}
```

Prueba final:

1. Pedidos → escribe "ajiaco" → marca "Solo pendientes".
2. Abre el pedido 7 y vuelve: el buscador sigue con "ajiaco".
3. Ve a Ajustes y vuelve a Pedidos: sigue "ajiaco".
4. Gira el teléfono: aparece el riel, sigues en Pedidos y con "ajiaco".
5. Atrás desde Pedidos: vas a Inicio. Atrás otra vez: se cierra la app.

Cuando quieras que cada sección recuerde **también** qué pantalla tenía abierta (el pedido 7 sigue abierto al volver), pasa a la versión completa: [Navegación, punto 10](07-navegacion.md#10-menus-barra-inferior-riel-y-cajon).

---

## Resumen en una tabla

| Quiero… | Código |
|---|---|
| Las opciones del menú | `listOf(Opcion(Main, "Inicio", Icons.Default.Home), …)` |
| Cambiar de sección | `backStack.clear(); backStack.add(ruta)` (función `irA`) |
| Saber qué sección está activa | `backStack.first() == opcion.ruta` |
| Barra inferior | `Scaffold(bottomBar = { NavigationBar { NavigationBarItem(...) } })` |
| Riel | `Row { NavigationRail { NavigationRailItem(...) }; Pantallas(Modifier.weight(1f)) }` |
| Cajón | `ModalNavigationDrawer(drawerState, drawerContent = { ModalDrawerSheet { NavigationDrawerItem(...) } })` |
| Abrir o cerrar el cajón | `scope.launch { drawerState.open() }` / `close()` |
| Atrás vuelve a Inicio | `BackHandler(enabled = backStack.size == 1 && backStack.first() != Main) { backStack.irA(Main) }` |
| Estado que sobrevive a girar y al detalle | `rememberSaveable` + `rememberSaveableStateHolderNavEntryDecorator()` |
| Estado que sobrevive al cambio de sección | ViewModel creado en `App`, fuera del `NavDisplay` |
| Contador en el menú | `BadgedBox(badge = { Badge { Text("3") } }) { Icon(...) }` |

## Errores comunes

| Problema | Causa |
|---|---|
| El menú marca una sección y se ve otra | Guardas la sección en otra variable. Usa `backStack.first()` |
| Al tocar la misma sección dos veces se apila | Usaste `add` en vez de `irA` (que primero hace `clear`) |
| Atrás desde Pedidos cierra la app | Falta `AtrasVuelveAInicio` |
| El cajón queda abierto después de elegir | Falta `scope.launch { drawerState.close() }` en el `onClick` |
| Error "suspend function should be called only from a coroutine" | Llamaste `drawerState.open()` sin `scope.launch` |
| La pantalla queda tapada por la barra | No pasaste `Modifier.padding(padding)` del `Scaffold` a `Pantallas` |
| Con el riel, la pantalla no ocupa el ancho | Falta `Modifier.weight(1f)` en `Pantallas` |
| El buscador se borra al volver del detalle | Usas `remember`. Cambia a `rememberSaveable` y revisa que esté el decorador |
| El buscador se borra al cambiar de sección | Es lo normal con `rememberSaveable` + `clear()`. Sube el estado a un ViewModel en `App` |
| Al girar vuelve a Inicio | Creaste un `backStack` en `AppBarra` y otro en `AppRiel`. Créalo una vez en `App` |

## Ejercicios

1. **Barra.** Monta `AppBarra` con Inicio, Pedidos y Ajustes. Comprueba que atrás desde Pedidos va a Inicio.
2. **Cuarta sección.** Añade "Domicilios" (`Domiciliario`, icono `Icons.Default.LocationOn`). ¿Cuántas líneas tuviste que cambiar en los menús? (Debería ser solo la lista `opciones` y el `entry`.)
3. **Riel y cajón.** Cambia `AppBarra` por `AppRiel` y luego por `AppCajon`. Al cajón añádele un separador y "Cerrar sesión" abajo.
4. **Los tres niveles.** Haz el buscador de Pedidos con `remember`, luego con `rememberSaveable` y luego con `AppViewModel`. Anota qué pasa en cada caso al girar, al abrir el detalle y al cambiar de sección.
5. **Contador.** Haz que el botón "Marcar entregado" del detalle reste 1 a `pendientes` en `AppViewModel`, y mira cómo cambia el número en el menú.
6. **Proyecto.** Monta el `App` del punto 8 y pruébalo en el emulador de teléfono y en el de tablet.

## Fuentes

- [Navigation 3: conceptos básicos](https://developer.android.com/guide/navigation/navigation-3/basics)
- [Guardar y administrar el estado de navegación](https://developer.android.com/guide/navigation/navigation-3/save-state)
- [Barra de navegación en Compose](https://developer.android.com/develop/ui/compose/components/navigation-bar)
- [Riel de navegación en Compose](https://developer.android.com/develop/ui/compose/components/navigation-rail)
- [Cajón de navegación en Compose](https://developer.android.com/develop/ui/compose/components/drawer)
- [Dónde subir el estado (state hoisting)](https://developer.android.com/develop/ui/compose/state-hoisting)
