# Wear OS 5: esferas, batería, pruebas y publicación

> El último tema de Wear OS cierra el círculo: cómo se hacen hoy las **esferas** (watch faces) con el **Watch Face Format**, cómo cuidar la **batería** (lo que más valora el usuario de un reloj), cómo **probar** la app de reloj, la **lista de calidad** de Google para Wear OS y cómo **publicar** en Google Play para relojes.
> Al final, **TatisNela Reloj lista para publicar**: una esfera propia del restaurante con la complicación de pedidos, la app revisada para gastar poca batería, pruebas automáticas y la checklist de publicación.

| Pieza | Herramienta | Notas |
|---|---|---|
| Esferas | **Watch Face Format** (WFF) | XML, sin código Kotlin. Obligatorio para esferas nuevas |
| Diseño visual de esferas | Watch Face Studio (Samsung) o a mano | Genera WFF |
| Validar la esfera | Validador de WFF y herramienta de memoria de Google | Antes de subir a Play |
| Pruebas de tiles | `androidx.wear.tiles:tiles-testing` | 1.6.2 |
| Pruebas de Compose | `androidx.compose.ui:ui-test-junit4` | Por el BoM |

Antes, los temas [1](54-wear-fundamentos.md) a [4](57-wear-datos-salud.md) de Wear OS.

---

## 1. Esferas con Watch Face Format

### 1.1 Qué cambió

Antes, una esfera era una app con código Kotlin que dibujaba la hora con `Canvas`. Ahora:

| | Antes (Jetpack Watch Face APIs) | Ahora (**Watch Face Format**) |
|---|---|---|
| Cómo se hace | Código Kotlin | **XML** declarativo + imágenes |
| Quién dibuja | Tu código, cada segundo | **El sistema** |
| Batería | Depende de ti | Optimizada por el sistema |
| Estado | **Obsoleto**; ya no se pueden instalar esferas nuevas así | **Obligatorio** en todos los relojes desde enero de 2026 |

> Las librerías `androidx.wear.watchface:watchface*` para **dibujar** esferas están obsoletas. Las de **complicaciones** (proveedores de datos, [tema 3](56-wear-widgets-tiles-complicaciones.md)) **no**.

### 1.2 Versiones del formato

Cada versión de Wear OS soporta una versión de WFF. Las más nuevas añaden cosas (Wear OS 7 trae **WFF 5**: texto curvo autoajustable, modos de fusión, estilos jerárquicos). Para llegar a más relojes, usa la versión más baja que tenga lo que necesitas.

### 1.3 Un proyecto de esfera

Una esfera es una **app aparte**, sin código:

```
TatisNelaExcercise/
├── app/
├── wear/
└── watchface/                     ← módulo nuevo (Android Application)
    └── src/main/
        ├── AndroidManifest.xml
        └── res/
            ├── raw/watchface.xml          ← la esfera
            ├── xml/watch_face_info.xml    ← metadatos
            └── drawable/                  ← imágenes y la preview
```

```xml
<!-- watchface/src/main/AndroidManifest.xml -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.type.watch" />
    <application
        android:hasCode="false"
        android:label="@string/esfera_nombre"
        android:icon="@drawable/esfera_preview">
        <property
            android:name="com.google.wear.watchface.format.version"
            android:value="2" />
        <property
            android:name="com.google.wear.watchface.format.publisher"
            android:value="TatisNela" />
    </application>
</manifest>
```

```kotlin
// watchface/build.gradle.kts
android {
    namespace = "com.example.tatisnela.watchface"
    defaultConfig {
        applicationId = "com.example.tatisnela.watchface"   // distinto de la app
        minSdk = 33
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }
}
// Sin dependencias: no hay código
```

| Punto | Por qué |
|---|---|
| `hasCode="false"` | Una esfera WFF **no puede** llevar código |
| `format.version` | Qué versión de WFF usas |
| `applicationId` propio | La esfera se publica como una app separada |

### 1.4 La esfera en XML

```xml
<!-- res/raw/watchface.xml -->
<WatchFace width="450" height="450">
    <Metadata key="CLOCK_TYPE" value="DIGITAL" />
    <Metadata key="PREVIEW_TIME" value="10:08:32" />

    <Scene backgroundColor="#ff000000">

        <!-- Nombre del restaurante arriba -->
        <PartText x="125" y="70" width="200" height="40">
            <Text align="CENTER">
                <Font family="SYNC_TO_DEVICE" size="24" color="#ff3ddc84">TatisNela</Font>
            </Text>
        </PartText>

        <!-- La hora -->
        <DigitalClock x="0" y="160" width="450" height="120">
            <TimeText format="HH:mm" align="CENTER" x="0" y="0" width="450" height="120">
                <Font family="SYNC_TO_DEVICE" size="110" color="#ffffffff" weight="BOLD" />
            </TimeText>
            <!-- En ambiente, letra fina -->
            <Variant mode="AMBIENT" target="alpha" value="200" />
        </DigitalClock>

        <!-- Hueco de complicación: por defecto, nuestros pedidos -->
        <ComplicationSlot
            slotId="0" x="175" y="310" width="100" height="100"
            supportedTypes="SHORT_TEXT RANGED_VALUE"
            isCustomizable="TRUE">
            <DefaultProviderPolicy
                defaultSystemProvider="STEP_COUNT"
                defaultSystemProviderType="SHORT_TEXT" />
            <BoundingOval x="0" y="0" width="100" height="100" />
            <Complication type="SHORT_TEXT">
                <PartText x="0" y="30" width="100" height="40">
                    <Text align="CENTER">
                        <Font family="SYNC_TO_DEVICE" size="28" color="#ffffffff">
                            <Template>%s<Parameter expression="[COMPLICATION.TEXT]" /></Template>
                        </Font>
                    </Text>
                </PartText>
            </Complication>
            <Complication type="RANGED_VALUE">
                <!-- Un arco con el progreso y el número en el centro -->
                <PartDraw x="0" y="0" width="100" height="100">
                    <Arc centerX="50" centerY="50" width="90" height="90" startAngle="0"
                         endAngle="[COMPLICATION.RANGED_VALUE_VALUE] / [COMPLICATION.RANGED_VALUE_MAX] * 360">
                        <Stroke color="#ff3ddc84" thickness="8" cap="ROUND" />
                    </Arc>
                </PartDraw>
            </Complication>
        </ComplicationSlot>
    </Scene>
</WatchFace>
```

| Elemento | Para qué |
|---|---|
| `Scene` | Todo lo que se dibuja, de atrás hacia delante |
| `DigitalClock` / `AnalogClock` | La hora (digital o con manecillas) |
| `PartText`, `PartImage`, `PartDraw` | Textos, imágenes y formas |
| `Variant mode="AMBIENT"` | Cambios en modo ambiente (ocultar, atenuar) |
| `ComplicationSlot` | Un hueco donde el usuario elige complicación (la tuya del [tema 3](56-wear-widgets-tiles-complicaciones.md) o cualquier otra) |
| `[COMPLICATION.TEXT]` | Expresiones con los datos de la complicación |
| `UserConfigurations` | Opciones que el usuario elige: colores, estilos |

> La complicación **por defecto** debe ser del **sistema** (pasos, batería…). Para que sea la de tu app, el usuario la elige al personalizar la esfera. Puedes usar `primaryProvider` en `DefaultProviderPolicy` para sugerir la tuya si está instalada.

### 1.5 Metadatos

```xml
<!-- res/xml/watch_face_info.xml -->
<WatchFaceInfo>
    <Preview value="@drawable/esfera_preview" />
    <Category value="CATEGORY_EMPTY" />
    <AvailableInRetail value="true" />
    <MultipleInstancesAllowed value="true" />
    <Editable value="true" />
</WatchFaceInfo>
```

### 1.6 Instalar y probar

```bash
./gradlew :watchface:installDebug
```

En el reloj: mantén pulsada la esfera actual → desliza hasta **+ Añadir esfera** → elige la tuya. Para el modo ambiente, `adb shell input keyevent KEYCODE_SLEEP`.

> Antes de subir a Play, pasa el **validador de WFF** y la **herramienta de memoria** que publica Google: Play rechaza esferas con XML inválido o que usan demasiada memoria (imágenes enormes).

### 1.7 Watch Face Push

Si quieres que tu **app** instale y cambie esferas (por ejemplo, una "tienda" de esferas del restaurante), existe la **Watch Face Push API** (Wear OS 6+). Es para casos especiales; la mayoría publica la esfera directamente en Play.

---

## 2. Batería: la regla número uno

Un reloj tiene una batería de ~300-500 mAh (un móvil, ~5.000). Cada cosa que haces se nota.

### 2.1 Lo que más gasta

| Gasta mucho | Alternativa |
|---|---|
| Pantalla encendida con colores claros | **Fondo negro**, poco color |
| Mantener la app visible en ambiente sin necesidad | Solo en pantallas que lo pidan (temporizador) |
| Despertar la CPU a menudo (alarmas, workers cada minuto) | Agrupar trabajo; WorkManager con intervalos largos |
| Red frecuente | Pocas peticiones, `DataClient` sin `setUrgent` cuando no corre prisa |
| Sensores en continuo (pulso, GPS) | Solo mientras se usan; `PassiveMonitoringClient` para el día |
| Animaciones infinitas | Pararlas cuando no se ven y en ambiente |
| Actualizar tiles y complicaciones cada pocos segundos | Actualizar cuando cambian los datos |
| `WakeLock` sin soltar | Evítalos; si los usas, con tiempo máximo |

### 2.2 Medir

```bash
# Reiniciar estadísticas, usar la app un rato y ver el consumo
adb shell dumpsys batterystats --reset
# ... usar la app 10 minutos ...
adb shell dumpsys batterystats > bateria.txt
```

Analiza `bateria.txt` con **Battery Historian** o mira en Android Studio el **Power Profiler** (en dispositivos compatibles). También el **App Inspection → Background Task Inspector** para ver workers y alarmas.

### 2.3 Rendimiento

- Usa **Baseline Profiles** también en el módulo `wear` ([Publicar](48-publicar-play.md)): el arranque es más rápido en procesadores de reloj.
- Evita recomposiciones innecesarias (mira [Estado en Compose](10-estado-en-compose.md)): en el reloj se notan más.
- Imágenes pequeñas: Coil con `size` acorde a 200 dp, no fotos de 4.000 px.

---

## 3. Probar la app de reloj

### 3.1 Pruebas de Compose

Las mismas herramientas que en [Pruebas](47-pruebas.md) funcionan en Wear:

```kotlin
class PedidosWearTest {
    @get:Rule val compose = createComposeRule()

    @Test
    fun muestraLosPedidosYAbreElDetalle() {
        var abierto: String? = null
        compose.setContent {
            TatisNelaWearTheme {
                PedidosWearContenido(
                    estado = PedidosRelojUiState(cargando = false, pedidos = listOf(pedidoDemo("a", mesa = 5))),
                    onAbrir = { abierto = it },
                )
            }
        }
        compose.onNodeWithText("Mesa 5").performClick()
        assertEquals("a", abierto)
    }
}
```

### 3.2 Pruebas de tiles

`tiles-testing` permite pedir el tile a tu servicio en una prueba y revisar su contenido:

```kotlin
@RunWith(AndroidJUnit4::class)
class PedidosTileTest {
    @Test
    fun sinPedidosMuestraTextoVacio() = runTest {
        val servicio = PedidosTileService().apply { repo = FakePedidosRelojRepository(emptyList()) }
        val cliente = TestTileClient(servicio, this, StandardTestDispatcher(testScheduler))
        val tile = cliente.requestTile(RequestBuilders.TileRequest.Builder().build()).await()
        val texto = tile.tileTimeline.toString()
        assertTrue("Sin pedidos" in texto)
    }
}
```

### 3.3 En dispositivos

| Qué probar | Dónde |
|---|---|
| Pantalla pequeña (192 dp) y grande | Emuladores Small Round y Large Round |
| Letra grande | Ajustes → Accesibilidad → Tamaño de fuente (máximo) |
| Sin móvil | Desempareja o activa el modo avión en el móvil |
| Modo ambiente | `adb shell input keyevent KEYCODE_SLEEP` |
| TalkBack | Ajustes → Accesibilidad → TalkBack |
| Wear OS antiguo | Emulador con Wear OS 4 (API 33) |
| Wear OS 7 | Emulador Canary de Wear OS 7 (widgets, Live Updates) |

---

## 4. La lista de calidad de Wear OS

Google revisa las apps de reloj antes de mostrarlas en Play para Wear OS. Los puntos principales:

| Área | Requisito |
|---|---|
| **Funcionalidad** | La app hace algo útil **en el reloj** (no es solo un mensaje "abre el móvil") |
| **Independiente** | Si declaras `standalone = true`, funciona sin el móvil (con su propia sesión y red) |
| **Pantallas redondas** | Nada se corta en las esquinas; textos dentro del área visible |
| **Navegación** | Deslizar para volver funciona en todas las pantallas; no hay botones "Atrás" en pantalla |
| **Hora visible** | `TimeText` en las pantallas principales |
| **Corona** | Las listas se desplazan con la corona |
| **Rendimiento** | Arranca rápido; sin tirones al desplazar |
| **Modo ambiente** | Si se queda visible en ambiente, sigue las reglas (negro, poco color, sin animaciones) |
| **Tiles y complicaciones** | Si los tiene, se cargan bien, con datos útiles y estado vacío |
| **Notificaciones** | Sin duplicados con las del móvil |
| **Capturas** | Representan el reloj de verdad (no del móvil) |

> Algo que Google rechaza mucho: apps de reloj que son **solo un mando** de la app del móvil y no funcionan sin él, declaradas como independientes.

---

## 5. Publicar en Google Play para relojes

### 5.1 Cómo se reparte

| Componente | Cómo se publica |
|---|---|
| App de reloj (`wear`) | **AAB propio** en la **misma app** de Play Console que el móvil (mismo `applicationId`) |
| Esfera (`watchface`) | Una app **separada** en Play Console (otro `applicationId`) |
| App del móvil (`app`) | Como siempre |

> Hace años, la app de reloj iba **dentro** del APK del móvil. Eso ya no existe: cada formato sube su propio AAB.

### 5.2 Rangos de `versionCode`

Como en [TV](53-tv-integracion-publicar.md), para no chocar en la misma app de Play:

| Módulo | `versionCode` |
|---|---|
| app (móvil) | 1.000.000 + n |
| tv | 2.000.000 + n |
| wear | 3.000.000 + n |

### 5.3 Activar Wear OS

1. **Prueba y lanzamiento → Configuración avanzada → Formatos → Añadir formato → Wear OS**.
2. Opcional: un **canal solo de Wear OS** para lanzar la app de reloj por separado.
3. Acepta la **revisión de calidad de Wear OS**.

### 5.4 Ficha para relojes

| Recurso | Requisito |
|---|---|
| **Capturas de Wear OS** | Al menos 1, **cuadradas 1:1**, mínimo 384 × 384 px, de la app real **sin marco** de reloj ni máscara redonda (Play la recorta) |
| Descripción | Menciona que hay app de reloj y qué hace sin el móvil |
| Vídeo | Opcional |

Haz las capturas en el emulador **Large Round** (**Extended controls → Snapshot** o `adb exec-out screencap -p > reloj.png`).

### 5.5 Cómo lo instala el usuario

- Desde **Play Store en el reloj**.
- Desde **Play Store en el móvil**: en la ficha aparece "Instalar en más dispositivos" → su reloj.
- Si el usuario instala la app del **móvil**, Play puede **sugerir** la del reloj.

Todo lo demás (firma, R8, seguridad de los datos, prueba cerrada de 14 días para cuentas personales nuevas) es igual que en [Publicar en Google Play](48-publicar-play.md).

---

## 6. Proyecto: TatisNela Reloj lista para publicar

### 6.1 La esfera del restaurante

Crea el módulo `watchface` con el `watchface.xml` de la sección 1.4:

- Fondo negro, "TatisNela" en verde arriba.
- Hora grande en el centro; más fina en ambiente.
- Un hueco de complicación abajo, que acepta `SHORT_TEXT` y `RANGED_VALUE` (la complicación de pedidos del [tema 3](56-wear-widgets-tiles-complicaciones.md) encaja).
- Una `UserConfiguration` para elegir el color del nombre (verde, naranja, blanco).

### 6.2 Revisión de batería

| Revisa | Cambio |
|---|---|
| `AmbientLifecycleObserver` | Solo en la pantalla del temporizador |
| `PuenteReloj` en el móvil | `debounce` y `setUrgent()` solo para cambios de estado, no en cada actualización |
| Tile | `freshnessIntervalMillis` de 15 min + `requestUpdate` al cambiar datos |
| Complicación | `UPDATE_PERIOD_SECONDS = 0` |
| Pulso | Solo en la pantalla "Descanso", con `WhileSubscribed` |
| Imágenes | Coil con tamaño máximo 200 dp |

Mide con `batterystats` 30 minutos de uso antes y después.

### 6.3 Pruebas

- `PedidosRelojViewModelTest` con un repositorio fake ([Pruebas](47-pruebas.md)).
- `PedidosWearTest` (Compose) de la sección 3.1.
- `PedidosTileTest` (tiles-testing) con lista vacía y con pedidos.

### 6.4 Checklist de publicación del reloj

- [ ] `applicationId` igual que el móvil; `versionCode` en el rango 3.000.000.
- [ ] `standalone = true` solo si de verdad funciona sin el móvil (con Firestore directo como en el ejercicio 3 del [tema 4](57-wear-datos-salud.md)).
- [ ] Revisar todas las pantallas en **Small Round** con **letra grande**.
- [ ] Deslizar para volver en todas las pantallas.
- [ ] Sin notificaciones duplicadas.
- [ ] Permisos: `READ_HEART_RATE` (Wear OS 6+) y `BODY_SENSORS` con `maxSdkVersion="35"`.
- [ ] Capturas cuadradas de: lista, detalle, tile y complicación en una esfera.
- [ ] `./gradlew :wear:bundleRelease` y subir al canal de **prueba interna**; instalar desde Play en el reloj.
- [ ] Activar el formato **Wear OS** en Play Console y enviar a revisión.
- [ ] Esfera: validador de WFF, herramienta de memoria y publicarla como **app aparte**.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Hacer una esfera | Watch Face Format: módulo sin código, `res/raw/watchface.xml` |
| Mi dato en mi esfera | `ComplicationSlot` + mi proveedor de complicaciones |
| Esfera en ambiente | `Variant mode="AMBIENT"` |
| Instalar esferas desde mi app | Watch Face Push API (Wear OS 6+) |
| Gastar poca batería | Negro, poco ambiente, pocas actualizaciones, sensores solo al usarlos |
| Medir batería | `dumpsys batterystats` + Battery Historian / Power Profiler |
| Probar pantallas | `createComposeRule` como en el móvil |
| Probar tiles | `tiles-testing` (`TestTileClient`) |
| Publicar la app de reloj | Mismo id, AAB propio, rango de `versionCode`, formato Wear OS en Play Console |
| Capturas | Cuadradas 1:1, ≥ 384 px, sin marco |
| Publicar la esfera | App aparte con su propio `applicationId` |

---

## Errores comunes

- **La esfera no aparece para elegir**: falta `hasCode="false"`, la propiedad `format.version` o el `watch_face_info.xml`.
- **Play rechaza la esfera**: XML inválido o exceso de memoria (imágenes grandes). Pasa el validador.
- **Intentar hacer una esfera con las APIs de Kotlin antiguas**: ya no se pueden instalar. WFF.
- **La complicación de tu app no se ofrece en tu esfera**: el `supportedTypes` del hueco no incluye los tipos que ofreces.
- **"El código de versión ya se ha usado"**: el AAB del reloj tiene el mismo `versionCode` que el del móvil.
- **Rechazo por "no funciona sin teléfono"**: declaraste `standalone = true` y la app depende del móvil.
- **Capturas rechazadas**: con marco de reloj, redondas o del móvil.
- **Usuarios quejándose de batería**: revisa la tabla 2.1; casi siempre es ambiente, sensores o actualizaciones frecuentes.

---

## Ejercicios

1. **Esfera analógica.** Haz una versión con `AnalogClock` y manecillas (`HourHand`, `MinuteHand`, `SecondHand`) con el logo en el centro.
2. **Colores configurables.** Añade una `UserConfigurations` con tres colores y úsala en el nombre y el arco de la complicación.
3. **Prueba del tile.** Escribe la prueba de `PedidosTileService` con dos pedidos en cocina y comprueba que aparece "2".
4. **Batería antes y después.** Mide 30 minutos con el pulso activado todo el tiempo y luego solo en "Descanso". Compara.
5. **Ficha completa.** Prepara 4 capturas cuadradas del reloj y redacta en la descripción de Play un párrafo sobre la app de reloj.

---

## Fuentes

- [Watch Face Format](https://developer.android.com/training/wearables/wff)
- [Configurar un proyecto de Watch Face Format](https://developer.android.com/training/wearables/wff/setup)
- [Referencia del Watch Face Format](https://developer.android.com/reference/wear-os/wff/watch-face)
- [Complicaciones en Watch Face Format](https://developer.android.com/training/wearables/wff/complications)
- [Watch Face Push](https://developer.android.com/training/wearables/watch-face-push)
- [Notas de versión de Wear Watch Face (obsolescencia)](https://developer.android.com/jetpack/androidx/releases/wear-watchface)
- [Ahorrar batería en Wear OS](https://developer.android.com/training/wearables/apps/power)
- [Probar tiles](https://developer.android.com/training/wearables/tiles/testing)
- [Calidad de las apps de Wear OS](https://developer.android.com/docs/quality-guidelines/wear-app-quality)
- [Empaquetar y distribuir apps de Wear OS](https://developer.android.com/training/wearables/packaging)
- [Recursos gráficos de Wear OS en Play](https://support.google.com/googleplay/android-developer/answer/9866151)
- [Novedades de Wear OS 7](https://android-developers.googleblog.com/2026/05/whats-new-wear-os-7.html)
