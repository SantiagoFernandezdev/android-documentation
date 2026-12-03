# Kotlin: textos y formatos a fondo

> Todo sobre los textos (`String`): cómo se escriben, las plantillas con `$`, cómo **escribir un `$` de verdad** (para los precios), las funciones que más se usan, `buildString`, y sobre todo **formatear**: `format` con su sintaxis completa (`%d`, `%,d`, `%-20s`, `%1$s`…), separador de miles, decimales, **dinero en pesos colombianos** y otras monedas, `NumberFormat`, `BigDecimal` para no perder centavos, y fechas. En Android: `strings.xml` con argumentos y plurales, `AnnotatedString` y un **campo de precio** que pone los puntos de miles mientras escribes. Cerramos con tildes, emojis y expresiones regulares.
> Proyecto: la **factura de TatisNela** en consola, con columnas alineadas, `$` y puntos de miles, impoconsumo y propina.
> Tema anterior: [Variables y tipos de datos](36-kotlin-tipos-datos.md). Siguiente: [Expresiones, control de flujo y bucles](37-kotlin-control-flujo.md).

---

## 1. La idea: un texto es una fila de caracteres que no cambia

```kotlin
val plato = "Ajiaco"
//           A j i a c o
// índice:   0 1 2 3 4 5

plato.length     // 6
plato[0]         // 'A'  (un Char)
plato.last()     // 'o'
```

Dos cosas que debes tener claras desde el principio:

1. **Un `String` no cambia nunca** (es inmutable). `plato.uppercase()` no toca `plato`: devuelve un texto **nuevo**.
2. **Un `Char` es un solo carácter** (comillas simples `'A'`) y un `String` es una fila de ellos (comillas dobles `"A"`). `'A' == "A"[0]` es `true`, pero `'A'` y `"A"` son tipos distintos.

```kotlin
var nombre = "ajiaco"
nombre.uppercase()             // devuelve "AJIACO"... y se pierde
println(nombre)                // "ajiaco": no cambió

nombre = nombre.uppercase()    // ahora sí: guardas el nuevo
```

---

## 2. Escribir textos

### 2.1 Caracteres especiales (escapes)

Dentro de `"..."` algunos caracteres se escriben con `\`:

| Escribes | Sale | Para qué |
|---|---|---|
| `\n` | salto de línea | Varias líneas |
| `\t` | tabulación | Columnas simples |
| `\"` | `"` | Comillas dentro del texto |
| `\\` | `\` | Una barra invertida |
| `\$` | `$` | **Un signo de pesos de verdad** |
| `\'` | `'` | Comilla simple (en un `Char`: `'\''`) |
| `\u00F1` | `ñ` | Cualquier carácter Unicode por su código |

```kotlin
println("Plato:\tAjiaco\nPrecio:\t\$18.000")
// Plato:   Ajiaco
// Precio:  $18.000

println("El cliente dijo: \"¡Delicioso!\"")
```

### 2.2 Textos de varias líneas (raw strings)

Con triple comilla `"""` el texto va **tal cual**: los saltos de línea cuentan y los `\` no escapan nada.

```kotlin
val receta = """
    Ajiaco:
      1. Cocinar el pollo
      2. Añadir las tres papas
""".trimIndent()                // quita la sangría común a todas las líneas

val menu = """
    |Sopa del día: Ajiaco
    |Bebida: Limonada de coco
""".trimMargin()                // quita todo hasta el | (por defecto)
```

`trimIndent()` es lo normal. `trimMargin()` sirve cuando quieres controlar exactamente dónde empieza cada línea.

---

## 3. Plantillas y el signo `$`

### 3.1 Meter valores dentro del texto

```kotlin
val plato = "Ajiaco"
val precio = 18000
val cantidad = 2

"El $plato cuesta $precio"                  // variable: $nombre
"Total: ${precio * cantidad}"               // expresión: ${ ... }
"Tiene ${plato.length} letras"              // propiedad: siempre con llaves
"${if (cantidad > 1) "Platos" else "Plato"}: $cantidad"
```

> **Trampa clásica:** `"$pedido.total"` no muestra el total. Kotlin toma `$pedido` (llama a su `toString()`) y luego pega el texto `.total`. Para una propiedad, usa **llaves**: `"${pedido.total}"`.

### 3.2 Escribir un `$` de verdad (precios)

En Colombia el precio se escribe `$18.000`, y `$` es justo el carácter de las plantillas. Tienes tres maneras de escribirlo:

```kotlin
val precio = 18000

"\$$precio"             // "$18000"   ← \$ es un $ literal, y $precio es la plantilla
"\$ $precio"            // "$ 18000"
"${'$'}$precio"         // "$18000"   ← un Char '$' metido con plantilla (sirve también en raw strings)
"$ $precio"             // "$ 18000"  ← compila: un $ seguido de espacio no es plantilla
```

Usa siempre `\$`: se lee claro y nunca falla. El último funciona, pero confunde al que lee.

En un **raw string** (`"""`) no hay escapes, así que `\$` no sirve. Ahí usas `${'$'}`:

```kotlin
val ticket = """
    Total: ${'$'}$precio
""".trimIndent()                     // "Total: $18000"
```

### 3.3 Interpolación con varios `$` (Kotlin 2.2+)

Cuando un texto tiene **muchos** `$` literales (una plantilla JSON, una consulta GraphQL), puedes cambiar cuántos `$` hacen falta para una plantilla. Con `$$"""`, un `$` suelto es texto normal y solo `$$nombre` mete el valor:

```kotlin
val plato = "Ajiaco"
val esquema = $$"""
    {
      "$schema": "https://json-schema.org/draft/2020-12/schema",
      "title": "$$plato",
      "precio": "$18.000"
    }
""".trimIndent()
// "$schema" y "$18.000" salen tal cual; "$$plato" se convierte en "Ajiaco"
```

---

## 4. Las funciones que más vas a usar

### 4.1 Comparar

```kotlin
"Ajiaco" == "Ajiaco"                                // true: compara el contenido
"ajiaco".equals("AJIACO", ignoreCase = true)        // true
"Arepa" < "Bandeja"                                 // true: orden alfabético (por código Unicode)
"Arepa".compareTo("Bandeja")                        // negativo: va antes
```

> `===` compara si son **el mismo objeto** en memoria, no si dicen lo mismo. Para textos, siempre `==`.

### 4.2 Buscar

```kotlin
val correo = "pedidos@tatisnela.co"

correo.contains("@")                 // true
correo.startsWith("pedidos")         // true
correo.endsWith(".co")               // true
correo.indexOf('@')                  // 7   (-1 si no está)
correo.count { it == 'a' }           // 2
```

### 4.3 Sacar un pedazo

```kotlin
val correo = "pedidos@tatisnela.co"

correo.substring(0, 7)               // "pedidos"   (del 0 al 7 sin incluir el 7)
correo.substringBefore("@")          // "pedidos"
correo.substringAfter("@")           // "tatisnela.co"
correo.substringAfterLast(".")       // "co"
correo.take(3)                       // "ped"
correo.takeLast(2)                   // "co"
correo.drop(8)                       // "tatisnela.co"
"mesa-04".removePrefix("mesa-")      // "04"
"\"Ajiaco\"".removeSurrounding("\"") // "Ajiaco"
```

> `substring` se cae (`StringIndexOutOfBoundsException`) si el índice no existe. `take`, `drop`, `substringBefore`… nunca se caen: son más seguras para datos que vienen del usuario.

### 4.4 Transformar

```kotlin
val s = "  ajiaco santafereño  "

s.trim()                                  // "ajiaco santafereño"
s.trim().uppercase()                      // "AJIACO SANTAFEREÑO"
s.trim().replaceFirstChar { it.titlecase() }   // "Ajiaco santafereño"
s.replace("santafereño", "bogotano")
"7".padStart(3, '0')                      // "007"
"Ajiaco".padEnd(10, '.')                  // "Ajiaco...."
"-".repeat(10)                            // "----------"
"Ajiaco".reversed()                       // "ocaijA"
```

Para poner en mayúscula la primera letra de **cada** palabra:

```kotlin
"bandeja paisa especial".split(" ").joinToString(" ") { it.replaceFirstChar(Char::titlecase) }
// "Bandeja Paisa Especial"
```

> `uppercase()` y `lowercase()` de Kotlin no dependen del idioma del teléfono (usan reglas neutras), así que dan lo mismo en todos lados. En Java, `toUpperCase()` sin `Locale` sí depende, y en turco convierte `i` en `İ`.

### 4.5 Dividir y unir

```kotlin
"Ajiaco,Arepa,Bandeja".split(",")                 // [Ajiaco, Arepa, Bandeja]
"Ajiaco   con   pollo".split(Regex("\\s+"))       // [Ajiaco, con, pollo]: uno o más espacios
"línea 1\nlínea 2".lines()                        // [línea 1, línea 2]
"3001234567".chunked(3)                           // [300, 123, 456, 7]

val platos = listOf("Ajiaco", "Arepa", "Bandeja", "Sancocho")
platos.joinToString()                             // "Ajiaco, Arepa, Bandeja, Sancocho"
platos.joinToString(" · ")                        // "Ajiaco · Arepa · Bandeja · Sancocho"
platos.joinToString(prefix = "[", postfix = "]", limit = 2, truncated = "…") { it.uppercase() }
// "[AJIACO, AREPA, …]"
```

### 4.6 Validar

```kotlin
"".isEmpty()                    // true: no tiene nada
"   ".isBlank()                 // true: solo espacios
val nota: String? = null
nota.isNullOrBlank()            // true: sirve con String?
nota.orEmpty()                  // "": nunca null
"".ifBlank { "Sin nota" }       // "Sin nota"
"3001234567".all { it.isDigit() }       // true: solo números
"Ajiaco".any { it.isUpperCase() }       // true
'7'.digitToInt()                        // 7
'A'.code                                // 65: su código Unicode
```

---

## 5. Construir textos largos: `buildString`

Sumar textos con `+` dentro de un bucle crea un `String` nuevo en cada vuelta. Para textos largos usa `buildString` (por dentro es un `StringBuilder`):

```kotlin
val comanda = buildString {
    appendLine("COMANDA MESA 4")
    appendLine("-".repeat(20))
    for ((plato, cantidad) in listOf("Ajiaco" to 2, "Arepa" to 1)) {
        append(cantidad).append(" x ").appendLine(plato)
    }
    append("Sin cebolla")
}
```

| Forma | Cuándo |
|---|---|
| Plantilla `"..."` | Un texto corto con algunos valores |
| `buildString { }` | Textos largos, bucles, condiciones |
| `joinToString` | Unir los elementos de una lista |
| `format` | Cuando importa el **ancho**, los **decimales** o el **separador de miles** |

---

## 6. `format`: la herramienta para dar formato

`"plantilla".format(valores…)` reemplaza cada `%algo` por un valor, con el formato que le digas.

```kotlin
"Mesa %d: %s".format(4, "Laura")                  // "Mesa 4: Laura"
"Total: %,d".format(128030)                       // "Total: 128,030" (depende del idioma, ver 6.5)
"Pi: %.2f".format(3.14159)                        // "Pi: 3.14"
String.format("Hora %02d:%02d", 7, 5)             // "Hora 07:05"   (forma de Java, igual resultado)
```

### 6.1 La forma completa de un `%`

```
%[posición$][banderas][ancho][.precisión]tipo
```

| Parte | Ejemplo | Qué hace |
|---|---|---|
| posición`$` | `%2$s` | Usa el **segundo** valor (para repetir o reordenar) |
| banderas | `-`, `0`, `+`, `,`, espacio, `(` | Alinear, rellenar con ceros, signo, miles… |
| ancho | `%10d` | Ocupa **al menos** 10 caracteres |
| `.`precisión | `%.2f`, `%.5s` | Decimales en números; máximo de letras en textos |
| tipo | `d`, `s`, `f`… | Qué clase de valor es |

### 6.2 Los tipos

| Tipo | Para | Ejemplo | Resultado |
|---|---|---|---|
| `%d` | Enteros (`Int`, `Long`) | `"%d".format(42)` | `42` |
| `%s` | Cualquier cosa (usa `toString()`) | `"%s".format("Ajiaco")` | `Ajiaco` |
| `%S` | Lo mismo, en mayúsculas | `"%S".format("ajiaco")` | `AJIACO` |
| `%f` | Decimales (`Double`, `Float`) | `"%f".format(2.5)` | `2.500000` |
| `%e` | Notación científica | `"%.2e".format(123456.0)` | `1.23e+05` |
| `%x` / `%X` | Hexadecimal | `"%X".format(255)` | `FF` |
| `%c` | Un carácter | `"%c".format('A')` | `A` |
| `%b` | Booleano | `"%b".format(true)` | `true` |
| `%n` | Salto de línea | `"a%nb".format()` | `a` y `b` en dos líneas |
| `%%` | Un `%` de verdad | `"IVA %d%%".format(19)` | `IVA 19%` |

### 6.3 Ancho, alineación y banderas

Los ejemplos con `,` y `.` muestran lo que sale en un equipo en inglés. En la sección 6.5 ves cómo fijar el formato colombiano.

```kotlin
"[%8s]".format("Arepa")          // "[   Arepa]"   ancho 8, a la derecha (por defecto)
"[%-8s]".format("Arepa")         // "[Arepa   ]"   - : a la izquierda
"[%.3s]".format("Arepa")         // "[Are]"        precisión en texto: corta
"[%05d]".format(37)              // "[00037]"      0 : rellena con ceros
"[%+d]".format(5)                // "[+5]"         + : siempre el signo
"[% d]".format(5)                // "[ 5]"         espacio: deja sitio para el signo
"[%(d]".format(-5)               // "[(5)]"        ( : negativos entre paréntesis (contabilidad)
"[%,d]".format(1800000)          // "[1,800,000]"  , : separador de miles
"[%10.2f]".format(3.14159)       // "[      3.14]" ancho 10 con 2 decimales
"[%,.2f]".format(1234.5)         // "[1,234.50]"
```

Con ancho y `-` alineas columnas, como en una factura:

```kotlin
println("%-12s %4s %10s".format("Plato", "Cant", "Total"))
println("%-12s %4d %10s".format("Ajiaco", 2, "\$36.000"))
println("%-12s %4d %10s".format("Arepa", 10, "\$60.000"))
// Plato        Cant      Total
// Ajiaco          2    $36.000
// Arepa          10    $60.000
```

> Las columnas solo se ven alineadas con una **fuente de ancho fijo** (la consola, `FontFamily.Monospace` en Compose). Con una fuente normal, la "i" es más angosta que la "m".

### 6.4 El `$` dentro de `format`: posición del argumento

En `format`, `%1$s` significa "el primer valor". Como en Kotlin `$` abre una plantilla, **dentro de un texto normal tienes que escaparlo**:

```kotlin
"%1\$s pidió %2\$d platos. ¡Gracias, %1\$s!".format("Laura", 3)
// "Laura pidió 3 platos. ¡Gracias, Laura!"
```

Sin `\`, Kotlin intenta leer `$s` como una variable llamada `s`. Esto pasa mucho al copiar un formato desde `strings.xml`, donde se escribe `%1$s` sin escape (sección 9).

### 6.5 El idioma (`Locale`) cambia los separadores

`format` sin `Locale` usa el idioma del teléfono o del computador. Por eso `"%,d"` da `128,030` en un equipo en inglés y `128.030` en uno en español. Para que siempre salga igual, **pásale el `Locale`**:

```kotlin
import java.util.Locale

val COLOMBIA: Locale = Locale.forLanguageTag("es-CO")

"%,d".format(COLOMBIA, 128030)            // "128.030"
"%,.2f".format(COLOMBIA, 1234.5)          // "1.234,50"
"%,d".format(Locale.US, 128030)           // "128,030"
"%.2f".format(Locale.ROOT, 3.5)           // "3.50": para guardar o enviar a un servidor
```

| País | Miles | Decimales | Ejemplo |
|---|---|---|---|
| Colombia (`es-CO`) | `.` | `,` | `1.234.567,89` |
| Estados Unidos (`en-US`) | `,` | `.` | `1,234,567.89` |
| España (`es-ES`) | `.` | `,` | `1.234.567,89` |
| México (`es-MX`) | `,` | `.` | `1,234,567.89` |

> `Locale("es", "CO")` también funciona, pero ese constructor está marcado como obsoleto en Java moderno. `Locale.forLanguageTag("es-CO")` sirve en todas las versiones.

> **Regla:** lo que **ve** la persona, con su `Locale`. Lo que **guardas** o **envías** a un servidor, con `Locale.ROOT` o, mejor, como número sin formato.

### 6.6 Errores típicos de `format`

| Código | Qué pasa |
|---|---|
| `"%d".format(2.5)` | Se cae: `IllegalFormatConversionException` (`%d` es para enteros) |
| `"%s y %s".format("Ajiaco")` | Se cae: `MissingFormatArgumentException` (falta un valor) |
| `"Descuento 10%".format()` | Se cae: un `%` suelto. Escribe `10%%` |
| `"%.2f".format(18000)` | Se cae: `18000` es `Int`. Usa `18000.0` o `.toDouble()` |

---

## 7. Dinero: pesos colombianos y otras monedas

### 7.1 Cómo guardar el dinero

```kotlin
println(0.1 + 0.2)          // 0.30000000000000004
```

Los `Double` no guardan exactos muchos decimales. Para el dinero:

| Situación | Tipo | Por qué |
|---|---|---|
| **Pesos colombianos** (sin centavos en la práctica) | `Long` | Exacto y rápido. `Int` llega solo hasta 2.147.483.647, poco para una facturación anual |
| Monedas con centavos (dólares, euros) | `Long` **en centavos** (`1999` = 19,99) o `BigDecimal` | Exacto |
| Porcentajes, impuestos, conversiones | `BigDecimal` con redondeo explícito | Decides tú cómo redondear |
| **Nunca** | `Double` o `Float` | Errores de redondeo que se acumulan |

```kotlin
import java.math.BigDecimal
import java.math.RoundingMode

/** El 8 % de un valor en pesos, redondeado al peso más cercano. */
fun porcentaje(valor: Long, porciento: Int): Long =
    BigDecimal(valor)
        .multiply(BigDecimal(porciento))
        .divide(BigDecimal(100), 0, RoundingMode.HALF_UP)     // 0 decimales, ,5 sube
        .toLong()

porcentaje(108500, 8)       // 8680
```

> Crea los `BigDecimal` desde **texto** o **enteros**: `BigDecimal("0.1")`. `BigDecimal(0.1)` copia el error del `Double` (`0.1000000000000000055511…`).

### 7.2 Poner el `$` y los puntos: a mano

Lo más simple y predecible para pesos colombianos:

```kotlin
val COLOMBIA: Locale = Locale.forLanguageTag("es-CO")

fun Long.pesos(): String = "\$" + "%,d".format(COLOMBIA, this)
fun Int.pesos(): String = toLong().pesos()

18000.pesos()             // "$18.000"
1250000L.pesos()          // "$1.250.000"
(-5000).pesos()           // "$-5.000"
```

Para los negativos, mejor poner el signo antes del `$`:

```kotlin
fun Long.pesos(): String {
    val numero = "%,d".format(COLOMBIA, kotlin.math.abs(this))
    return if (this < 0) "-\$$numero" else "\$$numero"
}

(-5000L).pesos()          // "-$5.000"
```

Y para entender qué hace `%,d` por dentro, el separador "a mano":

```kotlin
"128030".reversed().chunked(3).joinToString(".").reversed()     // "128.030"
```

### 7.3 `NumberFormat`: el formato oficial de cada país

`NumberFormat` sabe dónde va el símbolo, el espacio y los decimales en cada país:

```kotlin
import java.text.NumberFormat
import java.util.Currency

val formatoCop = NumberFormat.getCurrencyInstance(COLOMBIA).apply {
    maximumFractionDigits = 0          // pesos sin ",00"
}
formatoCop.format(18000)               // "$ 18.000"

val formatoUsd = NumberFormat.getCurrencyInstance(Locale.US)
formatoUsd.format(19.99)               // "$19.99"

val formatoEur = NumberFormat.getCurrencyInstance(Locale.forLanguageTag("es-ES"))
formatoEur.format(19.99)               // "19,99 €"

// Pesos colombianos mostrados a alguien con el teléfono en inglés
val copEnIngles = NumberFormat.getCurrencyInstance(Locale.US).apply {
    currency = Currency.getInstance("COP")
    maximumFractionDigits = 0
}
copEnIngles.format(18000)              // "COP 18,000" en Android (en la JVM puede salir "COP18,000")
```

Tres cosas a saber:

1. **El espacio** entre `$` y el número suele ser un **espacio duro** (`\u00A0`, no se parte en dos líneas). Si comparas en una prueba `"$ 18.000"` con un espacio normal, falla. Compara con `.replace('\u00A0', ' ')` o usa tu función de 7.2.
2. **El resultado exacto puede cambiar** entre versiones de Android y de Java (vienen de los datos de idiomas CLDR). Para una pantalla está bien. Para un ticket impreso que debe verse siempre igual, usa la versión a mano.
3. `NumberFormat` **no es seguro entre hilos**. Crea uno por uso o guárdalo en un `ThreadLocal`. No lo compartas entre corrutinas en `Dispatchers.Default`.

| ¿Qué uso? | Cuándo |
|---|---|
| `Long.pesos()` a mano | La app es solo para Colombia, tickets, pruebas predecibles |
| `NumberFormat.getCurrencyInstance(locale)` | La app muestra varias monedas o se usa en varios países |
| `android.icu.number.NumberFormatter` (Android 11+) | Control fino: notación compacta ("18 mil"), unidades, redondeos |

```kotlin
// Android 11+ (API 30)
val texto = NumberFormatter.withLocale(COLOMBIA)
    .unit(android.icu.util.Currency.getInstance("COP"))
    .precision(Precision.integer())
    .format(18000)
    .toString()                            // "$ 18.000"
```

### 7.4 Leer un precio que escribe la persona

La persona puede escribir `18000`, `18.000`, `$ 18.000` o `18 000`. Para pesos, quédate solo con los dígitos:

```kotlin
fun String.aPesos(): Long? = filter(Char::isDigit).toLongOrNull()

"\$ 18.000".aPesos()       // 18000
"18 000".aPesos()          // 18000
"dieciocho".aPesos()       // null
```

Para monedas con decimales, usa `NumberFormat.parse` con el `Locale` de la persona, porque `1.234` puede ser "mil doscientos treinta y cuatro" (Colombia) o "uno coma dos" (Estados Unidos):

```kotlin
NumberFormat.getNumberInstance(COLOMBIA).parse("1.234,5")?.toDouble()    // 1234.5
NumberFormat.getNumberInstance(Locale.US).parse("1,234.5")?.toDouble()   // 1234.5
```

### 7.5 Una clase para el dinero

Con lo que viste en [Clases](59-kotlin-clases.md), una `value class` hace imposible confundir pesos con cantidades:

```kotlin
@JvmInline
value class Pesos(val valor: Long) {
    operator fun plus(otro: Pesos) = Pesos(valor + otro.valor)
    operator fun times(cantidad: Int) = Pesos(valor * cantidad)
    fun porcentaje(p: Int) = Pesos(porcentaje(valor, p))
    override fun toString() = valor.pesos()
}

val precio = Pesos(18000)
val total = precio * 2              // Pesos(36000)
println("Total: $total")            // "Total: $36.000" (usa toString)
// precio + 2                       // ❌ no compila: 2 no es Pesos
```

---

## 8. Números y fechas para personas

### 8.1 Decimales y porcentajes

```kotlin
"%.1f".format(COLOMBIA, 4.75)                               // "4,8"  (calificación del plato)
NumberFormat.getPercentInstance(COLOMBIA).format(0.19)      // "19 %" (el espacio cambia según el país)
NumberFormat.getIntegerInstance(COLOMBIA).format(1500000)   // "1.500.000"

val patron = DecimalFormat("#,##0.##", DecimalFormatSymbols(COLOMBIA))
patron.format(1234.5)        // "1.234,5"
patron.format(1234.0)        // "1.234"
```

En el patrón de `DecimalFormat`: `0` = dígito obligatorio, `#` = dígito si hay, `,` = agrupar miles, `.` = decimales. Los símbolos reales los pone el `Locale`.

### 8.2 Fechas y horas

```kotlin
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

val ahora = LocalDateTime.of(2026, 12, 3, 19, 5)

ahora.format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm"))                     // "03/12/2026 19:05"
ahora.format(DateTimeFormatter.ofPattern("EEEE d 'de' MMMM", COLOMBIA))           // "jueves 3 de diciembre"
ahora.format(DateTimeFormatter.ofPattern("h:mm a", COLOMBIA))                     // "7:05 p. m."
```

| Letra | Qué es | Ejemplo |
|---|---|---|
| `d` / `dd` | Día | `3` / `03` |
| `M` / `MM` / `MMM` / `MMMM` | Mes | `12` / `12` / `dic` / `diciembre` |
| `yyyy` | Año | `2026` |
| `EEEE` | Día de la semana | `jueves` |
| `H` / `HH` | Hora de 0 a 23 | `19` |
| `h` + `a` | Hora de 1 a 12 + a. m./p. m. | `7 p. m.` |
| `mm` | Minutos (¡minúscula!) | `05` |
| `'texto'` | Texto literal | `'de'` |

> `MM` es mes y `mm` es minutos. Confundirlos da fechas como `03/05/2026` a las 7:12 cuando era diciembre.

---

## 9. Textos en Android: `strings.xml`

En una app, los textos que ve la persona van en `res/values/strings.xml`, no escritos en el código. Así puedes traducir la app (`values-en/strings.xml`) sin tocar Kotlin.

### 9.1 Textos con valores

```xml
<resources>
    <string name="saludo">Hola, %1$s</string>
    <string name="resumen_pedido">%1$s pidió %2$d platos por %3$s</string>
    <string name="impuesto">Impoconsumo %1$d%%</string>
    <string name="cita">El chef dijo: \"¡Está en su punto!\" y no hay \'peros\'</string>
</resources>
```

- En el XML el `$` **no** se escapa: `%1$s` va tal cual.
- Numera siempre los argumentos (`%1$s`, `%2$d`): al traducir, el orden de las palabras cambia y así no se rompe.
- `%%` para un `%`. `\'` y `\"` para comillas.
- El precio llega como **texto ya formateado** (`%3$s`), no como número. Así el formato de moneda lo decide tu función, no el XML.

```kotlin
// En Compose
Text(stringResource(R.string.resumen_pedido, "Laura", 3, 128030L.pesos()))
// "Laura pidió 3 platos por $128.030"

// Fuera de Compose (ViewModel no: ahí no hay Context; hazlo en la pantalla)
context.getString(R.string.saludo, "Laura")
```

### 9.2 Plurales

```xml
<plurals name="platos">
    <item quantity="one">%d plato</item>
    <item quantity="other">%d platos</item>
</plurals>
```

```kotlin
Text(pluralStringResource(R.plurals.platos, cantidad, cantidad))
// 1 → "1 plato", 3 → "3 platos"
```

El primer `cantidad` elige la forma (`one`, `other`…) y el segundo es el valor que reemplaza a `%d`.

### 9.3 Un texto con partes en negrita: `AnnotatedString`

```kotlin
val texto = buildAnnotatedString {
    append("Total a pagar: ")
    withStyle(SpanStyle(fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)) {
        append(128030L.pesos())
    }
}
Text(texto)
```

### 9.4 Un campo de precio con puntos de miles mientras escribes

Con el `TextField` basado en estado (`TextFieldState`), guardas **solo los dígitos** y le pides a Compose que **muestre** los puntos:

```kotlin
/** Solo deja escribir números. */
object SoloDigitos : InputTransformation {
    override fun TextFieldBuffer.transformInput() {
        if (!asCharSequence().all(Char::isDigit)) revertAllChanges()
    }
}

/** Muestra 1250000 como 1.250.000 (el texto guardado sigue siendo 1250000). */
object PuntosDeMiles : OutputTransformation {
    override fun TextFieldBuffer.transformOutput() {
        for (i in length - 3 downTo 1 step 3) insert(i, ".")      // de derecha a izquierda
    }
}

@Composable
fun CampoPrecio(estado: TextFieldState, modifier: Modifier = Modifier) {
    OutlinedTextField(
        state = estado,
        label = { Text("Precio") },
        prefix = { Text("\$ ") },
        inputTransformation = SoloDigitos.maxLength(10),
        outputTransformation = PuntosDeMiles,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        lineLimits = TextFieldLineLimits.SingleLine,
        modifier = modifier,
    )
}

// En la pantalla (en un ViewModel sería: val estadoPrecio = TextFieldState())
val estadoPrecio = rememberTextFieldState()
val precio: Long? = estadoPrecio.text.toString().toLongOrNull()       // 1250000, sin puntos
```

Insertamos de derecha a izquierda para que cada punto no mueva la posición de los siguientes. Y como el punto se añade solo **al mostrar**, el cursor y el borrado funcionan solos: Compose sabe qué caracteres son "de mentiras".

> `OutlinedTextField(state = …)` llegó a Material 3 en la versión 1.4. Con la versión de `value` + `onValueChange` lo mismo se hace con una `VisualTransformation` y un `OffsetMapping` (más código, y hay que calcular a mano dónde queda el cursor).

---

## 10. Tildes, ñ y emojis

### 10.1 Buscar sin importar las tildes

Si la persona escribe "ajiaco" y el plato se llama "Ajíaco", `contains` no lo encuentra. Quita las tildes a los dos antes de comparar:

```kotlin
import java.text.Normalizer

fun String.sinTildes(): String =
    Normalizer.normalize(this, Normalizer.Form.NFD)          // "í" → "i" + tilde suelta
        .replace(Regex("\\p{Mn}+"), "")                       // quita las tildes sueltas

"Ajíaco Santafereño".sinTildes()                            // "Ajiaco Santafereno"
"Ajíaco".sinTildes().contains("ajiaco".sinTildes(), ignoreCase = true)   // true
```

> Ojo: también convierte `ñ` en `n`. Para **buscar** está bien. Para **mostrar**, usa siempre el texto original.

### 10.2 Ordenar en español

El orden normal compara códigos Unicode: las mayúsculas van antes que las minúsculas y las letras con tilde se van al final. `Collator` ordena como un diccionario:

```kotlin
val platos = listOf("Papas", "banano", "Óbleas", "Bandeja", "Ñame", "natilla")

platos.sorted()
// [Bandeja, Papas, banano, natilla, Ñame, Óbleas]  ← mayúsculas primero y las tildes al final

platos.sortedWith(java.text.Collator.getInstance(COLOMBIA))
// [banano, Bandeja, natilla, Ñame, Óbleas, Papas]  ← como en el diccionario
```

### 10.3 `length` no es "cuántas letras ves"

Kotlin guarda el texto en UTF-16. Algunos caracteres (emojis, símbolos raros) ocupan **dos o más** posiciones:

```kotlin
"Ajiaco".length            // 6
"🌶️".length                // 3: el chile ocupa 2 y hay un selector invisible
"🌶️".codePointCount(0, "🌶️".length)   // 2 puntos de código
```

Para limitar un nombre a "20 letras" con emojis, `take(20)` puede **partir un emoji por la mitad**. En la mayoría de apps basta con contar `length`; si los emojis importan, usa `BreakIterator.getCharacterInstance()` para contar lo que la persona ve.

---

## 11. Expresiones regulares (`Regex`)

Una `Regex` describe un **patrón** de texto. Sirve para validar, buscar y extraer.

```kotlin
val celular = Regex("""^3\d{9}$""")                 // empieza por 3 y tiene 10 dígitos
celular.matches("3001234567")                       // true
celular.matches("300 123 4567")                     // false

val precioEnTexto = Regex("""\$\s?([\d.]+)""")      // "$ 18.000" o "$18.000"
precioEnTexto.find("Ajiaco \$ 18.000 y Arepa \$6.000")?.groupValues?.get(1)    // "18.000"
precioEnTexto.findAll("Ajiaco \$ 18.000 y Arepa \$6.000").map { it.groupValues[1] }.toList()
// [18.000, 6.000]

"Mesa   4".replace(Regex("""\s+"""), " ")           // "Mesa 4"
"3001234567".replace(Regex("""(\d{3})(\d{3})(\d{4})"""), "$1 $2 $3")    // "300 123 4567"
```

| Símbolo | Significa |
|---|---|
| `\d` | Un dígito |
| `\s` | Un espacio (o tabulación, salto…) |
| `\w` | Letra, dígito o `_` |
| `.` | Cualquier carácter (`\.` para un punto de verdad) |
| `?` / `*` / `+` | 0 o 1 / 0 o más / 1 o más |
| `{3}` / `{2,4}` | Exactamente 3 / entre 2 y 4 |
| `[abc]` / `[^abc]` | Uno de esos / ninguno de esos |
| `^` / `$` | Inicio / fin del texto |
| `( )` | Grupo para extraer (`groupValues[1]`) |

> Escribe las regex en **raw strings** (`"""\d+"""`): así no tienes que duplicar cada `\`. En un texto normal sería `"\\d+"`.

> En el texto de reemplazo, `$1` es "el grupo 1". No hace falta escaparlo: un nombre de variable no puede empezar por un número, así que Kotlin deja `$1` como texto.

---

## 12. Proyecto: la factura de TatisNela (consola)

Pega esto en [play.kotlinlang.org](https://play.kotlinlang.org) y ejecútalo.

```kotlin
import java.math.BigDecimal
import java.math.RoundingMode
import java.text.Normalizer
import java.util.Locale

val COLOMBIA: Locale = Locale.forLanguageTag("es-CO")
const val ANCHO = 40

// ---------- Dinero ----------

@JvmInline
value class Pesos(val valor: Long) {
    operator fun plus(otro: Pesos) = Pesos(valor + otro.valor)
    operator fun times(cantidad: Int) = Pesos(valor * cantidad)

    fun porcentaje(p: Int) = Pesos(
        BigDecimal(valor).multiply(BigDecimal(p))
            .divide(BigDecimal(100), 0, RoundingMode.HALF_UP)
            .toLong()
    )

    override fun toString(): String {
        val numero = "%,d".format(COLOMBIA, kotlin.math.abs(valor))
        return if (valor < 0) "-\$$numero" else "\$$numero"
    }
}

// ---------- Textos ----------

fun String.centrar(ancho: Int = ANCHO) = " ".repeat(maxOf((ancho - length) / 2, 0)) + this

fun String.sinTildes() =
    Normalizer.normalize(this, Normalizer.Form.NFD).replace(Regex("\\p{Mn}+"), "")

fun String.aPesos(): Pesos? = filter(Char::isDigit).toLongOrNull()?.let(::Pesos)

// ---------- Factura ----------

data class Linea(val plato: String, val cantidad: Int, val precio: Pesos) {
    val total get() = precio * cantidad
}

fun factura(numero: Int, mesa: Int, cliente: String, lineas: List<Linea>): String {
    val subtotal = lineas.fold(Pesos(0)) { suma, l -> suma + l.total }
    val impoconsumo = subtotal.porcentaje(8)
    val propina = subtotal.porcentaje(10)
    val total = subtotal + impoconsumo + propina

    fun fila(concepto: String, valor: Pesos) = "%-25s %14s".format(concepto, valor)

    return buildString {
        appendLine("=".repeat(ANCHO))
        appendLine("TATISNELA".centrar())
        appendLine("Factura N.º %05d".format(numero).centrar())
        appendLine("Mesa %d · %s".format(mesa, cliente).centrar())
        appendLine("-".repeat(ANCHO))
        appendLine("%-20s %4s %14s".format("Plato", "Cant", "Total"))
        for (l in lineas) {
            appendLine("%-20s %4d %14s".format(l.plato.take(20), l.cantidad, l.total))
        }
        appendLine("-".repeat(ANCHO))
        appendLine(fila("Subtotal", subtotal))
        appendLine(fila("Impoconsumo 8%", impoconsumo))
        appendLine(fila("Propina sugerida 10%", propina))
        appendLine("=".repeat(ANCHO))
        appendLine(fila("TOTAL", total))
        append("=".repeat(ANCHO))
    }
}

fun main() {
    val lineas = listOf(
        Linea("Ajiaco santafereño", 2, Pesos(18000)),
        Linea("Bandeja paisa", 1, Pesos(32000)),
        Linea("Limonada de coco", 3, Pesos(9500)),
        Linea("Arepa con queso", 2, Pesos(6000)),
    )
    println(factura(numero = 37, mesa = 4, cliente = "Laura Pérez", lineas = lineas))

    // Lo que escribe la persona
    val escrito = "\$ 18.000"
    println("Escribió \"$escrito\" → ${escrito.aPesos()}")

    // Buscar sin tildes
    val busqueda = "AJIACO"
    val encontrado = lineas.firstOrNull { it.plato.sinTildes().contains(busqueda.sinTildes(), ignoreCase = true) }
    println("Busqué \"$busqueda\" → ${encontrado?.plato ?: "nada"}")

    // Plantilla con posiciones
    println("%1\$s, gracias por venir. ¡Vuelve pronto, %1\$s!".format("Laura"))
}
```

Salida:

```text
========================================
               TATISNELA
           Factura N.º 00037
          Mesa 4 · Laura Pérez
----------------------------------------
Plato                Cant          Total
Ajiaco santafereño      2        $36.000
Bandeja paisa           1        $32.000
Limonada de coco        3        $28.500
Arepa con queso         2        $12.000
----------------------------------------
Subtotal                        $108.500
Impoconsumo 8%                    $8.680
Propina sugerida 10%             $10.850
========================================
TOTAL                           $128.030
========================================
Escribió "$ 18.000" → $18.000
Busqué "AJIACO" → Ajiaco santafereño
Laura, gracias por venir. ¡Vuelve pronto, Laura!
```

Qué usa de este tema:

- `\$` para el signo de pesos y `%,d` con `Locale` para los puntos de miles.
- `%-20s` y `%14s` para las columnas, `%05d` para el número de factura y `%1$s` para repetir el nombre.
- `"Impoconsumo 8%"` va como **valor** de `%s`, no dentro de la plantilla, así que su `%` no molesta. Si lo pusieras en la plantilla, tendrías que escribir `8%%`.
- `BigDecimal` con `HALF_UP` para que los porcentajes no pierdan pesos.
- `buildString`, `take`, `repeat`, `filter`, `Normalizer`.

> En Colombia los restaurantes cobran el **impuesto al consumo** (8 %) en lugar del IVA, y la propina es **voluntaria**: por eso dice "sugerida". Los valores del ejemplo son para practicar; confirma con un contador antes de facturar de verdad.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Meter un valor en un texto | `"Hola $nombre"`, `"Total ${a * b}"` |
| Una propiedad dentro del texto | `"${pedido.total}"` (con llaves) |
| Un `$` literal | `"\$"` (o `"${'$'}"` en raw strings) |
| Muchos `$` literales | `$$"""…$$variable…"""` (Kotlin 2.2+) |
| Texto de varias líneas | `"""…""".trimIndent()` |
| Comparar sin mayúsculas | `a.equals(b, ignoreCase = true)` |
| Sacar un pedazo sin riesgo | `substringBefore`, `substringAfter`, `take`, `drop` |
| Unir una lista | `joinToString(", ")` |
| Texto largo en un bucle | `buildString { append… }` |
| Decimales | `"%.2f".format(x)` |
| Ancho y alineación | `"%-20s"` (izquierda), `"%10s"` (derecha), `"%05d"` (ceros) |
| Separador de miles colombiano | `"%,d".format(Locale.forLanguageTag("es-CO"), n)` |
| Reordenar argumentos | `"%2\$s %1\$s"` en Kotlin, `%2$s %1$s` en `strings.xml` |
| Un `%` literal en `format` | `%%` |
| Pesos colombianos | `Long` + `"\$" + "%,d".format(COLOMBIA, n)` |
| Formato oficial de moneda | `NumberFormat.getCurrencyInstance(locale)` |
| Porcentajes de dinero | `BigDecimal` + `RoundingMode.HALF_UP` |
| Leer lo que escribió la persona | `filter(Char::isDigit).toLongOrNull()` |
| Fechas legibles | `DateTimeFormatter.ofPattern("EEEE d 'de' MMMM", COLOMBIA)` |
| Textos traducibles con valores | `strings.xml` + `stringResource(R.string.x, a, b)` |
| Plurales | `<plurals>` + `pluralStringResource` |
| Campo de precio con puntos | `TextFieldState` + `OutputTransformation` |
| Buscar sin tildes | `Normalizer.normalize(…, NFD)` + quitar `\p{Mn}` |
| Ordenar en español | `sortedWith(Collator.getInstance(COLOMBIA))` |

---

## Errores comunes

| Error | Qué pasa | Solución |
|---|---|---|
| `"$pedido.total"` | Muestra `Pedido(...).total` | `"${pedido.total}"` |
| `"Precio: $$precio"` pensando que da `$$18000` | Da `$18000` (un `$` suelto es texto) y confunde al que lee | `"\$$precio"`, claro y explícito |
| `"%1$s".format(x)` en Kotlin | No compila: busca la variable `s` | `"%1\$s"` |
| `"Descuento 10%".format()` | Se cae por el `%` suelto | `10%%` |
| `"%d".format(2.5)` | `IllegalFormatConversionException` | `%f` para decimales, `%d` para enteros |
| `"%,d".format(n)` sin `Locale` | En un teléfono en inglés sale `18,000` | Pasa `Locale.forLanguageTag("es-CO")` |
| Dinero en `Double` | `0.1 + 0.2 = 0.30000000000000004` | `Long` (pesos o centavos) o `BigDecimal` |
| `BigDecimal(0.1)` | Copia el error del `Double` | `BigDecimal("0.1")` |
| Comparar el texto de `NumberFormat` con un espacio normal | La prueba falla por el espacio duro `\u00A0` | Normaliza el espacio o usa tu función propia |
| `"18.000".toLong()` | `NumberFormatException` | Quita los puntos: `filter(Char::isDigit)` |
| `mm` en lugar de `MM` en fechas | Sale el minuto donde iba el mes | `MM` = mes, `mm` = minutos |
| Textos de la interfaz escritos en el código | No se pueden traducir | `strings.xml` |
| `substring(0, 20)` con un nombre corto | `StringIndexOutOfBoundsException` | `take(20)` |
| Columnas alineadas con fuente normal | Se ven torcidas | `FontFamily.Monospace` |

---

## Ejercicios

1. **El `$`.** Escribe de tres formas distintas un texto que imprima `Total: $36.000` a partir de `val total = 36000`. ¿Cuál es la más clara?
2. **Columnas.** Imprime el menú del día con el nombre alineado a la izquierda (25 caracteres) y el precio a la derecha (12), usando `Long.pesos()`.
3. **Dólares.** Convierte el total de la factura a dólares con una tasa de `4100` pesos por dólar usando `BigDecimal` con 2 decimales, y muéstralo con `NumberFormat.getCurrencyInstance(Locale.US)`.
4. **Placa y celular.** Escribe una `Regex` para placas de carro colombianas (`ABC123`) y otra para celulares (`3XX XXX XXXX`, con o sin espacios). Pruébalas con 5 casos cada una.
5. **Propina elegida.** Cambia `factura()` para recibir el porcentaje de propina (0, 10 o 15). Si es 0, la línea de propina no debe aparecer.
6. **`strings.xml`.** Crea el recurso `resumen_pedido` con tres argumentos numerados y su traducción en `values-en`, donde el orden de las palabras cambia.
7. **Campo de precio.** Usa `CampoPrecio` en una pantalla de Compose y muestra debajo, en vivo, el valor con impoconsumo usando `Pesos.porcentaje(8)`.
8. **Total en letras (reto).** Escribe `Long.enLetras()` que convierta `128030` en `"ciento veintiocho mil treinta pesos"`, como en los cheques.

---

## Fuentes

- [Strings (kotlinlang.org)](https://kotlinlang.org/docs/strings.html)
- [Interpolación con varios `$` (Kotlin 2.2)](https://kotlinlang.org/docs/strings.html#multi-dollar-string-interpolation)
- [`String.format` en Kotlin](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.text/format.html)
- [`java.util.Formatter`: la sintaxis completa de `%`](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Formatter.html)
- [`NumberFormat`](https://developer.android.com/reference/java/text/NumberFormat)
- [`NumberFormatter` de ICU en Android](https://developer.android.com/reference/android/icu/number/NumberFormatter)
- [`BigDecimal`](https://developer.android.com/reference/java/math/BigDecimal)
- [`DateTimeFormatter`](https://developer.android.com/reference/java/time/format/DateTimeFormatter)
- [Recursos de texto en Android (strings, plurales, formato)](https://developer.android.com/guide/topics/resources/string-resource)
- [Campos de texto en Compose: transformaciones de entrada y salida](https://developer.android.com/develop/ui/compose/text/user-input)
- [Expresiones regulares en Kotlin (`Regex`)](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.text/-regex/)
- [Kotlin Playground](https://play.kotlinlang.org)
