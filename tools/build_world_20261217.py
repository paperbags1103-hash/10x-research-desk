import json, re

SRC = 'research/frontier-tech-lab/reports/2026-12-17-date-sellers.md'
PATH_ = 'research/investment-desk-web/data/world.json'

lines = open(SRC, encoding='utf-8').read().split('\n')
start = next(i for i, l in enumerate(lines) if l.startswith('## 0. 세 줄'))
body = lines[start:]

blocks = []
def p(v): blocks.append({"t": "p", "v": v})
def h(v): blocks.append({"t": "h", "v": v})
def pull(v): blocks.append({"t": "pull", "v": v})
def table(cols, rows): blocks.append({"t": "table", "cols": cols, "rows": rows})
def note(v): blocks.append({"t": "note", "v": v})

CIRC = {'1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'}
i = 0
while i < len(body):
    l = body[i].rstrip()
    if not l.strip():
        i += 1; continue
    if l.startswith('---'):
        i += 1; continue
    if l.startswith('*') and l.endswith('*') and not l.startswith('**'):
        note(l.strip('*').strip()); i += 1; continue
    if l.startswith('## '):
        h(l[3:].strip()); i += 1; continue
    if l.startswith('|'):
        rows = []
        while i < len(body) and body[i].lstrip().startswith('|'):
            rows.append([c.strip() for c in body[i].strip().strip('|').split('|')])
            i += 1
        cols = rows[0]
        data = [r for r in rows[1:] if not all(re.fullmatch(r':?-{2,}:?', c or '-') for c in r)]
        table(cols, data)
        continue
    if l.startswith('> '):
        buf = []
        while i < len(body) and body[i].lstrip().startswith('>'):
            buf.append(body[i].lstrip()[1:].strip()); i += 1
        pull(' '.join(x for x in buf if x)); continue
    m = re.match(r'^(\d)\.\s+(.*)$', l)
    if m:
        p(CIRC[m.group(1)] + ' ' + m.group(2)); i += 1; continue
    if l.startswith('- '):
        buf = [l[2:].strip()]
        i += 1
        while i < len(body) and body[i].startswith('  ') and not body[i].lstrip().startswith('-'):
            buf.append(body[i].strip()); i += 1
        p('· ' + ' '.join(x for x in buf if x)); continue
    buf = [l.strip()]
    i += 1
    while i < len(body) and body[i].strip() and not body[i].lstrip().startswith(('#', '|', '>', '- ')) and not re.match(r'^\d\.\s', body[i]) and not (body[i].startswith('*') and body[i].rstrip().endswith('*') and not body[i].startswith('**')):
        buf.append(body[i].strip()); i += 1
    p(' '.join(buf))

d = json.load(open(PATH_, encoding='utf-8'))

TITLE = "날짜를 파는 자리 — 2027년 여섯 회사는 매출의 54.7%를 설비에 넣는다. 그 돈은 이익이 아니라 채권이고, 채권이 사는 것은 전기가 아니라 날짜다"

new = {
    "no": "00",
    "kicker": "오늘의 데일리 호 · 2026-12-17",
    "title": TITLE,
    "blocks": blocks,
}

secs = d["sections"]
shifted = []
for s in secs:
    s = dict(s)
    s["no"] = f"{int(s['no'])+1:02d}"
    shifted.append(s)
d["sections"] = [new] + shifted

d["dek"] = (
    "2025년 세계 여섯 최대 하이퍼스케일러는 매출의 27.5%를 설비에 넣었다. 2026년 43.5%, 2027년 계획은 1조 4,610억 달러로 매출의 54.7%다. "
    "그런데 그 돈은 이익에서 나오지 않았다. 2026년 9월까지 다섯 회사의 회사채 발행이 2,220억 달러로 장기 미국채 발행의 10%가 넘는다. "
    "채권은 이익을 요구하지 않고 개업일을 요구한다. 그런데 10월 마이크로소프트는 연간 지출 계획을 낮췄다 — 임대 데이터센터가 제때 오지 않아서다. "
    "계통 대기열은 2,061 GW에 중위 61개월, 변압기는 160주, 가스터빈 슬롯은 2032년까지 예약됐다. 그래서 2027년 AI 판에서 가장 비싼 상품은 칩도 전기도 아니라 날짜다."
)

d["meta"] = [
    "기준 2026-12-17 12:30 KST · 공개용 리서치",
    "S&P 글로벌 2026-12-03 — 여섯 회사 설비투자 2025년 4,699억 → 2026년 9,021억 → 2027년 1조 4,610억 달러, 매출 대비 27.5%→43.5%→54.7%",
    "BIS Bulletin 140 (2026-10-27 — 5사 설비투자 미국 GDP의 2.5%, 회사채 2,220억 달러, 임대 약정 1조 2,000억 중 8,200억 미개시)",
    "4사 3분기 실적(2026-10-21~29 — 설비투자 452억·514억·773억·349억 달러, 가이던스 1,700억·1,950~2,050억·2,200억·1,350~1,450억)",
    "LBNL Queued Up 2026 — 대기 2,061 GW, 2025년 철회 750 GW, 완공률 13%, 중위 61개월",
    "LBNL 데이터센터 2025 업데이트 — 2030년 649 TWh·미국 전력 11.8%, 계통 인입 148 GW",
    "Wood Mackenzie 2026 — 변전 변압기 160주, 전력변압기 가격 +77%(2019년 대비)",
    "GE 버노바 2026-11 — 가스터빈 122 GW 계약, 2032년 슬롯 예약, 1kW당 단가 +50%",
    "PJM 2028/2029 용량경매(2026-07-14 — 상한 325달러/MW-day 3회 연속, 부족 6,831 MW)",
    "성격 종목 추천 아님 · 집행 0건",
]

d["figures"] = [
    {"v": "54.7%", "u": "2027년 여섯 회사 설비투자 / 매출 (S&P 글로벌 2026-12-03)", "k": "100을 팔아 55를 설비에 넣는다. 2025년 27.5%에서 두 배. 누적 2025~2030년 8조 달러 초과"},
    {"v": "2,220억 달러", "u": "2026년 9월까지 다섯 회사 회사채 발행", "k": "2024년 200억에서 11배. 장기 미국채 발행의 10% 초과. 장외 SPV·ABS가 750억~1,000억 달러 더 있다"},
    {"v": "61개월", "u": "계통 신청 → 상업운전 중위 소요 (2025년 가동분)", "k": "2015년 36개월, 2008년 22개월. 대기열 2,061 GW 중 연간 처리율 2%. 날짜가 돈이 되는 이유"},
    {"v": "325달러/MW-day", "u": "PJM 용량경매 상한 — 3회 연속 (2028/2029 인도분)", "k": "연 118,625달러/MW. 상한이 없었다면 약 555달러. 데이터센터 부하가 2028년 여름 전망에 21,470 MW"},
]

d["lede"] = [
    "**먼저 결론부터. AI 산업은 2026년에 기술 경쟁에서 설비 금융 경쟁으로 넘어갔다.** 여섯 최대 하이퍼스케일러의 설비투자는 2025년 매출의 27.5%에서 2026년 43.5%, 2027년 54.7%가 된다. 금액으로는 1조 4,610억 달러다. 이 비율은 철도와 통신 붐에서도 오래 유지된 적이 없다.",
    "**그 돈은 이익이 아니라 채권에서 나온다.** 2026년 9월까지 회사채 2,220억 달러, 데이터센터 임대 약정 1조 2,000억 달러 중 8,200억 달러가 아직 개시 전이다. 채권은 개업일을 요구한다. 그런데 계통은 61개월, 변압기는 160주, 터빈 슬롯은 2032년까지 찼다. 돈은 넘치고 날짜가 없다.",
]

d["colophon"] = (
    "1차 문서: S&P 글로벌 「AI and the New Economics of Innovation」(2026-12-03, Martina L. Cheung — 여섯 회사(알파벳·아마존·메타·마이크로소프트·오라클·스페이스X) 설비투자 2025년 4,699억·2026년 9,021억·2027년 1조 4,610억·2028년 1조 7,275억 달러, 설비투자/매출 27.5%→43.5%→54.7%→51.2%, 2025~2030년 누적 8조 달러 초과, 스페이스X는 회사 투자설명서 기반 추정) · "
    "BIS Bulletin 140 「Building AI on credit: structures and spillovers」(2026-10-27, Mathias Drehmann·Egemen Eren — 5사 설비투자 2026년 말 8,000억 달러 초과·미국 GDP 약 2.5%, 회사채 2,220억 달러·장기 미국채 발행의 10% 초과, 장외 구조 750억~1,000억 달러, 무디스 임대 약정 1조 2,000억 달러 중 8,200억 미개시, 하이페리온 273억 달러 A+ 사모채·2029년 개시·4년 초기·최대 20년·16년 잔존가치 보호) · "
    "IESE Insight 「An AI debt wave meets uneven balance-sheet risk」(2026-06-30 — 회사채 2024년 200억 → 2025년 1,090억 달러, 2026년 4.5개월 만에 1,520억, 연간 약 3,000억 전망, 장외 약 650억) · "
    "실적·공시: 마이크로소프트 FY2027 1분기(2026-10-28 — 설비투자 452억 달러(금융리스 포함), 달력 2026년 약 1,700억 달러, 영업현금흐름 580억·현금 설비투자 394억·잉여현금흐름 +186억 달러, Azure +48%·다음 분기 가이드 49~50%, '수요가 공급을 넘는다', 3분의 2가 단기자산) 및 FY2026 10-K(2026-07-29 — 서버·네트워크 2~6년, 감가상각 FY24 152억·FY25 220억·FY26 343억 달러, 서버·네트워크·소프트웨어 총액 2,159억 달러) 및 FY26 4분기 콜(건물 15→25년·금융리스→영업리스) · "
    "알파벳 3분기(2026-10-28 — 설비투자 514억 달러, 2026년 1,950억~2,050억 유지, 2027년 '유의미한 증가' 예고, 잉여현금흐름 -91억 달러) · 아마존 3분기(2026-10-29 — 773억 달러 총액·759억 순액, 2026년 현금 설비투자 약 2,200억 달러, 2027년 '의미 있게 더', 12개월 잉여현금흐름 -424억 달러, '공간·전력·메모리 부족은 2027년에 끝나지 않는다') · 메타 3분기 8-K(2026-10-21 — 349억 달러, 1,350억~1,450억, 잉여현금흐름 -21억 달러) · 오라클 FY2027 2분기(2026-12 — 매출 220.9억 달러 +38%, IaaS 100억 +146%, 수주잔고 6,380억 달러, 잉여현금흐름 -244억 달러) · "
    "구글 I/O 2026(2026-05-19 — 월 3,200조 토큰, 2년 전 9.7조·1년 전 480조, API 분당 190억 토큰, 개발자 850만 명, 12개월간 1조 토큰 초과 고객 375곳, 사내 하루 3조 토큰, 2022년 설비투자 310억 달러) · 앤트로픽 S-1/A(2026-11-10 — 3분기 매출 169.6억, 1~9월 332억, 10월 말 연환산 810억 달러, 연 10만 달러 이상 고객 11,900곳, 마켓플레이스 비중 44%) · 오픈AI(보도 — 9월 말 연환산 약 5백억 달러·11월 말까지 정체, 3분기 매출 약 100억·주식보상 제외 영업손실 약 109억 달러, 주간 사용자 12억 명). "
    "규제·공공: LBNL 「Queued Up 2026」(2026-06 — 대기 2,061 GW, 2025년 철회 750 GW·신규 600 GW, 2000~2020년 신청 용량 완공 13%, 중위 61개월, 연간 처리율 2%) · LBNL 「United States Data Center Energy Usage Report: 2025 Update」(2030년 649 TWh·11.8%, 범위 521~843 TWh, 계통 인입 148 GW·연 17.4 GW) · IEA 「Energy and AI」(415 TWh 2024 → 945 TWh 2030, 계획 데이터센터 약 20% 지연 위험, 송전선 4~8년, 변압기·케이블 대기 3년 만에 2배) · PJM 2028/2029 BRA(2026-07-14 — 325달러/MW-day 3회 연속 상한, 연 118,625달러/MW, 부족 6,831 MW, 상한 없으면 약 555달러) · PJM 시장감시기구 분석(2026-10-30 — 데이터센터 부하 21,470 MW(기존 5,034 MW), 4회 경매 누적 다른 고객 부담 293.7억 달러). "
    "기업·시장: GE 버노바 3분기(2026-11 — 가스터빈 122 GW(연초 83 GW), 연말 130 GW, 2032년 슬롯 예약, 2030년까지 매진·2031년 절반 이상, 생산 연 20 → 24(2028) → 30 GW(2030), 2026년 1kW당 단가 약 +50%, 데이터센터 비중 20%, 총수주잔고 1,970억 달러, 리드타임 약 3년). "
    "보도·분석: Wood Mackenzie(2026-03·05 — 변전 변압기 160주 초과·2023년 약 140주, GSU 144주, 전력변압기 +77%·GSU +45%, 데이터센터가 2030년까지 미국 부하 증가의 68%, 변압기 연 1,500→9,000대) · Data Center Knowledge(2026-05-04) · Utility Dive(2026-07-15) · Gas Turbine World(2026-11-18) · TechCrunch(2026-08-17) · Axios(2026-09-03) · FT·The Information(2026-10) · Bisnow·Forbes(2026-06). "
    "이전 호: 2026-12-16 물을 빼는 값 · 12-15 아무도 첫 주문을 넣지 않는다 · 12-14 조립의 몫은 16센트 · 12-13 악수 뒤의 두 자물쇠 · 12-12 주인이 바뀌었다 · 12-11 예외 목록이 예산이다. "
    "종목 추천이 아니며 실전 집행·외부 발신 없음."
)

json.dump(d, open(PATH_, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("sections", len(d["sections"]), [s["no"] for s in d["sections"]])
print("blocks in 00:", len(blocks), [b["t"] for b in blocks][:24])
