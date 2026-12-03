# Firebase: login, base de datos en la nube, archivos y errores

> **Firebase** es un conjunto de servicios de Google que te da un "servidor" sin tener que programarlo: usuarios, base de datos en tiempo real, almacenamiento de fotos, informes de errores, estadísticas y más. Ya lo usaste para las [notificaciones push](31-notificaciones-push-fcm.md).
> Vemos cómo encaja en MVVM y cuatro servicios a fondo: **Authentication** (correo y Google), **Cloud Firestore** (base de datos en la nube que se sincroniza sola), **Cloud Storage** (fotos y archivos) y **Crashlytics** (informes de errores). Después, un repaso de **Analytics**, **Remote Config**, **App Check** y el **Emulator Suite** para probar sin tocar producción.
> Al final, **pedidos en la nube**: los pedidos del restaurante se guardan en Firestore, la cocina los ve aparecer en tiempo real en varios móviles, cada plato tiene su foto en Storage y los errores llegan a Crashlytics.

| Pieza | Dependencia | Versión |
|---|---|---|
| Firebase BoM (fija todas las versiones) | `com.google.firebase:firebase-bom` | 35.2.0 |
| Authentication | `com.google.firebase:firebase-auth` | (25.0.0 por el BoM) |
| Cloud Firestore | `com.google.firebase:firebase-firestore` | (27.2.0 por el BoM) |
| Cloud Storage | `com.google.firebase:firebase-storage` | (23.0.0 por el BoM) |
| Crashlytics | `com.google.firebase:firebase-crashlytics` + plugin `com.google.firebase.crashlytics` | plugin 3.0.8 |
| Analytics | `com.google.firebase:firebase-analytics` | (por el BoM) |
| `await()` para `Task` | `org.jetbrains.kotlinx:kotlinx-coroutines-play-services` | 1.10.2 |

> **Desde el BoM 34 ya no existen los módulos `-ktx`** (`firebase-auth-ktx`, `firebase-firestore-ktx`…). Las extensiones de Kotlin (`Firebase.auth`, `Firebase.firestore`) están en los módulos normales. Si un tutorial usa `-ktx`, quítale el sufijo.

---

## 1. Qué es Firebase y cuándo usarlo

| Servicio | Sustituye a… | Lo usarás para |
|---|---|---|
| **Authentication** | Tu propio sistema de usuarios y contraseñas | Login con correo, Google, teléfono, anónimo |
| **Cloud Firestore** | Tu API REST + base de datos | Guardar y sincronizar datos entre móviles |
| **Cloud Storage** | Un servidor de archivos | Fotos de platos, PDFs, audios |
| **Crashlytics** | Leer logs a mano | Saber cuándo y dónde se cae tu app |
| **Cloud Messaging** | — | [Notificaciones push](31-notificaciones-push-fcm.md) |
| **Analytics** | — | Qué pantallas se usan, cuántos usuarios |
| **Remote Config** | Publicar otra versión | Cambiar textos o activar funciones sin actualizar |
| **App Check** | — | Que solo **tu** app (no un script) use tus servicios |

| Ventajas | Inconvenientes |
|---|---|
| Sin servidor que mantener | Te atas a Google |
| Tiempo real y modo sin conexión incluidos | Consultas más limitadas que SQL |
| Plan gratuito generoso (plan **Spark**) | Si crece mucho, se paga por uso (plan **Blaze**) |

> **Firebase o tu propia API.** Si ya tienes un backend (con [Retrofit](03-retrofit.md)), sigue con él. Firebase brilla cuando **no** tienes servidor o necesitas tiempo real. Lo bueno de MVVM: el ViewModel no sabe de dónde vienen los datos, así que cambiar uno por otro solo toca el **repositorio**.

---

## 2. Configurar el proyecto

Si ya hiciste el tema de [notificaciones push](31-notificaciones-push-fcm.md), el proyecto de Firebase, el `google-services.json` y el plugin ya están. Solo añade las librerías nuevas.

### 2.1 Desde cero (resumen)

1. [console.firebase.google.com](https://console.firebase.google.com) → **Agregar proyecto**.
2. **Agregar app → Android**, con el paquete `com.example.tatisnelaexcercise` y la **SHA-1** de debug (`./gradlew signingReport`). La SHA-1 hace falta para Google Sign-In.
3. Descarga `google-services.json` a la carpeta **`app/`**.

### 2.2 Gradle

```toml
# gradle/libs.versions.toml
[versions]
firebaseBom = "35.2.0"
googleServices = "4.6.0"
crashlyticsPlugin = "3.0.8"
coroutinesPlayServices = "1.10.2"

[libraries]
firebase-bom = { group = "com.google.firebase", name = "firebase-bom", version.ref = "firebaseBom" }
firebase-auth = { group = "com.google.firebase", name = "firebase-auth" }
firebase-firestore = { group = "com.google.firebase", name = "firebase-firestore" }
firebase-storage = { group = "com.google.firebase", name = "firebase-storage" }
firebase-crashlytics = { group = "com.google.firebase", name = "firebase-crashlytics" }
firebase-analytics = { group = "com.google.firebase", name = "firebase-analytics" }
kotlinx-coroutines-play-services = { group = "org.jetbrains.kotlinx", name = "kotlinx-coroutines-play-services", version.ref = "coroutinesPlayServices" }

[plugins]
google-services = { id = "com.google.gms.google-services", version.ref = "googleServices" }
firebase-crashlytics = { id = "com.google.firebase.crashlytics", version.ref = "crashlyticsPlugin" }
```

```kotlin
// build.gradle.kts (raíz)
plugins {
    alias(libs.plugins.google.services) apply false
    alias(libs.plugins.firebase.crashlytics) apply false
}

// app/build.gradle.kts
plugins {
    alias(libs.plugins.google.services)
    alias(libs.plugins.firebase.crashlytics)
}

dependencies {
    implementation(platform(libs.firebase.bom))
    implementation(libs.firebase.auth)
    implementation(libs.firebase.firestore)
    implementation(libs.firebase.storage)
    implementation(libs.firebase.crashlytics)
    implementation(libs.firebase.analytics)
    implementation(libs.kotlinx.coroutines.play.services)
}
```

### 2.3 Darlas a Hilt

Así los repositorios reciben Firebase por constructor y en las [pruebas](47-pruebas.md) puedes cambiarlo:

```kotlin
@Module
@InstallIn(SingletonComponent::class)
object FirebaseModule {
    @Provides @Singleton fun auth(): FirebaseAuth = Firebase.auth
    @Provides @Singleton fun firestore(): FirebaseFirestore = Firebase.firestore
    @Provides @Singleton fun storage(): FirebaseStorage = Firebase.storage
    @Provides @Singleton fun crashlytics(): FirebaseCrashlytics = Firebase.crashlytics
}
```

### 2.4 De `Task` a `suspend`

Las APIs de Firebase devuelven un `Task` (de Google Play Services). Con `kotlinx-coroutines-play-services` lo esperas con `.await()`:

```kotlin
val resultado = auth.signInWithEmailAndPassword(correo, contrasena).await()
```

Si falla, `await()` **lanza** la excepción, así que usas `try/catch` normal ([Excepciones](39-kotlin-excepciones.md)).

---

## 3. Authentication

### 3.1 Activar los métodos

En la consola: **Authentication → Comenzar → Método de acceso** y activa **Correo electrónico/contraseña** y **Google**.

### 3.2 Lo básico

```kotlin
val auth = Firebase.auth

auth.currentUser                // FirebaseUser? : null si no hay sesión
auth.currentUser?.uid           // id único del usuario (úsalo en Firestore)
auth.currentUser?.email
auth.currentUser?.displayName
auth.signOut()
```

> **Firebase guarda la sesión él solo.** No necesitas el `SesionStore` del tema de [inicio de sesión](44-inicio-sesion.md): al abrir la app, `currentUser` ya está relleno.

### 3.3 Correo y contraseña

```kotlin
// Registro
auth.createUserWithEmailAndPassword(correo, contrasena).await()
auth.currentUser?.updateProfile(userProfileChangeRequest { displayName = nombre })?.await()
auth.currentUser?.sendEmailVerification()?.await()

// Login
auth.signInWithEmailAndPassword(correo, contrasena).await()

// Olvidé mi contraseña
auth.sendPasswordResetEmail(correo).await()
```

### 3.4 Google con Credential Manager

Pides el ID token con Credential Manager (como en el [tema 44](44-inicio-sesion.md)) y se lo das a Firebase:

```kotlin
val googleToken: String = credencialGoogle.idToken
val credencialFirebase = GoogleAuthProvider.getCredential(googleToken, null)
auth.signInWithCredential(credencialFirebase).await()
```

> El `serverClientId` que pones en `GetGoogleIdOption` es el **ID de cliente web** que Firebase creó por ti. Lo encuentras en `google-services.json` (`oauth_client` con `client_type: 3`) o en Google Cloud → Credenciales.

### 3.5 Observar la sesión como `Flow`

```kotlin
fun FirebaseAuth.usuarioFlow(): Flow<FirebaseUser?> = callbackFlow {
    val listener = FirebaseAuth.AuthStateListener { trySend(it.currentUser) }
    addAuthStateListener(listener)
    awaitClose { removeAuthStateListener(listener) }
}
```

Con este `Flow`, el `AppViewModel` del [tema 44](44-inicio-sesion.md) muestra login o app sin cambiar nada más.

### 3.6 Errores de Auth

| Excepción | Significa |
|---|---|
| `FirebaseAuthInvalidCredentialsException` | Contraseña incorrecta o correo mal escrito |
| `FirebaseAuthInvalidUserException` | El usuario no existe o está deshabilitado |
| `FirebaseAuthUserCollisionException` | Ya hay una cuenta con ese correo |
| `FirebaseAuthWeakPasswordException` | Contraseña de menos de 6 caracteres |
| `FirebaseNetworkException` | Sin conexión |
| `FirebaseTooManyRequestsException` | Demasiados intentos; espera |

> Por seguridad, Firebase puede responder lo mismo para "usuario no existe" y "contraseña incorrecta" (protección contra enumeración de correos). Muestra un mensaje único: "Correo o contraseña incorrectos".

---

## 4. Cloud Firestore

### 4.1 Cómo se organiza

Firestore no tiene tablas: tiene **colecciones** de **documentos**. Un documento es como un JSON con campos. Un documento puede tener **subcolecciones**.

```
pedidos (colección)
├── a8Fk2... (documento)
│   ├── mesa: 5
│   ├── estado: "EN_COCINA"
│   ├── total: 36000
│   ├── creado: 2 dic 2026 13:05
│   └── items (subcolección)
│       ├── x1 → { plato: "Ajiaco", cantidad: 2, precio: 18000 }
│       └── x2 → { ... }
└── bQ93... (documento)
platos (colección)
└── ...
```

| Room / SQL | Firestore |
|---|---|
| Tabla | Colección |
| Fila | Documento |
| Columna | Campo |
| `JOIN` | No hay: guardas datos repetidos o haces dos lecturas |
| Esquema fijo | Cada documento puede tener campos distintos |

### 4.2 Crear la base de datos

Consola → **Firestore Database → Crear base de datos** → elige una ubicación cercana (por ejemplo `southamerica-east1` o `us-east1`) → **modo de prueba** para empezar.

> El **modo de prueba** deja leer y escribir a cualquiera durante 30 días. Antes de publicar **tienes** que escribir reglas (sección 4.8).

### 4.3 El modelo

```kotlin
data class PedidoFs(
    @DocumentId val id: String = "",
    val mesa: Int = 0,
    val estado: String = "NUEVO",
    val total: Long = 0,
    val cliente: String = "",
    val uidCreador: String = "",
    @ServerTimestamp val creado: Timestamp? = null,
)
```

| Detalle | Por qué |
|---|---|
| **Todos los campos con valor por defecto** | Firestore necesita un constructor sin argumentos para convertir el documento |
| `@DocumentId` | Rellena `id` con el id del documento al leer |
| `@ServerTimestamp` | Al escribir con `null`, el **servidor** pone la hora (no la del móvil) |
| `Long` para dinero | Firestore guarda números como `Long` o `Double`; nunca uses `Double` para dinero |
| `estado` como `String` | Firestore no conoce tus `enum`. Conviértelo en el repositorio |

### 4.4 Escribir

```kotlin
val db = Firebase.firestore
val pedidos = db.collection("pedidos")

// Crear con id automático
val ref = pedidos.add(PedidoFs(mesa = 5, total = 36000, cliente = "Ana")).await()
println(ref.id)

// Crear o reemplazar con un id que eliges
pedidos.document("pedido-42").set(pedido).await()

// Cambiar solo algunos campos
pedidos.document(id).update("estado", "LISTO").await()
pedidos.document(id).update(mapOf("estado" to "ENTREGADO", "entregado" to FieldValue.serverTimestamp())).await()

// Sumar sin leer antes (seguro con varios móviles a la vez)
db.collection("platos").document(platoId).update("vendidos", FieldValue.increment(1)).await()

// Borrar
pedidos.document(id).delete().await()
```

### 4.5 Leer una vez

```kotlin
val doc = pedidos.document(id).get().await()
val pedido: PedidoFs? = doc.toObject<PedidoFs>()

val todos: List<PedidoFs> = pedidos.get().await().toObjects<PedidoFs>()
```

### 4.6 Escuchar en tiempo real (lo mejor de Firestore)

`snapshots()` devuelve un `Flow` que emite **cada vez que algo cambia** en el servidor, en cualquier móvil:

```kotlin
fun observarPedidosActivos(): Flow<List<PedidoFs>> =
    db.collection("pedidos")
        .whereIn("estado", listOf("NUEVO", "EN_COCINA", "LISTO"))
        .orderBy("creado", Query.Direction.ASCENDING)
        .snapshots()
        .map { it.toObjects<PedidoFs>() }
```

> `snapshots()` es por dentro un [`callbackFlow`](40-kotlin-flows.md) con `addSnapshotListener` y `awaitClose { listener.remove() }`. Al dejar de recolectarlo (con `WhileSubscribed`), se desconecta solo y no gasta lecturas.

### 4.7 Consultas

| Quiero | Código |
|---|---|
| Igual a | `whereEqualTo("mesa", 5)` |
| Mayor que | `whereGreaterThan("total", 50000)` |
| Uno de varios | `whereIn("estado", listOf("NUEVO", "LISTO"))` |
| Un array contiene | `whereArrayContains("etiquetas", "vegano")` |
| Ordenar | `orderBy("creado", Query.Direction.DESCENDING)` |
| Limitar | `limit(20)` |
| Paginar | `startAfter(ultimoDocumento)` |

> **Índices compuestos.** Si combinas un filtro y un `orderBy` en campos distintos, Firestore pide un índice. La primera vez la app falla con un error en Logcat que trae **un enlace**: ábrelo y Firestore crea el índice en un par de minutos.

> **Paginación.** Para listas largas combina `limit` y `startAfter` con el patrón de [scroll infinito](22-infinity-scroll.md).

### 4.8 Reglas de seguridad

Las reglas viven en Firebase (pestaña **Reglas**) y deciden quién lee y escribe. **La app no puede saltárselas**: son tu verdadera seguridad.

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {

    // Platos: todos leen, solo admins escriben
    match /platos/{platoId} {
      allow read: if true;
      allow write: if request.auth != null && request.auth.token.admin == true;
    }

    // Pedidos: solo usuarios con sesión
    match /pedidos/{pedidoId} {
      allow read: if request.auth != null;
      allow create: if request.auth != null
                    && request.resource.data.uidCreador == request.auth.uid
                    && request.resource.data.total is int
                    && request.resource.data.total >= 0;
      allow update: if request.auth != null
                    && request.resource.data.diff(resource.data).affectedKeys().hasOnly(['estado', 'entregado']);
      allow delete: if false;
    }
  }
}
```

> El `admin == true` es un **custom claim**: una marca que pones al usuario desde un servidor con el Admin SDK o desde una Cloud Function. Así distingues cocineros, meseros y administradores.

### 4.9 Sin conexión

En Android, Firestore **guarda una copia local** automáticamente:

- Si no hay internet, `snapshots()` sigue emitiendo los datos guardados.
- Las escrituras se guardan y se envían al volver la conexión.
- `snapshot.metadata.hasPendingWrites` te dice si un dato aún no llegó al servidor (para mostrar un relojito).

> Cuidado: `.await()` de una **escritura** sin conexión no termina hasta que vuelva internet. Para la UI, no esperes: escribe y deja que el `snapshots()` muestre el cambio al instante.

### 4.10 Transacciones y lotes

```kotlin
// Lote: varias escrituras, todas o ninguna
db.runBatch { b ->
    b.set(pedidos.document(), pedido)
    b.update(db.collection("mesas").document("5"), "ocupada", true)
}.await()

// Transacción: leer y escribir de forma consistente
db.runTransaction { t ->
    val plato = t.get(db.collection("platos").document(platoId))
    val stock = plato.getLong("stock") ?: 0
    if (stock <= 0) throw FirebaseFirestoreException("Agotado", FirebaseFirestoreException.Code.ABORTED)
    t.update(plato.reference, "stock", stock - 1)
}.await()
```

---

## 5. Cloud Storage

### 5.1 Para qué

Firestore guarda **datos pequeños** (máximo 1 MB por documento). Las **fotos**, **audios** y **PDFs** van a Storage, y en Firestore guardas solo su **URL** o su ruta.

Consola → **Storage → Comenzar**. (Requiere el plan **Blaze** en proyectos nuevos; tiene una cuota gratuita, pero pide tarjeta.)

### 5.2 Subir

```kotlin
suspend fun subirFotoPlato(platoId: String, uri: Uri): String {
    val ref = Firebase.storage.reference.child("platos/$platoId.jpg")
    val metadata = storageMetadata { contentType = "image/jpeg" }
    ref.putFile(uri, metadata).await()
    return ref.downloadUrl.await().toString()       // URL pública para Coil
}
```

El `Uri` puede venir de [CameraX](32-camarax-fotos.md) o del selector de fotos ([Almacenamiento](24-almacenamiento.md)).

> **Comprime antes de subir.** Una foto de cámara pesa 3-5 MB. Redúcela a 1080 px y calidad 80 (con `Bitmap.compress`) y subirá diez veces más rápido.

### 5.3 Progreso de subida

```kotlin
fun subirConProgreso(ref: StorageReference, uri: Uri): Flow<Float> = callbackFlow {
    val tarea = ref.putFile(uri)
        .addOnProgressListener { trySend(it.bytesTransferred.toFloat() / it.totalByteCount) }
        .addOnSuccessListener { trySend(1f); close() }
        .addOnFailureListener { close(it) }
    awaitClose { if (tarea.isInProgress) tarea.cancel() }
}
```

### 5.4 Mostrar y borrar

```kotlin
AsyncImage(model = plato.fotoUrl, contentDescription = plato.nombre)   // Coil

Firebase.storage.reference.child("platos/$platoId.jpg").delete().await()
```

### 5.5 Reglas de Storage

```javascript
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    match /platos/{archivo} {
      allow read: if true;
      allow write: if request.auth != null
                   && request.auth.token.admin == true
                   && request.resource.size < 2 * 1024 * 1024
                   && request.resource.contentType.matches('image/.*');
    }
  }
}
```

---

## 6. Crashlytics

### 6.1 Qué hace

Cuando tu app se cae en el móvil de un usuario, Crashlytics manda el **stack trace**, el modelo, la versión de Android y de tu app. En la consola ves los errores agrupados y ordenados por cuántos usuarios afectan.

Con el plugin y la dependencia (sección 2.2) **ya funciona**: no hay que escribir código.

### 6.2 Provocar un crash de prueba

```kotlin
Button(onClick = { throw RuntimeException("Prueba de Crashlytics") }) { Text("Crash de prueba") }
```

Pulsa, **vuelve a abrir la app** (el informe se envía al abrirla de nuevo) y en unos minutos aparece en **Crashlytics** en la consola.

### 6.3 Contexto útil

```kotlin
val crashlytics = Firebase.crashlytics

crashlytics.setUserId(uid)                          // quién (sin datos personales)
crashlytics.setCustomKey("pantalla", "cocina")      // claves para filtrar
crashlytics.setCustomKey("pedidos_activos", 7)
crashlytics.log("Pulsó 'marcar listo' en pedido $id") // migas de pan antes del crash
```

### 6.4 Errores que no cierran la app

A veces atrapas una excepción pero quieres enterarte:

```kotlin
try {
    repo.sincronizar()
} catch (e: IOException) {
    Firebase.crashlytics.recordException(e)          // aparece como "no fatal"
    _estado.update { it.copy(mensaje = "Sin conexión") }
}
```

### 6.5 Versiones de lanzamiento con R8

Cuando minimizas el código ([Publicar en Google Play](48-publicar-play.md)), los nombres de clases se vuelven `a.b.c`. El plugin de Crashlytics **sube el archivo de mapeo** automáticamente al compilar `release`, y la consola muestra los nombres reales.

> No mandes a Crashlytics correos, teléfonos ni nombres de clientes. Usa ids.

### 6.6 Desactivarlo en debug

```kotlin
// En Application.onCreate
Firebase.crashlytics.isCrashlyticsCollectionEnabled = !BuildConfig.DEBUG
```

(Necesitas `buildFeatures { buildConfig = true }` en Gradle.)

---

## 7. Otros servicios en un vistazo

### 7.1 Analytics

```kotlin
Firebase.analytics.logEvent("pedido_creado") {
    param("mesa", 5L)
    param("total", 36000L)
}
```

Los eventos aparecen en la consola en 24 h. Para verlos al momento: `adb shell setprop debug.firebase.analytics.app com.example.tatisnelaexcercise` y abre **DebugView**.

> Analytics recoge datos de uso: decláralo en la **sección de seguridad de los datos** de Play ([Publicar](48-publicar-play.md)) y respeta el consentimiento donde la ley lo pida.

### 7.2 Remote Config

Cambia valores **sin publicar una versión nueva**: un banner, un precio de envío, activar una función solo para el 10 % de usuarios.

```kotlin
val rc = Firebase.remoteConfig
rc.setDefaultsAsync(mapOf("envio_gratis_desde" to 80000L, "mostrar_banner" to false))
rc.fetchAndActivate().await()
val minimo = rc.getLong("envio_gratis_desde")
```

(Dependencia `firebase-config`.)

### 7.3 App Check

Comprueba que las peticiones a Firestore y Storage vienen de **tu app real** (con **Play Integrity**), no de un script con tus claves. Se activa en la consola y con `firebase-appcheck-playintegrity`. Recomendable antes de publicar.

### 7.4 Cloud Functions

Código que corre en los servidores de Google cuando pasa algo: "cuando se crea un pedido, manda una push a la cocina" o "cuando se sube una foto, crea la miniatura". Se escriben en JavaScript/TypeScript o Python y necesitan el plan Blaze.

### 7.5 Emulator Suite: probar sin tocar producción

Con la [Firebase CLI](https://firebase.google.com/docs/cli) puedes correr Auth, Firestore y Storage **en tu ordenador**:

```bash
npm install -g firebase-tools
firebase login
firebase init emulators
firebase emulators:start
```

Y en debug apuntas la app a ellos (`10.0.2.2` es tu ordenador visto desde el emulador de Android):

```kotlin
if (BuildConfig.DEBUG) {
    Firebase.auth.useEmulator("10.0.2.2", 9099)
    Firebase.firestore.useEmulator("10.0.2.2", 8080)
    Firebase.storage.useEmulator("10.0.2.2", 9199)
}
```

> Llama a `useEmulator` **antes** de cualquier otra operación con Firebase (en `Application.onCreate`).

---

## 8. Proyecto: pedidos en la nube

### 8.1 Qué vamos a hacer

- Login con correo o Google usando **Firebase Auth**.
- El mesero crea pedidos; se guardan en **Firestore**.
- La pantalla de **cocina** ve los pedidos aparecer y cambiar **en tiempo real** en todos los móviles.
- Cada plato tiene su foto en **Storage**.
- **Crashlytics** registra errores con el id del usuario.

### 8.2 Dominio

El ViewModel no ve nada de Firebase. Usa los modelos de siempre:

```kotlin
enum class EstadoPedido { NUEVO, EN_COCINA, LISTO, ENTREGADO }

data class Pedido(
    val id: String,
    val mesa: Int,
    val estado: EstadoPedido,
    val total: Long,
    val cliente: String,
    val creado: Instant?,
    val sinSincronizar: Boolean = false,
)
```

### 8.3 Repositorio de autenticación con Firebase

Implementa la **misma interfaz** del [tema 44](44-inicio-sesion.md), así la pantalla de login no cambia:

```kotlin
class FirebaseAuthRepository @Inject constructor(
    private val auth: FirebaseAuth,
    private val crashlytics: FirebaseCrashlytics,
) : AuthRepository {

    override val sesion: Flow<Sesion?> = auth.usuarioFlow().map { u ->
        u?.let { Sesion(token = it.uid, nombre = it.displayName.orEmpty(), correo = it.email.orEmpty(), fotoUrl = it.photoUrl?.toString()) }
    }.onEach { crashlytics.setUserId(it?.token.orEmpty()) }

    override suspend fun retoPasskey(): String =
        throw UnsupportedOperationException("Firebase Auth no gestiona passkeys directamente")

    override suspend fun iniciarSesion(credencial: CredencialLogin) {
        when (credencial) {
            is CredencialLogin.Contrasena ->
                auth.signInWithEmailAndPassword(credencial.correo, credencial.contrasena).await()
            is CredencialLogin.Google ->
                auth.signInWithCredential(GoogleAuthProvider.getCredential(credencial.idToken, null)).await()
            is CredencialLogin.Passkey -> throw UnsupportedOperationException()
        }
    }

    override suspend fun cerrarSesion() = auth.signOut()
}
```

```kotlin
@Module @InstallIn(SingletonComponent::class)
abstract class AuthModule {
    @Binds abstract fun auth(impl: FirebaseAuthRepository): AuthRepository
}
```

> Como `FirebaseAuthRepository` lanza `FirebaseAuthInvalidCredentialsException` en vez de `HttpException`, añade ese `catch` al `LoginViewModel`. Mejor aún: que el repositorio traduzca las excepciones a unas propias (`CredencialesIncorrectas`, `SinConexion`) para que el ViewModel no dependa de Firebase.

### 8.4 Repositorio de pedidos

```kotlin
interface PedidosRepository {
    fun observarActivos(): Flow<List<Pedido>>
    suspend fun crear(mesa: Int, cliente: String, total: Long)
    suspend fun cambiarEstado(id: String, estado: EstadoPedido)
}

class FirestorePedidosRepository @Inject constructor(
    private val db: FirebaseFirestore,
    private val auth: FirebaseAuth,
) : PedidosRepository {

    private val col get() = db.collection("pedidos")

    override fun observarActivos(): Flow<List<Pedido>> =
        col.whereIn("estado", listOf("NUEVO", "EN_COCINA", "LISTO"))
            .orderBy("creado")
            .snapshots(MetadataChanges.INCLUDE)
            .map { snap ->
                snap.documents.mapNotNull { doc ->
                    doc.toObject<PedidoFs>()?.aDominio(pendiente = doc.metadata.hasPendingWrites())
                }
            }

    override suspend fun crear(mesa: Int, cliente: String, total: Long) {
        val uid = auth.currentUser?.uid ?: error("Sin sesión")
        // Sin await: con o sin internet, aparece al instante en la lista
        col.add(PedidoFs(mesa = mesa, cliente = cliente, total = total, uidCreador = uid))
    }

    override suspend fun cambiarEstado(id: String, estado: EstadoPedido) {
        col.document(id).update("estado", estado.name)
    }
}

private fun PedidoFs.aDominio(pendiente: Boolean) = Pedido(
    id = id,
    mesa = mesa,
    estado = runCatching { EstadoPedido.valueOf(estado) }.getOrDefault(EstadoPedido.NUEVO),
    total = total,
    cliente = cliente,
    creado = creado?.toDate()?.toInstant(),
    sinSincronizar = pendiente,
)
```

> `MetadataChanges.INCLUDE` hace que el Flow emita también cuando un pedido **pasa** de "pendiente" a "guardado en el servidor", para quitar el relojito.

### 8.5 ViewModel de cocina

```kotlin
data class CocinaUiState(
    val cargando: Boolean = true,
    val nuevos: List<Pedido> = emptyList(),
    val enCocina: List<Pedido> = emptyList(),
    val listos: List<Pedido> = emptyList(),
    val mensaje: String? = null,
)

@HiltViewModel
class CocinaViewModel @Inject constructor(
    private val repo: PedidosRepository,
    private val crashlytics: FirebaseCrashlytics,
) : ViewModel() {

    private val mensaje = MutableStateFlow<String?>(null)

    val estado: StateFlow<CocinaUiState> = combine(
        repo.observarActivos().catch { e ->
            crashlytics.recordException(e)
            mensaje.value = "No se pudieron cargar los pedidos"
            emit(emptyList())
        },
        mensaje,
    ) { pedidos, msg ->
        CocinaUiState(
            cargando = false,
            nuevos = pedidos.filter { it.estado == EstadoPedido.NUEVO },
            enCocina = pedidos.filter { it.estado == EstadoPedido.EN_COCINA },
            listos = pedidos.filter { it.estado == EstadoPedido.LISTO },
            mensaje = msg,
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), CocinaUiState())

    fun avanzar(p: Pedido) = viewModelScope.launch {
        val siguiente = when (p.estado) {
            EstadoPedido.NUEVO -> EstadoPedido.EN_COCINA
            EstadoPedido.EN_COCINA -> EstadoPedido.LISTO
            EstadoPedido.LISTO -> EstadoPedido.ENTREGADO
            EstadoPedido.ENTREGADO -> return@launch
        }
        crashlytics.log("Pedido ${p.id}: ${p.estado} -> $siguiente")
        repo.cambiarEstado(p.id, siguiente)
    }

    fun mensajeMostrado() { mensaje.value = null }
}
```

### 8.6 Pantalla de cocina

```kotlin
@Composable
fun CocinaScreen(vm: CocinaViewModel = hiltViewModel()) {
    val estado by vm.estado.collectAsStateWithLifecycle()

    if (estado.cargando) {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        return
    }

    Row(Modifier.fillMaxSize().padding(8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        ColumnaPedidos("Nuevos", estado.nuevos, "Empezar", vm::avanzar, Modifier.weight(1f))
        ColumnaPedidos("En cocina", estado.enCocina, "Listo", vm::avanzar, Modifier.weight(1f))
        ColumnaPedidos("Listos", estado.listos, "Entregado", vm::avanzar, Modifier.weight(1f))
    }
}

@Composable
private fun ColumnaPedidos(
    titulo: String, pedidos: List<Pedido>, accion: String,
    onAccion: (Pedido) -> Unit, modifier: Modifier,
) {
    Column(modifier) {
        Text("$titulo (${pedidos.size})", style = MaterialTheme.typography.titleMedium)
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(pedidos, key = { it.id }) { p ->
                ElevatedCard(Modifier.animateItem()) {
                    Column(Modifier.padding(12.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Mesa ${p.mesa}", style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                            if (p.sinSincronizar) Icon(Icons.Default.Schedule, "Sin sincronizar", Modifier.size(16.dp))
                        }
                        Text(p.cliente)
                        Text(formatoPesos(p.total))
                        TextButton(onClick = { onAccion(p) }) { Text(accion) }
                    }
                }
            }
        }
    }
}
```

> En un móvil la fila de tres columnas queda estrecha. Usa lo que viste en [Diseños adaptables](14-clases-tamano-ventana.md): tres columnas en tablet y pestañas en móvil.

### 8.7 Probarlo

1. Instala la app en **dos** emuladores (o un emulador y tu móvil) con el mismo proyecto de Firebase.
2. Entra en los dos. En uno crea un pedido; en el otro aparece en "Nuevos" sin recargar.
3. Pon uno en **modo avión**, crea un pedido: aparece con el relojito. Quita el modo avión: el relojito desaparece y el pedido llega al otro móvil.
4. Pulsa "Crash de prueba", reabre la app y míralo en Crashlytics.
5. Cambia las reglas para que solo se pueda actualizar `estado` e intenta cambiar el `total` desde la app: Firestore lo rechaza con `PERMISSION_DENIED`.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Versiones sin líos | `platform(libs.firebase.bom)` y librerías sin versión |
| Esperar un `Task` | `.await()` (`kotlinx-coroutines-play-services`) |
| Login con correo | `auth.signInWithEmailAndPassword(...).await()` |
| Login con Google | Credential Manager → `GoogleAuthProvider.getCredential(idToken, null)` |
| Observar la sesión | `AuthStateListener` en un `callbackFlow` |
| Guardar un documento | `collection(...).add(obj)` / `document(id).set(obj)` |
| Cambiar un campo | `document(id).update("campo", valor)` |
| Leer en tiempo real | `query.snapshots().map { it.toObjects<T>() }` |
| Hora del servidor | `@ServerTimestamp` o `FieldValue.serverTimestamp()` |
| Subir una foto | `storage.reference.child(ruta).putFile(uri).await()` |
| URL de la foto | `ref.downloadUrl.await()` |
| Error no fatal | `crashlytics.recordException(e)` |
| Proteger datos | Reglas de Firestore y Storage |
| Probar sin producción | Emulator Suite + `useEmulator(...)` |

---

## Errores comunes

- **`Default FirebaseApp is not initialized`**: falta el plugin `google-services` o el `google-services.json` no está en `app/`.
- **`Could not find firebase-auth-ktx`**: los `-ktx` ya no existen desde el BoM 34. Usa `firebase-auth`.
- **`Could not deserialize object. Class does not define a no-argument constructor`**: a tu `data class` le faltan valores por defecto.
- **`PERMISSION_DENIED`**: las reglas no dejan esa operación (o el modo de prueba caducó a los 30 días).
- **`FAILED_PRECONDITION: The query requires an index`**: abre el enlace del error en Logcat y crea el índice.
- **La lista no se actualiza**: usaste `get()` (una vez) en vez de `snapshots()`.
- **La app espera para siempre sin internet**: hiciste `await()` de una escritura. En modo sin conexión no termina hasta que vuelve la red.
- **Google Sign-In con Firebase da error 10**: falta la SHA-1 en la app de Firebase, o usaste el ID de cliente Android en vez del web.
- **Crashlytics no muestra nada**: el informe se envía al **volver a abrir** la app. Espera unos minutos.
- **Dinero con decimales raros**: guardaste `Double`. Usa `Long` en pesos (o centavos).
- **Factura sorpresa**: un `snapshots()` sin `limit` sobre una colección enorme, recolectado sin `WhileSubscribed`. Cada documento leído cuenta.

---

## Ejercicios

1. **Menú desde Firestore.** Mueve la lista de platos a la colección `platos` y muéstrala en tiempo real. Cambia un precio en la consola y mira cómo se actualiza en la app.
2. **Foto del plato.** En la pantalla de editar plato, toma una foto con [CameraX](32-camarax-fotos.md), súbela a Storage con barra de progreso y guarda la URL en el documento.
3. **Historial paginado.** Pantalla de pedidos entregados con `orderBy("creado", DESCENDING).limit(20)` y `startAfter` al llegar al final.
4. **Regla de stock.** Usa una transacción para que crear un pedido descuente el stock de cada plato y falle si no hay.
5. **Remote Config.** Añade `mensaje_bienvenida` en Remote Config y muéstralo en el inicio. Cámbialo desde la consola sin publicar nada.
6. **Emuladores.** Configura el Emulator Suite y apunta la app de debug a él. Crea usuarios de prueba sin tocar producción.

---

## Fuentes

- [Agregar Firebase a tu proyecto de Android](https://firebase.google.com/docs/android/setup)
- [Notas de versión de Firebase para Android](https://firebase.google.com/support/release-notes/android)
- [Firebase Authentication en Android](https://firebase.google.com/docs/auth/android/start)
- [Autenticar con Google usando Credential Manager](https://firebase.google.com/docs/auth/android/google-signin)
- [Cloud Firestore: guía de inicio](https://firebase.google.com/docs/firestore/quickstart)
- [Escuchar actualizaciones en tiempo real](https://firebase.google.com/docs/firestore/query-data/listen)
- [Reglas de seguridad de Firestore](https://firebase.google.com/docs/firestore/security/get-started)
- [Datos sin conexión en Firestore](https://firebase.google.com/docs/firestore/manage-data/enable-offline)
- [Cloud Storage para Android](https://firebase.google.com/docs/storage/android/start)
- [Crashlytics: primeros pasos](https://firebase.google.com/docs/crashlytics/android/get-started)
- [Remote Config](https://firebase.google.com/docs/remote-config/get-started?platform=android)
- [App Check con Play Integrity](https://firebase.google.com/docs/app-check/android/play-integrity-provider)
- [Firebase Local Emulator Suite](https://firebase.google.com/docs/emulator-suite)
- [Migrar de los módulos KTX](https://firebase.google.com/docs/android/kotlin-migration)
