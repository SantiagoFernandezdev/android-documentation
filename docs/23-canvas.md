# Canvas: dibujar y crear imágenes

> `Canvas` es un **lienzo en blanco** dentro de Compose: tú dices dónde va cada línea, círculo, texto o imagen.
> Sirve para gráficas, relojes, firmas, juegos sencillos, avatares generados y cualquier cosa que no exista como componente.
> Al final montamos una **pizarra con MVVM** (dibujar con el dedo, colores, goma, deshacer) y la **convertimos en imagen PNG**.

---

## 1. La idea: un lienzo con coordenadas

```kotlin
Canvas(modifier = Modifier.size(200.dp)) {
    // Aquí dentro estás en un DrawScope: puedes llamar a drawCircle, drawLine...
    drawCircle(color = Color(0xFF3DDC84))
}
```

`Canvas` **no tiene tamaño propio**: siempre necesita uno en el `modifier` (`size`, `fillMaxSize`, `height`...). Sin él mide 0 y no ves nada.

Dentro del bloque tienes un **`DrawScope`**. Las coordenadas funcionan así:

```
(0,0) ───────────────────► x (crece hacia la derecha)
  │
  │        center = (size.width / 2, size.height / 2)
  │              ●
  │
  ▼                                   (size.width, size.height)
  y (crece hacia ABAJO)
```

| En el `DrawScope` | Qué es |
|---|---|
| `size` | Ancho y alto del lienzo, **en píxeles** (`size.width`, `size.height`) |
| `center` | El centro del lienzo (`Offset`) |
| `size.minDimension` | El lado más corto. Útil para círculos que siempre caben |
| `Offset(x, y)` | Un punto |
| `16.dp.toPx()` | Pasar dp a píxeles (el `DrawScope` conoce la densidad) |

Todo dentro del `Canvas` está en **píxeles**, no en dp. Por eso verás `.dp.toPx()` todo el rato: así el dibujo se ve igual en un móvil pequeño y en una tablet.

---

## 2. Formas básicas

```kotlin
@Composable
fun FormasBasicas() {
    Canvas(
        modifier = Modifier
            .fillMaxWidth()
            .height(300.dp)
    ) {
        val margen = 16.dp.toPx()

        // Línea: de un punto a otro
        drawLine(
            color = Color.Gray,
            start = Offset(margen, margen),
            end = Offset(size.width - margen, margen),
            strokeWidth = 4.dp.toPx(),
            cap = StrokeCap.Round                 // extremos redondeados
        )

        // Rectángulo relleno
        drawRect(
            color = Color(0xFF2196F3),
            topLeft = Offset(margen, 40.dp.toPx()),
            size = Size(100.dp.toPx(), 60.dp.toPx())
        )

        // Rectángulo con esquinas redondeadas, solo el borde
        drawRoundRect(
            color = Color(0xFFE91E63),
            topLeft = Offset(140.dp.toPx(), 40.dp.toPx()),
            size = Size(100.dp.toPx(), 60.dp.toPx()),
            cornerRadius = CornerRadius(12.dp.toPx()),
            style = Stroke(width = 3.dp.toPx())   // Stroke = solo el contorno
        )

        // Círculo: centro + radio
        drawCircle(
            color = Color(0xFF3DDC84),
            radius = 40.dp.toPx(),
            center = Offset(70.dp.toPx(), 170.dp.toPx())
        )

        // Óvalo: se dibuja dentro de un rectángulo
        drawOval(
            color = Color(0xFFFF9800),
            topLeft = Offset(140.dp.toPx(), 140.dp.toPx()),
            size = Size(120.dp.toPx(), 60.dp.toPx())
        )

        // Puntos sueltos
        drawPoints(
            points = listOf(Offset(margen, 260.dp.toPx()), Offset(60.dp.toPx(), 250.dp.toPx()), Offset(100.dp.toPx(), 270.dp.toPx())),
            pointMode = PointMode.Polygon,        // Points = sueltos, Lines = de dos en dos, Polygon = unidos
            color = Color.Black,
            strokeWidth = 3.dp.toPx()
        )
    }
}
```

### Relleno o contorno: `style`

| `style =` | Resultado |
|---|---|
| `Fill` (por defecto) | La forma rellena |
| `Stroke(width = 4.dp.toPx())` | Solo el borde |
| `Stroke(width = …, cap = StrokeCap.Round)` | Borde con extremos redondos |
| `Stroke(width = …, join = StrokeJoin.Round)` | Esquinas redondeadas donde se unen dos líneas |
| `Stroke(width = …, pathEffect = PathEffect.dashPathEffect(floatArrayOf(20f, 10f)))` | Línea discontinua: 20 px de trazo, 10 px de hueco |

### Arcos: un anillo de progreso

`drawArc` dibuja un trozo de óvalo. Los ángulos van en **grados**: `0` es a las 3 en punto y crecen **en el sentido del reloj**. Para empezar arriba usa `-90f`.

```kotlin
@Composable
fun AnilloProgreso(progreso: Float, modifier: Modifier = Modifier) {   // progreso: de 0f a 1f
    Canvas(modifier = modifier.size(120.dp)) {
        val grosor = 12.dp.toPx()
        val tamano = Size(size.width - grosor, size.height - grosor)
        val esquina = Offset(grosor / 2, grosor / 2)                   // para que el borde no se corte

        // Fondo: el anillo completo en gris
        drawArc(
            color = Color.LightGray,
            startAngle = 0f,
            sweepAngle = 360f,
            useCenter = false,
            topLeft = esquina,
            size = tamano,
            style = Stroke(grosor)
        )
        // Progreso: desde arriba, tantos grados como diga el progreso
        drawArc(
            color = Color(0xFF3DDC84),
            startAngle = -90f,
            sweepAngle = 360f * progreso,
            useCenter = false,                    // true = "quesito" (une con el centro)
            topLeft = esquina,
            size = tamano,
            style = Stroke(grosor, cap = StrokeCap.Round)
        )
    }
}
```

Combínalo con `animateFloatAsState` (ver [Animaciones](19-animaciones-compose.md)) y el anillo se llena solo.

---

## 3. `Path`: tus propias formas

Un `Path` es un **camino**: pones el lápiz en un punto (`moveTo`) y lo vas moviendo.

| Función | Qué hace |
|---|---|
| `moveTo(x, y)` | Levanta el lápiz y lo pone en (x, y) |
| `lineTo(x, y)` | Línea recta hasta (x, y) |
| `quadraticTo(cx, cy, x, y)` | Curva hasta (x, y) que "tira" hacia el punto de control (cx, cy) |
| `cubicTo(c1x, c1y, c2x, c2y, x, y)` | Curva con dos puntos de control (más flexible) |
| `close()` | Vuelve en línea recta al primer punto |
| `addOval(rect)`, `addRect(rect)` | Añade una forma entera |

### Triángulo

```kotlin
Canvas(modifier = Modifier.size(150.dp)) {
    val triangulo = Path().apply {
        moveTo(size.width / 2, 0f)                // arriba, en el centro
        lineTo(size.width, size.height)           // abajo a la derecha
        lineTo(0f, size.height)                   // abajo a la izquierda
        close()                                   // vuelve arriba
    }
    drawPath(path = triangulo, color = Color(0xFF7C4DFF))
}
```

### Corazón con curvas

```kotlin
Canvas(modifier = Modifier.size(150.dp)) {
    val w = size.width
    val h = size.height
    val corazon = Path().apply {
        moveTo(w / 2, h * 0.9f)                                           // punta de abajo
        cubicTo(w * 0.05f, h * 0.6f, w * 0.05f, h * 0.15f, w / 2, h * 0.3f) // mitad izquierda
        cubicTo(w * 0.95f, h * 0.15f, w * 0.95f, h * 0.6f, w / 2, h * 0.9f) // mitad derecha
        close()
    }
    drawPath(corazon, color = Color(0xFFE53935))
}
```

### Estrella con un bucle

Las puntas se alternan entre un radio grande y uno pequeño. Un poco de trigonometría: un punto a distancia `r` y ángulo `a` del centro está en `(centro.x + r·cos a, centro.y + r·sin a)`.

```kotlin
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

fun estrella(centro: Offset, radioExterior: Float, radioInterior: Float, puntas: Int = 5): Path =
    Path().apply {
        val paso = PI / puntas                                 // medio "gajo" en radianes
        for (i in 0 until puntas * 2) {
            val radio = if (i % 2 == 0) radioExterior else radioInterior
            val angulo = i * paso - PI / 2                     // - PI/2 = empezar arriba
            val x = centro.x + (radio * cos(angulo)).toFloat()
            val y = centro.y + (radio * sin(angulo)).toFloat()
            if (i == 0) moveTo(x, y) else lineTo(x, y)
        }
        close()
    }

@Composable
fun Estrella() {
    Canvas(modifier = Modifier.size(150.dp)) {
        val forma = estrella(center, size.minDimension / 2, size.minDimension / 5)
        drawPath(forma, color = Color(0xFFFFC107))
        drawPath(forma, color = Color(0xFFFF6F00), style = Stroke(3.dp.toPx(), join = StrokeJoin.Round))
    }
}
```

Fíjate: el mismo `Path` se dibuja **dos veces**, una rellena y otra con borde.

---

## 4. Colores, transparencia y degradados (`Brush`)

Casi todas las funciones `draw…` aceptan un `color` **o** un `brush`. Un `Brush` pinta con degradado.

```kotlin
Canvas(modifier = Modifier.fillMaxWidth().height(200.dp)) {
    val ancho = size.width / 3

    // De izquierda a derecha (o entre dos puntos cualquiera)
    drawRect(
        brush = Brush.horizontalGradient(listOf(Color(0xFF7C4DFF), Color(0xFF00BFA5))),
        size = Size(ancho, size.height)
    )

    // Desde el centro hacia fuera
    drawCircle(
        brush = Brush.radialGradient(
            colors = listOf(Color.Yellow, Color(0xFFFF6F00)),
            center = Offset(ancho * 1.5f, size.height / 2),
            radius = ancho / 2
        ),
        radius = ancho / 2,
        center = Offset(ancho * 1.5f, size.height / 2)
    )

    // Girando alrededor del centro (como una ruleta de colores)
    drawCircle(
        brush = Brush.sweepGradient(
            colors = listOf(Color.Red, Color.Yellow, Color.Green, Color.Cyan, Color.Blue, Color.Magenta, Color.Red),
            center = Offset(ancho * 2.5f, size.height / 2)
        ),
        radius = ancho / 2,
        center = Offset(ancho * 2.5f, size.height / 2)
    )
}
```

| Brush | Dirección |
|---|---|
| `Brush.horizontalGradient` / `verticalGradient` | Izquierda→derecha / arriba→abajo |
| `Brush.linearGradient(colores, start, end)` | Entre dos puntos (diagonal, por ejemplo) |
| `Brush.radialGradient` | Del centro hacia fuera |
| `Brush.sweepGradient` | Alrededor del centro |
| `SolidColor(color)` | Un color liso, pero como `Brush` |

Para dar **transparencia**: `Color.Red.copy(alpha = 0.5f)` o el parámetro `alpha = 0.5f` de cualquier `draw…`.

Para que el degradado se reparta "a saltos" en vez de suave, pasa pares `(posición, color)`:

```kotlin
Brush.verticalGradient(
    0.0f to Color.Red,
    0.5f to Color.Red,      // mitad de arriba roja
    0.5f to Color.Blue,     // corte seco
    1.0f to Color.Blue
)
```

---

## 5. Texto en el Canvas

Para escribir hay que **medir** primero el texto (saber cuánto ocupa). De eso se encarga un `TextMeasurer`.

```kotlin
@Composable
fun TextoCentrado() {
    val medidor = rememberTextMeasurer()

    Canvas(modifier = Modifier.fillMaxWidth().height(120.dp)) {
        val medido = medidor.measure(
            text = "Hola, Canvas",
            style = TextStyle(fontSize = 32.sp, fontWeight = FontWeight.Bold, color = Color(0xFF3DDC84))
        )
        // Centrar: restar la mitad del tamaño del texto al centro del lienzo
        drawText(
            textLayoutResult = medido,
            topLeft = Offset(
                x = center.x - medido.size.width / 2f,
                y = center.y - medido.size.height / 2f
            )
        )
    }
}
```

Si solo quieres pintar sin centrar, hay un atajo: `drawText(medidor, "Hola", topLeft = Offset(10f, 10f))`.

`rememberTextMeasurer()` va **fuera** del `Canvas` (es un `@Composable`). Medir dentro del `Canvas` funciona, pero se vuelve a medir en cada dibujado. Para textos que cambian poco, mira `drawWithCache` en el apartado 8.

---

## 6. Imágenes dentro del Canvas

```kotlin
@Composable
fun FotoConMarco() {
    // Solo imágenes de mapa de bits (png, jpg, webp). Un vector (xml) no sirve aquí.
    val foto = ImageBitmap.imageResource(id = R.drawable.gato)

    Canvas(modifier = Modifier.size(200.dp)) {
        drawImage(
            image = foto,
            dstSize = IntSize(size.width.toInt(), size.height.toInt())   // estirarla al lienzo
        )
        drawRect(color = Color.White, style = Stroke(8.dp.toPx()))      // marco
        drawCircle(color = Color.Black.copy(alpha = 0.4f), radius = size.minDimension / 2,
            style = Stroke(4.dp.toPx()))
    }
}
```

`ImageBitmap` es **la imagen de Compose**. La de Android de toda la vida es `android.graphics.Bitmap`. Se pasa de una a otra así:

```kotlin
val imagenCompose: ImageBitmap = bitmapAndroid.asImageBitmap()
val bitmapAndroid: Bitmap = imagenCompose.asAndroidBitmap()
```

Esto lo usaremos al guardar la imagen.

---

## 7. Mover, girar y escalar

En vez de calcular cada punto girado a mano, **giras el lienzo** y dibujas como si estuviera recto.

| Función | Qué hace con todo lo que dibujes dentro |
|---|---|
| `translate(left = 50f, top = 20f) { … }` | Lo desplaza |
| `rotate(degrees = 45f) { … }` | Lo gira (por defecto alrededor del `center`) |
| `scale(scale = 2f) { … }` | Lo agranda o encoge |
| `inset(16.dp.toPx()) { … }` | Lo encoge con un margen por todos lados |
| `clipRect(…) { … }` / `clipPath(path) { … }` | Lo que salga de ese área no se ve |
| `withTransform({ translate(…); rotate(…) }) { … }` | Varias a la vez |

### Ejemplo: un reloj

```kotlin
@Composable
fun Reloj(horas: Int, minutos: Int, modifier: Modifier = Modifier) {
    Canvas(modifier = modifier.size(200.dp)) {
        val radio = size.minDimension / 2

        drawCircle(color = Color(0xFFECEFF1))
        drawCircle(color = Color.DarkGray, style = Stroke(4.dp.toPx()))

        // 12 marcas: dibujo SIEMPRE la de las 12 y voy girando el lienzo 30° cada vez
        repeat(12) { i ->
            rotate(degrees = i * 30f) {
                drawLine(
                    color = Color.DarkGray,
                    start = Offset(center.x, center.y - radio + 8.dp.toPx()),
                    end = Offset(center.x, center.y - radio + 20.dp.toPx()),
                    strokeWidth = 3.dp.toPx(),
                    cap = StrokeCap.Round
                )
            }
        }

        // Aguja de las horas: 30° por hora + 0,5° por minuto
        rotate(degrees = (horas % 12) * 30f + minutos * 0.5f) {
            drawLine(Color.Black, center, Offset(center.x, center.y - radio * 0.5f),
                strokeWidth = 6.dp.toPx(), cap = StrokeCap.Round)
        }
        // Aguja de los minutos: 6° por minuto
        rotate(degrees = minutos * 6f) {
            drawLine(Color(0xFF3DDC84), center, Offset(center.x, center.y - radio * 0.8f),
                strokeWidth = 4.dp.toPx(), cap = StrokeCap.Round)
        }

        drawCircle(color = Color.Black, radius = 6.dp.toPx())
    }
}
```

Las agujas siempre se dibujan **apuntando a las 12**; es el `rotate` el que las coloca.

---

## 8. Dibujar en cualquier composable (sin `Canvas`)

`Canvas` es en realidad un `Spacer` con `Modifier.drawBehind`. Esos modificadores los puedes poner en **cualquier** composable:

| Modificador | Cuándo |
|---|---|
| `Modifier.drawBehind { … }` | Dibujar **detrás** del contenido (un fondo especial) |
| `Modifier.drawWithContent { drawContent(); … }` | Dibujar **encima** (o decidir el orden tú) |
| `Modifier.drawWithCache { …; onDrawBehind { … } }` | Igual, pero guardando objetos caros (Brush, Path, texto medido) entre dibujados |

```kotlin
// Un subrayado de "rotulador" detrás del texto
Text(
    text = "Importante",
    modifier = Modifier.drawBehind {
        drawRoundRect(
            color = Color(0xFFFFEB3B),
            topLeft = Offset(0f, size.height * 0.55f),
            size = Size(size.width, size.height * 0.4f),
            cornerRadius = CornerRadius(4.dp.toPx())
        )
    }
)

// Un puntito rojo de "notificación" encima de un icono
Icon(
    imageVector = Icons.Default.Notifications,
    contentDescription = "Notificaciones",
    modifier = Modifier.drawWithContent {
        drawContent()                                      // primero el icono
        drawCircle(Color.Red, radius = 4.dp.toPx(), center = Offset(size.width, 0f))  // luego el punto
    }
)

// El degradado se crea solo cuando cambia el tamaño, no en cada fotograma
Box(
    modifier = Modifier
        .size(200.dp)
        .drawWithCache {
            val degradado = Brush.linearGradient(listOf(Color(0xFF7C4DFF), Color(0xFF00BFA5)))
            onDrawBehind { drawRoundRect(degradado, cornerRadius = CornerRadius(16.dp.toPx())) }
        }
)
```

---

## 9. Tocar el lienzo: `pointerInput`

El `Canvas` no sabe nada de dedos. Los toques se leen con `Modifier.pointerInput` y un **detector de gestos**:

| Detector | Avisa cuando… |
|---|---|
| `detectTapGestures(onTap = { punto -> })` | Tocas (también `onDoubleTap`, `onLongPress`, `onPress`) |
| `detectDragGestures(onDragStart, onDrag, onDragEnd)` | Arrastras el dedo |
| `detectTransformGestures { centro, desplazamiento, zoom, giro -> }` | Pellizcas o giras con dos dedos |

Las posiciones que llegan están en **píxeles**, relativas a la esquina de arriba a la izquierda del composable: las mismas coordenadas que usas para dibujar. Por eso encajan directamente.

### Un círculo donde toques

```kotlin
@Composable
fun ToquesEnElLienzo() {
    var toques by remember { mutableStateOf(listOf<Offset>()) }

    Canvas(
        modifier = Modifier
            .fillMaxSize()
            .pointerInput(Unit) {
                detectTapGestures(onTap = { punto -> toques = toques + punto })
            }
    ) {
        toques.forEach { punto ->
            drawCircle(Color(0xFF3DDC84), radius = 24.dp.toPx(), center = punto)
        }
    }
}
```

### Arrastrar un círculo

```kotlin
@Composable
fun CirculoArrastrable() {
    var posicion by remember { mutableStateOf(Offset(200f, 200f)) }

    Canvas(
        modifier = Modifier
            .fillMaxSize()
            .pointerInput(Unit) {
                detectDragGestures { cambio, desplazamiento ->
                    cambio.consume()                   // "este movimiento es mío", nadie más lo usa
                    posicion += desplazamiento         // cuánto se movió el dedo desde la última vez
                }
            }
    ) {
        drawCircle(Color(0xFF2196F3), radius = 40.dp.toPx(), center = posicion)
    }
}
```

**La llave de `pointerInput`** (`Unit` aquí) funciona como la de `LaunchedEffect`: si cambia, el detector se reinicia. Con `Unit` se crea una sola vez, así que **no leas dentro variables que cambian** (por ejemplo el color elegido): se quedaría con el valor del principio. En la pizarra lo resolvemos dejando que el ViewModel sepa el color.

---

## 10. Proyecto: una pizarra con MVVM

Juntamos todo: dibujar con el dedo, elegir color y grosor, goma, deshacer/rehacer y borrar. Lo que hay dibujado es **estado**, así que vive en el ViewModel (como en [ViewModel](02-viewmodel.md)): si giras el teléfono, el dibujo sigue ahí.

```
model/Trazo.kt                 ← un trazo = lista de puntos + color + grosor
state/PizarraUiState.kt        ← lo que pinta la pantalla
state/PizarraViewModel.kt      ← empezar / mover / terminar trazo, deshacer, guardar
Screen/PizarraScreen.kt        ← Canvas + pointerInput + controles
```

No hace falta ninguna dependencia nueva: `Canvas`, `pointerInput` y `GraphicsLayer` ya vienen con Compose (BOM 2024.09 o posterior).

### `model/Trazo.kt`

```kotlin
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path

data class Trazo(
    val puntos: List<Offset>,
    val color: Color,
    val grosorDp: Float              // en dp: se pasa a px al dibujar
)

// Convierte los puntos en un Path suavizado.
// Unir los puntos con lineTo queda "a picos"; con curvas entre los puntos medios queda suave.
fun Trazo.aPath(): Path = Path().apply {
    if (puntos.isEmpty()) return@apply
    moveTo(puntos.first().x, puntos.first().y)
    for (i in 1 until puntos.size) {
        val anterior = puntos[i - 1]
        val actual = puntos[i]
        val medio = Offset((anterior.x + actual.x) / 2f, (anterior.y + actual.y) / 2f)
        quadraticTo(anterior.x, anterior.y, medio.x, medio.y)
    }
    lineTo(puntos.last().x, puntos.last().y)
}
```

### `state/PizarraUiState.kt`

```kotlin
import androidx.compose.ui.graphics.Color

val COLOR_FONDO = Color.White

data class PizarraUiState(
    val trazos: List<Trazo> = emptyList(),      // los terminados
    val trazoActual: Trazo? = null,              // el que estás dibujando ahora
    val deshechos: List<Trazo> = emptyList(),    // para "rehacer"
    val color: Color = Color.Black,
    val grosorDp: Float = 6f,
    val goma: Boolean = false,
    val guardando: Boolean = false,
    val mensaje: String? = null
) {
    val puedeDeshacer get() = trazos.isNotEmpty()
    val puedeRehacer get() = deshechos.isNotEmpty()
}
```

### `state/PizarraViewModel.kt`

```kotlin
import android.graphics.Bitmap
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

class PizarraViewModel : ViewModel() {

    private val _uiState = MutableStateFlow(PizarraUiState())
    val uiState: StateFlow<PizarraUiState> = _uiState.asStateFlow()

    // ---------- Dibujar ----------

    fun empezarTrazo(punto: Offset) = _uiState.update { s ->
        s.copy(
            trazoActual = Trazo(
                puntos = listOf(punto),
                color = if (s.goma) COLOR_FONDO else s.color,     // la goma pinta del color del fondo
                grosorDp = if (s.goma) s.grosorDp * 3 else s.grosorDp
            )
        )
    }

    fun moverTrazo(punto: Offset) = _uiState.update { s ->
        val actual = s.trazoActual ?: return@update s
        s.copy(trazoActual = actual.copy(puntos = actual.puntos + punto))
    }

    fun terminarTrazo() = _uiState.update { s ->
        val actual = s.trazoActual ?: return@update s
        s.copy(
            trazos = s.trazos + actual,
            trazoActual = null,
            deshechos = emptyList()          // un trazo nuevo borra el historial de "rehacer"
        )
    }

    // ---------- Herramientas ----------

    fun cambiarColor(color: Color) = _uiState.update { it.copy(color = color, goma = false) }
    fun cambiarGrosor(grosorDp: Float) = _uiState.update { it.copy(grosorDp = grosorDp) }
    fun alternarGoma() = _uiState.update { it.copy(goma = !it.goma) }

    fun deshacer() = _uiState.update { s ->
        if (s.trazos.isEmpty()) s
        else s.copy(trazos = s.trazos.dropLast(1), deshechos = s.deshechos + s.trazos.last())
    }

    fun rehacer() = _uiState.update { s ->
        if (s.deshechos.isEmpty()) s
        else s.copy(trazos = s.trazos + s.deshechos.last(), deshechos = s.deshechos.dropLast(1))
    }

    fun limpiar() = _uiState.update { it.copy(trazos = emptyList(), trazoActual = null, deshechos = emptyList()) }

    // ---------- Guardar como PNG ----------

    fun guardarPng(imagen: ImageBitmap, carpeta: File) {
        viewModelScope.launch {
            _uiState.update { it.copy(guardando = true) }
            try {
                val archivo = withContext(Dispatchers.IO) {            // escribir en disco: fuera del hilo principal
                    // copy(...) por si la imagen llega como HARDWARE (no deja leer sus píxeles)
                    val bitmap = imagen.asAndroidBitmap().copy(Bitmap.Config.ARGB_8888, false)
                    val destino = File(carpeta, "dibujo_${System.currentTimeMillis()}.png")
                    destino.outputStream().use { salida ->
                        bitmap.compress(Bitmap.CompressFormat.PNG, 100, salida)
                    }
                    destino
                }
                _uiState.update { it.copy(guardando = false, mensaje = "Guardado: ${archivo.name}") }
            } catch (e: Exception) {
                _uiState.update { it.copy(guardando = false, mensaje = "No se pudo guardar: ${e.message}") }
            }
        }
    }

    fun mensajeMostrado() = _uiState.update { it.copy(mensaje = null) }
}
```

La pantalla le pasa la carpeta (`context.filesDir`) para no meter un `Context` en el ViewModel. Con Hilt lo normal es inyectar `@ApplicationContext` en un repositorio (ver [Hilt](04-hilt.md)).

### `Screen/PizarraScreen.kt`

```kotlin
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlinx.coroutines.launch

private val PALETA = listOf(
    Color.Black, Color(0xFFE53935), Color(0xFFFF9800), Color(0xFFFFEB3B),
    Color(0xFF3DDC84), Color(0xFF2196F3), Color(0xFF7C4DFF)
)

@Composable
fun PizarraScreen(vm: PizarraViewModel = viewModel()) {
    val estado by vm.uiState.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }

    // La "cámara" que graba lo que se dibuja en el lienzo (apartado 11)
    val capa = rememberGraphicsLayer()
    var vistaPrevia by remember { mutableStateOf<ImageBitmap?>(null) }

    LaunchedEffect(estado.mensaje) {
        estado.mensaje?.let {
            snackbar.showSnackbar(it)
            vm.mensajeMostrado()
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbar) }) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            // ---------- Barra de acciones ----------
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                TextButton(onClick = vm::deshacer, enabled = estado.puedeDeshacer) { Text("Deshacer") }
                TextButton(onClick = vm::rehacer, enabled = estado.puedeRehacer) { Text("Rehacer") }
                TextButton(onClick = vm::limpiar) { Text("Borrar") }
                Spacer(Modifier.weight(1f))
                Button(
                    onClick = { scope.launch { vistaPrevia = capa.toImageBitmap() } },   // ← foto del lienzo
                    enabled = !estado.guardando
                ) { Text("Imagen") }
            }

            // ---------- El lienzo ----------
            Canvas(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .clipToBounds()                                    // no pintar fuera del lienzo
                    .drawWithContent {
                        capa.record { this@drawWithContent.drawContent() }   // grabar lo dibujado...
                        drawLayer(capa)                                       // ...y mostrarlo
                    }
                    .pointerInput(Unit) {
                        detectDragGestures(
                            onDragStart = { punto -> vm.empezarTrazo(punto) },
                            onDrag = { cambio, _ ->
                                cambio.consume()
                                vm.moverTrazo(cambio.position)
                            },
                            onDragEnd = { vm.terminarTrazo() },
                            onDragCancel = { vm.terminarTrazo() }
                        )
                    }
                    .pointerInput(Unit) {
                        detectTapGestures(onTap = { punto ->            // un toque = un punto
                            vm.empezarTrazo(punto)
                            vm.terminarTrazo()
                        })
                    }
            ) {
                drawRect(COLOR_FONDO)                                  // fondo: si no, el PNG sale transparente
                estado.trazos.forEach { dibujarTrazo(it) }
                estado.trazoActual?.let { dibujarTrazo(it) }
            }

            // ---------- Herramientas ----------
            Row(
                modifier = Modifier.fillMaxWidth().padding(8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                PALETA.forEach { color ->
                    val elegido = !estado.goma && estado.color == color
                    Box(
                        modifier = Modifier
                            .size(if (elegido) 36.dp else 28.dp)
                            .clip(CircleShape)
                            .background(color)
                            .border(2.dp, if (elegido) Color.Gray else Color.Transparent, CircleShape)
                            .clickable { vm.cambiarColor(color) }
                    )
                }
                FilterChip(
                    selected = estado.goma,
                    onClick = vm::alternarGoma,
                    label = { Text("Goma") }
                )
            }
            Row(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Grosor ${estado.grosorDp.toInt()}")
                Slider(
                    value = estado.grosorDp,
                    onValueChange = vm::cambiarGrosor,
                    valueRange = 2f..40f,
                    modifier = Modifier.padding(start = 12.dp)
                )
            }
        }
    }

    // ---------- Vista previa de la imagen ----------
    vistaPrevia?.let { imagen ->
        AlertDialog(
            onDismissRequest = { vistaPrevia = null },
            title = { Text("Tu dibujo") },
            text = {
                Image(
                    bitmap = imagen,
                    contentDescription = "Dibujo",
                    modifier = Modifier.fillMaxWidth().border(1.dp, Color.LightGray)
                )
            },
            confirmButton = {
                Button(onClick = {
                    vm.guardarPng(imagen, context.filesDir)
                    vistaPrevia = null
                }) { Text("Guardar PNG") }
            },
            dismissButton = { TextButton(onClick = { vistaPrevia = null }) { Text("Cerrar") } }
        )
    }
}

private fun DrawScope.dibujarTrazo(trazo: Trazo) {
    val ancho = trazo.grosorDp.dp.toPx()
    if (trazo.puntos.size == 1) {
        // Un Path de un solo punto no se ve: dibujamos un círculo
        drawCircle(trazo.color, radius = ancho / 2, center = trazo.puntos.first())
    } else {
        drawPath(
            path = trazo.aPath(),
            color = trazo.color,
            style = Stroke(width = ancho, cap = StrokeCap.Round, join = StrokeJoin.Round)
        )
    }
}
```

### Qué pasa cuando dibujas

1. Pones el dedo → `onDragStart` → `empezarTrazo(punto)` crea un `trazoActual` con un punto.
2. Mueves el dedo → `onDrag` llega muchas veces por segundo → `moverTrazo` añade puntos.
3. Cada cambio emite un `PizarraUiState` nuevo → Compose **vuelve a ejecutar el bloque del `Canvas`** y repinta todo.
4. Levantas el dedo → `terminarTrazo` pasa el trazo a la lista `trazos`.

El `Canvas` no "recuerda" nada: **cada vez pinta desde cero** todos los trazos. Es lo normal en Compose y es rápido. Si llegaras a miles de trazos, la solución es ir "aplanando" los antiguos en una `ImageBitmap` (apartado 12) y dibujar solo esa imagen más el trazo actual.

### Goma de verdad (transparente)

La goma de arriba pinta de blanco. Si quieres que **borre** de verdad (dejar transparente), dibuja con `BlendMode.Clear` y pon el lienzo en una capa aparte:

```kotlin
Canvas(
    modifier = Modifier
        .graphicsLayer(compositingStrategy = CompositingStrategy.Offscreen)   // necesario para Clear
        /* ...resto igual... */
) { /* ... */ }

// al dibujar un trazo de goma:
drawPath(path, color = Color.Transparent, style = Stroke(ancho), blendMode = BlendMode.Clear)
```

En ese caso quita el `drawRect(COLOR_FONDO)` (o el fondo también se borraría) y guarda un campo `esGoma` en `Trazo`.

---

## 11. Convertir lo dibujado en imagen: `GraphicsLayer`

Esta es la parte nueva de la pizarra:

```kotlin
val capa = rememberGraphicsLayer()

Canvas(
    modifier = Modifier.drawWithContent {
        capa.record { this@drawWithContent.drawContent() }   // 1. grabar lo que se iba a dibujar
        drawLayer(capa)                                       // 2. dibujarlo en pantalla
    }
) { /* tus trazos */ }

// 3. Cuando quieras la imagen (es suspend: dentro de una corrutina)
scope.launch {
    val imagen: ImageBitmap = capa.toImageBitmap()
}
```

| Paso | Qué hace |
|---|---|
| `rememberGraphicsLayer()` | Crea una "capa" que puede guardar un dibujo |
| `capa.record { drawContent() }` | Graba en la capa todo lo que el composable dibuja |
| `drawLayer(capa)` | Lo pinta en pantalla (si lo quitas, ¡no verías nada!) |
| `capa.toImageBitmap()` | Convierte lo grabado en una `ImageBitmap` del tamaño del composable |

Funciona con **cualquier composable**, no solo con `Canvas`: puedes poner ese `drawWithContent` en una `Card` o una `Column` y sacar una "captura" de ella (por ejemplo, para compartir un ticket o un diploma).

El orden de los modificadores importa: `drawWithContent` tiene que ir **antes** que lo que quieres grabar. En el `Canvas` el dibujo se añade al final de la cadena, así que siempre queda dentro.

### Qué hacer con la `ImageBitmap`

| Quiero… | Código |
|---|---|
| Mostrarla | `Image(bitmap = imagen, contentDescription = …)` |
| Pasarla a `Bitmap` de Android | `imagen.asAndroidBitmap()` |
| Guardarla como PNG / JPG | `bitmap.compress(Bitmap.CompressFormat.PNG, 100, salida)` |
| Guardarla en la galería o en una carpeta pública | Ver el tema de **almacenamiento** (MediaStore) |

Con `context.filesDir` el archivo queda en la carpeta **privada** de tu app: no necesita permisos, pero no lo ves en la galería. Lo verás en Android Studio en **View → Tool Windows → Device Explorer → data/data/tu.paquete/files**.

> **Antes de Compose** se usaba `view.drawToBitmap()` (de `core-ktx`) sobre una `View`. En Compose usa `GraphicsLayer`: es la forma oficial y no necesita la `View`.

---

## 12. Crear una imagen sin pantalla: `CanvasDrawScope`

A veces quieres **generar** una imagen sin mostrarla: un avatar con iniciales, una miniatura, un marco para una foto. Puedes usar las mismas funciones `draw…` sobre una `ImageBitmap` vacía:

```kotlin
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.drawscope.CanvasDrawScope
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.sp
import androidx.compose.ui.graphics.Canvas as LienzoDeImagen   // ≠ el Canvas composable

fun crearAvatar(
    iniciales: String,
    tamanoPx: Int,
    medidor: TextMeasurer,
    densidad: Density
): ImageBitmap {
    val imagen = ImageBitmap(tamanoPx, tamanoPx)               // 1. imagen vacía (transparente)
    val lienzo = LienzoDeImagen(imagen)                         // 2. un lienzo que pinta EN esa imagen

    CanvasDrawScope().draw(                                     // 3. un DrawScope sobre ese lienzo
        density = densidad,
        layoutDirection = LayoutDirection.Ltr,
        canvas = lienzo,
        size = Size(tamanoPx.toFloat(), tamanoPx.toFloat())
    ) {
        // Aquí dentro, lo mismo de siempre
        drawCircle(brush = Brush.linearGradient(listOf(Color(0xFF7C4DFF), Color(0xFF00BFA5))))
        val texto = medidor.measure(
            iniciales,
            style = TextStyle(fontSize = 40.sp, fontWeight = FontWeight.Bold, color = Color.White)
        )
        drawText(
            texto,
            topLeft = Offset((size.width - texto.size.width) / 2f, (size.height - texto.size.height) / 2f)
        )
    }
    return imagen
}
```

Y desde la pantalla:

```kotlin
val medidor = rememberTextMeasurer()
val densidad = LocalDensity.current
val avatar = remember("SV") { crearAvatar("SV", 256, medidor, densidad) }

Image(bitmap = avatar, contentDescription = "Avatar", modifier = Modifier.size(96.dp))
```

Hay **dos `Canvas`** con el mismo nombre: `androidx.compose.foundation.Canvas` (el composable) y `androidx.compose.ui.graphics.Canvas` (el lienzo que pinta en una imagen). Por eso el `import … as LienzoDeImagen`.

### La forma clásica (Android, sin Compose)

Lo verás en código antiguo y en tutoriales. Hace lo mismo con `Paint`:

```kotlin
val bitmap = Bitmap.createBitmap(256, 256, Bitmap.Config.ARGB_8888)
val lienzo = android.graphics.Canvas(bitmap)
val pincel = android.graphics.Paint().apply {
    color = android.graphics.Color.RED
    isAntiAlias = true                         // bordes suaves
}
lienzo.drawCircle(128f, 128f, 100f, pincel)
```

Dentro de un `DrawScope` también puedes llegar a ese lienzo clásico con `drawContext.canvas.nativeCanvas` si alguna librería lo necesita.

---

## Resumen

| Quiero… | Uso |
|---|---|
| Un lienzo | `Canvas(Modifier.size(…)) { … }` |
| Tamaño y centro | `size`, `center`, `size.minDimension` |
| dp a píxeles | `16.dp.toPx()` |
| Formas | `drawLine`, `drawRect`, `drawRoundRect`, `drawCircle`, `drawOval`, `drawArc`, `drawPoints` |
| Solo el borde | `style = Stroke(width, cap, join, pathEffect)` |
| Forma libre | `Path().apply { moveTo; lineTo; quadraticTo; cubicTo; close() }` + `drawPath` |
| Degradado | `brush = Brush.linearGradient / radialGradient / sweepGradient` |
| Texto | `rememberTextMeasurer()` + `drawText` |
| Imagen | `ImageBitmap.imageResource(R.drawable.x)` + `drawImage` |
| Girar, mover, escalar | `rotate`, `translate`, `scale`, `withTransform`, `clipRect` |
| Dibujar en otro composable | `Modifier.drawBehind`, `drawWithContent`, `drawWithCache` |
| Toques | `Modifier.pointerInput(Unit) { detectTapGestures / detectDragGestures }` |
| Lo dibujado como imagen | `rememberGraphicsLayer()` + `record` + `drawLayer` + `toImageBitmap()` |
| Generar imagen sin pantalla | `ImageBitmap(w, h)` + `CanvasDrawScope().draw(…)` |
| Guardar PNG | `asAndroidBitmap().compress(PNG, 100, salida)` en `Dispatchers.IO` |

---

## Errores comunes

- **No se ve nada**: el `Canvas` no tiene tamaño. Ponle `size`, `fillMaxSize` o `height`.
- **El dibujo sale enano o gigante según el móvil**: usaste números en píxeles (`strokeWidth = 10f`). Usa `10.dp.toPx()`.
- **El círculo con borde se corta**: el `Stroke` se pinta mitad por dentro y mitad por fuera. Resta la mitad del grosor al radio.
- **El arco empieza a la derecha**: el ángulo 0 está a las 3 en punto. Para empezar arriba, `startAngle = -90f`.
- **El color del pincel no cambia**: lees el color dentro de `pointerInput(Unit)` y se quedó con el primero. Ponlo en el ViewModel o como llave: `pointerInput(color)`.
- **Al arrastrar se mueve también la pantalla de atrás** (un scroll, un pager): falta `cambio.consume()`.
- **Un toque no deja punto**: un `Path` de un solo punto no se ve. Dibuja un círculo en ese caso.
- **La imagen sale vacía**: falta `drawLayer(capa)` o el `drawWithContent` va después de lo que querías grabar.
- **El PNG sale con fondo transparente** (y en la galería se ve negro): pinta un fondo con `drawRect(Color.White)` al principio.
- **`IllegalStateException` con `HARDWARE` bitmaps** al leer píxeles: haz `.copy(Bitmap.Config.ARGB_8888, false)` antes.
- **La app se congela al guardar**: `compress` se hizo en el hilo principal. Muévelo a `withContext(Dispatchers.IO)` (ver [Corrutinas](20-corrutinas.md)).
- **`imageResource` falla con un icono**: solo acepta png/jpg/webp. Para un vector usa `rememberVectorPainter` y `with(painter) { draw(size) }`.
- **Importar el `Canvas` equivocado**: para el composable es `androidx.compose.foundation.Canvas`.

---

## Ejercicios

1. **Bandera.** Dibuja la bandera de tu país solo con `drawRect` y `drawCircle`, usando `size` para que se adapte a cualquier ancho.
2. **Gráfica de barras.** Recibe una `List<Int>` y dibuja una barra por valor, con la más alta llegando arriba del todo. Añade el número encima de cada barra con `drawText`.
3. **Reloj vivo.** Usa el `Reloj` del apartado 7 con la hora real: un `LaunchedEffect` con `while (true) { …; delay(1000) }` que actualice horas y minutos. Añade el segundero.
4. **Anillo animado.** Pon el `AnilloProgreso` con `animateFloatAsState` y un botón que sume 10 %.
5. **Pizarra: formas.** Añade un modo "círculo": al arrastrar, en vez de un trazo, dibuja un círculo desde donde empezaste hasta donde está el dedo.
6. **Pizarra: compartir.** Tras guardar el PNG, compártelo con un `Intent.ACTION_SEND` (necesitarás un `FileProvider`).
7. **Avatar.** Genera con `crearAvatar` un avatar para cada usuario del [ejemplo de usuarios y mascotas](21-room-usuarios-mascotas.md), con un color distinto según la primera letra del nombre.

---

## Fuentes

- [Gráficos en Compose: descripción general](https://developer.android.com/develop/ui/compose/graphics/draw/overview)
- [Modificadores de dibujo (`drawWithContent`, `drawWithCache`, componible a bitmap)](https://developer.android.com/develop/ui/compose/graphics/draw/modifiers)
- [Brush: degradados y sombreadores](https://developer.android.com/develop/ui/compose/graphics/draw/brush)
- [Gestos en Compose (`pointerInput`, `detectDragGestures`)](https://developer.android.com/develop/ui/compose/touch-input/pointer-input/understand-gestures)
- [Referencia de `DrawScope`](https://developer.android.com/reference/kotlin/androidx/compose/ui/graphics/drawscope/DrawScope)
- [Referencia de `GraphicsLayer`](https://developer.android.com/reference/kotlin/androidx/compose/ui/graphics/layer/GraphicsLayer)
