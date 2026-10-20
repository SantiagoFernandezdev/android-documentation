# ViewModel desde cero

> Teoría corta, ejemplos con tu app de cocina (`CocinaViewModel`, `SettingsViewModel`, `PokemonViewModel`) y ejercicios al final.
> Revisado contra la documentación oficial el 18 de octubre de 2026.

| Librería | Versión |
|---|---|
| Lifecycle (`androidx.lifecycle`): `lifecycle-viewmodel-compose`, `lifecycle-runtime-compose` | 2.11.0 (estable, 17 jun 2026) |

Tu proyecto ya usa `lifecycle = "2.11.0"` para `lifecycle-viewmodel-compose`. Ojo: `lifecycleRuntimeKtx = "2.6.1"` está muy atrasado; ponle también `version.ref = "lifecycle"` para que todas las piezas de Lifecycle vayan en la misma versión.

---

## 1. ¿Qué es y para qué sirve?

Un **ViewModel** es la clase que guarda el **estado de una pantalla** y su **lógica**. La pantalla (Compose) solo dibuja lo que el ViewModel le da y le avisa cuando el usuario hace algo.

```
           eventos (onClick, onValueChange)
Pantalla  ─────────────────────────────────►  ViewModel  ──►  Repositorio / API / Room / DataStore
(Compose) ◄─────────────────────────────────
           StateFlow<UiState> (lo que se dibuja)
```

¿Por qué no poner todo en el composable con `remember`?

| Con `remember` en la pantalla | Con ViewModel |
|---|---|
| Al **girar** el teléfono, la Activity se recrea y el estado se pierde (salvo `rememberSaveable`) | El ViewModel **sobrevive** a la rotación |
| Una corrutina en `LaunchedEffect` se **cancela y repite** al girar | `viewModelScope` sigue corriendo |
| Lógica mezclada con la UI, difícil de probar | La lógica es Kotlin normal; se prueba sin pantalla |

## 2. El ciclo de vida

```
Abres la pantalla ──► se crea el ViewModel
Giras el teléfono ──► la pantalla se recrea, el ViewModel NO (mismo objeto)
Sales de la pantalla (atrás) ──► onCleared() ──► viewModelScope se cancela
```

- `viewModelScope` se cancela solo en `onCleared()`. Por eso tus `Job` de `CocinaViewModel` (`jobs[id]`) no quedan corriendo cuando sales.
- Si Android **mata el proceso** (app en segundo plano mucho rato), el ViewModel también muere. Para eso existe `SavedStateHandle` (punto 7) o guardar en Room/DataStore.

## 3. La forma estándar: `UiState` + `StateFlow`

Es lo que ya haces en `CocinaViewModel`:

```kotlin
data class CocinaUiState(
    val platos: List<Plato> = emptyList(),
    val cocinando: Boolean = false,
    val mensaje: String? = null
) {
    val bandejaLista: Boolean get() = platos.filter { it.estado != StatusPedido.CANCELADO }.all { it.listo }
}

class CocinaViewModel : ViewModel() {

    private val _uiState = MutableStateFlow(CocinaUiState())
    val uiState: StateFlow<CocinaUiState> = _uiState.asStateFlow()

    fun pausar(id: Int) {
        _uiState.update { state ->
            state.copy(platos = state.platos.map { if (it.id == id) it.copy(cocinando = false) else it })
        }
    }
}
```

Reglas (las de tus apuntes, en un solo lugar):

1. **`private val _uiState` (mutable) + `val uiState` (solo lectura).** La pantalla no puede cambiar el estado, solo pedirlo.
2. **`val`, no `var`**, en `_uiState`: la referencia nunca cambia, cambia su `value`.
3. **`camelCase`**: `uiState`, no `UiState` (en tu código actual están con mayúscula).
4. **Estado inmutable**: `data class` con `val` + `copy()`. Nunca `var progreso` dentro del estado: StateFlow compara con `equals` y si mutas el mismo objeto, no emite. (Tu `Plato` todavía tiene `var progreso`; cámbialo a `val`.)
5. **`update { }`** en vez de `value = value.copy(...)`: es atómico si dos corrutinas cambian el estado a la vez.
6. **Propiedades calculadas como getter** (`val x get() = ...`). En tu `CocinaUiState`, `bandejaLista` e `isCooking` están como `val x = ...`: se calculan una vez al crear el objeto. Funciona porque siempre haces `copy`, pero el getter es más claro.

En la pantalla:

```kotlin
@Composable
fun PedidosLayout(vm: CocinaViewModel = viewModel(), onBack: () -> Unit) {
    val state by vm.uiState.collectAsStateWithLifecycle()

    // dibuja con state.platos, state.cocinando...
    Button(onClick = { vm.pausar(1) }) { Text("Pausar") }
}
```

- `collectAsStateWithLifecycle()` (de `lifecycle-runtime-compose`): deja de escuchar cuando la app va a segundo plano. Mejor que `collectAsState()`.
- `val state by ...`: con `by` (import `androidx.compose.runtime.getValue`) escribes `state.platos` en vez de `state.value.platos`.

### Mejor aún: pasar estado y eventos, no el ViewModel

```kotlin
@Composable
fun PedidosRoute(vm: CocinaViewModel = viewModel(), onBack: () -> Unit) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    PedidosScreen(state = state, onPausar = vm::pausar, onBack = onBack)
}

@Composable
fun PedidosScreen(state: CocinaUiState, onPausar: (Int) -> Unit, onBack: () -> Unit) {
    // solo UI: fácil de previsualizar con @Preview y datos falsos
}
```

`PedidosScreen` no sabe que existe un ViewModel: la puedes ver en `@Preview` con un `CocinaUiState` inventado.

## 4. Estados de carga: `sealed interface` o `data class`

**`sealed interface`** cuando la pantalla está en **uno** de varios estados excluyentes (tu `UiPokemonState`):

```kotlin
sealed interface UiPokemonState {
    data object Cargando : UiPokemonState
    data class Exito(val pokemones: List<Pokemon>) : UiPokemonState
    data class Error(val mensaje: String) : UiPokemonState
}

when (val s = state) {           // smart cast: dentro de cada rama, s ya es del tipo correcto
    UiPokemonState.Cargando -> CircularProgressIndicator()
    is UiPokemonState.Exito -> ListaPokemon(s.pokemones)
    is UiPokemonState.Error -> Text(s.mensaje)
}
```

**`data class`** cuando varias cosas pueden pasar **a la vez** (lista + cargando + error, como en la caché de Room):

```kotlin
data class PokemonUiState(
    val pokemones: List<Pokemon> = emptyList(),
    val cargando: Boolean = false,
    val error: String? = null
)
```

## 5. Corrutinas: `viewModelScope`

```kotlin
fun cargar() {
    viewModelScope.launch {
        _uiState.update { it.copy(cargando = true) }
        try {
            val lista = repository.getPokemons()
            _uiState.update { it.copy(pokemones = lista) }
        } catch (e: IOException) {
            _uiState.update { it.copy(error = "Sin conexión") }
        } finally {
            _uiState.update { it.copy(cargando = false) }
        }
    }
}
```

- `viewModelScope` corre en el hilo principal. Retrofit, Room y DataStore ya cambian de hilo solos; para trabajo pesado tuyo, `withContext(Dispatchers.Default)`.
- Una excepción **no atrapada** dentro de `launch` cierra la app.
- No atrapes `Exception` a secas: también atrapa `CancellationException` y rompe la cancelación. Atrapa lo que esperas.
- `init { cargar() }` para cargar al abrir la pantalla.

## 6. Datos que vienen como `Flow`: `stateIn` y `combine`

Cuando el repositorio ya expone un `Flow` (DataStore, Room), no copies a mano a un `MutableStateFlow`. Conviértelo:

```kotlin
val modoOscuro: StateFlow<Boolean> = settingsRepository.modoOscuro
    .stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = false
    )
```

- `WhileSubscribed(5_000)`: escucha mientras alguien observa, y espera 5 s antes de parar (así al girar el teléfono no se reinicia).
- Varias fuentes → `combine`:

```kotlin
private val borrador = MutableStateFlow(PedidosUiState())

val uiState: StateFlow<PedidosUiState> =
    combine(repository.menu, repository.pedidos, borrador) { menu, pedidos, b ->
        b.copy(menu = menu, pedidos = pedidos)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), PedidosUiState())
```

## 7. Sobrevivir a la muerte del proceso: `SavedStateHandle`

Rotación ✅ el ViewModel sobrevive. Proceso muerto ❌ no. Para cosas pequeñas que el usuario escribió (un texto de búsqueda, el plato seleccionado):

```kotlin
class BuscadorViewModel(private val handle: SavedStateHandle) : ViewModel() {

    val texto: StateFlow<String> = handle.getStateFlow("texto", "")

    fun cambiarTexto(nuevo: String) {
        handle["texto"] = nuevo
    }
}
```

Con `viewModel()` y con `hiltViewModel()`, el `SavedStateHandle` se pasa solo si lo pides en el constructor. Solo para datos pequeños; lo grande va en Room.

## 8. Cómo se crea un ViewModel

### a) Sin dependencias: `viewModel()`

```kotlin
@Composable
fun PedidosLayout(vm: CocinaViewModel = viewModel()) { ... }
```

### b) Con dependencias, sin Hilt: `viewModel { }`

Un ViewModel **no puede** recibir parámetros en el constructor con `viewModel()` a secas. Le das una receta:

```kotlin
val context = LocalContext.current.applicationContext
val vm: SettingsViewModel = viewModel {
    SettingsViewModel(ControlSettingsDataStorePreferences(context))
}
```

Así ya no necesitas `AndroidViewModel(app)` como en tu `SettingsViewModel` actual.

### c) Con Hilt (lo recomendado): `hiltViewModel()`

```kotlin
@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val settings: SettingsRepository
) : ViewModel() { ... }

@Composable
fun SettingsLayout(vm: SettingsViewModel = hiltViewModel()) { ... }
```

Ver [04-hilt.md](04-hilt.md). Con `@HiltViewModel` **tiene que ser** `hiltViewModel()`; con `viewModel()` la app se cierra.

## 9. ¿Cuánto vive? (el "scope")

`viewModel()` busca el dueño más cercano (`LocalViewModelStoreOwner`):

| Dónde lo pides | Cuánto vive |
|---|---|
| Dentro de un `entry<...>` de Navigation 3 **con** `rememberViewModelStoreNavEntryDecorator()` | Lo que esa pantalla esté en el back stack. Al salir con atrás, se destruye |
| Sin ese decorador | Lo que viva la **Activity**: un `CocinaViewModel` sobreviviría aunque salgas de Pedidos |

Tu `AppNavigation` todavía no tiene el decorador, así que hoy tus ViewModels viven lo que la Activity. Ver [07-navegacion.md](07-navegacion.md).

Para **compartir** un ViewModel entre dos pantallas, pásalo desde arriba o guarda los datos en un repositorio común (Room/DataStore). No intentes que una pantalla lea el ViewModel de otra.

## 10. Lo que nunca va en un ViewModel

- **Referencias a la UI**: `Context` de Activity, `View`, composables, `SnackbarHostState`, `NavBackStack`. Viven menos que el ViewModel y causan fugas de memoria.
- **Lógica de dibujo**: colores, tamaños, `Modifier`.
- **Llamadas directas a Retrofit/Room** en apps grandes: van en el repositorio. El ViewModel decide **qué** pasa; el repositorio sabe **de dónde** salen los datos.

Mensajes de una vez (snackbar, navegar después de guardar): ponlos en el estado y la UI avisa cuando los consumió, como tu `showMessage` + `yaMostre()`:

```kotlin
LaunchedEffect(state.mensaje) {
    state.mensaje?.let {
        snackbar.showSnackbar(it)
        vm.mensajeMostrado()
    }
}
```

---

## Ejercicios

1. **Limpieza de `CocinaViewModel`.** Renombra `_UiState` → `_uiState` (y `UiState` → `uiState`) con Shift+F6, cambia `private var` por `private val` y `var progreso` de `Plato` por `val`. ¿Sigue funcionando todo?
2. **Route + Screen.** Divide `SettingsLayout` en `SettingsRoute` (recibe el ViewModel) y `SettingsScreen(modoOscuro: Boolean, onCambiar: (Boolean) -> Unit)`. Haz un `@Preview` de `SettingsScreen` con `modoOscuro = true`.
3. **Rotación.** En `HttpScreen`, gira el teléfono mientras carga. ¿Se repite la petición? ¿Y si la llamada estuviera en un `LaunchedEffect`?
4. **SavedStateHandle.** Crea un buscador de platos cuyo texto sobreviva a la muerte del proceso. Para probarlo: activa *Opciones de desarrollador → No conservar actividades*, escribe, ve a inicio y vuelve.

## Fuentes

- [Notas de versión de Lifecycle](https://developer.android.com/jetpack/androidx/releases/lifecycle) (2.11.0)
- [Guardar y administrar el estado de navegación (ViewModels por pantalla)](https://developer.android.com/guide/navigation/navigation-3/save-state)
