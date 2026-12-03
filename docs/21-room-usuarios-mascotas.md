# Ejemplo: usuarios con mascotas (Room + Hilt)

> Un ejemplo pequeño y completo: una tabla de **usuarios**, una de **mascotas** y la relación "un usuario tiene muchas mascotas". La base de datos la crea **Hilt**.
> Solo Room y Hilt, nada más. Si algo no te suena, la explicación larga está en [Room](05-room.md) y en [Hilt + KSP + Coil](04-hilt.md).

```
usuario                         mascota
┌────┬─────────┐                ┌────┬────────┬────────┬────────────┐
│ id │ nombre  │                │ id │ nombre │ tipo   │ usuario_id │
├────┼─────────┤                ├────┼────────┼────────┼────────────┤
│ 1  │ Ana     │ ◄──────────────│ 1  │ Luna   │ PERRO  │ 1          │
│ 2  │ Carlos  │ ◄───────┐      │ 2  │ Michi  │ GATO   │ 1          │
└────┴─────────┘         └──────│ 3  │ Rocky  │ PERRO  │ 2          │
                                └────┴────────┴────────┴────────────┘
   Un usuario ──── tiene muchas ────► mascotas (1 a N)
```

---

## 1. Antes de empezar

Necesitas tener ya configurados **KSP, Hilt y Room** (los pasos de [Hilt](04-hilt.md) y el nivel 1 de [Room](05-room.md)). En resumen, en `app/build.gradle.kts`:

```kotlin
plugins {
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt)
    alias(libs.plugins.androidx.room)
}

room3 {
    schemaDirectory("$projectDir/schemas")
}

dependencies {
    // Hilt
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.androidx.hilt.lifecycle.viewmodel.compose)

    // Room 3
    implementation(libs.androidx.room.runtime)
    ksp(libs.androidx.room.compiler)
    implementation(libs.androidx.sqlite.framework)
}
```

Y la clase `Application` con `@HiltAndroidApp` registrada en el manifest, más `@AndroidEntryPoint` en la `MainActivity`.

### Los archivos que vamos a crear

```
com.example.mascotas/
├── data/
│   ├── local/
│   │   ├── UsuarioEntity.kt
│   │   ├── MascotaEntity.kt
│   │   ├── UsuarioConMascotas.kt   ← la relación
│   │   ├── UsuarioDao.kt
│   │   └── AppDatabase.kt
│   └── UsuarioRepository.kt
├── di/
│   └── DatabaseModule.kt            ← Hilt crea la base de datos
└── ui/
    ├── UsuariosViewModel.kt
    └── UsuariosScreen.kt
```

---

## 2. Las tablas

### `UsuarioEntity.kt`

```kotlin
package com.example.mascotas.data.local

import androidx.room3.Entity
import androidx.room3.PrimaryKey

@Entity(tableName = "usuario")
data class UsuarioEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val nombre: String,
    val email: String,
)
```

### `MascotaEntity.kt`

```kotlin
package com.example.mascotas.data.local

import androidx.room3.ColumnInfo
import androidx.room3.Entity
import androidx.room3.ForeignKey
import androidx.room3.Index
import androidx.room3.PrimaryKey

enum class TipoMascota { PERRO, GATO, OTRO }

@Entity(
    tableName = "mascota",
    foreignKeys = [
        ForeignKey(
            entity = UsuarioEntity::class,
            parentColumns = ["id"],            // columna del usuario
            childColumns = ["usuario_id"],     // columna de la mascota que apunta a él
            onDelete = ForeignKey.CASCADE,     // si borro el usuario, se borran sus mascotas
        )
    ],
    indices = [Index("usuario_id")],
)
data class MascotaEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val nombre: String,
    val tipo: TipoMascota,
    @ColumnInfo(name = "usuario_id") val usuarioId: Long,
)
```

Qué hace cada parte:

| Parte | Para qué |
|---|---|
| `usuarioId` | Guarda **de quién** es la mascota. Es la relación. |
| `ForeignKey` | SQLite no deja guardar una mascota con un `usuario_id` que no existe. |
| `onDelete = CASCADE` | Al borrar a Ana, se borran Luna y Michi solas. |
| `Index("usuario_id")` | Búsquedas rápidas por dueño. Room avisa al compilar si falta. |
| `enum TipoMascota` | Room lo guarda como texto (`"PERRO"`) sin convertidor. |

---

## 3. La relación: usuario con sus mascotas

Una `data class` normal (**no** es `@Entity`, no crea tabla). Sirve para leer un usuario **junto** con su lista de mascotas.

### `UsuarioConMascotas.kt`

```kotlin
package com.example.mascotas.data.local

import androidx.room3.Embedded
import androidx.room3.Relation

data class UsuarioConMascotas(
    @Embedded val usuario: UsuarioEntity,
    @Relation(
        parentColumns = ["id"],            // id del usuario…
        entityColumns = ["usuario_id"],    // …igual al usuario_id de la mascota
    )
    val mascotas: List<MascotaEntity>,
)
```

- `@Embedded`: las columnas del usuario (`id`, `nombre`, `email`).
- `@Relation`: "trae todas las `MascotaEntity` cuyo `usuario_id` sea el `id` de este usuario".
- En Room 3 van en **listas** (`parentColumns = [...]`). En tutoriales viejos de Room 2 verás `parentColumn = "id"` en singular.

---

## 4. El DAO: las consultas

### `UsuarioDao.kt`

```kotlin
package com.example.mascotas.data.local

import androidx.room3.Dao
import androidx.room3.Delete
import androidx.room3.Insert
import androidx.room3.Query
import androidx.room3.Transaction
import kotlinx.coroutines.flow.Flow

@Dao
interface UsuarioDao {

    // ---- Escribir (suspend: se llaman una vez) ----
    @Insert
    suspend fun insertarUsuario(usuario: UsuarioEntity): Long   // devuelve el id nuevo

    @Insert
    suspend fun insertarMascota(mascota: MascotaEntity): Long

    @Delete
    suspend fun borrarUsuario(usuario: UsuarioEntity)

    @Delete
    suspend fun borrarMascota(mascota: MascotaEntity)

    // ---- Leer (Flow: avisan solos cuando algo cambia) ----
    @Transaction
    @Query("SELECT * FROM usuario ORDER BY nombre")
    fun observarUsuariosConMascotas(): Flow<List<UsuarioConMascotas>>

    @Transaction
    @Query("SELECT * FROM usuario WHERE id = :id")
    fun observarUsuario(id: Long): Flow<UsuarioConMascotas?>
}
```

- `suspend` para escribir, `Flow` para leer: si insertas una mascota, la lista en pantalla se actualiza sola.
- `@Transaction` es **obligatorio** en las consultas con `@Relation`: Room hace dos consultas (usuarios y luego mascotas) y así se leen juntas, sin cambios en medio.
- Solo escribes `SELECT * FROM usuario`: Room busca las mascotas por su cuenta.

### Consultas simples, sin relación

No siempre necesitas las mascotas. Si devuelves directamente una `@Entity`, es una consulta normal a **una sola tabla** y **no** lleva `@Transaction`. Puedes añadirlas al mismo `UsuarioDao`:

```kotlin
// Solo usuarios (sin cargar sus mascotas)
@Query("SELECT * FROM usuario ORDER BY nombre")
fun observarUsuarios(): Flow<List<UsuarioEntity>>

// Solo mascotas (todas)
@Query("SELECT * FROM mascota ORDER BY nombre")
fun observarMascotas(): Flow<List<MascotaEntity>>

// Solo las mascotas de un usuario
@Query("SELECT * FROM mascota WHERE usuario_id = :usuarioId")
fun observarMascotasDe(usuarioId: Long): Flow<List<MascotaEntity>>

// Usuarios que NO tienen ninguna mascota
@Query("""
    SELECT * FROM usuario
    WHERE NOT EXISTS (SELECT 1 FROM mascota WHERE mascota.usuario_id = usuario.id)
""")
fun observarUsuariosSinMascotas(): Flow<List<UsuarioEntity>>
```

| Devuelve | ¿`@Transaction`? | Por qué |
|---|---|---|
| `List<UsuarioEntity>` o `List<MascotaEntity>` | No | Una sola consulta a una sola tabla |
| `List<UsuarioConMascotas>` | **Sí** | Room hace dos consultas (usuarios y luego mascotas) |
| `@Insert`, `@Update`, `@Delete` | No | Ya van en transacción solos |

La `ForeignKey` **no obliga** a usar `@Transaction`: solo protege los datos al escribir (no deja una mascota sin dueño y borra en cascada). Para leer, puedes consultar cada tabla por separado como en cualquier otra.

`NOT EXISTS (...)` significa "que no exista ninguna mascota cuyo `usuario_id` sea el de este usuario". Es la forma más clara de preguntar "usuarios sin mascotas".

---

## 5. La base de datos

### `AppDatabase.kt`

```kotlin
package com.example.mascotas.data.local

import androidx.room3.Database
import androidx.room3.RoomDatabase

@Database(
    entities = [UsuarioEntity::class, MascotaEntity::class],
    version = 1,
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun usuarioDao(): UsuarioDao
}
```

Fíjate: **no** tiene `companion object` ni `getInstance()`. De crearla se encarga Hilt.

---

## 6. Hilt crea la base de datos

### `di/DatabaseModule.kt`

```kotlin
package com.example.mascotas.di

import android.content.Context
import androidx.room3.Room
import androidx.sqlite.driver.AndroidSQLiteDriver
import com.example.mascotas.data.local.AppDatabase
import com.example.mascotas.data.local.UsuarioDao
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
        Room.databaseBuilder<AppDatabase>(context, "mascotas.db")
            .setDriver(AndroidSQLiteDriver())
            .setQueryCoroutineContext(Dispatchers.IO)
            .build()

    @Provides
    fun provideUsuarioDao(db: AppDatabase): UsuarioDao = db.usuarioDao()
}
```

Línea por línea:

| Código | Qué significa |
|---|---|
| `@Module` + `@InstallIn(SingletonComponent::class)` | "Aquí le explico a Hilt cómo crear cosas que viven toda la app". |
| `@Provides` | "Esta función sabe crear un `AppDatabase`". |
| `@Singleton` | Crea **una sola** base de datos y la reutiliza siempre. |
| `@ApplicationContext` | El contexto de la app (nunca el de una Activity, que muere al girar). |
| `provideUsuarioDao(db)` | Hilt ve que necesita un `AppDatabase`, usa la función de arriba y le pide el DAO. |

Con esto, cualquier clase puede pedir un `UsuarioDao` en su constructor y Hilt se lo da.

---

## 7. El repositorio

Es el único que habla con Room. El ViewModel no sabe que existe un DAO.

### `UsuarioRepository.kt`

```kotlin
package com.example.mascotas.data

import com.example.mascotas.data.local.MascotaEntity
import com.example.mascotas.data.local.TipoMascota
import com.example.mascotas.data.local.UsuarioConMascotas
import com.example.mascotas.data.local.UsuarioDao
import com.example.mascotas.data.local.UsuarioEntity
import kotlinx.coroutines.flow.Flow
import javax.inject.Inject

class UsuarioRepository @Inject constructor(
    private val dao: UsuarioDao,          // ← Hilt lo trae del DatabaseModule
) {
    val usuarios: Flow<List<UsuarioConMascotas>> = dao.observarUsuariosConMascotas()

    // Consultas simples, para cuando no necesitas la relación
    val soloUsuarios: Flow<List<UsuarioEntity>> = dao.observarUsuarios()
    val soloMascotas: Flow<List<MascotaEntity>> = dao.observarMascotas()
    val usuariosSinMascotas: Flow<List<UsuarioEntity>> = dao.observarUsuariosSinMascotas()

    suspend fun crearUsuario(nombre: String, email: String): Long =
        dao.insertarUsuario(UsuarioEntity(nombre = nombre, email = email))

    suspend fun agregarMascota(usuarioId: Long, nombre: String, tipo: TipoMascota) {
        dao.insertarMascota(MascotaEntity(nombre = nombre, tipo = tipo, usuarioId = usuarioId))
    }

    suspend fun borrarUsuario(usuario: UsuarioEntity) = dao.borrarUsuario(usuario)
}
```

`@Inject constructor(...)`: Hilt sabe crear esta clase solo, sin módulo, porque ve qué necesita y ya sabe crear un `UsuarioDao`.

---

## 8. El ViewModel

### `ui/UsuariosViewModel.kt`

```kotlin
package com.example.mascotas.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.mascotas.data.UsuarioRepository
import com.example.mascotas.data.local.TipoMascota
import com.example.mascotas.data.local.UsuarioConMascotas
import com.example.mascotas.data.local.UsuarioEntity
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class UsuariosViewModel @Inject constructor(
    private val repository: UsuarioRepository,
) : ViewModel() {

    // Room avisa con un Flow → lo convertimos en estado para la pantalla
    val usuarios: StateFlow<List<UsuarioConMascotas>> = repository.usuarios.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = emptyList(),
    )

    fun crearUsuario(nombre: String, email: String) {
        viewModelScope.launch { repository.crearUsuario(nombre, email) }
    }

    fun agregarMascota(usuarioId: Long, nombre: String, tipo: TipoMascota) {
        viewModelScope.launch { repository.agregarMascota(usuarioId, nombre, tipo) }
    }

    fun borrarUsuario(usuario: UsuarioEntity) {
        viewModelScope.launch { repository.borrarUsuario(usuario) }
    }
}
```

- No hace falta actualizar la lista a mano después de insertar: el `Flow` de Room emite solo y `usuarios` cambia.
- Es el patrón `stateIn` que vimos en [ViewModel](02-viewmodel.md).

---

## 9. La pantalla

### `ui/UsuariosScreen.kt`

```kotlin
package com.example.mascotas.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.mascotas.data.local.TipoMascota
import com.example.mascotas.data.local.UsuarioConMascotas

@Composable
fun UsuariosRoute(vm: UsuariosViewModel = hiltViewModel()) {
    val usuarios by vm.usuarios.collectAsStateWithLifecycle()

    UsuariosScreen(
        usuarios = usuarios,
        onNuevoUsuario = { vm.crearUsuario("Ana", "ana@correo.com") },
        onNuevaMascota = { id -> vm.agregarMascota(id, "Luna", TipoMascota.PERRO) },
    )
}

@Composable
fun UsuariosScreen(
    usuarios: List<UsuarioConMascotas>,
    onNuevoUsuario: () -> Unit,
    onNuevaMascota: (Long) -> Unit,
) {
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Button(onClick = onNuevoUsuario) { Text("Añadir usuario de prueba") }

        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(usuarios, key = { it.usuario.id }) { item ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text(item.usuario.nombre, style = MaterialTheme.typography.titleMedium)
                        Text("${item.mascotas.size} mascotas")

                        item.mascotas.forEach { mascota ->
                            Text("• ${mascota.nombre} (${mascota.tipo})")
                        }

                        TextButton(onClick = { onNuevaMascota(item.usuario.id) }) {
                            Text("Añadir mascota")
                        }
                    }
                }
            }
        }
    }
}
```

- `UsuariosRoute` habla con el ViewModel. `UsuariosScreen` solo recibe datos y eventos, así puedes verla en Preview.
- `hiltViewModel()`, **no** `viewModel()`: si no, la app falla al crear el ViewModel.
- Los nombres "Ana" y "Luna" están fijos para probar rápido. En el ejercicio 2 los cambias por campos de texto.

---

## 10. Cómo encaja todo

```
UsuariosScreen ──(clic)──► UsuariosViewModel ──► UsuarioRepository ──► UsuarioDao ──► mascotas.db
      ▲                         │                       │
      └── StateFlow ◄───────────┘ ◄────── Flow ◄────────┘

Hilt crea: AppDatabase (1 vez) → UsuarioDao → UsuarioRepository → UsuariosViewModel
```

Tú nunca escribes `AppDatabase(...)`, `UsuarioRepository(...)` ni `UsuariosViewModel(...)`. Cada clase **pide** lo que necesita en su constructor y Hilt se lo entrega.

---

## Errores comunes

- **Olvidar `@Transaction`** en la consulta con `@Relation`: Room avisa al compilar.
- **Insertar una mascota con un `usuarioId` que no existe**: falla por la `ForeignKey` (`FOREIGN KEY constraint failed`). Crea primero el usuario y usa el id que devuelve `insertarUsuario`.
- **Usar `viewModel()` en vez de `hiltViewModel()`**: la app se cierra al abrir la pantalla.
- **Pasar el contexto de la Activity** a la base de datos: usa `@ApplicationContext`.
- **Cambiar una tabla y no subir `version`**: la app se cierra. Mientras practicas, desinstala la app o sube `version` (ver nivel 7 de [Room](05-room.md)).
- **Falta `@HiltAndroidApp` o `@AndroidEntryPoint`**: Hilt no puede inyectar nada.

---

## Ejercicios

1. Añade un botón "Borrar" en cada usuario y comprueba con el **App Inspection → Database Inspector** que sus mascotas también desaparecen (por el `CASCADE`).
2. Cambia los datos fijos por un formulario: dos `OutlinedTextField` (nombre y email) para el usuario.
3. Añade a `UsuarioDao` una consulta que cuente las mascotas de cada tipo: `SELECT tipo, COUNT(*) AS total FROM mascota GROUP BY tipo`.
4. Haz una pantalla de detalle que use `observarUsuario(id)` y muestre solo las mascotas de ese usuario.
5. **Reto:** al crear un usuario nuevo, añádele automáticamente una mascota en la misma operación con `@Transaction` (pista: una función `suspend` con cuerpo en el DAO que llame a `insertarUsuario` y luego a `insertarMascota` con el id devuelto).

---

## Fuentes

- [Definir relaciones entre objetos (Room)](https://developer.android.com/training/data-storage/room/relationships)
- [Relaciones uno a muchos](https://developer.android.com/training/data-storage/room/relationships/one-to-many)
- [Room 3](https://developer.android.com/jetpack/androidx/releases/room3)
- [Inyección de dependencias con Hilt](https://developer.android.com/training/dependency-injection/hilt-android)
