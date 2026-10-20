# Documentación Android

Apuntes para aprender Android con **Kotlin** y **Jetpack Compose**, con ejemplos de apps reales (TatisNelaExcercise y DogApp). Cada tema termina con ejercicios.

## Temas

Haz clic en un tema para abrir su explicación completa.

<div class="grid cards" markdown>

-   :material-sitemap: **[Estructura de carpetas (MVVM)](01-estructura-mvvm.md)**

    ---

    Cómo repartir el código en data, domain y presentation.

-   :material-state-machine: **[ViewModel](02-viewmodel.md)**

    ---

    UiState, StateFlow, viewModelScope, stateIn y SavedStateHandle.

-   :material-swap-horizontal: **[Estado del ViewModel a la pantalla](10-estado-en-compose.md)**

    ---

    `.value` vs `.update`, y `when (val s = state)` para evitar el `as`.

-   :material-web: **[Retrofit](03-retrofit.md)**

    ---

    HTTP desde cero y Retrofit conectado al ViewModel.

-   :material-link-variant: **[Parámetros y URLs en Retrofit](12-retrofit-parametros.md)**

    ---

    `@Path`, `@Query`, `@Body`, `@Header` y JSON desde GitHub (raw).

-   :material-needle: **[Hilt + KSP + Coil](04-hilt.md)**

    ---

    Gradle con version catalog, inyección de dependencias e imágenes.

-   :material-database: **[Room](05-room.md)**

    ---

    Base de datos local: tablas, DAO, relaciones, migraciones y MVVM.

-   :material-cog: **[DataStore](06-datastore.md)**

    ---

    Guardar preferencias y aplicar el tema a toda la app.

-   :material-map-marker-path: **[Navegación (Navigation 3)](07-navegacion.md)**

    ---

    Back stack, argumentos, ViewModel por pantalla y pestañas.

-   :material-tablet-cellphone: **[Diseños responsivos](08-disenos-responsivos.md)**

    ---

    Grids, clases de tamaño de ventana y lista-detalle.

-   :material-form-select: **[Componentes de Material 3](09-componentes-material3.md)**

    ---

    Campos de texto, checkbox, radios, dropdown, botones y switch.

-   :material-palette: **[Tema y colores](11-tema-y-colores.md)**

    ---

    Paleta clara y oscura, colores `on…` y la barra de estado.

</div>

## Versiones usadas

| Librería | Versión |
|---|---|
| Room 3 | 3.0.3 |
| SQLite driver | 2.7.1 |
| Hilt / KSP / AndroidX Hilt | 2.60.1 / 2.3.12 / 1.4.0 |
| Coil | 3.6.3 |
| Retrofit | 3.0.0 |
| DataStore | 1.2.1 |
| Navigation 3 | 1.2.0 |
| Lifecycle | 2.11.0 |
| Material 3 Adaptive | 1.3.0 |
