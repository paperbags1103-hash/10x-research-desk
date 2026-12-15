#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""비대칭 1차 사냥 삽입 — 「비대칭 10x+ 기준 반영 및 1차 사냥」(2026-12-15)

원문: research/investment-desk/reports/2026-12-15-asymmetric-hunt-1.md
대상: data/companies.json 의 blocks 맨 앞에 15개 접이 묶음(①~⑮)으로 삽입.
      기존 745블록(제16호 원전 단조 슬롯 · 크립토 10배/3종 딥다이브 · 크립토 50배 특집 ·
      이전 아카이브)은 순서·내용 그대로 뒤에 유지한다.
규칙: 원문의 숫자·티커·판정·무효화선은 문자열 그대로 옮긴다(재작성 금지).
      접힌 머리의 한 줄 리드는 쉬운 문장으로 새로 쓴다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "research" / "investment-desk-web" / "data"
SRC = ROOT / "research" / "investment-desk" / "reports" / "2026-12-15-asymmetric-hunt-1.md"
MARKER = "비대칭 10x+ 기준"

# 묶음 정의 — (머리글, 원문 절 키들, 한 줄 리드·쉬운 말)
FOLDS: list[tuple[str, list[str], str]] = [
    (
        "① 결론 — 코인 2 · 주식 1, 기준은 낮추지 않았다",
        ["0", "6"],
        "**한 줄로.** 코인은 NEAR(7/7)와 AAVE(6/7)가 남았고, 주식 3,312종을 훑어서는 "
        "AIP(Arteris) 하나만 6/7을 넘었다. 2~3개를 채우려고 기준을 낮추지는 않았다. "
        "이 묶음 맨 아래에 네 칸 요약 카드가 있다.",
    ),
    (
        "② 기준 — 7요소, 6개 이상이어야 후보",
        ["1"],
        "**읽는 법.** '싸다'가 아니라 '10배가 물리적으로 서는가'로 거른다. "
        "7개 중 6개를 넘어야 후보, 5개는 관찰, 4개 이하는 기각이다. "
        "3번(의심의 이유)과 7번(손 떼는 선)은 하나라도 없으면 탈락이다.",
    ),
    (
        "③ 코인 — 5종의 10배 산수와 판정표",
        ["2", "2.1", "2.2"],
        "**숫자부터.** 10배 목표가가 자체 사상최고의 몇 배인지로 먼저 걸렀다. "
        "다섯 중 넷이 1.4배 안에 들어왔고, 순위를 가른 것은 가격이 아니라 "
        "팀이 물량을 파는지(4번)와 커뮤니티가 열광인지(5번)였다.",
    ),
    (
        "④ NEAR — 1순위(A−), 10배 $23.5",
        ["2.3"],
        "**한 줄.** 유통이 100%라 팀이 파는 구조가 없고, 거버넌스는 스스로 발행을 줄이는 쪽으로 "
        "투표했다(99.96%). 흠은 숫자가 아니라 공시 공백이다.",
    ),
    (
        "⑤ AAVE — 2순위(B+), 10배 $884.9",
        ["2.4"],
        "**한 줄.** 수익 구조는 다섯 중 가장 단단한데(30일 수수료 $82.28M), "
        "바이백 스위치는 8개월째 꺼져 있고 약속만 남았다.",
    ),
    (
        "⑥ JUP — 차점(B+), 1월 31일에 물량이 온다",
        ["2.5"],
        "**한 줄.** 팀 정렬은 다섯 중 가장 명시적인데, 2027-01-31~02-03에 유통의 7%"
        "(234.9M JUP)가 풀린다. 그 물량을 소화하는 걸 보고 올린다.",
    ),
    (
        "⑦ LINK — 관측(4/7), 팀이 파는 구조",
        ["2.6"],
        "**한 줄.** 기술은 이기는데 토큰이 진다 — 팀이 1년에 약 70M개를 풀고, "
        "리저브는 분기 1.29M개를 산다. 흡수율이 6~14%다.",
    ),
    (
        "⑧ PONS — 관측·기각(4/7), 스팸판이 된 5% 슬롯",
        ["2.7"],
        "**한 줄.** 팀이 익명이고, X는 런치패드 스팸과 워시 의혹으로 덮였다. "
        "10배 목표가는 3개월 전에 실제로 거래된 가격이다.",
    ),
    (
        "⑨ 커뮤니티 — 온도계의 표본 6~15건과 한계",
        ["2.8"],
        "**방법과 한계 먼저.** '논쟁·무관심·열광'은 그날의 스냅샷이다. "
        "표본이 6~15건이라 추세를 보는 데는 쓰지만 통계는 아니다.",
    ),
    (
        "⑩ 주식 — 3,312종을 훑은 방법",
        ["3", "3.1"],
        "**어떻게 좁혔나.** 시총 0.2~3.0B 달러 구간에서 성장·마진·낙폭·현금으로 51종, "
        "고마진 기준 104종을 교차해 8종을 1차 공시로 심사했다. 남은 것은 1종이다.",
    ),
    (
        "⑪ AIP — 후보(6/7), Arteris · 10x 조건부",
        ["3.2"],
        "**무슨 회사냐면.** AI 칩과 칩렛 안에서 데이터가 다니는 길(NoC 상호연결 IP)을 판다 — "
        "칩 회사가 설계를 시작하기 전에 사고, 팔리면 로열티가 따라온다. 판정은 6/7 통과 · B(조건부 10x).",
    ),
    (
        "⑫ ERII — 관측(5/7), 5배 레인",
        ["3.3"],
        "**한 줄.** 바닷물을 민물로 바꾸는 장치(PX) 세계 1위인데, 이란 전쟁으로 중동 공사가 멈춰 "
        "매출이 -65%다. 10배가 아니라 5배 자리다.",
    ),
    (
        "⑬ 아이쓰리시스템 — 관측(5/7), 3~5배 레인",
        ["3.4"],
        "**한 줄.** 국내 유일의 군수용 적외선 영상센서 양산사다. 10배는 세계 시장의 8~10%를 "
        "먹어야 서서 비현실적이고, 최대주주 지분은 이번 턴에 확인하지 못했다.",
    ),
    (
        "⑭ 배제 — 기각 6종과 공석 확인",
        ["3.5", "3.6"],
        "**왜 뺐나.** 여섯 종을 숫자로 적었다(마진·시총 배수·현금). 그리고 Dragos처럼 "
        "'상장 갑'이 사라진 자리는 여전히 비어 있다.",
    ),
    (
        "⑮ 미확인 — 한계와 출처",
        ["4", "5"],
        "**모르는 것과 근거.** 확인하지 못한 칸을 먼저 적고, 1차 공시·거래소·거버넌스 원문을 붙인다.",
    ),
]

INTRO = (
    "**2026-12-15 22:10 KST 발행 · 비대칭 10x+ 기준 첫 적용.** 사용자와 합의한 「비대칭 10x+ 7요소」를 "
    "기준 문서(STRATEGY.md v4.1 §0.0-b)에 넣고, 그 기준으로 코인과 주식을 다시 걸렀다. "
    "가격은 코인 2026-12-15 21:45~22:00 KST(USD CoinGecko·수수료 DefiLlama / 원화 Upbit 21:55), "
    "미국 주식 12-14 종가(TradingView, 12-15 프리마켓 변동 병기), 한국 2026-12-15 종가다. "
    "1차 자료는 SEC EDGAR(XBRL companyfacts·10-Q·DEF 14A·Form 4), DART 분기보고서(2026-11-13), "
    "각사 8-K·실적 발표·콜, DefiLlama 프로토콜 수수료, House of Stake 거버넌스 원문, Near.org 블로그, "
    "Tokenomist/DefiLlama 언락표, X 검색이다. "
    "**집행 0건** — 매수·매도·주문 없음."
)

# 첫 절이 아닌 절의 소제목(굵은 문단으로 들어간다)
SUB_TITLES = {
    "2.1": "2.1 현재가와 10배 산수 (2026-12-15 21:45~22:00 KST)",
    "2.2": "2.2 7요소 판정표",
    "3.1": "3.1 어떻게 훑었나",
    "3.6": "3.6 공석 확인 — 남겨 둔 '갑의 자리'는 여전히 비었다",
    "5": "5. 출처",
    "6": "6. 한 장 요약 — 네 칸 카드",
}

POST_FIX = [
    # 공개 페이지 lint: 'N억원' 표기는 'N억'으로(단위 유지, 표기만 축약)
    (re.compile(r"(\d)\s*억\s*원"), r"\1억"),
    # 요약표 머리 빈 칸에 이름을 준다
    ("| | 코인 1 | 코인 2 | 코인 3(차점) | 주식 후보 |", "| 항목 | 코인 1 | 코인 2 | 코인 3(차점) | 주식 후보 |"),
]


def inline(s: str) -> str:
    s = s.strip()
    # 이탤릭(*...*)은 렌더러가 지원하지 않으므로 평문으로 (굵게 **...** 는 보존)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", s)
    s = s.replace("\\*", "•")
    s = re.sub(r"(?<=[0-9A-Za-z])\*(?=\()", "", s)
    return s.strip()


def wrap_bold(text: str) -> str:
    return "**" + text.replace("**", "").strip() + "**"


def split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def align_of(sep_cells: list[str]) -> list[str]:
    out = []
    for c in sep_cells:
        c = c.strip()
        out.append("r" if c.endswith(":") and not c.startswith(":") else "")
    return out


def segment(md: str) -> dict[str, list[str]]:
    """원문을 ## N. / ### N.M 머리로 잘라 절 단위로 나눈다(머리 줄은 버린다)."""
    segs: dict[str, list[str]] = {}
    cur: str | None = None
    for raw in md.splitlines():
        s = raw.strip()
        m2 = re.match(r"^##\s+(\d+)\.\s*\S", s)
        m3 = re.match(r"^###\s+(\d+(?:\.\d+)?)\.?\s+\S", s)
        if m2:
            cur = m2.group(1)
            segs[cur] = []
            continue
        if m3:
            cur = m3.group(1)
            segs[cur] = []
            continue
        if cur is None:
            continue
        segs[cur].append(raw)
    return segs


def convert(lines: list[str]) -> list[dict]:
    blocks: list[dict] = []
    pending: list[dict] = []

    def flush_list() -> None:
        nonlocal pending
        if pending:
            blocks.append({"t": "list", "items": pending})
            pending = []

    i = 0
    while i < len(lines):
        s = lines[i].strip()

        if not s or (set(s) <= {"-", "*"} and len(s) >= 3):
            flush_list()
            i += 1
            continue

        if s.startswith("> "):
            flush_list()
            blocks.append({"t": "note", "v": inline(s[2:])})
            i += 1
            continue

        # 표
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1].strip()):
            flush_list()
            cols = [inline(c) for c in split_row(s)]
            align = align_of(split_row(lines[i + 1]))
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                cells = split_row(lines[j])
                if len(cells) < len(cols):
                    cells += [""] * (len(cols) - len(cells))
                elif len(cells) > len(cols):
                    cells = cells[: len(cols) - 1] + [" | ".join(cells[len(cols) - 1:])]
                rows.append([inline(c) for c in cells])
                j += 1
            tbl: dict = {"t": "table", "cols": cols, "rows": rows}
            if any(align):
                tbl["align"] = align
            blocks.append(tbl)
            i = j
            continue

        m = re.match(r"^#{2,4}\s+(.+)$", s)
        if m:
            flush_list()
            blocks.append({"t": "p", "v": wrap_bold(inline(m.group(1)))})
            i += 1
            continue

        m = re.match(r"^[-*]\s+(.+)$", s)
        if m:
            body = inline(m.group(1))
            bm = re.match(r"^\*\*(.+?)\*\*\s*[:：]?\s*(.*)$", body)
            rest = bm.group(2) if bm else ""
            particle = bool(re.match(r"^(은|는|이|가|을|를|에|의|도|과|와|로|으로|라는)", rest))
            if bm and len(bm.group(1)) <= 34 and rest and not particle:
                k = bm.group(1).replace("**", "").rstrip(":： ").strip()
                v = re.sub(r"^[—\-–]\s*", "", rest).strip()
                if not v or v.startswith((",", "·")):
                    flush_list()
                    blocks.append({"t": "p", "v": "• " + body})
                else:
                    pending.append({"k": wrap_bold(k) if k else "", "v": v})
            else:
                flush_list()
                blocks.append({"t": "p", "v": "• " + body})
            i += 1
            continue

        m = re.match(r"^(\d+)\.\s+(.+)$", s)
        if m:
            flush_list()
            blocks.append({"t": "p", "v": f"**{m.group(1)}.** {inline(m.group(2))}"})
            i += 1
            continue

        flush_list()
        blocks.append({"t": "p", "v": inline(s)})
        i += 1

    flush_list()
    return blocks


def clean_items(blocks: list[dict]) -> list[dict]:
    for b in blocks:
        if b.get("t") != "list":
            continue
        for it in b.get("items") or []:
            v = re.sub(r"^\s*\.\s*", "", str(it.get("v") or ""))
            it["v"] = v.strip() or "—"
    return blocks


def main() -> int:
    data_path = WEB / "companies.json"
    c = json.loads(data_path.read_text(encoding="utf-8"))
    old = c["blocks"]

    if any(MARKER in str(b.get("v", "")) for b in old):
        print(f"✗ 이미 '{MARKER}' 묶음이 들어 있다 — 중복 삽입 방지로 중단", file=sys.stderr)
        return 2

    md = SRC.read_text(encoding="utf-8")
    for rx, rep in POST_FIX:
        md = rx.sub(rep, md) if hasattr(rx, "sub") else md.replace(rx, rep)

    segs = segment(md)
    used: list[str] = [k for _, keys, _ in FOLDS for k in keys]
    missing = [k for k in used if k not in segs]
    if missing:
        print(f"✗ 원문에서 찾지 못한 절: {missing}", file=sys.stderr)
        return 3
    leftover = [k for k in segs if k not in used]
    if leftover:
        print(f"✗ 묶음에 배정되지 않은 절: {leftover}", file=sys.stderr)
        return 3

    new: list[dict] = []
    heads: list[str] = []
    for idx, (head, keys, lead) in enumerate(FOLDS):
        new.append({"t": "h", "v": head})
        heads.append(head)
        new.append({"t": "p", "v": lead})
        if idx == 0:
            new.append({"t": "note", "v": INTRO})
        for pos, key in enumerate(keys):
            if pos > 0:
                new.append({"t": "p", "v": wrap_bold(SUB_TITLES.get(key, key))})
            part = clean_items(convert(segs[key]))
            # 리드와 같은 문장이 본문 첫머리에 또 오면 한 번만 남긴다
            if pos == 0 and part and part[0].get("t") == "p" and part[0]["v"].startswith("**한 줄**"):
                part = part[1:]
            new.extend(part)

    # 구조 검증 — 머리 15개·첫 블록이 머리글·빈 본문 없음
    if len(heads) != len(FOLDS) or new[0]["t"] != "h":
        print("✗ 묶음 조립 실패", file=sys.stderr)
        return 4
    for b in new:
        if b["t"] in ("p", "h", "note") and not b.get("v"):
            print(f"✗ 빈 블록: {b}", file=sys.stderr)
            return 4

    c["blocks"] = new + old
    data_path.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    kinds: dict[str, int] = {}
    for b in new:
        kinds[b["t"]] = kinds.get(b["t"], 0) + 1
    print("새 묶음 블록:", len(new), kinds)
    print("전체 블록:", len(c["blocks"]), f"(기존 {len(old)} 유지)")
    for h in heads:
        print("  ▸", h)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
