# Estado: del ViewModel a la pantalla

Ejemplo con la lista de perros de DogApp.

## 1. Cambiar el estado en el ViewModel

Error típico: crear el estado nuevo sin asignarlo.

```kotlin
try {
    val listDogs = repository.getDogs()
    UiStateDog.SuccessDog(listDogs)   // se crea y se tira: la pantalla sigue en Loading
} catch (e: Exception) { ... }
```

Hay que asignarlo con `.value` o `.update`:

```kotlin
@HiltViewModel
class DogViewModel @Inject constructor(
    private val repository: DogRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow<UiStateDog>(UiStateDog.LoadingDog)
    val uiState: StateFlow<UiStateDog> = _uiState.asStateFlow()

    init { loadDogs() }

    fun loadDogs() {
        viewModelScope.launch {
            _uiState.value = UiStateDog.LoadingDog
            try {
                _uiState.value = UiStateDog.SuccessDog(repository.getDogs())
            } catch (e: Exception) {
                _uiState.value = UiStateDog.ErrorDog(e.message ?: "Error en la llamada")
            }
        }
    }
}

sealed interface UiStateDog {
    data object LoadingDog : UiStateDog
    data class SuccessDog(val listDogs: List<DogModel>) : UiStateDog
    data class ErrorDog(val error: String) : UiStateDog
}
```

### ¿`.value` o `.update`?

| | Cuándo usarlo |
|---|---|
| `.value = X` | El estado nuevo **no depende** del anterior. Lo normal con un `sealed interface` (Loading, Success, Error). |
| `.update { viejo -> nuevo }` | El estado nuevo **se calcula** a partir del anterior, por ejemplo `it.copy(contador = it.contador + 1)` en un `data class`. Es seguro aunque varias corrutinas escriban a la vez. |

### Buenas prácticas

- `_uiState` es `private val`: solo el ViewModel cambia el estado; la pantalla solo lo lee.
- Propiedades en camelCase (`uiState`). Clases e interfaces con mayúscula inicial (`UiStateDog`).
- Poner `Loading` al principio de `loadDogs()` hace que un botón de "reintentar" vuelva a mostrar la carga.
- Para `@Inject` usa `javax.inject.Inject`. `jakarta.inject.Inject` también funciona con Hilt, pero lo habitual en Android es `javax`.

## 2. Leer el estado en la pantalla sin `as`

```kotlin
val state by vmDog.uiState.collectAsStateWithLifecycle()

when (val s = state) {
    is UiStateDog.LoadingDog -> DogLoading()
    is UiStateDog.ErrorDog -> DogError(error = s.error)
    is UiStateDog.SuccessDog -> DogMain(dogs = s.listDogs)
}
```

**Por qué `val s = state`:** `state` es una propiedad delegada (`by`). Cada vez que la lees, Kotlin vuelve a pedirle el valor al `State`, y entre el `is` y el uso podría haber cambiado. Por eso el compilador no hace el *smart cast* y te obliga a usar `as`. Al leerla una vez en `s`, el valor queda fijo y Kotlin sabe que dentro de esa rama `s` es un `ErrorDog`.

**Sin `else`:** con un `sealed interface` Kotlin conoce todos los casos. Si mañana añades un cuarto estado, el compilador te avisa de que falta; con `else` caería ahí sin que te enteres.
