# Infinity scroll (paginación infinita)

> Un *infinity scroll* es una lista que **pide más datos cuando llegas al final**, sin botón "Ver más". Es como Instagram o la Play Store: bajas, y aparecen más cosas solas.
> Ejemplo: la lista de Pokémon de [Retrofit](03-retrofit.md), pero cargando **20 en 20** en vez de todos de golpe.
> Primero lo hacemos **a mano** (LazyColumn + ViewModel + StateFlow) para entender cada pieza. Al final, la versión con la librería oficial **Paging 3**.

---

## 1. La idea en 4 pasos

```
┌──────────────┐  1. "Ya casi llego al final"   ┌──────────────┐  2. getPokemons(offset = 40)  ┌──────────┐
│  LazyColumn  │ ─────────────────────────────► │  ViewModel   │ ────────────────────────────► │ Retrofit │
│  (pantalla)  │ ◄───────────────────────────── │  (StateFlow) │ ◄──────────────────────────── │  (API)   │
└──────────────┘  4. la lista crece sola        └──────────────┘  3. 20 Pokémon más           └──────────┘
```

1. La **pantalla** se da cuenta de que el usuario está viendo los últimos elementos.
2. Avisa al **ViewModel**: `cargarSiguientePagina()`.
3. El ViewModel pide la siguiente página a la **API** y la **suma** a la lista que ya tenía.
4. El `StateFlow` emite la lista nueva y Compose dibuja los elementos nuevos.

La pantalla **no sabe** de páginas ni de offsets. Solo dice "llegué al final". Todo lo demás es trabajo del ViewModel.

---

## 2. La API: páginas con `limit` y `offset`

La PokeAPI ya pagina. Le dices **cuántos** quieres (`limit`) y **desde cuál** (`offset`):

| Página | Petición | Trae |
|---|---|---|
| 1 | `pokemon?limit=20&offset=0` | del 1 al 20 |
| 2 | `pokemon?limit=20&offset=20` | del 21 al 40 |
| 3 | `pokemon?limit=20&offset=40` | del 41 al 60 |

La respuesta trae un campo `next`: la URL de la siguiente página, o `null` si **ya no hay más**.

```json
{
  "count": 1302,
  "next": "https://pokeapi.co/api/v2/pokemon?offset=20&limit=20",
  "previous": null,
  "results": [
    { "name": "bulbasaur", "url": "https://pokeapi.co/api/v2/pokemon/1/" }
  ]
}
```

Otras APIs usan `page=1, 2, 3…` en vez de `offset`. La idea es la misma: un número que avanza en cada petición.

### `http/ModelPokemon.kt`

Solo añadimos `next`:

```kotlin
@Serializable
data class ResponsePokemon(
    @SerialName("count") val total: Int = 0,
    val next: String? = null,                         // null = no hay más páginas
    val results: List<ResponseResultPokemon> = emptyList()
)

@Serializable
data class ResponseResultPokemon(
    val name: String,
    @SerialName("url") val info: String
)
```

### `http/PokemonApi.kt`

La misma de [Parámetros y URLs](12-retrofit-parametros.md):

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

---

## 3. El estado de la pantalla

En [Retrofit](03-retrofit.md) usábamos una `sealed interface` (Loading / Error / Éxito), porque la pantalla estaba en **un** estado a la vez. Con infinity scroll eso ya no sirve: puedes **tener 40 Pokémon en pantalla y a la vez estar cargando los siguientes**, o tener 40 y que falle la página 3. Por eso usamos una `data class` con varios campos:

### `state/PokemonListUiState.kt`

```kotlin
data class PokemonListUiState(
    val pokemones: List<ResponseResultPokemon> = emptyList(),
    val cargando: Boolean = false,      // hay una página en camino
    val error: String? = null,          // falló la última página
    val hayMas: Boolean = true          // false cuando la API dice next = null
)
```

Con estos 4 campos salen todas las situaciones:

| `pokemones` | `cargando` | `error` | `hayMas` | Qué se ve |
|---|---|---|---|---|
| vacía | `true` | — | — | Spinner en el centro (primera carga) |
| vacía | `false` | texto | — | Error en el centro + "Reintentar" |
| con datos | `true` | — | — | Lista + spinner pequeño al final |
| con datos | `false` | texto | — | Lista + "Reintentar" al final |
| con datos | `false` | `null` | `false` | Lista + "No hay más Pokémon" |

---

## 4. El ViewModel ← la parte importante

### `state/PokemonListViewModel.kt`

```kotlin
package com.example.tatisnelaexcercise.state

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.tatisnelaexcercise.http.RetrofitClient
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.serialization.SerializationException
import retrofit2.HttpException
import java.io.IOException

private const val TAM_PAGINA = 20

class PokemonListViewModel : ViewModel() {

    private val api = RetrofitClient.pokemonesApi

    private val _uiState = MutableStateFlow(PokemonListUiState())
    val uiState: StateFlow<PokemonListUiState> = _uiState.asStateFlow()

    private var offset = 0              // desde dónde pedir la siguiente página
    private var cargaJob: Job? = null   // la petición que está en camino

    init {
        cargarSiguientePagina()
    }

    fun cargarSiguientePagina() {
        // 1. Guardias: no pedir dos veces la misma página, ni pedir si ya no hay más
        if (cargaJob?.isActive == true) return
        if (!_uiState.value.hayMas) return

        cargaJob = viewModelScope.launch {
            _uiState.update { it.copy(cargando = true, error = null) }

            val error: String? = try {
                val respuesta = api.getPokemons(limit = TAM_PAGINA, offset = offset)
                offset += respuesta.results.size
                _uiState.update {
                    it.copy(
                        pokemones = it.pokemones + respuesta.results,   // SUMAR, no reemplazar
                        hayMas = respuesta.next != null
                    )
                }
                null
            } catch (e: IOException) {
                "Sin conexión. Revisa tu internet."
            } catch (e: HttpException) {
                "El servidor respondió ${e.code()}"
            } catch (e: SerializationException) {
                "La respuesta no tiene la forma esperada"
            }

            _uiState.update { it.copy(cargando = false, error = error) }
        }
    }

    fun refrescar() {
        cargaJob?.cancel()
        offset = 0
        _uiState.value = PokemonListUiState()
        cargarSiguientePagina()
    }
}
```

Parte por parte:

- **`private var offset`**: el ViewModel recuerda por dónde va. La pantalla nunca lo ve. Como el ViewModel sobrevive al giro de pantalla, el `offset` también.
- **`cargaJob?.isActive == true`**: la guardia más importante. Mientras bajas, la pantalla puede avisar "llegué al final" varias veces seguidas. Sin esta línea pedirías la página 3 **dos o tres veces** y verías Pokémon repetidos (y con `key`, la app se cierra por claves duplicadas). Es el mismo `Job` que viste en [Corrutinas](20-corrutinas.md).
- **`if (!hayMas) return`**: cuando la API dice `next = null`, dejamos de pedir.
- **`it.pokemones + respuesta.results`**: `+` entre dos listas crea una **lista nueva** con todo. Nunca hagas `pokemones.addAll(...)` sobre una lista mutable: el `StateFlow` no se enteraría del cambio.
- **`update { it.copy(...) }`**: aquí sí usamos `update`, porque el estado nuevo **depende** del anterior (la lista vieja + la nueva). Ver [Estado del ViewModel a la pantalla](10-estado-en-compose.md).
- **`val error = try { … null } catch …`**: el `try` devuelve `null` si salió bien o el mensaje si falló. Así `cargando = false` se pone en **un solo sitio**.
- **Si falla, `offset` no avanza**: al reintentar se pide la misma página otra vez. No se pierde nada.
- **`refrescar()`**: vuelve a empezar desde cero (para un "deslizar para refrescar").
- **Los tres `catch`** igual que en Retrofit: no atrapamos `Exception` para no tragarnos la `CancellationException`.

> Con **Hilt** sería igual, solo cambia la cabecera: `@HiltViewModel class PokemonListViewModel @Inject constructor(private val api: PokemonApi) : ViewModel()`. Ver [Hilt](04-hilt.md).

---

## 5. La pantalla: detectar el final de la lista

### 5.1 `LazyListState`: saber qué se ve

`rememberLazyListState()` te da un objeto que **sabe dónde está el scroll**. Lo que nos interesa está en `layoutInfo`:

| Propiedad | Qué es |
|---|---|
| `layoutInfo.totalItemsCount` | Cuántos elementos tiene la lista en total (también el pie de carga) |
| `layoutInfo.visibleItemsInfo` | Los elementos que **se ven ahora** en pantalla |
| `visibleItemsInfo.lastOrNull()?.index` | La posición del **último** que se ve |
| `firstVisibleItemIndex` | La posición del **primero** que se ve |

La regla: "si el último que se ve está a menos de 5 del final, carga más".

```
total = 40                                   umbral = 5
┌─────────────┐
│ 0 … 30      │  (ya pasaron)
├─────────────┤
│ 31          │ ◄ primero visible
│ …           │
│ 36          │ ◄ último visible   →  36 ≥ 40 - 5  →  ¡cargar más!
├─────────────┤
│ 37, 38, 39  │  (aún no se ven)
└─────────────┘
```

Cargamos **antes** de tocar el fondo (umbral de 5) para que, con suerte, el usuario nunca vea el spinner.

### 5.2 `derivedStateOf`: no recalcular en cada píxel

`layoutInfo` cambia **en cada píxel** de scroll. Si lo lees directamente, el composable se recompone decenas de veces por segundo. `derivedStateOf` lo convierte en un `Boolean` que **solo avisa cuando cambia** de `false` a `true` o al revés:

```kotlin
val listState = rememberLazyListState()

val llegandoAlFinal by remember {
    derivedStateOf {
        val info = listState.layoutInfo
        val ultimoVisible = info.visibleItemsInfo.lastOrNull()?.index ?: 0
        info.totalItemsCount > 0 && ultimoVisible >= info.totalItemsCount - 5
    }
}
```

- **`remember { derivedStateOf { … } }`**: siempre van juntos. Sin `remember`, se crearía uno nuevo en cada recomposición y no serviría de nada.
- **`by`**: lees `llegandoAlFinal` como un `Boolean` normal (import `androidx.compose.runtime.getValue`).

### 5.3 `LaunchedEffect`: avisar al ViewModel

```kotlin
LaunchedEffect(llegandoAlFinal, state.pokemones.size) {
    if (llegandoAlFinal) onCargarMas()
}
```

- Se ejecuta cuando cambia **cualquiera** de las dos llaves.
- **¿Por qué también `pokemones.size`?** Imagina una tablet: los 20 primeros caben en pantalla, así que `llegandoAlFinal` es `true` desde el principio. Llega la página 2… y sigue siendo `true`. Como el `Boolean` no cambió, el efecto no se volvería a lanzar y la lista se quedaría parada. Con `size` como llave, cada página nueva vuelve a comprobar.
- Si se repite el aviso, no pasa nada: la guardia del ViewModel (`cargaJob?.isActive`) lo ignora.

### 5.4 `Screen/PokemonListScreen.kt` completo

```kotlin
package com.example.tatisnelaexcercise.Screen

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.tatisnelaexcercise.state.PokemonListUiState
import com.example.tatisnelaexcercise.state.PokemonListViewModel

// 1. La que conoce al ViewModel
@Composable
fun PokemonListRoute(vm: PokemonListViewModel = viewModel()) {
    val state by vm.uiState.collectAsStateWithLifecycle()

    PokemonListScreen(
        state = state,
        onCargarMas = vm::cargarSiguientePagina
    )
}

// 2. La que solo dibuja (fácil de previsualizar)
@Composable
fun PokemonListScreen(
    state: PokemonListUiState,
    onCargarMas: () -> Unit
) {
    // Primera carga o primer error: pantalla completa
    if (state.pokemones.isEmpty()) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            when {
                state.cargando -> CircularProgressIndicator()
                state.error != null -> MensajeError(state.error, onCargarMas)
            }
        }
        return
    }

    val listState = rememberLazyListState()

    val llegandoAlFinal by remember {
        derivedStateOf {
            val info = listState.layoutInfo
            val ultimoVisible = info.visibleItemsInfo.lastOrNull()?.index ?: 0
            info.totalItemsCount > 0 && ultimoVisible >= info.totalItemsCount - 5
        }
    }

    LaunchedEffect(llegandoAlFinal, state.pokemones.size) {
        if (llegandoAlFinal) onCargarMas()
    }

    LazyColumn(
        state = listState,
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(state.pokemones, key = { it.name }) { pokemon ->
            Card(Modifier.fillMaxWidth()) {
                Text(pokemon.name, modifier = Modifier.padding(16.dp))
            }
        }

        // El pie de la lista: un solo item que cambia según el estado
        item(key = "pie") {
            Box(
                Modifier.fillMaxWidth().padding(16.dp),
                contentAlignment = Alignment.Center
            ) {
                when {
                    state.cargando -> CircularProgressIndicator()
                    state.error != null -> MensajeError(state.error, onCargarMas)
                    !state.hayMas -> Text(
                        "No hay más Pokémon",
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }
        }
    }
}

@Composable
private fun MensajeError(mensaje: String, onReintentar: () -> Unit) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(mensaje)
        Spacer(Modifier.height(8.dp))
        Button(onClick = onReintentar) { Text("Reintentar") }
    }
}
```

Parte por parte:

- **Route + Screen**: `PokemonListRoute` conoce al ViewModel; `PokemonListScreen` solo recibe datos y lambdas. Así puedes hacer un `@Preview` con un `PokemonListUiState` inventado.
- **`vm::cargarSiguientePagina`**: referencia a la función, igual que escribir `{ vm.cargarSiguientePagina() }`.
- **`return` dentro de un composable**: si la lista está vacía, dibuja el spinner o el error y no sigue. Es válido en Compose.
- **`items(…, key = { it.name })`**: con `key`, Compose sabe qué elemento es cuál y **conserva la posición del scroll** cuando llegan elementos nuevos. Las claves deben ser **únicas**: si la API repite un nombre, usa el id.
- **`item(key = "pie")`**: un item extra al final. Cuenta en `totalItemsCount`, por eso el umbral de 5 incluye el pie.
- **"Reintentar" llama a `onCargarMas`**: como el `offset` no avanzó al fallar, vuelve a pedir la misma página.
- **Error a mitad de la lista**: la lista **se queda** y el error sale abajo. El usuario no pierde lo que ya había visto.

### 5.5 Llamarla desde la navegación

```kotlin
entry<PokemonList> { PokemonListRoute() }
```

(Con Navigation 3, igual que el resto de tus pantallas. Ver [Navegación](07-navegacion.md).)

---

## 6. Qué pasa cuando bajas

1. Abres la pantalla → se crea el ViewModel → `init` pide `offset = 0` → spinner en el centro.
2. Llegan 20 → `offset = 20` → se dibuja la lista (21 items contando el pie).
3. Bajas hasta el item 16 → `16 ≥ 21 - 5` → `llegandoAlFinal = true` → `LaunchedEffect` llama `onCargarMas()`.
4. El ViewModel pide `offset = 20` → el pie muestra un spinner pequeño.
5. Sigues bajando → `llegandoAlFinal` sigue en `true`, pero el `size` no cambió, así que no se relanza. Y aunque se relanzara, `cargaJob` está activo → se ignora.
6. Llegan 20 más → `size = 40` → la `key` del efecto cambió → comprueba otra vez → ya no estás al final → nada.
7. … así hasta que `next = null` → `hayMas = false` → el pie dice "No hay más Pokémon".
8. Giras el teléfono → el ViewModel sobrevive con sus 60 Pokémon y su `offset`. No se repite ninguna petición.

---

## 7. Volver arriba y "deslizar para refrescar" (opcional)

### Botón para subir

```kotlin
val scope = rememberCoroutineScope()
val mostrarBoton by remember { derivedStateOf { listState.firstVisibleItemIndex > 10 } }

if (mostrarBoton) {
    FloatingActionButton(onClick = { scope.launch { listState.animateScrollToItem(0) } }) {
        Icon(Icons.Default.ArrowUpward, contentDescription = "Volver arriba")
    }
}
```

Otra vez `derivedStateOf`: `firstVisibleItemIndex` cambia mucho, pero el botón solo cambia al cruzar el 10.

### Deslizar para refrescar

```kotlin
PullToRefreshBox(
    isRefreshing = state.cargando && state.pokemones.isNotEmpty() && listState.firstVisibleItemIndex == 0,
    onRefresh = onRefrescar          // → vm.refrescar()
) {
    LazyColumn(state = listState) { /* igual */ }
}
```

`PullToRefreshBox` es de Material 3 (`@OptIn(ExperimentalMaterial3Api::class)` según tu versión).

### Con una cuadrícula

`LazyVerticalGrid` funciona igual: `rememberLazyGridState()` también tiene `layoutInfo.visibleItemsInfo` y `totalItemsCount`. El `derivedStateOf` es el mismo, solo cambia el tipo del estado.

---

## 8. La alternativa oficial: Paging 3

Lo que hicimos a mano (offset, guardias, estados de carga y error, reintentar) es justo lo que resuelve **Paging 3**, la librería de Jetpack. Merece la pena cuando la lista es grande, cuando quieres combinarla con **Room** (caché sin conexión) o cuando no quieres mantener ese código tú.

### 8.1 Dependencias

`gradle/libs.versions.toml`:

```toml
[versions]
paging = "3.3.6"   # usa la última estable que te sugiera Android Studio

[libraries]
androidx-paging-runtime = { group = "androidx.paging", name = "paging-runtime", version.ref = "paging" }
androidx-paging-compose = { group = "androidx.paging", name = "paging-compose", version.ref = "paging" }
```

`app/build.gradle.kts`:

```kotlin
implementation(libs.androidx.paging.runtime)
implementation(libs.androidx.paging.compose)
```

### 8.2 `PagingSource`: cómo se pide una página

```kotlin
class PokemonPagingSource(
    private val api: PokemonApi
) : PagingSource<Int, ResponseResultPokemon>() {

    override suspend fun load(params: LoadParams<Int>): LoadResult<Int, ResponseResultPokemon> {
        val offset = params.key ?: 0              // primera vez: null → 0
        return try {
            val respuesta = api.getPokemons(limit = params.loadSize, offset = offset)
            LoadResult.Page(
                data = respuesta.results,
                prevKey = null,                                   // solo hacia abajo
                nextKey = if (respuesta.next == null) null else offset + respuesta.results.size
            )
        } catch (e: IOException) {
            LoadResult.Error(e)
        } catch (e: HttpException) {
            LoadResult.Error(e)
        }
    }

    // Desde dónde volver a cargar al refrescar. null = desde el principio.
    override fun getRefreshKey(state: PagingState<Int, ResponseResultPokemon>): Int? = null
}
```

- **`PagingSource<Int, ResponseResultPokemon>`**: `Int` es el tipo de la "llave" de página (nuestro offset); el segundo es lo que contiene la lista.
- **`params.key`**: la llave que pidió Paging. La primera vez es `null`.
- **`nextKey = null`** → Paging sabe que no hay más. Es nuestro `hayMas = false`.
- **`LoadResult.Error(e)`** → Paging guarda el error y muestra el estado de error. No hay que escribir el `data class` de estado.

### 8.3 El ViewModel: `Pager` + `cachedIn`

```kotlin
class PokemonPagingViewModel : ViewModel() {

    val pokemones: Flow<PagingData<ResponseResultPokemon>> = Pager(
        config = PagingConfig(
            pageSize = 20,
            initialLoadSize = 20,          // por defecto la primera carga es 3 × pageSize
            enablePlaceholders = false
        ),
        pagingSourceFactory = { PokemonPagingSource(RetrofitClient.pokemonesApi) }
    ).flow
        .cachedIn(viewModelScope)
}
```

- **`Pager(...).flow`**: un `Flow` de `PagingData`, la "lista que se va llenando".
- **`cachedIn(viewModelScope)`**: guarda las páginas ya cargadas en el ViewModel. Sin esto, al girar la pantalla **se vuelve a pedir todo** desde la página 1.
- No hay `offset`, ni `Job`, ni guardias: Paging se encarga.

### 8.4 La pantalla: `collectAsLazyPagingItems`

```kotlin
@Composable
fun PokemonPagingScreen(vm: PokemonPagingViewModel = viewModel()) {
    val pokemones = vm.pokemones.collectAsLazyPagingItems()

    // Primera carga (refresh) con la lista aún vacía: pantalla completa
    if (pokemones.itemCount == 0) {
        when (val refresh = pokemones.loadState.refresh) {
            is LoadState.Loading -> {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                return
            }
            is LoadState.Error -> {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    MensajeError(refresh.error.message ?: "Error", onReintentar = { pokemones.retry() })
                }
                return
            }
            is LoadState.NotLoading -> Unit
        }
    }

    LazyColumn(
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(
            count = pokemones.itemCount,
            key = pokemones.itemKey { it.name }
        ) { index ->
            val pokemon = pokemones[index]          // ← leer aquí es lo que dispara la siguiente página
            if (pokemon != null) {
                Card(Modifier.fillMaxWidth()) {
                    Text(pokemon.name, modifier = Modifier.padding(16.dp))
                }
            }
        }

        // Páginas siguientes (append)
        item(key = "pie") {
            Box(Modifier.fillMaxWidth().padding(16.dp), contentAlignment = Alignment.Center) {
                when (val append = pokemones.loadState.append) {
                    is LoadState.Loading -> CircularProgressIndicator()
                    is LoadState.Error -> MensajeError(
                        append.error.message ?: "Error",
                        onReintentar = { pokemones.retry() }
                    )
                    is LoadState.NotLoading ->
                        if (append.endOfPaginationReached) Text("No hay más Pokémon")
                }
            }
        }
    }
}
```

- **`collectAsLazyPagingItems()`**: convierte el `Flow<PagingData>` en algo que el `LazyColumn` entiende.
- **No hay `derivedStateOf` ni `LaunchedEffect`**: cuando lees `pokemones[index]` de un elemento cercano al final, Paging pide la siguiente página solo (el umbral es `prefetchDistance`, por defecto igual a `pageSize`).
- **`loadState.refresh`** = la primera carga (o un refresco). **`loadState.append`** = las páginas que se añaden al final.
- **`pokemones.retry()`** reintenta lo que falló. **`pokemones.refresh()`** vuelve a empezar.
- **`itemKey { it.name }`**: el `key` de siempre, en versión Paging (import `androidx.paging.compose.itemKey`).

### 8.5 ¿A mano o con Paging 3?

| | A mano (StateFlow) | Paging 3 |
|---|---|---|
| Código propio | Más: offset, guardias, estados | Menos: solo `PagingSource` |
| Entenderlo | Ves cada pieza | Hay "magia" dentro |
| Filtrar o editar la lista en el ViewModel | Fácil: es una `List` normal | Más difícil: `PagingData` no es una lista |
| Tests | Un ViewModel normal | Necesita `paging-testing` |
| Caché con Room / sin conexión | Lo haces tú | Integrado (`RemoteMediator`) |
| Listas enormes (miles de elementos) | Todo se queda en memoria | Puede soltar páginas viejas |

**Recomendación:** para aprender y para listas sencillas, la versión a mano. Para una app real con listas largas o con Room, Paging 3.

---

## Resumen

| Quiero… | Uso |
|---|---|
| Saber qué se ve en la lista | `rememberLazyListState()` → `layoutInfo.visibleItemsInfo` |
| No recalcular en cada píxel | `remember { derivedStateOf { … } }` |
| Avisar al ViewModel al llegar al final | `LaunchedEffect(llegandoAlFinal, lista.size)` |
| Recordar por dónde voy | `private var offset` en el ViewModel |
| No pedir la misma página dos veces | `if (cargaJob?.isActive == true) return` |
| Sumar la página nueva | `update { it.copy(pokemones = it.pokemones + nuevos) }` |
| Saber si hay más | `next != null` (o `nuevos.size == TAM_PAGINA`) |
| Mantener el scroll al llegar datos | `items(…, key = { … })` |
| Hacerlo con la librería oficial | Paging 3: `PagingSource` + `Pager` + `cachedIn` + `collectAsLazyPagingItems` |

---

## Errores comunes

- **Pokémon repetidos**: falta la guardia `cargaJob?.isActive`. Se pidió la misma página dos veces.
- **`IllegalArgumentException: Key "pikachu" was already used`**: claves duplicadas en `items(key = …)`. Mismo origen que el anterior, o la API repite elementos: usa un id único.
- **Reemplazar en vez de sumar** (`pokemones = respuesta.results`): la lista "salta" y solo ves 20.
- **La lista se para en tablets**: el `LaunchedEffect` solo tiene `llegandoAlFinal` como llave. Añade `pokemones.size`.
- **Leer `listState.layoutInfo` sin `derivedStateOf`**: funciona, pero recompone en cada píxel de scroll.
- **Sin `key` en `items`**: al llegar una página, el scroll puede saltar.
- **Avanzar el `offset` antes de que la petición salga bien**: si falla, al reintentar te saltas una página.
- **Bucle infinito de errores**: lanzar la carga automáticamente cuando hay error. Deja que el usuario pulse "Reintentar".
- **Paging sin `cachedIn(viewModelScope)`**: al girar el teléfono se vuelve a cargar todo desde la página 1.
- **Lanzar la carga desde la pantalla** con `rememberCoroutineScope` y Retrofit: la lógica va en el ViewModel.

---

## Ejercicios

1. **Umbral.** Cambia el `5` por `1` y por `15`. ¿Cuándo ves el spinner del pie y cuándo no?
2. **Página lenta.** Añade `delay(2000)` antes de la llamada a la API. Baja rápido: ¿se repite algún Pokémon? Quita la guardia `cargaJob?.isActive` y vuelve a probar.
3. **Sin internet.** Activa el modo avión después de cargar la página 2 y sigue bajando. Comprueba que la lista se queda y el error sale abajo. Desactívalo y pulsa "Reintentar".
4. **Imágenes.** Saca el número del Pokémon de su `url` (`.../pokemon/25/`) y muestra su imagen con Coil: `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png`.
5. **Cuadrícula.** Pasa la lista a `LazyVerticalGrid(GridCells.Adaptive(140.dp))` con `rememberLazyGridState()`.
6. **Paging 3.** Haz la misma pantalla con Paging y compara cuántas líneas tiene cada versión.

---

## Fuentes

- [Listas y cuadrículas en Compose (`LazyListState`, `key`)](https://developer.android.com/develop/ui/compose/lists)
- [`derivedStateOf` y efectos secundarios en Compose](https://developer.android.com/develop/ui/compose/side-effects)
- [Paging 3: descripción general](https://developer.android.com/topic/libraries/architecture/paging/v3-overview)
- [Cargar y mostrar datos paginados](https://developer.android.com/topic/libraries/architecture/paging/v3-paged-data)
- [Paging en Compose (`collectAsLazyPagingItems`)](https://developer.android.com/reference/kotlin/androidx/paging/compose/package-summary)
- [PokeAPI: paginación de recursos](https://pokeapi.co/docs/v2#resource-listsection)
