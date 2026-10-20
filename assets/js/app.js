(function () {
  "use strict";

  var ICONS = {
    layers: '<path d="M12 2 2 7l10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15 15 0 0 1 0 20a15 15 0 0 1 0-20z"/>',
    plug: '<path d="M9 2v6M15 2v6"/><path d="M6 8h12v4a6 6 0 0 1-12 0V8z"/><path d="M12 18v4"/>',
    database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    palette: '<circle cx="13.5" cy="6.5" r="1"/><circle cx="17.5" cy="10.5" r="1"/><circle cx="8.5" cy="7.5" r="1"/><circle cx="6.5" cy="12.5" r="1"/><path d="M12 2a10 10 0 0 0 0 20c1 0 1.6-.8 1.6-1.7 0-.4-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.9.7-1.7 1.7-1.7H16a6 6 0 0 0 6-6C22 6 17.5 2 12 2z"/>',
    home: '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    check: '<path d="M20 6 9 17l-5-5"/>'
  };
  function icon(name) { return '<svg viewBox="0 0 24 24">' + ICONS[name] + "</svg>"; }

  var PAGES = [];
  window.TOPICS.forEach(function (g) {
    g.pages.forEach(function (p) { p.group = g.group; PAGES.push(p); });
  });
  var byFile = {};
  PAGES.forEach(function (p) { byFile[p.file] = p; });

  var $sidebar = document.getElementById("sidebar");
  var $content = document.getElementById("content");
  var $toc = document.getElementById("toc");
  var cache = {};

  // Gradle catalog (toml) se colorea como ini; sql y json ya vienen.
  var LANG_ALIAS = { toml: "ini", kts: "kotlin", gradle: "kotlin", sh: "bash", shell: "bash" };

  marked.setOptions({ gfm: true, breaks: false });

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function slugify(text) {
    return text.toLowerCase()
      .normalize("NFD").replace(/[̀-ͯ]/g, "")
      .replace(/[^a-z0-9\s-]/g, "").trim().replace(/\s+/g, "-").replace(/-+/g, "-");
  }

  function fetchDoc(file) {
    if (cache[file]) return Promise.resolve(cache[file]);
    return fetch("docs/" + file + ".md").then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.text();
    }).then(function (md) { cache[file] = md; return md; });
  }

  // ---------- Menú lateral ----------
  function renderSidebar() {
    var html = '<a class="nav-home" href="#/" data-file="">' + icon("home") + "Inicio</a>";
    window.TOPICS.forEach(function (g) {
      html += '<div class="nav-group"><div class="nav-group-title">' + icon(g.icon) + escapeHtml(g.group) + "</div>";
      g.pages.forEach(function (p) {
        html += '<a class="nav-link" href="#/' + p.file + '" data-file="' + p.file + '">' + escapeHtml(p.title) + "</a>";
      });
      html += "</div>";
    });
    $sidebar.innerHTML = html;
  }

  function markActive(file) {
    $sidebar.querySelectorAll("a").forEach(function (a) {
      a.classList.toggle("active", a.getAttribute("data-file") === file);
    });
  }

  // ---------- Portada ----------
  function renderHome() {
    var html = '<div class="article">' +
      '<section class="hero"><h1>Documentación Android</h1>' +
      "<p>Apuntes para aprender Android con Kotlin y Jetpack Compose, con ejemplos de apps reales. Elige un tema para ver su explicación completa.</p>" +
      '<div class="chips">' + ["Kotlin", "Jetpack Compose", "Material 3", "ViewModel", "StateFlow", "Retrofit", "Hilt", "Room", "DataStore", "Navigation 3", "Coil"]
        .map(function (c) { return '<span class="chip">' + c + "</span>"; }).join("") + "</div></section>";
    window.TOPICS.forEach(function (g) {
      html += '<section class="home-group"><h2>' + icon(g.icon) + escapeHtml(g.group) + '</h2><div class="cards">';
      g.pages.forEach(function (p) {
        html += '<a class="card" href="#/' + p.file + '"><div class="card-title">' + escapeHtml(p.title) + icon("arrow") +
          '</div><div class="card-desc">' + escapeHtml(p.desc) + "</div></a>";
      });
      html += "</div></section>";
    });
    html += "</div>";
    $content.innerHTML = html;
    $toc.innerHTML = "";
    document.title = "Documentación Android";
    markActive("");
    window.scrollTo(0, 0);
  }

  // ---------- Página de un tema ----------
  function enhanceArticle(root) {
    // Ids en los títulos para el índice y los enlaces.
    var used = {};
    root.querySelectorAll("h2, h3").forEach(function (h) {
      var id = slugify(h.textContent) || "seccion";
      if (used[id]) id += "-" + (++used[id]); else used[id] = 1;
      h.id = id;
      var a = document.createElement("a");
      a.className = "anchor"; a.href = "#"; a.textContent = "#";
      a.setAttribute("data-target", id);
      h.appendChild(a);
    });

    // Bloques de código: color, etiqueta del lenguaje y botón copiar.
    root.querySelectorAll("pre > code").forEach(function (code) {
      var m = (code.className || "").match(/language-(\w+)/);
      var lang = m ? m[1].toLowerCase() : "";
      var hlLang = LANG_ALIAS[lang] || lang;
      if (hlLang && hljs.getLanguage(hlLang)) {
        code.innerHTML = hljs.highlight(code.textContent, { language: hlLang }).value;
      }
      code.classList.add("hljs");
      var pre = code.parentNode;
      var wrap = document.createElement("div");
      wrap.className = "code-block";
      wrap.innerHTML = '<div class="code-head"><span>' + escapeHtml(lang || "texto") +
        '</span><button class="copy-btn" type="button">' + icon("copy") + "<span>Copiar</span></button></div>";
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);
    });

    // Tablas con scroll horizontal en móvil.
    root.querySelectorAll("table").forEach(function (t) {
      var w = document.createElement("div");
      w.className = "table-wrap";
      t.parentNode.insertBefore(w, t);
      w.appendChild(t);
    });

    // Enlaces: .md internos → rutas de la web; externos en otra pestaña.
    root.querySelectorAll("a[href]").forEach(function (a) {
      var href = a.getAttribute("href");
      if (a.classList.contains("anchor")) return;
      var md = href.match(/^(?:\.\/)?([\w-]+)\.md(#.*)?$/);
      if (md) {
        a.setAttribute("href", "#/" + md[1]);
        if (md[2]) a.setAttribute("data-target", md[2].slice(1));
      } else if (/^#/.test(href)) {
        a.setAttribute("data-target", href.slice(1));
        a.setAttribute("href", "#");
      } else if (/^https?:/.test(href)) {
        a.target = "_blank"; a.rel = "noopener";
      }
    });
  }

  function renderToc(root) {
    var heads = root.querySelectorAll("h2, h3");
    if (heads.length < 2) { $toc.innerHTML = ""; return; }
    var html = '<p class="toc-title">En esta página</p>';
    heads.forEach(function (h) {
      var text = h.firstChild ? h.textContent.replace(/#$/, "") : "";
      html += '<a href="#" data-target="' + h.id + '" class="lvl-' + h.tagName.charAt(1) + '">' + escapeHtml(text) + "</a>";
    });
    $toc.innerHTML = html;
  }

  function renderPager(file) {
    var i = PAGES.findIndex(function (p) { return p.file === file; });
    var prev = PAGES[i - 1], next = PAGES[i + 1];
    var html = '<nav class="pager">';
    if (prev) html += '<a class="prev" href="#/' + prev.file + '"><small>← Anterior</small><span>' + escapeHtml(prev.title) + "</span></a>";
    if (next) html += '<a class="next" href="#/' + next.file + '"><small>Siguiente →</small><span>' + escapeHtml(next.title) + "</span></a>";
    return html + "</nav>";
  }

  function renderPage(file, target) {
    var page = byFile[file];
    if (!page) { renderHome(); return; }
    markActive(file);
    document.title = page.title + " · Documentación Android";
    $content.innerHTML = '<div class="article"><p class="loading">Cargando…</p></div>';
    fetchDoc(file).then(function (md) {
      var article = document.createElement("article");
      article.className = "article";
      article.innerHTML = marked.parse(md) + renderPager(file);
      enhanceArticle(article);
      $content.innerHTML = "";
      $content.appendChild(article);
      renderToc(article);
      if (target) scrollToId(target); else window.scrollTo(0, 0);
      watchHeadings(article);
    }).catch(function () {
      $content.innerHTML = '<div class="article error-box"><h1>No se pudo cargar</h1>' +
        "<p>No encontré <code>docs/" + escapeHtml(file) + ".md</code>.</p>" +
        "<p>Si abriste <code>index.html</code> con doble clic, el navegador bloquea la lectura de archivos. " +
        "Abre una terminal en la carpeta y ejecuta <code>python3 -m http.server</code>, luego entra a <code>http://localhost:8000</code>.</p></div>";
    });
  }

  function scrollToId(id) {
    var el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // Resalta en el índice la sección visible.
  var observer;
  function watchHeadings(root) {
    if (observer) observer.disconnect();
    if (!("IntersectionObserver" in window)) return;
    observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        $toc.querySelectorAll("a").forEach(function (a) {
          a.classList.toggle("active", a.getAttribute("data-target") === e.target.id);
        });
      });
    }, { rootMargin: "-70px 0px -70% 0px" });
    root.querySelectorAll("h2, h3").forEach(function (h) { observer.observe(h); });
  }

  // ---------- Rutas ----------
  function route() {
    var m = location.hash.match(/^#\/([\w-]*)(?:\/([\w-]+))?/);
    document.body.classList.remove("menu-open");
    if (!m || !m[1]) renderHome();
    else renderPage(m[1], m[2]);
  }
  window.addEventListener("hashchange", route);

  // Clics en enlaces internos de sección (#id) y botón copiar.
  document.addEventListener("click", function (e) {
    var copy = e.target.closest(".copy-btn");
    if (copy) {
      var code = copy.closest(".code-block").querySelector("code").textContent;
      var done = function () {
        copy.classList.add("copied");
        copy.innerHTML = icon("check") + "<span>Copiado</span>";
        setTimeout(function () { copy.classList.remove("copied"); copy.innerHTML = icon("copy") + "<span>Copiar</span>"; }, 1600);
      };
      if (navigator.clipboard) navigator.clipboard.writeText(code).then(done, function () {});
      return;
    }
    var a = e.target.closest("a[data-target]");
    if (a && a.getAttribute("href") === "#") {
      e.preventDefault();
      scrollToId(a.getAttribute("data-target"));
      return;
    }
    if (a && a.getAttribute("href").indexOf("#/") === 0) {
      // Enlace a otro tema con sección: #/tema/seccion
      e.preventDefault();
      location.hash = a.getAttribute("href") + "/" + a.getAttribute("data-target");
    }
  });

  // ---------- Menú móvil ----------
  document.getElementById("menuBtn").addEventListener("click", function () {
    document.body.classList.toggle("menu-open");
  });
  document.getElementById("backdrop").addEventListener("click", function () {
    document.body.classList.remove("menu-open");
  });

  // ---------- Tema claro / oscuro ----------
  document.getElementById("themeBtn").addEventListener("click", function () {
    var root = document.documentElement;
    var current = root.getAttribute("data-theme") ||
      (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var next = current === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("tema", next); } catch (err) {}
  });

  // ---------- Buscador ----------
  var $input = document.getElementById("searchInput");
  var $results = document.getElementById("searchResults");
  var index = null;

  function buildIndex() {
    if (index) return Promise.resolve(index);
    return Promise.all(PAGES.map(function (p) {
      return fetchDoc(p.file).then(function (md) {
        var sections = [], current = { heading: p.title, id: "", text: "" };
        md.split("\n").forEach(function (line) {
          var h = line.match(/^(#{2,3})\s+(.*)/);
          if (h) {
            sections.push(current);
            current = { heading: h[2].replace(/[`*]/g, ""), id: slugify(h[2].replace(/[`*]/g, "")), text: "" };
          } else {
            current.text += " " + line;
          }
        });
        sections.push(current);
        return sections.map(function (s) { s.page = p; return s; });
      }).catch(function () { return []; });
    })).then(function (all) { index = [].concat.apply([], all); return index; });
  }

  function highlight(text, q) {
    var i = text.toLowerCase().indexOf(q);
    if (i < 0) return escapeHtml(text);
    return escapeHtml(text.slice(0, i)) + "<mark>" + escapeHtml(text.slice(i, i + q.length)) + "</mark>" + escapeHtml(text.slice(i + q.length));
  }

  function search(q) {
    q = q.trim().toLowerCase();
    if (q.length < 2) { $results.hidden = true; return; }
    buildIndex().then(function (idx) {
      var hits = [];
      idx.forEach(function (s) {
        var inHead = s.heading.toLowerCase().indexOf(q) >= 0;
        var plain = s.text.replace(/[`*#>|]/g, "").replace(/\s+/g, " ");
        var pos = plain.toLowerCase().indexOf(q);
        if (!inHead && pos < 0) return;
        var snippet = pos >= 0 ? (pos > 40 ? "…" : "") + plain.slice(Math.max(0, pos - 40), pos + 80) + "…" : "";
        hits.push({ s: s, score: inHead ? 2 : 1, snippet: snippet });
      });
      hits.sort(function (a, b) { return b.score - a.score; });
      hits = hits.slice(0, 12);
      if (!hits.length) {
        $results.innerHTML = '<div class="empty">Sin resultados para "' + escapeHtml(q) + '"</div>';
      } else {
        $results.innerHTML = hits.map(function (h) {
          var href = "#/" + h.s.page.file + (h.s.id ? "/" + h.s.id : "");
          return '<a href="' + href + '"><div class="r-title">' + highlight(h.s.heading, q) +
            (h.s.id ? " <small>· " + escapeHtml(h.s.page.title) + "</small>" : "") + "</div>" +
            (h.snippet ? '<div class="r-snippet">' + highlight(h.snippet, q) + "</div>" : "") + "</a>";
        }).join("");
      }
      $results.hidden = false;
    });
  }

  var timer;
  $input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(function () { search($input.value); }, 150);
  });
  $input.addEventListener("focus", function () { if ($input.value.trim().length >= 2) search($input.value); });
  $input.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { $results.hidden = true; $input.blur(); }
    if (e.key === "Enter") { var first = $results.querySelector("a"); if (first) { location.hash = first.getAttribute("href"); $results.hidden = true; $input.blur(); } }
  });
  $results.addEventListener("click", function () { $results.hidden = true; });
  document.addEventListener("click", function (e) { if (!e.target.closest(".search")) $results.hidden = true; });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== $input) { e.preventDefault(); $input.focus(); }
  });

  renderSidebar();
  route();
})();
