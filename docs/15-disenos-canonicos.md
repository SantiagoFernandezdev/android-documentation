# Diseños canónicos: lista-detalle, panel de apoyo y feed

> Android recomienda tres diseños "de manual" (canónicos) que funcionan bien en cualquier tamaño. Material 3 Adaptive trae componentes listos para dos de ellos.
> Ejemplo: DogApp (lista de perros → detalle del perro).
> Antes conviene leer [Clases de tamaño de ventana](14-clases-tamano-ventana.md).

| Diseño | Para qué | Ejemplo | Componente |
|---|---|---|---|
| **Lista-detalle** | Explorar elementos y ver uno en detalle | Correo, chats, tu lista de perros | `NavigableListDetailPaneScaffold` |
| **Panel de apoyo** | Contenido principal + información extra relacionada | Un perro + consejos de cuidado | `NavigableSupportingPaneScaffold` |
| **Feed** | Muchas tarjetas para explorar | Noticias, galería de fotos | `LazyVerticalGrid` |

---

## 1. Dependencias

```toml
[versions]
adaptive = "1.3.0"

[libraries]
androidx-adaptive = { group = "androidx.compose.material3.adaptive", name = "adaptive", version.ref = "adaptive" }
androidx-adaptive-layout = { group = "androidx.compose.material3.adaptive", name = "adaptive-layout", version.ref = "adaptive" }
androidx-adaptive-navigation = { group = "androidx.compose.material3.adaptive", name = "adaptive-navigation", version.ref = "adaptive" }
# Solo si usas Navigation 3 (punto 4):
androidx-adaptive-navigation3 = { group = "androidx.compose.material3.adaptive", name = "adaptive-navigation3", version.ref = "adaptive" }
```

```kotlin
implementation(libs.androidx.adaptive)
implementation(libs.androidx.adaptive.layout)
implementation(libs.androidx.adaptive.navigation)
implementation(libs.androidx.adaptive.navigation3)
```

| Librería | Qué trae |
|---|---|
| `adaptive` | Lo básico: `currentWindowAdaptiveInfoV2()`, postura, pliegues |
| `adaptive-layout` | `ListDetailPaneScaffold`, `SupportingPaneScaffold`, `AnimatedPane` |
| `adaptive-navigation` | Las versiones "Navigable" (con botón atrás y animaciones) |
| `adaptive-navigation3` | `ListDetailSceneStrategy` para usarlo con Navigation 3 |

Las cuatro van siempre con **la misma versión** (1.3.0 es la estable al 20 de octubre de 2026).

---

## 2. Lista-detalle

### Cómo se comporta

| Ventana | Qué se ve |
|---|---|
| Compacta o mediana | **Un** panel: la lista. Al tocar un perro, el detalle ocupa toda la pantalla. Atrás vuelve a la lista. |
| Expandida o más | **Dos** paneles: lista a la izquierda, detalle a la derecha. |

Y cuando cambia el tamaño con la app abierta:

- De dos paneles a uno (por ejemplo, divides pantalla): se queda el **detalle** que estabas viendo.
- De solo-detalle a dos paneles: aparece la lista con ese perro **marcado**.
- De solo-lista a dos paneles: aparece la lista y un detalle **de relleno** ("Elige un perro").

Todo esto lo hace el componente por ti.

### Paso a paso con DogApp

```kotlin
import androidx.compose.material3.adaptive.ExperimentalMaterial3AdaptiveApi
import androidx.compose.material3.adaptive.layout.AnimatedPane
import androidx.compose.material3.adaptive.layout.ListDetailPaneScaffoldRole
import androidx.compose.material3.adaptive.navigation.NavigableListDetailPaneScaffold
import androidx.compose.material3.adaptive.navigation.rememberListDetailPaneScaffoldNavigator

@OptIn(ExperimentalMaterial3AdaptiveApi::class)
@Composable
fun DogListDetail(dogs: List<DogModel>) {
    // 1. El navegador recuerda qué panel se ve y qué perro está elegido.
    //    <Int> = el tipo de la "llave" del detalle: el id del perro.
    val navigator = rememberListDetailPaneScaffoldNavigator<Int>()
    val scope = rememberCoroutineScope()

    // 2. El scaffold decide si caben uno o dos paneles.
    NavigableListDetailPaneScaffold(
        navigator = navigator,
        listPane = {
            AnimatedPane {
                DogList(
                    dogs = dogs,
                    seleccionado = navigator.currentDestination?.contentKey,
                    onDogClick = { dog ->
                        // 3. navigateTo es suspend: se llama dentro de una corrutina.
                        scope.launch {
                            navigator.navigateTo(ListDetailPaneScaffoldRole.Detail, dog.id)
                        }
                    }
                )
            }
        },
        detailPane = {
            AnimatedPane {
                // 4. El detalle lee el id elegido.
                val id = navigator.currentDestination?.contentKey
                val dog = dogs.find { it.id == id }
                if (dog != null) {
                    DogDetail(dog)
                } else {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text("Elige un perro de la lista")
                    }
                }
            }
        }
    )
}
```

Qué hace cada pieza:

| Pieza | Para qué |
|---|---|
| `rememberListDetailPaneScaffoldNavigator<Int>()` | Guarda el estado (qué panel, qué id). **Sobrevive al giro** de pantalla. |
| `navigator.navigateTo(ListDetailPaneScaffoldRole.Detail, dog.id)` | "Muestra el detalle de este perro". En el teléfono abre el detalle; en la tablet lo pinta a la derecha. |
| `navigator.currentDestination?.contentKey` | El id del perro elegido (o `null`). |
| `AnimatedPane { }` | Envuelve cada panel para que entre y salga con animación. |
| `NavigableListDetailPaneScaffold` | Además maneja el **botón atrás** (y el "atrás predictivo"). |

> **La llave debe poder guardarse.** `Int`, `String` o una clase `@Parcelize` sirven. Así el perro elegido no se pierde al girar.

`DogList` y `DogDetail` son composables normales (los mismos que ya tienes). Que `DogList` reciba `seleccionado` sirve para marcar el perro elegido cuando se ven los dos paneles:

```kotlin
@Composable
fun DogList(dogs: List<DogModel>, seleccionado: Int?, onDogClick: (DogModel) -> Unit) {
    LazyColumn {
        items(dogs, key = { it.id }) { dog ->
            ListItem(
                headlineContent = { Text(dog.name) },
                supportingContent = { Text(dog.breed) },
                colors = ListItemDefaults.colors(
                    containerColor = if (dog.id == seleccionado) MaterialTheme.colorScheme.secondaryContainer
                                     else MaterialTheme.colorScheme.surface
                ),
                modifier = Modifier.clickable { onDogClick(dog) }
            )
        }
    }
}
```

### Conectarlo con tu ViewModel

```kotlin
@Composable
fun DogRoute(vm: DogViewModel = hiltViewModel()) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    when (val s = state) {
        is UiStateDog.LoadingDog -> DogLoading()
        is UiStateDog.ErrorDog -> DogError(s.error)
        is UiStateDog.SuccessDog -> DogListDetail(dogs = s.listDogs)
    }
}
```

Fíjate que **no hay ni un `if (esTablet)`**: el scaffold lee la ventana por dentro.

### Un botón "cerrar" en el detalle

```kotlin
IconButton(onClick = {
    scope.launch { navigator.navigateBack(BackNavigationBehavior.PopUntilScaffoldValueChange) }
}) {
    Icon(Icons.Default.Close, contentDescription = "Cerrar")
}
```

### ¿Qué hace el botón atrás?

Se configura con `defaultBackBehavior` en el scaffold. Las opciones:

| Opción | Qué hace al pulsar atrás |
|---|---|
| `PopUntilScaffoldValueChange` (**por defecto, recomendada**) | Retrocede hasta que cambia lo que se ve. En el teléfono, del detalle vuelve a la lista. En la tablet (dos paneles) sale de la pantalla. |
| `PopUntilContentChange` | Vuelve al perro que viste antes (Luna → Max → atrás → Luna). |
| `PopUntilCurrentDestinationChange` | Retrocede hasta que cambia el panel activo. |
| `PopLatest` | Quita solo el último paso. |

### Atrás predictivo

La animación de "asomar la pantalla anterior" al deslizar desde el borde:

- Con `targetSdk` 36 o más (tu caso) ya viene activada.
- Con versiones anteriores hay que poner `android:enableOnBackInvokedCallback="true"` en `<application>` del manifest.

---

## 3. Panel de apoyo

Un contenido **principal** y otro **de apoyo** que solo tiene sentido junto al principal.

> **Diferencia con lista-detalle:** el detalle de un perro tiene sentido solo. Unos "consejos de cuidado para Golden Retriever" solo tienen sentido al lado de la ficha de ese perro.

| Ventana | Qué se ve |
|---|---|
| Compacta | Solo el principal. El de apoyo se abre con un botón (o va debajo, o en una hoja inferior). |
| Mediana | 50 % y 50 % |
| Expandida | 70 % principal y 30 % apoyo |

```kotlin
@OptIn(ExperimentalMaterial3AdaptiveApi::class)
@Composable
fun DogConConsejos(dog: DogModel) {
    val navigator = rememberSupportingPaneScaffoldNavigator()
    val scope = rememberCoroutineScope()

    NavigableSupportingPaneScaffold(
        navigator = navigator,
        mainPane = {
            AnimatedPane(Modifier.safeContentPadding()) {
                Column {
                    DogDetail(dog)
                    // Si el panel de apoyo está escondido (teléfono), mostramos un botón para abrirlo.
                    if (navigator.scaffoldValue[SupportingPaneScaffoldRole.Supporting] == PaneAdaptedValue.Hidden) {
                        Button(onClick = {
                            scope.launch { navigator.navigateTo(SupportingPaneScaffoldRole.Supporting) }
                        }) {
                            Text("Ver consejos de cuidado")
                        }
                    }
                }
            }
        },
        supportingPane = {
            AnimatedPane(Modifier.safeContentPadding()) {
                Column {
                    // Si el panel de apoyo ocupa la pantalla, damos una X para cerrarlo.
                    if (navigator.scaffoldValue[SupportingPaneScaffoldRole.Supporting] == PaneAdaptedValue.Expanded) {
                        IconButton(
                            modifier = Modifier.align(Alignment.End),
                            onClick = { scope.launch { navigator.navigateBack() } }
                        ) {
                            Icon(Icons.Default.Close, contentDescription = "Cerrar")
                        }
                    }
                    Text("Consejos para ${dog.breed}", style = MaterialTheme.typography.titleMedium)
                    Text("Paseos diarios, cepillado semanal y revisión anual con el veterinario.")
                }
            }
        }
    )
}
```

| Pieza | Para qué |
|---|---|
| `rememberSupportingPaneScaffoldNavigator()` | Guarda si el panel de apoyo se ve o no |
| `scaffoldValue[SupportingPaneScaffoldRole.Supporting]` | `Hidden` (escondido) o `Expanded` (visible) |
| `navigateTo(SupportingPaneScaffoldRole.Supporting)` | Muestra el panel de apoyo |
| `navigateBack()` | Lo cierra |

Material recomienda que la **X de cerrar vaya a la derecha**.

> Existen también las versiones **sin** "Navigable": `ListDetailPaneScaffold` y `SupportingPaneScaffold`. Te dan más control, pero el botón atrás lo tienes que manejar tú (con `ThreePaneScaffoldPredictiveBackHandler`). Para empezar, usa las Navigable.

---

## 4. Lista-detalle con Navigation 3

Tú usas **Navigation 3** ([Navegación](07-navegacion.md)). Con Nav3 no usas el scaffold de arriba: le dices al `NavDisplay` que use una **estrategia de escena** (`SceneStrategy`). Una *escena* decide cuántas entradas del back stack se pintan a la vez.

- En el teléfono: una escena con una sola pantalla (como siempre).
- En la tablet: una escena con la lista **y** el detalle juntos.

```kotlin
import androidx.compose.material3.adaptive.ExperimentalMaterial3AdaptiveApi
import androidx.compose.material3.adaptive.navigation3.ListDetailSceneStrategy
import androidx.compose.material3.adaptive.navigation3.rememberListDetailSceneStrategy

// Las rutas (como ya las tienes en Routes.kt)
@Serializable data object DogListKey : NavKey
@Serializable data class DogDetailKey(val id: Int) : NavKey

@OptIn(ExperimentalMaterial3AdaptiveApi::class)
@Composable
fun AppNavigation(dogs: List<DogModel>) {
    val backStack = rememberNavBackStack(DogListKey)
    val listDetail = rememberListDetailSceneStrategy<NavKey>()

    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        sceneStrategies = listOf(listDetail),
        entryProvider = entryProvider {
            // La lista: se marca como panel de lista.
            entry<DogListKey>(
                metadata = ListDetailSceneStrategy.listPane(
                    detailPlaceholder = { Text("Elige un perro de la lista") }
                )
            ) {
                DogList(
                    dogs = dogs,
                    seleccionado = (backStack.lastOrNull() as? DogDetailKey)?.id,
                    onDogClick = { dog ->
                        // Quita el detalle anterior para no apilar detalles.
                        backStack.removeAll { it is DogDetailKey }
                        backStack.add(DogDetailKey(dog.id))
                    }
                )
            }
            // El detalle: se marca como panel de detalle.
            entry<DogDetailKey>(metadata = ListDetailSceneStrategy.detailPane()) { key ->
                dogs.find { it.id == key.id }?.let { DogDetail(it) }
            }
        }
    )
}
```

| Pieza | Para qué |
|---|---|
| `rememberListDetailSceneStrategy<NavKey>()` | Crea la estrategia que mira el tamaño de la ventana |
| `sceneStrategies = listOf(...)` | Le pasa la estrategia al `NavDisplay` (la forma vieja `sceneStrategy = a then b` está deprecada) |
| `ListDetailSceneStrategy.listPane(detailPlaceholder = { })` | "Esta entrada es la lista". El `detailPlaceholder` se ve a la derecha cuando aún no eliges nada |
| `ListDetailSceneStrategy.detailPane()` | "Esta entrada es el detalle" |
| `ListDetailSceneStrategy.extraPane()` | Un tercer panel opcional (por ejemplo, el perfil del dueño) |

Ojo con el import: la documentación de Navigation 3 también enseña a crear tu **propio** `ListDetailSceneStrategy` a mano. Si importas `androidx.compose.material3.adaptive.navigation3.ListDetailSceneStrategy`, usas el de Material, que es el recomendado.

Existe también `rememberSupportingPaneSceneStrategy()` para el panel de apoyo con Nav3.

---

## 5. Feed

Muchas tarjetas que se reacomodan solas. No necesita componente especial:

```kotlin
@Composable
fun DogFeed(dogs: List<DogModel>) {
    LazyVerticalGrid(
        columns = GridCells.Adaptive(minSize = 180.dp),
        contentPadding = PaddingValues(16.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        // Un título que ocupa todo el ancho de la fila
        item(span = { GridItemSpan(maxLineSpan) }) {
            Text("Perros en adopción", style = MaterialTheme.typography.headlineSmall)
        }
        items(dogs, key = { it.id }) { dog ->
            DogCard(nombre = dog.name, raza = dog.breed, descripcion = dog.description, imagenUrl = dog.image)
        }
    }
}
```

- `GridCells.Adaptive(minSize = 180.dp)`: en el teléfono queda como una lista de 1 o 2 columnas; en la tablet, 4 o 5.
- `GridItemSpan(maxLineSpan)`: ese elemento ocupa **toda la fila** (títulos, separadores, banners).

---

## Errores comunes

- **Llamar a `navigator.navigateTo(...)` fuera de una corrutina**: es `suspend`. Usa `scope.launch { }` con `rememberCoroutineScope()`.
- **Usar una llave que no se puede guardar** (un objeto normal) en `rememberListDetailPaneScaffoldNavigator<T>()`: al girar se pierde. Usa `Int`, `String` o `@Parcelize`.
- **Olvidar `AnimatedPane`**: los paneles aparecen y desaparecen de golpe.
- **Mezclar el scaffold con Navigation 3**: con Nav3 usa `ListDetailSceneStrategy`; sin Nav3, `NavigableListDetailPaneScaffold`. No los dos para la misma pantalla.
- **Apilar detalles en Nav3** (Luna, Max, Rocky…): quita el detalle anterior antes de agregar el nuevo.

---

## Ejercicios

1. **Lista-detalle sin Nav3.** En DogApp, cambia la pantalla de lista por `DogListDetail` del punto 2. Pruébalo en el emulador *Pixel Tablet* y en tu teléfono.
2. **Con Nav3.** Haz la versión del punto 4 en tu `AppNavigation`. ¿Qué pasa al girar la tablet a vertical (≈ 800 dp)? ¿Por qué?
3. **Panel de apoyo.** En el detalle de un perro, añade "Consejos de cuidado" como panel de apoyo (punto 3).
4. **Feed.** Pon un título "Perros en adopción" que ocupe toda la fila en tu grid.

---

## Fuentes

- [Diseños canónicos](https://developer.android.com/develop/ui/compose/layouts/adaptive/canonical-layouts)
- [Crear un diseño de lista-detalle](https://developer.android.com/develop/ui/compose/layouts/adaptive/list-detail)
- [Crear un diseño de panel de apoyo](https://developer.android.com/develop/ui/compose/layouts/adaptive/build-a-supporting-pane-layout)
- [Navigation 3: diseños personalizados con escenas](https://developer.android.com/guide/navigation/navigation-3/custom-layouts)
- [Notas de versión de Material 3 Adaptive](https://developer.android.com/jetpack/androidx/releases/compose-material3-adaptive)
