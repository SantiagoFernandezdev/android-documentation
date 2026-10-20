# Retrofit: parámetros y URLs

## 1. Pasar parámetros

Se pasan con anotaciones en los argumentos de la función de la interfaz. Ejemplos con [PokeAPI](https://pokeapi.co/).

### `@Path`: una parte de la ruta

```kotlin
@GET("pokemon/{name}")
suspend fun getPokemon(@Path("name") name: String): PokemonDetail
// getPokemon("pikachu") → /pokemon/pikachu
```

El texto entre `{}` tiene que coincidir con el de `@Path("...")`.

### `@Query`: parámetros después del `?`

```kotlin
@GET("pokemon")
suspend fun getPokemons(
    @Query("limit") limit: Int,
    @Query("offset") offset: Int = 0
): ResponsePokemon
// getPokemons(20, 40) → /pokemon?limit=20&offset=40
```

Si un `@Query` es nullable (`Int?`) y le pasas `null`, Retrofit lo omite de la URL. Así se hacen los filtros opcionales.

### `@Body`: enviar un objeto (POST / PUT)

```kotlin
@POST("dogs")
suspend fun createDog(@Body dog: DogRequest): DogResponse
```

Retrofit convierte `dog` a JSON con el converter de kotlinx.serialization, así que la clase necesita `@Serializable`.

### `@Header`: una cabecera, como un token

```kotlin
@GET("perfil")
suspend fun getPerfil(@Header("Authorization") token: String): Perfil
// getPerfil("Bearer abc123")
```

Se pueden combinar: `@GET("users/{id}/dogs") suspend fun x(@Path("id") id: Int, @Query("page") page: Int)`.

## 2. Consumir un JSON que está en GitHub

Error típico:

```
Unexpected JSON token at offset 8: Expected start of the array '[', but had '<' instead
JSON input: <!DOCTYPE html> <html lang="...
```

Pasa con una URL como esta:

```kotlin
const val BASE_URL = "https://github.com/ArisGuimera/Android-Expert/blob/main/api/dog/"
```

`github.com/.../blob/...` es la **página web** que muestra el archivo, así que llega HTML (el `<` de `<!DOCTYPE html>`). Para el archivo "crudo" se usa `raw.githubusercontent.com` y se quita `/blob`:

```kotlin
const val BASE_URL = "https://raw.githubusercontent.com/ArisGuimera/Android-Expert/main/api/dog/"
```

**Truco:** en GitHub abre el archivo y pulsa **Raw**. La URL del navegador es la que va en Retrofit.

**Imágenes con rutas relativas:** si el JSON trae `"image": "images/luna.jpg"`, arma la URL completa para Coil con `BASE_URL + dog.image`.

**Ojo:** un archivo estático en GitHub ignora `@Path` y `@Query` y siempre devuelve lo mismo. Para practicar parámetros usa una API real como PokeAPI.
