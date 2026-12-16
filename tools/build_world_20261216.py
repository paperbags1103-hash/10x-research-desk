import json, re

SRC = 'research/frontier-tech-lab/reports/2026-12-16-dry-dock-gate.md'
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

new = {
    "no": "00",
    "kicker": "오늘의 데일리 호 · 2026-12-16",
    "title": "물을 빼는 값 — 12월 9일 미국은 배 12척을 승인했다. 그 배를 꺼낼 구덩이 하나는 1942년에 팠다",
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
    "12월 9일 미 상·하원은 2027 회계연도 국방수용법에서 함정 건조에 599억 달러를 넣기로 합의했다. 배 12척이다. "
    "그런데 잠수함은 사는 것으로 끝나지 않는다. 18개월 작전하고 24~36개월 정비를 받아야 하는데, 그 정비는 물을 뺀 구덩이(그레이빙 독) 안에서만 된다. "
    "지난 10년간 미 해군이 공격잠수함 정비를 제때 끝낸 비율은 11%였다. 2026~2030년에는 잠수함 15척이 그 구덩이를 기다리며 부두에 묶인다. 대기 비용만 31억 달러다. "
    "그래서 지금 돈이 고이는 자리는 배가 아니라 물을 빼는 구덩이다. 미국은 그 구덩이를 다시 파는 데 2,000억 달러 넘게 쓸 예정이고, 새 독을 파려는 회사는 10억 달러짜리 보증서를 먼저 내야 한다."
)

d["meta"] = [
    "기준 2026-12-16 12:30 KST · 1차 문서는 FY2027 국방수용법 상·하원 합의안(2026-12-08 배포 — 함정건조 599억 달러·전투함 12척)과 대통령 각서 「Rebuilding the United States Navy and America's Shipbuilding Industrial Base」(2026-08-13, DCPD-202600538, 제5 공공조선소 120일·신규 독 최대 3개·부품수리센터 90일)",
    "감사·공고 GAO-26-107830(2026-09-25, SIOP 2,000억 달러 초과·50년 이상, 독 3개 217억 달러) · GAO-26-109256(2026-08-27, 잠수함 정비 정시 11%, 지연 6,494일, 대기 8,906일, 2026~2030년 15척·14,000일·31억 달러) · NAVFAC N4425526R0005(2026-09-14, 드라이독 MACC 최대 150억 달러·10년, 단일 10억·합계 30억 달러 본드)",
    "강제 달력 08-13 각서 · 09-14 MACC 공고 · 09-25 GAO · 12-08 NDAA 합의안 · 12-09 함정건조 계정 합의 · 12-10 외국 건조 예외권 유지 · 12-11 제5 조선소 계획 기한 · 12-15 삼성중공업 MSRA · 2026-12 MACC 제안서 · 2027-06 MACC 낙찰 · 2028-06 1호 해양 패키지 착공",
    "성격 종목 추천 아님 · 집행 0건 · 공개용 리서치",
]

d["figures"] = [
    {"v": "11%", "u": "공격잠수함 정비 정시 완료율 (FY2016~2025)", "k": "10년간 지연 6,494일, 작전 불가 대기 8,906일, 잃은 작전 15,000일 이상. 배를 안 사서가 아니라 꺼낼 구덩이가 없어서다"},
    {"v": "15척 · 14,000일", "u": "2030년까지 독을 기다릴 잠수함 (2026~2030)", "k": "퇴역 잠수함의 원자로 연료를 뺄 독이 없어 부두에 묶인다. 그 비용 31억 달러"},
    {"v": "2,000억 달러", "u": "공공조선소 4곳 재건 비용 (GAO 2026-09)", "k": "2018년 견적 210억 달러의 약 10배. 기간 50년 이상, 마지막 사업은 2080년 이후 완공"},
    {"v": "10억 달러", "u": "새 드라이독 입찰에 필요한 단일 프로젝트 본드", "k": "합계 30억 달러. 150억 달러·10년 사업에 5개 팀만 들어온다 — 병목이 콘크리트가 아니라 보증서에서 갈린다"},
]

d["lede"] = [
    "**먼저 결론부터. 미국은 배를 사는 돈을 먼저 승인했다.** 12월 9일 상·하원은 2027 회계연도 국방수용법에서 함정 건조에 599억 달러를 넣기로 합의했다. 배 12척, 그중 잠수함 3척이다. 그런데 잠수함은 사는 것으로 끝나지 않는다. 18개월 작전하고 24~36개월 정비를 받아야 하고, 그 정비는 물을 뺀 구덩이 안에서만 된다.",
    "**그 구덩이는 나라에 네 곳뿐이다.** 포드급 항모가 들어갈 크기의 독은 하나도 없고, 버지니아급 잠수함이 너무 길어서 못 들어가는 독도 있다. 지난 10년간 공격잠수함 정비를 제때 끝낸 비율은 11%였다. 2026~2030년에는 잠수함 15척이 그 구덩이를 기다리며 부두에 묶인다. 값이 붙는 자리는 배를 만드는 곳이 아니라 배를 꺼내는 곳이다.",
]

d["colophon"] = (
    "1차 문서: FY2027 국방수용법 상·하원 합의안(2026-12-08 배포) 및 하원 군사위 소수파 요약(2026-12-08, 함정건조 599억 달러·알레이버크 1척 추가 19억·잠수함 인력 파이프라인 7,000만 달러) · "
    "대통령 각서 「Rebuilding the United States Navy and America's Shipbuilding Industrial Base」(2026-08-13, DCPD-202600538 — 제5 공공조선소 120일 계획, 신규 드라이독 최대 3개, 태평양 입지, 민관협력 금융 / 부품수리센터 90일 계획, 5개 함급 각 1세트 예비 / NAVSEA 개혁 / 핀란드 모델) · "
    "GAO-26-107830 「Naval Shipyards」(2026-09-25 — SIOP 2,000억 달러 초과·50년 이상, 마지막 사업 2080년 이후, 독 3개 217억 달러, 포츠머스 24.6억·펄하버 44.7억·퓨젯사운드 착공 2030년, 자재값 콘크리트 +29%·철강 +116%·디젤 +148%) · "
    "GAO-26-109256 「Navy Readiness: Actions Needed to Address Costly Attack Submarine Maintenance Challenges」(2026-08-27, 기밀판 2026-07-16 — 정시 완료 11%, 지연 3,040일+3,454일, 평균 정비 744→809일, 정전 대기 8,906일, 2026~2030년 15척·14,000일·31억 달러, 잠수함 44척) · "
    "미 해군 「2026 Shipbuilding Plan」(2026-05-11 — 291척/법정 355척, 2040년 355척·2054년 387척, 분산 건조 10%→50%) · NAVFAC 사전공고 N4425526R0005(2026-09-14 — 멀티미션 드라이독 MACC, 최대 150억 달러·10년, 약 5개 IDIQ, 작업지시 20~60억 달러, 단일 10억·합계 30억 달러 본드) · 국방부 계약공고(2023-03-10, 펄하버 독5 2,839,880,250달러) · "
    "기업: HD현대–키윗 합작법인 계약(2026-10-22, 2027년 착공·2029년 가동) · 한화 필리조선소 인수(2024-12-19, 1억 달러)·필라델피아 47.5에이커 임대(2026-09-22) · 삼성중공업 미 해군 MSRA(2026-12-15) · 한화오션·HD현대중공업 MSRA(2024-07) 및 2026년 미 해군 MRO 수주 10건. "
    "보도·분석: USNI News(2026-12-09·09-01·05-11) · Breaking Defense(2026-09-25·08-17·12-14) · Inside Defense(2026-12-09) · ENR(2026-09-25·2023-03-14) · WorkBoat(2026-06-18·09-10) · Maritime Executive(2026-12-10) · The New Arsenal(2026-10-09·12-01) · American Trades Index(2026-11-20) · 이투데이(2026-12-14) · 연합뉴스(2026-12-15) · KIMA 이슈브리프(2026-08-28). "
    "이전 호: 2026-12-15 아무도 첫 주문을 넣지 않는다 · 12-14 조립의 몫은 16센트 · 12-13 악수 뒤의 두 자물쇠 · 12-12 주인이 바뀌었다 · 12-11 예외 목록이 예산이다. "
    "종목 추천이 아니며 실전 집행·외부 발신 없음."
)

json.dump(d, open(PATH_, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("sections", len(d["sections"]), [s["no"] for s in d["sections"]])
print("blocks in 00:", len(blocks), [b["t"] for b in blocks][:20])
