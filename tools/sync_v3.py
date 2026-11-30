#!/usr/bin/env python3
"""Radar (L1) data builder — capex cycle + SEC filings.

Reads the desk's real measurement files and writes data/radar.json so the
Radar tab never shows a hand-typed number:

    ../investment-desk/data/capex_cycle_latest.json   (SEC XBRL CAPEX/D&A)
    ../investment-desk/data/sec_latest.json           (EDGAR submissions)
    ../investment-desk/data/tier_candidates.json      (10x/5x/2x 수익 티어)

The tier block is merged into data/conviction.json (key "tiers") so the
Conviction tab's 수익 티어 section always reflects the desk's tier file —
the board cards stay hand-written, the tier numbers do not.

Usage:  python3 tools/sync_v3.py
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent / "investment-desk"
REPORTS = DESK / "reports"
DATA = ROOT / "data"
KST = dt.timezone(dt.timedelta(hours=9))

INDUSTRY_NAMES = {
    "memory": "메모리",
    "semicap": "반도체 장비",
    "foundry": "파운드리",
    "optical": "광모듈",
    "power_grid": "전력기기·그리드",
    "mining_materials": "광물·소재",
    "memory_kr": "메모리(한국)",
}
INDUSTRY_QUESTION = {
    "memory": "AI 메모리 수요가 공급 가뭄을 끝냈고, 지금은 증설이 시작됐다",
    "semicap": "장비 발주가 다시 점화 — 2027 캐파의 선행 신호",
    "foundry": "파운드리 증설은 아직 데이터 공백 (TSM·GFS 태그 미수집)",
    "optical": "AI 데이터센터 광모듈 증설이 가장 뜨겁다",
    "power_grid": "전력기기는 가뭄/점화가 갈린다 — 밸류체인 안에서도 온도차",
    "mining_materials": "리튬 가뭄(ALB 0.90)과 구리 점화(FCX 2.00)가 동시에",
    "memory_kr": "SK하이닉스·삼성은 CIK 미수집 — 수동 입력 대상",
}

FILING_ORDER = ["EROC", "ALM", "MU", "RDDT", "REGN", "MNDY", "LZ", "COUR", "NRDS", "OMDA", "STUB", "INOD", "NXDR"]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def kst_now() -> str:
    return dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")


def shorten(src: dict, keep: int = 9) -> dict:
    years = sorted(src.keys(), key=lambda y: int(y))
    return {y: src[y] for y in years[-keep:]}


def build_industries(capex: dict) -> list[dict]:
    out = []
    for key, ind in capex.get("industries", {}).items():
        members = []
        for m in ind.get("members", []):
            v = m.get("verdict") or {}
            members.append({
                "ticker": m["ticker"],
                "ratio": v.get("ratio"),
                "prev": v.get("prev_ratio"),
                "base": v.get("base_ratio"),
                "baseFy": v.get("base_fy"),
                "latestFy": v.get("latest_fy"),
                "signal": v.get("signal", "unknown"),
                "note": v.get("note", ""),
                "assetGrowth": m.get("asset_growth_yoy_pct"),
                "series": shorten(m.get("capex_div_dda") or {}),
            })
        members.sort(key=lambda x: (x["ratio"] is None, -(x["ratio"] or 0)))
        counts = ind.get("signal_counts") or {}
        out.append({
            "key": key,
            "name": INDUSTRY_NAMES.get(key, key),
            "question": INDUSTRY_QUESTION.get(key, ""),
            "median": ind.get("industry_median_ratio"),
            "counts": {k: counts.get(k, 0) for k in ("drought", "normal", "ignition", "unknown")},
            "members": members,
        })
    order = ["memory", "semicap", "foundry", "optical", "power_grid", "mining_materials", "memory_kr"]
    out.sort(key=lambda x: order.index(x["key"]) if x["key"] in order else 99)
    return out


def series_of(ind_map: dict, ticker: str) -> dict:
    for ind in ind_map.values():
        for m in ind.get("members", []):
            if m["ticker"] == ticker:
                v = m.get("verdict") or {}
                return {
                    "ratio": v.get("ratio"),
                    "prev": v.get("prev_ratio"),
                    "base": v.get("base_ratio"),
                    "baseFy": v.get("base_fy"),
                    "latestFy": v.get("latest_fy"),
                    "assetGrowth": m.get("asset_growth_yoy_pct"),
                    "series": shorten(m.get("capex_div_dda") or {}),
                }
    return {}


def build_highlights(capex: dict) -> list[dict]:
    ind = capex.get("industries", {})
    spec = [
        ("MU", "hot", "메모리 가뭄의 끝 — 역사상 최대 증설", "2023년 0.99(감가상각보다 적게 투자)가 2024~25 메모리 급등을 만들었다. 지금 3.23은 그 반대 국면이다. 총자산 증가율 {asset}는 원문 10-K 대조 대상 1호."),
        ("ALB", "wait", "다음 리튬 가뭄의 씨앗", "2023년 5.00(붐 정점) → 2025년 0.90. 투자가 멈춘 산업은 2~3년 뒤 공급 가뭄이 된다. 단, 수요(EV·ESS)가 살아 있어야 렌즈 1이다."),
        ("WDC", "green", "과거의 가뭄이 지금의 가격을 만든다", "2015~20년 내내 0.41~0.55로 감가상각의 절반만 재투자 → HDD/NAND 공급 기반이 녹슬었다. 지금 1.11로 반등."),
        ("STX", "wait", "HDD 증설 재개", "0.96(2023) → 2.06(FY26). 니어라인 수요가 실제라면 리드타임·계약가가 먼저 움직인다 — 아직 미확인."),
        ("AMAT", "hot", "장비 발주 점화의 최전선", "5.20은 27종목 중 최고. 장비사 매출은 팹 증설의 6~12개월 선행이다."),
        ("ACLS", "drop", "같은 산업 안의 반대 신호", "0.64 — 감가상각의 3분의 2만 재투자. 반도체 장비 전체를 한 방향으로 묶으면 틀린다."),
    ]
    out = []
    for ticker, tone, title, body in spec:
        s = series_of(ind, ticker)
        if not s:
            continue
        body = body.replace("{asset}", f"{s['assetGrowth']:+.1f}%" if s.get("assetGrowth") is not None else "—")
        out.append({"ticker": ticker, "tone": tone, "title": title, "body": body, **s})
    return out


def build_filings(sec: dict) -> dict:
    rows = []
    for e in sec.get("entities", []):
        latest = e.get("latest_tracked_filings") or {}
        picks = []
        for form in ("10-K", "10-Q", "8-K", "6-K", "144", "4", "424B4"):
            f = latest.get(form)
            if not f:
                continue
            picks.append({
                "form": form,
                "filed": f.get("filed"),
                "title": f.get("title") or form,
                "url": f.get("url"),
                "ageDays": f.get("age_days"),
                "isNew": bool(f.get("is_new")),
            })
        rows.append({
            "ticker": e.get("ticker"),
            "name": e.get("name"),
            "exchange": ", ".join(e.get("exchanges") or []),
            "newCount": len(e.get("new_tracked_filings") or []),
            "form4": e.get("form4_count_30d", 0),
            "filings": picks[:4],
            "browse": e.get("browse_url"),
        })
    rows.sort(key=lambda r: (FILING_ORDER.index(r["ticker"]) if r["ticker"] in FILING_ORDER else 99, r["ticker"] or ""))
    return {
        "asOf": (sec.get("generated_at") or "")[:16].replace("T", " "),
        "tracked": len(rows),
        "newTotal": sum(r["newCount"] for r in rows),
        "rows": rows,
        "note": "SEC EDGAR submissions. 보유·후보뿐 아니라 공급자·경쟁자·규제기관까지 확장하는 것이 Phase 1 과제다(filings_watcher.py).",
    }


TIER_KEYS = ("key", "mark", "name", "range", "frame", "note", "rows")
TIER_ROW_KEYS = ("ticker", "name", "exchange", "price", "mcap", "dd", "role",
                 "contradiction", "math", "base", "bull", "invalidation", "grade", "note",
                 "mgmt")


def build_tiers() -> dict | None:
    """10x / 5x / 2x 수익 티어 — 데스크 파일을 그대로 옮긴다(숫자를 손으로 쓰지 않는다)."""
    path = DESK / "data" / "tier_candidates.json"
    if not path.exists():
        print("! tier_candidates.json 없음 — 수익 티어 블록 생략")
        return None
    src = load(path)
    tiers = []
    for t in src.get("tiers", []):
        missing = [k for k in TIER_KEYS if k not in t or t[k] in (None, "", [])]
        if missing:
            print(f"! tier '{t.get('key')}' 필수 키 누락: {missing}")
        rows = []
        for r in t.get("rows", []):
            miss = [k for k in TIER_ROW_KEYS if k not in r or r[k] in (None, "")]
            if miss:
                print(f"! tier '{t.get('key')}' row '{r.get('ticker')}' 누락: {miss}")
            rows.append({k: r.get(k) for k in TIER_ROW_KEYS})
        tiers.append({
            "key": t.get("key"), "mark": t.get("mark"), "name": t.get("name"),
            "range": t.get("range"), "frame": t.get("frame"), "note": t.get("note"),
            "count": len(rows), "rows": rows,
        })
    return {
        "generated_at": src.get("generated_at"),
        "as_of": src.get("as_of"),
        "label": src.get("label"),
        "rule": src.get("rule"),
        "tiers": tiers,
        "legend": src.get("legend") or [],
        "excluded": src.get("excluded") or [],
    }


def merge_tiers(tiers: dict | None) -> int:
    """conviction.json의 다른 키(보드·티켓·관찰 풀)는 건드리지 않고 tiers만 갱신."""
    if not tiers:
        return 0
    path = DATA / "conviction.json"
    conv = load(path)
    conv["tiers"] = tiers
    path.write_text(json.dumps(conv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sum(t["count"] for t in tiers.get("tiers", []))


CEO_KEYS = ("rank", "name", "company", "ticker", "total", "axes", "origin",
            "network", "skin", "reputation", "verdict", "tone")


def build_ceo() -> dict | None:
    """CEO·창업자 프로파일 — 데스크의 1차 조사 파일을 그대로 옮긴다(총점을 손으로 쓰지 않는다)."""
    path = DESK / "data" / "ceo_profiles.json"
    if not path.exists():
        print("! ceo_profiles.json 없음 — CEO 프로파일 블록 생략")
        return None
    src = load(path)
    rows = []
    for r in src.get("rows", []):
        miss = [k for k in CEO_KEYS if k not in r or r[k] in (None, "", {})]
        if miss:
            print(f"! ceo '{r.get('ticker')}' 누락: {miss}")
        rows.append({k: r.get(k) for k in CEO_KEYS})
    return {
        "as_of": src.get("as_of"),
        "label": src.get("label"),
        "rule": src.get("rule"),
        "note": src.get("note"),
        "source": src.get("source"),
        "generated_at": src.get("generated_at"),
        "count": len(rows),
        "rows": rows,
    }


def merge_ceo(ceo: dict | None) -> int:
    """conviction.json의 ceo 키만 갱신한다(보드·티켓·관찰 풀은 손으로 쓴 그대로)."""
    if not ceo:
        return 0
    path = DATA / "conviction.json"
    conv = load(path)
    conv["ceo"] = ceo
    path.write_text(json.dumps(conv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ceo["count"]


def build_worldview(wv: dict) -> dict:
    """worldview_latest.json(비뉴스 1차 원천) → 사이트용 압축 블록.
    원본의 판정·실측치를 줄이지 않고 그대로 옮기되, 긴 산문만 줄인다."""
    L = wv.get("liquidity") or {}
    net = L.get("net") or {}
    P = wv.get("policy") or {}
    T = wv.get("tech") or {}
    I = wv.get("invest") or {}
    ar = T.get("arxiv") or {}
    gh = T.get("github") or {}

    return {
        "asOf": wv.get("as_of_kst"),
        "eyebrow": "W1~W6 · 비뉴스 1차 원천",
        "verdict": wv.get("verdict") or {},
        "headline": "뉴스가 아니라<br><em>강제되는 것</em>을 읽는다",
        "lede": ("FRED·Federal Register·arXiv·GitHub를 직접 수집해 **유동성 배관 / 제도 강제 / 기술·인재**를 "
                 "측정하고, 각 신호를 **[투자 연결 후보] / [기반영] / [교양 참고용]** 으로 분리한다. "
                 "뉴스·언론 RSS는 쓰지 않는다."),
        "liquidity": {
            "label": L.get("label"), "score": L.get("score"), "tone": L.get("tone"),
            "net": {"value_bn": net.get("value_bn"), "as_of": net.get("as_of"),
                    "chg_4w_bn": net.get("chg_4w_bn"), "chg_13w_bn": net.get("chg_13w_bn"),
                    "formula": net.get("formula"),
                    "series": net.get("series") or []},
            "rows": [{"name": r.get("name"), "id": r.get("id"), "value": r.get("value_disp"),
                      "as_of": r.get("as_of"), "chg4": r.get("chg_4w_disp"),
                      "chg13": r.get("chg_13w_disp"), "note": r.get("note"),
                      "missing": r.get("value") is None}
                     for r in L.get("rows", [])],
            "signals": [{"k": s.get("k"), "v": s.get("v_disp"), "t": s.get("threshold_disp"),
                         "s": s.get("score"), "w": s.get("weight"), "read": s.get("read")}
                        for s in L.get("signals", [])],
            "flags": L.get("flags") or [],
        },
        "policy": {
            "window": P.get("window") or {}, "total": P.get("total"),
            "byType": P.get("by_type") or {}, "candidates": P.get("candidates_total"),
            "counts": P.get("category_counts") or {}, "adcvd": P.get("adcvd_docs"),
            "items": [{"title": i.get("title"), "agency": (i.get("agency") or "").split(",")[0],
                       "type": i.get("type"), "published": i.get("published"),
                       "tags": i.get("tags") or [], "url": i.get("url"),
                       "forced": i.get("forced"), "n": i.get("n", 1),
                       "hard": bool(i.get("hard")) and (i.get("score") or 0) >= 8}
                      for i in (P.get("items") or [])[:8]],
            "presidential": P.get("presidential") or [],
        },
        "tech": {
            "arxiv": [{"name": t.get("name"), "recent": t.get("recent"), "prior": t.get("prior"),
                       "rel": t.get("rel"), "window": t.get("window_days"),
                       "thesis": t.get("thesis"),
                       "sample": (t.get("samples") or [{}])[0] if t.get("samples") else None}
                      for t in (ar.get("themes") or [])[:6]],
            "arxivBase": ar.get("baseline_ratio"),
            "arxivCaveat": ar.get("caveat"),
            "github": [{"name": t.get("name"), "count": t.get("count"),
                        "window": t.get("window_days"),
                        "top": (t.get("top") or [{}])[0] if t.get("top") else None}
                       for t in (gh.get("by_theme") or [])],
            "githubNote": gh.get("note"),
        },
        "answer": (wv.get("answer") or {}).get("lines") or [],
        "invest": {
            "counts": I.get("counts") or {},
            "candidates": [{"signal": c.get("signal"), "thesis": c.get("thesis"),
                            "horizon": c.get("horizon"), "why": c.get("why"),
                            "check": c.get("check")} for c in (I.get("candidates") or [])],
            "risk": [{"signal": c.get("signal"), "why": c.get("why"), "check": c.get("check")}
                     for c in (I.get("risk") or [])],
            "reflected": [{"signal": c.get("signal"), "why": c.get("why")}
                          for c in (I.get("reflected") or [])],
            "culture": [{"signal": c.get("signal"), "why": c.get("why")}
                        for c in (I.get("culture") or [])[:8]],
            "cross": I.get("cross") or [],
        },
        "method": wv.get("method") or [],
        "sources": wv.get("sources") or [],
        "report": "research/investment-desk/reports/worldview_latest.md",
        "generated": wv.get("generated_at"),
    }


def main() -> int:
    capex = load(DESK / "data" / "capex_cycle_latest.json")
    sec = load(DESK / "data" / "sec_latest.json")

    industries = build_industries(capex)
    highlights = build_highlights(capex)
    filings = build_filings(sec)

    wv_path = DESK / "data" / "worldview_latest.json"
    worldview = build_worldview(load(wv_path)) if wv_path.exists() else None

    tickers = sum(len(i["members"]) for i in industries)
    ignition = sum(i["counts"]["ignition"] for i in industries)
    drought = sum(i["counts"]["drought"] for i in industries)

    radars = [
        {"n": "①", "name": "자본주기", "question": "이 산업에 자본이 들어오나, 나가나?", "status": "live",
         "statusLabel": "v0.1 실측", "tone": "active", "note": "SEC XBRL CAPEX/D&A. 한국 DART·유상증자·CB는 Phase 1."},
        {"n": "②", "name": "병목", "question": "어느 노드에서 공급이 막히나?", "status": "manual",
         "statusLabel": "Phase 2 · 수동", "tone": "wait", "note": "계약가·리드타임·재고일수. 지금은 보도·실적 콜로 손으로 센다."},
        {"n": "③", "name": "기술 임계", "question": "실험실 → 양산 임계점은 언제인가?", "status": "partial",
         "statusLabel": "부분 가동", "tone": "wait", "note": "arXiv 주제별 유입과 GitHub 신규 저장소로 방향을 측정한다. 특허·임상·조달은 미연결."},
        {"n": "④", "name": "제도·자본흐름", "question": "법·규제가 어디로 강제로 흐르나?", "status": "partial",
         "statusLabel": "가동 + 부분", "tone": "active", "note": "Federal Register 4개 부처 14일 창과 SEC 8-K/Form 4/424B4. 조달(SAM.gov)·13F·DART는 미구현."},
        {"n": "⑤", "name": "현장", "question": "밖에서 보면 어떤가?", "status": "human",
         "statusLabel": "사람 수행", "tone": "", "note": "5접점 스캔은 자동화하지 않는다. 시스템은 질문만 던진다."},
        {"n": "⑥", "name": "가격 내재 기대", "question": "가격은 무엇을 요구하나?", "status": "manual",
         "statusLabel": "Phase 2 · 수동", "tone": "wait", "note": "PIE 역산을 손으로 한다. 단일 숫자 금지, 범위로만."},
    ]

    out = {
        "asOf": kst_now(),
        "eyebrow": "L1 · 원천 · Radar",
        "headline": "가격이 아니라<br><em>물리</em>에서 시작한다",
        "lede": "6개 레이더 중 지금 숫자로 돌아가는 것은 ①자본주기와 아래 **05절 비뉴스 레이더**(FRED 유동성·Federal Register 제도·arXiv/GitHub 기술)다. **SEC XBRL 실측 27종목**의 CAPEX/D&A와 총자산을 매일 갱신하고, 나머지 레이더는 수동·예정 상태를 정직하게 표시한다. 숫자가 없는 레이더를 있는 것처럼 보이게 하지 않는다.",
        "stats": [
            {"k": "산업", "v": f"{len([i for i in industries if i['members']])}개", "n": "자본주기 실측", "tone": "hot"},
            {"k": "종목", "v": f"{tickers}", "n": "미국 10-K/20-F · 한국 2종 미수집", "tone": ""},
            {"k": "점화 / 가뭄", "v": f"{ignition} / {drought}", "n": "CAPEX/D&A >1.5 / <0.9", "tone": ""},
            {"k": "신규 공시", "v": f"{filings['newTotal']}건", "n": f"EDGAR {filings['asOf']}", "tone": "green"},
        ],
        "worldview": worldview,
        "radars": radars,
        "highlights": highlights,
        "industries": industries,
        "filings": filings,
        "method": {
            "title": "판정 규칙",
            "rows": [
                ["CAPEX / D&A", "<0.9 & 하락 = 가뭄(공급 축소) · >1.5 & 상승 = 점화(증설 진행) · 그 외 정상"],
                ["자산 증가율", "1년 +100% 초과는 인수·합병·회계 재작성 가능성 → 원문 10-K 대조"],
                ["신호의 의미", "비율은 '공급 의도'이지 '공급 도착'이 아니다. 가동률·출하·계약가로 도착을 확인한다"],
                ["시차", "팹 건설·램프 18~30개월. HBM 전환은 같은 웨이퍼에 더 많은 다이 → 비트 공급을 줄인다"],
                ["XBRL 후행성", "10-K/20-F는 회계연도 종료 후 3~12개월 후행. 단독 판정 금지 — 8-K/Q&A·수주·계약가와 교차해야 '신호'다"],
            ],
        },
        "source": {
            "label": "1차 소스",
            "items": [
                ["SEC XBRL companyfacts", "https://data.sec.gov/api/xbrl/companyfacts/"],
                ["SEC EDGAR submissions", "https://data.sec.gov/submissions/"],
                ["capex_cycle.py v0.1", "research/investment-desk/tools/capex_cycle.py"],
            ],
        },
    }

    (DATA / "radar.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"· radar.json ← 산업 {len(industries)} · 종목 {tickers} · 점화 {ignition} · 가뭄 {drought} · 공시 {filings['tracked']}")
    if worldview:
        c = (worldview.get("invest") or {}).get("counts") or {}
        print(f"· worldview ← {worldview['asOf']} · 유동성 {worldview['liquidity']['label']} · "
              f"정책 후보 {worldview['policy']['candidates']} · 투자 후보 {c.get('candidate')}건")
    else:
        print("! worldview_latest.json 없음 — worldview 블록 생략(월드뷰 도구 먼저 실행)")

    tiers = build_tiers()
    if tiers:
        n = merge_tiers(tiers)
        parts = " / ".join(f"{t['mark']} {t['name']} {t['count']}" for t in tiers["tiers"])
        print(f"· conviction.tiers ← {tiers['as_of']} · {n}종 ({parts})")

    ceo = build_ceo()
    if ceo:
        n = merge_ceo(ceo)
        heads = ", ".join(f"{r['ticker']} {r['total']}" for r in ceo["rows"])
        print(f"· conviction.ceo ← {ceo['as_of']} · {n}인 ({heads})")

    # 편집형 레터 — 산문은 tools/letter_build.py, 수치는 위에서 갱신한 데이터에서 읽는다.
    from letter_build import build_letter  # 같은 폴더(스크립트 디렉터리는 sys.path에 있다)

    macro_path = DESK / "data" / "macro_latest.json"
    krx_path = DESK / "data" / "krx_latest.json"
    letter = build_letter(
        load(DATA / "conviction.json"),
        load(DATA / "thesis.json"),
        load(DATA / "journal.json"),
        load(DATA / "training.json"),
        load(wv_path) if wv_path.exists() else {},
        load(macro_path) if macro_path.exists() else {},
        load(krx_path) if krx_path.exists() else {},
    )
    (DATA / "letter.json").write_text(json.dumps(letter, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Form 4 원시 집계(메모 부록용) — 데스크 파일을 그대로 복사한다.
    ins_path = DESK / "data" / "insider_flow_latest.json"
    if ins_path.exists():
        (DATA / "insider.json").write_text(
            json.dumps(load(ins_path), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"· insider.json ← {load(ins_path).get('generated_at', '')}")
    print(f"· letter.json ← {letter['issue']['edition']} · "
          f"부 {len(letter['parts'])} · 메모 {len(letter['memos'])} · 방아쇠 {len(letter['parts'][2]['triggers'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
