/* ==========================================================================
   10X Research Desk — letter renderer
   Letter · Memos · Tiers · Archive.  Legacy hashes (#thesis, #conviction,
   #journal, #radar, #training) route into the new sections.
   Data: data/*.json — letter.json is built by tools/sync_v3.py.
   ========================================================================== */
(function () {
  "use strict";

  var FILES = ["meta", "thesis", "radar", "conviction", "journal", "training", "letter", "insider"];
  var D = {};
  var app = document.getElementById("app");

  var ROUTES = {
    letter: { view: "letter", nav: "letter" },
    thesis: { view: "letter", nav: "letter" },
    memos: { view: "memos", nav: "memos" },
    conviction: { view: "memos", nav: "memos" },
    tiers: { view: "tiers", nav: "tiers" },
    archive: { view: "archive", nav: "archive", anchor: null },
    journal: { view: "archive", nav: "archive", anchor: "arc-journal" },
    radar: { view: "archive", nav: "archive", anchor: "arc-radar" },
    training: { view: "archive", nav: "archive", anchor: "arc-training" }
  };

  var TITLES = { letter: "Letter", memos: "Memos", tiers: "Tiers", archive: "Archive" };

  /* ---------------------------------------------------------------- utils */

  function esc(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function rich(s) {
    if (s === null || s === undefined) return "";
    var out = esc(s)
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
    return out;
  }

  function raw(s) { return s === null || s === undefined ? "" : String(s); }

  function num(v, d) {
    if (v === null || v === undefined || v === "") return "—";
    var n = Number(v);
    return isNaN(n) ? String(v) : n.toFixed(d === undefined ? 2 : d);
  }

  function pct(v, d) {
    if (v === null || v === undefined || v === "") return "—";
    var n = Number(v);
    if (isNaN(n)) return "—";
    return (n > 0 ? "+" : "") + n.toFixed(d === undefined ? 1 : d) + "%";
  }

  function usdDisp(s) {
    if (s === null || s === undefined || s === "") return "—";
    var t = String(s).trim();
    var m = t.match(/^([+-]?)([\d.,]+)\s*십억\$/);
    if (m) return m[1] + "$" + m[2] + "B";
    var k = t.match(/^([+-]?)([\d.,]+)\s*백만\$/);
    if (k) return k[1] + "$" + (Number(k[2].replace(/,/g, "")) / 1000).toFixed(1) + "B";
    return t;
  }

  function fmtStamp(iso) {
    if (!iso) return "—";
    var s = String(iso).replace("+09:00", "").replace(" KST", "").replace("T", " ");
    return s.slice(0, 16);
  }

  function join(list, sep) { return (list || []).filter(Boolean).join(sep || " · "); }

  function table(cols, rows, align, note) {
    var head = cols.map(function (c, i) {
      return "<th" + (align && align[i] === "r" ? ' class="num"' : "") + ">" + esc(c) + "</th>";
    }).join("");
    var body = rows.map(function (r) {
      return "<tr>" + r.map(function (c, i) {
        return "<td" + (align && align[i] === "r" ? ' class="num"' : "") + ">" + rich(c) + "</td>";
      }).join("") + "</tr>";
    }).join("");
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>' + head + "</tr></thead><tbody>" + body +
      "</tbody></table></div>" + (note ? '<p class="note">' + rich(note) + "</p>" : "");
  }

  function appendix(key, label) {
    var body = appendixBody(key);
    if (!body) return "";
    return '<details class="app"><summary><span class="lab">부록</span><span class="ttl">' +
      esc(label || "") + '</span><span class="plus"></span></summary><div class="app-body">' + body + "</div></details>";
  }

  function head(kicker, title, kickerClass) {
    return '<div class="' + (kickerClass || "sec-kicker") + '">' + esc(kicker) + "</div>" +
      '<h3 class="sec-title">' + esc(title) + "</h3>";
  }

  function paragraphs(list) {
    return (list || []).map(function (p) { return "<p>" + rich(p) + "</p>"; }).join("");
  }

  function facts(list) {
    if (!list || !list.length) return "";
    return '<div class="facts">' + list.map(function (f) {
      return '<div class="fact"><span class="k">' + esc(f.k) + '</span><span class="v">' + rich(f.v) + "</span></div>";
    }).join("") + "</div>";
  }

  /* ------------------------------------------------------- appendix bodies */

  function appendixBody(key) {
    if (key === "liquidity") return apLiquidity();
    if (key === "credit") return apCredit();
    if (key === "capex") return apCapex();
    if (key === "policy") return apPolicy();
    if (key === "hunt") return apHunt();
    if (key === "ceo") return apCeo();
    if (key === "tiers") return apTiers();
    if (key === "journal") return apJournal();
    if (key === "radar") return apRadar();
    if (key === "training") return apTraining();
    if (key.indexOf("memo:") === 0) return apMemo(key.slice(5));
    return "";
  }

  function apLiquidity() {
    var W = (D.radar && D.radar.worldview) || {};
    var L = W.liquidity || {};
    var rows = (L.rows || []).map(function (r) {
      return [r.name, r.id, usdDisp(r.value), usdDisp(r.chg4), usdDisp(r.chg13), r.note];
    });
    var sig = (L.signals || []).map(function (s) {
      return [s.k, usdDisp(s.v), usdDisp(s.t), num(s.s, 2), s.w, s.read];
    });
    return "<h4>순유동성 시계열 (13주)</h4>" +
      table(["기준일", "값"], (L.net && L.net.series || []).slice(-8).map(function (p) {
        return [p.date, "$" + Number(p.value).toFixed(1) + "B"];
      }), ["l", "r"]) +
      "<h4>6계열</h4>" + table(["계열", "ID", "값", "4주", "13주", "읽는 법"], rows, ["l", "l", "r", "r", "r", "l"]) +
      "<h4>방향 신호</h4>" + table(["신호", "값", "임계", "점수", "가중", "해석"], sig, ["l", "r", "r", "r", "r", "l"]) +
      '<p class="note">출처: ' + rich(L.source || "FRED") + " · 순유동성 = 연준 총자산 − TGA − 역레포.</p>";
  }

  function apCredit() {
    var T = D.thesis || {};
    var L = T.liquidity || {};
    var credit = (L.credit || []).map(function (c) { return [c.k, c.v, c.date, c.threshold, c.verdict]; });
    var gauges = (L.gauges || []).map(function (g) { return [g.n + " " + g.name, g.current, g.threshold, g.verdict]; });
    return "<h4>5대 계기판 (주 1회 판정 · " + esc(L.verdict && L.verdict.label || "") + ")</h4>" +
      table(["계기판", "현재", "임계", "판정"], gauges, ["l", "l", "l", "r"]) +
      "<h4>신용 5계열</h4>" + table(["지표", "값", "기준일", "임계", "판정"], credit, ["l", "r", "l", "l", "r"]) +
      '<p class="note">' + rich(L.note || "") + " 출처: " + rich(L.source || "") + "</p>";
  }

  function apCapex() {
    var R = D.radar || {};
    var inds = (R.industries || []).map(function (i) {
      var c = i.counts || {};
      return [i.name, num(i.median, 2), c.ignition || 0, c.drought || 0, c.normal || 0, (i.members || []).length];
    });
    var hl = (R.highlights || []).map(function (h) {
      return [h.ticker, num(h.ratio, 2), num(h.prev, 2), h.title, h.body];
    });
    var method = ((R.method || {}).rows || []).map(function (m) { return [m[0], m[1]]; });
    return "<h4>산업별 자본주기 (CAPEX/D&A)</h4>" +
      table(["산업", "중앙값", "점화", "가뭄", "정상", "종목"], inds, ["l", "r", "r", "r", "r", "r"]) +
      "<h4>27종목 중 주목 6</h4>" + table(["티커", "비율", "직전", "신호", "해설"], hl, ["l", "r", "r", "l", "l"]) +
      "<h4>판정 규칙</h4>" + table(["규칙", "내용"], method, ["l", "l"]);
  }

  function apPolicy() {
    var W = (D.radar && D.radar.worldview) || {};
    var P = W.policy || {};
    var items = (P.items || []).map(function (i) {
      return [i.published, i.agency, i.type, i.title, i.forced, i.url];
    });
    var counts = Object.keys(P.counts || {}).map(function (k) { return [k, P.counts[k]]; });
    var pres = (P.presidential || []).map(function (p) { return [p.published, p.type, p.eo || "", p.title]; });
    var html = '<p class="note">' + esc((P.window && P.window.from) || "") + " ~ " +
      esc((P.window && P.window.to) || "") + " · 문서 " + esc(P.total) + "건 · 후보 " +
      esc(P.candidates) + "건 · ADCVD " + esc(P.adcvd) + "건</p>" +
      "<h4>후보 전체</h4>" + table(["게재일", "기관", "유형", "제목", "강제 내용", "원문"], items, ["l", "l", "l", "l", "l", "l"]);
    if (counts.length) html += "<h4>분류별 건수</h4>" + table(["분류", "건수"], counts, ["l", "r"]);
    if (pres.length) html += "<h4>대통령 문서</h4>" + table(["게재", "유형", "EO", "제목"], pres, ["l", "l", "l", "l"]);
    return html;
  }

  function apHunt() {
    var C = D.conviction || {};
    var T = C.tiers || {};
    var ex = (T.excluded || []).map(function (e) { return [e.ticker, e.why]; });
    var pool = (C.watchPool || []).map(function (w) {
      return [w.ticker, w.name, w.thesis, w.grade, w.status, w.why, w.return];
    });
    return "<h4>컷된 원석</h4>" + table(["티커", "컷 사유"], ex, ["l", "l"]) +
      "<h4>관찰 풀</h4>" + table(["티커", "이름", "테제", "등급", "상태", "왜", "다시 볼 조건"], pool, ["l", "l", "l", "r", "l", "l", "l"]);
  }

  function apCeo() {
    var C = D.conviction || {};
    var ceo = C.ceo || {};
    var axes = ["ownership", "execution", "capital", "network", "reputation"];
    var rows = (ceo.rows || []).map(function (r) {
      var a = r.axes || {};
      return [r.rank, r.name, r.company, r.ticker, r.total, a.ownership, a.execution, a.capital, a.network, a.reputation, r.verdict];
    });
    var html = '<p class="note">' + rich(ceo.rule || "") + "</p>" +
      table(["#", "이름", "회사", "티커", "총점", "오너십", "실행", "자본", "네트워크", "평판", "판정"], rows,
        ["r", "l", "l", "l", "r", "r", "r", "r", "r", "r", "l"]);
    (ceo.rows || []).forEach(function (r) {
      html += "<h4>" + esc(r.ticker + " · " + r.name) + "</h4>" +
        table(["축", "내용"], [
          ["출신·경로", r.origin], ["네트워크", r.network], ["스킨인더게임", r.skin],
          ["평판", r.reputation], ["근거", r.source]
        ], ["l", "l"]);
    });
    var ins = D.insider || {};
    if ((ins.entities || []).length) {
      html += "<h4>Form 4 집계 (12개월 · 장내매수/매도만)</h4>" +
        table(["티커", "건수", "매수", "매도", "순액", "내부자"], (ins.entities || []).map(function (e) {
          return [e.ticker, e.form4_counted, "$" + Math.round((e.open_buy_usd || 0) / 1000) + "K",
            "$" + Math.round((e.open_sell_usd || 0) / 1000) + "K",
            "$" + Math.round((e.net_open_usd || 0) / 1000) + "K",
            (e.insiders || []).map(function (p) { return p.name + " (" + p.buy_usd + "/" + p.sell_usd + ")"; }).join(", ")];
        }), ["l", "r", "r", "r", "r", "l"], ins.method || "");
    }
    return html;
  }

  function apTiers() {
    var T = (D.conviction && D.conviction.tiers) || {};
    var html = "";
    (T.tiers || []).forEach(function (t) {
      html += "<h4>" + esc(t.mark + " " + t.name + " · " + t.range) + "</h4>" +
        table(["티커", "이름", "시총", "낙폭", "기준", "강세", "등급", "산수", "무효화"], (t.rows || []).map(function (r) {
          return [r.ticker, r.name, r.mcap, r.dd, r.base, r.bull, r.grade, r.math, r.invalidation];
        }), ["l", "l", "r", "r", "r", "r", "r", "l", "l"]);
    });
    return html;
  }

  function apMemo(ticker) {
    var C = D.conviction || {};
    var b = (C.board || []).filter(function (x) { return x.ticker === ticker; })[0];
    var tierRow = null;
    ((C.tiers || {}).tiers || []).forEach(function (t) {
      (t.rows || []).forEach(function (r) { if (r.ticker === ticker) tierRow = r; });
    });
    var html = "";
    if (b) {
      var four = ((b.cells || {}).four || []).map(function (x, i) { return ["0" + (i + 1), x]; });
      html += "<h4>6칸 원문</h4>" + table(["#", "문장"], four, ["r", "l"]) +
        table(["칸", "내용"], [
          ["컨센서스", b.cells.pie.market], ["우리 시나리오", b.cells.pie.ours], ["격차", b.cells.pie.gap],
          ["논리", b.cells.factors.logic], ["오독", b.cells.factors.misread], ["하방", b.cells.factors.downside],
          ["18개월", b.cells.t18], ["10년", b.cells.decade]
        ], ["l", "l"]) +
        "<h4>숫자 반증 3 (bear)</h4>" + table(["반론", "반증", "통과"], (b.cells.bear || []).map(function (x) {
          return [x.claim, x.refute, x.ok === true ? "통과" : x.ok === false ? "미반증" : "부분"];
        }), ["l", "l", "r"]) +
        "<h4>선행증거</h4>" + table(["항목", "값", "날짜", "상태"], (b.evidence || []).map(function (e) {
          return [e.k, e.v, e.date, e.state];
        }), ["l", "l", "l", "r"]) +
        "<h4>Red Team</h4>" + table(["#", "공격", "반증", "판정"], (b.red_team && b.red_team.lines || []).map(function (l) {
          return [l.n, l.short, l.refute, l.status + (l.promoted ? " (무효화선 승격)" : "")];
        }), ["r", "l", "l", "r"]) +
        "<h4>경영진·오너십</h4>" + table(["항목", "내용"], [
          ["오너십", b.mgmt.ownership], ["실행", b.mgmt.execution], ["자본배분", b.mgmt.capital],
          ["정직성", b.mgmt.candor], ["판정", b.mgmt.verdict], ["출처", b.mgmt.source]
        ], ["l", "l"]) +
        "<h4>무효화 조건</h4><ul>" + (b.invalidation || []).map(function (x) { return "<li>" + rich(x) + "</li>"; }).join("") + "</ul>";
    }
    if (tierRow) {
      html += "<h4>티어 행</h4>" + table(["항목", "값"], [
        ["역할", tierRow.role], ["가격", tierRow.price], ["시총", tierRow.mcap], ["낙폭", tierRow.dd],
        ["기준/강세", tierRow.base + " / " + tierRow.bull], ["산수", tierRow.math],
        ["모순", tierRow.contradiction], ["경영진", tierRow.mgmt], ["무효화", tierRow.invalidation]
      ], ["l", "l"]);
    }
    return html;
  }

  /* ------------------------------------------------------------- letter */

  function viewLetter() {
    var L = D.letter || {};
    var I = L.issue || {};
    var html = '<div class="masthead"><div class="reader">' +
      '<div class="kicker-row"><span>' + esc(I.edition || "") + "</span><span class=\"dot\"></span><span>" +
      esc(I.date || "") + " " + esc(I.weekday || "") + '</span><span class="dot"></span><span>읽는 시간 ' +
      esc(I.readMin || 15) + "분</span></div>" +
      '<h1 class="letter-title">' + rich(I.title || "") + "</h1>" +
      '<p class="standfirst">' + rich(I.standfirst || "") + "</p>" +
      '<div class="byline"><span>Research Desk</span><span>데이터 기준 ' + esc(fmtStamp(I.asOf)) + "</span><span>Editorial letter</span></div>" +
      "</div></div>";

    html += '<div class="reader">' + summaryBlock(L.summary) + (L.parts || []).map(renderPart).join("") +
      colophon(L.colophon) + "</div>";
    return html;
  }

  function summaryBlock(S) {
    if (!S) return "";
    return '<section class="summary"><span class="label">' + esc(S.label || "요약") + "</span><ol>" +
      (S.lines || []).map(function (x, i) {
        return '<li><span class="ix">0' + (i + 1) + "</span><span>" + rich(x) + "</span></li>";
      }).join("") + "</ol></section>";
  }

  function renderPart(p) {
    var html = '<section class="part"><div class="part-head"><div class="part-kicker">' + esc(p.kicker) +
      '</div><h2 class="part-title">' + esc(p.title) + '</h2><p class="part-lede">' + rich(p.lede) + "</p></div>";
    (p.sections || []).forEach(function (s) {
      html += '<article class="sec" id="sec-' + esc(s.id) + '">' + head(s.kicker, s.title) +
        paragraphs(s.paras) +
        (s.quote ? '<blockquote class="pq">' + rich(s.quote) + "</blockquote>" : "") +
        facts(s.facts) +
        (s.appendix ? appendix(s.appendix.key, s.appendix.label) : "") +
        "</article>";
    });
    if (p.card) html += summaryCard(p.card);
    if (p.triggers) html += triggersBlock(p.triggers);
    if (p.closing) html += '<p class="closing">' + rich(p.closing) + "</p>";
    html += "</section>";
    return html;
  }

  function summaryCard(card) {
    return '<div class="summary" style="margin-top:46px"><span class="label">' + esc(card.label || "요약") +
      "</span><ol>" + (card.lines || []).map(function (l, i) {
        return '<li><span class="ix">0' + (i + 1) + "</span><span><b>" + esc(l.k) + ".</b> " + rich(l.v) + "</span></li>";
      }).join("") + "</ol></div>";
  }

  function triggersBlock(list) {
    return '<div class="timeline" style="margin-top:44px">' + list.map(function (t) {
      return '<div class="tl"><div class="date">' + esc(t.date) + '</div><div><span class="tick">' +
        esc(t.ticker) + '</span><h4>' + esc(t.title) + "</h4><p>" + rich(t.body) + '</p><span class="src">' +
        esc(t.source) + "</span></div></div>";
    }).join("") + "</div>";
  }

  function colophon(C) {
    if (!C) return "";
    return '<div class="colophon"><h4>방법론</h4><ul>' + (C.method || []).map(function (m) {
      return "<li>" + rich(m) + "</li>";
    }).join("") + "</ul><h4>1차 소스</h4><ul>" + (C.sources || []).map(function (s) {
      return '<li><a href="' + esc(s[1]) + '" rel="noopener">' + esc(s[0]) + "</a></li>";
    }).join("") + "</ul><p style=\"margin-top:18px\">" + rich(C.disclaimer || "") + "</p></div>";
  }

  /* -------------------------------------------------------------- memos */

  function viewMemos() {
    var L = D.letter || {};
    var memos = L.memos || [];
    var html = '<div class="reader"><section class="masthead" style="border-bottom:none;padding-bottom:0">' +
      '<div class="kicker-row"><span>Memos</span><span class="dot"></span><span>종목별 투자 메모 ' + memos.length +
      '편</span></div><h1 class="letter-title" style="max-width:14em">한 종목에 한 편씩</h1>' +
      '<p class="standfirst">시장의 착각 → CEO와 권력 네트워크 → 가장 똑똑한 숏의 공격과 반증 → 지금 결론. ' +
      "네 단으로만 쓴다. 표와 원문은 접어 둔다.</p></section>" +
      '<div class="memo-index">' + memos.map(function (m) {
        return '<a href="#memo-' + esc(m.ticker) + '"><span class="mi-no">' + esc(m.n) + '</span><span class="mi-n">' +
          esc(m.name + " · " + m.title) + '</span><span class="mi-t">' + esc(m.ticker) + "</span></a>";
      }).join("") + "</div>";
    html += memos.map(renderMemo).join("") + "</div>";
    return html;
  }

  function renderMemo(m) {
    var html = '<article class="memo" id="memo-' + esc(m.ticker) + '">' +
      '<div class="memo-no">메모 ' + esc(m.n) + " · " + esc(m.exchange) + '</div>' +
      '<h2 class="memo-title">' + esc(m.title) + '</h2>' +
      '<div class="memo-line">' + esc(m.ticker + " " + m.name) + "</div>" +
      '<p class="memo-lede">' + rich(m.lede) + "</p>" +
      '<div class="memo-meta">' + (m.meta || []).map(function (x) {
        return '<span><span class="k">' + esc(x.k) + '</span><span class="v">' + rich(x.v) + "</span></span>";
      }).join("") + "</div>";
    (m.sections || []).forEach(function (s) {
      html += '<div class="memo-section"><h3>' + esc(s.title) + "</h3>" + paragraphs(s.paras) + "</div>";
    });
    if (m.appendix) html += appendix(m.appendix.key, m.appendix.label);
    return html + "</article>";
  }

  /* -------------------------------------------------------------- tiers */

  function viewTiers() {
    var C = D.conviction || {};
    var T = C.tiers || {};
    var L = D.letter || {};
    var intro = L.tiersIntro || {};
    var html = '<div class="reader"><section class="masthead" style="border-bottom:none;padding-bottom:0">' +
      '<div class="kicker-row"><span>Tiers</span><span class="dot"></span><span>' + esc(intro.asOf || "") +
      '</span></div><h1 class="letter-title" style="max-width:12em">' + esc(intro.title || "수익 티어") + "</h1>" +
      '<p class="standfirst">' + rich(intro.rule || "") + "</p>" +
      '<div class="memo-lede">' + (intro.paras || []).map(function (p) { return "<p>" + rich(p) + "</p>"; }).join("") + "</div>" +
      "</section>";
    (T.tiers || []).forEach(function (t) {
      html += '<section class="tier-block"><div class="tier-head"><span class="tier-mark">' + esc(t.mark) + "</span>" +
        '<span class="tier-name">' + esc(t.name) + '</span><span class="tier-range">' + esc(t.range) + " · " +
        esc(t.count) + '종</span></div><p class="tier-frame">' + rich(t.frame) + "</p>" +
        '<p class="tier-note">' + rich(t.note) + '</p><div class="tierlist">' + (t.rows || []).map(function (r) {
          return '<div class="tieritem"><span class="ti-t">' + esc(r.ticker) + '</span><span class="ti-n">' + esc(r.name) +
            '</span><span class="ti-g' + (r.grade === "B" ? " on" : "") + '">' + esc(r.grade) + "</span>" +
            '<span class="ti-m">' + esc(join([r.mcap, r.dd, "기준 " + r.base + " / 강세 " + r.bull])) + "</span>" +
            '<span class="ti-role">' + esc(r.role) + "</span></div>";
        }).join("") + "</div></section>";
    });
    html += appendix("tiers", "12종 전체 산수·무효화선 표");
    if ((T.excluded || []).length) {
      html += '<section class="tier-block"><div class="tier-head"><span class="tier-name">티어 밖</span></div>' +
        '<div class="tierlist">' + T.excluded.map(function (e) {
          return '<div class="tieritem"><span class="ti-t">' + esc(e.ticker) + '</span><span class="ti-n"></span>' +
            '<span class="ti-g"></span><span class="ti-m" style="grid-column:2/-1">' + rich(e.why) + "</span></div>";
        }).join("") + "</div></section>";
    }
    html += '<div class="colophon"><h4>범례</h4><ul>' + (T.legend || []).map(function (x) {
      return "<li>" + rich(x) + "</li>";
    }).join("") + "</ul></div></div>";
    return html;
  }

  /* ------------------------------------------------------------- archive */

  function viewArchive(anchor) {
    var L = D.letter || {};
    var A = L.archive || {};
    var html = '<div class="reader"><section class="masthead" style="border-bottom:none;padding-bottom:0">' +
      '<div class="kicker-row"><span>Archive</span><span class="dot"></span><span>판단 일지 · 세상 읽기 · 훈련</span></div>' +
      '<h1 class="letter-title" style="max-width:13em">기록하지 않은 판단은 판단이 아니다</h1></section>' +
      '<nav class="subnav" id="arcsub"><a href="#journal" data-sub="arc-journal">판단 일지</a>' +
      '<a href="#radar" data-sub="arc-radar">세상 읽기</a><a href="#training" data-sub="arc-training">훈련</a></nav>';
    html += '<section class="arc-sec" id="arc-journal">' + arcJournal(A.journal) + "</section>";
    html += '<section class="arc-sec" id="arc-radar">' + arcRadar(A.radar) + "</section>";
    html += '<section class="arc-sec" id="arc-training">' + arcTraining(A.training) + "</section>";
    return html + "</div>";
  }

  function arcJournal(A) {
    var J = D.journal || {};
    var M = J.monthly || {};
    var entries = (J.entries || []).slice().reverse();
    var html = '<div class="arc-title">' + esc((A && A.title) || "판단 일지") + "</div>" +
      '<p class="arc-intro">' + rich((A && A.intro) || "") + "</p>" +
      '<div class="scorebox"><div><div class="big">' + esc(M.total || "—") + '</div><div class="cap">' +
      esc(M.label || "월간 과정 점수") + '</div></div><div class="cap">' + esc(M.target || "") + "</div>" +
      "<ul>" + (M.critique || []).map(function (c) { return "<li>" + rich(c) + "</li>"; }).join("") + "</ul></div>";
    html += '<div class="djlist">' + entries.map(function (e) {
      var proc = e.process;
      if (proc && typeof proc === "object") {
        proc = "① " + (proc.a || "—") + " · ② " + (proc.b || "—") + " · ③ " + (proc.c || "—") + " · ④ " + (proc.d || "—");
      }
      var exec = e.exec;
      if (exec && typeof exec === "object") {
        exec = Object.keys(exec).map(function (k) { return k + " " + exec[k]; }).join(" · ");
      }
      var ev = e.evidence;
      if (ev && Object.prototype.toString.call(ev) === "[object Array]") ev = ev.join(" · ");
      var detail = table(["항목", "집행 전에 쓴 문장"], [
        ["예상", e.hypothesis],
        ["반대 시나리오", (e.contrary || "") + (e.contraryP ? " (" + e.contraryP + ")" : "")],
        ["무효화", e.invalid],
        ["확신", e.confidence],
        ["증거", ev],
        ["집행", exec],
        ["과정 채점", proc],
        ["결과", e.result]
      ], ["l", "l"]);
      return '<div class="djrow"><div><div class="d">' + esc(e.date) + '</div><div class="id">' + esc(e.id) +
        '</div></div><div><div class="h">' + esc(e.asset + " · " + e.decision) + '</div><div class="b">' +
        rich(e.hypothesis) + '</div><div class="m">과정 ' + esc(e.score) + " · 확신 " + esc(e.confidence) +
        " · 결과 " + rich(e.result || "미도래") + "</div>" +
        '<details class="app" style="margin-top:12px"><summary><span class="lab">원문</span><span class="ttl">' +
        "집행 전 4문장 · 과정 4항목</span><span class=\"plus\"></span></summary><div class=\"app-body\">" +
        detail + "</div></details></div></div>";
    }).join("") + "</div>";
    html += appendix("journal", "채점 기준 · 소급 5건 · 판단 장부 · 포트폴리오 규칙");
    return html;
  }

  function arcRadar(A) {
    var T = D.thesis || {};
    var R = D.radar || {};
    var reading = (T.reading || {}).items || [];
    var html = '<div class="arc-title">' + esc((A && A.title) || "세상 읽기") + "</div>" +
      '<p class="arc-intro">' + rich((A && A.intro) || "") + "</p>" +
      '<div class="reading-list">' + reading.map(function (w) {
        return '<div class="reading-item"><div class="w">' + esc(w.n + " · " + w.name) + "</div><h4>" +
          esc(w.question) + '</h4><p class="q">' + rich(w.example) + '</p><p class="f">' + rich(w.forced) +
          " <span style=\"color:var(--ink-4)\">(" + esc(w.cadence + " · " + w.status) + ")</span></p></div>";
      }).join("") + "</div>";
    html += appendix("radar", "자본주기 27종목 · SEC 공시 감시 · 비뉴스 레이더 원장");
    return html;
  }

  function arcTraining(A) {
    var T = D.training || {};
    var t = T.today || {};
    var q = (t.questions || [])[0] || {};
    var html = '<div class="arc-title">' + esc((A && A.title) || "훈련") + "</div>" +
      '<p class="arc-intro">' + rich((A && A.intro) || "") + "</p>" +
      '<div class="cardbox"><span class="cb-label">오늘의 카드 #' + esc(t.no || "") + " · " + esc(t.date || "") +
      '</span><h4>' + esc(t.title || "") + '</h4><div style="font-family:var(--mono);font-size:10px;letter-spacing:.1em;color:var(--ink-3);margin-bottom:12px">' +
      esc(t.ticker || "") + "</div>" +
      (t.signal || []).map(function (s) { return '<p class="signal">' + rich(s) + "</p>"; }).join("") +
      '<p class="ask">' + esc(q.q || "") + "</p>" +
      (q.options || []).map(function (o) {
        return '<span class="opt"><b>' + esc(o.k) + "</b>" + esc(o.label) + "</span>";
      }).join("") +
      '<p class="note" style="margin-top:12px">' + esc(q.hint || "") + "</p>" +
      appendix("training", "데스크의 3줄 · 다음 확인 지점") + "</div>";
    html += '<div class="djlist" style="margin-top:34px">' + (T.rhythm || []).map(function (r) {
      return '<div class="djrow"><div class="d">' + esc(r.when) + '</div><div><div class="h">' + esc(r.label) +
        '</div><div class="b">' + rich(r.format) + '</div><div class="m">' + rich(r.output) + "</div></div></div>";
    }).join("") + "</div>";
    html += '<h4 class="sec-kicker" style="margin-top:40px">원칙</h4><ul class="clean" style="padding-left:18px;font-size:14px;line-height:1.8;color:var(--ink-2)">' +
      (T.principles || []).map(function (p) { return "<li>" + rich(p) + "</li>"; }).join("") + "</ul>";
    return html;
  }

  function apJournal() {
    var J = D.journal || {};
    var rubric = (J.rubric || []).map(function (r) { return [r.item, r.zero, r.one, r.two]; });
    var back = (J.backfill || {}).rows || [];
    var ledger = ((J.ledger || {}).items || []).map(function (i) {
      return [i.id, i.date, i.name, i.ticker, i.bucket, i.entry, i.status, i.thesis, i.invalidation];
    });
    var cal = (J.calendar || []).map(function (c) { return [c.date, c.item, c.target]; });
    var P = J.portfolio || {};
    var html = "<h4>과정 4항목 채점</h4>" + table(["항목", "0점", "1점", "2점"], rubric, ["l", "l", "l", "l"]) +
      "<h4>소급 채점</h4>" + table(["ID", "날짜", "자산", "점수"], back.map(function (r) {
        return [r.id, r.date, r.asset, r.score];
      }), ["l", "l", "l", "r"], "평균 " + (J.backfill || {}).avg) +
      "<h4>판단 장부</h4>" + table(["ID", "날짜", "이름", "티커", "버킷", "진입", "상태", "테제", "무효화"], ledger,
        ["l", "l", "l", "l", "l", "l", "l", "l", "l"]) +
      "<h4>판정 캘린더</h4>" + table(["날짜", "이벤트", "대상"], cal, ["l", "l", "l"]) +
      "<h4>포트폴리오 규칙</h4>" + table(["규칙", "내용"], (P.rules || []).map(function (r, i) { return ["0" + (i + 1), r]; }),
        ["r", "l"], (P.stage ? P.stage.label + " · " + P.stage.rule + " · 현금 " + P.cashPct + "%" : ""));
    return html;
  }

  function apRadar() {
    var R = D.radar || {};
    var W = R.worldview || {};
    var inds = (R.industries || []).map(function (i) {
      return [i.name, num(i.median, 2), (i.members || []).length, i.question];
    });
    var filings = ((R.filings || {}).rows || []).map(function (r) {
      return [r.ticker, r.name, r.newCount, r.form4, (r.filings || []).map(function (f) { return f.form + " " + f.filed; }).join(", ")];
    });
    var html = "<h4>자본주기 산업</h4>" + table(["산업", "중앙값", "종목", "질문"], inds, ["l", "r", "r", "l"]) +
      "<h4>SEC 공시 감시 14종</h4>" + table(["티커", "이름", "신규", "Form 4", "최근 공시"], filings, ["l", "l", "r", "r", "l"]) +
      "<h4>유동성·신용 flag</h4>" + table(["항목", "값", "상태", "읽는 법"], ((W.liquidity || {}).flags || []).map(function (f) {
        return [f.k, f.v, f.state, f.read];
      }), ["l", "r", "r", "l"]);
    var inv = W.invest || {};
    if ((inv.candidates || []).length) {
      html += "<h4>투자 연결 후보</h4>" + table(["신호", "테제", "기간", "왜", "확인"], (inv.candidates || []).map(function (c) {
        return [c.signal, c.thesis, c.horizon, c.why, c.check];
      }), ["l", "l", "l", "l", "l"]);
    }
    return html;
  }

  function apTraining() {
    var T = D.training || {};
    var t = T.today || {};
    var html = "<h4>" + esc((t.reveal || {}).label || "데스크의 3줄") + "</h4>" +
      table(["#", "구분", "문장"], ((t.reveal || {}).lines || []).map(function (l) { return [l.n, l.k, l.v]; }),
        ["r", "l", "l"]) +
      "<h4>다음 확인 지점</h4>" + table(["날짜", "지표"], [[(t.nextCheck || {}).date, (t.nextCheck || {}).metric]], ["l", "l"]) +
      "<h4>왜 이 카드인가</h4><p>" + rich(t.why || "") + "</p><p>" + rich(t.answerRule || "") + "</p>";
    return html;
  }

  /* -------------------------------------------------------------- router */

  function updateChrome(navKey, dataVersion) {
    var links = document.querySelectorAll("[data-nav]");
    for (var i = 0; i < links.length; i++) {
      links[i].classList.toggle("on", links[i].getAttribute("data-nav") === navKey);
    }
    document.title = (TITLES[navKey] || "Letter") + " — 10X Research Desk";
    var fv = document.getElementById("foot-version");
    if (fv) fv.textContent = dataVersion || "—";
  }

  function render() {
    var h = (location.hash || "#letter").replace(/^#/, "");
    var r = ROUTES[h];
    var anchor = null;
    if (!r && h.indexOf("memo-") === 0) {
      r = { view: "memos", nav: "memos" };
      anchor = h;
    }
    r = r || ROUTES.letter;
    if (r.view === "letter") app.innerHTML = viewLetter();
    else if (r.view === "memos") app.innerHTML = viewMemos();
    else if (r.view === "tiers") app.innerHTML = viewTiers();
    else app.innerHTML = viewArchive(r.anchor);
    updateChrome(r.nav, (D.meta && D.meta.dataVersion) || "");
    if (anchor) {
      var target = document.getElementById(anchor);
      if (target) {
        window.setTimeout(function () { target.scrollIntoView({ block: "start" }); }, 30);
        return;
      }
    }
    if (r.view === "archive") {
      var sub = r.anchor || "arc-journal";
      var subs = document.querySelectorAll("[data-sub]");
      for (var i = 0; i < subs.length; i++) {
        subs[i].classList.toggle("on", subs[i].getAttribute("data-sub") === sub);
      }
      if (r.anchor) {
        var el = document.getElementById(r.anchor);
        if (el) {
          window.setTimeout(function () { el.scrollIntoView({ block: "start" }); }, 30);
          return;
        }
      }
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function progress() {
    var bar = document.getElementById("progress-bar");
    if (!bar) return;
    var doc = document.documentElement;
    var max = doc.scrollHeight - doc.clientHeight;
    var y = window.scrollY || doc.scrollTop || 0;
    bar.style.transform = "scaleX(" + (max > 0 ? Math.min(1, y / max) : 0) + ")";
  }

  /* ----------------------------------------------------------------- boot */

  function boot() {
    var jobs = FILES.map(function (name) {
      return fetch("data/" + name + ".json", { cache: "no-cache" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) { D[name] = j; })
        .catch(function () { D[name] = null; });
    });
    Promise.all(jobs).then(function () {
      if (!D.letter) {
        app.innerHTML = '<div class="loading"><p>letter.json을 불러오지 못했습니다 · tools/sync_v3.py 실행 후 다시 배포하세요.</p></div>';
        return;
      }
      var hu = document.getElementById("head-updated");
      if (hu && D.meta) hu.textContent = fmtStamp(D.meta.updatedAt) + " KST";
      render();
      window.addEventListener("hashchange", render);
      document.addEventListener("click", function (e) {
        var a = e.target.closest ? e.target.closest(".subnav a") : null;
        if (!a) return;
        var id = a.getAttribute("data-sub");
        var el = document.getElementById(id);
        if (!el) return;
        e.preventDefault();
        el.scrollIntoView({ block: "start", behavior: "smooth" });
        var subs = document.querySelectorAll("[data-sub]");
        for (var i = 0; i < subs.length; i++) subs[i].classList.toggle("on", subs[i] === a);
        if (history.replaceState) history.replaceState(null, "", "#" + id.replace("arc-", ""));
      });
      window.addEventListener("scroll", progress, { passive: true });
      progress();
    });
  }

  boot();
})();
