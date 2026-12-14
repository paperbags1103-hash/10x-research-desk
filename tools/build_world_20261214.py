import json, os, re

SRC = 'research/frontier-tech-lab/reports/2026-12-14-tariff-as-contract.md'
PATH_ = 'research/investment-desk-web/data/world.json'

lines = open(SRC, encoding='utf-8').read().split('\n')

# 본문 시작: "## 0. 세 줄" 이후
start = next(i for i, l in enumerate(lines) if l.startswith('## 0. 세 줄'))
body = lines[start:]

blocks = []
def p(v): blocks.append({"t": "p", "v": v})
def h(v): blocks.append({"t": "h", "v": v})
def pull(v): blocks.append({"t": "pull", "v": v})
def table(cols, rows): blocks.append({"t": "table", "cols": cols, "rows": rows})
def note(v): blocks.append({"t": "note", "v": v})

i = 0
CIRC = {'1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'}
while i < len(body):
    l = body[i].rstrip()
    if not l.strip():
        i += 1; continue
    if l.startswith('---'):
        i += 1; continue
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
    # 문단
    buf = [l.strip()]
    i += 1
    while i < len(body) and body[i].strip() and not body[i].lstrip().startswith(('#', '|', '>', '- ')) and not re.match(r'^\d\.\s', body[i]):
        buf.append(body[i].strip()); i += 1
    p(' '.join(buf))

d = json.load(open(PATH_, encoding='utf-8'))

new = {
    "no": "00",
    "kicker": "오늘의 데일리 호 · 2026-12-14",
    "title": "조립의 몫은 16센트 — 12월 8일, 미국은 관세를 '회사별 계약'으로 바꾸고 단계마다 값을 매겼다",
    "blocks": blocks,
}

secs = d["sections"]
old = list(secs[:5])
shifted = []
for s in old[:4]:
    s = dict(s)
    s["no"] = f"{int(s['no'])+1:02d}"
    shifted.append(s)
d["sections"] = [new] + shifted + secs[5:]

d["dek"] = ("12월 4일 0시 1분(미 동부)부터 미국에 들어오는 폴리실리콘·잉곳·웨이퍼·셀·모듈에 최저수입가격이 붙었다 — kg당 21달러, kg당 100달러, W당 0.22달러, W당 0.38달러. 시장가의 3.5배에서 8배다. "
            "값을 낮게 신고하면 차액 전액을 내야 하므로, 이 하한은 관세가 아니라 사실상 금지다. 그래서 12월 8일 미국 상무부는 다른 문을 열었다. 미국에 공장을 짓겠다고 계약한 회사에게만, 자기 물량만큼 0퍼센트를 주는 문이다. "
            "관세율이 이제 품목이 아니라 회사 이름에 붙는다. 그 계약서의 값은 제품 안에 든 것이 무엇인지 재는 능력이 정한다. 오늘 아침 한국 시장은 이 서류를 두 종목으로 번역해 냈다.")
# dek 오타 방지
d["dek"] = d["dek"].replace("美国", "미국")

d["meta"] = [
    "기준 2026-12-14 12:30 KST · 1차 문서는 대통령 포고령 11052(91 FR 51975, 2026-12-04 00:01 ET 발효)와 BIS 통관 세칙(91 FR 79933, FR 2026-24712) 및 현지생산 협약 신청 절차 공고(FR 2026-24863, 2026-12-08)",
    "강제 달력 2026-12-04 하한·15% 발효 · 12-07 통관코드 9903.45.51 신설(12-04 소급) · 12-08 협약 신청 개시 · 12-14~15 G20 마이애미 · 2027-01-06 배터리 232 의견 마감 · 2027-01-10 미중 휴전 만료 · 2029-01-20 착공 기한",
    "시세 2026-12-14 12시 10분 무렵 장중 — 한화솔루션 22,700원(+3.4%) · OCI홀딩스 184,800원(+7.9%) / 상품가 중국 n형 폴리실리콘 35.65위안/kg(SMM 12-10) · PV급 4.71달러/kg(PVinsights 12-09) · 183mm 웨이퍼 0.84위안/장(Mysteel 12-14) · 모듈 수출 0.103~0.108달러/W",
    "성격 종목 추천 아님 · 집행 0건 · 공개용 리서치",
]

d["figures"] = [
    {"v": "$21 vs $4.71", "u": "미국 하한과 시장가 (kg당 폴리실리콘)", "k": "12-04부터 하한이 발효됐다. 4.71달러로 신고하면 16.29달러가 세금으로 붙는다 — 관세가 아니라 사실상 판매 금지다"},
    {"v": "16센트", "u": "셀 하한(0.22)과 모듈 하한(0.38) 사이", "k": "12-08 정부가 단순 조립업체의 마진을 이 폭으로 못 박았다. 셀을 싸게 만들면 그 차액이 전부 자기 것이 된다"},
    {"v": "3.6%", "u": "중국 밖 웨이퍼 능력의 세계 비중", "k": "중국은 웨이퍼 생산 96.9%. 미국 모듈 명목능력은 73GW인데 웨이퍼는 5.3GW — 사슬이 아니라 깔때기다"},
    {"v": "0%", "u": "현지생산 협약을 맺은 회사만 받는 관세율", "k": "9903.45.51. 모듈은 면제 대상이 아니다. 2029-01-20 이전 착공 확약과 반기 감사 보고가 조건이다"},
]

d["lede"] = [
    "**먼저 결론부터. 12월 4일 0시 1분(미 동부)부터 미국에 들어오는 폴리실리콘과 잉곳·웨이퍼·태양광 셀·모듈에는 최저수입가격이 붙었다.** kg당 21달러, kg당 100달러, W당 0.22달러, W당 0.38달러. 시장 가격의 3.5배에서 8배다. 값을 낮게 신고하면 차액 전액을 내야 하므로, 이 하한은 관세가 아니라 사실상의 금지다.",
    "**그래서 12월 8일 미국 상무부는 다른 문을 열었다.** 미국에 공장을 짓겠다고 계약한 회사에게만, 자기 물량만큼 0퍼센트를 주는 문이다. 관세율이 이제 품목이 아니라 회사 이름에 붙는다. 이 글은 그 계약서에 무엇이 적혀 있고, 그 계약서가 앞으로 3~5년 동안 어느 자리를 비싸게 만드는지에 대한 글이다.",
]

d["colophon"] = (
    "1차 문서: 대통령 포고령 11052 「Adjusting Imports of Polysilicon and Its Derivatives Into the United States」(2026-08-06, 91 FR 51975, 연방관보 게재 2026-08-11 FR Doc. 2026-16400 — 최저수입가격 $21/kg·$100/kg·$0.22/W·$0.38/W, 잉곳·파생제품 15%, 2026-12-04 00:01 ET 발효) · "
    "BIS 「Notice of Clarifications to the HTSUS for Duties Imposed by Presidential Proclamation 11052」(91 FR 79933, FR Doc. 2026-24712, 2026-12-07 게재·12-04 소급, 신설 HTSUS 9903.45.51 현지생산 코드, 9903.45.52·53 비폴리실리콘 예외, 9903.05.90 강제노동 301 중복 배제) · "
    "BIS 「Procedures To Apply for Company-Specific Onshoring Agreements To Obtain Tariff Adjustments for Polysilicon and Polysilicon Derivatives Under Proclamation 11052」(FR Doc. 2026-24863, 2026-12-08, 80,146~80,149쪽, docket 261201-0007, 2026-12-08 신청 개시, 2029-01-20 이전 착공, 반기 제3자 감사 보고, 사기 시 소급 추징, 태양광급·반도체급 겸용 우선심사) · "
    "CBP CSMS #70580692(2026-12-03, 하한 미달분 종량세 계산). "
    "시장·기업: OPIS·PVinsights·SMM·Mysteel·InfoLink 가격(2026-12-09~14) · CPIA/IEA PVPS Trends 2026(2025년 생산·능력 점유율) · Wacker Chemie 2025 연차보고서·2026-09-17 자본시장의날 · 한화큐셀 카터스빌 2026년 3분기 가동률 · OCI홀딩스 2026-09-30 공시 · 유진투자증권·IBK투자증권·한화투자증권 코멘트(2026-12-07·11·14). "
    "보도·분석: Bloomberg(2026-12-04)·Reuters(2026-09-04)·KPMG(2026-12-04)·Troutman Pepper Locke(2026-12-09)·SMM(2026-12-09·10)·Mysteel(2026-12-14)·비즈워치(2026-12-11)·토요경제(2026-12-03·05)·Sinolytics(2026-10-29)·뉴스핌·조선비즈·매일경제(2026-12-14). "
    "이전 호: 2026-12-13 악수 뒤의 두 자물쇠 · 12-12 주인이 바뀌었다 · 12-11 예외 목록이 예산이다 · 12-10 정상이 된 고금리. "
    "종목 추천이 아니며 실전 집행·외부 발신 없음."
)

json.dump(d, open(PATH_, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("sections", len(d["sections"]), [s["no"] for s in d["sections"]])
print("blocks in 00:", len(blocks), [b["t"] for b in blocks])
