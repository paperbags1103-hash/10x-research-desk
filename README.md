# 10X Research Desk — Web (v4.0 · Letter)

개인 투자 리서치 데스크의 공개 프론트엔드. 빌드 도구 없는 정적 SPA(HTML/CSS/JS)이고,
GitHub Pages(`gh-pages` 브랜치)로 서비스된다. **v4.0은 대시보드가 아니라 편집형 투자 레터다** —
넓은 여백·68ch 읽기 폭·세리프 제목·인용구로 위에서 아래로 읽히고, 세부 표는 `부록`으로 접힌다.

- **Live:** https://paperbags1103-hash.github.io/10x-research-desk/
- **원천 리서치:** `../investment-desk/` — `STRATEGY.md` v3.0 · `PLAYBOOK.md` · `convictions.md` · `decision-journal.md` · `liquidity.md`
- **설계 원본:** `../investment-desk/INSIGHT_SYSTEM_BLUEPRINT.md`

## 구성 (4개 섹션)

| 섹션 | 해시 | 내용 | 데이터 |
|---|---|---|---|
| **✉️ Letter** | `#letter` (구 `#thesis`) | 이번 호 투자 레터 — **제1부 지금 세상은 어디에 있는가**(유동성 배관·신용 균열·자본주기·연방관보), **제2부 무엇을 사고 왜 멈추는가**(백지 발굴·CEO 스토킹·10x/5x/2x 지도·요약 카드), **제3부 다음 방아쇠**(확인 6개) | `data/letter.json` (자동 생성) + `thesis/radar/conviction` |
| **📚 Memos** | `#memos` (구 `#conviction`) | 종목별 한 편의 에세이 — 시장의 착각 → CEO와 권력 네트워크 → 가장 똑똑한 숏의 공격과 반증 → 지금 결론. **HAWK · 440110 파두 · ALM · KTOS**. 6칸·Form 4·Red Team 원문은 부록 | `data/letter.json` + `conviction.json` + `insider.json` |
| **🔍 Tiers** | `#tiers` | 10x / 5x / 2x 수익 티어 지도 — 상한(티어)과 확신(등급)을 분리. 12종 전체 산수·무효화선 표는 부록 | `conviction.json.tiers` (`tier_candidates.json`에서 sync) |
| **📓 Archive** | `#archive` (구 `#journal` `#radar` `#training`) | 판단 일지 · 세상 읽기 6대 레이더 · 훈련 카드. 서브 내비로 이동하며 옛 해시는 해당 위치로 연결 | `journal.json` · `thesis.json` · `radar.json` · `training.json` |

옛 해시 `#thesis #radar #conviction #journal #training`은 `app.js`의 `ROUTES`에서 새 화면으로
연결된다(북마크·기존 링크 호환). 내비게이션 라벨은 Letter · Memos · Tiers · Archive 네 개다.

## 파일 구조

```
index.html            셸(마스트헤드·4섹션 내비·에러 수집기·PWA 메타)
manifest.webmanifest  홈 화면 앱 매니페스트 (standalone · 페이퍼 #F4F2EC)
assets/icon-180.png   apple-touch-icon (180x180)
assets/icon-512.png   설치 아이콘 (512x512)
assets/style.css      편집 디자인 (페이퍼/잉크·세리프 제목·68ch 본문·다크 모드)
assets/app.js         데이터 로더 + Letter/Memos/Tiers/Archive 렌더러 + 해시 라우터
data/meta.json        사이트 메타 (updatedAt, dataVersion)
data/letter.json      레터 산문 + 수치 (tools/letter_build.py가 생성)
data/insider.json     Form 4 집계 사본 (메모 부록용)
data/thesis.json      L0 테제·세상 읽기·5대 계기판
data/radar.json       L1 — tools/sync_v3.py가 생성 (손으로 고치지 않는다)
data/conviction.json  L2 보드·티어·CEO·티켓
data/journal.json     L3 판단 일지·장부·포트폴리오
data/training.json    L4 훈련 카드
data/archive/         v2.0 시절 데이터 — 기록 보존
tools/letter_build.py 레터 산문 조립 — 숫자는 데스크 원본에서 읽고, 산문만 쓴다
tools/selfcheck.py    스키마 + 등급 규율 + 페이지 계약 + 프라이버시 lint (+ --stamp)
tools/sync_v3.py      실측 → radar.json + conviction.tiers/ceo + letter.json + insider.json
tools/archive/        v2.0 동기화 스크립트 (동결)
publish.sh            레터 재생성 → 검증 → 커밋 → 푸시
```

### 편집 원칙 (v4.0)

- **본문은 산문, 숫자는 부록.** 레터와 메모의 문장은 `tools/letter_build.py`가 쓰지만, 문장 속
  가격·금리·비율은 `worldview_latest.json`·`macro_latest.json`·`krx_latest.json`·`tier_candidates.json`·
  `conviction.json`에서 빌드 시점에 읽는다. 손으로 쓴 숫자가 배포에 실리지 않게 하는 것이 목적이다.
- **부록은 `<details>`.** 유동성 6계열·신용 5계열·27종목 CAPEX/D&A·연방관보 후보·4인 CEO 축점수·
  Form 4·Red Team 3줄·티어 전체 표가 접힌 부록으로 들어간다.
- **티어와 등급 분리.** 티어 = 수익 상한, 등급 = 지금의 확신. 2배 티어가 전부 C인 것은 나쁜 회사여서가 아니다.

### Red Team · 수익 티어 · 게이트 v2.2 (v3.3)

- **Red Team**: `conviction.json`의 각 후보 `red_team.lines[]` — 숏 논리(`short`)·숏의 거래(`trade`)·1차 반증(`refute`)·판정(`status`=통과/부분/미반증). 카드에서 **접힌 채** 노출되고, 펼치면 3개가 보인다.
- **게이트 v2.2**: **A** = 선행증거 3/3 + Red Team 통과 3/3. **B** = 선행증거 2/3 이상 + 줄마다 1차 데이터 접촉(통과+부분 ≥2) + **미반증 중 무효화선 미승격 0**. `미반증`이 남고 승격되지 않았으면 **C 상한**. 미반증 줄은 `"promoted": true`로 무효화선 승격을 표시한다. (`cells.bear` 표는 카드 표시용 — 판정은 `red_team` 한 축.)
- **수익 티어**: `data/conviction.json.tiers` — 10x/5x/2x 3티어, 각 2~6종. 각 행은 `price·mcap·dd·contradiction·math·base·bull·invalidation·grade`. **원본은 `../investment-desk/data/tier_candidates.json`** 이고 `tools/sync_v3.py`가 옮긴다(사이트에서 직접 고치지 않는다). `generated_at`이 원본과 다르면 selfcheck가 배포를 막는다.
- **실전 계좌**: `journal.json.portfolio` — `stage`(id·label·singleCapPct 35·cashBufferPct·leverage 0·transition), `investedPct`·`cashPct`(합 100), `slots.max=3`, `positions[].weightPct`, `buffer.drawdownPct`, `scenarios[]`. **금액·실명은 넣지 않는다**(원천은 로컬 `../investment-desk/portfolio.md`).

## 홈 화면 앱 (PWA)

아이폰/안드로이드 홈 화면에 앱처럼 꺼내 쓴다. `manifest.webmanifest`(`display: standalone` · `background_color`/`theme_color` `#F4F2EC`) + `apple-touch-icon`(180) + 512 아이콘 + iOS 메타 4종(`apple-mobile-web-app-capable`·`status-bar-style: black-translucent`·`title`)이 조건이고, `selfcheck.py`의 `check_pwa()`가 아이콘 실크기(PNG 헤더)까지 검사한다.

- **아이폰**: Safari로 사이트를 연 뒤 공유 → **홈 화면에 추가**.
- 아이콘은 `assets/icon-180.png`·`icon-512.png` (다크 `#0A0B0D` + 라임 `#C8FF00` `10X`) — 페이퍼 화면에서 대비용으로 유지한다. 다시 만들려면 512·180을 같은 도안으로 생성해 덮어쓴다.

## 검증

`python3 tools/selfcheck.py` — 오류 0·경고 0이 배포 조건이다. 검사 항목:

1. **스키마** — 데이터 파일(letter 포함)의 필수 키.
2. **등급 규율 (게이트 v2.2)** — `score` 필드 금지, 선행증거 state(관측/부분/미관측) 필수, **등급이 증거보다 좋을 수 없다**
   (A: 관측 3/3 + 통과 3/3, B: 관측 2/3 + 통과+부분 ≥2 + 미반증 미승격 0).
3. **수익 티어** — 10x/5x/2x 3티어·행마다 가격·산수·무효화·등급, 그리고 **데스크 원본과 `generated_at` 일치**(sync 선행).
4. **페이지 계약** — `index.html` 내비 4섹션 · `app.js` FILES/ROUTES · 옛 해시 호환 경로가 같은 화면을 가리킨다.
5. **Red Team 게이트** — A/B 후보는 `red_team` 3줄이 있고 등급과 일치해야 한다.
6. **실전 계좌** — 투입+현금 = 100, 슬롯 최대 3, 보유 3종목 이하, 비중 합 = 투입 비중, Stage 1 상한 35%·무레버리지 표기, 금액(원화) 금지.
7. **프라이버시** — 실명·휴대폰·이메일·원화 계좌 금액·**시드·목표 금액(4,000만·4억·40억·500억)·1,250배** 0건 (공개 저장소이므로 평문 이름 대신 해시 차단 목록).

## 배포

```bash
./publish.sh "data: 2026-11-30 훈련카드 #002"
```

`publish.sh`는 `tools/sync_v3.py`(레이더·레터 재생성) → `selfcheck.py --stamp` → `git push origin HEAD` + `HEAD:gh-pages` 순으로 실행한다.
`publish.sh`가 403이면 `github` 스킬 절차대로 직접 `git push origin HEAD` / `HEAD:gh-pages` 한다.
