# Formas, sombras, recortes y arrastrar y soltar

> Este tema sigue a [Componentes de Material 3](09-componentes-material3.md). Allí vimos **qué** componentes hay; aquí aprendemos a **darles forma**, paso a paso. Al final sabrás hacer cualquier diseño que veas en una app:
> - esquinas redondeadas, círculos y **formas propias** (un ticket, un hexágono);
> - **diseños circulares**: avatar, anillo con degradado, menú en círculo;
> - **sombras**: la de Material (`shadow`) y las nuevas sombras de color, externas e internas (`dropShadow`, `innerShadow`);
> - **recortes**: imagen recortada en forma, y un "agujero" en una capa oscura;
> - **mover** algo con el dedo y **arrastrar y soltar** entre zonas.
>
> El proyecto final es un **tablero de cocina** para TatisNela: pedidos en tarjetas con sombra que arrastras de "Pendiente" a "En cocina" y a "Listo".
> Revisado contra la documentación oficial el 9 de diciembre de 2026.

Todo viene en las librerías que ya tienes con el **Compose BOM** (`foundation`, `ui`, `material3`). Las sombras `dropShadow` e `innerShadow` necesitan una versión de Compose reciente (Compose 1.9 o más nueva). Si `dropShadow` sale en rojo, actualiza el BOM.

---

## 1. Antes de todo: el orden de los modificadores

Casi todos los "no me sale el diseño" vienen de aquí. **Los modificadores se aplican en orden, de arriba hacia abajo**, como capas: cada uno trabaja sobre lo que dejó el anterior.

![El orden importa: con padding antes de background el color no llena el margen; con background antes de padding sí. Con clip antes de background el fondo se recorta; con clip después no](../assets/img/formas-orden-modificadores.svg)

```kotlin
// A) padding y luego background: el margen queda SIN color
Text("Ajiaco", Modifier.padding(16.dp).background(Color.Yellow))

// B) background y luego padding: el color llena también el margen
Text("Ajiaco", Modifier.background(Color.Yellow).padding(16.dp))
```

Con formas pasa lo mismo:

```kotlin
// Correcto: primero recorto, luego pinto → el fondo queda redondo
Modifier.clip(CircleShape).background(Color.Green)

// Mal: pinto un cuadrado y después recorto… el contenido, no el fondo ya pintado
Modifier.background(Color.Green).clip(CircleShape)
```

> En realidad `background` acepta la forma directamente: `Modifier.background(Color.Green, CircleShape)`. No necesitas `clip` para un fondo redondo. Usa `clip` cuando quieras recortar **el contenido** (una imagen, un texto que se sale).

Regla práctica para una tarjeta, en este orden:

```kotlin
Modifier
    .padding(8.dp)                 // 1. margen por fuera
    .shadow(6.dp, forma)           // 2. sombra (fuera de la forma)
    .clip(forma)                   // 3. recortar a la forma
    .background(Color.White)       // 4. fondo
    .clickable { }                 // 5. el efecto de toque queda dentro de la forma
    .padding(16.dp)                // 6. margen por dentro
```

## 2. Formas

Una **forma** (`Shape`) le dice a Compose el contorno de algo. La usan `clip`, `background`, `border`, `shadow` y el parámetro `shape` de casi todos los componentes (`Card`, `Button`, `Surface`…).

![Galería de formas: RoundedCornerShape, CircleShape, CutCornerShape, esquinas distintas, porcentaje, ticket con muescas y hexágono](../assets/img/formas-galeria.svg)

### 2.1 Las formas que ya existen

```kotlin
RoundedCornerShape(16.dp)                     // las 4 esquinas iguales
RoundedCornerShape(50)                        // 50 %: lados totalmente redondos (pastilla)
RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp)   // solo arriba (hoja inferior)
RoundedCornerShape(topStart = 4.dp, topEnd = 24.dp, bottomEnd = 4.dp, bottomStart = 24.dp)
CircleShape                                   // círculo (si es cuadrado) u óvalo
CutCornerShape(12.dp)                         // esquinas cortadas en diagonal
RectangleShape                                // sin redondeo
```

- `topStart`/`topEnd` en vez de izquierda/derecha: en idiomas que se leen de derecha a izquierda, la forma se voltea sola.
- `CircleShape` es lo mismo que `RoundedCornerShape(50)`. En un elemento cuadrado da un círculo; en uno rectangular, una pastilla.

Ejemplo: una tarjeta de plato con esquinas grandes arriba y pequeñas abajo:

```kotlin
Card(
    shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp, bottomStart = 8.dp, bottomEnd = 8.dp),
    modifier = Modifier.fillMaxWidth()
) {
    Text("Bandeja paisa", Modifier.padding(20.dp))
}
```

> **Formas del tema.** Material 3 define 5 tamaños de forma en el tema (`MaterialTheme.shapes.extraSmall` … `extraLarge`). Usarlos en vez de números sueltos hace que toda la app sea coherente: `shape = MaterialTheme.shapes.large`. Se cambian en un solo sitio, igual que los colores ([Tema y colores](11-tema-y-colores.md)).

### 2.2 Una forma propia en pocas líneas: `GenericShape`

`GenericShape` te da el tamaño del elemento y un `Path` para que dibujes el contorno con líneas. Ejemplo: un **hexágono** para la insignia de "plato del día".

```kotlin
val Hexagono = GenericShape { size, _ ->
    val cx = size.width / 2
    val cy = size.height / 2
    val r = minOf(cx, cy)
    for (i in 0 until 6) {
        val angulo = Math.toRadians(60.0 * i - 30)          // empieza arriba a la derecha
        val x = cx + r * cos(angulo).toFloat()
        val y = cy + r * sin(angulo).toFloat()
        if (i == 0) moveTo(x, y) else lineTo(x, y)
    }
    close()
}

Box(
    Modifier.size(72.dp).background(Color(0xFFB06000), Hexagono),
    contentAlignment = Alignment.Center
) { Text("Hoy", color = Color.White) }
```

Paso a paso:

1. `size` es el tamaño real del `Box` en píxeles. `cx`, `cy` es el centro.
2. Un hexágono tiene 6 puntas separadas 60°. Con `cos` y `sin` sacamos cada punta en un círculo de radio `r`.
3. `moveTo` pone el lápiz en la primera punta; `lineTo` traza una línea a cada siguiente.
4. `close()` cierra el contorno volviendo al inicio.

Las coordenadas son las del [Canvas](23-canvas.md): `(0, 0)` arriba a la izquierda, la `y` crece **hacia abajo**.

### 2.3 Una forma con curvas: el ticket del pedido

Para formas más complejas, implementa la interfaz `Shape`. Ejemplo: un **ticket** con dos muescas redondas a los lados, como las comandas de papel.

```kotlin
class FormaTicket(private val radioMuesca: Dp) : Shape {

    override fun createOutline(
        size: Size,
        layoutDirection: LayoutDirection,
        density: Density
    ): Outline {
        val r = with(density) { radioMuesca.toPx() }     // dp → píxeles
        val medio = size.height / 2

        val path = Path().apply {
            moveTo(0f, 0f)                                // esquina de arriba a la izquierda
            lineTo(size.width, 0f)                        // borde de arriba
            lineTo(size.width, medio - r)                 // baja por la derecha hasta la muesca
            arcTo(                                        // muesca derecha (hacia dentro)
                rect = Rect(center = Offset(size.width, medio), radius = r),
                startAngleDegrees = 270f,
                sweepAngleDegrees = -180f,
                forceMoveTo = false
            )
            lineTo(size.width, size.height)               // sigue bajando
            lineTo(0f, size.height)                       // borde de abajo
            lineTo(0f, medio + r)                         // sube por la izquierda
            arcTo(                                        // muesca izquierda
                rect = Rect(center = Offset(0f, medio), radius = r),
                startAngleDegrees = 90f,
                sweepAngleDegrees = -180f,
                forceMoveTo = false
            )
            close()
        }
        return Outline.Generic(path)
    }
}
```

```kotlin
Card(shape = FormaTicket(12.dp), modifier = Modifier.width(280.dp)) {
    Column(Modifier.padding(horizontal = 24.dp, vertical = 16.dp)) {
        Text("Mesa 4", style = MaterialTheme.typography.titleMedium)
        Text("2 × Ajiaco · 1 × Limonada")
    }
}
```

Cómo funcionan los arcos (`arcTo`):

- `Rect(center, radius)` es el cuadrado donde cabe el círculo de la muesca. Su centro está **en el borde** del ticket, así medio círculo queda fuera.
- Los ángulos empiezan a la derecha (0°) y crecen en el sentido del reloj: 90° es abajo, 180° izquierda, 270° arriba.
- Muesca derecha: empieza arriba (270°) y recorre −180° (al revés del reloj) pasando por la izquierda (180°) hasta abajo (90°). Esa es la mitad que "muerde" el ticket.
- `Outline.Generic(path)` le entrega el contorno a Compose. Para rectángulos y redondeos simples existen `Outline.Rectangle` y `Outline.Rounded`, más rápidos.

Como es una `Shape`, sirve en todas partes: `clip(FormaTicket(12.dp))`, `border(1.dp, Color.Gray, FormaTicket(12.dp))`, y la sombra (punto 4) sigue el contorno con muescas.

## 3. Diseños circulares

### 3.1 Avatar circular con borde

```kotlin
AsyncImage(
    model = cocinero.fotoUrl,
    contentDescription = cocinero.nombre,
    contentScale = ContentScale.Crop,          // llena el círculo sin deformar
    modifier = Modifier
        .size(64.dp)
        .clip(CircleShape)                      // recorta la foto en círculo
        .border(3.dp, Color(0xFF188038), CircleShape)
)
```

- `size(64.dp)`: **cuadrado**. Si el ancho y el alto son distintos, sale un óvalo.
- `ContentScale.Crop`: la foto llena todo el círculo y se recorta lo que sobra. Con `Fit` quedarían bandas vacías.
- `border` con la misma forma: el borde sigue el círculo.

### 3.2 Iniciales cuando no hay foto

```kotlin
@Composable
fun AvatarIniciales(nombre: String, modifier: Modifier = Modifier) {
    val iniciales = nombre.split(" ").take(2).joinToString("") { it.take(1).uppercase() }
    Box(
        modifier = modifier
            .size(48.dp)
            .background(MaterialTheme.colorScheme.primaryContainer, CircleShape),
        contentAlignment = Alignment.Center
    ) {
        Text(iniciales, style = MaterialTheme.typography.titleMedium)
    }
}
// AvatarIniciales("Tatiana Nela") → "TN"
```

### 3.3 Anillo con degradado (como las historias de Instagram)

```kotlin
val anillo = Brush.sweepGradient(
    listOf(Color(0xFFFFC107), Color(0xFFE91E63), Color(0xFF7B2FBF), Color(0xFFFFC107))
)

Box(
    Modifier
        .size(76.dp)
        .border(BorderStroke(3.dp, anillo), CircleShape)   // anillo de color
        .padding(6.dp)                                       // hueco blanco
        .clip(CircleShape)
) {
    AsyncImage(model = fotoUrl, contentDescription = null, contentScale = ContentScale.Crop)
}
```

- `Brush.sweepGradient` reparte los colores **alrededor** del centro, como las agujas de un reloj. Repite el primer color al final para que no haya salto.
- El `padding` va **después** del `border`: deja un espacio entre el anillo y la foto.

### 3.4 Botón circular y progreso circular

```kotlin
// Botón redondo de "+1"
FilledIconButton(onClick = { vm.sumar() }, modifier = Modifier.size(56.dp)) {
    Icon(Icons.Default.Add, contentDescription = "Sumar uno")
}

// Progreso del pedido en un círculo, con el porcentaje en medio
Box(contentAlignment = Alignment.Center) {
    CircularProgressIndicator(
        progress = { progreso },          // 0f..1f
        modifier = Modifier.size(80.dp),
        strokeWidth = 8.dp,
        trackColor = MaterialTheme.colorScheme.surfaceVariant
    )
    Text("${(progreso * 100).toInt()} %")
}
```

### 3.5 Elementos colocados en círculo: un menú radial

Para poner hijos alrededor de un círculo usamos `Layout`, que te deja **medir y colocar** cada hijo a mano.

![Menú radial: seis botones colocados en un círculo alrededor del botón central, separados 60 grados, el primero arriba](../assets/img/formas-menu-circular.svg)

```kotlin
@Composable
fun EnCirculo(
    radio: Dp,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit
) {
    Layout(content = content, modifier = modifier) { medibles, _ ->
        // 1. Medir cada hijo con el tamaño que quiera
        val hijos = medibles.map { it.measure(Constraints()) }

        // 2. Tamaño total: el círculo más el hijo más grande
        val r = radio.roundToPx()
        val mayor = hijos.maxOfOrNull { maxOf(it.width, it.height) } ?: 0
        val lado = r * 2 + mayor

        // 3. Colocar cada hijo en su ángulo
        layout(lado, lado) {
            val centro = lado / 2
            hijos.forEachIndexed { i, hijo ->
                val angulo = 2 * PI * i / hijos.size - PI / 2      // −90°: el primero arriba
                val x = centro + (r * cos(angulo)).roundToInt() - hijo.width / 2
                val y = centro + (r * sin(angulo)).roundToInt() - hijo.height / 2
                hijo.place(x, y)
            }
        }
    }
}
```

```kotlin
Box(contentAlignment = Alignment.Center) {
    EnCirculo(radio = 96.dp) {
        listOf("🍲", "🥩", "🥗", "🍹", "🍰", "☕").forEach { emoji ->
            Box(
                Modifier.size(52.dp).shadow(4.dp, CircleShape).background(Color.White, CircleShape),
                contentAlignment = Alignment.Center
            ) { Text(emoji, fontSize = 24.sp) }
        }
    }
    FloatingActionButton(onClick = { }, shape = CircleShape) { Text("Menú") }
}
```

Paso a paso:

1. **Medir.** `measure(Constraints())` deja que cada hijo tenga el tamaño que pida.
2. **Tamaño del `Layout`.** El diámetro del círculo (`2r`) más el hijo más grande, para que los de los bordes no se corten.
3. **Ángulo de cada hijo.** Una vuelta completa son `2π` radianes. Con 6 hijos, cada uno va `2π/6` (60°) más allá. Restamos `π/2` (90°) para que el primero quede **arriba** y no a la derecha.
4. **Posición.** `cos` da la `x` y `sin` la `y` sobre el círculo. Restamos la mitad del hijo para centrarlo en ese punto.
5. `place(x, y)` lo coloca. Fuera del círculo, el `FloatingActionButton` queda en el centro gracias al `Box`.

## 4. Sombras

![Tres tipos de sombra: shadow de Material con elevación, dropShadow con color, radio, extensión y desplazamiento, e innerShadow que da efecto hundido](../assets/img/formas-sombras.svg)

### 4.1 La sombra de Material: `Modifier.shadow`

```kotlin
Box(
    Modifier
        .size(120.dp)
        .shadow(elevation = 8.dp, shape = RoundedCornerShape(16.dp))
        .background(Color.White)
)
```

- `elevation`: qué tan "alto" flota el elemento. Más elevación, sombra más grande y difusa.
- Simula una luz que viene de arriba, como pide Material. **Solo** puedes cambiar la elevación (y los colores `ambientColor`/`spotColor` desde Android 9).
- `shadow` también **recorta** el contenido a la forma (`clip = true` si la elevación es mayor que 0).
- En `Card`, `Button` y `Surface` no hace falta: tienen el parámetro `elevation`. Por ejemplo `Card(elevation = CardDefaults.cardElevation(defaultElevation = 6.dp))`.

### 4.2 Sombras a tu gusto: `dropShadow`

`dropShadow` dibuja una sombra **detrás** del elemento, y controlas todo: color, desenfoque, tamaño y posición.

```kotlin
Box(
    Modifier
        .size(200.dp, 120.dp)
        .dropShadow(
            shape = RoundedCornerShape(20.dp),
            shadow = Shadow(
                radius = 16.dp,                       // desenfoque: más alto, más suave
                spread = 2.dp,                        // crece (+) o encoge (−) la sombra
                color = Color(0x66188038),            // verde con transparencia
                offset = DpOffset(x = 0.dp, y = 8.dp) // la mueve: aquí 8 dp hacia abajo
            )
        )
        .background(Color.White, RoundedCornerShape(20.dp))
)
```

| Parámetro de `Shadow` | Qué hace |
|---|---|
| `radius` | Desenfoque. `0.dp` da una sombra dura, de borde nítido |
| `spread` | Agranda la sombra antes de desenfocarla |
| `color` | Color. Pon transparencia (los dos primeros dígitos de `0x66…`) o se verá muy fuerte |
| `brush` | En vez de `color`, un degradado (`Brush.sweepGradient(...)`) para sombras de colores |
| `offset` | Mueve la sombra. `y` positivo = luz desde arriba |
| `alpha` | Opacidad total de la sombra (útil para animarla) |

> **`dropShadow` va antes del `background`.** Es una sombra **detrás**: si la pones después, la pinta encima del fondo.

**Sombra dura** estilo "neobrutalismo" (de moda en apps modernas):

```kotlin
Modifier
    .dropShadow(RoundedCornerShape(12.dp), Shadow(radius = 0.dp, color = Color.Black, offset = DpOffset(6.dp, 6.dp)))
    .background(Color(0xFFFFE082), RoundedCornerShape(12.dp))
    .border(2.dp, Color.Black, RoundedCornerShape(12.dp))
```

**Brillo de color** (como un neón):

```kotlin
Modifier.dropShadow(
    shape = CircleShape,
    shadow = Shadow(radius = 24.dp, spread = 4.dp, brush = Brush.sweepGradient(listOf(Color.Cyan, Color.Magenta, Color.Cyan)))
)
```

### 4.3 Sombra interior: `innerShadow`

`innerShadow` dibuja la sombra **dentro** del borde, encima del fondo. El elemento parece **hundido**, como un botón presionado o un campo grabado en la superficie.

```kotlin
Box(
    Modifier
        .size(200.dp, 64.dp)
        .background(Color(0xFFF1F4F2), RoundedCornerShape(32.dp))   // 1.º el fondo
        .innerShadow(                                                // 2.º la sombra interior
            shape = RoundedCornerShape(32.dp),
            shadow = Shadow(
                radius = 8.dp,
                spread = 2.dp,
                color = Color(0x33000000),
                offset = DpOffset(x = 3.dp, y = 3.dp)
            )
        ),
    contentAlignment = Alignment.Center
) { Text("Buscar plato…") }
```

Aquí el orden es **al revés** que con `dropShadow`: primero el fondo, después la sombra interior. Si la pones antes, el fondo la tapa.

### 4.4 Botón que se "hunde" al tocarlo

Juntando las dos: en reposo tiene sombra exterior (flota); al presionar, la exterior desaparece y aparece la interior (se hunde).

```kotlin
@Composable
fun BotonHundible(texto: String, onClick: () -> Unit) {
    val interaccion = remember { MutableInteractionSource() }
    val presionado by interaccion.collectIsPressedAsState()

    val exterior by animateFloatAsState(if (presionado) 0f else 1f, label = "exterior")
    val interior by animateFloatAsState(if (presionado) 1f else 0f, label = "interior")
    val forma = RoundedCornerShape(24.dp)

    Box(
        Modifier
            .clickable(interaccion, indication = null, onClick = onClick)
            .dropShadow(forma, Shadow(radius = 12.dp, color = Color(0x40000000), offset = DpOffset(0.dp, 6.dp), alpha = exterior))
            .background(Color(0xFFE8F7EE), forma)
            .innerShadow(forma, Shadow(radius = 6.dp, color = Color(0x55000000), offset = DpOffset(2.dp, 3.dp), alpha = interior))
            .padding(horizontal = 32.dp, vertical = 16.dp)
    ) { Text(texto) }
}
```

- `MutableInteractionSource` + `collectIsPressedAsState()`: te dice si el dedo está encima, sin escribir gestos.
- `indication = null` quita la onda gris normal: el efecto ahora es la sombra.
- `animateFloatAsState` anima el `alpha` de cada sombra entre 0 y 1 ([Animaciones](19-animaciones-compose.md)).

## 5. Recortes

Recortar = **ocultar lo que se sale** de una forma.

![Recortes: imagen recortada en hexágono, ticket con muescas, clipToBounds que oculta lo que se sale, y una capa oscura con un agujero circular que resalta un botón](../assets/img/formas-recortes.svg)

### 5.1 `clip`: recortar a una forma

```kotlin
Image(
    painter = painterResource(R.drawable.ajiaco),
    contentDescription = "Ajiaco",
    contentScale = ContentScale.Crop,
    modifier = Modifier.size(120.dp).clip(Hexagono)     // la forma del punto 2.2
)
```

Funciona con cualquier `Shape`: `CircleShape`, `FormaTicket(12.dp)`, `CutCornerShape`…

### 5.2 `clipToBounds`: que nada se salga del recuadro

Por defecto, si un hijo es más grande que su contenedor (o lo mueves con `offset`), **se ve fuera**. `clipToBounds()` lo corta al rectángulo:

```kotlin
Box(
    Modifier.size(200.dp, 120.dp).clipToBounds().background(Color(0xFFE7EEF2))
) {
    Text("Este texto es larguísimo y no cabe en la caja", Modifier.offset(x = 40.dp).wrapContentWidth(unbounded = true))
}
```

Úsalo en carruseles, mapas y lienzos de dibujo, donde lo de dentro se mueve.

### 5.3 Recortar con `graphicsLayer` (más rápido si animas)

```kotlin
Modifier.graphicsLayer {
    shape = RoundedCornerShape(24.dp)
    clip = true
    scaleX = escala          // puedes animar escala, giro y transparencia aquí mismo
    scaleY = escala
}
```

`graphicsLayer` pone el contenido en una **capa propia**. Cambiar sus valores (escala, giro, `alpha`) no obliga a volver a medir ni a dibujar el contenido: es lo más eficiente para animaciones.

### 5.4 Un agujero en una capa: resaltar un botón

Para un tutorial tipo "toca aquí para tu primer pedido": oscurecemos toda la pantalla menos un círculo.

```kotlin
@Composable
fun Resaltar(centro: Offset, radio: Dp, onCerrar: () -> Unit) {
    Box(
        Modifier
            .fillMaxSize()
            .graphicsLayer { compositingStrategy = CompositingStrategy.Offscreen }   // 1
            .drawBehind {
                drawRect(Color.Black.copy(alpha = 0.7f))                             // 2
                drawCircle(
                    color = Color.Transparent,
                    radius = radio.toPx(),
                    center = centro,
                    blendMode = BlendMode.Clear                                      // 3
                )
            }
            .clickable(onClick = onCerrar)
    ) {
        Text(
            "Toca aquí para crear tu primer pedido",
            color = Color.White,
            modifier = Modifier.align(Alignment.Center)
        )
    }
}
```

1. `CompositingStrategy.Offscreen` dibuja la capa aparte. Sin esto, el "borrado" haría un agujero hasta el fondo negro de la ventana.
2. Pinta todo de negro al 70 %.
3. `BlendMode.Clear` **borra** los píxeles donde dibuja el círculo: queda un agujero por el que se ve el botón.

Para saber dónde está el botón, guarda su posición con `Modifier.onGloballyPositioned { coords -> centro = coords.boundsInRoot().center }`.

## 6. Mover un elemento con el dedo

Antes de "arrastrar y soltar" entre zonas, lo más simple: que algo **siga al dedo**. Ejemplo: una pegatina de "¡Nuevo!" que el usuario coloca donde quiera sobre la foto del plato.

```kotlin
@Composable
fun PegatinaMovible() {
    var posicion by remember { mutableStateOf(Offset.Zero) }

    Box(Modifier.size(300.dp).clipToBounds().background(Color(0xFFF1F4F2))) {
        Text(
            "¡Nuevo!",
            color = Color.White,
            modifier = Modifier
                .offset { IntOffset(posicion.x.roundToInt(), posicion.y.roundToInt()) }   // 1
                .shadow(6.dp, CircleShape)
                .background(Color(0xFFC5221F), CircleShape)
                .padding(16.dp)
                .pointerInput(Unit) {
                    detectDragGestures { cambio, arrastre ->                              // 2
                        cambio.consume()                                                  // 3
                        posicion += arrastre                                              // 4
                    }
                }
        )
    }
}
```

1. `offset { }` (la versión con lambda) mueve el elemento **sin** recomponer: lee la posición solo al colocar. Es la forma rápida.
2. `detectDragGestures` avisa muchas veces por segundo mientras mueves el dedo.
3. `consume()`: "este gesto es mío", para que una lista de fondo no haga scroll a la vez.
4. `arrastre` es cuánto se movió el dedo desde el aviso anterior. Lo sumamos a la posición.

> Si debe quedarse dentro de la caja, limita la posición: `posicion = (posicion + arrastre).let { Offset(it.x.coerceIn(0f, maxX), it.y.coerceIn(0f, maxY)) }`.

Esto sirve para mover cosas **dentro** de un mismo componente. Para llevar un dato de una zona a otra (y poder soltarlo, incluso en otra app) se usa arrastrar y soltar.

## 7. Arrastrar y soltar (*drag and drop*)

![Arrastrar y soltar: la tarjeta del pedido es el origen (dragAndDropSource), al mantenerla presionada se arrastra una copia; la columna En cocina es el destino (dragAndDropTarget), se resalta al entrar y en onDrop lee el id y mueve el pedido](../assets/img/formas-drag-drop.svg)

Hay dos piezas:

| Pieza | Modificador | Qué hace |
|---|---|---|
| **Origen** (lo que arrastras) | `Modifier.dragAndDropSource { … }` | Al mantenerlo presionado y moverlo, empieza el arrastre y dice **qué dato** lleva |
| **Destino** (donde sueltas) | `Modifier.dragAndDropTarget(…)` | Decide si acepta el dato y qué hacer al soltarlo |

El dato viaja dentro de un **`ClipData`**, el mismo "sobre" que usa el portapapeles de Android. Por eso también funciona entre apps distintas.

### 7.1 El origen

```kotlin
Card(
    modifier = Modifier.dragAndDropSource { _ ->
        DragAndDropTransferData(
            clipData = ClipData.newPlainText("pedido", pedido.id.toString())
        )
    }
) {
    Text("Mesa ${pedido.mesa} · ${pedido.plato}", Modifier.padding(16.dp))
}
```

- El lambda devuelve **qué se lleva**: aquí, el id del pedido como texto.
- Mantén presionada la tarjeta y muévela: Android dibuja una **copia** semitransparente que sigue al dedo. La tarjeta original no se mueve.
- Pasa **ids**, no objetos: el `ClipData` lleva texto, y el destino buscará el resto en el ViewModel.
- Si Android Studio te pide `@OptIn(ExperimentalFoundationApi::class)`, añádelo a la función.

> Para arrastrar **a otra app** (por ejemplo, el texto del pedido a WhatsApp en pantalla dividida), añade `flags = View.DRAG_FLAG_GLOBAL` a `DragAndDropTransferData`.

### 7.2 El destino

```kotlin
@Composable
fun ColumnaDestino(
    titulo: String,
    onSoltar: (Long) -> Unit,
    content: @Composable ColumnScope.() -> Unit
) {
    var resaltada by remember { mutableStateOf(false) }
    val soltar by rememberUpdatedState(onSoltar)

    val destino = remember {
        object : DragAndDropTarget {
            override fun onEntered(event: DragAndDropEvent) { resaltada = true }
            override fun onExited(event: DragAndDropEvent) { resaltada = false }
            override fun onEnded(event: DragAndDropEvent) { resaltada = false }

            override fun onDrop(event: DragAndDropEvent): Boolean {
                val texto = event.toAndroidDragEvent().clipData.getItemAt(0).text.toString()
                val id = texto.toLongOrNull() ?: return false     // no es un pedido: rechazar
                soltar(id)
                return true                                         // aceptado
            }
        }
    }

    Column(
        Modifier
            .width(260.dp)
            .fillMaxHeight()
            .background(
                if (resaltada) Color(0xFFE8F7EE) else Color(0xFFF1F4F2),
                RoundedCornerShape(16.dp)
            )
            .border(
                2.dp,
                if (resaltada) Color(0xFF188038) else Color.Transparent,
                RoundedCornerShape(16.dp)
            )
            .dragAndDropTarget(
                shouldStartDragAndDrop = { event ->
                    event.mimeTypes().contains(ClipDescription.MIMETYPE_TEXT_PLAIN)
                },
                target = destino
            )
            .padding(12.dp)
    ) {
        Text(titulo, style = MaterialTheme.typography.titleMedium)
        Spacer(Modifier.height(8.dp))
        content()
    }
}
```

Paso a paso:

1. **`shouldStartDragAndDrop`**: cuando empieza **cualquier** arrastre, cada destino decide si le interesa. Aquí solo acepta texto (`MIMETYPE_TEXT_PLAIN`). Si devuelve `false`, este destino ignora ese arrastre.
2. **`onEntered` / `onExited`**: el dedo entra o sale de la columna. Cambiamos `resaltada` para pintar el borde verde: así el usuario sabe dónde va a caer.
3. **`onDrop`**: el usuario soltó encima. Sacamos el texto del `ClipData`, lo convertimos a id y llamamos a `soltar`. Devolver `true` = "lo acepté"; `false` = "no es para mí".
4. **`onEnded`**: el arrastre terminó (aquí o en otro sitio). Quitamos el resaltado.
5. **`remember { object : DragAndDropTarget { … } }`**: el objeto se crea una sola vez. Por eso usamos `rememberUpdatedState(onSoltar)`: si la función cambia, el objeto usa siempre la última.

Imports clave: `android.content.ClipData`, `android.content.ClipDescription`, `androidx.compose.foundation.draganddrop.dragAndDropSource`, `androidx.compose.foundation.draganddrop.dragAndDropTarget`, `androidx.compose.ui.draganddrop.DragAndDropEvent`, `DragAndDropTarget`, `DragAndDropTransferData`, `mimeTypes`, `toAndroidDragEvent`.

### 7.3 Recibir de otra app

Si el dato viene de otra app (una foto desde la galería en pantalla dividida), pide permiso a la Activity antes de leerlo:

```kotlin
override fun onDrop(event: DragAndDropEvent): Boolean {
    val permiso = activity.requestDragAndDropPermissions(event.toAndroidDragEvent())
    val uri = event.toAndroidDragEvent().clipData.getItemAt(0).uri
    // … leer la imagen con contentResolver
    permiso?.release()
    return true
}
```

> **Accesibilidad.** Arrastrar es difícil para quien usa TalkBack o tiene poca movilidad. Ofrece siempre otra forma de hacer lo mismo: por ejemplo, un menú "Mover a…" en cada tarjeta (lo hacemos en el proyecto).

## 8. Proyecto: tablero de cocina de TatisNela

Un tablero con tres columnas (**Pendiente**, **En cocina**, **Listo**). Cada pedido es un **ticket** con sombra, con el **avatar circular** del mesero. Lo arrastras de una columna a otra, o lo mueves con el menú "Mover a…".

![Boceto del tablero: tres columnas Pendiente, En cocina y Listo con tickets de pedidos; un ticket se está arrastrando hacia En cocina, que aparece resaltada](../assets/img/formas-tablero-cocina.svg)

### Modelo y ViewModel

```kotlin
enum class EstadoPedido(val titulo: String) {
    PENDIENTE("Pendiente"), COCINA("En cocina"), LISTO("Listo")
}

data class PedidoCocina(
    val id: Long,
    val mesa: Int,
    val plato: String,
    val mesero: String,
    val estado: EstadoPedido = EstadoPedido.PENDIENTE
)

class CocinaViewModel : ViewModel() {

    private val _pedidos = MutableStateFlow(
        listOf(
            PedidoCocina(1, 4, "2 × Ajiaco", "Tatiana Nela"),
            PedidoCocina(2, 7, "Bandeja paisa", "Luis Gómez"),
            PedidoCocina(3, 2, "Sancocho", "Ana Ruiz", EstadoPedido.COCINA),
            PedidoCocina(4, 9, "Limonada de coco", "Luis Gómez", EstadoPedido.LISTO)
        )
    )
    val pedidos: StateFlow<List<PedidoCocina>> = _pedidos.asStateFlow()

    fun mover(id: Long, a: EstadoPedido) {
        _pedidos.update { lista ->
            lista.map { if (it.id == id) it.copy(estado = a) else it }
        }
    }
}
```

En tu app real, `mover` actualizaría Room ([Room](05-room.md)) y la lista vendría de un `Flow` de la base de datos.

### El ticket (origen del arrastre)

```kotlin
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun TicketPedido(pedido: PedidoCocina, onMover: (EstadoPedido) -> Unit) {
    val forma = FormaTicket(10.dp)
    var menuAbierto by remember { mutableStateOf(false) }

    Box(
        Modifier
            .fillMaxWidth()
            .padding(vertical = 6.dp)
            .dropShadow(forma, Shadow(radius = 10.dp, color = Color(0x33000000), offset = DpOffset(0.dp, 4.dp)))
            .background(Color.White, forma)
            .dragAndDropSource { _ ->
                DragAndDropTransferData(ClipData.newPlainText("pedido", pedido.id.toString()))
            }
            .padding(horizontal = 20.dp, vertical = 14.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            AvatarIniciales(pedido.mesero, Modifier.size(36.dp))
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("Mesa ${pedido.mesa}", style = MaterialTheme.typography.labelLarge)
                Text(pedido.plato, style = MaterialTheme.typography.bodyLarge)
            }
            Box {
                IconButton(onClick = { menuAbierto = true }) {
                    Icon(Icons.Default.MoreVert, contentDescription = "Mover pedido de la mesa ${pedido.mesa}")
                }
                DropdownMenu(expanded = menuAbierto, onDismissRequest = { menuAbierto = false }) {
                    EstadoPedido.entries.filter { it != pedido.estado }.forEach { destino ->
                        DropdownMenuItem(
                            text = { Text("Mover a ${destino.titulo}") },
                            onClick = { menuAbierto = false; onMover(destino) }
                        )
                    }
                }
            }
        }
    }
}
```

Fíjate en el orden: `dropShadow` → `background` → `dragAndDropSource` → `padding`. La sombra queda detrás del ticket con muescas, y el área que se arrastra es el ticket entero.

> `AvatarIniciales` hace `modifier.size(48.dp)`. Como el tamaño que llega de fuera va **primero** en la cadena, `Modifier.size(36.dp)` gana: el primer `size` es el que manda. Otra vez el orden de los modificadores.

### La pantalla

```kotlin
@Composable
fun TableroCocinaScreen(vm: CocinaViewModel = viewModel()) {
    val pedidos by vm.pedidos.collectAsStateWithLifecycle()

    Row(
        Modifier
            .fillMaxSize()
            .horizontalScroll(rememberScrollState())
            .padding(16.dp),
        horizontalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        EstadoPedido.entries.forEach { estado ->
            val deEstaColumna = pedidos.filter { it.estado == estado }
            ColumnaDestino(
                titulo = "${estado.titulo} (${deEstaColumna.size})",
                onSoltar = { id -> vm.mover(id, estado) }
            ) {
                LazyColumn {
                    items(deEstaColumna, key = { it.id }) { pedido ->
                        TicketPedido(
                            pedido = pedido,
                            onMover = { destino -> vm.mover(pedido.id, destino) }
                        )
                    }
                }
            }
        }
    }
}
```

- Cada columna es un destino; al soltar, llama a `vm.mover(id, estado)` con **su** estado.
- El ViewModel cambia la lista; Compose vuelve a dibujar y el ticket aparece en la nueva columna.
- `key = { it.id }` en `items`: Compose sabe qué ticket es cuál y no se confunde al moverlos. Si añades `Modifier.animateItem()` al ticket, entra y sale con animación.
- `horizontalScroll`: en el teléfono las columnas no caben; se desliza de lado. En tablet se ven las tres.

Prueba final:

1. Mantén presionado el ticket "Mesa 4" y arrástralo a **En cocina**: la columna se pone verde al entrar y el ticket aparece allí al soltar.
2. Arrástralo fuera de las columnas y suelta: no pasa nada (ningún destino lo aceptó).
3. Usa el menú ⋮ → "Mover a Listo": funciona sin arrastrar.
4. Gira el teléfono: los pedidos siguen donde los dejaste (están en el ViewModel).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Esquinas redondeadas | `RoundedCornerShape(16.dp)` |
| Círculo o pastilla | `CircleShape` / `RoundedCornerShape(50)` |
| Esquinas cortadas | `CutCornerShape(12.dp)` |
| Forma propia con líneas | `GenericShape { size, _ -> moveTo; lineTo; close() }` |
| Forma propia con curvas | `class X : Shape { createOutline(...) = Outline.Generic(path) }` |
| Fondo con forma | `Modifier.background(color, forma)` |
| Recortar contenido | `Modifier.clip(forma)` |
| Que nada se salga | `Modifier.clipToBounds()` |
| Borde con degradado | `Modifier.border(BorderStroke(3.dp, Brush.sweepGradient(...)), CircleShape)` |
| Hijos en círculo | `Layout { … place(centro + r·cos, centro + r·sin) }` |
| Sombra de Material | `Modifier.shadow(8.dp, forma)` o `elevation` del componente |
| Sombra de color / dura / desplazada | `Modifier.dropShadow(forma, Shadow(radius, spread, color, offset))` (antes del fondo) |
| Efecto hundido | `Modifier.innerShadow(forma, Shadow(...))` (después del fondo) |
| Agujero en una capa | `graphicsLayer(Offscreen)` + `drawCircle(blendMode = BlendMode.Clear)` |
| Seguir al dedo | `offset { }` + `pointerInput { detectDragGestures { … } }` |
| Arrastrar un dato | `Modifier.dragAndDropSource { DragAndDropTransferData(ClipData…) }` |
| Recibir al soltar | `Modifier.dragAndDropTarget(shouldStartDragAndDrop, target)` |

## Errores comunes

| Problema | Causa |
|---|---|
| El fondo no es redondo | Pusiste `background` antes de `clip`. Usa `background(color, forma)` o recorta primero |
| El color no llena el margen | `padding` va antes de `background`. Cambia el orden |
| La foto circular sale ovalada | El tamaño no es cuadrado. Usa `size(64.dp)` y no `size(64.dp, 48.dp)` |
| La foto deja bandas vacías dentro del círculo | Falta `contentScale = ContentScale.Crop` |
| La sombra no se ve | La pusiste después de `background` (con `dropShadow`) o el elemento no tiene fondo |
| La sombra interior no se ve | `innerShadow` va **después** del `background` |
| `dropShadow` sale en rojo | Tu versión de Compose es antigua. Actualiza el BOM |
| La sombra sale cuadrada en un botón redondo | No le pasaste la forma: `shadow(8.dp, CircleShape)` |
| El efecto de toque (onda) se sale de la forma | Pon `clip(forma)` antes de `clickable` |
| El agujero de la capa se ve negro | Falta `compositingStrategy = CompositingStrategy.Offscreen` |
| Al mover la pegatina, la lista hace scroll | Falta `cambio.consume()` |
| No empieza el arrastre | Hay que **mantener presionado** y luego mover. Un toque rápido no lo inicia |
| `onDrop` nunca se llama | `shouldStartDragAndDrop` devuelve `false` (tipo MIME distinto) o el destino no tiene tamaño |
| La columna se queda verde | Falta quitar el resaltado en `onEnded` |
| Se mueve el pedido equivocado | Las tarjetas de `LazyColumn` no tienen `key` |

## Ejercicios

1. **Orden.** Escribe los ejemplos A y B del punto 1 y comprueba la diferencia. Haz lo mismo con `clip` antes y después de `background`.
2. **Formas.** Crea una tarjeta con `RoundedCornerShape` solo arriba, un chip con `CutCornerShape` y una insignia `Hexagono` con "Hoy".
3. **Ticket.** Cambia `FormaTicket` para que las muescas estén arriba y abajo (en el centro horizontal) en vez de a los lados.
4. **Avatar.** Haz un avatar con foto (`AsyncImage`) y anillo `sweepGradient`. Si la URL falla, muestra `AvatarIniciales`.
5. **Menú radial.** Usa `EnCirculo` con 8 categorías y anima su `radio` de 0 a 96 dp al tocar el botón central.
6. **Sombras.** Haz tres tarjetas iguales: una con `shadow`, una con `dropShadow` verde suave y una con sombra dura negra. Luego el `BotonHundible`.
7. **Resaltar.** Muestra la capa con agujero sobre el botón "Nuevo pedido" la primera vez que se abre la app (guarda en DataStore que ya se vio, ver [DataStore](06-datastore.md)).
8. **Proyecto.** Monta el tablero de cocina. Añade una cuarta columna "Entregado" y `Modifier.animateItem()` a los tickets.

## Fuentes

- [Formas en Compose (`Shape`, `clip`)](https://developer.android.com/develop/ui/compose/graphics/draw/shapes)
- [Sombras en Compose (`shadow`, `dropShadow`, `innerShadow`)](https://developer.android.com/develop/ui/compose/graphics/draw/shadows)
- [Modificadores gráficos (`clip`, `graphicsLayer`, `CompositingStrategy`)](https://developer.android.com/develop/ui/compose/graphics/draw/modifiers)
- [Orden de los modificadores](https://developer.android.com/develop/ui/compose/modifiers#order-modifier-matters)
- [Layouts personalizados (`Layout`)](https://developer.android.com/develop/ui/compose/layouts/custom)
- [Arrastrar (`detectDragGestures`, `draggable`)](https://developer.android.com/develop/ui/compose/touch-input/pointer-input/drag-swipe-fling)
- [Arrastrar y soltar en Compose](https://developer.android.com/develop/ui/compose/touch-input/user-interactions/drag-and-drop)
