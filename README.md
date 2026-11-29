# 10X Research Desk — Web (v3.0 · Insight System)

개인 투자 리서치 데스크의 공개 프론트엔드. 빌드 도구 없는 정적 SPA(HTML/CSS/JS)이고,
GitHub Pages(`gh-pages` 브랜치)로 서비스된다.

- **Live:** https://paperbags1103-hash.github.io/10x-research-desk/
- **원천 리서치:** `../investment-desk/` — `STRATEGY.md` v3.0(척추) · `PLAYBOOK.md` v3.0 · `convictions.md` v2 · `decision-journal.md` · `liquidity.md`
- **설계 원본:** `../investment-desk/INSIGHT_SYSTEM_BLUEPRINT.md`

## 구성 (5개 탭 = 시스템 4층 + 장부)

| 탭 | 층 | 내용 | 데이터 |
|---|---|---|---|
| **Thesis** | L0 세계관 | **3대 테제**(물리적 제약·병목·수혜 노드·무효화·남은 시간) + 보류 테제 풀, **세상 읽기 6대 비뉴스 레이더**(예산·법적 마감·유동성 배관·인재 이동·현장·모순), 유동성·신용 계기판, 다음 확인 지점 | `data/thesis.json` |
| **Radar** | L1 원천 | 6개 레이더의 정직한 가동률, **SEC XBRL 실측 자본주기**(6산업 27종목 CAPEX/D&A 시계열·가뭄/정상/점화), 발견 하이라이트(MU 0.99→3.23·ALB 5.00→0.90), SEC 공시 감시 | `data/radar.json` (자동 생성) |
| **Conviction** | L2 판정 | 100점제 폐지. **3줄 헤더**(결정적 모순·Red Team·무효화) + **등급 A/B/C/X** + 6칸 + 선행증거 날짜·수치. **실전 후보 3개** + 관찰 풀 + Action Ticket | `data/conviction.json` |
| **Journal** | L3 결단 | 판단 일지(집행 전 4문장), **과정 채점 4항목**, 월간 점수, **실전 계좌 원장(Stage 1 ×10 · 상한 35% · 현금 버퍼 · 집중 3슬롯 · -50% 생존 버퍼, 비중 %만)**, 만기 달력, 아이디어 원장 001~011 보관 | `data/journal.json` |
| **Training** | L4 훈련 | **오늘의 1장**(실물 신호 1개 + **질문 1개** · 무응답 허용, 데스크 3줄은 답 뒤에), 주간 결단/월간 리뷰 리듬, 카드 보관함 | `data/training.json` |

## 파일 구조

```
index.html            셸(헤더·5탭 내비·에러 수집기)
assets/style.css      디자인 시스템 (다크 에디토리얼 + 라임 액센트, v3.0 클래스 추가)
assets/app.js         데이터 로더 + 5탭 렌더러 (해시 라우팅: #thesis #radar #conviction #journal #training)
data/meta.json        사이트 메타 (updatedAt, dataVersion)
data/thesis.json      L0
data/radar.json       L1 — tools/sync_v3.py가 생성 (손으로 고치지 않는다)
data/conviction.json  L2
data/journal.json     L3
data/training.json    L4
data/archive/         v2.0 시절 데이터(briefing·memos·rally·screener·scorecard·frontier·ledger·playbook) — 기록 보존
tools/selfcheck.py    스키마 + 등급 규율 + 5탭 계약 + 프라이버시 lint (+ --stamp)
tools/sync_v3.py      ../investment-desk 실측(capex_cycle·sec) → data/radar.json
tools/archive/        v2.0 동기화 스크립트 (동결)
publish.sh            레이더 재생성 → 검증 → 커밋 → 푸시
```

### Red Team · 실전 계좌 (v3.1)

- **Red Team**: `conviction.json`의 각 후보 `red_team.lines[]` — 숏 논리(`short`)·숏의 거래(`trade`)·1차 반증(`refute`)·판정(`status`=통과/부분/미반증). 카드에서 **접힌 채** 노출되고, 펼치면 3개가 보인다. 게이트: 통과 3/3 → A, 2/3 → B 상한, 1 이하 → C.
- **실전 계좌**: `journal.json.portfolio` — `stage`(id·label·singleCapPct 35·cashBufferPct·leverage 0·transition), `investedPct`·`cashPct`(합 100), `slots.max=3`, `positions[].weightPct`, `buffer.drawdownPct`, `scenarios[]`. **금액·실명은 넣지 않는다**(원천은 로컬 `../investment-desk/portfolio.md`).

## 검증

`python3 tools/selfcheck.py` — 오류 0·경고 0이 배포 조건이다. 검사 항목:

1. **스키마** — 5개 데이터 파일의 필수 키.
2. **등급 규율** — `score` 필드 금지, 선행증거 state(관측/부분/미관측) 필수, **등급이 증거보다 좋을 수 없다**
   (A: 관측 3/3 + 숫자 반증 3/3, B: 관측 2/3 + 숫자 반증 2/3).
3. **페이지 계약** — `index.html` 내비 · `app.js` FILES/VIEWS · data 파일이 같은 5탭을 가리킨다.
4. **Red Team 게이트** — A/B 후보는 `red_team` 3줄 + 통과 수(A 3/3, B 2/3)가 등급과 일치해야 한다.
5. **실전 계좌** — 투입+현금 = 100, 슬롯 최대 3, 보유 3종목 이하, 비중 합 = 투입 비중, Stage 1 상한 35%·무레버리지 표기, 금액(원화) 금지.
6. **프라이버시** — 실명·휴대폰·이메일·원화 계좌 금액·시드 표현 0건 (공개 저장소이므로 평문 이름 대신 해시 차단 목록).

## 배포

```bash
./publish.sh "data: 2026-11-30 훈련카드 #002"
```

`publish.sh`는 `tools/sync_v3.py`(레이더 재생성) → `selfcheck.py --stamp` → `git push origin HEAD` + `HEAD:gh-pages` 순으로 실행한다.
`publish.sh`가 403이면 `github` 스킬 절차대로 직접 `git push origin HEAD` / `HEAD:gh-pages` 한다.
