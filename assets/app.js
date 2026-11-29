/* ==========================================================================
   10X Research Desk — data-driven static SPA (no build step)
   Data contract: data/*.json  ·  Renderer: this file only
   ========================================================================== */
(function () {
  "use strict";

  var FILES = ["meta", "briefing", "memos", "ledger", "playbook", "scorecard", "frontier", "screener", "rally", "conviction"];
  var D = {};
  var app = document.getElementById("app");
  var state = {
    view: "overview",
    memoIdx: 0,
    alloc: "proposal",
    filter: "all",
    frontierIdx: 0,
    screenerIdx: 0
  };

  /* ---------------------------------------------------------------- utils */

  function md(s) {
    if (s === null || s === undefined) return "";
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
  }

  // md() escapes by default; this variant allows the small inline tags the
  // data files are allowed to use (<b>, <br>, <small>…).
  function rich(s) {
    if (s === null || s === undefined) return "";
    return String(s)
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    try {
      return new Intl.DateTimeFormat("en-GB", {
        day: "2-digit", month: "short", year: "numeric",
        hour: "2-digit", minute: "2-digit",
        timeZone: "Asia/Seoul", hour12: false
      }).format(d).replace(",", "") + " KST";
    } catch (e) {
      return iso;
    }
  }

  function esc(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  // Text colour that stays readable on a given segment background.
  function segInk(hex) {
    var h = String(hex || "#333").replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var r = parseInt(h.substr(0, 2), 16) || 0,
      g = parseInt(h.substr(2, 2), 16) || 0,
      b = parseInt(h.substr(4, 2), 16) || 0;
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150 ? "#0a0b0d" : "#eef1ee";
  }

  /* --------------------------------------------------------------- blocks */

  function blockTable(b) {
    var align = b.align || [];
    var head = b.columns.map(function (c, i) {
      return '<th class="' + (align[i] === "r" ? "num" : "") + '">' + esc(c) + "</th>";
    }).join("");
    var body = b.rows.map(function (r) {
      var cells = r.map(function (c, i) {
        var cls = [];
        if (align[i] === "r") cls.push("num");
        var tag = (i === 0 && b.rowhead !== false) ? "th" : "td";
        return "<" + tag + ' class="' + cls.join(" ") + '">' + rich(c) + "</" + tag + ">";
      }).join("");
      return "<tr>" + cells + "</tr>";
    }).join("");
    return '<div class="tw"><table><thead><tr>' + head + "</tr></thead><tbody>" + body + "</tbody></table>" +
      (b.note ? '<div class="t-note">' + rich(b.note) + "</div>" : "") + "</div>";
  }

  function blockKv(b) {
    var rows = b.rows.map(function (r) {
      return '<div class="kpi"><span class="k">' + rich(r[0]) + '</span><span class="v">' + rich(r[1]) +
        (r[2] ? "<small>" + rich(r[2]) + "</small>" : "") + "</span></div>";
    }).join("");
    return '<div class="kpi-list">' + rows + "</div>";
  }

  function blockList(b) {
    var tag = b.ordered ? "ol" : "ul";
    var cls = "clean" + (b.ordered ? "" : "") + (b.check ? " check" : "");
    var items = b.items.map(function (it) { return "<li>" + rich(it) + "</li>"; }).join("");
    return "<" + tag + ' class="' + cls + '">' + items + "</" + tag + ">";
  }

  function blockCards(b) {
    var cls = "grid " + (b.columns === 2 ? "g-2" : b.columns === 4 ? "g-4" : "g-3");
    var items = b.items.map(function (c) {
      return '<div class="watch">' +
        (c.tag ? '<span class="tag ' + (c.tone || "") + '">' + rich(c.tag) + "</span>" : "") +
        (c.title ? "<h4>" + rich(c.title) + "</h4>" : "") +
        (c.body ? "<p>" + rich(c.body) + "</p>" : "") +
        (c.foot ? '<span class="foot">' + rich(c.foot) + "</span>" : "") +
        "</div>";
    }).join("");
    return '<div class="' + cls + '">' + items + "</div>";
  }

  function blockCallout(b) {
    return '<div class="callout ' + (b.tone || "") + '">' +
      (b.title ? '<span class="ct">' + rich(b.title) + "</span>" : "") +
      rich(b.body) + "</div>";
  }

  function blockProse(b) {
    return '<div class="prose">' + b.paragraphs.map(function (p) { return "<p>" + rich(p) + "</p>"; }).join("") + "</div>";
  }

  function renderBlock(b) {
    switch (b.type) {
      case "table": return blockTable(b);
      case "kv": return blockKv(b);
      case "list": return blockList(b);
      case "cards": return blockCards(b);
      case "callout": return blockCallout(b);
      case "prose": return blockProse(b);
      case "raw": return b.html || "";
      default: return "";
    }
  }

  function sectionHead(num, title, aside) {
    return '<div class="sec-head"><span class="num">' + esc(num) + "</span><h2>" + esc(title) + "</h2>" +
      (aside ? '<span class="aside">' + esc(aside) + "</span>" : "") + "</div>";
  }

  function blocksToSections(blocks) {
    return blocks.map(function (b) {
      if (b.type === "section") {
        var inner = (b.blocks || []).map(renderBlock).join("");
        return '<section class="sec">' + sectionHead(b.num || "", b.title || "", b.aside) +
          '<div class="stack">' + inner + "</div></section>";
      }
      return renderBlock(b);
    }).join("");
  }

  /* -------------------------------------------------------------- overview */

  var TICKET_TONE = { buy: "hot", wait: "wait", warn: "drop" };

  // Action Ticket — 브리핑 최상단. 지수 등락보다 먼저 보여야 하는 세 줄.
  function actionTicket(b) {
    var t = b.actionTicket;
    if (!t) return "";
    var rows = (t.items || []).map(function (it) {
      return '<div class="tk-row ' + (TICKET_TONE[it.kind] || "") + '">' +
        '<span class="tk-kind">' + esc(it.label || it.kind) + "</span>" +
        '<div class="tk-body"><b>' + rich(it.title || "") + "</b>" +
        (it.body ? "<p>" + rich(it.body) + "</p>" : "") + "</div></div>";
    }).join("");
    return '<section class="sec"><div class="card ticket">' +
      '<div class="tk-head"><div><span class="mono tiny muted">' + esc(t.label || "") + "</span>" +
      '<div class="tk-q">' + rich(t.question || "") + "</div></div>" +
      '<span class="pill ' + esc(t.tone || "wait") + ' dot tk-verdict">' + esc(t.verdict || "—") + "</span></div>" +
      '<div class="tk-rows">' + rows + "</div>" +
      (t.note ? '<p class="tiny muted" style="margin:14px 0 0;line-height:1.7">' + rich(t.note) + "</p>" : "") +
      "</div></section>";
  }

  // 확신 자산의 실물 선행지표 — 재무제표 이전에 움직이는 것.
  function leadingIndicators(b) {
    var L = b.leadingIndicators;
    if (!L) return "";
    var tone = function (v) {
      var s = String(v || "");
      if (s.indexOf("무효화") >= 0) return "drop";
      if (s.indexOf("경계") >= 0) return "wait";
      if (s.indexOf("대기") >= 0 || s.indexOf("관찰") >= 0) return "";
      return "";
    };
    var rows = (L.rows || []).map(function (r) {
      return "<tr><td>" + rich(r[0]) + '</td><td style="color:var(--ink-2)">' + rich(r[1]) + "</td>" +
        '<td class="mono" style="font-size:11.5px">' + rich(r[2]) + "</td>" +
        '<td><span class="pill ' + tone(r[3]) + ' dot">' + esc(r[3]) + "</span></td></tr>";
    }).join("");
    return '<section class="sec">' + sectionHead("00b", L.label || "실물 선행지표", L.asof || "") +
      '<div class="tw"><table><thead><tr>' + (L.columns || []).map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") +
      "</tr></thead><tbody>" + rows + "</tbody></table>" +
      (L.note ? '<div class="t-note">' + rich(L.note) + "</div>" : "") + "</div></section>";
  }


  function viewOverview() {
    var b = D.briefing, m = D.meta;
    var idx = b.index || {};

    var stats = (b.stats || []).map(function (s) {
      return '<div class="stat ' + (s.tone || "") + '"><span class="k">' + esc(s.k) + "</span>" +
        '<span class="v">' + rich(s.v) + "</span>" + (s.n ? '<span class="n">' + rich(s.n) + "</span>" : "") + "</div>";
    }).join("");

    var pct = Math.max(2, Math.min(100, (idx.target / idx.scale) * 100));
    var idxCard = '<div class="card index-card">' +
      '<div class="index-top">' +
      '<div><span class="k mono" style="font-size:10px;letter-spacing:.16em;color:var(--ink-3)">' + esc(idx.label) + "</span>" +
      '<div class="index-big">' + esc(idx.base) + '<span>→</span>' + esc(idx.target) + "</div></div>" +
      '<div class="index-cap">' + rich(idx.caption) + "</div></div>" +
      '<div class="bar-track"><div class="bar-fill" style="width:' + pct.toFixed(1) + '%"></div></div>' +
      '<div class="ticks">' + (idx.ticks || []).map(function (t) { return "<span>" + esc(t) + "</span>"; }).join("") + "</div>" +
      '<div class="bar-legend">' + (idx.legend || []).map(function (l) {
        return "<span><i style=\"background:" + esc(l.color) + "\"></i>" + rich(l.text) + "</span>";
      }).join("") + "</div></div>";

    // allocation
    var allocSet = (b.allocation && b.allocation[state.alloc]) || { rows: [] };
    var total = allocSet.rows.reduce(function (a, r) { return a + (r.weight || 0); }, 0) || 1;
    var segs = allocSet.rows.map(function (r) {
      var w = (r.weight / total) * 100;
      return '<div class="alloc-seg" style="width:' + w.toFixed(2) + "%;background:" + esc(r.color) + ";color:" + segInk(r.color) + '" title="' + esc(r.name) + " " + r.weight + '%">' +
        (w > 11 ? r.weight + "%" : "") + "</div>";
    }).join("");
    var rows = allocSet.rows.map(function (r) {
      return '<div class="alloc-row"><span class="sw" style="background:' + esc(r.color) + '"></span>' +
        '<span class="nm">' + rich(r.name) + (r.note ? "<small>" + rich(r.note) + "</small>" : "") + "</span>" +
        '<span class="wt">' + r.weight + "%</span></div>";
    }).join("");
    var allocTabs = Object.keys(b.allocation || {}).map(function (key) {
      var a = b.allocation[key];
      return '<button type="button" data-act="alloc" data-val="' + esc(key) + '" aria-pressed="' +
        (state.alloc === key) + '">' + esc(a.label) + "</button>";
    }).join("");

    var allocCard = '<div class="card">' +
      '<div class="row" style="justify-content:space-between;margin-bottom:14px">' +
      '<div class="seg-tabs" role="group" aria-label="배분안">' + allocTabs + "</div>" +
      '<span class="mono tiny muted">' + esc(allocSet.kind || "") + "</span></div>" +
      '<div class="alloc-bar">' + segs + "</div>" +
      '<div class="alloc-rows">' + rows + "</div>" +
      (allocSet.note ? '<p class="tiny muted" style="margin:14px 0 0">' + rich(allocSet.note) + "</p>" : "") +
      "</div>";

    var watch = (b.watch || []).map(function (w) {
      return '<div class="watch"><span class="tag ' + (w.tone || "") + '">' + esc(w.tag) + "</span>" +
        "<h4>" + rich(w.title) + "</h4><p>" + rich(w.body) + "</p>" +
        '<span class="foot">' + rich(w.foot) + "</span></div>";
    }).join("");

    var tape = b.tape ? blockTable({
      columns: ["지표", "값", "변화", "기준"],
      rows: b.tape.rows,
      align: ["l", "r", "r", "l"],
      note: b.tape.note
    }) : "";

    var notes = (b.notes || []).map(function (n, i) {
      return '<div class="callout ' + (n.tone || "quiet") + '">' +
        (n.title ? '<span class="ct">' + rich(n.title) + "</span>" : "") + rich(n.body) + "</div>";
    }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(b.eyebrow) + "</p>" +
      '<h1 class="display">' + b.headline + "</h1>" +
      '<p class="lede">' + rich(b.lede) + "</p>" +
      actionTicket(b) +
      leadingIndicators(b) +
      '<section class="sec"><div class="stats">' + stats + "</div></section>" +
      gaugeTeaser() +
      '<section class="sec">' + idxCard + "</section>" +
      '<section class="sec">' + sectionHead("01", "배분 구조", "Allocation · weight only") +
      '<div class="stack">' + allocCard + "</div></section>" +
      '<section class="sec">' + sectionHead("02", "핵심 추적 변수", "Watch · " + (b.watch || []).length + " items") +
      '<div class="grid g-2">' + watch + "</div></section>" +
      '<section class="sec">' + sectionHead("03", "거시 테이프", b.tape ? b.tape.asof : "") + tape + "</section>" +
      (notes ? '<section class="sec">' + sectionHead("04", "데스크 노트", "Notes") + '<div class="stack">' + notes + "</div></section>" : "") +
      "</div>";
  }

  /* ----------------------------------------------------------------- rally */

  /* ------------------------------------------------------------- conviction */

  // 3대 렌즈 보드. 이 사이트의 본체 — 스크리너(레이더)는 아래 보조 탭이다.
  function convictionCard(c) {
    var ev = (c.evidence || []).map(function (e) {
      var mark = e.ok === true ? "✅" : (e.ok === false ? "⬜" : "•");
      return '<span class="km"><span class="k">' + mark + " " + esc(e.k) + '</span><span class="v">' + esc(e.v) + "</span></span>";
    }).join("");
    var inval = (c.invalidation || []).map(function (x) { return "<li>" + rich(x) + "</li>"; }).join("");
    return '<article class="cand cv-card">' +
      '<div class="cand-head">' +
      '<div class="cand-name"><b>' + rich(c.name) + "</b><small>" + esc(c.ticker) + " · " + esc(c.exchange) + " · " + esc(c.lens) + "</small></div>" +
      '<span class="pill ' + esc(c.tone || "wait") + ' dot">' + esc(c.status) + "</span>" +
      '<div class="cand-score"><b>' + c.score + "</b><span>확신 / 100</span></div></div>" +
      '<p class="cand-oneline">' + rich(c.headline) + "</p>" +
      '<div class="cv-grid">' +
      '<div class="cv-block"><h5>① 불가역 논리</h5><p>' + rich(c.logic) + "</p></div>" +
      '<div class="cv-block"><h5>② 월가의 오해</h5><p>' + rich(c.misread) + "</p></div>" +
      '<div class="cv-block"><h5>③ 하방 방어</h5><p>' + rich(c.downside) + "</p></div>" +
      '<div class="cv-block"><h5>④ 실물 선행 증거</h5><p class="tiny muted">매출보다 먼저 움직이는 것</p></div>' +
      "</div>" +
      '<div class="km-row cv-ev">' + ev + "</div>" +
      '<div class="res-inval"><h5>무효화(구조)</h5><ul>' + inval + "</ul></div>" +
      '<p class="cand-verdict"><b>오늘의 판단:</b> ' + rich(c.stance) + "</p>" +
      (c.price ? '<p class="mono tiny muted" style="margin:8px 0 0">' + esc(c.price) + "</p>" : "") +
      "</article>";
  }

  function viewConviction() {
    var C = D.conviction;
    if (!C) return '<div class="view"><p class="muted">확신 보드 데이터가 아직 없다.</p></div>';
    var stats = (C.stats || []).map(function (s) {
      return '<div class="stat ' + (s.tone || "") + '"><span class="k">' + esc(s.k) + '</span><span class="v">' + rich(s.v) + "</span>" +
        (s.n ? '<span class="n">' + rich(s.n) + "</span>" : "") + "</div>";
    }).join("");

    var lenses = (C.lenses || []).map(function (l) {
      return '<div class="watch lens-card"><span class="tag hot">' + esc(l.n + " · " + l.archetype) + "</span>" +
        "<h4>" + rich(l.name) + "</h4>" +
        '<p class="cv-oneline">' + rich(l.oneLiner) + "</p>" +
        '<p class="tiny" style="color:var(--ink-3);line-height:1.7">' + rich(l.structure) + "</p>" +
        '<div class="lens-row"><span class="mono tiny muted">시장이 틀린 지점</span><p class="tiny">' + rich(l.marketWrong) + "</p></div>" +
        '<div class="lens-row"><span class="mono tiny muted">선행 증거</span><p class="tiny">' + l.leading.map(esc).join(" · ") + "</p></div>" +
        '<div class="lens-row"><span class="mono tiny muted">하방</span><p class="tiny">' + rich(l.downside) + "</p></div></div>";
    }).join("");

    var cases = '<div class="tw"><table><thead><tr><th>연도</th><th>자산</th><th>그때 재무</th><th>시장의 말</th><th>결과</th><th>시스템 판정</th></tr></thead><tbody>' +
      (C.cases || []).map(function (c) {
        return "<tr><td class=\"mono\">" + esc(c.year) + "</td><td><b>" + esc(c.asset) + "</b></td>" +
          '<td style="font-size:11.5px;color:var(--ink-2)">' + rich(c.then) + "</td>" +
          '<td style="font-size:11.5px;color:var(--ink-3)">' + rich(c.market) + "</td>" +
          '<td style="font-size:11.5px">' + rich(c.result) + "</td>" +
          '<td style="font-size:11.5px;color:var(--ink-2)">' + rich(c.verdict) + "</td></tr>";
      }).join("") + "</tbody></table><div class=\"t-note\">교훈 — " +
      (C.cases || []).map(function (c) { return esc(c.year + " " + c.asset + ": " + c.lesson); }).join(" / ") + "</div></div>";

    var board = (C.board || []).map(convictionCard).join("");
    var excluded = (C.excluded || []).length
      ? '<div class="callout quiet"><span class="ct">확신 보드에 올리지 않은 것</span><b>' + C.excluded.map(esc).join(" · ") + "</b><br>" + rich(C.excludedNote || "") + "</div>"
      : "";
    var policy = (C.policy || []).length
      ? '<div class="callout"><span class="ct">베팅·청산 규칙</span>' + blockList({ ordered: true, items: C.policy }) + "</div>"
      : "";

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(C.eyebrow) + " · " + esc(C.asOf) + "</p>" +
      '<h1 class="display">' + C.headline + "</h1>" +
      '<p class="lede">' + rich(C.lede) + "</p>" +
      '<section class="sec"><div class="stats">' + stats + "</div>" +
      (C.rule ? '<p class="mono tiny muted" style="margin:10px 0 0">' + esc(C.rule) + "</p>" : "") + "</section>" +
      '<section class="sec">' + sectionHead("01", "3대 발굴 렌즈", "구조가 먼저 꺾인다") +
      '<div class="grid g-3">' + lenses + "</div></section>" +
      '<section class="sec">' + sectionHead("02", "확신 보드", "4요소를 통과한 자산만") +
      '<div class="stack">' + board + "</div>" + excluded + "</section>" +
      '<section class="sec">' + sectionHead("03", "사례 복기", "2015 BTC · 2021 PLTR · 2024 SNDK") + cases + "</section>" +
      '<section class="sec">' + sectionHead("04", "규칙", "Sizing · Exit") + policy + "</section>" +
      (C.footnote ? '<p class="tiny muted" style="margin-top:18px">' + rich(C.footnote) + "</p>" : "") +
      "</div>";
  }

  /* ----------------------------------------------------------------- rally */

  var VERDICT_PILL = { "유지": "active", "경계": "wait", "무효화": "drop" };

  function verdictPill(v) {
    return '<span class="pill ' + (VERDICT_PILL[v] || "") + ' dot">' + esc(v || "—") + "</span>";
  }

  // Compact 5-gauge strip shown on the Briefing page.
  function gaugeTeaser() {
    var R = D.rally;
    if (!R || !(R.gauges || []).length) return "";
    var v = R.verdict || {};
    var rows = R.gauges.map(function (g) {
      return '<div class="kpi"><span class="k">' + esc(g.n + " " + g.name) + '</span><span class="v">' +
        verdictPill(g.verdict) + '<small style="display:inline;margin-left:6px">' + rich(g.action || g.threshold) + "</small></span></div>";
    }).join("");
    return '<section class="sec">' +
      sectionHead("00", "2차 랠리 5대 계기판", "Relay verdict · " + (v.label || "")) +
      '<div class="card"><div class="row" style="justify-content:space-between;margin-bottom:12px">' +
      '<span class="mono" style="font-size:10px;letter-spacing:.16em;color:var(--ink-3)">' + esc(R.updatedLabel || "") + "</span>" +
      '<a class="pill active" href="#rally">가설 전체 보기 →</a></div>' +
      '<div class="kpi-list">' + rows + "</div>" +
      (v.note ? '<p class="tiny muted" style="margin:14px 0 0">' + rich(v.note) + "</p>" : "") +
      "</div></section>";
  }

  function rallyLegCard(leg) {
    var names = (leg.names || []).map(function (n) {
      var km = [
        { k: "밸류", v: n.per },
        { k: "지표", v: n.eps }
      ].map(function (m) {
        return '<span class="km"><span class="k">' + esc(m.k) + '</span><span class="v">' + rich(m.v) + "</span></span>";
      }).join("");
      var facts = (n.evidence || []).map(function (f) { return "<li>" + rich(f) + "</li>"; }).join("");
      return '<article class="cand">' +
        '<div class="cand-head">' +
        '<div class="cand-name"><b>' + rich(n.name) + "</b><small>" + esc(n.ticker) + " · " + esc(n.exchange) + " · " + esc(n.weight) + "</small>" +
        '<span class="n-price">' + esc(n.price) + "</span></div>" +
        "</div>" +
        '<div class="km-row">' + km + "</div>" +
        '<ul class="cand-facts">' + facts + "</ul>" +
        '<div class="res"><h5>진입 조건</h5><ul><li>' + rich(n.entry) + "</li></ul></div>" +
        '<div class="res-inval"><h5>무효화선</h5><ul><li>' + rich(n.invalidation) + "</li></ul></div>" +
        (n.why ? '<p class="cand-verdict"><b>왜 이 종목:</b> ' + rich(n.why) + "</p>" : "") +
        "</article>";
    }).join("");

    return '<div class="card" style="margin-bottom:18px">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:8px;flex-wrap:wrap">' +
      '<b style="font-size:16px;letter-spacing:-.02em">' + rich(leg.label) + "</b>" +
      '<span class="mono tiny muted">' + esc(leg.window) + " · 비중 " + esc(leg.weight) + "</span></div>" +
      (leg.note ? '<p class="tiny" style="margin:0 0 14px;color:var(--ink-3);line-height:1.7">' + rich(leg.note) + "</p>" : "") +
      '<div class="stack">' + names + "</div>" +
      (leg.excluded ? '<p class="tiny muted" style="margin:14px 0 0;line-height:1.7">' + rich(leg.excluded) + "</p>" : "") +
      "</div>";
  }

  function viewRally() {
    var R = D.rally;
    if (!R) return '<div class="view"><p class="muted">2차 랠리 가설 데이터가 아직 없다.</p></div>';
    var v = R.verdict || {};

    var stats = (R.stats || []).map(function (s) {
      return '<div class="stat ' + (s.tone || "") + '"><span class="k">' + esc(s.k) + "</span>" +
        '<span class="v">' + rich(s.v) + "</span>" + (s.n ? '<span class="n">' + rich(s.n) + "</span>" : "") + "</div>";
    }).join("");

    var gaugeCards = (R.gauges || []).map(function (g) {
      function row(label, body, sub) {
        return '<div class="g-row"><span class="g-k mono">' + label + '</span>' +
          '<div class="g-v">' + body + (sub ? '<span class="g-next">' + sub + "</span>" : "") + "</div></div>";
      }
      return '<div class="card g-card">' +
        '<div class="g-head"><b>' + esc(g.n + " " + g.name) + "</b>" +
        '<span class="mono tiny muted">' + esc(g.metric) + "</span>" + verdictPill(g.verdict) + "</div>" +
        row("실측", rich(g.current)) +
        row("임계", rich(g.threshold)) +
        row("액션", rich(g.action || ""), g.next ? "다음: " + rich(g.next) : "") +
        "</div>";
    }).join("");

    var gaugeTable = '<div class="stack">' + gaugeCards + "</div>" +
      '<p class="tiny muted" style="margin:12px 2px 0">판정 3단 — <b>유지</b>(가설 그대로) / <b>경계</b>(방향 미확인·조건부) / <b>무효화</b>(해당 가설 폐기). 3개 이상 무효화면 신규 진입 중단·현금 확대.</p>';

    var stageTable = blockTable({
      columns: ["구간", "시기", "시장 상태", "그 국면에서 이기는 자산", "우리 실행 비중"],
      rows: (R.stages || []).map(function (s) { return ["**" + s.stage + "**", s.window, s.state, s.winner, s.weights]; }),
      note: "‘이기는 자산’은 확률 판단, ‘실행 비중’은 주식 슬리브 100% 기준 + 현금 별도."
    });

    var allocTable = blockTable({
      columns: ["다리", "0단계", "1단계", "2단계", "메모"],
      rows: (R.legAllocation || []).map(function (r) { return ["**" + r.leg + "**", r.to0, r.to1, r.to2, r.note]; }),
      note: "0단계는 지금~2027-01, 1단계는 2027-01~06, 2단계는 2027-07~2028-06. A는 2027-06-30에 하드 만료된다."
    });

    var rules = '<div class="callout quiet"><span class="ct">릴레이 규칙 (기계적 집행)</span>' +
      blockList({ ordered: true, items: R.relayRules || [] }) + "</div>";

    var legs = (R.legs || []).map(rallyLegCard).join("");

    var next = (R.nextChecks || []).length ? '<section class="sec">' +
      sectionHead("NEXT", "다음 확인 일정", "판정일") +
      '<div class="tl">' + R.nextChecks.map(function (c) { return '<div class="tl-item"><div class="t">' + rich(c) + "</div></div>"; }).join("") + "</div></section>" : "";

    var sources = (R.sources || []).length ? '<section class="sec">' +
      sectionHead("SRC", "출처", "Primary sources first") +
      R.sources.map(function (g) {
        return '<details class="src-group"><summary>' + esc(g.group) + '</summary><div class="src-list">' +
          g.items.map(function (it) {
            if (it.url) return '<a href="' + esc(it.url) + '" target="_blank" rel="noopener noreferrer">' + esc(it.label) + "</a>";
            return '<span class="plain">' + esc(it.label) + "</span>";
          }).join("") + "</div></details>";
      }).join("") + "</section>" : "";

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(R.eyebrow) + " · " + esc(R.updatedLabel || "") + "</p>" +
      '<h1 class="display">' + R.headline + "</h1>" +
      '<p class="lede">' + rich(R.lede) + "</p>" +
      '<section class="sec"><div class="stats">' + stats + "</div></section>" +
      '<section class="sec"><div class="callout" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">' +
      '<span class="ct" style="margin:0">오늘의 종합 판정</span>' +
      '<span class="pill active dot" style="font-size:13px;padding:6px 12px">' + esc(v.label || "—") + "</span>" +
      '<span class="mono tiny muted">무효화 ' + esc(v.broken) + " · 경계 " + esc(v.warn) + " · 유지 " + esc(v.hold) + "</span>" +
      '<div style="flex-basis:100%">' + rich(v.note) + "</div></div></section>" +
      '<section class="sec">' + sectionHead("01", "5대 데일리 검증 계기판", "Daily · 유지 / 경계 / 무효화") +
      gaugeTable + "</section>" +
      '<section class="sec">' + sectionHead("02", "0 → 1 → 2단계 시차 릴레이", "주인공은 한 번 바뀐다") +
      '<div class="stack">' + stageTable + rules + allocTable + "</div></section>" +
      '<section class="sec">' + sectionHead("03", "A · B · D 다리 후보군", "Recommendation only · 승인 전") +
      '<p class="tiny muted" style="margin:-4px 0 14px">권고 비중: A 35% · B 30% · D 20% · C 0~15% · 현금 15~25% (B 상한 50~60%). 아래는 <b>검토 후보</b>이며 매수 지시가 아니다.</p>' +
      legs + "</section>" +
      next + sources +
      (R.footnote ? '<p class="tiny muted" style="margin-top:18px">' + rich(R.footnote) + "</p>" : "") +
      "</div>";
  }

  /* -------------------------------------------------------------- deepdive */

  function viewDeepDive() {
    var memos = D.memos.memos || [];
    if (!memos.length) return '<div class="view"><p class="muted">등록된 메모가 없다.</p></div>';
    var idx = Math.min(state.memoIdx, memos.length - 1);
    var m = memos[idx];

    var switcher = memos.length > 1 ? '<div class="memo-switch">' + memos.map(function (x, i) {
      return '<button type="button" data-act="memo" data-val="' + i + '" aria-pressed="' + (i === idx) + '">' +
        esc(x.id) + " · " + esc(x.ticker) + "</button>";
    }).join("") + "</div>" : "";

    var stats = (m.stats || []).map(function (s) {
      return '<div class="stat ' + (s.tone || "") + '"><span class="k">' + esc(s.label) + "</span>" +
        '<span class="v">' + rich(s.value) + "</span>" + (s.note ? '<span class="n">' + rich(s.note) + "</span>" : "") + "</div>";
    }).join("");

    var maxScn = Math.max.apply(null, (m.scenarios || []).map(function (s) { return s.multiple; }).concat([1]));
    var scn = (m.scenarios || []).map(function (s) {
      var w = Math.max(4, (s.multiple / maxScn) * 100);
      return '<div class="scn-row"><span class="name">' + esc(s.name) + "</span>" +
        '<div class="scn-track"><div class="scn-fill ' + esc(s.tone || "") + '" style="width:' + w.toFixed(1) + '%"></div></div>' +
        '<span class="val">' + s.multiple.toFixed(2) + "x<small>" + (s.prob !== undefined ? "P " + s.prob + "%" : "") + "</small></span></div>";
    }).join("");

    var scnCard = '<div class="card"><div class="row" style="justify-content:space-between;margin-bottom:16px">' +
      '<span class="mono" style="font-size:10px;letter-spacing:.16em;color:var(--ink-3)">5Y TERMINAL MULTIPLE / ENTRY ' + (m.currency === 'KRW' ? '' : '$') + esc(m.entryPrice || "") + "</span>" +
      '<span class="tiny muted">확률가중 ' + rich(m.weightedMultiple || "—") + "</span></div>" +
      '<div class="scn">' + scn + "</div>" +
      (m.scenarioNote ? '<p class="scn-note">' + rich(m.scenarioNote) + "</p>" : "") + "</div>";

    var inval = (m.invalidation || []).length ? '<section class="sec">' +
      sectionHead("INV", "펀더멘털 무효화 기준", "Invalidation · not price stops") +
      '<div class="inval">' + m.invalidation.map(function (v) {
        return '<div class="inval-row"><span class="n">' + esc(v.n) + '</span><span class="c">' + rich(v.condition) + "</span>" +
          '<span class="a">' + rich(v.action) + "</span></div>";
      }).join("") + "</div>" +
      (m.invalidationNote ? '<p class="tiny muted" style="margin-top:12px">' + rich(m.invalidationNote) + "</p>" : "") +
      "</section>" : "";

    var entry = m.entryPlan ? '<section class="sec">' +
      sectionHead("ENTRY", "실행 가이드", m.entryPlan.aside || "Tranche · % of sleeve") +
      '<div class="ladder">' + (m.entryPlan.stages || []).map(function (s, i) {
        return '<div class="rung ' + (i === 0 ? "hot" : "") + '"><span class="st">' + esc(s.stage) + "</span>" +
          '<span class="wt">' + esc(s.weight) + "<small>%</small></span>" +
          '<span class="px">' + rich(s.price) + "</span>" +
          '<span class="tm">' + rich(s.timing) + "</span>" +
          '<span class="bs">' + rich(s.basis) + "</span></div>";
      }).join("") + "</div>" +
      (m.entryPlan.note ? '<p class="tiny muted" style="margin-top:12px">' + rich(m.entryPlan.note) + "</p>" : "") +
      (m.entryPlan.warning ? '<div class="callout warn" style="margin-top:12px"><span class="ct">하지 말 것</span>' + rich(m.entryPlan.warning) + "</div>" : "") +
      "</section>" : "";

    var catalysts = (m.catalysts || []).length ? '<section class="sec">' +
      sectionHead("CAT", "촉매 캘린더", "Next 12 months") +
      '<div class="tl">' + m.catalysts.map(function (c) {
        return '<div class="tl-item ' + (c.now ? "now" : "") + '"><span class="d">' + esc(c.date) + "</span>" +
          '<div class="t">' + rich(c.event) + "</div>" + (c.note ? '<div class="x">' + rich(c.note) + "</div>" : "") + "</div>";
      }).join("") + "</div></section>" : "";

    var monitor = (m.monitoring || []).length ? '<section class="sec">' +
      sectionHead("CHK", "분기 모니터링 대시보드", "Quarterly checklist") +
      blockList({ items: m.monitoring, check: true }) + "</section>" : "";

    var gaps = (m.gaps || []).length ? '<section class="sec">' +
      sectionHead("GAP", "데이터 공백 · 미확인", "Honest unknowns") +
      '<div class="callout quiet">' + blockList({ ordered: true, items: m.gaps }) + "</div></section>" : "";

    var sources = (m.sources || []).length ? '<section class="sec">' +
      sectionHead("SRC", "출처", "Primary sources first") +
      m.sources.map(function (g) {
        return '<details class="src-group"><summary>' + esc(g.group) + "</summary><div class=\"src-list\">" +
          g.items.map(function (it) {
            if (it.url) {
              return '<a href="' + esc(it.url) + '" target="_blank" rel="noopener noreferrer">' + esc(it.label) + "</a>";
            }
            return '<span class="plain">' + esc(it.label) + "</span>";
          }).join("") + "</div></details>";
      }).join("") + "</section>" : "";

    return '<div class="view">' + switcher +
      '<header class="memo-head">' +
      '<div class="memo-tickerline">' +
      '<span class="ticker-chip">' + esc(m.ticker) + "</span>" +
      '<span class="ticker-chip ghost">' + esc(m.exchange) + "</span>" +
      '<span class="pill active dot">' + esc(m.status) + "</span>" +
      '<span class="mono tiny muted" style="margin-left:auto">' + esc(m.date) + "</span>" +
      "</div>" +
      '<p class="eyebrow">' + esc(m.kicker) + "</p>" +
      '<h1 class="display" style="font-size:clamp(1.9rem,5.4vw,3rem)">' + rich(m.title) + "</h1>" +
      '<p class="lede">' + rich(m.lede) + "</p>" +
      "</header>" +
      '<section class="sec"><div class="stats">' + stats + "</div></section>" +
      '<section class="sec">' + sectionHead("SCN", "5년 역산 시나리오", "Base is not a headline") + scnCard + "</section>" +
      blocksToSections(m.blocks || []) +
      inval + entry + catalysts + monitor + gaps + sources +
      "</div>";
  }

  /* -------------------------------------------------------------- frontier */

  function viewFrontier() {
    var R = (D.frontier && D.frontier.reports) || [];
    if (!R.length) return '<div class="view"><p class="muted">등록된 프론티어 리포트가 없다.</p></div>';
    var idx = Math.min(state.frontierIdx, R.length - 1);
    var r = R[idx];

    var switcher = R.length > 1 ? '<div class="memo-switch">' + R.map(function (x, i) {
      return '<button type="button" data-act="frontier" data-val="' + i + '" aria-pressed="' + (i === idx) + '">' +
        esc(x.id) + " · " + esc(x.domain) + "</button>";
    }).join("") + "</div>" : "";

    var stats = (r.stats || []).map(function (s) {
      return '<div class="stat ' + (s.tone || "") + '"><span class="k">' + esc(s.label) + "</span>" +
        '<span class="v">' + rich(s.value) + "</span>" + (s.note ? '<span class="n">' + rich(s.note) + "</span>" : "") + "</div>";
    }).join("");

    var grades = (r.grades || []).map(function (g) {
      var w = Math.max(4, Math.min(100, g.pct || 0));
      return '<div class="scn-row"><span class="name">' + esc(g.label) + "</span>" +
        '<div class="scn-track"><div class="scn-fill ' + esc(g.tone || "base") + '" style="width:' + w.toFixed(1) + '%"></div></div>' +
        '<span class="val">' + esc(g.grade) + (g.cap ? "<small>" + esc(g.cap) + "</small>" : "") + "</span></div>";
    }).join("");

    var gradeCard = grades ? '<div class="card"><div class="row" style="justify-content:space-between;margin-bottom:16px">' +
      '<span class="mono" style="font-size:10px;letter-spacing:.16em;color:var(--ink-3)">SCIENCE VS INDUSTRY / GRADE</span>' +
      '<span class="tiny muted">' + rich(r.status || "") + "</span></div>" +
      '<div class="scn">' + grades + "</div>" +
      (r.gradeNote ? '<p class="scn-note">' + rich(r.gradeNote) + "</p>" : "") + "</div>" : "";

    var thesis = (r.thesis || []).length ? '<section class="sec">' +
      sectionHead("00", "3줄 결론", "TL;DR") +
      '<div class="callout"><span class="ct">Read this first</span>' +
      blockList({ ordered: true, items: r.thesis }) + "</div></section>" : "";

    var inval = (r.invalidation || []).length ? '<section class="sec">' +
      sectionHead("INV", "무효화 조건", "Explicit · 2 of 4 kills it") +
      '<div class="inval">' + r.invalidation.map(function (v) {
        return '<div class="inval-row"><span class="n">' + esc(v.n) + '</span><span class="c">' + rich(v.condition) + "</span>" +
          '<span class="a">' + rich(v.action) + "</span></div>";
      }).join("") + "</div>" +
      (r.invalidationNote ? '<p class="tiny muted" style="margin-top:12px">' + rich(r.invalidationNote) + "</p>" : "") +
      "</section>" : "";

    var limits = (r.limits || []).length ? '<section class="sec">' +
      sectionHead("LIM", "한계와 오독 방지", "Honest unknowns") +
      '<div class="callout quiet">' + blockList({ ordered: true, items: r.limits }) + "</div></section>" : "";

    var sources = (r.sources || []).length ? '<section class="sec">' +
      sectionHead("SRC", "원천 목록", "Primary sources first") +
      r.sources.map(function (g) {
        return '<details class="src-group"><summary>' + esc(g.group) + '</summary><div class="src-list">' +
          g.items.map(function (it) {
            if (it.url) {
              return '<a href="' + esc(it.url) + '" target="_blank" rel="noopener noreferrer">' + esc(it.label) + "</a>";
            }
            return '<span class="plain">' + esc(it.label) + "</span>";
          }).join("") + "</div></details>";
      }).join("") + "</section>" : "";

    return '<div class="view">' + switcher +
      '<header class="memo-head">' +
      '<div class="memo-tickerline">' +
      '<span class="ticker-chip">FL-' + esc(r.id) + "</span>" +
      '<span class="ticker-chip ghost">' + esc(r.domain) + "</span>" +
      '<span class="pill active dot">' + esc(r.badge || "1차 원천") + "</span>" +
      '<span class="mono tiny muted" style="margin-left:auto">' + esc(r.date) + "</span>" +
      "</div>" +
      '<p class="eyebrow">' + esc(r.kicker) + "</p>" +
      '<h1 class="display" style="font-size:clamp(1.9rem,5.4vw,3rem)">' + rich(r.title) + "</h1>" +
      '<p class="lede">' + rich(r.lede) + "</p>" +
      "</header>" +
      '<section class="sec"><div class="stats">' + stats + "</div></section>" +
      thesis +
      (gradeCard ? '<section class="sec">' + sectionHead("GRADE", "판정 등급", "Chemistry ≠ Scale") + gradeCard + "</section>" : "") +
      blocksToSections(r.blocks || []) +
      inval + limits + sources +
      (r.footnote ? '<p class="tiny muted" style="margin-top:18px">' + rich(r.footnote) + "</p>" : "") +
      "</div>";
  }

  /* -------------------------------------------------------------- screener */

  var SCR_AXES = [
    { key: "growth", label: "성장", max: 25 },
    { key: "quality", label: "마진", max: 22 },
    { key: "value", label: "밸류", max: 18 },
    { key: "balance", label: "건전성", max: 18 },
    { key: "trend", label: "추세", max: 17 }
  ];
  var RES_SECTIONS = [
    ["business", "사업 모델 &amp; 수익 구조"],
    ["moat", "해자 &amp; 경쟁 구도"],
    ["growth", "핵심 성장 동력 &amp; 촉매"],
    ["capital", "자본배분 · 거버넌스 · 고객 구조"],
    ["bear", "반대 논리 (Bear Case)"]
  ];

  function fint(v) {
    if (v === null || v === undefined) return "—";
    var n = Number(v);
    return isNaN(n) ? String(v) : n.toLocaleString("en-US");
  }

  function fnum(v, d) {
    if (v === null || v === undefined) return "—";
    var n = Number(v);
    return isNaN(n) ? "—" : n.toFixed(d === undefined ? 1 : d);
  }

  function fpct(v, d, sign) {
    if (v === null || v === undefined) return "—";
    var n = Number(v);
    if (isNaN(n)) return "—";
    return (sign && n > 0 ? "+" : "") + n.toFixed(d === undefined ? 1 : d) + "%";
  }

  function axisGrid(axes) {
    return '<div class="axis-grid">' + SCR_AXES.map(function (a) {
      var v = axes ? axes[a.key] : null;
      var ratio = v === null || v === undefined ? 0 : Math.max(0, Math.min(1, v / a.max));
      return '<div class="ax"><span class="ax-k">' + a.label + '</span>' +
        '<span class="ax-v">' + (v === null || v === undefined ? "—" : fnum(v, 1)) +
        "<small>/" + a.max + "</small></span>" +
        '<span class="ax-track"><span class="ax-fill' + (ratio >= 0.8 ? " hot" : "") +
        '" style="width:' + (ratio * 100).toFixed(1) + '%"></span></span></div>';
    }).join("") + "</div>";
  }

  function screenerCard(c) {
    var res = c.research || {};
    var km = (c.keyMetrics || []).map(function (m) {
      return '<span class="km"><span class="k">' + esc(m.k) + '</span><span class="v">' + esc(m.v) + "</span></span>";
    }).join("");

    var facts = (c.facts || []).length
      ? '<ul class="cand-facts">' + c.facts.map(function (f) { return "<li>" + rich(f) + "</li>"; }).join("") + "</ul>"
      : "";

    var sections = RES_SECTIONS.map(function (s) {
      var items = res[s[0]] || [];
      if (!items.length) return "";
      return '<div class="res"><h5>' + s[1] + "</h5><ul>" +
        items.map(function (t) { return "<li>" + rich(t) + "</li>"; }).join("") + "</ul></div>";
    }).join("");

    var inval = (res.invalidation || []).length
      ? '<div class="res-inval"><h5>펀더멘털 무효화선</h5><ul>' +
        res.invalidation.map(function (t) { return "<li>" + rich(t) + "</li>"; }).join("") + "</ul></div>"
      : "";

    var watch = (c.watch || []).length
      ? '<div class="res-watch"><span class="mono tiny muted">다음 확인</span><ul>' +
        c.watch.map(function (t) { return "<li>" + rich(t) + "</li>"; }).join("") + "</ul></div>"
      : "";

    var src = (c.sources || []).map(function (s) {
      return s.url
        ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer">' + esc(s.label) + "</a>"
        : '<span class="plain">' + esc(s.label) + "</span>";
    }).join("");

    var extra = (c.links || []).map(function (l) {
      return '<a href="' + esc(l.url) + '" target="_blank" rel="noopener noreferrer">' + esc(l.label) + "</a>";
    }).join("");

    return '<article class="cand">' +
      '<div class="cand-head">' +
      '<div class="cand-name"><b>' + rich(c.name) + "</b><small>" + esc(c.ticker) + " · " + esc(c.exchange) +
      ' · <span class="band ' + esc(c.band) + '">' + esc(c.band) + "</span></small></div>" +
      '<span class="pill ' + esc(c.tone) + ' dot">' + esc(c.statusLabel) + "</span>" +
      '<div class="cand-score"><b>' + (c.total === null ? "—" : fnum(c.total, 1)) + "</b><span>총점 / 100</span></div>" +
      "</div>" +
      (c.oneLiner ? '<p class="cand-oneline">' + rich(c.oneLiner) + "</p>" : "") +
      (c.verdict ? '<p class="cand-verdict">' + rich(c.verdict) + "</p>" : "") +
      '<div class="km-row">' + km + "</div>" +
      axisGrid(c.axes) +
      facts +
      '<details class="research" open><summary>기업 리서치 — 사업모델 · 해자 · 촉매 · 자본배분 · 반대논리</summary>' +
      '<div class="res-grid">' + sections + "</div>" + inval + watch +
      '<div class="res-src"><span class="mono tiny muted">출처</span>' + src + extra + "</div>" +
      "</details></article>";
  }

  function screenerTable(rows, market, withMarket) {
    if (!rows || !rows.length) return '<p class="muted tiny">데이터 없음</p>';
    var cols = ["#", "종목", "밴드", "총점"]
      .concat(SCR_AXES.map(function (a) { return a.label; }))
      .concat(["매출", "OPM", "PER", "PEG", "52주"]);
    var head = cols.map(function (c, i) {
      return '<th class="' + (i >= 3 && i <= 13 ? "num" : "") + '">' + esc(c) + "</th>";
    }).join("");
    var body = rows.map(function (r) {
      var flags = (r.flags || []).map(function (f) { return '<span class="flag">' + esc(f) + "</span>"; }).join("");
      var filing = r.filing
        ? ' <a class="filing" href="' + esc(r.filing) + '" target="_blank" rel="noopener noreferrer">공시↗</a>'
        : "";
      var nameCell = r.url
        ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener noreferrer"><b>' + rich(r.name) + "</b></a>"
        : "<b>" + rich(r.name) + "</b>";
      var cells = [
        '<td class="num mono">' + esc(r.rank === null || r.rank === undefined ? "" : r.rank) + "</td>",
        '<td class="nm-cell">' + nameCell + "<small>" + esc(r.ticker) + " · " + esc(r.mc) + filing + "</small>" + flags + "</td>",
        '<td><span class="band ' + esc(r.band) + '">' + esc(r.band) + "</span></td>",
        '<td class="num total">' + fnum(r.total, 1) + "</td>"
      ];
      SCR_AXES.forEach(function (a) {
        var v = r.axes ? r.axes[a.key] : null;
        var cls = v === null || v === undefined ? "dim" : (v / a.max >= 0.8 ? "hl" : "");
        cells.push('<td class="num ' + cls + '">' + (v === null || v === undefined ? "—" : fnum(v, 1)) + "</td>");
      });
      cells.push('<td class="num">' + fpct(r.rev, 1, true) + "</td>");
      cells.push('<td class="num">' + fpct(r.opm, 1, false) + "</td>");
      cells.push('<td class="num">' + fnum(r.per, 1) + "</td>");
      cells.push('<td class="num">' + fnum(r.peg, 2) + "</td>");
      cells.push('<td class="num">' + fpct(r.high52, 1, true) + "</td>");
      return "<tr>" + cells.join("") + "</tr>";
    }).join("");
    return '<div class="tw screener-table"><table><thead><tr>' + head + "</tr></thead><tbody>" + body + "</tbody></table>" +
      '<div class="t-note">5축 만점 — 성장 25 · 마진 22 · 밸류 18 · 건전성 18 · 추세 17. 매출은 TTM 전년비, OPM은 영업이익률, 52주는 고점 대비. ' +
      (market === "us" ? "미국 종목은 SEC XBRL 1차 보강, PER·PEG는 후행 성장 기준." : "한국 종목은 네이버 금융 연·분기 1차 보강, GPM·ROIC는 TradingView 추정 포함.") +
      '<span class="scroll-hint">← 표를 좌우로 넘기면 5축 점수와 지표가 모두 보인다</span>' +
      "</div></div>";
  }

  var RADAR_AXES = [
    { key: "discount", label: "할인", max: 45 },
    { key: "economics", label: "경제성", max: 25 },
    { key: "survival", label: "생존력", max: 20 },
    { key: "insider", label: "내부자", max: 10 }
  ];

  function radarTable(rows) {
    if (!rows || !rows.length) return '<p class="muted tiny">레이더에 걸린 종목이 없다.</p>';
    var head = ["#", "종목", "렌즈 추정", "시총", "고점대비", "EV/Sales", "GPM", "FCF마진", "순현금", "레이더"];
    var body = rows.map(function (r) {
      var nameCell = r.url
        ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener noreferrer"><b>' + rich(r.name) + "</b></a>"
        : "<b>" + rich(r.name) + "</b>";
      var flags = (r.flags || []).map(function (f) { return '<span class="flag">' + esc(f) + "</span>"; }).join("");
      return '<tr><td class="num mono">' + esc(r.rank) + "</td>" +
        '<td class="nm-cell">' + nameCell + "<small>" + esc(r.ticker) + " · " + esc(r.mc) + "</small>" + flags + "</td>" +
        '<td style="font-size:11px;color:var(--ink-2)">' + esc(r.lens || "—") + "</td>" +
        '<td class="num">' + fpct(r.dd, 1, true) + "</td>" +
        '<td class="num">' + (r.evs === null ? "—" : fnum(r.evs, 1) + "x") + "</td>" +
        '<td class="num">' + fpct(r.gpm, 0, false) + "</td>" +
        '<td class="num">' + fpct(r.fcfm, 1, true) + "</td>" +
        '<td class="num">' + fpct(r.ncp, 0, true) + "</td>" +
        '<td class="num total">' + fnum(r.total, 1) + "</td></tr>";
    }).join("");
    return '<div class="tw screener-table"><table><thead><tr>' +
      head.map(function (c, i) { return '<th class="' + (i >= 3 ? "num" : "") + '">' + esc(c) + "</th>"; }).join("") +
      "</tr></thead><tbody>" + body + "</tbody></table>" +
      '<div class="t-note">레이더 축 — 할인 45(낙폭+EV/Sales) · 경제성 25 · 생존력 20 · 내부자 10. ' +
      "매출 성장 조건은 없다(역성장·적자 허용). <b>이 점수는 확신이 아니라 1차 리서치 순서표다.</b>" +
      '<span class="scroll-hint">← 표를 좌우로 넘기면 지표가 모두 보인다</span></div></div>';
  }

  function radarCard(c) {
    var checks = (c.checks || []).map(function (k) {
      return '<span class="km"><span class="k">' + (k.ok ? "✅" : "⬜") + " " + esc(k.k) + '</span><span class="v">' + esc(k.v) + "</span></span>";
    }).join("");
    var why = (c.why || []).map(function (w) { return "<li>" + rich(w) + "</li>"; }).join("");
    var bear = (c.bear || []).map(function (w) { return "<li>" + rich(w) + "</li>"; }).join("");
    return '<article class="cand">' +
      '<div class="cand-head"><div class="cand-name"><b>' + rich(c.name) + "</b><small>" + esc(c.ticker) + " · " + esc(c.mc) +
      ' · <span class="band ' + esc(c.band) + '">' + esc(c.band) + "</span></small></div>" +
      '<span class="pill wait dot">' + esc(c.lens || "레이더") + "</span>" +
      '<div class="cand-score"><b>' + fnum(c.total, 1) + "</b><span>레이더 / 100</span></div></div>" +
      '<div class="res"><h5>레이더가 본 것</h5><ul>' + why + "</ul></div>" +
      '<div class="km-row">' + checks + "</div>" +
      '<div class="res-inval"><h5>가치함정 경고</h5><ul>' + bear + "</ul></div>" +
      '<p class="cand-verdict"><b>다음 단계:</b> 확신 4요소(불가역·오해·하방·선행증거 3개)를 1차 공시로 채워 `convictions.md`에 올린다.</p>' +
      "</article>";
  }

  function viewScreener() {
    var S = D.screener;
    if (!S) return '<div class="view"><p class="muted">스크리너 데이터가 아직 없다. tools/sync_screener.py --write 로 생성할 것.</p></div>';

    var U = S.universe || {}, us = U.us || {}, kr = U.kr || {};
    var stats = '<div class="stats">' +
      '<div class="stat hot"><span class="k">US UNIVERSE</span><span class="v">' + fint(us.total) + '</span>' +
      '<span class="n">게이트 통과 ' + fint(us.passed) + " · 1차 보강 " + fint(us.enriched) + "</span></div>" +
      '<div class="stat hot"><span class="k">KR UNIVERSE</span><span class="v">' + fint(kr.total) + '</span>' +
      '<span class="n">게이트 통과 ' + fint(kr.passed) + " · 1차 보강 " + fint(kr.enriched) + "</span></div>" +
      '<div class="stat"><span class="k">RUN</span><span class="v">' + fnum(U.elapsedSec, 1) + 's</span>' +
      '<span class="n">오류 ' + fint(U.errors) + "건 · 회차 " + esc(S.roundLabel || "—") + "</span></div>" +
      '<div class="stat"><span class="k">DATA AS OF</span><span class="v" style="font-size:15px;line-height:1.35">' + esc(S.dataLabel || "—") + '</span>' +
      '<span class="n">US·KR 직전 거래일 종가 기준</span></div></div>';

    var cands = S.verifiedCandidates || [];
    var idx = Math.min(state.screenerIdx, Math.max(0, cands.length - 1));
    var switcher = cands.length > 1 ? '<div class="memo-switch screener-switch">' + cands.map(function (c, i) {
      return '<button type="button" data-act="screener" data-val="' + i + '" aria-pressed="' + (i === idx) + '">' +
        esc(c.name) + ' <span class="mono" style="opacity:.65">' + (c.statusLabel || "") + "</span></button>";
    }).join("") + "</div>" : "";

    var candSection = cands.length
      ? sectionHead("01", "1차 공시 검증 후보", "Company research · " + cands.length + " names") +
        switcher + screenerCard(cands[idx])
      : '<div class="callout quiet">이번 회차에 검증을 통과한 신규 후보가 없다.</div>';

    var tracked = '<div class="tw screener-table"><table><thead><tr>' +
      '<th>시장</th><th>종목</th><th class="num">총점</th>' +
      SCR_AXES.map(function (a) { return '<th class="num">' + a.label + "</th>"; }).join("") +
      '<th>게이트</th></tr></thead><tbody>' +
      (S.tracked || []).map(function (t) {
        return "<tr><td class=\"mono\" style=\"font-size:10.5px;color:var(--ink-4)\">" + esc(t.market) + "</td>" +
          '<td class="nm-cell"><b>' + rich(t.name) + "</b><small>" + esc(t.ticker) + "</small></td>" +
          '<td class="num total">' + fnum(t.total, 1) + "</td>" +
          SCR_AXES.map(function (a) {
            var v = t.axes ? t.axes[a.key] : null;
            var cls = v === null || v === undefined ? "dim" : (v / a.max >= 0.8 ? "hl" : "");
            return '<td class="num ' + cls + '">' + (v === null || v === undefined ? "—" : fnum(v, 1)) + "</td>";
          }).join("") +
          '<td class="mono" style="font-size:11px">' + (t.gate ? '<span class="flag">' + esc(t.gate) + "</span>" : "통과") + "</td></tr>";
      }).join("") + "</tbody></table>" +
      '<div class="t-note">보유·검토 중인 ' + (S.tracked || []).length + '종목. 점수는 신규 후보와 같은 5축 100점 기준이므로 순위 비교에 쓸 수 있다.</div></div>';

    var rounds = (S.rounds || []).map(function (r) {
      var rows = (r.lines || []).map(function (l) {
        var sub = (l.sub || []).length ? "<ul class=\"round-next\">" + l.sub.map(function (s) {
          return "<li>" + rich(s) + "</li>";
        }).join("") + "</ul>" : "";
        if (!l.k) return '<div class="kv full">' + rich(l.v) + "</div>" + sub;
        if (l.k.length > 24) return '<div class="kv full"><span class="v">' + rich(l.k) + (l.v ? " — " + rich(l.v) : "") + "</span></div>" + sub;
        return '<div class="kv"><span class="k">' + esc(l.k) + '</span><span class="v">' + rich(l.v || "") + "</span></div>" + sub;
      }).join("");
      var nxt = (r.nextChecks || []).length && !(r.lines || []).some(function (l) { return (l.sub || []).length; })
        ? '<ul class="round-next">' + r.nextChecks.map(function (s) { return "<li>" + rich(s) + "</li>"; }).join("") + "</ul>"
        : "";
      return '<div class="round"><div class="round-h"><span class="round-d">' + esc(r.date) + "</span>" +
        '<span class="round-l">' + esc(r.label) + "</span></div><div class=\"round-dl\">" + rows + "</div>" + nxt + "</div>";
    }).join("");

    var next = (S.nextChecks || []).length
      ? '<div class="callout"><span class="ct">다음 회차 확인</span><ul class="clean">' +
        S.nextChecks.map(function (s) { return "<li>" + rich(s) + "</li>"; }).join("") + "</ul></div>"
      : "";

    var M = S.methodology || {};
    var axisTable = '<div class="tw screener-table"><table><thead><tr><th>축</th><th class="num">배점</th><th>핵심 팩터</th></tr></thead><tbody>' +
      (M.axes || []).map(function (a) {
        return "<tr><td><b>" + esc(a.label) + "</b></td><td class=\"num total\">" + esc(a.max) + "</td><td style=\"color:var(--ink-2)\">" + esc(a.desc) + "</td></tr>";
      }).join("") + "</tbody></table></div>";

    var bandTable = '<div class="tw screener-table"><table><thead><tr><th>밴드</th><th>미국</th><th>한국</th><th>의미</th></tr></thead><tbody>' +
      (M.bands || []).map(function (b) {
        return "<tr><td><span class=\"band " + esc(b.band) + "\">" + esc(b.band) + "</span></td><td class=\"mono\" style=\"font-size:11px\">" + esc(b.us) +
          "</td><td class=\"mono\" style=\"font-size:11px\">" + esc(b.kr) + "</td><td style=\"color:var(--ink-2)\">" + esc(b.note) + "</td></tr>";
      }).join("") + "</tbody></table></div>";

    var gates = (M.gates || []).length
      ? '<div class="gate-row">' + M.gates.map(function (g) { return '<span class="gate">' + esc(g) + "</span>"; }).join("") + "</div>"
      : "";

    var limits = (M.limits || []).length
      ? '<div class="callout quiet"><span class="ct">한계 · 오독 방지</span><ul class="clean">' +
        M.limits.map(function (l) { return "<li>" + rich(l) + "</li>"; }).join("") + "</ul></div>"
      : "";

    return '<div class="view">' +
      '<p class="eyebrow">Radar · ' + esc(S.roundLabel || "") + " · " + esc(S.dataLabel || "") + "</p>" +
      '<h1 class="display">후보는 기계가 좁히고<br><em>확신</em>은 렌즈가 만든다</h1>' +
      '<p class="lede">미국 ' + fint(us.total) + " · 한국 " + fint(kr.total) + '개 상장사를 하루 두 번 훑는다. 아래 <b>Track 1</b>은 이미 증명된 복리주, <b>Track 2</b>는 2021 팔란티어·2024 샌디스크처럼 <b>적자·역성장·고점 대폭락</b>이라 재무 게이트에서 죽는 자산을 살려 두는 역발상 레이더다. 레이더에 올랐다고 후보가 아니다 — 확신은 Conviction 탭의 3대 렌즈가 만든다.</p>' +
      '<section class="sec">' + stats +
      (S.topSummary ? '<p class="mono tiny muted" style="margin:10px 0 0">' + esc(S.topSummary) + "</p>" : "") +
      '</section>' +
      '<section class="sec">' + candSection + "</section>" +
      '<section class="sec">' + sectionHead("02", "Track 1 · 미국 복리주 Top 10", "US · SEC XBRL 1차 보강") + screenerTable(S.usTop, "us") + "</section>" +
      '<section class="sec">' + sectionHead("03", "Track 1 · 한국 복리주 Top 10", "KR · 네이버 금융 1차 보강") + screenerTable(S.krTop, "kr") + "</section>" +
      '<section class="sec">' + sectionHead("T2", "레이더 — 미국", "역발상·턴어라운드 · 매출 조건 없음") +
      radarTable(S.usRadar) + ((S.usRadar || []).slice(0, 3).map(radarCard).join("")) + "</section>" +
      '<section class="sec">' + sectionHead("T2", "레이더 — 한국", "역발상·턴어라운드") +
      radarTable(S.krRadar) + ((S.krRadar || []).slice(0, 2).map(radarCard).join("")) + "</section>" +
      '<section class="sec">' + sectionHead("04", "추적 종목", "Holdings under review") + tracked + "</section>" +
      '<section class="sec">' + sectionHead("05", "회차 로그", "Run log · notes.md") + next +
      '<div class="rounds" style="margin-top:14px">' + rounds + "</div>" +
      (S.banned ? '<p class="tiny muted" style="margin-top:12px">재탐색 제외: ' + rich(S.banned) + "</p>" : "") + "</section>" +
      '<section class="sec">' + sectionHead("06", "스코어링 · 게이트", "Methodology") +
      '<div class="stack">' + axisTable + bandTable +
      '<div><span class="mono tiny muted">사전 탈락 게이트</span>' + gates + "</div>" + limits + "</div></section>" +
      (S.footnote ? '<p class="tiny muted" style="margin-top:18px">' + rich(S.footnote) + "</p>" : "") +
      "</div>";
  }

  /* ---------------------------------------------------------------- ledger */

  var STATUS_LABELS = { wait: "진입 대기", candidate: "후보", drop: "탈락", active: "보유", watch: "관찰", closed: "종료" };
  var STATUS_ORDER = ["active", "wait", "candidate", "watch", "drop", "closed"];

  function viewLedger() {
    var L = D.ledger || { items: [] };
    var items = L.items || [];
    var present = STATUS_ORDER.filter(function (k) {
      return items.some(function (i) { return i.statusKey === k; });
    });
    if (state.filter !== "all" && present.indexOf(state.filter) === -1) state.filter = "all";
    var shown = state.filter === "all" ? items : items.filter(function (i) { return i.statusKey === state.filter; });

    var chips = ['<button type="button" class="chip" data-act="filter" data-val="all" aria-pressed="' +
      (state.filter === "all") + '">전체 <span class="mono" style="opacity:.6">' + items.length + "</span></button>"]
      .concat(present.map(function (k) {
        var n = items.filter(function (i) { return i.statusKey === k; }).length;
        return '<button type="button" class="chip" data-act="filter" data-val="' + k + '" aria-pressed="' +
          (state.filter === k) + '">' + esc(STATUS_LABELS[k] || k) + ' <span class="mono" style="opacity:.6">' + n + "</span></button>";
      })).join("");

    var cards = shown.map(function (i) {
      var fields = [
        { k: "진입 기준가", v: '<span class="price">' + esc(i.entryPrice) + "</span>", wide: false },
        { k: "구분", v: rich(i.bucket), wide: false },
        { k: "진입 계획", v: rich(i.entryPlan), wide: true },
        { k: "핵심 가설", v: rich(i.thesis), wide: true }
      ];
      var fieldHtml = fields.map(function (f) {
        return '<div class="idea-field ' + (f.wide ? "wide" : "") + '"><span class="k">' + f.k + "</span>" +
          '<div class="v">' + f.v + "</div></div>";
      }).join("");

      return '<article class="idea">' +
        '<div class="idea-top"><span class="idea-id">#' + esc(i.id) + "</span>" +
        '<span class="idea-name">' + rich(i.name) + (i.ticker ? "<small>" + esc(i.ticker) + " · " + esc(i.exchange) + "</small>" : "") + "</span>" +
        '<span class="pill ' + esc(i.statusKey) + ' dot">' + esc(i.status) + "</span></div>" +
        '<div class="idea-grid">' + fieldHtml + "</div>" +
        '<details class="more"><summary>무효화 기준 · 메모</summary><div class="v tiny" style="margin-top:10px;color:var(--ink-2);line-height:1.7">' +
        rich(i.invalidation) + (i.memo ? '<div style="margin-top:8px;color:var(--ink-4)">' + rich(i.memo) + "</div>" : "") +
        "</div></details></article>";
    }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">Idea Ledger · ' + esc(L.updatedLabel || "") + "</p>" +
      '<h1 class="display" style="font-size:clamp(1.8rem,5vw,2.7rem)">아이디어는<br>기록되고 <em>반증된다</em></h1>' +
      '<p class="lede">모든 후보는 제시 시점의 가격·가설·무효화 기준으로 장부에 남는다. 상태가 바뀌는 근거도 함께 남기 때문에, 나중에 “그때 왜 그렇게 봤는지”를 되짚을 수 있다.</p>' +
      '<div class="ledger-tools">' + chips + '<span class="ledger-count">' + shown.length + " / " + items.length + " SHOWN</span></div>" +
      '<div class="stack">' + (cards || '<p class="muted tiny">해당 상태의 아이디어가 없다.</p>') + "</div>" +
      (L.footnote ? '<p class="tiny muted" style="margin-top:18px">' + rich(L.footnote) + "</p>" : "") +
      "</div>";
  }

  /* ---------------------------------------------------------------- system */

  function viewSystem() {
    var S = D.scorecard, P = D.playbook;
    var total = S.total || 0;
    var pct = Math.max(0, Math.min(100, total));

    var crit = (S.criteria || []).map(function (c) {
      var w = (c.score / c.max) * 100;
      return '<div class="crit-row"><div class="top"><span class="nm">' + esc(c.name) + "</span>" +
        '<span class="sc"><b>' + c.score + "</b> / " + c.max + "</span></div>" +
        '<div class="crit-track"><div class="crit-fill ' + (c.score === 0 ? "dim" : "") + '" style="width:' + w.toFixed(0) + '%"></div></div>' +
        (c.note ? '<div class="note">' + rich(c.note) + "</div>" : "") + "</div>";
    }).join("");

    var logs = (S.history || []).map(function (h, i) {
      return '<div class="logitem ' + (i === 0 ? "latest" : "") + '">' +
        '<span class="when">' + esc(h.date) + (h.score !== undefined ? " · " + h.score + (h.max ? " / " + h.max : " pts") : "") + "</span>" +
        "<h4>" + rich(h.title) + "</h4>" +
        (h.body || []).map(function (p) { return "<p>" + rich(p) + "</p>"; }).join("") +
        ((h.actions && h.actions.length) ? '<div style="margin-top:8px">' + blockList({ ordered: true, items: h.actions }) + "</div>" : "") +
        "</div>";
    }).join("");

    var rules = (P.rules || []).map(function (r, i) {
      return '<div class="rule"><div class="rule-head"><span class="n">R' + (i + 1) + "</span><h4>" + rich(r.title) + "</h4></div>" +
        '<ul>' + r.items.map(function (it) { return "<li>" + rich(it) + "</li>"; }).join("") + "</ul></div>";
    }).join("");

    var changelog = (P.changelog || []).map(function (c) {
      return '<div class="cl-item"><span class="v">v' + esc(c.version) + "</span><span>" + rich(c.note) + "</span></div>";
    }).join("");

    var principles = (S.principles || []).map(function (p) { return "<li>" + rich(p) + "</li>"; }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">Self-Eval &amp; Playbook · ' + esc(P.version || "") + "</p>" +
      '<h1 class="display" style="font-size:clamp(1.8rem,5vw,2.7rem)">스스로 채점하고,<br><em>룰을 고친다</em></h1>' +
      '<p class="lede">브리핑은 매 회차 채점된다. 점수는 자랑이 아니라 다음 회차에서 버릴 패턴과 새로 확인할 1차 데이터를 정하기 위해 존재한다.</p>' +

      '<section class="sec">' + sectionHead("SCORE", "직전 회차 자가평가", S.gradedLabel || "") +
      '<div class="card"><div class="score-hero">' +
      '<div class="ring" style="--pct:' + pct + '"><div class="in"><b>' + total + "</b><span>/ " + (S.max || 100) + " POINTS</span></div></div>" +
      '<div class="crit">' + crit + "</div></div>" +
      (S.verdict ? '<p class="tiny" style="margin:16px 0 0;color:var(--ink-3)">' + rich(S.verdict) + "</p>" : "") +
      "</div></section>" +

      (principles ? '<section class="sec">' + sectionHead("GRADE", "채점 기준", "4 × 25 pts") +
        '<div class="callout quiet">' + blockList({ ordered: true, items: S.principles }) + "</div></section>" : "") +

      '<section class="sec">' + sectionHead("LOG", "평가 로그", "Chronological") + logs + "</section>" +

      '<section class="sec">' + sectionHead("RULES", "현재 룰북 · " + (P.version || ""), "Last updated " + (P.updatedLabel || "")) +
      rules +
      (P.watch ? '<div class="callout" style="margin-top:6px"><span class="ct">현재 추적 변수</span>' +
        blockList({ items: P.watch }) + "</div>" : "") +
      "</section>" +

      (changelog ? '<section class="sec">' + sectionHead("VER", "룰북 변경 이력", "Version log") +
        '<div class="changelog">' + changelog + "</div></section>" : "") +
      "</div>";
  }

  /* ----------------------------------------------------------------- shell */

  var VIEWS = { overview: viewOverview, conviction: viewConviction, rally: viewRally, screener: viewScreener, deepdive: viewDeepDive, frontier: viewFrontier, ledger: viewLedger, system: viewSystem };

  function currentView() {
    var h = (location.hash || "#overview").replace("#", "");
    return VIEWS[h] ? h : "overview";
  }

  function render() {
    state.view = currentView();
    app.innerHTML = VIEWS[state.view]();
    document.querySelectorAll("[data-nav]").forEach(function (a) {
      a.classList.toggle("is-active", a.getAttribute("data-nav") === state.view);
      if (a.getAttribute("data-nav") === state.view) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    document.title = "10X Research Desk — " + ({ overview: "Briefing", conviction: "Conviction", rally: "2차 랠리 가설", screener: "Radar", deepdive: "Deep-Dive", frontier: "Frontier Lab", ledger: "Idea Ledger", system: "Playbook" })[state.view];
  }

  app.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-act]");
    if (!btn) return;
    var act = btn.getAttribute("data-act");
    var val = btn.getAttribute("data-val");
    if (act === "alloc") { state.alloc = val; render(); }
    if (act === "filter") { state.filter = val; render(); }
    if (act === "memo") { state.memoIdx = parseInt(val, 10) || 0; render(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    if (act === "screener") { state.screenerIdx = parseInt(val, 10) || 0; render(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    if (act === "frontier") { state.frontierIdx = parseInt(val, 10) || 0; render(); window.scrollTo({ top: 0, behavior: "smooth" }); }
  });

  window.addEventListener("hashchange", function () {
    render();
    window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
  });

  function fail(err) {
    app.innerHTML = '<div class="view"><div class="callout warn"><span class="ct">데이터 로드 실패</span>' +
      "data/ 폴더의 JSON을 읽지 못했다. <b>" + esc(err && err.message ? err.message : err) + "</b><br>" +
      "publish.sh로 데이터를 생성·검증한 뒤 다시 배포할 것.</div></div>";
    console.error(err);
  }

  function boot() {
    var bust = "?v=" + Date.now();
    Promise.all(FILES.map(function (f) {
      return fetch("data/" + f + ".json" + bust, { cache: "no-store" }).then(function (r) {
        if (!r.ok) throw new Error(f + ".json → HTTP " + r.status);
        return r.json();
      });
    })).then(function (res) {
      FILES.forEach(function (f, i) { D[f] = res[i]; });
      var head = document.getElementById("head-updated");
      if (head) head.textContent = fmtDate(D.meta.updatedAt);
      var fv = document.getElementById("foot-version");
      if (fv) fv.textContent = "DATA " + (D.meta.dataVersion || "—") + " · " + (D.playbook && D.playbook.version ? D.playbook.version.toUpperCase() : "");
      render();
      window.__deskReady = true;
    }).catch(fail);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
