# Hilt + KSP + Coil en TatisNelaExcercise

Versiones verificadas el 17 de octubre de 2026 en Maven Central y en las notas de versión de AndroidX:

| Librería | Versión |
|---|---|
| Dagger Hilt (`com.google.dagger`) | 2.60.1 |
| KSP (`com.google.devtools.ksp`) | 2.3.12 |
| AndroidX Hilt (`androidx.hilt`) | 1.4.0 |
| Coil 3 (`io.coil-kt.coil3`) | 3.6.3 |

Tu proyecto usa AGP 9.4.1 con Gradle 9.6, así que encaja bien: el plugin de Hilt exige AGP 9 desde la versión 2.59, y KSP 2.3.10 o superior ya soporta el Kotlin integrado de AGP 9.

## 1. `gradle/libs.versions.toml`

Añade estas líneas en cada sección (sin borrar lo que ya tienes):

```toml
[versions]
hilt = "2.60.1"
ksp = "2.3.12"
hiltAndroidx = "1.4.0"

[libraries]
hilt-android = { group = "com.google.dagger", name = "hilt-android", version.ref = "hilt" }
hilt-compiler = { group = "com.google.dagger", name = "hilt-compiler", version.ref = "hilt" }
androidx-hilt-lifecycle-viewmodel-compose = { group = "androidx.hilt", name = "hilt-lifecycle-viewmodel-compose", version.ref = "hiltAndroidx" }
# Solo si usas Navigation Compose clásico (NavHost). Con Navigation 3 no hace falta:
androidx-hilt-navigation-compose = { group = "androidx.hilt", name = "hilt-navigation-compose", version.ref = "hiltAndroidx" }

[plugins]
hilt = { id = "com.google.dagger.hilt.android", version.ref = "hilt" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
```

> Desde AndroidX Hilt 1.3, `hiltViewModel()` vive en `hilt-lifecycle-viewmodel-compose` (paquete `androidx.hilt.lifecycle.viewmodel.compose`). Como tú usas Navigation 3, esa es la que necesitas; `hilt-navigation-compose` es para el `NavHost` de Navigation 2.

## 2. `build.gradle.kts` (raíz del proyecto)

```kotlin
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.hilt) apply false
    alias(libs.plugins.ksp) apply false
}
```

## 3. `app/build.gradle.kts`

```kotlin
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.jetbrains.kotlin.serialization)
    alias(libs.plugins.ksp)
    alias(libs.plugins.hilt)
}

dependencies {
    // ... lo que ya tienes ...
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.androidx.hilt.lifecycle.viewmodel.compose)
}
```

No agregues `org.jetbrains.kotlin.android`: con AGP 9 Kotlin ya viene integrado.

Después: **Sync Project with Gradle Files**.

## 4. Lo mínimo para arrancar

### a) Clase `Application`

`app/src/main/java/com/example/tatisnelaexcercise/TatisApp.kt`

```kotlin
package com.example.tatisnelaexcercise

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp
class TatisApp : Application()
```

Y regístrala en `AndroidManifest.xml`, dentro de `<application>`:

```xml
<application
    android:name=".TatisApp"
    ... >
```

### b) `MainActivity`

```kotlin
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() { ... }
```

Con esto ya compila con Hilt. Lo siguiente es opcional pero es para lo que sirve.

## 5. Ejemplo con tu código: Retrofit inyectado en `PokemonViewModel`

### Módulo que reemplaza a `RetrofitClient`

`di/NetworkModule.kt`

```kotlin
package com.example.tatisnelaexcercise.di

import com.example.tatisnelaexcercise.http.PokemonApi
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {

    @Provides
    @Singleton
    fun provideJson(): Json = Json { ignoreUnknownKeys = true }

    @Provides
    @Singleton
    fun provideRetrofit(json: Json): Retrofit = Retrofit.Builder()
        .baseUrl("https://pokeapi.co/api/v2/")
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()

    @Provides
    @Singleton
    fun providePokemonApi(retrofit: Retrofit): PokemonApi =
        retrofit.create(PokemonApi::class.java)
}
```

### ViewModel

```kotlin
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject

@HiltViewModel
class PokemonViewModel @Inject constructor(
    private val pokemonApi: PokemonApi
) : ViewModel() {
    // igual que antes, pero usa pokemonApi.getPokemons()
    // en lugar de RetrofitClient.pokemonesApi.getPokemons()
}
```

### Pantalla

```kotlin
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel

@Composable
fun HttpScreen(pokemonVM: PokemonViewModel = hiltViewModel()) { ... }
```

Ojo: un ViewModel con `@HiltViewModel` debe pedirse con `hiltViewModel()`, no con `viewModel()`, o la app falla al crearlo.

## 6. Coil para imágenes

Coil 3.6.3 (verificada en Maven Central el 17/10/2026). En Coil 3 la red va en un módulo aparte; `coil-network-okhttp` usa OkHttp 4.12, la misma que ya trae Retrofit 3.

`libs.versions.toml`:

```toml
[versions]
coil = "3.6.3"

[libraries]
coil-compose = { group = "io.coil-kt.coil3", name = "coil-compose", version.ref = "coil" }
coil-network-okhttp = { group = "io.coil-kt.coil3", name = "coil-network-okhttp", version.ref = "coil" }
```

`app/build.gradle.kts`:

```kotlin
implementation(libs.coil.compose)
implementation(libs.coil.network.okhttp)
```

Uso en Compose (por ejemplo, el sprite de un Pokémon):

```kotlin
import coil3.compose.AsyncImage

AsyncImage(
    model = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png",
    contentDescription = "Pikachu",
    modifier = Modifier.size(96.dp)
)
```

Ojo: los imports son `coil3.*`, no `coil.*`. Sin `coil-network-okhttp` las URLs no cargan y no da error visible. El permiso `INTERNET` ya lo tienes en el manifest.

## Si algo falla

- **"Hilt Activity must be attached to an @HiltAndroidApp Application"**: falta `android:name=".TatisApp"` en el manifest.
- **"[Hilt] Expected @AndroidEntryPoint..."** o un ViewModel que no se crea: falta `@AndroidEntryPoint` en la Activity o estás usando `viewModel()` en vez de `hiltViewModel()`.
- **"Class 'kotlin.Unit' was compiled with an incompatible version of Kotlin. The actual metadata version is 2.4.0"**: lo provoca Coil 3.6.x, que trae `kotlin-stdlib` 2.4.10, y tu compilador de Kotlin es 2.2. Un compilador solo lee metadatos hasta una versión por encima de la suya (2.2 lee hasta 2.3). Solución: en `[versions]` pon `kotlin = "2.4.21"` y `kotlinSerialization = "2.4.21"`, y sincroniza. Alternativa: bajar a `coil = "3.4.0"`, que usa Kotlin 2.3.

## Fuentes

- Maven Central: `com.google.dagger:hilt-android` y `com.google.devtools.ksp` (metadatos consultados el 17/10/2026)
- [Notas de versión de AndroidX Hilt](https://developer.android.com/jetpack/androidx/releases/hilt)
- [Releases de Dagger](https://github.com/google/dagger/releases)
- [Releases de KSP](https://github.com/google/ksp/releases)
- Maven Central: `io.coil-kt.coil3:coil-compose`
