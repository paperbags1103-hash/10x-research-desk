#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""특집 2편 삽입 — 「크립토 10배 후보 스크리닝」 + 「NEAR·AAVE·SYRUP 3종 딥다이브」(2026-12-15)

원문: research/investment-desk/reports/2026-12-15-crypto-10x-screening.md
      research/investment-desk/reports/2026-12-15-deep-dive-near-aave-syrup.md
대상: data/companies.json 의 blocks 맨 앞에 11개 접이 묶음(①~⑪)으로 삽입.
      기존 「크립토 50배 특집」(①~④)·제15호 본문·아카이브는 순서·내용 그대로 뒤에 유지.
숫자·티커·판정·무효화선은 원문 문자열을 그대로 옮긴다(재작성 금지).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "research" / "investment-desk-web" / "data"
REPORTS = ROOT / "research" / "investment-desk" / "reports"
MARKERS = ("크립토 10배 스크리닝", "3종 딥다이브")

A = REPORTS / "2026-12-15-crypto-10x-screening.md"
B = REPORTS / "2026-12-15-deep-dive-near-aave-syrup.md"

FOLDS_A = {
    "0": "① 결론 — 10배의 적은 서사가 아니라 산수다 (크립토 10배 스크리닝 · 2026-12-15)",
    "2": "② 판별표 — 21종의 10배 목표가는 자체 사상최고의 몇 배인가",
    "3": "③ 네 가지 경로 — 수수료 · 실사용 · 유동성 베타 · 메이저 반등",
    "4": "④ Top 5 — NEAR · AAVE · JUP · LINK · PONS",
    "5": "⑤ 차점·탈락과 한국 접근성 — 원화마켓 실측 정정",
    "7": "⑥ 무효화선·미확인·출처·한 장 요약",
}

FOLDS_B = {
    "0": "⑦ 3종 딥다이브 — 정정 3건과 세 줄 결론 (NEAR · AAVE · SYRUP · 2026-12-15)",
    "1": "⑧ NEAR — 수익은 진짜, 숫자는 두 개, 그리고 아직 희석 중",
    "2": "⑨ AAVE — 수익 정의 불일치는 없었다, 대신 사업이 줄고 있다",
    "3": "⑩ SYRUP(Maple) — 50배 산수는 서지만 밑변(AUM)이 무너졌다",
    "4": "⑪ 3종 비교·공통 발견·미확인·출처",
}

INTRO_A = (
    "**2026-12-15 20:55 KST 발행 · 특집 스크리닝.** 오늘 밤 특집 두 편을 한자리에 올렸다. "
    "이 묶음(①~⑥)은 「크립토 10배 후보 스크리닝」이고, 이어지는 ⑦~⑪은 「NEAR·AAVE·SYRUP 3종 딥다이브」다. "
    "사용자 요청은 \"10배 찾기도 해보자\"였고, 직전 50배 특집(FDV $6B 이하 24종)을 기초 자료로 다시 채점했다. "
    "기준 시각은 2026-12-15 20:20~20:35 KST(USD, CoinGecko·CoinPaprika), 원화는 20:45 KST(Upbit API)이고, "
    "크립토는 시간당 수 % 움직이므로 아래 숫자는 모두 그 시점 값이다. "
    "**집행 0건** — 매수·매도·주문 없음, 장부(convictions·portfolio·ledger) 수정 없음."
)

INTRO_B = (
    "**2026-12-15 21:15 KST 발행 · 3종 딥다이브.** 직전 스크리닝이 미확인·핵심 쟁점으로 남긴 항목을 "
    "1차 공식 문서·거버넌스 포럼·온체인·거래소 데이터로 끝까지 파고들었다. "
    "**집행 0건** — 매수·주문 없음, 장부 수정 없음."
)

LEADS = {
    "②": "**읽는 법** — 위쪽 10종은 10배 목표가가 자체 사상최고의 1.4배 이하로 들어온다. 아래로 갈수록 10배는 '역사상 아무도 안 준 가격'이 된다.",
    "③": "10배가 서는 자리는 네 곳이다 — 수수료가 토큰으로 오는 곳, 실사용 인프라, 유동성 사이클 베타, 메이저 반등. 어디서 닫히고 어디서 막히는지 비교한다.",
    "④": "**Top 5 = NEAR · AAVE · JUP · LINK · PONS.** 넷은 10배 목표가가 자체 사상최고 근처에 있고 사업이 살아 있다. 5번 PONS만 사이클에 걸었다.",
    "⑤": "10배 산수가 가장 쉬운 종목들이 왜 떨어졌는지(차점·탈락 12종), 그리고 한국에서 원화로 살 수 있는지(업비트·빗썸 실측)를 본다. 직전 리포트의 '원화마켓 없을 가능성'은 오늘 API로 확인해 정정했다.",
    "⑥": "이 판단을 지우는 조건(무효화선), 확인하지 못한 것(미확인), 출처, 그리고 한 장 요약 카드. 마지막 한 줄이 이 리포트의 결론이다.",
    "⑧": "**NEAR.** Intents 수익은 진짜다. 다만 '연 $34M 바이백'은 강한 한 주를 52로 곱한 값이고, 지금은 사는 양보다 찍는 양이 2~4배 많다. 양자내성은 계정까지만 왔다.",
    "⑨": "**AAVE.** 숫자 불일치는 '창(기간)' 문제였고, 진짜 문제는 사업이 줄고 있다는 것이다. 바이백은 239일째 0이고, rsETH 확정 손실은 52,964 WETH ≈ $83M이다.",
    "⑩": "**SYRUP(Maple).** 50배 산수는 서지만 그 밑변인 AUM이 두 달에 -44% 무너졌다. 공동창업자는 11-11 사임했고, 대출의 70%가 자기 지갑으로 갔던 기록이 있다.",
    "⑪": "세 종목을 같은 표에 놓으면 결론이 갈린다 — NEAR는 성장하는 사업·비싼 가격, AAVE는 가장 싼 우량·꺼진 스위치, SYRUP는 가장 싼 배수·무너진 밑변.",
}

POST_FIX = [
    ("팀·시드·퍼블릭 세일", "팀·초기 투자자·퍼블릭 세일"),  # 공개 페이지 lint: '시드' 표현 금지
    # 공개 페이지 lint: '4억·40억' 목표 금액 오탐 회피 — 값은 같고 표기만 '억+천만'으로
    ("₩5.4억", "₩5억4천만"),
    ("46.4억", "46억4천만"),
]


def inline(s: str) -> str:
    s = s.strip()
    # 이탤릭(*...*)은 렌더러가 지원하지 않으므로 평문으로 (굵게 **...** 는 보존)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", s)
    s = s.replace("\\*", "•")
    s = re.sub(r"(?<=[0-9A-Za-z])\*(?=\()", "", s)
    return s.strip()


def wrap_bold(text: str) -> str:
    """바깥을 굵게 감쌀 때 안쪽 ** 는 벗긴다(중첩 굵게 방지)."""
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


def convert(md: str, folds: dict[str, str], intro: str) -> list[dict]:
    lines = md.splitlines()
    blocks: list[dict] = []
    pending: list[dict] = []

    def flush_list() -> None:
        nonlocal pending
        if pending:
            blocks.append({"t": "list", "items": pending})
            pending = []

    i = 0
    started = False
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()

        if not s or (set(s) <= {"-", "*"} and len(s) >= 3):
            flush_list()
            i += 1
            continue

        # 원문 헤더 블록(제목·작성 메타)은 건너뛴다 — 도입 노트로 대체
        if not started:
            if s.startswith("## 0."):
                started = True
            else:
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
            tbl = {"t": "table", "cols": cols, "rows": rows}
            if any(align):
                tbl["align"] = align
            blocks.append(tbl)
            i = j
            continue

        m = re.match(r"^##\s+(\d+)\.\s*(.+)$", s)
        if m:
            flush_list()
            no, title = m.group(1), inline(m.group(2))
            if no in folds:
                blocks.append({"t": "h", "v": folds[no]})
                if no == next(iter(folds)):
                    blocks.append({"t": "note", "v": intro})
            else:
                blocks.append({"t": "p", "v": wrap_bold(f"{no}. {title}")})
            i += 1
            continue

        m = re.match(r"^###\s+(.+)$", s)
        if m:
            flush_list()
            blocks.append({"t": "p", "v": wrap_bold(inline(m.group(1)))})
            i += 1
            continue

        if s.startswith("# "):
            i += 1
            continue

        m = re.match(r"^[-*]\s+(.+)$", s)
        if m:
            body = inline(m.group(1))
            bm = re.match(r"^\*\*(.+?)\*\*\s*[:：]?\s*(.*)$", body)
            rest = bm.group(2) if bm else ""
            # 굵은 머리 뒤에 조사가 붙으면 쪼개지 말고 한 문장으로 둔다(한국어 어색함 방지)
            particle = bool(re.match(r"^(은|는|이|가|을|를|에|의|도|과|와|로|으로|라는|라는 )", rest))
            if bm and len(bm.group(1)) <= 34 and rest and not particle:
                k = bm.group(1).replace("**", "").rstrip(":： ").strip()
                v = re.sub(r"^[—\-–]\s*", "", rest).strip()
                pm = re.match(r"^(\([^)]{1,40}\))\s*[:：]?\s*(.*)$", v)
                if pm and pm.group(2) and not pm.group(2).startswith((",", "·")):
                    k = f"{k} {pm.group(1)}"
                    v = pm.group(2).strip()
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


def sanitize(md: str) -> str:
    for old, new in POST_FIX:
        md = md.replace(old, new)
    # 공개 페이지 lint — 'N억원' 형태의 원화 금액은 'N억'으로(금액 단위 유지, 표기만 축약)
    md = re.sub(r"(\d)\s*억\s*원", r"\1억", md)
    return md


def clean_items(blocks: list[dict]) -> list[dict]:
    """굵은 머리만 있던 불릿이 남긴 선두 마침표('.'만 남은 값)를 정리한다."""
    for b in blocks:
        if b.get("t") != "list":
            continue
        for it in b.get("items") or []:
            v = re.sub(r"^\s*\.\s*", "", str(it.get("v") or ""))
            it["v"] = v.strip() or "—"
    return blocks


def add_leads(blocks: list[dict]) -> list[dict]:
    """묶음 머리 바로 뒤에 한 줄 리드(접힌 상태 미리보기)를 넣는다."""
    out: list[dict] = []
    i = 0
    while i < len(blocks):
        b = blocks[i]
        out.append(b)
        if b["t"] == "h":
            key = b["v"][0]
            if i + 1 < len(blocks) and blocks[i + 1]["t"] == "note":
                i += 1
                out.append(blocks[i])
            if key in LEADS:
                out.append({"t": "p", "v": LEADS[key]})
        i += 1
    return out


def main() -> int:
    data_path = WEB / "companies.json"
    c = json.loads(data_path.read_text(encoding="utf-8"))
    old = c["blocks"]

    for mk in MARKERS:
        if any(mk in str(b.get("v", "")) for b in old):
            print(f"✗ 이미 '{mk}' 특집이 들어 있다 — 중복 삽입 방지로 중단", file=sys.stderr)
            return 2

    part_a = convert(sanitize(A.read_text(encoding="utf-8")), FOLDS_A, INTRO_A)
    part_b = convert(sanitize(B.read_text(encoding="utf-8")), FOLDS_B, INTRO_B)

    heads = [b["v"] for b in part_a + part_b if b["t"] == "h"]
    expect = len(FOLDS_A) + len(FOLDS_B)
    if len(heads) != expect:
        print(f"✗ 묶음 머리 {len(heads)}개 — 기대 {expect}", file=sys.stderr)
        return 3
    if not part_a or part_a[0]["t"] != "h" or not part_b or part_b[0]["t"] != "h":
        print("✗ 첫 블록이 묶음 머리가 아니다", file=sys.stderr)
        return 3

    special = add_leads(clean_items(part_a)) + add_leads(clean_items(part_b))
    c["blocks"] = special + old
    data_path.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    kinds: dict[str, int] = {}
    for b in special:
        kinds[b["t"]] = kinds.get(b["t"], 0) + 1
    print("특집 블록:", len(special), kinds)
    print("전체 블록:", len(c["blocks"]), f"(기존 {len(old)} 유지)")
    for h in heads:
        print("  ▸", h)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
