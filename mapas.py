"""
Mapas mentales estilo dibujado a mano (tipo Excalidraw) generados desde cada tema.

    mapa_tema(md_texto, archivo)  -> (svg, datos)   un mapa por tema
    mapa_general(grupos)          -> svg            el mapa de toda la ruta

Cada nodo con explicación lleva data-k; los textos de los modales van en `datos`.
"""
import html
import math
import random
import re
import unicodedata

FUENTE = "Kalam, 'Comic Neue', 'Comic Sans MS', 'Segoe Print', cursive"
TINTA = "#1e1e1e"
PALETA = [  # (trazo, relleno, relleno claro) de la paleta de Excalidraw
    ("#1971c2", "#a5d8ff", "#e7f5ff"),
    ("#2f9e44", "#b2f2bb", "#ebfbee"),
    ("#e8590c", "#ffd8a8", "#fff4e6"),
    ("#9c36b5", "#eebefa", "#f8f0fc"),
    ("#0c8599", "#99e9f2", "#e3fafc"),
    ("#e03131", "#ffc9c9", "#fff5f5"),
    ("#6741d9", "#d0bfff", "#f3f0ff"),
    ("#f08c00", "#ffec99", "#fff9db"),
]
EXCLUIR = {"resumen en una tabla", "ejercicios", "fuentes", "errores comunes"}


def _slug(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9\s-]", "", texto).strip()
    return re.sub(r"[\s-]+", "-", texto) or "seccion"


def _limpiar(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[`*_]", "", s).strip()


def _inline(s):
    """Markdown en línea -> HTML sencillo para el modal."""
    s = html.escape(s, quote=False)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s


def _explicacion(lineas, max_chars=700):
    """Primeros párrafos/listas y el primer bloque de código, en HTML corto."""
    partes, codigo, chars = [], None, 0
    en_codigo, buf_codigo, lenguaje = False, [], ""
    parrafo, lista = [], []

    def cerrar():
        nonlocal parrafo, lista, chars
        if parrafo:
            txt = " ".join(parrafo)
            if chars < max_chars:
                partes.append(f"<p>{_inline(txt)}</p>")
                chars += len(txt)
            parrafo = []
        if lista:
            if chars < max_chars:
                partes.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in lista[:7]) + "</ul>")
                chars += sum(len(x) for x in lista[:7])
            lista = []

    for l in lineas:
        if l.startswith("```"):
            if en_codigo:
                if codigo is None:
                    codigo = (lenguaje, buf_codigo[:14], len(buf_codigo) > 14)
                en_codigo, buf_codigo = False, []
            else:
                cerrar()
                en_codigo, lenguaje = True, l[3:].strip()
            continue
        if en_codigo:
            buf_codigo.append(l)
            continue
        s = l.strip()
        if not s or s.startswith("|") or s.startswith("!["):
            cerrar()
            continue
        s = s.lstrip("> ").strip()
        m = re.match(r"^(?:[-*]|\d+\.)\s+(.*)", s)
        if m:
            if parrafo:
                cerrar()
            lista.append(m.group(1))
        elif lista and l.startswith("  "):
            lista[-1] += " " + s
        else:
            if lista:
                cerrar()
            parrafo.append(s)
    cerrar()
    h = "".join(partes)
    if codigo:
        lang, cod, cortado = codigo
        cuerpo = html.escape("\n".join(cod) + ("\n// …" if cortado else ""))
        h += f'<pre class="mm-code"><code>{cuerpo}</code></pre>'
    return h


def _corto(texto, max_c=46):
    t = _limpiar(texto)
    for sep in (": ", " — ", " → ", ". "):
        if sep in t[:max_c + 10] and t.index(sep) >= 6:
            t = t[:t.index(sep)]
            break
    return t if len(t) <= max_c else t[:max_c - 1].rsplit(" ", 1)[0] + "…"


def _puntos(lineas, maximo=5):
    """Hojas sacadas de las viñetas o de la tabla cuando la sección no tiene subtítulos."""
    vinetas, filas, en_codigo = [], [], False
    for l in lineas:
        if l.startswith("```"):
            en_codigo = not en_codigo
            continue
        if en_codigo:
            continue
        m = re.match(r"^(?:[-*]|\d+\.)\s+(.*)", l)
        if m and len(_limpiar(m.group(1))) > 3:
            vinetas.append(m.group(1))
        elif l.startswith("|") and not re.match(r"^\|[\s:|-]+\|?\s*$", l):
            celdas = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(celdas) >= 2:
                filas.append(celdas)
    if vinetas:
        return [{"t": _corto(v), "cuerpo": f"<p>{_inline(v)}</p>"} for v in vinetas[:maximo]]
    if len(filas) > 1:
        cab = filas[0]
        out = []
        for f in filas[1:maximo + 1]:
            det = "".join(f"<p><strong>{_inline(cab[i])}:</strong> {_inline(f[i])}</p>" for i in range(1, min(len(cab), len(f))))
            out.append({"t": _corto(f[0]), "cuerpo": det})
        return out
    return []


def estructura(md_texto):
    """Título, intro, ramas (h2) con hojas (h3) y errores comunes."""
    lineas = md_texto.splitlines()
    titulo, secciones, actual, nivel_actual = "", [], None, 0
    intro = []
    errores = []
    en_codigo = False
    for l in lineas:
        if l.startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo:
            m1 = re.match(r"^# (.+)", l)
            m = re.match(r"^(#{2,3})\s+(.*)", l)
            if m1 and not titulo:
                titulo = _limpiar(m1.group(1))
                continue
            if m:
                nivel = len(m.group(1))
                texto = _limpiar(m.group(2))
                nodo = {"t": texto, "id": _slug(texto), "lineas": [], "hijos": []}
                if nivel == 2:
                    secciones.append(nodo)
                    actual = nodo
                elif actual is not None:
                    actual["hijos"].append(nodo)
                    nodo["padre"] = actual
                nivel_actual = nivel
                cur = nodo
                continue
        if not secciones:
            intro.append(l)
        else:
            cur["lineas"].append(l)

    # Ids repetidos: igual que build.py (sufijo -2, -3…)
    usados = {}
    for s in secciones:
        for n in [s] + s["hijos"]:
            usados[n["id"]] = usados.get(n["id"], 0) + 1
            if usados[n["id"]] > 1:
                n["id"] = f'{n["id"]}-{usados[n["id"]]}'

    # Errores comunes: filas de la tabla
    for s in secciones:
        if s["t"].lower().startswith("errores comunes"):
            for l in s["lineas"]:
                if l.startswith("|") and not re.match(r"^\|[\s:-]+\|", l):
                    celdas = [c.strip() for c in l.strip().strip("|").split("|")]
                    if len(celdas) >= 2 and celdas[0].lower() not in ("problema", "error", "síntoma", "sintoma", "qué pasa"):
                        errores.append((celdas[0], celdas[1]))
            errores_id = s["id"]
            break
    else:
        errores_id = None

    ramas = [s for s in secciones if s["t"].lower() not in EXCLUIR and not s["t"].lower().startswith("errores comunes")]
    return titulo, intro, ramas, errores, errores_id


# ---------------------------------------------------------------- dibujo a mano
class Lapiz:
    def __init__(self, semilla):
        self.r = random.Random(semilla)

    def j(self, a=1.6):
        return self.r.uniform(-a, a)

    def rect(self, x, y, w, h, trazo, relleno, ancho=2.0, radio=14):
        """Rectángulo redondeado con dos pasadas temblorosas, como Excalidraw."""
        out = []
        r = min(radio, h / 2, w / 2)
        for pasada in range(2):
            a = 1.2 if pasada == 0 else 1.8
            p = (f"M{x + r + self.j(a):.1f},{y + self.j(a):.1f} "
                 f"L{x + w - r + self.j(a):.1f},{y + self.j(a):.1f} "
                 f"Q{x + w + self.j(a):.1f},{y + self.j(a):.1f} {x + w + self.j(a):.1f},{y + r + self.j(a):.1f} "
                 f"L{x + w + self.j(a):.1f},{y + h - r + self.j(a):.1f} "
                 f"Q{x + w + self.j(a):.1f},{y + h + self.j(a):.1f} {x + w - r + self.j(a):.1f},{y + h + self.j(a):.1f} "
                 f"L{x + r + self.j(a):.1f},{y + h + self.j(a):.1f} "
                 f"Q{x + self.j(a):.1f},{y + h + self.j(a):.1f} {x + self.j(a):.1f},{y + h - r + self.j(a):.1f} "
                 f"L{x + self.j(a):.1f},{y + r + self.j(a):.1f} "
                 f"Q{x + self.j(a):.1f},{y + self.j(a):.1f} {x + r + self.j(a):.1f},{y + self.j(a):.1f}")
            if pasada == 0:
                out.append(f'<path d="{p} Z" fill="{relleno}" stroke="{trazo}" stroke-width="{ancho}" stroke-linejoin="round"/>')
            else:
                out.append(f'<path d="{p}" fill="none" stroke="{trazo}" stroke-width="{ancho * .55:.2f}" stroke-linecap="round" opacity=".7"/>')
        return "".join(out)

    def elipse(self, cx, cy, rx, ry, trazo, relleno, ancho=2.5):
        out = []
        for pasada in range(2):
            pts = []
            n = 28
            fase = self.r.uniform(0, 0.4)
            for i in range(n + 2):
                a = 2 * math.pi * i / n + fase
                k = 1 + self.j(0.018)
                pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
            d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            if pasada == 0:
                out.append(f'<path d="{d} Z" fill="{relleno}" stroke="{trazo}" stroke-width="{ancho}" stroke-linejoin="round"/>')
            else:
                out.append(f'<path d="{d}" fill="none" stroke="{trazo}" stroke-width="{ancho * .5:.2f}" opacity=".6"/>')
        return "".join(out)

    def hachura(self, x, y, w, h, color, clip_id, paso=11):
        """Rayado diagonal dentro de un recorte (relleno 'hachure' de Excalidraw)."""
        lineas = []
        i = -h
        while i < w:
            x1, y1 = x + i, y + h
            x2, y2 = x + i + h, y
            lineas.append(f"M{x1 + self.j(1):.1f},{y1 + self.j(1):.1f} L{x2 + self.j(1):.1f},{y2 + self.j(1):.1f}")
            i += paso
        return (f'<g clip-path="url(#{clip_id})"><path d="{" ".join(lineas)}" stroke="{color}" '
                f'stroke-width="1.6" opacity=".55" fill="none" stroke-linecap="round"/></g>')

    def curva(self, x1, y1, x2, y2, trazo, ancho=2.2, flecha=False):
        dx = (x2 - x1) * 0.5
        c1 = (x1 + dx + self.j(6), y1 + self.j(4))
        c2 = (x2 - dx + self.j(6), y2 + self.j(4))
        d = f"M{x1:.1f},{y1:.1f} C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {x2:.1f},{y2:.1f}"
        d2 = f"M{x1 + self.j(1.5):.1f},{y1 + self.j(1.5):.1f} C{c1[0] + self.j(3):.1f},{c1[1] + self.j(3):.1f} {c2[0] + self.j(3):.1f},{c2[1] + self.j(3):.1f} {x2 + self.j(1.5):.1f},{y2 + self.j(1.5):.1f}"
        s = (f'<path d="{d}" fill="none" stroke="{trazo}" stroke-width="{ancho}" stroke-linecap="round"/>'
             f'<path d="{d2}" fill="none" stroke="{trazo}" stroke-width="{ancho * .45:.2f}" stroke-linecap="round" opacity=".6"/>')
        if flecha:
            ang = math.atan2(y2 - c2[1], x2 - c2[0])
            for da in (2.6, -2.6):
                s += (f'<path d="M{x2:.1f},{y2:.1f} L{x2 + 12 * math.cos(ang + da):.1f},{y2 + 12 * math.sin(ang + da):.1f}" '
                      f'stroke="{trazo}" stroke-width="{ancho}" stroke-linecap="round"/>')
        return s


def _partir(texto, max_c):
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        if len(actual) + len(p) + 1 > max_c and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = (actual + " " + p).strip()
    if actual:
        lineas.append(actual)
    return lineas or [""]


def _ancho_texto(lineas, size):
    return max(len(l) for l in lineas) * size * 0.5


def _texto(x, y, lineas, size, peso=400, color=TINTA, anchor="middle", alto=None):
    alto = alto or size * 1.25
    y0 = y - (len(lineas) - 1) * alto / 2 + size * 0.35
    t = "".join(f'<tspan x="{x:.1f}" y="{y0 + i * alto:.1f}">{html.escape(l)}</tspan>' for i, l in enumerate(lineas))
    return f'<text font-family="{FUENTE}" font-size="{size}" font-weight="{peso}" fill="{color}" text-anchor="{anchor}">{t}</text>'


def _globo(lapiz, x, y, color):
    """Pequeño bocadillo: indica que al tocar se abre una explicación."""
    return (f'<g class="mm-globo">{lapiz.elipse(x, y, 11, 9, color, "#ffffff", 1.6)}'
            f'<path d="M{x - 4},{y + 7} l-3,6 l7,-4" fill="#fff" stroke="{color}" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<text x="{x}" y="{y + 4}" font-family="{FUENTE}" font-size="13" font-weight="700" fill="{color}" text-anchor="middle">…</text></g>')


# ---------------------------------------------------------------- mapa de un tema
def mapa_tema(md_texto, archivo):
    titulo, intro, ramas, errores, errores_id = estructura(md_texto)
    lapiz = Lapiz(archivo)
    datos = []

    def nuevo_dato(t, cuerpo, ident):
        datos.append({"t": t, "h": cuerpo, "id": ident})
        return len(datos) - 1

    # Nodos (sin posición todavía)
    nodos = []
    for i, r in enumerate(ramas):
        hojas = r["hijos"][:14]
        if not hojas:
            hojas = [{"t": p["t"], "id": r["id"], "lineas": [], "causa_html": p["cuerpo"]} for p in _puntos(r["lineas"])]
        nodos.append({"t": r["t"], "id": r["id"], "lineas": r["lineas"], "hojas": hojas, "color": PALETA[i % len(PALETA)]})
    if errores:
        hojas = [{"t": p, "id": errores_id, "lineas": [], "causa": c} for p, c in errores[:8]]
        nodos.append({"t": "⚠ Errores comunes", "id": errores_id, "lineas": [], "hojas": hojas,
                      "color": ("#c92a2a", "#ffc9c9", "#fff5f5"), "errores": True})

    # Medidas
    T_RAMA, T_HOJA = 19, 15.5
    for n in nodos:
        n["tl"] = _partir(n["t"], 24)
        n["w"] = max(170, _ancho_texto(n["tl"], T_RAMA) + 46)
        n["h"] = len(n["tl"]) * T_RAMA * 1.25 + 30
        for hj in n["hojas"]:
            hj["tl"] = _partir(hj["t"], 30)
            hj["w"] = max(130, _ancho_texto(hj["tl"], T_HOJA) + 40)
            hj["h"] = len(hj["tl"]) * T_HOJA * 1.25 + 22
        alto_hojas = sum(hj["h"] for hj in n["hojas"]) + 14 * max(0, len(n["hojas"]) - 1)
        n["bloque"] = max(n["h"], alto_hojas)
        n["ancho_hojas"] = max([hj["w"] for hj in n["hojas"]], default=0)

    # Repartir a izquierda y derecha equilibrando la altura (orden de lectura: derecha arriba→abajo, luego izquierda abajo→arriba)
    total = sum(n["bloque"] + 46 for n in nodos)
    derecha, izquierda, acum = [], [], 0
    for n in nodos:
        (derecha if acum + (n["bloque"] + 46) / 2 <= total / 2 or not derecha else izquierda).append(n)
        acum += n["bloque"] + 46
    izquierda.reverse()

    # Raíz
    tl_raiz = _partir(titulo, 22)
    T_RAIZ = 27
    raiz_w = max(260, _ancho_texto(tl_raiz, T_RAIZ) + 70)
    raiz_h = len(tl_raiz) * T_RAIZ * 1.25 + 46

    G_RAMA, G_HOJA = 110, 70  # separación raíz→rama y rama→hojas
    def lado_ancho(lista):
        return max([n["w"] + G_HOJA + n["ancho_hojas"] for n in lista], default=0)
    ancho_d, ancho_i = lado_ancho(derecha), lado_ancho(izquierda)
    alto_d = sum(n["bloque"] for n in derecha) + 46 * max(0, len(derecha) - 1)
    alto_i = sum(n["bloque"] for n in izquierda) + 46 * max(0, len(izquierda) - 1)
    alto = max(alto_d, alto_i, raiz_h) + 140
    margen = 50
    W = margen * 2 + ancho_i + G_RAMA * 2 + raiz_w + ancho_d
    H = alto + 40
    cx = margen + ancho_i + G_RAMA + raiz_w / 2
    cy = H / 2 + 20

    capas_lineas, capas_nodos = [], []

    def colocar(lista, lado):
        alto_lado = sum(n["bloque"] for n in lista) + 46 * max(0, len(lista) - 1)
        y = cy - alto_lado / 2
        for n in lista:
            yc = y + n["bloque"] / 2
            if lado == 1:
                nx = cx + raiz_w / 2 + G_RAMA
                ancla_raiz = (cx + raiz_w / 2 - 6, cy)
                ancla_n = (nx, yc)
                hx = nx + n["w"] + G_HOJA
            else:
                nx = cx - raiz_w / 2 - G_RAMA - n["w"]
                ancla_raiz = (cx - raiz_w / 2 + 6, cy)
                ancla_n = (nx + n["w"], yc)
                hx = nx - G_HOJA
            trazo, relleno, claro = n["color"]
            capas_lineas.append(lapiz.curva(*ancla_raiz, *ancla_n, trazo, 3.0))
            # Rama
            k = nuevo_dato(n["t"], _explicacion(n["lineas"]) or "<p>Abre la sección para verla completa.</p>", n["id"])
            g = f'<g class="mm-nodo" data-k="{k}" tabindex="0" role="button" aria-label="{html.escape(n["t"])}">'
            g += lapiz.rect(nx, yc - n["h"] / 2, n["w"], n["h"], trazo, relleno, 2.4, 16)
            g += _texto(nx + n["w"] / 2, yc, n["tl"], T_RAMA, 700)
            g += _globo(lapiz, nx + n["w"] - 4, yc - n["h"] / 2 - 2, trazo) + "</g>"
            capas_nodos.append(g)
            # Hojas
            alto_h = sum(hj["h"] for hj in n["hojas"]) + 14 * max(0, len(n["hojas"]) - 1)
            yh = yc - alto_h / 2
            for hj in n["hojas"]:
                yhc = yh + hj["h"] / 2
                if lado == 1:
                    bx = hx
                    a1, a2 = (nx + n["w"], yc), (bx, yhc)
                else:
                    bx = hx - hj["w"]
                    a1, a2 = (nx, yc), (bx + hj["w"], yhc)
                capas_lineas.append(lapiz.curva(*a1, *a2, trazo, 1.7))
                if "causa" in hj:
                    cuerpo = f"<p><strong>Causa:</strong> {_inline(hj['causa'])}</p>"
                elif "causa_html" in hj:
                    cuerpo = hj["causa_html"]
                else:
                    cuerpo = _explicacion(hj["lineas"])
                if cuerpo:
                    kk = nuevo_dato(hj["t"], cuerpo, hj["id"])
                    g = f'<g class="mm-nodo" data-k="{kk}" tabindex="0" role="button" aria-label="{html.escape(hj["t"])}">'
                    cierre = _globo(lapiz, bx + hj["w"] - 2, yhc - hj["h"] / 2, trazo) + "</g>"
                else:
                    g, cierre = "<g>", "</g>"
                g += lapiz.rect(bx, yhc - hj["h"] / 2, hj["w"], hj["h"], trazo, claro, 1.6, 10)
                g += _texto(bx + hj["w"] / 2, yhc, hj["tl"], T_HOJA, 400)
                capas_nodos.append(g + cierre)
                yh += hj["h"] + 14
            y += n["bloque"] + 46

    colocar(derecha, 1)
    colocar(izquierda, -1)

    # Raíz con rayado
    kr = nuevo_dato(titulo, _explicacion(intro) or "", "")
    rx0, ry0 = cx - raiz_w / 2, cy - raiz_h / 2
    clip = f"mmclip-{archivo}"
    raiz = (f'<defs><clipPath id="{clip}"><rect x="{rx0}" y="{ry0}" width="{raiz_w}" height="{raiz_h}" rx="22"/></clipPath></defs>'
            f'<g class="mm-nodo mm-raiz" data-k="{kr}" tabindex="0" role="button" aria-label="{html.escape(titulo)}">'
            + lapiz.rect(rx0, ry0, raiz_w, raiz_h, "#1e1e1e", "#d3f9d8", 3.2, 22)
            + lapiz.hachura(rx0, ry0, raiz_w, raiz_h, "#2f9e44", clip)
            + _texto(cx, cy, tl_raiz, T_RAIZ, 700)
            + _globo(lapiz, rx0 + raiz_w - 6, ry0 - 2, "#1e1e1e") + "</g>")

    nota = (f'<text x="{margen}" y="{H - 18}" font-family="{FUENTE}" font-size="15" fill="#868e96">'
            f'Toca cualquier recuadro con … para ver la explicación · se lee en el sentido del reloj, empezando arriba a la derecha</text>')
    svg = (f'<svg class="mm-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" '
           f'role="img" aria-label="Mapa mental: {html.escape(titulo)}">'
           f'<rect x="-20000" y="-20000" width="60000" height="60000" fill="#fffdf8"/>'
           + "".join(capas_lineas) + "".join(capas_nodos) + raiz + nota + "</svg>")
    return svg, datos


# ---------------------------------------------------------------- mapa de toda la ruta
def mapa_general(grupos):
    lapiz = Lapiz("general")
    datos = []
    nodos = []
    for i, g in enumerate(grupos):
        n = {"t": f'{g.get("etapa", "")}. {g["grupo"]}', "color": PALETA[i % len(PALETA)],
             "hojas": [{"t": f'{t["n"]:02d} · {t["titulo"]}', "f": t["archivo"]} for t in g["temas"]],
             "resumen": g.get("resumen", ""), "nivel": g.get("nivel", "")}
        nodos.append(n)
    T_RAMA, T_HOJA = 20, 15.5
    for n in nodos:
        n["tl"] = _partir(n["t"], 22)
        n["w"] = max(180, _ancho_texto(n["tl"], T_RAMA) + 46)
        n["h"] = len(n["tl"]) * T_RAMA * 1.25 + 30
        for hj in n["hojas"]:
            hj["tl"] = _partir(hj["t"], 34)
            hj["w"] = max(150, _ancho_texto(hj["tl"], T_HOJA) + 40)
            hj["h"] = len(hj["tl"]) * T_HOJA * 1.25 + 20
        n["bloque"] = max(n["h"], sum(hj["h"] for hj in n["hojas"]) + 12 * (len(n["hojas"]) - 1))
        n["ancho_hojas"] = max(hj["w"] for hj in n["hojas"])
    mitad = (len(nodos) + 1) // 2
    derecha, izquierda = nodos[:mitad], list(reversed(nodos[mitad:]))
    tl_raiz = ["Android con", "Kotlin y Compose"]
    raiz_w, raiz_h = 300, 120
    G_RAMA, G_HOJA = 120, 70
    lado_ancho = lambda l: max([n["w"] + G_HOJA + n["ancho_hojas"] for n in l], default=0)
    ancho_d, ancho_i = lado_ancho(derecha), lado_ancho(izquierda)
    altura = lambda l: sum(n["bloque"] for n in l) + 50 * (len(l) - 1)
    alto = max(altura(derecha), altura(izquierda)) + 140
    margen = 50
    W = margen * 2 + ancho_i + ancho_d + G_RAMA * 2 + raiz_w
    H = alto + 40
    cx, cy = margen + ancho_i + G_RAMA + raiz_w / 2, H / 2 + 10
    lineas_, nodos_ = [], []

    def colocar(lista, lado):
        y = cy - altura(lista) / 2
        for n in lista:
            yc = y + n["bloque"] / 2
            trazo, relleno, claro = n["color"]
            if lado == 1:
                nx = cx + raiz_w / 2 + G_RAMA
                a_r, a_n, hx = (cx + raiz_w / 2 - 6, cy), (nx, yc), nx + n["w"] + G_HOJA
            else:
                nx = cx - raiz_w / 2 - G_RAMA - n["w"]
                a_r, a_n, hx = (cx - raiz_w / 2 + 6, cy), (nx + n["w"], yc), nx - G_HOJA
            lineas_.append(lapiz.curva(*a_r, *a_n, trazo, 3.0))
            datos.append({"t": n["t"], "h": f'<p><strong>{html.escape(n["nivel"])}</strong> · {html.escape(n["resumen"])}</p>', "id": ""})
            nodos_.append(f'<g class="mm-nodo" data-k="{len(datos) - 1}" tabindex="0" role="button">'
                          + lapiz.rect(nx, yc - n["h"] / 2, n["w"], n["h"], trazo, relleno, 2.4, 16)
                          + _texto(nx + n["w"] / 2, yc, n["tl"], T_RAMA, 700)
                          + _globo(lapiz, nx + n["w"] - 4, yc - n["h"] / 2 - 2, trazo) + "</g>")
            yh = yc - (sum(h["h"] for h in n["hojas"]) + 12 * (len(n["hojas"]) - 1)) / 2
            for hj in n["hojas"]:
                yhc = yh + hj["h"] / 2
                bx = hx if lado == 1 else hx - hj["w"]
                a1 = (nx + n["w"], yc) if lado == 1 else (nx, yc)
                a2 = (bx, yhc) if lado == 1 else (bx + hj["w"], yhc)
                lineas_.append(lapiz.curva(*a1, *a2, trazo, 1.7))
                nodos_.append(f'<a href="temas/{hj["f"]}.html#mapa-mental" class="mm-enlace">'
                              + lapiz.rect(bx, yhc - hj["h"] / 2, hj["w"], hj["h"], trazo, claro, 1.6, 10)
                              + _texto(bx + hj["w"] / 2, yhc, hj["tl"], T_HOJA) + "</a>")
                yh += hj["h"] + 12
            y += n["bloque"] + 50

    colocar(derecha, 1)
    colocar(izquierda, -1)
    rx0, ry0 = cx - raiz_w / 2, cy - raiz_h / 2
    raiz = (f'<defs><clipPath id="mmclip-general"><rect x="{rx0}" y="{ry0}" width="{raiz_w}" height="{raiz_h}" rx="22"/></clipPath></defs>'
            + lapiz.rect(rx0, ry0, raiz_w, raiz_h, "#1e1e1e", "#d3f9d8", 3.2, 22)
            + lapiz.hachura(rx0, ry0, raiz_w, raiz_h, "#2f9e44", "mmclip-general")
            + _texto(cx, cy, tl_raiz, 28, 700))
    nota = (f'<text x="{margen}" y="{H - 18}" font-family="{FUENTE}" font-size="15" fill="#868e96">'
            f'Toca una etapa para ver de qué trata · toca un tema para abrir su mapa mental</text>')
    svg = (f'<svg class="mm-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" '
           f'role="img" aria-label="Mapa mental de toda la ruta de aprendizaje"><rect x="-20000" y="-20000" width="60000" height="60000" fill="#fffdf8"/>'
           + "".join(lineas_) + "".join(nodos_) + raiz + nota + "</svg>")
    return svg, datos
