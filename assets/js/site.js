(function () {
  "use strict";
  var prefijo = window.PREFIJO || "";

  function escapar(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // ---------- Tema claro / oscuro ----------
  document.getElementById("temaBtn").addEventListener("click", function () {
    var raiz = document.documentElement;
    var actual = raiz.getAttribute("data-theme") ||
      (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var nuevo = actual === "dark" ? "light" : "dark";
    raiz.setAttribute("data-theme", nuevo);
    try { localStorage.setItem("tema", nuevo); } catch (e) {}
  });

  // ---------- Menú en el móvil ----------
  // En el móvil abre el cajón; en pantallas grandes oculta o muestra el menú.
  function alternarMenu() {
    if (innerWidth <= 880) { document.body.classList.toggle("menu-open"); return; }
    var oculto = document.documentElement.classList.toggle("menu-oculto");
    try { localStorage.setItem("menu", oculto ? "oculto" : "visible"); } catch (e) {}
  }
  document.getElementById("menuBtn").addEventListener("click", alternarMenu);
  document.addEventListener("keydown", function (e) {
    var t = e.target.tagName;
    if ((e.key === "m" || e.key === "M") && !e.ctrlKey && !e.metaKey && t !== "INPUT" && t !== "TEXTAREA") alternarMenu();
  });

  // Solo un grupo abierto a la vez: al abrir uno se cierran los demás.
  var grupos = document.querySelectorAll(".nav-group");
  grupos.forEach(function (g) {
    g.addEventListener("toggle", function () {
      if (!g.open) return;
      grupos.forEach(function (otro) { if (otro !== g) otro.open = false; });
    });
  });
  document.getElementById("backdrop").addEventListener("click", function () {
    document.body.classList.remove("menu-open");
  });
  var activo = document.querySelector(".nav-link.active");
  if (activo) activo.scrollIntoView({ block: "nearest" });

  // ---------- Copiar código ----------
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".copy");
    if (!btn) return;
    var texto = btn.closest(".code").querySelector("code").innerText;
    var listo = function () {
      btn.textContent = "Copiado ✓";
      btn.classList.add("ok");
      setTimeout(function () { btn.textContent = "Copiar"; btn.classList.remove("ok"); }, 1600);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(texto).then(listo);
    } else {
      // Al abrir con doble clic (file://) no hay portapapeles moderno.
      var area = document.createElement("textarea");
      area.value = texto;
      document.body.appendChild(area);
      area.select();
      try { document.execCommand("copy"); listo(); } catch (err) {}
      area.remove();
    }
  });

  // ---------- Índice: marca la sección que estás leyendo ----------
  var enlacesToc = document.querySelectorAll(".toc a");
  if (enlacesToc.length && "IntersectionObserver" in window) {
    var obs = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) {
        if (!en.isIntersecting) return;
        enlacesToc.forEach(function (a) {
          a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id);
        });
      });
    }, { rootMargin: "-80px 0px -70% 0px" });
    document.querySelectorAll(".article h2[id], .article h3[id]").forEach(function (h) { obs.observe(h); });
  }

  // ---------- Buscador ----------
  var input = document.getElementById("buscar");
  var caja = document.getElementById("resultados");
  var datos = window.BUSQUEDA || [];
  var seleccion = -1;

  function resaltar(texto, q) {
    var i = texto.toLowerCase().indexOf(q);
    if (i < 0) return escapar(texto);
    return escapar(texto.slice(0, i)) + "<mark>" + escapar(texto.slice(i, i + q.length)) + "</mark>" + escapar(texto.slice(i + q.length));
  }

  function buscar() {
    var q = input.value.trim().toLowerCase();
    seleccion = -1;
    if (q.length < 2) { caja.hidden = true; return; }
    var hits = [];
    datos.forEach(function (s) {
      var enTitulo = (s.h || s.t).toLowerCase().indexOf(q) >= 0;
      var pos = s.x.toLowerCase().indexOf(q);
      if (!enTitulo && pos < 0) return;
      var trozo = pos >= 0 ? (pos > 50 ? "…" : "") + s.x.slice(Math.max(0, pos - 50), pos + 90) + "…" : "";
      hits.push({ s: s, peso: enTitulo ? 2 : 1, trozo: trozo });
    });
    hits.sort(function (a, b) { return b.peso - a.peso; });
    hits = hits.slice(0, 14);
    if (!hits.length) {
      caja.innerHTML = '<div class="empty">Sin resultados para "' + escapar(q) + '"</div>';
    } else {
      caja.innerHTML = hits.map(function (h) {
        var url = prefijo + "temas/" + h.s.f + ".html" + (h.s.id ? "#" + h.s.id : "");
        return '<a href="' + url + '"><div class="r-t">' + resaltar(h.s.h || h.s.t, q) +
          (h.s.h ? " <small>· " + escapar(h.s.t) + "</small>" : "") + "</div>" +
          (h.trozo ? '<div class="r-x">' + resaltar(h.trozo, q) + "</div>" : "") + "</a>";
      }).join("");
    }
    caja.hidden = false;
  }

  function mover(d) {
    var items = caja.querySelectorAll("a");
    if (!items.length) return;
    seleccion = (seleccion + d + items.length) % items.length;
    items.forEach(function (a, i) { a.classList.toggle("sel", i === seleccion); });
    items[seleccion].scrollIntoView({ block: "nearest" });
  }

  var espera;
  input.addEventListener("input", function () { clearTimeout(espera); espera = setTimeout(buscar, 120); });
  input.addEventListener("focus", function () { if (input.value.trim().length >= 2) buscar(); });
  input.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown") { e.preventDefault(); mover(1); }
    if (e.key === "ArrowUp") { e.preventDefault(); mover(-1); }
    if (e.key === "Escape") { caja.hidden = true; input.blur(); }
    if (e.key === "Enter") {
      var items = caja.querySelectorAll("a");
      var a = items[Math.max(0, seleccion)];
      if (a) location.href = a.getAttribute("href");
    }
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".search")) caja.hidden = true; });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== input) { e.preventDefault(); input.focus(); }
  });
})();
