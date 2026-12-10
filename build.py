#!/usr/bin/env python3
"""
Genera la web a partir de los apuntes en Markdown.

    docs/*.md   ->  temas/*.html  (una página por tema)
    temas.json  ->  el menú lateral y la portada (index.html)

Uso:
    pip3 install markdown pygments
    python3 build.py

Después abre index.html con doble clic.
"""
import html
import json
import re
import unicodedata
from pathlib import Path

import markdown
import mapas
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

RAIZ = Path(__file__).resolve().parent
DOCS = RAIZ / "docs"
SALIDA = RAIZ / "temas"
TITULO_SITIO = "Documentación Android"

ICONOS = {
    "layers": '<path d="M12 2 2 7l10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15 15 0 0 1 0 20a15 15 0 0 1 0-20z"/>',
    "plug": '<path d="M9 2v6M15 2v6"/><path d="M6 8h12v4a6 6 0 0 1-12 0V8z"/><path d="M12 18v4"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    "palette": '<circle cx="13.5" cy="6.5" r="1"/><circle cx="17.5" cy="10.5" r="1"/><circle cx="8.5" cy="7.5" r="1"/><circle cx="6.5" cy="12.5" r="1"/><path d="M12 2a10 10 0 0 0 0 20c1 0 1.6-.8 1.6-1.7 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.9.7-1.7 1.7-1.7H16a6 6 0 0 0 6-6C22 6 17.5 2 12 2z"/>',
    "devices": '<rect x="2" y="4" width="14" height="11" rx="2"/><rect x="17" y="8" width="5" height="12" rx="1"/><path d="M6 19h6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "code": '<path d="m8 6-6 6 6 6"/><path d="m16 6 6 6-6 6"/>',
    "phone": '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    "home": '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "menu": '<path d="M3 6h18M3 12h18M3 18h18"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    "chevron": '<path d="m9 6 6 6-6 6"/>',
    "camera": '<path d="M4 7h3l2-3h6l2 3h3a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="4"/>',
    "map": '<path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "rocket": '<path d="M12 3c3 2 5 5.5 5 9.5L15 16H9l-2-3.5C7 8.5 9 5 12 3z"/><circle cx="12" cy="10" r="1.6"/><path d="M9 16l-2 4 3-1.5M15 16l2 4-3-1.5"/>',
    "tv": '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "watch": '<rect x="7" y="7" width="10" height="10" rx="3"/><path d="M9 7l1-4h4l1 4M9 17l1 4h4l1-4"/>',
    "sparkle": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    "car": '<path d="M5 16l1.5-5.5A2 2 0 0 1 8.4 9h7.2a2 2 0 0 1 1.9 1.5L19 16"/><rect x="3" y="16" width="18" height="4" rx="1.5"/><circle cx="7.5" cy="18" r=".6"/><circle cx="16.5" cy="18" r=".6"/>',
    "route": '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h8a3.5 3.5 0 0 0 0-7H8a3.5 3.5 0 0 1 0-7h8"/>',
}
ANDROID = ('<svg class="logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M17.6 9.48l1.84-3.18a.5.5 0 0 0-.87-.5'
           'l-1.86 3.22A11.4 11.4 0 0 0 12 8c-1.7 0-3.3.37-4.71 1.02L5.43 5.8a.5.5 0 0 0-.87.5L6.4 9.48A10.8 10.8 0 0 0 1 18h22'
           'a10.8 10.8 0 0 0-5.4-8.52zM7 15.25a1.25 1.25 0 1 1 0-2.5 1.25 1.25 0 0 1 0 2.5zm10 0a1.25 1.25 0 1 1 0-2.5 1.25 1.25 0 0 1 0 2.5z"/></svg>')

# El catálogo de versiones (toml) se colorea como TOML; el resto por su nombre.
ALIAS = {"kts": "kotlin", "gradle": "kotlin", "sh": "bash", "shell": "bash"}
FORMATTER = HtmlFormatter(nowrap=True)


def icono(nombre, clase=""):
    c = f' class="{clase}"' if clase else ""
    return f'<svg{c} viewBox="0 0 24 24" aria-hidden="true">{ICONOS[nombre]}</svg>'


def slug(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9\s-]", "", texto).strip()
    return re.sub(r"[\s-]+", "-", texto) or "seccion"


def bloque_codigo(lenguaje, codigo):
    nombre = ALIAS.get(lenguaje, lenguaje)
    try:
        cuerpo = highlight(codigo, get_lexer_by_name(nombre), FORMATTER) if nombre else html.escape(codigo)
    except ClassNotFound:
        cuerpo = html.escape(codigo)
    etiqueta = html.escape(lenguaje or "texto")
    return (f'<div class="code"><div class="code-head"><span>{etiqueta}</span>'
            f'<button class="copy" type="button" aria-label="Copiar código">Copiar</button></div>'
            f'<pre><code>{cuerpo.rstrip()}</code></pre></div>')


def convertir(md_texto, enlaces):
    """Markdown -> HTML con código coloreado, ids en los títulos y enlaces .md -> .html."""
    bloques = []

    def guardar(m):
        bloques.append(bloque_codigo(m.group(1).strip().lower(), m.group(2)))
        return f"\n\n@@CODIGO{len(bloques) - 1}@@\n\n"

    md_texto = re.sub(r"^```([^\n]*)\n(.*?)^```[ \t]*$", guardar, md_texto, flags=re.S | re.M)
    cuerpo = markdown.markdown(md_texto, extensions=["tables", "sane_lists"])

    for i, b in enumerate(bloques):
        cuerpo = cuerpo.replace(f"<p>@@CODIGO{i}@@</p>", b).replace(f"@@CODIGO{i}@@", b)

    # Ids en h2/h3 y el índice de la página.
    indice, usados = [], {}

    def titulo(m):
        nivel, contenido = m.group(1), m.group(2)
        texto = html.unescape(re.sub(r"<[^>]+>", "", contenido))
        ident = slug(texto)
        usados[ident] = usados.get(ident, 0) + 1
        if usados[ident] > 1:
            ident = f"{ident}-{usados[ident]}"
        indice.append((int(nivel), ident, texto))
        return f'<h{nivel} id="{ident}">{contenido}<a class="anchor" href="#{ident}" aria-label="Enlace a esta sección">#</a></h{nivel}>'

    cuerpo = re.sub(r"<h([23])>(.*?)</h\1>", titulo, cuerpo)

    # Enlaces entre temas: 05-room.md -> 05-room.html ; externos en otra pestaña.
    def enlace(m):
        href = m.group(1)
        md = re.match(r"^(?:\./)?([\w-]+)\.md(#.*)?$", href)
        if md:
            destino = md.group(1)
            if destino in enlaces:
                return f'href="{destino}.html{md.group(2) or ""}"'
        if href.startswith("http"):
            return f'href="{href}" target="_blank" rel="noopener"'
        return m.group(0)

    cuerpo = re.sub(r'href="([^"]+)"', enlace, cuerpo)
    # Imágenes solas en un párrafo -> figura con pie de foto (el texto alternativo).
    def figura(m):
        alt = re.search(r'alt="([^"]*)"', m.group(1))
        src = re.search(r'src="([^"]*)"', m.group(1))
        pie = alt.group(1) if alt else ""
        return (f'<figure class="diagrama"><img src="{src.group(1)}" alt="{pie}" loading="lazy">'
                f'<figcaption>{pie}</figcaption></figure>')

    cuerpo = re.sub(r"<p>\s*(<img [^>]+>)\s*</p>", figura, cuerpo)
    cuerpo = cuerpo.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return cuerpo, indice


def visor_mapa(svg, datos, descarga, ayuda="Arrastra para moverte · Ctrl + rueda o los botones para el zoom · toca un recuadro con … para leer más"):
    datos_json = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    return (f'<div class="mm"><div class="mm-barra">'
            f'<button type="button" data-mm="menos" aria-label="Alejar">−</button>'
            f'<button type="button" data-mm="mas" aria-label="Acercar">+</button>'
            f'<button type="button" data-mm="ajustar">Ver todo</button>'
            f'<button type="button" data-mm="completa">⛶ Pantalla completa</button>'
            f'<a href="{descarga}" download>⬇ Imagen</a></div>'
            f'<div class="mm-lienzo">{svg}</div><p class="mm-ayuda">{ayuda}</p>'
            f'<script type="application/json" class="mm-datos">{datos_json}</script></div>')


def svg_suelto(svg):
    """El SVG como archivo independiente (para descargar o ver en otra pestaña)."""
    estilo = "<style>@import url('https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&amp;display=swap');</style>"
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + re.sub(r"(<svg[^>]*>)", r"\1" + estilo, svg, count=1)


def menu(grupos, activo, prefijo):
    partes = [f'<a class="nav-home{" active" if activo == "" else ""}" href="{prefijo}index.html">{icono("home")}<span>Inicio</span></a>',
              f'<a class="nav-home nav-mapas{" active" if activo == "mapas" else ""}" href="{prefijo}mapas.html">{icono("sparkle")}<span>Mapas mentales</span></a>']
    for g in grupos:
        abierto = " open" if any(t["archivo"] == activo for t in g["temas"]) else ""
        partes.append(f'<details class="nav-group"{abierto}>')
        partes.append(f'<summary>{icono(g["icono"], "g-icon")}<span>{html.escape(g["grupo"])}</span><small class="count">{len(g["temas"])}</small>{icono("chevron", "chev")}</summary><ul>')
        for t in g["temas"]:
            act = " active" if t["archivo"] == activo else ""
            partes.append(f'<li><a class="nav-link{act}" href="{prefijo}temas/{t["archivo"]}.html">'
                          f'<span class="txt">{html.escape(t["titulo"])}</span></a></li>')
        partes.append("</ul></details>")
    return "\n".join(partes)


def plantilla(titulo, cuerpo, grupos, activo, prefijo, indice_html=""):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Google+Sans:wght@400;500;700&family=Roboto:wght@400;500;700&family=Roboto+Mono:wght@400;500&family=Kalam:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefijo}assets/css/styles.css">
<link rel="icon" href="{prefijo}assets/favicon.svg" type="image/svg+xml">
<script>try{{var t=localStorage.getItem("tema");if(t)document.documentElement.setAttribute("data-theme",t);if(localStorage.getItem("menu")==="oculto"&&innerWidth>880)document.documentElement.classList.add("menu-oculto")}}catch(e){{}}</script>
</head>
<body>
<header class="topbar">
  <button class="icon-btn menu-btn" id="menuBtn" aria-label="Mostrar u ocultar el menú" title="Mostrar u ocultar el menú (M)">{icono("menu")}</button>
  <a class="brand" href="{prefijo}index.html">{ANDROID}<span>{TITULO_SITIO}</span></a>
  <div class="search">
    {icono("search")}
    <input id="buscar" type="search" placeholder="Buscar en la documentación" autocomplete="off" aria-label="Buscar">
    <kbd>/</kbd>
    <div class="results" id="resultados" hidden></div>
  </div>
  <button class="icon-btn" id="temaBtn" aria-label="Cambiar entre claro y oscuro">{icono("sun", "sun")}{icono("moon", "moon")}</button>
</header>
<div class="layout">
  <aside class="sidebar" id="sidebar" aria-label="Temas"><nav>{menu(grupos, activo, prefijo)}</nav></aside>
  <div class="backdrop" id="backdrop"></div>
  <main class="content">{cuerpo}</main>
  <aside class="toc" aria-label="En esta página">{indice_html}</aside>
</div>
<script>window.PREFIJO = "{prefijo}";</script>
<script src="{prefijo}assets/js/busqueda.js"></script>
<script src="{prefijo}assets/js/site.js"></script>
<script src="{prefijo}assets/js/mapas.js"></script>
</body>
</html>
"""


def main():
    grupos = json.loads((RAIZ / "temas.json").read_text(encoding="utf-8"))
    n = 0
    for g in grupos:
        g["temas"] = [t for t in g["temas"] if (DOCS / f'{t["archivo"]}.md').exists()]
        for t in g["temas"]:
            n += 1
            t["n"] = n
    grupos = [g for g in grupos if g["temas"]]
    orden = [t for g in grupos for t in g["temas"]]
    enlaces = {t["archivo"] for t in orden}

    SALIDA.mkdir(exist_ok=True)
    busqueda = []

    for i, t in enumerate(orden):
        md_texto = (DOCS / f'{t["archivo"]}.md').read_text(encoding="utf-8")
        cuerpo, indice = convertir(md_texto, enlaces)

        g_act = next(g for g in grupos if t in g["temas"])
        grupo = (f'Etapa {g_act["etapa"]} · ' if g_act.get("etapa") else "") + g_act["grupo"]
        ant = orden[i - 1] if i > 0 else None
        sig = orden[i + 1] if i + 1 < len(orden) else None
        pager = '<nav class="pager">'
        if ant:
            pager += f'<a class="prev" href="{ant["archivo"]}.html"><small>← Anterior</small><span>{html.escape(ant["titulo"])}</span></a>'
        if sig:
            pager += f'<a class="next" href="{sig["archivo"]}.html"><small>Siguiente →</small><span>{html.escape(sig["titulo"])}</span></a>'
        pager += "</nav>"

        svg_mapa, datos_mapa = mapas.mapa_tema(md_texto, t["archivo"])
        (RAIZ / "assets" / "mapas" / f'{t["archivo"]}.svg').write_text(svg_suelto(svg_mapa), encoding="utf-8")
        seccion_mapa = (f'<section class="mapa-mental"><h2 id="mapa-mental">Mapa mental'
                        f'<a class="anchor" href="#mapa-mental" aria-label="Enlace a esta sección">#</a></h2>'
                        f'<p>Todo el tema en una imagen, paso a paso. Empieza en el centro y sigue las ramas en el sentido del reloj. '
                        f'Toca los recuadros con <strong>…</strong> para leer una explicación corta, y usa <strong>Pantalla completa</strong> para verlo grande.</p>'
                        + visor_mapa(svg_mapa, datos_mapa, f'../assets/mapas/{t["archivo"]}.svg') + "</section>")
        indice.append((2, "mapa-mental", "Mapa mental"))
        articulo = (f'<article class="article"><p class="crumb">{html.escape(grupo)} <span>/</span> {html.escape(t["titulo"])}</p>'
                    f"{cuerpo}{seccion_mapa}{pager}</article>")
        indice_html = ""
        if len(indice) > 1:
            indice_html = '<p class="toc-title">En esta página</p>' + "".join(
                f'<a class="lvl-{nv}" href="#{ident}">{html.escape(tx)}</a>' for nv, ident, tx in indice)

        h1 = re.search(r"^# (.+)$", md_texto, re.M)
        titulo = (h1.group(1) if h1 else t["titulo"]) + " · " + TITULO_SITIO
        (SALIDA / f'{t["archivo"]}.html').write_text(plantilla(titulo, articulo, grupos, t["archivo"], "../", indice_html), encoding="utf-8")

        # Índice de búsqueda por sección.
        seccion = {"t": t["titulo"], "h": "", "id": "", "x": ""}
        for linea in md_texto.splitlines():
            m = re.match(r"^(#{2,3})\s+(.*)", linea)
            if m:
                busqueda.append(seccion)
                texto = re.sub(r"[`*]", "", m.group(2))
                seccion = {"t": t["titulo"], "h": texto, "id": slug(texto), "x": ""}
            elif not linea.startswith("#"):
                seccion["x"] += " " + linea
        busqueda.append(seccion)
        for s in busqueda:
            s.setdefault("f", t["archivo"])

    for s in busqueda:
        limpio = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s["x"])
        s["x"] = re.sub(r"\s+", " ", re.sub(r"[`*#>|]", "", limpio)).strip()[:4000]
    (RAIZ / "assets" / "js" / "busqueda.js").write_text(
        "window.BUSQUEDA = " + json.dumps(busqueda, ensure_ascii=False) + ";\n", encoding="utf-8")

    # Portada: la ruta de aprendizaje
    clase_nivel = {"Básico": "basico", "Intermedio": "intermedio", "Avanzado": "avanzado"}
    tarjetas = ""
    for g in grupos:
        nivel = g.get("nivel", "")
        tarjetas += (f'<section class="home-group etapa" id="etapa-{g.get("etapa", "")}">'
                     f'<div class="etapa-head"><span class="etapa-num">{g.get("etapa", "")}</span><div>'
                     f'<h2>{icono(g["icono"])}{html.escape(g["grupo"])}'
                     + (f'<span class="nivel {clase_nivel.get(nivel, "")}">{html.escape(nivel)}</span>' if nivel else "")
                     + "</h2>"
                     + (f'<p class="etapa-resumen">{html.escape(g["resumen"])}</p>' if g.get("resumen") else "")
                     + '</div></div><div class="cards">')
        for t in g["temas"]:
            tarjetas += (f'<a class="card" href="temas/{t["archivo"]}.html"><span class="card-num">{t["n"]:02d}</span>'
                         f'<span class="card-title">{html.escape(t["titulo"])}</span>'
                         f'<span class="card-desc">{html.escape(t["desc"])}</span>'
                         f'<span class="card-go">Leer {icono("arrow")}</span></a>')
        tarjetas += "</div></section>"
    mapa = "".join(
        f'<a class="paso {clase_nivel.get(g.get("nivel", ""), "")}" href="#etapa-{g.get("etapa", "")}">'
        f'<span class="paso-n">{g.get("etapa", "")}</span><span class="paso-t">{html.escape(g["grupo"])}</span>'
        f'<small>{len(g["temas"])} temas · {html.escape(g.get("nivel", ""))}</small></a>'
        for g in grupos)
    chips = "".join(f'<span class="chip">{c}</span>' for c in
                    ["Kotlin", "Jetpack Compose", "Material 3", "MVVM", "Hilt", "Retrofit", "Room", "DataStore",
                     "Navigation 3", "Permisos", "CameraX", "Media3", "Google Maps", "Sensores", "Bluetooth",
                     "WorkManager", "Glance", "Firebase", "Credential Manager", "Biometría", "NFC", "Android TV", "Wear OS", "Gemini", "WebSockets", "Android Auto"])
    portada = (f'<div class="article home"><section class="hero">{ANDROID}<div><h1>{TITULO_SITIO}</h1>'
               f'<p>Una <strong>ruta de aprendizaje</strong> de Android con Kotlin y Jetpack Compose, ordenada de lo básico a lo avanzado. '
               f'Sigue las etapas en orden: cada tema empieza desde cero y termina con un proyecto.</p>'
               f'<div class="chips">{chips}</div>'
               f'<p style="margin-top:14px"><a class="card-go" href="mapas.html">{icono("sparkle")} Ver todo en mapas mentales {icono("arrow")}</a></p></div></section>'
               f'<section class="ruta"><h2>{icono("route")}La ruta en {len(grupos)} etapas</h2><div class="pasos">{mapa}</div></section>'
               f"{tarjetas}</div>")
    (RAIZ / "index.html").write_text(plantilla(TITULO_SITIO, portada, grupos, "", ""), encoding="utf-8")

    # Página central de mapas mentales
    svg_g, datos_g = mapas.mapa_general(grupos)
    (RAIZ / "assets" / "mapas" / "ruta-completa.svg").write_text(svg_suelto(svg_g), encoding="utf-8")
    tarjetas_m = ""
    for g in grupos:
        tarjetas_m += (f'<h2 id="mapas-etapa-{g.get("etapa", "")}">{icono(g["icono"])} Etapa {g.get("etapa", "")} · {html.escape(g["grupo"])}</h2>'
                       '<div class="mapas-grid">')
        for t in g["temas"]:
            tarjetas_m += (f'<a class="mapa-card" href="temas/{t["archivo"]}.html#mapa-mental">'
                           f'<img src="assets/mapas/{t["archivo"]}.svg" alt="Mapa mental de {html.escape(t["titulo"])}" loading="lazy">'
                           f'<span>{t["n"]:02d} · {html.escape(t["titulo"])}<small>{html.escape(t["desc"])}</small></span></a>')
        tarjetas_m += "</div>"
    pagina_mapas = (f'<article class="article"><h1 id="mapas-mentales">Mapas mentales</h1>'
                    f'<p>Toda la documentación resumida en mapas dibujados a mano. Arriba está el mapa de la ruta completa: '
                    f'toca una etapa para ver de qué trata, o un tema para abrir su mapa. Abajo, el mapa de cada tema.</p>'
                    + visor_mapa(svg_g, datos_g, "assets/mapas/ruta-completa.svg",
                                 "Arrastra para moverte · Ctrl + rueda o los botones para el zoom · toca un tema para abrir su mapa")
                    + tarjetas_m + "</article>")
    (RAIZ / "mapas.html").write_text(plantilla("Mapas mentales · " + TITULO_SITIO, pagina_mapas, grupos, "mapas", ""), encoding="utf-8")
    print(f"Listo: {len(orden)} temas en {SALIDA.name}/ e index.html")


if __name__ == "__main__":
    main()
