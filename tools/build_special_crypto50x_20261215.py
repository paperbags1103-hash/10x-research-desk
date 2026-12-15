#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""특집 스크리닝 삽입 — 「크립토 50배 후보 스크리닝 (2026-12-15)」

원문: research/investment-desk/reports/2026-12-15-crypto-50x-screening.md
대상: data/companies.json 의 blocks 맨 앞에 4개 묶음(①~④)으로 삽입.
      기존 제15호 본문·아카이브 블록은 순서·내용 그대로 뒤에 유지한다(덮어쓰지 않음).
숫자·티커·판정은 원문 문자열을 그대로 옮긴다(재작성 금지).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "research" / "investment-desk-web" / "data"
SRC = ROOT / "research" / "investment-desk" / "reports" / "2026-12-15-crypto-50x-screening.md"
MARKER = "크립토 50배 특집"

FOLDS = {
    "0": "① 결론 — FDV $6B 이하에서 50배는 오늘 0개다 (크립토 50배 특집 · 2026-12-15)",
    "4": "② 24종 스크리닝 — 필터 넷을 통과한 것만 표에 남겼다",
    "5": "③ 최종 6종 — NEAR · TAO · ONDO · AAVE · SKY · SYRUP",
    "6": "④ 탈락·무효화·미확인 — 이 판단을 지우는 조건",
}

INTRO = (
    "**2026-12-15 20:35 KST 발행 · 특집 스크리닝.** 사용자 요청은 \"2019년의 이더리움처럼 "
    "향후 50배 이상 상승할 코인을 찾는다면?\"이었고, 시총 기준은 \"좀 넉넉하게\"였다. "
    "기준 시각은 2026-12-15 20:20~20:35 KST(UTC 11:20~11:35)이고, 크립토는 시간당 수 % 움직이므로 "
    "아래 숫자는 모두 그 시점 값이다. 1차 데이터는 CoinGecko·CoinPaprika·DefiLlama API와 "
    "각 프로젝트 공식 문서·분기보고·거버넌스 포럼이다. **집행 0건** — 매수·매도·주문 없음, "
    "장부(convictions·portfolio·ledger) 수정 없음."
)


def inline(s: str) -> str:
    s = s.strip()
    # 이탤릭(*...*)은 렌더러가 지원하지 않으므로 평문으로 (굵게 **...** 는 보존)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", s)
    s = s.replace("\\*", "•")
    s = s.replace("공급 과hang", "공급 과잉")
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


def convert(md: str) -> list[dict]:
    lines = md.splitlines()
    blocks: list[dict] = []
    pending: list[dict] = []
    cur_fold = None

    def flush_list() -> None:
        nonlocal pending
        if pending:
            blocks.append({"t": "list", "items": pending})
            pending = []

    i = 0
    started = False
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        s = line.strip()

        if not s or set(s) <= {"-", "*"} and len(s) >= 3:
            flush_list()
            i += 1
            continue

        # 원문 헤더 블록(제목·작성 메타)은 건너뛴다 — 도입은 INTRO 로 대체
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
            if no in FOLDS:
                blocks.append({"t": "h", "v": FOLDS[no]})
                if no == "0":
                    blocks.append({"t": "note", "v": INTRO})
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
                k = bm.group(1).replace("**", "").rstrip(":： " ).strip()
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


def main() -> int:
    data_path = WEB / "companies.json"
    c = json.loads(data_path.read_text(encoding="utf-8"))
    old = c["blocks"]

    if any(MARKER in str(b.get("v", "")) for b in old):
        print("✗ 이미 특집이 들어 있다 — 중복 삽입 방지로 중단", file=sys.stderr)
        return 2

    special = convert(SRC.read_text(encoding="utf-8"))
    heads = [b["v"] for b in special if b["t"] == "h"]
    if len(heads) != len(FOLDS):
        print(f"✗ 묶음 머리 {len(heads)}개 — 기대 {len(FOLDS)}", file=sys.stderr)
        return 3
    if not special or special[0]["t"] != "h":
        print("✗ 첫 블록이 묶음 머리가 아니다", file=sys.stderr)
        return 3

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
