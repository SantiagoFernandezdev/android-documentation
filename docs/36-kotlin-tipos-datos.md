# Kotlin: variables y tipos de datos

> El punto de partida de todo: cómo guardar un dato en Kotlin. Vemos `val` y `var`, los tipos básicos (números, texto, booleanos, caracteres), cómo convertir de uno a otro, los textos con plantillas, el **null safety** (`?`, `?.`, `?:`, `!!`) y los tipos especiales `Any`, `Unit` y `Nothing`.
> Al final hacemos la **ficha de un plato** en consola, que puedes ejecutar en [play.kotlinlang.org](https://play.kotlinlang.org).
> Siguiente tema: [Textos y formatos a fondo](67-kotlin-textos-formatos.md).

---

## 1. La idea: una caja con nombre

Una **variable** es una caja con un nombre donde guardas un dato. En Kotlin hay dos tipos de caja:

```kotlin
val nombre = "Ajiaco"   // val: no se puede cambiar (value)
var cantidad = 2        // var: se puede cambiar (variable)

cantidad = 3            // ✅
// nombre = "Arepa"     // ❌ error: Val cannot be reassigned
```

| Palabra | Se puede reasignar | Úsala |
|---|---|---|
| `val` | No | **Siempre que puedas** |
| `var` | Sí | Solo cuando el valor tiene que cambiar (un contador, un acumulador) |

> **Regla de oro:** empieza siempre con `val`. Cámbialo a `var` solo si el compilador te lo pide. El código con menos `var` tiene menos errores.

Ojo: `val` significa que **la caja** no cambia, no que su **contenido** sea inmutable:

```kotlin
val platos = mutableListOf("Ajiaco")
platos.add("Arepa")          // ✅ la lista cambia por dentro
// platos = mutableListOf()  // ❌ pero no puedes poner otra lista
```

---

## 2. Inferencia de tipos

Kotlin **adivina** el tipo por el valor. Puedes escribirlo tú si quieres ser explícito:

```kotlin
val precio = 18000            // Kotlin sabe que es Int
val precio2: Int = 18000      // lo mismo, explícito

var descripcion: String       // sin valor inicial: aquí sí hay que decir el tipo
descripcion = "Sopa bogotana"
```

Una vez que una variable tiene un tipo, **no puede cambiarlo**:

```kotlin
var cantidad = 2
// cantidad = "dos"   // ❌ Type mismatch: inferred type is String but Int was expected
```

---

## 3. Los tipos básicos

### 3.1 Números enteros

| Tipo | Tamaño | Rango | Ejemplo |
|---|---|---|---|
| `Byte` | 8 bits | −128 … 127 | Datos de Bluetooth |
| `Short` | 16 bits | −32 768 … 32 767 | Casi nunca |
| `Int` | 32 bits | ± 2 147 483 647 | **El normal** |
| `Long` | 64 bits | ± 9,2 trillones | Fechas en milisegundos, ids grandes |

```kotlin
val mesas = 12               // Int
val ahora = 1_733_150_000_000L   // Long (la L al final); los _ solo ayudan a leer
val hex = 0xFF               // 255 en hexadecimal
val binario = 0b1010         // 10 en binario
```

### 3.2 Números con decimales

| Tipo | Precisión | Ejemplo |
|---|---|---|
| `Double` | ~15-16 dígitos | **El normal**: `3.14` |
| `Float` | ~6-7 dígitos | Compose y gráficos: `0.5f` |

```kotlin
val iva = 0.19               // Double
val alfa = 0.5f              // Float (la f al final)
```

> **No uses `Double` para dinero** si necesitas exactitud: `0.1 + 0.2` da `0.30000000000000004`. Para pesos colombianos (sin centavos) usa `Int` o `Long`; para dinero con decimales, `BigDecimal`.

### 3.3 Operaciones

```kotlin
val a = 7
val b = 2

a + b      // 9
a - b      // 5
a * b      // 14
a / b      // 3   ← ¡entero! la división de Int corta los decimales
a % b      // 1   (resto)
a / 2.0    // 3.5 (si uno es Double, el resultado es Double)

var total = 0
total += 5000      // total = total + 5000
total++            // suma 1
```

### 3.4 Booleanos

```kotlin
val abierto = true
val tieneMesa = false

abierto && tieneMesa   // false  (y)
abierto || tieneMesa   // true   (o)
!abierto               // false  (no)
```

### 3.5 Caracteres y textos

```kotlin
val letra: Char = 'A'          // comillas simples: un solo carácter
val plato: String = "Ajiaco"   // comillas dobles: texto
```

---

## 4. Textos (`String`)

### 4.1 Plantillas: meter valores dentro del texto

```kotlin
val plato = "Ajiaco"
val precio = 18000

println("El $plato cuesta $precio")                // variable: $nombre
println("Con IVA: ${precio * 1.19}")               // expresión: ${ ... }
println("Tiene ${plato.length} letras")
```

### 4.2 Lo que más se usa

```kotlin
val s = "  Ajiaco Santafereño  "

s.trim()                    // "Ajiaco Santafereño"
s.uppercase()               // "  AJIACO SANTAFEREÑO  "
s.lowercase()
s.length                    // 22
s.contains("aji", ignoreCase = true)   // true
s.trim().startsWith("Aji")  // true
s.replace("Santafereño", "Bogotano")
s.trim().split(" ")         // ["Ajiaco", "Santafereño"]
s.isBlank()                 // false (true si solo hay espacios)
"Arepa"[0]                  // 'A'
"Arepa".take(3)             // "Are"
"7".padStart(3, '0')        // "007"
```

### 4.3 Texto de varias líneas

```kotlin
val receta = """
    Ajiaco:
    1. Cocinar el pollo
    2. Añadir las papas
""".trimIndent()
```

### 4.4 Formatear números

```kotlin
"%.2f".format(3.14159)          // "3.14"
"%,d".format(1800000)           // "1,800,000"
"%02d:%02d".format(5, 3)        // "05:03"
```

> Todo sobre los textos (el `$` para precios, `format` completo, moneda en pesos, `strings.xml`, tildes y `Regex`) está en [Textos y formatos a fondo](67-kotlin-textos-formatos.md).

> Los `String` son **inmutables**: `uppercase()` no cambia el original, devuelve uno nuevo. Para construir un texto largo poco a poco, usa `buildString { append(...) }`.

---

## 5. Convertir entre tipos

Kotlin **no convierte solo** entre números (para evitar errores silenciosos):

```kotlin
val entero: Int = 5
// val largo: Long = entero     // ❌ Type mismatch
val largo: Long = entero.toLong()   // ✅

5.toDouble()        // 5.0
3.99.toInt()        // 3   (corta, no redondea)
3.5.roundToInt()    // 4   (import kotlin.math.roundToInt)
65.toChar()         // 'A'
'A'.code            // 65
42.toString()       // "42"
```

### De texto a número

```kotlin
"42".toInt()            // 42
"hola".toInt()          // 💥 NumberFormatException

"42".toIntOrNull()      // 42
"hola".toIntOrNull()    // null  ← la forma segura
"3.5".toDoubleOrNull()  // 3.5
```

> En Android, lo que escribe el usuario en un `TextField` es siempre `String`. Usa **siempre** `toIntOrNull()` / `toDoubleOrNull()` para convertirlo.

---

## 6. Null safety: el `?`

En muchos lenguajes, cualquier variable puede estar vacía (`null`), y usarla hace que la app se caiga (*NullPointerException*). Kotlin lo evita: **por defecto, nada puede ser `null`**.

```kotlin
var plato: String = "Ajiaco"
// plato = null            // ❌ Null can not be a value of a non-null type String

var nota: String? = null   // con ? sí puede ser null
nota = "Sin cebolla"
```

| Tipo | Puede ser null |
|---|---|
| `String` | No |
| `String?` | Sí |
| `Int?`, `Plato?`, `List<String>?` | Sí |

Con un tipo `?`, Kotlin **no te deja** usarlo directamente:

```kotlin
val nota: String? = obtenerNota()
// nota.length          // ❌ Only safe (?.) or non-null asserted (!!.) calls are allowed
```

### 6.1 Las herramientas

```kotlin
val nota: String? = obtenerNota()

// 1. Comprobar con if (Kotlin "recuerda" que ya no es null: smart cast)
if (nota != null) {
    println(nota.length)
}

// 2. Llamada segura ?. : si es null, el resultado es null (no se cae)
val largo: Int? = nota?.length

// 3. Elvis ?: : un valor por defecto si es null
val largo2: Int = nota?.length ?: 0
val texto = nota ?: "Sin notas"

// 4. let: ejecutar algo solo si no es null
nota?.let { println("Nota: $it") }

// 5. !! : "te prometo que no es null" (si lo es, 💥 NullPointerException)
val largo3 = nota!!.length
```

| Operador | Se lee | Si es null |
|---|---|---|
| `?.` | "si existe, entonces…" | Devuelve `null` |
| `?:` | "o si no…" | Usa el valor de la derecha |
| `!!` | "seguro que existe" | **Se cae** |
| `as?` | "intenta convertir" | Devuelve `null` en vez de fallar |

> **Evita `!!`.** Cada `!!` es un posible cierre de la app. Casi siempre hay una forma mejor con `?.`, `?:` o `if`.

### 6.2 Elvis con `return`

Un patrón muy usado en Android: salir de la función si falta algo.

```kotlin
fun mostrarPedido(id: Int?) {
    val idSeguro = id ?: return          // si es null, sale de la función
    println("Pedido $idSeguro")
}
```

### 6.3 Cadenas de `?.`

```kotlin
val ciudad: String? = pedido?.cliente?.direccion?.ciudad
// Si cualquiera de los pasos es null, ciudad es null. Sin if anidados.
```

---

## 7. `lateinit` y `lazy`

A veces no tienes el valor al declarar la variable, pero sabes que lo tendrás antes de usarla:

```kotlin
lateinit var repositorio: PedidosRepository     // solo var y tipos no primitivos
// ... más tarde
repositorio = PedidosRepository()
```

Si lo usas antes de asignarlo: `UninitializedPropertyAccessException`. Lo verás en Android con `@Inject lateinit var`.

`lazy` calcula el valor **la primera vez que se usa** y lo guarda:

```kotlin
val menuCompleto: List<String> by lazy {
    println("Cargando menú…")          // solo se imprime una vez
    listOf("Ajiaco", "Bandeja", "Arepa")
}
```

Más en [POO y patrón Singleton](26-poo-singleton.md).

---

## 8. `const val`: constantes de verdad

Para valores fijos que se conocen al compilar (textos, números):

```kotlin
const val IVA = 0.19
const val NOMBRE_RESTAURANTE = "TatisNela Cocina"

object Config {
    const val MAX_PLATOS = 20
}
```

Solo puede estar en el nivel superior del archivo o dentro de un `object`/`companion object`, y solo con tipos básicos y `String`.

---

## 9. Tipos especiales: `Any`, `Unit`, `Nothing`

| Tipo | Qué es | Ejemplo |
|---|---|---|
| `Any` | El "padre" de todos los tipos (como `Object` en Java) | `val cosa: Any = 42` |
| `Unit` | "No devuelvo nada útil" (como `void`) | `fun saludar(): Unit = println("Hola")` |
| `Nothing` | "Nunca termino normalmente": siempre lanza un error o se queda en un bucle infinito | `fun fallar(): Nothing = throw Exception()` |

```kotlin
val cosas: List<Any> = listOf(1, "dos", 3.0, true)

for (c in cosas) {
    when (c) {
        is Int -> println("Entero: ${c + 1}")       // smart cast: aquí c es Int
        is String -> println("Texto: ${c.uppercase()}")
        else -> println("Otra cosa: $c")
    }
}
```

`is` comprueba el tipo y, si es verdad, Kotlin **convierte solo** (smart cast). `as` convierte a la fuerza (y falla si no es posible); `as?` devuelve `null` si no se puede.

---

## 10. Tipos para agrupar datos (adelanto)

Lo verás en detalle en otros temas, pero conviene conocerlos ya:

```kotlin
// Una pareja y un trío
val par: Pair<String, Int> = "Ajiaco" to 18000
val (nombre, precio) = par          // desestructurar

// Un enum: una lista cerrada de valores
enum class Estado { PENDIENTE, COCINANDO, LISTO }
val e = Estado.COCINANDO

// Una data class: un "molde" para datos
data class Plato(val nombre: String, val precio: Int, val nota: String? = null)
val p = Plato("Arepa", 6000)
val p2 = p.copy(precio = 6500)      // copia cambiando un campo
println(p2)                         // Plato(nombre=Arepa, precio=6500, nota=null)
```

Las listas, mapas y conjuntos están en [Funciones y lambdas](38-kotlin-funciones.md) (sección de colecciones).

---

## 11. Proyecto: la ficha de un plato (consola)

Pega esto en [play.kotlinlang.org](https://play.kotlinlang.org) y ejecútalo. Usa casi todo lo del tema.

```kotlin
import kotlin.math.roundToInt

const val IVA = 0.19

enum class Categoria { SOPA, PLATO_FUERTE, BEBIDA }

data class Plato(
    val nombre: String,
    val precio: Int,                 // en pesos, sin decimales
    val categoria: Categoria,
    val picante: Boolean = false,
    val nota: String? = null         // puede no tener nota
)

fun main() {
    // Datos que "escribió" el usuario (siempre llegan como texto)
    val nombreEscrito = "  ajiaco santafereño "
    val precioEscrito = "18000"
    val cantidadEscrita = "dos"      // error del usuario

    val nombre = nombreEscrito.trim().replaceFirstChar { it.uppercase() }
    val precio = precioEscrito.toIntOrNull() ?: 0
    val cantidad = cantidadEscrita.toIntOrNull() ?: 1      // si no es número, 1

    val plato = Plato(nombre, precio, Categoria.SOPA, nota = "Con alcaparras aparte")

    val subtotal = plato.precio * cantidad
    val impuesto = (subtotal * IVA).roundToInt()
    val total = subtotal + impuesto

    val ficha = buildString {
        appendLine("=".repeat(30))
        appendLine(plato.nombre.uppercase())
        appendLine("Categoría: ${plato.categoria.name.lowercase().replace('_', ' ')}")
        appendLine("Picante: ${if (plato.picante) "sí 🌶️" else "no"}")
        appendLine("Nota: ${plato.nota ?: "—"}")
        appendLine("-".repeat(30))
        appendLine("Precio:    %,10d".format(plato.precio))
        appendLine("Cantidad:  %10d".format(cantidad))
        appendLine("Subtotal:  %,10d".format(subtotal))
        appendLine("IVA 19%%:   %,10d".format(impuesto))
        appendLine("TOTAL:     %,10d".format(total))
        append("=".repeat(30))
    }
    println(ficha)

    // Algunas comprobaciones de tipos
    val largoNota: Int = plato.nota?.length ?: 0
    println("La nota tiene $largoNota letras")
    val masCaro = plato.copy(precio = (plato.precio * 1.1).roundToInt())
    println("Con subida del 10%: ${masCaro.precio}")
}
```

Salida:

```text
==============================
AJIACO SANTAFEREÑO
Categoría: sopa
Picante: no
Nota: Con alcaparras aparte
------------------------------
Precio:        18,000
Cantidad:           1
Subtotal:      18,000
IVA 19%:        3,420
TOTAL:         21,420
==============================
La nota tiene 21 letras
Con subida del 10%: 19800
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Un valor que no cambia | `val x = ...` |
| Un valor que cambia | `var x = ...` |
| Una constante de compilación | `const val X = ...` |
| Entero / decimal | `Int`, `Long` / `Double`, `Float` |
| Texto con valores dentro | `"Hola $nombre, total ${a + b}"` |
| Convertir texto a número | `toIntOrNull()`, `toDoubleOrNull()` |
| Convertir entre números | `toInt()`, `toLong()`, `toDouble()`, `roundToInt()` |
| Permitir null | `String?` |
| Usar algo que puede ser null | `?.`, `?:`, `let`, `if (x != null)` |
| Comprobar el tipo | `is` (con smart cast), `as?` |
| Inicializar más tarde | `lateinit var` / `by lazy { }` |

---

## Errores comunes

- **Usar `var` para todo**: el código se vuelve difícil de seguir. Empieza con `val`.
- **División entera sin darte cuenta**: `7 / 2` es `3`. Usa `7 / 2.0` o convierte con `toDouble()`.
- **`"abc".toInt()`**: se cae. Usa `toIntOrNull()`.
- **Abusar de `!!`**: cada uno es un posible cierre de la app.
- **Comparar textos con `===`**: compara si son *el mismo objeto*. Para el contenido usa `==`.
- **Olvidar la `L` o la `f`**: `val x: Long = 5` funciona, pero `val y: Float = 0.5` no (necesita `0.5f`).
- **Pensar que `val` hace la lista inmutable**: `val lista = mutableListOf()` se puede modificar por dentro. Usa `List` (no `MutableList`) para que sea de solo lectura.

---

## Ejercicios

1. **Edad.** Declara tu año de nacimiento y el año actual y muestra: "Tienes X años". ¿Por qué usas `val` y no `var`?
2. **Propina.** Dado un total de 54 300 pesos, calcula la propina del 10 % redondeada y muestra el total con separador de miles.
3. **Entrada segura.** Simula que el usuario escribe `"12a"` como cantidad. Conviértelo con `toIntOrNull()` y, si es `null`, muestra "Cantidad no válida".
4. **Null.** Crea `val cliente: String? = null` y muestra su longitud de tres formas distintas sin usar `!!`.
5. **Tipos.** Con `val cosas = listOf(3, "ajiaco", 2.5, 'x', null)`, recorre la lista y di qué tipo es cada elemento usando `when` e `is`.

---

## Fuentes

- [Tipos básicos (kotlinlang.org)](https://kotlinlang.org/docs/basic-types.html)
- [Números](https://kotlinlang.org/docs/numbers.html)
- [Strings](https://kotlinlang.org/docs/strings.html)
- [Null safety](https://kotlinlang.org/docs/null-safety.html)
- [Propiedades: `lateinit`, `const`](https://kotlinlang.org/docs/properties.html)
- [Conversión de tipos y smart casts](https://kotlinlang.org/docs/typecasts.html)
- [Kotlin Playground](https://play.kotlinlang.org)
