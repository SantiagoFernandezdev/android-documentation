# Estructura de carpetas: MVVM + Clean Architecture

Usando tu ejemplo de Pokémon con Retrofit (PokeAPI).

```
com.example.tatisnelaexcercise/
├── core/                         ← cosas compartidas por TODA la app
│   ├── network/
│   │   └── RetrofitClient.kt     ← Retrofit.Builder, BASE_URL, Json { ignoreUnknownKeys }
│   ├── util/
│   │   └── Resultado.kt          ← sealed class Exito/Error reutilizable
│   └── ui/theme/
│       ├── Color.kt, Theme.kt, Type.kt
│
├── data/                         ← DE DÓNDE vienen los datos
│   ├── remote/
│   │   ├── PokemonApi.kt         ← interface con @GET("pokemon")
│   │   └── dto/
│   │       ├── ResponsePokemon.kt        ← @Serializable, igual que el JSON
│   │       └── ResponseResultPokemon.kt
│   ├── mapper/
│   │   └── PokemonMapper.kt      ← ResponseResultPokemon → Pokemon
│   └── repository/
│       └── PokemonRepositoryImpl.kt  ← llama a la API y devuelve List<Pokemon>
│
├── domain/                       ← QUÉ hace la app (Kotlin puro, sin Android ni Retrofit)
│   ├── model/
│   │   └── Pokemon.kt            ← data class Pokemon(val nombre: String, val id: Int)
│   ├── repository/
│   │   └── PokemonRepository.kt  ← interface: suspend fun getPokemons(): List<Pokemon>
│   └── usecase/
│       └── GetPokemonsUseCase.kt ← una acción concreta de la app
│
└── presentation/                 ← lo que VE el usuario
    └── pokemon/                  ← una carpeta por pantalla
        ├── PokemonScreen.kt      ← @Composable
        ├── PokemonViewModel.kt   ← StateFlow, viewModelScope.launch
        └── PokemonUiState.kt     ← sealed interface Cargando / Exito / Error
```

## Qué va en cada una

**core**: lo que no es de ninguna pantalla en concreto y lo usa todo el mundo. Tu `RetrofitClient` (la configuración, no los endpoints), el tema de Compose, extensiones y utilidades. Si dudas, pregúntate: "¿esto lo usarían dos features distintas?". Si sí, va en core.

**data**: todo lo que habla con el exterior (internet, base de datos Room, DataStore).
- `remote/`: la interface de Retrofit y los **DTO**, que son tus `ResponsePokemon` con `@Serializable` y `@SerialName`. Tienen la forma exacta del JSON, con sus nombres feos (`url`, `count`).
- `mapper/`: convierte el DTO en el modelo limpio de domain.
- `repository/`: la **implementación** del repositorio. Aquí va el `try/catch` y la decisión de si leer de internet o de caché.

**domain**: el corazón. No importa nada de Android, Retrofit ni Compose. Solo `data class` limpias, la **interface** del repositorio y los casos de uso. Si mañana cambias PokeAPI por otra API, esta carpeta no se toca.

**presentation**: pantallas Compose, ViewModels y los estados de UI. El ViewModel **no** llama a `RetrofitClient` directamente: llama al caso de uso (o al repositorio), y recibe `List<Pokemon>`, no DTOs.

## Cómo fluyen las llamadas

![Las tres capas con el ejemplo de pedidos: presentation usa domain, y data implementa su interface](../assets/img/mvvm-capas.svg)


```
PokemonScreen → PokemonViewModel → GetPokemonsUseCase → PokemonRepository (interface)
                                                              ↑ implementada por
                                          PokemonRepositoryImpl → PokemonApi → PokeAPI
```

La regla de oro: **las dependencias apuntan hacia domain**. `presentation` y `data` conocen a `domain`; `domain` no conoce a nadie.

## Ejemplo mínimo de cada pieza nueva

```kotlin
// domain/model/Pokemon.kt
data class Pokemon(val id: Int, val nombre: String)

// domain/repository/PokemonRepository.kt
interface PokemonRepository {
    suspend fun getPokemons(): List<Pokemon>
}

// domain/usecase/GetPokemonsUseCase.kt
class GetPokemonsUseCase(private val repo: PokemonRepository) {
    suspend operator fun invoke() = repo.getPokemons()
}

// data/mapper/PokemonMapper.kt
fun ResponseResultPokemon.toDomain() = Pokemon(
    id = info.trimEnd('/').substringAfterLast('/').toInt(), // ".../pokemon/25/" → 25
    nombre = name.replaceFirstChar { it.uppercase() }
)

// data/repository/PokemonRepositoryImpl.kt
class PokemonRepositoryImpl(private val api: PokemonApi) : PokemonRepository {
    override suspend fun getPokemons() = api.getPokemons().results.map { it.toDomain() }
}
```

## Consejo para empezar

En un proyecto pequeño como el tuyo, el **usecase** es opcional: si solo reenvía la llamada al repositorio, el ViewModel puede llamar al repositorio directamente. Lo que más te aporta desde ya es separar **DTO (data) de modelo (domain)** y sacar las llamadas a Retrofit del ViewModel a un repositorio.
