/* Mapas mentales: zoom, arrastre, pantalla completa y explicaciones en ventana */
(function () {
  "use strict";
  var mapas = document.querySelectorAll(".mm");
  if (!mapas.length) return;

  // ---------- Ventana (modal) compartida ----------
  var modal = document.createElement("div");
  modal.className = "mm-modal";
  modal.hidden = true;
  modal.innerHTML =
    '<div class="mm-caja" role="dialog" aria-modal="true" aria-labelledby="mmTitulo">' +
    '<button class="mm-cerrar" type="button" aria-label="Cerrar">×</button>' +
    '<h3 id="mmTitulo"></h3><div class="mm-cuerpo"></div>' +
    '<a class="mm-ir" href="#">Ir a esta parte del tema →</a></div>';
  document.body.appendChild(modal);
  var ultimoFoco = null;
  function cerrarModal() {
    modal.hidden = true;
    document.body.classList.remove("mm-bloqueo");
    if (ultimoFoco) ultimoFoco.focus();
  }
  modal.addEventListener("click", function (e) {
    if (e.target === modal || e.target.closest(".mm-cerrar")) cerrarModal();
  });
  modal.querySelector(".mm-ir").addEventListener("click", function () {
    cerrarModal();
    document.querySelectorAll(".mm.mm-full").forEach(function (m) { salirCompleta(m); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    if (!modal.hidden) { cerrarModal(); return; }
    document.querySelectorAll(".mm.mm-full").forEach(function (m) { salirCompleta(m); });
  });

  function abrirModal(dato, origen) {
    ultimoFoco = origen;
    modal.querySelector("h3").textContent = dato.t;
    modal.querySelector(".mm-cuerpo").innerHTML = dato.h || "<p>Abre el tema para verlo completo.</p>";
    var ir = modal.querySelector(".mm-ir");
    if (dato.id) { ir.hidden = false; ir.href = "#" + dato.id; } else { ir.hidden = true; }
    modal.hidden = false;
    document.body.classList.add("mm-bloqueo");
    modal.querySelector(".mm-cerrar").focus();
  }

  function salirCompleta(m) {
    m.classList.remove("mm-full");
    document.body.classList.remove("mm-bloqueo");
    if (m._ajustar) m._ajustar();
  }

  mapas.forEach(function (m) {
    var lienzo = m.querySelector(".mm-lienzo");
    var svg = lienzo.querySelector("svg");
    var datos = [];
    try { datos = JSON.parse(m.querySelector(".mm-datos").textContent); } catch (e) {}
    var vb0 = svg.viewBox.baseVal;
    var W = vb0.width, H = vb0.height;
    var vb = { x: 0, y: 0, w: W, h: H };

    function aplicar() { svg.setAttribute("viewBox", vb.x + " " + vb.y + " " + vb.w + " " + vb.h); }
    function proporcion() { var r = lienzo.getBoundingClientRect(); return r.width / Math.max(r.height, 1); }
    function ajustar() {
      var p = proporcion();
      if (W / H > p) { vb.w = W; vb.h = W / p; vb.x = 0; vb.y = (H - vb.h) / 2; }
      else { vb.h = H; vb.w = H * p; vb.y = 0; vb.x = (W - vb.w) / 2; }
      aplicar();
    }
    m._ajustar = ajustar;
    svg.removeAttribute("width"); svg.removeAttribute("height");
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");

    function zoom(factor, cx, cy) {   // cx, cy en coordenadas de pantalla
      var r = lienzo.getBoundingClientRect();
      var px = cx === undefined ? 0.5 : (cx - r.left) / r.width;
      var py = cy === undefined ? 0.5 : (cy - r.top) / r.height;
      var nw = Math.min(Math.max(vb.w / factor, W / 40), W * 3);
      var nh = nw * (vb.h / vb.w);
      vb.x += (vb.w - nw) * px; vb.y += (vb.h - nh) * py;
      vb.w = nw; vb.h = nh;
      aplicar();
    }

    m.querySelector("[data-mm=mas]").addEventListener("click", function () { zoom(1.35); });
    m.querySelector("[data-mm=menos]").addEventListener("click", function () { zoom(1 / 1.35); });
    m.querySelector("[data-mm=ajustar]").addEventListener("click", ajustar);
    m.querySelector("[data-mm=completa]").addEventListener("click", function () {
      if (m.classList.contains("mm-full")) { salirCompleta(m); return; }
      m.classList.add("mm-full");
      document.body.classList.add("mm-bloqueo");
      ajustar();
    });

    lienzo.addEventListener("wheel", function (e) {
      if (!(e.ctrlKey || e.metaKey || m.classList.contains("mm-full"))) return;
      e.preventDefault();
      zoom(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX, e.clientY);
    }, { passive: false });

    // Arrastrar con el ratón o el dedo, y pellizcar con dos dedos
    var punteros = {}, movido = 0, distancia0 = 0;
    function lista() { return Object.keys(punteros).map(function (k) { return punteros[k]; }); }
    lienzo.addEventListener("pointerdown", function (e) {
      if (e.pointerType === "touch" && !m.classList.contains("mm-full")) return; // en el móvil, la página sigue haciendo scroll
      punteros[e.pointerId] = { x: e.clientX, y: e.clientY };
      movido = 0;
      if (lista().length === 2) { var p = lista(); distancia0 = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y); }
      lienzo.classList.add("arrastrando");
    });
    window.addEventListener("pointermove", function (e) {
      var p = punteros[e.pointerId];
      if (!p) return;
      var r = lienzo.getBoundingClientRect();
      var dx = e.clientX - p.x, dy = e.clientY - p.y;
      if (lista().length === 1) {
        if (Math.abs(dx) + Math.abs(dy) > 1) {
          vb.x -= dx * vb.w / r.width; vb.y -= dy * vb.h / r.height; aplicar();
        }
      }
      movido += Math.abs(dx) + Math.abs(dy);
      p.x = e.clientX; p.y = e.clientY;
      if (lista().length === 2) {
        var q = lista(), d = Math.hypot(q[0].x - q[1].x, q[0].y - q[1].y);
        if (distancia0) zoom(d / distancia0, (q[0].x + q[1].x) / 2, (q[0].y + q[1].y) / 2);
        distancia0 = d;
      }
    });
    function soltar(e) {
      delete punteros[e.pointerId];
      if (!lista().length) lienzo.classList.remove("arrastrando");
      distancia0 = 0;
    }
    window.addEventListener("pointerup", soltar);
    window.addEventListener("pointercancel", soltar);

    // Abrir la explicación al tocar un nodo (si no fue un arrastre)
    lienzo.addEventListener("click", function (e) {
      if (movido > 8) { e.preventDefault(); movido = 0; return; }
      var nodo = e.target.closest(".mm-nodo");
      if (!nodo) return;
      var d = datos[+nodo.getAttribute("data-k")];
      if (d) abrirModal(d, nodo);
    });
    lienzo.addEventListener("keydown", function (e) {
      if (e.key !== "Enter" && e.key !== " ") return;
      var nodo = e.target.closest && e.target.closest(".mm-nodo");
      if (!nodo) return;
      e.preventDefault();
      var d = datos[+nodo.getAttribute("data-k")];
      if (d) abrirModal(d, nodo);
    });

    ajustar();
    window.addEventListener("resize", function () { if (m.classList.contains("mm-full")) ajustar(); });
  });
})();
