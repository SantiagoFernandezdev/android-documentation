# Flows: de cero a avanzado

> Un `Flow` es una corriente de valores que llegan **con el tiempo**: la cuenta atrás de un plato, los pedidos de Room, la ubicación, lo que escribe el usuario en un buscador.
> El tema va por **módulos**, igual que lo vienes aprendiendo: qué es un Flow → operadores → errores y contexto → `StateFlow` y `SharedFlow` → combinar → Flow en Android → avanzado (`callbackFlow`, `buffer`, `shareIn`) → probar con Turbine.
> Al final, un **buscador en vivo del menú** con filtros, `debounce`, `combine`, `flatMapLatest` y `stateIn`.
> Antes conviene haber visto [Corrutinas](20-corrutinas.md). Los ejemplos de los módulos 1 a 5 se pueden ejecutar en [play.kotlinlang.org](https://play.kotlinlang.org) con `suspend fun main()` o `runBlocking`.

---

## 1. La idea: una función `suspend` que devuelve varios valores

| | Devuelve | Ejemplo |
|---|---|---|
| Función normal | **Un** valor, ya | `fun precio(): Int` |
| Función `suspend` | **Un** valor, después | `suspend fun cargarMenu(): List<Plato>` |
| `Flow` | **Muchos** valores, a lo largo del tiempo | `fun pedidos(): Flow<List<Pedido>>` |

![Un Flow de platos pasa por filter y map antes de llegar a collect](../assets/img/flow-tuberia.svg)


```kotlin
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*

fun cuentaAtras(desde: Int): Flow<Int> = flow {
    for (i in desde downTo 0) {
        emit(i)            // "envía" un valor
        delay(1000)
    }
}

suspend fun main() {
    cuentaAtras(3).collect { s -> println("Quedan $s") }   // "recibe" cada valor
    println("¡Listo!")
}
```

```text
Quedan 3
Quedan 2
Quedan 1
Quedan 0
¡Listo!
```

Dos palabras clave:

- **`emit(valor)`**: el productor envía un valor.
- **`collect { }`**: el consumidor recibe cada valor. Es `suspend`: se queda esperando hasta que el Flow termina.

---

## 2. Módulo 1: los Flows son fríos

Un `flow { }` **no hace nada** hasta que alguien llama a `collect`. Y **cada** `collect` lo ejecuta **desde el principio**, por separado:

```kotlin
val receta = flow {
    println("  (empiezo a cocinar)")
    emit("picar")
    emit("hervir")
}

suspend fun main() {
    println("Creado, pero nada ha pasado")
    receta.collect { println("Cocinero 1: $it") }
    receta.collect { println("Cocinero 2: $it") }
}
```

```text
Creado, pero nada ha pasado
  (empiezo a cocinar)
Cocinero 1: picar
Cocinero 1: hervir
  (empiezo a cocinar)
Cocinero 2: picar
Cocinero 2: hervir
```

Además, `emit` **espera** a que el `collect` termine de procesar el valor antes de seguir (es un "ping-pong"): productor y consumidor van al mismo ritmo, en la misma corrutina.

### Otras formas de crear un Flow

```kotlin
flowOf("Ajiaco", "Arepa", "Bandeja")          // valores fijos
listOf(1, 2, 3).asFlow()                       // desde una colección
(1..5).asFlow()
emptyFlow<Int>()
```

---

## 3. Módulo 2: operadores

Los operadores **intermedios** devuelven otro Flow (no ejecutan nada). Los **terminales** lo ponen en marcha.

### 3.1 Intermedios

```kotlin
(1..10).asFlow()
    .filter { it % 2 == 0 }        // 2, 4, 6, 8, 10
    .map { it * 1000 }             // 2000, 4000...
    .take(3)                       // solo los 3 primeros, y CANCELA el resto
    .onEach { println("Pasa $it") }
    .collect()
```

| Operador | Hace |
|---|---|
| `map { }` | Transforma cada valor |
| `filter { }` / `filterNot { }` | Deja pasar solo algunos |
| `filterIsInstance<T>()` | Solo los de un tipo |
| `take(n)` / `takeWhile { }` | Los primeros, y luego cancela el Flow de arriba |
| `drop(n)` / `dropWhile { }` | Se salta los primeros |
| `onEach { }` | Hace algo con cada valor sin cambiarlo (logs) |
| `transform { }` | Lo más general: por cada valor, emite 0, 1 o varios |
| `distinctUntilChanged()` | Ignora un valor si es igual al anterior |
| `scan(inicial) { acc, v -> }` | Va emitiendo el acumulado (como `fold`, pero paso a paso) |
| `withIndex()` | Empareja cada valor con su posición |

```kotlin
// transform: emitir varios por cada uno
flowOf("Ajiaco", "Arepa").transform { plato ->
    emit("Preparando $plato")
    delay(500)
    emit("$plato listo")
}

// scan: total acumulado del día
flowOf(18000, 6000, 25000).scan(0) { total, venta -> total + venta }
// 0, 18000, 24000, 49000
```

### 3.2 Terminales

| Operador | Devuelve |
|---|---|
| `collect { }` | Nada; procesa cada valor |
| `first()` / `firstOrNull()` | El primero (y cancela) |
| `single()` | El único (falla si hay 0 o más de 1) |
| `toList()` / `toSet()` | Todos juntos |
| `reduce { }` / `fold(i) { }` | Un valor combinado |
| `count()` | Cuántos hay |
| `launchIn(scope)` | Lo recoge en otra corrutina (ver módulo 6) |

```kotlin
val total = flowOf(18000, 6000, 25000).fold(0) { a, b -> a + b }   // 49000
val primero = pedidosFlow.first()                                    // muy usado con DataStore
```

> Cada valor recorre **toda** la cadena (filter → map → collect) **antes** de que salga el siguiente. No es como las listas, que hacen todo el `filter` y luego todo el `map`.

---

## 4. Módulo 3: errores y contexto

### 4.1 `catch`

El operador `catch` atrapa los errores de **lo que está arriba** de él (no de lo que está abajo) y puede emitir un valor de respaldo:

```kotlin
fun menuRemoto(): Flow<List<String>> = flow {
    emit(listOf("Ajiaco"))
    throw IOException("Sin internet")
}

menuRemoto()
    .catch { e ->
        println("Error: ${e.message}")
        emit(listOf("Menú guardado"))      // respaldo
    }
    .collect { println(it) }
```

```text
[Ajiaco]
Error: Sin internet
[Menú guardado]
```

> Un `catch` **no** atrapa errores del `collect { }` de abajo. Si quieres atraparlos, mueve el código a un `onEach { }` **antes** del `catch` y termina con `.collect()`.

### 4.2 `onStart`, `onCompletion`, `onEmpty`

```kotlin
cargarPedidos()
    .onStart { emit(emptyList()); println("Empezando…") }   // antes del primer valor
    .onEmpty { emit(listOf("Sin pedidos")) }                  // si terminó sin emitir nada
    .onCompletion { causa -> println("Fin. ¿Error? ${causa != null}") }  // como un finally
    .collect { println(it) }
```

### 4.3 `retry` y `retryWhen`

Vuelven a ejecutar el Flow **desde el principio** si falla:

```kotlin
api.menuFlow()
    .retry(3) { e -> e is IOException }          // hasta 3 veces, solo si es error de red

api.menuFlow()
    .retryWhen { e, intento ->
        if (e is IOException && intento < 3) {
            delay(1000L * (intento + 1))          // espera 1 s, 2 s, 3 s
            true
        } else false
    }
```

### 4.4 `flowOn`: en qué hilo trabaja el productor

`flowOn(Dispatchers.IO)` hace que **lo de arriba** se ejecute en ese dispatcher; lo de abajo (el `collect`) sigue en el suyo:

```kotlin
fun leerArchivoGrande(): Flow<String> = flow {
    File("pedidos.csv").useLines { lineas -> lineas.forEach { emit(it) } }   // lectura de disco
}.flowOn(Dispatchers.IO)                    // ← la lectura en IO

// en el ViewModel (Main)
leerArchivoGrande().map { parsear(it) }.collect { ... }   // esto en Main
```

`flowOn` parte el Flow en dos corrutinas unidas por un canal: el productor puede **adelantarse** al consumidor.

> **Nunca** cambies de hilo con `withContext` alrededor de un `emit`: da `IllegalStateException: Flow invariant is violated`. Para eso está `flowOn`.

---

## 5. Módulo 4: `StateFlow` y `SharedFlow` (flows calientes)

Los `flow { }` son **fríos**: nada pasa sin `collect` y cada uno empieza de cero. Los **calientes** existen y emiten **aunque nadie escuche**, y todos los que escuchan comparten los mismos valores.

| | `StateFlow` | `SharedFlow` |
|---|---|---|
| Para | **Estado**: lo que se ve en la pantalla | **Eventos**: "mostrar snackbar", "navegar" |
| Valor inicial | **Obligatorio** | No tiene |
| Leer el actual | `.value` | No (solo `replayCache`) |
| Valores repetidos | Los **ignora** (`a == b` → no emite) | Los emite todos |
| Si llegas tarde | Recibes el **último** valor | Recibes los últimos `replay` (por defecto **0**: te los pierdes) |
| Termina | Nunca | Nunca |

### 5.1 `StateFlow`

```kotlin
val contador = MutableStateFlow(0)       // mutable: se puede cambiar
val soloLectura: StateFlow<Int> = contador.asStateFlow()

contador.value = 1                      // asignar
contador.update { it + 1 }              // cambiar a partir del anterior (seguro con varios hilos)
println(contador.value)                 // 2
```

Dos comportamientos importantes:

```kotlin
val estado = MutableStateFlow(0)

// 1. Ignora valores iguales
estado.value = 5
estado.value = 5          // no emite: es igual

// 2. Conflación: si cambias muy rápido, quien escucha puede ver solo el último
launch { estado.collect { println("Veo $it") } }
estado.value = 1; estado.value = 2; estado.value = 3    // puede imprimir solo "Veo 3"
```

> Por eso el estado debe ser **inmutable** (`data class` + `copy`). Si cambias una propiedad **dentro** del objeto, `StateFlow` compara el objeto consigo mismo, ve que es "igual" y no emite. La pantalla no se entera.

### 5.2 `SharedFlow`

```kotlin
val eventos = MutableSharedFlow<String>()          // replay = 0

launch { eventos.collect { println("Evento: $it") } }
eventos.emit("Pedido listo")                        // suspend: espera a los que escuchan
eventos.tryEmit("Otro")                             // no suspende; puede fallar si no hay buffer
```

```kotlin
MutableSharedFlow<String>(
    replay = 1,                            // los nuevos reciben el último
    extraBufferCapacity = 10,              // espacio para no suspender al emitir
    onBufferOverflow = BufferOverflow.DROP_OLDEST
)
```

> **Eventos de una sola vez en Android:** un `SharedFlow` sin `replay` pierde el evento si la pantalla no está escuchando en ese momento (por ejemplo, durante una rotación). Por eso en tus pantallas el mensaje del snackbar vive **en el estado** y el ViewModel tiene un `mensajeMostrado()`. Es lo que recomienda Google.

---

## 6. Módulo 5: combinar flows

### 6.1 `combine`: el último de cada uno

Cada vez que **cualquiera** emite, combina los **últimos** valores de todos:

```kotlin
val busqueda = MutableStateFlow("")
val categoria = MutableStateFlow("Todas")
val menu = flowOf(listaDePlatos)

val visibles: Flow<List<Plato>> = combine(menu, busqueda, categoria) { platos, texto, cat ->
    platos.filter { p ->
        p.nombre.contains(texto, ignoreCase = true) && (cat == "Todas" || p.categoria == cat)
    }
}
```

> `combine` **no emite nada** hasta que **todos** sus flows han emitido al menos una vez. Si uno tarda, dale un valor inicial con `onStart { emit(...) }`.

### 6.2 `zip`: por parejas

Empareja el 1.º con el 1.º, el 2.º con el 2.º... y termina cuando se acaba el más corto:

```kotlin
val platos = flowOf("Ajiaco", "Arepa", "Bandeja")
val mesas = flowOf(3, 5)
platos.zip(mesas) { p, m -> "$p → mesa $m" }.collect(::println)
// Ajiaco → mesa 3
// Arepa → mesa 5
```

### 6.3 `merge`: todos en uno

```kotlin
merge(pedidosLocal, pedidosWeb, pedidosApp).collect { nuevoPedido -> ... }
```

### 6.4 `flatMapLatest`: cambiar de Flow

Por cada valor de arriba, crea un **Flow nuevo** y **cancela el anterior**. Perfecto cuando un valor decide **qué** escuchar:

```kotlin
val mesaElegida = MutableStateFlow(1)

val pedidosDeLaMesa: Flow<List<Pedido>> = mesaElegida.flatMapLatest { mesa ->
    dao.pedidosDeMesa(mesa)          // un Flow de Room distinto por cada mesa
}
```

Si el usuario cambia de la mesa 1 a la 2, deja de escuchar la 1 y empieza con la 2.

| Variante | Si llega otro valor mientras el Flow interior sigue vivo… |
|---|---|
| `flatMapLatest` | Cancela el anterior (lo normal en pantallas) |
| `flatMapConcat` | Espera a que termine el anterior |
| `flatMapMerge` | Los deja correr a la vez |

---

## 7. Módulo 6: Flow en Android

### 7.1 De dónde vienen los Flows en una app

| Fuente | Ejemplo |
|---|---|
| Room | `@Query("SELECT ...") fun pedidos(): Flow<List<Pedido>>` (emite cada vez que cambia la tabla) |
| DataStore | `dataStore.data.map { it[CLAVE] }` |
| Tu ViewModel | `MutableStateFlow(UiState())` |
| Callbacks del sistema | Ubicación, sensores, Bluetooth con `callbackFlow` |
| WorkManager | `getWorkInfosForUniqueWorkFlow(...)` |
| Compose | `snapshotFlow { listState.firstVisibleItemIndex }` |

### 7.2 Del repositorio a la pantalla: `stateIn`

La pantalla necesita un `StateFlow` (tiene valor siempre). Un Flow frío de Room se convierte con `stateIn`:

```kotlin
@HiltViewModel
class PedidosViewModel @Inject constructor(repo: PedidosRepository) : ViewModel() {

    val pedidos: StateFlow<List<Pedido>> = repo.pedidos()
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = emptyList()
        )
}
```

| `started` | Empieza a recoger… | Para… |
|---|---|---|
| `WhileSubscribed(5_000)` | Cuando la pantalla escucha | 5 s después de que deja de escuchar (sobrevive a una rotación). **El recomendado** |
| `Eagerly` | Ya, al crear el ViewModel | Nunca |
| `Lazily` | Con el primer suscriptor | Nunca |

### 7.3 Recoger en Compose

```kotlin
@Composable
fun PedidosScreen(viewModel: PedidosViewModel = hiltViewModel()) {
    val pedidos by viewModel.pedidos.collectAsStateWithLifecycle()
    LazyColumn { items(pedidos) { Text(it.plato) } }
}
```

`collectAsStateWithLifecycle()` (de `lifecycle-runtime-compose`) deja de recoger cuando la app pasa a segundo plano. Junto con `WhileSubscribed(5_000)`, la consulta de Room se para sola cuando no hace falta.

### 7.4 Recoger dentro del ViewModel

```kotlin
init {
    repo.pedidosNuevos()
        .onEach { p -> _ui.update { it.copy(ultimo = p) } }
        .catch { e -> _ui.update { it.copy(error = e.message) } }
        .launchIn(viewModelScope)           // = viewModelScope.launch { ...collect() }
}
```

### 7.5 Un buscador: `debounce`

`debounce(300)` espera a que el usuario **deje de escribir** 300 ms antes de dejar pasar el texto. Así no buscas en cada letra:

```kotlin
val texto = MutableStateFlow("")

val resultados = texto
    .debounce(300)
    .map { it.trim() }
    .distinctUntilChanged()                   // "aji" y "aji " son lo mismo
    .flatMapLatest { q -> if (q.length < 2) flowOf(emptyList()) else repo.buscar(q) }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
```

### 7.6 Compose → Flow: `snapshotFlow`

Convierte un estado de Compose en un Flow. Útil para reaccionar al scroll:

```kotlin
LaunchedEffect(listState) {
    snapshotFlow { listState.firstVisibleItemIndex > 0 }
        .distinctUntilChanged()
        .collect { mostrarBotonSubir = it }
}
```

---

## 8. Módulo 7: avanzado

### 8.1 `callbackFlow`: de callbacks a Flow

Muchas APIs de Android avisan con *callbacks* (ubicación, sensores, Bluetooth, Firebase). `callbackFlow` las convierte en un Flow:

```kotlin
fun SensorManager.lecturas(tipo: Int): Flow<FloatArray> = callbackFlow {
    val escucha = object : SensorEventListener {
        override fun onSensorChanged(e: SensorEvent) { trySend(e.values.clone()) }
        override fun onAccuracyChanged(s: Sensor, a: Int) {}
    }
    registerListener(escucha, getDefaultSensor(tipo), SensorManager.SENSOR_DELAY_UI)

    awaitClose { unregisterListener(escucha) }     // OBLIGATORIO: al cancelar, limpiar
}
```

| Pieza | Para |
|---|---|
| `trySend(x)` | Enviar desde el callback (no es `suspend`) |
| `close()` / `close(error)` | Terminar el Flow (normal o con error) |
| `awaitClose { }` | Mantener vivo el Flow hasta que lo cancelen, y limpiar al final |

Lo usas en [Sensores](35-sensores.md), [Mapas](34-mapas-ubicacion.md) y [Bluetooth](28-bluetooth.md).

### 8.2 Cuando el productor es más rápido: `buffer`, `conflate`, `collectLatest`

```kotlin
val rapido = flow { repeat(5) { emit(it); delay(100) } }

// Normal: cada valor espera a que el anterior se procese (5 × (100 + 300) ms)
rapido.collect { delay(300); println(it) }

// buffer: el productor no espera; los valores hacen cola
rapido.buffer().collect { delay(300); println(it) }          // 0 1 2 3 4, más rápido

// conflate: si el consumidor va lento, se salta los intermedios y procesa el último
rapido.conflate().collect { delay(300); println(it) }        // 0 2 4 (por ejemplo)

// collectLatest: si llega uno nuevo, CANCELA el procesamiento del anterior
rapido.collectLatest { delay(300); println(it) }             // solo 4
```

| Operador | Si llega un valor nuevo mientras procesas otro… | Ejemplo |
|---|---|---|
| (nada) | El productor espera | Lo normal |
| `buffer()` | Se guarda en cola | Descargas que no se pueden perder |
| `conflate()` | Se queda solo el más reciente | Sensores, ubicación, progreso |
| `collectLatest { }` | Cancela lo que estabas haciendo y empieza con el nuevo | Buscador, cambiar de cámara |

### 8.3 Compartir un Flow frío: `shareIn`

Si dos pantallas recogen el mismo `callbackFlow` de ubicación, se registran **dos** escuchas en el GPS. Con `shareIn` se comparte uno solo:

```kotlin
@Singleton
class UbicacionRepository @Inject constructor(..., @ApplicationScope scope: CoroutineScope) {
    val ubicacion: SharedFlow<Location> = cliente.ubicaciones()
        .shareIn(scope, SharingStarted.WhileSubscribed(5_000), replay = 1)
}
```

`stateIn` es lo mismo pero devuelve un `StateFlow` (necesita valor inicial).

### 8.4 `channelFlow`: emitir desde varias corrutinas

`flow { }` no permite `emit` desde otra corrutina. `channelFlow` sí:

```kotlin
fun cargarTodo(): Flow<String> = channelFlow {
    launch { send("Menú: " + api.menu()) }
    launch { send("Promos: " + api.promos()) }     // llegan en el orden en que terminen
}
```

### 8.5 Tiempo: `timeout`, `sample`, `throttle`

```kotlin
flujo.timeout(5.seconds)                    // error si pasan 5 s sin valores
ubicaciones.sample(2_000)                   // un valor cada 2 s como máximo (el último del periodo)
```

---

## 9. Módulo 8: probar Flows con Turbine

```kotlin
// build.gradle.kts
testImplementation("app.cash.turbine:turbine:1.2.1")
testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.10.2")
```

```kotlin
@Test
fun cuentaAtras_emite_de_3_a_0() = runTest {
    cuentaAtras(3).test {
        assertEquals(3, awaitItem())
        assertEquals(2, awaitItem())
        assertEquals(1, awaitItem())
        assertEquals(0, awaitItem())
        awaitComplete()
    }
}

@Test
fun buscador_filtra() = runTest {
    val vm = MenuViewModel(RepoFalso())
    vm.resultados.test {
        assertEquals(emptyList<Plato>(), awaitItem())   // valor inicial
        vm.buscar("aji")
        advanceTimeBy(301)                               // pasa el debounce (tiempo virtual)
        assertEquals(listOf("Ajiaco"), awaitItem().map { it.nombre })
        cancelAndIgnoreRemainingEvents()
    }
}
```

`runTest` usa **tiempo virtual**: los `delay` y `debounce` no esperan de verdad.

---

## 10. Proyecto: buscador en vivo del menú (MVVM + Hilt)

Una pantalla con:

- Un campo de búsqueda con `debounce`.
- Chips de categoría y un switch "Solo disponibles".
- Orden por nombre o precio.
- Contador de resultados y "cargando" mientras busca.
- Un mensaje de una sola vez al añadir al pedido.

```
data/menu/
├── Plato.kt
└── MenuRepository.kt
presentation/menu/
├── MenuUiState.kt
├── MenuViewModel.kt
└── MenuScreen.kt
```

### `data/menu/MenuRepository.kt`

En la app real, `platos()` vendría de Room (`Flow<List<Plato>>`). Aquí simulamos una base de datos que tarda y que cambia la disponibilidad con el tiempo:

```kotlin
data class Plato(val id: Int, val nombre: String, val categoria: String, val precio: Int, val disponible: Boolean)

@Singleton
class MenuRepository @Inject constructor() {

    private val base = MutableStateFlow(
        listOf(
            Plato(1, "Ajiaco", "Sopas", 18000, true),
            Plato(2, "Sancocho", "Sopas", 16000, true),
            Plato(3, "Bandeja paisa", "Fuertes", 25000, true),
            Plato(4, "Arepa de huevo", "Entradas", 6000, false),
            Plato(5, "Empanadas", "Entradas", 5000, true),
            Plato(6, "Limonada de coco", "Bebidas", 7000, true),
            Plato(7, "Lulada", "Bebidas", 6500, true),
        )
    )

    /** Como un @Query de Room: emite cada vez que cambia la tabla. */
    fun platos(): Flow<List<Plato>> = base.onEach { delay(200) }   // simula la lectura

    fun categorias(): Flow<List<String>> = base.map { l -> listOf("Todas") + l.map { it.categoria }.distinct() }

    suspend fun cambiarDisponible(id: Int) {
        base.update { l -> l.map { if (it.id == id) it.copy(disponible = !it.disponible) else it } }
    }
}
```

### `presentation/menu/MenuUiState.kt`

```kotlin
enum class Orden(val texto: String) { NOMBRE("Nombre"), PRECIO_ASC("Más baratos"), PRECIO_DESC("Más caros") }

data class Filtros(
    val texto: String = "",
    val categoria: String = "Todas",
    val soloDisponibles: Boolean = false,
    val orden: Orden = Orden.NOMBRE
)

data class MenuUiState(
    val filtros: Filtros = Filtros(),
    val categorias: List<String> = listOf("Todas"),
    val platos: List<Plato> = emptyList(),
    val buscando: Boolean = true,
    val pedido: List<Plato> = emptyList(),
    val mensaje: String? = null
) {
    val totalPedido: Int get() = pedido.sumOf { it.precio }
}
```

### `presentation/menu/MenuViewModel.kt`

```kotlin
@OptIn(FlowPreview::class, ExperimentalCoroutinesApi::class)
@HiltViewModel
class MenuViewModel @Inject constructor(
    private val repo: MenuRepository
) : ViewModel() {

    // 1. Lo que cambia el usuario
    private val filtros = MutableStateFlow(Filtros())
    private val pedido = MutableStateFlow<List<Plato>>(emptyList())
    private val mensaje = MutableStateFlow<String?>(null)
    private val buscando = MutableStateFlow(true)

    // 2. El texto con debounce; el resto de filtros, al instante
    private val filtrosEfectivos: Flow<Filtros> = filtros
        .map { it.copy(texto = "") }                          // filtros sin el texto
        .distinctUntilChanged()
        .combine(
            filtros.map { it.texto.trim() }.debounce(300).distinctUntilChanged()
        ) { f, texto -> f.copy(texto = texto) }

    // 3. Resultados: cada cambio de filtros vuelve a "consultar"
    private val resultados: Flow<List<Plato>> = filtrosEfectivos
        .onEach { buscando.value = true }
        .flatMapLatest { f ->
            repo.platos().map { lista -> aplicar(lista, f) }
        }
        .onEach { buscando.value = false }
        .catch { e -> mensaje.value = "Error: ${e.message}"; emit(emptyList()) }

    // 4. Todo junto en un único estado para la pantalla
    val ui: StateFlow<MenuUiState> = combine(
        filtros, repo.categorias(), resultados, buscando, combine(pedido, mensaje, ::Pair)
    ) { f, cats, platos, cargando, (ped, msg) ->
        MenuUiState(f, cats, platos, cargando, ped, msg)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), MenuUiState())

    private fun aplicar(lista: List<Plato>, f: Filtros): List<Plato> = lista
        .asSequence()
        .filter { f.texto.isEmpty() || it.nombre.contains(f.texto, ignoreCase = true) }
        .filter { f.categoria == "Todas" || it.categoria == f.categoria }
        .filter { !f.soloDisponibles || it.disponible }
        .let { s ->
            when (f.orden) {
                Orden.NOMBRE -> s.sortedBy { it.nombre }
                Orden.PRECIO_ASC -> s.sortedBy { it.precio }
                Orden.PRECIO_DESC -> s.sortedByDescending { it.precio }
            }
        }
        .toList()

    // 5. Acciones
    fun buscar(texto: String) = filtros.update { it.copy(texto = texto) }
    fun categoria(c: String) = filtros.update { it.copy(categoria = c) }
    fun soloDisponibles(si: Boolean) = filtros.update { it.copy(soloDisponibles = si) }
    fun ordenar(o: Orden) = filtros.update { it.copy(orden = o) }

    fun agregar(p: Plato) {
        if (!p.disponible) { mensaje.value = "${p.nombre} está agotado"; return }
        pedido.update { it + p }
        mensaje.value = "${p.nombre} añadido"
    }

    fun cambiarDisponible(p: Plato) = viewModelScope.launch { repo.cambiarDisponible(p.id) }

    fun mensajeMostrado() { mensaje.value = null }
}
```

Lo que hace cada pieza:

| Pieza | Por qué |
|---|---|
| `debounce(300)` solo en el texto | Los chips y el switch responden al instante; el texto espera a que dejes de escribir |
| `distinctUntilChanged` | No repetir la búsqueda si nada cambió |
| `flatMapLatest` | Si cambias el filtro mientras "consulta", cancela la consulta vieja |
| `repo.platos()` dentro | Si cambia la disponibilidad en la "base de datos", la lista se actualiza sola |
| `combine` de todo + `stateIn` | Un único `StateFlow<MenuUiState>` para la pantalla |
| `WhileSubscribed(5_000)` | Al salir de la pantalla, todo se para a los 5 s |
| `mensaje` en el estado | El evento no se pierde en una rotación |

> `combine` acepta hasta 5 flows con lambda tipada. Para más, agrúpalos (como `pedido` y `mensaje` en un `Pair`) o usa la versión que recibe una lista.

### Paso a paso: qué hace cada línea del ViewModel

La idea general primero: este ViewModel es una **tubería**. Arriba están las cosas que cambia el usuario (filtros, pedido…), en el medio se transforman, y abajo sale **un solo estado** (`ui`) que la pantalla dibuja. La pantalla nunca calcula nada: solo lee `ui` y llama a las acciones.

![Tubería del buscador: filtros se divide en rama A y rama B, combine las junta, flatMapLatest consulta, y todo se junta en ui para la pantalla](../assets/img/flow-buscador-tuberia.svg)

> **Cómo leer los diagramas de abajo (diagramas de canicas).** Cada línea horizontal es un Flow y el tiempo avanza hacia la derecha. Cada canica es un valor que emite. La barra oscura es el operador. Lo que sale debajo de la barra es lo que ese operador deja pasar. Una canica gris punteada es un valor que **no** pasa, una ✕ es un error o una cancelación, y una raya vertical `|` es el final del Flow.

#### El encabezado

```kotlin
@OptIn(FlowPreview::class, ExperimentalCoroutinesApi::class)
@HiltViewModel
class MenuViewModel @Inject constructor(private val repo: MenuRepository) : ViewModel()
```

- `@OptIn(…)`: `debounce` está marcado como *preview* y `flatMapLatest` como *experimental*. Con `@OptIn` le dices a Kotlin "sé que pueden cambiar, úsalas igual". Sin esto sale una advertencia.
- `@HiltViewModel` + `@Inject constructor`: Hilt crea el ViewModel y le pasa el `MenuRepository` solo. En la pantalla lo pides con `hiltViewModel()`, nunca con `MenuViewModel(repo)`.
- `: ViewModel()`: sobrevive a la rotación y te da `viewModelScope`.

#### 1. Las cajas que cambia el usuario

```kotlin
private val filtros = MutableStateFlow(Filtros())
private val pedido = MutableStateFlow<List<Plato>>(emptyList())
private val mensaje = MutableStateFlow<String?>(null)
private val buscando = MutableStateFlow(true)
```

Cuatro `MutableStateFlow`: cajas que **siempre tienen un valor** y avisan cuando cambian.

| Caja | Guarda | Valor inicial |
|---|---|---|
| `filtros` | Texto, categoría, solo disponibles, orden | `Filtros()` (los valores por defecto de la data class) |
| `pedido` | Los platos que el cliente añadió | Lista vacía |
| `mensaje` | Un aviso para el Snackbar | `null` = no hay aviso |
| `buscando` | Si está cargando | `true`: al abrir todavía no hay resultados |

Son `private` porque solo el ViewModel las cambia. La pantalla las ve a través de `ui`.

#### 2. Rama A: los filtros sin el texto, al instante

El problema: si el usuario escribe "ajiaco", sin cuidado filtrarías 6 veces (a, aj, aji…). Pero cuando toca una categoría, quiere el cambio **ya**. Por eso `filtros` se divide en dos ramas que luego se vuelven a juntar.

```kotlin
filtros
    .map { it.copy(texto = "") }
    .distinctUntilChanged()
```

![Diagrama de canicas: map pone el texto vacío y distinctUntilChanged deja pasar solo los filtros distintos](../assets/img/flow-map-distinct.svg)

- **`map { it.copy(texto = "") }`** transforma cada valor: copia los filtros con el texto vacío. Uno entra, uno sale.
- **`distinctUntilChanged()`** deja pasar un valor solo si es **distinto del anterior** (compara con `==`, que en una `data class` compara todos los campos). Como el texto siempre es `""`, escribir produce valores iguales y se descartan. Cambiar la categoría sí produce un valor distinto, y pasa al instante.

#### 3. Rama B: solo el texto, con espera

```kotlin
filtros.map { it.texto.trim() }.debounce(300).distinctUntilChanged()
```

![Diagrama de canicas: debounce de 300 ms convierte a, aj, aji en un solo aji; distinctUntilChanged descarta el segundo aji](../assets/img/flow-debounce.svg)

- **`map { it.texto.trim() }`** se queda solo con el texto, sin espacios a los lados.
- **`debounce(300)`** es un cronómetro. Cada valor nuevo lo reinicia. Solo cuando pasan **300 ms sin valores nuevos**, deja pasar el último. Por eso "a", "aj", "aji" escritos rápido producen un solo "aji".
- **`distinctUntilChanged()`** evita repetir. Si el usuario escribe un espacio al final, `trim` lo deja igual ("aji") y no se vuelve a buscar.

#### 4. `combine`: juntar las dos ramas

```kotlin
    .combine(
        filtros.map { it.texto.trim() }.debounce(300).distinctUntilChanged()
    ) { f, texto -> f.copy(texto = texto) }
```

Aquí hay **dos** flows, aunque dentro del paréntesis solo se vea uno. Este `.combine(…)` es una **función de extensión**: se llama *sobre* el flow de la izquierda del punto (la rama A, que viene encadenada desde arriba) y recibe el otro como parámetro (la rama B).

```kotlin
ramaA.combine(ramaB) { f, texto -> … }
//  ↑            ↑
//  1.er flow    2.º flow
```

- `f` es el último valor de la **rama A**: un `Filtros` con `texto = ""`.
- `texto` es el último valor de la **rama B**: un `String`.

Los nombres los eliges tú. Kotlin los asigna **por orden**: el primero del lambda es el valor del flow de la izquierda y el segundo, el del flow de dentro. Es como `5.plus(3)`, que usa el `5` aunque dentro del paréntesis solo esté el `3`.

![Diagrama de canicas: combine junta el último valor de la rama A y de la rama B cada vez que cualquiera emite](../assets/img/flow-combine.svg)

**`combine`** emite cada vez que **cualquiera** de las dos ramas emite, y junta el último valor de cada una: `f.copy(texto = texto)` arma los filtros completos. Así la categoría responde al instante y el texto con 300 ms de espera. Al principio no emite nada hasta que **las dos** ramas han emitido una vez.

> `ramaA.combine(ramaB) { … }` y `combine(ramaA, ramaB) { … }` hacen lo mismo. La primera forma es cómoda cuando vienes encadenando operadores. La segunda se usa más abajo en `ui`, donde son 5 flows y se leen mejor todos juntos.

#### 5. Los resultados: `onEach`, `flatMapLatest` y `catch`

```kotlin
private val resultados: Flow<List<Plato>> = filtrosEfectivos
    .onEach { buscando.value = true }
    .flatMapLatest { f -> repo.platos().map { lista -> aplicar(lista, f) } }
    .onEach { buscando.value = false }
    .catch { e -> mensaje.value = "Error: ${e.message}"; emit(emptyList()) }
```

![Diagrama de canicas: flatMapLatest cancela la consulta del primer filtro cuando llega el segundo; onEach pone buscando en true y luego en false](../assets/img/flow-flatmaplatest.svg)

- **`onEach { buscando.value = true }`** hace algo con cada valor **sin cambiarlo**. Llegaron filtros nuevos, así que se marca "cargando".
- **`flatMapLatest { f -> … }`**: por cada filtro abre un **Flow nuevo**, que es la consulta. `repo.platos()` emite la lista de platos (en una app real, desde Room, que vuelve a emitir cuando cambia la tabla), y `.map { aplicar(it, f) }` la filtra y ordena con `f`. Si llega otro filtro mientras tanto, **cancela** la consulta vieja y empieza la nueva. Nunca llegan a la pantalla resultados de una búsqueda que ya no importa.
- Como la consulta sigue **abierta**, si cambia la disponibilidad de un plato en la base de datos, la lista se actualiza sola, sin buscar de nuevo.
- **`onEach { buscando.value = false }`**: llegó una lista, así que se quita el "cargando".

| Variante | Si llega otro valor mientras la consulta sigue viva… |
|---|---|
| `flatMapLatest` | Cancela la anterior (lo normal en pantallas) |
| `flatMapConcat` | Hace cola: espera a que termine la anterior |
| `flatMapMerge` | Deja correr las dos a la vez y mezcla resultados |

![Diagrama de canicas: catch convierte el error en una lista vacía y después el flujo termina](../assets/img/flow-catch.svg)

- **`catch { … }`** atrapa una excepción de **arriba** (de cualquier operador anterior), pone el mensaje de error y emite una lista vacía para que la pantalla no se quede colgada. Ojo: después del error el Flow **termina**, y la búsqueda deja de funcionar hasta que se vuelva a crear el ViewModel. Para que sobreviva, pon el `catch` **dentro** del `flatMapLatest` (ejercicio 7).

#### 6. Todo junto en un solo estado: `combine` de 5 y `stateIn`

```kotlin
val ui: StateFlow<MenuUiState> = combine(
    filtros, repo.categorias(), resultados, buscando, combine(pedido, mensaje, ::Pair)
) { f, cats, platos, cargando, (ped, msg) ->
    MenuUiState(f, cats, platos, cargando, ped, msg)
}.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), MenuUiState())
```

- `combine` de varios flows: cada vez que **cualquiera** cambia, toma el último valor de todos y construye un `MenuUiState` nuevo.
- `filtros` entra **directo, sin debounce**. Así el `TextField` muestra cada letra al instante, aunque la búsqueda espere 300 ms.
- **¿Por qué `combine(pedido, mensaje, ::Pair)`?** La versión de `combine` con un parámetro por flow, bien tipado, llega hasta **5**. Aquí hay 6 cosas, así que dos se juntan en un `Pair` para quedar en 5. `::Pair` es una referencia al constructor: equivale a `{ p, m -> Pair(p, m) }`.
- `(ped, msg)` **desestructura** ese `Pair` en dos variables, directamente en los parámetros del lambda.

![Línea de tiempo de stateIn con WhileSubscribed de 5 segundos: sigue trabajando al rotar y se apaga 5 segundos después de pasar a segundo plano](../assets/img/flow-statein.svg)

**`stateIn(…)`** convierte el `Flow` en un `StateFlow`, que la pantalla lee con `collectAsStateWithLifecycle()`:

- `viewModelScope`: la tubería vive mientras viva el ViewModel.
- `WhileSubscribed(5_000)`: solo trabaja mientras alguien la observa. Cuando la pantalla deja de mirar, espera **5 segundos** antes de apagarse. Una rotación dura menos que eso, así que no se repite nada. En segundo plano se apaga y no gasta batería.
- `MenuUiState()`: el valor inicial mientras llega el primero de verdad.

#### 7. `aplicar`: filtrar y ordenar con una secuencia

```kotlin
private fun aplicar(lista: List<Plato>, f: Filtros): List<Plato> = lista
    .asSequence()
    .filter { f.texto.isEmpty() || it.nombre.contains(f.texto, ignoreCase = true) }
    .filter { f.categoria == "Todas" || it.categoria == f.categoria }
    .filter { !f.soloDisponibles || it.disponible }
    .let { s ->
        when (f.orden) {
            Orden.NOMBRE -> s.sortedBy { it.nombre }
            Orden.PRECIO_ASC -> s.sortedBy { it.precio }
            Orden.PRECIO_DESC -> s.sortedByDescending { it.precio }
        }
    }
    .toList()
```

- `asSequence()` pasa los platos **uno por uno** por todos los filtros, sin crear una lista intermedia en cada paso.
- Los tres `filter` usan el mismo truco: "**si el filtro está apagado, deja pasar todo; si está encendido, comprueba**". Sin texto, pasa. Con "Todas", pasa. Sin el switch, pasa.
- `let { s -> when (…) }` toma la secuencia ya filtrada y elige cómo ordenarla. El `when` no necesita `else` porque cubre todo el `enum`: si mañana añades `Orden.POPULAR`, el compilador te avisa.
- `toList()`: hasta aquí la secuencia no había hecho nada (es *perezosa*). Esta línea ejecuta todo y devuelve la lista.

#### 8. Las acciones

```kotlin
fun buscar(texto: String) = filtros.update { it.copy(texto = texto) }
fun categoria(c: String) = filtros.update { it.copy(categoria = c) }
fun soloDisponibles(si: Boolean) = filtros.update { it.copy(soloDisponibles = si) }
fun ordenar(o: Orden) = filtros.update { it.copy(orden = o) }
```

- `update { }` toma el valor actual, lo cambia y lo guarda de forma **segura entre hilos**. Es mejor que `filtros.value = filtros.value.copy(…)`, que puede perder un cambio si llegan dos a la vez.
- Estas funciones **solo** cambian `filtros`. Todo lo demás (debounce, consulta, nuevo `ui`) pasa solo, por la tubería.

```kotlin
fun agregar(p: Plato) {
    if (!p.disponible) { mensaje.value = "${p.nombre} está agotado"; return }
    pedido.update { it + p }
    mensaje.value = "${p.nombre} añadido"
}
```

- Si está agotado, avisa y sale con `return`.
- `it + p` crea una lista **nueva** con el plato al final. No modifica la anterior, y por eso el `StateFlow` detecta el cambio.

```kotlin
fun cambiarDisponible(p: Plato) = viewModelScope.launch { repo.cambiarDisponible(p.id) }
fun mensajeMostrado() { mensaje.value = null }
```

- `cambiarDisponible` guarda el cambio en el repositorio y **no toca ningún estado a mano**: `repo.platos()` vuelve a emitir y la consulta abierta del paso 5 refresca la pantalla.
- `mensajeMostrado` la llama la pantalla después de mostrar el Snackbar, para que no vuelva a salir al rotar.

#### De punta a punta: el usuario escribe "aji"

1. `buscar()` se llama 3 veces y `filtros` cambia 3 veces.
2. `ui` se actualiza 3 veces con el texto, así que el campo muestra cada letra.
3. La **rama A** no deja pasar nada, porque solo cambió el texto.
4. La **rama B** espera 300 ms de silencio y deja pasar "aji" **una vez**.
5. `combine` arma `Filtros(texto = "aji", …)`.
6. `buscando = true`, después `flatMapLatest` consulta y filtra, y después `buscando = false`.
7. `ui` sale con la lista nueva y la pantalla se redibuja.

### `presentation/menu/MenuScreen.kt`

```kotlin
@Composable
fun MenuScreen(viewModel: MenuViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(ui.mensaje) {
        ui.mensaje?.let { snackbar.showSnackbar(it); viewModel.mensajeMostrado() }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            if (ui.pedido.isNotEmpty()) {
                BottomAppBar {
                    Text("${ui.pedido.size} platos · $ %,d".format(ui.totalPedido), Modifier.padding(16.dp))
                }
            }
        }
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(horizontal = 16.dp)) {

            OutlinedTextField(
                value = ui.filtros.texto,
                onValueChange = viewModel::buscar,
                leadingIcon = { Icon(Icons.Default.Search, null) },
                trailingIcon = {
                    if (ui.buscando) CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
                },
                placeholder = { Text("Buscar plato…") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp)
            )

            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                items(ui.categorias) { c ->
                    FilterChip(
                        selected = ui.filtros.categoria == c,
                        onClick = { viewModel.categoria(c) },
                        label = { Text(c) }
                    )
                }
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                Switch(ui.filtros.soloDisponibles, viewModel::soloDisponibles)
                Text("Solo disponibles", Modifier.padding(start = 8.dp).weight(1f))
                var abierto by remember { mutableStateOf(false) }
                Box {
                    TextButton(onClick = { abierto = true }) { Text(ui.filtros.orden.texto) }
                    DropdownMenu(abierto, { abierto = false }) {
                        Orden.entries.forEach { o ->
                            DropdownMenuItem(text = { Text(o.texto) }, onClick = { viewModel.ordenar(o); abierto = false })
                        }
                    }
                }
            }

            Text("${ui.platos.size} resultados", style = MaterialTheme.typography.labelMedium)

            LazyColumn(Modifier.weight(1f)) {
                items(ui.platos, key = { it.id }) { p ->
                    ListItem(
                        headlineContent = { Text(p.nombre) },
                        supportingContent = { Text("${p.categoria} · $ %,d".format(p.precio)) },
                        trailingContent = {
                            Row {
                                IconButton(onClick = { viewModel.cambiarDisponible(p) }) {
                                    Icon(
                                        if (p.disponible) Icons.Default.CheckCircle else Icons.Default.Block,
                                        contentDescription = if (p.disponible) "Disponible" else "Agotado",
                                        tint = if (p.disponible) Color(0xFF188038) else MaterialTheme.colorScheme.error
                                    )
                                }
                                IconButton(onClick = { viewModel.agregar(p) }) { Icon(Icons.Default.AddShoppingCart, "Añadir") }
                            }
                        },
                        modifier = Modifier.animateItem()
                    )
                }
            }
        }
    }
}
```

Prueba esto en la app y observa el Flow en acción:

1. Escribe "a" rápido y luego "aji": solo se busca una vez, cuando paras.
2. Toca un chip: el cambio es inmediato (sin `debounce`).
3. Marca "Solo disponibles" y toca el icono de un plato para agotarlo: desaparece de la lista sola, porque `repo.platos()` emitió de nuevo.
4. Gira el teléfono: el texto, los filtros y el pedido siguen ahí; el snackbar no se repite.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Crear un Flow | `flow { emit(x) }`, `flowOf(...)`, `lista.asFlow()` |
| Recibir valores | `collect { }`, `first()`, `toList()` |
| Transformar / filtrar | `map`, `filter`, `transform`, `scan`, `distinctUntilChanged` |
| Errores | `catch { emit(respaldo) }`, `retry`, `onCompletion` |
| Producir en otro hilo | `flowOn(Dispatchers.IO)` |
| Estado observable | `MutableStateFlow(inicial)` + `update { }` |
| Eventos | `MutableSharedFlow` (o, mejor en Android, un campo en el estado) |
| Juntar los últimos valores | `combine(a, b) { x, y -> }` |
| Cambiar de Flow según un valor | `flatMapLatest { }` |
| Fusionar | `merge(a, b)` |
| Flow frío → StateFlow | `stateIn(viewModelScope, WhileSubscribed(5_000), inicial)` |
| Recoger en Compose | `collectAsStateWithLifecycle()` |
| Esperar a que deje de escribir | `debounce(300)` |
| Callback → Flow | `callbackFlow { trySend(); awaitClose { } }` |
| Productor rápido | `buffer`, `conflate`, `collectLatest` |
| Compartir un Flow frío | `shareIn` / `stateIn` |
| Probar | Turbine: `flow.test { awaitItem() }` + `runTest` |

---

## Errores comunes

- **Crear el Flow y nunca hacer `collect`**: no pasa nada, porque son fríos.
- **Mutar el objeto dentro de un `StateFlow`**: no emite. Usa `copy` y listas nuevas.
- **`withContext` alrededor de `emit`**: `Flow invariant is violated`. Usa `flowOn`.
- **`catch` después del `collect`** (o esperar que atrape errores del `collect`): solo atrapa lo de arriba.
- **`combine` que no emite nunca**: uno de los flows no ha emitido. Dale un valor con `onStart`.
- **Recoger con `collect` en un composable** sin efecto: usa `collectAsStateWithLifecycle()`.
- **`SharingStarted.Eagerly`** en el ViewModel: la consulta sigue viva aunque la pantalla no se vea. Usa `WhileSubscribed(5_000)`.
- **Olvidar `awaitClose`** en `callbackFlow`: error `IllegalStateException: awaitClose should be used`, y nunca se limpia el callback.
- **`SharedFlow` para mensajes de la UI**: se pierden en rotaciones. Ponlos en el estado.
- **Atrapar `CancellationException`** en un `catch` genérico de un Flow: rompe la cancelación (ver [Excepciones](39-kotlin-excepciones.md)).

---

## Ejercicios

1. **Ping-pong.** Haz un Flow que emita 1, 2, 3 con un `println("emito $it")` antes de cada `emit`, y un `collect` con `delay(500)`. Predice el orden de los mensajes y compruébalo. Luego añade `.buffer()` y compara.
2. **Operadores.** Con `(1..20).asFlow()`, obtén los múltiplos de 3, multiplícalos por 1000, quédate con los 4 primeros y súmalos con `fold`.
3. **StateFlow.** Predice qué imprime: un `MutableStateFlow(0)` con un `collect` y luego `value = 1; value = 2; value = 2; value = 3` sin pausas. ¿Y si pones `delay(10)` entre cada uno?
4. **Combinar.** Haz dos flows: `velocidadCocina` (1, 2, 3 cada segundo) y `platosEnCola` (5, 4, 3, 2, 1 cada 700 ms). Con `combine`, imprime "Terminamos en X s" (`platos / velocidad`).
5. **Proyecto.** Añade al buscador un `StateFlow<Int>` con el número de búsquedas hechas (cuenta cada vez que `filtrosEfectivos` emite) y muéstralo en la pantalla.
6. **Turbine.** Escribe un test para `MenuViewModel` que compruebe que al elegir la categoría "Bebidas" solo quedan 2 platos.
7. **Errores que no rompen la tubería.** Mueve el `catch` del buscador **dentro** del `flatMapLatest` y simula un fallo en `repo.platos()` con `throw` en la primera consulta. Comprueba que, después del error, una nueva búsqueda vuelve a mostrar resultados.

---

## Fuentes

- [Flows de Kotlin (kotlinlang.org)](https://kotlinlang.org/docs/flow.html)
- [Flows de Kotlin en Android](https://developer.android.com/kotlin/flow)
- [StateFlow y SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow)
- [Referencia de operadores de `kotlinx.coroutines.flow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/)
- [Recoger flows de forma segura en la UI](https://developer.android.com/topic/libraries/architecture/coroutines#lifecycle-aware)
- [Eventos de UI (recomendaciones de arquitectura)](https://developer.android.com/topic/architecture/ui-layer/events)
- [Probar flows](https://developer.android.com/kotlin/flow/test)
- [Turbine](https://github.com/cashapp/turbine)
