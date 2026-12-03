# DocumentationAndroid

Mis apuntes de Android con Kotlin y Jetpack Compose, organizados como una **ruta de aprendizaje en 16 etapas** (de básico a avanzado): Kotlin, interfaz, MVVM, datos, pantallas adaptables, permisos y sensores, multimedia (CameraX, video y audio, escáner de QR, códigos de barras y documentos colombianos), mapas y Bluetooth, lo que pasa fuera de la app (notificaciones push con Firebase, alarmas, WorkManager y widgets con Glance), Intents, deep links y NFC, inicio de sesión, biometría y Firebase, pruebas y publicación en Google Play, dos temarios completos (Android TV y Wear OS), IA con Gemini y ML Kit, WebSockets, música en segundo plano con Media3 y Android Auto. Ejemplos sencillos basados en mis apps (DogApp y TatisNelaExcercise).

## Cómo verla

- **En tu ordenador:** doble clic en `index.html`. No hace falta servidor ni internet.
- **En internet (GitHub Pages):** en el repositorio, *Settings → Pages → Deploy from a branch*, rama `main`, carpeta `/ (root)`. La web queda en `https://santiagofernandezdev.github.io/DocumentationAndroid/`.

## Cómo está organizada

| Carpeta o archivo | Qué es |
|---|---|
| `docs/*.md` | Los apuntes originales en Markdown. **Aquí se edita.** |
| `temas.json` | La ruta: etapas (grupo, nivel, resumen), orden, títulos y descripciones. |
| `build.py` | Convierte los `.md` en páginas HTML. |
| `temas/*.html` | Las páginas generadas (no editarlas a mano). |
| `index.html` | Portada generada. |
| `assets/css/styles.css` | Diseño verde y blanco, modo oscuro. |
| `assets/js/site.js` | Buscador, botón Copiar, menú del móvil, índice. |
| `assets/js/busqueda.js` | Índice del buscador (se genera). |

## Cómo editar o añadir un tema

1. Instala lo necesario una vez: `pip3 install markdown pygments`
2. Edita un archivo de `docs/` o crea uno nuevo, por ejemplo `docs/19-workmanager.md`.
3. Si es nuevo, añádelo en `temas.json` dentro de su grupo:
   ```json
   { "archivo": "19-workmanager", "titulo": "WorkManager", "desc": "Tareas en segundo plano." }
   ```
4. Genera la web: `python3 build.py`
5. Sube los cambios:
   ```bash
   git add -A
   git commit -m "Tema WorkManager"
   git push
   ```

Para enlazar otro tema desde un apunte, escribe el enlace al `.md` (`[Room](05-room.md)`): `build.py` lo cambia a `.html` solo.
