# Apps adaptables: fundamentos

> Primer tema del bloque de diseños adaptables. Explica **qué** es una app adaptable y **qué reglas** pone Android. Los siguientes temas te enseñan **cómo** hacerlo en Compose.
> Ejemplo de todo el bloque: tu **DogApp** (lista de perros y su detalle).

Basado en la documentación oficial de Android, revisada el 20 de octubre de 2026.

---

## 1. ¿Qué es una app adaptable?

Una app adaptable **cambia su diseño según el tamaño de la ventana** en la que está, no según el dispositivo.

| Responsivo | Adaptable |
|---|---|
| Ajustes pequeños: un texto que baja de línea, una cuadrícula con más columnas. | Cambiar **piezas enteras**: la barra de abajo pasa a ser un riel lateral; la lista y el detalle se ven juntos. |
| Lo viste en [Diseños responsivos](08-disenos-responsivos.md). | Lo ves en este bloque. |

Ejemplo con DogApp:

- **Teléfono**: ves la lista de perros. Tocas a "Luna" y se abre su detalle en otra pantalla.
- **Tablet en horizontal**: la lista a la izquierda y el detalle de Luna a la derecha, al mismo tiempo.
- **Tablet en pantalla dividida**: tu app tiene el ancho de un teléfono, así que vuelve a verse como en el teléfono.

> **La regla de oro:** no preguntes "¿es una tablet?". Pregunta **"¿cuánto espacio tiene mi ventana ahora?"**. Ese espacio cambia mientras la app está abierta: al girar, al dividir pantalla, al abrir un plegable o al cambiar el tamaño de una ventana en modo escritorio.

### Panel, no pantalla

En diseños adaptables se habla de **paneles** (*panes*). Una "pantalla" de tu app puede tener uno o varios paneles:

- Ventana compacta o mediana: **un** panel (la lista **o** el detalle).
- Ventana expandida: **varios** paneles (la lista **y** el detalle).

---

## 2. Android ya no te deja bloquear la orientación (Android 16)

Muchos tutoriales viejos hacen esto en el `AndroidManifest.xml`:

```xml
<activity
    android:name=".MainActivity"
    android:screenOrientation="portrait" />
```

**Desde Android 16 (API 36)**, si tu app tiene `targetSdk` 36 o más, en pantallas grandes (ancho mínimo de 600 dp: tablets, plegables abiertos, ventanas de escritorio) el sistema **ignora**:

| Atributo o API | Qué se ignora |
|---|---|
| `android:screenOrientation` | portrait, landscape y sus variantes |
| `android:resizeableActivity` | todo (la app siempre se puede redimensionar) |
| `android:minAspectRatio` / `maxAspectRatio` | todo |
| `setRequestedOrientation()` | las mismas orientaciones fijas |

Tus apps tienen `targetSdk = 37`, así que **esto ya te aplica**.

- En teléfonos (menos de 600 dp) sí se respeta el bloqueo.
- Los juegos (`android:appCategory="game"`) son una excepción.
- Existía una forma de "salirse" (`PROPERTY_COMPAT_ALLOW_RESTRICTED_RESIZABILITY`), pero **con `targetSdk` 37 ya no funciona**. Así que no la uses: adapta tu diseño.
- Google Play exige `targetSdk` 36 desde agosto de 2026.

**Qué hacer en tu manifest:** quita `screenOrientation`, `resizeableActivity="false"`, `minAspectRatio` y `maxAspectRatio`. Bloquear la orientación no evita que la ventana cambie de tamaño, y además la app sale con franjas negras (*letterboxing*) y Google Play la muestra menos en tablets.

---

## 3. Multiventana: tu app comparte la pantalla

Desde Android 12 (API 31), **todas** las apps funcionan en pantalla dividida en pantallas grandes. Hay tres modos:

- **Pantalla dividida**: dos apps lado a lado (o arriba y abajo).
- **Imagen en imagen (PiP)**: un video pequeño flotando.
- **Ventanas de escritorio**: ventanas que se mueven y cambian de tamaño, como en un computador.

Qué significa para ti:

1. **Tu ventana puede ser mucho más pequeña que la pantalla.** Una tablet de 1280 dp dividida a la mitad le da a tu app 640 dp. Por eso nunca uses el tamaño de la pantalla, sino el de la **ventana** (lo ves en [Clases de tamaño de ventana](14-clases-tamano-ventana.md)).
2. **Varias apps están "activas" a la vez.** Desde Android 10 todas las apps visibles están en estado `RESUMED`. Si haces una app de video, reproduce en `ON_START` y pausa en `ON_STOP`, no en `ON_PAUSE`.
3. **Puedes abrir algo al lado de tu app** (por ejemplo, la página de una raza en el navegador):

```kotlin
fun abrirAlLado(context: Context, url: String) {
    val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
        addFlags(Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT or Intent.FLAG_ACTIVITY_NEW_TASK)
    }
    context.startActivity(intent)
}
```

Es "mejor esfuerzo": si el sistema no puede dividir, lo abre normal.

### Tamaño mínimo de tu ventana (opcional)

En el manifest puedes pedir un tamaño mínimo para pantalla dividida y ventanas de escritorio:

```xml
<activity android:name=".MainActivity">
    <layout
        android:defaultWidth="600dp"
        android:defaultHeight="500dp"
        android:minWidth="300dp"
        android:minHeight="450dp" />
</activity>
```

`defaultWidth` y `defaultHeight` son el tamaño inicial en modo escritorio; `minWidth` y `minHeight`, el mínimo.

---

## 4. Continuidad: no pierdas nada al cambiar de tamaño

Cuando la ventana cambia (giras, divides pantalla, abres un plegable, cambias el tamaño de letra), Android **recrea la Activity** por defecto. Todo lo que guardaste en `remember` se pierde.

Lo que el usuario estaba viendo **debe seguir ahí**:

| Qué | Dónde guardarlo |
|---|---|
| Datos de la pantalla (la lista de perros, el estado de carga) | En el **ViewModel** (sobrevive a la recreación) |
| Selección o texto escrito en la UI | `rememberSaveable` |
| Posición del scroll | `rememberLazyListState()` ya la guarda sola |

```kotlin
// ❌ Se pierde al girar
var perroSeleccionado by remember { mutableStateOf<Int?>(null) }

// ✅ Sobrevive al giro y al cambio de tamaño
var perroSeleccionado by rememberSaveable { mutableStateOf<Int?>(null) }
```

Así lo pide Android en su guía de calidad: al girar, plegar o redimensionar, la app debe **conservar el scroll, el texto escrito, el teclado y la posición de un video**.

---

## 5. Más allá del dedo: teclado, mouse y lápiz

En tablets y modo escritorio la gente usa teclado y mouse. Compose (1.7+) ya trae, sin que hagas nada:

- Navegar con **Tab** y las flechas del teclado.
- Hacer clic, seleccionar y hacer scroll con mouse o trackpad.
- Escribir con lápiz óptico en cualquier `TextField` de Material 3.

Tú solo tienes que no romperlo (por ejemplo, no usar `pointerInput` para todo cuando un `Button` o `clickable` ya sirve).

---

## 6. Qué hacer y qué no (resumen oficial)

| ✅ Haz | ❌ No hagas |
|---|---|
| Usa Compose y la librería **Material 3 Adaptive** | Calcular el tamaño con `Display.getSize()` o `getMetrics()` (están deprecados) |
| Decide el diseño con **clases de tamaño de ventana** | Preguntar "¿es tablet?" o mirar el modelo del teléfono |
| Usa `currentWindowAdaptiveInfoV2()` | Usar `currentWindowAdaptiveInfo()` (deprecada) |
| Cambia la barra inferior por un **riel lateral** en ventanas medianas y grandes | Estirar botones y campos de texto a todo el ancho en una tablet |
| Usa **paneles** (lista y detalle) cuando hay espacio | Asumir que `fillMaxWidth()` sirve para todos los tamaños |
| Deja la app redimensionable | Poner `resizeableActivity="false"` |
| Quita `screenOrientation` del manifest | Bloquear la orientación o la relación de aspecto |
| Guarda el estado en ViewModel o `rememberSaveable` | Guardar en `remember` lo que el usuario no quiere perder |

---

## 7. Las piezas que vas a usar

Todas vienen de **Material 3 Adaptive** y las verás en los siguientes temas:

| Pieza | Qué hace | Tema |
|---|---|---|
| `currentWindowAdaptiveInfoV2()` | Te dice el tamaño de la ventana y la postura del plegable | [Clases de tamaño de ventana](14-clases-tamano-ventana.md) |
| `NavigationSuiteScaffold` | Barra abajo en teléfono, riel lateral en tablet, solo | [Navegación adaptable](16-navegacion-adaptable.md) |
| `NavigableListDetailPaneScaffold` | Lista y detalle: juntos o por separado según el espacio | [Diseños canónicos](15-disenos-canonicos.md) |
| `NavigableSupportingPaneScaffold` | Contenido principal + panel de apoyo | [Diseños canónicos](15-disenos-canonicos.md) |
| `collectFoldingFeaturesAsState()` | Detecta el pliegue de un plegable | [Plegables](17-plegables.md) |

---

## Ejercicios

1. Abre el `AndroidManifest.xml` de DogApp y de TatisNelaExcercise. ¿Tienen `screenOrientation` o `resizeableActivity`? Si sí, quítalos.
2. En DogApp, ¿dónde guardas la lista de perros? ¿Y el perro seleccionado? Gira el teléfono con un perro abierto: ¿se mantiene? Si no, usa la tabla del punto 4.
3. Abre DogApp en pantalla dividida con otra app. ¿Se corta algo? Anótalo: lo arreglas en los siguientes temas.

---

## Fuentes

- [Comenzar con apps adaptables](https://developer.android.com/develop/ui/compose/layouts/adaptive/get-started-with-adaptive-apps)
- [Orientación, relación de aspecto y redimensionamiento](https://developer.android.com/develop/ui/compose/layouts/adaptive/app-orientation-aspect-ratio-resizability)
- [Admitir el modo multiventana](https://developer.android.com/develop/ui/compose/layouts/adaptive/support-multi-window-mode)
- [Qué hacer y qué no en diseños adaptables](https://developer.android.com/develop/ui/compose/layouts/adaptive/adaptive-dos-and-donts)
