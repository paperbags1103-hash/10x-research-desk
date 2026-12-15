import json, os, re

SRC = 'research/frontier-tech-lab/reports/2026-12-15-compute-border.md'
PATH_ = 'research/investment-desk-web/data/world.json'

lines = open(SRC, encoding='utf-8').read().split('\n')

start = next(i for i, l in enumerate(lines) if l.startswith('## 0. 세 줄'))
body = lines[start:]

blocks = []
def p(v): blocks.append({"t": "p", "v": v})
def h(v): blocks.append({"t": "h", "v": v})
def pull(v): blocks.append({"t": "pull", "v": v})
def table(cols, rows): blocks.append({"t": "table", "cols": cols, "rows": rows})

i = 0
CIRC = {'1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'}
while i < len(body):
    l = body[i].rstrip()
    if not l.strip():
        i += 1; continue
    if l.startswith('---'):
        i += 1; continue
    if l.startswith('#### '):
        h(l[5:].strip()); i += 1; continue
    if l.startswith('### '):
        h(l[4:].strip()); i += 1; continue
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
    while i < len(body) and body[i].strip() and not body[i].lstrip().startswith(('#', '|', '>', '- ')) and not re.match(r'^\d\.\s', body[i]):
        buf.append(body[i].strip()); i += 1
    p(' '.join(buf))

d = json.load(open(PATH_, encoding='utf-8'))

new = {
    "no": "00",
    "kicker": "오늘의 데일리 호 · 2026-12-15",
    "title": "1밀리초의 국경 — 12월 1일, 미국은 '빌려 쓰는 연산'에 유예가 없다고 못 박았다",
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

d["dek"] = ("11월 19일부터 미국은 칩을 보내는 것만 수출로 치지 않는다. 외국 데이터센터가 중국·마카오에 본사를 둔 회사에 12,000,000 TPP를 넘게 연산을 빌려주면, "
            "그 데이터센터에 칩을 보낸 회사가 수출 허가를 받아야 한다. 칩이 국경을 넘지 않아도 국경을 넘은 것이 된다. "
            "12월 1일 미국 상무부 산업안보국은 이 규칙에 유예가 없다고 적었다. 11월 19일 전부터 이미 빌려주던 곳만 2027년 2월 17일까지 예외를 신청할 수 있다. "
            "그래서 지금 가장 비싼 것은 GPU가 아니라 '이 칩이 어디에 있고, 최종 소유주가 누구인지'를 적은 기록이다. "
            "12월 8일에는 가짜 서버로 감사를 통과한 사람들이 기소됐고, 12월 10일에는 그 기록을 법으로 만들려던 시도가 하원에서 197 대 224로 멈췄다.")

d["meta"] = [
    "기준 2026-12-15 12:30 KST · 1차 문서는 BIS 임시최종규칙 「Addressing Remote Access to Advanced Semiconductors」(RIN 0694-AK50, 91 FR 74970~74999, 2026-11-19 게재·시행, 의견 마감 2027-01-19)와 BIS FAQ(2026-12-01) 및 뉴욕남부지검 추가기소(26 Cr. 100, 2026-12-08)",
    "강제 달력 2026-11-19 규칙 발효 · 12-01 FAQ(새 사업 유예 없음) · 12-08 기소·국방수권법 발의 · 12-10 하원 규칙 부결 197-224 · 12-12 임시예산 서명 · 12-21 적재 화물 예외 종료 · 2027-01-03 119대 의회 종료 · 2027-01-19 의견 마감 · 2027-02-17 90일 기한 · 2027-03-19 임시예산 만료",
    "기업·해외 NVIDIA 보도자료 2026-11-30(Fleet Intelligence 의무화, 데이터센터 GPU 10만 장 이상) · 젠슨 황 하원 제출 진술 2026-12-10(시스템 소유권 유지·최종 사용자 공개) · NVIDIA 10-Q 2026-12-09 · EU 집행위 수출통제 포럼(원격 접근 가이드라인 2027년 상반기)",
    "성격 종목 추천 아님 · 집행 0건 · 공개용 리서치",
]

d["figures"] = [
    {"v": "12,000,000 TPP", "u": "원격 접근 규제의 임계(aggregate TPP)",
        "k": "H100급 약 758장, B200급 약 334장에 해당한다는 계산. 작은 시설도 걸린다 — 큰 클러스터의 일부면 넘는다"},
    {"v": "1밀리초 = 93마일", "u": "위치를 재는 물리적 한계",
        "k": "핑 응답이 1ms 안에 오면 그 칩은 150km 밖일 수 없다. 국경을 서류가 아니라 빛의 속도로 재는 방식"},
    {"v": "2027-02-17", "u": "이미 빌려주던 곳의 90일 기한",
        "k": "BIS 권고 의견을 받아야 계속할 수 있다. 새로 시작하는 사업에는 유예가 하루도 없다"},
    {"v": "197 : 224", "u": "12월 10일 하원의 규칙 부결",
        "k": "칩 보안 장치를 법으로 만들려던 국방수권법이 표결조차 못 갔다. 시행되는 것은 법이 아니라 규칙이다"},
]

d["lede"] = [
    "**먼저 결론부터. 11월 19일부터 미국은 칩을 보내는 것만 수출로 치지 않는다.** 외국 데이터센터가 중국·마카오에 본사를 둔 회사에 12,000,000 TPP를 넘게 연산을 빌려주면, 그 데이터센터에 칩을 보낸 회사가 수출 허가를 받아야 한다. 칩이 국경을 넘지 않아도 국경을 넘은 것이 된다.",
    "**12월 1일 미국 상무부 산업안보국은 이 규칙에 유예가 없다고 적었다.** 11월 19일 전부터 이미 빌려주던 곳만 2027년 2월 17일까지 예외를 신청할 수 있고, 새로 시작하는 사업은 하루도 없다. 그래서 지금 가장 비싼 것은 GPU가 아니라 '이 칩이 어디에 있고, 최종 소유주가 누구인지'를 적은 기록이다. 국가는 그 기록을 스스로 만들 수 없다고 인정했고, 벤더와 스타트업이 먼저 만들기 시작했다.",
]

d["colophon"] = (
    "1차 문서: BIS 「Addressing Remote Access to Advanced Semiconductors」 임시최종규칙(RIN 0694-AK50, docket 261116-0005, 91 FR 74970~74999, FR Doc. 2026-23529, 2026-11-19 게재·동시 시행, 의견 마감 2027-01-19, 새 §744.24·§742.6(a)(6)(iii)(A)·§743.10, 상업용 추천 시스템 예외 §744.24(b)(2), 모델 가중치 통제 철회 및 2025-01-15 AI 확산 규칙(90 FR 4544) 폐지) · "
    "BIS 「Remote Access Rule Frequently Asked Questions」(2026-12-01 최종 갱신 — 90일 기한 2027-02-17, 새 사업 유예 없음, 적재 화물 예외 2026-12-21, 임계 누적 해석, 자진 신고 지시). "
    "미 법무부·뉴욕남부 연방지검 추가기소(United States v. Liaw, et al., 26 Cr. 100 (ER), 2026-12-08 공개 — 엔비디아 GPU 서버 약 25억 달러 상당 우회, 가짜 서버·통과 회사). "
    "의회: H.R. 11244 FY2027 국방수권법(2026-12-08 발의, Title CIII §§10301~10323 — 칩 보안 장치 1년 내 의무화, §10303(2) 확인 수단, §10304 킬 스위치·지오펜싱 금지, §10306(c) 위치·최종 사용자 기록) · H. Res. 1691 부결(Roll Call 351, 197 대 224, 2026-12-10) · H.R. 1520 임시예산(상원 82 대 14, 2026-12-12 서명, 2027-03-19까지). "
    "기업·해외: NVIDIA 보도자료(2026-11-30, Fleet Intelligence 의무화·데이터센터 GPU 10만 장 이상) · 젠슨 황 미 하원 제출 진술(2026-12-10, 시스템 소유권 유지·정기 현장 점검·최종 사용자 공개) · NVIDIA 10-Q(2026-12-09) · EU 집행위 수출통제 포럼 발언(원격 접근 가이드라인 2027년 상반기). "
    "분석·보도(안테나): Wardlaw Trade Law(12-07) · Arnold & Porter(12-09) · Nagashima Ohno & Tsunematsu(12-09) · Kirkland & Ellis(11월) · Paul, Weiss(11-23) · K&L Gates(12-14) · MIT Technology Review(11-12) · WSJ 계산을 전한 Livemint(12-14) · AP·BBC·NBC·CNBC·Reuters(12-02~12-09). "
    "이전 호: 2026-12-14 조립의 몫은 16센트 · 12-13 악수 뒤의 두 자물쇠 · 12-12 주인이 바뀌었다 · 12-11 예외 목록이 예산이다. "
    "종목 추천이 아니며 실전 집행·외부 발신 없음."
)

json.dump(d, open(PATH_, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("sections", len(d["sections"]), [s["no"] for s in d["sections"]])
print("blocks in 00:", len(blocks),
      {t: sum(1 for b in blocks if b["t"] == t) for t in ("p", "h", "table", "pull")})
