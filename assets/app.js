/* ==========================================================================
   10X Research Desk — v3.0 (5 tabs)
   Thesis (L0) · Radar (L1) · Conviction (L2) · Journal (L3) · Training (L4)
   Data contract: data/*.json  ·  Renderer: this file only
   ========================================================================== */
(function () {
  "use strict";

  var FILES = ["meta", "thesis", "radar", "conviction", "journal", "training"];
  var D = {};
  var app = document.getElementById("app");
  var state = { view: "thesis", ledgerFilter: "all" };

  /* ---------------------------------------------------------------- utils */

  function esc(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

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
    } catch (e) { return iso; }
  }

  function num(v, d) {
    if (v === null || v === undefined || v === "") return "—";
    var n = Number(v);
    return isNaN(n) ? String(v) : n.toFixed(d === undefined ? 2 : d);
  }

  function pct(v, d) {
    if (v === null || v === undefined) return "—";
    var n = Number(v);
    return isNaN(n) ? "—" : (n > 0 ? "+" : "") + n.toFixed(d === undefined ? 1 : d) + "%";
  }

  /* --------------------------------------------------------------- blocks */

  function secHead(num, title, aside) {
    return '<div class="sec-head"><span class="num">' + esc(num) + "</span><h2>" + title + "</h2>" +
      (aside ? '<span class="aside">' + esc(aside) + "</span>" : "") + "</div>";
  }

  function stats(list) {
    return '<div class="stats">' + (list || []).map(function (s) {
      return '<div class="stat ' + esc(s.tone || "") + '"><span class="k">' + esc(s.k) + "</span>" +
        '<span class="v">' + rich(s.v) + "</span>" +
        (s.n ? '<span class="n">' + rich(s.n) + "</span>" : "") + "</div>";
    }).join("") + "</div>";
  }

  function table(cols, rows, align, note) {
    var head = cols.map(function (c, i) {
      return "<th" + (align && align[i] === "r" ? ' class="num"' : "") + ">" + esc(c) + "</th>";
    }).join("");
    var body = rows.map(function (r) {
      return "<tr>" + r.map(function (c, i) {
        var tag = i === 0 ? "th" : "td";
        return "<" + tag + (align && align[i] === "r" ? ' class="num"' : "") + ">" + rich(c) + "</" + tag + ">";
      }).join("") + "</tr>";
    }).join("");
    return '<div class="tw"><table><thead><tr>' + head + "</tr></thead><tbody>" + body + "</tbody></table>" +
      (note ? '<div class="t-note">' + rich(note) + "</div>" : "") + "</div>";
  }

  function kpiList(rows) {
    return '<div class="kpi-list">' + rows.map(function (r) {
      return '<div class="kpi"><span class="k">' + rich(r[0]) + '</span><span class="v">' + rich(r[1]) +
        (r[2] ? "<small>" + rich(r[2]) + "</small>" : "") + "</span></div>";
    }).join("") + "</div>";
  }

  function list(items, ordered) {
    var tag = ordered ? "ol" : "ul";
    return "<" + tag + ' class="clean">' + (items || []).map(function (t) { return "<li>" + rich(t) + "</li>"; }).join("") + "</" + tag + ">";
  }

  function callout(title, body, tone) {
    return '<div class="callout ' + esc(tone || "") + '">' +
      (title ? '<span class="ct">' + rich(title) + "</span>" : "") + rich(body) + "</div>";
  }

  function pill(text, tone) {
    return '<span class="pill ' + esc(tone || "") + ' dot">' + esc(text) + "</span>";
  }

  function grade(g) {
    return '<span class="grade ' + esc(g) + '" title="등급 ' + esc(g) + '">' + esc(g) + "</span>";
  }

  function statePill(s) {
    var tone = s === "관측" ? "active" : (s === "미관측" ? "drop" : "wait");
    return '<span class="pill ' + tone + ' dot">' + esc(s) + "</span>";
  }

  /* --------------------------------------------------------------- thesis */

  function missionBand(M) {
    if (!M) return "";
    var cards = (M.stages || []).map(function (s) {
      var on = s.stage === M.current;
      return '<div class="mission-stage' + (on ? " on" : "") + '">' +
        '<div class="row" style="justify-content:space-between;align-items:baseline"><span class="mono tiny muted">' + esc(s.stage) + "</span>" +
        (on ? '<span class="pill active dot">현재</span>' : "") + "</div>" +
        '<div class="ms-x">' + esc(s.multiple) + "</div>" +
        '<div class="ms-f">' + esc(s.focus) + "</div>" +
        '<p class="tiny">' + rich(s.rule) + "</p>" +
        '<span class="foot">' + esc(s.ban) + "</span></div>";
    }).join("");
    return '<section class="sec"><div class="card mission">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:4px">' +
      '<span class="mono tiny muted">' + esc(M.label) + "</span>" +
      '<b style="font-size:15px;letter-spacing:-.02em">' + rich(M.headline) + "</b></div>" +
      '<div class="grid g-3" style="margin:12px 0 14px">' + cards + "</div>" +
      '<p class="tiny" style="color:var(--ink-3);line-height:1.7;margin:0">' + rich(M.rule) + "</p>" +
      '<p class="tiny muted" style="margin:8px 0 0">' + rich(M.switchRule) + "</p>" +
      "</div></section>";
  }

  function thesisCard(t) {
    var ev = (t.evidence || []).map(function (e) {
      return '<span class="km"><span class="k">' + esc(e.k) + '</span><span class="v">' + esc(e.v) +
        (e.date ? " · " + esc(e.date) : "") + "</span></span>";
    }).join("");
    var cands = (t.candidates || []).length
      ? '<div class="chips-line">' + t.candidates.map(function (c) {
          return '<span class="gate">' + esc(c) + "</span>";
        }).join("") + "</div>"
      : '<p class="tiny muted" style="margin:8px 0 0">연결 후보 없음 — 테제 후보 단계</p>';

    return '<article class="cand thesis-card">' +
      '<div class="cand-head">' +
      '<div class="cand-name"><b>' + esc(t.n) + " · " + rich(t.title) + "</b><small>남은 시간 " + esc(t.horizon) + "</small></div>" +
      pill(t.status, t.tone) +
      "</div>" +
      '<div class="cv-grid">' +
      '<div class="cv-block"><h5>① 물리적 제약</h5><p>' + rich(t.constraint) + "</p></div>" +
      '<div class="cv-block"><h5>② 병목</h5><p>' + rich(t.bottleneck) + "</p></div>" +
      '<div class="cv-block"><h5>③ 수혜 노드</h5><p>' + rich(t.beneficiaries) + "</p></div>" +
      '<div class="cv-block"><h5>④ 무효화</h5><p>' + rich(t.invalidation) + "</p></div>" +
      "</div>" +
      '<div class="km-row cv-ev">' + ev + "</div>" +
      cands +
      "</article>";
  }


  function readingSection(R) {
    if (!R) return "";
    var cards = (R.items || []).map(function (w) {
      var src = (w.sources || []).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("");
      return '<div class="watch w-card"><div class="row" style="justify-content:space-between;align-items:center;gap:8px">' +
        '<span class="tag ' + (w.status === "가동" ? "green" : "") + '">' + esc(w.n) + "</span>" +
        '<span class="mono tiny muted">' + esc(w.cadence) + " · " + esc(w.status) + "</span></div>" +
        "<h4>" + esc(w.name) + "</h4>" +
        '<p class="cv-oneline">' + rich(w.question) + "</p>" +
        '<ul class="src-mini">' + src + "</ul>" +
        '<p class="tiny" style="color:var(--ink-2);line-height:1.65;margin:8px 0 0">' + rich(w.example) + "</p>" +
        '<span class="foot">' + rich(w.forced) + "</span></div>";
    }).join("");

    var flow = kpiList((R.flow || []).map(function (f) { return [f.k, f.v]; }));

    return '<section class="sec">' + secHead("02", R.title, "W1~W6 · 비뉴스") +
      '<p class="small-lede">' + rich(R.intro) + "</p>" +
      '<div class="grid g-3">' + cards + "</div>" +
      '<div class="grid g-2" style="margin-top:14px">' +
      '<div class="card">' + flow + "</div>" +
      callout("운영 규칙", R.rule + "\n\n" + R.output, "quiet") +
      "</div></section>";
  }

  function viewThesis() {
    var T = D.thesis;
    var L = T.liquidity || {};
    var v = L.verdict || {};

    var theses = (T.theses || []).map(thesisCard).join("");

    var gauges = (L.gauges || []).map(function (g) {
      return '<div class="kpi"><span class="k">' + esc(g.n + " " + g.name) + "</span>" +
        '<span class="v">' + pill(g.verdict, g.tone) + "<small>" + rich(g.current) + "</small></span></div>";
    }).join("");

    var credit = table(["지표", "값", "기준일", "임계", "판정"],
      (L.credit || []).map(function (c) { return [c.k, c.v, c.date, c.threshold, c.verdict]; }),
      ["l", "r", "l", "l", "l"], L.source);

    var watch = (T.watch || []).map(function (w) {
      return '<div class="watch"><span class="tag ' + (w.tag === "12/9" ? "red" : "") + '">' + esc(w.tag) + "</span>" +
        "<h4>" + rich(w.title) + "</h4><p>" + rich(w.body) + "</p>" +
        '<span class="foot">' + rich(w.foot) + "</span></div>";
    }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(T.eyebrow) + " · " + esc(T.asOf) + "</p>" +
      '<h1 class="display">' + T.headline + "</h1>" +
      '<p class="lede">' + rich(T.lede) + "</p>" +
      missionBand(T.mission) +
      '<section class="sec">' + stats(T.stats) + "</section>" +
      callout("L0 규칙", T.changeRule, "quiet") +
      '<section class="sec">' + secHead("01", (T.theses || []).length + "대 테제", "물리적 제약 → 병목 → 수혜") +
      '<div class="stack">' + theses + "</div>" +
      ((T.parked || []).length ? '<div class="card" style="margin-top:14px"><span class="mono tiny muted">보류 테제 풀 — 테제가 아니라 관측 항목</span>' +
        table(["#", "보류 사유", "상태"], (T.parked || []).map(function (x) { return [x.n + " · " + x.title, x.reason, x.status]; }), ["l", "l", "l"]) + "</div>" : "") +
      "</section>" +
      readingSection(T.reading) +
      '<section class="sec">' + secHead("03", L.title || "유동성·신용", esc(L.asOf || "")) +
      '<div class="card">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;margin-bottom:14px;flex-wrap:wrap;gap:10px">' +
      '<span class="mono tiny muted">무효화 ' + esc(v.broken) + " · 경계 " + esc(v.warn) + " · 유지 " + esc(v.hold) + "</span>" +
      '<span class="pill ' + (v.warn >= 3 ? "wait" : "active") + ' dot">' + esc(v.label) + "</span></div>" +
      '<div class="kpi-list">' + gauges + "</div>" +
      (L.note ? '<p class="tiny muted" style="margin:14px 0 0">' + rich(L.note) + "</p>" : "") +
      "</div>" +
      '<div style="margin-top:14px">' + credit + "</div></section>" +
      '<section class="sec">' + secHead("04", "다음 확인 지점", "4 items") +
      '<div class="grid g-2">' + watch + "</div></section>" +
      "</div>";
  }

  /* ---------------------------------------------------------------- radar */

  function spark(series) {
    var years = Object.keys(series || {}).sort(function (a, b) { return Number(a) - Number(b); });
    if (!years.length) return "";
    var vals = years.map(function (y) { return Number(series[y]); });
    var max = Math.max.apply(null, vals) || 1;
    var bars = years.map(function (y, i) {
      var h = Math.max(6, Math.round((vals[i] / max) * 40));
      var hot = vals[i] >= 1.5 ? " hot" : (vals[i] < 0.9 ? " cold" : "");
      return '<i class="' + hot.trim() + '" style="height:' + h + 'px" title="' + esc(y) + " · " + num(vals[i]) + '"></i>';
    }).join("");
    return '<div class="spark" aria-hidden="true">' + bars + "</div>" +
      '<div class="spark-x mono tiny muted"><span>' + esc(years[0]) + "</span><span>" + esc(years[years.length - 1]) + "</span></div>";
  }

  function highlightCard(h) {
    return '<article class="cand hl-card">' +
      '<div class="cand-head"><div class="cand-name"><b>' + esc(h.ticker) + "</b><small>" + esc(h.title) + "</small></div>" +
      '<div class="cand-score"><b>' + num(h.ratio) + '</b><span>CAPEX/D&A</span></div></div>' +
      '<p class="cand-oneline">' + rich(h.body) + "</p>" +
      spark(h.series) +
      '<div class="km-row" style="margin-top:10px">' +
      '<span class="km"><span class="k">3년 전</span><span class="v">' + num(h.base) + " (" + esc(h.baseFy || "—") + ")</span></span>" +
      '<span class="km"><span class="k">자산증가</span><span class="v">' + pct(h.assetGrowth) + "</span></span>" +
      "</div></article>";
  }

  var SIG = { ignition: "점화", normal: "정상", drought: "가뭄", unknown: "미확인" };

  function industryCard(ind) {
    var rows = (ind.members || []).map(function (m) {
      return ["<b>" + esc(m.ticker) + "</b>", num(m.ratio), num(m.prev), num(m.base) + " (" + esc(m.baseFy === null || m.baseFy === undefined ? "—" : m.baseFy) + ")",
        pct(m.assetGrowth), SIG[m.signal] || m.signal];
    });
    var c = ind.counts || {};
    return '<div class="card" style="margin-bottom:14px">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:6px">' +
      "<b style=\"font-size:16px;letter-spacing:-.02em\">" + esc(ind.name) + "</b>" +
      '<span class="mono tiny muted">중앙값 ' + num(ind.median) + " · 점화 " + esc(c.ignition || 0) + " / 정상 " + esc(c.normal || 0) +
      " / 가뭄 " + esc(c.drought || 0) + "</span></div>" +
      (ind.question ? '<p class="tiny" style="margin:0 0 12px;color:var(--ink-3);line-height:1.7">' + rich(ind.question) + "</p>" : "") +
      (rows.length ? table(["티커", "최근", "직전", "3년 전", "자산증가", "신호"], rows, ["l", "r", "r", "r", "r", "l"]) :
        '<p class="tiny muted">데이터 없음 — 한국 종목은 CIK 미수집</p>') +
      "</div>";
  }

  function filingsTable(f) {    var rows = (f.rows || []).map(function (r) {
      var forms = (r.filings || []).map(function (x) {
        var label = x.form + " · " + (x.filed || "");
        return x.url
          ? '<a href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer">' + esc(label) + "</a>"
          : esc(label);
      }).join("<br>");
      return ["<b>" + esc(r.ticker) + "</b><br><span class=\"tiny muted\">" + esc(r.name) + "</span>",
        r.newCount > 0 ? '<span class="flag">NEW ' + esc(r.newCount) + "</span>" : "—",
        r.form4 || 0, forms];
    });
    return table(["티커", "신규", "Form4 30d", "최근 추적 공시"], rows, ["l", "l", "r", "l"], f.note);
  }

  /* ------------------------------------------------- 비뉴스 세상 읽기 */

  function wvLink(url, label) {
    return url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + rich(label) + "</a>" : rich(label);
  }

  function wvBucket(title, tone, kindLabel, rows, emptyText) {
    var body = rows.length
      ? rows.map(function (r) {
          return '<div class="tk-row ' + esc(tone) + '"><span class="tk-kind">' + esc(kindLabel) +
            '</span><div class="tk-body"><b>' + rich(r[0]) + "</b>" +
            (r[1] ? "<p>" + rich(r[1]) + "</p>" : "") + (r[2] ? '<p class="tiny muted">' + rich(r[2]) + "</p>" : "") +
            "</div></div>";
        }).join("")
      : '<p class="tiny muted">' + esc(emptyText) + "</p>";
    return '<div class="card" style="margin-bottom:14px"><span class="mono tiny muted">' + esc(title) +
      '</span><div class="tk-rows">' + body + "</div></div>";
  }

  function worldviewSection(W) {
    if (!W || !W.liquidity) return "";
    var L = W.liquidity, net = L.net || {}, P = W.policy || {}, T = W.tech || {}, I = W.invest || {};
    var tone = L.tone === "green" ? "active" : (L.tone === "drop" ? "drop" : "wait");
    var c = I.counts || {};

    var flags = (L.flags || []).map(function (f) {
      return '<span class="km"><span class="k">' + esc(f.k) + '</span><span class="v">' + esc(f.v) +
        " · " + esc(f.state) + "</span></span>";
    }).join("");

    var head = kpiList([
      ["유동성 배관", esc(L.label) + " " + fmtSigned(L.score), "가중 점수 ±0.35"],
      ["순유동성", Number(net.value_bn || 0).toLocaleString() + "십억$",
        (net.as_of || "") + " · " + (net.formula || "")],
      ["4주 / 13주", fmtSigned(net.chg_4w_bn) + " / " + fmtSigned(net.chg_13w_bn) + "십억$"],
      ["정책 / 투자", esc(P.candidates) + "건 / " + esc(c.candidate) + "건", "정책 후보 / 투자 연결 후보"]
    ]);

    var liqRows = (L.rows || []).map(function (r) {
      return [r.name, r.missing ? "—" : r.value, r.missing ? "—" : r.chg4, r.missing ? "—" : r.chg13, r.as_of || "—"];
    });

    var polRows = (P.items || []).map(function (i) {
      var dup = (i.n || 1) > 1 ? " (외 " + (i.n - 1) + "건)" : "";
      return [wvLink(i.url, i.title) + dup, i.agency, i.published, (i.tags || []).join(" · "),
        i.hard ? '<span class="flag">후보</span>' : "관찰"];
    });

    var arxRows = (T.arxiv || []).map(function (t) {
      return [t.name, t.recent, t.prior, "x" + num(t.rel), t.window + "일", t.thesis || "—"];
    });

    var ghRows = (T.github || []).map(function (t) {
      var top = t.top || {};
      return [t.name, t.window + "일", t.count, wvLink(top.url, top.repo || "—"), top.stars ? "★" + top.stars.toLocaleString() : "—"];
    });

    var cands = (I.candidates || []).map(function (x) {
      return [x.signal, x.why, "테제 " + (x.thesis || "—") + " · " + (x.horizon || "—") + " · 확인: " + (x.check || "")];
    });
    var risks = (I.risk || []).map(function (x) { return [x.signal, x.why, x.check || ""]; });
    var refl = (I.reflected || []).map(function (x) { return [x.signal, x.why]; });
    var cult = (I.culture || []).map(function (x) { return [x.signal, x.why]; });

    return '<section class="sec">' +
      secHead("05", "비뉴스 세상 읽기", "W1·W2·W3·W4 · " + (W.asOf || "")) +
      '<p class="small-lede">' + rich(W.lede) + "</p>" +
      '<div class="card">' + head +
      (flags ? '<div class="km-row" style="margin-top:12px">' + flags + "</div>" : "") +
      "</div>" +
      ((W.answer || []).length ? '<div style="margin-top:14px">' +
        callout("이게 투자에 돈이 되는가", (W.answer || []).join("\n\n"), "quiet") + "</div>" : "") +
      '<div style="margin-top:14px">' + secHead("a", "유동성 배관 실측", "FRED · 주 1회 판정") +
      table(["계열", "최근값", "4주", "13주", "기준일"], liqRows, ["l", "r", "r", "r", "l"],
        "순유동성 = (연준 총자산 − 재무부 TGA) − 역레포. 수집 실패는 빈칸으로 남기고 0으로 채우지 않는다.") +
      "</div>" +
      '<div style="margin-top:14px">' + secHead("b", "제도가 강제하는 경로", "Federal Register " + ((P.window || {}).days || "") + "일 · " + esc(P.total) + "건") +
      table(["문서", "기관", "발행", "분류", "판정"], polRows, ["l", "l", "l", "l", "l"],
        "후보 = 점수 8 이상 + 시행일·의견마감·최종규칙. 날짜 없는 공고는 교양으로 내린다. 반덤핑·상계 개별 사건 " + esc(P.adcvd) + "건은 건수로만 센다.") +
      "</div>" +
      '<div style="margin-top:14px">' + secHead("c", "기술·인재 흐름", "arXiv " + esc(T.arxivBase) + " 중앙값 보정 · GitHub") +
      table(["arXiv 주제", "최근", "직전", "rel", "창", "테제"], arxRows, ["l", "r", "r", "r", "r", "l"],
        T.arxivCaveat) +
      '<div style="margin-top:14px">' + table(["GitHub 테마", "창", "저장소", "최상위", "★"], ghRows, ["l", "r", "r", "l", "r"], T.githubNote) + "</div>" +
      "</div>" +
      '<div style="margin-top:18px">' + secHead("d", "투자 연결 필터", "후보 " + esc(c.candidate) + " · 기반영 " + esc(c.reflected) + " · 교양 " + esc(c.culture)) +
      wvBucket("✅ 투자 연결 후보", "hot", "후보", cands, "없음 — 후보가 없는 주는 후보가 없다고 쓴다.") +
      wvBucket("⚠️ 리스크 축소 신호", "wait", "경계", risks, "없음") +
      wvBucket("⛔ 기반영 — 가격에 이미 있거나 방향 정보가 없음", "drop", "배제", refl, "없음") +
      wvBucket("📚 교양 참고용 — 투자 배제", "", "교양", cult, "없음") +
      "</div>" +
      '<div style="margin-top:14px">' + table(["판정 규칙", "내용"], (W.method || []).map(function (m) { return [m[0], m[1]]; }), ["l", "l"]) +
      '<div class="src-group" style="margin-top:14px"><div class="src-list">' +
      (W.sources || []).map(function (s) {
        return '<a href="' + esc(s[1]) + '" target="_blank" rel="noopener noreferrer">' + esc(s[0]) + "</a>";
      }).join("") + "</div></div>" +
      '<p class="tiny muted" style="margin-top:10px">원문 리포트: ' + esc(W.report || "") + " · 생성 " + esc(W.generated || "") + "</p></div>" +
      "</section>";
  }

  function fmtSigned(v) {
    if (v === null || v === undefined) return "—";
    var n = Number(v);
    if (isNaN(n)) return "—";
    return (n > 0 ? "+" : "") + n.toFixed(2);
  }

  function viewRadar() {
    var R = D.radar;    var radarCards = (R.radars || []).map(function (r) {
      return '<div class="watch"><span class="tag ' + (r.tone === "active" ? "green" : r.tone === "wait" ? "red" : "") + '">' +
        esc(r.n + " · " + r.statusLabel) + "</span><h4>" + esc(r.name) + "</h4>" +
        '<p class="cv-oneline">' + rich(r.question) + "</p>" +
        '<p class="tiny" style="color:var(--ink-3);line-height:1.7">' + rich(r.note) + "</p></div>";
    }).join("");

    var hl = (R.highlights || []).map(highlightCard).join("");
    var inds = (R.industries || []).filter(function (i) { return (i.members || []).length; }).map(industryCard).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(R.eyebrow) + " · " + esc(R.asOf) + "</p>" +
      '<h1 class="display">' + R.headline + "</h1>" +
      '<p class="lede">' + rich(R.lede) + "</p>" +
      '<section class="sec">' + stats(R.stats) + "</section>" +
      '<section class="sec">' + secHead("01", "6개 레이더의 상태", "정직한 가동률") +
      '<div class="grid g-3">' + radarCards + "</div></section>" +
      '<section class="sec">' + secHead("02", "자본주기 발견", "SEC XBRL · 후행 3~12개월") +
      '<div class="grid g-2">' + hl + "</div></section>" +
      '<section class="sec">' + secHead("03", "산업별 실측", "6 산업 · 27 종목") + inds + "</section>" +
      '<section class="sec">' + secHead("04", "SEC 공시 감시", "EDGAR · " + esc(R.filings.asOf)) + filingsTable(R.filings) + "</section>" +
      worldviewSection(R.worldview) +
      '<section class="sec">' + secHead("06", R.method.title, "판정 규칙") +
      table(["항목", "규칙"], R.method.rows, ["l", "l"]) +
      '<div class="src-group" style="margin-top:14px"><div class="src-list">' +
      (R.source.items || []).map(function (s) {
        return '<a href="' + esc(s[1]) + '" target="_blank" rel="noopener noreferrer">' + esc(s[0]) + "</a>";
      }).join("") + "</div></div></section>" +
      "</div>";
  }

  /* ----------------------------------------------------------- conviction */

  function bearTable(bears) {
    var rows = (bears || []).map(function (b) {
      var verdict = b.ok === true ? "숫자 반증" : (b.ok === "부분" ? "부분" : "미반증");
      return [b.claim, b.refute, verdict];
    });
    return table(["Bear", "숫자 반증", "판정"], rows, ["l", "l", "l"]);
  }

  /* 악마의 변호인 — 숏 쪽 최선의 논리 3개와 1차 데이터 반증. 접힘 기본. */
  function redTeam(rt) {
    if (!rt || !(rt.lines || []).length) return "";
    var tone = { "통과": "active", "부분": "wait", "미반증": "drop" };
    var rows = rt.lines.map(function (l) {
      return ["<b>" + esc(l.n + ". " + (l.kind || "")) + "</b><br><span class=\"tiny muted\">" + rich(l.short || "") + "</span>",
        rich(l.trade || "—"), rich(l.refute || "—"),
        '<span class="pill ' + (tone[l.status] || "") + ' dot">' + esc(l.status || "—") + "</span>"];
    });
    return '<details class="more rt"><summary>Red Team — 악마의 변호인 · ' + esc(rt.verdict || "") + "</summary>" +
      '<p class="tiny muted" style="margin:10px 0 0">' + rich(rt.gate || "") + "</p>" +
      table(["숏 논리", "숏의 거래", "1차 데이터 반증", "판정"], rows, ["l", "l", "l", "l"]) +
      (rt.nextCheck ? '<p class="tiny muted" style="margin:8px 0 0">다음 반증 — ' + rich(rt.nextCheck) + "</p>" : "") +
      "</details>";
  }

  function contradictionBand(ct) {
    if (!ct) return "";
    var rows = (ct.lines || []).map(function (l, i) {
      return '<div class="ct-line' + (i === 0 ? " hot" : "") + '"><span class="ct-k">' + esc(l.k) + "</span>" +
        '<div class="ct-v">' + rich(l.v) + "</div></div>";
    }).join("");
    return '<section class="sec"><div class="card ticket ct-band">' +
      '<span class="mono tiny muted">' + esc(ct.label || "") + "</span>" + rows +
      (ct.note ? '<p class="tiny muted" style="margin:10px 0 0">' + rich(ct.note) + "</p>" : "") +
      "</div></section>";
  }

  /* 경영진·오너십 (§2-c) — 창업자·내부자 매수·약속 이행·자본배분. 접힘 기본은 아니고 열어 둔다.
     카드에는 같은 후보의 CEO 프로파일(data/ceo_profiles.json → conviction.ceo)을 함께 붙인다. */
  function ceoProfile(ticker) {
    var rows = ((D.conviction || {}).ceo || {}).rows || [];
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].ticker === ticker) return rows[i];
    }
    return null;
  }

  function ceoMini(p) {
    if (!p) return "";
    function line(k, v) {
      return '<div class="tier-line"><span class="k">' + esc(k) + '</span><div class="v">' + rich(v) + "</div></div>";
    }
    return '<div class="ceo-mini">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;gap:8px">' +
      '<span class="mono tiny muted">CEO 프로파일 · 스토킹 급</span>' +
      '<span class="ceo-total">' + esc(p.total) + '<span>/100 · ' + esc(p.rank) + "위</span></span></div>" +
      line("인물", p.company + " · " + p.name) +
      line("출신·이력", p.origin) +
      line("네트워크", p.network) +
      line("지분·매매", p.skin) +
      line("평판", p.reputation) +
      "</div>";
  }

  function mgmtBlock(m, ticker) {
    if (!m) return "";
    function row(k, v) {
      return '<div class="mgmt-row"><span class="k">' + esc(k) + '</span><div class="v">' + rich(v || "미확인") + "</div></div>";
    }
    return '<details class="more mgmt" open><summary>경영진 · 오너십 (§2-c) — ' + rich(m.verdict || "미확인") + "</summary>" +
      ceoMini(ceoProfile(ticker)) +
      '<div class="mgmt-grid">' +
      row("오너십·Skin", m.ownership) + row("약속 이행", m.execution) +
      row("자본배분", m.capital) + row("정직성·소통", m.candor) +
      "</div>" +
      (m.source ? '<p class="tiny muted" style="margin:8px 0 0">근거 — ' + rich(m.source) + "</p>" : "") +
      "</details>";
  }

  function convictionCard(c) {
    var four = list(c.cells.four || [], true);
    var pie = kpiList([
      ["시장 요구", c.cells.pie.market],
      ["우리 추정", c.cells.pie.ours],
      ["격차", c.cells.pie.gap]
    ]);
    var f = c.cells.factors || {};
    var ev = (c.evidence || []).map(function (e) {
      return [e.k, e.v, e.date || "—", e.state || "—"];
    });

    return '<article class="cand cv-card">' +
      '<div class="cand-head">' +
      '<div class="cand-name"><b>' + rich(c.name) + "</b><small>" + esc(c.ticker) + " · " + esc(c.exchange) + " · " + esc(c.thesis) + " · L1 " + esc(c.lens) + "</small></div>" +
      grade(c.grade) +
      pill(c.status, c.tone) +
      "</div>" +
      '<p class="cand-oneline">' + rich(c.oneLiner) + "</p>" +
      (c.changed ? '<p class="tiny muted" style="margin:0 0 6px">등급 변경: ' + esc(c.changed.from) + " → <b>" + esc(c.changed.to) + "</b> · " + rich(c.changed.reason) + "</p>" : "") +
      '<div class="cv-grid">' +
      '<div class="cv-block"><h5>① 2분 4문장</h5>' + four + "</div>" +
      '<div class="cv-block"><h5>② PIE 역산</h5>' + pie + "</div>" +
      '<div class="cv-block"><h5>③ 4요소</h5><p><b>불가역</b> — ' + rich(f.logic) + "</p><p><b>오해</b> — " + rich(f.misread) + "</p><p><b>하방</b> — " + rich(f.downside) + "</p></div>" +
      '<div class="cv-block"><h5>④ T+18개월</h5><p>' + rich(c.cells.t18) + "</p><h5 style=\"margin-top:10px\">⑤ 10년 도달점</h5><p>" + rich(c.cells.decade) + "</p></div>" +
      "</div>" +
      '<div class="res"><h5>⑥ Red Team 3개 — 숫자 반증</h5>' + bearTable(c.cells.bear) + "</div>" +
      redTeam(c.red_team) +
      mgmtBlock(c.mgmt, c.ticker) +
      '<div class="res"><h5>선행증거 (날짜·수치 없으면 빈칸)</h5>' +
      table(["지표", "최근값", "날짜", "상태"], ev, ["l", "l", "l", "l"],
        "관측 " + (c.evidence || []).filter(function (x) { return x.state === "관측"; }).length + " / 3") + "</div>" +
      '<div class="res-inval"><h5>무효화선 (구조)</h5>' + list(c.invalidation) + "</div>" +
      '<p class="cand-verdict"><b>오늘의 판단:</b> ' + rich(c.stance) + "</p>" +
      '<p class="mono tiny muted" style="margin:8px 0 0">' + esc(c.price) + " · " + esc(c.weight) + " · " + esc(c.journal) + "</p>" +
      "</article>";
  }

  function ticket(t) {
    if (!t) return "";
    var tone = { buy: "hot", wait: "wait", warn: "drop" };
    var rows = (t.items || []).map(function (it) {
      return '<div class="tk-row ' + (tone[it.kind] || "") + '"><span class="tk-kind">' + esc(it.kind === "buy" ? "확인" : it.kind === "warn" ? "경고" : "대기") + "</span>" +
        '<div class="tk-body"><b>' + rich(it.title) + "</b><p>" + rich(it.body) + "</p></div></div>";
    }).join("");
    return '<div class="card ticket">' +
      '<div class="tk-head"><div><span class="mono tiny muted">' + esc(t.label) + "</span>" +
      '<div class="tk-q">' + rich(t.question) + "</div></div>" +
      '<span class="pill ' + esc(t.tone) + ' dot tk-verdict">' + esc(t.verdict) + "</span></div>" +
      '<div class="tk-rows">' + rows + "</div></div>";
  }

  function boardAside(C) {
    var n = { A: 0, B: 0, C: 0, X: 0 };
    (C.board || []).forEach(function (b) { if (n[b.grade] !== undefined) n[b.grade] += 1; });
    return (C.board || []).length + "종 · A " + n.A + " · B " + n.B + " · C " + n.C + (n.X ? " · X " + n.X : "");
  }

  /* 수익 티어 — 10x / 5x / 2x. 숫자는 data/tier_candidates.json 에서 sync_v3.py 가 옮긴다. */

  function tierBlock(t) {
    var rows = (t.rows || []).map(function (r) {
      var role = r.role
        ? '<br><span class="pill ' + (String(r.role).indexOf("실전") === 0 ? "active" : "wait") + '" style="margin-top:4px">' + esc(r.role) + "</span>"
        : "";
      var head = "<b>" + esc(r.name) + '</b><br><span class="tiny muted">' + esc(r.ticker) + " · " + esc(r.exchange) + "</span>" + role;
      var price = "<b>" + esc(r.price) + '</b><br><span class="tiny muted">' + esc(r.mcap) + " · " + esc(r.dd) + "</span>";
      var math = '<b>' + esc(r.base) + '</b> / <span class="muted">' + esc(r.bull) + '</span><br><span class="tiny muted">' + rich(r.math) + "</span>";
      return [head, price, rich(r.contradiction), math, rich(r.invalidation), grade(r.grade)];
    });
    var cards = (t.rows || []).map(function (r) {
      function line(k, v) { return '<div class="tier-line"><span class="k">' + esc(k) + '</span><div class="v">' + v + "</div></div>"; }
      return '<article class="tier-card">' +
        '<div class="row" style="justify-content:space-between;align-items:flex-start;gap:8px">' +
        '<div><b>' + esc(r.name) + '</b><br><span class="tiny muted">' + esc(r.ticker) + " · " + esc(r.exchange) + "</span>" +
        (r.role ? '<br><span class="pill ' + (String(r.role).indexOf("실전") === 0 ? "active" : "wait") + '" style="margin-top:5px">' + esc(r.role) + "</span>" : "") + "</div>" +
        grade(r.grade) + "</div>" +
        line("가격 · 시총", "<b>" + esc(r.price) + '</b> <span class="tiny muted">' + esc(r.mcap) + " · " + esc(r.dd) + "</span>") +
        line("핵심 모순", rich(r.contradiction)) +
        line("Base / Bull", '<b>' + esc(r.base) + "</b> / " + esc(r.bull) + '<div class="tiny muted" style="margin-top:3px">' + rich(r.math) + "</div>") +
        line("무효화선", rich(r.invalidation)) +
        "</article>";
    }).join("");
    return '<div class="card tier-block" style="margin-bottom:14px">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:6px">' +
      '<div><span style="font-size:17px;font-weight:800;letter-spacing:-.02em">' + esc(t.mark) + " " + esc(t.name) + "</span>" +
      ' <span class="pill wait">' + esc(t.range) + "</span></div>" +
      '<span class="mono tiny muted">' + esc(t.count) + "종</span></div>" +
      (t.frame ? '<p class="tiny" style="margin:0 0 12px;color:var(--ink-3);line-height:1.7">' + rich(t.frame) + "</p>" : "") +
      '<div class="tier-wide">' + table(["종목", "가격 · 시총", "핵심 모순", "Base / Bull", "무효화선", "등급"], rows, ["l", "l", "l", "l", "l", "l"]) + "</div>" +
      '<div class="tier-cards">' + cards + "</div>" +
      ((t.rows || []).some(function (r) { return r.mgmt; })
        ? '<div class="tier-mgmt"><span class="mono tiny muted">경영진 · 오너십 — PLAYBOOK §2-c</span>' +
          '<div class="mgmt-grid" style="margin-top:8px">' +
          (t.rows || []).map(function (r) {
            return r.mgmt ? '<div class="mgmt-row"><span class="k">' + esc(r.ticker) + '</span><div class="v">' + rich(r.mgmt) + "</div></div>" : "";
          }).join("") + "</div></div>"
        : "") +
      (t.note ? '<p class="tiny muted" style="margin:10px 0 0;line-height:1.7">' + rich(t.note) + "</p>" : "") +
      "</div>";
  }

  function tierSection(T) {
    if (!T || !(T.tiers || []).length) return "";
    var blocks = T.tiers.map(tierBlock).join("");
    var legend = (T.legend || []).map(function (l) { return "<li>" + rich(l) + "</li>"; }).join("");
    var ex = (T.excluded || []).map(function (x) {
      return "<li><b>" + esc(x.ticker) + "</b> — " + rich(x.why) + "</li>";
    }).join("");
    return '<section class="sec">' + secHead("01", "수익 티어 — 10x / 5x / 2x", esc(T.as_of || "")) +
      '<p class="small-lede">' + rich(T.rule) + "</p>" +
      blocks +
      (legend ? '<div class="card" style="margin-bottom:14px">' + list(T.legend) + "</div>" : "") +
      (ex ? '<details class="more"><summary>산수 미달로 컷한 종목 · ' + (T.excluded || []).length + "</summary>" +
        '<ul class="clean tiny" style="margin-top:10px;line-height:1.9">' + ex + "</ul></details>" : "") +
      "</section>";
  }

  /* CEO·창업자 프로파일 — 데스크 data/ceo_profiles.json → conviction.ceo. 숫자는 sync_v3.py가 옮긴다. */
  var CEO_AXES = [["ownership", "오너십"], ["execution", "실행"], ["capital", "자본배분"], ["network", "네트워크"], ["reputation", "평판"]];

  function ceoSection(C) {
    var ceo = (C || {}).ceo;
    if (!ceo || !(ceo.rows || []).length) return "";
    var rows = ceo.rows.map(function (r) {
      var axes = CEO_AXES.map(function (a) {
        return '<span class="tiny muted">' + esc(a[1]) + '</span> <b>' + esc((r.axes || {})[a[0]]) + "</b>";
      }).join(" · ");
      return [
        "<b>" + esc(r.rank) + ". " + esc(r.name) + '</b><br><span class="tiny muted">' + esc(r.company) + " · " + esc(r.ticker) + "</span>",
        '<span class="ceo-total">' + esc(r.total) + '<span>/100</span></span>',
        axes,
        rich(r.verdict)
      ];
    });
    var cards = ceo.rows.map(function (r) {
      function line(k, v) {
        return '<div class="tier-line"><span class="k">' + esc(k) + '</span><div class="v">' + rich(v) + "</div></div>";
      }
      var axes = CEO_AXES.map(function (a) { return esc(a[1]) + " " + esc((r.axes || {})[a[0]]); }).join(" · ");
      return '<article class="tier-card">' +
        '<div class="row" style="justify-content:space-between;align-items:flex-start;gap:8px">' +
        '<div><b>' + esc(r.name) + '</b><br><span class="tiny muted">' + esc(r.company) + " · " + esc(r.ticker) + "</span></div>" +
        '<span class="ceo-total">' + esc(r.total) + '<span>/100</span></span></div>' +
        '<div class="ceo-axes mono tiny muted">' + axes + "</div>" +
        line("출신·이력", r.origin) + line("네트워크", r.network) +
        line("지분·매매", r.skin) + line("평판", r.reputation) + line("판정", r.verdict) +
        "</article>";
    }).join("");
    return '<section class="sec">' + secHead("01-b", "CEO·창업자 프로파일", "스토킹 급 · " + ceo.rows.length + "인 · " + esc(ceo.as_of || "")) +
      '<p class="small-lede">' + rich(ceo.rule) + "</p>" +
      '<div class="tier-wide ceo-table">' + table(["순위 · 인물", "총점", "축 점수 (오너십·실행·자본배분·네트워크·평판)", "판정"], rows, ["l", "r", "l", "l"]) + "</div>" +
      '<div class="tier-cards">' + cards + "</div>" +
      (ceo.note ? '<p class="tiny muted" style="margin:10px 0 0;line-height:1.7">' + rich(ceo.note) + "</p>" : "") +
      '<p class="mono tiny muted" style="margin:8px 0 0">원문 — ' + esc(ceo.source || "") + "</p>" +
      "</section>";
  }

  function viewConviction() {
    var C = D.conviction;
    var grades = (C.grades || []).map(function (g) {
      return '<div class="watch grade-card"><div class="row" style="gap:10px;align-items:center">' + grade(g.grade) +
        '<span class="mono tiny muted">' + esc(g.count) + "개</span></div>" +
        '<p class="tiny" style="margin:10px 0 6px;color:var(--ink-2);line-height:1.7">' + rich(g.condition) + "</p>" +
        '<span class="foot">' + rich(g.action) + "</span></div>";
    }).join("");

    var board = (C.board || []).map(convictionCard).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(C.eyebrow) + " · " + esc(C.asOf) + "</p>" +
      '<h1 class="display">' + C.headline + "</h1>" +
      '<p class="lede">' + rich(C.lede) + "</p>" +
      contradictionBand(C.contradiction) +
      '<section class="sec">' + stats(C.stats) +
      '<p class="mono tiny muted" style="margin:10px 0 0">' + esc(C.rule) + "</p></section>" +
      '<section class="sec">' + secHead("00", "Action Ticket", "11/30 월요일") + ticket(C.ticket) + "</section>" +
      tierSection(C.tiers) +
      ceoSection(C) +
      '<section class="sec">' + secHead("02", "확신 원장", boardAside(C)) +
      '<div class="stack">' + board + "</div>" +
      ((C.watchPool || []).length ? '<div class="card" style="margin-top:14px"><div class="row" style="justify-content:space-between;align-items:baseline;margin-bottom:8px;flex-wrap:wrap"><b style="font-size:15px">관찰 풀</b>' +
        '<span class="mono tiny muted">보드에서 내려온 것 — 삭제하지 않는다</span></div>' +
        table(["자산", "등급", "왜 내려왔나", "다시 올라오는 조건"],
          (C.watchPool || []).map(function (w) { return [w.name + " · " + w.ticker, w.grade, w.why, w.return]; }),
          ["l", "l", "l", "l"]) + "</div>" : "") +
      callout("보드에 올리지 않은 것", "<b>" + (C.excluded || []).join(" · ") + "</b><br>" + rich(C.excludedNote || ""), "quiet") +
      "</section>" +
      '<section class="sec">' + secHead("03", "등급 규칙", "A/B/C/X · 게이트 v2.2") +
      '<div class="grid g-4">' + grades + "</div></section>" +
      '<section class="sec">' + secHead("04", "리스크 규칙", "Sizing · Exit") +
      callout("v3.0", list(C.riskRules, true), "") + "</section>" +
      '<p class="tiny muted" style="margin-top:18px">' + rich(C.footnote) + "</p>" +
      "</div>";
  }

  /* -------------------------------------------------------------- journal */

  function journalEntry(e) {
    var rows = kpiList([
      ["본 예상", e.hypothesis],
      ["반대 시나리오", e.contrary + " (확률 " + e.contraryP + ")"],
      ["무효화", e.invalid],
      ["확신도", e.confidence],
      ["근거", (e.evidence || []).join(" · ")],
      ["집행", e.exec],
      ["과정 채점", "① " + e.process.a + " ② " + e.process.b + " ③ " + e.process.c + " ④ " + e.process.d]
    ]);
    return '<article class="round">' +
      '<div class="round-h"><span class="round-d">' + esc(e.id) + "</span>" +
      '<span style="font-weight:700;font-size:14.5px">' + rich(e.asset) + "</span>" +
      '<span class="round-l">' + esc(e.date) + " · " + esc(e.decision) + "</span>" +
      '<span class="pill active dot" style="margin-left:auto">' + esc(e.score) + "</span></div>" +
      rows +
      '<ul class="round-next"><li>결과: ' + rich(e.result) + "</li></ul></article>";
  }

  function portfolioBlock(P) {
    if (!P) return "";
    var slots = P.slots || {};
    var buf = P.buffer || {};
    var st = P.stage || {};
    var rows = (P.scenarios || []).map(function (r) {
      return [r.invested, r.loss, r.cash, r.buffer];
    });
    var stage = st.id ? '<div class="row" style="gap:8px;flex-wrap:wrap;margin-top:12px">' +
      '<span class="pill active dot">' + esc(st.label || ("Stage " + st.id)) + "</span>" +
      (st.totalMultiple ? '<span class="pill wait">' + esc(st.totalMultiple) + "</span>" : "") +
      '<span class="pill wait">단일 상한 ' + esc(num(st.singleCapPct, 0)) + "%</span>" +
      '<span class="pill wait">현금 버퍼 ' + esc(st.cashBufferPct || "20~30%") + "</span>" +
      '<span class="pill drop">' + esc(st.leverage || "레버리지 0") + "</span>" +
      (st.noBlowUp ? '<span class="pill drop">' + esc(st.noBlowUp) + "</span>" : "") + "</div>" +
      (st.transition ? '<p class="tiny muted" style="margin:8px 0 0;line-height:1.7">' + rich(st.transition) + "</p>" : "") : "";

    var kpi = '<div class="grid g-3" style="margin-top:14px">' +
      '<div class="card" style="padding:14px"><span class="mono tiny muted">실전 투입 비중</span>' +
      '<div style="font-size:26px;font-weight:800;letter-spacing:-0.02em;margin-top:4px">' + num(P.investedPct, 1) + "%</div></div>" +
      '<div class="card" style="padding:14px"><span class="mono tiny muted">현금 비중</span>' +
      '<div style="font-size:26px;font-weight:800;letter-spacing:-0.02em;margin-top:4px">' + num(P.cashPct, 1) + "%</div></div>" +
      '<div class="card" style="padding:14px"><span class="mono tiny muted">집중 슬롯</span>' +
      '<div style="font-size:26px;font-weight:800;letter-spacing:-0.02em;margin-top:4px">' + esc((slots.used || 0) + " / " + (slots.max || 3)) + "</div></div></div>";

    return '<div class="card">' +
      '<div class="row" style="justify-content:space-between;align-items:baseline;flex-wrap:wrap">' +
      '<b style="font-size:15px">' + esc(P.label) + "</b>" +
      '<span class="mono tiny muted">' + esc(P.asOf) + "</span></div>" +
      '<p class="tiny muted" style="margin:8px 0 0;line-height:1.7">' + rich(P.note) + "</p>" +
      stage +
      kpi +
      (slots.rule ? '<p class="tiny muted" style="margin:12px 0 0;line-height:1.7">' + rich(slots.rule) + "</p>" : "") +
      '<div style="margin-top:14px">' + table(["투입 비중", "-50% 시 계좌 손실", "남은 현금 비중", "생존 버퍼(현금/주식)"], rows, ["l", "r", "r", "r"], buf.note) + "</div>" +
      '<p class="tiny muted" style="margin:10px 0 0;line-height:1.7">' +
      ((P.positions || []).length ? "보유 " + P.positions.length + "종목" : "보유 0종목 — 첫 체결이 들어오는 날 표가 채워진다(체결 기록 원본은 로컬 `portfolio.md`).") +
      "</p>" +
      (P.rules ? '<div style="margin-top:12px">' + list(P.rules, true) + "</div>" : "") +
      "</div>";
  }

  function viewJournal() {
    var J = D.journal;
    var B = J.backfill || {};
    var M = J.monthly || {};
    var L = J.ledger || {};

    var ledgerRows = (L.items || []).map(function (i) {
      return ["<b>" + esc(i.id) + "</b>", esc(i.date), rich(i.name) + '<br><span class="tiny muted">' + esc(i.ticker) + " · " + esc(i.exchange) + "</span>",
        esc(i.bucket), esc(i.entry), esc(i.status), rich(i.thesis)];
    });

    var cal = (J.calendar || []).map(function (c) {
      return '<div class="tl-item' + (c.now ? " now" : "") + '"><div class="d">' + esc(c.date) + "</div>" +
        '<div class="t">' + rich(c.item) + '</div><div class="x">' + esc(c.target) + "</div></div>";
    }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(J.eyebrow) + " · " + esc(J.asOf) + "</p>" +
      '<h1 class="display">' + J.headline + "</h1>" +
      '<p class="lede">' + rich(J.lede) + "</p>" +
      '<section class="sec">' + stats(J.stats) + "</section>" +
      '<section class="sec">' + secHead("01", "기록 형식", "집행 전 4문장") +
      '<div class="grid g-2"><div class="card">' + kpiList(J.format.map(function (f) { return [f.k, f.v]; })) + "</div>" +
      '<div class="card">' + table(["항목", "0점", "1점", "2점"], J.rubric.map(function (r) { return [r.item, r.zero, r.one, r.two]; }), ["l", "l", "l", "l"]) + "</div></div></section>" +
      '<section class="sec">' + secHead("02", B.label, "평균 " + (B.avg || "—")) +
      callout("왜 소급했나", B.note, "warn") +
      table(["ID", "날짜", "자산", "판단", "집행 전 문장", "점수", "비고"],
        (B.rows || []).map(function (r) { return [r.id, r.date, r.asset, r.decision, r.sentence, r.score, r.note]; }),
        ["l", "l", "l", "l", "l", "r", "l"]) + "</section>" +
      '<section class="sec">' + secHead("03", "v3.0 판단 원장", (J.entries || []).length + "건") +
      '<div class="rounds">' + (J.entries || []).map(journalEntry).join("") + "</div></section>" +
      '<section class="sec">' + secHead("04", M.label, "total " + (M.total || "")) +
      table(["항목", "점수", "근거"], (M.rows || []).map(function (r) { return [r.item, r.score + " / " + r.max, r.note]; }), ["l", "r", "l"], M.target) +
      callout("이번 달의 정직한 자기 지적", list(M.critique, true), "quiet") + "</section>" +
      '<section class="sec">' + secHead("05", (J.portfolio || {}).label || "실전 계좌 원장", "집행 0건 · 현금 100%") +
      portfolioBlock(J.portfolio) + "</section>" +
      '<section class="sec">' + secHead("06", "만기·검토 달력", "Chronological") +
      '<div class="tl">' + cal + "</div></section>" +
      '<section class="sec">' + secHead("07", L.label, "기록 보존") +
      '<p class="tiny muted" style="margin:0 0 12px;line-height:1.7">' + rich(L.note) + "</p>" +
      table(["ID", "제시일", "자산", "구분", "진입가", "상태", "핵심 가설"], ledgerRows, ["l", "l", "l", "l", "r", "l", "l"]) +
      "</section></div>";
  }

  /* ------------------------------------------------------------- training */

  function viewTraining() {
    var T = D.training;
    var t = T.today;
    var sig = (t.signal || []).map(function (s) { return "<li>" + rich(s) + "</li>"; }).join("");
    var qs = (t.questions || []).map(function (q) {
      var body;
      if (q.type === "choice") {
        body = '<div class="q-opts">' + q.options.map(function (o) {
          return '<span class="q-opt"><b>' + esc(o.k) + "</b> " + esc(o.label) + "</span>";
        }).join("") + "</div>";
      } else {
        body = '<div class="q-line" aria-hidden="true"></div>';
      }
      return '<div class="q-item"><div class="q-head"><span class="q-n">Q' + esc(q.n) + "</span><b>" + rich(q.q) + "</b></div>" +
        body + '<p class="tiny muted" style="margin:8px 0 0">' + rich(q.hint) + "</p></div>";
    }).join("");

    var reveal = (t.reveal.lines || []).map(function (l) {
      return '<div class="round kv full" style="border:0;padding:8px 0"><div class="kv full"><div class="v"><b>' + esc(l.n + " " + l.k) +
        "</b> — " + rich(l.v) + "</div></div></div>";
    }).join("");

    return '<div class="view">' +
      '<p class="eyebrow">' + esc(T.eyebrow) + " · " + esc(T.asOf) + "</p>" +
      '<h1 class="display">' + T.headline + "</h1>" +
      '<p class="lede">' + rich(T.lede) + "</p>" +
      missionBand(T.mission) +
      '<section class="sec">' + stats(T.stats) + "</section>" +
      '<section class="sec">' + secHead("CARD #" + t.no, t.title, t.date + " · " + t.ticker) +
      '<div class="card ticket">' +
      '<span class="mono tiny muted">' + esc(t.signalLabel) + "</span>" +
      '<ul class="clean sig" style="margin-top:10px">' + sig + "</ul>" +
      "</div>" +
      '<div class="card" style="margin-top:14px">' + qs +
      (t.passNote ? '<p class="pass-note">' + rich(t.passNote) + "</p>" : "") +
      '<details class="more" style="margin-top:14px"><summary>' + esc(t.reveal.label) + "</summary>" +
      '<div style="margin-top:10px">' + reveal + "</div>" +
      '<p class="tiny muted" style="margin:10px 0 0">' + rich(t.answerRule) + "</p></details>" +
      '<p class="tiny" style="margin:14px 0 0;color:var(--ink-3);line-height:1.7"><b>왜 이 카드인가</b> — ' + rich(t.why) + "</p>" +
      "</div>" +
      '<p class="mono tiny muted" style="margin:12px 0 0">다음 확인 — ' + esc(t.nextCheck.date) + " · " + rich(t.nextCheck.metric) + "</p></section>" +
      '<section class="sec">' + secHead("01", "훈련 리듬", "매일 · 주 · 월 · 분기") +
      table(["주기", "장치", "형식", "산출"], (T.rhythm || []).map(function (r) { return [r.when, r.label, r.format, r.output]; }), ["l", "l", "l", "l"]) + "</section>" +
      '<section class="sec">' + secHead("02", "왜 이렇게 하는가", "원칙") +
      callout("", list(T.principles, true), "quiet") + "</section>" +
      '<section class="sec">' + secHead("03", "카드 보관함", (T.archive || []).length + "장") +
      '<div class="grid g-2">' + (T.archive || []).map(function (a) {
        return '<div class="watch"><span class="tag green">#' + esc(a.no) + "</span><h4>" + rich(a.title) + "</h4>" +
          '<p class="tiny muted">' + esc(a.date) + " · " + esc(a.ticker) + " · " + esc(a.status) + "</p></div>";
      }).join("") +
      '<div class="watch"><span class="tag red">NEXT</span><h4>' + esc(T.next.label) + "</h4><p>" + rich(T.next.body) + "</p>" +
      '<span class="foot">' + esc(T.next.ticker) + "</span></div></div></section>" +
      "</div>";
  }

  /* ----------------------------------------------------------------- shell */

  var VIEWS = { thesis: viewThesis, radar: viewRadar, conviction: viewConviction, journal: viewJournal, training: viewTraining };
  var TITLES = { thesis: "Thesis", radar: "Radar", conviction: "Conviction", journal: "Journal", training: "Training" };

  function currentView() {
    var h = (location.hash || "#thesis").replace("#", "");
    return VIEWS[h] ? h : "thesis";
  }

  function render() {
    state.view = currentView();
    app.innerHTML = VIEWS[state.view]();
    document.querySelectorAll("[data-nav]").forEach(function (a) {
      var on = a.getAttribute("data-nav") === state.view;
      a.classList.toggle("is-active", on);
      if (on) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    document.title = "10X Research Desk — " + TITLES[state.view];
  }

  window.addEventListener("hashchange", function () {
    render();
    window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
  });

  function fail(err) {
    app.innerHTML = '<div class="view"><div class="callout warn"><span class="ct">데이터 로드 실패</span>' +
      "data/ 폴더의 JSON을 읽지 못했다. <b>" + esc(err && err.message ? err.message : err) + "</b><br>" +
      "tools/selfcheck.py로 검증한 뒤 publish.sh로 다시 배포할 것.</div></div>";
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
      if (fv) fv.textContent = "DATA " + (D.meta.dataVersion || "—") + " · v3.0 (L0–L4)";
      render();
      window.__deskReady = true;
    }).catch(fail);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
