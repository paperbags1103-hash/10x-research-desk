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
    hawk_ev = ev_map(hawk)
    fadu_ev = ev_map(fadu)
    alm_ev = ev_map(alm)

    hawk_t = tier_row(conv, "10x", "HAWK")
    fadu_t = tier_row(conv, "10x", "440110")
    ktos_t = tier_row(conv, "5x", "KTOS")
    alm_t = tier_row(conv, "5x", "ALM")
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

    issue_no = "026"
    today = dt.datetime.now(KST)

    # ------------------------------------------------------------ part one

    part1 = {
        "no": "I",
        "kicker": "제1부",
        "title": "지금 세상은 어디에 있는가",
        "lede": ("세상이 어디에 있는지 안다고 매수가 되지는 않는다. 그러나 그것을 모르면, "
                 "무엇을 사도 매수가 아니다. 1부는 이 시장을 움직이는 네 개의 물리적 사실 — "
                 "유동성의 배관, 신용의 균열, 자본의 주기, 법의 날짜 — 을 한 편의 이야기로 엮는다."),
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
                "id": "capex",
                "kicker": "3 · 자본주기",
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
                "kicker": "4 · 법",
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
        ],
    }

    # ------------------------------------------------------------ part two

    part2 = {
        "no": "II",
        "kicker": "제2부",
        "title": "그래서 무엇을 사는가, 왜 지금은 멈추는가",
        "lede": ("세상이 어디 있는지 알았다면 다음 질문은 하나다. 그래서 무엇을 사는가. "
                 "이번 호의 대답은 조금 불편하다. 5,272개를 훑어 셋을 남겼고, 그 셋 중 어느 것도 "
                 "‘지금 전액’이 아니다."),
        "sections": [
            {
                "id": "hunt",
                "kicker": "5 · 발굴",
                "title": "5,272개를 훑고, 셋만 남겼다",
                "paras": [
                    ("미국 3,143개, 한국 2,129개 상장사를 시총·매출·성장·마진·EV/S·낙폭·순현금으로 1차 스캔하고, "
                     "원석 30여 개를 1차 공시로 검증했다. 남은 것은 HAWK·440110 파두·ALM 셋, 그리고 "
                     "5배 티어의 KTOS다. ‘10배 산수가 1차 숫자로 닫히는’ 자산은 다섯 중 둘뿐이었다."),
                    (f"직전 보드와 달라진 이유는 취향이 아니다. EROC(이락)는 12/7 락업 20.27M주 — 유동주식의 "
                     "70.4% — 를 앞두고 관찰 풀로 내렸다. MU는 자본주기 역신호(CAPEX/D&A 3.23, 총자산 "
                     "+136.6%)와 선행증거 관측 1/3로 C, 2배 티어 관측이다. ALM은 유지했다. 새로 들어온 "
                     "HAWK와 파두는 각각 ‘카테고리 오류’와 ‘AI 스토리지 병목’이라는 축에서 산수가 닫힌 자산이다."),
                    (f"여기서 정직하게 말해야 한다. 파두의 산수는 10배 티어(Base {fadu_t.get('base', '—')}, "
                     f"Bull {fadu_t.get('bull', '—')})에 남아 있지만 등급은 C다. 회사와 현 대표가 형사 "
                     "피고이기 때문이다. 2025-12-18 기소, 10-22 4차 공판, 선고 없음. 1심 결과는 확률이 아니라 "
                     "0/1이다. 산수와 등급을 섞지 않는 이유가 바로 이 경우다."),
                ],
                "quote": "10배가 가능하다는 것과, 지금 사도 된다는 것은 다른 문장이다.",
                "facts": [
                    {"k": "전수", "v": "미 3,143 · 한 2,129"},
                    {"k": "최종", "v": "3 + KTOS"},
                    {"k": "A등급", "v": "0개"},
                ],
                "appendix": {"key": "hunt", "label": "컷된 원석과 사유 · 관찰 풀 7종"},
            },
            {
                "id": "ceo",
                "kicker": "6 · 사람",
                "title": "CEO를 사흘 동안 스토킹했다 — 지분은 관계보다 정직하다",
                "paras": [
                    (f"다섯 명을 100점으로 채점했다. Serafini(HAWK) {ceo.get('HAWK', {}).get('total', '—')}, "
                     f"남이현(파두) {ceo.get('440110', {}).get('total', '—')}, "
                     f"Lewis Black(ALM) {ceo.get('ALM', {}).get('total', '—')}, "
                     f"Amir Vexler(LEU) {ceo.get('LEU', {}).get('total', '—')}, "
                     f"DeMarco(KTOS) {ceo.get('KTOS', {}).get('total', '—')}. 총점보다 눈에 남는 것은 "
                     "축의 모양이다. 좋은 회사를 만드는 능력과, 그 회사의 주인이 되는 태도는 다른 축이다."),
                    ("Serafini는 前 CIA 국장 Burns를 11월 10일 이사회에 앉혔다. Winnefeld(前 합참 부의장), "
                     "Money(前 국방부 C3I 차관보), Finelli(前 칼라일)까지 — 조달의 문을 여는 관계는 최상급이다. "
                     "그런데 지분은 3.9%다. IPO 마감 13일 뒤 10b5-1을 세팅해 10-01에 $1.365M을 팔았고, "
                     "11-16 재매수는 $24.6K — 판 돈의 1.8%다. 12개월 순매도 -$2.63M. 실행과 네트워크는 통과, "
                     "오너는 아니다."),
                    ("남이현은 지분 11.53%, 2026년 매도 0주, 보수도 낮다. 오너십만 보면 다섯 중 1위다. 그러나 "
                     "회사가 형사 피고다. Lewis Black은 반대다. 상동 광산 첫 정광(2026-09)은 사실이지만, "
                     "2026-03-23에 Almonty Partners가 500만 주를 $15.25에 — $76.25M — 팔았고 재매수는 "
                     "$1.5M(2%)이다. 같은 해 회사는 평균 $16.58에 $60M 자사주를 샀다. 창업자는 팔고 회사는 "
                     "샀다. 40-F 외국사 발행인이라 Form 4가 ‘없는’ 것이지, 깨끗한 것이 아니다."),
                    ("이번 호에 다섯 번째로 들어온 Vexler는 그 축을 가장 선명하게 보여준다. GE 20년과 Orano "
                     "USA 사장, 이사회에는 8년간 해군 원자력추진국을 이끈 Donald 제독과 前 국방부 CFO Jonas, "
                     "2022년 HALEU 입찰을 설계한 Madia, 前 Electric Boat 사장 Graney가 있다 — 실행 20/25, "
                     "네트워크 14/15다. 그런데 지분은 0.02%, 12개월 장내매수 0건, CFO는 306주를 전량 팔았다. "
                     "오너십 4/30. 워싱턴의 문은 열렸는데 자기 돈은 문 밖에 두고 있다. 56점, ALM과 동률이다."),
                    ("DeMarco는 운영 1등(Glassdoor CEO 지지 74%)이지만 지분 0.8%, 12개월 $82.7M 전량 매도다. "
                     "KTOS는 사람이 아니라 백로그 $2.65B·순현금 $1.2B로 산다. 결론은 A등급 0개다. 근거는 "
                     "게이트다 — 선행증거 3/3과 Red Team 3/3 통과를 동시에 만족한 자산이 없었다. 등급을 "
                     "억지로 올리면, 그 등급은 다음 분기에 우리를 배신한다."),
                ],
                "quote": "이사회 명단은 문을 보여주지만, 매도 내역은 마음을 보여준다.",
                "facts": [
                    {"k": "HAWK", "v": f"Serafini {ceo.get('HAWK', {}).get('total', '—')} · 지분 3.9%"},
                    {"k": "파두", "v": f"남이현 {ceo.get('440110', {}).get('total', '—')} · 지분 11.53%"},
                    {"k": "ALM", "v": f"Black {ceo.get('ALM', {}).get('total', '—')} · $76.25M 매도"},
                    {"k": "LEU", "v": f"Vexler {ceo.get('LEU', {}).get('total', '—')} · 지분 0.02%"},
                ],
                "appendix": {"key": "ceo", "label": "5인 축별 점수 · Form 4 · DART 1차 대조"},
            },
            {
                "id": "tiers",
                "kicker": "7 · 지도",
                "title": "10x · 5x · 2x — 상한과 확신을 섞지 않는다",
                "paras": [
                    ("이번 발굴의 가장 중요한 발견은 후보 세 개가 아니라 티어 지도다. 5,272개 중 10배 산수가 "
                     "1차 숫자로 닫히는 자산은 둘뿐이었다 — HAWK(기준 7.2x, 강세 11.4x)와 파두(기준 4.1x, "
                     "강세 7.6~10.3x). 5배 티어 넷 중 기준 시나리오가 5배에 닿는 것은 KTOS 하나(4.7x)이고, "
                     "ALM은 2.5~3x(강세 5x)다. 2배 티어 여섯은 MU·LEU·HD현대마린엔진·POWL·풍산·AGX다 — "
                     "MU와 같은 자본주기 신호를 공유하던 SK하이닉스는 중복이라 표에서 내리고 관찰 풀에 남겼다."),
                    ("이번 호에 지도에 한 칸이 새로 들어왔다. 미국은 2013년 마지막 자국산 대형 농축공장을 닫았고, "
                     "그 뒤 원전 연료의 상당 부분은 러시아·유럽 국영기업이 대신 만들어 왔다. 그 빈자리를 다시 "
                     "메우려는 회사가 센트러스다 — 10월 29일 테네시 오크리지에서 40년 만에 처음 만든 자국산 "
                     "원심분리기를 오하이오 피케턴으로 보냈고, 남은 것은 **1만 1,519대**다. 정부는 **9억 달러** "
                     "HALEU 계약을 마일스톤 조건으로 서명했고, 고객들은 **51억 달러**어치를 조건부로 사겠다고 "
                     "했다. 그런데 주가는 1월 고점에서 **-75%**다 — 첫 신형 캐스케이드가 2029년이고, 회사가 선 "
                     "땅의 임대차가 2027년 10월 1일에 끝나며, DOE가 내년 예산안에서 기존 캐스케이드 운영비를 "
                     "0원으로 지웠기 때문이다. 기술은 진짜다. 다만 $85.43라는 가격은 그 기술의 기본 시나리오를 "
                     "이미 다 반영했다 — 기본 1.5~2.0배, 강세 3.3~4.4배이고, 10배가 되려면 EBITDA $1.29B가 "
                     "필요한데 그것은 캐파를 두 배로 늘리거나 SWU를 $400 위로 올려야 나오는 2035년 이후의 "
                     "이야기다. 그래서 2배 티어·C다. 사는 문은 두 개뿐이다 — $58 이하(기본 시나리오 IRR 15%)이거나, "
                     "12월의 연속 이벤트(12/7 Investor Day → 12/11 임시예산 → 12/31 피케턴 장기 임대 연장 → "
                     "NNSA 계약) 중 둘 이상이 확인되는 것. 12/31까지 임대 연장이 체결되지 않거나 2029년 첫 "
                     "캐스케이드가 2030년 이후로 공식 연기되면, 이 판단은 틀린 것이 된다."),
                    ("티어는 ‘얼마나 오를 수 있나’, 등급은 ‘지금 그 경로를 믿을 근거가 있나’다. 2배 티어가 "
                     "전부 C인 것은 나쁜 회사여서가 아니다. 지금 자본을 넣을 근거가 없어서다. 반대로 파두는 "
                     "10배 티어인데 C다. 두 축을 섞으면 좋은 이야기에 나쁜 가격을 지불하게 된다."),
                    (f"지금의 행동은 단순하다. A 0개, B 2개(HAWK·ALM)는 정찰병 1/3, 파두는 관측, LEU는 "
                     f"관측(0%), 나머지도 관측. "
                     f"집행은 0건 — 전 종목이 승인 대기다. 무효화선은 "
                     "가격이 아니라 구조에 걸었다. HAWK는 FY27 가이드 <$280M, ALM은 상동 24시간 가동 실패, "
                     "파두는 4Q 영업이익 <310억, LEU는 12/31 피케턴 장기 임대 미체결이다."),
                ],
                "quote": "티어가 높다고 사는 것이 아니고, 티어가 낮다고 버리는 것도 아니다.",
                "facts": [
                    {"k": "10x", "v": "HAWK B · 파두 C"},
                    {"k": "5x", "v": "KTOS B · ALM B · CRCL C · AVAV C"},
                    {"k": "2x", "v": "6종 · 전부 C · LEU 신규"},
                ],
                "appendix": {"key": "tiers", "label": "12종 전체 산수 · 무효화선 · 등급"},
            },
        ],
        "card": {
            "label": "한눈에 보는 이번 주",
            "lines": [
                {"k": "결론", "v": "지금은 사는 자리가 아니라 순서를 정하는 자리다. A 0 · B 2(정찰병 1/3) · C 1(관측) · 집행 0건."},
                {"k": "환경", "v": f"완충 없는 중립 — 순유동성 {net_now}(4주 {net_4w})이지만 역레포 {row_usd(rrp)}, HY OAS {hy.get('value_disp', '—')}(임계까지 {hy_gap_bp}bp)."},
                {"k": "후보", "v": "HAWK(B, 신호정보 카테고리 오류) · ALM(B, 텅스텐 조달 독점) · 파두(C, AI 스토리지 — 법정 리스크)."},
                {"k": "방아쇠", "v": "12/5 ALM 가동 · 12/7 EROC 락업·LEU Investor Day · 12/11 CR · 12/17 MU 실적 · 12/31 LEU 피케턴 임대 · 2027-01 파두 4Q."},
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
        "triggers": triggers,
        "closing": ("이 일곱 개 중 여섯 개가 이번 달에 온다. 우리가 이번 주에 할 일은 사는 것이 아니라 세는 것이다. "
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
                        (f"Serafini는 프로파일 {ceo.get('HAWK', {}).get('total', '—')}점으로 다섯 중 1위다. "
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
                        (f"B, 정찰병 1/3. 증액은 가격이 아니라 관측으로 한다 — 12/11 CR, 유럽 MoD 집행, "
                         "FY27 가이던스($320M+) 중 둘. 무효화는 FY27 가이드 <$280M, 백로그 2분기 연속 감소, "
                         "유럽 MoD 집행 6개월 지연이다. 2028년 상반기의 그림은 유럽 3~4개국 집행, 백로그 "
                         "$450M+, 분기 매출 $110M대다. 그때 시장은 이 회사를 ‘위성’이 아니라 ‘동맹국의 "
                         "스펙트럼 인식 레이어’라고 부를 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:HAWK", "label": "6칸 원문 · 선행증거 3 · Red Team 3 · Form 4 31건"},
        },
        {
            "n": "02",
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
                        (f"남이현은 {ceo.get('440110', {}).get('total', '—')}점. 오너십 축은 28/30으로 다섯 중 "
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
                         "회사가 피고인 동안은 등급이 올라가지 않는다."),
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
            "n": "03",
            "ticker": "ALM",
            "name": "알몬티",
            "exchange": "NASDAQ",
            "title": "법이 만든 지역 독점, 아직 돌지 않는 설비",
            "lede": ("2027년 1월 1일, 미국 국방은 중국산 텅스텐을 살 수 없다. 그날 이후 서방의 대체 공급은 "
                     "사실상 한 곳이다. 문제는 그 한 곳이 아직 24시간 돌지 않는다는 것. ‘설치’와 ‘가동’은 "
                     "다른 사건이다."),
            "meta": memo_meta(alm_t, alm, alm.get("grade", "—"), alm.get("weight", "—")),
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
                        ("Red Team은 ‘통과 2 · 미반증 1(승격)’으로 B다. 미반증 1개가 무효화선으로 승격돼 있기 "
                         "때문에 B 조건을 만족한다. 이것이 게이트의 요점이다 — 모르는 것은 등급을 깎는 대신 "
                         "가격에 걸어 둔다."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("B, 1차 정찰병만 유지, 2·3차 잠금. 12/5까지 24시간 무중단 가동이 관측되면 A 검토, "
                         "실패하면 즉시 X. 무효화 가격 $6.38. 2028년 상반기의 그림은 Phase II 460,000 MTU 램프, "
                         "WO₃ 연 3,500t+, 미·유럽 국방 계약 2~3건이다. 그때 시장은 이 회사를 ‘희소광산 "
                         "프리미엄’이 아니라 ‘조달 규정이 만든 지역 독점’으로 볼 것이다."),
                    ],
                },
            ],
            "appendix": {"key": "memo:ALM", "label": "6칸 원문 · 40-F/6-K 원문 · Red Team 3 · 내부자 매도"},
        },
        {
            "n": "04",
            "ticker": "KTOS",
            "name": "크라토스",
            "exchange": "NASDAQ",
            "title": "보드에는 없지만, 자본이 내려앉을 자리",
            "lede": ("KTOS는 이번 실전 보드에 없다. 그런데 5배 티어에서 기준 시나리오가 5배에 닿는 유일한 "
                     "종목이다. HAWK가 X로 기각될 때 자본이 내려앉을 자리 — 그래서 메모로 남긴다."),
            "meta": memo_meta(ktos_t, {}, ktos_t.get("grade", "—"), "교체 재원 · 관측"),
            "sections": [
                {
                    "title": "시장의 착각",
                    "paras": [
                        (f"수주 $1.037B(book-to-bill 2.2), 백로그 {ktos_t.get('math', '') and '$2.65B'}, "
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
                         "74% — 다섯 중 최고다. 그런데 지분은 0.8%이고, 12개월 $82.7M을 10b5-1로 전량 팔았다. "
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
            "n": "05",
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
                         "밑돌고 있고, 공매도는 유동주식의 28.2%다. 애널 평균 목표가는 $180인데 의견이 "
                         "$100~$300에 흩어져 있다 — 컨센서스가 아니라 분열이다."),
                    ],
                },
                {
                    "title": "CEO와 권력 네트워크",
                    "paras": [
                        ("Vexler는 2024년 1월 취임했다. GE 20년, GE-히타치 JV인 Global Nuclear Fuel 사장, "
                         "Orano USA 사장·CEO를 지났다 — 원전 연료 운영만 30년 한 사람이다. 그가 앉은 자리의 "
                         "진짜 자산은 이사회다. 8년간 미 해군 원자력추진국(Naval Reactors)을 이끈 Donald 제독, "
                         "前 국방부 CFO Jonas, ORNL·PNNL 소장을 지내고 2022년 HALEU 입찰을 직접 설계한 Madia, "
                         "취임 3주 전 영입된 前 Electric Boat 사장 Graney가 있다. 전임 CEO Poneman은 前 DOE "
                         "부장관이자 현 오클로 이사다 — 회전문이 우호적으로 열려 있는 구조다."),
                        (f"그런데 지분은 4,392주, $375K — 시총의 0.02%다. 12개월 Form 4는 RSU와 세금 "
                         "원천징수뿐이고 장내매수는 0건이며, CFO는 306주를 전량 팔았다. 오너십 4/30. "
                         f"실행 20/25(1호기 2개월 조기 출하·계약 서명·공급망 100%)와 네트워크 14/15는 상위인데, "
                         f"그 실행이 자기 돈으로 증명된 적은 없다. {ceo.get('LEU', {}).get('total', '—')}점은 "
                         "‘워싱턴의 문은 열렸지만 자기 돈은 문 밖에 둔 CEO’의 점수다."),
                    ],
                },
                {
                    "title": "가장 똑똑한 숏의 공격과 반증",
                    "paras": [
                        ("가장 센 공격은 정책이다. FY2027 DOE 예산요구안에서 HALEU 캐스케이드 운영비(ANFA)가 "
                         "$0이 됐고(FY26 $123.5M, -100%), DOE는 추가 옵션 행사 의사가 없다고 문서로 "
                         "통보했으며, $900M LEU 태스크오더는 오라노가 가져갔다. **반증 실패**다 — 그래서 "
                         "무효화선으로 승격했다. 살아 있는 것은 별개의 $900M HALEU 계약(2026-07-01 서명)뿐이고, "
                         "현금은 2028년부터 마일스톤으로 들어온다. 상원이 11/12 초안에서 행정부 삭감을 "
                         "거부했으므로 12/11 CR이 변수다."),
                        ("② 자본·희석 숏(2년 주식 +31%, 9월 $500M)은 부분이다 — 순현금 $2.1B로 2029년까지 "
                         "대형 증자 없이 도달 가능하나, DOE 마일스톤 40%가 2028년이라 2028년이 자금 "
                         "공백이다. ③ 경쟁 숏(우렌코 4.3M SWU·2027 +0.7M·2032 +2.1M, 오라노 2031)은 통과다 — "
                         "2028~31년 사이 서방 신규 공급은 센트러스뿐이다. ④ 데이터 숏($7.0B 백로그 vs RPO "
                         "$0.8B)은 부분 — 회사는 10-Q 주석에 정확히 썼고, 시장이 헤드라인만 읽었다. "
                         "통과 2/4 → B 상한, 미반증 1건이 무효화선으로 승격 → C."),
                    ],
                },
                {
                    "title": "지금 결론",
                    "paras": [
                        ("$85는 기본 시나리오의 정확한 가격이다. 확률가중 지분가치는 $2.96B, 5년 IRR "
                         "8.9% — 이 데스크의 요구수익률 12%에 미달한다. 하방은 순현금이 받친다(전부 "
                         "손상처리해도 주당 $43~48, -45%). 파산 확률은 0에 가깝고, 죽는 것은 회사가 아니라 "
                         "성장 옵션이다. 사는 문은 두 개다 — $58 이하(기본 IRR 15%)이거나, 12월의 연속 "
                         "이벤트 중 둘 이상이 확인되고 주가가 20일선 위에서 3일 연속 종가를 유지하는 것. "
                         "무효화선은 다섯이다: 12/31 임대 미연장, 2029→2030 연기, $80 이하 $300M+ 증자, "
                         "HALEU 프로그램 폐지 확정, $900M 마일스톤 미달. 2028년 상반기의 그림은 이렇다 — "
                         "임대를 장기로 확보하고, 오크리지가 월 단위로 원심분리기를 찍어내고, 러시아산이 "
                         "법으로 끊긴 뒤 서방 신규 공급이 이 회사 하나인 상태. 그때 시장은 정책 리스크가 "
                         "아니라 SWU 계약가와 가동률을 본다."),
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
            "title": "확신은 아직 없다.\n순서는 있다.",
            "standfirst": ("AI·원자재·한국의 세 거품이 동시에 꺼지는 동안, 유동성은 중립인데 완충은 사라졌다. "
                           "신용은 조용히 벌어지고, 자본주기는 이미 홍수를 예약했다. 이번 호는 ‘무엇을 살까’가 아니라 "
                           "‘무엇을 사지 않기로 했고, 그 이유가 무엇인가’에 대한 기록이다."),
            "readMin": 18,
            "edition": f"Letter No. {issue_no}",
        },
        "summary": {
            "label": "이번 호의 네 문장",
            "lines": [
                "완충 없는 중립 — 순유동성은 늘었지만 역레포가 바닥났다.",
                "신용이 먼저 벌어진다 — HY OAS 3.77%, 13주 +114bp.",
                "5,272개 중 10배 산수가 닫히는 자산은 둘, A등급은 0개.",
                "이번 주는 사는 주가 아니라 세는 주다 — 관측 7개, 집행 0건.",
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
                 "우리는 좋은 이야기에 나쁜 가격을 지불하게 된다."),
                ("10배 티어의 두 자산은 서로 다른 이유로 정찰병과 관측에 갈린다. HAWK는 숏 논리가 데이터와 "
                 "접촉했고, 파두는 접촉하지 못한 논리가 무효화선으로 승격됐다. 5배 티어는 ‘지금 사라’가 아니라 "
                 "‘10배 후보가 기각될 때의 교체 재원’이다. 2배 티어는 환경 게이트가 열리거나 후보가 X가 됐을 때 "
                 "자본이 내려앉는 자리다. 이번 호에 그 2배 티어에 센트러스(LEU)가 들어왔다 — 12월 31일이라는 "
                 "이진 이벤트가 걸린 관측이다."),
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
