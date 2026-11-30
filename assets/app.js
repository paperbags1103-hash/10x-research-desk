/* ==========================================================================
   10X Research Desk — 세 개의 탭
   ① 세계 변화(#world)  ② 백테스트(#backtest)  ③ 도전자 후보(#candidates)
   옛 해시(#letter #thesis #memos #conviction #tiers #archive #journal
   #radar #training #screener #rally #frontier #ledger)는 새 탭으로 조용히 넘긴다.
   Data: data/world.json · data/backtest.json · data/candidates.json · data/meta.json
   ========================================================================== */
(function () {
  "use strict";

  var FILES = ["world", "backtest", "candidates", "meta"];
  var D = {};
  var app = document.getElementById("app");
  var currentKey = null;

  var ROUTES = {
    world: { view: "world", nav: "world" },
    backtest: { view: "backtest", nav: "backtest" },
    candidates: { view: "candidates", nav: "candidates" },
    // 옛 주소 — 오류 없이 새 탭으로
    letter: { view: "world", nav: "world" },
    thesis: { view: "world", nav: "world" },
    memos: { view: "world", nav: "world" },
    archive: { view: "world", nav: "world" },
    journal: { view: "world", nav: "world" },
    radar: { view: "world", nav: "world" },
    training: { view: "world", nav: "world" },
    frontier: { view: "world", nav: "world" },
    playbook: { view: "world", nav: "world" },
    scorecard: { view: "world", nav: "world" },
    briefing: { view: "world", nav: "world" },
    conviction: { view: "candidates", nav: "candidates" },
    tiers: { view: "candidates", nav: "candidates" },
    screener: { view: "candidates", nav: "candidates" },
    rally: { view: "candidates", nav: "candidates" },
    ledger: { view: "candidates", nav: "candidates" },
    portfolio: { view: "candidates", nav: "candidates" },
    backtest_cross: { view: "backtest", nav: "backtest" },
    cross: { view: "backtest", nav: "backtest" }
  };

  var TITLES = {
    world: "세계 변화 — 10X Research Desk",
    backtest: "38사례 백테스트 — 10X Research Desk",
    candidates: "11개 게이트 재심사 — 10X Research Desk"
  };

  /* ---------------------------------------------------------------- utils */

  function esc(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function rich(s) {
    return esc(s)
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  function stamp(iso) {
    if (!iso) return "—";
    var s = String(iso).replace("+09:00", "").replace("T", " ");
    return s.slice(5, 16).replace("-", ".") + " 갱신";
  }

  function hashKey() {
    var raw = (location.hash || "").replace(/^#\/?/, "").split(/[?/]/)[0].toLowerCase();
    return raw;
  }

  /* --------------------------------------------------------------- render */

  function cover(d, big) {
    var figs = (d.figures || []).map(function (f) {
      return '<div class="fig"><span class="fig-v">' + esc(f.v) +
        (f.u ? '<span class="fig-u">' + esc(f.u) + "</span>" : "") +
        '</span><span class="fig-k">' + esc(f.k) + "</span></div>";
    }).join("");

    return '<header class="cover' + (big ? "" : " cover-sm") + (figs ? " has-figs" : "") + '">' +
      '<p class="eyebrow">' + esc(d.eyebrow) + (d.kicker ? '<span class="kicker">' + esc(d.kicker) + "</span>" : "") + "</p>" +
      "<h1>" + esc(d.title) + "</h1>" +
      '<p class="dek">' + rich(d.dek) + "</p>" +
      (d.meta ? '<p class="cover-meta">' + d.meta.map(function (m, i) {
        return '<span class="mi">' + esc(m) + (i < d.meta.length - 1 ? '<i class="dot">·</i>' : "") + "</span>";
      }).join("") + "</p>" : "") +
      (figs ? '<div class="figures">' + figs + "</div>" : "") +
      "</header>";
  }

  function table(t) {
    var head = (t.cols || []).map(function (c, i) {
      return "<th" + (t.align && t.align[i] === "r" ? ' class="num"' : "") + ">" + esc(c) + "</th>";
    }).join("");
    var body = (t.rows || []).map(function (row) {
      return "<tr>" + row.map(function (c, i) {
        return "<td" + (t.align && t.align[i] === "r" ? ' class="num"' : "") +
          ' data-label="' + esc((t.cols || [])[i] || "") + '">' + rich(c) + "</td>";
      }).join("") + "</tr>";
    }).join("");
    return '<figure class="tbl"><div class="tbl-scroll"><table><thead><tr>' + head +
      "</tr></thead><tbody>" + body + "</tbody></table></div>" +
      (t.note ? '<figcaption>' + rich(t.note) + "</figcaption>" : "") + "</figure>";
  }

  function entries(items) {
    return '<ol class="entries">' + items.map(function (e) {
      return '<li><span class="entry-n" aria-hidden="true">' + esc(e.n) + "</span>" +
        '<h3>' + rich(e.name) + "</h3>" +
        '<p class="evidence">' + rich(e.evidence) + "</p>" +
        (e.body || []).map(function (p) { return "<p>" + rich(p) + "</p>"; }).join("") +
        (e.consequence ? '<p class="consequence">' + rich(e.consequence) + "</p>" : "") +
        "</li>";
    }).join("") + "</ol>";
  }

  function kv(items) {
    return '<dl class="kv">' + items.map(function (i) {
      return "<div><dt>" + rich(i.k) + "</dt><dd>" + rich(i.v) + "</dd></div>";
    }).join("") + "</dl>";
  }

  function block(b) {
    switch (b.t) {
      case "p":
        return '<p class="' + esc(b.class || "") + '">' + rich(b.v) + "</p>";
      case "h":
        return '<h3 class="block-h">' + esc(b.v) + "</h3>";
      case "pull":
        return '<blockquote class="pull">' + rich(b.v) + "</blockquote>";
      case "table":
        return table(b);
      case "entries":
        return entries(b.items || []);
      case "list":
        return kv(b.items || []);
      case "note":
        return '<aside class="note">' + rich(b.v) + "</aside>";
      default:
        return "";
    }
  }

  function viewWorld(d) {
    var lede = (d.lede || []).map(function (p) {
      return '<p class="lede-p">' + rich(p) + "</p>";
    }).join("");

    var sections = (d.sections || []).map(function (s) {
      return '<section class="chapter" id="sec-' + esc(s.no) + '">' +
        '<p class="chapter-no"><span>' + esc(s.no) + '</span><span class="chapter-kicker">' + esc(s.kicker) + "</span></p>" +
        "<h2>" + esc(s.title) + "</h2>" +
        (s.blocks || []).map(block).join("") +
        "</section>";
    }).join("");

    return '<article class="letter">' + cover(d, true) +
      '<div class="lede">' + lede + "</div>" +
      sections +
      (d.colophon ? '<footer class="colophon"><p>' + rich(d.colophon) + "</p></footer>" : "") +
      "</article>";
  }

  function viewCandidates(d) {
    var paras = (d.paras || []).map(function (p) { return '<p class="lede-p">' + rich(p) + "</p>"; }).join("");
    var body = (d.blocks || []).map(function (b) {
      return b.t === "h" ? '<h3 class="block-h">' + esc(b.v) + "</h3>" : block(b);
    }).join("");

    return '<article class="letter letter-sm">' + cover(d, false) +
      (d.status ? '<p class="status"><span class="status-dot" aria-hidden="true"></span>' + esc(d.status) + "</p>" : "") +
      '<div class="lede">' + paras + "</div>" + body +
      (d.note ? '<aside class="note">' + rich(d.note) + "</aside>" : "") +
      "</article>";
  }

  function viewEssay(d) {
    var paras = (d.paras || []).map(function (p) { return '<p class="lede-p">' + rich(p) + "</p>"; }).join("");
    var body = (d.blocks || []).map(function (b) {
      return b.t === "h" ? '<h3 class="block-h">' + esc(b.v) + "</h3>" : block(b);
    }).join("");

    return '<article class="letter">' + cover(d, true) +
      (d.status ? '<p class="status"><span class="status-dot" aria-hidden="true"></span>' + esc(d.status) + "</p>" : "") +
      '<div class="lede">' + paras + "</div>" + body +
      (d.note ? '<aside class="note">' + rich(d.note) + "</aside>" : "") +
      "</article>";
  }

  /* --------------------------------------------------------------- routing */

  function render(key) {
    var route = ROUTES[key] || ROUTES.world;
    var data = D[route.view];
    if (!data) {
      app.innerHTML = '<div class="loading"><p>레터를 찾지 못했습니다.</p></div>';
      return;
    }
    app.innerHTML = route.view === "world" ? viewWorld(data)
      : route.view === "backtest" ? viewEssay(data)
      : viewCandidates(data);
    document.title = TITLES[route.view] || TITLES.world;
    currentKey = route.nav;
    setNav(route.nav);
    window.scrollTo(0, 0);
  }

  function setNav(nav) {
    var links = document.querySelectorAll("[data-nav]");
    for (var i = 0; i < links.length; i++) {
      var on = links[i].getAttribute("data-nav") === nav;
      if (on) links[i].setAttribute("aria-current", "page");
      else links[i].removeAttribute("aria-current");
    }
  }

  function route() {
    var key = hashKey();
    if (!key) {
      history.replaceState(null, "", "#world");
      key = "world";
    } else if (!ROUTES[key]) {
      history.replaceState(null, "", "#world");
      key = "world";
    } else if (ROUTES[key].nav !== key) {
      history.replaceState(null, "", "#" + ROUTES[key].nav);
      key = ROUTES[key].nav;
    }
    if (key !== currentKey) render(key);
  }

  /* ---------------------------------------------------------------- chrome */

  function progress() {
    var bar = document.getElementById("progress-bar");
    if (!bar) return;
    var h = document.documentElement;
    var max = h.scrollHeight - window.innerHeight;
    var p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
  }

  var ticking = false;
  window.addEventListener("scroll", function () {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () { progress(); ticking = false; });
  }, { passive: true });
  window.addEventListener("resize", progress, { passive: true });

  /* ------------------------------------------------------------------ load */

  function get(name, v) {
    return fetch("data/" + name + ".json?v=" + v, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(name + " " + r.status);
      return r.json();
    });
  }

  function boot() {
    get("meta", Date.now().toString(36)).then(function (meta) {
      D.meta = meta;
      var v = meta.dataVersion || "1";
      return Promise.all(FILES.filter(function (f) { return f !== "meta"; }).map(function (f) {
        return get(f, v).then(function (j) { D[f] = j; });
      }));
    }).then(function () {
      var up = document.getElementById("head-updated");
      if (up) up.textContent = stamp((D.meta || {}).updatedAt);
      var fv = document.getElementById("foot-version");
      if (fv) fv.textContent = (D.meta || {}).dataVersion || "—";
      route();
      progress();
    }).catch(function (err) {
      window.__deskErrors.push("load: " + err.message);
      app.innerHTML = '<div class="loading"><p>레터를 불러오지 못했습니다.</p></div>';
    });
  }

  window.addEventListener("hashchange", route);
  boot();
})();
