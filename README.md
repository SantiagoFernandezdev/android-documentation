# Documentación Android

Apuntes de Android (Kotlin + Jetpack Compose) publicados como web con [MkDocs Material](https://squidfunk.github.io/mkdocs-material/).

## Verla en tu computador

```bash
pip install -r requirements.txt
mkdocs serve
```

Abre http://127.0.0.1:8000. La página se recarga sola cada vez que guardas un `.md`.

## Añadir una página

1. Crea el archivo en `docs/`, por ejemplo `docs/corrutinas.md`.
2. Añádelo al menú en `mkdocs.yml`, dentro de `nav:`.

## Publicación

Cada `push` a `main` publica la web en GitHub Pages con el workflow de `.github/workflows/deploy.yml`.
