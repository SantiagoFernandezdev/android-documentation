# Pruebas: que tu app no se rompa sin que te enteres

> Una **prueba** es código que comprueba que otro código hace lo que debe. La ejecutas con un botón y te dice en segundos si algo se rompió. Sin pruebas, cada cambio te obliga a revisar la app a mano… y siempre se escapa algo.
> Vemos los tipos de prueba (la **pirámide**), **JUnit** para funciones puras, **fakes** y **MockK** para aislar dependencias, cómo probar **corrutinas** y **ViewModels** con `StateFlow` (con `kotlinx-coroutines-test` y **Turbine**), **Room** en memoria, pruebas de **interfaz con Compose**, **Hilt** en pruebas, **Robolectric** y cómo ejecutarlas desde Android Studio y Gradle.
> Al final, la **batería de pruebas de TatisNela**: el traductor de deep links, el ViewModel de cocina, el de login, el DAO de Room y la pantalla de cocina en Compose.

| Pieza | Dependencia | Versión |
|---|---|---|
| JUnit 4 | `junit:junit` | 4.13.2 |
| Corrutinas en pruebas | `org.jetbrains.kotlinx:kotlinx-coroutines-test` | 1.10.2 |
| Probar `Flow` | `app.cash.turbine:turbine` | 1.2.1 |
| Mocks | `io.mockk:mockk` (y `mockk-android`) | 1.14.13 |
| Android sin emulador | `org.robolectric:robolectric` | 4.18.1 |
| Pruebas en dispositivo | `androidx.test.ext:junit`, `androidx.test:runner` | 1.3.0 / 1.7.0 |
| Compose | `androidx.compose.ui:ui-test-junit4`, `ui-test-manifest` | por el BoM de Compose |
| Hilt | `com.google.dagger:hilt-android-testing` | 2.60.1 |
| Room | `androidx.room:room-testing` | 3.0.3 |

---

## 1. Por qué y qué probar

### 1.1 La pirámide

```
            ▲  Pocas, lentas, en emulador
           ╱ ╲      Pruebas de extremo a extremo (toda la app)
          ╱───╲
         ╱     ╲    Pruebas de interfaz (Compose, una pantalla)
        ╱───────╲
       ╱         ╲  Pruebas de integración (Room, repositorio + DAO)
      ╱───────────╲
     ╱             ╲ Pruebas unitarias (funciones, ViewModels)
    ╱───────────────╲   Muchas, rápidas, sin emulador
```

| Tipo | Carpeta | Corre en | Velocidad | Prueba… |
|---|---|---|---|---|
| **Unitaria** | `src/test/` | Tu ordenador (JVM) | Milisegundos | Una función, un ViewModel, un repositorio con fakes |
| **Unitaria con Robolectric** | `src/test/` | JVM simulando Android | Segundos | Código que usa clases de Android (`Uri`, `Context`) |
| **Instrumentada** | `src/androidTest/` | Emulador o móvil | Segundos o minutos | Room real, Compose, Hilt, la app entera |

> **Regla práctica:** cuanta más lógica saques de las pantallas y las pongas en el ViewModel y en funciones puras, más fácil es probar. Por eso usamos MVVM: el ViewModel se prueba **sin** emulador.

### 1.2 Qué merece una prueba

- Cálculos: totales, descuentos, propinas.
- Transformaciones: de `PedidoFs` a `Pedido`, de `Uri` a rutas.
- Decisiones del ViewModel: "si el servidor da 401, mostrar este mensaje".
- Errores: sin red, datos vacíos, ids rotos.
- Cada **bug** que arregles: escribe primero la prueba que lo reproduce.

No merece la pena probar código de Android o de librerías (que `Text` muestra texto) ni getters triviales.

---

## 2. Dependencias

```toml
[versions]
junit = "4.13.2"
coroutinesTest = "1.10.2"
turbine = "1.2.1"
mockk = "1.14.13"
robolectric = "4.18.1"
androidxTestExt = "1.3.0"
androidxTestRunner = "1.7.0"

[libraries]
junit = { group = "junit", name = "junit", version.ref = "junit" }
kotlinx-coroutines-test = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-test", version.ref = "coroutinesTest" }
turbine = { group = "app.cash.turbine", name = "turbine", version.ref = "turbine" }
mockk = { group = "io.mockk", name = "mockk", version.ref = "mockk" }
mockk-android = { group = "io.mockk", name = "mockk-android", version.ref = "mockk" }
robolectric = { group = "org.robolectric", name = "robolectric", version.ref = "robolectric" }
androidx-test-ext-junit = { group = "androidx.test.ext", name = "junit", version.ref = "androidxTestExt" }
androidx-test-runner = { group = "androidx.test", name = "runner", version.ref = "androidxTestRunner" }
androidx-compose-ui-test-junit4 = { group = "androidx.compose.ui", name = "ui-test-junit4" }
androidx-compose-ui-test-manifest = { group = "androidx.compose.ui", name = "ui-test-manifest" }
hilt-android-testing = { group = "com.google.dagger", name = "hilt-android-testing", version.ref = "hilt" }
androidx-room-testing = { group = "androidx.room", name = "room-testing", version.ref = "room" }
```

```kotlin
// app/build.gradle.kts
android {
    defaultConfig {
        testInstrumentationRunner = "com.example.tatisnelaexcercise.HiltTestRunner"  // sección 8
    }
    testOptions {
        unitTests.isIncludeAndroidResources = true   // para Robolectric
    }
}

dependencies {
    // src/test
    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.turbine)
    testImplementation(libs.mockk)
    testImplementation(libs.robolectric)

    // src/androidTest
    androidTestImplementation(libs.androidx.test.ext.junit)
    androidTestImplementation(libs.androidx.test.runner)
    androidTestImplementation(libs.kotlinx.coroutines.test)
    androidTestImplementation(libs.turbine)
    androidTestImplementation(libs.mockk.android)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.hilt.android.testing)
    androidTestImplementation(libs.androidx.room.testing)
    kspAndroidTest(libs.hilt.compiler)

    debugImplementation(libs.androidx.compose.ui.test.manifest)
}
```

---

## 3. JUnit: la primera prueba

### 3.1 Estructura: preparar, actuar, comprobar

```kotlin
// src/test/java/.../domain/CalculadoraPedidoTest.kt
class CalculadoraPedidoTest {

    @Test
    fun `total suma precio por cantidad de cada item`() {
        // Preparar (Arrange)
        val items = listOf(Item("Ajiaco", 18000, 2), Item("Limonada", 6000, 1))

        // Actuar (Act)
        val total = CalculadoraPedido.total(items)

        // Comprobar (Assert)
        assertEquals(42000, total)
    }

    @Test
    fun `pedido vacio cuesta cero`() {
        assertEquals(0, CalculadoraPedido.total(emptyList()))
    }

    @Test(expected = IllegalArgumentException::class)
    fun `cantidad negativa lanza error`() {
        CalculadoraPedido.total(listOf(Item("Ajiaco", 18000, -1)))
    }
}
```

| Pieza | Para qué |
|---|---|
| `@Test` | Marca una función como prueba |
| Nombre con comillas invertidas | Kotlin deja espacios en el nombre: la prueba se lee como una frase |
| `assertEquals(esperado, real)` | Falla si no son iguales. **El esperado va primero** |
| `assertTrue`, `assertNull`, `assertNotNull` | Otras comprobaciones |
| `@Before` / `@After` | Código que corre antes y después de **cada** prueba |

### 3.2 Ejecutar

- Pulsa el ▶ verde junto a la clase o la función en Android Studio.
- O en la terminal:

```bash
./gradlew test                         # todas las unitarias
./gradlew testDebugUnitTest --tests "*CalculadoraPedidoTest*"
./gradlew connectedDebugAndroidTest    # instrumentadas (con emulador abierto)
```

El informe HTML queda en `app/build/reports/tests/`.

---

## 4. Aislar dependencias: fakes y mocks

Un ViewModel depende de un repositorio, que depende de la red. En una prueba **no** quieres red: quieres controlar qué responde. Hay dos formas:

| | Fake | Mock (MockK) |
|---|---|---|
| Qué es | Una clase **tuya** que implementa la interfaz con datos en memoria | Un objeto generado que responde lo que le digas |
| Ventaja | Se comporta como el real, se reutiliza | Rápido de escribir, verifica llamadas |
| Inconveniente | Hay que escribirla | Pruebas frágiles si abusas |
| Recomendado por Google | **Sí, como opción preferida** | Para casos puntuales |

### 4.1 Un fake

```kotlin
class FakePedidosRepository : PedidosRepository {
    private val pedidos = MutableStateFlow<List<Pedido>>(emptyList())
    var fallarAlCambiar = false

    fun emitir(lista: List<Pedido>) { pedidos.value = lista }

    override fun observarActivos(): Flow<List<Pedido>> = pedidos

    override suspend fun crear(mesa: Int, cliente: String, total: Long) {
        pedidos.update { it + Pedido("id${it.size}", mesa, EstadoPedido.NUEVO, total, cliente, null) }
    }

    override suspend fun cambiarEstado(id: String, estado: EstadoPedido) {
        if (fallarAlCambiar) throw IOException("Sin red")
        pedidos.update { lista -> lista.map { if (it.id == id) it.copy(estado = estado) else it } }
    }
}
```

> Por eso en todos los temas pusimos **interfaces** (`PedidosRepository`) y no clases concretas en el ViewModel: así el fake encaja.

### 4.2 MockK

```kotlin
val repo = mockk<AuthRepository>()

coEvery { repo.iniciarSesion(any()) } throws HttpException(Response.error<Any>(401, "".toResponseBody()))
every { repo.sesion } returns flowOf(null)

// ... actuar ...

coVerify(exactly = 1) { repo.iniciarSesion(CredencialLogin.Contrasena("ana@x.com", "123456")) }
```

| Función | Para |
|---|---|
| `every { }` / `coEvery { }` | Qué devuelve una función normal / `suspend` |
| `returns`, `throws`, `answers { }` | La respuesta |
| `verify { }` / `coVerify { }` | Comprobar que se llamó |
| `mockk(relaxed = true)` | Devuelve valores vacíos para todo lo que no configures |
| `slot<T>()` + `capture(slot)` | Atrapar el argumento con el que se llamó |

---

## 5. Corrutinas en pruebas

### 5.1 `runTest`

Una prueba de una función `suspend` va dentro de `runTest`. Además, **salta los `delay`**: un `delay(5_000)` tarda 0 ms reales.

```kotlin
@Test
fun `reintenta tres veces antes de rendirse`() = runTest {
    var intentos = 0
    val resultado = runCatching {
        conReintentos(veces = 3) { intentos++; throw IOException() }
    }
    assertTrue(resultado.isFailure)
    assertEquals(3, intentos)
}
```

### 5.2 El problema de `Dispatchers.Main`

`viewModelScope` usa `Dispatchers.Main`, que en la JVM **no existe** (no hay hilo principal de Android). La prueba falla con *"Module with the Main dispatcher is missing"*. Se arregla cambiando `Main` por uno de prueba con una **regla** de JUnit:

```kotlin
// src/test/java/.../MainDispatcherRule.kt
class MainDispatcherRule(
    val dispatcher: TestDispatcher = UnconfinedTestDispatcher(),
) : TestWatcher() {
    override fun starting(description: Description) = Dispatchers.setMain(dispatcher)
    override fun finished(description: Description) = Dispatchers.resetMain()
}
```

Y en cada clase de prueba de ViewModel:

```kotlin
@get:Rule val mainRule = MainDispatcherRule()
```

| Dispatcher de prueba | Comportamiento |
|---|---|
| `UnconfinedTestDispatcher` | Ejecuta las corrutinas **al momento**. Lo más cómodo para ViewModels |
| `StandardTestDispatcher` | Las encola; avanzan con `advanceUntilIdle()` o `runCurrent()`. Para probar estados intermedios ("cargando") |

### 5.3 Inyecta los dispatchers

Si tu repositorio hace `withContext(Dispatchers.IO)`, mejor recibe el dispatcher por constructor (con Hilt, un `@IoDispatcher`). En la prueba le pasas el de prueba y todo corre en el mismo reloj virtual.

---

## 6. Probar ViewModels con `StateFlow`

### 6.1 El truco de `WhileSubscribed`

Nuestros ViewModels usan `stateIn(..., WhileSubscribed(5_000), inicial)`. Si nadie recolecta, el flujo **no arranca** y `estado.value` se queda en el inicial. En la prueba hay que recolectarlo. Dos formas:

```kotlin
// A) Un recolector en segundo plano
backgroundScope.launch(UnconfinedTestDispatcher(testScheduler)) { vm.estado.collect() }
assertEquals(3, vm.estado.value.nuevos.size)

// B) Con Turbine (recomendado)
vm.estado.test {
    assertEquals(3, awaitItem().nuevos.size)
}
```

### 6.2 Turbine

Turbine convierte un `Flow` en una "cola" de valores que vas sacando:

| Función | Hace |
|---|---|
| `flow.test { }` | Empieza a recolectar y te deja comprobar |
| `awaitItem()` | Espera el siguiente valor |
| `expectMostRecentItem()` | El último valor emitido |
| `skipItems(n)` | Ignora n valores |
| `awaitError()` | Espera un error |
| `cancelAndIgnoreRemainingEvents()` | Termina sin quejarse de lo que quede |
| `expectNoEvents()` | Falla si llegó algo |

> Al salir de `test { }`, Turbine falla si quedaron valores **sin consumir**. Es a propósito: te obliga a mirar todo lo que emite.

### 6.3 Un ejemplo completo

```kotlin
class CocinaViewModelTest {

    @get:Rule val mainRule = MainDispatcherRule()

    private val repo = FakePedidosRepository()
    private val crashlytics = mockk<FirebaseCrashlytics>(relaxed = true)
    private lateinit var vm: CocinaViewModel

    @Before fun setUp() { vm = CocinaViewModel(repo, crashlytics) }

    @Test
    fun `reparte los pedidos por estado`() = runTest {
        repo.emitir(listOf(pedido("1", EstadoPedido.NUEVO), pedido("2", EstadoPedido.NUEVO), pedido("3", EstadoPedido.LISTO)))

        vm.estado.test {
            val e = expectMostRecentItem()
            assertEquals(listOf("1", "2"), e.nuevos.map { it.id })
            assertEquals(listOf("3"), e.listos.map { it.id })
            assertTrue(e.enCocina.isEmpty())
        }
    }

    @Test
    fun `avanzar mueve un pedido nuevo a cocina`() = runTest {
        repo.emitir(listOf(pedido("1", EstadoPedido.NUEVO)))

        vm.estado.test {
            skipItems(1)                            // estado con el pedido en "nuevos"
            vm.avanzar(pedido("1", EstadoPedido.NUEVO))
            val e = expectMostRecentItem()
            assertTrue(e.nuevos.isEmpty())
            assertEquals("1", e.enCocina.single().id)
        }
    }

    private fun pedido(id: String, estado: EstadoPedido) =
        Pedido(id, mesa = 1, estado = estado, total = 10000, cliente = "Ana", creado = null)
}
```

---

## 7. Robolectric: Android en la JVM

Código que usa `Uri`, `Context`, `SharedPreferences` o recursos no corre en una prueba unitaria normal (*"Method parse in android.net.Uri not mocked"*). Robolectric simula Android en tu ordenador:

```kotlin
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class DeepLinksTest {

    @Test
    fun `plato valido abre menu y detalle`() {
        val rutas = DeepLinks.aRutas(Uri.parse("https://tatisnela.com/plato/7"))
        assertEquals(listOf(Main, Menu, DetallePlato(7)), rutas)
    }

    @Test
    fun `host ajeno devuelve null`() {
        assertNull(DeepLinks.aRutas(Uri.parse("https://otra.com/plato/7")))
    }
}
```

> Robolectric es más lento que una prueba pura (unos segundos al arrancar). Úsalo solo cuando haga falta.

---

## 8. Pruebas instrumentadas

### 8.1 Room en memoria

```kotlin
// src/androidTest/java/.../PedidoDaoTest.kt
@RunWith(AndroidJUnit4::class)
class PedidoDaoTest {

    private lateinit var db: AppDatabase
    private lateinit var dao: PedidoDao

    @Before fun crear() {
        db = Room.inMemoryDatabaseBuilder(
            ApplicationProvider.getApplicationContext(), AppDatabase::class.java
        ).allowMainThreadQueries().build()
        dao = db.pedidoDao()
    }

    @After fun cerrar() = db.close()

    @Test
    fun insertarYObservar() = runTest {
        dao.insertar(PedidoEntity(id = 1, mesa = 5, estado = "NUEVO", total = 36000))
        dao.observarTodos().test {
            assertEquals(5, awaitItem().single().mesa)
            cancelAndIgnoreRemainingEvents()
        }
    }
}
```

> `inMemoryDatabaseBuilder` crea una base que desaparece al cerrar: cada prueba empieza limpia. Para probar **migraciones** usa `MigrationTestHelper` de `room-testing` (ver [Room](05-room.md)).

### 8.2 Compose: probar una pantalla

Las pruebas de Compose buscan **nodos** (elementos en pantalla) por texto, descripción o etiqueta, hacen acciones y comprueban.

```kotlin
class CocinaScreenTest {

    @get:Rule val compose = createComposeRule()

    @Test
    fun muestraPedidoYAvanzaAlPulsar() {
        var avanzado: Pedido? = null
        val p = Pedido("1", 5, EstadoPedido.NUEVO, 36000, "Ana", null)

        compose.setContent {
            TatisNelaTheme {
                CocinaContenido(
                    estado = CocinaUiState(cargando = false, nuevos = listOf(p)),
                    onAvanzar = { avanzado = it },
                )
            }
        }

        compose.onNodeWithText("Mesa 5").assertIsDisplayed()
        compose.onNodeWithText("Nuevos (1)").assertIsDisplayed()
        compose.onNodeWithText("Empezar").performClick()

        assertEquals("1", avanzado?.id)
    }
}
```

> **Separa la pantalla en dos:** `CocinaScreen(vm)` que lee el ViewModel, y `CocinaContenido(estado, onAvanzar)` que solo dibuja. Pruebas `CocinaContenido` con el estado que quieras, sin ViewModel ni Hilt. Es el mismo patrón de "state hoisting" de [Estado en Compose](10-estado-en-compose.md).

| Buscar | Hacer | Comprobar |
|---|---|---|
| `onNodeWithText("Entrar")` | `performClick()` | `assertIsDisplayed()` |
| `onNodeWithContentDescription("Más")` | `performTextInput("ana@x.com")` | `assertIsEnabled()` / `assertIsNotEnabled()` |
| `onNodeWithTag("lista")` | `performScrollToIndex(20)` | `assertTextEquals("...")` |
| `onAllNodesWithText("Mesa")` | `performTextClearance()` | `assertCountEquals(3)` |
| `onNode(hasText("x") and hasClickAction())` | `performTouchInput { swipeLeft() }` | `assertDoesNotExist()` |

Para etiquetar algo sin texto: `Modifier.testTag("lista_pedidos")`.

**Esperar** algo asíncrono:

```kotlin
compose.waitUntil(timeoutMillis = 3_000) {
    compose.onAllNodesWithText("Mesa 5").fetchSemanticsNodes().isNotEmpty()
}
```

**Ver el árbol** cuando no encuentras un nodo:

```kotlin
compose.onRoot().printToLog("ARBOL")   // míralo en Logcat
```

### 8.3 Hilt en pruebas

Para probar una pantalla **con** su ViewModel real pero con repositorios falsos:

**1. Un runner que use la Application de prueba:**

```kotlin
// src/androidTest/java/.../HiltTestRunner.kt
class HiltTestRunner : AndroidJUnitRunner() {
    override fun newApplication(cl: ClassLoader?, name: String?, context: Context?): Application =
        super.newApplication(cl, HiltTestApplication::class.java.name, context)
}
```

(Ya lo pusimos en `testInstrumentationRunner`.)

**2. Reemplazar el módulo real por uno de prueba:**

```kotlin
// src/androidTest/java/.../FakeDataModule.kt
@Module
@TestInstallIn(components = [SingletonComponent::class], replaces = [PedidosModule::class])
abstract class FakeDataModule {
    @Binds @Singleton abstract fun pedidos(fake: FakePedidosRepositoryInyectable): PedidosRepository
}

@Singleton
class FakePedidosRepositoryInyectable @Inject constructor() : PedidosRepository by FakePedidosRepository()
```

**3. La prueba:**

```kotlin
@HiltAndroidTest
class CocinaHiltTest {

    @get:Rule(order = 0) val hilt = HiltAndroidRule(this)
    @get:Rule(order = 1) val compose = createAndroidComposeRule<MainActivity>()

    @Inject lateinit var repo: PedidosRepository

    @Before fun setUp() = hilt.inject()

    @Test
    fun pedidoCreadoApareceEnCocina() = runTest {
        repo.crear(mesa = 9, cliente = "Luis", total = 20000)
        compose.waitUntil { compose.onAllNodesWithText("Mesa 9").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Luis").assertIsDisplayed()
    }
}
```

| Pieza | Para qué |
|---|---|
| `@HiltAndroidTest` | Hilt genera los componentes para esta prueba |
| `HiltAndroidRule` (orden 0) | Prepara Hilt **antes** de abrir la Activity |
| `@TestInstallIn(replaces = ...)` | Cambia un módulo real por uno de prueba en **todas** las pruebas instrumentadas |
| `@UninstallModules` + `@BindValue` | Lo mismo, pero solo en **una** clase de prueba |
| `hilt.inject()` | Rellena los `@Inject` de la prueba |

> Para que `@TestInstallIn` funcione, `MainActivity` debe ser `@AndroidEntryPoint` y el módulo real (`PedidosModule`) debe estar separado de otros bindings que sí quieras mantener.

---

## 9. Más herramientas

| Herramienta | Para |
|---|---|
| **Compose Preview Screenshot Testing** | Compara capturas de tus `@Preview` con unas de referencia; detecta cambios visuales sin querer |
| **Espresso** | Pruebas de interfaz con Views (XML). En Compose no lo necesitas |
| **UI Automator** | Tocar cosas **fuera** de tu app (diálogo de permisos, notificaciones) |
| **Macrobenchmark** | Medir el arranque y la fluidez del scroll |
| **Firebase Test Lab** | Correr tus pruebas en muchos móviles reales en la nube |
| **Cobertura (Kover o JaCoCo)** | Ver qué líneas cubren tus pruebas |
| **GitHub Actions** | Ejecutar `./gradlew test` en cada push automáticamente |

### Ejecutar en cada push (GitHub Actions)

```yaml
# .github/workflows/pruebas.yml
name: Pruebas
on: [push, pull_request]
jobs:
  unitarias:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: 21 }
      - uses: gradle/actions/setup-gradle@v4
      - run: ./gradlew testDebugUnitTest
```

> Si usas `google-services.json` (Firebase) y no lo subes al repositorio, crea uno falso en el workflow o guárdalo como secreto.

---

## 10. Proyecto: la batería de pruebas de TatisNela

### 10.1 Estructura

```
app/src/
├── test/java/com/example/tatisnelaexcercise/
│   ├── MainDispatcherRule.kt
│   ├── fakes/
│   │   ├── FakePedidosRepository.kt
│   │   └── FakeAuthRepository.kt
│   ├── domain/CalculadoraPedidoTest.kt
│   ├── navigation/DeepLinksTest.kt          (Robolectric)
│   ├── cocina/CocinaViewModelTest.kt
│   └── login/LoginViewModelTest.kt
└── androidTest/java/com/example/tatisnelaexcercise/
    ├── HiltTestRunner.kt
    ├── di/FakeDataModule.kt
    ├── data/PedidoDaoTest.kt
    ├── cocina/CocinaScreenTest.kt
    └── cocina/CocinaHiltTest.kt
```

### 10.2 El ViewModel de login

```kotlin
class LoginViewModelTest {

    @get:Rule val mainRule = MainDispatcherRule()

    private val auth = mockk<AuthRepository>()
    private lateinit var vm: LoginViewModel

    @Before fun setUp() {
        every { auth.sesion } returns flowOf(null)
        vm = LoginViewModel(auth)
    }

    @Test
    fun `boton entrar desactivado con correo invalido`() {
        vm.onCorreo("ana")
        vm.onContrasena("123456")
        assertFalse(vm.estado.value.puedeEntrar)
    }

    @Test
    fun `401 muestra credenciales incorrectas`() = runTest {
        coEvery { auth.iniciarSesion(any()) } throws HttpException(Response.error<Any>(401, "".toResponseBody()))
        vm.onCorreo("ana@x.com"); vm.onContrasena("123456")

        vm.entrarConFormulario()

        val e = vm.estado.value
        assertFalse(e.cargando)
        assertEquals("Correo o contraseña incorrectos", e.error)
    }

    @Test
    fun `sin red muestra sin conexion`() = runTest {
        coEvery { auth.iniciarSesion(any()) } throws IOException()
        vm.onCorreo("ana@x.com"); vm.onContrasena("123456")
        vm.entrarConFormulario()
        assertEquals("Sin conexión", vm.estado.value.error)
    }

    @Test
    fun `login con formulario ofrece guardar la contrasena`() = runTest {
        coEvery { auth.iniciarSesion(any()) } just Runs
        vm.onCorreo("ana@x.com"); vm.onContrasena("123456")
        vm.entrarConFormulario()
        assertEquals(CredencialLogin.Contrasena("ana@x.com", "123456"), vm.estado.value.ofrecerGuardar)
    }

    @Test
    fun `login con Google no ofrece guardar`() = runTest {
        coEvery { auth.iniciarSesion(any()) } just Runs
        vm.entrarCon(CredencialLogin.Google("token"))
        assertNull(vm.estado.value.ofrecerGuardar)
    }
}
```

> `LoginViewModel.estado` es un `MutableStateFlow` expuesto directamente (no usa `stateIn`), por eso aquí basta con `vm.estado.value`. Con `UnconfinedTestDispatcher`, el `viewModelScope.launch` ya terminó al llegar al `assert`.

### 10.3 Estado intermedio "cargando"

Para ver el `cargando = true` necesitas que la corrutina **no** termine al momento:

```kotlin
@Test
fun `muestra cargando mientras entra`() = runTest {
    val dispatcher = StandardTestDispatcher(testScheduler)
    Dispatchers.setMain(dispatcher)
    coEvery { auth.iniciarSesion(any()) } coAnswers { delay(1_000) }
    vm = LoginViewModel(auth)
    vm.onCorreo("ana@x.com"); vm.onContrasena("123456")

    vm.entrarConFormulario()
    runCurrent()
    assertTrue(vm.estado.value.cargando)

    advanceUntilIdle()
    assertFalse(vm.estado.value.cargando)
}
```

### 10.4 Pantalla de login en Compose

```kotlin
@Test
fun botonEntrarSeActivaConDatosValidos() {
    var estado by mutableStateOf(LoginUiState())
    compose.setContent {
        LoginContenido(
            estado = estado,
            onCorreo = { estado = estado.copy(correo = it) },
            onContrasena = { estado = estado.copy(contrasena = it) },
            onEntrar = {}, onGoogle = {}, onCredencialGuardada = {},
        )
    }

    compose.onNodeWithText("Entrar").assertIsNotEnabled()
    compose.onNodeWithText("Correo").performTextInput("ana@x.com")
    compose.onNodeWithText("Contraseña").performTextInput("123456")
    compose.onNodeWithText("Entrar").assertIsEnabled()
}
```

### 10.5 Ejecutar todo

```bash
./gradlew testDebugUnitTest            # unas 20 pruebas, segundos
./gradlew connectedDebugAndroidTest    # con el emulador abierto
```

Rompe algo a propósito (por ejemplo, cambia el texto "Correo o contraseña incorrectos") y mira cómo la prueba falla y te dice exactamente qué esperaba y qué recibió.

---

## Resumen en una tabla

| Quiero probar… | Uso | Carpeta |
|---|---|---|
| Una función pura | JUnit + `assertEquals` | `test/` |
| Una función `suspend` | `runTest { }` | `test/` |
| Un ViewModel | `MainDispatcherRule` + fake o MockK | `test/` |
| Un `StateFlow` con `WhileSubscribed` | Turbine (`flow.test { }`) | `test/` |
| Estados intermedios | `StandardTestDispatcher` + `runCurrent()` / `advanceUntilIdle()` | `test/` |
| Código con `Uri` o `Context` | Robolectric | `test/` |
| Un DAO de Room | `Room.inMemoryDatabaseBuilder` | `androidTest/` |
| Una pantalla de Compose | `createComposeRule()` + `onNodeWithText` | `androidTest/` |
| La app con Hilt y datos falsos | `@HiltAndroidTest` + `@TestInstallIn` | `androidTest/` |

---

## Errores comunes

- **"Module with the Main dispatcher is missing"**: falta `MainDispatcherRule`.
- **"Method ... in android.... not mocked"**: usaste una clase de Android en `test/`. Usa Robolectric o muévela a `androidTest/`.
- **El estado del ViewModel nunca cambia en la prueba**: `stateIn(WhileSubscribed)` sin recolector. Usa Turbine o un `backgroundScope.launch { collect() }`.
- **Turbine: "Unconsumed events found"**: quedaron valores sin leer. Usa `expectMostRecentItem()` o `cancelAndIgnoreRemainingEvents()`.
- **La prueba tarda 5 segundos de verdad**: usas `Thread.sleep` o un dispatcher real. Dentro de `runTest`, `delay` es virtual.
- **`No compose hierarchies found`**: olvidaste `setContent`, o la prueba de Compose está en `test/` sin Robolectric.
- **`ui-test-manifest` falta**: *"Unable to resolve activity for Intent"*. Añade `debugImplementation(libs.androidx.compose.ui.test.manifest)`.
- **Hilt: "Hilt test, ... cannot use a @HiltAndroidApp application"**: falta el `HiltTestRunner`.
- **Pruebas que fallan a veces sí y a veces no** (flaky): dependen del orden, de la hora real o de la red. Haz cada prueba independiente y sin red.
- **Probarlo todo con mocks**: las pruebas se rompen con cada refactor. Prefiere fakes.

---

## Ejercicios

1. **Propina.** Escribe la función `calcularPropina(total, porcentaje)` **empezando por las pruebas**: 10 %, 0 %, redondeo y porcentaje negativo.
2. **NFC.** Prueba `NdefRecord.aContenido()` del [tema de NFC](43-nfc.md) con Robolectric: un registro de texto, uno URI y uno MIME.
3. **ViewModel de mesas.** Con un `FakeNfcRepository`, prueba que una `TagLostException` muestra "Mantén el móvil quieto sobre la etiqueta".
4. **Room.** Prueba que `observarActivos()` del DAO no devuelve pedidos `ENTREGADO`.
5. **Compose.** Prueba que la `EnlaceInvalidoScreen` llama a `onIrAlInicio` al pulsar el botón.
6. **CI.** Crea el workflow de GitHub Actions y comprueba que se pone en rojo al romper una prueba.

---

## Fuentes

- [Fundamentos de pruebas en Android](https://developer.android.com/training/testing/fundamentals)
- [Qué probar en Android](https://developer.android.com/training/testing/fundamentals/what-to-test)
- [Usar dobles de prueba (fakes y mocks)](https://developer.android.com/training/testing/fundamentals/test-doubles)
- [Probar corrutinas](https://developer.android.com/kotlin/coroutines/test)
- [Probar flows](https://developer.android.com/kotlin/flow/test)
- [Turbine (GitHub)](https://github.com/cashapp/turbine)
- [MockK](https://mockk.io/)
- [Robolectric](https://robolectric.org/)
- [Probar el diseño de Compose](https://developer.android.com/develop/ui/compose/testing)
- [Hoja de referencia de pruebas de Compose](https://developer.android.com/develop/ui/compose/testing/testing-cheatsheet)
- [Pruebas con Hilt](https://developer.android.com/training/dependency-injection/hilt-testing)
- [Probar Room](https://developer.android.com/training/data-storage/room/testing-db)
- [Compose Preview Screenshot Testing](https://developer.android.com/studio/preview/compose-screenshot-testing)
