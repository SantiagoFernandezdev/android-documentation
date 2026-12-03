# Otros dispositivos y calidad: escritorio, monitores, cámara y pruebas

> Tu app no solo corre en teléfonos: tablets en modo escritorio, Chromebooks, monitores conectados por cable, coches y gafas. Este tema reúne lo que falta para que DogApp se porte bien en todos y cómo comprobarlo.
> Antes: [Fundamentos](13-adaptables-fundamentos.md) y [Clases de tamaño de ventana](14-clases-tamano-ventana.md).

---

## 1. Que la app aparezca en Play para tablets y Chromebooks

Google Play **esconde** tu app en los dispositivos que no tienen algo que el manifest pide como obligatorio. El caso típico: pides la cámara o el teléfono y una tablet sin SIM no puede instalarla.

### En el manifest: marca lo opcional

```xml
<manifest ...>
    <!-- Usamos la cámara para la foto del perro, pero la app funciona sin ella -->
    <uses-feature android:name="android.hardware.camera" android:required="false" />
    <uses-feature android:name="android.hardware.camera.autofocus" android:required="false" />
    <!-- Ni GPS ni llamadas son imprescindibles -->
    <uses-feature android:name="android.hardware.location.gps" android:required="false" />
    <uses-feature android:name="android.hardware.telephony" android:required="false" />

    <uses-permission android:name="android.permission.CAMERA" />
</manifest>
```

Ojo: algunos permisos **implican** una función obligatoria aunque no escribas `<uses-feature>`. `CAMERA` implica cámara obligatoria, por eso hay que declararla con `required="false"`.

### En el código: pregunta antes de usarla

```kotlin
@Composable
fun BotonFoto(onTomarFoto: () -> Unit) {
    val context = LocalContext.current
    val tieneCamara = remember {
        context.packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY)
    }

    if (tieneCamara) {
        Button(onClick = onTomarFoto) { Text("Tomar foto") }
    } else {
        OutlinedButton(onClick = { /* abrir galería */ }) { Text("Elegir de la galería") }
    }
}
```

`FEATURE_CAMERA_ANY` es `true` si hay **cualquier** cámara (frontal, trasera o externa por USB). Así una tablet con solo cámara frontal también puede.

---

## 2. Ventanas de escritorio (desktop windowing)

En tablets con Android 16 (y Chromebooks), el usuario puede activar el **modo escritorio**: las apps se abren en ventanas que se mueven y redimensionan como en un ordenador.

```
┌──────────────────────────────────────────────────┐
│  ┌───────────────────────┐                        │
│  │ DogApp       _  □  ✕ │ ← barra de título       │
│  ├───────────────────────┤   (caption bar)        │
│  │                       │                        │
│  │   Lista de perros     │   ┌──────────────┐     │
│  │                       │   │ Otra app     │     │
│  └───────────────────────┘   └──────────────┘     │
│  [🐾] [🌐] [📁]  ← barra de tareas                │
└──────────────────────────────────────────────────┘
```

Qué cambia para ti:

- **La ventana puede tener cualquier tamaño** y cambiarlo en cualquier momento. Si usas clases de tamaño (tema 14), ya está resuelto.
- **Nunca uses el tamaño de la pantalla**, siempre el de la ventana. `currentWindowAdaptiveInfoV2()` ya mide la ventana.
- **Barra de título del sistema**: queda arriba de tu app. Si usas edge-to-edge (tema 11), respeta los insets:

```kotlin
Scaffold(
    // Scaffold ya aplica safeDrawing, que incluye la barra de título.
    contentWindowInsets = WindowInsets.safeDrawing,
) { padding ->
    DogList(Modifier.padding(padding))
}
```

Si dibujas tu propia barra arriba, añade `Modifier.windowInsetsPadding(WindowInsets.captionBar)` para no quedar debajo de los botones de cerrar y minimizar.

### Varias ventanas de la misma app

En escritorio, el usuario puede querer **dos ventanas** de DogApp (por ejemplo, comparar dos perros). Hay que permitirlo:

```xml
<activity
    android:name=".MainActivity"
    android:launchMode="standard" ... >
    <!-- Muestra la opción "Nueva ventana" en el menú del sistema -->
    <property
        android:name="android.window.PROPERTY_SUPPORTS_MULTI_INSTANCE_SYSTEM_UI"
        android:value="true" />
</activity>
```

Y para abrir una ventana nueva tú mismo:

```kotlin
fun abrirEnNuevaVentana(context: Context, dogId: Int) {
    val intent = Intent(context, MainActivity::class.java).apply {
        putExtra("dogId", dogId)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_MULTIPLE_TASK)
    }
    context.startActivity(intent)
}
```

Cada ventana tiene **su propio** ViewModel y estado. Lo compartido (favoritos) debe vivir en Room o DataStore, para que las dos lo vean igual.

---

## 3. Arrastrar y soltar

Con ventanas una al lado de otra, el usuario espera poder **arrastrar** una foto de tu app a otra (o al revés).

### Arrastrar desde DogApp (origen)

```kotlin
@Composable
fun DogFotoArrastrable(dog: Dog) {
    AsyncImage(
        model = dog.imageUrl,
        contentDescription = dog.name,
        modifier = Modifier
            .size(160.dp)
            .dragAndDropSource { _ ->
                DragAndDropTransferData(
                    clipData = ClipData.newPlainText("perro", dog.imageUrl),
                    // GLOBAL = se puede soltar en otras apps, no solo en la tuya
                    flags = View.DRAG_FLAG_GLOBAL,
                )
            },
    )
}
```

### Soltar en DogApp (destino)

```kotlin
@Composable
fun ZonaSoltarFoto(onUrlRecibida: (String) -> Unit) {
    val destino = remember {
        object : DragAndDropTarget {
            override fun onDrop(event: DragAndDropEvent): Boolean {
                val clip = event.toAndroidDragEvent().clipData ?: return false
                val texto = clip.getItemAt(0).text?.toString() ?: return false
                onUrlRecibida(texto)
                return true   // true = lo aceptamos
            }
        }
    }

    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(120.dp)
            .border(2.dp, MaterialTheme.colorScheme.primary, RoundedCornerShape(12.dp))
            .dragAndDropTarget(
                // Solo aceptamos texto (la URL)
                shouldStartDragAndDrop = { event ->
                    event.mimeTypes().contains(ClipDescription.MIMETYPE_TEXT_PLAIN)
                },
                target = destino,
            ),
        contentAlignment = Alignment.Center,
    ) {
        Text("Suelta aquí la foto de un perro")
    }
}
```

- `dragAndDropSource` y `dragAndDropTarget` son de `androidx.compose.foundation` (ya los tienes).
- Si recibes **archivos o imágenes** de otra app (no texto), tienes que pedir permiso con `activity.requestDragAndDropPermissions(event.toAndroidDragEvent())` antes de leerlos.
- La firma de `dragAndDropSource` cambió entre versiones de Compose. Si Android Studio te marca error, revisa la sugerencia del IDE: la idea (devolver un `DragAndDropTransferData`) es la misma.

---

## 4. Teclado, ratón y lápiz

En escritorio, tablet con funda o Chromebook, mucha gente **no toca la pantalla**.

| Entrada | Qué revisar | Cómo en Compose |
|---|---|---|
| **Teclado: Tab** | Que se pueda recorrer todo con Tab y Enter | Los componentes de Material ya son enfocables |
| **Atajos** | Ctrl+F busca, Ctrl+R recarga, Esc vuelve | `Modifier.onPreviewKeyEvent { }` |
| **Ratón: pasar por encima** | Que se note qué es clicable | `Modifier.hoverable()` o los estados de Material |
| **Ratón: clic derecho** | Menú contextual (Favorito, Compartir) | `Modifier.pointerInput` + `DropdownMenu` |
| **Rueda del ratón** | Que el scroll funcione | `LazyColumn` ya lo hace |
| **Lápiz** | Escribir en campos de texto | Funciona solo en `TextField` (escritura a mano) |

### Ejemplo: Ctrl+F para buscar

```kotlin
val focoBuscar = remember { FocusRequester() }

Column(
    Modifier.onPreviewKeyEvent { evento ->
        if (evento.type == KeyEventType.KeyDown && evento.isCtrlPressed && evento.key == Key.F) {
            focoBuscar.requestFocus()
            true   // ya lo manejamos
        } else false
    }
) {
    OutlinedTextField(
        value = consulta,
        onValueChange = onConsulta,
        label = { Text("Buscar raza") },
        modifier = Modifier.focusRequester(focoBuscar),
    )
    DogList(perros)
}
```

Los atajos que añadas aparecen en la ayuda del sistema (Meta + /) si los publicas con `onProvideKeyboardShortcuts` en la Activity. Es opcional.

---

## 5. Monitores conectados

Con Android 16, algunos teléfonos y tablets se pueden conectar a un **monitor externo** por USB-C y mover las apps de una pantalla a otra.

- Al moverse a otra pantalla, cambian el **tamaño** y muchas veces la **densidad**. Para tu app es igual que girar o desplegar: se aplica lo del tema 17 (estado en ViewModel y `rememberSaveable`).
- **No guardes** el objeto `Display` ni tamaños en `px` en variables globales: se quedan con los datos de la primera pantalla.
- Todo lo de escritorio (punto 2), ratón y teclado (punto 4) aplica también aquí.

---

## 6. Cámara en pantallas grandes

Lo que más falla en tablets y plegables:

- **Vista previa girada o estirada**: pasa al suponer que el sensor y la pantalla tienen la misma orientación. Usa **CameraX** (`PreviewView` o `CameraXViewfinder` en Compose) y se ajusta solo.
- **Suponer modo vertical**: en tablets y en plegables horizontales lo natural es apaisado.
- **Bloquear la orientación**: en Android 16 se ignora en pantallas ≥ 600 dp, así que tu código tiene que soportar los dos.
- **Pedir cámara obligatoria**: ver punto 1.

Android 16 tiene un "modo de compatibilidad de cámara" que recorta la vista previa de apps viejas para que no se vea mal. Si la tuya se ve con bordes negros en una tablet, es señal de que hay que pasarla a CameraX.

---

## 7. Niveles de calidad de Android

Google define tres niveles para apps en pantallas grandes. Cada uno incluye al anterior.

| Nivel | Nombre | Qué significa | Para DogApp |
|---|---|---|---|
| **3** | Lista para adaptarse (*adaptive ready*) | Funciona en pantalla completa, no pierde el estado, se puede usar con teclado y ratón | Lo mínimo: tema 13 y 14 |
| **2** | Optimizada (*adaptive optimized*) | Diseños pensados para cada tamaño, navegación adaptable, atajos de teclado, arrastrar y soltar | Temas 15, 16 y puntos 3–4 de aquí |
| **1** | Diferenciada (*adaptive differentiated*) | Saca partido al dispositivo: posturas de plegable, lápiz, varias ventanas | Tema 17 y punto 2 de aquí |

### Lista corta para el nivel 3

- ☐ Ocupa toda la ventana, sin barras negras a los lados.
- ☐ Gira, se divide en pantalla, se pliega y despliega **sin perder** lo que estabas haciendo.
- ☐ Ningún texto ni botón queda cortado o encima del pliegue.
- ☐ Se puede usar entera con teclado (Tab y Enter) y con ratón.
- ☐ La cámara y los videos se ven bien en vertical y apaisado.
- ☐ Teclado en pantalla no tapa el campo donde escribes (`imePadding`).

Play premia a las apps que cumplen estos niveles y avisa a los usuarios de tablet cuando una app **no** está optimizada.

---

## 8. Cómo probar

### Emuladores (Device Manager de Android Studio)

| Emulador | Para probar |
|---|---|
| *Medium Phone* | Ventana compacta |
| *Pixel 9 Pro Fold* | Plegado / desplegado, posturas |
| *Pixel Tablet* | Ventana expandida, apaisado |
| *Resizable (Experimental)* | Cambia entre teléfono, plegable, tablet y escritorio con un botón |
| *Medium Desktop* | Ventanas de escritorio, ratón y teclado |

### En Preview

```kotlin
@PreviewScreenSizes          // teléfono, plegable, tablet y escritorio de una vez
@PreviewFontScale            // letra pequeña, normal y grande
@PreviewLightDark            // claro y oscuro
@Composable
fun DogListPreview() {
    DogAppTheme { DogList(perros = perrosDeEjemplo, onDogClick = {}) }
}
```

### En tests automáticos

```kotlin
@Test
fun enTabletSeVenDosPaneles() {
    composeTestRule.setContent {
        DeviceConfigurationOverride(
            DeviceConfigurationOverride.ForcedSize(DpSize(1280.dp, 800.dp))
        ) {
            DogListDetail(perros = perrosDeEjemplo)
        }
    }
    composeTestRule.onNodeWithText("Elige un perro").assertIsDisplayed()
}
```

`DeviceConfigurationOverride` (de `ui-test`) finge un tamaño sin necesitar otro emulador. También tiene `FontScale`, `DarkMode` y `LayoutDirection`.

### A mano, en cualquier dispositivo

- **Pantalla dividida**: abre DogApp y otra app lado a lado; mueve la barra del medio.
- **Opciones de desarrollador → "Forzar que todas las actividades sean redimensionables"**: para ver cómo queda en ventanas raras.
- **Teclado físico**: en el emulador se usa el del ordenador; prueba Tab, Enter y tus atajos.

---

## Errores comunes

- **Pedir la cámara como obligatoria** (o solo con el permiso): la app desaparece de Play en algunas tablets.
- **Medir la pantalla en vez de la ventana**: en escritorio y pantalla dividida da tamaños falsos.
- **Dibujar debajo de la barra de título** en modo escritorio por no aplicar los insets.
- **Compartir estado entre ventanas en memoria** (un `object` global): cada ventana debe leer de Room o DataStore.
- **Olvidar `DRAG_FLAG_GLOBAL`**: el arrastre solo funciona dentro de tu propia app.
- **Probar solo en tu teléfono**: usa al menos el emulador *Resizable*.

---

## Ejercicios

1. Revisa el manifest de DogApp: ¿pides algo como obligatorio que no lo es? Márcalo con `required="false"`.
2. Añade Ctrl+F para enfocar el buscador de razas.
3. Haz que la foto de un perro se pueda arrastrar a otra app (por ejemplo, a Keep o Gmail en el emulador de tablet).
4. Escribe un test con `DeviceConfigurationOverride.ForcedSize` que compruebe que en 1280 × 800 dp se ven lista y detalle a la vez.
5. Pasa la lista corta del nivel 3 con el emulador *Resizable* y anota qué falla.

---

## Fuentes

- [Disponibilidad de la app en pantallas grandes](https://developer.android.com/develop/ui/compose/layouts/adaptive/app-availability)
- [Ventanas de escritorio](https://developer.android.com/develop/ui/compose/layouts/adaptive/support-desktop-windowing)
- [Compatibilidad con pantallas conectadas](https://developer.android.com/develop/ui/compose/layouts/adaptive/support-connected-displays)
- [Arrastrar y soltar en Compose](https://developer.android.com/develop/ui/compose/touch-input/user-interactions/drag-and-drop)
- [Compatibilidad de entrada en pantallas grandes](https://developer.android.com/develop/ui/compose/layouts/adaptive/support-input-on-large-screens)
- [Cámara en pantallas grandes](https://developer.android.com/develop/ui/compose/layouts/adaptive/camera-on-large-screens)
- [Lineamientos de calidad de apps adaptables](https://developer.android.com/docs/quality-guidelines/adaptive-app-quality)
- [Probar en pantallas grandes](https://developer.android.com/develop/ui/compose/layouts/adaptive/test-adaptive-apps)
