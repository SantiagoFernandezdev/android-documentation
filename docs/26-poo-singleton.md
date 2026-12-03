# POO en Kotlin y el patrón Singleton

> La **programación orientada a objetos** (POO) organiza el código en *clases* que juntan datos y lo que se puede hacer con ellos. Primero repasamos lo básico en Kotlin y después nos centramos en un patrón que usas todos los días en Android sin saberlo: el **Singleton**, "una sola instancia para toda la app".
> Ejemplos: la base de datos de [Room](05-room.md), el cliente de [Retrofit](03-retrofit.md) y los `@Singleton` de [Hilt](04-hilt.md).

---

## 1. Clases y objetos

Una **clase** es el molde; un **objeto** (o *instancia*) es lo que sale del molde.

```kotlin
class Mascota(val nombre: String, var edad: Int) {   // constructor primario
    fun cumplirAnios() {
        edad++
    }
    fun saludar() = "Hola, soy $nombre y tengo $edad años"
}

val firulais = Mascota("Firulais", 3)   // un objeto
val michi = Mascota("Michi", 2)         // otro objeto, independiente
firulais.cumplirAnios()
println(firulais.saludar())  // Hola, soy Firulais y tengo 4 años
println(michi.edad)          // 2  -> no le afectó
```

- `val` = propiedad de solo lectura. `var` = se puede cambiar.
- En Kotlin **no se escribe `new`**.

### `init` y constructores secundarios

```kotlin
class Usuario(val nombre: String, val email: String) {
    init {
        require(email.contains("@")) { "Email no válido" }   // se ejecuta al crear el objeto
    }
    constructor(nombre: String) : this(nombre, "$nombre@sinmail.com")
}
```

---

## 2. Los cuatro pilares

### Encapsulamiento: esconder lo de dentro

Lo que no debe tocarse desde fuera se marca `private`. Es lo mismo que haces en el ViewModel con `_uiState`:

```kotlin
class CuentaBancaria {
    var saldo: Double = 0.0
        private set                   // se lee desde fuera, pero solo la clase lo cambia

    fun depositar(cantidad: Double) {
        require(cantidad > 0)
        saldo += cantidad
    }
}
```

| Modificador | Quién lo ve |
|---|---|
| `public` (por defecto) | Todo el mundo |
| `internal` | Solo el mismo módulo (el mismo `app/`) |
| `protected` | La clase y sus hijas |
| `private` | Solo la clase (o el archivo, si está fuera de una clase) |

### Herencia: una clase hija de otra

En Kotlin las clases son **cerradas por defecto**. Para heredar hay que marcarlas `open`:

```kotlin
open class Animal(val nombre: String) {
    open fun sonido() = "..."
}

class Perro(nombre: String) : Animal(nombre) {
    override fun sonido() = "Guau"
}

class Gato(nombre: String) : Animal(nombre) {
    override fun sonido() = "Miau"
}
```

### Polimorfismo: misma llamada, distinto resultado

```kotlin
val animales: List<Animal> = listOf(Perro("Rex"), Gato("Michi"))
animales.forEach { println("${it.nombre}: ${it.sonido()}") }
// Rex: Guau
// Michi: Miau
```

### Abstracción: clases abstractas e interfaces

Una **interfaz** dice *qué* se puede hacer, sin decir *cómo*. Es la base de los repositorios en MVVM:

```kotlin
interface MascotaRepository {
    suspend fun obtenerTodas(): List<Mascota>
    suspend fun guardar(mascota: Mascota)
}

class MascotaRepositoryRoom(private val dao: MascotaDao) : MascotaRepository {
    override suspend fun obtenerTodas() = dao.obtenerTodas()
    override suspend fun guardar(mascota: Mascota) = dao.insertar(mascota)
}

// En los tests puedes usar otra implementación falsa sin tocar el ViewModel
class MascotaRepositoryFalso : MascotaRepository { /* ... */ }
```

Una **clase abstracta** es parecida, pero puede guardar estado y tener código ya hecho. No se puede instanciar:

```kotlin
abstract class Figura {
    abstract fun area(): Double
    fun describir() = "Mi área es ${area()}"
}
class Circulo(val r: Double) : Figura() {
    override fun area() = Math.PI * r * r
}
```

| | `interface` | `abstract class` |
|---|---|---|
| ¿Guarda estado (`var x = 0`)? | No | Sí |
| ¿Cuántas puedo heredar? | Muchas | Solo una |
| ¿Cuándo? | Contratos (repositorios, callbacks) | Base común con código compartido |

---

## 3. Clases especiales de Kotlin

```kotlin
// data class: para datos. Te da equals, hashCode, toString y copy
data class Plato(val id: Int, val nombre: String, val progreso: Float = 0f)
val p2 = plato.copy(progreso = 50f)

// enum class: un número fijo de valores
enum class Tamano { PEQUENO, MEDIANO, GRANDE }

// sealed interface: una familia cerrada de tipos (perfecto para UiState)
sealed interface UiState {
    data object Cargando : UiState
    data class Exito(val datos: List<Plato>) : UiState
    data class Error(val mensaje: String) : UiState
}
```

Fíjate en `data object Cargando`: es un **object**, es decir, un **Singleton**. Solo existe un "Cargando" en toda la app. Ahora vemos por qué.

---

## 4. ¿Qué es el patrón Singleton?

Un **Singleton** es una clase de la que **solo existe una instancia** en toda la app, y todo el mundo accede a esa misma instancia.

¿Por qué querrías eso?

- **Es caro de crear**: la base de datos de Room o el cliente de Retrofit (conexiones, caché, hilos). Crear uno por pantalla gasta memoria y batería.
- **Tiene que ser único**: si hay dos bases de datos abiertas sobre el mismo archivo, se pueden pisar.
- **Estado compartido**: un carrito de compras que ven todas las pantallas.

```
Pantalla A ─┐
Pantalla B ─┼──►  [ AppDatabase ]   ← una sola instancia
Pantalla C ─┘
```

### Cómo se hace en Java (para que entiendas la idea)

```java
public class Configuracion {
    private static Configuracion instancia;
    private Configuracion() { }                     // nadie puede hacer new desde fuera
    public static Configuracion getInstance() {
        if (instancia == null) instancia = new Configuracion();
        return instancia;
    }
}
```

Tres piezas: **constructor privado**, **una variable estática** con la instancia y **un método para obtenerla**. En Kotlin todo eso se escribe con una sola palabra.

---

## 5. `object`: el Singleton de Kotlin

```kotlin
object Configuracion {
    var idioma = "es"
    val urlBase = "https://api.thedogapi.com/v1/"

    fun descripcion() = "Idioma: $idioma"
}

// Se usa con el nombre, sin crear nada
Configuracion.idioma = "en"
println(Configuracion.descripcion())
```

Lo que Kotlin hace por ti con `object`:

- Crea **una sola instancia**.
- La crea **la primera vez que la usas** (perezoso).
- La creación es **segura entre hilos** (*thread safe*): aunque dos hilos la toquen a la vez, solo se crea una.

Un `object` puede heredar e implementar interfaces:

```kotlin
object RepositorioEnMemoria : MascotaRepository {
    private val mascotas = mutableListOf<Mascota>()
    override suspend fun obtenerTodas() = mascotas.toList()
    override suspend fun guardar(mascota: Mascota) { mascotas.add(mascota) }
}
```

### Ejemplo real: el cliente de Retrofit

```kotlin
object RetrofitClient {
    private const val BASE_URL = "https://api.thedogapi.com/v1/"

    val api: DogApi by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(DogApi::class.java)
    }
}

// En el repositorio
val perros = RetrofitClient.api.obtenerRazas()
```

---

## 6. `companion object`: lo "estático" de una clase

Si quieres que **la clase** tenga algo compartido (no cada objeto), va en su `companion object`. Es un Singleton pegado a la clase:

```kotlin
class Pedido private constructor(val id: Int, val total: Double) {   // constructor privado

    companion object {
        private var contador = 0
        const val IVA = 0.19

        // Fábrica: la única forma de crear un Pedido
        fun crear(subtotal: Double): Pedido {
            contador++
            return Pedido(contador, subtotal * (1 + IVA))
        }
    }
}

val p = Pedido.crear(100.0)   // Pedido(id=1, total=119.0)
Pedido.IVA                    // 0.19
```

Lo verás mucho en Android:

```kotlin
class DetalleViewModel(...) : ViewModel() {
    companion object {
        val Factory: ViewModelProvider.Factory = viewModelFactory { /* ... */ }
    }
}

class MainActivity : ComponentActivity() {
    companion object {
        private const val TAG = "MainActivity"
    }
}
```

| | `object` | `companion object` |
|---|---|---|
| Qué es | Un Singleton independiente | Un Singleton dentro de una clase |
| Cómo se llama | `Configuracion.idioma` | `Pedido.crear(...)` |
| Uso típico | Clientes, utilidades, constantes globales | Fábricas, constantes de la clase, `TAG` |

---

## 7. `by lazy`: crear solo cuando haga falta

`lazy` no crea el valor hasta la **primera vez** que lo lees, y luego siempre devuelve el mismo:

```kotlin
val baseDeDatos: AppDatabase by lazy {
    println("Creando la base de datos...")   // solo se imprime una vez
    Room.databaseBuilder(context, AppDatabase::class.java, "app.db").build()
}
```

Por defecto `lazy` es **thread safe** (`LazyThreadSafetyMode.SYNCHRONIZED`). Si sabes que solo lo usa un hilo (por ejemplo, la UI) puedes quitar el candado:

```kotlin
val formateador by lazy(LazyThreadSafetyMode.NONE) { DecimalFormat("#,##0.00") }
```

---

## 8. Singleton con parámetros: el caso de Room

`object` no puede recibir parámetros, pero Room **necesita un `Context`**. La solución clásica (la de los codelabs de Google) es el **doble chequeo con candado**:

```kotlin
@Database(entities = [Mascota::class], version = 1)
abstract class AppDatabase : RoomDatabase() {
    abstract fun mascotaDao(): MascotaDao

    companion object {
        @Volatile
        private var INSTANCIA: AppDatabase? = null

        fun obtener(context: Context): AppDatabase {
            return INSTANCIA ?: synchronized(this) {
                INSTANCIA ?: Room.databaseBuilder(
                    context.applicationContext,      // ¡el de la app, no el de la Activity!
                    AppDatabase::class.java,
                    "app.db"
                ).build().also { INSTANCIA = it }
            }
        }
    }
}
```

Paso a paso:

1. **`@Volatile`**: cuando un hilo escribe `INSTANCIA`, los demás lo ven al momento (sin esto, un hilo podría ver una copia vieja en caché).
2. **Primer `INSTANCIA ?:`**: si ya existe, la devuelve rápido, sin candado.
3. **`synchronized(this)`**: solo un hilo a la vez puede entrar al bloque.
4. **Segundo `INSTANCIA ?:`**: por si otro hilo la creó mientras este esperaba el candado.
5. **`.also { INSTANCIA = it }`**: la guarda para la próxima vez.

### Por qué `context.applicationContext`

Un Singleton **vive lo mismo que la app**. Si guarda el `Context` de una Activity, esa Activity no se puede liberar al cerrarla (o al girar la pantalla): es una **fuga de memoria**.

```kotlin
// ❌ MAL: guarda la Activity para siempre
object Preferencias {
    lateinit var context: Context
}
Preferencias.context = this   // dentro de MainActivity

// ✅ BIEN: el Context de la aplicación vive lo mismo que el Singleton
Preferencias.context = applicationContext
```

---

## 9. Singleton con Hilt: la forma recomendada hoy

Escribir el doble chequeo a mano funciona, pero con [Hilt](04-hilt.md) dejas que el **contenedor** se encargue de crear una sola instancia. Ventaja enorme: en los tests puedes cambiarla por una falsa.

### Opción 1: anotar la clase

```kotlin
@Singleton
class CarritoRepository @Inject constructor() {
    private val _items = MutableStateFlow<List<Producto>>(emptyList())
    val items: StateFlow<List<Producto>> = _items.asStateFlow()

    fun agregar(p: Producto) = _items.update { it + p }
}
```

Todos los ViewModels que pidan `CarritoRepository` reciben **el mismo**, así que el carrito se ve igual en todas las pantallas.

### Opción 2: un módulo con `@Provides` (para clases que no son tuyas)

Room y Retrofit no son clases tuyas, no puedes ponerles `@Inject`. Se crean en un módulo:

```kotlin
@Module
@InstallIn(SingletonComponent::class)        // vive lo mismo que la app
object DatabaseModule {

    @Provides
    @Singleton                               // una sola instancia
    fun provideDatabase(@ApplicationContext context: Context): AppDatabase =
        Room.databaseBuilder(context, AppDatabase::class.java, "app.db").build()

    @Provides
    fun provideMascotaDao(db: AppDatabase): MascotaDao = db.mascotaDao()
}

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {

    @Provides
    @Singleton
    fun provideRetrofit(): Retrofit = Retrofit.Builder()
        .baseUrl("https://api.thedogapi.com/v1/")
        .addConverterFactory(GsonConverterFactory.create())
        .build()

    @Provides
    @Singleton
    fun provideDogApi(retrofit: Retrofit): DogApi = retrofit.create(DogApi::class.java)
}
```

Fíjate: **el módulo es un `object`** (Singleton de Kotlin) y **lo que provee es `@Singleton`** (Singleton de Hilt). Son dos cosas distintas que trabajan juntas.

> Si quitas `@Singleton` de `provideDatabase`, Hilt crea **una base de datos nueva cada vez** que alguien la pide. Es un error típico.

### Otros "tamaños" de Singleton en Hilt

| Anotación | Componente | Una instancia por... |
|---|---|---|
| `@Singleton` | `SingletonComponent` | App entera |
| `@ActivityRetainedScoped` | `ActivityRetainedComponent` | Activity (sobrevive al girar) |
| `@ViewModelScoped` | `ViewModelComponent` | ViewModel |
| `@ActivityScoped` | `ActivityComponent` | Activity |

Usa el más pequeño que te sirva: no todo tiene que vivir para siempre.

---

## 10. Cuidado con el estado dentro de un Singleton

Un Singleton se comparte entre **pantallas y hilos**. Si tiene datos que cambian, protégelos:

```kotlin
// ❌ Una lista normal: dos corrutinas a la vez pueden romperla
object Contador {
    var visitas = 0
    fun sumar() { visitas++ }    // visitas++ no es atómico
}

// ✅ Opciones seguras
object ContadorSeguro {
    private val visitas = AtomicInteger(0)
    fun sumar() = visitas.incrementAndGet()
}

@Singleton
class SesionRepository @Inject constructor() {
    private val _usuario = MutableStateFlow<Usuario?>(null)   // update {} es seguro entre hilos
    val usuario = _usuario.asStateFlow()
    fun iniciar(u: Usuario) = _usuario.update { u }
}

// Para bloques más grandes en corrutinas: Mutex
private val mutex = Mutex()
suspend fun transferir() = mutex.withLock { /* ... */ }
```

Y recuerda: **cuando Android mata el proceso** (la app lleva rato en segundo plano), el Singleton desaparece y al volver se crea de nuevo **vacío**. Lo que no quieras perder guárdalo en [Room](05-room.md) o [DataStore](06-datastore.md).

---

## 11. ¿Cuándo SÍ y cuándo NO?

**Sí:**

- Base de datos (Room), cliente HTTP (Retrofit, OkHttp), DataStore.
- Repositorios que comparten datos entre pantallas.
- Constantes y utilidades sin estado (`object Formatos { fun precio(...) }`).
- Estados únicos de un `sealed` (`data object Cargando`).

**No:**

- Para pasar datos de una pantalla a otra "porque es fácil": usa argumentos de [navegación](07-navegacion.md) o un ViewModel compartido.
- Guardando `Context` de Activity, `View`s o composables: fuga de memoria.
- Si necesitas probarlo con datos falsos: un `object` llamado directamente (`RetrofitClient.api`) **no se puede reemplazar** en un test. Con Hilt e interfaces, sí.

---

## Resumen en una tabla

| Quiero | Uso |
|---|---|
| Un Singleton simple, sin parámetros | `object Nombre { }` |
| Algo "estático" en una clase, una fábrica | `companion object { }` |
| Crear algo caro solo al usarlo | `val x by lazy { }` |
| Singleton que necesita `Context` (a mano) | `@Volatile` + `synchronized` + `applicationContext` |
| Singleton en una app con Hilt | `@Singleton class X @Inject constructor()` |
| Singleton de una librería (Room, Retrofit) | `@Provides @Singleton` en un `@Module @InstallIn(SingletonComponent::class)` |
| Estado único en un `sealed` | `data object Cargando : UiState` |

---

## Errores comunes

- **Olvidar `open`** y no poder heredar: en Kotlin las clases son `final` por defecto.
- **Guardar el `Context` de la Activity** en un `object`: fuga de memoria. Usa `applicationContext` o `@ApplicationContext`.
- **Quitar `@Singleton`** de un `@Provides` de Room o Retrofit: se crean muchas instancias.
- **Doble chequeo sin `@Volatile`**: en raras ocasiones dos hilos crean dos instancias.
- **Estado mutable sin proteger** (`var lista = mutableListOf()` en un `object` usado por varias corrutinas): usa `StateFlow.update`, `Atomic*` o `Mutex`.
- **Pensar que el Singleton es para siempre**: muere con el proceso. Persiste en Room o DataStore.
- **Llamar al `object` directamente desde el ViewModel** (`RetrofitClient.api`): no lo puedes cambiar en los tests. Inyéctalo.

---

## Ejercicios

1. **Herencia.** Crea `open class Vehiculo` con `open fun ruedas()` y dos hijas, `Moto` y `Carro`. Recórrelas en una lista.
2. **`object`.** Haz `object Logger` con una lista de mensajes y una función `log(msg)`. Llámalo desde dos pantallas y comprueba que ven la misma lista.
3. **Fábrica.** Convierte `Pedido` en una clase con constructor privado y un `companion object` que lleve la cuenta de los pedidos creados.
4. **Room a mano.** Escribe el `AppDatabase.obtener(context)` del punto 8 y pon un `println` dentro del `synchronized` para ver que solo se crea una vez.
5. **Con Hilt.** Pasa ese mismo `AppDatabase` a un `DatabaseModule` con `@Provides @Singleton`. Quita `@Singleton` y cuenta cuántas veces se imprime el `println`.
6. **Carrito compartido.** Crea `CarritoRepository` con `@Singleton` y `StateFlow`. Muéstralo en dos pantallas distintas y verifica que agregar en una se ve en la otra.

---

## Fuentes

- [Clases en Kotlin](https://kotlinlang.org/docs/classes.html) y [herencia](https://kotlinlang.org/docs/inheritance.html)
- [Interfaces](https://kotlinlang.org/docs/interfaces.html) y [modificadores de visibilidad](https://kotlinlang.org/docs/visibility-modifiers.html)
- [Declaraciones `object` y `companion object`](https://kotlinlang.org/docs/object-declarations.html)
- [Propiedades delegadas: `lazy`](https://kotlinlang.org/docs/delegated-properties.html#lazy-properties)
- [Room: crear la base de datos](https://developer.android.com/training/data-storage/room)
- [Hilt: componentes y scopes](https://developer.android.com/training/dependency-injection/hilt-android#component-scopes)
- [Evitar fugas de memoria con `Context`](https://developer.android.com/topic/performance/memory)
