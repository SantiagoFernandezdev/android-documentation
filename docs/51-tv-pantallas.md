# Android TV 3: pantallas de catálogo

> Casi todas las apps de tele tienen las mismas pantallas: un **menú lateral**, un **inicio** con un carrusel de destacados y filas de contenido, una pantalla de **detalle**, una **búsqueda** y unos **ajustes**. En este tema las construimos con MVVM, Hilt y [Navigation 3](07-navegacion.md), cuidando el foco en cada paso.
> Vemos el **`NavigationDrawer`** (menú que se abre al ir a la izquierda), el **`Carousel`** de destacados, las **filas** con datos de un ViewModel, los estados de **carga y error** pensando en el foco, la pantalla de **detalle** con fondo a pantalla completa, la **búsqueda** con teclado en pantalla y **voz**, una **cuadrícula** de resultados y una pantalla de **ajustes**.
> Al final, **TatisNela TV navegable**: inicio, detalle, búsqueda, favoritos y ajustes, con datos que llegan de un repositorio.

| Pieza | Paquete o dependencia |
|---|---|
| `NavigationDrawer`, `ModalNavigationDrawer`, `Carousel`, `ListItem` | `androidx.tv.material3` (`tv-material` 1.1.0) |
| `LazyRow`, `LazyColumn`, `LazyVerticalGrid` | `androidx.compose.foundation` |
| `NavDisplay`, `rememberNavBackStack` | Navigation 3 (1.2.0, ya la tienes) |
| `RecognizerIntent` | Android (voz, sin dependencias) |

Antes, los temas [1](49-tv-fundamentos.md) y [2](50-tv-foco-componentes.md) de TV.

---

## 1. El mapa de la app

```
┌──────────┬──────────────────────────────────────┐
│ ☰ menú   │  Inicio: carrusel + filas            │
│  Inicio  │                                      │──OK──► Detalle ──OK──► Reproductor (tema 4)
│  Buscar  │  Buscar: teclado/voz + cuadrícula    │──OK──► Detalle
│  Favoritos│ Favoritos: cuadrícula               │──OK──► Detalle
│  Ajustes │  Ajustes: lista de opciones          │
└──────────┴──────────────────────────────────────┘
```

| Patrón de TV | Para qué |
|---|---|
| **Menú lateral** (drawer) | Secciones principales. Se abre al ir a la izquierda del todo |
| **Pestañas arriba** (`TabRow`) | Alternativa al menú lateral, cuando hay pocas secciones |
| **Carrusel** | 3-6 destacados grandes arriba del inicio |
| **Filas** | Una por categoría, se recorren con ← → |
| **Cuadrícula** | Resultados de búsqueda, favoritos, "ver todo" |
| **Detalle** | Fondo grande, información y botones de acción |

---

## 2. Datos: repositorio y ViewModel

### 2.1 Repositorio

```kotlin
interface RecetasRepository {
    fun observarTodas(): Flow<List<Receta>>
    fun observarFavoritas(): Flow<Set<Int>>
    suspend fun alternarFavorita(id: Int)
    suspend fun buscar(texto: String): List<Receta>
    suspend fun porId(id: Int): Receta?
}

@Singleton
class RecetasRepositoryDemo @Inject constructor() : RecetasRepository {
    private val favoritas = MutableStateFlow<Set<Int>>(emptySet())

    override fun observarTodas() = flow {
        delay(600)                       // simula la red
        emit(RecetasDemo.todas)
    }
    override fun observarFavoritas() = favoritas
    override suspend fun alternarFavorita(id: Int) =
        favoritas.update { if (id in it) it - id else it + id }
    override suspend fun buscar(texto: String) =
        RecetasDemo.todas.filter { it.titulo.contains(texto, ignoreCase = true) }
    override suspend fun porId(id: Int) = RecetasDemo.todas.find { it.id == id }
}

@Module @InstallIn(SingletonComponent::class)
abstract class TvDataModule {
    @Binds abstract fun recetas(impl: RecetasRepositoryDemo): RecetasRepository
}
```

> Cámbialo por una implementación con [Retrofit](03-retrofit.md) o [Firestore](46-firebase.md) cuando quieras. La UI no cambia.

### 2.2 ViewModel del inicio

```kotlin
data class InicioTvUiState(
    val cargando: Boolean = true,
    val destacadas: List<Receta> = emptyList(),
    val filas: List<Pair<String, List<Receta>>> = emptyList(),
    val error: String? = null,
)

@HiltViewModel
class InicioTvViewModel @Inject constructor(
    repo: RecetasRepository,
) : ViewModel() {

    private val reintentar = MutableStateFlow(0)

    val estado: StateFlow<InicioTvUiState> = reintentar
        .flatMapLatest {
            repo.observarTodas()
                .map { todas ->
                    InicioTvUiState(
                        cargando = false,
                        destacadas = todas.take(4),
                        filas = todas.groupBy { it.categoria }.toList(),
                    )
                }
                .onStart { emit(InicioTvUiState(cargando = true)) }
                .catch { emit(InicioTvUiState(cargando = false, error = "No se pudo cargar el catálogo")) }
        }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), InicioTvUiState())

    fun reintentar() = reintentar.update { it + 1 }
}
```

---

## 3. El menú lateral: `NavigationDrawer`

### 3.1 Cómo funciona

- **Cerrado**: una columna estrecha de iconos a la izquierda.
- Al llevar el foco a la izquierda del todo, **se abre** y muestra los textos.
- Al elegir una opción o volver a la derecha, **se cierra**.

| Componente | El contenido… |
|---|---|
| `NavigationDrawer` | Se **desplaza** a la derecha al abrirse |
| `ModalNavigationDrawer` | Queda **debajo**; el menú se dibuja encima con un velo oscuro |

### 3.2 Código

```kotlin
enum class SeccionTv(val titulo: String, val icono: ImageVector) {
    INICIO("Inicio", Icons.Default.Home),
    BUSCAR("Buscar", Icons.Default.Search),
    FAVORITOS("Favoritos", Icons.Default.Favorite),
    AJUSTES("Ajustes", Icons.Default.Settings),
}

@Composable
fun MenuLateral(
    seccion: SeccionTv,
    onSeccion: (SeccionTv) -> Unit,
    contenido: @Composable () -> Unit,
) {
    val estadoMenu = rememberDrawerState(DrawerValue.Closed)

    ModalNavigationDrawer(
        drawerState = estadoMenu,
        drawerContent = { valor ->
            Column(
                Modifier
                    .fillMaxHeight()
                    .background(MaterialTheme.colorScheme.surface)
                    .padding(12.dp)
                    .selectableGroup(),
                verticalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterVertically),
            ) {
                SeccionTv.entries.forEach { s ->
                    NavigationDrawerItem(
                        selected = s == seccion,
                        onClick = {
                            onSeccion(s)
                            estadoMenu.setValue(DrawerValue.Closed)
                        },
                        leadingContent = { Icon(s.icono, contentDescription = null) },
                    ) {
                        Text(s.titulo)
                    }
                }
            }
        },
    ) {
        contenido()
    }
}
```

> El parámetro `valor` (`DrawerValue.Open` o `Closed`) te permite cambiar el contenido del menú según esté abierto, por ejemplo mostrar el logo grande solo al abrirse.

> **Al abrir el menú, el foco debe ir a la sección actual**, no a la primera. `NavigationDrawerItem` con `selected = true` ya lo hace gracias al `selectableGroup`. Si no, usa `focusProperties { onEnter = { ... } }` como en el [tema 2](50-tv-foco-componentes.md).

---

## 4. Navegación con Navigation 3

Las **secciones** del menú son la raíz; desde cualquiera se apilan **detalle** y **reproductor**.

```kotlin
@Serializable sealed interface RutaTv : NavKey
@Serializable data object InicioTv : RutaTv
@Serializable data object BuscarTv : RutaTv
@Serializable data object FavoritosTv : RutaTv
@Serializable data object AjustesTv : RutaTv
@Serializable data class DetalleTv(val recetaId: Int) : RutaTv
@Serializable data class ReproductorTv(val recetaId: Int) : RutaTv

@Composable
fun TvNavegacion() {
    val backStack = rememberNavBackStack(InicioTv)
    val raiz = backStack.first()
    val seccion = when (raiz) {
        BuscarTv -> SeccionTv.BUSCAR
        FavoritosTv -> SeccionTv.FAVORITOS
        AjustesTv -> SeccionTv.AJUSTES
        else -> SeccionTv.INICIO
    }
    val enRaiz = backStack.size == 1

    val contenido: @Composable () -> Unit = {
        NavDisplay(
            backStack = backStack,
            onBack = { backStack.removeLastOrNull() },
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator(),
            ),
            entryProvider = entryProvider {
                entry<InicioTv> { InicioTvScreen(onAbrir = { backStack.add(DetalleTv(it.id)) }) }
                entry<BuscarTv> { BuscarTvScreen(onAbrir = { backStack.add(DetalleTv(it.id)) }) }
                entry<FavoritosTv> { FavoritosTvScreen(onAbrir = { backStack.add(DetalleTv(it.id)) }) }
                entry<AjustesTv> { AjustesTvScreen() }
                entry<DetalleTv> { k ->
                    DetalleTvScreen(k.recetaId, onReproducir = { backStack.add(ReproductorTv(k.recetaId)) })
                }
                entry<ReproductorTv> { k -> ReproductorTvScreen(k.recetaId) }   // tema 4
            },
        )
    }

    if (enRaiz) {
        MenuLateral(seccion = seccion, onSeccion = { s ->
            val nueva = when (s) {
                SeccionTv.INICIO -> InicioTv
                SeccionTv.BUSCAR -> BuscarTv
                SeccionTv.FAVORITOS -> FavoritosTv
                SeccionTv.AJUSTES -> AjustesTv
            }
            backStack.clear(); backStack.add(nueva)
        }) { contenido() }
    } else {
        contenido()          // detalle y reproductor, a pantalla completa, sin menú
    }
}
```

> **Atrás** en detalle vuelve a la sección. En una sección que no es Inicio, lo esperado en TV es que Atrás **vuelva a Inicio** (y en Inicio, salga). Añádelo con un `BackHandler(enabled = raiz != InicioTv && enRaiz) { backStack.clear(); backStack.add(InicioTv) }`.

---

## 5. El inicio: carrusel y filas

### 5.1 `Carousel`

```kotlin
@OptIn(ExperimentalTvMaterial3Api::class)
@Composable
fun CarruselDestacadas(
    recetas: List<Receta>,
    onAbrir: (Receta) -> Unit,
    modifier: Modifier = Modifier,
) {
    val estado = rememberCarouselState()

    Carousel(
        itemCount = recetas.size,
        carouselState = estado,
        autoScrollDurationMillis = 6_000,
        modifier = modifier
            .fillMaxWidth()
            .height(320.dp)
            .padding(horizontal = TvMargenes.horizontal),
        contentTransformStartToEnd = fadeIn(tween(800)) togetherWith fadeOut(tween(800)),
        contentTransformEndToStart = fadeIn(tween(800)) togetherWith fadeOut(tween(800)),
    ) { i ->
        val r = recetas[i]
        Box(Modifier.fillMaxSize().clip(RoundedCornerShape(16.dp))) {
            AsyncImage(
                model = r.fondoUrl, contentDescription = null,
                contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize(),
            )
            Box(Modifier.fillMaxSize().background(
                Brush.horizontalGradient(0f to Color.Black.copy(alpha = 0.85f), 0.6f to Color.Transparent)
            ))
            Column(
                Modifier.align(Alignment.CenterStart).padding(32.dp).fillMaxWidth(0.5f)
            ) {
                Text(r.titulo, style = MaterialTheme.typography.displaySmall, color = Color.White)
                Spacer(Modifier.height(8.dp))
                Text(r.descripcion, style = MaterialTheme.typography.bodyLarge, color = Color.White.copy(alpha = 0.85f), maxLines = 2)
                Spacer(Modifier.height(16.dp))
                Button(onClick = { onAbrir(r) }) { Text("Ver receta") }
            }
        }
    }
}
```

| Detalle | Por qué |
|---|---|
| `autoScrollDurationMillis` | Pasa solo al siguiente cada 6 s. **Se pausa** cuando el carrusel tiene el foco |
| ← → con el carrusel enfocado | Cambian de elemento |
| ↓ | Baja a las filas |
| Indicador de posición | Puedes añadir `CarouselDefaults.IndicatorRow(...)` dentro del `Box` |

> El carrusel está marcado como experimental en algunas versiones (`@OptIn(ExperimentalTvMaterial3Api::class)`). Si ya no lo está en la tuya, el `@OptIn` sobra pero no molesta.

### 5.2 La pantalla con sus estados

En la tele, cada estado debe tener **algo enfocable**, o el usuario se queda "sin mando":

| Estado | Qué mostrar | Qué tiene el foco |
|---|---|---|
| Cargando | Indicador o filas "esqueleto" | Nada (no hace falta) |
| Error | Mensaje + botón **Reintentar** | **El botón** |
| Vacío | Mensaje + botón **Buscar** | El botón |
| Datos | Carrusel + filas | El carrusel (o la primera tarjeta) |

```kotlin
@Composable
fun InicioTvScreen(
    onAbrir: (Receta) -> Unit,
    vm: InicioTvViewModel = hiltViewModel(),
) {
    val estado by vm.estado.collectAsStateWithLifecycle()

    when {
        estado.cargando -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            CircularProgressIndicator()     // de androidx.compose.material3: tv-material no tiene
        }
        estado.error != null -> ErrorTv(estado.error!!, onReintentar = vm::reintentar)
        else -> {
            val inicio = remember { FocusRequester() }
            LaunchedEffect(Unit) { inicio.requestFocus() }

            LazyColumn(
                contentPadding = PaddingValues(vertical = TvMargenes.vertical),
                verticalArrangement = Arrangement.spacedBy(32.dp),
            ) {
                item(key = "carrusel") {
                    CarruselDestacadas(estado.destacadas, onAbrir, Modifier.focusRequester(inicio))
                }
                items(estado.filas, key = { it.first }) { (categoria, recetas) ->
                    FilaRecetas(
                        titulo = categoria, recetas = recetas,
                        onAbrir = onAbrir, onEnfocada = { },
                    )
                }
            }
        }
    }
}

@Composable
fun ErrorTv(mensaje: String, onReintentar: () -> Unit) {
    val boton = remember { FocusRequester() }
    LaunchedEffect(Unit) { boton.requestFocus() }
    Column(
        Modifier.fillMaxSize(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Text(mensaje, style = MaterialTheme.typography.headlineSmall)
        Spacer(Modifier.height(24.dp))
        Button(onClick = onReintentar, modifier = Modifier.focusRequester(boton)) { Text("Reintentar") }
    }
}
```

`FilaRecetas` es la del [tema 2](50-tv-foco-componentes.md).

---

## 6. Detalle

### 6.1 Diseño típico

```
┌─────────────────────────────────────────────────┐
│ (imagen de fondo a pantalla completa, oscurecida)│
│                                                 │
│  Ajiaco santafereño                             │
│  Sopas · 90 min                                 │
│  Tres papas, pollo y guascas…                   │
│                                                 │
│  [▶ Reproducir]  [♡ Favorito]                   │
│                                                 │
│  Más sopas:  [ ] [ ] [ ] [ ]                    │
└─────────────────────────────────────────────────┘
```

### 6.2 ViewModel con argumento

```kotlin
data class DetalleTvUiState(
    val receta: Receta? = null,
    val favorita: Boolean = false,
    val relacionadas: List<Receta> = emptyList(),
    val noExiste: Boolean = false,
)

@HiltViewModel(assistedFactory = DetalleTvViewModel.Factory::class)
class DetalleTvViewModel @AssistedInject constructor(
    @Assisted private val recetaId: Int,
    private val repo: RecetasRepository,
) : ViewModel() {

    val estado: StateFlow<DetalleTvUiState> = combine(
        repo.observarTodas(), repo.observarFavoritas()
    ) { todas, favs ->
        val r = todas.find { it.id == recetaId }
        DetalleTvUiState(
            receta = r,
            favorita = recetaId in favs,
            relacionadas = todas.filter { it.categoria == r?.categoria && it.id != recetaId },
            noExiste = r == null,
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), DetalleTvUiState())

    fun alternarFavorita() = viewModelScope.launch { repo.alternarFavorita(recetaId) }

    @AssistedFactory interface Factory { fun create(recetaId: Int): DetalleTvViewModel }
}
```

### 6.3 Pantalla

```kotlin
@Composable
fun DetalleTvScreen(recetaId: Int, onReproducir: () -> Unit) {
    val vm = hiltViewModel<DetalleTvViewModel, DetalleTvViewModel.Factory> { it.create(recetaId) }
    val estado by vm.estado.collectAsStateWithLifecycle()
    val r = estado.receta ?: return
    val reproducir = remember { FocusRequester() }
    LaunchedEffect(r.id) { reproducir.requestFocus() }

    Box(Modifier.fillMaxSize()) {
        FondoReceta(r)                                  // del tema 2

        LazyColumn(
            contentPadding = PaddingValues(top = 96.dp, bottom = 48.dp),
            verticalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            item {
                Column(Modifier.padding(horizontal = TvMargenes.horizontal).fillMaxWidth(0.55f)) {
                    Text(r.titulo, style = MaterialTheme.typography.displayMedium)
                    Text("${r.categoria} · ${r.minutos} min", style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.height(12.dp))
                    Text(r.descripcion, style = MaterialTheme.typography.bodyLarge)
                    Spacer(Modifier.height(24.dp))
                    Row(Modifier.focusGroup(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Button(onClick = onReproducir, modifier = Modifier.focusRequester(reproducir)) {
                            Icon(Icons.Default.PlayArrow, null); Spacer(Modifier.width(8.dp)); Text("Reproducir")
                        }
                        OutlinedButton(onClick = vm::alternarFavorita) {
                            Icon(if (estado.favorita) Icons.Default.Favorite else Icons.Default.FavoriteBorder, null)
                            Spacer(Modifier.width(8.dp))
                            Text(if (estado.favorita) "En favoritos" else "Favorito")
                        }
                    }
                }
            }
            if (estado.relacionadas.isNotEmpty()) {
                item {
                    FilaRecetas("Más ${r.categoria.lowercase()}", estado.relacionadas, onAbrir = { }, onEnfocada = { })
                }
            }
        }
    }
}
```

> El `onAbrir` de las relacionadas debería apilar otro `DetalleTv`. Pásalo desde `TvNavegacion` igual que `onReproducir`.

---

## 7. Búsqueda: teclado y voz

### 7.1 El campo de texto

`tv-material` **no** tiene `TextField`. Usa el de `androidx.compose.material3` (o `BasicTextField`). Al enfocarlo y pulsar OK, la tele abre su **teclado en pantalla**.

```kotlin
import androidx.compose.material3.OutlinedTextField   // excepción: este sí del Material normal

OutlinedTextField(
    value = texto,
    onValueChange = onTexto,
    placeholder = { androidx.compose.material3.Text("Buscar recetas") },
    singleLine = true,
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
    keyboardActions = KeyboardActions(onSearch = { onBuscar() }),
    modifier = Modifier.width(480.dp),
)
```

### 7.2 Buscar por voz

Muchos mandos tienen **micrófono**. Puedes lanzar el reconocimiento de voz del sistema:

```kotlin
@Composable
fun BotonVoz(onTexto: (String) -> Unit) {
    val context = LocalContext.current
    val disponible = remember { SpeechRecognizer.isRecognitionAvailable(context) }
    if (!disponible) return

    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        val texto = r.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (texto != null) onTexto(texto)
    }

    IconButton(onClick = {
        launcher.launch(
            Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_PROMPT, "¿Qué receta buscas?")
        )
    }) { Icon(Icons.Default.Mic, contentDescription = "Buscar por voz") }
}
```

> No hace falta pedir permiso de micrófono: la que escucha es la app del sistema, no la tuya.

### 7.3 ViewModel con búsqueda mientras escribe

```kotlin
@HiltViewModel
class BuscarTvViewModel @Inject constructor(private val repo: RecetasRepository) : ViewModel() {

    val texto = MutableStateFlow("")

    val resultados: StateFlow<List<Receta>> = texto
        .debounce(300)                 // espera a que deje de escribir
        .map { it.trim() }
        .distinctUntilChanged()
        .mapLatest { if (it.length < 2) emptyList() else repo.buscar(it) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    fun onTexto(v: String) { texto.value = v }
}
```

`debounce` y `mapLatest` los viste en [Flows](40-kotlin-flows.md).

### 7.4 Cuadrícula de resultados

```kotlin
@Composable
fun CuadriculaRecetas(recetas: List<Receta>, onAbrir: (Receta) -> Unit) {
    LazyVerticalGrid(
        columns = GridCells.Fixed(4),
        modifier = Modifier.focusRestorer(),
        contentPadding = PaddingValues(horizontal = TvMargenes.horizontal, vertical = 24.dp),
        horizontalArrangement = Arrangement.spacedBy(20.dp),
        verticalArrangement = Arrangement.spacedBy(24.dp),
    ) {
        items(recetas, key = { it.id }) { r ->
            RecetaCard(r, onClick = { onAbrir(r) }, onEnfocada = { }, modifier = Modifier.fillMaxWidth())
        }
    }
}
```

### 7.5 Pantalla de búsqueda

```kotlin
@Composable
fun BuscarTvScreen(onAbrir: (Receta) -> Unit, vm: BuscarTvViewModel = hiltViewModel()) {
    val texto by vm.texto.collectAsStateWithLifecycle()
    val resultados by vm.resultados.collectAsStateWithLifecycle()

    Column(Modifier.fillMaxSize().padding(top = TvMargenes.vertical)) {
        Row(
            Modifier.padding(horizontal = TvMargenes.horizontal),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            OutlinedTextField(
                value = texto, onValueChange = vm::onTexto, singleLine = true,
                placeholder = { androidx.compose.material3.Text("Buscar recetas") },
                modifier = Modifier.width(480.dp),
            )
            Spacer(Modifier.width(12.dp))
            BotonVoz(onTexto = vm::onTexto)
        }
        if (texto.length >= 2 && resultados.isEmpty()) {
            Text("Sin resultados para \"$texto\"", Modifier.padding(TvMargenes.horizontal))
        }
        CuadriculaRecetas(resultados, onAbrir)
    }
}
```

---

## 8. Ajustes

```kotlin
@Composable
fun AjustesTvScreen() {
    var subtitulos by rememberSaveable { mutableStateOf(true) }
    var calidad by rememberSaveable { mutableStateOf("Automática") }
    val primero = remember { FocusRequester() }
    LaunchedEffect(Unit) { primero.requestFocus() }

    LazyColumn(
        Modifier.fillMaxHeight().width(560.dp).padding(start = TvMargenes.horizontal),
        contentPadding = PaddingValues(vertical = TvMargenes.vertical),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        item { Text("Ajustes", style = MaterialTheme.typography.headlineMedium) }
        item {
            ListItem(
                selected = false,
                onClick = { subtitulos = !subtitulos },
                headlineContent = { Text("Subtítulos") },
                supportingContent = { Text("Mostrar subtítulos en los vídeos") },
                trailingContent = { Switch(checked = subtitulos, onCheckedChange = null) },
                modifier = Modifier.focusRequester(primero),
            )
        }
        item {
            ListItem(
                selected = false,
                onClick = {
                    calidad = when (calidad) { "Automática" -> "Alta"; "Alta" -> "Ahorro de datos"; else -> "Automática" }
                },
                headlineContent = { Text("Calidad de vídeo") },
                supportingContent = { Text(calidad) },
            )
        }
        item {
            ListItem(
                selected = false, onClick = { },
                headlineContent = { Text("Versión") },
                supportingContent = { Text(BuildConfig.VERSION_NAME) },
            )
        }
    }
}
```

> Guarda los ajustes en [DataStore](06-datastore.md) con un ViewModel, como en el móvil. Aquí van en `rememberSaveable` para mantener el ejemplo corto.

---

## 9. Proyecto: TatisNela TV navegable

Junta todo lo anterior:

1. **`TvActivity`** con `TatisNelaTvTheme { TvNavegacion() }`.
2. **Repositorio** `RecetasRepositoryDemo` con Hilt.
3. **Inicio**: carrusel con 4 destacadas + filas por categoría; estados de carga y error con foco.
4. **Detalle**: fondo, botones Reproducir y Favorito, fila de relacionadas que abre otro detalle.
5. **Buscar**: campo de texto, voz y cuadrícula de 4 columnas.
6. **Favoritos**: `CuadriculaRecetas` con las recetas cuyo id está en `observarFavoritas()`. Si está vacía, mensaje y botón "Ir a Inicio".
7. **Ajustes**: subtítulos y calidad.
8. Menú lateral solo en las secciones raíz.

### Comprobaciones con el mando

| Prueba | Resultado esperado |
|---|---|
| Abrir la app | Foco en el carrusel; pasa solo cada 6 s cuando no tiene foco |
| ← desde el carrusel | Se abre el menú con "Inicio" enfocado |
| Elegir "Buscar" | Se cierra el menú y aparece la búsqueda |
| Escribir "aj" | Aparece "Ajiaco" en la cuadrícula |
| OK en una receta | Detalle con el foco en **Reproducir** |
| Favorito y volver a Favoritos | La receta aparece en la cuadrícula |
| Atrás desde Detalle | Vuelve a la sección, con el foco en la tarjeta de donde vino |
| Atrás desde Buscar | Vuelve a Inicio |
| Atrás desde Inicio | Sale de la app |
| Modo avión con el error forzado | Mensaje y foco en **Reintentar** |

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Menú de secciones | `ModalNavigationDrawer` / `NavigationDrawer` + `NavigationDrawerItem` |
| Destacados grandes | `Carousel` + `rememberCarouselState` |
| Filas por categoría | `LazyColumn` de `LazyRow` con `focusRestorer` |
| Cuadrícula | `LazyVerticalGrid(GridCells.Fixed(4))` |
| Navegar | Navigation 3: secciones en la raíz, detalle apilado |
| Estados de carga y error | Siempre algo enfocable (botón Reintentar) |
| Texto en TV | `OutlinedTextField` de Material 3 normal (tv-material no tiene) |
| Voz | `RecognizerIntent.ACTION_RECOGNIZE_SPEECH` |
| Búsqueda mientras escribe | `debounce` + `mapLatest` |
| Ajustes | `ListItem` con `Switch` dentro |

---

## Errores comunes

- **El menú lateral no se abre**: nada enfocable a la izquierda del contenido lleva el foco al menú; revisa que el contenido no tenga `focusProperties { left = Cancel }`.
- **Al abrir el menú, el foco va a la primera opción**: falta `selected` correcto o `selectableGroup()`.
- **El carrusel no avanza solo**: tiene el foco (se pausa a propósito) o `itemCount` es 0.
- **La pantalla de error no responde al mando**: no hay nada enfocable. Pide el foco en el botón.
- **Al volver del detalle, el foco está en la primera fila**: faltan `key` en los `items` del `LazyColumn` y del `LazyRow`, o falta `focusRestorer`.
- **El teclado en pantalla no aparece**: estás usando un campo de `tv-material` inexistente o un `Text`. Usa `OutlinedTextField`/`BasicTextField`.
- **La búsqueda lanza una petición por letra**: falta `debounce`.
- **`ExperimentalTvMaterial3Api` en rojo**: añade `@OptIn(ExperimentalTvMaterial3Api::class)`.

---

## Ejercicios

1. **Pestañas.** Haz una versión del inicio con `TabRow` arriba (Inicio, Sopas, Platos fuertes, Postres) en vez del menú lateral y compara cuál es más cómoda.
2. **Ver todo.** Al final de cada fila, añade una tarjeta "Ver todo" que abra una cuadrícula con todas las recetas de esa categoría.
3. **Esqueletos.** Mientras carga, muestra filas de tarjetas grises que "laten" (ver [Animaciones](19-animaciones-compose.md)) en vez de un círculo.
4. **Búsquedas recientes.** Guarda las últimas 5 búsquedas en DataStore y muéstralas como `SuggestionChip` debajo del campo.
5. **Ajustes reales.** Pasa los ajustes a un `AjustesTvViewModel` con DataStore.

---

## Fuentes

- [Usar Jetpack Compose en Android TV](https://developer.android.com/training/tv/playback/compose)
- [Navegación en TV](https://developer.android.com/design/ui/tv/guides/components/navigation-drawer)
- [Carrusel en TV](https://developer.android.com/design/ui/tv/guides/components/carousel)
- [Referencia de `androidx.tv.material3`](https://developer.android.com/reference/kotlin/androidx/tv/material3/package-summary)
- [Patrones de diseño para TV: catálogo y detalle](https://developer.android.com/design/ui/tv/guides/styles/layouts)
- [Búsqueda en apps de TV](https://developer.android.com/training/tv/discovery/in-app-search)
- [`RecognizerIntent`](https://developer.android.com/reference/android/speech/RecognizerIntent)
- [Muestra oficial: JetStream (Compose para TV)](https://github.com/android/tv-samples/tree/main/JetStreamCompose)
