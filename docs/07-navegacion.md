# Navegación con Navigation 3

> Tu app ya usa **Navigation 3** (`Routes/AppNavigation.kt` y `Routes/Routes.kt`). Aquí está explicado desde cero, con tu código, y lo que le falta: pasar argumentos, ViewModels por pantalla, volver al inicio, barra inferior e integración con Hilt.
> Revisado contra la documentación oficial el 18 de octubre de 2026.

| Librería | Versión |
|---|---|
| `androidx.navigation3:navigation3-runtime` y `navigation3-ui` | 1.2.0 (estable, 23 sep 2026). Es la que ya tienes |
| `androidx.lifecycle:lifecycle-viewmodel-navigation3` | 2.11.0 (estable). **No la tienes todavía** |

> **Navigation 3 vs Navigation 2.** Casi todos los tutoriales usan Navigation 2 (`NavHost`, `navController.navigate("ruta")`). Navigation 3 es distinto y más simple: **tú** tienes la lista de pantallas (el *back stack*) y la cambias como cualquier lista. Si un tutorial habla de `NavController`, es Navigation 2.

---

## 1. La idea: el back stack es una lista

```
backStack = [Main]                    → se ve Main
backStack.add(Pedidos)                → [Main, Pedidos]          → se ve Pedidos
backStack.add(DetallePedido(7))       → [Main, Pedidos, Detalle(7)] → se ve el detalle del pedido 7
backStack.removeLastOrNull()          → [Main, Pedidos]          → atrás: se ve Pedidos
```

`NavDisplay` siempre muestra **el último** elemento de la lista. Navegar = cambiar la lista.

Las 3 piezas:

| Pieza | Qué es | En tu app |
|---|---|---|
| **Key** (clave) | Identifica una pantalla y lleva sus argumentos | `Main`, `Pedidos`, `Settings`… en `Routes.kt` |
| **Back stack** | La lista de claves | `rememberNavBackStack(Main)` |
| **NavDisplay** + `entryProvider` | Dibuja la pantalla de la última clave | `NavDisplay(...) { entry<Main> { ... } }` |

## 2. Dependencias

```toml
[versions]
navigation3 = "1.2.0"
lifecycle = "2.11.0"

[libraries]
androidx-navigation3-runtime = { module = "androidx.navigation3:navigation3-runtime", version.ref = "navigation3" }
androidx-navigation3-ui = { module = "androidx.navigation3:navigation3-ui", version.ref = "navigation3" }
androidx-lifecycle-viewmodel-navigation3 = { module = "androidx.lifecycle:lifecycle-viewmodel-navigation3", version.ref = "lifecycle" }
```

```kotlin
implementation(libs.androidx.navigation3.runtime)
implementation(libs.androidx.navigation3.ui)
implementation(libs.androidx.lifecycle.viewmodel.navigation3)
```

También necesitas el plugin de **kotlinx.serialization** (ya lo tienes: `jetbrains-kotlin-serialization`), porque las claves se guardan serializadas.

> Detalle de tu `libs.versions.toml`: la versión se llama `navgiation` (typo). Funciona, pero renómbrala a `navigation3` en los tres sitios donde aparece.

## 3. Las claves

`Routes/Routes.kt`

```kotlin
@Serializable
sealed interface Ruta : NavKey

@Serializable data object Main : Ruta
@Serializable data object Pedidos : Ruta
@Serializable data object Domiciliario : Ruta
@Serializable data object Settings : Ruta
@Serializable data object Http : Ruta

// Con argumentos: data class
@Serializable data class DetallePedido(val pedidoId: Long) : Ruta
@Serializable data class DetallePokemon(val id: Int, val nombre: String) : Ruta
```

Reglas:

- Toda clave implementa **`NavKey`** y lleva **`@Serializable`**. Así `rememberNavBackStack` puede guardar la lista al girar el teléfono o si Android mata el proceso.
- Sin argumentos → `data object`. Con argumentos → `data class`.
- Pasa **ids**, no objetos enteros (`DetallePedido(7)`, no `DetallePedido(pedidoCompleto)`). La pantalla de destino carga el resto desde el repositorio. Así los datos nunca quedan desactualizados y la clave es pequeña.
- El `sealed interface Ruta` es opcional, pero ordena: todas tus pantallas en un solo tipo.

## 4. `NavDisplay` completo

`Routes/AppNavigation.kt`

```kotlin
@Composable
fun AppNavigation() {
    val backStack = rememberNavBackStack(Main)

    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator()
        ),
        entryProvider = entryProvider {

            entry<Main> {
                MainLayout(
                    onNavigatePedidos = { backStack.add(Pedidos) },
                    onNavigateDomiciliario = { backStack.add(Domiciliario) },
                    onNavigateSetting = { backStack.add(Settings) },
                    onNavigateHttp = { backStack.add(Http) }
                )
            }

            entry<Pedidos> {
                PedidosLayout(
                    onBack = { backStack.removeLastOrNull() },
                    onAbrirPedido = { id -> backStack.add(DetallePedido(id)) }
                )
            }

            entry<DetallePedido> { key ->
                DetallePedidoScreen(
                    pedidoId = key.pedidoId,
                    onBack = { backStack.removeLastOrNull() }
                )
            }

            entry<Settings> { SettingsLayout(onBack = { backStack.removeLastOrNull() }) }
            entry<Domiciliario> { DomiciliariosLayout(onBack = { backStack.removeLastOrNull() }) }
            entry<Http> { HttpScreen(onBack = { backStack.removeLastOrNull() }) }
        }
    )
}
```

Qué cambió respecto a tu código:

- **`onBack`**: qué hacer con el botón/gesto atrás del sistema. Ponlo explícito.
- **`entryDecorators`**: los dos de la documentación oficial.
  - `rememberSaveableStateHolderNavEntryDecorator()`: cada pantalla conserva su `rememberSaveable` (scroll, texto escrito) mientras esté en el back stack.
  - `rememberViewModelStoreNavEntryDecorator()` (de `lifecycle-viewmodel-navigation3`): cada pantalla tiene **sus propios ViewModels**, que se destruyen al salir con atrás. Sin esto, tu `CocinaViewModel` vive lo que la Activity. Ver [02-viewmodel.md](02-viewmodel.md).
- **`entry<DetallePedido> { key -> }`**: el lambda recibe la clave, y de ahí sacas los argumentos (`key.pedidoId`).

### Las pantallas no conocen el back stack

Fíjate que `PedidosLayout` recibe `onAbrirPedido: (Long) -> Unit`, no el `backStack`. Así:

- la pantalla se puede previsualizar y reutilizar,
- toda la navegación está en un solo archivo (`AppNavigation`),
- el ViewModel nunca toca la navegación.

## 5. Operaciones típicas con el back stack

```kotlin
// Ir a una pantalla
backStack.add(Settings)

// Atrás
backStack.removeLastOrNull()

// Reemplazar la pantalla actual (no se puede volver a ella). Ej.: Login → Main
backStack.removeLastOrNull()
backStack.add(Main)

// Volver al inicio, borrando todo lo demás
backStack.retainAll { it == Main }    // o: while (backStack.size > 1) backStack.removeLastOrNull()

// No abrir dos veces la misma pantalla seguida
if (backStack.lastOrNull() != Settings) backStack.add(Settings)

// Volver hasta una pantalla concreta
val i = backStack.indexOfLast { it is Pedidos }
if (i >= 0) while (backStack.size > i + 1) backStack.removeLastOrNull()
```

Es una lista normal: `add`, `remove`, `clear`, `retainAll`… Todo lo que sabes de listas en Kotlin sirve.

## 6. Argumentos + ViewModel

### Sin Hilt

```kotlin
entry<DetallePedido> { key ->
    val vm: DetallePedidoViewModel = viewModel { DetallePedidoViewModel(key.pedidoId) }
    DetallePedidoScreen(vm, onBack = { backStack.removeLastOrNull() })
}
```

### Con Hilt: *assisted injection*

El `pedidoId` viene de la navegación y el repositorio viene de Hilt. Hilt lo junta así:

```kotlin
@HiltViewModel(assistedFactory = DetallePedidoViewModel.Factory::class)
class DetallePedidoViewModel @AssistedInject constructor(
    @Assisted private val pedidoId: Long,
    repository: PedidoRepository
) : ViewModel() {

    val pedido: StateFlow<Pedido?> = repository.observarPedido(pedidoId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    @AssistedFactory
    interface Factory {
        fun create(pedidoId: Long): DetallePedidoViewModel
    }
}
```

```kotlin
entry<DetallePedido> { key ->
    val vm = hiltViewModel<DetallePedidoViewModel, DetallePedidoViewModel.Factory>(
        creationCallback = { factory -> factory.create(key.pedidoId) }
    )
    DetallePedidoScreen(vm, onBack = { backStack.removeLastOrNull() })
}
```

Imports: `dagger.assisted.Assisted`, `dagger.assisted.AssistedInject`, `dagger.assisted.AssistedFactory`. Gracias a `rememberViewModelStoreNavEntryDecorator()`, el detalle del pedido 7 y el del pedido 8 tienen cada uno su ViewModel.

## 7. Devolver un resultado a la pantalla anterior

Ejemplo: desde Pedidos abres "Elegir mesa", y al elegir vuelves con la mesa. La forma más simple es que el **resultado viva en un estado común**, por ejemplo el ViewModel de Pedidos o el repositorio:

```kotlin
entry<ElegirMesa> {
    ElegirMesaScreen(onElegida = { mesa ->
        pedidosRepository.mesaElegida.value = mesa   // o un ViewModel compartido
        backStack.removeLastOrNull()
    })
}
```

Navigation 3 trae también una API de resultados (`rememberResultEventBusNavEntryDecorator`), más nueva; para empezar, el estado compartido es más fácil de entender.

## 8. Barra inferior: varias pestañas

Una forma simple: el back stack siempre empieza por la pestaña elegida.

```kotlin
@Composable
fun AppConPestanas() {
    val backStack = rememberNavBackStack(Main)
    val pestanas = listOf(Main to "Inicio", Pedidos to "Pedidos", Settings to "Ajustes")

    Scaffold(
        bottomBar = {
            NavigationBar {
                pestanas.forEach { (ruta, titulo) ->
                    NavigationBarItem(
                        selected = backStack.firstOrNull() == ruta,
                        onClick = {
                            backStack.clear()
                            backStack.add(ruta)
                        },
                        icon = { /* Icon(...) */ },
                        label = { Text(titulo) }
                    )
                }
            }
        }
    ) { padding ->
        NavDisplay(
            backStack = backStack,
            modifier = Modifier.padding(padding),
            onBack = { backStack.removeLastOrNull() },
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator()
            ),
            entryProvider = entryProvider { /* tus entry<...> */ }
        )
    }
}
```

Con esto, al cambiar de pestaña se pierde lo que había abierto dentro de la anterior. Si quieres que cada pestaña recuerde su propio historial, se usa **un back stack por pestaña**; la documentación oficial tiene una receta para eso. En tablets, cambia `NavigationBar` por `NavigationRail` (ver [08-disenos-responsivos.md](08-disenos-responsivos.md)).

## 9. Errores comunes

| Problema | Causa |
|---|---|
| La app se cierra al navegar a una pantalla nueva | Hiciste `backStack.add(X)` pero no hay `entry<X>` en el `entryProvider` |
| Crash al girar o al volver a la app | Una clave sin `@Serializable` o sin `NavKey` |
| El ViewModel conserva datos viejos al volver a entrar | Falta `rememberViewModelStoreNavEntryDecorator()` |
| El scroll de una lista se pierde al volver | Falta `rememberSaveableStateHolderNavEntryDecorator()` |
| Atrás cierra la app aunque hay pantallas | `onBack` no hace `removeLastOrNull()` |
| Un tutorial usa `navController.navigate(...)` | Es Navigation 2 |

---

## Ejercicios

1. **Decoradores.** Añade los dos `entryDecorators` a tu `AppNavigation`. Entra en Pedidos, cocina un plato, sal y vuelve a entrar. ¿El progreso sigue ahí? ¿Y sin los decoradores?
2. **Argumentos.** Crea `DetallePokemon(id, nombre)`. Al tocar un Pokémon en `HttpScreen`, abre una pantalla que muestre su nombre y su imagen (`AsyncImage` con `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${id}.png`).
3. **Volver al inicio.** En Settings, agrega un botón "Ir al inicio" que deje el back stack en `[Main]`. Pruébalo después de pasar por Pedidos → Settings.
4. **Pestañas.** Convierte `MainLayout` en una barra inferior con Inicio, Pedidos y Ajustes (punto 8).

## Fuentes

- [Navigation 3: conceptos básicos](https://developer.android.com/guide/navigation/navigation-3/basics)
- [Guardar y administrar el estado de navegación](https://developer.android.com/guide/navigation/navigation-3/save-state)
- [Notas de versión de Navigation 3](https://developer.android.com/jetpack/androidx/releases/navigation3) (1.2.0)
- [Notas de versión de Lifecycle](https://developer.android.com/jetpack/androidx/releases/lifecycle) (`lifecycle-viewmodel-navigation3` 2.11.0)
