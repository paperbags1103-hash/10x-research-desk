#!/usr/bin/env python3
"""10X Research Desk — v3.0 data self-check.

Run before every publish. It does four jobs:

  1. Schema/contract check   — every data/*.json parses and carries the keys the
                               v3.0 renderer (assets/app.js) expects:
                               thesis(L0) · radar(L1) · conviction(L2) · journal(L3) · training(L4)
  2. Grade discipline        — A/B/C/X + 6 cells + gate v2.2. Score fields are rejected,
                               leading evidence must carry a state (관측/부분/미관측), and a
                               grade must not be better than its evidence allows:
                                 A = 증거 3/3 + Red Team 3/3 통과
                                 B = 증거 2/3 이상 + 줄마다 1차 접촉(통과+부분 ≥2)
                                     + 미반증 중 무효화선 미승격 0
                                 C = 그 외
  3. Tier discipline         — 10x/5x/2x 수익 티어는 데스크 원본(data/tier_candidates.json)을
                               sync_v3.py가 옮긴 것이어야 하고, 각 행에 가격·산수·무효화·등급이
                               있어야 한다.
  4. Page contract           — index.html nav, app.js FILES and VIEWS all agree on
                               the same five tabs.
  5. Privacy lint            — the site is a PUBLIC GitHub Pages page: no real name,
                               phone, e-mail, account size or seed amount may land in
                               a data file. Weights are %, performance is Base 100.

Usage:
    python3 tools/selfcheck.py            # check only
    python3 tools/selfcheck.py --stamp    # check + stamp meta.json
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
KST = dt.timezone(dt.timedelta(hours=9))

REQUIRED = {
    "meta": ["title", "updatedAt", "dataVersion"],
    "thesis": ["asOf", "eyebrow", "headline", "lede", "stats", "theses", "reading", "liquidity", "watch"],
    "radar": ["asOf", "eyebrow", "headline", "lede", "stats", "radars", "highlights", "industries", "filings", "method"],
    "conviction": ["asOf", "eyebrow", "headline", "lede", "stats", "grades", "board", "riskRules", "ticket"],
    "journal": ["asOf", "eyebrow", "headline", "lede", "stats", "format", "rubric", "backfill", "entries", "monthly", "calendar", "ledger", "portfolio"],
    "training": ["asOf", "eyebrow", "headline", "lede", "stats", "today", "rhythm", "principles", "archive"],
    "letter": ["issue", "summary", "parts", "memos", "tiersIntro", "archive", "colophon"],
    "insider": [],
}

TABS = ["letter", "memos", "tiers", "archive"]
LEGACY = ["thesis", "radar", "conviction", "journal", "training"]
GRADES = {"A", "B", "C", "X"}
STATES = {"관측", "부분", "미관측"}
RED_TEAM_STATUS = {"통과", "부분", "미반증"}
SIGNALS = {"drought", "normal", "ignition", "unknown"}

PRIVACY = [
    (re.compile(r"(?<![\dA-Za-z])01[016789][-.\s]\d{3,4}[-.\s]\d{4}(?!\d)"), "휴대폰 번호 형태"),
    (re.compile(r"(?<![\dA-Za-z])01[016789]\d{7,8}(?![\dA-Za-z])"), "휴대폰 번호 형태"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}"), "이메일 주소"),
    (re.compile(r"\d[\d,]*\s*만\s*원"), "원화 금액(계좌 규모 노출)"),
    (re.compile(r"\d[\d,]*\s*억\s*원(?!\s*(?:규모|이상|이하|대))"), "원화 금액(계좌 규모 노출)"),
    (re.compile(r"시드\s*(?:금액|자금)"), "시드 금액 표현"),
    # --- 개인 재무·시드 관련 차단 (2026-11-30 지시: 웹에는 순수 리서치만) ---
    (re.compile(r"(?<![\d,])(?:4,?000)\s*만"), "시드 금액 표현(4,000만)"),
    (re.compile(r"(?<![\d,])(?:4|40)\s*억\s*(?:원|목표|자산|계좌|규모|대)"), "목표 금액 표현(4억·40억)"),
    (re.compile(r"(?<![\d,])500\s*억\s*(?:원|목표|자산|계좌|규모|대)"), "목표 금액 표현(500억)"),
    (re.compile(r"1,?250\s*배"), "복리 목표 표현(1,250배)"),
    (re.compile(r"계좌\s*잔고"), "계좌 잔고 표현"),
    (re.compile(r"(?:^|[^가-힣])시드(?![가-힣])"), "시드 표현"),
    (re.compile(r"(?:목표|최종)\s*자산\s*(?:[\d,]|억|조)"), "목표 자산 금액"),
]

TIER_KEYS = ["10x", "5x", "2x"]
TIER_ROW_FIELDS = ("ticker", "name", "price", "mcap", "dd", "contradiction",
                   "math", "base", "bull", "invalidation", "grade", "mgmt")

errors: list[str] = []
warnings: list[str] = []

# 실명·호칭 차단 목록 — 평문 대신 소금 섞은 SHA-256 앞 16자리만 보관한다.
PII_SALT = "10x-research-desk/pii-guard/v1"
PII_NAME_HASHES = {
    "b46a0dc268babbe6",  # 본인 실명
    "9c26ad68000887cf",  # 배우자 호칭
    "c888263d30d09278",  # 배우자 애칭
    "2395d7f3d72fb7d3",  # 앱 닉네임
    "c363a1f4b4e41722",  # 비서 이름
    "d8568173d2d6ef36",  # 가족 애칭
    "2c12ca4fb3eb34c7",  # 지인 이름
}
PII_WORD_HASHES = {"2709fdd28970b860"}
PII_NAME_MIN, PII_NAME_MAX = 3, 5
PII_JOIN_GAP = 2
PII_RUN = re.compile(r"[0-9A-Za-z\uac00-\ud7a3]+")
_hash_cache: dict[str, str] = {}


def pii_hash(word: str) -> str:
    return hashlib.sha256((PII_SALT + word.lower()).encode("utf-8")).hexdigest()[:16]


def blocked_name_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []

    def scan(positions: list[int], body: str, base: int) -> None:
        s = "".join(body[p] for p in positions)
        for size in range(PII_NAME_MIN, PII_NAME_MAX + 1):
            for i in range(len(s) - size + 1):
                w = s[i:i + size]
                h = _hash_cache.get(w)
                if h is None:
                    h = _hash_cache[w] = pii_hash(w)
                if h in PII_NAME_HASHES:
                    spans.append((base + positions[i], base + positions[i + size - 1] + 1))

    base = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        for m in PII_RUN.finditer(body):
            if pii_hash(m.group()) in PII_WORD_HASHES:
                spans.append((base + m.start(), base + m.end()))
        positions = [i for i, ch in enumerate(body) if PII_RUN.match(ch)]
        if positions:
            segment = [positions[0]]
            for prev, cur in zip(positions, positions[1:]):
                gap = body[prev + 1:cur]
                if len(gap) <= PII_JOIN_GAP and not gap.strip():
                    segment.append(cur)
                else:
                    if len(segment) >= PII_NAME_MIN:
                        scan(segment, body, base)
                    segment = [cur]
            if len(segment) >= PII_NAME_MIN:
                scan(segment, body, base)
        base += len(line)
    spans.sort()
    merged: list[tuple[int, int]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def load(name: str):
    path = DATA / f"{name}.json"
    if not path.exists():
        errors.append(f"{name}.json 파일 없음")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{name}.json JSON 오류 — line {exc.lineno}: {exc.msg}")
        return None


def check_structure(store: dict) -> None:
    for name, keys in REQUIRED.items():
        obj = store.get(name)
        if obj is None:
            continue
        for k in keys:
            if k not in obj or obj[k] in (None, "", [], {}):
                errors.append(f"{name}.json: 필수 키 누락/빈 값 '{k}'")

    check_thesis(store.get("thesis") or {})
    check_radar(store.get("radar") or {})
    check_conviction(store.get("conviction") or {})
    check_ceo(store.get("conviction") or {})
    check_tiers(store.get("conviction") or {})
    check_journal(store.get("journal") or {})
    check_training(store.get("training") or {})


def check_thesis(t: dict) -> None:
    if not t:
        return
    theses = t.get("theses") or []
    if len(theses) > 3:
        errors.append(f"thesis.theses: {len(theses)}개 — 최대 3개(가지치기 규율). 넘으면 가장 약한 1개를 보류 풀로")
    if len(theses) < 2:
        errors.append(f"thesis.theses: {len(theses)}개 — 최소 2개 필요")
    if not t.get("parked"):
        warnings.append("thesis.parked: 보류 테제 풀 없음")
    seen = set()
    for th in theses:
        n = th.get("n") or "?"
        if n in seen:
            errors.append(f"thesis.theses: 중복 번호 {n}")
        seen.add(n)
        for k in ("n", "title", "constraint", "bottleneck", "beneficiaries", "invalidation", "horizon", "status"):
            if not th.get(k):
                errors.append(f"thesis[{n}]: '{k}' 누락")
        ev = th.get("evidence") or []
        if len(ev) < 2 and th.get("status") != "관찰":
            warnings.append(f"thesis[{n}]: 근거 {len(ev)}개 — 2개 이상 권장(관찰 테제 제외)")
        for e in ev:
            if not e.get("k") or not e.get("v"):
                errors.append(f"thesis[{n}].evidence: k/v 누락")
            if not e.get("date"):
                warnings.append(f"thesis[{n}].evidence '{e.get('k')}': 날짜 없음")

    rd = t.get("reading") or {}
    items = rd.get("items") or []
    if len(items) != 6:
        errors.append(f"thesis.reading.items: {len(items)}개 — 세상 읽기 6대 레이더여야 함")
    for w in items:
        for k in ("n", "name", "question", "cadence", "status", "example", "forced"):
            if not w.get(k):
                errors.append(f"thesis.reading[{w.get('n')}]: '{k}' 누락")
        if len(w.get("sources") or []) < 2:
            errors.append(f"thesis.reading[{w.get('n')}]: 1차 소스 2개 이상 필요")
        if w.get("status") not in {"가동", "첫 노트 대상"}:
            errors.append(f"thesis.reading[{w.get('n')}]: status '{w.get('status')}' — 가동/첫 노트 대상")
    if len(rd.get("flow") or []) != 3:
        errors.append("thesis.reading.flow: 언제/어디로/빈칸 3행 필요")
    if not rd.get("output"):
        errors.append("thesis.reading.output 누락")

    ms = t.get("mission") or {}
    if len(ms.get("stages") or []) != 3:
        errors.append("thesis.mission.stages: 3단계 경로 필요")
    for st in ms.get("stages") or []:
        for k in ("stage", "multiple", "focus", "rule", "ban"):
            if not st.get(k):
                errors.append(f"thesis.mission[{st.get('stage')}]: '{k}' 누락")
    if not ms.get("rule") or not ms.get("current"):
        errors.append("thesis.mission: rule/current 누락")

    liq = t.get("liquidity") or {}
    v = liq.get("verdict") or {}
    for k in ("broken", "warn", "hold"):
        if not isinstance(v.get(k), int):
            errors.append(f"thesis.liquidity.verdict.{k} 숫자 아님")
    gauges = liq.get("gauges") or []
    if len(gauges) != 5:
        warnings.append(f"thesis.liquidity.gauges: {len(gauges)}개 — 5대 계기판 기대값")
    for g in gauges:
        for k in ("n", "name", "current", "threshold", "verdict"):
            if not g.get(k):
                errors.append(f"thesis.liquidity.gauges[{g.get('n')}]: '{k}' 누락")
    for c in liq.get("credit") or []:
        for k in ("k", "v", "date", "threshold"):
            if not c.get(k):
                errors.append(f"thesis.liquidity.credit[{c.get('k')}]: '{k}' 누락")


def check_radar(r: dict) -> None:
    if not r:
        return
    radars = r.get("radars") or []
    if len(radars) != 6:
        errors.append(f"radar.radars: {len(radars)}개 — 6개 레이더여야 함")
    for x in radars:
        for k in ("n", "name", "question", "statusLabel", "note"):
            if not x.get(k):
                errors.append(f"radar.radars[{x.get('n')}]: '{k}' 누락")

    hl = r.get("highlights") or []
    if len(hl) < 4:
        errors.append(f"radar.highlights: {len(hl)}개 — 최소 4개 필요")
    for h in hl:
        if not h.get("ticker") or h.get("ratio") is None:
            errors.append(f"radar.highlights[{h.get('ticker')}]: ticker/ratio 누락")
        if not h.get("series"):
            errors.append(f"radar.highlights[{h.get('ticker')}]: 시계열 없음")

    inds = r.get("industries") or []
    if len(inds) < 5:
        errors.append(f"radar.industries: {len(inds)}개 — 최소 5개 필요")
    tickers = 0
    for ind in inds:
        members = ind.get("members") or []
        tickers += len(members)
        for m in members:
            tag = m.get("ticker") or "?"
            if not tag:
                errors.append(f"radar.industries[{ind.get('name')}]: 티커 없는 행")
            if m.get("signal") not in SIGNALS:
                errors.append(f"radar.industries[{ind.get('name')}].{tag}: signal '{m.get('signal')}'")
            if m.get("ratio") is None and m.get("signal") != "unknown":
                errors.append(f"radar.industries[{ind.get('name')}].{tag}: 비율 없이 신호 '{m.get('signal')}'")
            if m.get("signal") == "ignition" and (m.get("ratio") or 0) < 1.5:
                errors.append(f"radar.industries[{ind.get('name')}].{tag}: 점화인데 비율 {m.get('ratio')} < 1.5")
            if m.get("signal") == "drought" and (m.get("ratio") or 0) >= 0.9:
                errors.append(f"radar.industries[{ind.get('name')}].{tag}: 가뭄인데 비율 {m.get('ratio')} >= 0.9")
    if tickers < 20:
        warnings.append(f"radar: 실측 종목 {tickers}개 — 27개 기대값")

    f = r.get("filings") or {}
    for k in ("asOf", "tracked", "rows", "note"):
        if f.get(k) in (None, "", [], {}):
            errors.append(f"radar.filings: '{k}' 누락")
    for row in f.get("rows") or []:
        if not row.get("ticker"):
            errors.append("radar.filings.rows: 티커 없는 행")
        for fl in row.get("filings") or []:
            if not fl.get("form") or not fl.get("filed"):
                errors.append(f"radar.filings[{row.get('ticker')}]: form/filed 누락")
            if not fl.get("url"):
                warnings.append(f"radar.filings[{row.get('ticker')}].{fl.get('form')}: url 없음")

    md = r.get("method") or {}
    if not md.get("rows"):
        errors.append("radar.method.rows 누락")
    elif not any("후행" in str(row[0]) + str(row[1]) for row in md["rows"]):
        errors.append("radar.method: XBRL 후행성(3~12개월) 교차 규칙 행이 필요")


def check_conviction(c: dict) -> None:
    if not c:
        return
    grades = c.get("grades") or []
    if {g.get("grade") for g in grades} != GRADES:
        errors.append(f"conviction.grades: {sorted(g.get('grade') for g in grades)} — A/B/C/X 모두 필요")
    for g in grades:
        for k in ("grade", "condition", "action"):
            if not g.get(k):
                errors.append(f"conviction.grades[{g.get('grade')}]: '{k}' 누락")
        if not isinstance(g.get("count"), int):
            errors.append(f"conviction.grades[{g.get('grade')}].count 숫자 아님")

    board = c.get("board") or []
    if len(board) > 3:
        errors.append(f"conviction.board: {len(board)}개 — 실전 후보 최대 3개. 넘으면 가장 약한 1개를 관찰 풀로")
    if len(board) < 2:
        errors.append(f"conviction.board: {len(board)}개 — 최소 2개 필요")
    if len(c.get("watchPool") or []) < 3:
        errors.append("conviction.watchPool: 관찰 풀 3종 이상 필요(내려온 후보는 삭제하지 않는다)")
    seen = set()
    counted = {"A": 0, "B": 0, "C": 0, "X": 0}
    for item in board:
        tag = item.get("ticker") or "?"
        if tag in seen:
            errors.append(f"conviction.board: 중복 티커 {tag}")
        seen.add(tag)
        if "score" in item:
            errors.append(f"conviction[{tag}]: 'score' 필드 금지 — v3.0은 등급제다")
        g = item.get("grade")
        if g not in GRADES:
            errors.append(f"conviction[{tag}]: grade '{g}'")
        else:
            counted[g] += 1
        for k in ("ticker", "name", "thesis", "lens", "grade", "status", "oneLiner", "cells", "evidence", "invalidation", "stance"):
            if not item.get(k):
                errors.append(f"conviction[{tag}]: '{k}' 누락")

        cells = item.get("cells") or {}
        four = cells.get("four") or []
        if len(four) != 4:
            errors.append(f"conviction[{tag}].cells.four: {len(four)}문장 — 4문장이어야 함")
        pie = cells.get("pie") or {}
        for k in ("market", "ours", "gap"):
            if not pie.get(k):
                errors.append(f"conviction[{tag}].cells.pie.{k} 누락")
        fac = cells.get("factors") or {}
        for k in ("logic", "misread", "downside"):
            if not fac.get(k):
                errors.append(f"conviction[{tag}].cells.factors.{k} 누락")
        for k in ("t18", "decade"):
            if not cells.get(k):
                errors.append(f"conviction[{tag}].cells.{k} 누락")
        bears = cells.get("bear") or []
        if len(bears) != 3:
            errors.append(f"conviction[{tag}].cells.bear: {len(bears)}개 — 3개 필요")
        refuted = 0
        for b in bears:
            for k in ("claim", "refute", "ok"):
                if k not in b:
                    errors.append(f"conviction[{tag}].cells.bear: '{k}' 누락 ({b.get('claim')})")
            if b.get("ok") is True:
                refuted += 1

        ev = item.get("evidence") or []
        if len(ev) < 3:
            errors.append(f"conviction[{tag}]: 선행증거 3개 필요")
        observed = 0
        for e in ev:
            if e.get("state") not in STATES:
                errors.append(f"conviction[{tag}].evidence '{e.get('k')}': state '{e.get('state')}'")
            if not e.get("date"):
                errors.append(f"conviction[{tag}].evidence '{e.get('k')}': 날짜 없음")
            if e.get("state") == "관측":
                observed += 1
        if not item.get("invalidation"):
            errors.append(f"conviction[{tag}]: 무효화 조건 누락")

        # 경영진·오너십 (§2-c) — 보드의 모든 카드는 4항목 + 판정 + 근거를 갖는다.
        mg = item.get("mgmt") or {}
        for k in ("ownership", "execution", "capital", "candor", "verdict", "source"):
            if not mg.get(k):
                errors.append(f"conviction[{tag}].mgmt: '{k}' 누락 — PLAYBOOK §2-c")

        # 등급-증거 정합성 (게이트 v2.2): 등급이 증거보다 좋을 수 없다.
        if g == "A" and (observed < 3 or refuted < 3):
            errors.append(f"conviction[{tag}]: A인데 관측 {observed}/3 · 숫자반증 {refuted}/3")
        if g == "B" and observed < 2:
            errors.append(f"conviction[{tag}]: B인데 관측 {observed}/3 — 2개 이상 필요")
        # bear 표(숫자 반증 3개)는 카드 표시용이다. 등급 판정은 red_team 게이트 한 축으로 통일(v2.2).
        if g == "X" and not item.get("xReason"):
            warnings.append(f"conviction[{tag}]: X인데 사유(xReason) 없음")

        # Red Team 게이트 — A/B는 숏 논리 3개와 1차 데이터 반증이 필수다.
        rt = item.get("red_team") or {}
        lines = rt.get("lines") or []
        if g in ("A", "B"):
            if len(lines) != 3:
                errors.append(f"conviction[{tag}]: {g}인데 red_team 3개가 아니다({len(lines)})")
            passed = 0
            partial = 0
            open_unrefuted = 0
            for i, line in enumerate(lines, 1):
                for k in ("n", "short", "refute", "status"):
                    if not line.get(k):
                        errors.append(f"conviction[{tag}].red_team[{i}]: '{k}' 누락")
                if line.get("status") not in RED_TEAM_STATUS:
                    errors.append(f"conviction[{tag}].red_team[{i}]: status '{line.get('status')}'")
                if line.get("status") == "통과":
                    passed += 1
                elif line.get("status") == "부분":
                    partial += 1
                elif line.get("status") == "미반증" and not line.get("promoted"):
                    open_unrefuted += 1
            if g == "A" and passed < 3:
                errors.append(f"conviction[{tag}]: A인데 Red Team 통과 {passed}/3")
            if g == "B":
                if open_unrefuted:
                    errors.append(f"conviction[{tag}]: B인데 미반증 {open_unrefuted}개가 무효화선으로 승격되지 않았다 — C 상한")
                if passed + partial < 2:
                    errors.append(f"conviction[{tag}]: B인데 1차 데이터 접촉(통과+부분) {passed + partial}/3 — 2개 이상 필요")
            if not rt.get("verdict"):
                errors.append(f"conviction[{tag}].red_team: verdict 누락")
        elif lines and len(lines) != 3:
            warnings.append(f"conviction[{tag}]: red_team {len(lines)}개 — 3개 권장")

    for g in grades:
        if isinstance(g.get("count"), int) and g["grade"] in counted and g["count"] != counted[g["grade"]]:
            errors.append(f"conviction.grades[{g['grade']}].count {g['count']} ≠ 보드 실제 {counted[g['grade']]}")

    ct = c.get("contradiction") or {}
    if len(ct.get("lines") or []) != 3:
        errors.append("conviction.contradiction.lines: 결정적 모순 / Red Team / 무효화 3줄 필요")
    for l in ct.get("lines") or []:
        if not l.get("k") or not l.get("v"):
            errors.append("conviction.contradiction.lines: k/v 누락")

    ticket = c.get("ticket") or {}
    for k in ("label", "question", "verdict", "items"):
        if not ticket.get(k):
            errors.append(f"conviction.ticket: '{k}' 누락")
    if ticket.get("items") and len(ticket["items"]) < 3:
        errors.append("conviction.ticket.items: 3개 필요")
    for it in ticket.get("items") or []:
        if not it.get("title") or not it.get("body"):
            errors.append("conviction.ticket.items: title/body 누락")


def check_tiers(c: dict) -> None:
    """수익 티어 — 10x/5x/2x. 데스크 원본(tier_candidates.json)을 sync_v3.py가 옮긴 것이어야 한다."""
    T = c.get("tiers") or {}
    tiers = T.get("tiers") or []
    if len(tiers) != 3:
        errors.append(f"conviction.tiers: {len(tiers)}개 — 10x/5x/2x 3개여야 함")
    keys = [t.get("key") for t in tiers]
    if keys != TIER_KEYS:
        errors.append(f"conviction.tiers: 키 {keys} — {TIER_KEYS} 순서")
    seen_total = 0
    for t in tiers:
        k = t.get("key")
        for f in ("mark", "name", "range", "frame", "note"):
            if not t.get(f):
                errors.append(f"conviction.tiers[{k}]: '{f}' 누락")
        rows = t.get("rows") or []
        if not (2 <= len(rows) <= 6):
            errors.append(f"conviction.tiers[{k}]: {len(rows)}종 — 2~6종이어야 한 화면에 들어간다")
        if t.get("count") != len(rows):
            errors.append(f"conviction.tiers[{k}]: count {t.get('count')} ≠ 행 {len(rows)}")
        seen = set()
        for r in rows:
            tag = r.get("ticker") or "?"
            if tag in seen:
                errors.append(f"conviction.tiers[{k}]: 중복 티커 {tag}")
            seen.add(tag)
            for f in TIER_ROW_FIELDS:
                if r.get(f) in (None, ""):
                    errors.append(f"conviction.tiers[{k}][{tag}]: '{f}' 누락")
            if r.get("grade") not in GRADES:
                errors.append(f"conviction.tiers[{k}][{tag}]: grade '{r.get('grade')}'")
            for f in ("base", "bull"):
                if r.get(f) and "x" not in str(r.get(f)):
                    errors.append(f"conviction.tiers[{k}][{tag}]: {f} '{r.get(f)}' — 배수(x) 표기 필요")
        seen_total += len(rows)

    legend = T.get("legend") or []
    if len(legend) < 2:
        errors.append("conviction.tiers.legend: 티어·등급 해설 2줄 이상 필요")

    # 데스크 원본과 동기화되었는지 — 손으로 고친 사이트 사본을 막는다.
    src = ROOT.parent / "investment-desk" / "data" / "tier_candidates.json"
    if src.exists():
        try:
            desk = json.loads(src.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"tier_candidates.json JSON 오류 — {exc.msg}")
            desk = {}
        if desk.get("generated_at") != T.get("generated_at"):
            errors.append("conviction.tiers가 데스크 원본과 다르다 — python3 tools/sync_v3.py를 먼저 실행할 것")
        desk_rows = sum(len(t.get("rows") or []) for t in desk.get("tiers") or [])
        if desk_rows and desk_rows != seen_total:
            errors.append(f"conviction.tiers: {seen_total}종 ≠ 데스크 원본 {desk_rows}종")


def check_ceo(c: dict) -> None:
    """CEO·창업자 프로파일 — 데스크 원본(ceo_profiles.json)을 sync가 옮긴 것이어야 하고,
    축 점수의 합이 총점과 같아야 한다(손으로 총점을 고치는 것을 막는다)."""
    ceo = c.get("ceo") or {}
    rows = ceo.get("rows") or []
    if not rows:
        errors.append("conviction.ceo: CEO 프로파일 블록 없음 — data/ceo_profiles.json + sync_v3.py")
        return
    if len(rows) < 3:
        errors.append(f"conviction.ceo: {len(rows)}인 — 3인 이상 필요")
    axes_keys = ("ownership", "execution", "capital", "network", "reputation")
    for r in rows:
        tag = r.get("ticker") or "?"
        for k in ("rank", "name", "company", "ticker", "total", "axes",
                  "origin", "network", "skin", "reputation", "verdict"):
            if r.get(k) in (None, "", {}):
                errors.append(f"conviction.ceo[{tag}]: '{k}' 누락")
        ax = r.get("axes") or {}
        try:
            s = sum(int(ax.get(k) or 0) for k in axes_keys)
        except (TypeError, ValueError):
            errors.append(f"conviction.ceo[{tag}]: axes 숫자 아님")
            continue
        if s != int(r.get("total") or 0):
            errors.append(f"conviction.ceo[{tag}]: 축 합 {s} ≠ 총점 {r.get('total')}")

    src = ROOT.parent / "investment-desk" / "data" / "ceo_profiles.json"
    if src.exists():
        try:
            desk = json.loads(src.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"ceo_profiles.json JSON 오류 — {exc.msg}")
            return
        if desk.get("generated_at") != ceo.get("generated_at"):
            errors.append("conviction.ceo가 데스크 원본과 다르다 — python3 tools/sync_v3.py를 먼저 실행할 것")
        if len(desk.get("rows") or []) != len(rows):
            errors.append(f"conviction.ceo: {len(rows)}인 ≠ 데스크 원본 {len(desk.get('rows') or [])}인")


def check_journal(j: dict) -> None:
    if not j:
        return
    entries = j.get("entries") or []
    if len(entries) < 3:
        errors.append(f"journal.entries: {len(entries)}건 — 최소 3건 필요")
    seen = set()
    for e in entries:
        eid = e.get("id") or "?"
        if eid in seen:
            errors.append(f"journal.entries: 중복 id {eid}")
        seen.add(eid)
        for k in ("id", "date", "asset", "decision", "hypothesis", "contrary", "invalid", "confidence", "exec", "result"):
            if not e.get(k):
                errors.append(f"journal[{eid}]: '{k}' 누락 — 집행 전 4문장이 비면 채점할 수 없다")
        proc = e.get("process") or {}
        for k in ("a", "b", "c", "d"):
            if not proc.get(k):
                errors.append(f"journal[{eid}].process.{k} 누락")
        if not e.get("evidence"):
            warnings.append(f"journal[{eid}]: 근거 없음")

    bf = j.get("backfill") or {}
    if not bf.get("rows"):
        errors.append("journal.backfill.rows 누락")
    for r in bf.get("rows") or []:
        for k in ("id", "date", "asset", "decision", "sentence", "score"):
            if not r.get(k):
                errors.append(f"journal.backfill[{r.get('id')}]: '{k}' 누락")

    m = j.get("monthly") or {}
    if len(m.get("rows") or []) != 4:
        errors.append("journal.monthly.rows: 과정 채점 4항목 필요")
    if not m.get("total"):
        errors.append("journal.monthly.total 누락")

    check_portfolio(j.get("portfolio") or {})

    led = j.get("ledger") or {}
    items = led.get("items") or []
    if len(items) != 11:
        warnings.append(f"journal.ledger: {len(items)}건 — 001~011 11건 기대값")
    for i in items:
        for k in ("id", "date", "name", "ticker", "status"):
            if not i.get(k):
                errors.append(f"journal.ledger[{i.get('id')}]: '{k}' 누락")


def check_portfolio(p: dict) -> None:
    """실전 계좌 — 비중(%)·현금·잔여 생존 버퍼만. 금액·3종목 초과는 거부한다."""
    if not p:
        return
    for k in ("asOf", "label", "note", "investedPct", "cashPct", "positions", "slots", "buffer", "scenarios"):
        if k not in p:
            errors.append(f"journal.portfolio: '{k}' 누락")
    try:
        total = float(p.get("investedPct", 0)) + float(p.get("cashPct", 0))
        if abs(total - 100) > 0.01:
            errors.append(f"journal.portfolio: 투입 {p.get('investedPct')} + 현금 {p.get('cashPct')} ≠ 100")
    except (TypeError, ValueError):
        errors.append("journal.portfolio: investedPct/cashPct 숫자 아님")

    slots = p.get("slots") or {}
    if slots.get("max") != 3:
        errors.append(f"journal.portfolio.slots.max: {slots.get('max')} — 집중 3종목 원칙은 3")
    pos = p.get("positions") or []
    if len(pos) > 3:
        errors.append(f"journal.portfolio.positions: {len(pos)}종목 — 최대 3")
    weight = 0.0
    for x in pos:
        for k in ("ticker", "weightPct"):
            if x.get(k) in (None, ""):
                errors.append(f"journal.portfolio.positions: '{k}' 누락")
        try:
            weight += float(x.get("weightPct") or 0)
        except (TypeError, ValueError):
            errors.append("journal.portfolio.positions: weightPct 숫자 아님")
    if pos and abs(weight - float(p.get("investedPct", 0))) > 0.1:
        errors.append(f"journal.portfolio: 포지션 비중합 {weight} ≠ 투입 비중 {p.get('investedPct')}")

    buf = p.get("buffer") or {}
    if "drawdownPct" not in buf:
        errors.append("journal.portfolio.buffer: drawdownPct 누락")

    stage = p.get("stage") or {}
    if not stage:
        errors.append("journal.portfolio.stage: 단계(Stage) 표기 누락")
    else:
        for k in ("id", "label", "totalMultiple", "singleCapPct", "cashBufferPct", "leverage", "noBlowUp", "transition"):
            if stage.get(k) in (None, ""):
                errors.append(f"journal.portfolio.stage: '{k}' 누락")
        if isinstance(stage.get("singleCapPct"), (int, float)) and stage["singleCapPct"] > 35:
            errors.append(f"journal.portfolio.stage.singleCapPct {stage['singleCapPct']}% — Stage 1 상한은 35%")
        if "레버리지" not in str(stage.get("leverage", "")):
            errors.append("journal.portfolio.stage.leverage: 무레버리지 원칙 명시 필요")
    if len(p.get("scenarios") or []) < 3:
        errors.append("journal.portfolio.scenarios: 3행 이상 필요")
    for i, s in enumerate(p.get("scenarios") or [], 1):
        for k in ("invested", "loss", "cash", "buffer"):
            if s.get(k) in (None, ""):
                errors.append(f"journal.portfolio.scenarios[{i}]: '{k}' 누락")

    blob = json.dumps(p, ensure_ascii=False)
    for bad in ("amountKrw", "investedKrw", "totalKrw", "seedKrw", "balanceKrw"):
        if bad in blob:
            errors.append(f"journal.portfolio: 금액 필드 '{bad}' — 웹에는 비중(%)만 올린다")
    if re.search(r"\d[\d,]*\s*(?:억|만)\s*원?", blob):
        errors.append("journal.portfolio: 원화 금액 표현 — 웹에는 비중(%)만 올린다")


def check_training(t: dict) -> None:
    if not t:
        return
    today = t.get("today") or {}
    for k in ("no", "date", "title", "signal", "questions", "reveal", "nextCheck"):
        if not today.get(k):
            errors.append(f"training.today: '{k}' 누락")
    if len(today.get("signal") or []) < 2:
        errors.append("training.today.signal: 2줄 이상 필요")
    if len(today.get("questions") or []) != 1:
        errors.append("training.today.questions: 질문은 1개여야 함(경량화)")
    if not today.get("passNote"):
        errors.append("training.today.passNote: 무응답 허용 문구 필요")
    for q in today.get("questions") or []:
        if not q.get("q") or not q.get("hint"):
            errors.append(f"training.today.questions[{q.get('n')}]: q/hint 누락")
        if q.get("type") == "choice" and len(q.get("options") or []) < 2:
            errors.append(f"training.today.questions[{q.get('n')}]: 선택지 부족")
    if len((today.get("reveal") or {}).get("lines") or []) != 3:
        errors.append("training.today.reveal.lines: 3줄 공식이어야 함")
    nc = today.get("nextCheck") or {}
    if not nc.get("date") or not nc.get("metric"):
        errors.append("training.today.nextCheck: date/metric 누락")
    if len(t.get("rhythm") or []) < 4:
        errors.append("training.rhythm: 4개 이상 주기 필요")


def check_pages(store: dict) -> None:
    """index.html 내비 · app.js 라우터 · data 파일이 같은 4개 섹션을 가리키는지.

    해시는 Letter(#letter) · Memos(#memos) · Tiers(#tiers) · Archive(#archive) 네 개이고,
    옛 해시(#thesis #conviction #journal #radar #training)는 app.js ROUTES에서 같은 화면으로
    연결되어야 한다(북마크 호환).
    """
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    navs = re.findall(r'data-nav="([a-z]+)"', index)
    if sorted(set(navs)) != sorted(TABS):
        errors.append(f"index.html: data-nav {sorted(set(navs))} — {TABS}와 불일치")
    for tab in TABS:
        if f'href="#{tab}"' not in index:
            errors.append(f"index.html: #{tab} 링크 없음")

    js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    m = re.search(r"var FILES = \[([^\]]+)\]", js)
    if not m:
        errors.append("app.js: FILES 목록을 찾지 못함")
    else:
        files = [x.strip().strip('"') for x in m.group(1).split(",")]
        missing = [x for x in files if x not in store]
        if missing:
            errors.append(f"app.js FILES {missing} — data에 없음")
        for need in ("letter", "thesis", "training", "insider"):
            if need not in files:
                errors.append(f"app.js FILES: '{need}' 데이터가 로드되지 않음")
    for tab in TABS:
        if f"{tab}: {{ view:" not in js:
            errors.append(f"app.js ROUTES에 {tab} 경로 없음")
    for old in LEGACY:
        if f"{old}: {{ view:" not in js:
            errors.append(f"app.js: 옛 해시 #{old} 호환 경로 없음")


def check_pwa() -> None:
    """PWA — 홈 화면에 앱으로 설치되는 조건(manifest·아이콘·iOS 메타)."""
    import struct

    man_path = ROOT / "manifest.webmanifest"
    if not man_path.exists():
        errors.append("manifest.webmanifest 없음 — 홈 화면 앱 설치 불가")
        return
    try:
        man = json.loads(man_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"manifest.webmanifest JSON 오류 — line {exc.lineno}: {exc.msg}")
        return
    for k in ("name", "short_name", "start_url", "display", "background_color", "theme_color", "icons"):
        if not man.get(k):
            errors.append(f"manifest.webmanifest: '{k}' 누락")
    if man.get("display") != "standalone":
        errors.append(f"manifest.display '{man.get('display')}' — standalone이어야 앱처럼 뜼다")
    if man.get("background_color", "").upper() != "#F4F2EC" or man.get("theme_color", "").upper() != "#F4F2EC":
        warnings.append("manifest: 배경/테마 색이 레터 페이퍼(#F4F2EC)와 다르다")

    sizes = set()
    for ic in man.get("icons") or []:
        src = ic.get("src") or ""
        p = ROOT / src
        if not p.exists():
            errors.append(f"manifest icon 파일 없음: {src}")
            continue
        sizes.add(ic.get("sizes"))
        head = p.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"manifest icon {src}: PNG 아님")
            continue
        w, h = struct.unpack(">II", head[16:24])
        if f"{w}x{h}" not in (ic.get("sizes") or ""):
            errors.append(f"manifest icon {src}: 실제 {w}x{h} ≠ 선언 {ic.get('sizes')}")
    for need in ("180x180", "512x512"):
        if need not in sizes:
            errors.append(f"manifest icons: {need} 아이콘 필요(iOS 홈화면 180 · 설치 배너 512)")

    index = (ROOT / "index.html").read_text(encoding="utf-8")
    for tag in ('rel="manifest"', 'rel="apple-touch-icon"', 'apple-mobile-web-app-capable',
                'apple-mobile-web-app-status-bar-style', 'apple-mobile-web-app-title'):
        if tag not in index:
            errors.append(f"index.html: {tag} 누락 — iOS 홈 화면 설치 조건")


def lint_privacy() -> None:
    for path in sorted(DATA.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(DATA)
        for rx, label in PRIVACY:
            for m in rx.finditer(text):
                start = max(0, m.start() - 40)
                snippet = text[start:m.end() + 40].replace("\n", " ")
                errors.append(f"data/{rel}: {label} 의심 — …{snippet}…")
        for start, end in blocked_name_spans(text):
            before = text[max(0, start - 30):start].replace("\n", " ")
            after = text[end:end + 30].replace("\n", " ")
            errors.append(f"data/{rel}: 실명/호칭 의심 — …{before}[차단어]{after}…")


def stamp() -> None:
    path = DATA / "meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    now = dt.datetime.now(KST)
    day = now.strftime("%Y.%m.%d")
    prev = str(meta.get("dataVersion", ""))
    letter = "a"
    if prev.startswith(day + "-"):
        tail = prev.split("-")[-1]
        if len(tail) == 1 and tail.isalpha() and tail < "z":
            letter = chr(ord(tail) + 1)
    meta["updatedAt"] = now.replace(microsecond=0).isoformat()
    meta["dataVersion"] = f"{day}-{letter}"
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"· stamped meta.json → {meta['dataVersion']} ({meta['updatedAt']})")


def main() -> int:
    store = {}
    for name in REQUIRED:
        obj = load(name)
        if obj is not None:
            store[name] = obj

    if not errors:
        check_structure(store)
        check_pages(store)
    check_pwa()
    lint_privacy()

    for w in warnings:
        print(f"! {w}")
    for e in errors:
        print(f"✗ {e}")

    if errors:
        print(f"\nFAIL — {len(errors)}개 오류. 수정 후 다시 실행할 것.")
        return 1

    board = (store.get("conviction") or {}).get("board") or []
    grades = {}
    for b in board:
        grades[b.get("grade")] = grades.get(b.get("grade"), 0) + 1
    tier_rows = sum(len(t.get("rows") or []) for t in (((store.get("conviction") or {}).get("tiers") or {}).get("tiers") or []))
    print(f"✓ data OK — thesis {len((store.get('thesis') or {}).get('theses') or [])} · "
          f"radar {sum(len(i.get('members') or []) for i in (store.get('radar') or {}).get('industries') or [])}종목 · "
          f"conviction {len(board)} ({', '.join(f'{k} {v}' for k, v in sorted(grades.items()))}) · "
          f"tiers {tier_rows} · "
          f"journal {len((store.get('journal') or {}).get('entries') or [])} · "
          f"training #{((store.get('training') or {}).get('today') or {}).get('no', '—')} · 경고 {len(warnings)}")

    if "--stamp" in sys.argv:
        stamp()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
