# Corrutinas con la app de cocina

> Una corrutina es una **tarea que puede pausarse sin bloquear** a nadie. Es como un cocinero que pone el arroz a hervir y, mientras espera, corta la cebolla: no se queda mirando la olla.
> Ejemplo: tu app de cocina (`Plato`, `CocinaUiState`, `CocinaViewModel`), donde cada plato se cocina en su propia corrutina y se puede pausar.
> Ya vienen con Android: `kotlinx-coroutines-android` llega con `lifecycle-viewmodel-ktx` y Compose. No hay que añadir nada.

---

## 1. El problema: el hilo principal

Android dibuja la pantalla y responde a los toques en **un solo hilo**, el *hilo principal* (Main). Si lo bloqueas, la app se congela; a los 5 segundos Android muestra "La app no responde".

```kotlin
// ❌ MAL: congela la app 3 segundos
fun cocinarMal() {
    Thread.sleep(3000)          // el hilo principal se queda DORMIDO
    plato = plato.copy(progreso = 100f)
}

// ✅ BIEN: la corrutina se pausa, el hilo sigue libre
fun cocinarBien() {
    viewModelScope.launch {
        delay(3000)             // la CORRUTINA espera; el hilo sigue dibujando
        actualizarPlato(id) { it.copy(progreso = 100f) }
    }
}
```

| | `Thread.sleep(3000)` | `delay(3000)` |
|---|---|---|
| Qué se para | El **hilo** entero | Solo **esa corrutina** |
| ¿La pantalla responde? | No | Sí |
| ¿Se puede cancelar? | No | Sí |
| ¿Dónde se puede usar? | En cualquier sitio | Solo dentro de una corrutina o función `suspend` |

---

## 2. `suspend`: funciones que pueden pausarse

Una función `suspend` puede **pausarse a mitad** y continuar después, sin bloquear el hilo. Solo se puede llamar desde otra `suspend` o desde una corrutina.

```kotlin
suspend fun hervirAgua(): String {
    delay(2000)          // pausa 2 s (sin bloquear)
    return "Agua hirviendo"
}

suspend fun prepararSopa(): String {
    val agua = hervirAgua()      // espera aquí hasta que termine
    delay(1000)
    return "Sopa lista ($agua)"
}
```

- `suspend` **no** crea un hilo ni hace nada en segundo plano por sí solo. Solo dice "esta función puede esperar".
- Se lee de arriba abajo, como código normal. No hace falta callbacks.
- Los **puntos de pausa** son las llamadas a otras funciones `suspend` (`delay`, `withContext`, `retrofit.getX()`, `dao.insert()`…). En Android Studio aparecen con un icono de flecha en el margen.

---

## 3. Dónde lanzar corrutinas: los *scopes*

Una corrutina siempre vive dentro de un **scope** (ámbito). Cuando el scope muere, **cancela todas sus corrutinas**. Así nunca quedan tareas sueltas.

| Scope | Dónde | Muere cuando… | Para qué |
|---|---|---|---|
| `viewModelScope` | ViewModel | El ViewModel se destruye (sales de la pantalla para siempre) | Cargar datos, cocinar platos, guardar |
| `LaunchedEffect(llave)` | Composable | El composable sale de la pantalla o cambia la llave | Reaccionar a un estado (snackbar, scroll) |
| `rememberCoroutineScope()` | Composable | El composable sale de la pantalla | Lanzar desde un `onClick` (animar, abrir cajón) |
| `lifecycleScope` | Activity | La Activity se destruye | Poco usado en Compose |
| `runBlocking` | — | — | **Solo para practicar** en play.kotlinlang.org. Nunca en Android: bloquea el hilo |

### En el ViewModel (lo normal)

```kotlin
class CocinaViewModel : ViewModel() {
    fun cocinarPlato(id: Int) {
        viewModelScope.launch {
            // aquí puedes usar delay, llamar a Retrofit, a Room…
        }
    }
}
```

Al girar el teléfono, el ViewModel **sobrevive**, así que los platos siguen cocinándose. Al salir de la pantalla del todo, se cancelan solos.

### En un `onClick`: `rememberCoroutineScope`

Un `onClick` **no** es `suspend`. Si necesitas llamar a algo `suspend` de la UI (snackbar, scroll, animación):

```kotlin
val scope = rememberCoroutineScope()
val listState = rememberLazyListState()

FloatingActionButton(onClick = {
    scope.launch { listState.animateScrollToItem(0) }   // volver arriba de la lista
}) { Icon(Icons.Default.ArrowUpward, null) }
```

Si lo que quieres hacer es **lógica** (cocinar, guardar), no lances nada aquí: llama al ViewModel (`onClick = { vm.cocinarPlato(id) }`) y que él lance la corrutina.

### Reaccionar a un estado: `LaunchedEffect`

```kotlin
LaunchedEffect(state.showMessage) {
    state.showMessage?.let {
        snackbar.showSnackbar(it)
        vm.yaMostre()
    }
}
```

Es tu código. Se relanza cada vez que cambia `showMessage`.

---

## 4. `launch` y `Job`: lanzar y controlar

`launch` arranca una corrutina y **devuelve un `Job`**: el "ticket" de esa tarea. Con él puedes pausarla (cancelarla) o saber si sigue viva.

```kotlin
val job: Job = viewModelScope.launch {
    repeat(50) {
        delay(100)
        actualizarPlato(id) { it.avanzar() }
    }
}

job.isActive      // true mientras se está cocinando
job.cancel()      // detenerla
job.join()        // (suspend) esperar a que termine
```

### Un Job por plato: pausar cada uno por separado

Es lo que ya haces en tu app con `jobs: MutableMap<Int, Job>`:

```kotlin
private val jobs = mutableMapOf<Int, Job>()

fun cocinarPlato(id: Int) {
    if (jobs[id]?.isActive == true) return          // ya se está cocinando
    jobs[id] = viewModelScope.launch { /* cocinar */ }
}

fun pausarPlato(id: Int) {
    jobs.remove(id)?.cancel()                         // saca el ticket y cancela
    actualizarPlato(id) { it.copy(cocinando = false) }
}
```

`jobs.remove(id)` devuelve el `Job` que había (o `null`), y `?.cancel()` lo cancela si existía. Todo en una línea.

---

## 5. Cancelar: cómo funciona de verdad

`cancel()` **no mata** la corrutina al instante. Le pone una marca de "cancelada", y la corrutina se detiene en el **siguiente punto de pausa** (`delay`, `withContext`…), donde se lanza una `CancellationException`.

```kotlin
jobs[id] = viewModelScope.launch {
    while (!plato(id).listo) {
        delay(100)                           // ← aquí se detiene si la cancelaron
        actualizarPlato(id) { it.avanzar() }
    }
}
```

Si dentro del bucle **no hay ningún punto de pausa** (un cálculo pesado), la cancelación nunca se nota. Compruébalo tú:

```kotlin
viewModelScope.launch(Dispatchers.Default) {
    for (i in 1..1_000_000) {
        ensureActive()          // si me cancelaron, me detengo aquí
        calcularAlgo(i)
    }
}
```

`ensureActive()` (o `if (!isActive) return@launch`) hace que el bucle se pueda cancelar.

### Limpiar al cancelar: `try / finally`

Al pausar un plato, quieres que `cocinando` vuelva a `false` **siempre**: termine bien, lo cancelen o falle. Para eso es `finally`:

```kotlin
jobs[id] = viewModelScope.launch {
    actualizarPlato(id) { it.copy(cocinando = true) }
    try {
        while (!plato(id).listo) {
            delay(100)
            actualizarPlato(id) { it.avanzar() }
        }
    } finally {
        // se ejecuta SIEMPRE: al terminar, al pausar o si hay un error
        actualizarPlato(id) { it.copy(cocinando = false) }
    }
}
```

Así `pausarPlato` solo tiene que hacer `jobs.remove(id)?.cancel()`; la limpieza la hace el `finally`.

Dentro del `finally` no puedes llamar a funciones `suspend` (la corrutina ya está cancelada). Si de verdad lo necesitas (guardar en Room al pausar), envuélvelo en `withContext(NonCancellable) { dao.guardar(...) }`.

### No te tragues la cancelación

```kotlin
// ❌ MAL: atrapa también la CancellationException y la corrutina sigue viva
try {
    delay(100)
} catch (e: Exception) {
    Log.e("COCINA", "error", e)
}

// ✅ BIEN: atrapa solo lo que esperas
try {
    api.enviarPedido(pedido)
} catch (e: IOException) {
    _uiState.update { it.copy(showMessage = "Sin conexión") }
}
```

Si de verdad necesitas `catch (e: Exception)`, relanza la cancelación: `if (e is CancellationException) throw e`. Lo mismo con `runCatching { }`, que también la atrapa.

### Terminar una corrutina desde dentro

Dentro de la corrutina **no** te canceles a ti mismo (`jobs[id]?.cancel()`). Para salir, usa `return@launch` o `break`:

```kotlin
viewModelScope.launch {
    while (true) {
        delay(100)
        actualizarPlato(id) { it.avanzar() }
        if (plato(id).listo) break          // salgo del bucle
    }
    // sigue aquí con normalidad
}
```

---

## 6. Revisemos tu `cocinarPlato`

Tu versión actual funciona, pero tiene tres detalles que vale la pena mejorar:

```kotlin
// Tu versión (resumida)
jobs[id] = viewModelScope.launch {
    _UiState.update { it.copy(cocinando = true) }
    actualizarPlato(id) { it.copy(cocinando = true) }
    while (!_UiState.value.listPedidos[index].listo) {     // ① usa el index guardado
        delay(100)
        actualizarPlato(id) { it.avanzar() }
    }
    jobs[id]?.cancel()                                     // ② se cancela a sí misma
    jobs.remove(id)
    actualizarPlato(id) { it.copy(cocinando = false) }     // ③ no se ejecuta al pausar
    if (_UiState.value.listPedidos.filter { it.cocinando }.size == 0) {
        _UiState.update { it.copy(cocinando = false) }
    }
}
```

1. **El `index` guardado**: si la lista cambia de orden o se quita un plato mientras cocina, `listPedidos[index]` ya no es el mismo plato. Mejor buscarlo por `id` cada vez.
2. **`jobs[id]?.cancel()` dentro de su propio Job**: la corrutina se cancela a sí misma. Funciona solo porque después no hay ningún punto de pausa; si mañana añades un `delay`, el resto ya no se ejecutaría. Al terminar el bucle ya ha acabado, no hace falta cancelar nada.
3. **La limpieza solo ocurre si termina bien**: cuando la pausas, el código de después del `while` no corre. Por eso `pausarPlato` tiene que repetirlo. Con `finally` se hace en un solo sitio.

### Versión mejorada

```kotlin
fun cocinarPlato(id: Int) {
    if (jobs[id]?.isActive == true) return
    val plato = buscarPlato(id) ?: return
    if (plato.listo) return

    jobs[id] = viewModelScope.launch {
        actualizarPlato(id) { it.copy(cocinando = true, estado = StatusPedido.PREPARANDO) }
        try {
            while (buscarPlato(id)?.listo == false) {
                delay(100)
                actualizarPlato(id) { it.avanzar() }
            }
            actualizarPlato(id) { it.copy(estado = StatusPedido.TERMINADO) }
        } finally {
            actualizarPlato(id) { it.copy(cocinando = false) }
            // Quita el ticket solo si sigue siendo el de esta corrutina
            jobs.remove(id, coroutineContext.job)
        }
    }
}

fun pausarPlato(id: Int) {
    jobs.remove(id)?.cancel()       // el finally pone cocinando = false
}

private fun buscarPlato(id: Int): Plato? =
    _UiState.value.listPedidos.find { it.id == id }
```

Y el `cocinando` general se calcula solo en el estado, así nunca se desincroniza:

```kotlin
data class CocinaUiState(
    val listPedidos: List<Plato> = /* ... */,
    val showMessage: String? = null,
) {
    val cocinando: Boolean get() = listPedidos.any { it.cocinando }
    val bandejaLista: Boolean get() =
        listPedidos.filter { it.estado != StatusPedido.CANCELADO }.all { it.listo }
}
```

`jobs.remove(id, coroutineContext.job)` borra la entrada **solo si** el valor guardado es este mismo Job. Evita un fallo sutil: si pausas y vuelves a cocinar muy rápido, el `finally` de la corrutina vieja no borra el ticket de la nueva.

---

## 7. Varias cosas a la vez: `async` y `await`

`launch` es "hazlo y no me devuelvas nada". `async` es "hazlo y **dame el resultado** cuando esté". Sirve para hacer cosas **en paralelo**.

```kotlin
suspend fun prepararBandeja(): String = coroutineScope {
    val arroz = async { cocinar("Arroz", 2000) }        // empieza ya
    val carne = async { cocinar("Carne", 3000) }        // empieza ya también
    val ensalada = async { cocinar("Ensalada", 1000) }  // y esta

    // await() espera el resultado de cada una
    "Bandeja: ${arroz.await()}, ${carne.await()}, ${ensalada.await()}"
}   // tarda ≈ 3 s (la más lenta), no 6 s

suspend fun cocinar(nombre: String, ms: Long): String {
    delay(ms)
    return nombre
}
```

| | Secuencial | Con `async` |
|---|---|---|
| Código | `val a = cocinar(...)` `val b = cocinar(...)` | `val a = async { ... }` `val b = async { ... }` |
| Tiempo | 2 + 3 + 1 = **6 s** | máx(2, 3, 1) = **3 s** |

En Android lo típico es pedir dos cosas a la red a la vez:

```kotlin
fun cargarMenu() = viewModelScope.launch {
    val platos = async { api.getPlatos() }
    val bebidas = async { api.getBebidas() }
    _uiState.update { it.copy(platos = platos.await(), bebidas = bebidas.await()) }
}
```

`coroutineScope { }` crea un scope dentro de una función `suspend` y **espera a que terminen todas** sus hijas antes de devolver.

---

## 8. Hilos: `Dispatchers` y `withContext`

El *dispatcher* decide **en qué hilo** corre la corrutina.

| Dispatcher | Hilo | Para qué |
|---|---|---|
| `Dispatchers.Main` | Principal | Actualizar la UI. Es el de `viewModelScope` por defecto |
| `Dispatchers.IO` | Varios hilos de espera | Archivos, red sin Retrofit, base de datos sin Room |
| `Dispatchers.Default` | Hilos de cálculo (uno por núcleo) | Cálculos pesados: ordenar 10 000 pedidos, procesar imágenes |

Para cambiar de hilo **un trozo**, usa `withContext`. Al terminar vuelve solo al hilo de antes:

```kotlin
class PedidoRepository(private val context: Context) {
    suspend fun exportarPedidos(pedidos: List<Plato>): File = withContext(Dispatchers.IO) {
        val archivo = File(context.filesDir, "pedidos.csv")
        archivo.writeText(pedidos.joinToString("\n") { "${it.name},${it.price}" })
        archivo
    }
}

// En el ViewModel: llamas normal, sin preocuparte del hilo
fun exportar() = viewModelScope.launch {
    val archivo = repository.exportarPedidos(_uiState.value.listPedidos)  // va a IO y vuelve
    _uiState.update { it.copy(showMessage = "Guardado en ${archivo.name}") }  // ya estás en Main
}
```

**Regla de oro:** la función `suspend` que hace el trabajo pesado es la que pone el `withContext`. Así quien la llama no tiene que saber nada de hilos (se dice que es *main-safe*).

**Retrofit y Room ya son main-safe**: sus funciones `suspend` cambian de hilo solas. No pongas `withContext(Dispatchers.IO)` alrededor de `api.getPlatos()` ni de `dao.insert()`.

---

## 9. Concurrencia estructurada: padres e hijas

Las corrutinas forman un **árbol**: las que lanzas dentro de otra son sus hijas.

```
viewModelScope
 ├── cocinar todo (launch)
 │    ├── plato 1 (launch)
 │    ├── plato 2 (launch)
 │    └── plato 3 (launch)
 └── cargar menú (launch)
```

Reglas:

- **Cancelar al padre cancela a todas las hijas.** Pausar "cocinar todo" pausa los tres platos.
- **El padre espera a sus hijas** antes de terminar.
- **Si una hija falla, falla el padre** y cancela a sus hermanas.

```kotlin
private var cocinaJob: Job? = null

fun cocinarTodo() {
    cocinaJob = viewModelScope.launch {
        _uiState.value.listPedidos.forEach { plato ->
            launch { cocinarHastaListo(plato.id) }     // hija
        }
    }   // este Job termina cuando terminan los tres
}

fun pausarTodo() {
    cocinaJob?.cancel()                                // cancela a los tres de golpe
}
```

### Que el fallo de un plato no tumbe a los demás: `supervisorScope`

```kotlin
suspend fun cocinarBandeja(ids: List<Int>) = supervisorScope {
    ids.forEach { id ->
        launch {
            try {
                cocinarHastaListo(id)
            } catch (e: IOException) {
                actualizarPlato(id) { it.copy(estado = StatusPedido.CANCELADO) }
            }
        }
    }
}
```

Con `supervisorScope`, si el plato 2 falla, el 1 y el 3 siguen. Con `coroutineScope`, se cancelarían los tres.

---

## 10. Tiempo máximo: `withTimeout`

Si un pedido a la red tarda demasiado, mejor rendirse:

```kotlin
fun enviarPedido() = viewModelScope.launch {
    val respuesta = withTimeoutOrNull(10_000) {      // máximo 10 s
        api.enviarPedido(_uiState.value.listPedidos)
    }
    if (respuesta == null) {
        _uiState.update { it.copy(showMessage = "La cocina no responde, inténtalo de nuevo") }
    }
}
```

- `withTimeoutOrNull` devuelve `null` si se pasa del tiempo.
- `withTimeout` (sin *OrNull*) lanza `TimeoutCancellationException`.

---

## 11. Corrutinas y Flow

Un `Flow` es una corrutina que **emite varios valores** en el tiempo. `collect` es una función `suspend`, así que siempre vive dentro de una corrutina:

```kotlin
// Un temporizador de cocina como Flow
fun temporizador(segundos: Int): Flow<Int> = flow {
    for (s in segundos downTo 0) {
        emit(s)
        delay(1000)
    }
}

// En el ViewModel
init {
    viewModelScope.launch {
        temporizador(30).collect { s ->
            _uiState.update { it.copy(segundosRestantes = s) }
        }
    }
}
```

Para convertir un Flow en estado de pantalla se usa `stateIn`. Ver [ViewModel](02-viewmodel.md) y [Estado del ViewModel a la pantalla](10-estado-en-compose.md).

---

## 12. Probar corrutinas sin esperar

Con `delay(100)` × 50 pasos, un test tardaría 5 s. `runTest` **salta el tiempo virtual** y tarda milisegundos.

```kotlin
// build.gradle.kts
testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.10.2")
```

```kotlin
class CocinaViewModelTest {

    @Before fun setUp() { Dispatchers.setMain(StandardTestDispatcher()) }
    @After fun tearDown() { Dispatchers.resetMain() }

    @Test
    fun `un plato termina de cocinarse`() = runTest {
        val vm = CocinaViewModel()

        vm.cocinarPlato(1)
        advanceUntilIdle()          // avanza el reloj hasta que no quede nada pendiente

        val plato = vm.UiState.value.listPedidos.first { it.id == 1 }
        assertTrue(plato.listo)
        assertFalse(plato.cocinando)
    }

    @Test
    fun `pausar detiene el progreso`() = runTest {
        val vm = CocinaViewModel()

        vm.cocinarPlato(1)
        advanceTimeBy(1_000)        // solo 1 segundo virtual
        vm.pausarPlato(1)
        val progreso = vm.UiState.value.listPedidos.first { it.id == 1 }.progreso
        advanceUntilIdle()

        assertEquals(progreso, vm.UiState.value.listPedidos.first { it.id == 1 }.progreso)
    }
}
```

`Dispatchers.setMain` es necesario porque en los tests no existe el hilo principal de Android y `viewModelScope` lo usa.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Esperar sin bloquear | `delay(ms)` |
| Una función que espera | `suspend fun` |
| Lanzar desde el ViewModel | `viewModelScope.launch { }` |
| Lanzar desde un `onClick` | `rememberCoroutineScope().launch { }` |
| Reaccionar a un estado en Compose | `LaunchedEffect(llave) { }` |
| Pausar una tarea | Guardar el `Job` y `job.cancel()` |
| Limpiar siempre al terminar o cancelar | `try { } finally { }` |
| Dos cosas en paralelo con resultado | `async { }` + `await()` |
| Trabajo pesado fuera del hilo principal | `withContext(Dispatchers.IO / Default)` |
| Que un fallo no cancele a las hermanas | `supervisorScope { }` |
| Rendirse si tarda | `withTimeoutOrNull(ms) { }` |
| Probar sin esperar | `runTest` + `advanceUntilIdle()` |

---

## Errores comunes

- **`runBlocking` o `Thread.sleep` en Android**: congelan la app.
- **`GlobalScope.launch`**: la corrutina no muere nunca y puede seguir trabajando con una pantalla que ya no existe. Usa `viewModelScope`.
- **`catch (e: Exception)` sin relanzar la `CancellationException`**: la pausa no funciona.
- **Bucles sin puntos de pausa**: `cancel()` no surte efecto. Añade `ensureActive()`.
- **Cancelarse a sí misma** (`jobs[id]?.cancel()` dentro de su propio `launch`): usa `break` o `return@launch`.
- **Lanzar lógica desde la UI** con `rememberCoroutineScope` (guardar, cocinar): al girar el teléfono se cancela. Va en el ViewModel.
- **`withContext(Dispatchers.IO)` alrededor de Retrofit o Room**: no hace falta, ya cambian de hilo solos.
- **Mutar el plato** (`plato.progreso += 2`) en vez de `copy`: el `StateFlow` no emite y la pantalla no se entera.

---

## Ejercicios

1. **`Thread.sleep` vs `delay`.** Pon un botón que haga `Thread.sleep(3000)` y otro con `delay(3000)` en `viewModelScope`. ¿Qué pasa con la barra de progreso de los platos mientras tanto?
2. **`finally`.** Cambia tu `cocinarPlato` por la versión del punto 6 y deja `pausarPlato` en una sola línea.
3. **`async`.** Escribe `prepararBandeja()` del punto 7 en play.kotlinlang.org y mide el tiempo con `measureTimeMillis { }`. Luego quítale los `async` y compara.
4. **Temporizador.** Añade al plato un contador de segundos restantes con el `Flow` del punto 11.
5. **`supervisorScope`.** Haz que "Frijoles paisas" lance un error a mitad. Con `coroutineScope`, ¿qué pasa con los otros platos? ¿Y con `supervisorScope`?
6. **Test.** Escribe el test "pausar detiene el progreso" y hazlo pasar.

---

## Fuentes

- [Corrutinas de Kotlin en Android](https://developer.android.com/kotlin/coroutines)
- [Prácticas recomendadas para corrutinas](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)
- [Mejora el rendimiento con corrutinas (dispatchers y withContext)](https://developer.android.com/kotlin/coroutines/coroutines-adv)
- [Corrutinas y ciclo de vida (scopes)](https://developer.android.com/topic/libraries/architecture/coroutines)
- [Efectos secundarios en Compose (`LaunchedEffect`, `rememberCoroutineScope`)](https://developer.android.com/develop/ui/compose/side-effects)
- [Probar corrutinas](https://developer.android.com/kotlin/coroutines/test)
- [Guía oficial de corrutinas de Kotlin](https://kotlinlang.org/docs/coroutines-guide.html)
