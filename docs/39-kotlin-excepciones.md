# Kotlin: excepciones y manejo de errores

> Qué pasa cuando algo sale mal: un número mal escrito, un archivo que no existe, internet que se cae. Vemos qué es una **excepción**, cómo **atraparla** (`try`/`catch`/`finally`), cómo **lanzarla** (`throw`), cómo validar con `require`, `check` y `error`, cómo crear tus **propias excepciones**, la alternativa sin excepciones (`runCatching`, `Result`, `sealed`) y las reglas especiales dentro de **corrutinas**.
> Al final, un **validador de pedidos** que nunca se cae y siempre dice qué estuvo mal.
> Tema anterior: [Funciones y lambdas](38-kotlin-funciones.md). Siguiente: [Clases: herencia, data class, object y sealed](59-kotlin-clases.md).

---

## 1. La idea: un error que "sube"

Una **excepción** es un objeto que representa un error. Cuando ocurre, Kotlin **deja de ejecutar** la función actual y la excepción **sube** a la función que la llamó, y luego a la que llamó a esa... Si nadie la atrapa, **la app se cierra**.

```kotlin
fun main() {
    println("Antes")
    val n = "doce".toInt()        // 💥 NumberFormatException
    println("Después")            // nunca se ejecuta
}
```

```text
Antes
Exception in thread "main" java.lang.NumberFormatException: For input string: "doce"
    at ...toInt(...)
    at MainKt.main(Main.kt:3)
```

Esa lista de líneas `at ...` es el **stack trace**: el camino que recorrió la excepción. **Léelo de arriba abajo** buscando la primera línea de **tu** código: ahí está el problema. En Android lo verás en el Logcat en rojo, con `FATAL EXCEPTION`.

---

## 2. Las excepciones más comunes

| Excepción | Cuándo pasa | Ejemplo |
|---|---|---|
| `NullPointerException` | Usar algo `null` (casi siempre por un `!!`) | `nota!!.length` |
| `NumberFormatException` | Convertir texto que no es número | `"abc".toInt()` |
| `IndexOutOfBoundsException` | Pedir una posición que no existe | `lista[10]` con 3 elementos |
| `NoSuchElementException` | Pedir el primero de una lista vacía | `emptyList<Int>().first()` |
| `IllegalArgumentException` | Un parámetro no válido | `require(precio > 0)` |
| `IllegalStateException` | El objeto no está listo para eso | `check(conectado)` |
| `ArithmeticException` | Dividir un entero entre 0 | `10 / 0` |
| `ClassCastException` | Convertir a un tipo que no es | `"hola" as Int` |
| `IOException` | Archivos, red, Bluetooth | Leer un archivo que no existe |
| `UninitializedPropertyAccessException` | Usar un `lateinit` antes de asignarlo | `@Inject lateinit var` sin Hilt |

Todas son "hijas" de `Exception`, que a su vez es hija de `Throwable`:

```
Throwable
├── Error                       (fallos graves de la máquina: OutOfMemoryError) → no los atrapes
└── Exception
    ├── RuntimeException
    │   ├── IllegalArgumentException
    │   │   └── NumberFormatException
    │   ├── IllegalStateException
    │   ├── IndexOutOfBoundsException
    │   ├── NullPointerException
    │   └── ...
    ├── IOException
    └── ... (tus propias excepciones)
```

> En Kotlin **no hay excepciones comprobadas**: el compilador no te obliga a atrapar nada (Java sí obliga con `IOException`). La responsabilidad es tuya.

---

## 3. Atrapar: `try` / `catch` / `finally`

```kotlin
try {
    val cantidad = texto.toInt()
    println("Cantidad: $cantidad")
} catch (e: NumberFormatException) {
    println("Eso no es un número: ${e.message}")
} finally {
    println("Esto se ejecuta SIEMPRE, haya error o no")
}
```

| Bloque | Se ejecuta |
|---|---|
| `try` | Siempre, hasta que ocurre un error |
| `catch (e: Tipo)` | Solo si ocurre un error **de ese tipo** (o hijo) |
| `finally` | **Siempre**: con error, sin error, y hasta si hay un `return` dentro del `try` |

### 3.1 Varios `catch`

Se prueba de arriba abajo y entra en el **primero** que coincide. Pon los **más específicos primero**:

```kotlin
try {
    leerArchivoDePedidos()
} catch (e: FileNotFoundException) {
    println("No hay archivo de pedidos todavía")
} catch (e: IOException) {
    println("Error leyendo el disco")
} catch (e: Exception) {
    println("Error inesperado: $e")
}
```

### 3.2 `try` es una expresión

Como `if` y `when`, `try` devuelve un valor: el de la última línea del `try` o del `catch`:

```kotlin
val cantidad: Int = try {
    texto.toInt()
} catch (e: NumberFormatException) {
    1                               // valor por defecto
}
```

(Para este caso concreto, `texto.toIntOrNull() ?: 1` es más corto. Las funciones `...OrNull` evitan muchos `try`).

### 3.3 `finally` para limpiar

Lo usarás para cerrar cosas: archivos, conexiones, la cámara, el micrófono.

```kotlin
val lector = File("pedidos.txt").bufferedReader()
try {
    println(lector.readLine())
} finally {
    lector.close()           // se cierra aunque readLine falle
}

// Más corto con use { }: cierra solo al terminar, con o sin error
File("pedidos.txt").bufferedReader().use { lector ->
    println(lector.readLine())
}
```

---

## 4. Lanzar: `throw`

```kotlin
fun cobrar(total: Int, pagado: Int): Int {
    if (pagado < total) {
        throw IllegalArgumentException("Faltan ${total - pagado} pesos")
    }
    return pagado - total      // el cambio
}
```

`throw` también es una **expresión** (de tipo `Nothing`), así que cabe en un Elvis:

```kotlin
val precio = texto.toIntOrNull() ?: throw IllegalArgumentException("Precio no válido: $texto")
```

### 4.1 `require`, `check` y `error`: los atajos

| Función | Lanza | Úsala para comprobar… |
|---|---|---|
| `require(cond) { "msg" }` | `IllegalArgumentException` | Que los **parámetros** que te pasaron son válidos |
| `requireNotNull(x) { "msg" }` | `IllegalArgumentException` | Que un parámetro no es `null` (y lo devuelve sin `?`) |
| `check(cond) { "msg" }` | `IllegalStateException` | Que **el estado** del objeto permite hacer eso |
| `checkNotNull(x) { "msg" }` | `IllegalStateException` | Que algo interno no es `null` |
| `error("msg")` | `IllegalStateException` | Un caso que "no debería pasar nunca" |

```kotlin
class Mesa(val numero: Int, val sillas: Int) {
    private var ocupadas = 0

    init {
        require(numero > 0) { "El número de mesa debe ser positivo" }
        require(sillas in 1..12) { "Una mesa tiene entre 1 y 12 sillas, no $sillas" }
    }

    fun sentar(personas: Int) {
        require(personas > 0) { "¿Sentar $personas personas?" }
        check(ocupadas + personas <= sillas) { "No caben: quedan ${sillas - ocupadas} sillas" }
        ocupadas += personas
    }
}

fun estadoDesdeTexto(t: String) = when (t) {
    "P" -> "Pendiente"
    "L" -> "Listo"
    else -> error("Estado desconocido: $t")
}
```

> Estas funciones documentan tus reglas en el propio código. Cuando algo falla, el mensaje dice exactamente qué regla se rompió.

---

## 5. Tus propias excepciones

Cuando quieres que quien llama pueda distinguir **tu** error de los demás:

```kotlin
class StockInsuficienteException(val plato: String, val quedan: Int) :
    Exception("No hay suficiente $plato: quedan $quedan")

class PlatoNoExisteException(nombre: String) : Exception("El plato '$nombre' no está en el menú")

fun reservar(plato: String, cantidad: Int) {
    val quedan = stock[plato] ?: throw PlatoNoExisteException(plato)
    if (cantidad > quedan) throw StockInsuficienteException(plato, quedan)
    stock[plato] = quedan - cantidad
}

try {
    reservar("Ajiaco", 50)
} catch (e: StockInsuficienteException) {
    println("Solo podemos servir ${e.quedan}")       // tienes sus datos
}
```

### Una familia con `sealed`

```kotlin
sealed class ErrorPedido(msg: String) : Exception(msg) {
    class SinStock(val plato: String) : ErrorPedido("Sin stock de $plato")
    class MesaOcupada(val mesa: Int) : ErrorPedido("La mesa $mesa está ocupada")
    class CocinaCerrada : ErrorPedido("La cocina está cerrada")
}
```

---

## 6. Sin excepciones: `runCatching`, `Result` y estados

Las excepciones son buenas para errores **inesperados**. Para errores **esperados** (el usuario escribe mal, no hay internet), muchas veces es más claro **devolver** el error como un valor.

### 6.1 `runCatching` y `Result`

`runCatching { }` ejecuta un bloque y devuelve un `Result`: o un **éxito** con el valor, o un **fallo** con la excepción. Nunca lanza.

```kotlin
val r: Result<Int> = runCatching { "42".toInt() }

r.isSuccess                     // true
r.getOrNull()                   // 42
r.getOrDefault(0)               // 42
r.exceptionOrNull()             // null

runCatching { "x".toInt() }
    .map { it * 2 }                             // solo si salió bien
    .onSuccess { println("Doble: $it") }
    .onFailure { println("Falló: ${it.message}") }
    .getOrElse { -1 }                           // -1
```

### 6.2 Tu propio "resultado" con `sealed`

Para la interfaz, un `sealed interface` con mensajes en español es aún más claro:

```kotlin
sealed interface Validacion {
    data class Ok(val pedido: Pedido) : Validacion
    data class Error(val motivos: List<String>) : Validacion
}
```

Es la misma idea del `UiState` con `Cargando`/`Exito`/`Error` que usas en tus pantallas.

| Usa… | Cuando… |
|---|---|
| `throw` | Es un **error del programador** o algo que no debería pasar (`require`, `check`) |
| `?.`, `?:`, `...OrNull()` | Falta un valor y hay un "por defecto" razonable |
| `runCatching` / `Result` | Llamas a algo que **puede** fallar (red, disco) y quieres decidir después |
| `sealed` propio | Quieres mostrar al usuario **qué** falló con tus palabras |

---

## 7. Excepciones en corrutinas

Las corrutinas tienen dos reglas especiales. Las viste en [Corrutinas](20-corrutinas.md); aquí van juntas.

### 7.1 `CancellationException` no se traga

Cancelar una corrutina se hace **lanzando** `CancellationException`. Si la atrapas con un `catch (e: Exception)` y no la vuelves a lanzar, la corrutina **no se cancela** y sigue trabajando.

```kotlin
// ❌ Mal: atrapa también la cancelación
viewModelScope.launch {
    try {
        val datos = api.cargar()
    } catch (e: Exception) {
        _ui.update { it.copy(error = e.message) }   // al salir de la pantalla, ¡muestra "error"!
    }
}

// ✅ Bien: deja pasar la cancelación
viewModelScope.launch {
    try {
        val datos = api.cargar()
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        _ui.update { it.copy(error = e.message) }
    }
}

// ✅ O atrapa solo lo que esperas
} catch (e: IOException) { ... } catch (e: HttpException) { ... }
```

> `runCatching` también atrapa `CancellationException`. Dentro de corrutinas, ten cuidado con él o vuelve a lanzar la cancelación.

### 7.2 Un error en un hijo cancela al padre

Con `launch`, si una corrutina hija falla, **cancela a sus hermanas y al padre**. Para que los hijos sean independientes, usa `supervisorScope` (o `SupervisorJob`, que ya trae `viewModelScope`):

```kotlin
supervisorScope {
    launch { cargarMenu() }          // si falla, no afecta a la otra
    launch { cargarPromos() }
}
```

### 7.3 `CoroutineExceptionHandler`: la red de seguridad

Atrapa lo que se escapó de un `launch` (no de un `async`):

```kotlin
private val manejador = CoroutineExceptionHandler { _, e ->
    _ui.update { it.copy(error = "Algo salió mal: ${e.message}") }
}

fun cargar() = viewModelScope.launch(manejador) {
    repo.cargar()
}
```

Úsalo como último recurso. Lo normal es atrapar con `try` en el sitio donde sabes qué hacer.

### 7.4 En `Flow`

En un `Flow`, los errores se atrapan con el operador `catch` (lo ves en [Flows](40-kotlin-flows.md)):

```kotlin
repo.pedidos()
    .catch { e -> emit(emptyList()); _error.value = e.message }
    .collect { ... }
```

---

## 8. Dónde atrapar en una app Android

Una regla sencilla para MVVM:

| Capa | Qué hace con los errores |
|---|---|
| **Data** (repositorio, API, DAO) | Deja subir las excepciones o las traduce a las tuyas (`ErrorPedido`) |
| **ViewModel** | **Atrapa** y convierte el error en **estado**: `UiState.Error("Sin conexión")` |
| **UI** (Compose) | Solo **muestra** el estado. Nunca un `try` en un composable |

```kotlin
fun cargar() = viewModelScope.launch {
    _ui.value = UiState.Cargando
    _ui.value = try {
        UiState.Exito(repo.platos())
    } catch (e: IOException) {
        UiState.Error("Sin conexión. Revisa tu internet.")
    } catch (e: HttpException) {
        UiState.Error("El servidor respondió ${e.code()}")
    }
}
```

> **Nunca hagas `catch (e: Exception) { }` vacío.** El error desaparece y no sabrás por qué algo no funciona. Como mínimo, `Log.e("Pedidos", "Error al cargar", e)`.

---

## 9. Proyecto: validador de pedidos que nunca se cae

Recibe pedidos "escritos por el usuario" (con errores a propósito), los valida, junta **todos** los problemas de cada uno y procesa los válidos. Pégalo en [play.kotlinlang.org](https://play.kotlinlang.org).

```kotlin
// ---------- Modelo ----------
data class Pedido(val mesa: Int, val plato: String, val cantidad: Int)

sealed interface Validacion {
    data class Ok(val pedido: Pedido) : Validacion
    data class Error(val linea: String, val motivos: List<String>) : Validacion
}

class StockInsuficienteException(val plato: String, val quedan: Int) :
    Exception("Solo quedan $quedan de $plato")

// ---------- Cocina ----------
class Cocina(private val stock: MutableMap<String, Int>) {
    var abierta = true

    fun preparar(p: Pedido): Int {
        check(abierta) { "La cocina está cerrada" }
        val quedan = stock[p.plato] ?: error("Plato desconocido: ${p.plato}")
        if (p.cantidad > quedan) throw StockInsuficienteException(p.plato, quedan)
        stock[p.plato] = quedan - p.cantidad
        return quedan - p.cantidad
    }
}

// ---------- Validar (no lanza: devuelve Validacion) ----------
fun validar(linea: String, menu: Set<String>): Validacion {
    val partes = linea.split(";").map { it.trim() }
    if (partes.size != 3) return Validacion.Error(linea, listOf("Formato: mesa;plato;cantidad"))

    val (mesaTxt, plato, cantTxt) = partes
    val motivos = buildList {
        val mesa = mesaTxt.toIntOrNull()
        if (mesa == null) add("Mesa '$mesaTxt' no es un número")
        else if (mesa !in 1..20) add("La mesa $mesa no existe (1-20)")

        if (plato.isBlank()) add("Falta el plato")
        else if (plato !in menu) add("'$plato' no está en el menú")

        val cantidad = cantTxt.toIntOrNull()
        if (cantidad == null) add("Cantidad '$cantTxt' no es un número")
        else if (cantidad <= 0) add("La cantidad debe ser mayor que 0")
    }

    return if (motivos.isEmpty()) Validacion.Ok(Pedido(mesaTxt.toInt(), plato, cantTxt.toInt()))
    else Validacion.Error(linea, motivos)
}

fun main() {
    val menu = setOf("Ajiaco", "Arepa", "Bandeja")
    val cocina = Cocina(mutableMapOf("Ajiaco" to 5, "Arepa" to 10, "Bandeja" to 2))

    val entradas = listOf(
        "3; Ajiaco; 2",
        "25; Ajiaco; 1",
        "x; Sushi; -1",
        "4; Bandeja; 3",
        "5;Arepa;4",
        "sin formato",
        "7; Ajiaco; 4",
    )

    var procesados = 0
    for (linea in entradas) {
        when (val v = validar(linea, menu)) {
            is Validacion.Error -> {
                println("❌ \"${v.linea}\"")
                v.motivos.forEach { println("     · $it") }
            }
            is Validacion.Ok -> {
                // Aquí sí puede haber excepciones: las atrapamos una a una
                try {
                    val quedan = cocina.preparar(v.pedido)
                    procesados++
                    println("✅ Mesa ${v.pedido.mesa}: ${v.pedido.cantidad} × ${v.pedido.plato} (quedan $quedan)")
                } catch (e: StockInsuficienteException) {
                    println("⚠️ Mesa ${v.pedido.mesa}: ${e.message}. ¿Servimos ${e.quedan}?")
                } catch (e: IllegalStateException) {
                    println("🛑 ${e.message}")
                } finally {
                    // se ejecuta para cada pedido válido, haya ido bien o mal
                }
            }
        }
    }

    cocina.abierta = false
    val ultimo = runCatching { cocina.preparar(Pedido(1, "Arepa", 1)) }
    println("Después de cerrar: ${ultimo.exceptionOrNull()?.message ?: "preparado"}")

    println("\nProcesados $procesados de ${entradas.size}")
}
```

Salida:

```text
✅ Mesa 3: 2 × Ajiaco (quedan 3)
❌ "25; Ajiaco; 1"
     · La mesa 25 no existe (1-20)
❌ "x; Sushi; -1"
     · Mesa 'x' no es un número
     · 'Sushi' no está en el menú
     · La cantidad debe ser mayor que 0
⚠️ Mesa 4: Solo quedan 2 de Bandeja. ¿Servimos 2?
✅ Mesa 5: 4 × Arepa (quedan 6)
❌ "sin formato"
     · Formato: mesa;plato;cantidad
⚠️ Mesa 7: Solo quedan 3 de Ajiaco. ¿Servimos 3?
Después de cerrar: La cocina está cerrada

Procesados 2 de 7
```

Fíjate en las dos estrategias: los **errores del usuario** se devuelven como `Validacion.Error` (se juntan todos y se explican), y los **problemas de la cocina** se lanzan como excepciones y se atrapan donde sabemos qué hacer.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Atrapar un error | `try { } catch (e: Tipo) { }` |
| Limpiar siempre | `finally { }` o `.use { }` |
| Un valor por defecto si falla | `val x = try { ... } catch (e: ...) { default }` |
| Lanzar un error | `throw IllegalArgumentException("...")` |
| Validar parámetros | `require(cond) { "msg" }` |
| Validar el estado | `check(cond) { "msg" }` |
| "No debería pasar" | `error("msg")` |
| Mi propio error | `class MiError(...) : Exception("...")` |
| Ejecutar sin que lance | `runCatching { }` → `Result` |
| Error esperado para la UI | `sealed interface` con `Ok` / `Error` |
| En corrutinas | Relanzar `CancellationException`; `supervisorScope`; `CoroutineExceptionHandler` |
| En un Flow | Operador `.catch { }` |

---

## Errores comunes

- **`catch (e: Exception) { }` vacío**: el error desaparece en silencio. Registra o muestra algo.
- **Atrapar `CancellationException`** en corrutinas sin relanzarla: la corrutina no se cancela.
- **Usar excepciones para el flujo normal** (por ejemplo, `try { lista[i] } catch` para saber si existe): es lento y confuso. Usa `getOrNull`.
- **`catch` genérico antes que el específico**: el específico nunca se alcanza.
- **No leer el stack trace**: la respuesta casi siempre está en la primera línea de tu paquete.
- **Lanzar `Exception` genérica**: quien llama no puede distinguir. Usa una más concreta o la tuya.
- **`try` dentro de un composable**: el manejo de errores va en el ViewModel; la UI solo muestra el estado.

---

## Ejercicios

1. **Lee el error.** Escribe `listOf(1, 2, 3)[5]`, ejecútalo y explica qué dice cada línea del stack trace.
2. **Calculadora segura.** `fun dividir(a: Int, b: Int): Int` que lance `IllegalArgumentException` si `b == 0` (con `require`). Llámala con `runCatching` y muestra el mensaje.
3. **Mesa.** Usa la clase `Mesa` del punto 4.1: crea una de 4 sillas, sienta 3 y luego 2 personas. Atrapa el error y muestra "Mesa llena".
4. **Excepción propia.** Crea `PagoRechazadoException(val motivo: String)` y una función `pagar(monto: Int)` que la lance si el monto es mayor que 500 000.
5. **Corrutina.** En [play.kotlinlang.org](https://play.kotlinlang.org), lanza una corrutina con `try/catch (e: Exception)` alrededor de `delay(5000)` y cancélala a los 100 ms. ¿Qué se imprime? Arréglalo relanzando la cancelación.

---

## Fuentes

- [Excepciones (kotlinlang.org)](https://kotlinlang.org/docs/exceptions.html)
- [Funciones de precondición: `require`, `check`, `error`](https://kotlinlang.org/docs/exceptions.html#precondition-functions)
- [`Result` y `runCatching`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-result/)
- [Excepciones en corrutinas](https://kotlinlang.org/docs/exception-handling.html)
- [Cancelación y `CancellationException`](https://kotlinlang.org/docs/cancellation-and-timeouts.html)
- [Buenas prácticas de corrutinas en Android](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)
