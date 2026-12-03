# Kotlin: funciones, lambdas y colecciones

> Las funciones son las piezas con las que se arma todo programa. Vemos cómo declararlas, parámetros con valor por defecto y con nombre, funciones de una línea, `vararg`, funciones de extensión, **lambdas** y **funciones de orden superior** (las que reciben otras funciones), las *scope functions* (`let`, `apply`, `also`, `run`, `with`) y las **colecciones** (`List`, `Set`, `Map`) con `map`, `filter`, `groupBy` y compañía.
> Al final, la **caja registradora** de la cocina: reportes del día sin un solo bucle.
> Tema anterior: [Expresiones, control de flujo y bucles](37-kotlin-control-flujo.md). Siguiente: [Excepciones](39-kotlin-excepciones.md).

---

## 1. La idea: una receta con nombre

Una función es una **receta**: recibe ingredientes (parámetros), hace algo y devuelve un resultado.

```kotlin
fun calcularTotal(precio: Int, cantidad: Int): Int {
    return precio * cantidad
}

val total = calcularTotal(18000, 2)    // 36000
```

| Parte | En el ejemplo |
|---|---|
| `fun` | Palabra para declarar una función |
| Nombre | `calcularTotal` (verbo, en camelCase) |
| Parámetros | `precio: Int, cantidad: Int` (siempre con tipo) |
| Tipo de retorno | `: Int` |
| Cuerpo | Entre `{ }` |

Si no devuelve nada útil, el tipo es `Unit` y se puede omitir:

```kotlin
fun saludar(nombre: String) {
    println("¡Hola, $nombre!")
}
```

---

## 2. Funciones de una sola expresión

Si el cuerpo es una sola expresión, quita las llaves y el `return`:

```kotlin
fun calcularTotal(precio: Int, cantidad: Int) = precio * cantidad

fun esCaro(precio: Int) = precio > 20_000

fun etiqueta(estado: Estado) = when (estado) {
    Estado.PENDIENTE -> "Pendiente"
    Estado.LISTO -> "Listo"
}
```

El tipo de retorno se deduce solo. En funciones públicas importantes, conviene escribirlo para que quede claro.

---

## 3. Parámetros

### 3.1 Valores por defecto

```kotlin
fun crearPlato(nombre: String, precio: Int = 10_000, picante: Boolean = false) =
    "$nombre ($precio)${if (picante) " 🌶️" else ""}"

crearPlato("Arepa")                 // usa los valores por defecto
crearPlato("Ajiaco", 18_000)
```

### 3.2 Argumentos con nombre

Puedes decir **qué parámetro es cada valor**, en el orden que quieras. Hace el código mucho más legible:

```kotlin
crearPlato(nombre = "Changua", picante = true)      // se salta precio
crearPlato(precio = 5_000, nombre = "Tinto")
```

Así funcionan todos los composables de Compose: `Text(text = "Hola", color = Color.Red, maxLines = 1)`.

### 3.3 `vararg`: cuantos quieras

```kotlin
fun sumar(vararg precios: Int): Int = precios.sum()

sumar(1000, 2000, 3000)          // 6000
val lista = intArrayOf(5, 10)
sumar(*lista)                    // el * "desempaqueta" un array
```

### 3.4 Los parámetros son `val`

No se pueden reasignar dentro de la función:

```kotlin
fun descontar(precio: Int) {
    // precio = precio - 1000      // ❌
    val conDescuento = precio - 1000   // ✅ usa otra variable
}
```

---

## 4. Funciones de extensión

Añaden una función a una clase que **no es tuya** (como `String` o `Int`), sin tocarla:

```kotlin
fun Int.comoPesos(): String = "$ " + "%,d".format(this).replace(',', '.')

18000.comoPesos()     // "$ 18.000"

fun String.capitalizar(): String = replaceFirstChar { it.uppercase() }

"ajiaco".capitalizar()   // "Ajiaco"
```

Dentro, `this` es el objeto sobre el que se llama. Las verás mucho en Android: `Context.tienePermiso(...)`, `Modifier.miBorde()`, `Flow.ubicaciones()`.

> Una extensión **no** puede acceder a lo `private` de la clase. Es solo azúcar: por dentro es una función normal que recibe el objeto como primer parámetro.

---

## 5. Lambdas: funciones sin nombre

Una **lambda** es una función que puedes guardar en una variable o pasar como parámetro:

```kotlin
val doble: (Int) -> Int = { x -> x * 2 }
doble(5)   // 10

val saludar = { nombre: String -> "Hola, $nombre" }
val decirHola: () -> Unit = { println("Hola") }
```

| Tipo de función | Significa |
|---|---|
| `() -> Unit` | Sin parámetros, no devuelve nada (un `onClick`) |
| `(Int) -> Int` | Recibe un `Int`, devuelve un `Int` |
| `(String, Int) -> Boolean` | Recibe dos cosas, devuelve un `Boolean` |
| `((Int) -> Unit)?` | Una lambda que puede ser `null` |

### 5.1 `it`

Si la lambda tiene **un solo** parámetro, puedes no nombrarlo y usar `it`:

```kotlin
val doble: (Int) -> Int = { it * 2 }
```

### 5.2 La última línea es el resultado

```kotlin
val conIva: (Int) -> Int = { precio ->
    val iva = precio * 19 / 100
    precio + iva            // ← esto se devuelve
}
```

---

## 6. Funciones de orden superior

Son funciones que **reciben** o **devuelven** otras funciones. Así es como funcionan `onClick`, `map`, `filter`, `LaunchedEffect`...

```kotlin
fun aplicarATodos(precios: List<Int>, operacion: (Int) -> Int): List<Int> {
    val resultado = mutableListOf<Int>()
    for (p in precios) resultado += operacion(p)
    return resultado
}

aplicarATodos(listOf(1000, 2000)) { it * 2 }      // [2000, 4000]
```

### Lambda al final: fuera de los paréntesis

Si el **último** parámetro es una función, la lambda puede ir **fuera** de los paréntesis. Si es el único, los paréntesis desaparecen:

```kotlin
aplicarATodos(precios, { it * 2 })     // se puede
aplicarATodos(precios) { it * 2 }      // ✅ lo normal

repeat(3) { println("Hola") }
Button(onClick = { contar() }) { Text("Contar") }   // el contenido es la lambda final
```

### Referencias a funciones: `::`

Si ya tienes una función con la forma correcta, pásala por su nombre:

```kotlin
fun esCaro(p: Int) = p > 20_000

precios.filter(::esCaro)
Button(onClick = viewModel::guardar) { Text("Guardar") }
```

### Devolver una función

```kotlin
fun descuentoDe(porcentaje: Int): (Int) -> Int = { precio -> precio - precio * porcentaje / 100 }

val black = descuentoDe(30)
black(10_000)    // 7000
```

---

## 7. Scope functions: `let`, `run`, `with`, `apply`, `also`

Ejecutan un bloque **sobre un objeto**. Se diferencian en cómo llamas al objeto dentro (`it` o `this`) y en lo que devuelven:

| Función | Dentro se llama | Devuelve | Úsala para… |
|---|---|---|---|
| `let` | `it` | El resultado del bloque | Hacer algo **si no es null**: `x?.let { }` |
| `run` | `this` | El resultado del bloque | Calcular algo usando muchas propiedades del objeto |
| `with(x)` | `this` | El resultado del bloque | Igual que `run`, cuando no es null |
| `apply` | `this` | **El objeto** | **Configurar** un objeto al crearlo |
| `also` | `it` | **El objeto** | Hacer algo extra (log, guardar) sin cambiar la cadena |

```kotlin
// let: solo si no es null
pedido.nota?.let { println("Nota: $it") }

// apply: configurar y devolver el mismo objeto
val intent = Intent(context, MainActivity::class.java).apply {
    putExtra("pedidoId", 42)
    flags = Intent.FLAG_ACTIVITY_NEW_TASK
}

// also: un efecto secundario en medio de una cadena
val plato = crearPlato("Ajiaco").also { println("Creado: $it") }

// run: calcular con el objeto
val resumen = pedido.run { "$plato x$cantidad = ${precio * cantidad}" }

// with: igual que run, el objeto va como parámetro
val texto = with(StringBuilder()) {
    append("Hola ")
    append("mundo")
    toString()
}
```

> **No las anides mucho.** `a?.let { b?.let { c.apply { ... } } }` es difícil de leer. Si hay más de dos niveles, usa variables con nombre.

---

## 8. Colecciones

### 8.1 Los tres tipos

| Tipo | Qué es | Solo lectura | Modificable |
|---|---|---|---|
| **List** | Elementos en orden, se pueden repetir | `listOf(...)` | `mutableListOf(...)` |
| **Set** | Sin repetidos, sin orden fijo | `setOf(...)` | `mutableSetOf(...)` |
| **Map** | Pares clave → valor | `mapOf(k to v)` | `mutableMapOf(...)` |

```kotlin
val platos = listOf("Ajiaco", "Arepa", "Ajiaco")
val unicos = setOf("Ajiaco", "Arepa", "Ajiaco")        // [Ajiaco, Arepa]
val precios = mapOf("Ajiaco" to 18000, "Arepa" to 6000)

platos[0]                 // "Ajiaco"
platos.size               // 3
platos.first()            // "Ajiaco"
platos.lastOrNull()       // "Ajiaco"
platos.getOrNull(10)      // null (sin caerse)
"Arepa" in platos         // true
precios["Ajiaco"]         // 18000
precios["Sushi"]          // null
precios.getOrDefault("Sushi", 0)   // 0
```

> **En el estado de una pantalla usa siempre `List`, no `MutableList`.** Para cambiarla, crea una lista nueva: `lista + x`, `lista - x`, `lista.map { }`. Así el `StateFlow` detecta el cambio (ver [ViewModel](02-viewmodel.md)).

### 8.2 Transformar

```kotlin
data class Plato(val nombre: String, val precio: Int, val categoria: String)

val menu = listOf(
    Plato("Ajiaco", 18000, "Sopa"),
    Plato("Sancocho", 16000, "Sopa"),
    Plato("Bandeja paisa", 25000, "Fuerte"),
    Plato("Arepa", 6000, "Entrada"),
)

menu.map { it.nombre }                     // [Ajiaco, Sancocho, Bandeja paisa, Arepa]
menu.mapIndexed { i, p -> "${i + 1}. ${p.nombre}" }
menu.mapNotNull { if (it.precio > 20000) it.nombre else null }   // descarta los null
menu.flatMap { it.nombre.split(" ") }      // aplana listas de listas
menu.associate { it.nombre to it.precio }  // a un Map
menu.associateBy { it.nombre }             // Map nombre -> Plato
```

### 8.3 Filtrar y buscar

```kotlin
menu.filter { it.precio < 20000 }
menu.filterNot { it.categoria == "Sopa" }
menu.first { it.categoria == "Fuerte" }          // 💥 si no hay ninguno
menu.firstOrNull { it.categoria == "Postre" }    // null
menu.find { it.nombre.startsWith("A") }          // igual que firstOrNull
menu.any { it.precio > 20000 }                   // ¿alguno?  true
menu.all { it.precio > 1000 }                    // ¿todos?   true
menu.none { it.precio == 0 }                     // ¿ninguno? true
menu.count { it.categoria == "Sopa" }            // 2
menu.indexOfFirst { it.nombre == "Arepa" }       // 3
```

### 8.4 Ordenar, agrupar, partir

```kotlin
menu.sortedBy { it.precio }                     // de menor a mayor
menu.sortedByDescending { it.precio }
menu.sortedWith(compareBy({ it.categoria }, { it.nombre }))

menu.groupBy { it.categoria }
// {Sopa=[Ajiaco, Sancocho], Fuerte=[Bandeja paisa], Entrada=[Arepa]}

val (baratos, caros) = menu.partition { it.precio < 17000 }

menu.take(2); menu.drop(2); menu.takeLast(1)
menu.chunked(2)          // [[Ajiaco, Sancocho], [Bandeja, Arepa]]
menu.distinctBy { it.categoria }
menu.zip(listOf(5, 3, 8, 2))   // pares (plato, cantidad)
```

### 8.5 Calcular

```kotlin
menu.sumOf { it.precio }              // 65000
menu.maxByOrNull { it.precio }        // Bandeja paisa
menu.minOf { it.precio }              // 6000
menu.map { it.precio }.average()      // 16250.0
menu.fold(0) { acc, p -> acc + p.precio }     // como sumOf, pero general
menu.joinToString(", ") { it.nombre }         // "Ajiaco, Sancocho, Bandeja paisa, Arepa"
```

### 8.6 Modificar (solo las mutables)

```kotlin
val pedido = mutableListOf("Ajiaco")
pedido += "Arepa"          // add
pedido.add(0, "Tinto")
pedido.remove("Ajiaco")
pedido.removeAll { it.startsWith("T") }
pedido.clear()

val stock = mutableMapOf("Ajiaco" to 10)
stock["Arepa"] = 20
stock["Ajiaco"] = stock.getValue("Ajiaco") - 1
stock.getOrPut("Tinto") { 50 }
```

### 8.7 Secuencias: para listas enormes

Cada `map`/`filter` sobre una `List` crea una lista nueva. Con millones de elementos, usa `asSequence()`: procesa **uno a uno** y solo lo necesario (como un `Flow`, pero sin corrutinas):

```kotlin
(1..1_000_000).asSequence()
    .map { it * 2 }
    .filter { it % 3 == 0 }
    .take(5)
    .toList()          // solo procesa hasta encontrar 5
```

---

## 9. Funciones locales, `inline` y genéricas (un poco más avanzado)

```kotlin
// Función dentro de otra (solo existe allí)
fun procesar(pedidos: List<Int>): Int {
    fun valido(p: Int) = p > 0
    return pedidos.filter(::valido).sum()
}

// Genérica: funciona con cualquier tipo T
fun <T> primeroOVacio(lista: List<T>, vacio: T): T = lista.firstOrNull() ?: vacio
primeroOVacio(listOf("a"), "-")      // "a"
primeroOVacio(emptyList<Int>(), 0)   // 0

// inline: copia el cuerpo de la lambda en el sitio donde se llama (sin coste extra)
inline fun medir(nombre: String, bloque: () -> Unit) {
    val inicio = System.nanoTime()
    bloque()
    println("$nombre tardó ${(System.nanoTime() - inicio) / 1_000_000} ms")
}
medir("ordenar") { menu.sortedBy { it.precio } }
```

`filter`, `map`, `let`, `apply`... son todas `inline`. Por eso puedes hacer `return` dentro de un `forEach` y sale de la función de fuera (ver [Control de flujo](37-kotlin-control-flujo.md)).

---

## 10. Proyecto: la caja registradora (sin bucles)

Reportes del día con funciones, extensiones, lambdas y colecciones. Pégalo en [play.kotlinlang.org](https://play.kotlinlang.org).

```kotlin
enum class Categoria { SOPA, FUERTE, ENTRADA, BEBIDA }
enum class Pago { EFECTIVO, TARJETA, NEQUI }

data class Plato(val nombre: String, val precio: Int, val categoria: Categoria)
data class Linea(val plato: Plato, val cantidad: Int) {
    val subtotal get() = plato.precio * cantidad
}
data class Venta(val mesa: Int, val lineas: List<Linea>, val pago: Pago, val propina: Int = 0) {
    val total get() = lineas.sumOf { it.subtotal } + propina
}

// ---------- Extensiones ----------
fun Int.comoPesos() = "$ " + "%,d".format(this).replace(',', '.')
fun List<Venta>.totalDelDia() = sumOf { it.total }
fun List<Venta>.lineas() = flatMap { it.lineas }

// ---------- Orden superior ----------
fun List<Venta>.reporte(titulo: String, agrupar: (Linea) -> String): String =
    lineas()
        .groupBy(agrupar)
        .mapValues { (_, ls) -> ls.sumOf { it.subtotal } }
        .entries
        .sortedByDescending { it.value }
        .joinToString("\n", prefix = "== $titulo ==\n") { (k, v) -> "  ${k.padEnd(14)} ${v.comoPesos()}" }

fun descuento(porcentaje: Int): (Int) -> Int = { it - it * porcentaje / 100 }

fun main() {
    val ajiaco = Plato("Ajiaco", 18000, Categoria.SOPA)
    val bandeja = Plato("Bandeja paisa", 25000, Categoria.FUERTE)
    val arepa = Plato("Arepa", 6000, Categoria.ENTRADA)
    val limonada = Plato("Limonada", 5000, Categoria.BEBIDA)

    val ventas = listOf(
        Venta(1, listOf(Linea(ajiaco, 2), Linea(limonada, 2)), Pago.EFECTIVO, propina = 4000),
        Venta(2, listOf(Linea(bandeja, 1), Linea(arepa, 3)), Pago.NEQUI),
        Venta(3, listOf(Linea(ajiaco, 1), Linea(bandeja, 2), Linea(limonada, 3)), Pago.TARJETA, propina = 8000),
        Venta(1, listOf(Linea(arepa, 2)), Pago.EFECTIVO),
    )

    println("Total del día: ${ventas.totalDelDia().comoPesos()}")
    println(ventas.reporte("Por plato") { it.plato.nombre })
    println(ventas.reporte("Por categoría") { it.plato.categoria.name.lowercase() })

    // Por forma de pago (con groupingBy + fold)
    ventas.groupingBy { it.pago }
        .fold(0) { acc, v -> acc + v.total }
        .forEach { (pago, total) -> println("  $pago: ${total.comoPesos()}") }

    // El plato estrella y la mesa que más gastó
    val estrella = ventas.lineas()
        .groupBy { it.plato.nombre }
        .maxByOrNull { (_, ls) -> ls.sumOf { it.cantidad } }
        ?.key ?: "—"
    val mejorMesa = ventas.groupBy { it.mesa }.mapValues { (_, vs) -> vs.totalDelDia() }.maxByOrNull { it.value }
    println("Plato estrella: $estrella")
    mejorMesa?.let { (mesa, total) -> println("Mesa que más gastó: $mesa (${total.comoPesos()})") }

    // Precios con descuento del 15 % para mañana
    val happyHour = descuento(15)
    println(listOf(ajiaco, bandeja, arepa, limonada)
        .joinToString(prefix = "Mañana: ") { "${it.nombre} ${happyHour(it.precio).comoPesos()}" })

    // ¿Alguna venta sin propina en tarjeta?
    val todasConPropina = ventas.filter { it.pago == Pago.TARJETA }.none { it.propina == 0 }
    println("Todas las de tarjeta dejaron propina: $todasConPropina")
}
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Declarar una función | `fun nombre(p: Tipo): Retorno { }` |
| Una línea | `fun doble(x: Int) = x * 2` |
| Parámetros opcionales | `fun f(a: Int = 0)` + llamar con nombre `f(a = 5)` |
| Añadir una función a una clase ajena | `fun String.miFuncion() = ...` |
| Guardar una función | `val f: (Int) -> Int = { it * 2 }` |
| Pasar una función | `lista.filter { it > 0 }` / `lista.filter(::esValido)` |
| Hacer algo si no es null | `x?.let { }` |
| Configurar un objeto | `Objeto().apply { prop = ... }` |
| Transformar / filtrar | `map`, `filter`, `mapNotNull`, `flatMap` |
| Buscar | `firstOrNull`, `find`, `any`, `all`, `none`, `count` |
| Agrupar / ordenar | `groupBy`, `sortedBy`, `partition`, `associateBy` |
| Calcular | `sumOf`, `maxByOrNull`, `average`, `fold`, `joinToString` |
| Listas enormes | `asSequence()` |

---

## Errores comunes

- **`first { }` cuando puede no haber ninguno**: `NoSuchElementException`. Usa `firstOrNull`.
- **`lista[i]` fuera de rango**: usa `getOrNull(i)`.
- **Modificar una `MutableList` del estado** en vez de crear una nueva: Compose no se entera del cambio.
- **Olvidar el tipo de retorno** en una función de bloque: `fun total() { return 5 }` no compila (el tipo es `Unit`).
- **Confundir `apply` y `let`**: `apply` devuelve el objeto; `let` devuelve lo que pongas al final.
- **Encadenar 10 operaciones en una lista enorme**: crea 10 listas intermedias. Usa `asSequence()`.
- **Usar `it` en lambdas anidadas**: no se sabe cuál es cuál. Pon nombres.

---

## Ejercicios

1. **Extensión.** Crea `fun String.esPlatoValido(): Boolean` que devuelva `true` si tiene entre 3 y 30 letras y no está en blanco.
2. **Por defecto.** Escribe `fun precioFinal(precio: Int, iva: Double = 0.19, propina: Int = 0): Int` y llámala de tres formas distintas usando argumentos con nombre.
3. **Orden superior.** Haz `fun repetirHasta(veces: Int, accion: (Int) -> Boolean)` que llame a `accion` hasta que devuelva `false` o se acaben las veces.
4. **Colecciones.** Con el `menu` del punto 8, obtén: el plato más barato de cada categoría (`groupBy` + `minBy`), y un texto "Sopa: Ajiaco, Sancocho".
5. **Proyecto.** Añade a la caja un reporte "por mesa" reutilizando `reporte(...)`. Pista: el agrupador recibe una `Linea`, así que tendrás que cambiar la función para que reciba `Venta`.

---

## Fuentes

- [Funciones (kotlinlang.org)](https://kotlinlang.org/docs/functions.html)
- [Lambdas y funciones de orden superior](https://kotlinlang.org/docs/lambdas.html)
- [Funciones de extensión](https://kotlinlang.org/docs/extensions.html)
- [Scope functions](https://kotlinlang.org/docs/scope-functions.html)
- [Colecciones: visión general](https://kotlinlang.org/docs/collections-overview.html)
- [Operaciones de colecciones](https://kotlinlang.org/docs/collection-operations.html)
- [Secuencias](https://kotlinlang.org/docs/sequences.html)
- [Funciones inline](https://kotlinlang.org/docs/inline-functions.html)
