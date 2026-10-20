# Room desde cero: de tu primera tabla a MVVM

> Curso por niveles, del más básico al avanzado. Cada nivel tiene teoría corta, ejemplos con **tu app de cocina** (`Plato`, `StatusPedido`, `CocinaViewModel`) y ejercicios al final.
> Todo está revisado contra la **documentación oficial de Android** el 18 de octubre de 2026, que ya usa **Room 3**.

| Librería | Versión | Estado |
|---|---|---|
| Room 3 (`androidx.room3`) | 3.0.3 | Estable (9 sep 2026) |
| SQLite (`androidx.sqlite`) | 2.7.1 | Estable (9 sep 2026) |
| KSP / Hilt | las de [04-hilt.md](04-hilt.md) | |

**Índice**

- Nivel 0. Qué es Room, dónde se guardan los datos
- Nivel 1. Instalar Room (plugins en raíz y en app), tu primera tabla, el Singleton con `also` y varias tablas
- Nivel 2. Leer, insertar, actualizar y borrar (CRUD)
- Nivel 3. Diseñar bien una tabla (ids, índices, enums, convertidores)
- Nivel 4. Relaciones entre tablas (pedido con sus platos)
- Nivel 5. Transacciones
- Nivel 6. SQL a mano: scripts, datos iniciales, triggers y consultas dinámicas
- Nivel 7. Migraciones: cambiar tablas sin perder datos
- Nivel 8. Todo junto con MVVM + Hilt
- Nivel 9. Bonus: caché de la API de Pokémon
- Nivel 10. Excepciones: qué puede fallar y cómo controlarlo

---

# Nivel 0. Qué es Room y dónde se guardan los datos

## 0.1 La idea

Tu app ya guarda cosas de dos formas:

| Herramienta | Para qué | Ejemplo en tu app |
|---|---|---|
| `remember` / ViewModel | Datos **en memoria**: se pierden al cerrar la app | La lista de platos de `CocinaUiState` |
| DataStore | **Pocas** preferencias sueltas (clave → valor) | El modo oscuro (`"mode"`) |
| **Room** | **Muchos** datos con estructura, que buscas, filtras y relacionas | Platos del menú, pedidos, historial |

Hoy, si cierras la app, tus pedidos desaparecen porque viven en `CocinaUiState`. Con Room quedan guardados en el teléfono.

Room es una capa encima de **SQLite**, la base de datos que trae Android. SQLite guarda datos en **tablas**, como una hoja de Excel:

```
Tabla: plato
┌────┬───────────────────┬─────────┬────────────┐
│ id │ nombre            │ precio  │ estado     │   ← columnas
├────┼───────────────────┼─────────┼────────────┤
│ 1  │ Colada de plátano │ 12000.0 │ CREADO     │   ← una fila = un plato
│ 2  │ Frijoles paisas   │ 15000.0 │ PREPARANDO │
└────┴───────────────────┴─────────┴────────────┘
```

Con SQLite "a pelo" escribirías SQL en texto y convertirías cada fila a mano. Room hace tres cosas por ti:

1. Convierte tus `data class` en tablas.
2. **Revisa tu SQL al compilar**: si escribes mal el nombre de una tabla, el build falla y te dice dónde.
3. Te da `Flow`: cuando la tabla cambia, la pantalla se entera sola.

## 0.2 Las 3 piezas

```
@Entity    →  una tabla              (PlatoEntity)
@Dao       →  las consultas           (PlatoDao: leer, guardar, borrar)
@Database  →  junta tablas y DAOs     (AppDatabase)
```

## 0.3 ¿Dónde se guarda físicamente?

En la memoria **privada** de tu app, dentro del teléfono:

```
/data/data/com.example.tatisnelaexcercise/databases/
├── tatis.db        ← tu base de datos (el nombre lo eliges tú)
├── tatis.db-wal    ← cambios recientes que SQLite todavía no pasó al .db
└── tatis.db-shm    ← índice auxiliar del -wal
```

- Ninguna otra app ni el usuario pueden ver esa carpeta (sin root).
- Se **borra al desinstalar** la app o con **Ajustes → Apps → Borrar datos**.
- Si copias el archivo a mano, copia los tres: los últimos cambios pueden estar todavía en el `-wal`.
- Para verla desde Android Studio:
  - **App Inspection → Database Inspector** (con la app corriendo): ves las tablas y puedes ejecutar SQL en vivo. Es lo que más vas a usar.
  - **Device Explorer** → `data/data/com.example.tatisnelaexcercise/databases/`: ves los archivos y puedes descargarlos.

También existe la base de datos **en memoria** (`Room.inMemoryDatabaseBuilder`): no crea archivo y se borra al cerrar la app. Sirve para pruebas automáticas.

## 0.4 Room 3 vs Room 2 (para no confundirte con tutoriales)

Casi todo lo que encuentres en internet es de **Room 2**. Desde julio de 2026 la guía oficial es de **Room 3**. Lo que cambia:

| Room 2 (tutoriales viejos) | Room 3 (lo actual) |
|---|---|
| `import androidx.room.Room` | `import androidx.room3.Room` |
| `androidx.room:room-runtime` | `androidx.room3:room3-runtime` |
| `kapt` o `ksp` | Solo `ksp` |
| Funciones normales permitidas | Todo es `suspend` o `Flow` |
| No hace falta driver | `.setDriver(AndroidSQLiteDriver())` obligatorio |
| `@TypeConverter` / `@TypeConverters` | `@ColumnTypeConverter` / `@ColumnTypeConverters` |
| `db.execSQL(...)` en migraciones | `connection.executeSQL(...)` (y la función es `suspend`) |
| `withTransaction { }` | `withWriteTransaction { }` / `withReadTransaction { }` |

`@Entity`, `@Dao`, `@Query`, `@Insert`, `@Upsert`, `@Relation`… se escriben igual.

### Ejercicios nivel 0

1. Para cada dato, ¿`remember`, DataStore o Room? (a) el texto que el usuario está escribiendo en un buscador, (b) el idioma elegido, (c) el historial de 500 pedidos del mes, (d) si ya vio el tutorial de bienvenida.
2. Si el usuario pulsa "Borrar datos" en los ajustes de Android, ¿qué pasa con la base de Room? ¿Y con DataStore?

---

# Nivel 1. Instalar Room y crear tu primera tabla

> **Antes:** Room necesita **KSP**. Tu proyecto todavía no lo tiene. Haz primero los pasos 1 a 4 de [04-hilt.md](04-hilt.md) (KSP + Hilt). Hilt lo usamos en el nivel 8; en los niveles 1 a 7 creamos la base de datos a mano para entender qué pasa.

## 1.1 Dependencias

### `gradle/libs.versions.toml`

```toml
[versions]
room = "3.0.3"
sqlite = "2.7.1"

[libraries]
androidx-room-runtime = { group = "androidx.room3", name = "room3-runtime", version.ref = "room" }
androidx-room-compiler = { group = "androidx.room3", name = "room3-compiler", version.ref = "room" }
androidx-sqlite-framework = { group = "androidx.sqlite", name = "sqlite-framework", version.ref = "sqlite" }

[plugins]
androidx-room = { id = "androidx.room3", version.ref = "room" }
```

### `build.gradle.kts` (raíz)

```kotlin
plugins {
    // ... los que ya tienes ...
    alias(libs.plugins.androidx.room) apply false
}
```

### `app/build.gradle.kts`

```kotlin
plugins {
    // ... los que ya tienes (incluido ksp) ...
    alias(libs.plugins.androidx.room)
}

android { ... }

room3 {
    schemaDirectory("$projectDir/schemas")
}

dependencies {
    // ... lo que ya tienes ...
    implementation(libs.androidx.room.runtime)
    ksp(libs.androidx.room.compiler)
    implementation(libs.androidx.sqlite.framework)
}
```

Qué es cada cosa:

- `room3-runtime`: las clases que usas (`RoomDatabase`, `Room`…).
- `room3-compiler` con **`ksp(...)`**: lee tus anotaciones y **genera el código**. Tú escribes la `interface` del DAO; KSP escribe la clase que la implementa.
- `sqlite-framework`: el **driver** `AndroidSQLiteDriver`, que usa el SQLite del sistema. Es el que pone la guía oficial para Android y el que lee el Database Inspector.
- Plugin `androidx.room3` + `schemaDirectory`: en cada build, Room guarda en `app/schemas/` un JSON con la forma de tus tablas. Lo necesitas para las migraciones automáticas (nivel 7). Esa carpeta se sube a Git.

### ¿Por qué el plugin va en **dos** archivos y las librerías en **uno**?

Tu proyecto tiene dos `build.gradle.kts`, y cada uno tiene un trabajo distinto:

```
TatisNelaExcercise/
├── settings.gradle.kts      ← de dónde se descargan plugins y librerías (google(), mavenCentral())
├── build.gradle.kts         ← RAÍZ: declara QUÉ plugins existen y en qué versión
├── gradle/libs.versions.toml← el catálogo: nombres y versiones, nada más
└── app/
    └── build.gradle.kts     ← MÓDULO app: APLICA los plugins y pone las librerías
```

**En la raíz, `apply false`:**

```kotlin
plugins {
    alias(libs.plugins.androidx.room) apply false
}
```

Significa: "Gradle, descarga el plugin de Room en esta versión y tenlo listo, pero **no lo uses aquí**". La raíz no es una app: no tiene código, no tiene `android { }`, no tiene base de datos. Si quitaras el `apply false`, Gradle intentaría aplicar Room al proyecto raíz y fallaría, porque Room necesita un módulo Android.

**En `app/`, sin `apply false`:**

```kotlin
plugins {
    alias(libs.plugins.androidx.room)
}
```

Significa: "aplica el plugin **a este módulo**". Ahora sí existe el bloque `room3 { }` y el plugin trabaja en cada build de la app (genera el JSON de `schemas/`). Aquí no pones versión: la toma de la raíz.

¿Para qué la separación? Para cuando el proyecto tiene **varios módulos** (por ejemplo `app/`, `core/database/`, `feature/pedidos/`). La raíz fija la versión **una sola vez** y cada módulo decide si lo usa. Así no puede pasar que un módulo use Room 3.0.3 y otro 3.0.1. En tu proyecto, con un solo módulo, parece repetido, pero es la forma estándar y Android Studio la crea así.

Es exactamente lo que ya tienes con tus otros plugins:

| Plugin | Raíz (`apply false`) | `app/` (aplicado) | ¿Por qué? |
|---|---|---|---|
| `android.application` | ✅ | ✅ | Convierte `app/` en una app Android |
| `kotlin.compose` | ✅ | ✅ | Compilador de Compose |
| `ksp` | ✅ | ✅ | Genera código a partir de anotaciones |
| `hilt` | ✅ | ✅ | Inyección de dependencias |
| `androidx.room` | ✅ | ✅ | Esquemas JSON y configuración de Room |

**¿Y las librerías (`implementation`, `ksp(...)`)?** Solo en `app/build.gradle.kts`, nunca en la raíz. Una librería es código que **tu app** usa (`RoomDatabase`, `@Entity`…), así que va en el módulo que tiene ese código.

| | Plugin | Librería |
|---|---|---|
| Qué es | Una herramienta que **cambia cómo se compila** (agrega tareas, configuración, bloques como `room3 { }`) | Código que **tu app usa** al ejecutarse |
| Dónde se declara | `[plugins]` del catálogo | `[libraries]` del catálogo |
| Raíz | `alias(...) apply false` | Nada |
| `app/` | `alias(...)` en `plugins { }` | `implementation(...)` / `ksp(...)` en `dependencies { }` |
| Ejemplo de Room | `androidx.room3` (plugin) | `room3-runtime`, `room3-compiler` |

> **El plugin de Room es opcional.** Room funciona sin él; el plugin solo sirve para exportar el esquema (lo necesitas para las migraciones automáticas del nivel 7). Si lo quitas, quita también el bloque `room3 { }` y pon `exportSchema = false` en `@Database`. El plugin de **KSP**, en cambio, es obligatorio.

**Sync Project with Gradle Files.**

## 1.2 La entidad (la tabla)

Paquete nuevo: `data/local/`.

`data/local/PlatoEntity.kt`

```kotlin
package com.example.tatisnelaexcercise.data.local

import androidx.room3.Entity
import androidx.room3.PrimaryKey

@Entity(tableName = "plato")
data class PlatoEntity(
    @PrimaryKey val id: Int,
    val nombre: String,
    val descripcion: String,
    val precio: Double
)
```

- `@Entity`: "esta clase es una tabla". Cada propiedad es una columna.
- `tableName = "plato"`: el nombre de la tabla. Sin él usaría `PlatoEntity`.
- `@PrimaryKey`: la columna que identifica cada fila. No puede haber dos filas con el mismo `id`.
- Solo `val`. Igual que en tu estado de UI: datos inmutables, y para cambiar algo, `copy()`.

> **¿Por qué `PlatoEntity` y no reutilizar tu `Plato`?** `Plato` tiene cosas que no tiene sentido guardar (`cocinando`, el progreso de la animación) y funciones de la UI. La entidad es la forma de la **tabla**; `Plato` es la forma que usa la **pantalla**. Las conectas con un *mapper* (nivel 8). Es la misma idea de DTO vs modelo de [01-estructura-mvvm.md](01-estructura-mvvm.md).

## 1.3 El DAO (las consultas)

`data/local/PlatoDao.kt`

```kotlin
package com.example.tatisnelaexcercise.data.local

import androidx.room3.Dao
import androidx.room3.Insert
import androidx.room3.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface PlatoDao {

    @Insert
    suspend fun insertar(plato: PlatoEntity)

    @Query("SELECT * FROM plato")
    fun observarTodos(): Flow<List<PlatoEntity>>
}
```

- `@Dao`: "aquí están las consultas". Es una `interface`; KSP la implementa.
- `@Insert`: Room escribe el `INSERT INTO plato ...` por ti.
- `@Query("...")`: tú escribes el SQL. `SELECT * FROM plato` = "dame todas las columnas de todas las filas".
- `suspend`: guardar tarda (es disco), así que se hace en una corrutina, como tus llamadas a Retrofit.
- `Flow<List<...>>` (sin `suspend`): Room vuelve a ejecutar la consulta **cada vez que la tabla cambia** y emite la lista nueva.

## 1.4 La base de datos

`data/local/AppDatabase.kt`

```kotlin
package com.example.tatisnelaexcercise.data.local

import android.content.Context
import androidx.room3.Database
import androidx.room3.Room
import androidx.room3.RoomDatabase
import androidx.sqlite.driver.AndroidSQLiteDriver
import kotlinx.coroutines.Dispatchers

@Database(entities = [PlatoEntity::class], version = 1)
abstract class AppDatabase : RoomDatabase() {

    abstract fun platoDao(): PlatoDao

    // Solo para los niveles 1–7. En el nivel 8 esto lo hace Hilt.
    companion object {
        @Volatile private var instancia: AppDatabase? = null

        fun get(context: Context): AppDatabase =
            instancia ?: synchronized(this) {
                instancia ?: Room.databaseBuilder<AppDatabase>(context.applicationContext, "tatis.db")
                    .setDriver(AndroidSQLiteDriver())
                    .setQueryCoroutineContext(Dispatchers.IO)
                    .build()
                    .also { instancia = it }
            }
    }
}
```

Línea por línea:

- `entities = [PlatoEntity::class]`: las tablas de esta base de datos.
- `version = 1`: la versión de la **estructura**. Se sube cuando cambias una tabla (nivel 7).
- `abstract fun platoDao()`: Room te entrega el DAO desde aquí.
- `"tatis.db"`: el nombre del archivo del nivel 0.3.
- `setDriver(AndroidSQLiteDriver())`: obligatorio en Room 3.
- `setQueryCoroutineContext(Dispatchers.IO)`: todas las consultas corren en el hilo de IO. Por eso nunca necesitas `withContext(Dispatchers.IO)` con Room.
- El `companion object` garantiza **una sola instancia** (la misma regla que con DataStore). Abrir dos veces el mismo archivo da errores raros.

### El `companion object` línea por línea (y por qué `also`)

Este bloque es el patrón **Singleton**: pase lo que pase, en toda la app existe **un solo** `AppDatabase`. Crear la base de datos es caro, y dos instancias abiertas sobre el mismo `tatis.db` pueden pisarse los cambios.

```kotlin
companion object {
    @Volatile private var instancia: AppDatabase? = null          // 1

    fun get(context: Context): AppDatabase =
        instancia ?: synchronized(this) {                          // 2 y 3
            instancia ?: Room.databaseBuilder<AppDatabase>(        // 4
                context.applicationContext, "tatis.db"
            )
                .setDriver(AndroidSQLiteDriver())
                .setQueryCoroutineContext(Dispatchers.IO)
                .build()
                .also { instancia = it }                           // 5
        }
}
```

1. **`companion object`**: lo que va aquí pertenece a la **clase**, no a un objeto. Por eso llamas `AppDatabase.get(context)` sin crear un `AppDatabase` antes (como un `static` de Java). `instancia` empieza en `null`: todavía no hay base de datos.
2. **`instancia ?: ...`** (operador Elvis): "si `instancia` ya existe, devuélvela; si es `null`, haz lo de la derecha". La segunda vez que llamas a `get()`, la función termina aquí, sin crear nada.
3. **`synchronized(this) { }`**: si dos hilos llaman a `get()` exactamente a la vez y los dos ven `null`, sin esto **los dos** crearían una base de datos. `synchronized` deja pasar a uno solo; el otro espera en la puerta.
4. **`instancia ?:` otra vez, dentro**: el hilo que esperaba en la puerta entra cuando el primero ya terminó. Vuelve a preguntar: "¿ya existe?". Ahora sí existe, así que la devuelve y no crea otra. A esto se le llama *double-checked locking* (comprobar dos veces).
5. **`.also { instancia = it }`**: aquí está la clave.
   - `build()` devuelve el `AppDatabase` recién creado.
   - Necesitamos hacer **dos** cosas con él: **guardarlo** en `instancia` (para que la próxima llamada lo encuentre) y **devolverlo** (porque `get()` tiene que retornar un `AppDatabase`).
   - `also { }` ejecuta el bloque con el objeto como `it` y **devuelve el mismo objeto**, sin cambiarlo. Por eso la expresión entera vale el `AppDatabase`, y de paso queda guardado.

Sin `also`, tendrías que escribirlo así, que hace exactamente lo mismo:

```kotlin
fun get(context: Context): AppDatabase {
    val existente = instancia
    if (existente != null) return existente

    synchronized(this) {
        val existente2 = instancia
        if (existente2 != null) return existente2

        val nueva = Room.databaseBuilder<AppDatabase>(context.applicationContext, "tatis.db")
            .setDriver(AndroidSQLiteDriver())
            .setQueryCoroutineContext(Dispatchers.IO)
            .build()
        instancia = nueva      // guardar
        return nueva           // devolver
    }
}
```

`also` junta "guardar" y "devolver" en una línea.

**`@Volatile`**: cada hilo puede guardar una copia de las variables en su propia caché. `@Volatile` obliga a leer `instancia` siempre de la memoria principal, para que un hilo vea **enseguida** el valor que escribió otro. Sin él, el paso 2 podría ver `null` aunque otro hilo ya la hubiera creado.

**`context.applicationContext`**: aunque te pasen el `Context` de una Activity, guardas el de la **app**. La base de datos vive toda la vida de la app; si guardaras la Activity, esta no se podría liberar de memoria al cerrarse (fuga de memoria).

#### `also`, `apply`, `let`, `run`: cuál es cuál

Son las *scope functions* de Kotlin. Las cuatro ejecutan un bloque con un objeto; cambian en **cómo lo llamas dentro** y **qué devuelven**:

| Función | Dentro del bloque | Devuelve | Úsala para |
|---|---|---|---|
| `also { }` | `it` | **el mismo objeto** | Hacer algo "además" (guardarlo, un `Log`) sin cambiar el resultado |
| `apply { }` | `this` | **el mismo objeto** | Configurar un objeto (`Paint().apply { color = ...; strokeWidth = ... }`) |
| `let { }` | `it` | **lo que retorne el bloque** | Transformar, o ejecutar solo si no es null (`x?.let { ... }`) |
| `run { }` | `this` | **lo que retorne el bloque** | Calcular algo usando las propiedades del objeto |

Con `let` en lugar de `also`, el código **no compilaría**: `{ instancia = it }` es una asignación, no devuelve un `AppDatabase`, y `let` devolvería eso (`Unit`).

> En el nivel 8 este `companion object` desaparece: Hilt con `@Singleton` hace lo mismo (una sola instancia, segura entre hilos) sin que escribas nada de esto. Pero entenderlo te sirve para saber qué está haciendo Hilt por ti.

> **¿Cuándo se crea el archivo?** No al llamar a `build()`, sino la **primera vez que haces una consulta**. Ahí Room crea `tatis.db` y las tablas.

## 1.5 Probarlo (temporal, solo para ver que funciona)

En cualquier pantalla, por ejemplo `Main`:

```kotlin
val context = LocalContext.current
val dao = remember { AppDatabase.get(context).platoDao() }
val platos by dao.observarTodos().collectAsStateWithLifecycle(initialValue = emptyList())
val scope = rememberCoroutineScope()

Column {
    Button(onClick = {
        scope.launch {
            dao.insertar(PlatoEntity(id = platos.size + 1, nombre = "Ajiaco", descripcion = "Con guascas", precio = 18000.0))
        }
    }) { Text("Agregar ajiaco") }

    platos.forEach { Text("${it.id}. ${it.nombre} - $${it.precio}") }
}
```

1. Pulsa el botón 3 veces: aparecen 3 ajiacos. **No llamaste a nada para refrescar**: el `Flow` emitió solo.
2. Cierra la app del todo y ábrela: **siguen ahí**.
3. Abre **Database Inspector**: ves la tabla `plato` con tus filas.

> Esto es solo para probar. La UI hablando directo con el DAO rompe MVVM; en el nivel 8 lo movemos a repositorio + ViewModel.

## 1.6 Varias tablas en la misma base de datos

Una app real no tiene una tabla, tiene varias. Regla general: **una base de datos para toda la app, con muchas tablas**, y **un DAO por tabla** (o por tema).

### Paso 1: una entidad por tabla

```kotlin
@Entity(tableName = "plato")
data class PlatoEntity(
    @PrimaryKey val id: Int,
    val nombre: String,
    val descripcion: String,
    val precio: Double
)

@Entity(tableName = "domiciliario")
data class DomiciliarioEntity(
    @PrimaryKey val id: Int,
    val nombre: String,
    val telefono: String,
    val disponible: Boolean = true
)

@Entity(tableName = "cliente")
data class ClienteEntity(
    @PrimaryKey val id: Int,
    val nombre: String,
    val direccion: String
)
```

### Paso 2: un DAO por tabla

```kotlin
@Dao
interface PlatoDao {
    @Insert suspend fun insertar(plato: PlatoEntity)
    @Query("SELECT * FROM plato") fun observarTodos(): Flow<List<PlatoEntity>>
}

@Dao
interface DomiciliarioDao {
    @Insert suspend fun insertar(domiciliario: DomiciliarioEntity)
    @Query("SELECT * FROM domiciliario WHERE disponible = 1") fun observarDisponibles(): Flow<List<DomiciliarioEntity>>
}

@Dao
interface ClienteDao {
    @Insert suspend fun insertar(cliente: ClienteEntity)
    @Query("SELECT * FROM cliente WHERE nombre LIKE '%' || :texto || '%'") fun buscar(texto: String): Flow<List<ClienteEntity>>
}
```

(En SQLite, `Boolean` se guarda como `1`/`0`; por eso `disponible = 1`.)

### Paso 3: registrarlas en la base de datos

```kotlin
@Database(
    entities = [
        PlatoEntity::class,
        DomiciliarioEntity::class,
        ClienteEntity::class
    ],
    version = 1
)
abstract class AppDatabase : RoomDatabase() {

    abstract fun platoDao(): PlatoDao
    abstract fun domiciliarioDao(): DomiciliarioDao
    abstract fun clienteDao(): ClienteDao

    companion object { /* el mismo get() de arriba, sin cambios */ }
}
```

Dos lugares, siempre los dos:

1. La entidad en **`entities = [...]`** → Room crea la tabla.
2. Una **`abstract fun xxxDao()`** por DAO → Room te lo entrega.

Si olvidas el 1, al compilar Room te dice que la tabla del `@Query` no existe. Si olvidas el 2, el DAO existe pero no tienes cómo pedirlo.

> Si ya tenías la app instalada con solo `plato`, agregar tablas es **cambiar la estructura**: sube `version` (nivel 7) o desinstala la app mientras practicas.

### Paso 4: cómo se llaman desde el código

```kotlin
val db = AppDatabase.get(context)     // siempre la MISMA instancia

val platoDao = db.platoDao()
val domiciliarioDao = db.domiciliarioDao()
val clienteDao = db.clienteDao()

scope.launch {
    platoDao.insertar(PlatoEntity(1, "Ajiaco", "Con guascas", 18000.0))
    domiciliarioDao.insertar(DomiciliarioEntity(1, "Carlos", "3001234567"))
    clienteDao.insertar(ClienteEntity(1, "Tatiana", "Calle 10 # 5-20"))
}
```

Todas las tablas viven en **el mismo archivo** `tatis.db`. En Database Inspector las ves juntas. Además de las tuyas, verás unas que crea el sistema: no las toques.

| Tabla | Quién la crea | Para qué |
|---|---|---|
| `room_master_table` | Room | Guarda un "código" de tu esquema para detectar si cambiaste las entidades sin subir `version` |
| `android_metadata` | Android | El idioma de la base de datos |
| `sqlite_sequence` | SQLite | El último número usado por cada `autoGenerate` |

### Paso 5: consultas que mezclan tablas

Un DAO puede consultar **cualquier** tabla de la base, no solo "la suya". Por ejemplo, contar todo de una vez:

```kotlin
data class Resumen(val platos: Int, val domiciliarios: Int, val clientes: Int)

@Dao
interface ResumenDao {
    @Query("""
        SELECT
            (SELECT COUNT(*) FROM plato)        AS platos,
            (SELECT COUNT(*) FROM domiciliario) AS domiciliarios,
            (SELECT COUNT(*) FROM cliente)      AS clientes
    """)
    fun observarResumen(): Flow<Resumen>
}
```

- `AS platos`: el nombre de la columna en el resultado; debe coincidir con la propiedad de `Resumen`.
- El `Flow` se actualiza cuando cambia **cualquiera** de las tres tablas: Room sabe qué tablas lee cada consulta.
- Para unir filas de dos tablas (un pedido con su cliente, por ejemplo) se usan relaciones o `JOIN`: es el **nivel 4**.

### Convenciones de nombres (para no perderte)

| Qué | Convención | Ejemplo |
|---|---|---|
| Nombre de tabla (`tableName`) | singular, minúsculas, `_` entre palabras | `plato`, `item_pedido` |
| Columnas (`@ColumnInfo`) | minúsculas con `_` | `creado_en`, `pedido_id` |
| Clase de entidad | `NombreEntity` | `PlatoEntity`, `ItemPedidoEntity` |
| DAO | `NombreDao` | `PlatoDao`, `PedidoDao` |
| Función del DAO en la base | `nombreDao()` | `platoDao()`, `pedidoDao()` |
| Base de datos | Una, `AppDatabase` | `AppDatabase` con archivo `tatis.db` |

### ¿Un DAO por tabla, o uno grande?

- **Uno por tabla** (lo de arriba): lo normal. Cada repositorio pide solo los DAO que necesita.
- **Uno por tema**: cuando varias tablas siempre van juntas. Por ejemplo `PedidoDao` maneja `pedido` **e** `item_pedido` (nivel 4), porque nunca guardas un ítem sin su pedido.
- **Nunca uno solo para todo**: termina con 100 funciones y nadie lo entiende.

¿Y **varias bases de datos** (`tatis.db`, `otra.db`)? Casi nunca. Las tablas de dos bases distintas no se pueden unir con `JOIN` ni meter en la misma transacción. Una sola base con muchas tablas es lo correcto.

> **Con Hilt (nivel 8)** no cambia nada de esto: el módulo da `AppDatabase` como `@Singleton` y un `@Provides` por cada DAO (`providePlatoDao`, `provideDomiciliarioDao`…). Cada repositorio pide en su constructor los DAO que usa.

### Ejercicios nivel 1

1. En Database Inspector, ejecuta `SELECT nombre, precio FROM plato WHERE precio > 15000`. ¿Qué devuelve?
2. Pulsa el botón, cierra la app, y pulsa otra vez. ¿Se cierra la app? Lee el error en Logcat. (Pista: `platos.size + 1` y la clave primaria. Lo arreglamos en el nivel 3.)
3. Cambia `"tatis.db"` por `"otra.db"` y ejecuta. ¿Dónde quedaron tus datos?
4. Agrega la tabla `domiciliario` del punto 1.6 con su DAO. Inserta 2 domiciliarios y comprueba en Database Inspector que `plato` y `domiciliario` están en el mismo archivo.
5. En el `companion object`, cambia `.also { instancia = it }` por `.let { instancia = it }`. ¿Qué error da al compilar? Explica por qué con la tabla de *scope functions*.
6. Quita `apply false` del plugin de Room en el `build.gradle.kts` de la raíz y sincroniza. ¿Qué error sale? Vuelve a ponerlo.

---

# Nivel 2. CRUD: leer, insertar, actualizar y borrar

CRUD = **C**reate, **R**ead, **U**pdate, **D**elete. Ampliamos el DAO:

```kotlin
@Dao
interface PlatoDao {

    // ───── CREATE ─────
    @Insert
    suspend fun insertar(plato: PlatoEntity): Long            // devuelve el rowId de la fila nueva

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertarOReemplazar(vararg platos: PlatoEntity)

    // ───── UPDATE ─────
    @Update
    suspend fun actualizar(plato: PlatoEntity): Int           // cuántas filas cambió

    // ───── CREATE o UPDATE ─────
    @Upsert
    suspend fun guardar(platos: List<PlatoEntity>)

    // ───── DELETE ─────
    @Delete
    suspend fun borrar(plato: PlatoEntity): Int

    @Query("DELETE FROM plato")
    suspend fun borrarTodos()

    // ───── READ (observando) ─────
    @Query("SELECT * FROM plato ORDER BY nombre")
    fun observarTodos(): Flow<List<PlatoEntity>>

    @Query("SELECT * FROM plato WHERE id = :id")
    fun observarPorId(id: Int): Flow<PlatoEntity?>

    // ───── READ (una sola vez) ─────
    @Query("SELECT * FROM plato WHERE id = :id")
    suspend fun buscarPorId(id: Int): PlatoEntity?

    @Query("SELECT * FROM plato WHERE precio BETWEEN :min AND :max")
    suspend fun entrePrecios(min: Double, max: Double): List<PlatoEntity>

    @Query("SELECT * FROM plato WHERE nombre LIKE '%' || :texto || '%'")
    fun buscar(texto: String): Flow<List<PlatoEntity>>

    @Query("SELECT * FROM plato WHERE id IN (:ids)")
    suspend fun porIds(ids: List<Int>): List<PlatoEntity>

    @Query("SELECT COUNT(*) FROM plato")
    fun observarCantidad(): Flow<Int>

    @Query("SELECT AVG(precio) FROM plato")
    suspend fun precioPromedio(): Double?
}
```

(Imports: `androidx.room3.Insert`, `Update`, `Upsert`, `Delete`, `Query`, `OnConflictStrategy`.)

## 2.1 Insertar, actualizar o ambos

| Anotación | Si el `id` **no** existe | Si el `id` **ya** existe |
|---|---|---|
| `@Insert` | Inserta | **Error** (`SQLiteConstraintException`) |
| `@Insert(onConflict = REPLACE)` | Inserta | **Borra** la fila vieja e inserta la nueva |
| `@Update` | No hace nada | Actualiza |
| `@Upsert` | Inserta | Actualiza |

`@Upsert` suele ser lo que quieres. `REPLACE` parece igual, pero **borra y vuelve a crear** la fila: si otra tabla apunta a ella con `CASCADE` (nivel 4), también borra los hijos. Cuidado.

`@Update` y `@Delete` buscan la fila **por la clave primaria**. Para borrar basta con un objeto que tenga el `id` correcto.

## 2.2 Parámetros en las consultas

- `:id` en el SQL = el parámetro `id` de la función. Room lo pasa de forma segura (no hay inyección SQL).
- `IN (:ids)` con una `List`: Room la expande sola a `IN (1, 2, 3)`.
- `LIKE '%' || :texto || '%'`: "contiene". `||` es "concatenar" en SQL.
- Si escribes `:nombre` y la función no tiene parámetro `nombre`, **no compila**.

## 2.3 `Flow` o `suspend`: cuándo cada uno

| Usa `Flow` (sin `suspend`) | Usa `suspend` |
|---|---|
| Lo que se **muestra** en pantalla y debe actualizarse solo | Escrituras (insert, update, delete) |
| Listas, contadores, detalle de un elemento | Lecturas puntuales dentro de una lógica ("¿existe este plato?") |

Detalle importante: un `Flow` de Room **vuelve a emitir cuando cambia cualquier fila de la tabla**, aunque no sea una de tu resultado. Si `observarPorId(1)` emite cuando cambias el plato 2, añade `.distinctUntilChanged()` para ignorar valores repetidos:

```kotlin
dao.observarPorId(1).distinctUntilChanged()
```

## 2.4 Traer solo algunas columnas

No siempre necesitas toda la fila. Crea una `data class` con solo esas columnas (no es `@Entity`):

```kotlin
data class NombrePrecio(
    val nombre: String,
    val precio: Double
)

@Query("SELECT nombre, precio FROM plato")
suspend fun nombresYPrecios(): List<NombrePrecio>
```

Los nombres de las propiedades deben coincidir con las columnas del `SELECT`.

### Ejercicios nivel 2

1. Escribe `@Query` para: (a) los 3 platos más caros (`ORDER BY ... DESC LIMIT 3`), (b) cuántos platos cuestan menos de 15.000, (c) borrar un plato por `id` sin tener el objeto.
2. Tienes el plato 1 con precio 12.000. Haces `insertar(PlatoEntity(1, "Colada", "...", 13000.0))`. ¿Qué pasa? ¿Y con `guardar(listOf(...))`?
3. ¿Por qué `observarTodos()` no lleva `suspend` y `buscarPorId()` sí?

---

# Nivel 3. Diseñar bien una tabla

Ahora sí, la entidad completa de tu plato:

```kotlin
@Entity(
    tableName = "plato",
    indices = [Index(value = ["nombre"], unique = true)]
)
data class PlatoEntity(
    @PrimaryKey(autoGenerate = true) val id: Int = 0,
    val nombre: String,
    val descripcion: String,
    val precio: Double,
    @ColumnInfo(name = "tiempo_incremento") val incremento: Int,
    val estado: StatusPedido = StatusPedido.CREADO,
    val etiquetas: List<String> = emptyList(),
    @ColumnInfo(name = "creado_en") val creadoEn: Long = System.currentTimeMillis(),
    @Ignore val seleccionado: Boolean = false
)
```

## 3.1 `autoGenerate`: que SQLite invente el id

`@PrimaryKey(autoGenerate = true) val id: Int = 0`: al insertar con `id = 0`, SQLite asigna 1, 2, 3… Esto arregla el error del ejercicio 2 del nivel 1.

```kotlin
val nuevoId = dao.insertar(PlatoEntity(nombre = "Ajiaco", descripcion = "...", precio = 18000.0, incremento = 2))
// nuevoId = el id que asignó SQLite
```

¿Cuándo **no** usar `autoGenerate`? Cuando el id viene de fuera (por ejemplo el id de PokeAPI, nivel 9).

## 3.2 `@ColumnInfo`: otro nombre en la tabla

En Kotlin se llama `incremento`; en SQL, `tiempo_incremento`. En tus `@Query` usas **el nombre de la columna**: `SELECT * FROM plato ORDER BY tiempo_incremento`.

## 3.3 Índices y valores únicos

`indices = [Index(value = ["nombre"], unique = true)]`:

- **Índice**: SQLite busca por `nombre` mucho más rápido (como el índice de un libro). Ponlo en columnas por las que filtras u ordenas mucho.
- **`unique = true`**: no puede haber dos platos con el mismo nombre. Insertar un repetido lanza `SQLiteConstraintException`.

## 3.4 Enums: funcionan solos

`val estado: StatusPedido` se guarda como texto (`"CREADO"`, `"PREPARANDO"`). Room lo convierte solo; no necesitas nada. Puedes consultar:

```kotlin
@Query("SELECT * FROM plato WHERE estado = :estado")
fun porEstado(estado: StatusPedido): Flow<List<PlatoEntity>>
```

> Si algún día renombras `PREPARANDO` a `EN_COCINA`, las filas viejas tienen `"PREPARANDO"` y Room falla al leerlas. Renombrar un valor del enum requiere una migración (nivel 7).

## 3.5 Convertidores: tipos que SQLite no conoce

SQLite solo sabe guardar: números enteros, decimales, texto y bytes. `Int`, `Long`, `Double`, `String`, `Boolean` y enums los convierte Room solo. Para otro tipo (como `List<String>`) le enseñas cómo:

`data/local/Convertidores.kt`

```kotlin
package com.example.tatisnelaexcercise.data.local

import androidx.room3.ColumnTypeConverter

class Convertidores {

    @ColumnTypeConverter
    fun desdeLista(lista: List<String>): String = lista.joinToString(separator = "|")

    @ColumnTypeConverter
    fun aLista(texto: String): List<String> =
        if (texto.isEmpty()) emptyList() else texto.split("|")
}
```

Y lo registras en la base de datos:

```kotlin
@Database(entities = [PlatoEntity::class], version = 1)
@ColumnTypeConverters(Convertidores::class)
abstract class AppDatabase : RoomDatabase() { ... }
```

- Una función convierte **hacia** la tabla y otra **desde** la tabla.
- `["picante", "vegetariano"]` se guarda como `"picante|vegetariano"`.
- Si la lista es grande o la vas a filtrar ("platos con la etiqueta picante"), no la guardes así: haz otra tabla y una relación (nivel 4).

## 3.6 `@Ignore`: propiedades que no se guardan

`@Ignore val seleccionado: Boolean = false` existe en la clase pero no en la tabla. Si va en el constructor, **necesita valor por defecto**.

### Ejercicios nivel 3

1. Inserta dos platos con el mismo nombre. ¿Qué excepción sale? ¿Cómo la atraparías en el ViewModel?
2. Crea un convertidor para `Set<String>` en lugar de `List<String>`.
3. Escribe una consulta que traiga los platos `TERMINADO` ordenados del más reciente al más antiguo.

---

# Nivel 4. Relaciones entre tablas

Un **pedido** tiene **varios ítems** (1 a muchos). Ejemplo: el pedido de la mesa 3 tiene 2 colada y 1 frijoles.

```
pedido                          item_pedido
┌────┬────────┬────────┬───────┐   ┌────┬───────────┬──────────┬──────────┬──────────┐
│ id │ mesa   │ estado │ total │   │ id │ pedido_id │ plato_id │ cantidad │ precio_u │
├────┼────────┼────────┼───────┤   ├────┼───────────┼──────────┼──────────┼──────────┤
│ 1  │ Mesa 3 │ CREADO │ 39000 │◄──┤ 1  │ 1         │ 1        │ 2        │ 12000    │
└────┴────────┴────────┴───────┘   │ 2  │ 1         │ 2        │ 1        │ 15000    │
                                   └────┴───────────┴──────────┴──────────┴──────────┘
```

`pedido_id` es una **clave foránea**: apunta al `id` de otra tabla.

## 4.1 Las entidades

```kotlin
@Entity(tableName = "pedido")
data class PedidoEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val mesa: String,
    val estado: StatusPedido = StatusPedido.CREADO,
    val total: Double = 0.0,
    @ColumnInfo(name = "creado_en") val creadoEn: Long = System.currentTimeMillis()
)

@Entity(
    tableName = "item_pedido",
    foreignKeys = [
        ForeignKey(
            entity = PedidoEntity::class,
            parentColumns = ["id"],
            childColumns = ["pedido_id"],
            onDelete = ForeignKey.CASCADE
        ),
        ForeignKey(
            entity = PlatoEntity::class,
            parentColumns = ["id"],
            childColumns = ["plato_id"],
            onDelete = ForeignKey.RESTRICT
        )
    ],
    indices = [Index("pedido_id"), Index("plato_id")]
)
data class ItemPedidoEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    @ColumnInfo(name = "pedido_id") val pedidoId: Long,
    @ColumnInfo(name = "plato_id") val platoId: Int,
    val cantidad: Int,
    @ColumnInfo(name = "precio_u") val precioUnitario: Double
)
```

- `ForeignKey(...)`: SQLite **no deja** guardar un ítem con un `pedido_id` que no existe.
- `onDelete = CASCADE`: si borras el pedido, se borran sus ítems.
- `onDelete = RESTRICT`: no te deja borrar un plato que está en algún pedido.
- `indices`: Room recomienda indexar cada clave foránea (si no, te avisa al compilar).
- `precioUnitario` se copia en el ítem a propósito: si mañana sube el precio del plato, los pedidos viejos conservan lo que se cobró.

Recuerda añadirlas a la base de datos: `entities = [PlatoEntity::class, PedidoEntity::class, ItemPedidoEntity::class]`.

## 4.2 Leer un pedido con sus ítems: `@Embedded` + `@Relation`

Una `data class` intermedia (no es `@Entity`):

```kotlin
data class PedidoConItems(
    @Embedded val pedido: PedidoEntity,
    @Relation(
        parentColumns = ["id"],
        entityColumns = ["pedido_id"]
    )
    val items: List<ItemPedidoEntity>
)
```

- `@Embedded`: las columnas de `PedidoEntity` van "aplanadas" aquí.
- `@Relation`: "trae los `ItemPedidoEntity` cuyo `pedido_id` sea igual al `id` de este pedido".
- En Room 3 son **listas** (`parentColumns = [...]`, `entityColumns = [...]`). En tutoriales de Room 2 verás `parentColumn = "id"` en singular.

En el DAO:

```kotlin
@Dao
interface PedidoDao {

    @Insert
    suspend fun insertarPedido(pedido: PedidoEntity): Long

    @Insert
    suspend fun insertarItems(items: List<ItemPedidoEntity>)

    @Transaction
    @Query("SELECT * FROM pedido ORDER BY creado_en DESC")
    fun observarPedidosConItems(): Flow<List<PedidoConItems>>

    @Transaction
    @Query("SELECT * FROM pedido WHERE id = :id")
    fun observarPedido(id: Long): Flow<PedidoConItems?>

    @Query("UPDATE pedido SET estado = :estado WHERE id = :id")
    suspend fun cambiarEstado(id: Long, estado: StatusPedido)

    @Query("DELETE FROM pedido WHERE id = :id")
    suspend fun borrar(id: Long)
}
```

`@Transaction` es **obligatorio** aquí: Room hace dos consultas (pedidos, luego ítems) y la transacción garantiza que nadie cambie nada entre una y otra.

## 4.3 Alternativa: `JOIN` que devuelve un `Map`

```kotlin
@Query("""
    SELECT * FROM pedido
    JOIN item_pedido ON pedido.id = item_pedido.pedido_id
""")
suspend fun pedidosConItemsMap(): Map<PedidoEntity, List<ItemPedidoEntity>>
```

Ojo: un `JOIN` normal deja fuera los pedidos **sin** ítems. La documentación recomienda este estilo si no tienes un motivo para la clase intermedia. `@Relation` es más fácil de leer cuando empiezas.

### Ejercicios nivel 4

1. Borra un pedido en Database Inspector (`DELETE FROM pedido WHERE id = 1`). ¿Qué pasó con sus ítems?
2. Intenta borrar un plato que está en un pedido. ¿Qué error sale y por qué?
3. Crea `data class ItemConPlato(@Embedded val item: ItemPedidoEntity, @Relation(...) val plato: PlatoEntity)` para mostrar el **nombre** del plato en cada ítem. (Pista: aquí el padre es el ítem: `parentColumns = ["plato_id"]`, `entityColumns = ["id"]`.)

---

# Nivel 5. Transacciones

Crear un pedido son **dos escrituras**: el pedido y sus ítems. Si la app muere entre una y otra, te queda un pedido vacío. Una **transacción** es "todo o nada": o se hacen las dos, o ninguna.

```kotlin
suspend fun crearPedido(db: AppDatabase, mesa: String, items: List<Pair<PlatoEntity, Int>>): Long =
    db.withWriteTransaction {
        val pedidoId = db.pedidoDao().insertarPedido(PedidoEntity(mesa = mesa))
        db.pedidoDao().insertarItems(
            items.map { (plato, cantidad) ->
                ItemPedidoEntity(
                    pedidoId = pedidoId,
                    platoId = plato.id,
                    cantidad = cantidad,
                    precioUnitario = plato.precio
                )
            }
        )
        pedidoId
    }
```

- `withWriteTransaction { }`: para escribir. Si algo lanza una excepción dentro, **se deshace todo**.
- `withReadTransaction { }`: para varias lecturas que deben ver los mismos datos.
- Es una función de extensión de `RoomDatabase`. Si Android Studio no la encuentra, Alt+Enter para importarla del paquete `androidx.room3`.
- Los `Flow` que observan esas tablas emiten **una sola vez** al terminar la transacción, no una por cada escritura.

### Ejercicios nivel 5

1. Dentro de `withWriteTransaction`, después de insertar el pedido, lanza `throw IllegalStateException("prueba")`. Atrápala fuera. ¿Quedó el pedido en Database Inspector?
2. ¿Qué pasa si `items` está vacía? Añade una validación antes de abrir la transacción.

---

# Nivel 6. SQL a mano: scripts, datos iniciales, triggers y consultas dinámicas

Room cubre el 90 % de los casos. Para el resto, puedes ejecutar SQL directamente.

## 6.1 Ejecutar SQL cuando se crea la base: `Callback`

`RoomDatabase.Callback` te avisa en momentos clave. `onCreate` se ejecuta **una sola vez en la vida de la app**: cuando se crea el archivo `tatis.db`, justo después de que Room crea las tablas.

```kotlin
import androidx.sqlite.SQLiteConnection
import androidx.sqlite.async.executeSQL

val callback = object : RoomDatabase.Callback() {
    override suspend fun onCreate(connection: SQLiteConnection) {
        // Datos iniciales del menú
        connection.executeSQL("""
            INSERT INTO plato (nombre, descripcion, precio, tiempo_incremento, estado, etiquetas, creado_en)
            VALUES
              ('Colada de plátano', 'Arroz, aguacate y chuleta', 12000.0, 2, 'CREADO', '', 0),
              ('Frijoles paisas',   'Con tocineta y ensalada',   15000.0, 3, 'CREADO', '', 0),
              ('Sopa de pastas',    'Con arroz y menudencias',   12000.0, 2, 'CREADO', '', 0)
        """)
    }
}
```

Y lo añades al builder:

```kotlin
Room.databaseBuilder<AppDatabase>(context, "tatis.db")
    .setDriver(AndroidSQLiteDriver())
    .setQueryCoroutineContext(Dispatchers.IO)
    .addCallback(callback)
    .build()
```

- Aquí usas **nombres de columna** de SQL (`tiempo_incremento`, `creado_en`), no de Kotlin.
- En SQL directo no hay valores por defecto de Kotlin: tienes que dar **todas** las columnas que no aceptan `NULL`.
- Si ya tenías la app instalada, `onCreate` **no se vuelve a ejecutar**. Para probarlo, desinstala la app.
- Existe también `onOpen`, que se ejecuta **cada vez** que se abre la base.

> Si Android Studio marca error en `override suspend fun onCreate`, tu versión lo tiene sin `suspend`: quita `suspend` y usa `connection.execSQL(...)` (import `androidx.sqlite.execSQL`).

## 6.2 Un script `.sql` desde `assets`

Para muchos datos, ponlos en `app/src/main/assets/menu_inicial.sql`:

```sql
INSERT INTO plato (nombre, descripcion, precio, tiempo_incremento, estado, etiquetas, creado_en) VALUES ('Ajiaco', 'Con guascas', 18000.0, 2, 'CREADO', '', 0);
INSERT INTO plato (nombre, descripcion, precio, tiempo_incremento, estado, etiquetas, creado_en) VALUES ('Sancocho', 'De gallina', 17000.0, 3, 'CREADO', '', 0);
```

Y lo ejecutas sentencia por sentencia en el `Callback` (necesitas el `context`, que tienes donde construyes la base de datos):

```kotlin
override suspend fun onCreate(connection: SQLiteConnection) {
    val script = context.assets.open("menu_inicial.sql").bufferedReader().use { it.readText() }
    script.split(";")
        .map { it.trim() }
        .filter { it.isNotEmpty() }
        .forEach { connection.executeSQL(it) }
}
```

`executeSQL` ejecuta **una** sentencia, por eso se parte por `;`. Ojo: no sirve para scripts con triggers (llevan `;` por dentro, ver 6.4).

## 6.3 Una base de datos ya llena: `createFromAsset`

Si tienes un `.db` preparado (por ejemplo, creado con *DB Browser for SQLite*), ponlo en `assets/database/menu.db`:

```kotlin
Room.databaseBuilder<AppDatabase>(context, "tatis.db")
    .setDriver(AndroidSQLiteDriver())
    .createFromAsset("database/menu.db")
    .build()
```

Room **copia** ese archivo la primera vez. Sus tablas tienen que ser **exactamente** iguales a tus entidades (por eso conviene crearlo a partir del JSON de `app/schemas/`). No funciona con bases en memoria.

## 6.4 Triggers: SQL que se ejecuta solo

Un **trigger** es una regla dentro de SQLite: "cuando pase X en esta tabla, haz Y". Room no tiene una anotación para triggers; los creas con SQL en el `Callback`.

### Ejemplo 1: el total del pedido se calcula solo

```kotlin
override suspend fun onCreate(connection: SQLiteConnection) {
    connection.executeSQL("""
        CREATE TRIGGER IF NOT EXISTS recalcular_total_insert
        AFTER INSERT ON item_pedido
        BEGIN
            UPDATE pedido
            SET total = (SELECT COALESCE(SUM(cantidad * precio_u), 0) FROM item_pedido WHERE pedido_id = NEW.pedido_id)
            WHERE id = NEW.pedido_id;
        END
    """)

    connection.executeSQL("""
        CREATE TRIGGER IF NOT EXISTS recalcular_total_delete
        AFTER DELETE ON item_pedido
        BEGIN
            UPDATE pedido
            SET total = (SELECT COALESCE(SUM(cantidad * precio_u), 0) FROM item_pedido WHERE pedido_id = OLD.pedido_id)
            WHERE id = OLD.pedido_id;
        END
    """)
}
```

- `AFTER INSERT ON item_pedido`: se dispara después de cada ítem insertado.
- `NEW` = la fila recién insertada. `OLD` = la fila borrada (o la versión anterior en un `UPDATE`).
- `COALESCE(x, 0)`: si no quedan ítems, `SUM` da `NULL`; así queda en 0.
- Ahora **nunca** calculas el total en Kotlin: insertas ítems y `pedido.total` ya está bien.

### Ejemplo 2: historial de cambios de estado

Primero una entidad para que Room cree la tabla:

```kotlin
@Entity(tableName = "historial_estado")
data class HistorialEstadoEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    @ColumnInfo(name = "pedido_id") val pedidoId: Long,
    val desde: String,
    val hacia: String,
    val fecha: Long
)
```

Y el trigger:

```kotlin
connection.executeSQL("""
    CREATE TRIGGER IF NOT EXISTS registrar_cambio_estado
    AFTER UPDATE OF estado ON pedido
    WHEN OLD.estado <> NEW.estado
    BEGIN
        INSERT INTO historial_estado (pedido_id, desde, hacia, fecha)
        VALUES (NEW.id, OLD.estado, NEW.estado, CAST(strftime('%s', 'now') AS INTEGER) * 1000);
    END
""")
```

- `AFTER UPDATE OF estado`: solo cuando cambia **esa** columna.
- `WHEN ...`: condición extra; si el estado no cambió de verdad, no registra.
- `strftime('%s','now') * 1000`: la hora actual en milisegundos, como `System.currentTimeMillis()`.

### Lo que tienes que saber de los triggers

| A favor | En contra |
|---|---|
| La regla se cumple siempre, la escriba quien la escriba | La lógica queda "escondida" en SQL; otro programador no la ve en Kotlin |
| Muy rápido | Room no revisa el SQL del trigger al compilar: un error aparece al ejecutar |
| | `onCreate` solo corre en instalaciones nuevas: para usuarios que ya tienen la app, el trigger va en una **migración** (nivel 7) |

Regla práctica: usa triggers para cosas **de datos** (totales, historial, auditoría). La lógica de negocio ("un pedido cancelado no se puede cocinar") va en Kotlin, en el repositorio o el ViewModel.

Para ver tus triggers: en Database Inspector ejecuta `SELECT name, sql FROM sqlite_master WHERE type = 'trigger'`.

## 6.5 Consultas dinámicas: `@RawQuery`

`@Query` es fijo al compilar. Si la consulta cambia según lo que elija el usuario (filtros opcionales), arma el SQL en tiempo de ejecución:

```kotlin
@Dao
interface PlatoDao {
    @RawQuery
    suspend fun consultar(query: RoomRawQuery): List<PlatoEntity>
}
```

```kotlin
fun filtroPlatos(texto: String?, precioMax: Double?): RoomRawQuery {
    val condiciones = mutableListOf<String>()
    if (texto != null) condiciones += "nombre LIKE ?"
    if (precioMax != null) condiciones += "precio <= ?"

    val where = if (condiciones.isEmpty()) "" else "WHERE " + condiciones.joinToString(" AND ")

    return RoomRawQuery(
        sql = "SELECT * FROM plato $where ORDER BY nombre",
        onBindStatement = { st ->
            var i = 1
            if (texto != null) st.bindText(i++, "%$texto%")
            if (precioMax != null) st.bindDouble(i++, precioMax)
        }
    )
}

val resultado = dao.consultar(filtroPlatos(texto = "sopa", precioMax = 15000.0))
```

- Los `?` son huecos que llenas con `bindText` / `bindDouble` / `bindInt`, contando desde **1**. **Nunca** pegues el texto del usuario dentro del SQL (`"... LIKE '%$texto%'"`): eso permite inyección SQL.
- Room **no** puede revisar este SQL al compilar. Úsalo solo cuando `@Query` no alcance.

### Ejercicios nivel 6

1. Crea un pedido con 2 ítems y mira `pedido.total` en Database Inspector. Borra un ítem. ¿Se actualizó el total?
2. Con la pantalla de pedidos abierta, cambia un estado con `cambiarEstado()`. Luego `SELECT * FROM historial_estado`. ¿Se registró? ¿Qué pasa si "cambias" al mismo estado que ya tenía?
3. Escribe un trigger que impida bajar el precio de un plato por debajo de 1.000. Pista: `BEFORE UPDATE OF precio ON plato WHEN NEW.precio < 1000 BEGIN SELECT RAISE(ABORT, 'Precio muy bajo'); END`. ¿Qué excepción llega a Kotlin?

---

# Nivel 7. Migraciones: cambiar tablas sin perder datos

Tu app ya está instalada con `version = 1`. Añades una columna `disponible` a `PlatoEntity`. Si ejecutas así, la app se cierra con:

> *Room cannot verify the data integrity. Looks like you've changed schema but forgot to update the version number.*

Room compara tus entidades con el archivo `tatis.db` del teléfono, y no coinciden. Tienes tres caminos.

## 7.1 Mientras aprendes: borrar y empezar de cero

```kotlin
Room.databaseBuilder<AppDatabase>(context, "tatis.db")
    .setDriver(AndroidSQLiteDriver())
    .fallbackToDestructiveMigration(dropAllTables = true)
    .build()
```

Sube `version = 2`. Si no hay migración definida, Room **borra todo** y crea las tablas nuevas. Útil en desarrollo o para cachés; **nunca** con datos del usuario. (Desinstalar la app tiene el mismo efecto.)

## 7.2 Migración automática

Gracias al plugin y `schemaDirectory` del nivel 1, Room tiene guardado `app/schemas/.../1.json`. Compara con la versión 2 y escribe la migración solo:

```kotlin
@Database(
    entities = [PlatoEntity::class, PedidoEntity::class, ItemPedidoEntity::class, HistorialEstadoEntity::class],
    version = 2,
    autoMigrations = [
        AutoMigration(from = 1, to = 2)
    ]
)
abstract class AppDatabase : RoomDatabase() { ... }
```

```kotlin
// PlatoEntity: columna nueva CON valor por defecto en SQL
@ColumnInfo(defaultValue = "1") val disponible: Boolean = true
```

Sirve para agregar tablas o columnas. Para **renombrar** o **borrar** columnas o tablas, Room no puede adivinar qué hiciste y te pide una "especificación":

```kotlin
@Database(
    version = 3,
    entities = [...],
    autoMigrations = [
        AutoMigration(from = 1, to = 2),
        AutoMigration(from = 2, to = 3, spec = AppDatabase.Migracion2a3::class)
    ]
)
abstract class AppDatabase : RoomDatabase() {

    @RenameColumn(tableName = "plato", fromColumnName = "descripcion", toColumnName = "detalle")
    class Migracion2a3 : AutoMigrationSpec

    // ...
}
```

También existen `@DeleteColumn`, `@RenameTable` y `@DeleteTable`.

## 7.3 Migración manual

Para lo que la automática no hace (como añadir un trigger a quien ya tiene la app instalada):

```kotlin
val MIGRACION_3_4 = object : Migration(3, 4) {
    override suspend fun migrate(connection: SQLiteConnection) {
        connection.executeSQL("""
            CREATE TRIGGER IF NOT EXISTS registrar_cambio_estado
            AFTER UPDATE OF estado ON pedido
            WHEN OLD.estado <> NEW.estado
            BEGIN
                INSERT INTO historial_estado (pedido_id, desde, hacia, fecha)
                VALUES (NEW.id, OLD.estado, NEW.estado, CAST(strftime('%s', 'now') AS INTEGER) * 1000);
            END
        """)
    }
}

Room.databaseBuilder<AppDatabase>(context, "tatis.db")
    .setDriver(AndroidSQLiteDriver())
    .addMigrations(MIGRACION_3_4)
    .build()
```

- Escribe el SQL completo en la migración, **no** reutilices constantes: si la constante cambia mañana, la migración vieja cambia también y se rompe.
- Si hay automática y manual para la misma versión, Room usa la manual.
- Room ejecuta en cadena: de la 1 a la 4 hace 1→2, 2→3, 3→4.

> Truco para triggers: define el SQL de cada trigger en **un solo lugar** y ejecútalo tanto en `onCreate` como en la migración que lo introduce. Con `IF NOT EXISTS` no pasa nada si se ejecuta dos veces.

### Ejercicios nivel 7

1. Añade `disponible` con migración automática. Antes de ejecutar, abre `app/schemas/` y compara `1.json` con `2.json` después del build.
2. Renombra `descripcion` a `detalle` con `@RenameColumn`. Comprueba en Database Inspector que los datos siguen ahí.
3. ¿Qué pasa si un usuario tiene la versión 1 y tú solo escribiste la migración 2→3?

---

# Nivel 8. Todo junto con MVVM + Hilt

Ahora organizamos todo como una app real: la pantalla de pedidos de la cocina guardada en Room.

## 8.1 Estructura de carpetas

```
com.example.tatisnelaexcercise/
├── data/
│   ├── local/
│   │   ├── AppDatabase.kt
│   │   ├── Convertidores.kt
│   │   ├── Triggers.kt               ← el SQL de los triggers, en un solo lugar
│   │   ├── PlatoEntity.kt, PedidoEntity.kt, ItemPedidoEntity.kt, HistorialEstadoEntity.kt, PedidoConItems.kt
│   │   └── PlatoDao.kt, PedidoDao.kt
│   ├── mapper/
│   │   └── PedidoMapper.kt           ← Entity ↔ modelo
│   └── repository/
│       └── PedidoRepository.kt       ← único que conoce Room
├── di/
│   └── DatabaseModule.kt             ← Hilt crea la base de datos una vez
├── domain/model/
│   ├── Plato.kt                      ← tu Plato actual (sin cambios grandes)
│   └── Pedido.kt                     ← modelo limpio para la UI
└── presentation/pedidos/
    ├── PedidosUiState.kt
    ├── PedidosViewModel.kt
    └── PedidosScreen.kt
```

El flujo de siempre, ahora con Room:

```
PedidosScreen ──(evento)──► PedidosViewModel ──► PedidoRepository ──► PedidoDao ──► tatis.db
     ▲                            │                     │
     └── StateFlow<UiState> ◄─────┘ ◄──── Flow ◄────────┘
```

## 8.2 Triggers en un solo lugar

`data/local/Triggers.kt`

```kotlin
package com.example.tatisnelaexcercise.data.local

object Triggers {
    val TODOS = listOf(
        """
        CREATE TRIGGER IF NOT EXISTS recalcular_total_insert
        AFTER INSERT ON item_pedido
        BEGIN
            UPDATE pedido
            SET total = (SELECT COALESCE(SUM(cantidad * precio_u), 0) FROM item_pedido WHERE pedido_id = NEW.pedido_id)
            WHERE id = NEW.pedido_id;
        END
        """,
        """
        CREATE TRIGGER IF NOT EXISTS recalcular_total_delete
        AFTER DELETE ON item_pedido
        BEGIN
            UPDATE pedido
            SET total = (SELECT COALESCE(SUM(cantidad * precio_u), 0) FROM item_pedido WHERE pedido_id = OLD.pedido_id)
            WHERE id = OLD.pedido_id;
        END
        """,
        """
        CREATE TRIGGER IF NOT EXISTS registrar_cambio_estado
        AFTER UPDATE OF estado ON pedido
        WHEN OLD.estado <> NEW.estado
        BEGIN
            INSERT INTO historial_estado (pedido_id, desde, hacia, fecha)
            VALUES (NEW.id, OLD.estado, NEW.estado, CAST(strftime('%s', 'now') AS INTEGER) * 1000);
        END
        """
    )
}
```

## 8.3 La base de datos (ya sin `companion object`)

`data/local/AppDatabase.kt`

```kotlin
@Database(
    entities = [
        PlatoEntity::class,
        PedidoEntity::class,
        ItemPedidoEntity::class,
        HistorialEstadoEntity::class
    ],
    version = 1
)
@ColumnTypeConverters(Convertidores::class)
abstract class AppDatabase : RoomDatabase() {
    abstract fun platoDao(): PlatoDao
    abstract fun pedidoDao(): PedidoDao
}
```

> Si ya tienes `tatis.db` de los niveles anteriores con otra estructura, desinstala la app antes de probar este nivel, o sube `version` y usa `fallbackToDestructiveMigration(dropAllTables = true)` mientras practicas.

## 8.4 Hilt crea la base de datos

`di/DatabaseModule.kt`

```kotlin
package com.example.tatisnelaexcercise.di

import android.content.Context
import androidx.room3.Room
import androidx.room3.RoomDatabase
import androidx.sqlite.SQLiteConnection
import androidx.sqlite.async.executeSQL
import androidx.sqlite.driver.AndroidSQLiteDriver
import com.example.tatisnelaexcercise.data.local.AppDatabase
import com.example.tatisnelaexcercise.data.local.PedidoDao
import com.example.tatisnelaexcercise.data.local.PlatoDao
import com.example.tatisnelaexcercise.data.local.Triggers
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import kotlinx.coroutines.Dispatchers
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object DatabaseModule {

    @Provides
    @Singleton
    fun provideDatabase(@ApplicationContext context: Context): AppDatabase =
        Room.databaseBuilder<AppDatabase>(context, "tatis.db")
            .setDriver(AndroidSQLiteDriver())
            .setQueryCoroutineContext(Dispatchers.IO)
            .addCallback(object : RoomDatabase.Callback() {
                override suspend fun onCreate(connection: SQLiteConnection) {
                    Triggers.TODOS.forEach { connection.executeSQL(it) }
                    connection.executeSQL("""
                        INSERT INTO plato (nombre, descripcion, precio, tiempo_incremento, estado, etiquetas, creado_en)
                        VALUES
                          ('Colada de plátano', 'Arroz, aguacate y chuleta', 12000.0, 2, 'CREADO', '', 0),
                          ('Frijoles paisas',   'Con tocineta y ensalada',   15000.0, 3, 'CREADO', '', 0),
                          ('Sopa de pastas',    'Con arroz y menudencias',   12000.0, 2, 'CREADO', '', 0)
                    """)
                }
            })
            .build()

    @Provides
    fun providePlatoDao(db: AppDatabase): PlatoDao = db.platoDao()

    @Provides
    fun providePedidoDao(db: AppDatabase): PedidoDao = db.pedidoDao()
}
```

- `@Singleton`: una sola base de datos para toda la app (reemplaza al `companion object`).
- `@ApplicationContext`: el contexto de la app, nunca el de una Activity.
- Los DAO no necesitan `@Singleton`: son baratos y Room ya los guarda.

## 8.5 Modelo limpio y mappers

`domain/model/Pedido.kt`

```kotlin
data class Pedido(
    val id: Long,
    val mesa: String,
    val estado: StatusPedido,
    val total: Double,
    val items: List<ItemPedido>
) {
    val cantidadPlatos: Int get() = items.sumOf { it.cantidad }
}

data class ItemPedido(val platoId: Int, val cantidad: Int, val precioUnitario: Double)
```

`data/mapper/PedidoMapper.kt`

```kotlin
fun PedidoConItems.toDomain() = Pedido(
    id = pedido.id,
    mesa = pedido.mesa,
    estado = pedido.estado,
    total = pedido.total,
    items = items.map { ItemPedido(it.platoId, it.cantidad, it.precioUnitario) }
)

fun PlatoEntity.toDomain() = Plato(
    id = id,
    name = nombre,
    description = descripcion,
    incremento = incremento,
    price = precio,
    estado = estado
)
```

`Plato` es **tu** clase actual de `model/Pedido.kt`; el progreso y `cocinando` siguen viviendo en memoria, en el ViewModel, porque son de la animación y no hace falta guardarlos.

## 8.6 El repositorio

`data/repository/PedidoRepository.kt`

```kotlin
package com.example.tatisnelaexcercise.data.repository

import androidx.room3.withWriteTransaction
import com.example.tatisnelaexcercise.data.local.AppDatabase
import com.example.tatisnelaexcercise.data.local.ItemPedidoEntity
import com.example.tatisnelaexcercise.data.local.PedidoEntity
import com.example.tatisnelaexcercise.data.mapper.toDomain
import com.example.tatisnelaexcercise.domain.model.Pedido
import com.example.tatisnelaexcercise.model.Plato
import com.example.tatisnelaexcercise.model.StatusPedido
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class PedidoRepository @Inject constructor(
    private val db: AppDatabase
) {
    private val platoDao = db.platoDao()
    private val pedidoDao = db.pedidoDao()

    val menu: Flow<List<Plato>> =
        platoDao.observarTodos().map { lista -> lista.map { it.toDomain() } }

    val pedidos: Flow<List<Pedido>> =
        pedidoDao.observarPedidosConItems().map { lista -> lista.map { it.toDomain() } }

    suspend fun crearPedido(mesa: String, cantidades: Map<Plato, Int>): Long {
        require(mesa.isNotBlank()) { "Escribe la mesa" }
        require(cantidades.values.any { it > 0 }) { "Elige al menos un plato" }

        return db.withWriteTransaction {
            val pedidoId = pedidoDao.insertarPedido(PedidoEntity(mesa = mesa))
            pedidoDao.insertarItems(
                cantidades.filterValues { it > 0 }.map { (plato, cantidad) ->
                    ItemPedidoEntity(
                        pedidoId = pedidoId,
                        platoId = plato.id,
                        cantidad = cantidad,
                        precioUnitario = plato.price
                    )
                }
            )
            pedidoId   // el total lo calcula el trigger
        }
    }

    suspend fun cambiarEstado(id: Long, estado: StatusPedido) = pedidoDao.cambiarEstado(id, estado)

    suspend fun borrar(id: Long) = pedidoDao.borrar(id)
}
```

- El repositorio es **el único** que conoce Room. El ViewModel no sabe si los datos vienen de Room, de la API o de un archivo.
- Expone `Flow` de **modelos** (`Pedido`, `Plato`), no de entidades.
- Las reglas de negocio (`require`) viven aquí, no en un trigger.

## 8.7 El ViewModel

`presentation/pedidos/PedidosUiState.kt`

```kotlin
data class PedidosUiState(
    val menu: List<Plato> = emptyList(),
    val pedidos: List<Pedido> = emptyList(),
    val mesa: String = "",
    val cantidades: Map<Int, Int> = emptyMap(),   // platoId → cantidad
    val mensaje: String? = null
) {
    val totalBorrador: Double
        get() = menu.sumOf { (cantidades[it.id] ?: 0) * it.price }
}
```

`presentation/pedidos/PedidosViewModel.kt`

```kotlin
@HiltViewModel
class PedidosViewModel @Inject constructor(
    private val repository: PedidoRepository
) : ViewModel() {

    // Lo que el usuario está escribiendo (todavía no está en la base)
    private val borrador = MutableStateFlow(PedidosUiState())

    val uiState: StateFlow<PedidosUiState> =
        combine(repository.menu, repository.pedidos, borrador) { menu, pedidos, b ->
            b.copy(menu = menu, pedidos = pedidos)
        }.stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = PedidosUiState()
        )

    fun cambiarMesa(texto: String) = borrador.update { it.copy(mesa = texto) }

    fun sumar(platoId: Int) = borrador.update {
        it.copy(cantidades = it.cantidades + (platoId to (it.cantidades[platoId] ?: 0) + 1))
    }

    fun restar(platoId: Int) = borrador.update {
        val actual = it.cantidades[platoId] ?: 0
        it.copy(cantidades = it.cantidades + (platoId to maxOf(actual - 1, 0)))
    }

    fun crearPedido() {
        val estado = uiState.value
        viewModelScope.launch {
            try {
                val cantidades = estado.menu.associateWith { estado.cantidades[it.id] ?: 0 }
                repository.crearPedido(estado.mesa, cantidades)
                borrador.update { PedidosUiState(mensaje = "Pedido de ${estado.mesa} creado") }
            } catch (e: IllegalArgumentException) {
                borrador.update { it.copy(mensaje = e.message) }
            }
        }
    }

    fun avanzarEstado(pedido: Pedido) {
        val siguiente = when (pedido.estado) {
            StatusPedido.CREADO -> StatusPedido.PREPARANDO
            StatusPedido.PREPARANDO -> StatusPedido.TERMINADO
            else -> return
        }
        viewModelScope.launch { repository.cambiarEstado(pedido.id, siguiente) }
    }

    fun cancelar(pedido: Pedido) {
        viewModelScope.launch { repository.cambiarEstado(pedido.id, StatusPedido.CANCELADO) }
    }

    fun borrar(pedido: Pedido) {
        viewModelScope.launch { repository.borrar(pedido.id) }
    }

    fun mensajeMostrado() = borrador.update { it.copy(mensaje = null) }
}
```

Lo importante:

- **Dos tipos de estado:** lo guardado (menú y pedidos, vienen de Room por `Flow`) y el borrador (mesa y cantidades, en `MutableStateFlow`). `combine` los junta en un solo `UiState`. Es exactamente el caso de "combine + stateIn para varias fuentes" de tus apuntes de DataStore.
- **No hay `_uiState.update { it.copy(pedidos = ...) }` después de guardar.** Guardas en Room y el `Flow` trae la lista nueva solo.
- `mensaje` + `mensajeMostrado()`: el mismo patrón del snackbar que ya usas en `CocinaViewModel`.
- `IllegalArgumentException` es lo que lanza `require`. Solo atrapamos lo que esperamos.

## 8.8 La pantalla

`presentation/pedidos/PedidosScreen.kt`

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PedidosScreen(vm: PedidosViewModel = hiltViewModel()) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(state.mensaje) {
        state.mensaje?.let {
            snackbar.showSnackbar(it)
            vm.mensajeMostrado()
        }
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text("Pedidos") }) },
        snackbarHost = { SnackbarHost(snackbar) }
    ) { padding ->
        LazyColumn(
            modifier = Modifier.padding(padding).fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            // ───── Nuevo pedido ─────
            item {
                OutlinedTextField(
                    value = state.mesa,
                    onValueChange = vm::cambiarMesa,
                    label = { Text("Mesa") },
                    modifier = Modifier.fillMaxWidth()
                )
            }
            items(state.menu, key = { "menu-${it.id}" }) { plato ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(plato.name, Modifier.weight(1f))
                    IconButton(onClick = { vm.restar(plato.id) }) { Text("−") }
                    Text("${state.cantidades[plato.id] ?: 0}")
                    IconButton(onClick = { vm.sumar(plato.id) }) { Text("+") }
                }
            }
            item {
                Button(onClick = vm::crearPedido, modifier = Modifier.fillMaxWidth()) {
                    Text("Crear pedido ($${state.totalBorrador.toInt()})")
                }
            }

            // ───── Pedidos guardados ─────
            item { Text("Pedidos guardados", style = MaterialTheme.typography.titleMedium) }

            items(state.pedidos, key = { "pedido-${it.id}" }) { pedido ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text("${pedido.mesa} · ${pedido.estado}", style = MaterialTheme.typography.titleSmall)
                        Text("${pedido.cantidadPlatos} platos · $${pedido.total.toInt()}")
                        Row {
                            TextButton(onClick = { vm.avanzarEstado(pedido) }) { Text("Avanzar") }
                            TextButton(onClick = { vm.cancelar(pedido) }) { Text("Cancelar") }
                            TextButton(onClick = { vm.borrar(pedido) }) { Text("Borrar") }
                        }
                    }
                }
            }
        }
    }
}
```

- `hiltViewModel()` (no `viewModel()`), por el `@HiltViewModel`.
- La pantalla **solo muestra y avisa eventos**. No sabe que existe Room.
- El total que ves en cada tarjeta lo calculó el **trigger**. Pulsa "Avanzar" y luego mira `historial_estado` en Database Inspector: el otro trigger registró el cambio.
- Cierra la app y ábrela: los pedidos siguen ahí.

### Ejercicios nivel 8

1. Agrega `fun observarHistorial(pedidoId: Long): Flow<List<HistorialEstadoEntity>>` al DAO y muestra en cada tarjeta "Creado → Preparando (10:32)".
2. Conecta tu `CocinaViewModel` para que el menú venga de `repository.menu` en lugar de la lista fija de `CocinaUiState`. El progreso y `cocinando` siguen en memoria.
3. Cuando un plato llegue a `listo` en la cocina, guarda su estado `TERMINADO` en Room. ¿Qué pasa con la pantalla de pedidos, que está observando la misma base?

---

# Nivel 9. Bonus: caché de la API de Pokémon

El mismo patrón sirve para que `HttpScreen` funcione **sin internet**: la pantalla siempre lee de Room, y la API solo rellena la tabla.

```
HttpScreen ◄── Flow ── PokemonRepository ◄── Flow ── PokemonDao (Room)
                              │                           ▲
                              └──► PokemonApi ── guarda ──┘
```

```kotlin
@Entity(tableName = "pokemon")
data class PokemonEntity(
    @PrimaryKey val id: Int,          // el id de PokeAPI, sin autoGenerate
    val nombre: String,
    val url: String
)

@Dao
interface PokemonDao {
    @Query("SELECT * FROM pokemon ORDER BY id")
    fun observarTodos(): Flow<List<PokemonEntity>>

    @Upsert
    suspend fun guardar(pokemones: List<PokemonEntity>)
}

@Singleton
class PokemonRepository @Inject constructor(
    private val api: PokemonApi,
    private val dao: PokemonDao
) {
    val pokemones: Flow<List<PokemonEntity>> = dao.observarTodos()

    suspend fun refrescar() {
        val respuesta = api.getPokemons()
        dao.guardar(respuesta.results.orEmpty().map {
            PokemonEntity(
                id = it.info.trimEnd('/').substringAfterLast('/').toInt(),  // ".../pokemon/25/" → 25
                nombre = it.name,
                url = it.info
            )
        })
    }
}
```

En el ViewModel: `combine(repository.pokemones, cargando, error)` como en el nivel 8, y `refrescar()` dentro de `try/catch (e: IOException)`. Si no hay internet, el error se muestra **encima de la lista guardada**, en vez de una pantalla vacía. Prueba: abre con internet, pon modo avión, cierra y abre la app.

---

# Nivel 10. Excepciones: qué puede fallar y cómo controlarlo

Room te protege de muchos errores **al compilar** (SQL mal escrito, tablas que no existen, parámetros que no coinciden). Lo que queda son errores **al ejecutar**: datos que rompen una regla, cambios de estructura mal hechos, disco lleno… Si no los atrapas, la app se cierra.

## 10.1 Dos momentos: compilación y ejecución

| Cuándo | Ejemplos | Qué hacer |
|---|---|---|
| **Al compilar** (KSP) | `no such table: platos`, `no such column`, `:id` sin parámetro, falta un convertidor | Nada en tiempo de ejecución: lee el error en *Build* y corrige. Nunca llegan al usuario |
| **Al ejecutar** | Clave repetida, clave foránea rota, migración faltante, disco lleno | Atraparlos y mostrar un mensaje (este nivel) |

## 10.2 El mapa de excepciones de Room

### a) Errores de SQLite: los datos rompen una regla de la tabla

Son los más comunes. SQLite los lanza cuando una escritura viola una **restricción** (*constraint*):

| Situación | Mensaje típico de SQLite | Cuándo pasa en tu app |
|---|---|---|
| Clave primaria repetida | `UNIQUE constraint failed: plato.id` | `@Insert` de un plato con un `id` que ya existe (nivel 1, ejercicio 2) |
| Valor único repetido | `UNIQUE constraint failed: plato.nombre` | Dos platos con el mismo nombre (índice `unique = true`, nivel 3) |
| Clave foránea rota | `FOREIGN KEY constraint failed` | Ítem con un `pedido_id` que no existe, o borrar un plato con `RESTRICT` (nivel 4) |
| Columna obligatoria vacía | `NOT NULL constraint failed: plato.nombre` | En SQL a mano (scripts, nivel 6) olvidas una columna |
| Un trigger lo impide | El texto que pusiste en `RAISE(ABORT, '...')` | El trigger del precio mínimo (nivel 6, ejercicio 3) |
| Disco lleno | `database or disk is full` | El teléfono no tiene espacio |
| Archivo dañado | `file is not a database` / `database disk image is malformed` | Muy raro; archivo `.db` corrupto |

**¿Qué clase llega a Kotlin?** Depende del driver:

- `androidx.sqlite.SQLiteException`: la excepción de la librería de drivers de Room 3.
- Con `AndroidSQLiteDriver` (el SQLite del sistema) también pueden llegar las de Android: `android.database.SQLException` y sus hijas, como `android.database.sqlite.SQLiteConstraintException` o `SQLiteFullException`.

Para no depender del driver, reconoce las dos familias con una sola función:

```kotlin
// data/local/ErroresSQLite.kt
import android.database.SQLException

fun Throwable.esErrorSQLite(): Boolean =
    this is androidx.sqlite.SQLiteException || this is SQLException
```

### b) `IllegalStateException`: la estructura o el uso de la base están mal

| Mensaje (resumido) | Causa | Solución |
|---|---|---|
| *Room cannot verify the data integrity… changed schema but forgot to update the version number* | Cambiaste una entidad sin subir `version` | Nivel 7 |
| *A migration from 1 to 2 was required but not found* | Subiste `version` sin migración | `AutoMigration`, `addMigrations(...)` o `fallbackToDestructiveMigration` |
| *Migration didn't properly handle…* | Tu migración manual dejó la tabla distinta a la entidad | Revisa el SQL de la migración contra el JSON de `schemas/` |
| La base ya está cerrada | Usar un DAO después de `db.close()` (lanza `IllegalStateException`) | No cierres la base a mano; con Hilt `@Singleton` vive toda la app |

Estos errores son **del programador**, no del usuario: la app no debería atraparlos para "seguir como si nada", sino que tú los veas al probar y los corrijas. Aparecen al **abrir** la base, es decir, en la primera consulta.

### c) Errores al convertir datos que ya están guardados

| Excepción | Causa |
|---|---|
| `IllegalArgumentException: No enum constant ... PREPARANDO` | Renombraste un valor del enum y hay filas con el nombre viejo (nivel 3.4) |
| `NumberFormatException` u otras | Un `@ColumnTypeConverter` tuyo recibe un texto que no sabe leer |
| `NullPointerException` | La consulta devuelve `NULL` en una columna y tu clase la declara no nula (por ejemplo `AVG(precio)` en tabla vacía → usa `Double?`) |

### d) Las que lanzas tú

`require(...)` lanza `IllegalArgumentException`; `check(...)` lanza `IllegalStateException`. Las usaste en el repositorio para validar ("Escribe la mesa"). Son las únicas que es normal mostrarle al usuario tal cual.

### e) La que **nunca** debes tragarte: `CancellationException`

Cuando el usuario sale de la pantalla, `viewModelScope` se cancela y la consulta en curso lanza `CancellationException`. Si la atrapas con un `catch (e: Exception)` y no la relanzas, la corrutina sigue viva "zombi". Regla de tus apuntes de corrutinas: si atrapas `Exception`, relanza la cancelación primero.

## 10.3 Cómo controlarlas, capa por capa

```
DAO          → no atrapa nada (solo declara consultas)
Repositorio  → atrapa errores de SQLite y los TRADUCE a errores de tu app
ViewModel    → atrapa los errores de tu app y los pone en el UiState como mensaje
Pantalla     → muestra el mensaje (snackbar, texto rojo, diálogo)
```

### Paso 1: prevenir antes de atrapar

La mejor excepción es la que no ocurre:

| Para evitar | Haz esto |
|---|---|
| Clave primaria repetida | `@PrimaryKey(autoGenerate = true)`, o `@Upsert` si el id viene de fuera |
| Duplicado que debe ignorarse | `@Insert(onConflict = OnConflictStrategy.IGNORE)`: no lanza nada y devuelve `-1` si no insertó |
| Nombre único repetido | Consultar antes (`existeNombre(nombre)`) **y** atrapar igualmente (dos usuarios podrían guardar a la vez) |
| Clave foránea rota | Insertar padre e hijos en la **misma transacción** (nivel 5) |
| Datos a medias si algo falla | `withWriteTransaction { }`: si algo lanza dentro, se deshace todo |
| Migraciones olvidadas | Plugin + `schemaDirectory` + `AutoMigration` (nivel 7) |
| Enum renombrado | Migración que actualice las filas (`UPDATE plato SET estado = 'EN_COCINA' WHERE estado = 'PREPARANDO'`) |

Ejemplo con `IGNORE`:

```kotlin
@Insert(onConflict = OnConflictStrategy.IGNORE)
suspend fun insertarSiNoExiste(plato: PlatoEntity): Long   // -1 = ya existía

// en el repositorio
val id = platoDao.insertarSiNoExiste(plato)
if (id == -1L) throw IllegalArgumentException("Ya existe un plato con ese nombre")
```

### Paso 2: el repositorio traduce los errores

El ViewModel no debería saber qué es un `SQLiteException` (podrías cambiar Room por otra cosa mañana). El repositorio convierte los errores técnicos en errores **de tu app**:

`domain/ErrorDatos.kt`

```kotlin
sealed class ErrorDatos(mensaje: String) : Exception(mensaje) {
    class Duplicado(mensaje: String) : ErrorDatos(mensaje)
    class EnUso(mensaje: String) : ErrorDatos(mensaje)
    class SinEspacio : ErrorDatos("El teléfono no tiene espacio para guardar")
    class Desconocido(causa: Throwable) : ErrorDatos("No se pudo guardar. Intenta de nuevo")
}
```

`data/local/ErroresSQLite.kt` (junto a `esErrorSQLite()`)

```kotlin
fun Throwable.aErrorDatos(): ErrorDatos {
    val texto = message.orEmpty()
    return when {
        "UNIQUE constraint failed" in texto -> ErrorDatos.Duplicado("Ese registro ya existe")
        "FOREIGN KEY constraint failed" in texto -> ErrorDatos.EnUso("Está en uso en algún pedido; no se puede borrar")
        "disk is full" in texto -> ErrorDatos.SinEspacio()
        else -> ErrorDatos.Desconocido(this)
    }
}

// Ejecuta una operación de base de datos y traduce sus errores.
suspend fun <T> conErroresDeDatos(bloque: suspend () -> T): T =
    try {
        bloque()
    } catch (e: CancellationException) {
        throw e                                   // la cancelación siempre sigue su camino
    } catch (e: Exception) {
        if (e.esErrorSQLite()) {
            Log.e("Room", "Error de SQLite", e)   // para ti, en Logcat
            throw e.aErrorDatos()                 // para el usuario
        }
        throw e                                   // cualquier otra cosa (bugs): que se vea
    }
```

- Se reconoce el tipo de error por el **mensaje** de SQLite, que es el mismo con cualquier driver.
- `Log.e(...)`: tú ves el error completo en Logcat; el usuario ve una frase clara.
- Lo que **no** es de SQLite (un `IllegalStateException` de migración, un `NullPointerException`) se relanza tal cual, para que lo veas al probar.
- `CancellationException` de `kotlinx.coroutines`.

En el repositorio:

```kotlin
@Singleton
class PlatoRepository @Inject constructor(private val dao: PlatoDao) {

    suspend fun crear(plato: PlatoEntity): Long = conErroresDeDatos {
        require(plato.nombre.isNotBlank()) { "El nombre es obligatorio" }
        require(plato.precio > 0) { "El precio debe ser mayor que 0" }
        dao.insertar(plato)
    }

    suspend fun borrar(plato: PlatoEntity) = conErroresDeDatos {
        dao.borrar(plato)
    }
}
```

### Paso 3: el ViewModel pone el error en el estado

```kotlin
fun crearPlato(nombre: String, precio: Double) {
    viewModelScope.launch {
        _uiState.update { it.copy(guardando = true) }
        try {
            repository.crear(PlatoEntity(nombre = nombre, descripcion = "", precio = precio, incremento = 2))
            _uiState.update { it.copy(mensaje = "Plato guardado") }
        } catch (e: ErrorDatos) {
            _uiState.update { it.copy(mensaje = e.message) }          // "Ese registro ya existe"
        } catch (e: IllegalArgumentException) {
            _uiState.update { it.copy(mensaje = e.message) }          // de los require
        } finally {
            _uiState.update { it.copy(guardando = false) }
        }
    }
}
```

- Solo atrapa los errores **esperados** (`ErrorDatos` y los `require`). Nada de `catch (e: Exception)` aquí.
- Puedes distinguir casos: `catch (e: ErrorDatos.Duplicado)` para marcar en rojo el campo nombre, por ejemplo.
- `finally` siempre apaga el "guardando", falle o no.

### Paso 4: errores en los `Flow` (lecturas)

Si una lectura falla (por ejemplo, el enum renombrado del punto 10.2 c), el `Flow` **termina** con la excepción y, sin control, la app se cierra. Usa `.catch` **antes** de `stateIn`:

```kotlin
val platos: StateFlow<PlatosUiState> = repository.menu
    .map<List<Plato>, PlatosUiState> { PlatosUiState.Exito(it) }
    .catch { e ->
        Log.e("Room", "No se pudo leer el menú", e)
        emit(PlatosUiState.Error("No se pudo cargar el menú"))
    }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), PlatosUiState.Cargando)
```

- `.catch` solo atrapa errores de lo que está **arriba** de él (lo viste en Flows, módulo 3).
- Después de un error el `Flow` ya no emite más. Si quieres reintentar: `.retry(2)` antes del `catch`, o un botón "Reintentar" que vuelva a suscribirse.
- No atrapa `CancellationException`: `catch` de Flow ya la deja pasar sola.

### Paso 5: la pantalla muestra el mensaje

El mismo patrón de siempre (snackbar con `LaunchedEffect(state.mensaje)` + `mensajeMostrado()`, nivel 8.8). Para errores de un campo, `isError` + `supportingText` en el `OutlinedTextField` (ver [09-componentes-material3.md](09-componentes-material3.md)).

## 10.4 ¿Y `runCatching`?

Kotlin tiene `runCatching { }`, que devuelve un `Result` (éxito o fallo) en vez de lanzar:

```kotlin
val resultado = runCatching { repository.crear(plato) }
resultado
    .onSuccess { _uiState.update { s -> s.copy(mensaje = "Guardado") } }
    .onFailure { e -> _uiState.update { s -> s.copy(mensaje = e.message) } }
```

Es cómodo, pero **atrapa todo**, incluida `CancellationException`, y también los bugs que querrías ver. Si lo usas dentro de corrutinas, relanza la cancelación:

```kotlin
.onFailure { e -> if (e is CancellationException) throw e; /* ... */ }
```

Por eso en estos apuntes se prefiere `try/catch` con tipos concretos.

## 10.5 Resumen en una tabla

| Excepción | ¿Bug tuyo o del usuario? | Dónde se controla | Qué ve el usuario |
|---|---|---|---|
| Errores de compilación de Room (KSP) | Tuyo | En Android Studio, antes de ejecutar | Nada (no compila) |
| `UNIQUE` / `FOREIGN KEY` / `NOT NULL` | Del dato | Repositorio → `ErrorDatos` → ViewModel | "Ese registro ya existe" |
| Disco lleno | Del teléfono | Repositorio → `ErrorDatos.SinEspacio` | "El teléfono no tiene espacio" |
| `IllegalStateException` de esquema o migración | Tuyo | Corrígelo (nivel 7); no lo escondas | La app se cierra al probar: así lo ves tú |
| Enum o convertidor que no puede leer | Tuyo (migración faltante) | `.catch` en el `Flow` + migración | "No se pudo cargar" |
| `IllegalArgumentException` de `require` | Del usuario | ViewModel | El mensaje del `require` |
| `CancellationException` | Normal (salió de la pantalla) | Nunca la atrapes sin relanzar | Nada |

### Ejercicios nivel 10

1. Inserta dos veces un plato con el mismo nombre (índice único del nivel 3). Sin `conErroresDeDatos`, ¿qué excepción y qué mensaje ves en Logcat? Con él, ¿qué mensaje llega al snackbar?
2. Intenta borrar un plato que está en un pedido (`RESTRICT`, nivel 4) y muestra "Está en uso en algún pedido" en un `AlertDialog` en vez de un snackbar. Pista: `catch (e: ErrorDatos.EnUso)`.
3. Cambia `insertar` por `insertarSiNoExiste` con `IGNORE`. ¿Sigue llegando la excepción? ¿Cómo sabes ahora que no se guardó?
4. Renombra `StatusPedido.PREPARANDO` a `EN_COCINA` **sin** migración, con un pedido guardado en estado `PREPARANDO`. Abre la pantalla de pedidos: ¿qué pasa sin `.catch` y qué pasa con él? Luego escribe la migración con el `UPDATE` correcto.

---

## Si algo falla

| Error | Causa | Solución |
|---|---|---|
| `Unresolved reference: room3` o `ksp` en rojo | Falta KSP o no sincronizaste | Pasos de [04-hilt.md](04-hilt.md) y Sync |
| `Cannot find implementation for AppDatabase` | Pusiste `implementation` en vez de `ksp` en `room3-compiler` | `ksp(libs.androidx.room.compiler)` |
| `There is a problem with the query: no such table` | El nombre en `@Query` no coincide con `tableName` | Usa el nombre de la **tabla**, no el de la clase |
| `no such column` | Usaste el nombre de Kotlin en vez del de `@ColumnInfo` | En SQL, el nombre de la columna |
| `Schema export directory was not provided` | Plugin sin `schemaDirectory` | Bloque `room3 { schemaDirectory(...) }` |
| Error al arrancar sobre el driver | Falta `.setDriver(...)` | `.setDriver(AndroidSQLiteDriver())` |
| `Room cannot verify the data integrity` | Cambiaste una entidad sin subir `version` | Nivel 7 |
| `SQLiteConstraintException: UNIQUE` | `@Insert` con un id o valor único repetido | `@Upsert`, o `autoGenerate` |
| `FOREIGN KEY constraint failed` | Ítem con `pedido_id` que no existe, o borrar un plato con `RESTRICT` | Inserta primero el padre; dentro de una transacción |
| El trigger no hace nada | La app ya estaba instalada y `onCreate` no volvió a correr | Desinstala, o añade el trigger en una migración |
| `Class 'kotlin.Unit' was compiled with an incompatible version of Kotlin` | Tu Kotlin 2.2.10 es más viejo que el de la librería | Sube `kotlin` y `kotlinSerialization` a `2.4.21` (igual que con Coil) |
| Un tutorial dice `import androidx.room.Room` | Es Room 2 | Cambia a `androidx.room3` |

---

## Siguiente paso

Cuando termines los ejercicios, los siguientes temas naturales son: **probar el DAO** con `Room.inMemoryDatabaseBuilder` (pruebas automáticas) y **Paging 3** para listas muy largas (`room3-paging`).

## Fuentes (documentación oficial, consultada el 18/10/2026)

- [Guardar datos en una base de datos local con Room](https://developer.android.com/training/data-storage/room)
- [Definir datos con entidades](https://developer.android.com/training/data-storage/room/defining-data)
- [Acceder a los datos con DAOs](https://developer.android.com/training/data-storage/room/accessing-data)
- [Consultas asíncronas (Flow y suspend)](https://developer.android.com/training/data-storage/room/async-queries)
- [Relaciones uno a muchos](https://developer.android.com/training/data-storage/room/relationships/one-to-many)
- [Migraciones](https://developer.android.com/training/data-storage/room/migrating-db-versions)
- [Prellenar la base de datos](https://developer.android.com/training/data-storage/room/prepopulate)
- [Migrar de Room 2 a Room 3](https://developer.android.com/training/data-storage/room/migration-2-to-3)
- [Notas de versión de Room 3](https://developer.android.com/jetpack/androidx/releases/room3) y [de SQLite](https://developer.android.com/jetpack/androidx/releases/sqlite)
