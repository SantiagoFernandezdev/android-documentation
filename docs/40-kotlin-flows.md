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
