# Inicio de sesión: contraseñas, Google y passkeys

> Casi toda app real necesita saber **quién** la usa. En Android moderno todo el inicio de sesión pasa por una sola API: **Credential Manager**. Con ella el usuario elige en una hoja del sistema su **contraseña guardada**, su **cuenta de Google** o una **passkey** (llave de acceso que se desbloquea con la huella o la cara).
> Vemos los conceptos (autenticación, token, sesión), las piezas de Credential Manager, iniciar y guardar sesión con **contraseña**, **Iniciar sesión con Google**, **passkeys**, cerrar sesión, guardar la sesión en [DataStore](06-datastore.md) y cómo organizarlo todo con MVVM.
> Al final, el **login de TatisNela**: una pantalla que ofrece las tres opciones, recuerda la sesión, protege las pantallas privadas y cierra sesión.

| Pieza | Dependencia | Versión |
|---|---|---|
| Credential Manager | `androidx.credentials:credentials` | 1.6.0 |
| Soporte en Android 13 o anterior | `androidx.credentials:credentials-play-services-auth` | 1.6.0 |
| Iniciar sesión con Google | `com.google.android.libraries.identity.googleid:googleid` | 1.2.1 |
| Guardar la sesión | `androidx.datastore:datastore-preferences` | 1.2.1 (ya la tienes) |

> **Lo que ya no se usa:** `GoogleSignInClient`, `GoogleSignIn.getSignedInAccountFromIntent`, One Tap (`Identity.getSignInClient`) y Smart Lock for Passwords. Están obsoletos. Si un tutorial los usa, es viejo.

---

## 1. Conceptos antes del código

| Palabra | Qué es |
|---|---|
| **Autenticación** | Comprobar **quién eres** (login) |
| **Autorización** | Decidir **qué puedes hacer** (un cocinero no puede borrar el menú) |
| **Credencial** | Lo que demuestra quién eres: contraseña, token de Google, passkey |
| **Token** | Un texto que el servidor te da tras el login. Lo mandas en cada petición para decir "soy yo" |
| **Sesión** | El periodo en que la app recuerda que ya entraste |
| **ID token** | Un token firmado por Google que dice "este es fulano@gmail.com". **Tu servidor** debe verificarlo |
| **Passkey** | Un par de llaves criptográficas. La privada no sale nunca del móvil; la pública la guarda tu servidor |

### El flujo de siempre

```
App                         Credential Manager                Tu servidor
 │  getCredential() ─────────────►│                                │
 │                                │ (el usuario elige y            │
 │                                │  confirma con huella)          │
 │◄──────────── credencial ───────│                                │
 │  enviar credencial ────────────────────────────────────────────►│ verifica
 │◄──────────────────────────────────────────── token de sesión ───│
 │  guardar token (DataStore)                                      │
```

> **La app nunca decide sola que el login es válido.** Credential Manager te da la credencial; quien la comprueba es **tu servidor** (o [Firebase Auth](46-firebase.md)). Si la app aceptara cualquier cosa, cualquiera podría saltarse el login.

---

## 2. Credential Manager en una tabla

| Quiero… | Petición | Respuesta |
|---|---|---|
| Iniciar sesión | `GetCredentialRequest(opciones)` | `GetCredentialResponse.credential` |
| …con contraseña guardada | `GetPasswordOption()` | `PasswordCredential(id, password)` |
| …con Google | `GetGoogleIdOption` o `GetSignInWithGoogleOption` | `CustomCredential` → `GoogleIdTokenCredential` |
| …con passkey | `GetPublicKeyCredentialOption(json)` | `PublicKeyCredential(authenticationResponseJson)` |
| Guardar una contraseña | `CreatePasswordRequest(id, password)` | `CreatePasswordResponse` |
| Crear una passkey | `CreatePublicKeyCredentialRequest(json)` | `CreatePublicKeyCredentialResponse` |
| Cerrar sesión | `ClearCredentialStateRequest()` | — |

Las dos llamadas importantes son `suspend`, así que encajan con [corrutinas](20-corrutinas.md):

```kotlin
val credentialManager = CredentialManager.create(context)

val respuesta = credentialManager.getCredential(activityContext, request)
credentialManager.createCredential(activityContext, createRequest)
credentialManager.clearCredentialState(ClearCredentialStateRequest())
```

> Necesitan un **contexto de Activity** (para mostrar la hoja del sistema encima de tu pantalla). Por eso **no** se pueden llamar desde el ViewModel. Lo resolvemos en la sección 7.

### Dependencias

```toml
# libs.versions.toml
[versions]
credentials = "1.6.0"
googleid = "1.2.1"

[libraries]
androidx-credentials = { group = "androidx.credentials", name = "credentials", version.ref = "credentials" }
androidx-credentials-play = { group = "androidx.credentials", name = "credentials-play-services-auth", version.ref = "credentials" }
googleid = { group = "com.google.android.libraries.identity.googleid", name = "googleid", version.ref = "googleid" }
```

```kotlin
// app/build.gradle.kts
implementation(libs.androidx.credentials)
implementation(libs.androidx.credentials.play)
implementation(libs.googleid)
```

> `credentials-play-services-auth` hace que todo funcione también en Android 13 y anteriores (usa Google Play Services por debajo). En Android 14+ el propio sistema hace el trabajo.

---

## 3. Contraseñas

### 3.1 Iniciar sesión con una contraseña guardada

```kotlin
suspend fun pedirContrasenaGuardada(activity: Context): PasswordCredential? {
    val request = GetCredentialRequest(listOf(GetPasswordOption()))
    return try {
        val respuesta = CredentialManager.create(activity).getCredential(activity, request)
        respuesta.credential as? PasswordCredential
    } catch (e: NoCredentialException) {
        null                        // no hay contraseñas guardadas: muestra el formulario
    } catch (e: GetCredentialCancellationException) {
        null                        // el usuario cerró la hoja
    }
}
```

Con la credencial, llamas a tu servidor:

```kotlin
val cred = pedirContrasenaGuardada(activity)
if (cred != null) authRepository.loginConContrasena(cred.id, cred.password)
```

### 3.2 Guardar la contraseña tras un login manual

Si el usuario escribió su correo y contraseña en tu formulario **y el servidor dijo que sí**, ofrécele guardarla:

```kotlin
suspend fun guardarContrasena(activity: Context, correo: String, contrasena: String) {
    try {
        CredentialManager.create(activity).createCredential(
            activity,
            CreatePasswordRequest(id = correo, password = contrasena)
        )
    } catch (e: CreateCredentialCancellationException) {
        // dijo "No, gracias": no pasa nada
    } catch (e: CreateCredentialException) {
        Log.w("Login", "No se pudo guardar la contraseña", e)
    }
}
```

### 3.3 Que el autocompletado funcione en tu formulario

Aunque no uses Credential Manager, ayuda al gestor de contraseñas a reconocer los campos:

```kotlin
OutlinedTextField(
    value = correo, onValueChange = onCorreo,
    label = { Text("Correo") },
    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
    modifier = Modifier.semantics { contentType = ContentType.Username + ContentType.EmailAddress },
)
OutlinedTextField(
    value = contrasena, onValueChange = onContrasena,
    label = { Text("Contraseña") },
    visualTransformation = PasswordVisualTransformation(),
    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
    modifier = Modifier.semantics { contentType = ContentType.Password },
)
```

---

## 4. Iniciar sesión con Google

### 4.1 Preparar Google Cloud (una sola vez)

1. Entra en **Google Cloud Console** (o en tu proyecto de Firebase, que ya es un proyecto de Google Cloud).
2. **APIs y servicios → Pantalla de consentimiento de OAuth**: pon nombre, logo y correo de soporte.
3. **Credenciales → Crear credenciales → ID de cliente de OAuth**:
   - Uno de tipo **Android**, con el paquete (`com.example.tatisnelaexcercise`) y la huella **SHA-1** (`./gradlew signingReport`). Haz uno para debug y otro para la huella de Play (ver [Publicar](48-publicar-play.md)).
   - Uno de tipo **Aplicación web**. Su **ID de cliente** es el que pones en el código como `serverClientId`.

> **Sí, el de tipo "web"**, aunque tu app sea Android. Es el destinatario del ID token: tu servidor lo verifica contra ese ID. El de tipo Android solo sirve para que Google reconozca tu app; no se pone en el código.

Guarda el ID web en `local.properties` y léelo con el **Secrets Gradle Plugin**, como la clave de [Mapas](34-mapas-ubicacion.md), o en `strings.xml` (no es secreto):

```xml
<string name="google_web_client_id" translatable="false">1234567890-abc.apps.googleusercontent.com</string>
```

### 4.2 Dos formas de mostrarlo

| Opción | Cómo se ve | Cuándo |
|---|---|---|
| `GetGoogleIdOption` | Hoja inferior con las cuentas de Google del móvil | Al abrir la app, para entrar en un toque |
| `GetSignInWithGoogleOption` | Diálogo del botón "Iniciar sesión con Google" | Cuando el usuario **pulsa** tu botón de Google |

### 4.3 Hoja inferior (recomendado al empezar)

Primero se intenta solo con cuentas **que ya entraron antes** (`setFilterByAuthorizedAccounts(true)`). Si no hay, se repite mostrando todas:

```kotlin
private fun opcionGoogle(webClientId: String, soloConocidas: Boolean) =
    GetGoogleIdOption.Builder()
        .setServerClientId(webClientId)
        .setFilterByAuthorizedAccounts(soloConocidas)
        .setAutoSelectEnabled(soloConocidas)     // entra solo si hay una única cuenta conocida
        .setNonce(UUID.randomUUID().toString())  // mejor: un nonce que te dé tu servidor
        .build()

suspend fun loginGoogle(activity: Context, webClientId: String): GoogleIdTokenCredential {
    val cm = CredentialManager.create(activity)
    val credencial = try {
        cm.getCredential(activity, GetCredentialRequest(listOf(opcionGoogle(webClientId, true)))).credential
    } catch (e: NoCredentialException) {
        cm.getCredential(activity, GetCredentialRequest(listOf(opcionGoogle(webClientId, false)))).credential
    }
    return aGoogle(credencial)
}

private fun aGoogle(credencial: Credential): GoogleIdTokenCredential {
    if (credencial is CustomCredential &&
        credencial.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL
    ) {
        return GoogleIdTokenCredential.createFrom(credencial.data)
    }
    error("Credencial inesperada: ${credencial.type}")
}
```

### 4.4 Botón "Iniciar sesión con Google"

```kotlin
suspend fun botonGoogle(activity: Context, webClientId: String): GoogleIdTokenCredential {
    val opcion = GetSignInWithGoogleOption.Builder(serverClientId = webClientId)
        .setNonce(UUID.randomUUID().toString())
        .build()
    val respuesta = CredentialManager.create(activity)
        .getCredential(activity, GetCredentialRequest(listOf(opcion)))
    return aGoogle(respuesta.credential)
}
```

> Respeta la **guía de marca** de Google para el botón (logo "G", texto "Iniciar sesión con Google", colores). Google ofrece los recursos oficiales.

### 4.5 Qué trae `GoogleIdTokenCredential`

| Propiedad | Ejemplo |
|---|---|
| `idToken` | `eyJhbGciOiJSUzI1NiIs...` (lo que mandas al servidor) |
| `id` | `santiago@gmail.com` |
| `displayName` | `Santiago Velasco` |
| `givenName`, `familyName` | `Santiago`, `Velasco` |
| `profilePictureUri` | Foto de perfil (para mostrar con [Coil](03-retrofit.md)) |

> **Manda solo el `idToken` al servidor.** El servidor lo verifica con las librerías de Google (comprueba firma, `aud` = tu ID web y caducidad) y saca de ahí el correo. No mandes `id` o `displayName` sueltos: cualquiera podría inventarlos.

---

## 5. Passkeys (llaves de acceso)

### 5.1 Qué son

Una **passkey** sustituye a la contraseña:

- Al **registrarse**, el móvil crea dos llaves. La **privada** queda guardada en el Gestor de contraseñas de Google (u otro gestor) y la **pública** va a tu servidor.
- Al **entrar**, el servidor manda un reto (un texto al azar), el móvil lo **firma** con la llave privada tras pedir huella, cara o PIN, y el servidor comprueba la firma con la pública.

| | Contraseña | Passkey |
|---|---|---|
| ¿Se puede adivinar? | Sí, si es débil | No |
| ¿Sirve para phishing? | Sí, la escribes en una web falsa | No, solo funciona en tu dominio |
| ¿Se filtra si hackean el servidor? | Sí (aunque esté cifrada) | No, el servidor solo tiene la pública |
| ¿Qué pide al usuario? | Recordar y escribir | Huella o cara |

Funcionan en Android 9 o superior con Google Play Services.

### 5.2 Requisito: vincular la app con tu web

Las passkeys pertenecen a un **dominio** (`tatisnela.com`). Para que tu app pueda usarlas, el `assetlinks.json` que ya creaste para los [App Links](42-deep-links.md) debe incluir también esta relación:

```json
[
  {
    "relation": [
      "delegate_permission/common.handle_all_urls",
      "delegate_permission/common.get_login_creds"
    ],
    "target": {
      "namespace": "android_app",
      "package_name": "com.example.tatisnelaexcercise",
      "sha256_cert_fingerprints": ["AA:BB:...:FF"]
    }
  }
]
```

> `get_login_creds` también hace que las **contraseñas** guardadas en la web `tatisnela.com` aparezcan en la app.

### 5.3 El servidor hace la parte difícil

Las passkeys siguen el estándar **WebAuthn**. Tu servidor genera unos JSON y verifica otros. La app solo los **pasa**:

```
Registro:   servidor → JSON de opciones → app → createCredential → JSON de respuesta → servidor
Login:      servidor → JSON de reto     → app → getCredential    → JSON firmado      → servidor
```

No escribas la verificación a mano: usa una librería de servidor (por ejemplo `java-webauthn-server`, `SimpleWebAuthn` en Node o el soporte de tu proveedor de autenticación).

### 5.4 Crear una passkey

```kotlin
suspend fun crearPasskey(activity: Context, opcionesJson: String): String {
    val request = CreatePublicKeyCredentialRequest(requestJson = opcionesJson)
    val respuesta = CredentialManager.create(activity).createCredential(activity, request)
    return (respuesta as CreatePublicKeyCredentialResponse).registrationResponseJson
}
```

```kotlin
// En el repositorio
val opciones = api.empezarRegistroPasskey()          // JSON del servidor
val resultado = crearPasskey(activity, opciones)      // el usuario pone la huella
api.terminarRegistroPasskey(resultado)                // el servidor guarda la llave pública
```

### 5.5 Entrar con passkey (o contraseña, o Google) en una sola hoja

Lo bonito de Credential Manager: **una sola petición** con todas las opciones, y el usuario elige:

```kotlin
suspend fun pedirCualquierCredencial(
    activity: Context,
    retoPasskeyJson: String,
    webClientId: String,
): Credential {
    val request = GetCredentialRequest(
        listOf(
            GetPublicKeyCredentialOption(requestJson = retoPasskeyJson),
            GetPasswordOption(),
            opcionGoogle(webClientId, soloConocidas = true),
        )
    )
    return CredentialManager.create(activity).getCredential(activity, request).credential
}
```

Y luego miras **qué** eligió:

```kotlin
when (credencial) {
    is PublicKeyCredential -> api.loginPasskey(credencial.authenticationResponseJson)
    is PasswordCredential -> api.loginContrasena(credencial.id, credencial.password)
    is CustomCredential -> api.loginGoogle(aGoogle(credencial).idToken)
    else -> error("Tipo no soportado")
}
```

---

## 6. Errores de Credential Manager

| Excepción | Significa | Qué hacer |
|---|---|---|
| `GetCredentialCancellationException` | El usuario cerró la hoja | Nada. No muestres un error |
| `NoCredentialException` | No hay ninguna credencial que ofrecer | Muestra el formulario o el botón de Google sin filtro |
| `GetCredentialInterruptedException` | Se interrumpió (por ejemplo, otra hoja) | Reintenta una vez |
| `GetCredentialProviderConfigurationException` | Falta `credentials-play-services-auth` | Añade la dependencia |
| `CreateCredentialCancellationException` | No quiso guardar | Nada |
| `GoogleIdTokenParsingException` | La respuesta de Google no es válida | Error genérico |
| `GetCredentialException` (cualquier otra) | Otro fallo | Mensaje genérico y registra el tipo |

> Un error frecuente con Google es **"[16] Account reauth failed"** o **"Developer console is not set up correctly"**: la huella SHA-1 o el paquete del ID de cliente Android no coinciden, o pusiste el ID de cliente **Android** en `setServerClientId` en vez del **web**.

---

## 7. Organizarlo con MVVM

### 7.1 El problema del contexto

Credential Manager necesita un **contexto de Activity**. El ViewModel no debe guardar una Activity (se filtraría memoria al girar). Solución en tres capas:

| Capa | Hace | Sabe de Activity |
|---|---|---|
| `CredencialesProvider` | Habla con Credential Manager. Recibe la Activity **como parámetro** | Sí (solo durante la llamada) |
| `AuthRepository` | Habla con el servidor y guarda la sesión | No |
| `LoginViewModel` | Estado de la pantalla y decisiones | No |
| Pantalla | Pide la credencial con la Activity y se la pasa al ViewModel | Sí |

### 7.2 La sesión en DataStore

```kotlin
data class Sesion(val token: String, val nombre: String, val correo: String, val fotoUrl: String?)

@Singleton
class SesionStore @Inject constructor(
    private val dataStore: DataStore<Preferences>,
) {
    private object Claves {
        val TOKEN = stringPreferencesKey("sesion_token")
        val NOMBRE = stringPreferencesKey("sesion_nombre")
        val CORREO = stringPreferencesKey("sesion_correo")
        val FOTO = stringPreferencesKey("sesion_foto")
    }

    val sesion: Flow<Sesion?> = dataStore.data.map { p ->
        val token = p[Claves.TOKEN] ?: return@map null
        Sesion(token, p[Claves.NOMBRE].orEmpty(), p[Claves.CORREO].orEmpty(), p[Claves.FOTO])
    }

    suspend fun guardar(s: Sesion) = dataStore.edit { p ->
        p[Claves.TOKEN] = s.token
        p[Claves.NOMBRE] = s.nombre
        p[Claves.CORREO] = s.correo
        if (s.fotoUrl != null) p[Claves.FOTO] = s.fotoUrl else p.remove(Claves.FOTO)
    }

    suspend fun borrar() = dataStore.edit { it.clear() }
}
```

> **¿Es seguro guardar el token en DataStore?** El archivo vive en la carpeta privada de la app; otras apps no lo leen. Para más protección, cifra el token con una llave del **Android Keystore** (lo vemos en [Biometría](45-biometria.md)). La librería `security-crypto` (`EncryptedSharedPreferences`) está **obsoleta**; no empieces con ella.

### 7.3 El repositorio

```kotlin
sealed interface CredencialLogin {
    data class Contrasena(val correo: String, val contrasena: String) : CredencialLogin
    data class Google(val idToken: String) : CredencialLogin
    data class Passkey(val respuestaJson: String) : CredencialLogin
}

interface AuthRepository {
    val sesion: Flow<Sesion?>
    suspend fun retoPasskey(): String
    suspend fun iniciarSesion(credencial: CredencialLogin)
    suspend fun cerrarSesion()
}

class AuthRepositoryImpl @Inject constructor(
    private val api: AuthApi,                 // Retrofit (o Firebase Auth, ver tema 46)
    private val store: SesionStore,
) : AuthRepository {

    override val sesion = store.sesion

    override suspend fun retoPasskey() = api.retoPasskey().json

    override suspend fun iniciarSesion(credencial: CredencialLogin) {
        val r = when (credencial) {
            is CredencialLogin.Contrasena -> api.loginContrasena(LoginBody(credencial.correo, credencial.contrasena))
            is CredencialLogin.Google -> api.loginGoogle(GoogleBody(credencial.idToken))
            is CredencialLogin.Passkey -> api.loginPasskey(PasskeyBody(credencial.respuestaJson))
        }
        store.guardar(Sesion(r.token, r.nombre, r.correo, r.foto))
    }

    override suspend fun cerrarSesion() {
        runCatching { api.logout() }   // si falla la red, igual cerramos en el móvil
        store.borrar()
    }
}
```

### 7.4 El proveedor de credenciales

```kotlin
class CredencialesProvider @Inject constructor(
    @ApplicationContext private val appContext: Context,
) {
    private val webClientId get() = appContext.getString(R.string.google_web_client_id)

    /** Hoja con todas las opciones. Devuelve null si el usuario cancela o no hay nada. */
    suspend fun pedir(activity: Activity, retoPasskey: String?): CredencialLogin? {
        val opciones = buildList {
            if (retoPasskey != null) add(GetPublicKeyCredentialOption(retoPasskey))
            add(GetPasswordOption())
            add(opcionGoogle(webClientId, soloConocidas = true))
        }
        return try {
            val c = CredentialManager.create(activity).getCredential(activity, GetCredentialRequest(opciones)).credential
            aCredencialLogin(c)
        } catch (e: GetCredentialCancellationException) {
            null
        } catch (e: NoCredentialException) {
            null
        }
    }

    suspend fun botonGoogle(activity: Activity): CredencialLogin.Google? = try {
        val opcion = GetSignInWithGoogleOption.Builder(webClientId).build()
        val c = CredentialManager.create(activity).getCredential(activity, GetCredentialRequest(listOf(opcion))).credential
        CredencialLogin.Google(aGoogle(c).idToken)
    } catch (e: GetCredentialCancellationException) {
        null
    }

    suspend fun ofrecerGuardar(activity: Activity, correo: String, contrasena: String) {
        runCatching {
            CredentialManager.create(activity).createCredential(activity, CreatePasswordRequest(correo, contrasena))
        }
    }

    suspend fun olvidar() {
        CredentialManager.create(appContext).clearCredentialState(ClearCredentialStateRequest())
    }

    private fun aCredencialLogin(c: Credential): CredencialLogin = when (c) {
        is PublicKeyCredential -> CredencialLogin.Passkey(c.authenticationResponseJson)
        is PasswordCredential -> CredencialLogin.Contrasena(c.id, c.password)
        else -> CredencialLogin.Google(aGoogle(c).idToken)
    }
}
```

> `clearCredentialState` no necesita Activity: no muestra nada, solo avisa a los proveedores de que se cerró la sesión (así Google no vuelve a entrar automáticamente).

---

## 8. Proteger las pantallas privadas

Con [Navigation 3](07-navegacion.md), la pila depende de si hay sesión. Un ViewModel "raíz" observa la sesión:

```kotlin
sealed interface EstadoApp {
    data object Cargando : EstadoApp
    data object SinSesion : EstadoApp
    data class ConSesion(val sesion: Sesion) : EstadoApp
}

@HiltViewModel
class AppViewModel @Inject constructor(auth: AuthRepository) : ViewModel() {
    val estado: StateFlow<EstadoApp> = auth.sesion
        .map { if (it == null) EstadoApp.SinSesion else EstadoApp.ConSesion(it) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), EstadoApp.Cargando)
}
```

```kotlin
@Composable
fun RaizApp(vm: AppViewModel = hiltViewModel()) {
    when (val e = vm.estado.collectAsStateWithLifecycle().value) {
        EstadoApp.Cargando -> PantallaCarga()
        EstadoApp.SinSesion -> LoginScreen()
        is EstadoApp.ConSesion -> AppNavigation(sesion = e.sesion)
    }
}
```

> Así, al cerrar sesión (se borra DataStore) la app vuelve sola al login, desde cualquier pantalla. Y al entrar, aparece la app. Nadie tiene que "navegar al login" a mano.

> **Pantalla de carga sin parpadeo:** usa la **Splash Screen API** (`installSplashScreen().setKeepOnScreenCondition { vm.estado.value == EstadoApp.Cargando }`) para que el logo se mantenga hasta saber si hay sesión. Paso a paso en [Splash Screen](69-splash-screen.md).

### 8.1 Token caducado

Si el servidor responde **401**, el token ya no vale. Un interceptor de OkHttp borra la sesión y la app vuelve al login sola:

```kotlin
class AuthInterceptor @Inject constructor(private val store: SesionStore) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val token = runBlocking { store.sesion.first()?.token }
        val peticion = chain.request().newBuilder().apply {
            if (token != null) header("Authorization", "Bearer $token")
        }.build()
        val respuesta = chain.proceed(peticion)
        if (respuesta.code == 401) runBlocking { store.borrar() }
        return respuesta
    }
}
```

> `runBlocking` dentro de un interceptor es aceptable porque OkHttp ya corre en un hilo de fondo. Mira [Retrofit con parámetros](12-retrofit-parametros.md) para añadir interceptores.

---

## 9. Proyecto: login de TatisNela

### 9.1 Qué vamos a hacer

- Al abrir la pantalla de login, aparece **sola** la hoja con passkeys, contraseñas y cuentas de Google conocidas.
- Si el usuario la cierra, ve el formulario: correo, contraseña, botón **Entrar**, botón **Iniciar sesión con Google** y enlace **Crear passkey** (tras entrar).
- Tras un login con formulario correcto, se ofrece **guardar la contraseña**.
- La sesión se recuerda; el botón **Cerrar sesión** del perfil vuelve al login.

### 9.2 Estado

```kotlin
data class LoginUiState(
    val correo: String = "",
    val contrasena: String = "",
    val cargando: Boolean = false,
    val error: String? = null,
    /** Pide a la pantalla que ofrezca guardar la contraseña (necesita Activity). */
    val ofrecerGuardar: CredencialLogin.Contrasena? = null,
    val hojaAutomaticaMostrada: Boolean = false,
) {
    val puedeEntrar get() = correo.contains("@") && contrasena.length >= 6 && !cargando
}
```

### 9.3 ViewModel

```kotlin
@HiltViewModel
class LoginViewModel @Inject constructor(
    private val auth: AuthRepository,
) : ViewModel() {

    private val _estado = MutableStateFlow(LoginUiState())
    val estado = _estado.asStateFlow()

    fun onCorreo(v: String) = _estado.update { it.copy(correo = v.trim(), error = null) }
    fun onContrasena(v: String) = _estado.update { it.copy(contrasena = v, error = null) }
    fun hojaAutomaticaMostrada() = _estado.update { it.copy(hojaAutomaticaMostrada = true) }

    suspend fun retoPasskey(): String? = runCatching { auth.retoPasskey() }.getOrNull()

    /** Llega de la hoja del sistema o del botón de Google. */
    fun entrarCon(credencial: CredencialLogin) = entrar(credencial, ofrecerGuardar = false)

    /** Llega del formulario. */
    fun entrarConFormulario() {
        val e = _estado.value
        entrar(CredencialLogin.Contrasena(e.correo, e.contrasena), ofrecerGuardar = true)
    }

    private fun entrar(credencial: CredencialLogin, ofrecerGuardar: Boolean) {
        _estado.update { it.copy(cargando = true, error = null) }
        viewModelScope.launch {
            try {
                auth.iniciarSesion(credencial)
                _estado.update {
                    it.copy(
                        cargando = false,
                        ofrecerGuardar = (credencial as? CredencialLogin.Contrasena)?.takeIf { ofrecerGuardar },
                    )
                }
                // No navegamos: AppViewModel ve la sesión y cambia de pantalla.
            } catch (e: HttpException) {
                val msg = if (e.code() == 401) "Correo o contraseña incorrectos" else "Error del servidor (${e.code()})"
                _estado.update { it.copy(cargando = false, error = msg) }
            } catch (e: IOException) {
                _estado.update { it.copy(cargando = false, error = "Sin conexión") }
            }
        }
    }

    fun guardadoOfrecido() = _estado.update { it.copy(ofrecerGuardar = null) }
}
```

### 9.4 Pantalla

```kotlin
@Composable
fun LoginScreen(
    vm: LoginViewModel = hiltViewModel(),
    credenciales: CredencialesProvider = rememberCredencialesProvider(),
) {
    val estado by vm.estado.collectAsStateWithLifecycle()
    val activity = LocalActivity.current ?: return
    val scope = rememberCoroutineScope()

    // 1. Hoja automática al entrar (una sola vez)
    LaunchedEffect(Unit) {
        if (!estado.hojaAutomaticaMostrada) {
            vm.hojaAutomaticaMostrada()
            credenciales.pedir(activity, vm.retoPasskey())?.let(vm::entrarCon)
        }
    }

    // 2. Ofrecer guardar la contraseña cuando el ViewModel lo pide
    LaunchedEffect(estado.ofrecerGuardar) {
        estado.ofrecerGuardar?.let {
            credenciales.ofrecerGuardar(activity, it.correo, it.contrasena)
            vm.guardadoOfrecido()
        }
    }

    Column(
        Modifier.fillMaxSize().padding(24.dp).imePadding(),
        verticalArrangement = Arrangement.Center,
    ) {
        Text("Bienvenido a TatisNela", style = MaterialTheme.typography.headlineMedium)
        Spacer(Modifier.height(24.dp))

        CamposLogin(
            correo = estado.correo, contrasena = estado.contrasena,
            onCorreo = vm::onCorreo, onContrasena = vm::onContrasena,
            onListo = { if (estado.puedeEntrar) vm.entrarConFormulario() },
        )

        estado.error?.let {
            Text(it, color = MaterialTheme.colorScheme.error, modifier = Modifier.padding(top = 8.dp))
        }

        Spacer(Modifier.height(16.dp))
        Button(
            onClick = vm::entrarConFormulario,
            enabled = estado.puedeEntrar,
            modifier = Modifier.fillMaxWidth(),
        ) {
            if (estado.cargando) CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
            else Text("Entrar")
        }

        Spacer(Modifier.height(8.dp))
        OutlinedButton(
            onClick = { scope.launch { credenciales.botonGoogle(activity)?.let(vm::entrarCon) } },
            enabled = !estado.cargando,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Icon(painterResource(R.drawable.ic_google), contentDescription = null, tint = Color.Unspecified)
            Spacer(Modifier.width(8.dp))
            Text("Iniciar sesión con Google")
        }

        TextButton(
            onClick = { scope.launch { credenciales.pedir(activity, vm.retoPasskey())?.let(vm::entrarCon) } },
            modifier = Modifier.align(Alignment.CenterHorizontally),
        ) { Text("Usar una passkey o contraseña guardada") }
    }
}

@Composable
private fun rememberCredencialesProvider(): CredencialesProvider {
    val context = LocalContext.current.applicationContext
    return remember { CredencialesProvider(context) }
}
```

> Si prefieres que Hilt cree `CredencialesProvider`, inyéctalo en el ViewModel y exponlo con una propiedad; el resultado es el mismo. Lo importante es que la **Activity** se pase en cada llamada y no se guarde.

### 9.5 Cerrar sesión

```kotlin
@HiltViewModel
class PerfilViewModel @Inject constructor(
    private val auth: AuthRepository,
    private val credenciales: CredencialesProvider,
) : ViewModel() {
    fun cerrarSesion() = viewModelScope.launch {
        auth.cerrarSesion()
        credenciales.olvidar()
    }
}
```

`CredencialesProvider` solo usa `@ApplicationContext` en `olvidar()`, así que aquí sí se puede inyectar en el ViewModel.

### 9.6 Crear una passkey desde el perfil

```kotlin
// En PerfilScreen
Button(onClick = {
    scope.launch {
        val opciones = vm.opcionesRegistroPasskey()                  // del servidor
        val resultado = runCatching { crearPasskey(activity, opciones) }.getOrNull()
        if (resultado != null) vm.terminarRegistroPasskey(resultado)  // al servidor
    }
}) { Text("Crear passkey") }
```

### 9.7 Probarlo sin servidor

Haz un `FakeAuthRepository` que acepte cualquier credencial con un token falso y bíndealo en un módulo de Hilt de debug. Así pruebas toda la UI hoy, y en [Firebase](46-firebase.md) lo cambias por Firebase Auth sin tocar la pantalla. También te servirá en [Pruebas](47-pruebas.md).

```kotlin
class FakeAuthRepository @Inject constructor(private val store: SesionStore) : AuthRepository {
    override val sesion = store.sesion
    override suspend fun retoPasskey() = throw UnsupportedOperationException("Sin servidor")
    override suspend fun iniciarSesion(credencial: CredencialLogin) {
        delay(800)
        val correo = when (credencial) {
            is CredencialLogin.Contrasena -> credencial.correo
            else -> "demo@tatisnela.com"
        }
        store.guardar(Sesion("token-falso", correo.substringBefore("@"), correo, null))
    }
    override suspend fun cerrarSesion() = store.borrar()
}
```

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Una API para todo el login | `CredentialManager.create(context)` |
| Mostrar contraseñas guardadas | `GetPasswordOption()` |
| Guardar una contraseña | `CreatePasswordRequest(correo, contrasena)` |
| Google en hoja inferior | `GetGoogleIdOption` (primero `filterByAuthorizedAccounts(true)`) |
| Botón de Google | `GetSignInWithGoogleOption` |
| Leer la respuesta de Google | `GoogleIdTokenCredential.createFrom(credential.data)` |
| Passkey: crear | `CreatePublicKeyCredentialRequest(json del servidor)` |
| Passkey: entrar | `GetPublicKeyCredentialOption(json del servidor)` |
| Permitir passkeys en la app | `get_login_creds` en `assetlinks.json` |
| Cerrar sesión | Borrar DataStore + `clearCredentialState` |
| Verificar el login | **Siempre en el servidor** |
| Proteger pantallas | Observar la sesión y mostrar login o app |

---

## Errores comunes

- **"Developer console is not set up correctly" / error 10 o 16**: SHA-1 o paquete mal en el ID de cliente Android, o usaste el ID **Android** en vez del **web** en `setServerClientId`.
- **Funciona en debug y falla en Play**: falta un ID de cliente Android con la SHA-1 de **Firma de apps de Play**.
- **`NoCredentialException` siempre con Google**: dejaste `setFilterByAuthorizedAccounts(true)` y el usuario nunca entró. Repite con `false`.
- **`GetCredentialProviderConfigurationException`** en Android 13 o menos: falta `credentials-play-services-auth`.
- **Llamar desde el ViewModel con `applicationContext`**: la hoja no se muestra o falla. Necesita la Activity.
- **Mostrar un error cuando el usuario cancela**: `GetCredentialCancellationException` no es un error.
- **Confiar en el correo que da la app**: el servidor debe verificar el `idToken`.
- **Passkeys que no aparecen**: falta `get_login_creds` en `assetlinks.json` o la huella no coincide.
- **Al cerrar sesión, Google vuelve a entrar solo**: no llamaste a `clearCredentialState`.
- **Usar `GoogleSignInClient` o One Tap**: obsoletos.

---

## Ejercicios

1. **Recordar el último método.** Guarda en DataStore si el usuario entró con Google, contraseña o passkey, y muestra "La última vez entraste con Google" en el login.
2. **Mostrar el perfil.** En el perfil, muestra el nombre y la foto (`profilePictureUri`) con Coil en un círculo.
3. **Roles.** Añade `rol` a `Sesion` (`cliente`, `cocinero`, `admin`) y oculta la pantalla "Grabar mesas" de [NFC](43-nfc.md) a quien no sea admin.
4. **Pruebas del ViewModel.** Con `FakeAuthRepository`, comprueba que un 401 muestra "Correo o contraseña incorrectos" (ver [Pruebas](47-pruebas.md)).
5. **Splash.** Integra `installSplashScreen()` para que no se vea el login medio segundo antes de entrar a la app con sesión.

---

## Fuentes

- [Credential Manager (Android Developers)](https://developer.android.com/identity/credential-manager)
- [Iniciar sesión con Credential Manager](https://developer.android.com/identity/sign-in/credential-manager)
- [Implementar "Iniciar sesión con Google"](https://developer.android.com/identity/sign-in/credential-manager-siwg-implementation)
- [Passkeys en Android](https://developer.android.com/identity/passkeys)
- [Vincular la app y el sitio web (Digital Asset Links)](https://developer.android.com/identity/sign-in/credential-manager#add-support-dal)
- [Notas de versión de androidx.credentials](https://developer.android.com/jetpack/androidx/releases/credentials)
- [Notas de versión de googleid](https://developers.google.com/identity/android-credential-manager/releases)
- [Migrar desde Google Sign-In heredado](https://developer.android.com/identity/sign-in/legacy-gsi-migration)
- [Verificar el ID token de Google en el servidor](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token)
- [Splash Screen API](https://developer.android.com/develop/ui/views/launch/splash-screen)
