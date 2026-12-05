#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""리포트 마크다운을 웹 데이터(쉬운 판)에서 렌더 — 웹과 리포트가 같은 문장을 갖게 한다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "research/investment-desk-web/data"
REP = ROOT / "research/investment-desk/reports"


def md_table(b):
    cols = b["cols"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in b["rows"]:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def render_blocks(blocks, hlevel="##"):
    out = []
    for b in blocks:
        t = b["t"]
        if t == "h":
            out.append(f"{hlevel} {b['v']}")
        elif t == "p":
            out.append(b["v"])
        elif t == "pull":
            out.append("> " + b["v"])
        elif t == "note":
            out.append("> " + b["v"])
        elif t == "table":
            out.append(md_table(b))
        elif t == "list":
            out.append("\n".join(f"- **{i['k']}** — {i['v']}" for i in b["items"]))
        elif t == "entries":
            for it in b["items"]:
                out.append(f"### {it.get('n')}. {it.get('name')}")
                out.append(f"`{it.get('evidence')}`")
                out.extend(it.get("body", []))
                if it.get("consequence"):
                    out.append(f"**진입·무효화** — {it['consequence']}")
    return "\n\n".join(out)


def three_lines(paras):
    return "\n\n".join(f"{i+1}. {p}" for i, p in enumerate(paras))


# ── 매크로 ────────────────────────────────────────────────────────────────
m = json.loads((WEB / "macro.json").read_text(encoding="utf-8"))
head_m = f"""# 🧭 매크로 종합 — {m['title']}

## 다섯 시장을 한 장으로 정리 (2026-12-05)

> **1차 소스** 세계 변화 제1~6호(`research/frontier-tech-lab/reports/`) · `data/world.json` §00~§14 · GENIUS Act(2027-01-18 시행) · OCC 최종규칙(Doc. 2026-21706) · 연준 **91 FR 79471**(2026-12-04) · 재무부 Section 3 NPRM(12 CFR 1523) · BIS IFR **91 FR 74970**(2026-11-19) · EO 14372(91 FR 1377) · 상원 NDAA S.4784 §815 · EO 14412 · OMB M-26-15 · NISTIR 8547 · FRED 8계열(2026-12-05 12:23 실행) · CoreWeave Q3 2026 공시 · Circle Q3 2026 8-K Ex.99.1 · McKinsey(2026-09-18) · TrendForce(2026-11-18) · CSIS(2026-11-10·11-18) · BPI(2026-11-06) · SF Fed(2026-09-28) · Brookings(2026-08-19)
> **기준선** 2026-12-05 21:40 KST · 시세는 2026-12-04 미장 종가(한국 12-04 종가)
> **성격** 종목 추천이 아니다. 다섯 시장이 하나의 자본 배분 순서로 어떻게 연결되는지 적고, 그 반증 조건을 남긴다.
> **모(母)문서** `#world` 전편(§00~§14) · `#companies` 종목 선별

---

## 0. 3줄

{three_lines(m['paras'])}

---

## 0-A. 이 글의 위치 — 왜 지금 종합인가

`#world`는 에세이 11편과 섹션 15개(§00~§14)로 쌓였다. 각 편은 한 사건을 다뤘다. 이 글의 주장은 하나다. **그 여섯 편이 같은 사건의 여섯 얼굴**이고, 정부가 네 개의 청구서를 자기 쪽으로 옮기고 있어서 2027년의 가격은 "무엇이 좋은가"가 아니라 **"누가 먼저 낼 수 있는가"**로 정해진다는 것. 이 글은 그 순서를 그린다.

---
"""
body_m = render_blocks(m["blocks"])
foot_m = f"""
---

## 출처

- 정책·법령: GENIUS Act · 연준 규정 J(91 FR 79471) · BIS 잠정최종규칙(91 FR 74970) · EO 14372 · EO 14412 · OMB M-26-15 · NISTIR 8547 · 상원 NDAA S.4784 §815 · BAAJA(2026-12-04 서명)
- 시장: FRED 8계열(2026-12-05 12:23) · PJM 용량경매 · CoreWeave Q3 공시 · Circle Q3 8-K Ex.99.1 · DefiLlama
- 전편: `research/frontier-tech-lab/reports/` 2026-11-30 ~ 2026-12-05 · `data/world.json` §00~§14
- 웹: https://paperbags1103-hash.github.io/10x-research-desk/#macro

> {m['note']}
"""
(REP / "2026-12-05-macro-synthesis.md").write_text(head_m + "\n" + body_m + "\n" + foot_m, encoding="utf-8")

# ── 기업 ──────────────────────────────────────────────────────────────────
c = json.loads((WEB / "companies.json").read_text(encoding="utf-8"))
head_c = f"""# 🏢 기업 종합 — {c['title']}

## 다섯 시장 × 종목 선별 (2026-12-05)

> **1차 소스** `research/investment-desk/reports/` 12-01~12-05 1차 공시 해부 14편 · PLAYBOOK v5.0(§0-C 역순 4단계·§0-D 멀티플 상한·§0-E 시총 범위·§0-F 가치함정·§0-G 두 레인) · 각사 10-Q/10-K/8-K · DefiLlama·Blockworks · IR·DART
> **기준선** 2026-12-05 21:45 KST. 미국 종목은 모두 **2026-12-04 종가**(TradingView 스캐너 2026-12-05 20:42 조회), 한국은 12-04 종가다.
> **성격** 종목 추천이 아니다. 판정과 무효화선을 남긴다. 집행 0건. 시드·계좌·개인정보 없음.
> **모(母)문서** `#macro` 종합 「{m['title']}」 · `2026-12-05-macro-synthesis.md` · 개별 심층: `2026-12-05-company-analysis-crcl.md` · `2026-12-05-protocol-analysis-hype-zec.md` · `2026-12-05-naut-deep-dive.md`

---

## 0. 3줄

{three_lines(c['paras'])}

---
"""
body_c = render_blocks(c["blocks"])
foot_c = f"""
---

## 출처

- 공시: 각사 10-Q/10-K/8-K · Circle Q3 8-K Ex.99.1 · HYPE·ZEC 온체인(DefiLlama) · Blockworks(2026-12-05 11:27 UTC) · DART·네이버 금융
- 방법론: `research/investment-desk/PLAYBOOK.md` v5.0 · `docs/methodology-v5-and-scan-ledger.md`
- 시세: 2026-12-04 미장 종가 · HYPE $57.03·ZEC $811.87(12-05 20:30)
- 웹: https://paperbags1103-hash.github.io/10x-research-desk/#companies

> {c['note']}
"""
(REP / "2026-12-05-company-synthesis.md").write_text(head_c + "\n" + body_c + "\n" + foot_c, encoding="utf-8")
print("reports rendered")
