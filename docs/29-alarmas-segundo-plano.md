# Alarmas y trabajo en segundo plano

> Cómo hace tu app cosas **cuando no está en pantalla**: avisar a una hora exacta, sincronizar datos cada cierto tiempo, subir un archivo aunque el usuario cierre la app, o llevar un cronómetro que se ve en la barra de notificaciones.
> Vemos las tres herramientas: **AlarmManager** (a una hora), **WorkManager** (trabajo que tiene que terminar sí o sí) y los **servicios en primer plano** (algo que el usuario está viendo ahora mismo).
> Al final montamos los **recordatorios de cocina** de TatisNelaExcercise con las tres piezas, MVVM y Hilt.

| Pieza | De dónde viene |
|---|---|
| `AlarmManager`, `BroadcastReceiver`, `Service` | Android (sin dependencias) |
| `WorkManager`, `CoroutineWorker` | `androidx.work:work-runtime` 2.12.0 |
| `@HiltWorker` | `androidx.hilt:hilt-work` (misma versión que `hiltAndroidx`) |
| `NotificationCompat`, `ServiceCompat` | `androidx.core` (ya la tienes) |

---

## 1. La idea: ¿qué herramienta uso?

Cuando tu app sale de la pantalla, Android la puede **dormir o matar** en cualquier momento para ahorrar batería. Por eso no basta con un `viewModelScope.launch`: esa corrutina muere con la app. Hay que pedirle a Android que haga el trabajo por ti.

| Necesito… | Herramienta | Ejemplo |
|---|---|---|
| Hacer algo **mientras la app está abierta** | Corrutinas (`viewModelScope`) | Cargar la lista de platos |
| Que suene algo **a una hora concreta** | `AlarmManager` | "Saca el pan del horno a las 7:30" |
| Un trabajo que **tiene que terminar**, aunque cierren la app o reinicien el teléfono | `WorkManager` | Subir las fotos, copia de seguridad, sincronizar |
| Un trabajo **repetido** (cada hora, cada día) | `WorkManager` periódico | Borrar pedidos viejos cada noche |
| Algo **largo que el usuario está viendo** | Servicio en primer plano | Cronómetro, música, navegación GPS, grabar audio |

> **Regla de Google:** si puedes usar WorkManager, úsalo. AlarmManager solo para horas exactas que ve el usuario, y servicios en primer plano solo para lo que el usuario nota que está pasando.

---

## 2. Antes de empezar: una notificación mínima

Las tres herramientas suelen terminar mostrando una **notificación**. Lo justo para este tema (el tema de [Notificaciones push](31-notificaciones-push-fcm.md) lo explica a fondo):

```kotlin
object Avisos {
    const val CANAL_RECORDATORIOS = "recordatorios"
    const val CANAL_SERVICIO = "servicio"

    /** Se llama una vez, en Application.onCreate. Crear un canal que ya existe no hace nada. */
    fun crearCanales(context: Context) {
        val nm = context.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannels(
            listOf(
                NotificationChannel(CANAL_RECORDATORIOS, "Recordatorios", NotificationManager.IMPORTANCE_HIGH),
                NotificationChannel(CANAL_SERVICIO, "Cronómetro", NotificationManager.IMPORTANCE_LOW)
            )
        )
    }

    @SuppressLint("MissingPermission")
    fun mostrar(context: Context, id: Int, titulo: String, texto: String) {
        if (!NotificationManagerCompat.from(context).areNotificationsEnabled()) return
        val n = NotificationCompat.Builder(context, CANAL_RECORDATORIOS)
            .setSmallIcon(R.drawable.ic_cocina)
            .setContentTitle(titulo)
            .setContentText(texto)
            .setAutoCancel(true)
            .build()
        NotificationManagerCompat.from(context).notify(id, n)
    }
}
```

En Android 13+ necesitas el permiso `POST_NOTIFICATIONS` (ver [Permisos](27-permisos.md)).

---

## 3. AlarmManager: a una hora concreta

### 3.1 Las piezas

1. Un **`BroadcastReceiver`**: la clase que Android despierta cuando llega la hora.
2. Un **`PendingIntent`**: un "sobre" con la dirección del receptor que le das a Android para que lo abra después.
3. El **`AlarmManager`**: le dices "a esta hora, abre este sobre".

```kotlin
class AlarmaReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val plato = intent.getStringExtra("plato") ?: "tu plato"
        Avisos.mostrar(context, plato.hashCode(), "¡Listo!", "Ya puedes sacar $plato")
    }
}
```

```xml
<application ...>
    <receiver android:name=".alarmas.AlarmaReceiver" android:exported="false" />
</application>
```

> `onReceive` tiene unos **10 segundos** y corre en el hilo principal. Si necesitas más (leer Room, llamar a internet), usa `goAsync()` o, mejor, lanza un trabajo de WorkManager desde ahí.

### 3.2 Programar la alarma

```kotlin
fun programarAlarma(context: Context, plato: String, cuando: Long /* millis */) {
    val alarmManager = context.getSystemService(AlarmManager::class.java)

    val intent = Intent(context, AlarmaReceiver::class.java).putExtra("plato", plato)
    val sobre = PendingIntent.getBroadcast(
        context,
        plato.hashCode(),                                    // requestCode: distinto por alarma
        intent,
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
    )

    alarmManager.set(AlarmManager.RTC_WAKEUP, cuando, sobre)   // aproximada
}

// Dentro de 20 minutos
programarAlarma(context, "Ajiaco", System.currentTimeMillis() + 20 * 60_000)
```

| Parte | Significa |
|---|---|
| `RTC_WAKEUP` | Hora del reloj, y despierta el teléfono si está dormido. |
| `ELAPSED_REALTIME_WAKEUP` | Tiempo desde que se encendió el teléfono. Mejor para "dentro de X minutos" (no le afecta cambiar la hora). |
| `requestCode` | Identifica la alarma. Mismo `requestCode` + mismo `Intent` = **misma alarma** (se reemplaza). |
| `FLAG_IMMUTABLE` | Obligatorio desde Android 12: nadie puede cambiar tu sobre. |

### 3.3 Exacta o aproximada

Para ahorrar batería, Android **agrupa** las alarmas normales y pueden llegar minutos tarde. Si la hora importa al segundo:

| Método | Precisión | Necesita permiso |
|---|---|---|
| `set()` | Aproximada (puede retrasarse) | No |
| `setWindow(tipo, inicio, ventana, pi)` | Dentro de una ventana que tú eliges | No |
| `setAndAllowWhileIdle()` | Aproximada, también en modo reposo (*Doze*) | No |
| `setExactAndAllowWhileIdle()` | **Exacta**, también en reposo | `SCHEDULE_EXACT_ALARM` o `USE_EXACT_ALARM` |
| `setAlarmClock(info, pi)` | **Exacta**, y sale el icono de despertador en la barra | `SCHEDULE_EXACT_ALARM` o `USE_EXACT_ALARM` |

Los dos permisos de alarma exacta:

```xml
<!-- Para apps de despertador, temporizador o calendario: concedido al instalar -->
<uses-permission android:name="android.permission.USE_EXACT_ALARM" />

<!-- Para el resto: el usuario lo activa en Ajustes (desde Android 14 viene desactivado) -->
<uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />
```

> Google Play **solo acepta `USE_EXACT_ALARM`** si tu app es de verdad un despertador, temporizador o calendario. Si no, usa `SCHEDULE_EXACT_ALARM` y comprueba antes:

```kotlin
fun programarExacta(context: Context, cuando: Long, sobre: PendingIntent) {
    val am = context.getSystemService(AlarmManager::class.java)
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !am.canScheduleExactAlarms()) {
        // Sin permiso: caer a una aproximada (o mandar a Ajustes, ver el tema de Permisos)
        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, cuando, sobre)
        return
    }
    am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, cuando, sobre)
}
```

### 3.4 Cancelar

Para cancelar, creas **el mismo sobre** (mismo `requestCode`, mismo `Intent`) y se lo das a `cancel`:

```kotlin
fun cancelarAlarma(context: Context, plato: String) {
    val sobre = PendingIntent.getBroadcast(
        context, plato.hashCode(),
        Intent(context, AlarmaReceiver::class.java),
        PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE
    ) ?: return                                       // null = no había alarma
    context.getSystemService(AlarmManager::class.java).cancel(sobre)
    sobre.cancel()
}
```

### 3.5 Las alarmas se borran al reiniciar

Si el teléfono se apaga, **todas tus alarmas desaparecen**. Hay que guardarlas (en [Room](05-room.md)) y volver a programarlas cuando el teléfono arranca:

```xml
<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />

<receiver android:name=".alarmas.ArranqueReceiver" android:exported="true">
    <intent-filter>
        <action android:name="android.intent.action.BOOT_COMPLETED" />
    </intent-filter>
</receiver>
```

```kotlin
@AndroidEntryPoint
class ArranqueReceiver : BroadcastReceiver() {
    @Inject lateinit var repo: RecordatoriosRepository

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED) return
        val pendiente = goAsync()                         // pedimos más tiempo
        CoroutineScope(Dispatchers.IO).launch {
            try { repo.reprogramarTodas() } finally { pendiente.finish() }
        }
    }
}
```

> También se borran si el usuario hace **"Forzar detención"** de la app. En ese caso no recibes `BOOT_COMPLETED`; se vuelven a programar la próxima vez que abra la app.

---

## 4. WorkManager: trabajo que tiene que terminar

### 4.1 Añadirlo

```toml
[versions]
work = "2.12.0"

[libraries]
androidx-work-runtime = { group = "androidx.work", name = "work-runtime", version.ref = "work" }
```

```kotlin
dependencies {
    implementation(libs.androidx.work.runtime)
}
```

> Desde la versión 2.9, `work-runtime-ktx` está vacía: `CoroutineWorker` vive en `work-runtime`. WorkManager 2.12 pide `minSdk` 24.

### 4.2 Un `Worker`

Un *worker* es una clase con una función `doWork` que devuelve cómo le fue:

```kotlin
class LimpiarPedidosWorker(
    context: Context,
    params: WorkerParameters
) : CoroutineWorker(context, params) {

    override suspend fun doWork(): Result {
        return try {
            val dias = inputData.getInt("dias", 30)
            val borrados = borrarPedidosDeHaceMasDe(dias)        // función suspend (Room)
            Result.success(workDataOf("borrados" to borrados))
        } catch (e: IOException) {
            Result.retry()                                       // volver a intentar más tarde
        } catch (e: Exception) {
            Result.failure()
        }
    }
}
```

| Resultado | Qué hace WorkManager |
|---|---|
| `Result.success()` | Terminado. |
| `Result.retry()` | Lo vuelve a intentar con espera creciente (*backoff*). |
| `Result.failure()` | No lo intenta más. |

`CoroutineWorker` ya corre en `Dispatchers.Default`; puedes llamar a funciones `suspend` y usar `withContext(Dispatchers.IO)` como siempre.

### 4.3 Ponerlo en la cola

```kotlin
// Una sola vez
val peticion = OneTimeWorkRequestBuilder<LimpiarPedidosWorker>()
    .setInputData(workDataOf("dias" to 30))
    .build()

WorkManager.getInstance(context).enqueue(peticion)
```

### 4.4 Condiciones (*constraints*)

Que solo corra cuando se cumplan:

```kotlin
val condiciones = Constraints.Builder()
    .setRequiredNetworkType(NetworkType.UNMETERED)   // con Wi-Fi
    .setRequiresCharging(true)                       // cargando
    .setRequiresBatteryNotLow(true)
    .setRequiresStorageNotLow(true)
    .build()

val subirFotos = OneTimeWorkRequestBuilder<SubirFotosWorker>()
    .setConstraints(condiciones)
    .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
    .build()
```

Si apagan el Wi-Fi a mitad de trabajo, WorkManager **para** el worker y lo vuelve a lanzar cuando vuelva.

### 4.5 Trabajo periódico

```kotlin
val cadaDia = PeriodicWorkRequestBuilder<LimpiarPedidosWorker>(1, TimeUnit.DAYS)
    .setConstraints(Constraints.Builder().setRequiresCharging(true).build())
    .build()

WorkManager.getInstance(context).enqueueUniquePeriodicWork(
    "limpiar_pedidos",                           // nombre único
    ExistingPeriodicWorkPolicy.KEEP,             // si ya existe, déjalo como está
    cadaDia
)
```

> **El mínimo es 15 minutos.** Si pides menos, WorkManager usa 15. Para "cada segundo" no sirve: eso es un servicio en primer plano.

Usa **siempre** `enqueueUnique...` para trabajos que programas al abrir la app. Si no, cada vez que se abre la app se añade otro trabajo igual.

| Política | Si ya existe uno con ese nombre… |
|---|---|
| `KEEP` | Deja el viejo, ignora el nuevo |
| `REPLACE` / `CANCEL_AND_REENQUEUE` | Cancela el viejo y pone el nuevo |
| `APPEND` (solo una vez) | Pone el nuevo **después** del viejo |
| `UPDATE` | Cambia la configuración del viejo sin cancelarlo |

### 4.6 Encadenar trabajos

```kotlin
WorkManager.getInstance(context)
    .beginUniqueWork("respaldo", ExistingWorkPolicy.REPLACE, comprimirFotos)
    .then(subirZip)
    .then(borrarTemporales)
    .enqueue()
```

Si uno falla, los siguientes no se ejecutan. La salida (`outputData`) de uno llega como `inputData` al siguiente.

### 4.7 Ver el progreso desde Compose

Un worker puede informar su avance:

```kotlin
override suspend fun doWork(): Result {
    fotos.forEachIndexed { i, foto ->
        subir(foto)
        setProgress(workDataOf("hecho" to i + 1, "total" to fotos.size))
    }
    return Result.success()
}
```

Y el ViewModel lo escucha como un `Flow`:

```kotlin
val progreso: StateFlow<String> = workManager
    .getWorkInfosForUniqueWorkFlow("respaldo")
    .map { lista ->
        val info = lista.firstOrNull() ?: return@map "Sin respaldo"
        when (info.state) {
            WorkInfo.State.ENQUEUED -> "Esperando Wi-Fi…"
            WorkInfo.State.RUNNING -> {
                val hecho = info.progress.getInt("hecho", 0)
                val total = info.progress.getInt("total", 0)
                "Subiendo $hecho de $total"
            }
            WorkInfo.State.SUCCEEDED -> "Respaldo terminado"
            WorkInfo.State.FAILED -> "Falló"
            WorkInfo.State.CANCELLED -> "Cancelado"
            WorkInfo.State.BLOCKED -> "Esperando al paso anterior"
        }
    }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), "")
```

### 4.8 Cancelar

```kotlin
workManager.cancelUniqueWork("respaldo")
workManager.cancelWorkById(peticion.id)
workManager.cancelAllWorkByTag("fotos")       // si le pusiste .addTag("fotos")
```

### 4.9 WorkManager con Hilt

Para inyectar un repositorio en el worker:

```toml
[libraries]
androidx-hilt-work = { group = "androidx.hilt", name = "hilt-work", version.ref = "hiltAndroidx" }
androidx-hilt-compiler = { group = "androidx.hilt", name = "hilt-compiler", version.ref = "hiltAndroidx" }
```

```kotlin
dependencies {
    implementation(libs.androidx.hilt.work)
    ksp(libs.androidx.hilt.compiler)
}
```

```kotlin
@HiltWorker
class LimpiarPedidosWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val pedidos: PedidosRepository           // inyectado por Hilt
) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        pedidos.borrarAntiguos(dias = 30)
        return Result.success()
    }
}
```

La `Application` le da a WorkManager la fábrica de Hilt:

```kotlin
@HiltAndroidApp
class CocinaApp : Application(), Configuration.Provider {

    @Inject lateinit var workerFactory: HiltWorkerFactory

    override val workManagerConfiguration: Configuration
        get() = Configuration.Builder().setWorkerFactory(workerFactory).build()

    override fun onCreate() {
        super.onCreate()
        Avisos.crearCanales(this)
    }
}
```

Y se quita el arranque automático de WorkManager en el manifest (si no, usa la fábrica normal y falla con *"could not create instance of worker"*):

```xml
<application ...>
    <provider
        android:name="androidx.startup.InitializationProvider"
        android:authorities="${applicationId}.androidx-startup"
        android:exported="false"
        tools:node="merge">
        <meta-data
            android:name="androidx.work.WorkManagerInitializer"
            android:value="androidx.startup"
            tools:node="remove" />
    </provider>
</application>
```

Para inyectar el propio `WorkManager` en repositorios y ViewModels:

```kotlin
@Module
@InstallIn(SingletonComponent::class)
object WorkModule {
    @Provides @Singleton
    fun workManager(@ApplicationContext c: Context): WorkManager = WorkManager.getInstance(c)
}
```

---

## 5. Servicios en primer plano

### 5.1 Qué son

Un **servicio** es un componente sin pantalla. Un servicio **en primer plano** (*foreground service*) es uno que el usuario **sabe** que está funcionando, porque lleva una notificación fija. Android casi nunca lo mata.

Úsalo solo para cosas que el usuario nota: reproducir música, navegar con GPS, grabar audio, un cronómetro, mantener conectado un sensor Bluetooth.

### 5.2 El tipo es obligatorio (Android 14+)

Desde Android 14 cada servicio en primer plano declara **para qué es**, y cada tipo tiene su permiso:

| Tipo | Para | Permiso extra |
|---|---|---|
| `mediaPlayback` | Música, podcasts | `FOREGROUND_SERVICE_MEDIA_PLAYBACK` |
| `location` | Navegación, seguir una ruta | `FOREGROUND_SERVICE_LOCATION` + permiso de ubicación |
| `microphone` | Grabar audio | `FOREGROUND_SERVICE_MICROPHONE` + `RECORD_AUDIO` |
| `camera` | Videollamada, grabar | `FOREGROUND_SERVICE_CAMERA` + `CAMERA` |
| `connectedDevice` | Bluetooth, USB, reloj | `FOREGROUND_SERVICE_CONNECTED_DEVICE` + permiso de Bluetooth |
| `health` | Entrenamiento, pasos | `FOREGROUND_SERVICE_HEALTH` |
| `dataSync` | Subir/bajar datos | `FOREGROUND_SERVICE_DATA_SYNC` (mejor usa WorkManager) |
| `shortService` | Algo corto (máx. ~3 min) | Ninguno |
| `specialUse` | Lo que no encaja | `FOREGROUND_SERVICE_SPECIAL_USE` + explicación a Google Play |

```xml
<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />

<application ...>
    <service
        android:name=".cronometro.CronometroService"
        android:exported="false"
        android:foregroundServiceType="specialUse">
        <property
            android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
            android:value="Temporizador de cocina visible para el usuario" />
    </service>
</application>
```

> Un temporizador de cocina encaja mejor con **una alarma exacta** (sección 3) que con un servicio. Aquí usamos el servicio para **mostrar la cuenta atrás en vivo** en la notificación, que es lo que la alarma no puede hacer.

### 5.3 El servicio

```kotlin
class CronometroService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var cuenta: Job? = null

    override fun onBind(intent: Intent?): IBinder? = null        // no se enlaza, solo se arranca

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACCION_PARAR -> {
                pararTodo()
                return START_NOT_STICKY
            }
        }

        val segundos = intent?.getIntExtra(EXTRA_SEGUNDOS, 60) ?: 60
        val plato = intent?.getStringExtra(EXTRA_PLATO) ?: "Plato"

        // 1. Pasar a primer plano EN MENOS DE 5 SEGUNDOS o Android cierra la app
        ServiceCompat.startForeground(
            this, ID_NOTIF, notificacion(plato, segundos),
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE)
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0
        )

        // 2. Hacer el trabajo
        cuenta?.cancel()
        cuenta = scope.launch {
            for (quedan in segundos downTo 0) {
                NotificationManagerCompat.from(this@CronometroService)
                    .notifyIfAllowed(ID_NOTIF, notificacion(plato, quedan))
                delay(1_000)
            }
            Avisos.mostrar(this@CronometroService, plato.hashCode(), "¡Listo!", "$plato está listo")
            pararTodo()
        }
        return START_NOT_STICKY        // si Android lo mata, no lo reinicies
    }

    private fun notificacion(plato: String, quedan: Int): Notification {
        val parar = PendingIntent.getService(
            this, 0,
            Intent(this, CronometroService::class.java).setAction(ACCION_PARAR),
            PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, Avisos.CANAL_SERVICIO)
            .setSmallIcon(R.drawable.ic_cocina)
            .setContentTitle(plato)
            .setContentText("Quedan %d:%02d".format(quedan / 60, quedan % 60))
            .setOngoing(true)                          // el usuario no la puede quitar deslizando
            .setOnlyAlertOnce(true)                    // no suena en cada actualización
            .addAction(0, "Parar", parar)
            .build()
    }

    private fun pararTodo() {
        cuenta?.cancel()
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    companion object {
        const val ID_NOTIF = 7
        const val ACCION_PARAR = "parar"
        const val EXTRA_SEGUNDOS = "segundos"
        const val EXTRA_PLATO = "plato"

        fun iniciar(context: Context, plato: String, segundos: Int) {
            val i = Intent(context, CronometroService::class.java)
                .putExtra(EXTRA_PLATO, plato)
                .putExtra(EXTRA_SEGUNDOS, segundos)
            ContextCompat.startForegroundService(context, i)
        }
    }
}

@SuppressLint("MissingPermission")
private fun NotificationManagerCompat.notifyIfAllowed(id: Int, n: Notification) {
    if (areNotificationsEnabled()) notify(id, n)
}
```

### 5.4 Reglas que te vas a encontrar

- **Solo se arranca desde primer plano.** Desde Android 12 no puedes iniciar un servicio en primer plano si tu app está en segundo plano (salvo excepciones, como al pulsar una notificación o desde una alarma exacta). Si lo intentas: `ForegroundServiceStartNotAllowedException`.
- **5 segundos** para llamar a `startForeground` después de `startForegroundService`.
- **Límite de tiempo** en algunos tipos: desde Android 15, `dataSync` y `mediaProcessing` tienen unas 6 horas al día.
- **El usuario puede pararlo** desde el *Administrador de tareas* del panel de notificaciones (Android 13+).
- Si no tienes permiso de notificaciones, el servicio **funciona igual**, pero la notificación no se ve en el panel (sí en el Administrador de tareas).

---

## 6. Proyecto: recordatorios de cocina (MVVM + Hilt)

Lo que vamos a hacer en TatisNelaExcercise:

1. Elegir un plato y en cuántos minutos avisar → **alarma exacta** que muestra una notificación con botón **"Posponer 5 min"**.
2. Ver una cuenta atrás en vivo en la barra → **servicio en primer plano**.
3. Cada noche borrar recordatorios viejos → **WorkManager periódico**.
4. Si se reinicia el teléfono, volver a programar → **`BOOT_COMPLETED`**.

```
alarmas/
├── AlarmaReceiver.kt
├── ArranqueReceiver.kt
└── ProgramadorAlarmas.kt
cronometro/
└── CronometroService.kt         (el de la sección 5)
data/recordatorios/
├── Recordatorio.kt              (entidad Room)
├── RecordatorioDao.kt
├── RecordatoriosRepository.kt
└── LimpiarRecordatoriosWorker.kt
presentation/recordatorios/
├── RecordatoriosViewModel.kt
└── RecordatoriosScreen.kt
```

### `data/recordatorios/Recordatorio.kt` y DAO

```kotlin
@Entity(tableName = "recordatorios")
data class Recordatorio(
    @PrimaryKey(autoGenerate = true) val id: Int = 0,
    val plato: String,
    val cuando: Long,                 // millis
    val hecho: Boolean = false
)

@Dao
interface RecordatorioDao {
    @Query("SELECT * FROM recordatorios WHERE hecho = 0 ORDER BY cuando")
    fun pendientes(): Flow<List<Recordatorio>>

    @Query("SELECT * FROM recordatorios WHERE hecho = 0 AND cuando > :ahora")
    suspend fun futuros(ahora: Long): List<Recordatorio>

    @Insert suspend fun insertar(r: Recordatorio): Long
    @Query("UPDATE recordatorios SET hecho = 1 WHERE id = :id") suspend fun marcarHecho(id: Int)
    @Query("UPDATE recordatorios SET cuando = :cuando WHERE id = :id") suspend fun mover(id: Int, cuando: Long)
    @Query("DELETE FROM recordatorios WHERE id = :id") suspend fun borrar(id: Int)
    @Query("DELETE FROM recordatorios WHERE cuando < :antes") suspend fun borrarAnteriores(antes: Long): Int
}
```

(Añade `Recordatorio` a tu `@Database` y sube la versión con una migración, como en [Room](05-room.md)).

### `alarmas/ProgramadorAlarmas.kt`

```kotlin
@Singleton
class ProgramadorAlarmas @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val am = context.getSystemService(AlarmManager::class.java)

    val puedeExactas: Boolean
        get() = Build.VERSION.SDK_INT < Build.VERSION_CODES.S || am.canScheduleExactAlarms()

    private fun sobre(r: Recordatorio, flags: Int = PendingIntent.FLAG_UPDATE_CURRENT): PendingIntent? =
        PendingIntent.getBroadcast(
            context, r.id,
            Intent(context, AlarmaReceiver::class.java)
                .putExtra(AlarmaReceiver.EXTRA_ID, r.id)
                .putExtra(AlarmaReceiver.EXTRA_PLATO, r.plato),
            flags or PendingIntent.FLAG_IMMUTABLE
        )

    fun programar(r: Recordatorio) {
        val pi = sobre(r) ?: return
        if (puedeExactas) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, r.cuando, pi)
        else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, r.cuando, pi)
    }

    fun cancelar(r: Recordatorio) {
        sobre(r, PendingIntent.FLAG_NO_CREATE)?.let { am.cancel(it); it.cancel() }
    }
}
```

### `data/recordatorios/RecordatoriosRepository.kt`

```kotlin
@Singleton
class RecordatoriosRepository @Inject constructor(
    private val dao: RecordatorioDao,
    private val alarmas: ProgramadorAlarmas,
    private val workManager: WorkManager
) {
    val pendientes: Flow<List<Recordatorio>> = dao.pendientes()

    suspend fun crear(plato: String, minutos: Int) {
        val r = Recordatorio(plato = plato, cuando = System.currentTimeMillis() + minutos * 60_000L)
        val id = dao.insertar(r).toInt()
        alarmas.programar(r.copy(id = id))
    }

    suspend fun posponer(id: Int, plato: String, minutos: Int = 5) {
        val r = Recordatorio(id = id, plato = plato, cuando = System.currentTimeMillis() + minutos * 60_000L)
        dao.mover(id, r.cuando)
        alarmas.programar(r)
    }

    suspend fun completar(id: Int) = dao.marcarHecho(id)

    suspend fun borrar(r: Recordatorio) {
        alarmas.cancelar(r)
        dao.borrar(r.id)
    }

    suspend fun reprogramarTodas() {
        dao.futuros(System.currentTimeMillis()).forEach(alarmas::programar)
    }

    fun programarLimpiezaNocturna() {
        val peticion = PeriodicWorkRequestBuilder<LimpiarRecordatoriosWorker>(1, TimeUnit.DAYS)
            .setConstraints(Constraints.Builder().setRequiresBatteryNotLow(true).build())
            .build()
        workManager.enqueueUniquePeriodicWork("limpiar_recordatorios", ExistingPeriodicWorkPolicy.KEEP, peticion)
    }

    suspend fun limpiar(): Int =
        dao.borrarAnteriores(System.currentTimeMillis() - TimeUnit.DAYS.toMillis(7))
}
```

### `data/recordatorios/LimpiarRecordatoriosWorker.kt`

```kotlin
@HiltWorker
class LimpiarRecordatoriosWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val repo: RecordatoriosRepository
) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val borrados = repo.limpiar()
        return Result.success(workDataOf("borrados" to borrados))
    }
}
```

### `alarmas/AlarmaReceiver.kt` con botón "Posponer"

```kotlin
@AndroidEntryPoint
class AlarmaReceiver : BroadcastReceiver() {

    @Inject lateinit var repo: RecordatoriosRepository

    override fun onReceive(context: Context, intent: Intent) {
        val id = intent.getIntExtra(EXTRA_ID, -1)
        val plato = intent.getStringExtra(EXTRA_PLATO) ?: return
        val pendiente = goAsync()

        CoroutineScope(Dispatchers.IO).launch {
            try {
                when (intent.action) {
                    ACCION_POSPONER -> {
                        repo.posponer(id, plato)
                        NotificationManagerCompat.from(context).cancel(id)
                    }
                    ACCION_HECHO -> {
                        repo.completar(id)
                        NotificationManagerCompat.from(context).cancel(id)
                    }
                    else -> mostrar(context, id, plato)        // la alarma sonó
                }
            } finally {
                pendiente.finish()
            }
        }
    }

    @SuppressLint("MissingPermission")
    private fun mostrar(context: Context, id: Int, plato: String) {
        fun accion(nombre: String) = PendingIntent.getBroadcast(
            context, id * 10 + nombre.length,
            Intent(context, AlarmaReceiver::class.java).setAction(nombre)
                .putExtra(EXTRA_ID, id).putExtra(EXTRA_PLATO, plato),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val abrirApp = PendingIntent.getActivity(
            context, id, Intent(context, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE
        )
        val n = NotificationCompat.Builder(context, Avisos.CANAL_RECORDATORIOS)
            .setSmallIcon(R.drawable.ic_cocina)
            .setContentTitle("¡$plato está listo!")
            .setContentText("Sácalo antes de que se pase")
            .setCategory(NotificationCompat.CATEGORY_ALARM)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setContentIntent(abrirApp)
            .addAction(0, "Posponer 5 min", accion(ACCION_POSPONER))
            .addAction(0, "Hecho", accion(ACCION_HECHO))
            .setAutoCancel(true)
            .build()
        if (NotificationManagerCompat.from(context).areNotificationsEnabled()) {
            NotificationManagerCompat.from(context).notify(id, n)
        }
    }

    companion object {
        const val EXTRA_ID = "id"
        const val EXTRA_PLATO = "plato"
        const val ACCION_POSPONER = "posponer"
        const val ACCION_HECHO = "hecho"
    }
}
```

### `presentation/recordatorios/RecordatoriosViewModel.kt`

```kotlin
data class RecordatoriosUiState(
    val pendientes: List<Recordatorio> = emptyList(),
    val puedeExactas: Boolean = true
)

@HiltViewModel
class RecordatoriosViewModel @Inject constructor(
    private val repo: RecordatoriosRepository,
    private val alarmas: ProgramadorAlarmas
) : ViewModel() {

    private val exactas = MutableStateFlow(alarmas.puedeExactas)

    val ui: StateFlow<RecordatoriosUiState> =
        combine(repo.pendientes, exactas) { lista, ex -> RecordatoriosUiState(lista, ex) }
            .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), RecordatoriosUiState())

    init { repo.programarLimpiezaNocturna() }

    fun crear(plato: String, minutos: Int) = viewModelScope.launch { repo.crear(plato, minutos) }
    fun borrar(r: Recordatorio) = viewModelScope.launch { repo.borrar(r) }

    /** Al volver de Ajustes, por si activó las alarmas exactas. */
    fun refrescarPermiso() { exactas.value = alarmas.puedeExactas }
}
```

### `presentation/recordatorios/RecordatoriosScreen.kt`

```kotlin
@Composable
fun RecordatoriosScreen(viewModel: RecordatoriosViewModel = hiltViewModel()) {
    val ui by viewModel.ui.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var plato by rememberSaveable { mutableStateOf("") }
    var minutos by rememberSaveable { mutableFloatStateOf(10f) }

    LifecycleResumeEffect(Unit) {
        viewModel.refrescarPermiso()
        onPauseOrDispose { }
    }

    val pedirNotif = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        if (!ui.puedeExactas) {
            Card(colors = CardDefaults.cardColors(MaterialTheme.colorScheme.errorContainer)) {
                Column(Modifier.padding(16.dp)) {
                    Text("Las alarmas pueden llegar tarde. Activa \"Alarmas y recordatorios\".")
                    TextButton(onClick = {
                        context.startActivity(
                            Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:${context.packageName}"))
                        )
                    }) { Text("Abrir Ajustes") }
                }
            }
        }

        OutlinedTextField(plato, { plato = it }, label = { Text("Plato") }, modifier = Modifier.fillMaxWidth())
        Text("Avisar en ${minutos.toInt()} min")
        Slider(minutos, { minutos = it }, valueRange = 1f..120f, steps = 0)

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(enabled = plato.isNotBlank(), onClick = {
                if (Build.VERSION.SDK_INT >= 33) pedirNotif.launch(Manifest.permission.POST_NOTIFICATIONS)
                viewModel.crear(plato, minutos.toInt())
                plato = ""
            }) { Text("Programar alarma") }

            OutlinedButton(enabled = plato.isNotBlank(), onClick = {
                CronometroService.iniciar(context, plato, minutos.toInt() * 60)
            }) { Text("Cuenta atrás") }
        }

        HorizontalDivider()
        LazyColumn {
            items(ui.pendientes, key = { it.id }) { r ->
                val hora = remember(r.cuando) {
                    SimpleDateFormat("HH:mm", Locale.getDefault()).format(Date(r.cuando))
                }
                ListItem(
                    headlineContent = { Text(r.plato) },
                    supportingContent = { Text("A las $hora") },
                    trailingContent = {
                        IconButton(onClick = { viewModel.borrar(r) }) { Icon(Icons.Default.Delete, "Borrar") }
                    }
                )
            }
        }
    }
}
```

---

## 7. Cómo probar

```bash
# Ver las alarmas programadas por tu app
adb shell dumpsys alarm | grep tatisnelaexcercise

# Simular un reinicio (solo en emulador o con root)
adb shell am broadcast -a android.intent.action.BOOT_COMPLETED -p com.example.tatisnelaexcercise

# Forzar modo reposo (Doze) para ver si tu alarma llega igual
adb shell dumpsys deviceidle force-idle
adb shell dumpsys deviceidle unforce
```

En Android Studio, **App Inspection → Background Task Inspector** muestra los trabajos de WorkManager, su estado, sus condiciones y las cadenas.

---

## Resumen en una tabla

| Quiero… | Uso |
|---|---|
| Algo a una hora (aproximada) | `alarmManager.setAndAllowWhileIdle(RTC_WAKEUP, hora, pi)` |
| Algo a una hora exacta | `setExactAndAllowWhileIdle` + `SCHEDULE_EXACT_ALARM` |
| Saber si puedo exactas | `alarmManager.canScheduleExactAlarms()` |
| Cancelar una alarma | El mismo `PendingIntent` + `alarmManager.cancel(pi)` |
| Sobrevivir al reinicio | `RECEIVE_BOOT_COMPLETED` + receptor que reprograma |
| Trabajo que debe terminar | `OneTimeWorkRequestBuilder<MiWorker>()` + `enqueue` |
| Solo con Wi-Fi o cargando | `Constraints.Builder()` |
| Repetir cada X (≥ 15 min) | `PeriodicWorkRequestBuilder` + `enqueueUniquePeriodicWork` |
| Ver el progreso | `setProgress` + `getWorkInfosForUniqueWorkFlow` |
| Inyectar en el worker | `@HiltWorker` + `@AssistedInject` + `HiltWorkerFactory` |
| Algo visible y largo | Servicio + `ServiceCompat.startForeground` + `foregroundServiceType` |

---

## Errores comunes

- **Usar `viewModelScope` para algo que debe terminar** (subir una foto): si el usuario cierra la app, se pierde. Usa WorkManager.
- **Olvidar `FLAG_IMMUTABLE`**: en Android 12+ la app se cae al crear el `PendingIntent`.
- **Mismo `requestCode` para dos alarmas**: la segunda reemplaza a la primera. Usa el `id` del recordatorio.
- **No reprogramar al reiniciar**: las alarmas desaparecen al apagar el teléfono.
- **Periodicidad menor de 15 minutos** en WorkManager: se ignora y corre cada 15.
- **`enqueue` en vez de `enqueueUnique...`** al abrir la app: se acumulan trabajos repetidos.
- **Worker con Hilt que no arranca** (`NoSuchMethodException`): falta `Configuration.Provider` o quitar el inicializador del manifest.
- **No llamar a `startForeground` en 5 segundos**: `ForegroundServiceDidNotStartInTimeException`.
- **Arrancar un servicio en primer plano desde segundo plano**: `ForegroundServiceStartNotAllowedException`. Usa WorkManager o arráncalo mientras la app está visible.
- **Olvidar `foregroundServiceType`** en Android 14+: `MissingForegroundServiceTypeException`.
- **Pedir `USE_EXACT_ALARM` en una app que no es de despertador**: Google Play la rechaza.

---

## Ejercicios

1. **Alarma diaria.** Programa un aviso todos los días a las 8:00 ("¿Qué cocinamos hoy?"). Pista: al sonar, programa la del día siguiente (las alarmas repetidas exactas no existen).
2. **Respaldo con Wi-Fi.** Crea un `RespaldoWorker` que copie la base de datos de Room a `filesDir/respaldo/` solo cuando haya Wi-Fi y esté cargando. Muestra su estado en ajustes.
3. **Cadena.** Encadena tres workers: `PrepararWorker` → `ComprimirWorker` → `AvisarWorker`, pasando el nombre del archivo con `outputData`.
4. **Cronómetro con pausa.** Añade a `CronometroService` una acción "Pausar/Reanudar" en la notificación.
5. **Probar Doze.** Programa una alarma con `set()` y otra con `setExactAndAllowWhileIdle()`, fuerza el reposo con adb y anota cuál llega a tiempo.

---

## Fuentes

- [Elegir la API de segundo plano adecuada](https://developer.android.com/develop/background-work/background-tasks)
- [Programar alarmas](https://developer.android.com/develop/background-work/services/alarms/schedule)
- [Permiso de alarmas exactas](https://developer.android.com/about/versions/14/changes/schedule-exact-alarms)
- [WorkManager: guía](https://developer.android.com/develop/background-work/background-tasks/persistent)
- [Definir peticiones de trabajo](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work)
- [Observar el progreso](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/observe)
- [Hilt y WorkManager](https://developer.android.com/training/dependency-injection/hilt-jetpack#workmanager)
- [Notas de versión de WorkManager](https://developer.android.com/jetpack/androidx/releases/work)
- [Servicios en primer plano](https://developer.android.com/develop/background-work/services/fgs)
- [Tipos de servicio en primer plano](https://developer.android.com/develop/background-work/services/fgs/service-types)
- [Restricciones para iniciar servicios](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
