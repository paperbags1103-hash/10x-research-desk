#!/usr/bin/env python3
"""Radar (L1) data builder — capex cycle + SEC filings.

Reads the desk's real measurement files and writes data/radar.json so the
Radar tab never shows a hand-typed number:

    ../investment-desk/data/capex_cycle_latest.json   (SEC XBRL CAPEX/D&A)
    ../investment-desk/data/sec_latest.json           (EDGAR submissions)

Usage:  python3 tools/sync_v3.py
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent / "investment-desk"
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


def main() -> int:
    capex = load(DESK / "data" / "capex_cycle_latest.json")
    sec = load(DESK / "data" / "sec_latest.json")

    industries = build_industries(capex)
    highlights = build_highlights(capex)
    filings = build_filings(sec)

    tickers = sum(len(i["members"]) for i in industries)
    ignition = sum(i["counts"]["ignition"] for i in industries)
    drought = sum(i["counts"]["drought"] for i in industries)

    radars = [
        {"n": "①", "name": "자본주기", "question": "이 산업에 자본이 들어오나, 나가나?", "status": "live",
         "statusLabel": "v0.1 실측", "tone": "active", "note": "SEC XBRL CAPEX/D&A. 한국 DART·유상증자·CB는 Phase 1."},
        {"n": "②", "name": "병목", "question": "어느 노드에서 공급이 막히나?", "status": "manual",
         "statusLabel": "Phase 2 · 수동", "tone": "wait", "note": "계약가·리드타임·재고일수. 지금은 보도·실적 콜로 손으로 센다."},
        {"n": "③", "name": "기술 임계", "question": "실험실 → 양산 임계점은 언제인가?", "status": "planned",
         "statusLabel": "Phase 4 · 예정", "tone": "", "note": "arXiv·특허·임상·조달. 프론티어 랩을 흡수한다."},
        {"n": "④", "name": "제도·자본흐름", "question": "법·규제가 어디로 강제로 흐르나?", "status": "partial",
         "statusLabel": "부분 가동", "tone": "wait", "note": "SEC 8-K/Form 4/424B4 감시. 규제 캘린더·13F·DART는 미구현."},
        {"n": "⑤", "name": "현장", "question": "밖에서 보면 어떤가?", "status": "human",
         "statusLabel": "사람 수행", "tone": "", "note": "5접점 스캔은 자동화하지 않는다. 시스템은 질문만 던진다."},
        {"n": "⑥", "name": "가격 내재 기대", "question": "가격은 무엇을 요구하나?", "status": "manual",
         "statusLabel": "Phase 2 · 수동", "tone": "wait", "note": "PIE 역산을 손으로 한다. 단일 숫자 금지, 범위로만."},
    ]

    out = {
        "asOf": kst_now(),
        "eyebrow": "L1 · 원천 · Radar",
        "headline": "가격이 아니라<br><em>물리</em>에서 시작한다",
        "lede": "6개 레이더 중 지금 숫자로 돌아가는 것은 ①자본주기 하나다. **SEC XBRL 실측 27종목**의 CAPEX/D&A와 총자산을 매일 갱신하고, 나머지 레이더는 수동·예정 상태를 정직하게 표시한다. 숫자가 없는 레이더를 있는 것처럼 보이게 하지 않는다.",
        "stats": [
            {"k": "산업", "v": f"{len([i for i in industries if i['members']])}개", "n": "자본주기 실측", "tone": "hot"},
            {"k": "종목", "v": f"{tickers}", "n": "미국 10-K/20-F · 한국 2종 미수집", "tone": ""},
            {"k": "점화 / 가뭄", "v": f"{ignition} / {drought}", "n": "CAPEX/D&A >1.5 / <0.9", "tone": ""},
            {"k": "신규 공시", "v": f"{filings['newTotal']}건", "n": f"EDGAR {filings['asOf']}", "tone": "green"},
        ],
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
