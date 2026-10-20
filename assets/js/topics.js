// Menú de la documentación.
// Para añadir un tema: crea el .md en docs/ y añade una línea aquí.
window.TOPICS = [
  {
    group: "Arquitectura",
    icon: "layers",
    pages: [
      { file: "01-estructura-mvvm", title: "Estructura de carpetas (MVVM)", desc: "Cómo repartir el código en data, domain y presentation." },
      { file: "02-viewmodel", title: "ViewModel", desc: "UiState, StateFlow, viewModelScope, stateIn y SavedStateHandle." },
      { file: "10-estado-en-compose", title: "Estado del ViewModel a la pantalla", desc: ".value vs .update y when (val s = state) para evitar el as." }
    ]
  },
  {
    group: "Red",
    icon: "globe",
    pages: [
      { file: "03-retrofit", title: "Retrofit", desc: "HTTP desde cero y Retrofit conectado al ViewModel." },
      { file: "12-retrofit-parametros", title: "Parámetros y URLs", desc: "@Path, @Query, @Body, @Header y JSON desde GitHub (raw)." }
    ]
  },
  {
    group: "Inyección de dependencias",
    icon: "plug",
    pages: [
      { file: "04-hilt", title: "Hilt + KSP + Coil", desc: "Gradle con version catalog, inyección de dependencias e imágenes." }
    ]
  },
  {
    group: "Datos locales",
    icon: "database",
    pages: [
      { file: "05-room", title: "Room", desc: "Tablas, DAO, relaciones, migraciones y MVVM." },
      { file: "06-datastore", title: "DataStore", desc: "Guardar preferencias y aplicar el tema a toda la app." }
    ]
  },
  {
    group: "Interfaz",
    icon: "palette",
    pages: [
      { file: "07-navegacion", title: "Navegación (Navigation 3)", desc: "Back stack, argumentos, ViewModel por pantalla y pestañas." },
      { file: "08-disenos-responsivos", title: "Diseños responsivos", desc: "Grids, clases de tamaño de ventana y lista-detalle." },
      { file: "09-componentes-material3", title: "Componentes de Material 3", desc: "Campos de texto, checkbox, radios, dropdown, botones y switch." },
      { file: "11-tema-y-colores", title: "Tema y colores", desc: "Paleta clara y oscura, colores on… y la barra de estado." }
    ]
  }
];
