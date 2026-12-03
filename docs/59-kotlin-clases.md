# Kotlin: clases, herencia, data class, object y sealed

> Todo lo que necesitas saber sobre **clases** en Kotlin, de cero a avanzado: constructores, **visibilidad** (`public`, `private`, `protected`, `internal`), **herencia** con `open` y `override`, **clases abstractas** e **interfaces**, **data class**, **object** y `companion object`, **enum class**, **sealed class / sealed interface** y **value class**.
> Al final, el **modelo del restaurante TatisNela**: platos, pedidos, empleados y el `UiState` de la pantalla, cada pieza con el tipo de clase que le toca.
> Tema anterior: [Excepciones](39-kotlin-excepciones.md). Siguiente: [POO y patrón Singleton](26-poo-singleton.md), que profundiza en `object`, `lazy` y `@Singleton` con Hilt.

---

## 1. La idea: el molde y las galletas

Una **clase** es un molde. Un **objeto** (o *instancia*) es cada galleta que sale de ese molde.

```kotlin
class Plato(val nombre: String, val precio: Int)   // el molde

val ajiaco = Plato("Ajiaco", 18_000)                // una galleta
val arepa = Plato("Arepa", 6_000)                   // otra galleta
println(ajiaco.nombre)                              // Ajiaco
```

En Kotlin no se escribe `new`: basta con llamar a la clase como si fuera una función.

### 1.1 El constructor primario

Lo que va entre paréntesis después del nombre es el **constructor primario**.

```kotlin
class Plato(
    val nombre: String,          // val -> propiedad de solo lectura
    var precio: Int,             // var -> propiedad que se puede cambiar
    disponible: Boolean = true,  // sin val/var -> solo un parámetro, NO es propiedad
) {
    val estado = if (disponible) "Disponible" else "Agotado"   // lo uso aquí y ya
}
```

- Con `val` o `var`, el parámetro se convierte en **propiedad** de la clase.
- Sin `val` ni `var`, solo existe mientras se construye el objeto.
- Puedes dar **valores por defecto** y llamar con **nombre**: `Plato(nombre = "Arepa", precio = 6_000)`.

### 1.2 `init`: código al crear el objeto

```kotlin
class Plato(val nombre: String, val precio: Int) {
    init {
        require(nombre.isNotBlank()) { "El plato necesita nombre" }
        require(precio > 0) { "El precio debe ser positivo" }
    }
}
```

Los bloques `init` y las propiedades del cuerpo se ejecutan **en el orden en que aparecen**. `require` lanza `IllegalArgumentException` si la condición falla (lo viste en [Excepciones](39-kotlin-excepciones.md)).

### 1.3 Constructores secundarios

Casi nunca los necesitas, porque los valores por defecto hacen el mismo trabajo. Si los usas, deben llamar al primario con `this(...)`:

```kotlin
class Mesa(val numero: Int, val puestos: Int) {
    constructor(numero: Int) : this(numero, puestos = 4)   // mesa estándar de 4
}
```

### 1.4 Propiedades con getter y setter propios

```kotlin
class Pedido(val precioPlatos: Int) {
    var propina: Int = 0
        set(valor) {                       // setter: valida antes de guardar
            field = valor.coerceAtLeast(0) // field = el valor guardado de verdad
        }

    val total: Int                         // getter: se calcula cada vez que lo lees
        get() = precioPlatos + propina
}
```

`total` no guarda nada en memoria: se calcula al leerlo, así nunca queda desactualizado.

### 1.5 `lateinit`: "lo lleno después"

```kotlin
class CocinaPantalla {
    lateinit var cocinero: String          // aún no lo sé al crear el objeto

    fun empezarTurno(nombre: String) { cocinero = nombre }
}
```

Solo sirve con `var`, tipos **no nulos** y que no sean primitivos (`Int`, `Boolean`…). Si lo lees antes de asignarlo: `UninitializedPropertyAccessException`. Si dudas, usa un tipo nulo (`String?`).

---

## 2. Visibilidad: `public`, `private`, `protected` e `internal`

La visibilidad decide **quién puede ver y usar** cada clase, propiedad o función. Es como las zonas del restaurante: el comedor es para todos, la cocina solo para el personal y la caja fuerte solo para la dueña.

![Los cuatro niveles de visibilidad, de más abierto a más cerrado](../assets/img/clases-visibilidad.svg)

| Modificador | Quién lo ve | En el restaurante |
|---|---|---|
| `public` (por defecto) | **Todo el mundo** | El comedor |
| `internal` | Todo el **mismo módulo** (por ejemplo, todo `:app`) | El personal del restaurante |
| `protected` | La clase **y sus hijas** | La familia de cocineros |
| `private` | Solo **dentro de la clase** (o del archivo, si está arriba del todo) | La caja fuerte |

### 2.1 `public`: lo que no marcas

Si no escribes nada, es `public`. Kotlin es al revés que Java, donde por defecto era "del paquete".

```kotlin
class Plato(val nombre: String)   // public class con public val
```

### 2.2 `private`: escondido

```kotlin
class Caja {
    private var efectivo = 0                   // nadie de fuera lo toca

    fun cobrar(valor: Int) {
        require(valor > 0)
        efectivo += valor
    }

    fun cuadre(): Int = efectivo               // de fuera solo se LEE con esta función
}

val caja = Caja()
caja.cobrar(18_000)
// caja.efectivo = 1_000_000   ❌ no compila: efectivo es private
```

Así nadie puede poner el efectivo en un número inventado: solo se cambia con `cobrar`, que valida.

`private` en un archivo (fuera de una clase) significa "solo en **este archivo**":

```kotlin
// PedidoMapper.kt
private const val IVA = 0.19                    // solo lo ven las funciones de este archivo
fun precioConIva(precio: Int) = (precio * (1 + IVA)).toInt()
```

### 2.3 `private set`: leer sí, cambiar no

El caso más típico en un ViewModel:

```kotlin
class ContadorPedidos {
    var cantidad: Int = 0
        private set                            // de fuera se lee, pero solo la clase lo cambia

    fun sumar() { cantidad++ }
}
```

Y su primo de siempre, el `StateFlow` privado + público:

```kotlin
private val _estado = MutableStateFlow(0)      // la clase lo cambia
val estado: StateFlow<Int> = _estado           // la pantalla solo lo lee
```

### 2.4 `protected`: para las hijas

```kotlin
open class Empleado(val nombre: String) {
    protected var horasTrabajadas = 0           // las hijas lo ven, la pantalla no

    fun ficharSalida(horas: Int) { horasTrabajadas += horas }
}

class Cocinero(nombre: String) : Empleado(nombre) {
    fun cansado() = horasTrabajadas > 8         // ✅ la hija sí lo puede usar
}

// Cocinero("Tati").horasTrabajadas            ❌ no compila desde fuera
```

`protected` no existe para cosas sueltas en un archivo: solo dentro de clases.

### 2.5 `internal`: dentro del módulo

Un **módulo** es un trozo de proyecto que se compila junto: `:app`, `:core:data`, una librería… Todo lo `internal` se ve dentro de ese módulo, pero no desde otro.

```kotlin
// En el módulo :core:data
internal class PedidoDto(val id: Int, val mesa_num: Int)   // detalle de la API
class PedidoRepository { /* público: lo usa :app */ }
```

Si tu app tiene un solo módulo (`:app`), `internal` y `public` se comportan casi igual. Brilla cuando separas el proyecto en módulos o haces una librería: escondes los detalles y solo enseñas lo que el otro módulo necesita.

> **Regla práctica:** empieza todo lo que puedas como `private`, y abre la puerta solo cuando otra parte del código lo necesite de verdad.

---

## 3. Herencia: hijas que reciben todo de la madre

La **herencia** permite crear una clase nueva a partir de otra: la hija recibe las propiedades y funciones de la madre y puede añadir o cambiar cosas.

![Plato es la clase madre; PlatoFuerte y Postre heredan de ella](../assets/img/clases-herencia.svg)

### 3.1 `open`: en Kotlin todo está cerrado por defecto

Una clase normal es **final**: nadie puede heredar de ella. Para permitirlo, márcala con `open`. Lo mismo con cada función que la hija pueda cambiar.

```kotlin
open class Plato(val nombre: String, val precio: Int) {
    open fun descripcion() = "$nombre - $$precio"      // la hija PUEDE cambiarla
    fun precioConIva() = (precio * 1.19).toInt()      // la hija NO puede cambiarla
}

class PlatoFuerte(
    nombre: String,
    precio: Int,
    val acompanante: String,
) : Plato(nombre, precio) {                           // : Madre(argumentos del constructor)
    override fun descripcion() = "${super.descripcion()} con $acompanante"
}

class Postre(nombre: String, precio: Int, val esFrio: Boolean) : Plato(nombre, precio) {
    override fun descripcion() = if (esFrio) "🍨 $nombre" else "🍮 $nombre"
}
```

- `: Plato(nombre, precio)` dice de quién hereda **y** llama a su constructor.
- `override` es obligatorio para cambiar una función de la madre: así nunca cambias algo sin querer.
- `super.descripcion()` llama a la versión de la madre.

### 3.2 Polimorfismo: tratar a todas las hijas igual

```kotlin
val carta: List<Plato> = listOf(
    PlatoFuerte("Bandeja paisa", 25_000, "arepa"),
    Postre("Natas", 7_000, esFrio = false),
    Plato("Limonada", 5_000),
)

carta.forEach { println(it.descripcion()) }
// Bandeja paisa - $25000 con arepa
// 🍮 Natas
// Limonada - $5000
```

La lista es de `Plato`, pero cada objeto responde con **su propia** versión de `descripcion()`. Eso es el **polimorfismo**.

### 3.3 Saber de qué tipo es: `is` y `as`

```kotlin
for (plato in carta) {
    if (plato is Postre) {
        println("${plato.nombre}: frío = ${plato.esFrio}")   // smart cast: ya es Postre
    }
}

val postre = carta[1] as? Postre      // as? devuelve null si no es Postre (no se cae)
```

### 3.4 Cerrar de nuevo: `final override`

Una función con `override` sigue abierta para los nietos. Si no quieres eso:

```kotlin
open class PlatoFuerte(/*…*/) : Plato(/*…*/) {
    final override fun descripcion() = "…"   // los nietos ya no pueden cambiarla
}
```

### 3.5 `Any`: la madre de todas

Toda clase hereda de `Any`, que trae `toString()`, `equals()` y `hashCode()`. Por eso puedes hacer `override fun toString()` en cualquier clase.

---

## 4. Clases abstractas: un molde a medio hacer

Una clase **abstracta** es un molde incompleto: deja algunas partes sin hacer (`abstract`) para que cada hija las complete. **No se puede crear un objeto directamente de ella.**

```kotlin
abstract class Empleado(val nombre: String) {          // abstract ya implica open
    abstract val rol: String                           // cada hija dice cuál
    abstract fun turno(): String                       // cada hija lo implementa

    fun presentarse() = "Soy $nombre, $rol, turno de ${turno()}"   // código común
}

class Cocinero(nombre: String) : Empleado(nombre) {
    override val rol = "cocinero"
    override fun turno() = "mañana"
}

class Mesero(nombre: String) : Empleado(nombre) {
    override val rol = "mesero"
    override fun turno() = "noche"
}

// val e = Empleado("Ana")       ❌ no compila: es abstracta
val tati = Cocinero("Tati")
println(tati.presentarse())      // Soy Tati, cocinero, turno de mañana
```

Úsala cuando las hijas **comparten estado y código** (aquí `nombre` y `presentarse()`), pero cada una debe completar una parte.

---

## 5. Interfaces: un contrato de lo que sabes hacer

Una **interfaz** dice **qué** sabe hacer una clase, sin decir quién es. No guarda estado (no tiene constructor ni campos), pero sí puede traer funciones con cuerpo por defecto.

```kotlin
interface Cobrable {
    val porcentajePropina: Double                       // propiedad abstracta
    fun cobrar(total: Int): Int = (total * (1 + porcentajePropina)).toInt()   // con cuerpo
}

interface Avisable {
    fun avisar(mensaje: String)                         // sin cuerpo: obligatorio implementarla
}
```

Una clase puede **heredar de una sola clase**, pero **implementar todas las interfaces que quiera**:

```kotlin
class Mesero(nombre: String) : Empleado(nombre), Cobrable, Avisable {
    override val rol = "mesero"
    override fun turno() = "noche"
    override val porcentajePropina = 0.10
    override fun avisar(mensaje: String) = println("📣 $nombre: $mensaje")
}
```

![Mesero hereda de la clase abstracta Empleado e implementa dos interfaces](../assets/img/clases-abstracta-interfaz.svg)

Fíjate: después de `Empleado` van paréntesis (se llama a su constructor); después de las interfaces **no**, porque no tienen constructor.

### 5.1 Abstracta vs interfaz

| | Clase abstracta | Interfaz |
|---|---|---|
| ¿Cuántas puedo usar? | **Una** sola madre | **Todas** las que quiera |
| ¿Guarda estado (campos)? | Sí (`val nombre`) | No (solo propiedades abstractas o con getter) |
| ¿Tiene constructor? | Sí | No |
| ¿Funciones con cuerpo? | Sí | Sí |
| ¿Qué expresa? | "**Es un** empleado" | "**Sabe** cobrar" |
| Ejemplo Android | `ViewModel`, `RoomDatabase`, `Worker` | `PedidoRepository`, `Dao`, la API de Retrofit |

> **Regla práctica:** empieza con una interfaz. Pasa a clase abstracta solo si las hijas necesitan compartir **estado** o un constructor.

### 5.2 Dos interfaces con la misma función

```kotlin
interface Saluda { fun hola() = "Hola" }
interface SaludaPaisa { fun hola() = "¡Quiubo!" }

class MeseroPaisa : Saluda, SaludaPaisa {
    override fun hola() = "${super<Saluda>.hola()} y ${super<SaludaPaisa>.hola()}"   // eliges cuál
}
```

### 5.3 `fun interface`: una interfaz de una sola función

```kotlin
fun interface FiltroPlato {
    fun acepta(plato: Plato): Boolean
}

val baratos = FiltroPlato { it.precio < 10_000 }   // se escribe como una lambda
```

---

## 6. `data class`: clases que solo guardan datos

La mayoría de clases de tu app solo **guardan datos**: un plato, un pedido, un usuario. Para eso existe `data class`.

```kotlin
data class Pedido(
    val id: Int,
    val mesa: Int,
    val estado: String = "PENDIENTE",
)
```

Con solo poner `data`, Kotlin escribe por ti cinco cosas, usando **las propiedades del constructor primario**:

![copy() crea un objeto nuevo y deja el original igual](../assets/img/clases-data-copy.svg)

| Te da | Qué hace | Ejemplo |
|---|---|---|
| `toString()` | Texto legible | `Pedido(id=7, mesa=3, estado=PENDIENTE)` |
| `equals()` | Compara **valores** | `Pedido(7, 3) == Pedido(7, 3)` → `true` |
| `hashCode()` | Funciona bien en `Set` y como clave de `Map` | `setOf(p1, p1.copy())` → 1 elemento |
| `copy()` | Copia cambiando solo lo que digas | `p.copy(estado = "LISTO")` |
| `componentN()` | Desestructurar | `val (id, mesa) = p` |

### 6.1 La diferencia con una clase normal

```kotlin
class PlatoNormal(val nombre: String)
data class PlatoData(val nombre: String)

println(PlatoNormal("Ajiaco") == PlatoNormal("Ajiaco"))   // false: son dos objetos distintos
println(PlatoData("Ajiaco") == PlatoData("Ajiaco"))       // true: tienen los mismos datos

println(PlatoNormal("Ajiaco"))   // PlatoNormal@1b6d3586  (no dice nada)
println(PlatoData("Ajiaco"))     // PlatoData(nombre=Ajiaco)
```

`==` llama a `equals()` (compara contenido). `===` compara si es **el mismo objeto** en memoria.

### 6.2 `copy()`: la forma de "cambiar" datos inmutables

En Compose y en los ViewModels los datos son **inmutables** (`val`). Para cambiar algo, creas una copia:

```kotlin
private val _estado = MutableStateFlow(Pedido(id = 7, mesa = 3))

fun marcarListo() {
    _estado.update { it.copy(estado = "LISTO") }   // nuevo objeto -> Compose se entera
}
```

Si usaras `var` y cambiaras el campo directamente, el `StateFlow` seguiría teniendo **el mismo objeto** y la pantalla no se redibujaría. Más en [Estado en Compose](10-estado-en-compose.md).

### 6.3 Desestructurar

```kotlin
val (id, mesa) = Pedido(7, 3)                 // por posición, no por nombre
for ((nombre, precio) in mapOf("Ajiaco" to 18_000)) println("$nombre: $precio")
```

### 6.4 Las reglas de una `data class`

- Necesita **al menos un parámetro** en el constructor primario, y todos con `val` o `var`.
- No puede ser `open`, `abstract`, `sealed` ni `inner`. Sí puede heredar de otra clase o implementar interfaces.
- Solo cuentan las propiedades **del constructor**. Lo que declares en el cuerpo no sale en `equals`, `toString` ni `copy`:

```kotlin
data class Plato(val nombre: String) {
    var vecesPedido = 0          // NO cuenta para equals ni toString
}
```

- `copy()` es **superficial**: si el pedido tiene una `MutableList`, la copia comparte la misma lista. Usa `List` (inmutable) y no tendrás ese problema.

---

## 7. `object`: una sola instancia

`object` declara una clase **y** crea su único objeto al mismo tiempo. Es el patrón **Singleton** de Kotlin en una palabra (el tema [POO y patrón Singleton](26-poo-singleton.md) lo explica a fondo).

![Tres pantallas usan el mismo object Carrito; a la derecha, un companion object](../assets/img/clases-object.svg)

```kotlin
object Restaurante {
    const val NOMBRE = "TatisNela"
    const val MAX_MESAS = 20
    fun abierto(hora: Int) = hora in 11..22
}

println(Restaurante.NOMBRE)        // se usa por su nombre, sin crear nada
```

- Se crea **la primera vez que se usa** y vive mientras viva la app.
- No tiene constructor (no puedes pasarle parámetros).
- `const val` solo admite tipos simples (`Int`, `String`, `Boolean`…) y vive en `object`, `companion object` o arriba del archivo.

### 7.1 `companion object`: cosas de la clase, no de cada objeto

```kotlin
data class Pedido(val id: Int, val mesa: Int, val platos: List<String>) {
    companion object {
        const val MAX_PLATOS = 20
        fun vacio(mesa: Int) = Pedido(id = 0, mesa = mesa, platos = emptyList())   // "fábrica"
    }
}

val nuevo = Pedido.vacio(mesa = 4)   // se llama sobre la CLASE
```

Es lo que en Java serían los `static`. Sirve para constantes de la clase y funciones fábrica.

### 7.2 Objeto anónimo: `object : Interfaz`

Cuando necesitas un objeto **una sola vez** que implemente una interfaz:

```kotlin
val cajaDePrueba = object : Cobrable {
    override val porcentajePropina = 0.0
}
println(cajaDePrueba.cobrar(10_000))   // 10000
```

### 7.3 `data object`

Un `object` con un `toString()` bonito. Se usa sobre todo dentro de una `sealed interface`:

```kotlin
object Cargando1
data object Cargando2

println(Cargando1)   // Cargando1@4e25154f
println(Cargando2)   // Cargando2
```

---

## 8. `enum class`: una lista fija de valores

Cuando una cosa solo puede tener **unos pocos valores conocidos**, todos iguales en forma:

```kotlin
enum class Categoria(val etiqueta: String, val emoji: String) {
    SOPA("Sopa", "🍲"),
    FUERTE("Plato fuerte", "🍛"),
    POSTRE("Postre", "🍮"),
    BEBIDA("Bebida", "🥤");          // ; si después hay funciones

    fun titulo() = "$emoji $etiqueta"
}

Categoria.SOPA.titulo()                  // 🍲 Sopa
Categoria.entries                        // la lista de todos (antes values())
Categoria.valueOf("POSTRE")              // del texto al enum (falla si no existe)
Categoria.FUERTE.name                    // "FUERTE"
Categoria.FUERTE.ordinal                 // 1 (posición)
```

Y con `when` no necesitas `else` si cubres todos:

```kotlin
fun minutosPreparacion(c: Categoria) = when (c) {
    Categoria.SOPA -> 25
    Categoria.FUERTE -> 30
    Categoria.POSTRE -> 10
    Categoria.BEBIDA -> 3
}
```

> No guardes `ordinal` en la base de datos: si reordenas el enum, los números cambian. Guarda `name`.

---

## 9. `sealed class` y `sealed interface`: casos cerrados con datos distintos

El `enum` se queda corto cuando cada caso necesita **datos diferentes**. Por ejemplo, el estado de una pantalla: cargando (sin datos), éxito (con la lista) o error (con un mensaje). Para eso está `sealed`.

![PedidosUiState con sus tres casos y un when que los cubre todos](../assets/img/clases-sealed.svg)

```kotlin
sealed interface PedidosUiState {
    data object Cargando : PedidosUiState
    data class Exito(val pedidos: List<Pedido>) : PedidosUiState
    data class Error(val mensaje: String) : PedidosUiState
}
```

**Sellada** significa que la lista de hijas está **cerrada**: todas deben estar en el mismo paquete y módulo. Como el compilador las conoce todas, el `when` no necesita `else`, y si mañana añades un caso, **no compila** hasta que lo atiendas en cada `when`:

```kotlin
@Composable
fun PedidosContenido(estado: PedidosUiState) {
    when (estado) {
        PedidosUiState.Cargando -> CircularProgressIndicator()
        is PedidosUiState.Exito -> ListaPedidos(estado.pedidos)   // smart cast: ya tiene .pedidos
        is PedidosUiState.Error -> Text(estado.mensaje)
    }
}
```

Fíjate: `Cargando` (un objeto) se compara directo; `Exito` y `Error` (clases) se miran con `is`.

### 9.1 ¿`sealed class` o `sealed interface`?

| | `sealed class` | `sealed interface` |
|---|---|---|
| Estado común en la madre | Sí (constructor, campos) | No |
| Una hija puede pertenecer a **varias** | No (una sola madre) | Sí |
| Las hijas pueden ser `enum` | No | Sí |
| Uso típico | Casos que comparten un dato (`val id`) | `UiState`, eventos, resultados |

Hoy se prefiere **`sealed interface`** salvo que necesites estado común:

```kotlin
sealed class Notificacion(val mesa: Int) {                    // todas tienen mesa
    class PlatoListo(mesa: Int, val plato: String) : Notificacion(mesa)
    class PideCuenta(mesa: Int) : Notificacion(mesa)
}
```

### 9.2 Un `Resultado` genérico reutilizable

```kotlin
sealed interface Resultado<out T> {
    data class Exito<T>(val datos: T) : Resultado<T>
    data class Fallo(val error: Throwable) : Resultado<Nothing>
}

fun cargarMenu(): Resultado<List<Plato>> = try {
    Resultado.Exito(api.menu())
} catch (e: IOException) {
    Resultado.Fallo(e)
}
```

`Nothing` es el tipo "de nada" que encaja en cualquier `T` (lo viste en [Variables y tipos de datos](36-kotlin-tipos-datos.md)).

### 9.3 Eventos de una sola vez

```kotlin
sealed interface PedidosEvento {
    data class MostrarMensaje(val texto: String) : PedidosEvento
    data class IrADetalle(val pedidoId: Int) : PedidosEvento
    data object Volver : PedidosEvento
}
```

---

## 10. Más tipos de clase

### 10.1 `value class`: un tipo propio sin coste

```kotlin
@JvmInline
value class PedidoId(val valor: Int)

@JvmInline
value class Pesos(val valor: Int) {
    init { require(valor >= 0) }
    operator fun plus(otro: Pesos) = Pesos(valor + otro.valor)
}

fun buscarPedido(id: PedidoId) { /*…*/ }
// buscarPedido(7)              ❌ no compila: no es un PedidoId
buscarPedido(PedidoId(7))       // ✅
```

Evita confundir un `mesa: Int` con un `pedidoId: Int`. Al compilar desaparece y queda un `Int` normal, así que no gasta memoria extra. Solo admite **una** propiedad.

### 10.2 Clase anidada vs `inner`

```kotlin
class Restaurante(val nombre: String) {
    class Mesa(val numero: Int)                         // anidada: NO ve a Restaurante
    inner class Reserva(val hora: String) {             // inner: SÍ ve a Restaurante
        fun texto() = "$nombre a las $hora"
    }
}

val mesa = Restaurante.Mesa(4)
val reserva = Restaurante("TatisNela").Reserva("8 pm")  // necesita un Restaurante
```

Por defecto son anidadas (no guardan referencia a la de fuera), y eso es lo que quieres casi siempre.

---

## 11. ¿Cuál elijo?

![Árbol de decisión para elegir el tipo de clase](../assets/img/clases-cual-elijo.svg)

| Quiero modelar… | Uso | Ejemplo TatisNela |
|---|---|---|
| Datos (algo que se guarda o se muestra) | `data class` | `Plato`, `Pedido`, `Usuario` |
| Algo único en toda la app | `object` | `Restaurante`, `Rutas` |
| Constantes y fábricas de una clase | `companion object` | `Pedido.vacio(mesa)` |
| Valores fijos, todos con la misma forma | `enum class` | `Categoria`, `Turno` |
| Casos cerrados con datos distintos | `sealed interface` | `PedidosUiState`, `Resultado` |
| Un caso sin datos dentro de un sealed | `data object` | `Cargando`, `Volver` |
| Hijas que comparten estado y código | `abstract class` | `Empleado` |
| Lo que una clase sabe hacer | `interface` | `PedidoRepository`, `Cobrable` |
| Un id que no se confunda con otro `Int` | `value class` | `PedidoId`, `Pesos` |
| Algo con comportamiento y estado interno | `class` | `Caja`, `PedidoRepositoryImpl` |

---

## 12. Proyecto: el modelo de TatisNela

Vamos a modelar el restaurante usando **cada tipo de clase donde le toca**, y después conectarlo a una pantalla con MVVM y Hilt. La primera parte es Kotlin puro: puedes probarla en un `main()` o en [play.kotlinlang.org](https://play.kotlinlang.org).

### 12.1 El dominio (`domain/model/`)

```kotlin
// domain/model/Restaurante.kt
package com.example.tatisnelaexcercise.domain.model

object Restaurante {                                            // único
    const val NOMBRE = "TatisNela"
    const val MAX_MESAS = 20
}

@JvmInline
value class PedidoId(val valor: Int)                            // id que no se confunde

enum class Categoria(val etiqueta: String) {                    // valores fijos
    SOPA("Sopa"), FUERTE("Plato fuerte"), POSTRE("Postre"), BEBIDA("Bebida")
}

data class Plato(                                               // solo datos
    val id: Int,
    val nombre: String,
    val precio: Int,
    val categoria: Categoria,
) {
    init { require(precio > 0) { "Precio inválido para $nombre" } }
}

data class LineaPedido(val plato: Plato, val cantidad: Int) {
    val subtotal: Int get() = plato.precio * cantidad           // calculado, no guardado
}
```

```kotlin
// domain/model/EstadoPedido.kt
sealed interface EstadoPedido {                                 // casos con datos distintos
    data object Pendiente : EstadoPedido
    data class EnCocina(val cocinero: String) : EstadoPedido
    data object Listo : EstadoPedido
    data class Cancelado(val motivo: String) : EstadoPedido
}

fun EstadoPedido.texto(): String = when (this) {                // sin else
    EstadoPedido.Pendiente -> "Pendiente"
    is EstadoPedido.EnCocina -> "En cocina con $cocinero"
    EstadoPedido.Listo -> "Listo para servir"
    is EstadoPedido.Cancelado -> "Cancelado: $motivo"
}
```

```kotlin
// domain/model/Pedido.kt
data class Pedido(
    val id: PedidoId,
    val mesa: Int,
    val lineas: List<LineaPedido> = emptyList(),
    val estado: EstadoPedido = EstadoPedido.Pendiente,
) {
    init { require(mesa in 1..Restaurante.MAX_MESAS) { "Mesa $mesa no existe" } }

    val total: Int get() = lineas.sumOf { it.subtotal }

    fun agregar(plato: Plato): Pedido {                          // devuelve una COPIA
        val existente = lineas.find { it.plato.id == plato.id }
        val nuevas = if (existente == null) {
            lineas + LineaPedido(plato, 1)
        } else {
            lineas.map { if (it == existente) it.copy(cantidad = it.cantidad + 1) else it }
        }
        return copy(lineas = nuevas)
    }

    companion object {
        fun nuevo(id: Int, mesa: Int) = Pedido(PedidoId(id), mesa)   // fábrica
    }
}
```

### 12.2 Empleados: abstracta + interfaces

```kotlin
// domain/model/Empleado.kt
interface Cobrable {
    val porcentajePropina: Double
    fun cobrar(pedido: Pedido): Int = (pedido.total * (1 + porcentajePropina)).toInt()
}

abstract class Empleado(val nombre: String) {
    abstract val rol: String
    protected abstract fun puedeCambiarA(nuevo: EstadoPedido): Boolean   // solo las hijas

    fun cambiarEstado(pedido: Pedido, nuevo: EstadoPedido): Pedido {
        check(puedeCambiarA(nuevo)) { "$nombre ($rol) no puede pasar a ${nuevo.texto()}" }
        return pedido.copy(estado = nuevo)
    }
}

class Cocinero(nombre: String) : Empleado(nombre) {
    override val rol = "cocinero"
    override fun puedeCambiarA(nuevo: EstadoPedido) =
        nuevo is EstadoPedido.EnCocina || nuevo == EstadoPedido.Listo
}

class Mesero(nombre: String) : Empleado(nombre), Cobrable {
    override val rol = "mesero"
    override val porcentajePropina = 0.10
    override fun puedeCambiarA(nuevo: EstadoPedido) = nuevo is EstadoPedido.Cancelado
}
```

### 12.3 Pruébalo en un `main()`

```kotlin
fun main() {
    val ajiaco = Plato(1, "Ajiaco", 18_000, Categoria.SOPA)
    val limonada = Plato(2, "Limonada", 5_000, Categoria.BEBIDA)
    val tati = Cocinero("Tati")
    val nela = Mesero("Nela")

    var pedido = Pedido.nuevo(id = 7, mesa = 3)
        .agregar(ajiaco)
        .agregar(ajiaco)
        .agregar(limonada)

    println(pedido.total)                                         // 41000
    pedido = tati.cambiarEstado(pedido, EstadoPedido.EnCocina(tati.nombre))
    println(pedido.estado.texto())                                // En cocina con Tati
    pedido = tati.cambiarEstado(pedido, EstadoPedido.Listo)
    println(nela.cobrar(pedido))                                  // 45100

    runCatching { nela.cambiarEstado(pedido, EstadoPedido.Listo) }
        .onFailure { println(it.message) }                        // Nela (mesero) no puede pasar a Listo para servir
}
```

### 12.4 El repositorio: interfaz + implementación

```kotlin
// domain/repository/PedidoRepository.kt
interface PedidoRepository {
    fun observarPedidos(): Flow<List<Pedido>>
    suspend fun guardar(pedido: Pedido)
}
```

```kotlin
// data/repository/PedidoRepositoryEnMemoria.kt
class PedidoRepositoryEnMemoria @Inject constructor() : PedidoRepository {
    private val pedidos = MutableStateFlow<List<Pedido>>(emptyList())   // private: nadie lo toca

    override fun observarPedidos(): Flow<List<Pedido>> = pedidos

    override suspend fun guardar(pedido: Pedido) {
        pedidos.update { lista -> lista.filterNot { it.id == pedido.id } + pedido }
    }
}
```

```kotlin
// di/RepositorioModule.kt
@Module
@InstallIn(SingletonComponent::class)
abstract class RepositorioModule {                     // abstracta: Hilt genera el resto
    @Binds
    @Singleton
    abstract fun bindPedidoRepository(impl: PedidoRepositoryEnMemoria): PedidoRepository
}
```

Mañana cambias `PedidoRepositoryEnMemoria` por uno con [Room](05-room.md) y nada más se entera, porque todos dependen de la **interfaz**. Así funciona la arquitectura de [MVVM](01-estructura-mvvm.md).

### 12.5 El ViewModel con su `sealed interface`

```kotlin
// presentation/pedidos/PedidosUiState.kt
sealed interface PedidosUiState {
    data object Cargando : PedidosUiState
    data class Exito(val pedidos: List<Pedido>) : PedidosUiState {
        val totalDelDia: Int get() = pedidos.sumOf { it.total }
    }
    data class Error(val mensaje: String) : PedidosUiState
}
```

```kotlin
// presentation/pedidos/PedidosViewModel.kt
@HiltViewModel
class PedidosViewModel @Inject constructor(
    private val repository: PedidoRepository,               // private: solo el VM lo usa
) : ViewModel() {

    private val cocinero = Cocinero("Tati")

    val estado: StateFlow<PedidosUiState> = repository.observarPedidos()
        .map<List<Pedido>, PedidosUiState> { PedidosUiState.Exito(it) }
        .catch { emit(PedidosUiState.Error(it.message ?: "Error al cargar")) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), PedidosUiState.Cargando)

    fun avanzar(pedido: Pedido) {
        val siguiente = when (pedido.estado) {
            EstadoPedido.Pendiente -> EstadoPedido.EnCocina(cocinero.nombre)
            is EstadoPedido.EnCocina -> EstadoPedido.Listo
            EstadoPedido.Listo, is EstadoPedido.Cancelado -> return     // ya no avanza
        }
        viewModelScope.launch {
            repository.guardar(cocinero.cambiarEstado(pedido, siguiente))
        }
    }
}
```

### 12.6 La pantalla

```kotlin
// presentation/pedidos/PedidosScreen.kt
@Composable
fun PedidosScreen(viewModel: PedidosViewModel = hiltViewModel()) {
    val estado by viewModel.estado.collectAsStateWithLifecycle()

    when (val e = estado) {
        PedidosUiState.Cargando -> Box(Modifier.fillMaxSize(), Alignment.Center) {
            CircularProgressIndicator()
        }
        is PedidosUiState.Error -> Text(e.mensaje, color = MaterialTheme.colorScheme.error)
        is PedidosUiState.Exito -> LazyColumn {
            item { Text("Total del día: $${e.totalDelDia}", style = MaterialTheme.typography.titleMedium) }
            items(e.pedidos, key = { it.id.valor }) { pedido ->
                ListItem(
                    headlineContent = { Text("Mesa ${pedido.mesa} · $${pedido.total}") },
                    supportingContent = { Text(pedido.estado.texto()) },
                    modifier = Modifier.clickable { viewModel.avanzar(pedido) },
                )
            }
        }
    }
}
```

`when (val e = estado)` guarda el valor en `e` para que el *smart cast* funcione (una propiedad delegada con `by` no se puede "castear" sola).

Resumen de lo que usó cada pieza:

| Pieza | Tipo | Por qué |
|---|---|---|
| `Restaurante` | `object` | Hay uno solo |
| `PedidoId` | `value class` | No confundir con la mesa |
| `Categoria` | `enum class` | Valores fijos |
| `Plato`, `LineaPedido`, `Pedido` | `data class` | Solo datos, inmutables con `copy` |
| `Pedido.nuevo()` | `companion object` | Fábrica |
| `EstadoPedido`, `PedidosUiState` | `sealed interface` | Casos con datos distintos |
| `Pendiente`, `Listo`, `Cargando` | `data object` | Casos sin datos |
| `Empleado` | `abstract class` | Comparte `nombre` y `cambiarEstado` |
| `Cobrable`, `PedidoRepository` | `interface` | Contratos |
| `Cocinero`, `Mesero` | `class` que hereda | Completan la parte abstracta |
| `puedeCambiarA` | `protected` | Solo lo usan madre e hijas |
| `pedidos` del repositorio | `private` | Solo se cambia con `guardar` |

---

## Resumen en una tabla

| Quiero… | Escribo |
|---|---|
| Una clase con propiedades | `class Plato(val nombre: String, var precio: Int)` |
| Validar al crear | `init { require(...) }` |
| Esconder algo | `private val x` |
| Leer sí, cambiar no | `var x = 0; private set` |
| Para las hijas | `protected fun x()` |
| Solo dentro del módulo | `internal class X` |
| Permitir heredar | `open class Plato` + `open fun` |
| Cambiar una función de la madre | `override fun` + `super.f()` |
| Molde a medio hacer | `abstract class` + `abstract fun` |
| Un contrato | `interface Cobrable` |
| Solo datos | `data class Pedido(...)` + `copy()` |
| Una sola instancia | `object Restaurante` |
| Constantes / fábrica de una clase | `companion object { }` |
| Valores fijos | `enum class Categoria` |
| Casos cerrados con datos | `sealed interface UiState` |
| Caso sin datos | `data object Cargando` |
| Tipo propio sin coste | `@JvmInline value class PedidoId(val valor: Int)` |

---

## Errores comunes

- **"This type is final, so it cannot be inherited from"**: olvidaste `open` en la clase madre. Lo mismo con funciones: "'descripcion' in 'Plato' is final and cannot be overridden".
- **Olvidar los paréntesis de la madre**: `class Cocinero : Empleado` no compila; es `: Empleado(nombre)`. Con interfaces es al revés: `: Cobrable` sin paréntesis.
- **Llamar a una función `open` desde el `init` de la madre**: se ejecuta la versión de la hija **antes** de que la hija haya inicializado sus propiedades, y te puede salir `null` o `0` donde no esperas.
- **Usar `var` en una `data class` del estado y modificarla**: el `StateFlow` no emite porque es el mismo objeto. Usa `val` y `copy()`.
- **Pensar que `copy()` copia todo**: es superficial. Con `MutableList` dentro, original y copia comparten la lista.
- **Propiedades en el cuerpo de una `data class`** que esperas ver en `equals` o `toString`: solo cuentan las del constructor.
- **Poner `else` en el `when` de un sealed**: funciona, pero pierdes el aviso del compilador cuando añades un caso nuevo. Déjalo sin `else`.
- **`'public' function exposes its 'internal' parameter type`**: una función pública no puede recibir o devolver un tipo `internal` o `private`. Baja también la visibilidad de la función o sube la del tipo.
- **Guardar `ordinal` de un enum en Room o DataStore**: si reordenas el enum, los datos viejos apuntan a otro valor. Guarda `name`.
- **Usar `object` con estado mutable para la sesión o el carrito**: sobrevive a todo y es difícil de probar. Mejor una clase con `@Singleton` de [Hilt](04-hilt.md).
- **Leer un `lateinit` antes de asignarlo**: `UninitializedPropertyAccessException`. Revisa con `::cocinero.isInitialized` o usa un tipo nulo.

---

## Ejercicios

1. **Visibilidad.** Crea `class Inventario` con un `private val stock = mutableMapOf<String, Int>()`, una función `agregar(plato, cantidad)` que no acepte negativos y una `fun disponible(plato): Int`. Comprueba que desde fuera no puedes tocar `stock`.
2. **Herencia.** Añade `class Bebida(nombre, precio, val conHielo: Boolean) : Plato(...)` al punto 3 con su `descripcion()`. Luego marca `descripcion()` de `PlatoFuerte` como `final override` y crea un nieto para ver el error.
3. **Abstracta.** Añade a `Empleado` una función abstracta `sueldoBase(): Int` y una normal `sueldoConExtras(horasExtra: Int)` que use la anterior. Impleméntala en `Cocinero` y `Mesero`.
4. **Data class.** Crea `data class Reserva(val nombre: String, val mesa: Int, val personas: Int)`. Mete tres reservas (dos iguales) en un `Set` y comprueba que quedan dos. Luego cambia a `class` normal y mira qué pasa.
5. **Sealed.** Añade `data class Pagado(val metodo: MetodoPago) : EstadoPedido` donde `MetodoPago` es un `enum` (`EFECTIVO`, `TARJETA`, `NEQUI`). Compila y arregla todos los `when` que el compilador te señale.
6. **Proyecto.** Añade a `PedidosViewModel` un `SharedFlow<PedidosEvento>` (sealed interface del punto 9.3) que emita `MostrarMensaje("Mesa 3 lista")` cuando un pedido pase a `Listo`, y muéstralo en un `Snackbar`.

---

## Fuentes

- [Clases (kotlinlang.org)](https://kotlinlang.org/docs/classes.html)
- [Herencia](https://kotlinlang.org/docs/inheritance.html)
- [Propiedades](https://kotlinlang.org/docs/properties.html)
- [Modificadores de visibilidad](https://kotlinlang.org/docs/visibility-modifiers.html)
- [Interfaces](https://kotlinlang.org/docs/interfaces.html)
- [Interfaces funcionales (fun interface)](https://kotlinlang.org/docs/fun-interfaces.html)
- [Data classes](https://kotlinlang.org/docs/data-classes.html)
- [Clases e interfaces selladas](https://kotlinlang.org/docs/sealed-classes.html)
- [Object declarations y expressions](https://kotlinlang.org/docs/object-declarations.html)
- [Enum classes](https://kotlinlang.org/docs/enum-classes.html)
- [Inline value classes](https://kotlinlang.org/docs/inline-classes.html)
- [Clases anidadas e inner](https://kotlinlang.org/docs/nested-classes.html)
- [Capa de UI y estado (Android Developers)](https://developer.android.com/topic/architecture/ui-layer)
