# Plegables: posturas, el pliegue y los modos de pantalla

> Un plegable es un teléfono que se abre como un libro (Pixel Fold, Galaxy Z Fold) o como una concha (Galaxy Z Flip). Al abrirlo, tu app pasa de ventana **compacta** a **mediana o expandida** sin cerrarse.
> Si ya usas [clases de tamaño de ventana](14-clases-tamano-ventana.md) y [diseños canónicos](15-disenos-canonicos.md), tu app ya funciona bien plegada y desplegada. Este tema es el extra: aprovechar el pliegue cuando el dispositivo está **medio abierto**.

---

## 1. Las posturas

| Postura | Cómo está | Pliegue | Idea para tu app |
|---|---|---|---|
| **Plano (flat)** | Totalmente abierto | No importa | Como una tablet pequeña |
| **Mesa (tabletop)** | Medio abierto, apoyado, pliegue **horizontal** | Arriba / abajo | Arriba la foto o el video; abajo los controles |
| **Libro (book)** | Medio abierto, pliegue **vertical** | Izquierda / derecha | Una página a cada lado: lista y detalle |
| **Cerrado** | Usas la pantalla de fuera | Sin pliegue | Teléfono normal (compacta) |

```
   MESA                          LIBRO
  ┌────────────┐               ┌──────┬──────┐
  │  Foto del  │               │ Lista│Detall│
  │   perro    │               │  de  │  del │
  ├────────────┤ ← pliegue     │perros│ perro│
  │ ♥  Adoptar │                └──────┴──────┘
  └────────────┘                     ↑ pliegue
```

---

## 2. `FoldingFeature`: lo que Android te cuenta del pliegue

Android describe cada pliegue o bisagra con un `FoldingFeature` (librería `androidx.window`).

| Propiedad | Valores | Qué significa |
|---|---|---|
| `state` | `FLAT`, `HALF_OPENED` | Abierto del todo o medio abierto |
| `orientation` | `HORIZONTAL`, `VERTICAL` | Dirección de la línea del pliegue |
| `isSeparating` | `true` / `false` | Si divide la pantalla en dos zonas lógicas |
| `occlusionType` | `NONE`, `FULL` | `FULL` = bisagra física que tapa contenido (dos pantallas) |
| `bounds` | `Rect` en píxeles | Dónde está exactamente el pliegue en tu ventana |

Con eso se definen las posturas:

```kotlin
fun esMesa(pliegue: FoldingFeature?): Boolean =
    pliegue?.state == FoldingFeature.State.HALF_OPENED &&
    pliegue.orientation == FoldingFeature.Orientation.HORIZONTAL

fun esLibro(pliegue: FoldingFeature?): Boolean =
    pliegue?.state == FoldingFeature.State.HALF_OPENED &&
    pliegue.orientation == FoldingFeature.Orientation.VERTICAL
```

Un teléfono normal **no** tiene `FoldingFeature`: la lista viene vacía y tus funciones devuelven `false`. Por eso el código funciona en todos los dispositivos.

---

## 3. Leer el pliegue en Compose

### Forma corta: `windowPosture`

Si ya tienes Material 3 Adaptive (tema 15), no necesitas nada más:

```kotlin
val postura = currentWindowAdaptiveInfoV2().windowPosture

if (postura.isTabletop) {
    // Medio abierto con el pliegue horizontal
}

postura.hingeList  // lista de bisagras: bounds, isFlat, isVertical, isSeparating...
```

### Forma completa: `collectFoldingFeaturesAsState`

Cuando quieres el `FoldingFeature` entero (para `esLibro`, `bounds`, etc.):

```kotlin
val pliegues by collectFoldingFeaturesAsState()   // State<List<FoldingFeature>>
val pliegue = pliegues.firstOrNull()
```

Ambas vienen de `androidx.compose.material3.adaptive:adaptive`, la misma dependencia del tema 15. Se actualizan **solas** cuando el usuario abre o cierra el dispositivo, y Compose vuelve a dibujar.

Si alguna vez lo necesitas fuera de Compose (por ejemplo, en una Activity con Views), está `WindowInfoTracker.getOrCreate(context).windowLayoutInfo(activity)`, que es un `Flow`. Dependencia: `androidx.window:window` (estable 1.5.1).

---

## 4. Ejemplo: modo mesa en el detalle del perro

Arriba la foto, abajo los botones. Si no está en mesa, la pantalla normal.

```kotlin
@Composable
fun DogDetailScreen(dog: Dog, onAdoptar: () -> Unit, onFavorito: () -> Unit) {
    val postura = currentWindowAdaptiveInfoV2().windowPosture

    if (postura.isTabletop) {
        Column(Modifier.fillMaxSize()) {
            // Mitad de arriba: la foto
            AsyncImage(
                model = dog.imageUrl,
                contentDescription = dog.name,
                contentScale = ContentScale.Crop,
                modifier = Modifier.weight(1f).fillMaxWidth(),
            )
            // Mitad de abajo: datos y botones
            DogControles(
                dog = dog,
                onAdoptar = onAdoptar,
                onFavorito = onFavorito,
                modifier = Modifier.weight(1f).fillMaxWidth(),
            )
        }
    } else {
        DogDetailNormal(dog, onAdoptar, onFavorito)
    }
}
```

- `weight(1f)` en las dos partes = mitad y mitad. En la mayoría de plegables el pliegue está en el centro, así que esto basta.
- `DogControles` y `DogDetailNormal` reciben todo por parámetros (sin ViewModel), igual que venimos haciendo. Así puedes reutilizarlos y verlos en Preview.

### Versión exacta: cortar justo en el pliegue

Si quieres que la foto termine exactamente en la bisagra, usa `bounds`:

```kotlin
@Composable
fun DogDetailMesa(dog: Dog) {
    val pliegues by collectFoldingFeaturesAsState()
    val pliegue = pliegues.firstOrNull()
    val densidad = LocalDensity.current

    if (pliegue != null && esMesa(pliegue)) {
        // bounds.top está en píxeles de la ventana → lo pasamos a dp
        val altoArriba = with(densidad) { pliegue.bounds.top.toDp() }
        val altoPliegue = with(densidad) { pliegue.bounds.height().toDp() }

        Column(Modifier.fillMaxSize()) {
            AsyncImage(
                model = dog.imageUrl,
                contentDescription = dog.name,
                modifier = Modifier.height(altoArriba).fillMaxWidth(),
            )
            Spacer(Modifier.height(altoPliegue))   // no dibujamos encima del pliegue
            DogControles(dog, modifier = Modifier.weight(1f))
        }
    }
}
```

Ojo: `bounds` está medido **desde la esquina de la ventana**, no de tu composable. Funciona si este `Column` ocupa toda la ventana. Si tienes una `TopAppBar` encima, réstale su altura o usa la versión con `weight`.

---

## 5. Ejemplo: modo libro

Medio abierto con el pliegue vertical: una mitad a cada lado. Encaja perfecto con la lista-detalle.

```kotlin
@Composable
fun DogLibro(
    perros: List<Dog>,
    elegido: Dog?,
    onDogClick: (Int) -> Unit,
) {
    val pliegues by collectFoldingFeaturesAsState()

    if (esLibro(pliegues.firstOrNull())) {
        Row(Modifier.fillMaxSize()) {
            DogList(perros, onDogClick, Modifier.weight(1f))
            VerticalDivider()
            DogDetailPanel(elegido, Modifier.weight(1f))
        }
    } else {
        DogList(perros, onDogClick, Modifier.fillMaxSize())
    }
}
```

Buena noticia: **`NavigableListDetailPaneScaffold` ya hace esto solo**. Cuando hay un pliegue vertical que separa la pantalla, coloca la lista a un lado y el detalle al otro, sin poner nada encima de la bisagra. Escríbelo a mano solo si no usas el scaffold.

---

## 6. Reglas de diseño

| Haz | No hagas |
|---|---|
| Poner texto, botones y caras lejos del pliegue | Poner un botón justo sobre la línea del pliegue |
| En mesa: contenido para **ver** arriba, controles para **tocar** abajo | Poner los controles arriba (el usuario tendría que estirarse) |
| En libro: dos zonas independientes (lista / detalle, texto / imagen) | Partir una foto o un texto por la mitad |
| Probar con el dispositivo cerrado, medio abierto y abierto | Suponer que la app siempre empieza en vertical |
| Mantener el estado al abrir y cerrar | Volver a la pantalla de inicio al desplegar |

---

## 7. Continuidad: que no se pierda nada al abrir o cerrar

Al abrir o cerrar un plegable, Android **recrea la Activity** (cambia el tamaño, a veces también la densidad de píxeles). Para que el usuario no pierda lo que estaba haciendo:

- Los datos van en el **ViewModel** (sobrevive a la recreación). Ver [ViewModel](02-viewmodel.md).
- Lo que escribe el usuario o lo pequeño de la UI va en `rememberSaveable`, no en `remember`.
- La sección elegida y el perro abierto también: `rememberSaveable` o `SavedStateHandle`.
- Los videos y la cámara: pausa en `onPause` / `onStop` y retoma después, no los reinicies.

### Pantalla de fuera con otra densidad

En algunos plegables la pantalla de fuera y la de dentro tienen **densidad distinta**. Si tu app mide en `dp` (como siempre hacemos en Compose), no pasa nada. Lo que se rompe es medir en píxeles a mano o cachear tamaños en `px`.

### ¿Evito la recreación con `configChanges`?

En apps 100 % Compose puedes poner en el manifest:

```xml
<activity
    android:name=".MainActivity"
    android:configChanges="orientation|screenSize|screenLayout|smallestScreenSize|density"
    ... />
```

Así la Activity no se destruye y Compose simplemente vuelve a dibujar con el nuevo tamaño (más rápido y sin parpadeo). **No es obligatorio**: con ViewModel y `rememberSaveable` tu app ya funciona. Si lo pones, nunca guardes tamaños en variables fuera de Compose, porque ya no se recalculan solos.

---

## 8. Modos de pantalla (pantalla trasera y dual)

Algunos plegables permiten usar la pantalla de **fuera** a la vez que la de dentro:

| Modo | Qué hace | Ejemplo |
|---|---|---|
| **Pantalla trasera (rear display)** | Tu app pasa a la pantalla de fuera para usar la cámara principal | Selfies con la cámara buena |
| **Pantalla dual (dual screen)** | Muestras algo en la pantalla de fuera mientras usas la de dentro | La persona fotografiada se ve en la vista previa |

Se usan con `WindowAreaController` de `androidx.window` (API todavía **experimental**). Es un tema avanzado y casi solo para apps de cámara; para DogApp no hace falta. Si algún día lo necesitas, la guía oficial está en las fuentes.

---

## 9. Otros formatos

- **Plegables "horizontales"** (como el Pixel Fold abierto): su posición natural es **apaisada**. No supongas que "abierto = vertical". En la cámara, usa las utilidades de CameraX para rotar bien la vista previa.
- **Tri-plegables** (se abren en tres partes, como el Galaxy Z TriFold): tienen **dos** pliegues, por eso `hingeList` y `collectFoldingFeaturesAsState()` devuelven **listas**. Desplegado del todo es una ventana expandida o grande: usa tus diseños de tablet.
- **Tipo concha** (Galaxy Z Flip): abierto es un teléfono alto normal; la pantallita de fuera es muy pequeña (a veces < 400 dp). Revisa que tu pantalla compacta no se rompa con tan poco espacio.

---

## 10. Probar sin tener un plegable

- **Emuladores** en Android Studio: *Pixel 9 Pro Fold*, *Pixel Fold*, *7.6" Fold-in with outer display*, *8" Fold-out*. En la barra del emulador hay controles para cambiar la postura (cerrado, medio abierto, abierto).
- **Emulador *Resizable***: cambia entre teléfono, plegable, tablet y escritorio con un botón.
- **Preview**: `@Preview(device = Devices.PIXEL_FOLD)` para ver el tamaño desplegado (la postura no se simula en Preview).

---

## Errores comunes

- **Usar solo `isTabletop` y olvidar el libro**: son dos posturas distintas.
- **Suponer que siempre hay un pliegue**: en un teléfono la lista está vacía. Usa `firstOrNull()` y `?.`.
- **Mezclar píxeles y dp** con `bounds`: pásalo a dp con `LocalDensity`.
- **Perder el estado al desplegar** por usar `remember` en vez de `rememberSaveable`.
- **Bloquear la orientación** (`screenOrientation="portrait"`): en Android 16 se ignora en pantallas de 600 dp o más. Ver [Fundamentos](13-adaptables-fundamentos.md).

---

## Ejercicios

1. En el emulador *Pixel 9 Pro Fold*, abre DogApp, elige un perro y despliega. ¿Sigues en el mismo perro? Si no, arregla el estado.
2. Haz el modo mesa del punto 4 en el detalle del perro.
3. Muestra en pantalla un texto de depuración con la postura actual: "Plano", "Mesa" o "Libro".
4. Comprueba que `NavigableListDetailPaneScaffold` respeta el pliegue en postura libro.

---

## Fuentes

- [Hacer que la app sea compatible con plegables](https://developer.android.com/develop/ui/compose/layouts/adaptive/foldables/make-your-app-fold-aware)
- [Más información sobre plegables](https://developer.android.com/develop/ui/compose/layouts/adaptive/foldables/learn-about-foldables)
- [Compatibilidad con modos de pantalla en plegables](https://developer.android.com/develop/ui/compose/layouts/adaptive/foldables/support-foldable-display-modes)
- [Postura de mesa con Compose (codelab)](https://developer.android.com/codelabs/android-window-manager-dual-screen-foldables)
- [Notas de versión de androidx.window](https://developer.android.com/jetpack/androidx/releases/window)
