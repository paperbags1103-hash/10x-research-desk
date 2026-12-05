# 10X Research Desk — 웹 (3단)

> https://paperbags1103-hash.github.io/10x-research-desk/

세 개의 탭만 둔다.

| 탭 | 해시 | 내용 |
|---|---|---|
| 🌍 세계 변화 | `#world` (기본 홈) | 2027~2035년 세계 질서·국가권력·기술·자본 대이동 에세이. `research/frontier-tech-lab/reports/`의 회차를 사이트용으로 정리. |
| 🧭 매크로 분석 | `#macro` | 세계 변화 전편(§00~§14)을 하나의 자본 배분 서열로 묶은 **종합 매크로**(다섯 축)와, 그 전신인 제1호를 아카이브로 유지. `research/investment-desk/reports/2026-12-05-macro-synthesis.md` · `2026-12-05-macro-analysis.md`. |
| 🏢 기업 분석 | `#companies` | 종합 매크로의 축별 기업 선별(10배 도전·5배·2~5배 코어·조건부·관측)과 개별 심층 해부(Stage 1~4 · 티어 · 진입·무효화). `research/investment-desk/reports/2026-12-05-company-synthesis.md`. |

옛 해시(`#backtest` `#candidates` `#letter` `#thesis` `#memos` `#conviction` `#tiers` `#archive` `#journal` `#radar` `#training` `#screener` `#rally` …)는 `assets/app.js`의 `ROUTES`가 새 탭으로 넘긴다. 옛 `data/backtest.json`·`data/candidates.json`은 `research/investment-desk/archive/web-2026-12-05/`에 보관했다.

## 파일

```
index.html                 세 탭 내비 · PWA 태그 · 오류 수집기(window.__deskErrors)
assets/style.css           페이퍼(#F4F2EC) + 세리프(Noto Serif KR) 에디토리얼
assets/app.js              data/*.json 렌더러 · 해시 라우터
data/world.json            세계 변화 에세이 (블록: p · pull · table · entries · list · note)
data/macro.json            매크로 분석 (원문자 ①~⑨ 머리글 = 접히는 섹션)
data/companies.json        기업 분석 (요약표 + ①~⑦ 섹션, 후보/관측 필터)
data/meta.json             갱신 시각 · dataVersion(캐시 버스터)
manifest.webmanifest       PWA
tools/selfcheck.py         스키마·페이지 계약·청소 상태·PWA·프라이버시 lint
publish.sh                 검증(--stamp) → commit → push(main, gh-pages)
```

## 갱신 규율

- **새 리서치는 해당 탭의 데이터에 장(章)을 더하거나 고친다.** 사이트는 데이터만 읽으므로 `app.js`를 고칠 일은 거의 없다.
- 블록 종류는 여섯 개뿐이다: `p`(문단) · `pull`(인용) · `table`(표) · `entries`(번호 항목) · `list`(키–값) · `note`(각주 박스).
- `#macro`·`#companies`는 `h` 블록의 원문자(①~⑫)가 접히는 섹션 번호가 된다. 번호는 ①부터 순서대로.
- 첫 표가 `판정`·`종목` 열을 가지면 요약표가 되어 행 클릭으로 본문 점프가 붙는다.
- 공개 페이지다. 실명·전화·이메일·계좌 규모·원화 금액·목표 배수(4,000만·4억·500억·1,250배)는 넣지 않는다. `selfcheck.py`가 막는다.
- 배포는 `./publish.sh "data: …"` 하나. selfcheck가 실패하면 푸시되지 않는다.
