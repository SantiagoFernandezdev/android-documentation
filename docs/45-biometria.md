# Biometría: huella, cara y bloqueo de la app

> Con la **biometría** el usuario confirma que es él con su **huella** o su **cara**, sin escribir nada. Sirve para **bloquear la app**, **confirmar acciones delicadas** (anular un pedido, ver la caja del día) y **proteger datos** cifrándolos con una llave que solo se abre con la huella.
> Vemos qué hay detrás del famoso "Face ID", las **clases** de biometría de Android, cómo saber si el móvil puede usarla, el diálogo `BiometricPrompt`, cómo convertirlo en una función `suspend`, la opción de PIN o patrón, y el nivel avanzado: **cifrar con el Android Keystore** usando `CryptoObject`.
> Al final, **TatisNela con candado**: la app se bloquea al volver tras un rato, pide huella para anular pedidos y guarda el token de sesión cifrado con la huella.

| Pieza | Dependencia | Versión |
|---|---|---|
| `BiometricPrompt`, `BiometricManager` | `androidx.biometric:biometric` | 1.1.0 (estable) |
| Android Keystore, `Cipher`, `KeyGenerator` | Android y Java (sin dependencias) | — |

> **Sobre la versión:** la 1.1.0 es la última estable y es la que usamos aquí. Existe la **1.4.0** (en release candidate) que añade `biometric-compose`, con un lanzador pensado para Compose. Los conceptos son los mismos; cuando sea estable, solo cambia la forma de lanzar el diálogo.

---

## 1. "Face ID" en Android

**Face ID** es el nombre que Apple le da al reconocimiento facial del iPhone. En Android no existe con ese nombre, pero sí existe **desbloqueo facial**. La diferencia importante:

| | iPhone (Face ID) | Android |
|---|---|---|
| Cámara | Sensor 3D con infrarrojos en todos los modelos | Depende del fabricante y del modelo |
| ¿Es seguro? | Siempre | **A veces**. Muchos móviles solo usan la cámara normal |
| ¿Tu app elige huella o cara? | No | **No**. Tu app pide "biometría" y **el sistema** usa lo que el usuario tenga |

Por eso en Android **no se programa "Face ID"**: se programa **biometría**, y Android decide si usa huella, cara o iris. Tu app solo puede decir **cuánta seguridad** exige.

### 1.1 Las clases de biometría

Android clasifica cada sensor del móvil:

| Clase | Constante en tu código | Ejemplos | ¿Sirve para cifrar? |
|---|---|---|---|
| **Clase 3 (fuerte)** | `BIOMETRIC_STRONG` | Casi todas las huellas; cara en Pixel 8 y posteriores, algunos Samsung | **Sí** |
| **Clase 2 (débil)** | `BIOMETRIC_WEAK` | Muchas caras con cámara normal | No |
| **Clase 1 (conveniencia)** | — | Caras muy básicas | Tu app no puede usarla |
| **Credencial del dispositivo** | `DEVICE_CREDENTIAL` | PIN, patrón o contraseña del móvil | Solo con llaves con tiempo de validez |

> `BIOMETRIC_WEAK` incluye también los sensores fuertes. Si pides `WEAK`, una huella sirve; si pides `STRONG`, una cara de Clase 2 **no** aparece y el usuario tendrá que usar la huella.

**¿Cuál pedir?**

| Para… | Pide |
|---|---|
| Bloquear la app (comodidad) | `BIOMETRIC_WEAK or DEVICE_CREDENTIAL` |
| Confirmar un pago o anular un pedido | `BIOMETRIC_STRONG or DEVICE_CREDENTIAL` |
| Descifrar un dato con `CryptoObject` | `BIOMETRIC_STRONG` |

---

## 2. Preparar la app

### 2.1 Dependencia

```toml
[versions]
biometric = "1.1.0"

[libraries]
androidx-biometric = { group = "androidx.biometric", name = "biometric", version.ref = "biometric" }
```

```kotlin
implementation(libs.androidx.biometric)
```

No hace falta pedir ningún permiso: la librería ya declara `USE_BIOMETRIC` en su manifest.

Las constantes `BIOMETRIC_STRONG`, `BIOMETRIC_WEAK` y `DEVICE_CREDENTIAL` se importan de `androidx.biometric.BiometricManager.Authenticators`.

### 2.2 La Activity debe ser `FragmentActivity`

`BiometricPrompt` (versión 1.1) muestra el diálogo con un Fragment. Tu `MainActivity` debe heredar de **`FragmentActivity`** (o de `AppCompatActivity`), no de `ComponentActivity`:

```kotlin
// Antes
class MainActivity : ComponentActivity() { ... }

// Ahora
@AndroidEntryPoint
class MainActivity : FragmentActivity() { ... }
```

`FragmentActivity` hereda de `ComponentActivity`, así que `setContent { }`, `enableEdgeToEdge()` y todo lo de Compose sigue igual.

---

## 3. ¿Puede este móvil usar biometría?

```kotlin
enum class EstadoBiometria { DISPONIBLE, SIN_HARDWARE, NO_DISPONIBLE_AHORA, SIN_REGISTRAR, ACTUALIZAR, DESCONOCIDO }

fun estadoBiometria(context: Context, autenticadores: Int): EstadoBiometria =
    when (BiometricManager.from(context).canAuthenticate(autenticadores)) {
        BiometricManager.BIOMETRIC_SUCCESS -> EstadoBiometria.DISPONIBLE
        BiometricManager.BIOMETRIC_ERROR_NO_HARDWARE -> EstadoBiometria.SIN_HARDWARE
        BiometricManager.BIOMETRIC_ERROR_HW_UNAVAILABLE -> EstadoBiometria.NO_DISPONIBLE_AHORA
        BiometricManager.BIOMETRIC_ERROR_NONE_ENROLLED -> EstadoBiometria.SIN_REGISTRAR
        BiometricManager.BIOMETRIC_ERROR_SECURITY_UPDATE_REQUIRED -> EstadoBiometria.ACTUALIZAR
        else -> EstadoBiometria.DESCONOCIDO
    }
```

| Resultado | Qué mostrar |
|---|---|
| `DISPONIBLE` | El interruptor "Desbloquear con huella" activo |
| `SIN_HARDWARE` | Oculta la opción |
| `NO_DISPONIBLE_AHORA` | "El sensor no está disponible, inténtalo más tarde" |
| `SIN_REGISTRAR` | "No tienes huellas registradas" + botón **Registrar** |
| `ACTUALIZAR` | "Actualiza el sistema para usar la huella" |

### 3.1 Mandar a registrar una huella

En Android 11+ hay un Intent que abre directamente el registro:

```kotlin
fun abrirRegistroBiometria(context: Context, autenticadores: Int) {
    val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        Intent(Settings.ACTION_BIOMETRIC_ENROLL)
            .putExtra(Settings.EXTRA_BIOMETRIC_AUTHENTICATORS_ALLOWED, autenticadores)
    } else {
        Intent(Settings.ACTION_SECURITY_SETTINGS)
    }
    context.startActivity(intent)
}
```

---

## 4. El diálogo: `BiometricPrompt`

### 4.1 Las piezas

```kotlin
val info = BiometricPrompt.PromptInfo.Builder()
    .setTitle("Anular pedido #42")
    .setSubtitle("Confirma que eres tú")
    .setAllowedAuthenticators(BIOMETRIC_STRONG or DEVICE_CREDENTIAL)
    .setConfirmationRequired(false)     // para caras: no pide pulsar "Confirmar" después
    .build()

val prompt = BiometricPrompt(activity, ContextCompat.getMainExecutor(activity),
    object : BiometricPrompt.AuthenticationCallback() {
        override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) { /* ok */ }
        override fun onAuthenticationError(code: Int, msg: CharSequence) { /* cancelado o bloqueado */ }
        override fun onAuthenticationFailed() { /* huella no reconocida; el diálogo sigue abierto */ }
    })

prompt.authenticate(info)
```

| Callback | Cuándo | ¿Termina? |
|---|---|---|
| `onAuthenticationSucceeded` | Huella, cara o PIN correctos | Sí |
| `onAuthenticationError` | Canceló, pulsó el botón negativo, demasiados intentos… | Sí |
| `onAuthenticationFailed` | Un intento fallido (dedo mal puesto) | **No**: el diálogo deja intentarlo otra vez |

### 4.2 Reglas del `PromptInfo`

- Con `DEVICE_CREDENTIAL` **no** puedes poner `setNegativeButtonText` (el sistema pone su botón para usar el PIN).
- Sin `DEVICE_CREDENTIAL` es **obligatorio** `setNegativeButtonText("Cancelar")` (o "Usar contraseña", que lleva a tu formulario).
- `BIOMETRIC_STRONG or DEVICE_CREDENTIAL` **no funciona en Android 9 y 10** (API 28-29). Allí usa solo `BIOMETRIC_STRONG` con botón negativo, o `BIOMETRIC_WEAK or DEVICE_CREDENTIAL`.
- `DEVICE_CREDENTIAL` **solo** (sin biometría) necesita Android 11+.

```kotlin
fun autenticadoresFuertes(): Int =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) BIOMETRIC_STRONG or DEVICE_CREDENTIAL
    else BIOMETRIC_STRONG
```

### 4.3 Códigos de error frecuentes

| Código | Significa |
|---|---|
| `ERROR_USER_CANCELED` | Tocó fuera o atrás |
| `ERROR_NEGATIVE_BUTTON` | Pulsó tu botón negativo |
| `ERROR_LOCKOUT` | Demasiados intentos, bloqueado unos 30 s |
| `ERROR_LOCKOUT_PERMANENT` | Bloqueado hasta que use el PIN del móvil |
| `ERROR_NO_BIOMETRICS` | No tiene huellas registradas |
| `ERROR_HW_UNAVAILABLE` | Sensor ocupado o no disponible |
| `ERROR_CANCELED` | Lo canceló el sistema (por ejemplo, la app pasó a segundo plano) |

---

## 5. Hacerlo `suspend`

Los callbacks son incómodos. Con `suspendCancellableCoroutine` (lo vimos en [Corrutinas](20-corrutinas.md)) el diálogo se usa como una función normal:

```kotlin
sealed interface ResultadoBiometria {
    data class Exito(val resultado: BiometricPrompt.AuthenticationResult) : ResultadoBiometria
    data object Cancelado : ResultadoBiometria
    data class Error(val codigo: Int, val mensaje: String) : ResultadoBiometria
}

suspend fun FragmentActivity.autenticar(
    info: BiometricPrompt.PromptInfo,
    crypto: BiometricPrompt.CryptoObject? = null,
): ResultadoBiometria = suspendCancellableCoroutine { cont ->
    val prompt = BiometricPrompt(this, ContextCompat.getMainExecutor(this),
        object : BiometricPrompt.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                if (cont.isActive) cont.resume(ResultadoBiometria.Exito(result))
            }
            override fun onAuthenticationError(code: Int, msg: CharSequence) {
                if (!cont.isActive) return
                val cancelado = code == BiometricPrompt.ERROR_USER_CANCELED ||
                    code == BiometricPrompt.ERROR_NEGATIVE_BUTTON ||
                    code == BiometricPrompt.ERROR_CANCELED
                cont.resume(if (cancelado) ResultadoBiometria.Cancelado else ResultadoBiometria.Error(code, msg.toString()))
            }
            // onAuthenticationFailed: no hacemos nada, el diálogo sigue abierto
        })

    if (crypto == null) prompt.authenticate(info) else prompt.authenticate(info, crypto)
    cont.invokeOnCancellation { prompt.cancelAuthentication() }
}
```

Uso desde un composable:

```kotlin
val activity = LocalActivity.current as FragmentActivity
val scope = rememberCoroutineScope()

Button(onClick = {
    scope.launch {
        when (activity.autenticar(infoAnular)) {
            is ResultadoBiometria.Exito -> vm.anularPedido(42)
            ResultadoBiometria.Cancelado -> Unit
            is ResultadoBiometria.Error -> vm.mostrarError("No se pudo verificar")
        }
    }
}) { Text("Anular pedido") }
```

> Igual que con [Credential Manager](44-inicio-sesion.md), el diálogo necesita la **Activity**, así que se lanza desde la UI y el **resultado** va al ViewModel.

---

## 6. Avanzado: cifrar con la huella (`CryptoObject`)

### 6.1 ¿Por qué no basta con el diálogo?

Un `if (exito) mostrarToken()` se puede saltar en un móvil manipulado (root, herramientas de depuración). Con **`CryptoObject`**, el dato está **cifrado** con una llave guardada en el **hardware seguro** del móvil, y esa llave **solo funciona** después de una huella válida. Sin huella no hay forma de descifrarlo, ni siquiera para tu propia app.

```
Guardar:  token ──[cifrar con llave del Keystore]──► texto cifrado + IV ──► DataStore
Leer:     DataStore ──► texto cifrado + IV ──[huella]──[descifrar]──► token
```

### 6.2 Crear la llave en el Android Keystore

```kotlin
private const val ALIAS = "tatisnela_token"
private const val TRANSFORMACION = "AES/GCM/NoPadding"

private fun obtenerOCrearLlave(): SecretKey {
    val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    (ks.getKey(ALIAS, null) as? SecretKey)?.let { return it }

    val spec = KeyGenParameterSpec.Builder(
        ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
    )
        .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
        .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
        .setKeySize(256)
        .setUserAuthenticationRequired(true)            // pide huella para usarla
        .setInvalidatedByBiometricEnrollment(true)      // si añaden otra huella, la llave muere
        .apply {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                // 0 = hace falta autenticarse en CADA uso
                setUserAuthenticationParameters(0, KeyProperties.AUTH_BIOMETRIC_STRONG)
            }
        }
        .build()

    return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        .apply { init(spec) }
        .generateKey()
}
```

| Opción | Por qué |
|---|---|
| `AndroidKeyStore` | La llave vive en hardware seguro y **nunca** sale de ahí |
| `AES/GCM` | Cifrado moderno que además detecta si alguien tocó los datos |
| `setUserAuthenticationRequired(true)` | Sin huella, la llave no se puede usar |
| `setInvalidatedByBiometricEnrollment(true)` | Si alguien añade **su** huella al móvil, no podrá abrir tus datos |

> **Solo `BIOMETRIC_STRONG`** desbloquea una llave en cada uso. Las caras de Clase 2 no sirven para esto.

### 6.3 Preparar el `Cipher`

```kotlin
fun cipherParaCifrar(): Cipher =
    Cipher.getInstance(TRANSFORMACION).apply { init(Cipher.ENCRYPT_MODE, obtenerOCrearLlave()) }

fun cipherParaDescifrar(iv: ByteArray): Cipher =
    Cipher.getInstance(TRANSFORMACION).apply {
        init(Cipher.DECRYPT_MODE, obtenerOCrearLlave(), GCMParameterSpec(128, iv))
    }
```

> El `init` **no** pide huella todavía. Prepara el cifrador; la huella se pide al pasarlo a `BiometricPrompt`, y después ya puedes usarlo.

### 6.4 Cifrar y descifrar con huella

```kotlin
data class DatoCifrado(val cifrado: ByteArray, val iv: ByteArray)

suspend fun FragmentActivity.cifrarConHuella(texto: String): DatoCifrado? {
    val cipher = cipherParaCifrar()
    val r = autenticar(infoGuardar, BiometricPrompt.CryptoObject(cipher))
    val listo = (r as? ResultadoBiometria.Exito)?.resultado?.cryptoObject?.cipher ?: return null
    return DatoCifrado(listo.doFinal(texto.toByteArray()), listo.iv)
}

suspend fun FragmentActivity.descifrarConHuella(dato: DatoCifrado): String? {
    val cipher = cipherParaDescifrar(dato.iv)
    val r = autenticar(infoEntrar, BiometricPrompt.CryptoObject(cipher))
    val listo = (r as? ResultadoBiometria.Exito)?.resultado?.cryptoObject?.cipher ?: return null
    return String(listo.doFinal(dato.cifrado))
}
```

`infoGuardar` e `infoEntrar` son `PromptInfo` con `BIOMETRIC_STRONG` y `setNegativeButtonText("Cancelar")`.

### 6.5 Guardar el resultado

Los `ByteArray` se guardan en [DataStore](06-datastore.md) como texto Base64:

```kotlin
val texto = Base64.encodeToString(dato.cifrado, Base64.NO_WRAP)
val iv = Base64.encodeToString(dato.iv, Base64.NO_WRAP)
```

### 6.6 Cuando la llave muere

Si el usuario **añade o borra** una huella, la llave se invalida y `cipherParaDescifrar` lanza **`KeyPermanentlyInvalidatedException`**. No es un fallo: es la protección funcionando.

```kotlin
val cipher = try {
    cipherParaDescifrar(iv)
} catch (e: KeyPermanentlyInvalidatedException) {
    borrarLlaveYDatos()        // KeyStore.deleteEntry(ALIAS) + limpiar DataStore
    return pedirLoginNormal()  // "Tus huellas cambiaron. Entra con tu contraseña"
}
```

---

## 7. Buenas prácticas

- La biometría **acompaña** al login, no lo sustituye. Siempre debe haber otra forma de entrar (contraseña, Google, passkey).
- Explica **antes** para qué la quieres: "Activa la huella para entrar más rápido".
- Que sea **opcional** y se pueda desactivar en Ajustes.
- No pidas huella en cada pantalla: es molesto. Al volver tras un rato o en acciones delicadas.
- Nunca guardes "la huella": Android **no** te la da. Solo recibes "sí" o "no".
- Para **pagos**, usa `BIOMETRIC_STRONG` y verifica la operación en el servidor.

---

## 8. Proyecto: TatisNela con candado

### 8.1 Qué vamos a hacer

1. **Ajustes → "Bloquear la app con huella"** (interruptor guardado en DataStore).
2. **Bloqueo al volver**: si la app estuvo más de 1 minuto en segundo plano, muestra una pantalla de candado hasta que el usuario se autentique.
3. **Anular pedido** pide huella o PIN.
4. **"Entrar con huella"**: tras iniciar sesión, se ofrece guardar el token cifrado con huella.

### 8.2 Preferencias

```kotlin
@Singleton
class SeguridadStore @Inject constructor(private val dataStore: DataStore<Preferences>) {
    private val BLOQUEO = booleanPreferencesKey("bloqueo_huella")
    private val TOKEN_CIFRADO = stringPreferencesKey("token_cifrado")
    private val TOKEN_IV = stringPreferencesKey("token_iv")

    val bloqueoActivo: Flow<Boolean> = dataStore.data.map { it[BLOQUEO] ?: false }
    suspend fun setBloqueo(v: Boolean) = dataStore.edit { it[BLOQUEO] = v }

    val tokenCifrado: Flow<DatoCifrado?> = dataStore.data.map { p ->
        val c = p[TOKEN_CIFRADO] ?: return@map null
        val iv = p[TOKEN_IV] ?: return@map null
        DatoCifrado(Base64.decode(c, Base64.NO_WRAP), Base64.decode(iv, Base64.NO_WRAP))
    }
    suspend fun guardarToken(d: DatoCifrado) = dataStore.edit {
        it[TOKEN_CIFRADO] = Base64.encodeToString(d.cifrado, Base64.NO_WRAP)
        it[TOKEN_IV] = Base64.encodeToString(d.iv, Base64.NO_WRAP)
    }
    suspend fun borrarToken() = dataStore.edit { it.remove(TOKEN_CIFRADO); it.remove(TOKEN_IV) }
}
```

### 8.3 ¿Está bloqueada? El ViewModel del candado

Para saber cuándo la app va a segundo plano usamos `ProcessLifecycleOwner` (de `androidx.lifecycle:lifecycle-process`): su `ON_STOP` llega cuando **toda** la app deja de verse.

```kotlin
@HiltViewModel
class CandadoViewModel @Inject constructor(
    private val seguridad: SeguridadStore,
) : ViewModel(), DefaultLifecycleObserver {

    private val _bloqueada = MutableStateFlow(true)   // al abrir la app, empieza bloqueada
    private var salidaEn: Long? = null

    val bloqueada: StateFlow<Boolean> = combine(_bloqueada, seguridad.bloqueoActivo) { b, activo -> b && activo }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), false)

    init { ProcessLifecycleOwner.get().lifecycle.addObserver(this) }

    override fun onStop(owner: LifecycleOwner) { salidaEn = SystemClock.elapsedRealtime() }

    override fun onStart(owner: LifecycleOwner) {
        val fuera = salidaEn?.let { SystemClock.elapsedRealtime() - it } ?: return
        if (fuera > 60_000) _bloqueada.value = true
    }

    fun desbloqueada() { _bloqueada.value = false }

    override fun onCleared() { ProcessLifecycleOwner.get().lifecycle.removeObserver(this) }
}
```

> `SystemClock.elapsedRealtime()` no cambia si el usuario mueve la hora del móvil. `System.currentTimeMillis()` sí, y alguien podría saltarse el bloqueo atrasando el reloj.

### 8.4 La pantalla de candado encima de todo

```kotlin
@Composable
fun RaizConCandado(contenido: @Composable () -> Unit) {
    val vm: CandadoViewModel = hiltViewModel()
    val bloqueada by vm.bloqueada.collectAsStateWithLifecycle()
    val activity = LocalActivity.current as FragmentActivity

    Box {
        contenido()
        if (bloqueada) {
            PantallaCandado(onDesbloquear = {
                val info = BiometricPrompt.PromptInfo.Builder()
                    .setTitle("TatisNela está bloqueada")
                    .setAllowedAuthenticators(BIOMETRIC_WEAK or DEVICE_CREDENTIAL)
                    .build()
                if (activity.autenticar(info) is ResultadoBiometria.Exito) vm.desbloqueada()
            })
        }
    }
}

@Composable
private fun PantallaCandado(onDesbloquear: suspend () -> Unit) {
    val scope = rememberCoroutineScope()
    LaunchedEffect(Unit) { onDesbloquear() }          // pide la huella nada más aparecer

    Surface(Modifier.fillMaxSize()) {                   // tapa el contenido de detrás
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Icon(Icons.Default.Lock, null, Modifier.size(72.dp))
            Spacer(Modifier.height(16.dp))
            Text("Desbloquea para continuar", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(24.dp))
            Button(onClick = { scope.launch { onDesbloquear() } }) { Text("Desbloquear") }
        }
    }
}
```

> Para que tampoco se vea el contenido en la vista de **apps recientes**, en Android 13+ puedes llamar a `activity.setRecentsScreenshotEnabled(false)` cuando el bloqueo esté activo. Y `window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)` impide capturas de pantalla (útil en pantallas con datos de pago).

### 8.5 Anular pedido con huella

```kotlin
@Composable
fun BotonAnular(pedidoId: Long, onAnular: (Long) -> Unit) {
    val activity = LocalActivity.current as FragmentActivity
    val scope = rememberCoroutineScope()
    OutlinedButton(onClick = {
        scope.launch {
            val info = BiometricPrompt.PromptInfo.Builder()
                .setTitle("Anular pedido #$pedidoId")
                .setSubtitle("Esta acción no se puede deshacer")
                .setAllowedAuthenticators(autenticadoresFuertes())
                .apply { if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) setNegativeButtonText("Cancelar") }
                .build()
            if (activity.autenticar(info) is ResultadoBiometria.Exito) onAnular(pedidoId)
        }
    }) { Text("Anular") }
}
```

### 8.6 Entrar con huella (token cifrado)

Tras un login correcto ([Inicio de sesión](44-inicio-sesion.md)):

```kotlin
// En la pantalla, después de entrar
scope.launch {
    val token = vm.tokenActual() ?: return@launch
    activity.cifrarConHuella(token)?.let { vm.guardarTokenCifrado(it) }
}
```

En el login, si hay token cifrado, aparece el botón **Entrar con huella**:

```kotlin
if (estado.hayTokenCifrado) {
    Button(onClick = {
        scope.launch {
            val dato = vm.tokenCifrado() ?: return@launch
            try {
                activity.descifrarConHuella(dato)?.let(vm::entrarConToken)
            } catch (e: KeyPermanentlyInvalidatedException) {
                vm.huellasCambiaron()   // borra llave y datos, muestra el mensaje
            }
        }
    }) {
        Icon(Icons.Default.Fingerprint, null)
        Spacer(Modifier.width(8.dp))
        Text("Entrar con huella")
    }
}
```

> El `KeyPermanentlyInvalidatedException` lo lanza `cipherParaDescifrar` (dentro de `descifrarConHuella`) **antes** de mostrar el diálogo.

### 8.7 Probarlo en el emulador

1. En el emulador: **Ajustes → Seguridad → Bloqueo de pantalla**, pon un PIN.
2. **Ajustes → Seguridad → Huella → Añadir**. Cuando pida tocar el sensor, abre los **controles extendidos** (los tres puntos de la barra del emulador) → **Fingerprint** → **Touch sensor**. Repite hasta terminar.
3. En tu app, cuando salga el diálogo, vuelve a pulsar **Touch sensor**. Para simular un dedo incorrecto, elige otro número de dedo.

También desde la terminal:

```bash
adb -e emu finger touch 1     # dedo registrado
adb -e emu finger touch 2     # dedo no registrado → onAuthenticationFailed
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Saber si se puede usar | `BiometricManager.from(ctx).canAuthenticate(autenticadores)` |
| Mandar a registrar huella | `Settings.ACTION_BIOMETRIC_ENROLL` (Android 11+) |
| Mostrar el diálogo | `BiometricPrompt(activity, executor, callback).authenticate(info)` |
| Permitir PIN o patrón | `setAllowedAuthenticators(... or DEVICE_CREDENTIAL)` |
| Usarlo como `suspend` | `suspendCancellableCoroutine` |
| Proteger un dato de verdad | Llave en `AndroidKeyStore` + `CryptoObject` + `BIOMETRIC_STRONG` |
| Detectar huellas nuevas | `KeyPermanentlyInvalidatedException` |
| Bloquear al volver | `ProcessLifecycleOwner` + `SystemClock.elapsedRealtime()` |
| "Face ID" | En Android es "biometría": el sistema elige huella o cara |

---

## Errores comunes

- **No compila `BiometricPrompt(activity, ...)` o salta `ClassCastException` en `as FragmentActivity`**: tu `MainActivity` hereda de `ComponentActivity`. Cámbiala a `FragmentActivity`.
- **`IllegalArgumentException: Negative text must be set`**: sin `DEVICE_CREDENTIAL` necesitas `setNegativeButtonText`.
- **`IllegalArgumentException` con `DEVICE_CREDENTIAL` y botón negativo**: no puedes poner los dos.
- **Funciona en Android 12 y falla en Android 10**: `BIOMETRIC_STRONG or DEVICE_CREDENTIAL` no está soportado en API 28-29.
- **La cara no aparece como opción**: pediste `BIOMETRIC_STRONG` y la cara de ese móvil es Clase 2.
- **`UserNotAuthenticatedException` al cifrar**: usaste el `Cipher` antes de pasar por `BiometricPrompt`, o usaste el `cipher` original en vez de `result.cryptoObject.cipher`.
- **`KeyPermanentlyInvalidatedException`**: añadieron o quitaron huellas. Borra la llave y pide login normal.
- **`AEADBadTagException` al descifrar**: IV equivocado o datos corruptos. Guarda siempre el IV junto al dato.
- **El candado se salta cambiando la hora**: usa `elapsedRealtime()`.
- **Tratar `onAuthenticationFailed` como fin**: el diálogo sigue abierto; no lo cierres tú.

---

## Ejercicios

1. **Interruptor en Ajustes.** Muestra "Bloquear con huella" solo si `canAuthenticate` es `SUCCESS`, y si es `NONE_ENROLLED` un botón "Registrar huella".
2. **Tiempo configurable.** Deja elegir el tiempo antes de bloquear: inmediato, 1 minuto, 5 minutos.
3. **Caja del día protegida.** Haz que la pantalla de totales de ventas pida `BIOMETRIC_STRONG` al entrar y use `FLAG_SECURE`.
4. **Notas cifradas.** Guarda una nota secreta de la cocina cifrada con `CryptoObject` y muéstrala solo tras la huella.
5. **Probar invalidación.** Guarda un dato cifrado, añade otra huella en el emulador y comprueba que tu app muestra "Tus huellas cambiaron".

---

## Fuentes

- [Mostrar un diálogo de autenticación biométrica](https://developer.android.com/identity/sign-in/biometric-auth)
- [Notas de versión de androidx.biometric](https://developer.android.com/jetpack/androidx/releases/biometric)
- [Clases de biometría (Android Compatibility Definition)](https://source.android.com/docs/security/features/biometric/measure)
- [Sistema Android Keystore](https://developer.android.com/privacy-and-security/keystore)
- [`KeyGenParameterSpec.Builder`](https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder)
- [`BiometricManager.canAuthenticate`](https://developer.android.com/reference/androidx/biometric/BiometricManager#canAuthenticate(int))
- [`ProcessLifecycleOwner`](https://developer.android.com/reference/androidx/lifecycle/ProcessLifecycleOwner)
- [Simular huellas en el emulador](https://developer.android.com/studio/run/emulator-extended-controls)
