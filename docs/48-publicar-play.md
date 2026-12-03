# Publicar en Google Play: de tu ordenador a los móviles de la gente

> Publicar no es solo "subir el APK". Hay que **firmar** la app, prepararla para **producción** (más pequeña y rápida), crear la **ficha** en la tienda, rellenar los formularios de **contenido y privacidad**, pasar por **pruebas** con usuarios y lanzarla **poco a poco**. Después vienen las **actualizaciones**, las **reseñas** y los **informes de errores**.
> Vemos la cuenta de desarrollador, `versionCode` y `versionName`, la **firma** (clave de subida y Firma de apps de Play), el **Android App Bundle** (AAB), **R8** para reducir el código, la ficha de Play Store, la **sección de seguridad de los datos**, los **canales de prueba**, el **lanzamiento por fases**, **Android vitals**, y dos APIs de Play dentro de la app: **reseñas** y **actualizaciones**.
> Al final, la **checklist completa para publicar TatisNela**, paso a paso.

| Pieza | Dependencia | Versión |
|---|---|---|
| Reseñas dentro de la app | `com.google.android.play:review-ktx` | 2.0.2 |
| Actualizaciones dentro de la app | `com.google.android.play:app-update-ktx` | 2.1.0 |
| Play Console | [play.google.com/console](https://play.google.com/console) | — |

> **Las reglas de Play cambian cada año** (nivel de API mínimo, verificación de desarrolladores, políticas). Las fechas de este tema son de finales de 2026; antes de publicar, revisa siempre la página oficial de **requisitos de nivel de API objetivo** y el **Centro de políticas**.

---

## 1. Antes de empezar

### 1.1 La cuenta de desarrollador

1. Entra en Play Console con una cuenta de Google y paga la **tarifa única de 25 USD**.
2. Elige tipo de cuenta:

| Tipo | Para | Requisitos |
|---|---|---|
| **Personal** | Tú como persona | Verificar identidad con documento |
| **Organización** | Una empresa | Número **D-U-N-S** de la empresa y verificación |

3. Verifica tu identidad y un número de teléfono.

> **Cuentas personales nuevas:** antes de poder publicar en **producción**, Google exige una **prueba cerrada con al menos 12 testers** que tengan la app instalada **14 días seguidos**. Planifícalo desde el principio: busca 12 personas (amigos, compañeros, clientes del restaurante) antes de terminar la app.

### 1.2 Requisitos técnicos actuales

| Requisito | Qué significa |
|---|---|
| **Nivel de API objetivo** | Las apps nuevas y las actualizaciones deben tener `targetSdk` reciente (Android 16, API 36, desde el 31 de agosto de 2026) |
| **Formato AAB** | Las apps nuevas se suben como **Android App Bundle**, no como APK |
| **Firma de apps de Play** | Obligatoria para apps nuevas |
| **Páginas de memoria de 16 KB** | Si tu app incluye código nativo (`.so`, a veces por librerías), debe funcionar con páginas de 16 KB |
| **Eliminar la cuenta** | Si tu app permite crear cuenta, debe permitir **borrarla** desde la app **y** desde una web |
| **Política de privacidad** | Una URL pública obligatoria para casi todas las apps |

> **Verificación de desarrolladores.** Google está obligando, por fases desde 2026, a que **toda** app instalada en móviles Android certificados (incluso fuera de Play) venga de un desarrollador verificado. Si publicas en Play y ya verificaste tu cuenta, cumples. Mira el estado en Play Console.

---

## 2. Versiones: `versionCode` y `versionName`

```kotlin
// app/build.gradle.kts
android {
    defaultConfig {
        applicationId = "com.example.tatisnelaexcercise"
        minSdk = 26
        targetSdk = 36
        versionCode = 1          // número entero que SIEMPRE sube
        versionName = "1.0.0"    // lo que ve el usuario
    }
}
```

| | `versionCode` | `versionName` |
|---|---|---|
| Lo ve | Solo Play | El usuario |
| Tipo | Entero | Texto libre |
| Regla | **Cada subida debe ser mayor** que la anterior | Ninguna (usa versionado semántico: `1.2.3`) |
| Ejemplo | 1, 2, 3… o `10203` para la 1.2.3 | `1.0.0`, `1.1.0`, `2.0.0` |

> **`applicationId` es para siempre.** Una vez publicada, no puedes cambiarlo: sería otra app. Y `com.example...` está **prohibido** en Play. Cámbialo antes de la primera subida, por ejemplo a `com.tatisnela.restaurante`.

---

## 3. Firmar la app

### 3.1 Dos claves, dos papeles

```
Tú ──[firma con CLAVE DE SUBIDA]──► AAB ──► Play
                                             │ comprueba que eres tú
                                             │ y vuelve a firmar con la
                                             ▼ CLAVE DE FIRMA DE APPS
                                      APKs ──► móviles de la gente
```

| Clave | Quién la guarda | Si la pierdes |
|---|---|---|
| **Clave de subida** (upload key) | Tú, en un archivo `.jks` | Pides a Google que la restablezca (se puede) |
| **Clave de firma de apps** (app signing key) | Google, en sus servidores | No puedes perderla: la tiene Google |

Gracias a la Firma de apps de Play, perder tu clave ya no es una catástrofe. Pero **guárdala bien** igual.

> Recuerda: la huella SHA-256 que va en `assetlinks.json` ([Deep links](42-deep-links.md), [passkeys](44-inicio-sesion.md)) y la SHA-1 de Google Sign-In ([Firebase](46-firebase.md)) deben incluir la de la **clave de firma de apps**. La ves en Play Console → **Prueba y lanzamiento → Configuración → Integridad de la app**.

### 3.2 Crear la clave de subida

En Android Studio: **Build → Generate Signed App Bundle or APK → Android App Bundle → Create new…**

O en la terminal:

```bash
keytool -genkeypair -v -keystore tatisnela-subida.jks \
    -alias subida -keyalg RSA -keysize 2048 -validity 10000
```

Te pide contraseñas y tus datos. **Guarda el `.jks` y las contraseñas** en un gestor de contraseñas y una copia fuera del ordenador.

### 3.3 Que Gradle firme solo (sin subir secretos a Git)

Crea `keystore.properties` en la **raíz** del proyecto (y añádelo a `.gitignore`):

```properties
storeFile=/Users/tu-usuario/claves/tatisnela-subida.jks
storePassword=********
keyAlias=subida
keyPassword=********
```

```kotlin
// app/build.gradle.kts
import java.util.Properties

val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    signingConfigs {
        create("release") {
            if (keystoreProps.isNotEmpty()) {
                storeFile = file(keystoreProps["storeFile"] as String)
                storePassword = keystoreProps["storePassword"] as String
                keyAlias = keystoreProps["keyAlias"] as String
                keyPassword = keystoreProps["keyPassword"] as String
            }
        }
    }
    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("release")
            // ... R8, sección 5
        }
    }
}
```

```gitignore
# .gitignore
keystore.properties
*.jks
*.keystore
```

> **Nunca subas el `.jks` ni las contraseñas a GitHub**, ni siquiera a un repositorio privado.

---

## 4. Android App Bundle (AAB)

Un **AAB** (`.aab`) no es instalable directamente: es un paquete con **todo** (todos los idiomas, todas las densidades de pantalla, todas las arquitecturas). Play genera a partir de él un APK **a medida** de cada móvil, que pesa bastante menos.

```bash
./gradlew bundleRelease
# Resultado: app/build/outputs/bundle/release/app-release.aab
```

O **Build → Generate Signed App Bundle or APK**.

> Para probar el AAB en tu móvil antes de subirlo, usa **bundletool** o, más fácil, súbelo al canal de **prueba interna** (sección 8).

---

## 5. Preparar la versión de lanzamiento

### 5.1 R8: reducir, ofuscar y optimizar

**R8** quita el código que no usas, acorta los nombres y optimiza. La app pesa menos y va más rápida.

```kotlin
buildTypes {
    release {
        isMinifyEnabled = true          // activa R8
        isShrinkResources = true        // quita recursos (imágenes, strings) sin usar
        proguardFiles(
            getDefaultProguardFile("proguard-android-optimize.txt"),
            "proguard-rules.pro"
        )
        signingConfig = signingConfigs.getByName("release")
    }
}
```

### 5.2 Cuando R8 rompe algo

R8 borra o renombra clases que cree que no se usan. Si usas **reflexión** (por ejemplo Gson, o modelos de Firestore con `toObject<T>()`), puede romperlas. Síntomas: en debug funciona y en release los campos llegan vacíos o la app se cae.

```proguard
# app/proguard-rules.pro

# Modelos que Firestore convierte con reflexión
-keep class com.tatisnela.restaurante.data.firestore.** { *; }

# Si usas Gson con Retrofit (con kotlinx.serialization no hace falta)
-keep class com.tatisnela.restaurante.data.remote.dto.** { *; }
```

> La mayoría de librerías modernas (Retrofit, Room, Hilt, kotlinx.serialization, Firebase) traen sus propias reglas. Solo añade las tuyas cuando algo falle, y **prueba siempre la versión release** antes de subirla:
>
> En Android Studio, **Build Variants → release** y ejecútala en el móvil.

### 5.3 El archivo de mapeo

Con R8, un error en Crashlytics o en Play dice `a.b.c.d()` en vez de `CocinaViewModel.avanzar()`. El archivo **`mapping.txt`** (`app/build/outputs/mapping/release/`) traduce los nombres:

- **Crashlytics** lo sube solo con su plugin ([Firebase](46-firebase.md)).
- **Play Console** lo recibe si lo subes junto al AAB (Play Console lo pide en cada versión; Android Studio lo incluye en el AAB automáticamente desde hace años).

### 5.4 Otras comprobaciones

| Revisa | Por qué |
|---|---|
| Sin `Log.d` con datos personales | En release también se ven en Logcat |
| `android:debuggable` no puesto a mano | Play rechaza apps depurables |
| URLs de producción, no de pruebas | Usa `buildConfigField` o variantes (`debug`/`release`) |
| Emuladores de Firebase solo en debug | `if (BuildConfig.DEBUG) useEmulator(...)` |
| `android:allowBackup` y reglas de copia | Decide qué datos se copian (no el token de sesión) |
| Icono adaptable | `mipmap-anydpi-v26/ic_launcher.xml` con primer plano y fondo (y monocromo para Android 13+) |
| **Baseline Profile** | Hace que la app arranque hasta un 30 % más rápido. Android Studio tiene una plantilla: **New Module → Baseline Profile Generator** |

---

## 6. La ficha de Play Store

En Play Console: **Crear app** → nombre, idioma, app o juego, gratis o de pago.

> **Gratis o de pago es casi definitivo:** una app gratis no puede pasar a ser de pago. (Al revés sí.)

### 6.1 Ficha principal

| Elemento | Límite | Consejo |
|---|---|---|
| **Nombre** | 30 caracteres | "TatisNela: pedidos y menú" |
| **Descripción breve** | 80 caracteres | Qué hace en una línea |
| **Descripción completa** | 4000 caracteres | Funciones con viñetas; palabras que la gente busca |
| **Icono** | 512 × 512 px, PNG de 32 bits, máximo 1 MB | El mismo que el de la app, sin textos |
| **Gráfico de funciones** | 1024 × 500 px | Aparece arriba en la ficha |
| **Capturas de móvil** | De 2 a 8, entre 320 y 3840 px | Las primeras 3 son las que más se ven |
| **Capturas de tablet** | Recomendado | Si hiciste [diseños adaptables](13-adaptables-fundamentos.md), lúcelo |
| **Vídeo** | URL de YouTube | Opcional |

> **Prohibido** en la ficha: "la mejor app", "nº 1", precios o promociones en el icono, emojis en exceso, nombres de otras marcas. Play las rechaza.

### 6.2 Fichas por idioma

Puedes traducir la ficha a otros idiomas y tener fichas **personalizadas** por país.

---

## 7. Contenido de la app (formularios obligatorios)

En **Política → Contenido de la app**. Hay que completarlos todos antes del primer lanzamiento.

| Formulario | Qué te pide |
|---|---|
| **Política de privacidad** | Una URL pública (puede ser una página de tu web o de Google Sites) |
| **Acceso a la app** | Si hay login, un usuario y contraseña de prueba para el revisor de Google |
| **Anuncios** | Si tu app muestra anuncios |
| **Clasificación de contenido** | Un cuestionario (IARC) que da la edad recomendada |
| **Público objetivo** | Edades. Si incluye menores de 13, aplican las normas de Familias |
| **Seguridad de los datos** | Qué datos recoges, para qué y si los compartes (sección 7.1) |
| **Eliminación de cuentas** | URL donde se puede pedir el borrado de la cuenta |
| **Apps gubernamentales, financieras, de salud** | Solo si aplica |
| **Permisos sensibles** | Si pides ubicación en segundo plano, SMS, todos los archivos, alarmas exactas… debes justificarlo (a veces con vídeo) |

### 7.1 Seguridad de los datos

Es lo que aparece en la ficha como "Seguridad de los datos". Debe ser **verdad**; Google lo revisa y puede retirar la app.

Para TatisNela, por ejemplo:

| Dato | ¿Se recoge? | ¿Se comparte? | Para qué | Viene de |
|---|---|---|---|---|
| Nombre, correo | Sí | No | Cuenta, funcionalidad | [Firebase Auth](46-firebase.md) |
| Ubicación aproximada y precisa | Sí | No | Funcionalidad (domicilios) | [Mapas](34-mapas-ubicacion.md) |
| Fotos | Sí (opcional) | No | Funcionalidad | [CameraX](32-camarax-fotos.md) |
| Historial de compras | Sí | No | Funcionalidad | Pedidos |
| Registros de fallos | Sí | No | Análisis | Crashlytics |
| Interacciones en la app | Sí | No | Análisis | Analytics |
| Identificadores del dispositivo | Sí | No | Análisis, mensajes | FCM, Analytics |

> **Cuidado con las librerías:** Firebase, mapas, anuncios… recogen datos aunque tú no lo hagas a mano. Google publica qué recoge cada SDK de Firebase; consúltalo al rellenar el formulario.

---

## 8. Canales de prueba y lanzamiento

### 8.1 Los canales

| Canal | Quién la ve | Revisión de Google | Uso |
|---|---|---|---|
| **Prueba interna** | Hasta 100 testers por correo | Casi inmediata | Probar el AAB tú y tu equipo en minutos |
| **Prueba cerrada** | Listas de correos o Google Groups | Sí | Beta privada. **Los 12 testers durante 14 días** de las cuentas personales nuevas |
| **Prueba abierta** | Cualquiera que se apunte desde la ficha | Sí | Beta pública |
| **Producción** | Todo el mundo | Sí | La versión real |

Los testers se apuntan con un **enlace de participación** que te da Play Console. Después instalan la app desde Play como cualquier otra.

### 8.2 Informe previo al lanzamiento

Al subir a un canal de prueba, Google instala tu app en **móviles reales** de su laboratorio, la recorre automáticamente y te informa de crashes, problemas de accesibilidad, rendimiento y seguridad. Míralo siempre en **Prueba y lanzamiento → Informe previo al lanzamiento**.

### 8.3 Lanzamiento por fases

En producción no la saques al 100 % de golpe:

```
Día 1:  5 %  → revisa crashes y ANR en Android vitals
Día 3: 20 %
Día 5: 50 %
Día 7: 100 %
```

Si algo va mal, pulsa **Detener lanzamiento**: los que no la tienen ya no la reciben. Arregla, sube un `versionCode` nuevo y vuelve a empezar.

> **No puedes "deshacer" una versión.** Quien ya actualizó se queda con ella hasta que publiques otra con un `versionCode` mayor. Por eso el lanzamiento por fases es tan importante.

### 8.4 ¿Cuánto tarda la revisión?

Normalmente horas o un par de días. Las primeras versiones de una cuenta nueva pueden tardar hasta **una semana**. Si te rechazan, Play Console explica el motivo y la política incumplida.

---

## 9. Después de publicar

### 9.1 Android vitals

En **Supervisar y mejorar → Android vitals** ves la salud de tu app en los móviles reales:

| Métrica | Umbral de "mal comportamiento" | Si lo superas |
|---|---|---|
| Tasa de **crashes** percibidos por el usuario | 1,09 % | Play muestra tu app menos y puede avisar en la ficha |
| Tasa de **ANR** percibidos por el usuario | 0,47 % | Igual |

Un **ANR** ("La app no responde") es cuando bloqueas el hilo principal más de 5 segundos: red, base de datos o archivos fuera de corrutinas ([Corrutinas](20-corrutinas.md)).

### 9.2 Reseñas

Responde a las reseñas desde Play Console. Una respuesta educada a una de 1 estrella suele convertirla en 4.

### 9.3 Pedir una reseña dentro de la app

La **In-App Review API** muestra la tarjeta de estrellas de Play **sin salir** de tu app.

```kotlin
implementation("com.google.android.play:review-ktx:2.0.2")
```

```kotlin
suspend fun pedirResena(activity: Activity) {
    val manager = ReviewManagerFactory.create(activity)
    val info = runCatching { manager.requestReview() }.getOrNull() ?: return
    manager.launchReview(activity, info)
}
```

Reglas:

- Pídela **después** de un buen momento (el tercer pedido entregado), nunca al abrir la app ni tras un error.
- **No** pongas un botón "Valóranos" que la lance: Google limita cuántas veces aparece (cuota) y puede no mostrarse. Para un botón, abre la ficha de Play con un [Intent](41-intents.md).
- No preguntes antes "¿Te gusta la app?" para pedirla solo a los contentos: va contra las políticas.
- Para probarla, sube la app a **prueba interna**; en debug no siempre aparece.

### 9.4 Avisar de actualizaciones dentro de la app

La **In-App Updates API** detecta que hay versión nueva en Play y la instala:

```kotlin
implementation("com.google.android.play:app-update-ktx:2.1.0")
```

| Tipo | Cómo se ve | Para |
|---|---|---|
| **Flexible** | Se descarga en segundo plano mientras usan la app; luego un snackbar "Reiniciar" | Mejoras normales |
| **Inmediata** | Pantalla completa que bloquea la app hasta actualizar | Errores graves o cambios de servidor incompatibles |

```kotlin
@Composable
fun ComprobarActualizacion() {
    val activity = LocalActivity.current ?: return
    val manager = remember { AppUpdateManagerFactory.create(activity) }
    val launcher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartIntentSenderForResult()
    ) { /* RESULT_OK, RESULT_CANCELED... */ }

    LaunchedEffect(Unit) {
        val info = runCatching { manager.requestAppUpdateInfo() }.getOrNull() ?: return@LaunchedEffect
        val hay = info.updateAvailability() == UpdateAvailability.UPDATE_AVAILABLE
        if (hay && info.isFlexibleUpdateAllowed) {
            manager.startUpdateFlowForResult(
                info, launcher, AppUpdateOptions.newBuilder(AppUpdateType.FLEXIBLE).build()
            )
        }
    }
}
```

Con el tipo flexible, escucha cuándo terminó la descarga (`InstallStateUpdatedListener` o el Flow `manager.requestUpdateFlow()` de `app-update-ktx`) y muestra "Actualización lista — Reiniciar", que llama a `manager.completeUpdate()`.

> Como con las reseñas, esto solo funciona con una app **instalada desde Play** (un canal de prueba vale). Para probarlo sin publicar, usa **Compartir app interno** (*Internal app sharing*) en Play Console.

### 9.5 Play Integrity

La **Play Integrity API** te dice si la petición viene de **tu app sin modificar**, instalada desde Play, en un **móvil auténtico**. Úsala en acciones delicadas (pagos, premios). La verificación final se hace en **tu servidor**. Es la base de [Firebase App Check](46-firebase.md).

### 9.6 Automatizar las subidas

Cuando publiques a menudo, puedes subir el AAB desde GitHub Actions con la **Google Play Developer API** (por ejemplo con el plugin **Gradle Play Publisher** o la acción `r0adkll/upload-google-play`). Necesitas una cuenta de servicio con permisos en Play Console.

---

## 10. Proyecto: checklist para publicar TatisNela

### Antes de compilar

- [ ] Cambiar `applicationId` de `com.example.tatisnelaexcercise` a `com.tatisnela.restaurante` (y actualizarlo en Firebase, Google Cloud y `assetlinks.json`).
- [ ] `targetSdk = 36`, `versionCode = 1`, `versionName = "1.0.0"`.
- [ ] Icono adaptable con capa monocroma.
- [ ] Quitar botones de prueba ("Crash de prueba") o dejarlos solo en debug.
- [ ] Emuladores de Firebase solo en debug.
- [ ] Opción de **eliminar cuenta** en Perfil (borra el usuario de Firebase Auth y sus datos de Firestore).
- [ ] Página web de **política de privacidad** y de **eliminación de cuenta**.

### Compilar

- [ ] Crear la clave de subida `tatisnela-subida.jks` y guardarla en dos sitios.
- [ ] `keystore.properties` fuera de Git.
- [ ] `isMinifyEnabled = true` e `isShrinkResources = true`.
- [ ] Probar la variante **release** en un móvil real: login, Firestore, mapas, cámara, NFC, notificaciones.
- [ ] `./gradlew testDebugUnitTest` en verde ([Pruebas](47-pruebas.md)).
- [ ] `./gradlew bundleRelease`.

### Play Console

- [ ] Crear la app, gratuita.
- [ ] Ficha: nombre, descripciones, icono 512, gráfico 1024 × 500, 4 capturas de móvil y 2 de tablet.
- [ ] Contenido de la app: privacidad, acceso (usuario de prueba para el revisor), anuncios (no), clasificación, público (adultos), seguridad de los datos (tabla 7.1), eliminación de cuenta.
- [ ] Subir el AAB a **prueba interna** y probarlo instalándolo desde Play.
- [ ] Copiar las huellas de **Integridad de la app** a `assetlinks.json` y a Firebase. Volver a probar App Links y Google Sign-In.
- [ ] Revisar el **informe previo al lanzamiento**.

### Prueba cerrada (cuenta personal nueva)

- [ ] Crear una lista con 12 o más testers.
- [ ] Publicar en **prueba cerrada** y mandar el enlace de participación.
- [ ] Esperar 14 días con los testers activos y recoger sus comentarios.
- [ ] Solicitar acceso a producción (responde unas preguntas sobre la prueba).

### Producción

- [ ] Publicar al **5 %**.
- [ ] Vigilar Android vitals y Crashlytics 2 o 3 días.
- [ ] Subir al 20 %, 50 %, 100 %.
- [ ] Añadir la In-App Review tras el tercer pedido entregado.
- [ ] Añadir In-App Updates flexibles.

### Cada actualización

- [ ] Subir `versionCode` (y `versionName`).
- [ ] Escribir las **notas de la versión** ("Novedades").
- [ ] Prueba interna → producción por fases.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Publicar en Play | Cuenta de desarrollador (25 USD) + verificación |
| Identificar cada versión | `versionCode` (sube siempre) + `versionName` |
| Firmar | Clave de subida tuya + Firma de apps de Play |
| No subir secretos | `keystore.properties` y `*.jks` en `.gitignore` |
| El archivo para Play | `./gradlew bundleRelease` → `.aab` |
| App más pequeña y rápida | R8: `isMinifyEnabled` + `isShrinkResources` |
| Entender errores ofuscados | `mapping.txt` (Crashlytics lo sube solo) |
| Probar con mi equipo | Canal de **prueba interna** |
| Acceso a producción (cuenta personal nueva) | Prueba cerrada, 12 testers, 14 días |
| Lanzar sin riesgo | Lanzamiento por fases (5 % → 100 %) |
| Huella para App Links o Google | Play Console → Integridad de la app |
| Ver la salud de la app | Android vitals (crashes < 1,09 %, ANR < 0,47 %) |
| Pedir valoración | `review-ktx` |
| Forzar o sugerir actualizar | `app-update-ktx` |

---

## Errores comunes

- **"Debes usar un nombre de paquete diferente: com.example está restringido"**: cambia `applicationId`.
- **"El código de versión X ya se ha usado"**: sube `versionCode`.
- **"Tu AAB está firmado con una clave distinta"**: firmaste con otra clave de subida. Usa la de siempre o pide restablecerla en Play Console.
- **En debug funciona y en Play falla Google Sign-In o los App Links**: falta la huella de la **clave de firma de apps** en Firebase y en `assetlinks.json`.
- **La versión release se cae o llegan campos vacíos**: R8 quitó clases usadas por reflexión. Añade reglas `-keep` y prueba release antes de subir.
- **No te deja publicar en producción**: cuenta personal nueva sin los 14 días de prueba cerrada con 12 testers.
- **Rechazo por permisos**: pides `ACCESS_BACKGROUND_LOCATION`, `SCHEDULE_EXACT_ALARM` o `MANAGE_EXTERNAL_STORAGE` sin justificarlo. Quítalos si no son imprescindibles ([Permisos](27-permisos.md)).
- **Rechazo por "acceso a la app"**: el revisor no pudo entrar. Dale un usuario de prueba que funcione.
- **La seguridad de los datos no coincide con lo que hace la app**: Google lo detecta (por ejemplo, Analytics no declarado). Revisa los SDK.
- **La reseña dentro de la app no aparece**: es normal en debug y cuando se agota la cuota. No es un error.
- **Perder la clave de subida y las contraseñas**: se puede restablecer, pero tardas días. Guárdala en dos sitios.

---

## Ejercicios

1. **Variantes.** Crea un `buildConfigField("String", "API_URL", ...)` distinto para `debug` y `release`, y úsalo en Retrofit.
2. **Release local.** Genera la versión release firmada, instálala y encuentra algo que R8 rompa. Arréglalo con una regla `-keep`.
3. **Ficha.** Escribe la descripción breve (80) y la completa (con viñetas) de TatisNela, y haz 4 capturas con un marco de móvil.
4. **Seguridad de los datos.** Revisa todos los temas que usaste y completa la tabla 7.1 con cada dato que recoge tu app.
5. **Reseña.** Pide la reseña cuando el usuario reciba su tercer pedido, guardando el contador en [DataStore](06-datastore.md).
6. **Actualización flexible.** Implementa el snackbar "Actualización lista — Reiniciar" y pruébalo con *Internal app sharing*.

---

## Fuentes

- [Play Console: primeros pasos](https://support.google.com/googleplay/android-developer/answer/6112435)
- [Requisitos de nivel de API objetivo para Google Play](https://developer.android.com/google/play/requirements/target-sdk)
- [Requisitos de prueba para cuentas personales nuevas](https://support.google.com/googleplay/android-developer/answer/14151465)
- [Verificación de desarrolladores de Android](https://developer.android.com/developer-verification)
- [Firmar tu app](https://developer.android.com/studio/publish/app-signing)
- [Android App Bundle](https://developer.android.com/guide/app-bundle)
- [Reducir, ofuscar y optimizar con R8](https://developer.android.com/build/shrink-code)
- [Preparar la app para el lanzamiento](https://developer.android.com/studio/publish/preparing)
- [Recursos gráficos de la ficha de Play Store](https://support.google.com/googleplay/android-developer/answer/9866151)
- [Sección de seguridad de los datos](https://support.google.com/googleplay/android-developer/answer/10787469)
- [Requisito de eliminación de cuentas](https://support.google.com/googleplay/android-developer/answer/13327111)
- [Canales de prueba](https://support.google.com/googleplay/android-developer/answer/9845334)
- [Lanzamientos por fases](https://support.google.com/googleplay/android-developer/answer/6346149)
- [Android vitals](https://developer.android.com/topic/performance/vitals)
- [In-App Review API](https://developer.android.com/guide/playcore/in-app-review)
- [In-App Updates API](https://developer.android.com/guide/playcore/in-app-updates)
- [Play Integrity API](https://developer.android.com/google/play/integrity)
- [Compatibilidad con páginas de 16 KB](https://developer.android.com/guide/practices/page-sizes)
- [Baseline Profiles](https://developer.android.com/topic/performance/baselineprofiles/overview)
