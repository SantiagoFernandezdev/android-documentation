# DocumentationAndroid

Apuntes de Android con Kotlin y Jetpack Compose, en una web hecha con HTML, CSS y JavaScript.

## Cómo está hecha

```
index.html              ← la página (barra, menú, contenido, índice)
assets/css/styles.css   ← colores (claro/oscuro), diseño y colores del código
assets/js/topics.js     ← el menú: grupos y temas
assets/js/app.js        ← carga los .md, los convierte a HTML, buscador, índice, copiar código
assets/vendor/          ← marked (Markdown → HTML) y highlight.js (colores del código)
docs/*.md               ← el contenido, un archivo por tema
```

La web lee los archivos `.md` de `docs/` y los muestra. Para cambiar un texto solo editas el `.md`.

## Añadir un tema

1. Crea `docs/13-corrutinas.md` (el primer `#` es el título).
2. Añade una línea en `assets/js/topics.js`, dentro del grupo que quieras:

```js
{ file: "13-corrutinas", title: "Corrutinas", desc: "launch, async, Dispatchers y Flow." }
```

## Verla en tu computador

Abrir `index.html` con doble clic no funciona: el navegador no deja leer los `.md` desde un archivo local. Usa un servidor:

```bash
cd DocumentationAndroid
python3 -m http.server
```

Y abre http://localhost:8000

## Publicarla en GitHub Pages

En el repo: **Settings → Pages → Branch: `main` / `(root)` → Save**. En un par de minutos estará en
https://santiagofernandezdev.github.io/DocumentationAndroid/
