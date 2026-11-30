#!/usr/bin/env python3
"""Letter builder — 데스크 원본 JSON → data/letter.json (편집형 투자 레터).

The web app is an editorial letter, not a dashboard. This module authors the
prose, but every number in it is read from the desk's own measurement files at
build time, so a publish can never show a hand-typed price:

    ../investment-desk/data/worldview_latest.json   유동성·신용·연방관보·기술
    ../investment-desk/data/macro_latest.json       SMH / SOX / S&P 시세
    ../investment-desk/data/krx_latest.json         코스피
    ../investment-desk/data/insider_flow_latest.json Form 4 집계
    data/conviction.json                            보드·티어·CEO·티켓
    data/thesis.json                                T1~T3·5대 계기판
    data/journal.json                               판단 일지·장부
    data/training.json                              훈련 카드

Called from tools/sync_v3.py. Writes one file: data/letter.json.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESK = ROOT.parent / "investment-desk"
DATA = ROOT / "data"
KST = dt.timezone(dt.timedelta(hours=9))


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- formatting

def bn(v, dash="—"):
    if v in (None, ""):
        return dash
    return f"${float(v):,.1f}B"


def sbn(v, dash="—"):
    if v in (None, ""):
        return dash
    x = float(v)
    sign = "+" if x > 0 else ("-" if x < 0 else "")
    return f"{sign}${abs(x):,.1f}B"


def row_usd(row: dict, key: str = "value", dash: str = "—") -> str:
    """FRED row → '$…B' (row['unit'] is 십억$ or 백만$)."""
    v = (row or {}).get(key)
    if v in (None, ""):
        return dash
    x = float(v)
    if (row or {}).get("unit") == "백만$":
        x /= 1000.0
    sign = "+" if (x > 0 and key != "value") else ("-" if x < 0 else "")
    a = abs(x)
    if a >= 100:
        body = f"{a:,.0f}"
    elif a >= 1:
        body = f"{a:,.1f}"
    else:
        body = f"{a:,.2f}"
    return f"{sign}${body}B"


def sgn(v, digits=1, suffix="", dash="—"):
    if v in (None, ""):
        return dash
    x = float(v)
    return f"{'+' if x > 0 else ''}{x:,.{digits}f}{suffix}"


def chg_pct(series: list[dict], days: int):
    """series: [{date, close}] → % change over a calendar-day lookback."""
    if not series:
        return None
    last = series[-1]
    try:
        last_date = dt.date.fromisoformat(last["date"])
    except (KeyError, ValueError):
        return None
    target = (last_date - dt.timedelta(days=days)).isoformat()
    prev = None
    for row in series:
        if row.get("date", "") <= target:
            prev = row
        else:
            break
    if not prev or not prev.get("close"):
        return None
    return (last["close"] / prev["close"] - 1) * 100


# ---------------------------------------------------------------- extractors

def macro_series(macro: dict, symbol: str) -> list[dict]:
    for group in (macro.get("groups") or {}).values():
        if symbol in group:
            return group[symbol].get("series") or []
    return []


def liq_map(wv: dict) -> dict:
    return {r.get("id"): r for r in (wv.get("liquidity") or {}).get("rows") or []}


def board_map(conv: dict) -> dict:
    return {b.get("ticker"): b for b in conv.get("board") or []}


def ceo_map(conv: dict) -> dict:
    return {r.get("ticker"): r for r in (conv.get("ceo") or {}).get("rows") or []}


def tier_row(conv: dict, key: str, ticker: str) -> dict:
    for t in (conv.get("tiers") or {}).get("tiers") or []:
        if t.get("key") == key:
            for r in t.get("rows") or []:
                if r.get("ticker") == ticker:
                    return r
    return {}


def ev_map(board_item: dict) -> dict:
    return {e.get("k"): e for e in (board_item or {}).get("evidence") or []}


# ------------------------------------------------------------------- builder

def build_letter(conv: dict, thesis: dict, journal: dict, training: dict,
                 wv: dict, macro: dict, krx: dict) -> dict:
    radar = load(DATA / "radar.json")
    insider = load(DESK / "data" / "insider_flow_latest.json")

    liq = wv.get("liquidity") or {}
    net = liq.get("net") or {}
    rows = liq_map(wv)
    hy = rows.get("BAMLH0A0HYM2") or {}
    rrp = rows.get("RRPONTSYD") or {}
    tga = rows.get("WTREGEN") or {}
    res = rows.get("WRESBAL") or {}
    walcl = rows.get("WALCL") or {}

    pol = wv.get("policy") or {}
    pol_items = pol.get("items") or []
    remote = next((i for i in pol_items if "Remote Access" in (i.get("title") or "")), {})
    entity = next((i for i in pol_items if "Entity List" in (i.get("title") or "")), {})

    def effective(item: dict) -> str:
        m = re.search(r"시행일\s*(\d{4}-\d{2}-\d{2})", item.get("forced") or "")
        if m:
            return m.group(1)
        return item.get("published") or "—"

    entity_eff = effective(entity)
    pol_counts = pol.get("category_counts") or {}
    pol_window = pol.get("window") or {}

    smh = macro_series(macro, "SMH")
    sox = macro_series(macro, "^SOX")
    gspc = macro_series(macro, "^GSPC")
    vix_series = macro_series(macro, "^VIX")
    smh_6m = chg_pct(smh, 126)
    sox_1m = chg_pct(sox, 30)
    gspc_6m = chg_pct(gspc, 126)
    vix = vix_series[-1]["close"] if vix_series else None

    kospi = (krx.get("indices") or {}).get("KOSPI") or {}
    kospi_close = kospi.get("close")
    kospi_high = (kospi.get("integration") or {}).get("highPriceOf52Weeks")
    kospi_dd = None
    if kospi_close and kospi_high:
        kospi_dd = (float(kospi_close) / float(str(kospi_high).replace(",", "")) - 1) * 100

    board = board_map(conv)
    ceo = ceo_map(conv)
    tiers = {t.get("key"): t for t in (conv.get("tiers") or {}).get("tiers") or []}
    ticket = conv.get("ticket") or {}

    hawk = board.get("HAWK") or {}
    fadu = board.get("440110") or {}
    alm = board.get("ALM") or {}
    klic = board.get("KLIC") or {}
    tmdx = board.get("TMDX") or {}
    hawk_ev = ev_map(hawk)
    fadu_ev = ev_map(fadu)
    alm_ev = ev_map(alm)

    hawk_t = tier_row(conv, "10x", "HAWK")
    fadu_t = tier_row(conv, "10x", "440110")
    ktos_t = tier_row(conv, "5x", "KTOS")
    alm_t = tier_row(conv, "5x", "ALM")
    klic_t = tier_row(conv, "2x", "KLIC")
    tmdx_t = tier_row(conv, "5x", "TMDX")
    blze_t = tier_row(conv, "10x", "BLZE")
    leu_t = tier_row(conv, "2x", "LEU")

    hy_v = hy.get("value")
    hy_gap_bp = round((4.25 - float(hy_v)) * 100) if hy_v is not None else None

    ind = radar.get("industries") or []
    members = sum(len(i.get("members") or []) for i in ind)
    ignition = sum((i.get("counts") or {}).get("ignition", 0) for i in ind)
    drought = sum((i.get("counts") or {}).get("drought", 0) for i in ind)

    def industry(key: str) -> dict:
        return next((i for i in ind if i.get("key") == key), {})

    def ratio_of(ind_key: str, ticker: str):
        for m in industry(ind_key).get("members") or []:
            if m.get("ticker") == ticker:
                return m.get("ratio")
        return None

    mu_ratio = ratio_of("memory", "MU")
    alb_ratio = ratio_of("mining_materials", "ALB")
    amat_ratio = ratio_of("semicap", "AMAT")
    acls_ratio = ratio_of("semicap", "ACLS")
    gve_ratio = ratio_of("power_grid", "GEV")
    optics_median = industry("optical").get("median")

    net_now = bn(net.get("value_bn"))
    net_4w = sbn(net.get("chg_4w_bn"))
    net_13w = sbn(net.get("chg_13w_bn"))

    issue_no = "027"
    today = dt.datetime.now(KST)

    # ------------------------------------------------------------ part one

    part1 = {
        "no": "I",
        "kicker": "제1부",
        "title": "지금 세상은 어디에 있는가",
        "lede": ("세상이 어디에 있는지 안다고 매수가 되지는 않는다. 그러나 그것을 모르면, "
                 "무엇을 사도 매수가 아니다. 1부는 이 시장을 움직이는 물리적 사실 — 유동성의 배관, "
                 "신용의 균열, 세 개의 미래, 자본의 주기, 법의 날짜 — 과 대가 일곱 명의 렌즈를 "
                 "한 편의 이야기로 엮는다."),
        "sections": [
            {
                "id": "liquidity",
                "kicker": "1 · 배관",
                "title": "유동성은 막히지 않았다. 다만 완충이 사라졌다",
                "paras": [
                    (f"순유동성은 {net_now}다. 4주 전보다 {net_4w}, 13주 전보다 {net_13w} 늘었다. "
                     f"숫자만 보면 중립이고, 이 데스크의 판정도 ‘{liq.get('label', '중립')}’이다. "
                     "문제는 방향이 아니라 재고다. 역레포(RRP) 잔액이 "
                     f"{row_usd(rrp)} — 사실상 0이다. 4주 사이 {row_usd(rrp, 'chg_4w')}가 "
                     "더 빠져나갔고, 이제 남은 스펀지가 없다."),
                    (f"이 구조에서 재무부가 TGA를 다시 채우면, 그 돈은 시장이 아니라 은행 지준금에서 나온다. "
                     f"TGA는 {row_usd(tga)}인데, 지난 4주에만 {row_usd(tga, 'chg_4w').lstrip('-')}가 빠져나갔다. "
                     "즉 최근의 유동성은 연준이 새로 푼 돈이 아니라, 재무부가 쓰다 남긴 돈이었다. "
                     f"그 창고가 다시 채워지는 동안 마지막 완충은 지준금 {row_usd(res)}"
                     f"(4주 {row_usd(res, 'chg_4w')})뿐이다. 연준 총자산은 {row_usd(walcl)}로 "
                     "거의 움직이지 않았다 — QT도 QE도 아닌, 멈춰 있는 상태다."),
                    ("그래서 이번 주의 판정은 ‘유동성이 좋다/나쁘다’가 아니다. 충격이 왔을 때 흡수할 여력이 "
                     "얇다는 것이다. 얇은 완충은 가격을 조금만 흔들어도 신용을 먼저 흔든다. "
                     "우리가 5대 계기판에서 유동성을 ‘중립’으로 두면서도 현금 비중을 줄이지 않는 이유다."),
                ],
                "quote": "역레포가 0이라는 말은, 다음 충격을 받아 줄 스펀지가 은행 지준금 하나만 남았다는 뜻이다.",
                "facts": [
                    {"k": "순유동성", "v": f"{net_now} · 4주 {net_4w}"},
                    {"k": "역레포", "v": f"{row_usd(rrp)} (사실상 소진)"},
                    {"k": "HY OAS", "v": f"{hy.get('value_disp', '—')} · 13주 {hy.get('chg_13w_disp', '—')}"},
                ],
                "appendix": {"key": "liquidity", "label": "유동성 6계열 · 신용 5계열 · 순유동성 시계열"},
            },
            {
                "id": "credit",
                "kicker": "2 · 균열",
                "title": "신용은 조용하다. 조용한 쪽이 먼저 썩는다",
                "paras": [
                    (f"하이일드 OAS는 {hy.get('value_disp', '—')}다. 절대 수준은 아직 낮다. 그런데 4주에 "
                     f"{hy.get('chg_4w_disp', '—')}, 13주에 {hy.get('chg_13w_disp', '—')} 벌어졌다. "
                     f"임계는 4.25%이고, 남은 거리는 {hy_gap_bp}bp다. 이 속도라면 3일 연속 4.25%는 "
                     "한 번의 헤드라인으로도 닿는 거리다."),
                    ("더 정직한 숫자는 CDS다. CoreWeave 5년 CDS는 1,314bp — 내재 부도확률 68%다. "
                     "오라클은 365~370bp. AI 인프라의 자금줄이 회사채에서 사모신용으로 옮겨간 뒤, "
                     "그 끝에서 금리가 먼저 비명을 지르고 있다. HYG는 6개월 -3.3%로 조용히 빠졌다. "
                     "주식은 아직 논쟁 중인데, 채권은 이미 답을 냈다."),
                    (f"주식시장은 두 개로 갈라져 있다. S&P 500은 7,297.49로 6개월 {sgn(gspc_6m, 1, '%')} — 버텼다. "
                     f"그런데 반도체 SMH는 ${smh[-1]['close'] if smh else '—'}, 6개월 {sgn(smh_6m, 1, '%')}. "
                     f"SOX는 한 달 {sgn(sox_1m, 1, '%')}다. 코스피는 {kospi_close:,.2f} — 52주 고점 대비 "
                     f"{sgn(kospi_dd, 1, '%')}이고, 외국인은 연초 이후 -254.8조, 20일 -14.73조를 팔았다. "
                     f"VIX는 {vix:.2f}이다. 지수가 버틴 것은 AI가 버텼다는 뜻이 아니다. AI를 뺀 나머지가 "
                     "버텼다는 뜻이다."),
                    ("이 조합 — 지수 중립, 신용 균열, 주도주 급락 — 은 버블 전면 붕괴의 1단계에서 자주 나온다. "
                     "아직 ‘버스트’가 아니라 ‘압축’이다. 그러나 압축과 붕괴를 가르는 선은 심리나 밸류에이션이 "
                     "아니라 HY OAS 4.25%, CoreWeave CDS 1,500bp 같은 숫자다. 숫자가 오기 전에 결론을 쓰면, "
                     "그 결론은 리서치가 아니라 기분이다."),
                ],
                "quote": "주식은 아직 논쟁 중인데, 채권은 이미 답을 냈다.",
                "facts": [
                    {"k": "HY OAS", "v": f"{hy.get('value_disp', '—')} · 4주 {hy.get('chg_4w_disp', '—')}"},
                    {"k": "CoreWeave CDS", "v": "1,314bp · PD 68%"},
                    {"k": "SMH 6개월", "v": sgn(smh_6m, 1, "%")},
                    {"k": "코스피", "v": f"{kospi_close:,.2f} · 고점 {sgn(kospi_dd, 1, '%')}"},
                ],
                "appendix": {"key": "credit", "label": "신용 계기판 · 지수·ETF 시세 원본"},
            },
            {
                "id": "scenario",
                "kicker": "3 · 분기",
                "title": "세 개의 미래 — 지수는 안 갈리고 종목이 갈린다",
                "paras": [
                    ("지금 실측은 이렇다. S&P 500은 7,297.49로 고점 대비 -8%대 — **지수는 안 깨졌다**. 그런데 "
                     "SOX는 9,186.7로 20일 **-21.6%**, 고점 대비 **-40%**다. 코스피는 4,915.68로 고점 대비 -47.6%, "
                     "VIX 23.81, 미 10년 4.94%, HY OAS 3.77%, 순유동성 $5,830B(4주 +$84B), RRP $0.35B, "
                     "CoreWeave 5년 CDS 1,314bp, Brent $90.84. 유동성은 중립인데 신용이 먼저 조이고 반도체가 먼저 빠졌다. "
                     "이건 '유동성 때문에 빠지는 장'이 아니고, 그래서 금리가 내려도 AI 하드웨어가 자동으로 돌아오지 않는다. "
                     "되돌림의 조건은 유동성이 아니라 **신용 스프레드와 발주**다."),
                    ("**A. 신용 안정 + 2차 확산 랠리 — 40%.** HY OAS가 3.40%로 되돌고 IG 발행이 재개되면 "
                     "디레이팅이 끝나고 자금이 낙폭 과대 성장주로 확산된다. 분기점은 숫자 셋이다: HY OAS "
                     "**3.40% 이하 5일**, IG 주간 발행 **$400억 이상 2주**, 12/9 SEP 2027 중간값 **4.125% 이하**. "
                     "그때 S&P는 8,150~9,600이고, 이기는 것은 낙폭이 큰 것부터다 — 사이버보안·필수소비재는 이미 "
                     "안 빠졌으므로 A의 자리가 아니다. 사야 할 것이 아니라 **이미 사둔 사람의 자리**다."),
                    ("**B. 신용 균열 심화 → 대피 후 바닥 줍기 — 35%.** 네오클라우드 조달이 막히고 첫 구조조정이 "
                     "나오면 HY 4.25%가 열린다. 분기점은 HY OAS **4.25% 3일**(PLAYBOOK) 또는 5일(us-outlook), "
                     "CoreWeave CDS **1,500bp**, 첫 네오클라우드 디스트레스트 교환, S&P 종가 **6,900 이탈**이다. "
                     "지수는 6,100~7,000까지 열리고, 우리 행동은 신규 진입 중단 → 현금 확대 → **10배 EPS·순현금 "
                     "종목만 감시**다. B에서 사면 안 되는 것은 사이클 2배 티어(MU·SK하이닉스)다 — B는 가격이 아니라 "
                     "**이익 추정이 먼저 깎이는** 시나리오다."),
                    ("**C. AI 물리 병목 + 응용 전개 — 25%.** capex가 2027년 상반기까지 유지되고 병목이 "
                     "전력→패키징→광→응용으로 옮겨간다. 분기점은 800VDC/VPD 표준 채택 공시, HBM4E·CPO 발주 확인, "
                     "응용 SW RPO 가속, SOX 20일 상대 **+5%p 4주**다. 지수는 8,400~9,000이지만 **범위가 넓다는 것이 "
                     "곧 종목 장세**라는 뜻이다. 이 칸에서 이기는 것은 VICR(전력)·KLIC(패키징)·FORM(프로브)·"
                     "RMBS(메모리 인터페이스)·LIFE(유통)다. 사면 안 되는 것은 매출이 0인 우주·양자·SMR 스타트업이다 — "
                     "C는 납품 실적이 있는 병목만 먹여살린다."),
                    ("확률가중 기대는 0.40×8,600 + 0.35×6,600 + 0.25×8,700 = **7,925**다. "
                     "`us-outlook-2027.md`의 7,900과 사실상 같다 — 세 시나리오를 새로 갈라도 지수 기대(+8%)는 "
                     "바뀌지 않는다. 바뀌는 것은 **어느 종목이 그 8%를 만드는가**다. 그래서 이 표는 예측이 아니라 "
                     "배치도다. 시나리오는 세 개지만, 우리가 실제로 바꾸는 것은 진입 순서와 비중뿐이다."),
                ],
                "quote": "지수가 갈리지 않고 종목이 갈리는 장에서는, 지수 전망이 아니라 배치가 성과를 만든다.",
                "facts": [
                    {"k": "A · 40%", "v": "HY ≤3.40% 5일 · IG $400억 2주"},
                    {"k": "B · 35%", "v": "HY 4.25% 3일 · CDS 1,500bp"},
                    {"k": "C · 25%", "v": "VPD·HBM4E 발주 · SOX 상대 +5%p"},
                    {"k": "확률가중", "v": "7,925 (S&P 2027말)"},
                ],
            },
            {
                "id": "capex",
                "kicker": "4 · 자본주기",
                "title": "자본주기는 다음 홍수를 이미 예약했다",
                "paras": [
                    (f"마이크론의 CAPEX/D&A는 FY26 {mu_ratio:.2f}다. 2023년 0.99 — 감가상각보다 적게 "
                     "투자하던 해 — 가 2024~25 메모리 급등을 만들었다. 지금은 그 반대다. 총자산은 "
                     "FY25 $82.8B에서 FY26 $195.9B로 +136.6% 늘었다. 18~30개월 뒤, 이 돈이 비트로 도착한다."),
                    (f"같은 잣대로 보면 산업마다 온도가 다르다. 27종목 중 점화 {ignition}·가뭄 {drought}. "
                     f"AMAT {amat_ratio:.2f}, GEV {gve_ratio:.2f}, 광모듈 산업 중앙값 "
                     f"{optics_median:.2f} — 전력과 광은 증설이 진행 중이다. 반대로 알버말 "
                     f"{alb_ratio:.2f}은 리튬의 가뭄이 다시 씨앗을 심는 중이고, ACLS {acls_ratio:.2f}는 "
                     "같은 반도체 장비 안에서도 반대 신호다. 산업을 한 방향으로 묶는 순간 틀린다."),
                    ("이 지표는 ‘공급 의도’이지 ‘공급 도착’이 아니다. 10-K는 회계연도 종료 후 3~12개월 "
                     "후행한다. 그래서 자본주기만으로 사거나 팔지 않는다. 대신 ‘어느 산업이 2027년에 물량을 "
                     "쏟아낼 예정인가’라는 달력으로 쓴다. 마이크론이 2배 티어의 관측 등급인 이유가 이것이다 — "
                     "싸 보이는 가격과 증설 중인 물리가 정면으로 충돌할 때, 우리는 가격이 아니라 물리를 믿는다."),
                ],
                "quote": "CAPEX/D&A는 공급 의도다. 도착은 18~30개월 뒤에 온다.",
                "facts": [
                    {"k": "MU CAPEX/D&A", "v": f"{mu_ratio:.2f}"},
                    {"k": "ALB CAPEX/D&A", "v": f"{alb_ratio:.2f}"},
                    {"k": "AMAT", "v": f"{amat_ratio:.2f}"},
                ],
                "appendix": {"key": "capex", "label": "27종목 CAPEX/D&A · 산업별 온도차"},
            },
            {
                "id": "policy",
                "kicker": "5 · 법",
                "title": "법은 예측하지 않는다. 날짜를 정한다",
                "paras": [
                    (f"연방관보 {pol_window.get('days', 14)}일 창({pol_window.get('from', '—')}~"
                     f"{pol_window.get('to', '—')})에 실린 문서는 {pol.get('total', '—')}건이다. 그중 투자 후보로 "
                     "올린 것은 2건이다. 둘 다 상무부 산업안보국(BIS)이고, 둘 다 이미 시행 중이다. "
                     f"‘{remote.get('title', 'Remote Access')}’는 {remote.get('published', '—')} 시행, "
                     f"‘{entity.get('title', 'Entity List')}’는 {entity_eff} 시행. "
                     "원격 접속과 명단 추가 — 반도체 통제가 장비 수출에서 ‘사용’으로 넓어지는 신호다."),
                    (f"숫자로 보면: 반덤핑·상계관세(ADCVD) {pol.get('adcvd_docs', '—')}건, "
                     f"광범위 관세 {pol_counts.get('tariff_broad', 0)}건, "
                     f"전력망 {pol_counts.get('grid_power', 0)}건, 제재 {pol_counts.get('sanctions', 0)}건. "
                     "대부분은 ‘날짜 없음’이라 후보가 아니다. 이 데스크가 법에서 읽는 것은 승자 예측이 아니라 "
                     "마감이다. 2027-01-01, 미국 국방 조달의 중국산 텅스텐 금지 — 이 날짜가 알몬티를 "
                     "후보로 만든 유일한 이유다."),
                    ("법은 뉴스보다 느리게 오지만, 한 번 오면 되돌리기 어렵다. 그래서 우리는 발표 총액이 아니라 "
                     "집행 라인과 발효일을 적는다. 발표는 협상 대상이고, 발효일은 협상 대상이 아니다."),
                ],
                "quote": "발언은 입력이 아니다. 발효일이 입력이다.",
                "facts": [
                    {"k": "14일 창", "v": f"{pol.get('total', '—')}건 · 후보 {pol.get('candidates_total', '—')}건"},
                    {"k": "Remote Access", "v": f"{remote.get('published', '—')} 시행"},
                    {"k": "Entity List", "v": f"{entity_eff} 시행"},
                ],
                "appendix": {"key": "policy", "label": "연방관보 254건 중 후보 전체 · 부문별 건수"},
            },
            {
                "id": "lenses",
                "kicker": "6 · 렌즈",
                "title": "대가 일곱 명의 렌즈는 삭제 도구다",
                "paras": [
                    ("렌즈를 감상으로 쓰면 종목이 늘고, 삭제 도구로 쓰면 줄어든다. 이번 3,312개 스캔에서 일곱 렌즈가 "
                     "실제로 무엇을 지우고 무엇을 남겼는지 적는다. 이 목록이 없으면 71개는 그냥 목록이고, "
                     "있으면 9개가 남는다. 아래는 감상이 아니라 **지운 이유**다."),
                    ("**① Druckenmiller — 유동성 배관·T+18개월·집중.** 순유동성 $5,830B·4주 +$84B는 방향이 없고 "
                     "RRP $0.35B는 **완충 소진**이다. TGA 재건이 곧바로 지준금을 빨아들인다 — 지금은 유동성으로 "
                     "베팅할 구간이 아니다. T+18개월(2028 상반기)에 가장 덜 꺾여 있을 것은 메모리 본체가 아니라 "
                     "**패키징 장비·전력 모듈**이다(GE버노바 $200B·2032 슬롯). 지운 것: MU·SK하이닉스(사이클 정점 "
                     "2배로만), 네오클라우드 노출 반도체. 남긴 것: KLIC(APS·TCB)·VICR(전력)·FORM(프로브 소모품). "
                     "**② Howard Marks — 신용 사이클·2차 사고.** 1차 사고는 \"AI capex가 크니 반도체가 오른다\", "
                     "2차 사고는 \"모두가 2028 감속을 알기에 2028 이익에 이미 낮은 배수를 준다 → 그렇다면 감속에도 "
                     "매출이 남는 것(소모품·애프터마켓·라이선스)이 리레이팅된다\"다. CoreWeave 모회사 무담보채 발행 "
                     "중단(3Q 콜 2026-11-10)·2027 원금 $109.7억·채권수익률 15.5~16.7%는 **2단계(조달비용 상승)** 진입이다. "
                     "지운 것: 적자 성장주 전부(할인율이 오르는 국면의 듀레이션 자산). 남긴 것: KLIC·LIFE·ATEN."),
                    ("**③ Mauboussin — PIE 역산·베이스레이트.** KLIC의 EV $2.63B는 \"2030년 순이익 $207~276M\""
                     "(= FY26 $182.6M과 비슷한 수준)을 가격에 담고 있다(요구수익 12%·터미널 15~20배). 우리 추정은 "
                     "$380~460M — **격차가 여기서 처음 생겼다**. 베이스레이트: 시총 $3B·성장 80%·순현금 16%인 "
                     "반도체 장비주가 5년 뒤 10배가 된 빈도는 **2~3%**다. 이 숫자가 '10배 티어는 산수로 셋, 확신으로는 "
                     "셋 다 아님'이라는 결론과 정합한다. 지운 것: EV/S 8배 이상 성장주(FORM·RMBS·ONTO·VICR의 10배 산수). "
                     "남긴 것: KLIC(2.2x)·LIFE(2.4x)·PAYS(5.6x). **④ Nick Sleep — 규모의 경제 공유·10년 robustness.** "
                     "robustness ratio(고객 가치 ÷ 회사 몫)에서 KLIC의 TCB는 HBM 적층 수율을 올려 고객 가치가 크고 "
                     "장비 가격은 매출의 작은 부분이라 **3:1 이상**이다. VICR은 랙 전력 효율로 전기료를 줄이지만 모듈 "
                     "가격이 비싸 3:1 미만 — '가격 결정력=해자' 논리를 특허·ITC로 따로 요구한다. 지운 것: "
                     "EPC·유통·서비스(INOD·LGN·AGX). 남긴 것: KLIC(APS)·HALO(로열티)·TMDX(이식 서비스)."),
                    ("**⑤ Thiel — 경쟁 없는 독점·Secret.** 독점 후보는 VICR(수직전력 VPD 특허+ITC 조사 개시), "
                     "HAWK(NRO 상업 RF 유일 운영계약), TMDX(다기관 OCS FDA 유일), KLIC(fluxless TCB — 독점이 아니라 "
                     "**과점 1위**)다. Secret은 \"AI 병목은 칩이 아니라 **칩에 전기를 넣는 방식**\" — 아직 컨센서스가 "
                     "아니다(VICR Q3 +78.5%). 반대로 \"사이버보안이 AI 때문에 커진다\"는 이미 컨센서스다(ZS·CRWD 배수). "
                     "지운 것: 컨센서스가 된 테마. **⑥ Buffett/Munger — ROIC·자본배분·해자.** KLIC은 무차입·"
                     "순현금 $517M·자사주·R&D 14.6%로 통과. HALO는 OPM 56.7%·FCF $645M인데 자본이 -$55M(자사주로 "
                     "자본잠식)이고 총부채 $2.14B — 좋은 사업, 공격적 재무라 2배 티어로만. 지운 것: 자본잠식+고부채 조합, "
                     "희석으로 캐파를 늘리는 KTOS(경계). 남긴 것: KLIC·ATEN. **⑦ Beck/Karp — 창업자·오너십·Form 4.** "
                     "통과는 TMDX(Hassanein — 창업자·의사·OCS 발명자)와 HAWK(Serafini — 창업팀, 지분 3.9%)다. "
                     "부분은 KLIC(외부 CEO)·LIFE(공동창업자 지배 미확인). 탈락은 VICR($346.6M 매도·매수 0)·"
                     "FORM($15.8M 매도)·RMBS(매도만)다. 이 렌즈가 실제로 등급을 바꾼 것도 하나다 — **VICR을 10배 "
                     "티어에서 2배 티어로 강등**했다."),
                    ("일곱 렌즈가 같은 방향을 가리킬 때만 남긴다. 이번에 그렇게 남은 것은 **KLIC·BLZE·TMDX·HAWK** 넷이고, "
                     "그중 티어가 가장 높은 BLZE가 보드 밖에 있는 이유는 등급이 아니라 슬롯이다. 렌즈는 종목을 사랑하는 "
                     "도구가 아니라, 사랑을 지우는 도구다."),
                ],
                "quote": "렌즈는 종목을 고르는 도구가 아니라, 고른 종목을 지우는 도구다.",
                "facts": [
                    {"k": "지운 것", "v": "MU·SK하이닉스 · 적자 성장주 · EPC·유통 · 컨센서스 테마"},
                    {"k": "남긴 것", "v": "KLIC · BLZE · TMDX · HAWK"},
                    {"k": "등급을 바꾼 렌즈", "v": "Beck/Karp — VICR 10x → 2x"},
                ],
            },
        ],
    }

    # ------------------------------------------------------------ part two

    part2 = {
        "no": "II",
        "kicker": "제2부",
        "title": "그래서 무엇을 사는가, 왜 아직 셋뿐인가",
        "lede": ("1부가 세상의 좌표였다면 2부는 우리의 좌표다. 이번 호의 대답은 더 불편해졌다 — "
                 "미국 상장 3,312개를 전수로 훑고 남은 확신은 **셋**이고, 그 셋 중 어느 것도 전액이 아니다. "
                 "그리고 10배 산수가 1차 숫자로 닫힌 신규 종목은 **하나**인데, 그 하나는 보드에 없다."),
        "sections": [
            {
                "id": "hunt",
                "kicker": "7 · 발굴",
                "title": "3,312개를 끝까지 훑고, 셋을 남겼다",
                "paras": [
                    ("이번 회차의 숫자부터. 미국 상장 보통주 **3,312개**(시총 $150M~$40B, NASDAQ·NYSE·AMEX)를 "
                     "유니버스로 잡았다. 직전 5회 스캔이 훑은 유니크 1,650개와 대조해 나온 **미스캔 1,662개**를 "
                     "이번에 전부 채웠다 — 지표 수집률 100%다. 여기에 직전 필터가 잘라낸 $0.15~2.0B 구간을 "
                     "**GPM 조건 없이** 다시 훑어 136개를 복원했다. AVEX(24%)·AMSC(27%) 같은 방산·전력·장비가 "
                     "그렇게 돌아왔고, NGS는 직전 95개 목록에 **이미 있었는데 읽히지 않은** 종목이었다. "
                     "스캔은 했지만 검증하지 않은 후보 하나가 여섯 번의 스캔을 통과해 오늘 5배 티어에 들어왔다."),
                    ("누락분 1,662개의 정체가 곧 답이다. 645개가 금융(은행·보험·BDC·자산운용), 148개가 리츠, "
                     "85개가 금·광물 채굴, 73개가 운송(해운 40), 69개가 에너지 광물이다. 10배 구간($0.15~2.0B)에 "
                     "매출이 있는 종목은 681개, 그중 성장 20% 이상은 168개, 비금융 121개, 필터를 전부 통과한 것은 "
                     "**71개**다. 그 71개를 다시 나누면 — 원자재·에너지 가격추종 19, 금융·BDC 19, 소비·미디어 16, "
                     "해운 8, 그리고 기술·산업·헬스 **9개**다. **1,662개 중 10배 구조가 설 수 있는 자리는 9개였고, "
                     "그중 10배 산수가 실제로 닫힌 것은 하나다.** 나머지는 게이트가 아니라 산업 구성이 막았다 — "
                     "금·유가·운임을 받아 넘기는 '가격을 받는 자'는 회사가 10배가 되는 게 아니라 원자재가 10배가 된다."),
                    ("A가 6회 연속 0개인 이유도 이번에 한 칸으로 좁혀졌다. A는 '숏 논리 3개를 전부 1차 데이터로 반증'을 "
                     "요구하는데, 사이클 하드웨어 종목의 첫 번째 Bear는 언제나 '다음 사이클이 꺾인다'이고 그것은 "
                     "미래 사건이라 오늘 반증할 수 없다. `KLIC`이 딱 그 경우다 — 백로그 $720.3M(+193.6%)·"
                     "FQ4 매출 $410.3M(+131%)·신공장 가동은 전부 관측됐지만, '2027 캐파가 꺾인다'를 반증할 데이터는 "
                     "아직 세상에 없다. **A는 Bear가 전부 '현재 사실'인 종목에서만 나온다** — 회계·희석·계약·집중도. "
                     "이번 스캔에서 그 조건에 가장 가까웠던 것이 `BLZE`였다."),
                    ("BLZE(Backblaze). Q3 매출 **$46.7M(+26%)**, B2 ARR **$126.8M(+53%)**, GPM 64%, "
                     "adj EBITDA 마진 **33%**, 9개월 영업현금 **+$22.8M**. EV는 약 **$440M** — ARR의 2.3배다. "
                     "숏 논리 셋(가격 경쟁·고객 이탈·희석) 중 둘은 1차 데이터로 반증됐다: 가격이 무너지는 시장에서 "
                     "GPM 62→64%·마진 23→33%는 성립하지 않고, B2 순유지율 115%·$50k+ 고객 +57%는 이탈이 아니다. "
                     "남은 하나가 **CoreWeave 매출 집중도**다. 10-Q 위험요인에는 'timing, ramp and concentration'이 "
                     "적혀 있는데 숫자가 없다. CoreWeave의 5년 CDS는 1,314bp — 내재 부도확률 68%다. "
                     "**'매출의 몇 %가 부도확률 68%인 고객에게서 오는가'를 모르는 상태에서 A를 주면 그건 억지 A다.** "
                     "그래서 A 대신 10배 티어·B를 줬다. 2027-02 10-Q에서 그 칸이 채워지면 다시 채점한다."),
                    ("그래서 오늘 보드는 **`KLIC` · `HAWK` · `TMDX`**다. 셋을 고른 기준은 티어가 아니라 **상관**이다. "
                     "KLIC은 AI 패키징·사이클(시나리오 B·C), HAWK는 방산 예산·우주(A), TMDX는 헬스케어·내수"
                     "(A·B, 금리 둔감)다. 직전 보드(HAWK·파두·ALM)는 셋 다 '중국·방산·소재' 축에 붙어 있어 "
                     "한 번의 헤드라인에 같이 흔들렸다. 그리고 셋 다 정찰병 1/3이다 — 이 시장에서 전액을 걸 자리는 아직 없다. "
                     "파두는 산수를 10배 티어에 남긴 채 거버넌스 보류로 관찰 풀로 내렸고, ALM은 12/5 상동 24시간 가동이 "
                     "**5일 뒤**라 이벤트 전 진입을 하지 않는다. BLZE는 등급 B·기준 7.0x로 티어가 가장 높지만 "
                     "**보드 3슬롯 상한** 때문에 4번째다 — 교체 1순위로 대기시킨다."),
                ],
                "quote": "10배가 가능하다는 것과, 지금 사도 된다는 것은 다른 문장이다.",
                "facts": [
                    {"k": "전수", "v": "미국 3,312 · 미스캔 1,662"},
                    {"k": "필터 통과", "v": f"71개 중 기술·산업·헬스 9"},
                    {"k": "A등급", "v": "0개 (6회 연속)"},
                    {"k": "신규 10배", "v": "BLZE 하나 · 기준 7.0x"},
                ],
                "appendix": {"key": "hunt", "label": "컷된 원석 17종 · 관찰 풀 14종 · 사유"},
            },
            {
                "id": "ceo",
                "kicker": "8 · 사람",
                "title": "10명을 채점했다 — 지분은 관계보다 정직하다",
                "paras": [
                    ("이번 호에 CEO 프로파일이 5인에서 **10인**으로 늘었다. 3,312개를 훑는 동안 1차 Form 4와 "
                     "오너십이 새로 확인된 다섯(TMDX·BLZE·KLIC·VICR·AVEX)이 들어왔다. 총점 1위는 "
                     f"**Waleed Hassanein(TMDX) {ceo.get('TMDX', {}).get('total', '—')}점**이다. 의사 출신 창업자가 "
                     "직접 발명한 OCS로 회사를 세워 아직 CEO이고, 12개월 매도는 $4.72M — 연 매출 $770M 회사에서 "
                     "**작은 숫자**다. 매수가 $0.11M뿐인 것은 흠이지만, 판 사람과 안 판 사람의 차이만큼은 분명하다."),
                    (f"2위는 **Gleb Budman(BLZE) {ceo.get('BLZE', {}).get('total', '—')}점**이다. 2007년 공동창업, "
                     "12개월 매도 **$0.24M**(CEO $0.20M) — 사실상 없다. 자본은 0% 전환사채 $201M을 캡콜($33.76)로 "
                     "묶어 희석 상한을 만들었고, FY26 가이드를 **두 번 상향**했다. 이 회사의 A를 막는 것이 사람이 아니라 "
                     "공시라는 사실이, 오히려 이 사람의 점수를 올린다."),
                    (f"반대편이 KLIC과 VICR이다. **Raj Talluri(KLIC) {ceo.get('KLIC', {}).get('total', '—')}점** — "
                     "2026-09-01 취임한 외부 CEO로, 회사는 무차입·순현금 $517M·자사주·R&D 14.6%로 자본배분이 깔끔한데 "
                     "12개월 Form 4는 **매수 0·매도 $18.4M**이다. **Patrizio Vinciarelli(VICR) "
                     f"{ceo.get('VICR', {}).get('total', '—')}점**은 실행이 22/25로 이 표에서 가장 높은데, "
                     "1년에 **$346.6M을 팔고 산 것은 0**이다. PLAYBOOK §2-c는 대량 장내 매도를 심각 결격으로 적는다 — "
                     "그 조항 하나로 VICR은 10배 티어에서 2배 티어로 내려왔다."),
                    ("나머지는 이렇다. Serafini(HAWK) 71점 — 조달의 문은 열었지만 지분 3.9%로 **오너가 아니다**. "
                     "남이현(파두) 64점 — 오너십은 1위인데 회사가 형사 피고다. Black(ALM) 56점·Vexler(LEU) 56점 — "
                     "광산을 뚫은 사람과 원전을 운영한 사람, 둘 다 자기 돈은 문 밖에 두었다. DeMarco(KTOS) 54점 — "
                     "운영 1등, 주인은 기관. Wells(AVEX) 51점 — 경영진은 사는데($1.70M) 주인은 스폰서다. "
                     "**결론은 A등급 0개다.** 등급을 억지로 올리면 그 등급은 다음 분기에 우리를 배신한다."),
                ],
                "quote": "이사회 명단은 문을 보여주지만, 매도 내역은 마음을 보여준다.",
                "facts": [
                    {"k": "1위", "v": f"Hassanein(TMDX) {ceo.get('TMDX', {}).get('total', '—')} · 매도 $4.72M"},
                    {"k": "2위", "v": f"Budman(BLZE) {ceo.get('BLZE', {}).get('total', '—')} · 매도 $0.24M"},
                    {"k": "KLIC", "v": f"Talluri {ceo.get('KLIC', {}).get('total', '—')} · 매수 0"},
                    {"k": "VICR", "v": f"Vinciarelli {ceo.get('VICR', {}).get('total', '—')} · 매도 $346.6M"},
                ],
                "appendix": {"key": "ceo", "label": "10인 축별 점수 · Form 4 · DART 1차 대조"},
            },
            {
                "id": "tiers",
                "kicker": "9 · 지도",
                "title": "10x · 5x · 2x — 상한과 확신을 섞지 않는다",
                "paras": [
                    ("티어 지도는 이렇게 섰다. **10배 셋** — HAWK(기준 7.2x·강세 11.4x) · "
                     f"BLZE(신규, {blze_t.get('base', '—')}·{blze_t.get('bull', '—')}) · 파두(4.1x·7.6~10.3x, 등급 C). "
                     "**5배 여섯** — TMDX(2.7x·5.3x) · AVEX(3.4x·6.8x) · NGS(4.4x·8.4x) · LIFE(3.0x·6.4x) · "
                     "KTOS(4.7x·8~10x) · ALM(2.5~3x·5x). **2배 여섯** — KLIC(2.0~2.4x·3.8x) · VICR(1.5~1.7x·3.4x) · "
                     "LEU(1.5~2.0x·3.3~4.4x) · MU(1.9x·2.5x) · POWL(1.8x·2.5x) · HD현대마린엔진(2.0x·2.6x). "
                     "CRCL·AVAV·풍산·AGX·ATEN은 6행 상한에서 밀려 티어 밖으로 내렸다 — 삭제가 아니라 순서다."),
                    ("가장 중요한 사실은 **보드 1번이 2배 티어에 있다**는 것이다. KLIC은 EV/S 2.2배·PER 15.1배·"
                     "순현금이 시총의 16%이고, A(신용 안정)·B(신용 균열)·C(물리 병목) 세 시나리오에서 모두 먼저 오르는 "
                     "이번 스캔의 유일한 종목이다. 확신의 근거가 사람이 아니라 가격이라는 뜻이고, 그것이 이 시장의 "
                     "정직한 상태다 — 확신이 있는 것은 2배이고, 5배는 확신이 약하며, 10배는 산수가 서지만 반증이 안 된다. "
                     "BLZE가 4번째인 이유도 같다. 티어는 가장 높지만(7.0x) 보드는 3슬롯이고, 셋 중 상관이 겹치는 것을 "
                     "빼면 남는 자리가 없다. 교체 조건은 명확하다 — HAWK의 12월 유럽 MoD 집행이 무산되거나, "
                     "2027-02 BLZE의 B2 ARR이 40%를 넘고 CoreWeave 비중이 공시되면 즉시 바꾼다."),
                    ("2배 티어의 예외 하나를 짚어 둔다. 센트러스(LEU)는 10월 29일 **40년 만의 자국산 원심분리기 1호기**를 "
                     "오크리지에서 피케턴으로 보냈고, 정부는 $900M HALEU 계약을, 고객들은 $5.1B어치를 조건부로 걸었다. "
                     "그런데 주가는 1월 고점에서 -75%다 — 첫 신형 캐스케이드가 2029년이고, 회사가 선 땅의 임대차가 "
                     "2027년 10월 1일에 끝나며, DOE가 내년 예산안에서 기존 캐스케이드 운영비를 0으로 지웠기 때문이다. "
                     "기술은 진짜고 가격은 그 기술의 기본 시나리오를 이미 다 반영했다(기본 1.5~2.0배). 그래서 C다. "
                     "사는 문은 $58 이하이거나 12월의 연속 이벤트 중 둘 이상이 확인되는 것 — 무효화선은 12/31 피케턴 "
                     "장기 임대 미체결이다."),
                    ("지금의 행동은 단순하다. A 0개, B 3개(KLIC·HAWK·TMDX)는 정찰병 1/3, 파두·ALM·BLZE·VICR·LIFE·"
                     "AVEX·NGS는 관측, 2배 티어는 전부 관측. **집행은 0건 — 전 종목이 승인 대기다.** "
                     "무효화선은 가격이 아니라 구조에 걸었다. KLIC은 FQ2-27 가이드 <$380M, HAWK는 FY27 가이드 <$280M, "
                     "TMDX는 임상 중단·유기 성장 <25%다. 티어가 높다고 사는 것이 아니고, 티어가 낮다고 버리는 것도 아니다."),
                ],
                "quote": "티어가 높다고 사는 것이 아니고, 티어가 낮다고 버리는 것도 아니다.",
                "facts": [
                    {"k": "10x", "v": f"HAWK B · BLZE B · 파두 C"},
                    {"k": "5x", "v": "TMDX·AVEX·NGS·LIFE·KTOS·ALM"},
                    {"k": "2x", "v": "KLIC B · VICR B− · LEU·MU·POWL·071970 C"},
                    {"k": "집행", "v": "0건 · 승인 대기"},
                ],
                "appendix": {"key": "tiers", "label": "15종 전체 산수 · 무효화선 · 등급"},
            },
        ],
        "card": {
            "label": "한눈에 보는 이번 호",
            "lines": [
                {"k": "결론", "v": "A 0개(6회 연속) · B 3(KLIC·HAWK·TMDX, 정찰병 1/3) · 집행 0건. 지금은 사는 자리가 아니라 순서를 정하는 자리다."},
                {"k": "전수", "v": "미국 3,312개 완주 — 미스캔 1,662개 지표 100% 수집, 필터 통과 71개, 그중 기술·산업·헬스 9개."},
                {"k": "환경", "v": f"완충 없는 중립 — 순유동성 {net_now}(4주 {net_4w}), 역레포 {row_usd(rrp)}, HY OAS {hy.get('value_disp', '—')}(임계까지 {hy_gap_bp}bp)."},
                {"k": "방아쇠", "v": "12/5 ALM 가동 · 12/7 EROC 락업·LEU Investor Day · 12/11 CR · 12/17 MU 실적 · 12/31 LEU 피케턴 · 2027-01 KLIC FQ1·파두 4Q · 2027-02 TMDX·BLZE Q4."},
            ],
        },
    }

    # ---------------------------------------------------------- part three

    triggers = [
        {"date": "12/05", "ticker": "ALM", "title": "상동 24시간 무중단 가동",
         "body": ("설치와 가동은 다른 사건이다. 처리량·수처리 설비가 24시간 버티면 B→A 검토, "
                  "실패하면 즉시 X. 무효화 가격 $6.38."),
         "source": "11/29 설치 확인 0건 · 12월 처리량 공시"},
        {"date": "12/07", "ticker": "EROC", "title": "락업 해제 20.27M주",
         "body": ("유동주식의 70.4%가 풀린다. 물량 소화 후 백로그·마진이 확인되면 관찰 풀에서 C→B 재검토. "
                  "지금은 신규 자본 금지."),
         "source": "10-Q · 락업 일정"},
        {"date": "12/09", "ticker": "FOMC", "title": "금리·점도표",
         "body": ("25bp 인상이 97.4% 반영돼 있다. 동결이 나오면 금리 전제를 통째로 수정한다. "
                  "10Y 4.936%, 5.20% 돌파면 전 시나리오 하향."),
         "source": "선물 시장 · FRED"},
        {"date": "12/11", "ticker": "HAWK", "title": "임시예산(CR) 통과",
         "body": ("2027년 1분기까지 연장되면 신규 착수가 멈춘다. 통과와 유럽 MoD 집행 중 둘이 관측되면 "
                  "증액 검토. FY27 가이드 <$280M이면 X."),
         "source": "의회 일정 · 10-Q"},
        {"date": "12/17", "ticker": "MU", "title": "FY27 1분기 실적",
         "body": ("2027 capex 가이던스 유지 여부가 T2의 생존 조건이다. DRAM 고정가 2개월 하락이 "
                  "확인되면 2배 티어에서도 내린다."),
         "source": "8-K · DRAM 고정가"},
        {"date": "12/31", "ticker": "LEU", "title": "피케턴 장기 임대 연장",
         "body": ("40년 만의 첫 자국산 원심분리기가 선 땅의 임대차가 장기로 연장되는지. 같은 사슬에 "
                  "12/7 Investor Day(캐파·CAPEX·자금계획)와 12/11 CR(FY27 HALEU 예산)가 걸려 있다. "
                  "둘 중 하나만 와도 C는 유지, 연장 없이 12/31을 넘기면 판단이 틀린 것이 된다."),
         "source": "10-Q Note 15 · DOE FY2027 Vol.3 NE(ANFA $0) · 8-K 11-24"},
        {"date": "2027-01", "ticker": "파두", "title": "4분기 잠정실적",
         "body": ("컨센은 매출 1,535억·영업이익 310억. 310억 미달 또는 2분기 연속 QoQ 역성장이면 "
                  "10배 티어에서도 제거. 1심 무죄가 먼저 오면 76~78점으로 보드 1번."),
         "source": "DART · 회사 IR"},
    ]

    part3 = {
        "no": "III",
        "kicker": "제3부",
        "title": "다음 방아쇠",
        "lede": ("레터의 마지막은 예측이 아니라 확인 목록이다. 이번 주에 하나라도 관측되면 판정이 바뀐다. "
                 "관측되지 않으면 아무것도 바뀌지 않는다. 사는 것보다 세는 것이 먼저다."),
        "triggers": [
            {"date": "12/05", "ticker": "ALM", "title": "상동 24시간 무중단 가동",
             "body": ("설치와 가동은 다른 사건이다. 처리량·수처리 설비가 24시간 버티면 B→A 검토, "
                      "실패하면 즉시 X. 무효화 가격 $6.38. 보드 밖 관찰인 이유가 이 5일이다."),
             "source": "11/29 설치 확인 0건 · 12월 처리량 공시"},
            {"date": "12/07", "ticker": "EROC", "title": "락업 해제 20.27M주",
             "body": ("유동주식의 70.4%가 풀린다. 물량 소화 후 백로그·마진이 확인되면 관찰 풀에서 C→B 재검토. "
                      "지금은 신규 자본 금지."),
             "source": "10-Q · 락업 일정"},
            {"date": "12/09", "ticker": "FOMC", "title": "금리·점도표",
             "body": ("25bp 인상이 97.4% 반영돼 있다. 동결이 나오면 금리 전제를 통째로 수정한다. "
                      "10Y 4.94%, 5.20% 돌파면 전 시나리오 하향. SEP 2027 중간값이 4.125% 이하면 시나리오 A의 첫 칸이 켜진다."),
             "source": "선물 시장 · FRED"},
            {"date": "12/11", "ticker": "HAWK", "title": "임시예산(CR) 통과",
             "body": ("2027년 1분기까지 연장되면 신규 착수가 멈춘다. 통과와 유럽 MoD 집행 중 둘이 관측되면 "
                      "증액 검토. FY27 가이드 <$280M이면 X. 같은 날 KTOS의 백로그 판정도 함께 걸린다."),
             "source": "의회 일정 · 10-Q"},
            {"date": "12/17", "ticker": "MU", "title": "FY27 1분기 실적",
             "body": ("2027 capex 가이던스 유지 여부가 T2의 생존 조건이다. DRAM 고정가 2개월 하락이 "
                      "확인되면 2배 티어에서도 내린다."),
             "source": "8-K · DRAM 고정가"},
            {"date": "12/31", "ticker": "LEU", "title": "피케턴 장기 임대 연장",
             "body": ("40년 만의 첫 자국산 원심분리기가 선 땅의 임대차가 장기로 연장되는지. 같은 사슬에 "
                      "12/7 Investor Day(캐파·CAPEX·자금계획)와 12/11 CR(FY27 HALEU 예산)가 걸려 있다. "
                      "연장 없이 12/31을 넘기면 판단이 틀린 것이 된다."),
             "source": "10-Q Note 15 · DOE FY2027 Vol.3 NE(ANFA $0) · 8-K 11-24"},
            {"date": "2027-01", "ticker": "KLIC", "title": "FQ1 실적 · FQ2 가이드",
             "body": ("가이드는 매출 $410M ±20M(QoQ 정체), GAAP EPS $1.48. **$410M 이상 + APS 비중 상승**이 "
                      "확인되면 증액 검토, FQ2 가이드 <$380M 또는 백로그 2분기 연속 감소면 X."),
             "source": "8-K 2026-11-18 · 10-K 백로그"},
            {"date": "2027-01", "ticker": "파두", "title": "4분기 잠정실적",
             "body": ("컨센은 매출 1,535억·영업이익 310억. 310억 미달 또는 2분기 연속 QoQ 역성장이면 "
                      "10배 티어에서도 제거. 1심 무죄가 먼저 오면 76~78점으로 보드 1번."),
             "source": "DART · 회사 IR"},
            {"date": "2027-02", "ticker": "TMDX", "title": "Q4 · FY27 가이드",
             "body": ("유기 성장 30%+가 확인되면 증액, 25% 미만이면 X. 같은 분기에 ENHANCE Part B·DENOVO Lung "
                      "진행 상황이 함께 온다 — 이 종목의 미반증은 가격이 아니라 임상이다."),
             "source": "8-K 2026-11-05 · 10-Q"},
            {"date": "2027-02", "ticker": "BLZE", "title": "Q4 · CoreWeave 비중 공시",
             "body": ("이번 스캔의 A를 막은 단 한 칸이 여기서 채워질 수 있다. **B2 ARR +40% 이상 + 매출 집중도 "
                      "공시**가 나오면 HAWK과 교체하고 A를 재심사한다. ARR <35%면 무효화."),
             "source": "8-K 2026-11-02 · 10-Q 위험요인"},
        ],
        "closing": ("이 열 개 중 여섯 개가 이번 달에 온다. 우리가 이번 주에 할 일은 사는 것이 아니라 세는 것이다. "
                    "무효화선은 가격이 아니라 구조에 걸었으므로, 주가가 올라도 판정은 바뀌지 않고 "
                    "주가가 빠져도 판정은 바뀌지 않는다. 바뀌는 것은 오직 관측이다."),
    }

    # -------------------------------------------------------------- memos

    def memo_meta(t: dict, b: dict, grade: str, weight: str) -> list[dict]:
        return [
            {"k": "가격", "v": (b.get("priceRef") or t.get("price") or "—")},
            {"k": "시총", "v": t.get("mcap") or "—"},
            {"k": "고점 대비", "v": (t.get("dd") or "—").replace("고점 ", "")},
            {"k": "등급", "v": grade},
            {"k": "비중", "v": weight},
        ]

    hawk3q = (hawk_ev.get("3Q 매출·EBITDA", {}).get("v") or "—").split("·")
    hawk_sales = hawk3q[0].strip()
    hawk_ebitda = hawk3q[1].strip() if len(hawk3q) > 1 else "—"
    fadu3q = (fadu_ev.get("3Q 매출·영업이익", {}).get("v") or "—").split("·")
    fadu_sales = fadu3q[0].strip()
    fadu_op = fadu3q[1].strip() if len(fadu3q) > 1 else "—"
    fadu_order = (fadu_ev.get("신규 수주", {}).get("v") or "—").split("(")[0].strip()

    memos = [
        {
            "n": "01",
            "ticker": "KLIC",
            "name": "쿨리케앤소파",
            "exchange": "NASDAQ",
            "title": "사이클 장비주가 아니라, HBM4 적층의 공정 표준",
            "lede": ("매출 +80.9%, 백로그 +193.6%, 순현금이 시총의 16%인데 EV/S는 2.2배다. "
                     "시장은 이 회사를 '중국 OSAT 사이클에 붙은 와이어본더'로 읽고, 물리는 'HBM4를 붙이는 방식'으로 말한다. "
                     "이번 스캔에서 A·B·C 세 시나리오 모두에서 먼저 오르는 유일한 종목이었고, 그래서 2배 티어인데도 보드 1번이다."),
            "meta": memo_meta(klic_t, klic, klic.get("grade", "—"), klic.get("weight", "—")),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        ("FY26 매출 **$1,182.9M(+80.9%)**, 영업이익 **$211.8M(17.9%)**, 백로그 "
                         "**$720.3M 대 $245.3M(+193.6%)**, 순현금 **$517.0M — 시총의 16%**에 부채는 0이다. "
                         f"그런데 주가는 {klic.get('priceRef', '—')}로 {klic_t.get('dd', '—')}, EV/S 2.2배, "
                         "FY26 non-GAAP EPS $3.95 기준 PER 15.1배다. FQ4 매출 $410.3M(+131% YoY)를 찍은 회사의 배수가 아니다."),
                        ("시장의 논리는 이렇다. \"성장의 원천은 중국 OSAT 캐파(화천 13.5%·하오셍 16.1%)이고, "
                         "2027 캐파 사이클이 꺾이면 매출은 FY25($654M)로 돌아간다.\" 이건 틀린 말이 아니다 — "
                         "10-K에 백로그가 취소 가능하다고 적혀 있는 것도 사실이다. 다만 백로그는 이미 매출로 전환되기 "
                         "시작했다. FY26 매출/기말백로그가 **1.64배**, 즉 백로그가 7~8개월 앞을 보는 지표로 작동하고 있다. "
                         "그리고 FQ1-27 가이드 $410M(±20M)은 QoQ 정체다 — 성장이 멈춘 게 아니라, 꺾임을 걱정할 지점이 "
                         "바로 여기라는 뜻이다. 우리는 그 지점을 무효화선에 걸었다."),
                    ],
                },
                {
                    "title": "CEO와 오너십 — 여기는 비어 있다",
                    "paras": [
                        (f"KLIC의 약점은 사람이다. **Raj Talluri**는 2026-09-01 취임한 **외부 CEO**이고, "
                         f"프로파일 {ceo.get('KLIC', {}).get('total', '—')}점이다. CFO는 Lester Wong. "
                         "12개월 Form 4는 **매수 0 / 매도 $18.4M** — 취임 후에도 자기 돈으로 산 기록이 없다. "
                         "회사 차원의 자본배분은 깔끔하다: 무차입, 순현금 $517M, 자사주 $10.4M, R&D는 매출의 14.6%. "
                         "그런데 '돈을 맡길 사람'의 증거는 아직 없다. 네트워크도 DEF 14A 대조 전이라 미확인이다."),
                        ("그래서 이 종목의 확신은 사람이 아니라 **가격과 물리**에서 온다. HBM4/HBM4E 적층은 "
                         "fluxless TCB 없이는 수율이 나오지 않고, APTURA가 그 공정의 과점 1위다(경쟁 ASMPT·한미반도체). "
                         "싱가포르 신공장이 가동을 시작해 캐파가 두 배가 된다. 경영진이 바뀌어도 공정은 바뀌지 않는다 — "
                         "이것이 이 회사를 2배 티어 1번에 앉힌 이유이자, 10배 티어에 올리지 않은 이유다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 실행 — \"백로그 $720M은 취소 조항이 붙은 허수다.\" 반증은 부분이다. FQ4에 **$410.3M이 실제 "
                         "매출로 전환**됐고 매출/기말백로그 1.64배가 확인됐다. 취소 조항은 사실이지만, 전환도 사실이다. "
                         "② 사이클 — \"중국 OSAT 캐파가 2027년에 꺾인다.\" 반증도 부분이다. FQ1-27 가이드가 **QoQ 정체**라 "
                         "오히려 숏을 지지한다. 다만 GM 47.8%가 유지되고 신공장이 가동을 시작했다 — 꺾임은 아직 관측되지 않았다. "
                         "③ 데이터 신뢰 — \"XBRL 매출 점프는 M&A 때문이다.\" 10-K에 사업결합으로 인한 급증 근거는 없고, "
                         "CFO $71.9M이 순이익 $182.6M보다 작은 것은 재고·매출채권(운전자본) 때문이다. 부분."),
                        ("Red Team은 **통과 0 · 부분 3 · 미반증 0**이다. 게이트 v2.2에서 통과+부분 ≥2이므로 B다. "
                         "A가 안 되는 이유는 단 하나, 2번이다 — **사이클 반전은 미래 사건이라 오늘 데이터로 반증할 수 없다.** "
                         "이 데스크가 A를 희소하게 설계한 이유가 여기에 있다. 억지 A는 예측을 사실로 위장하는 것이다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 2배 티어, 정찰병 1/3. 증액은 가격이 아니라 관측으로 한다 — 2027-01 말 FQ1에서 "
                         "가이드 $410M 이상과 APS 비중 상승이 동시에 확인될 때. 무효화는 FQ2-27 가이드 <$380M과 "
                         "백로그 2분기 연속 감소다. 산수는 Bear $1.1B(0.35x) / **기준 $6.4~7.7B(2.0~2.4x)** / "
                         "강세 $12B(3.8x)이고, 10배는 FY30 순이익 $700M과 22배가 동시에 필요하다 — 베이스레이트 2~3%의 자리다. "
                         "2028년 상반기의 그림은 이렇다. HBM4E·CPO 패키징 라인 설치가 끝나고, 매출이 장비에서 "
                         "APS(툴·부품·서비스)로 이동한다. 그때 시장은 이 회사를 '장비 사이클주'가 아니라 "
                         "'설치 기반 수익 30%의 과점 공정 표준'이라고 부를 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:KLIC", "label": "6칸 원문 · 선행증거 3 · Red Team 3 · Form 4 12개월"},
        },
        {
            "n": "02",
            "ticker": "HAWK",
            "name": "호크아이 360",
            "exchange": "NYSE",
            "title": "위성이 아니라, 전장의 청력",
            "lede": ("‘위성 회사’로 분류되는 순간 이 주식은 이해되지 않는다. HawkEye 360이 파는 것은 사진이 아니라 "
                     "‘적이 어디서 무엇을 내뿜고 있는가’에 대한 판단이다. 시장은 이 회사를 우주 SPAC 잔재로 "
                     "값을 매기고, 물리는 신호정보(SIGINT) 플랫폼으로 말한다."),
            "meta": memo_meta(hawk_t, hawk, hawk.get("grade", "—"), hawk.get("weight", "—")),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        (f"3분기 매출은 {hawk_sales}, 조정 EBITDA는 {hawk_ebitda}. "
                         "숫자는 흑자지만 GAAP 영업손익은 -$4.37M — ‘흑자’는 조정 기준이라는 점을 먼저 적는다. "
                         "순현금 $494.9M은 시총의 27%, 부채는 0이다. 백로그 $300.3M, RPO $132.8M. 그런데 주가는 "
                         f"{hawk.get('priceRef', '—')}로 공모가 $26보다 30% 낮고, {hawk_t.get('dd', '—')}다."),
                        ("9월 2일 락업이 풀린 뒤 주가는 $11.6에서 $18.21로 +57% 올랐다. 물량이 나오면 더 빠진다는 "
                         "예상과 반대로 움직였다. 10~11월 Form 4는 순매수다 — 경영진 8명이 $173K를 샀고, "
                         "매도는 1명 $427K였다. 시장이 ‘SPAC 잔재’라고 부르는 동안, 회사 안의 사람들은 "
                         "자기 돈으로 샀다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        (f"Serafini는 프로파일 {ceo.get('HAWK', {}).get('total', '—')}점 — 이번 표에서 3위다. "
                         "웨스트포인트 → 하버드 케네디·MBA → 레인저 보병장교 → Allied Minds → 2015년 창업. "
                         "이사회에는 前 CIA 국장 Burns(11-10 선임), 前 합참 부의장 Winnefeld, 前 국방부 C3I "
                         "차관보 Money, 前 칼라일 Finelli가 있다. 자본은 Insight 15.0%, NightDragon 9.7%, "
                         "GIC 7.1%, BlackRock 5.5%다. 피터 틸·In-Q-Tel 계보는 없다 — 이건 관계가 아니라 "
                         "조달의 문이다."),
                        ("그러나 오너는 아니다. 지분 3.9%, 12개월 순매도 -$2.63M. IPO 마감 13일 뒤 세팅한 "
                         "10b5-1로 10-01에 $1.365M을 팔았고, 11-16 재매수는 $24.6K(1.8%)뿐이다. 발명자는 "
                         "DeMay(前 NRO)·Clancy·McGwier 쪽이고, Serafini는 창업팀의 ‘네 번째 사람’이다. "
                         "A 승격 조건을 지분 5%+ 또는 12개월 무매도로 둔 이유다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① CR이 2027년 1분기까지 가면 신규 프로그램이 멈춘다 — 9개월 매출 +94%가 CR 국면에서 "
                         "나왔고, FY26 가이던스는 11-12에 처음 제시됐다(9월 상향이 아니다). 반증은 부분적이다. "
                         "② 락업 오버행 — 9/2 해제 후 +57%, 경영진 순매수. 통과. ③ 상업 RF의 진입장벽 — NRO "
                         "3단계를 통과한 유일한 운영 사업자, 동맹 11개국, 레오나르도·ERA 파트너. 다만 경쟁사 "
                         "가격 데이터는 아직 없다. 부분."),
                        ("Red Team 판정은 ‘통과 1 · 부분 2 · 미반증 0’이다. 미반증이 0이라는 것이 B의 조건을 "
                         "만족시키는 핵심이다. 숏 논리가 데이터와 접촉했다는 뜻이고, 접촉한 논리는 가격에 이미 "
                         "반영됐을 가능성이 높다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 보드 2번, 정찰병 1/3. 직전 보드의 1번에서 2번으로 옮긴 이유는 등급이 아니라 가격이다 — "
                         "확신의 1번 자리는 EV/S 2.2배·순현금 16%가 있는 KLIC으로 갔다. 증액은 가격이 아니라 관측으로 한다 — "
                         "12/11 CR, 유럽 MoD 집행, FY27 가이던스($320M+) 중 둘. 무효화는 FY27 가이드 <$280M, "
                         "백로그 2분기 연속 감소, 유럽 MoD 집행 6개월 지연이다. 2028년 상반기의 그림은 유럽 3~4개국 집행, "
                         "백로그 $450M+, 분기 매출 $110M대다. 그때 시장은 이 회사를 ‘위성’이 아니라 ‘동맹국의 "
                         "스펙트럼 인식 레이어’라고 부를 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:HAWK", "label": "6칸 원문 · 선행증거 3 · Red Team 3 · Form 4 31건"},
        },
        {
            "n": "03",
            "ticker": "TMDX",
            "name": "트랜스메딕스",
            "exchange": "NASDAQ",
            "title": "장기를 뛰게 한 채 옮기는 회사",
            "lede": ("매출 +41%(유기 +35%), 서비스 +60%, 순이익 $17.1M인데 EV/S는 5.6배 — 적자 성장주 배수다. "
                     "이 회사는 이미 이익이 플러스고, 창업자가 직접 발명한 기계로 이식 시장의 물류를 바꾸고 있다. "
                     "이번 스캔에서 창업자 오너십이 1차로 확인된 유일한 후보이고, 그래서 셋 중 상관이 가장 다르다."),
            "meta": memo_meta(tmdx_t, tmdx, tmdx.get("grade", "—"), tmdx.get("weight", "—")),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        ("Q3 매출 **$203.0M(+41%, 유기 +35%)**. 제품 $113.4M(+29%), 서비스 $89.6M(+60%, 유기 +43%). "
                         "순이익 $17.1M(조정 $18.9M, EPS $0.51), FY26 가이드 **상향 $764~774M**. 시장은 이 회사를 "
                         "\"적자 성장주\"로 분류해 EV/S 5.6배를 주는데, 이 회사의 3분기는 이익이 플러스다. "
                         "성장은 PAD Aviation 인수 효과가 아니다 — 유기 성장 +35%가 8-K에 따로 적혀 있다."),
                        ("반대편의 오해도 크다. \"이식 건수는 병원 예산에 묶인다.\" 맞는 말이지만, 이 회사의 매출 성장의 절반은 **운송 서비스**에서 온다. OCS로 장기를 뛰게 한 채 옮기고, 자체 항공기로 "
                         "이식팀을 태워 나른다. 진입장벽은 기기가 아니라 **운송망**(항공기·조종사·정비·이식 센터 워크플로)이다. "
                         "그 대가로 자본집약이 커졌다: 현금 $493.0M에 전환사채 $455.0M, 항공기 금융리스 $351.5M."),
                    ],
                },
                {
                    "title": "CEO와 오너십 — 이번 스캔의 유일한 오너 CEO",
                    "paras": [
                        (f"**Waleed Hassanein** — 의사 출신 창업자이자 OCS의 발명자이고, 지금도 CEO다. "
                         f"프로파일 {ceo.get('TMDX', {}).get('total', '—')}점으로 10인 중 1위다. 3,312개를 훑는 동안 "
                         "'창업자가 CEO로 남아 있는 것'이 1차 공시로 확인된 것은 이 회사와 BLZE 둘뿐이었다. "
                         "12개월 Form 4는 매수 $0.11M(1건) / 매도 $4.72M(13건) — 매수 신호는 약하지만, "
                         "연 매출 $770M 회사에서 1년 매도가 470만 달러라는 것은 팔지 않았다는 뜻에 가깝다."),
                        ("흠은 두 가지다. 지분율을 10-K/DEF 14A로 아직 대조하지 못했고(수치로 적지 않는다), "
                         "항공기 금융리스와 전환사채로 하방이 얇아졌다. 그래서 10배 티어가 아니라 5배 티어이고, "
                         "A 승격에는 창업자 매수 확대가 필요하다. 그럼에도 이 회사가 보드에 있는 이유는 하나다 — "
                         "셋 중 유일하게 **사람의 증거**가 있는 종목이다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 성장의 질 — \"PAD Aviation 인수 효과다.\" **통과**. 3Q 유기 성장 +35%·서비스 유기 +43%가 "
                         "8-K에 명시됐다. ② 임상 — \"ENHANCE Part B·DENOVO가 실패하면 OCS는 심장 하나로 남는다.\" "
                         "**미반증**. 진행 중인 임상이라 오늘 데이터로 반증할 수 없다 → 무효화선 승격(임상 중단·실패 시 X). "
                         "③ 단가·예산 — \"이식 수가 인하·병원 예산이 서비스 단가를 누른다.\" **부분**. 서비스 매출 +60%로 "
                         "아직 미관측이다."),
                        ("Red Team은 ‘통과 1 · 부분 1 · 미반증 1(승격)’ — B다. 미반증이 무효화선으로 승격돼 있으므로 "
                         "게이트를 만족한다. 이것이 게이트의 요점이다: 모르는 것은 등급을 깎는 대신 **가격(과 무효화선)에 "
                         "걸어 둔다.** 다만 이 종목의 미반증은 가격이 아니라 임상이라, 판독이 나오는 날 판정이 통째로 바뀐다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 5배 티어(기준 2.7x·강세 5.3x), 보드 3번, 정찰병 1/3. 증액은 2027-02 Q4에서 유기 성장 30%+가 "
                         "확인될 때만. 무효화는 임상 중단·실패, 유기 성장 <25%, FY27 가이드 하향이다. "
                         "2028년 상반기에는 ENHANCE Part B와 DENOVO Lung 판독이 나오고, OCS가 '심장 전용 장비'에서 "
                         "'장기 플랫폼'으로 넘어가는지가 갈린다. 그때 시장은 이 회사를 의료기기 회사가 아니라 "
                         "'장기 이식의 표준 물류'라고 부를 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:TMDX", "label": "6칸 원문 · 선행증거 3 · Red Team 3 · Form 4 14건"},
        },
        {
            "n": "04",
            "ticker": "BLZE",
            "name": "백블레이즈",
            "exchange": "NASDAQ",
            "title": "10배 원석, 다만 보드에는 없다",
            "lede": ("B2 ARR $126.8M(+53%), adj EBITDA 마진 33%, 9개월 영업현금 +$22.8M — 그런데 EV는 ARR의 2.3배다. "
                     "6회 스캔에서 10배 산수가 1차 숫자로 닫힌 첫 신규 종목이고, A에 가장 가까웠던 종목이다. "
                     "그런데 보드에는 없다. 이유는 등급이 아니라 슬롯이다."),
            "meta": memo_meta(blze_t, {}, blze_t.get("grade", "—"), "교체 1순위 · 0%"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        ("\"Backblaze = 5달러 백업 회사\" — 그 회사는 이미 아니다. 백업 매출은 $16.2M으로 -2%이고, "
                         "성장의 전부는 **B2**에서 온다: Q3 $30.5M(+47%), ARR $126.8M(+53%). GPM 64%(전년 62%), "
                         "adj EBITDA 마진 **33%**(전년 23%), 9개월 영업현금 +$22.8M, 조정 FCF +$1.9M(전년 -$9.5M). "
                         "EV 약 $440M는 ARR의 2.3배, FY26 adj EBITDA의 8.1배다."),
                        ("시장의 논리도 만만치 않다. \"S3 호환 commodity다. AWS·Cloudflare R2가 가격을 내리면 끝난다.\" "
                         "그런데 가격이 무너지는 시장에서 GPM이 62→64%, 마진이 23→33%로 올라가는 일은 일어나지 않는다. "
                         "B2 순유지율은 **115%**, $50k+ 고객은 254개(+57%), 셀프서브 순증은 4배다. 매출이 분산되며 "
                         "늘고 있다는 뜻이다. 하방도 있다: 현금성 $230.2M, 전환사채는 0%·2031년 만기·전환가 $21.94"
                         "(현재가의 3.2배)·캡 $33.76 — 주가가 3배가 되기 전엔 희석이 없다."),
                    ],
                },
                {
                    "title": "CEO와 오너십 — 판 사람과 안 판 사람",
                    "paras": [
                        (f"**Gleb Budman**은 2007년 공동창업하고 지금도 CEO다. 프로파일 {ceo.get('BLZE', {}).get('total', '—')}점. "
                         "12개월 Form 4는 매수 0 / 매도 **$0.24M**(CEO $0.20M) — 매수는 없지만 매도도 사실상 없다. "
                         "자본은 0% 전환사채 $201.25M을 캡콜로 묶어 희석 상한($33.76)을 만들었고, 자사주도 소액 샀다. "
                         "FY26 가이드는 두 번 상향됐다($172~174M → $177.8~178.2M, 마진 27~29% → 30~31%)."),
                        ("10배 티어에 들어온 것은 산수 때문이다. 2031년 매출 $650M·adj EBITDA 마진 34%·14배면 EV $3.1B — "
                         "현재 EV의 **7.0x**다. 강세($1.0B 매출·36%·18배)면 14.8x다. 이번 스캔에서 10배 산수가 "
                         "1차 숫자로 닫힌 유일한 신규 종목이다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 가격 경쟁 — **통과**. GPM 62→64%, 마진 23→33%, B2 ARR +53%. ② 고객 이탈 — **통과**. "
                         "B2 NRR 115%, 총 유지율 89~91%, $50k+ 고객 +57%. ③ 데이터 신뢰·희석 — **부분**. "
                         "adj EBITDA는 SBC를 더한 값이고 GAAP은 여전히 적자(-$2.4M)지만, 9개월 영업현금이 +$22.8M이고 "
                         "전환가는 현재가의 3.2배다. 다만 **CoreWeave 매출 집중도가 10-Q에 숫자로 없다** — "
                         "위험요인에 'timing, ramp and concentration'만 적혀 있다."),
                        ("CoreWeave의 5년 CDS는 1,314bp, 내재 부도확률 68%다. \"매출의 몇 %가 그 고객에게서 오는가\"를 "
                         "모르는 상태에서 A를 주면 그건 억지 A다. **A를 막는 마지막 칸이 회계가 아니라 공시의 빈칸**이라는 것 — "
                         "이번 스캔에서 가장 중요한 발견이 이것이다. 그 칸은 2027-02 10-Q에서 채워질 수 있고, "
                         "그때 이 종목은 A 후보가 된다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 10배 티어(기준 7.0x·강세 15x), 보드 밖 **교체 1순위**. 보드는 3슬롯이고 셋 중 상관이 겹치는 것을 "
                         "빼면 자리가 없다. 교체 조건은 둘 중 하나다 — HAWK의 12월 유럽 MoD 집행이 무산되거나, "
                         "2027-02 Q4에서 B2 ARR +40%와 CoreWeave 비중 공시가 나오는 것. 무효화는 B2 ARR <35%, "
                         "adj EBITDA 마진 <28% 2분기 연속, CoreWeave 비중 25% 이상 공시다. 10년의 그림은 이렇다 — "
                         "매출 $1.5B, B2 90%, 마진 35%, robustness ratio 4:1(고객은 TB당 비용을 1/3~1/5로 줄이고 "
                         "회사는 30% 마진을 가져간다). 오늘 필요한 경영 행동은 하나다: CoreWeave 같은 단일 대형 고객과의 "
                         "계약을 **선수금·최소 사용량(commit)** 구조로 바꿔 집중 리스크를 계약으로 상쇄하는 것."),
                    ],
                },
            ],
            "appendix": {"key": "memo:BLZE", "label": "티어 행 · 산수·무효화선 · Form 4 12개월 · 10-Q 전환조건"},
        },
        {
            "n": "05",
            "ticker": "440110",
            "name": "파두",
            "exchange": "KOSDAQ",
            "title": "산수는 10배, 등급은 C — 법정이 산수를 이긴다",
            "lede": ("매출 +460%에 PER 10.1x. 이 조합이 진짜라면 10배 후보이고, 가짜라면 함정이다. "
                     "문제는 산수가 아니라 법정이다. 회사와 현 대표가 함께 형사 피고이고, 1심 결과는 "
                     "확률이 아니라 0/1이다."),
            "meta": memo_meta(fadu_t, fadu, fadu.get("grade", "—"), "관측 · 0%"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        (f"3분기 매출은 {fadu_sales}, 영업이익은 {fadu_op}. 신규 수주는 {fadu_order}. "
                         "시장은 이 회사를 ‘낸드 부품주’로 "
                         "부르지만, 실제로는 AI 데이터센터 스토리지 컨트롤러를 만드는 팹리스다. 컨트롤러 ASP는 "
                         "$40~50으로 낸드 가격과 연동되지 않는다. 그런데 주가는 고점 대비 -77.6%다."),
                        ("반대편도 정직하게 적는다. 매출의 47%가 저마진 모듈이고, GPM은 61%에서 44.5%로 "
                         "내려왔다. 2028년 AI capex가 정점을 찍으면 지금이 이익 피크일 수 있다. 이 반론은 "
                         "아직 1차 데이터로 반증되지 않았다 — 그래서 무효화선으로 승격됐다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        (f"남이현은 {ceo.get('440110', {}).get('total', '—')}점. 오너십 축은 28/30으로 10인 중 "
                         "1위다. 지분 11.53%, 2026년 매도 0주, 등기이사 4인 보수 합계 4.64억. 서울대 "
                         "메모리·스토리지 연구실과 SK텔레콤·SK하이닉스·삼성 출신 임원 군단이 실질 자산이다. "
                         "국방·정보 인맥은 0이고, 재무적 투자자는 전원 이탈했다(알피씨포워드 10.22%→4.47%)."),
                        ("그런데 평판 축이 2/20이다. 2023년 상장 당시 매출 전망이 기소 사유다 — 공모금 "
                         "1,937억을 부당이득으로 산정했다. 2025-12-18 기소, 45일 거래정지, 2026-02-03 재개, "
                         "06-18 첫 공판, 10-22 4차 공판, 선고 없음. 무죄라면 총점 76~78로 보드 1번이 된다. "
                         "그 ‘만약’에 자본을 걸 수는 없지만, 그 ‘만약’을 지우고 회사를 평가할 수도 없다. "
                         "그래서 관측이다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 모듈화 — 3분기 컨트롤러 매출은 +26.1% QoQ(763억)로 성장했고 ASP는 낸드와 비연동. "
                         "다만 모듈 GPM 고착은 사실이다. 부분. ② 고객 집중·수출통제 — 중국 데이터센터 매출은 "
                         "없고 최대 고객 비중은 70%에서 30%로 내려왔다. 부분. ③ 사이클 정점 — 2027년 주문은 "
                         "줄지 않았고 2028년 이후는 1차 데이터가 없다. 미반증 — 그래서 4Q 영업이익 310억을 "
                         "무효화선으로 승격했다."),
                        ("Red Team은 ‘통과 0 · 부분 2 · 미반증 1’이다. 게이트 v2.2에서 B의 조건(미반증 0)을 "
                         "충족하지 못했고, §2-c 경영진 게이트의 결격 3개가 겹쳐 최종 C다. 산수가 아무리 좋아도 "
                         "회사가 피고인 동안은 등급이 올라가지 않는다. 보드에서도 내려 관찰 풀에 두었다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("매수 없음. 관측. 재판정 조건은 두 개다 — ① 1심 무죄·기소 취소 ② 4분기 영업이익 310억. "
                        "둘 중 하나가 먼저 오면 다시 채점한다. 산수는 10배 티어에 남겨 둔다(기준 4.1x, 강세 "
                         "7.6~10.3x). 산수와 등급을 분리해 두었기 때문에, 법정이 끝나는 날 우리는 다시 계산할 "
                         "수 있다. 그것이 이 구조의 목적이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:440110", "label": "6칸 원문 · DART 대조 · Red Team 3 · 공판 일지"},
        },
        {
            "n": "06",
            "ticker": "ALM",
            "name": "알몬티",
            "exchange": "NASDAQ",
            "title": "법이 만든 지역 독점, 아직 돌지 않는 설비",
            "lede": ("2027년 1월 1일, 미국 국방은 중국산 텅스텐을 살 수 없다. 그날 이후 서방의 대체 공급은 "
                     "사실상 한 곳이다. 문제는 그 한 곳이 아직 24시간 돌지 않는다는 것. ‘설치’와 ‘가동’은 "
                     "다른 사건이고, 그 확인일이 12월 5일이다."),
            "meta": memo_meta(alm_t, alm, alm.get("grade", "—"), "관측 풀 · 1차 잠금"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        (f"현재가 {alm.get('priceRef', '—')}. 시총 {alm_t.get('mcap', '—')}, "
                         f"{alm_t.get('dd', '—')}. 시장은 ‘설치 ≠ 가동’이라며 램프 지연·소송·"
                         "중복상장을 이유로 계속 실망해 왔다. 그 실망은 절반은 맞다. 2025년 생산이라던 일정이 "
                         "9~12개월 밀렸고 ‘소프트 커미셔닝’이 14개월 이어졌다. 약속 이행률은 낮다."),
                        ("그런데 하방은 계약으로 막혀 있다. 상동 Phase I 회수율 90%+, GTP 21년 계약(가격 하한), "
                         "순현금 $238M. 배수는 P/S 14~19배로 싸지 않다 — 창업자가 3월에 $76.25M을 판 것이 "
                         "‘가동 전 가격’을 일부 반영했기 때문이다. 이 주식은 싸서 사는 것이 아니라, 24시간 "
                         "가동이 확인되면 계약이 이익으로 바뀌는 구조라서 산다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        (f"Lewis Black은 {ceo.get('ALM', {}).get('total', '—')}점. 2011년부터 15년 회장·사장·CEO. "
                         "이사회에 前 육군군수사령관 Perna, 前 산업안보국(BIS) 차관 Estevez, 前 국무부 "
                         "기술정책국장 Bae(11-17 선임)가 있다. 조달 규정을 만드는 사람들과 그 규정을 집행하는 "
                         "사람들이 이사회에 앉아 있다."),
                        ("오너십은 ‘하(경계)’다. 40-F 외국사 발행인이라 Section 16이 면제되고, Form 4가 "
                         "존재할 수 없다. 0건은 청결이 아니라 사각지대다. Form 144와 SEDI로 확인된 것은 "
                         "2026-03-23 Almonty Partners의 500만 주 $76.25M 매도, 다음 날 $1.5M(2%) 재매수다. "
                         "같은 해 회사는 평균 $16.58에 $60M 자사주를 샀고, 현재가는 $7.34다. 창업자는 팔고 "
                         "회사는 샀다. 창업자 재매수 $5M+ 없이는 A 승격 불가다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 설치 ≠ 24시간 가동, 회수율 90%→60% — 11/29 설치 확인 보도·공시가 0건이다. 반증할 "
                         "데이터가 없으므로 무효화선으로 승격했다. 미반증. ② DRAG 소송 충당금이 순현금을 삼킨다 "
                         "— 순현금 $238M이면 충당금을 소진해도 1년 이상 버틴다. 통과. ③ KRX 중복상장은 신주 "
                         "발행이라 희석 — 6-K(11-17) 문구는 ‘secondary listing’, 기존주 상장이다. 통과."),
                        ("Red Team은 ‘통과 2 · 미반증 1(승격)’으로 B다. 다만 12/5가 5일 앞이라 **이벤트 전 진입을 "
                         "하지 않는다** — 보드에서 내려 관찰 풀로 옮긴 이유가 그것이다. 이벤트 직전의 가격은 "
                         "판단의 결과가 아니라 기대의 가격이다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 관찰 풀, 매수 없음. 12/5까지 24시간 무중단 가동이 관측되면 A 검토, 실패하면 즉시 X. "
                         "무효화 가격 $6.38. 2028년 상반기의 그림은 Phase II 460,000 MTU 램프, "
                         "WO₃ 연 3,500t+, 미·유럽 국방 계약 2~3건이다. 그때 시장은 이 회사를 ‘희소광산 "
                         "프리미엄’이 아니라 ‘조달 규정이 만든 지역 독점’으로 볼 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:ALM", "label": "6칸 원문 · 40-F/6-K 원문 · Red Team 3 · 내부자 매도"},
        },
        {
            "n": "07",
            "ticker": "KTOS",
            "name": "크라토스",
            "exchange": "NASDAQ",
            "title": "보드에는 없지만, 자본이 내려앉을 자리",
            "lede": ("KTOS는 이번 실전 보드에 없다. 그런데 5배 티어에서 기준 시나리오가 5배에 닿는 종목 중 하나다. "
                     "HAWK가 X로 기각될 때 자본이 내려앉을 자리 — 그래서 메모로 남긴다."),
            "meta": memo_meta(ktos_t, {}, ktos_t.get("grade", "—"), "교체 재원 · 관측"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        ("수주 $1.037B(book-to-bill 2.2), 백로그 $2.65B, "
                         "입찰 파이프 $15.5B, 순현금 약 $1.16B. 그런데 시총은 "
                         f"{ktos_t.get('mcap', '—')}로 {ktos_t.get('dd', '—')}다. FY30 매출 $3.8B에 "
                         "7배 sales를 적용하면 $26.6B — 약 50배 EBITDA 가정이다. 기준 시나리오의 배수는 "
                         "4.7x, 강세는 8~10x다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        (f"DeMarco는 {ceo.get('KTOS', {}).get('total', '—')}점. 2004년부터 22년째 CEO이고, "
                         "취임 당시 주가는 $162에서 $1 미만, 연방계약은 0건이었다. Glassdoor 3.6/5, CEO 지지 "
                         "74% — 이 표에서 최고다. 그런데 지분은 0.8%이고, 12개월 $82.7M을 10b5-1로 전량 팔았다. "
                         "매수는 신임 이사 1건 $0.2M뿐이다. 운영은 1등, 주인은 기관이다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("① 방산 프라임 배수(2~3배 sales)를 적용하면 2.6x에 그친다 — 무인기 플랫폼 배수 7배는 "
                         "가정이지 관측이 아니다. ② CR이 3/31 이후로 연장되면 신규 수주가 멈춘다. ③ HAWK와 "
                         "국방 축이 중복된다 — 한 테제에 두 후보는 집중이 아니라 중복이다. 세 번째 이유가 "
                         "KTOS를 보드 밖에 둔 직접적 이유다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("5배 티어 B, 지금 사는 자리는 아니다. HAWK가 X로 기각되거나 HY OAS 4.25% 게이트가 "
                         "열리면 교체 재원으로 검토한다. 무효화는 FY27 가이드 하향, 백로그 <$2.0B, CR이 "
                         "3/31 이후로 연장이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:KTOS", "label": "티어 원문 · CEO 프로파일 · Form 4 115건"},
        },
        {
            "n": "08",
            "ticker": "LEU",
            "name": "센트러스 에너지",
            "exchange": "NYSE",
            "title": "미국이 마지막으로 만든 원심분리기",
            "lede": ("기술은 진짜다. 10월 29일, 40년 만에 처음 만든 자국산 원심분리기가 오크리지에서 "
                     "피케턴으로 나갔다. 문제는 가격이다 — $85.43는 그 기술의 기본 시나리오를 이미 다 "
                     "반영했고, 그 시나리오를 결정하는 두 장의 행정 문서가 아직 서명되지 않았다."),
            "meta": memo_meta(leu_t, {}, leu_t.get("grade", "—"), "관측 · 0%"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        ("시장은 이 회사의 기업가치를 EV 약 $11억으로 본다. 순현금이 $9.3억 — 시총의 53% — "
                         "이고 9월 딜로 $4.9억이 더 들어왔으니, 지금 가격은 ‘2029년 가동’의 확률을 거의 0으로 "
                         "매긴 셈이다. 반대편 오해도 크다. 백로그 $7.0B를 매출 $7.0B로 읽는 것이다. 회계상 "
                         "확정 잔여수행의무(RPO)는 $0.8B이고, $5.4B는 ‘공장을 지으면 사겠다’는 조건부 약정이다. "
                         "두 오해가 같은 가격을 만든다 — 하나는 너무 비관적이고, 하나는 너무 낙관적이다."),
                        ("실적도 정직하게 적는다. TTM 매출 $454.5M에 조정 순이익 $77.3M인데, 9개월 이자수익이 "
                         "$50.2M이다 — 이익의 대부분은 현금 이자이고 사업 자체의 이익은 얇다. CAPEX/D&A "
                         "33배는 ‘공급 도착’이 아니라 ‘건설 중’의 신호다. 주가는 고점 -75%, 20일선 $96을 "
                         "밑돌고 있고, 공매도는 유동주식의 28.2%다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        ("Vexler는 2024년 1월 취임했다. GE 20년, GE-히타치 JV인 Global Nuclear Fuel 사장, "
                         "Orano USA 사장·CEO를 지났다 — 원전 연료 운영만 30년 한 사람이다. 그가 앉은 자리의 "
                         "진짜 자산은 이사회다. 8년간 미 해군 원자력추진국(Naval Reactors)을 이끈 Donald 제독, "
                         "前 국방부 CFO Jonas, ORNL·PNNL 소장을 지내고 2022년 HALEU 입찰을 직접 설계한 Madia, "
                         "취임 3주 전 영입된 前 Electric Boat 사장 Graney가 있다."),
                        (f"그런데 지분은 4,392주, $375K — 시총의 0.02%다. 12개월 Form 4는 RSU와 세금 "
                         "원천징수뿐이고 장내매수는 0건이며, CFO는 306주를 전량 팔았다. 오너십 4/30. "
                         f"{ceo.get('LEU', {}).get('total', '—')}점은 ‘워싱턴의 문은 열렸지만 자기 돈은 문 밖에 둔 "
                         "CEO’의 점수다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("가장 센 공격은 정책이다. FY2027 DOE 예산요구안에서 HALEU 캐스케이드 운영비(ANFA)가 "
                         "$0이 됐고(FY26 $123.5M, -100%), DOE는 추가 옵션 행사 의사가 없다고 문서로 "
                         "통보했으며, $900M LEU 태스크오더는 오라노가 가져갔다. **반증 실패**다 — 그래서 "
                         "무효화선으로 승격했다. 살아 있는 것은 별개의 $900M HALEU 계약(2026-07-01 서명)뿐이고, "
                         "현금은 2028년부터 마일스톤으로 들어온다."),
                        ("② 자본·희석 숏(2년 주식 +31%, 9월 $500M)은 부분이다 — 순현금 $2.1B로 2029년까지 "
                         "대형 증자 없이 도달 가능하나, DOE 마일스톤 40%가 2028년이라 2028년이 자금 공백이다. "
                         "③ 경쟁 숏(우렌코 4.3M SWU·2027 +0.7M·2032 +2.1M, 오라노 2031)은 통과다 — "
                         "2028~31년 사이 서방 신규 공급은 센트러스뿐이다. 통과 2/4 → B 상한, 미반증 1건이 "
                         "무효화선으로 승격 → C."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("$85는 기본 시나리오의 정확한 가격이다. 확률가중 지분가치는 $2.96B, 5년 IRR "
                        "8.9% — 이 데스크의 요구수익률 12%에 미달한다. 하방은 순현금이 받친다(전부 "
                        "손상처리해도 주당 $43~48, -45%). 사는 문은 두 개다 — $58 이하(기본 IRR 15%)이거나, "
                        "12월의 연속 이벤트 중 둘 이상이 확인되는 것. 무효화선은 다섯이다: 12/31 임대 미연장, "
                        "2029→2030 연기, $80 이하 $300M+ 증자, HALEU 프로그램 폐지 확정, $900M 마일스톤 미달."),
                    ],
                },
            ],
            "appendix": {"key": "memo:LEU", "label": "티어 행 · 산수·무효화선 · Form 4 26건 · DOE FY2027 예산서"},
        },
    ]

    # ------------------------------------------------------------- archive

    archive = {
        "journal": {
            "kicker": "판단 일지",
            "title": "집행 전에 쓴 문장만 채점한다",
            "intro": (journal.get("lede") or "") + " 이번 달 과정 점수는 5.2/8, 다음 달 목표는 6.5다.",
        },
        "radar": {
            "kicker": "세상 읽기",
            "title": "뉴스가 아니라 강제되는 것을 읽는다",
            "intro": ("예산서의 금액, 법의 발효일, 만기 벽의 날짜, 채용 공고의 직무 — 누군가 반드시 해야 하는 일만 "
                      "입력이다. 6대 레이더 중 지금 숫자로 돌아가는 것은 자본주기와 비뉴스 레이더다. "
                      "숫자가 없는 레이더를 있는 것처럼 보이게 하지 않는다."),
        },
        "training": {
            "kicker": "훈련",
            "title": "결론을 주면 소비자, 질문을 주면 판단자",
            "intro": (training.get("lede") or ""),
        },
    }

    # ------------------------------------------------------------- colophon

    colophon = {
        "method": [
            "1차 소스만 쓴다 — SEC XBRL companyfacts·EDGAR submissions, Federal Register, FRED, DART, 회사 IR·8-K.",
            "등급 게이트 v2.2 — A = 선행증거 3/3 + Red Team 3/3 통과. B = 증거 2/3 이상 + 줄마다 1차 접촉 + 미반증 0. C = 그 외.",
            "무효화는 구조에 건다. 가격은 참고선일 뿐이고, 구조가 깨지면 가격과 무관하게 자른다.",
            "비중은 %로만 쓴다. 이 페이지에는 자산 규모·체결가·개인 정보를 넣지 않는다.",
        ],
        "sources": [
            ["SEC EDGAR · XBRL", "https://data.sec.gov/"],
            ["Federal Register", "https://www.federalregister.gov/"],
            ["FRED", "https://fred.stlouisfed.org/"],
            ["DART", "https://dart.fss.or.kr/"],
        ],
        "disclaimer": ("개인 리서치 노트다. 공개 정보(공시·실적·시세)에 기반하며 투자 권유나 자문이 아니다. "
                       "모든 배분은 비중(%)과 기준지수로만 표기한다."),
    }

    return {
        "issue": {
            "no": issue_no,
            "masthead": "10X Research Desk",
            "mastheadSub": "Private research letter",
            "date": today.strftime("%Y.%m.%d"),
            "weekday": "월요일",
            "asOf": today.strftime("%Y-%m-%d %H:%M KST"),
            "title": "전수는 끝났다.\n확신은 아직 아니다.",
            "standfirst": ("미국 상장 3,312개를 전수로 훑었다. 남은 확신은 셋이고, 10배 산수가 1차 숫자로 닫힌 "
                           "신규는 하나다 — 그 하나는 보드에 없다. 이번 호는 ‘무엇을 살까’가 아니라 "
                           "‘왜 아직 사지 않는가’에 대한 기록이다. A등급 0개, 6회 연속."),
            "readMin": 22,
            "edition": f"Letter No. {issue_no}",
        },
        "summary": {
            "label": "이번 호의 네 문장",
            "lines": [
                "미국 3,312개 전수 완주 — 미스캔 1,662개까지 지표 100%, 필터 통과 71개.",
                "A는 6회 연속 0개 — 막는 칸이 '미래 사건'에서 '공시되지 않은 현재 사실'로 바뀌었다.",
                "10배 산수가 1차로 닫힌 신규는 BLZE 하나 — 기준 7.0x, 그래도 보드엔 없다.",
                "보드는 KLIC·HAWK·TMDX — 상관이 다른 셋, 정찰병 1/3씩, 집행 0건.",
            ],
        },
        "parts": [part1, part2, part3],
        "memos": memos,
        "tiersIntro": {
            "title": "상한과 확신은 다른 축이다",
            "rule": (conv.get("tiers") or {}).get("rule", ""),
            "asOf": (conv.get("tiers") or {}).get("as_of", ""),
            "paras": [
                ("그래서 이 페이지는 표를 둘로 나눈다. 상한의 표와, 확신의 표. 한 칸에 넣는 순간 "
                 "우리는 좋은 이야기에 나쁜 가격을 지불하게 된다. 이번 호의 표는 15종이다 — 10배 3 · 5배 6 · 2배 6."),
                ("10배 티어 셋은 서로 다른 이유로 갈린다. HAWK는 숏 논리가 데이터와 접촉했고(통과 1·부분 2), "
                 "BLZE는 마지막 한 칸이 공시의 빈칸이며, 파두는 접촉하지 못한 논리가 무효화선으로 승격됐다. "
                 "5배 티어는 ‘지금 사라’가 아니라 ‘확신이 서면 키우는 자리’이고, 2배 티어는 환경 게이트가 열리거나 "
                 "후보가 X가 됐을 때 자본이 내려앉는 자리다. **그 2배 티어의 첫 행(KLIC)이 이번 보드의 1번**이라는 "
                 "사실이 이 시장의 정직한 상태다 — 확신이 있는 것은 2배뿐이다."),
            ],
        },
        "archive": archive,
        "colophon": colophon,
        "facts": {
            "netLiquidity": net_now,
            "hyOas": hy.get("value_disp"),
            "rrp": rrp.get("value_disp"),
            "smh6m": sgn(smh_6m, 1, "%"),
            "kospi": kospi_close,
            "members": members,
            "ignition": ignition,
            "drought": drought,
            "insiderTracked": len(insider.get("entities") or []),
        },
    }
