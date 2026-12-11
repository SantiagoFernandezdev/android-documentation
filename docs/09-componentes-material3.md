# Componentes de Material 3 en Compose

> Campos de texto, checkbox, radios, selects (dropdown), botones y switch, con ejemplos de tu app de cocina. Al final, un formulario completo de "Nuevo pedido" conectado a un ViewModel.
> Revisado contra la documentación oficial el 18 de octubre de 2026. Acciones del teclado con `TextFieldState` (punto 1.6): 11 de diciembre de 2026.

Dependencia: `androidx.compose.material3:material3`, que ya tienes con tu Compose BOM. No hay que agregar nada.

Todos los imports son de `androidx.compose.material3.*` salvo que se diga otra cosa.

---

## 0. La regla de todos los componentes: el estado es tuyo

Ningún componente de Material guarda su propio valor. Tú le das el valor y él te avisa cuando el usuario quiere cambiarlo:

```kotlin
var activo by remember { mutableStateOf(false) }

Switch(
    checked = activo,                  // 1. lo que se muestra
    onCheckedChange = { activo = it }  // 2. el usuario lo tocó → tú decides si cambia
)
```

Si te olvidas de actualizar el estado en el `on...Change`, el switch **no se mueve**. Es la causa número uno de "mi componente no funciona".

En una app real, ese estado vive en el **ViewModel** (ver [02-viewmodel.md](02-viewmodel.md)) y el componente recibe `valor` + `onCambio`. Los ejemplos de abajo usan `remember` para que sean cortos; el punto 8 lo conecta al ViewModel.

Imports de `remember` y `by`: `androidx.compose.runtime.getValue`, `setValue`, `mutableStateOf`, `remember`.

> **Sobre los íconos (`Icons.Default.Add`, `Icons.Default.Clear`…):** en versiones recientes, Material 3 ya no trae la librería de íconos incluida. Si `Icons` sale en rojo, agrega `implementation("androidx.compose.material:material-icons-core")` (sin versión: la pone el BOM), o usa tus propios drawables con `painterResource(R.drawable.x)`, como ya haces con `R.drawable.back`.

---

## 1. Campos de texto: `OutlinedTextField` y `TextField`

| Componente | Aspecto |
|---|---|
| `TextField` | Fondo relleno, línea abajo |
| `OutlinedTextField` | Solo borde alrededor. Más usado en formularios |

Los dos aceptan exactamente los mismos parámetros.

### 1.1 Básico

```kotlin
var mesa by remember { mutableStateOf("") }

OutlinedTextField(
    value = mesa,
    onValueChange = { mesa = it },
    label = { Text("Mesa") },
    placeholder = { Text("Ej: Mesa 3") },
    singleLine = true,
    modifier = Modifier.fillMaxWidth()
)
```

- `label`: el título. Sube a la línea del borde cuando escribes.
- `placeholder`: texto gris que se ve solo cuando está vacío.
- `singleLine = true`: una sola línea; Enter no hace salto de línea. Para textos largos: `minLines = 3` o `maxLines = 5`.

### 1.2 Íconos, ayuda y errores

```kotlin
var precio by remember { mutableStateOf("") }
val precioInvalido = precio.isNotEmpty() && precio.toDoubleOrNull() == null

OutlinedTextField(
    value = precio,
    onValueChange = { precio = it },
    label = { Text("Precio") },
    prefix = { Text("$") },
    leadingIcon = { Icon(Icons.Default.ShoppingCart, contentDescription = null) },
    trailingIcon = {
        if (precio.isNotEmpty()) {
            IconButton(onClick = { precio = "" }) {
                Icon(Icons.Default.Clear, contentDescription = "Borrar")
            }
        }
    },
    isError = precioInvalido,
    supportingText = {
        if (precioInvalido) Text("Escribe solo números") else Text("Sin IVA")
    },
    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
    singleLine = true
)
```

- `prefix` / `suffix`: texto fijo antes o después (`$`, `kg`, `min`).
- `leadingIcon` / `trailingIcon`: íconos dentro del campo. `Icons.Default.*` viene de `androidx.compose.material.icons` (ver la nota del punto 0).
- `isError = true`: pinta el campo en rojo.
- `supportingText`: texto pequeño debajo (ayuda o error).
- `keyboardOptions` (import `androidx.compose.foundation.text.KeyboardOptions`): qué teclado aparece.

| `KeyboardType` | Teclado |
|---|---|
| `Text` | Normal |
| `Number` | Solo números |
| `Decimal` | Números con punto/coma |
| `Phone` | Teléfono |
| `Email` | Con `@` a mano |
| `Password` | Sin sugerencias |

### 1.3 El botón "Siguiente" o "Listo" del teclado

Esta es la forma con `value` + `onValueChange` (usa `keyboardActions`). Si tu campo usa `state = …` (`TextFieldState`), el parámetro se llama distinto: míralo en el punto 1.6.

```kotlin
val focusManager = LocalFocusManager.current

OutlinedTextField(
    value = mesa,
    onValueChange = { mesa = it },
    label = { Text("Mesa") },
    singleLine = true,
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
    keyboardActions = KeyboardActions(onNext = { focusManager.moveFocus(FocusDirection.Down) })
)

OutlinedTextField(
    value = notas,
    onValueChange = { notas = it },
    label = { Text("Notas") },
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
    keyboardActions = KeyboardActions(onDone = { focusManager.clearFocus() })   // cierra el teclado
)
```

### 1.4 Contraseña

```kotlin
var clave by remember { mutableStateOf("") }
var verClave by remember { mutableStateOf(false) }

OutlinedTextField(
    value = clave,
    onValueChange = { clave = it },
    label = { Text("Contraseña") },
    singleLine = true,
    visualTransformation = if (verClave) VisualTransformation.None else PasswordVisualTransformation(),
    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
    trailingIcon = {
        TextButton(onClick = { verClave = !verClave }) { Text(if (verClave) "Ocultar" else "Ver") }
    }
)
```

Existe también `OutlinedSecureTextField`, ya preparado para contraseñas, pero funciona con la versión "state" del punto 1.5.

### 1.5 La versión nueva: `TextFieldState`

La documentación oficial **recomienda** ahora los campos basados en estado. En vez de `value` + `onValueChange`, le das un objeto que guarda el texto:

```kotlin
val nombre = rememberTextFieldState()

OutlinedTextField(
    state = nombre,
    label = { Text("Nombre del plato") },
    lineLimits = TextFieldLineLimits.SingleLine
)

// Leer el texto:
Text("Escribiste: ${nombre.text}")
```

- Sobrevive a la rotación sola (no necesita `rememberSaveable`).
- `lineLimits` reemplaza a `singleLine` / `maxLines`.
- En un ViewModel: `val nombre = TextFieldState()` como propiedad, y la pantalla hace `OutlinedTextField(state = vm.nombre)`.

Cuál usar: los dos funcionan. La forma `value` + `onValueChange` es la que vas a ver en casi todos los tutoriales y la que encaja directo con tu `UiState`. La de `state` es la nueva. Si Android Studio no encuentra `rememberTextFieldState` o el parámetro `state`, tu versión de Material 3 es anterior; sigue con `value`.

### 1.6 Acciones del teclado con `TextFieldState`

Con la versión `state`, **no existe** `keyboardActions = KeyboardActions(onDone = …)`. En su lugar hay **un solo** parámetro: `onKeyboardAction`.

| | Con `value` + `onValueChange` | Con `state` (`TextFieldState`) |
|---|---|---|
| Qué botón muestra el teclado | `keyboardOptions = KeyboardOptions(imeAction = …)` | **Igual** |
| Qué pasa al pulsarlo | `keyboardActions = KeyboardActions(onDone = { … }, onSearch = { … })` | `onKeyboardAction = { accionPorDefecto -> … }` |
| Una línea | `singleLine = true` | `lineLimits = TextFieldLineLimits.SingleLine` |

#### Cómo funciona

`onKeyboardAction` recibe un `KeyboardActionHandler`, una interfaz con una sola función:

```kotlin
fun interface KeyboardActionHandler {
    fun onKeyboardAction(performDefaultAction: () -> Unit)
}
```

Como es `fun interface`, la escribes como lambda. El parámetro (`performDefaultAction`, o `it` si no le pones nombre) es **lo que el campo habría hecho solo**. Tú decides si llamarlo:

```kotlin
import androidx.compose.foundation.text.input.TextFieldLineLimits
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.ImeAction

val mesa = rememberTextFieldState()

OutlinedTextField(
    state = mesa,
    label = { Text("Mesa") },
    lineLimits = TextFieldLineLimits.SingleLine,
    keyboardOptions = KeyboardOptions(
        keyboardType = KeyboardType.Number,
        imeAction = ImeAction.Next                 // el teclado muestra "Siguiente"
    ),
    onKeyboardAction = { accionPorDefecto ->
        guardarMesa(mesa.text.toString())
        accionPorDefecto()                         // y además pasa al siguiente campo
    }
)
```

Qué hace la **acción por defecto** de cada `ImeAction`:

| `imeAction` | Botón del teclado | Acción por defecto |
|---|---|---|
| `ImeAction.Next` | Siguiente → | Mueve el foco al **siguiente** campo |
| `ImeAction.Previous` | Anterior ← | Mueve el foco al **anterior** |
| `ImeAction.Done` | Listo ✓ | **Cierra** el teclado |
| `ImeAction.Search` | Lupa 🔍 | **Nada** |
| `ImeAction.Go` / `ImeAction.Send` | Ir / Enviar | **Nada** |

Cosas que hay que saber:

- **Un campo, una acción.** El teclado muestra **un** botón, el de `imeAction`, así que `onKeyboardAction` no necesita saber cuál fue: es siempre ese.
- **Si pasas `onKeyboardAction`, reemplazas lo de por defecto.** Con `ImeAction.Done`, si no llamas a `accionPorDefecto()`, el teclado **no** se cierra.
- **Si no pasas `onKeyboardAction`** (o lo dejas en `null`), el campo hace la acción por defecto solo.
- Con **Search, Go y Send** no hay acción por defecto. Si quieres cerrar el teclado, hazlo tú:
  ```kotlin
  val teclado = LocalSoftwareKeyboardController.current
  // …
  onKeyboardAction = {
      viewModel.buscar()
      teclado?.hide()
  }
  ```
- **Enter de un teclado físico**: en un campo de **una línea** (`TextFieldLineLimits.SingleLine`), Enter también llama a `onKeyboardAction`. En un campo de varias líneas, Enter solo hace un salto de línea.

#### Tu buscador de Pokémon

En `Pokedex2` lo tienes así, y está bien:

```kotlin
OutlinedTextField(
    state = state,
    lineLimits = TextFieldLineLimits.SingleLine,
    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
    onKeyboardAction = {
        onDone()
        it()            // la acción por defecto de Done: cerrar el teclado
    }
)
```

Para un buscador queda mejor `ImeAction.Search`: el teclado muestra la **lupa**. Como Search no cierra el teclado, lo cierras tú:

```kotlin
@Composable
fun MainFilter(
    state: TextFieldState,
    onBuscar: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val teclado = LocalSoftwareKeyboardController.current

    OutlinedTextField(
        state = state,
        modifier = modifier.fillMaxWidth().padding(20.dp),
        label = { Text("Buscar Pokémon por ID o nombre") },
        lineLimits = TextFieldLineLimits.SingleLine,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
        onKeyboardAction = {
            onBuscar()
            teclado?.hide()
        }
    )
}
```

#### Un formulario: Siguiente, Siguiente, Listo

```kotlin
val nombre = rememberTextFieldState()
val mesa = rememberTextFieldState()
val notas = rememberTextFieldState()

Column {
    OutlinedTextField(
        state = nombre,
        label = { Text("Nombre") },
        lineLimits = TextFieldLineLimits.SingleLine,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next)
        // sin onKeyboardAction: la acción por defecto ya pasa al siguiente
    )
    OutlinedTextField(
        state = mesa,
        label = { Text("Mesa") },
        lineLimits = TextFieldLineLimits.SingleLine,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number, imeAction = ImeAction.Next)
    )
    OutlinedTextField(
        state = notas,
        label = { Text("Notas") },
        lineLimits = TextFieldLineLimits.SingleLine,
        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
        onKeyboardAction = { cerrarTeclado ->
            viewModel.guardar(nombre.text.toString(), mesa.text.toString(), notas.text.toString())
            cerrarTeclado()
        }
    )
}
```

#### Teclas físicas: `onPreviewKeyEvent`

`onKeyboardAction` solo se entera del **botón de acción** (y de Enter). Para otras teclas de un **teclado físico** (Esc, flechas, Ctrl+algo) usa el modificador `onPreviewKeyEvent`:

```kotlin
import androidx.compose.ui.input.key.*

OutlinedTextField(
    state = buscar,
    modifier = Modifier.onPreviewKeyEvent { evento ->
        if (evento.type == KeyEventType.KeyDown && evento.key == Key.Escape) {
            buscar.clearText()
            true            // ya la manejé
        } else {
            false           // que el campo la reciba normal
        }
    },
    lineLimits = TextFieldLineLimits.SingleLine
)
```

- Filtra por `KeyEventType.KeyDown`; si no, la tecla llega dos veces (al bajar y al subir).
- El **teclado en pantalla** casi nunca manda eventos de tecla, así que esto es para teclados físicos (Bluetooth, tablet con funda, Chromebook, el teclado del computador en el emulador).
- Para leer o cambiar el texto del estado: `state.text`, `state.clearText()`, `state.setTextAndPlaceCursorAtEnd("pikachu")`, o `state.edit { append("!") }`.

#### Con sonido

Para que suene el "Enter" del sistema al buscar:

```kotlin
val view = LocalView.current
val audio = remember { view.context.getSystemService(AudioManager::class.java) }

onKeyboardAction = {
    audio.playSoundEffect(AudioManager.FX_KEYPRESS_RETURN)   // respeta "Sonidos al tocar"
    onBuscar()
    teclado?.hide()
}
```

Todo sobre estos sonidos (clic, Enter, borrar, inválido, atrás, navegación) y el buscador de Pokémon completo con sonidos está en [Sonidos del sistema](71-sonidos-sistema.md).

---

## 2. Checkbox

### 2.1 Un checkbox con su texto

```kotlin
var paraLlevar by remember { mutableStateOf(false) }

Row(
    modifier = Modifier
        .fillMaxWidth()
        .toggleable(
            value = paraLlevar,
            onValueChange = { paraLlevar = it },
            role = Role.Checkbox
        )
        .padding(8.dp),
    verticalAlignment = Alignment.CenterVertically
) {
    Checkbox(checked = paraLlevar, onCheckedChange = null)
    Spacer(Modifier.width(8.dp))
    Text("Para llevar")
}
```

- `Modifier.toggleable(...)` en la **fila**: así se puede tocar también el texto, no solo el cuadrito. Es lo correcto para accesibilidad.
- `onCheckedChange = null` en el `Checkbox`: el clic lo maneja la fila. Si pones las dos cosas, se marca y desmarca a la vez.
- Imports: `androidx.compose.foundation.selection.toggleable`, `androidx.compose.ui.semantics.Role`.

### 2.2 Varios checkbox (lista de extras)

```kotlin
val extras = listOf("Aguacate", "Huevo", "Chicharrón", "Arepa")
var elegidos by remember { mutableStateOf(setOf<String>()) }

Column {
    extras.forEach { extra ->
        Row(
            Modifier
                .fillMaxWidth()
                .toggleable(
                    value = extra in elegidos,
                    onValueChange = { marcado -> elegidos = if (marcado) elegidos + extra else elegidos - extra },
                    role = Role.Checkbox
                )
                .padding(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Checkbox(checked = extra in elegidos, onCheckedChange = null)
            Text(extra, Modifier.padding(start = 8.dp))
        }
    }
}
```

Fíjate en `elegidos + extra` / `elegidos - extra`: un `Set` **nuevo** cada vez, igual que con las listas en tu `UiState`.

### 2.3 "Marcar todos": `TriStateCheckbox`

```kotlin
val estadoTodos = when {
    elegidos.isEmpty() -> ToggleableState.Off
    elegidos.size == extras.size -> ToggleableState.On
    else -> ToggleableState.Indeterminate     // algunos marcados: se ve una rayita
}

TriStateCheckbox(
    state = estadoTodos,
    onClick = { elegidos = if (estadoTodos == ToggleableState.On) emptySet() else extras.toSet() }
)
```

Import: `androidx.compose.ui.state.ToggleableState`.

---

## 3. Radio buttons (elegir **una** opción)

```kotlin
val opciones = listOf(StatusPedido.CREADO, StatusPedido.PREPARANDO, StatusPedido.TERMINADO)
var elegido by remember { mutableStateOf(StatusPedido.CREADO) }

Column(Modifier.selectableGroup()) {
    opciones.forEach { estado ->
        Row(
            Modifier
                .fillMaxWidth()
                .selectable(
                    selected = estado == elegido,
                    onClick = { elegido = estado },
                    role = Role.RadioButton
                )
                .padding(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            RadioButton(selected = estado == elegido, onClick = null)
            Text(estado.name.lowercase().replaceFirstChar { it.uppercase() }, Modifier.padding(start = 8.dp))
        }
    }
}
```

- `Modifier.selectableGroup()` en la columna: le dice a TalkBack (lector de pantalla) que es un grupo de opciones.
- `Modifier.selectable(...)` en cada fila: igual que `toggleable` del checkbox, pero para "elegir uno".
- `RadioButton(onClick = null)`: el clic lo maneja la fila.
- Imports: `androidx.compose.foundation.selection.selectable`, `selectableGroup`.

**Checkbox o radio:** checkbox = "puedes marcar varios". Radio = "solo uno". Si hay más de 5 o 6 opciones, usa un dropdown (punto 5).

---

## 4. Switch (encender / apagar)

```kotlin
var modoOscuro by remember { mutableStateOf(false) }

Row(
    Modifier
        .fillMaxWidth()
        .toggleable(value = modoOscuro, onValueChange = { modoOscuro = it }, role = Role.Switch)
        .padding(16.dp),
    horizontalArrangement = Arrangement.SpaceBetween,
    verticalAlignment = Alignment.CenterVertically
) {
    Text("Modo oscuro")
    Switch(
        checked = modoOscuro,
        onCheckedChange = null,
        thumbContent = if (modoOscuro) {
            { Icon(Icons.Default.Check, contentDescription = null, Modifier.size(SwitchDefaults.IconSize)) }
        } else null
    )
}
```

- `thumbContent`: un ícono dentro del círculo (opcional).
- Colores: `colors = SwitchDefaults.colors(checkedTrackColor = primaryBold)`, como ya haces en `SettingsLayout`.

**Switch o checkbox:** switch = el cambio **se aplica al instante** (modo oscuro, notificaciones). Checkbox = marcas opciones y **luego** confirmas con un botón (un formulario).

---

## 5. Select / dropdown: `ExposedDropdownMenuBox`

El "select" de la web. Un campo que al tocarlo abre una lista.

### 5.1 Solo elegir (no se puede escribir)

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SelectorPlato(platos: List<String>, elegido: String, onElegir: (String) -> Unit) {
    var abierto by remember { mutableStateOf(false) }

    ExposedDropdownMenuBox(
        expanded = abierto,
        onExpandedChange = { abierto = it }
    ) {
        OutlinedTextField(
            value = elegido,
            onValueChange = {},
            readOnly = true,
            label = { Text("Plato") },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = abierto) },
            modifier = Modifier
                .menuAnchor(ExposedDropdownMenuAnchorType.PrimaryNotEditable)
                .fillMaxWidth()
        )
        ExposedDropdownMenu(
            expanded = abierto,
            onDismissRequest = { abierto = false }
        ) {
            platos.forEach { plato ->
                DropdownMenuItem(
                    text = { Text(plato) },
                    onClick = {
                        onElegir(plato)
                        abierto = false
                    },
                    contentPadding = ExposedDropdownMenuDefaults.ItemContentPadding
                )
            }
        }
    }
}
```

Las piezas:

- `ExposedDropdownMenuBox`: la caja que une el campo y el menú.
- El `OutlinedTextField` con `readOnly = true` y `onValueChange = {}`: se ve como campo pero no se escribe.
- **`Modifier.menuAnchor(...)`**: obligatorio. Le dice al menú dónde abrirse. Sin esto, tocar no hace nada o la app se cierra.
- `ExposedDropdownMenuDefaults.TrailingIcon`: la flechita que gira.
- `ExposedDropdownMenu` + `DropdownMenuItem`: la lista.
- `@OptIn(ExperimentalMaterial3Api::class)`: este componente sigue marcado como experimental.

> **Nombre del tipo de anclaje:** en versiones recientes de Material 3 es `ExposedDropdownMenuAnchorType`. En versiones anteriores se llamaba `MenuAnchorType`. Si Android Studio marca uno en rojo, usa el otro (o Alt+Enter). En versiones muy viejas era `Modifier.menuAnchor()` sin parámetro.

Uso:

```kotlin
var plato by remember { mutableStateOf("Colada de plátano") }
SelectorPlato(
    platos = listOf("Colada de plátano", "Frijoles paisas", "Sopa de pastas"),
    elegido = plato,
    onElegir = { plato = it }
)
```

### 5.2 Escribir para filtrar (autocompletar)

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BuscadorPlato(platos: List<String>, onElegir: (String) -> Unit) {
    var abierto by remember { mutableStateOf(false) }
    var texto by remember { mutableStateOf("") }
    val filtrados = platos.filter { it.contains(texto, ignoreCase = true) }

    ExposedDropdownMenuBox(expanded = abierto, onExpandedChange = { abierto = it }) {
        OutlinedTextField(
            value = texto,
            onValueChange = { texto = it; abierto = true },
            label = { Text("Buscar plato") },
            singleLine = true,
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = abierto) },
            modifier = Modifier
                .menuAnchor(ExposedDropdownMenuAnchorType.PrimaryEditable)
                .fillMaxWidth()
        )
        if (filtrados.isNotEmpty()) {
            ExposedDropdownMenu(expanded = abierto, onDismissRequest = { abierto = false }) {
                filtrados.forEach { plato ->
                    DropdownMenuItem(
                        text = { Text(plato) },
                        onClick = {
                            texto = plato
                            abierto = false
                            onElegir(plato)
                        }
                    )
                }
            }
        }
    }
}
```

La diferencia: `PrimaryEditable` y sin `readOnly`.

### 5.3 Menú de tres puntos (no es un select)

Para acciones ("Editar", "Borrar") en una tarjeta o en la barra superior:

```kotlin
var menu by remember { mutableStateOf(false) }

Box {
    IconButton(onClick = { menu = true }) {
        Icon(Icons.Default.MoreVert, contentDescription = "Más opciones")
    }
    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
        DropdownMenuItem(text = { Text("Editar") }, onClick = { menu = false })
        DropdownMenuItem(text = { Text("Borrar") }, onClick = { menu = false })
    }
}
```

El `Box` hace que el menú se abra pegado al botón.

---

## 6. Botones

### 6.1 Los 5 tipos, de más a menos importante

```kotlin
Button(onClick = { }) { Text("Crear pedido") }                 // acción principal (relleno)
FilledTonalButton(onClick = { }) { Text("Guardar borrador") }   // secundaria, color suave
ElevatedButton(onClick = { }) { Text("Ver menú") }              // con sombra
OutlinedButton(onClick = { }) { Text("Cancelar") }              // solo borde
TextButton(onClick = { }) { Text("Saltar") }                    // solo texto (diálogos, barras)
```

Regla de Material: **un solo `Button` relleno por pantalla**, para la acción principal. El resto, de menor peso.

### 6.2 Con ícono

```kotlin
Button(onClick = { }) {
    Icon(Icons.Default.Add, contentDescription = null, Modifier.size(ButtonDefaults.IconSize))
    Spacer(Modifier.width(ButtonDefaults.IconSpacing))
    Text("Agregar plato")
}
```

El contenido de un botón es un `Row`: pon lo que quieras dentro.

### 6.3 Deshabilitado y "cargando"

```kotlin
Button(
    onClick = vm::crearPedido,
    enabled = state.mesa.isNotBlank() && !state.guardando,
    modifier = Modifier.fillMaxWidth()
) {
    if (state.guardando) {
        CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
        Spacer(Modifier.width(8.dp))
        Text("Guardando...")
    } else {
        Text("Crear pedido")
    }
}
```

`enabled = false`: se ve gris y no responde. Así evitas que el usuario guarde dos veces.

### 6.4 Botones de ícono y botón flotante

```kotlin
IconButton(onClick = { }) { Icon(Icons.Default.Delete, contentDescription = "Borrar") }
FilledIconButton(onClick = { }) { Icon(Icons.Default.Add, contentDescription = "Agregar") }

// En el Scaffold:
Scaffold(
    floatingActionButton = {
        FloatingActionButton(onClick = { }) { Icon(Icons.Default.Add, contentDescription = "Nuevo pedido") }
        // o con texto:
        // ExtendedFloatingActionButton(onClick = { }, icon = { Icon(...) }, text = { Text("Nuevo pedido") })
    }
) { padding -> ... }
```

En íconos que **son** el botón, `contentDescription` es obligatorio (TalkBack lo lee). En íconos decorativos junto a un texto, `null`.

### 6.5 Colores y forma

```kotlin
Button(
    onClick = { },
    colors = ButtonDefaults.buttonColors(containerColor = primaryBold, contentColor = Color.White),
    shape = RoundedCornerShape(8.dp)
) { Text("Cocinar") }
```

Mejor todavía: define los colores en tu tema (`ui/theme/Theme.kt`) y no los pongas botón por botón.

> Formas propias, diseños circulares, sombras de color, recortes y arrastrar y soltar están en [Formas, sombras, recortes y arrastrar](70-formas-sombras-arrastrar.md).

---

## 7. Extras que vas a necesitar

### Slider

```kotlin
var velocidad by remember { mutableFloatStateOf(100f) }

Text("Velocidad: ${velocidad.toInt()} ms")
Slider(
    value = velocidad,
    onValueChange = { velocidad = it },
    valueRange = 50f..500f,
    steps = 8        // 8 puntos intermedios → saltos de 50
)
```

### Chips de filtro

```kotlin
var filtro by remember { mutableStateOf("Todos") }

Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    listOf("Todos", "Pendientes", "Listos").forEach { f ->
        FilterChip(
            selected = filtro == f,
            onClick = { filtro = f },
            label = { Text(f) }
        )
    }
}
```

Cuando no caben en una fila, usa `FlowRow` (ver [08-disenos-responsivos.md](08-disenos-responsivos.md)).

### Diálogo de confirmación

```kotlin
var confirmar by remember { mutableStateOf(false) }

if (confirmar) {
    AlertDialog(
        onDismissRequest = { confirmar = false },
        title = { Text("¿Borrar pedido?") },
        text = { Text("No se puede deshacer.") },
        confirmButton = { TextButton(onClick = { /* borrar */ confirmar = false }) { Text("Borrar") } },
        dismissButton = { TextButton(onClick = { confirmar = false }) { Text("Cancelar") } }
    )
}
```

---

## 8. Todo junto: formulario "Nuevo pedido" con ViewModel

### Estado

```kotlin
data class NuevoPedidoUiState(
    val mesa: String = "",
    val plato: String = "",
    val tamano: String = "Normal",
    val extras: Set<String> = emptySet(),
    val paraLlevar: Boolean = false,
    val notas: String = "",
    val guardando: Boolean = false,
    val mensaje: String? = null
) {
    val mesaError: String? get() = if (mesa.isBlank()) "La mesa es obligatoria" else null
    val puedeGuardar: Boolean get() = mesaError == null && plato.isNotEmpty() && !guardando
}
```

### ViewModel

```kotlin
class NuevoPedidoViewModel : ViewModel() {

    private val _uiState = MutableStateFlow(NuevoPedidoUiState())
    val uiState: StateFlow<NuevoPedidoUiState> = _uiState.asStateFlow()

    val platos = listOf("Colada de plátano", "Frijoles paisas", "Sopa de pastas")
    val tamanos = listOf("Pequeño", "Normal", "Grande")
    val extrasDisponibles = listOf("Aguacate", "Huevo", "Chicharrón", "Arepa")

    fun cambiarMesa(v: String) = _uiState.update { it.copy(mesa = v) }
    fun cambiarPlato(v: String) = _uiState.update { it.copy(plato = v) }
    fun cambiarTamano(v: String) = _uiState.update { it.copy(tamano = v) }
    fun cambiarNotas(v: String) = _uiState.update { it.copy(notas = v) }
    fun cambiarParaLlevar(v: Boolean) = _uiState.update { it.copy(paraLlevar = v) }
    fun cambiarExtra(extra: String, marcado: Boolean) = _uiState.update {
        it.copy(extras = if (marcado) it.extras + extra else it.extras - extra)
    }

    fun guardar() {
        if (!_uiState.value.puedeGuardar) return
        viewModelScope.launch {
            _uiState.update { it.copy(guardando = true) }
            delay(1000)   // aquí iría repository.crearPedido(...) (ver 05-room.md, nivel 8)
            _uiState.update { NuevoPedidoUiState(mensaje = "Pedido de ${it.mesa} creado") }
        }
    }

    fun mensajeMostrado() = _uiState.update { it.copy(mensaje = null) }
}
```

### Pantalla

```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NuevoPedidoScreen(vm: NuevoPedidoViewModel = viewModel()) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(state.mensaje) {
        state.mensaje?.let { snackbar.showSnackbar(it); vm.mensajeMostrado() }
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text("Nuevo pedido") }) },
        snackbarHost = { SnackbarHost(snackbar) }
    ) { padding ->
        Column(
            Modifier
                .padding(padding)
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            // Texto con validación
            OutlinedTextField(
                value = state.mesa,
                onValueChange = vm::cambiarMesa,
                label = { Text("Mesa") },
                isError = state.mesa.isNotEmpty() && state.mesaError != null,
                supportingText = { state.mesaError?.let { Text(it) } },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            // Select
            SelectorPlato(platos = vm.platos, elegido = state.plato, onElegir = vm::cambiarPlato)

            // Radios
            Text("Tamaño", style = MaterialTheme.typography.titleSmall)
            Row(Modifier.selectableGroup()) {
                vm.tamanos.forEach { t ->
                    Row(
                        Modifier
                            .selectable(selected = state.tamano == t, onClick = { vm.cambiarTamano(t) }, role = Role.RadioButton)
                            .padding(end = 16.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(selected = state.tamano == t, onClick = null)
                        Text(t)
                    }
                }
            }

            // Checkboxes
            Text("Extras", style = MaterialTheme.typography.titleSmall)
            vm.extrasDisponibles.forEach { extra ->
                Row(
                    Modifier
                        .fillMaxWidth()
                        .toggleable(
                            value = extra in state.extras,
                            onValueChange = { vm.cambiarExtra(extra, it) },
                            role = Role.Checkbox
                        ),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Checkbox(checked = extra in state.extras, onCheckedChange = null)
                    Text(extra)
                }
            }

            // Switch
            Row(
                Modifier
                    .fillMaxWidth()
                    .toggleable(value = state.paraLlevar, onValueChange = vm::cambiarParaLlevar, role = Role.Switch),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Para llevar")
                Switch(checked = state.paraLlevar, onCheckedChange = null)
            }

            // Texto largo
            OutlinedTextField(
                value = state.notas,
                onValueChange = vm::cambiarNotas,
                label = { Text("Notas para la cocina") },
                minLines = 3,
                modifier = Modifier.fillMaxWidth()
            )

            // Botón principal
            Button(
                onClick = vm::guardar,
                enabled = state.puedeGuardar,
                modifier = Modifier.fillMaxWidth()
            ) {
                if (state.guardando) {
                    CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                    Spacer(Modifier.width(8.dp))
                }
                Text(if (state.guardando) "Guardando..." else "Crear pedido")
            }
        }
    }
}
```

Fíjate:

- Cada componente recibe `valor` del estado + una función del ViewModel. La pantalla no guarda nada.
- `vm::cambiarMesa` es una referencia a función: lo mismo que `{ vm.cambiarMesa(it) }`.
- `isError` solo cuando ya escribió algo (`state.mesa.isNotEmpty()`), para no mostrar el error en rojo al abrir la pantalla.
- `verticalScroll(rememberScrollState())`: el formulario es largo y en un teléfono pequeño no cabe.
- La validación (`mesaError`, `puedeGuardar`) vive en el estado como getters, no en la pantalla.

---

## 9. Errores comunes

| Problema | Causa |
|---|---|
| El componente no cambia al tocarlo | No actualizas el estado en `onValueChange` / `onCheckedChange` / `onClick` |
| Checkbox o radio se marca y desmarca a la vez | Pusiste `toggleable`/`selectable` en la fila **y** `onCheckedChange`/`onClick` en el componente. Uno de los dos debe ser `null` |
| El dropdown no se abre | Falta `Modifier.menuAnchor(...)` en el campo |
| `menuAnchor` o `ExposedDropdownMenuAnchorType` en rojo | Tu versión usa `MenuAnchorType` (o `menuAnchor()` sin parámetro) |
| El texto se borra al girar el teléfono | Estado en `remember`; usa el ViewModel, `rememberSaveable` o `rememberTextFieldState()` |
| `keyboardActions` no existe en `OutlinedTextField(state = …)` | Con `TextFieldState` se usa `onKeyboardAction = { … }` (punto 1.6) |
| Pulso "Listo" y el teclado no se cierra | Pasaste `onKeyboardAction` y no llamaste a la acción por defecto (`it()`) |
| Pulso la lupa y el teclado no se cierra | `ImeAction.Search` no tiene acción por defecto: llama a `LocalSoftwareKeyboardController.current?.hide()` |
| El teclado tapa el botón de guardar | Falta `verticalScroll` en la columna (y `enableEdgeToEdge()`, que ya tienes, con `Scaffold`) |
| `Icons` en rojo | Falta `material-icons-core` (nota del punto 0) |
| `Icons.Default.X` no existe, pero otros sí | Ese ícono está en `material-icons-extended` (pesada); mejor descarga el ícono como drawable en **File → New → Vector Asset** |

---

## Ejercicios

1. **Ajustes.** En tu `SettingsLayout`, agrega debajo del switch: un `Slider` de velocidad de cocina (50–500 ms) y tres `RadioButton` para el tema (Claro, Oscuro, Sistema). Conéctalos a DataStore (ver [06-datastore.md](06-datastore.md)).
2. **Validación.** En el formulario del punto 8, haz que el campo "Mesa" solo acepte números (`KeyboardType.Number`) y muestre error si el número es mayor que 20.
3. **Dropdown desde Room.** Cambia la lista fija de platos del `SelectorPlato` por los platos de la base de datos (`repository.menu`, ver [05-room.md](05-room.md), nivel 8).
4. **Confirmar antes de borrar.** En la tarjeta de cada pedido, agrega un menú de tres puntos (punto 5.3) con "Borrar", que abra el `AlertDialog` del punto 7 antes de borrar.

## Fuentes

- [Campos de texto: entrada del usuario](https://developer.android.com/develop/ui/compose/text/user-input)
- [Menús](https://developer.android.com/develop/ui/compose/components/menu)
- [Configurar campos de texto (`TextFieldState`, `onKeyboardAction`)](https://developer.android.com/develop/ui/compose/text/user-input)
- [`KeyboardActionHandler`](https://developer.android.com/reference/kotlin/androidx/compose/foundation/text/input/KeyboardActionHandler)
- [Manejar acciones del teclado (`onPreviewKeyEvent`)](https://developer.android.com/develop/ui/compose/touch-input/keyboard-input/commands)
- [Referencia de `androidx.compose.material3`](https://developer.android.com/reference/kotlin/androidx/compose/material3/package-summary)
