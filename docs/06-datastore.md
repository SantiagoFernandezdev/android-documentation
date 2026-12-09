# DataStore: guardar preferencias

> Resumen completo de lo que aprendiste del 10 al 12 de octubre, con tu código real de `data/dataStoreMain.kt` y `SettingsViewModel`, más cómo conectarlo con Hilt y aplicar el tema en toda la app.
> Revisado contra la documentación oficial el 18 de octubre de 2026.

| Librería | Versión |
|---|---|
| `androidx.datastore:datastore-preferences` | 1.2.1 (estable, 11 mar 2026). Es la que ya tienes |

(Existe una 1.3.0 en *release candidate*. No hace falta cambiar todavía.)

---

## 1. ¿Qué es y cuándo usarlo?

DataStore guarda **pocos datos sueltos** en el teléfono: clave → valor. Reemplaza a `SharedPreferences`.

| Usa DataStore para | Usa Room para |
|---|---|
| Modo oscuro, idioma, "ya vio el tutorial", último usuario, velocidad de cocina | Listas de cosas: platos, pedidos, historial |
| Decenas de valores como mucho | Cientos o miles de filas, con búsquedas y relaciones |

Ventajas sobre `SharedPreferences`: todo es asíncrono (nunca bloquea la pantalla), lees con `Flow` (la UI se actualiza sola) y las escrituras son atómicas.

Se guarda en `/data/data/com.example.tatisnelaexcercise/files/datastore/settings.preferences_pb`. Se borra al desinstalar o con "Borrar datos".

## 2. Dependencia

```toml
[versions]
datastore = "1.2.1"

[libraries]
androidx-datastore-preferences = { group = "androidx.datastore", name = "datastore-preferences", version.ref = "datastore" }
```

```kotlin
implementation(libs.androidx.datastore.preferences)
```

## 3. Las 4 piezas

### a) La instancia (una sola por archivo)

```kotlin
val Context.dataStore by preferencesDataStore(name = "settings")
```

- **Nivel superior** del archivo (fuera de cualquier clase).
- **Una sola** por nombre de archivo. Si creas dos `preferencesDataStore(name = "settings")`, la app se cierra con *"There are multiple DataStores active for the same file"*.

### b) Las claves (con tipo)

```kotlin
private object Claves {
    val MODO_OSCURO = booleanPreferencesKey("mode")
    val VELOCIDAD_COCINA = intPreferencesKey("velocidad_cocina")
    val ULTIMO_PLATO = stringPreferencesKey("ultimo_plato")
    val TEMA = stringPreferencesKey("tema")              // enums se guardan como String
}
```

Tipos disponibles: `booleanPreferencesKey`, `intPreferencesKey`, `longPreferencesKey`, `floatPreferencesKey`, `doublePreferencesKey`, `stringPreferencesKey`, `stringSetPreferencesKey`.

> El **texto** de la clave (`"mode"`) es lo que queda guardado. Si lo cambias a `"modo"`, pierdes el valor guardado. El nombre de la variable (`MODO_OSCURO`) sí lo puedes cambiar.

### c) Leer: `Flow`

```kotlin
val modoOscuro: Flow<Boolean> = context.dataStore.data
    .catch { e ->
        if (e is IOException) emit(emptyPreferences()) else throw e
    }
    .map { prefs -> prefs[Claves.MODO_OSCURO] ?: true }
```

- `dataStore.data` es un `Flow<Preferences>`: emite al empezar y **cada vez que algo cambia**.
- `prefs[clave]` devuelve `null` si nunca se guardó → `?: valorPorDefecto`.
- `.catch { IOException }`: si el archivo está dañado o no se puede leer, usa valores por defecto en vez de cerrar la app. Tu código actual no lo tiene; agrégalo.
- Para leer **una sola vez** (por ejemplo, dentro de una función `suspend`): `context.dataStore.data.first()[Claves.MODO_OSCURO]`.

### d) Escribir: `edit`

```kotlin
suspend fun guardarModoOscuro(activo: Boolean) {
    context.dataStore.edit { prefs ->
        prefs[Claves.MODO_OSCURO] = activo
    }
}
```

- `suspend`: se llama desde una corrutina (`viewModelScope.launch`).
- Atómico: todo lo que cambies dentro de un `edit { }` se guarda junto.
- No necesita `withContext(Dispatchers.IO)`.

Borrar:

```kotlin
context.dataStore.edit { it.remove(Claves.ULTIMO_PLATO) }   // una clave
context.dataStore.edit { it.clear() }                       // todo → los Flow emiten los valores por defecto
```

## 4. El repositorio (el único que conoce DataStore)

Tu `ControlSettingsDataStorePreferences` ya es esto. Versión mejorada, con enum y Hilt:

`data/settings/SettingsRepository.kt`

```kotlin
enum class Tema { CLARO, OSCURO, SISTEMA }

data class Ajustes(
    val tema: Tema = Tema.SISTEMA,
    val velocidadCocina: Int = 100
)

val Context.dataStore by preferencesDataStore(name = "settings")

@Singleton
class SettingsRepository @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private object Claves {
        val TEMA = stringPreferencesKey("tema")
        val VELOCIDAD = intPreferencesKey("velocidad_cocina")
    }

    val ajustes: Flow<Ajustes> = context.dataStore.data
        .catch { e -> if (e is IOException) emit(emptyPreferences()) else throw e }
        .map { prefs ->
            Ajustes(
                tema = prefs[Claves.TEMA]
                    ?.let { nombre -> Tema.entries.find { it.name == nombre } }
                    ?: Tema.SISTEMA,
                velocidadCocina = prefs[Claves.VELOCIDAD] ?: 100
            )
        }

    suspend fun cambiarTema(tema: Tema) {
        context.dataStore.edit { it[Claves.TEMA] = tema.name }
    }

    suspend fun cambiarVelocidad(ms: Int) {
        context.dataStore.edit { it[Claves.VELOCIDAD] = ms }
    }

    suspend fun restablecer() {
        context.dataStore.edit { it.clear() }
    }
}
```

- Un `data class Ajustes` agrupa todo: la UI recibe un solo objeto.
- El enum se guarda con `.name` y se lee con `Tema.entries.find { ... }`. Usar `Tema.valueOf(...)` lanzaría excepción si el texto guardado ya no existe.
- `@ApplicationContext` (Hilt): el contexto de la app, nunca el de una Activity.

## 5. El ViewModel

```kotlin
@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val repository: SettingsRepository
) : ViewModel() {

    val ajustes: StateFlow<Ajustes> = repository.ajustes.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = Ajustes()
    )

    fun cambiarTema(tema: Tema) = viewModelScope.launch { repository.cambiarTema(tema) }

    fun restablecer() = viewModelScope.launch { repository.restablecer() }
}
```

- `stateIn`: convierte el `Flow` en `StateFlow` para la UI.
- **No** hay `_uiState.update` después de guardar: guardas en DataStore y el `Flow` emite solo.
- Alternativa cuando el estado mezcla datos guardados con cosas que cambia el ViewModel: `combine(repository.ajustes, otroFlow) { ... }.stateIn(...)`.

## 6. La pantalla

```kotlin
@Composable
fun SettingsLayout(onBack: () -> Unit, vm: SettingsViewModel = hiltViewModel()) {
    val ajustes by vm.ajustes.collectAsStateWithLifecycle()

    Column(Modifier.padding(20.dp)) {
        Text("Tema de la app", fontWeight = FontWeight.Bold)
        Tema.entries.forEach { tema ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(selected = ajustes.tema == tema, onClick = { vm.cambiarTema(tema) })
                Text(tema.name.lowercase().replaceFirstChar { it.uppercase() })
            }
        }
        Button(onClick = vm::restablecer) { Text("Restablecer ajustes") }
    }
}
```

## 7. Aplicar el tema a toda la app (lo que te faltaba)

Tu switch guarda el valor pero `MainActivity` no lo usa. Lee los ajustes **arriba**, en la Activity, y pásalos al tema:

```kotlin
@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    private val settingsViewModel: SettingsViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val ajustes by settingsViewModel.ajustes.collectAsStateWithLifecycle()
            val oscuro = when (ajustes.tema) {
                Tema.CLARO -> false
                Tema.OSCURO -> true
                Tema.SISTEMA -> isSystemInDarkTheme()
            }
            TatisNelaExcerciseTheme(darkTheme = oscuro) {
                AppNavigation()
            }
        }
    }
}
```

- `by viewModels()` (de `activity-ktx`, que ya viene con `activity-compose`) es la forma de pedir un ViewModel desde una Activity. Con `@AndroidEntryPoint`, Hilt lo crea.
- Tu `TatisNelaExcerciseTheme` necesita el parámetro `darkTheme: Boolean = isSystemInDarkTheme()` (el que crea Android Studio por defecto ya lo trae).

### El parpadeo al abrir

DataStore lee del disco: durante unos milisegundos `ajustes` vale el `initialValue` y la app puede mostrarse un instante en claro antes de pasar a oscuro. Dos soluciones:

1. **Estado de carga:** `initialValue = null` (`StateFlow<Ajustes?>`) y no dibujar nada mientras sea `null`.
2. **Splash Screen API:** mantener la pantalla de inicio hasta que cargue:

```kotlin
val splash = installSplashScreen()          // antes de super.onCreate
super.onCreate(savedInstanceState)
splash.setKeepOnScreenCondition { settingsViewModel.ajustes.value == null }
```

(Necesita `androidx.core:core-splashscreen`, y que `ajustes` empiece en `null` como en la solución 1. Todo sobre la splash en [Splash Screen](69-splash-screen.md).)

## 8. Errores comunes

| Error | Causa |
|---|---|
| *There are multiple DataStores active for the same file* | Dos `preferencesDataStore(name = "settings")`, o declarado dentro de una clase |
| El valor "no se guarda" | Llamaste a `edit` fuera de una corrutina, o leyendo con otra clave (texto distinto) |
| La UI no se actualiza | Leíste con `.first()` una vez en vez de observar el `Flow` |
| `ClassCastException` al leer | Guardaste con `intPreferencesKey("x")` y lees con `stringPreferencesKey("x")` (mismo texto, otro tipo) |

---

## Ejercicios (los que tenías pendientes)

1. **`velocidadCocina`:** guarda los milisegundos de `delay` de `CocinaViewModel` en DataStore y úsalos en el bucle de cocinar. Un `Slider` en ajustes de 50 a 500.
2. **`ultimoPlatoPedido`:** guarda el nombre del último plato que se terminó de cocinar y muéstralo en la pantalla principal.
3. **`enum Tema`:** reemplaza tu switch por los 3 `RadioButton` del punto 6 y aplica el tema en `MainActivity` (punto 7).
4. **`cerrarSesion`:** guarda un `usuario` (String) y crea un botón que lo borre con `remove`, sin borrar el tema.
5. **Parpadeo:** prueba la solución 1 o 2 del punto 7 y compara.

## Fuentes

- [Notas de versión de DataStore](https://developer.android.com/jetpack/androidx/releases/datastore) (1.2.1)
- [Guía de DataStore](https://developer.android.com/topic/libraries/architecture/datastore)
