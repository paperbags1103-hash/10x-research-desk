/* ==========================================================================
   10X Research Desk — 세 개의 탭
   ① 세계 변화(#world)  ② 매크로 분석(#macro)  ③ 기업 분석(#companies)
   읽기 UX — 빠른 목차(점프 칩) · 섹션 접기/펼치기(1줄 요약) · 요약표 행 점프 ·
   모두 펼치기/접기 · 우하단 '↑ 위로'
   옛 해시(#backtest #candidates #letter #thesis …)는 새 탭으로 조용히 넘긴다.
   Data: data/world.json · data/macro.json · data/companies.json · data/meta.json
   ========================================================================== */
(function () {
  "use strict";

  var FILES = ["world", "macro", "companies", "meta"];
  var D = {};
  var app = document.getElementById("app");
  var currentKey = null;

  var ROUTES = {
    world: { view: "world", nav: "world" },
    macro: { view: "macro", nav: "macro" },
    companies: { view: "companies", nav: "companies" },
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
    backtest: { view: "macro", nav: "macro" },
    backtest_cross: { view: "macro", nav: "macro" },
    cross: { view: "macro", nav: "macro" },
    candidates: { view: "companies", nav: "companies" },
    conviction: { view: "companies", nav: "companies" },
    tiers: { view: "companies", nav: "companies" },
    screener: { view: "companies", nav: "companies" },
    rally: { view: "companies", nav: "companies" },
    ledger: { view: "companies", nav: "companies" },
    portfolio: { view: "companies", nav: "companies" }
  };

  var TITLES = {
    world: "세계 변화 — 10X Research Desk",
    macro: "매크로 분석 — 10X Research Desk",
    companies: "기업 분석 — 10X Research Desk"
  };

  /* ------------------------------------------------- 접기·목차 기본값 (요청) */
  // #world: 최신 핵심(§00 · §09 · §10)만 펼침
  var WORLD_OPEN = { "00": true, "10": true, "11": true };
  // #macro: 3줄 · 지도 · 일정만 펼침 (키는 원문자 그대로)
  var MACRO_OPEN = { "": true, "①": true, "④": true };
  var MACRO_CHIP = {
    "①": "무슨 일", "②": "왜 AI 이자율", "③": "증거", "④": "이번 주 일정",
    "⑤": "수혜·피해", "⑥": "레인 A 없음", "⑦": "무효화", "⑧": "아카이브"
  };
  // #companies: 요약표 + 축 지도 + 선별 규칙만 펼침
  var COMP_OPEN = { "": true, "①": true };
  var COMP_CHIP = {
    "①": "CRWV", "②": "MUFG", "③": "큰 그림", "④": "고르는 규칙", "⑤": "2~5배 코어",
    "⑥": "CRCL", "⑦": "PL", "⑧": "BKSY", "⑨": "SAIL", "⑩": "NAUT",
    "⑪": "한국 PQC", "⑫": "HYPE", "⑬": "ZEC", "⑭": "잣대", "⑮": "리스크"
  };
  // 후보·관측 필터 — 후보/조건부 vs 관측/배제
  var COMP_TAG = { "①": "pick", "②": "drop", "③": "pick", "④": "pick", "⑤": "pick", "⑥": "pick", "⑦": "pick", "⑧": "pick", "⑨": "pick", "⑩": "drop", "⑪": "pick", "⑫": "pick", "⑬": "drop", "⑭": "drop", "⑮": "drop" };
  var CIRCLE = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮";

  var STATE = { open: {}, filter: "all", filterOn: false };
  var FOLDS = [];
  var SYMS = {};
  var HEAD_H = 62;
  var BAR_H = 0;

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

  function plain(text) {
    return String(text === undefined || text === null ? "" : text)
      .replace(/\*\*/g, "").replace(/`/g, "").replace(/<[^>]+>/g, "")
      .replace(/\s+/g, " ").trim();
  }

  function stamp(iso) {
    if (!iso) return "—";
    var s = String(iso).replace("+09:00", "").replace("T", " ");
    return s.slice(5, 16).replace("-", ".") + " 갱신";
  }

  function each(list, fn) { Array.prototype.forEach.call(list, fn); }

  function motionOK() {
    return !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  /* ------------------------------------------------------------- summaries */

  // 요약표(판정·자산 …)는 판정별 개수를, 그 밖의 표는 첫 행을 한 줄로.
  function tableDigest(t) {
    var cols = t.cols || [], rows = t.rows || [];
    var vi = cols.findIndex ? cols.findIndex(function (c) { return plain(c) === "판정"; }) : -1;
    if (vi >= 0 && rows.length) {
      var order = [], count = {};
      rows.forEach(function (r) {
        var k = plain(r[vi]) || "—";
        if (!(k in count)) { count[k] = 0; order.push(k); }
        count[k]++;
      });
      return order.map(function (k) { return k + " " + count[k]; }).join(" · ");
    }
    if (!rows.length) return t.note ? plain(t.note) : "";
    return rows[0].map(function (c) { return plain(c); }).filter(Boolean).slice(0, 5).join(" · ");
  }

  // 접혀 있을 때 보여 줄 1~2줄 — 첫 문단(없으면 첫 항목)에서 뽑는다.
  function summarize(blocks) {
    var out = [], dig = "";
    for (var i = 0; i < (blocks || []).length && !out.length; i++) {
      var b = blocks[i], s = "";
      if (b.t === "p" || b.t === "pull" || b.t === "note") s = plain(b.v);
      else if (b.t === "entries") {
        var e0 = (b.items || [])[0];
        if (e0) s = plain(e0.name) + " — " + plain(e0.evidence);
      } else if (b.t === "list") {
        var k0 = (b.items || [])[0];
        if (k0) s = plain(k0.k) + " — " + plain(k0.v);
      } else if (b.t === "table") {
        if (!dig) dig = tableDigest(b);
        continue;
      }
      if (s && s.length > 24) out.push(s);
    }
    if (!out.length && dig) out.push(dig);
    var all = out.join(" ");
    if (!all) return "";
    return all.length > 200 ? all.slice(0, 198).replace(/[\s,·]$/, "") + "…" : all;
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
      (t.note ? "<figcaption>" + rich(t.note) + "</figcaption>" : "") + "</figure>";
  }

  /* 항목마다 id·data-sym을 붙인다 — 요약표 행 클릭과 #companies/crcl 같은
     딥링크가 본문 항목을 정확히 가리키게 하기 위해서다. */
  var USED_IDS = {};

  function slug(s) {
    return String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }

  function symKeys(name) {
    var head = plain(name).split("—")[0];
    var m = head.match(/[A-Z][A-Z0-9.]{1,5}/g);
    return m ? m : [];
  }

  function takeId(key) {
    var base = "e-" + (slug(key) || "x");
    var id = base, n = 2;
    while (USED_IDS[id]) { id = base + "-" + n; n++; }
    USED_IDS[id] = true;
    return id;
  }

  function entries(items) {
    return '<ol class="entries">' + items.map(function (e) {
      var keys = symKeys(e.name);
      var id = takeId(keys[0] || "");
      return '<li class="entry" id="' + id + '"' +
        (keys.length ? ' data-sym="' + esc(keys.join(" ")) + '"' : "") + ">" +
        '<span class="entry-n" aria-hidden="true">' + esc(e.n) + "</span>" +
        "<h3>" + rich(e.name) + "</h3>" +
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

  /* --------------------------------------------------------- fold groups */

  function isOpen(g) {
    return STATE.open.hasOwnProperty(g.id) ? !!STATE.open[g.id] : !!g.def;
  }

  function foldHTML(g) {
    var open = isOpen(g);
    return '<section class="fold' + (open ? " is-open" : "") + '" id="' + esc(g.id) + '"' +
      ' data-anchor="' + esc(g.id) + '"' + (g.tag ? ' data-tag="' + esc(g.tag) + '"' : "") + ">" +
      '<h2 class="fold-h"><button class="fold-btn" type="button" aria-expanded="' + open +
      '" aria-controls="' + esc(g.id) + '-body" data-fold="' + esc(g.id) + '">' +
      '<span class="fold-txt">' +
      '<span class="fold-meta">' + (g.no ? '<span class="fold-no">' + esc(g.no) + "</span>" : "") +
      (g.kicker ? '<span class="fold-kick">' + esc(g.kicker) + "</span>" : "") + "</span>" +
      '<span class="fold-title">' + rich(g.title) + "</span>" +
      (g.preview ? '<span class="fold-dek">' + esc(g.preview) + "</span>" : "") +
      "</span>" +
      '<span class="fold-ico" aria-hidden="true"></span>' +
      "</button></h2>" +
      '<div class="fold-body" id="' + esc(g.id) + '-body">' + g.html + "</div>" +
      "</section>";
  }

  function worldGroups(d) {
    return (d.sections || []).map(function (s) {
      var no = String(s.no);
      var short = plain(s.title).split("—")[0].trim();
      return {
        id: "sec-" + no,
        no: "§" + no,
        kicker: s.kicker,
        title: s.title,
        chipNo: "§" + no,
        chip: short,
        html: (s.blocks || []).map(block).join(""),
        preview: summarize(s.blocks),
        def: !!WORLD_OPEN[no]
      };
    });
  }

  // h 블록마다 새 묶음을 연다. 첫 h 앞의 블록은 머리 없는 묶음(요약)이 된다.
  function headGroups(blocks) {
    var out = [], cur = null;
    (blocks || []).forEach(function (b) {
      if (b.t === "h") {
        cur = { head: b.v, blocks: [] };
        out.push(cur);
      } else {
        if (!cur) { cur = { head: "", blocks: [] }; out.push(cur); }
        cur.blocks.push(b);
      }
    });
    return out;
  }

  function numOf(head) {
    var c = String(head || "").trim().charAt(0);
    return c && CIRCLE.indexOf(c) >= 0 ? c : "";
  }

  // 칩 이름은 머리글에서 파생한다(호 번호만 고정 라벨표를 쓰면 판이 바뀔 때마다 어긋난다).
  function chipOf(title) {
    var s = String(title || "").trim();
    if (!s) return "";
    if (/아카이브/.test(s)) return "아카이브";
    s = s.replace(/^[^0-9A-Za-z가-힣]+/, "").trim();
    s = (s.indexOf("—") >= 0 ? s.split("—")[0] : s.split(":")[0]).trim();
    s = s.replace(/^[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮]\s*/, "").trim();
    if (s.indexOf("(") > 0) s = s.split("(")[0].trim();
    s = s.replace(/\*\*/g, "");
    return s.length > 12 ? s.slice(0, 12).trim() + "…" : s;
  }

  // 섹션 태그도 머리글에서 — 관측·배제를 표시한 절만 'drop'
  function tagOf(title) {
    return /관측|배제|추격 금지|매수 금지/.test(String(title || "")) ? "drop" : "pick";
  }

  // 매크로·기업 분석 공용 — 원문자 머리글을 묶음으로 바꾼다.
  function essayGroups(d, opts) {
    return headGroups(d.blocks).map(function (g, i) {
      var head = plain(g.head);
      var num = numOf(head);
      var title = num ? head.replace(/^[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮]/, "").trim() : (opts.emptyTitle || "요약");
      var key = num || "";
      var chip = chipOf(title) || (opts.chip && opts.chip[key]) || title;
      return {
        id: opts.prefix + i,
        no: num,
        kicker: "",
        title: title,
        chipNo: num,
        chip: chip,
        html: g.blocks.map(block).join(""),
        preview: summarize(g.blocks),
        tag: num ? tagOf(title) : "",
        def: opts.open ? !!opts.open[key] : false
      };
    });
  }

  function macroGroups(d) {
    return essayGroups(d, {
      prefix: "mc-", emptyTitle: "3줄 요약", chip: MACRO_CHIP, open: MACRO_OPEN
    });
  }

  function companyGroups(d) {
    return essayGroups(d, {
      prefix: "co-", emptyTitle: "판정 요약표", chip: COMP_CHIP, tag: COMP_TAG, open: COMP_OPEN
    });
  }

  /* ------------------------------------------------------------ quick bar */

  function quickbarHTML(groups, opts) {
    var chips = groups.map(function (g) {
      return '<button class="chip" type="button" data-jump="' + esc(g.id) + '">' +
        (g.chipNo ? '<span class="chip-k">' + esc(g.chipNo) + "</span>" : "") +
        '<span class="chip-t">' + esc(g.chip) + "</span></button>";
    }).join("");

    var filters = "";
    if (opts.filters) {
      var y = opts.filterLabels || ["후보·조건부", "관측·배제"];
      filters = '<div class="qb-filters" role="group" aria-label="빠른 필터">' +
        '<button class="chip chip-f" type="button" data-filter="all" aria-pressed="true">전체</button>' +
        '<button class="chip chip-f" type="button" data-filter="pick" aria-pressed="false">' + esc(y[0]) + "</button>" +
        '<button class="chip chip-f" type="button" data-filter="drop" aria-pressed="false">' + esc(y[1]) + "</button>" +
        "</div>";
    }

    return '<nav class="quickbar" aria-label="빠른 목차">' +
      '<div class="qb-row"><div class="qb-chips">' + chips + "</div>" +
      '<div class="qb-tools">' +
      '<button class="qb-btn" type="button" data-act="expand">모두 펼치기</button>' +
      '<button class="qb-btn" type="button" data-act="collapse">모두 접기</button>' +
      "</div></div>" +
      (filters ? '<div class="qb-row qb-sub">' + filters + "</div>" : "") +
      "</nav>";
  }

  /* ---------------------------------------------------------------- views */

  function viewWorld(d) {
    var groups = worldGroups(d);
    var lede = (d.lede || []).map(function (p) {
      return '<p class="lede-p">' + rich(p) + "</p>";
    }).join("");

    return '<article class="letter" data-view="world">' + cover(d, true) +
      '<div class="lede">' + lede + "</div>" +
      quickbarHTML(groups, { filters: false }) +
      '<div class="folds">' + groups.map(foldHTML).join("") + "</div>" +
      (d.colophon ? '<footer class="colophon"><p>' + rich(d.colophon) + "</p></footer>" : "") +
      "</article>";
  }

  function viewEssay(d, view, groups) {
    var paras = (d.paras || []).map(function (p) { return '<p class="lede-p">' + rich(p) + "</p>"; }).join("");

    return '<article class="letter" data-view="' + view + '">' + cover(d, true) +
      (d.status ? '<p class="status"><span class="status-dot" aria-hidden="true"></span>' + esc(d.status) + "</p>" : "") +
      '<div class="lede">' + paras + "</div>" +
      quickbarHTML(groups, { filters: false }) +
      '<div class="folds">' + groups.map(foldHTML).join("") + "</div>" +
      (d.note ? '<aside class="note">' + rich(d.note) + "</aside>" : "") +
      "</article>";
  }

  function viewCompanies(d) {
    var groups = companyGroups(d);
    var paras = (d.paras || []).map(function (p) { return '<p class="lede-p">' + rich(p) + "</p>"; }).join("");

    return '<article class="letter letter-sm" data-view="companies">' + cover(d, false) +
      (d.status ? '<p class="status"><span class="status-dot" aria-hidden="true"></span>' + esc(d.status) + "</p>" : "") +
      '<div class="lede">' + paras + "</div>" +
      quickbarHTML(groups, { filters: true, filterLabels: ["후보·조건부", "관측·배제"] }) +
      '<div class="folds">' + groups.map(foldHTML).join("") + "</div>" +
      (d.note ? '<aside class="note">' + rich(d.note) + "</aside>" : "") +
      "</article>";
  }

  /* --------------------------------------------------------------- wiring */

  function layoutGroups() {
    var y = window.scrollY;
    FOLDS.forEach(function (g) {
      g.__top = g.getBoundingClientRect().top + y;
    });
    var head = document.querySelector(".site-head");
    var bar = document.querySelector(".quickbar");
    HEAD_H = head ? head.offsetHeight : 62;
    BAR_H = bar ? bar.offsetHeight : 0;
  }

  function stickOffset() {
    return HEAD_H + BAR_H + 8;
  }

  function anchorEl(key) {
    if (!key) return null;
    var el = document.getElementById(key) ||
      document.getElementById("e-" + key) ||
      app.querySelector('[data-anchor="' + key + '"]');
    if (el) return el;
    // 원문자(#macro/⑥)로도 섹션을 가리킬 수 있게
    if (key.length === 1 && CIRCLE.indexOf(key) >= 0) {
      var nos = app.querySelectorAll(".fold-no");
      for (var i = 0; i < nos.length; i++) {
        if (plain(nos[i].textContent) === key) return nos[i].closest(".fold") || nos[i];
      }
    }
    return null;
  }

  function setHash(anchor) {
    if (!anchor || !currentKey) return;
    var key = anchor.indexOf("e-") === 0 ? anchor.slice(2) : anchor;
    try {
      history.replaceState(null, "", "#" + currentKey + "/" + key);
    } catch (e) { /* noop */ }
  }

  function flash(el) {
    if (!el) return;
    el.classList.add("is-flash");
    window.setTimeout(function () { el.classList.remove("is-flash"); }, 1500);
  }

  function toggle(id, force) {
    var el = document.getElementById(id);
    if (!el || !el.classList.contains("fold")) return;
    var open = force === undefined ? !el.classList.contains("is-open") : !!force;
    el.classList.toggle("is-open", open);
    STATE.open[id] = open;
    var btn = el.querySelector(".fold-btn");
    if (btn) btn.setAttribute("aria-expanded", open ? "true" : "false");
    layoutGroups();
  }

  function expandAll(open) {
    FOLDS.forEach(function (g) {
      if (g.hidden) return;
      toggle(g.id, open);
    });
    layoutGroups();
  }

  function jumpTo(target, opts) {
    opts = opts || {};
    var el = typeof target === "string" ? anchorEl(target) : target;
    if (!el) return false;

    var fold = el.closest ? el.closest(".fold") : null;
    if (fold) {
      if (fold.hidden) setFilter("all", { keep: true });
      if (!fold.classList.contains("is-open")) toggle(fold.id, true);
    }

    layoutGroups();
    var top = el.getBoundingClientRect().top + window.scrollY - stickOffset();
    window.scrollTo({
      top: Math.max(0, Math.round(top)),
      behavior: opts.instant || !motionOK() ? "auto" : "smooth"
    });
    if (!opts.quiet) flash(element_is_entry(el) ? el : fold || el);
    if (opts.hash !== false) setHash(el.id || el.getAttribute("data-anchor"));
    // 목적지의 칩이 가로로 가려져 있으면 보이게 데려온다.
    if (fold) revealChip(fold.id);
    return true;
  }

  function revealChip(id) {
    var chip = app.querySelector('.chip[data-jump="' + id + '"]');
    var box = chip && chip.parentNode;
    if (!chip || !box) return;
    if (chip.hidden) return;
    var left = box.scrollLeft, right = left + box.clientWidth;
    if (chip.offsetLeft < left || chip.offsetLeft + chip.offsetWidth > right) {
      box.scrollTo({ left: Math.max(0, chip.offsetLeft - 24), behavior: motionOK() ? "smooth" : "auto" });
    }
  }

  function element_is_entry(el) {
    return el.classList && el.classList.contains("entry");
  }

  function setFilter(tag, opts) {
    opts = opts || {};
    STATE.filter = tag;
    STATE.filterOn = tag !== "all";
    each(app.querySelectorAll(".fold"), function (g) {
      var t = g.getAttribute("data-tag");
      g.hidden = !!t && STATE.filterOn && t !== tag;
    });
    each(app.querySelectorAll(".chip[data-jump]"), function (chip) {
      var g = document.getElementById(chip.getAttribute("data-jump"));
      chip.hidden = !!(g && g.hidden);
    });
    each(app.querySelectorAll("[data-filter]"), function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-filter") === tag ? "true" : "false");
    });
    layoutGroups();
    if (CHIP_UPD) CHIP_UPD();
    if (!opts.keep) {
      var first = FOLDS.filter(function (g) { return !g.hidden; })[0];
      if (first) jumpTo(first, { hash: false, quiet: true });
    }
  }

  // 상단 요약표 — 종목 행을 누르면 본문 항목으로 점프하고 자동으로 펼쳐진다.
  function wireSummaryTable() {
    // 판정·종목 열을 가진 표를 찾는다(첫 표가 요약표가 아닐 수 있다).
    var tbl = null, heads = [], vIdx = -1, aIdx = -1;
    each(app.querySelectorAll(".tbl table"), function (cand) {
      if (tbl) return;
      var hs = Array.prototype.map.call(cand.querySelectorAll("thead th"), function (th) {
        return plain(th.textContent);
      });
      var v = hs.indexOf("판정"), a = -1;
      hs.forEach(function (h, i) { if (a < 0 && (h === "종목" || h === "자산")) a = i; });
      if (v >= 0 && a >= 0) { tbl = cand; heads = hs; vIdx = v; aIdx = a; }
    });
    if (!tbl) return;

    var linked = 0;
    each(tbl.querySelectorAll("tbody tr"), function (tr) {
      var cells = tr.children;
      if (cells.length <= aIdx) return;
      var cellText = plain(cells[aIdx].textContent);
      var codes = cellText.match(/[A-Z][A-Z0-9.]{1,5}/g) || [];
      var hit = null;
      for (var i = 0; i < codes.length && !hit; i++) hit = SYMS[codes[i]] || null;
      if (!hit) {
        // 티커가 없는 행(한국 종목 등)은 이름으로 본문 항목을 찾는다.
        var all = app.querySelectorAll(".entry");
        for (var j = 0; j < all.length && !hit; j++) {
          var h3 = all[j].querySelector("h3");
          if (!h3) continue;
          var h3t = plain(h3.textContent);
          var nm = h3t.split("—")[0].trim();
          if ((nm && cellText.indexOf(nm) === 0) || (cellText && h3t.indexOf(cellText) >= 0)) hit = all[j];
        }
      }
      if (!hit) {
        // 항목 단위가 없으면 그 종목을 다룬 섹션으로 보낸다.
        var folds = app.querySelectorAll(".fold");
        var tok = cellText.split(/\s+/)[0];
        for (var k = 0; k < folds.length && !hit; k++) {
          var ft = plain((folds[k].querySelector(".fold-title") || {}).textContent || "");
          if (!ft) continue;
          if (codes.some(function (c) { return ft.indexOf(c) >= 0; }) ||
              (cellText && ft.indexOf(cellText) >= 0) ||
              (tok && tok.length >= 2 && ft.indexOf(tok) >= 0)) hit = folds[k];
        }
      }
      if (!hit) return;
      var isFold = hit.classList && hit.classList.contains("fold");
      var label = isFold ? plain(hit.querySelector(".fold-title").textContent)
        : (hit.querySelector("h3") ? plain(hit.querySelector("h3").textContent) : cellText);
      tr.classList.add("is-jump");
      tr.tabIndex = 0;
      tr.setAttribute("role", "link");
      tr.setAttribute("aria-label", label + " 본문으로 이동");
      tr.addEventListener("click", function () { jumpTo(hit); });
      tr.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
          e.preventDefault();
          jumpTo(hit);
        }
      });
      linked++;
    });
    var fig = tbl.closest ? tbl.closest(".tbl") : null;
    if (linked && fig && fig.parentNode) {
      var hint = document.createElement("p");
      hint.className = "tbl-hint";
      hint.textContent = "종목 행을 누르면 해당 본문으로 바로 갑니다";
      fig.parentNode.insertBefore(hint, fig);
    }
  }

  function spy() {
    var chips = app.querySelectorAll(".chip[data-jump]");
    if (!chips.length) return;
    var line = window.scrollY + stickOffset() + 40;
    var cur = null;
    for (var i = 0; i < FOLDS.length; i++) {
      var g = FOLDS[i];
      if (g.hidden) continue;
      if (g.__top <= line) cur = g; else break;
    }
    var id = cur ? cur.id : "";
    each(chips, function (chip) {
      var on = chip.getAttribute("data-jump") === id;
      if (on) chip.setAttribute("aria-current", "true");
      else chip.removeAttribute("aria-current");
    });
    var bar = document.querySelector(".quickbar");
    if (bar) bar.classList.toggle("is-stuck", bar.getBoundingClientRect().top <= HEAD_H + 0.5);
  }

  function wire(view) {
    FOLDS = Array.prototype.slice.call(app.querySelectorAll(".fold"));
    SYMS = {};
    each(app.querySelectorAll(".entry[data-sym]"), function (li) {
      li.getAttribute("data-sym").split(/\s+/).forEach(function (k) {
        if (k && !SYMS[k]) SYMS[k] = li;
      });
    });
    if (view === "companies") setFilter(STATE.filter, { keep: true });
    if (view === "companies" || view === "macro") wireSummaryTable();
    wireChips();
    layoutGroups();
    spy();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { layoutGroups(); wireChips(); });
    }
  }

  // 칩 줄 양끝의 여운 — 더 있다는 것을 흐리게 표시한다.
  var CHIP_UPD = null;

  function wireChips() {
    var box = app.querySelector(".qb-chips");
    if (!box) return;
    var upd = function () {
      var max = box.scrollWidth - box.clientWidth;
      box.classList.toggle("is-more", max > 6 && box.scrollLeft < max - 6);
      box.classList.toggle("is-less", box.scrollLeft > 6);
    };
    box.addEventListener("scroll", upd, { passive: true });
    CHIP_UPD = upd;
    upd();
    window.setTimeout(upd, 80);
  }

  /* --------------------------------------------------------------- routing */

  function render(key) {
    var route = ROUTES[key] || ROUTES.world;
    var data = D[route.view];
    if (!data) {
      app.innerHTML = '<div class="loading"><p>레터를 찾지 못했습니다.</p></div>';
      return;
    }
    USED_IDS = {};
    app.innerHTML = route.view === "world" ? viewWorld(data)
      : route.view === "macro" ? viewEssay(data, "macro", macroGroups(data))
        : viewCompanies(data);
    document.title = TITLES[route.view] || TITLES.world;
    currentKey = route.nav;
    setNav(route.nav);
    wire(route.view);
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

  function parseHash() {
    var raw = (location.hash || "").replace(/^#\/?/, "");
    var parts = raw.split("/");
    return { key: (parts[0] || "").toLowerCase(), anchor: parts.slice(1).join("/") || "" };
  }

  function route() {
    var h = parseHash();
    var key = h.key;
    if (!key || !ROUTES[key]) {
      history.replaceState(null, "", "#world");
      key = "world";
    } else if (ROUTES[key].nav !== key) {
      history.replaceState(null, "", "#" + ROUTES[key].nav + (h.anchor ? "/" + h.anchor : ""));
      key = ROUTES[key].nav;
    }
    var fresh = key !== currentKey;
    if (fresh) render(key);
    if (h.anchor) {
      var apply = function () { jumpTo(h.anchor, { hash: false, instant: fresh }); };
      if (fresh) window.requestAnimationFrame(apply);
      else apply();
    } else if (!fresh) {
      // 탭을 다시 누르면 맨 위로
      window.scrollTo({ top: 0, behavior: motionOK() ? "smooth" : "auto" });
    }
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
  function onScroll() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () {
      progress();
      spy();
      var top = document.getElementById("to-top");
      if (top) top.classList.toggle("is-on", window.scrollY > 620);
      ticking = false;
    });
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", function () {
    layoutGroups();
    onScroll();
  }, { passive: true });

  app.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var foldBtn = t.closest("[data-fold]");
    if (foldBtn) { toggle(foldBtn.getAttribute("data-fold")); return; }
    var jump = t.closest("[data-jump]");
    if (jump) {
      jumpTo(jump.getAttribute("data-jump"));
      var box = jump.parentNode;
      if (box && box.scrollWidth > box.clientWidth) {
        box.scrollTo({ left: Math.max(0, jump.offsetLeft - 24), behavior: motionOK() ? "smooth" : "auto" });
      }
      return;
    }
    var act = t.closest("[data-act]");
    if (act) { expandAll(act.getAttribute("data-act") === "expand"); return; }
    var flt = t.closest("[data-filter]");
    if (flt) { setFilter(flt.getAttribute("data-filter")); return; }
  });

  var toTop = document.getElementById("to-top");
  if (toTop) {
    toTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: motionOK() ? "smooth" : "auto" });
      var brand = document.querySelector(".brand");
      if (brand) brand.focus({ preventScroll: true });
    });
  }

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
