# Vibración y respuesta háptica

> Hacer **vibrar** el teléfono, de lo más simple a lo más fino: la respuesta háptica de los botones en Compose (sin permisos), las vibraciones del `Vibrator` (un golpe, patrones, efectos predefinidos), las **composiciones** de primitivas para vibraciones "premium", los atributos de vibración y las **envolventes** de Android 16. También cómo respetar los ajustes de la persona y cómo probar.
> Proyecto: la **cocina háptica**: un `Hapticos` reutilizable con una `sealed interface` de sensaciones (toque, éxito, error, pedido nuevo) y un temporizador de cocción que vibra como alarma hasta que lo apagas.
> La vibración de las **notificaciones** (y sus sonidos personalizados) está en [Notificaciones](31-notificaciones-push-fcm.md#28-sonidos-personalizados). Tema anterior: [Sensores](35-sensores.md).

---

## 1. La idea: de lo más fácil a lo más fino

Android tiene varias capas para vibrar. Usa siempre **la más alta que te sirva**: cuanto más alta, menos código, menos permisos y mejor se ve en cada teléfono.

| Capa | Para qué | ¿Permiso `VIBRATE`? | Desde |
|---|---|---|---|
| **Háptica de la interfaz** (`HapticFeedback` en Compose, `performHapticFeedback` en Views) | Tocar un botón, confirmar, error, interruptores | **No** | Siempre |
| **Efectos predefinidos** (`EFFECT_CLICK`, `EFFECT_TICK`…) | Un "clic" bien hecho | Sí | Android 10 |
| **Composición de primitivas** | Efectos ricos: subidas, caídas, golpes | Sí | Android 11 / 12 |
| **Un golpe y patrones** (`createOneShot`, `createWaveform`) | Alarmas, temporizadores, avisos largos | Sí | Siempre |
| **Envolventes** (`BasicEnvelopeBuilder`…) | Diseñar la curva de vibración a mano | Sí | Android 16 |

> Una vibración larga y fuerte cansa. Una vibración corta y nítida se siente **premium**. La mayoría de veces, la primera fila es todo lo que necesitas.

---

## 2. Háptica de la interfaz (sin permisos)

### 2.1 En Compose

```kotlin
@Composable
fun BotonPedir(onPedir: () -> Boolean) {
    val haptica = LocalHapticFeedback.current

    Button(onClick = {
        val ok = onPedir()
        haptica.performHapticFeedback(
            if (ok) HapticFeedbackType.Confirm else HapticFeedbackType.Reject
        )
    }) { Text("Pedir") }
}
```

Los tipos más útiles:

| `HapticFeedbackType` | Cuándo |
|---|---|
| `Confirm` | Algo salió bien (pedido enviado) |
| `Reject` | Algo falló (sin internet, dato inválido) |
| `ToggleOn` / `ToggleOff` | Encender o apagar un `Switch` |
| `LongPress` | Mantener presionado |
| `SegmentTick` | Cada paso de un `Slider` o selector |
| `VirtualKey` | Tocar una tecla de un teclado propio |
| `TextHandleMove` | Mover el cursor de texto |

Algunos componentes de Material 3 ya vibran solos (por ejemplo, el `Switch` y las pulsaciones largas). No los dupliques.

```kotlin
var conHielo by rememberSaveable { mutableStateOf(false) }
Switch(
    checked = conHielo,
    onCheckedChange = {
        conHielo = it
        haptica.performHapticFeedback(if (it) HapticFeedbackType.ToggleOn else HapticFeedbackType.ToggleOff)
    },
)
```

### 2.2 En Views

```kotlin
boton.setOnClickListener { vista ->
    vista.performHapticFeedback(HapticFeedbackConstants.CONFIRM)
}
```

`HapticFeedbackConstants` tiene `CONFIRM`, `REJECT`, `VIRTUAL_KEY`, `LONG_PRESS`, `TOGGLE_ON`, `TOGGLE_OFF` y más. Si una constante no existe en un teléfono viejo, Android usa una parecida.

> Ventaja grande: la háptica de interfaz **respeta sola** el ajuste "Respuesta táctil" del teléfono. Si la persona la apagó, no vibra.

---

## 3. El `Vibrator`: control total

### 3.1 Permiso y cómo conseguirlo

```xml
<uses-permission android:name="android.permission.VIBRATE" />
```

Es un permiso **normal**: se concede al instalar, no hay que pedirlo en pantalla.

```kotlin
fun Context.vibrador(): Vibrator =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        getSystemService(VibratorManager::class.java).defaultVibrator
    } else {
        @Suppress("DEPRECATION")
        getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
    }

val vibrador = context.vibrador()
if (!vibrador.hasVibrator()) return     // tablets y algunos dispositivos no tienen motor
```

Desde Android 12 (API 31) se usa `VibratorManager`, porque un dispositivo puede tener **varios** motores. `defaultVibrator` es el principal.

### 3.2 Un solo golpe

```kotlin
vibrador.vibrate(VibrationEffect.createOneShot(200, VibrationEffect.DEFAULT_AMPLITUDE))   // 200 ms
```

- El primer número es la duración en milisegundos.
- La **amplitud** va de `1` a `255`. `DEFAULT_AMPLITUDE` usa la del sistema.
- Si el motor no puede cambiar la fuerza (`vibrador.hasAmplitudeControl() == false`), cualquier amplitud mayor que 0 vibra al 100 %.

```kotlin
val fuerza = if (vibrador.hasAmplitudeControl()) 80 else VibrationEffect.DEFAULT_AMPLITUDE
vibrador.vibrate(VibrationEffect.createOneShot(60, fuerza))   // golpecito suave
```

### 3.3 Efectos predefinidos (Android 10+)

Están afinados por el fabricante para **cada** teléfono. Se sienten mucho mejor que un `createOneShot(20)`.

```kotlin
if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
    vibrador.vibrate(VibrationEffect.createPredefined(VibrationEffect.EFFECT_CLICK))
}
```

| Efecto | Sensación |
|---|---|
| `EFFECT_TICK` | Muy suave, para pasos pequeños |
| `EFFECT_CLICK` | Un clic normal |
| `EFFECT_HEAVY_CLICK` | Un clic fuerte |
| `EFFECT_DOUBLE_CLICK` | Dos clics seguidos |

Puedes preguntar si están optimizados en ese teléfono con `vibrador.areAllEffectsSupported(VibrationEffect.EFFECT_CLICK)`. Si responde `VIBRATION_EFFECT_SUPPORT_NO`, igual vibra, pero con una versión genérica.

---

## 4. Patrones: `createWaveform`

Para avisos más largos (un temporizador, una alarma), describes el patrón como una lista de tiempos que **alternan**: espera, vibra, espera, vibra…

![Un patrón de vibración: espera, vibra, espera, vibra, con su lista de tiempos](../assets/img/vibracion-patron.svg)

```kotlin
// espera 0, vibra 200, espera 100, vibra 200, espera 100, vibra 500
val tiempos = longArrayOf(0, 200, 100, 200, 100, 500)
vibrador.vibrate(VibrationEffect.createWaveform(tiempos, /* repetir = */ -1))
```

- La **primera** posición siempre es una **espera** (pon `0` para empezar ya).
- `repetir = -1` lo hace una sola vez. Un número `>= 0` es el **índice** desde el que se repite **para siempre**, hasta que llames a `vibrador.cancel()`.

### 4.1 Con fuerza distinta en cada tramo

```kotlin
val tiempos =     longArrayOf(0, 150, 80, 150, 80, 400)
val amplitudes =  intArrayOf(  0, 120,  0, 180,  0, 255)   // 0 = quieto
vibrador.vibrate(VibrationEffect.createWaveform(tiempos, amplitudes, -1))
```

Las dos listas deben tener **el mismo largo**. Esto solo se nota si `hasAmplitudeControl()` es `true`.

### 4.2 Alarma que se repite

```kotlin
val alarma = VibrationEffect.createWaveform(longArrayOf(0, 600, 400), /* repetir desde = */ 1)
vibrador.vibrate(alarma)     // vibra 600, para 400, vibra 600, para 400…
// …
vibrador.cancel()            // ¡no lo olvides!
```

> Usa los patrones con moderación: vibraciones largas y repetidas gastan batería y molestan.

---

## 5. Composiciones de primitivas (Android 11+)

Para efectos **ricos** (como los de los juegos o los teclados buenos), combinas **primitivas**: pequeños efectos que el fabricante afinó, con fuerza y pausas.

```kotlin
@RequiresApi(Build.VERSION_CODES.S)
fun Vibrator.pedidoListo() {
    val primitivas = intArrayOf(
        VibrationEffect.Composition.PRIMITIVE_SLOW_RISE,
        VibrationEffect.Composition.PRIMITIVE_CLICK,
        VibrationEffect.Composition.PRIMITIVE_THUD,
    )
    if (!areAllPrimitivesSupported(*primitivas)) {
        vibrate(VibrationEffect.createPredefined(VibrationEffect.EFFECT_DOUBLE_CLICK))   // plan B
        return
    }
    vibrate(
        VibrationEffect.startComposition()
            .addPrimitive(VibrationEffect.Composition.PRIMITIVE_SLOW_RISE, 0.5f)          // sube despacio
            .addPrimitive(VibrationEffect.Composition.PRIMITIVE_CLICK, 1.0f, 100)         // clic, 100 ms después
            .addPrimitive(VibrationEffect.Composition.PRIMITIVE_THUD, 0.8f, 50)           // golpe sordo
            .compose()
    )
}
```

| Primitiva | Sensación | Desde |
|---|---|---|
| `PRIMITIVE_CLICK` | Clic nítido | Android 11 |
| `PRIMITIVE_TICK` | Tic muy corto | Android 11 |
| `PRIMITIVE_LOW_TICK` | Tic grave | Android 12 |
| `PRIMITIVE_QUICK_RISE` / `QUICK_FALL` | Sube o baja rápido | Android 11 |
| `PRIMITIVE_SLOW_RISE` | Sube despacio | Android 11 |
| `PRIMITIVE_SPIN` | Giro | Android 12 |
| `PRIMITIVE_THUD` | Golpe sordo y grave | Android 12 |

- `addPrimitive(id, escala, retrasoMs)`: la escala va de `0f` a `1f`.
- **No hay plan B automático**: si **una** primitiva no está soportada, **no vibra nada**. Por eso se comprueba con `areAllPrimitivesSupported` y se ofrece otra cosa.

---

## 6. Atributos: decirle a Android **para qué** vibras

Desde Android 13 puedes decir el **uso** de la vibración. Así Android aplica los ajustes de la persona (por ejemplo, si apagó la vibración al tocar, o la intensidad de las alarmas):

```kotlin
if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
    vibrador.vibrate(
        efecto,
        VibrationAttributes.createForUsage(VibrationAttributes.USAGE_ALARM),
    )
} else {
    vibrador.vibrate(efecto)
}
```

| Uso | Para qué |
|---|---|
| `USAGE_TOUCH` | Respuesta al tocar la interfaz |
| `USAGE_NOTIFICATION` | Avisos (normalmente lo maneja la notificación) |
| `USAGE_ALARM` | Alarmas y temporizadores |
| `USAGE_MEDIA` | Vibración sincronizada con un video o juego |
| `USAGE_ACCESSIBILITY` | Ayudas de accesibilidad |

> Android puede **ignorar** vibraciones de apps que están en **segundo plano**. Si necesitas avisar con la app cerrada, usa una [notificación](31-notificaciones-push-fcm.md) con vibración, o una alarma.

---

## 7. Envolventes (Android 16)

Android 16 añade una forma de **dibujar** la vibración: defines puntos de control con **intensidad** y **nitidez** (*sharpness*) en el tiempo, y Android traza líneas rectas entre ellos.

```kotlin
@RequiresApi(36)
fun Vibrator.ola() {
    if (!areEnvelopeEffectsSupported()) return
    vibrate(
        VibrationEffect.BasicEnvelopeBuilder()
            .addControlPoint(/* intensidad */ 0.6f, /* nitidez */ 0.3f, /* ms */ 150)
            .addControlPoint(1.0f, 0.8f, 100)
            .addControlPoint(0.0f, 0.8f, 200)     // siempre termina en 0
            .build()
    )
}
```

- Muy pocos teléfonos lo soportan todavía: comprueba con `areEnvelopeEffectsSupported()`.
- Hay límites de puntos y de duración por teléfono, y Android ajusta el efecto si los pasas.
- En las versiones más nuevas de Android 16 llega además `VibrationEffect.Builder`, que combina efectos en una línea de tiempo **con plan B automático**. Para empezar, las capas de arriba son suficientes.

---

## 8. Buenas prácticas

- **Respeta a la persona**: dale un interruptor "Vibración" en los ajustes de tu app y guárdalo en [DataStore](06-datastore.md).
- **No dependas solo de la vibración**: acompáñala de algo visual o sonoro (accesibilidad, teléfonos sin motor, modo silencio).
- **Corto y nítido** para la interfaz; **patrones** solo para alarmas.
- **Cancela** lo que repite (`cancel()`), también en `onCleared()` del ViewModel o al salir de la pantalla.
- **Plan B** en cada capa: predefinido → `createOneShot`.
- **No vibres en cada recomposición**: hazlo en eventos (clic, resultado), no en el cuerpo de un `@Composable`.

---

## 9. Probar

El **emulador no vibra** (como mucho, muestra algo en el log). Prueba en un teléfono real. Para ver qué vibraciones pidió tu app:

```bash
adb shell dumpsys vibrator_manager
```

Muestra las últimas vibraciones, su uso y si se ignoraron (por ejemplo, porque la persona apagó la vibración al tocar).

---

## 10. Proyecto: la cocina háptica

### 10.1 Las sensaciones

```kotlin
sealed interface Sensacion {
    data object Toque : Sensacion
    data object Exito : Sensacion
    data object Error : Sensacion
    data object PedidoNuevo : Sensacion
    data object PedidoListo : Sensacion
    data object AlarmaCoccion : Sensacion        // se repite hasta parar
}
```

### 10.2 El servicio de hápticos

```kotlin
@Singleton
class Hapticos @Inject constructor(
    @ApplicationContext context: Context,
    private val ajustes: AjustesRepository,          // DataStore con "vibracionActiva"
) {
    private val vibrador = context.vibrador()

    suspend fun sentir(s: Sensacion) {
        if (!vibrador.hasVibrator() || !ajustes.vibracionActiva.first()) return
        val (efecto, uso) = when (s) {
            Sensacion.Toque -> predefinido(VibrationEffect.EFFECT_TICK) to VibrationAttributes.USAGE_TOUCH
            Sensacion.Exito -> predefinido(VibrationEffect.EFFECT_CLICK) to VibrationAttributes.USAGE_TOUCH
            Sensacion.Error -> errorDoble() to VibrationAttributes.USAGE_TOUCH
            Sensacion.PedidoNuevo -> pedidoNuevo() to VibrationAttributes.USAGE_NOTIFICATION
            Sensacion.PedidoListo -> pedidoListo() to VibrationAttributes.USAGE_NOTIFICATION
            Sensacion.AlarmaCoccion -> VibrationEffect.createWaveform(longArrayOf(0, 600, 400), 1) to VibrationAttributes.USAGE_ALARM
        }
        vibrar(efecto, uso)
    }

    fun parar() = vibrador.cancel()

    // --- plan B en cada nivel ---

    private fun predefinido(id: Int): VibrationEffect =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) VibrationEffect.createPredefined(id)
        else VibrationEffect.createOneShot(if (id == VibrationEffect.EFFECT_TICK) 15 else 30, VibrationEffect.DEFAULT_AMPLITUDE)

    private fun errorDoble(): VibrationEffect =
        VibrationEffect.createWaveform(longArrayOf(0, 60, 80, 60), -1)

    private fun pedidoNuevo(): VibrationEffect =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
            vibrador.areAllPrimitivesSupported(
                VibrationEffect.Composition.PRIMITIVE_QUICK_RISE,
                VibrationEffect.Composition.PRIMITIVE_CLICK,
            )
        ) {
            VibrationEffect.startComposition()
                .addPrimitive(VibrationEffect.Composition.PRIMITIVE_QUICK_RISE, 0.6f)
                .addPrimitive(VibrationEffect.Composition.PRIMITIVE_CLICK, 1f, 60)
                .compose()
        } else {
            predefinido(VibrationEffect.EFFECT_DOUBLE_CLICK)
        }

    private fun pedidoListo(): VibrationEffect =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
            vibrador.areAllPrimitivesSupported(
                VibrationEffect.Composition.PRIMITIVE_SLOW_RISE,
                VibrationEffect.Composition.PRIMITIVE_THUD,
            )
        ) {
            VibrationEffect.startComposition()
                .addPrimitive(VibrationEffect.Composition.PRIMITIVE_SLOW_RISE, 0.5f)
                .addPrimitive(VibrationEffect.Composition.PRIMITIVE_THUD, 1f, 80)
                .compose()
        } else {
            VibrationEffect.createWaveform(longArrayOf(0, 150, 100, 300), -1)
        }

    private fun vibrar(efecto: VibrationEffect, uso: Int) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            vibrador.vibrate(efecto, VibrationAttributes.createForUsage(uso))
        } else {
            vibrador.vibrate(efecto)
        }
    }
}
```

> Usamos constantes como `VibrationEffect.EFFECT_CLICK` (Android 10) y `VibrationAttributes.USAGE_TOUCH` (Android 13) aunque el teléfono sea más viejo: son simples números que se copian al compilar, y las APIs que las reciben solo se llaman dentro de los `if` de versión. Android Studio puede mostrar un aviso *InlinedApi*: es seguro aquí.

### 10.3 El ViewModel: temporizador de cocción

```kotlin
@HiltViewModel
class CoccionViewModel @Inject constructor(
    private val hapticos: Hapticos,
) : ViewModel() {

    private val _segundos = MutableStateFlow(0)
    val segundos: StateFlow<Int> = _segundos.asStateFlow()

    private val _sonando = MutableStateFlow(false)
    val sonando: StateFlow<Boolean> = _sonando.asStateFlow()

    private var cuenta: Job? = null

    fun iniciar(totalSegundos: Int) {
        cuenta?.cancel()
        cuenta = viewModelScope.launch {
            hapticos.sentir(Sensacion.Exito)
            for (s in totalSegundos downTo 0) {
                _segundos.value = s
                if (s in 1..3) hapticos.sentir(Sensacion.Toque)     // tic en los últimos 3 segundos
                delay(1_000)
            }
            _sonando.value = true
            hapticos.sentir(Sensacion.AlarmaCoccion)                 // se repite hasta parar()
        }
    }

    fun parar() {
        cuenta?.cancel()
        hapticos.parar()
        _sonando.value = false
    }

    override fun onCleared() = hapticos.parar()                  // nunca dejes vibrando
}
```

### 10.4 La pantalla

```kotlin
@Composable
fun CoccionScreen(viewModel: CoccionViewModel = hiltViewModel()) {
    val segundos by viewModel.segundos.collectAsStateWithLifecycle()
    val sonando by viewModel.sonando.collectAsStateWithLifecycle()
    val haptica = LocalHapticFeedback.current
    var minutos by rememberSaveable { mutableFloatStateOf(5f) }

    Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text("%d:%02d".format(segundos / 60, segundos % 60), style = MaterialTheme.typography.displayLarge)

        Slider(
            value = minutos,
            onValueChange = {
                if (it.roundToInt() != minutos.roundToInt()) haptica.performHapticFeedback(HapticFeedbackType.SegmentTick)
                minutos = it
            },
            valueRange = 1f..30f,
            steps = 28,
        )
        Text("${minutos.roundToInt()} minutos")

        Spacer(Modifier.height(24.dp))
        if (sonando) {
            Button(onClick = viewModel::parar, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) {
                Text("¡Listo! Parar alarma")
            }
        } else {
            Button(onClick = { viewModel.iniciar(minutos.roundToInt() * 60) }) { Text("Empezar a cocinar") }
        }
    }
}
```

> Si el temporizador debe sonar con la app cerrada, la vibración de la app no basta: programa una alarma o una notificación como en [Alarmas y segundo plano](29-alarmas-segundo-plano.md).

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Vibrar al tocar en Compose (sin permiso) | `LocalHapticFeedback.current.performHapticFeedback(HapticFeedbackType.Confirm)` |
| Lo mismo en Views | `view.performHapticFeedback(HapticFeedbackConstants.CONFIRM)` |
| Conseguir el vibrador | `VibratorManager.defaultVibrator` (API 31+) o `VIBRATOR_SERVICE` |
| ¿Tiene motor? ¿Controla la fuerza? | `hasVibrator()` / `hasAmplitudeControl()` |
| Un golpe | `VibrationEffect.createOneShot(ms, amplitud)` |
| Un clic bien hecho | `VibrationEffect.createPredefined(EFFECT_CLICK)` (API 29+) |
| Un patrón | `createWaveform(tiempos, repetir)` (con `amplitudes` opcional) |
| Repetir hasta parar | `repetir >= 0` + `cancel()` |
| Efecto rico | `startComposition().addPrimitive(…).compose()` + `areAllPrimitivesSupported` |
| Decir para qué vibro | `vibrate(efecto, VibrationAttributes.createForUsage(USAGE_ALARM))` (API 33+) |
| Dibujar la curva | `BasicEnvelopeBuilder` (API 36) + `areEnvelopeEffectsSupported()` |
| Ver qué vibró | `adb shell dumpsys vibrator_manager` |

---

## Errores comunes

- **Olvidar `<uses-permission android:name="android.permission.VIBRATE" />`**: `SecurityException` al llamar a `vibrate`. (La háptica de interfaz no lo necesita.)
- **Usar `vibrate(500)`** (la API vieja con milisegundos): está obsoleta. Usa `VibrationEffect`.
- **Repetir un patrón y no cancelarlo**: el teléfono sigue vibrando aunque salgas de la pantalla. Llama a `cancel()` en `onCleared()` o al salir.
- **Confundir los tiempos del patrón**: la primera posición es **espera**, no vibración.
- **Listas de tiempos y amplitudes de distinto largo**: `IllegalArgumentException`.
- **Componer primitivas sin comprobar soporte**: en teléfonos que no las tienen, no vibra nada.
- **Vibrar dentro del cuerpo de un `@Composable`**: vibra en cada recomposición. Hazlo en `onClick`, en un `LaunchedEffect` o desde el ViewModel.
- **Probar en el emulador** y pensar que no funciona: el emulador no vibra.
- **Ignorar los ajustes de la persona**: ofrece un interruptor para apagar la vibración de tu app.

---

## Ejercicios

1. **Botones.** Añade `Confirm` al enviar un pedido y `Reject` cuando falla la validación del formulario.
2. **Slider.** Haz que un selector de cantidad (1 a 10 platos) dé un `SegmentTick` en cada número.
3. **Patrón propio.** Diseña un patrón "SOS" (tres cortos, tres largos, tres cortos) con `createWaveform`.
4. **Primitivas.** Crea una "celebración" con `QUICK_RISE`, dos `CLICK` y un `THUD` para cuando un pedido se entrega, con plan B.
5. **Ajustes.** Añade el interruptor "Vibración" en la pantalla de ajustes y guárdalo en DataStore. Comprueba con `dumpsys vibrator_manager` que ya no se piden vibraciones.
6. **Proyecto.** Usa `Hapticos` en la [Cocina en vivo](62-websockets.md): vibra con `PedidoNuevo` cuando llegue un pedido y con `PedidoListo` cuando uno quede listo.

---

## Fuentes

- [Háptica en Android: visión general](https://developer.android.com/develop/ui/views/haptics)
- [Añadir respuesta háptica a eventos](https://developer.android.com/develop/ui/views/haptics/haptic-feedback)
- [Las capas de APIs hápticas](https://developer.android.com/develop/ui/views/haptics/haptics-apis)
- [Efectos personalizados (composiciones y patrones)](https://developer.android.com/develop/ui/views/haptics/custom-haptic-effects)
- [VibrationEffect](https://developer.android.com/reference/android/os/VibrationEffect)
- [VibrationEffect.BasicEnvelopeBuilder](https://developer.android.com/reference/android/os/VibrationEffect.BasicEnvelopeBuilder)
- [VibrationAttributes](https://developer.android.com/reference/android/os/VibrationAttributes)
- [HapticFeedbackType en Compose](https://developer.android.com/reference/kotlin/androidx/compose/ui/hapticfeedback/HapticFeedbackType)
- [Envolventes lineales por tramos (AOSP)](https://source.android.com/docs/core/interaction/haptics/haptics-pwle)
