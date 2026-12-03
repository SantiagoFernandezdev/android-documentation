# Kotlin: expresiones, control de flujo y bucles

> Cómo toma decisiones un programa y cómo repite cosas. Vemos la diferencia entre **expresión** e **instrucción** (la clave de Kotlin), los operadores, `if` y `when` que devuelven valores, los rangos, los bucles `for`, `while` y `repeat`, y cómo cortar un bucle con `break`, `continue` y etiquetas.
> Al final, un **menú de cocina en consola** con un bucle principal.
> Tema anterior: [Textos y formatos a fondo](67-kotlin-textos-formatos.md). Siguiente: [Funciones y lambdas](38-kotlin-funciones.md).

---

## 1. La idea: expresiones e instrucciones

- Una **expresión** **produce un valor**: `2 + 3`, `precio * cantidad`, `nombre.length`.
- Una **instrucción** **hace algo** pero no produce valor: `val x = 5`, `println("hola")`.

En Kotlin, casi todo es una expresión: `if`, `when` y `try` **devuelven valores**. Esto permite escribir código más corto y sin `var`:

```kotlin
// En Java (if como instrucción) necesitas una variable mutable
var mensaje: String
if (stock > 0) mensaje = "Disponible" else mensaje = "Agotado"

// En Kotlin (if como expresión)
val mensaje = if (stock > 0) "Disponible" else "Agotado"
```

> Por eso Kotlin **no tiene** el operador ternario `condición ? a : b`: no le hace falta, `if` ya lo hace.

---

## 2. Operadores

### 2.1 Comparación

| Operador | Significa |
|---|---|
| `==` / `!=` | Igual / distinto (compara el **contenido**) |
| `===` / `!==` | Es / no es **el mismo objeto** |
| `<`, `>`, `<=`, `>=` | Menor, mayor... (funciona con números, textos, fechas) |

```kotlin
"ajiaco" == "ajiaco"     // true
"arepa" < "bandeja"      // true (orden alfabético)
```

### 2.2 Lógicos

| Operador | Significa | Ejemplo |
|---|---|---|
| `&&` | y | `abierto && hayMesas` |
| `\|\|` | o | `esVip \|\| total > 100_000` |
| `!` | no | `!agotado` |

Se evalúan **en corto**: en `a && b`, si `a` es `false`, `b` ni se mira. Útil para protegerse de nulls:

```kotlin
if (nota != null && nota.isNotBlank()) { ... }
```

### 2.3 Pertenencia y rangos

```kotlin
val hora = 14
hora in 12..15                 // true: está entre 12 y 15 (incluidos)
hora !in 0..5                  // true
"aji" in "ajiaco"              // true: contiene
"Arepa" in listOf("Arepa", "Ajiaco")   // true
```

---

## 3. `if`

### 3.1 Como instrucción

```kotlin
if (stock == 0) {
    println("Agotado")
} else if (stock < 5) {
    println("Últimas unidades")
} else {
    println("Disponible")
}
```

### 3.2 Como expresión

Cuando lo usas para dar un valor, el `else` es **obligatorio**. El valor es la **última línea** de cada bloque:

```kotlin
val precioFinal = if (esVip) {
    println("Aplicando descuento")
    precio * 0.9            // ← este es el valor
} else {
    precio.toDouble()
}
```

En Compose lo usarás todo el tiempo:

```kotlin
Text(if (abierto) "Abierto" else "Cerrado")
Icon(if (favorito) Icons.Filled.Star else Icons.Outlined.StarBorder, null)
```

---

## 4. `when`: el `if` con muchas ramas

`when` compara un valor con varias opciones. Es el `switch` de otros lenguajes, pero mucho más potente.

### 4.1 Con un valor

```kotlin
val dia = 6
val nombre = when (dia) {
    1 -> "Lunes"
    2 -> "Martes"
    6, 7 -> "Fin de semana"        // varias opciones
    in 3..5 -> "Entre semana"      // un rango
    else -> "Día no válido"
}
```

### 4.2 Sin valor (como `if` encadenados)

```kotlin
val mensaje = when {
    temperatura > 30 -> "Hace calor: limonada"
    temperatura < 12 -> "Hace frío: ajiaco"
    lloviendo -> "Chocolate con queso"
    else -> "Lo que quieras"
}
```

Se queda con la **primera** rama que se cumple.

### 4.3 Con tipos (`is`)

```kotlin
fun describir(x: Any): String = when (x) {
    is Int -> "Número: ${x * 2}"           // smart cast a Int
    is String -> "Texto de ${x.length} letras"
    is List<*> -> "Lista de ${x.size}"
    null -> "Nada"
    else -> "Otra cosa"
}
```

### 4.4 Exhaustivo con `enum` y `sealed`

Si el `when` cubre **todos** los casos posibles de un `enum` o una `sealed interface`, no necesitas `else`, y si algún día añades un caso nuevo, **el compilador te avisa** de todos los `when` que te faltan. Esto es lo que usas para el estado de una pantalla:

```kotlin
enum class Estado { PENDIENTE, COCINANDO, LISTO, ENTREGADO }

fun color(e: Estado) = when (e) {
    Estado.PENDIENTE -> "gris"
    Estado.COCINANDO -> "naranja"
    Estado.LISTO -> "verde"
    Estado.ENTREGADO -> "azul"
    // sin else: si añades CANCELADO, esto deja de compilar ✅
}

sealed interface UiState {
    data object Cargando : UiState
    data class Exito(val platos: List<String>) : UiState
    data class Error(val mensaje: String) : UiState
}

fun pintar(s: UiState) = when (s) {
    UiState.Cargando -> "⏳"
    is UiState.Exito -> "${s.platos.size} platos"
    is UiState.Error -> "❌ ${s.mensaje}"
}
```

> Verás este patrón en [Estado del ViewModel a la pantalla](10-estado-en-compose.md).

### 4.5 Guardas en `when` (Kotlin 2.2+)

Puedes añadir una condición extra a una rama con `if`:

```kotlin
when (s) {
    is UiState.Exito if s.platos.isEmpty() -> "Sin platos"
    is UiState.Exito -> "${s.platos.size} platos"
    else -> "…"
}
```

---

## 5. Rangos y progresiones

```kotlin
1..5                  // 1, 2, 3, 4, 5   (incluye el 5)
1..<5                 // 1, 2, 3, 4      (sin el 5)  — igual que 1 until 5
5 downTo 1            // 5, 4, 3, 2, 1
0..20 step 5          // 0, 5, 10, 15, 20
'a'..'e'              // a, b, c, d, e

(1..10).count()       // 10
(1..10).sum()         // 55
(1..10).random()      // un número al azar
```

---

## 6. Bucles

### 6.1 `for`: recorrer algo

```kotlin
// Un rango
for (i in 1..3) println("Mesa $i")

// Una lista
val platos = listOf("Ajiaco", "Bandeja", "Arepa")
for (plato in platos) println(plato)

// Con el índice
for ((i, plato) in platos.withIndex()) println("${i + 1}. $plato")
for (i in platos.indices) println("$i -> ${platos[i]}")

// Un mapa
val precios = mapOf("Ajiaco" to 18000, "Arepa" to 6000)
for ((nombre, precio) in precios) println("$nombre: $precio")

// Al revés y saltando
for (i in 10 downTo 0 step 2) print("$i ")    // 10 8 6 4 2 0
```

### 6.2 `while` y `do-while`: mientras se cumpla

```kotlin
var segundos = 5
while (segundos > 0) {
    println("Quedan $segundos")
    segundos--
}
println("¡Listo!")

// do-while: se ejecuta al menos UNA vez (la condición va al final)
var intento: String
do {
    intento = leerTexto()
} while (intento.isBlank())
```

| Bucle | Úsalo cuando… |
|---|---|
| `for` | Sabes **qué** recorrer (una lista, un rango) |
| `while` | Repites **hasta que** algo cambie |
| `do-while` | Igual, pero tiene que ejecutarse al menos una vez (pedir datos) |
| `repeat(n)` | Quieres repetir algo `n` veces sin necesitar el índice |

### 6.3 `repeat`

```kotlin
repeat(3) { println("¡Pedido listo!") }
repeat(3) { i -> println("Vuelta $i") }    // i va de 0 a 2
```

### 6.4 En Kotlin, muchas veces no necesitas un bucle

Las funciones de colecciones (las ves en [Funciones y lambdas](38-kotlin-funciones.md)) sustituyen la mayoría de bucles:

```kotlin
// Con bucle
var total = 0
for (p in pedido) total += p.precio

// Sin bucle
val total2 = pedido.sumOf { it.precio }
val baratos = pedido.filter { it.precio < 10_000 }
val nombres = pedido.map { it.nombre }
```

---

## 7. Cortar un bucle: `break`, `continue` y etiquetas

```kotlin
for (plato in platos) {
    if (plato == "Agotado") continue    // salta a la siguiente vuelta
    if (plato == "FIN") break           // sale del bucle
    println(plato)
}
```

### Etiquetas: salir de un bucle de fuera

Con bucles anidados, `break` solo sale del de dentro. Con una **etiqueta** (`nombre@`) eliges cuál:

```kotlin
buscar@ for (mesa in 1..5) {
    for (silla in 1..4) {
        if (estaLibre(mesa, silla)) {
            println("Libre: mesa $mesa, silla $silla")
            break@buscar          // sale de LOS DOS bucles
        }
    }
}
```

### `return` dentro de un `forEach`

`forEach` recibe una lambda, así que `return` sale de **la función entera**. Para "saltar este elemento" usa `return@forEach`:

```kotlin
fun imprimirDisponibles(platos: List<String>) {
    platos.forEach { p ->
        if (p.startsWith("X")) return@forEach   // como continue
        println(p)
    }
    println("Fin")                              // sí se imprime
}
```

> No hay `break` dentro de `forEach`. Si necesitas cortar, usa un `for` normal, o `takeWhile`/`firstOrNull`.

---

## 8. Más expresiones útiles

```kotlin
// Elvis como expresión de control
val nombre = pedido.cliente ?: "Cliente sin nombre"
val id = buscarId() ?: return                  // salir si es null
val precio = texto.toIntOrNull() ?: throw IllegalArgumentException("Precio no válido")

// try también es una expresión (ver el tema de Excepciones)
val numero = try { texto.toInt() } catch (e: NumberFormatException) { 0 }

// takeIf / takeUnless: el valor o null
val nota = textoNota.takeIf { it.isNotBlank() }       // null si está vacío
val desc = descuento.takeUnless { it > 50 } ?: 50     // máximo 50
```

---

## 9. Proyecto: menú de cocina en consola

Un programa con un **bucle principal** que muestra un menú, lee la opción y actúa con `when`. Como en play.kotlinlang.org no se puede escribir por teclado, simulamos lo que teclea el usuario con una lista.

```kotlin
enum class Estado { PENDIENTE, COCINANDO, LISTO }

data class Pedido(val id: Int, val plato: String, val precio: Int, val estado: Estado = Estado.PENDIENTE)

// Simula lo que el usuario escribe, una línea cada vez
val entradas = ArrayDeque(listOf("1", "Ajiaco", "18000", "1", "Arepa", "6000", "1", "Bandeja", "abc",
                                  "3", "1", "3", "1", "2", "4", "9", "0"))
fun leer(pregunta: String): String {
    val r = entradas.removeFirstOrNull() ?: "0"
    println("$pregunta $r")
    return r
}

fun main() {
    val pedidos = mutableListOf<Pedido>()
    var siguienteId = 1

    menu@ while (true) {
        println("\n--- COCINA ---")
        println("1. Nuevo pedido   2. Ver pedidos   3. Avanzar pedido   4. Resumen   0. Salir")

        when (leer(">")) {
            "1" -> {
                val plato = leer("Plato:").trim()
                if (plato.isBlank()) { println("Nombre vacío"); continue@menu }
                val precio = leer("Precio:").toIntOrNull()
                if (precio == null || precio <= 0) {
                    println("❌ Precio no válido, pedido cancelado")
                    continue@menu
                }
                pedidos += Pedido(siguienteId++, plato, precio)
                println("✅ Pedido #${siguienteId - 1} creado")
            }

            "2" -> {
                if (pedidos.isEmpty()) println("No hay pedidos")
                for ((i, p) in pedidos.withIndex()) {
                    val icono = when (p.estado) {
                        Estado.PENDIENTE -> "⏳"
                        Estado.COCINANDO -> "🍳"
                        Estado.LISTO -> "✅"
                    }
                    println("${i + 1}. #${p.id} ${p.plato.padEnd(10)} %,7d $icono".format(p.precio))
                }
            }

            "3" -> {
                val id = leer("Id del pedido:").toIntOrNull() ?: continue@menu
                val i = pedidos.indexOfFirst { it.id == id }
                if (i == -1) { println("No existe el pedido #$id"); continue@menu }
                val actual = pedidos[i]
                val nuevo = when (actual.estado) {
                    Estado.PENDIENTE -> Estado.COCINANDO
                    Estado.COCINANDO -> Estado.LISTO
                    Estado.LISTO -> { println("Ya estaba listo"); continue@menu }
                }
                pedidos[i] = actual.copy(estado = nuevo)
                println("#$id ahora está $nuevo")
            }

            "4" -> {
                val total = pedidos.sumOf { it.precio }
                val listos = pedidos.count { it.estado == Estado.LISTO }
                val mensaje = when {
                    pedidos.isEmpty() -> "Día tranquilo"
                    listos == pedidos.size -> "¡Todo listo!"
                    else -> "Faltan ${pedidos.size - listos} por terminar"
                }
                println("Pedidos: ${pedidos.size} · Total: %,d · $mensaje".format(total))
            }

            "0" -> { println("¡Hasta luego!"); break@menu }

            else -> println("Opción no válida")
        }
    }
}
```

Lee el código buscando: `when` como instrucción y como expresión, `continue@menu` y `break@menu`, `?:` con `continue`, `for` con `withIndex`, rangos implícitos y la `data class` con `copy`.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Elegir un valor entre dos | `val x = if (c) a else b` |
| Elegir entre muchos | `val x = when (v) { 1 -> ...; in 2..5 -> ...; else -> ... }` |
| Condiciones sin valor | `when { a > b -> ...; else -> ... }` |
| Según el tipo | `when (x) { is String -> ... }` |
| Que el compilador me avise de casos que faltan | `when` sobre `enum` o `sealed` sin `else` |
| Un rango | `1..10`, `1..<10`, `10 downTo 1`, `step 2` |
| Recorrer | `for (x in lista)`, `for ((i, x) in lista.withIndex())` |
| Repetir mientras | `while (cond) { }` / `do { } while (cond)` |
| Repetir n veces | `repeat(n) { }` |
| Saltar / salir | `continue` / `break` (con `@etiqueta` para bucles de fuera) |
| Saltar en `forEach` | `return@forEach` |

---

## Errores comunes

- **Olvidar el `else`** en un `if` o `when` usado como expresión: no compila.
- **Poner `else` en un `when` de `enum`/`sealed`**: compila, pero pierdes el aviso cuando añades un caso nuevo.
- **`return` dentro de `forEach`** pensando que es `continue`: sale de la función entera. Usa `return@forEach`.
- **Bucle infinito** con `while`: olvidas cambiar la variable de la condición (`segundos--`).
- **`1..lista.size`** para recorrer índices: se pasa en uno (`IndexOutOfBoundsException`). Usa `lista.indices` o `0..<lista.size`.
- **Modificar una lista mientras la recorres** con `for`: `ConcurrentModificationException`. Crea una lista nueva (`filter`, `map`) o usa `removeAll { }`.
- **Comparar `String` con `===`**: compara referencias, no texto.

---

## Ejercicios

1. **Turno.** Con la hora actual (`LocalTime.now().hour`), usa `when` para decir "Desayuno" (6-10), "Almuerzo" (11-15), "Cena" (18-22) o "Cerrado".
2. **FizzBuzz de cocina.** Del 1 al 30: si es múltiplo de 3 imprime "Arepa", de 5 "Ajiaco", de los dos "Bandeja paisa", si no el número.
3. **Cuenta atrás.** Con `for` y `downTo`, imprime 10, 8, 6… 0 y luego "¡Fuego!".
4. **Buscar mesa.** Tienes `val mesas = listOf(listOf(true, false), listOf(false, false), listOf(true, true))` (true = ocupada). Con bucles anidados y una etiqueta, encuentra la primera silla libre.
5. **Estado exhaustivo.** Añade `CANCELADO` al `enum Estado` del proyecto y arregla todos los `when` que el compilador te marque.

---

## Fuentes

- [Control de flujo: if, when, bucles (kotlinlang.org)](https://kotlinlang.org/docs/control-flow.html)
- [Retornos y saltos: break, continue, etiquetas](https://kotlinlang.org/docs/returns.html)
- [Rangos y progresiones](https://kotlinlang.org/docs/ranges.html)
- [Guardas en `when`](https://kotlinlang.org/docs/control-flow.html#guard-conditions-in-when-expressions)
- [Clases sealed](https://kotlinlang.org/docs/sealed-classes.html)
- [Kotlin Playground](https://play.kotlinlang.org)
