# HTTP con Android: Retrofit desde cero

> Módulo 1 · Sin arquitectura todavía (nada de ViewModel, repositorio ni inyección de dependencias).
> La idea es ver **la pieza Retrofit sola**, entender cada línea, y después (en otro módulo) moverla a su capa.

Ejemplo de todo el módulo: buscar **recetas** en una API pública y gratuita de cocina,
[TheMealDB](https://www.themealdb.com/api.php). No necesita clave ni registro.

---

## 0. Teoría mínima: ¿qué es una petición HTTP?

Tu app le pide algo a un servidor y el servidor responde. Una petición tiene:

| Parte | Ejemplo | Qué significa |
|---|---|---|
| **Método** | `GET` | Qué quieres hacer. `GET` = leer, `POST` = crear/enviar, `PUT`/`PATCH` = modificar, `DELETE` = borrar |
| **URL** | `https://www.themealdb.com/api/json/v1/1/search.php?s=chicken` | A dónde va |
| ↳ URL base | `https://www.themealdb.com/api/json/v1/1/` | La parte que se repite en todas las peticiones |
| ↳ Endpoint | `search.php` | La "ruta" concreta |
| ↳ Query | `?s=chicken` | Parámetros `clave=valor` después del `?` |
| **Cuerpo (body)** | `{"nombre": "Ajiaco"}` | Datos que envías (solo en POST/PUT/PATCH) |

Y la respuesta trae:

- **Código de estado**: `200` = OK, `201` = creado, `400` = la petición está mal, `401` = sin permiso, `404` = no existe, `500` = el servidor falló.
- **Cuerpo**: normalmente **JSON**, texto con esta forma:

```json
{
  "meals": [
    { "idMeal": "52795", "strMeal": "Chicken Handi", "strCategory": "Chicken", "strArea": "Indian", "strMealThumb": "https://..." },
    { "idMeal": "52796", "strMeal": "Chicken Alfredo Primavera", "strCategory": "Chicken", "strArea": "Italian", "strMealThumb": "https://..." }
  ]
}
```

`{ }` = un objeto (en Kotlin, una `data class`), `[ ]` = una lista (`List<...>`).

> Pruébalo: abre esa URL en el navegador del computador y verás el JSON real.

---

## 1. ¿Qué es Retrofit y por qué no hacerlo "a mano"?

Hacer HTTP a mano implica abrir la conexión, armar la URL, leer bytes, convertir el texto JSON a objetos, manejar hilos… Retrofit hace todo eso por ti. Tú solo **describes** la API con una interfaz de Kotlin y anotaciones, y Retrofit genera el código que hace la llamada.

Tres piezas trabajan juntas:

```
Tu código ──► Interfaz (RecetasApi) ──► Retrofit ──► OkHttp ──► Internet
                                           │
Tu código ◄── data class (Receta) ◄── Converter (kotlinx.serialization) ◄── JSON
```

- **Retrofit**: lee tu interfaz y sabe qué URL armar y qué tipo devolver.
- **OkHttp**: la librería que de verdad envía los bytes por la red. Viene incluida con Retrofit, no la agregas tú.
- **Converter**: traduce JSON ⇄ `data class`. Retrofit sin converter no sabe leer JSON. Hoy se usa **kotlinx.serialization** (de JetBrains, pensada para Kotlin). Gson es la opción vieja que verás en tutoriales antiguos: funciona, pero ignora la nulabilidad de Kotlin y usa reflexión.

> Ojo con el nombre: kotlinx.serialization **también se conecta como converter**. Lo que cambia es *cuál* converter: `converter-kotlinx-serialization` en vez de `converter-gson`. Desde Retrofit 2.10 ese converter es oficial de Square.

---

## 2. Importarlo

### 2.1 `gradle/libs.versions.toml`

Tu proyecto usa el catálogo de versiones (igual que hiciste con DataStore). Agrega:

Miré tu `libs.versions.toml` (sin cambiar nada): ya tienes el **plugin** de serialización (`jetbrains-kotlin-serialization`, aplicado en `app/build.gradle.kts` para Navigation 3) y `kotlinx-serialization-core` 1.9.0. Te faltan solo tres cosas:

```toml
[versions]
# ...lo que ya tienes...
retrofit = "3.0.0"

[libraries]
# ...lo que ya tienes...
retrofit = { group = "com.squareup.retrofit2", name = "retrofit", version.ref = "retrofit" }
retrofit-converter-kotlinx-serialization = { group = "com.squareup.retrofit2", name = "converter-kotlinx-serialization", version.ref = "retrofit" }
kotlinx-serialization-json = { module = "org.jetbrains.kotlinx:kotlinx-serialization-json", version.ref = "kotlinxSerializationCore" }
```

- `[versions]`: la versión de Retrofit, escrita **una sola vez**. Retrofit y su converter usan la misma (`version.ref = "retrofit"`), así nunca quedan desalineadas.
- `[libraries]`: le das un nombre corto a cada dependencia. `group` + `name` + versión = la coordenada `com.squareup.retrofit2:retrofit:3.0.0`.
- **`kotlinx-serialization-json`**: `core` (lo que ya tienes) trae las anotaciones, pero el lector de **JSON** (`Json`) está en este artefacto. Reutiliza tu versión `kotlinxSerializationCore` (1.9.0).
- **El plugin** es lo que hace funcionar `@Serializable`: genera en tiempo de compilación el código que lee y escribe cada clase (sin reflexión, por eso es más rápido que Gson). Ya lo tienes, no lo agregues otra vez.
- Detalle: tu plugin está en `2.2.21` y Kotlin en `2.2.10`. Lo normal es que el plugin use **la misma versión que Kotlin** (`version.ref = "kotlin"`). Si compila, déjalo; si Gradle se queja, iguálalos.
- Si Android Studio te sugiere otra versión de Retrofit 2.11.x o 3.x, cualquiera funciona igual.

### 2.2 `app/build.gradle.kts` (el del módulo **app**, no el de la raíz)

```kotlin
dependencies {
    // ...lo que ya tienes...
    implementation(libs.retrofit)
    implementation(libs.retrofit.converter.kotlinx.serialization)
    implementation(libs.kotlinx.serialization.json)
}
```

- Los guiones del `.toml` se vuelven puntos: `retrofit-converter-kotlinx-serialization` → `libs.retrofit.converter.kotlinx.serialization`.
- El bloque `plugins { alias(libs.plugins.jetbrains.kotlin.serialization) }` arriba del archivo ya lo tienes. En un proyecto nuevo tendrías que agregarlo; sin él, `@Serializable` no hace nada y falla en ejecución.
- Pulsa **Sync Now** (barra amarilla arriba). Si no sincronizas, los `import` salen en rojo.

### 2.3 Permiso de Internet: `app/src/main/AndroidManifest.xml`

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />

    <application ...>
        ...
    </application>
</manifest>
```

- Va **fuera** de `<application>`, directamente dentro de `<manifest>`.
- Es un permiso "normal": no hay que pedírselo al usuario con un diálogo, basta con declararlo.
- Sin esta línea la app falla con `SecurityException: Permission denied (missing INTERNET permission?)`.

---

## 3. Los modelos: de JSON a `data class`

Miras el JSON y lo copias a Kotlin, objeto por objeto, de afuera hacia adentro.

Archivo sugerido: `model/Receta.kt`

```kotlin
package com.example.tatisnelaexcercise.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

// El objeto de afuera: { "meals": [ ... ] }
@Serializable
data class RecetasResponse(
    @SerialName("meals") val recetas: List<Receta>? = null
)

// Cada elemento de la lista
@Serializable
data class Receta(
    @SerialName("idMeal") val id: String,
    @SerialName("strMeal") val nombre: String,
    @SerialName("strCategory") val categoria: String? = null,
    @SerialName("strArea") val pais: String? = null,
    @SerialName("strMealThumb") val fotoUrl: String? = null
)
```

Parte por parte:

- **`RecetasResponse`**: el JSON empieza con `{ "meals": [...] }`, o sea, un objeto con una propiedad que es lista. Por eso necesitas esta clase "envoltorio", no puedes devolver `List<Receta>` directo.
- **`@Serializable`**: le dice al plugin "genera el código para leer/escribir esta clase desde JSON". Va en **cada** clase que aparezca en el JSON, también en las de adentro (`Receta`). Si se te olvida en una, falla con `Serializer for class 'Receta' is not found`.
- **`@SerialName("meals")`**: el nombre **exacto** de la clave en el JSON. Gracias a esto puedes llamar a tu propiedad como quieras (`recetas`). Sin la anotación, la propiedad tendría que llamarse igual que la clave (`meals`, `strMeal`…). (En Gson esta anotación se llamaba `@SerializedName`.)
- **Solo declaras los campos que te interesan.** El JSON real trae ~50 campos por receta (`strInstructions`, `strIngredient1`…). Por defecto kotlinx.serialization **falla** si llega una clave que tu clase no tiene; por eso en el paso 5 configuramos `ignoreUnknownKeys = true`.
- **`List<Receta>?` con `?`**: cuando la búsqueda no encuentra nada, TheMealDB responde `{"meals": null}`. Sin el `?`, la conversión falla con `SerializationException`.
- **`= null` (valor por defecto)**: si una clave **no viene** en el JSON y la propiedad no tiene valor por defecto, falla con `MissingFieldException`. Con `= null` (o `= ""`, `= 0`…) usa ese valor.

> ✅ Diferencia clave con Gson: kotlinx.serialization **sí respeta** la nulabilidad de Kotlin. Si declaras `val nombre: String` y llega `null`, te avisa con un error claro en el momento de convertir, en vez de meter un `null` escondido que explota después. Regla práctica: `?` + `= null` en todo lo que no estés seguro de que siempre llega.

---

## 4. La interfaz: describir la API

Archivo sugerido: `network/RecetasApi.kt`

```kotlin
package com.example.tatisnelaexcercise.network

import com.example.tatisnelaexcercise.model.RecetasResponse
import retrofit2.http.GET
import retrofit2.http.Query

interface RecetasApi {

    // GET https://www.themealdb.com/api/json/v1/1/search.php?s={nombre}
    @GET("search.php")
    suspend fun buscarRecetas(@Query("s") nombre: String): RecetasResponse

    // GET https://www.themealdb.com/api/json/v1/1/random.php
    @GET("random.php")
    suspend fun recetaAleatoria(): RecetasResponse
}
```

Parte por parte:

- **`interface`**: tú **no** implementas estas funciones. Retrofit crea la implementación por ti en el paso 5.
- **`@GET("search.php")`**: método HTTP + endpoint. Se pega a la URL base. Hay `@POST`, `@PUT`, `@PATCH`, `@DELETE` igual.
- **`@Query("s") nombre: String`**: agrega `?s=valor` a la URL. Si llamas `buscarRecetas("arepa")`, la URL queda `.../search.php?s=arepa`. Varios `@Query` se unen con `&`.
- **`suspend`**: la llamada tarda (va a internet), así que es una función suspendida, como las que ya conoces. Retrofit hace la petición en un hilo de fondo él solo, **no necesitas `withContext(Dispatchers.IO)`**. Solo tienes que llamarla desde una corrutina.
- **Tipo de retorno `RecetasResponse`**: le dice a Retrofit "convierte el JSON de respuesta a esta clase" (usando kotlinx.serialization).

Otras anotaciones que verás en otras APIs (no las usa este ejemplo):

```kotlin
// Parte de la ruta: GET .../platos/7
@GET("platos/{id}")
suspend fun plato(@Path("id") id: Int): Plato

// Enviar un objeto como JSON en el cuerpo: POST .../pedidos
@POST("pedidos")
suspend fun crearPedido(@Body pedido: Pedido): Pedido

// Cabecera, por ejemplo un token
@GET("perfil")
suspend fun perfil(@Header("Authorization") token: String): Usuario
```

---

## 5. Crear el objeto Retrofit

Archivo sugerido: `network/RetrofitClient.kt`

```kotlin
package com.example.tatisnelaexcercise.network

import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

object RetrofitClient {

    private const val BASE_URL = "https://www.themealdb.com/api/json/v1/1/"

    private val json = Json {
        ignoreUnknownKeys = true
    }

    private val retrofit: Retrofit = Retrofit.Builder()
        .baseUrl(BASE_URL)
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()

    val recetasApi: RecetasApi = retrofit.create(RecetasApi::class.java)
}
```

Parte por parte:

- **`object`**: una sola instancia en toda la app (como la regla de DataStore: una instancia por archivo). Crear Retrofit es costoso y OkHttp reutiliza conexiones, así que no se crea uno por llamada. Además un `object` se inicializa la primera vez que lo usas, no al abrir la app.
- **`BASE_URL`**: **tiene que terminar en `/`**. Si no, Retrofit lanza `IllegalArgumentException: baseUrl must end in /` al arrancar.
- **`https`**: Android bloquea `http://` (sin la s) por defecto. Si una API solo tiene `http`, verás `CLEARTEXT communication not permitted`.
- **`Retrofit.Builder()`**: patrón builder, vas configurando con `.algo()` y terminas con `.build()`.
- **`Json { ignoreUnknownKeys = true }`**: crea el lector de JSON con tu configuración. `ignoreUnknownKeys` = "si llegan claves que mis clases no tienen, ignóralas". Casi siempre lo quieres, porque las APIs traen más campos de los que usas (y pueden agregar campos nuevos mañana sin avisarte). Otras opciones útiles: `coerceInputValues = true` (si llega `null` en un campo no nulo con valor por defecto, usa el valor por defecto) y `prettyPrint` (solo para depurar).
- **`json.asConverterFactory(...)`**: convierte ese `Json` en un converter que Retrofit entiende. Es una función de extensión que viene en `converter-kotlinx-serialization`.
- **`"application/json".toMediaType()`**: el tipo de contenido. Retrofit lo usa como cabecera `Content-Type` cuando **envías** un `@Body` (en un POST). `toMediaType()` es de OkHttp; el import es `okhttp3.MediaType.Companion.toMediaType`.
- **`.addConverterFactory(...)`**: conecta el converter. Sin esto, Retrofit no sabe convertir a `RecetasResponse` y falla con `Unable to create converter`.
- **`retrofit.create(RecetasApi::class.java)`**: aquí ocurre la "magia". Retrofit lee las anotaciones de tu interfaz y te devuelve un objeto que la implementa. `::class.java` es la forma de pasarle "la clase" como valor.

---

## 6. Llamarlo desde la pantalla

Sin ViewModel todavía, lo llamamos directo desde Compose con `LaunchedEffect`, que ya conoces.

Archivo sugerido: `Screen/RecetasScreen.kt`

```kotlin
package com.example.tatisnelaexcercise.Screen

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.tatisnelaexcercise.model.Receta
import com.example.tatisnelaexcercise.network.RetrofitClient
import kotlinx.serialization.SerializationException
import retrofit2.HttpException
import java.io.IOException

// Los 3 estados posibles de la pantalla (lo mismo que viste con sealed interface)
sealed interface RecetasEstado {
    data object Cargando : RecetasEstado
    data class Exito(val recetas: List<Receta>) : RecetasEstado
    data class Error(val mensaje: String) : RecetasEstado
}

@Composable
fun RecetasScreen() {
    var texto by remember { mutableStateOf("") }          // lo que escribe el usuario
    var busqueda by remember { mutableStateOf("chicken") } // lo que de verdad se busca
    var estado by remember { mutableStateOf<RecetasEstado>(RecetasEstado.Cargando) }

    // Se ejecuta al entrar y cada vez que cambia "busqueda"
    LaunchedEffect(busqueda) {
        estado = RecetasEstado.Cargando
        estado = try {
            val respuesta = RetrofitClient.recetasApi.buscarRecetas(busqueda)
            RecetasEstado.Exito(respuesta.recetas ?: emptyList())
        } catch (e: IOException) {
            RecetasEstado.Error("Sin conexión. Revisa tu internet.")
        } catch (e: HttpException) {
            RecetasEstado.Error("El servidor respondió ${e.code()}")
        } catch (e: SerializationException) {
            RecetasEstado.Error("La respuesta no tiene la forma esperada")
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = texto,
                onValueChange = { texto = it },
                label = { Text("Buscar receta") },
                modifier = Modifier.weight(1f)
            )
            Spacer(Modifier.width(8.dp))
            Button(onClick = { busqueda = texto }) { Text("Buscar") }
        }

        Spacer(Modifier.height(16.dp))

        when (val e = estado) {
            RecetasEstado.Cargando -> CircularProgressIndicator()
            is RecetasEstado.Error -> Text(e.mensaje, color = MaterialTheme.colorScheme.error)
            is RecetasEstado.Exito -> {
                if (e.recetas.isEmpty()) {
                    Text("No encontré recetas con \"$busqueda\"")
                } else {
                    LazyColumn {
                        items(e.recetas, key = { it.id }) { receta ->
                            ListItem(
                                headlineContent = { Text(receta.nombre) },
                                supportingContent = { Text("${receta.categoria ?: "-"} · ${receta.pais ?: "-"}") }
                            )
                            HorizontalDivider()
                        }
                    }
                }
            }
        }
    }
}
```

Parte por parte:

- **`texto` vs `busqueda`**: `texto` cambia con cada letra; `busqueda` solo cuando pulsas el botón. Si usaras `texto` como clave del `LaunchedEffect`, harías una petición por cada letra.
- **`LaunchedEffect(busqueda)`**: lanza una corrutina. Cuando `busqueda` cambia, **cancela** la anterior y lanza otra. Si pulsas "Buscar" dos veces rápido, la primera petición se cancela sola (Retrofit cancela también la llamada de red).
- **`estado = RecetasEstado.Cargando`**: primero muestras el spinner.
- **`RetrofitClient.recetasApi.buscarRecetas(busqueda)`**: aquí la corrutina se **suspende** mientras viaja la petición. El hilo principal queda libre (la UI no se congela). Cuando llega la respuesta, la corrutina continúa en el hilo principal con el resultado ya convertido.
- **`estado = try { ... } catch ...`**: en Kotlin `try` es una expresión: devuelve el valor de la última línea del bloque que se ejecutó.
- **`respuesta.recetas ?: emptyList()`**: si el servidor mandó `"meals": null`, usamos lista vacía.
- **`catch (e: IOException)`**: fallos de **red**: sin internet, servidor caído, se cortó la conexión, timeout.
- **`catch (e: HttpException)`**: el servidor **sí respondió**, pero con un código de error (404, 500…). Con una función `suspend` que devuelve el modelo directo, Retrofit lanza esta excepción para cualquier código que no sea 2xx.
- **`catch (e: SerializationException)`**: el servidor respondió 200, pero el JSON no encaja con tus `data class` (falta un campo obligatorio, llegó `null` donde no lo aceptas, objeto donde esperabas lista…).
- **No atrapamos `Exception` en general**: así no nos tragamos la `CancellationException` (la regla que ya aprendiste con corrutinas).
- **`when (val e = estado)`**: guardamos el estado en una variable local para que el smart cast funcione (`e.recetas`, `e.mensaje`).
- **`key = { it.id }`**: ayuda a `LazyColumn` a saber qué elemento es cuál.

### Para probarlo

Llama `RecetasScreen()` donde te quede cómodo: dentro del `setContent { TatisNelaExcerciseTheme { ... } }` de `MainActivity` de forma temporal, o como una ruta nueva en `AppNavigation`. El emulador usa el internet del computador.

---

## 7. El recorrido completo de una llamada

1. Pulsas **Buscar** → `busqueda = "arepa"`.
2. `LaunchedEffect` ve la clave nueva → cancela lo anterior → lanza una corrutina.
3. Llamas `buscarRecetas("arepa")` en el objeto que creó `retrofit.create(...)`.
4. Retrofit lee `@GET("search.php")` + `@Query("s")` y arma `https://www.themealdb.com/api/json/v1/1/search.php?s=arepa`.
5. OkHttp envía la petición en un hilo de fondo; tu corrutina queda suspendida.
6. Llega la respuesta: código `200` y un JSON.
7. kotlinx.serialization convierte el JSON en `RecetasResponse` usando las `@SerialName` (con el código que generó el plugin al compilar).
8. La corrutina se reanuda en el hilo principal con el objeto → `estado = Exito(...)`.
9. Compose ve que `estado` cambió y redibuja la lista.

---

## 8. Errores típicos y qué significan

| Mensaje | Causa |
|---|---|
| `missing INTERNET permission?` | Falta `<uses-permission android:name="android.permission.INTERNET" />` |
| `baseUrl must end in /` | A `BASE_URL` le falta la `/` final |
| `Unable to create converter for class ...` | No agregaste `.addConverterFactory(json.asConverterFactory(...))` |
| `Serializer for class 'X' is not found` | Le falta `@Serializable` a la clase `X`, o el plugin de serialización no está aplicado en `app/build.gradle.kts` |
| `Unresolved reference: Json` | Te falta la dependencia `kotlinx-serialization-json` (con solo `core` no está) |
| `Encountered an unknown key 'strInstructions'` | Falta `ignoreUnknownKeys = true` en tu `Json { }` |
| `MissingFieldException: Field 'strArea' is required` | La clave no vino en el JSON y la propiedad no tiene valor por defecto: ponle `= null` |
| `CLEARTEXT communication ... not permitted` | La URL es `http://`, usa `https://` |
| `UnknownHostException` (es una `IOException`) | Sin internet o la URL está mal escrita |
| `HTTP 404` (`HttpException`) | El endpoint no existe: revisa el texto de `@GET` |
| `SerializationException: Expected JsonObject, but had JsonArray` | Tu `data class` no coincide con la forma del JSON (pusiste objeto donde hay lista, o al revés) |
| `Unexpected JSON token ... Expected string literal but 'null' literal was found` | El JSON trajo `null` y declaraste el campo no nulo: ponle `?` |
| `NetworkOnMainThreadException` | Llamaste algo de red sin `suspend` desde el hilo principal (con funciones `suspend` de Retrofit no pasa) |

---

## 9. Extra opcional: ver las peticiones en Logcat

Muy útil para aprender. Agrega el interceptor de logs de OkHttp:

```toml
# libs.versions.toml
[versions]
okhttp = "4.12.0"

[libraries]
okhttp-logging = { group = "com.squareup.okhttp3", name = "logging-interceptor", version.ref = "okhttp" }
```

```kotlin
// app/build.gradle.kts
implementation(libs.okhttp.logging)
```

```kotlin
// RetrofitClient.kt
private val logging = HttpLoggingInterceptor().apply {
    level = HttpLoggingInterceptor.Level.BODY   // URL, código y JSON completo
}

private val okHttp = OkHttpClient.Builder()
    .addInterceptor(logging)
    .build()

private val retrofit: Retrofit = Retrofit.Builder()
    .baseUrl(BASE_URL)
    .client(okHttp)                              // ← usa nuestro OkHttp
    .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
    .build()
```

Filtra Logcat por `okhttp` y verás `--> GET https://...` y `<-- 200 OK` con el JSON. (Si Gradle se queja de la versión de OkHttp, usa la que traiga tu versión de Retrofit.)

---

## 10. Resumen de una línea por pieza

- **Dependencias** (`retrofit` + `converter-kotlinx-serialization` + `kotlinx-serialization-json`) + **plugin** de serialización → traen la librería y generan el código de cada `@Serializable`.
- **Permiso INTERNET** → Android deja salir a la red.
- **`@Serializable data class` + `@SerialName`** → la forma del JSON en Kotlin.
- **`Json { ignoreUnknownKeys = true }` + `asConverterFactory`** → conecta kotlinx.serialization con Retrofit.
- **Interfaz con `@GET`/`@Query` y `suspend`** → describe cada endpoint.
- **`Retrofit.Builder().baseUrl().addConverterFactory().build().create()`** → crea el objeto que hace las llamadas.
- **`LaunchedEffect` + `try/catch`** → lo llama en una corrutina y maneja Cargando / Éxito / Error.

---

## 11. Ejercicios

**Ejercicio 1: Sorpréndeme.** Agrega un botón "Sorpréndeme" que use `recetaAleatoria()` (ya está en la interfaz). Pista: el endpoint devuelve la misma forma `{"meals": [ ... ]}` con una sola receta. ¿Cómo disparas un `LaunchedEffect` cada vez que pulsas el botón aunque nada más cambie? (piensa en un contador como clave).

**Ejercicio 2: Categorías.** El endpoint `categories.php` responde así:

```json
{
  "categories": [
    { "idCategory": "1", "strCategory": "Beef", "strCategoryThumb": "https://...", "strCategoryDescription": "Beef is the culinary name..." }
  ]
}
```

1. Escribe las dos `data class` (envoltorio + categoría) con `@Serializable` y `@SerialName`.
2. Agrega la función a `RecetasApi`.
3. Muestra los nombres en una `LazyColumn`.

**Ejercicio 3: Predice antes de probar.** Escribe qué crees que pasa y luego compruébalo:

1. Quitas la `/` final de `BASE_URL`.
2. Buscas `xyz123` (una receta que no existe).
3. Activas el modo avión del emulador y pulsas Buscar.
4. Cambias `@GET("search.php")` por `@GET("buscar.php")`.
5. Quitas `ignoreUnknownKeys = true` del `Json { }`.
6. Quitas el `= null` de `pais` y la API un día deja de mandar `strArea`.

Cuando los tengas, mándame tus respuestas y el código, y seguimos con el **módulo 2: mover Retrofit a un repositorio + ViewModel** con estados en `StateFlow`, como hiciste con DataStore.


---

# Retrofit con ViewModel (módulo 2)

> En el módulo 1 la corrutina vivía en la pantalla (`LaunchedEffect`). Aquí la movemos al **ViewModel**, que es como se hace en una app real.
> Uso tu propio código de Pokémon (`http/` + `state/PokemonViewModel.kt` + `Screen/HttpScreen.kt`) como base. Lo leí sin cambiar nada.

---

## 0. ¿Por qué mover la corrutina al ViewModel?

| Con `LaunchedEffect` en la UI | Con `viewModelScope` en el ViewModel |
|---|---|
| Si giras el teléfono, la pantalla se recrea y **la petición se repite** | El ViewModel sobrevive a la rotación: la petición se hace **una vez** y el resultado se conserva |
| La pantalla decide cuándo y cómo llamar a la API | La pantalla solo **muestra** el estado y **avisa** eventos (clic en "Reintentar") |
| El estado vive en `remember` | El estado vive en un `StateFlow` (lo que ya usas en `CocinaViewModel`) |

El reparto queda así:

```
HttpScreen  ──(evento: reintentar)──►  PokemonViewModel  ──►  RetrofitClient.pokemonesApi  ──►  PokeAPI
    ▲                                        │
    └──────── StateFlow<UiPokemonState> ◄────┘
```

---

## 1. Lo que encontré en tu código (antes de seguir)

Tu estructura ya está muy bien: `object RetrofitClient`, `Json { ignoreUnknownKeys = true }`, `sealed interface` para el estado, `StateFlow` + `collectAsStateWithLifecycle`. Pero hay **3 cosas que hacen que la app se cierre** al abrir la pantalla:

1. **Falta el permiso de Internet.** Tu `AndroidManifest.xml` no tiene `<uses-permission android:name="android.permission.INTERNET" />`. La llamada lanza `SecurityException`.
2. **`@SerialName("counts")`**: PokeAPI responde `"count"` (sin s). Como `counts: Int` no tiene valor por defecto, kotlinx.serialization lanza `MissingFieldException: Field 'counts' is required`.
3. **No hay `try/catch` en el ViewModel.** Una excepción no atrapada dentro de `viewModelScope.launch` **cierra la app**. Por eso tu estado `Error` nunca se usa: nadie lo asigna.

Y unos detalles de estilo (no rompen nada):

- `private var _UiState` → `private val _uiState` (la referencia nunca cambia; lo que cambia es el valor de adentro). Y en Kotlin las propiedades van en `camelCase`: `uiState`.
- `retrofit.create<PokemonApi>(PokemonApi::class.java)` dice el tipo dos veces. Usa una de las dos: `retrofit.create<PokemonApi>()` (extensión de Kotlin, el import `retrofit2.create` que ya tienes) o `retrofit.create(PokemonApi::class.java)`.
- Los `;` al final de línea sobran en Kotlin.
- `ResposneResultPokemon` → `ResponseResultPokemon` (typo). Si lo renombras, usa **Refactor → Rename** (Shift+F6) para que cambie en todos lados.
- En la pantalla, `state.value as UiPokemonState.Error` se puede evitar con `when (val s = state)` (smart cast, abajo).

---

## 2. El código, archivo por archivo

### 2.1 `AndroidManifest.xml`

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.INTERNET" />

    <application ...>
```

### 2.2 `http/ModelPokemon.kt`

```kotlin
@Serializable
data class ResponsePokemon(
    @SerialName("count") val total: Int = 0,
    val results: List<ResponseResultPokemon> = emptyList()
)

@Serializable
data class ResponseResultPokemon(
    val name: String,
    @SerialName("url") val info: String
)
```

- `@SerialName("count")`: el nombre exacto de la clave. Tu propiedad se puede llamar como quieras (`total`).
- `= 0` y `= emptyList()`: si algún día la clave no viene, usa ese valor en vez de fallar. Con `emptyList()` ya no necesitas `?` ni `?: emptyList()` después.
- Las llaves vacías `{ }` al final de las clases sobran.

### 2.3 `http/RetrofitClient.kt`

```kotlin
object RetrofitClient {

    private const val BASE_URL = "https://pokeapi.co/api/v2/"

    private val json = Json { ignoreUnknownKeys = true }

    private val retrofit: Retrofit = Retrofit.Builder()
        .baseUrl(BASE_URL)
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()

    val pokemonesApi: PokemonApi = retrofit.create()
}
```

- `json` y `retrofit` pasan a `private`: el resto de la app solo necesita `pokemonesApi`. Menos cosas públicas = menos formas de usarlo mal.
- `retrofit.create()`: el tipo lo saca de `val pokemonesApi: PokemonApi`.

### 2.4 `http/PokemonApi.kt` (opcional: elegir cuántos traer)

```kotlin
interface PokemonApi {

    // GET https://pokeapi.co/api/v2/pokemon?limit=20&offset=0
    @GET("pokemon")
    suspend fun getPokemons(
        @Query("limit") limit: Int = 20,
        @Query("offset") offset: Int = 0
    ): ResponsePokemon
}
```

- Con valores por defecto, `getPokemons()` sigue funcionando igual, y `getPokemons(limit = 151)` te trae la primera generación.

### 2.5 `state/PokemonViewModel.kt` ← la parte importante

```kotlin
package com.example.tatisnelaexcercise.state

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.tatisnelaexcercise.http.RetrofitClient
import com.example.tatisnelaexcercise.http.UiPokemonState
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.serialization.SerializationException
import retrofit2.HttpException
import java.io.IOException

class PokemonViewModel : ViewModel() {

    private val _uiState = MutableStateFlow<UiPokemonState>(UiPokemonState.Loading)
    val uiState: StateFlow<UiPokemonState> = _uiState.asStateFlow()

    init {
        cargarPokemones()
    }

    fun cargarPokemones() {
        viewModelScope.launch {
            _uiState.value = UiPokemonState.Loading
            _uiState.value = try {
                val respuesta = RetrofitClient.pokemonesApi.getPokemons()
                UiPokemonState.SuccessFully(respuesta.results)
            } catch (e: IOException) {
                UiPokemonState.Error("Sin conexión. Revisa tu internet.")
            } catch (e: HttpException) {
                UiPokemonState.Error("El servidor respondió ${e.code()}")
            } catch (e: SerializationException) {
                UiPokemonState.Error("La respuesta no tiene la forma esperada")
            }
        }
    }
}
```

Parte por parte:

- **`private val _uiState` / `val uiState`**: el patrón que ya conoces. Solo el ViewModel escribe (`_uiState`); la pantalla solo lee (`uiState`, de tipo `StateFlow`, sin `.value =`).
- **`MutableStateFlow<UiPokemonState>(UiPokemonState.Loading)`**: el tipo va entre `< >` para que el flow acepte cualquier estado de la `sealed interface`, no solo `Loading`.
- **`init { cargarPokemones() }`**: el `init` corre **una vez** cuando se crea el ViewModel. Al girar la pantalla, Compose te devuelve el **mismo** ViewModel, así que no se vuelve a llamar a la API.
- **`fun cargarPokemones()` pública**: la sacamos del `init` para poder llamarla otra vez desde un botón "Reintentar".
- **`viewModelScope.launch`**: corrutina atada a la vida del ViewModel. Si el usuario sale de la pantalla y el ViewModel se destruye, la petición **se cancela sola** (y Retrofit cancela la llamada de red).
- **`_uiState.value = UiPokemonState.Loading`** al inicio: para que al reintentar se vea el spinner otra vez.
- **`_uiState.value = try { ... } catch ...`**: `try` como expresión, igual que en el módulo 1. Aquí uso `.value =` porque reemplazo el estado completo. `update { }` es para cuando el nuevo estado depende del anterior (`update { it.copy(...) }`); aquí no hace falta, aunque también funciona.
- **Los tres `catch`**: red (`IOException`), código de error del servidor (`HttpException`), JSON que no encaja (`SerializationException`). No atrapamos `Exception` para no tragarnos la `CancellationException`.
- **No hace falta `withContext(Dispatchers.IO)`**: las funciones `suspend` de Retrofit ya hacen la red en otro hilo.

### 2.6 `Screen/HttpScreen.kt`

Solo cambia la lectura del estado y el `when` (el `Scaffold` y la `TopAppBar` quedan igual):

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HttpScreen(
    pokemonVM: PokemonViewModel = viewModel(),
    onBack: () -> Unit
) {
    val state by pokemonVM.uiState.collectAsStateWithLifecycle()

    Scaffold(topBar = { /* tu TopAppBar igual */ }) { padding ->
        Surface(modifier = Modifier.padding(padding)) {

            when (val s = state) {
                UiPokemonState.Loading -> Column(
                    modifier = Modifier.fillMaxSize(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    CircularProgressIndicator()
                }

                is UiPokemonState.Error -> Column(
                    modifier = Modifier.fillMaxSize(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Text(s.message)
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = { pokemonVM.cargarPokemones() }) {
                        Text("Reintentar")
                    }
                }

                is UiPokemonState.SuccessFully -> LazyColumn(
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    items(s.pokemones, key = { it.name }) { pokemon ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Text(pokemon.name, modifier = Modifier.padding(16.dp))
                        }
                    }
                }
            }
        }
    }
}
```

Parte por parte:

- **`val state by ...collectAsStateWithLifecycle()`**: con `by` lees `state` directo, sin `.value`. Necesita los imports `androidx.compose.runtime.getValue`.
- **`when (val s = state)`**: guarda el estado en `s`; dentro de cada rama Kotlin ya sabe el tipo (smart cast), así que `s.message` y `s.pokemones` funcionan sin `as`.
- **`UiPokemonState.Loading` sin `is`**: es un `data object`, una sola instancia, así que se compara directo. Con `is` también funciona.
- **`pokemonVM.cargarPokemones()`**: la pantalla **avisa** el evento; no lanza corrutinas ni toca Retrofit. Esa es toda la diferencia con el módulo 1.
- **`contentPadding` + `spacedBy(8.dp)`**: separación entre tarjetas. Tu `Spacer` estaba dentro de la `Card`, por eso agrandaba la tarjeta en vez de separarlas.
- Imports nuevos: `Button`, `PaddingValues`, `fillMaxWidth`, `getValue`.

---

## 3. Qué pasa cuando abres la pantalla

1. Navegas a `Http` → `HttpScreen` llama `viewModel()` → como no existe, se crea `PokemonViewModel`.
2. Su `init` llama `cargarPokemones()` → `viewModelScope.launch` → estado `Loading`.
3. La pantalla, que está recolectando `uiState`, muestra el spinner.
4. Retrofit hace `GET https://pokeapi.co/api/v2/pokemon` en segundo plano; la corrutina se suspende.
5. Llega el JSON → kotlinx.serialization lo convierte a `ResponsePokemon`.
6. `_uiState.value = SuccessFully(...)` → el `StateFlow` emite → Compose redibuja la lista.
7. Giras el teléfono → la pantalla se recrea, pero `viewModel()` devuelve el **mismo** ViewModel con el estado ya cargado. No hay petición nueva.
8. Vuelves atrás → el ViewModel se destruye → `viewModelScope` se cancela.

---

## 4. Ejercicios

**Ejercicio 1: Predice.** Con tu código actual (antes de arreglarlo), ¿qué pasa primero al abrir la pantalla: el error del permiso o el de `counts`? ¿Por qué nunca llegas a ver el texto de `UiPokemonState.Error`?

**Ejercicio 2: Rotación.** Pon un `Log.d("Pokemon", "llamando API")` dentro de `cargarPokemones()`. Abre la pantalla y gira el emulador varias veces. ¿Cuántas veces aparece el log? Ahora haz la misma prueba con el `LaunchedEffect` del módulo 1 y compara.

**Ejercicio 3: Cargar más.** Usando `@Query("offset")`, agrega un botón "Cargar más" al final de la lista que traiga los siguientes 20 y los **sume** a los que ya tienes. Pista: aquí sí conviene `_uiState.update { ... }`, porque el nuevo estado depende del anterior (`lista + nuevos`, como aprendiste con listas inmutables).

Siguiente módulo: **repositorio** (`PokemonRepository` entre el ViewModel y Retrofit) para que el ViewModel no conozca `RetrofitClient` directamente, igual que hiciste con DataStore.
