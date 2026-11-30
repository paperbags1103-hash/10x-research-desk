# 10X Research Desk — 웹 (2탭)

> https://paperbags1103-hash.github.io/10x-research-desk/

두 개의 탭만 둔다.

| 탭 | 해시 | 내용 |
|---|---|---|
| 🌍 세계 변화 | `#world` (기본 홈) | 2026–2035 세계 질서·국가권력·기술·자본 대이동 에세이. `research/investment-desk/reports/policy-institute-world-shift-2026-11-30.md`를 사이트용으로 정리한 것. |
| 🏛️ 국가권력급 후보 | `#candidates` | Step 2 선정 진행 상태와 판별 기준(C1~C5), 방법론 예시. |

옛 해시(`#letter` `#thesis` `#memos` `#conviction` `#tiers` `#archive` `#journal` `#radar` `#training` `#screener` `#rally` …)는 `assets/app.js`의 `ROUTES`가 `#world` 또는 `#candidates`로 넘긴다.

## 파일

```
index.html                 두 탭 내비 · PWA 태그 · 오류 수집기(window.__deskErrors)
assets/style.css           페이퍼(#F4F2EC) + 세리프(Noto Serif KR) 에디토리얼
assets/app.js              data/*.json 렌더러 · 해시 라우터
data/world.json            세계 변화 에세이 (블록: p · pull · table · entries · list · note)
data/candidates.json       후보 탭
data/meta.json             갱신 시각 · dataVersion(캐시 버스터)
manifest.webmanifest       PWA
tools/selfcheck.py         스키마·페이지 계약·청소 상태·PWA·프라이버시 lint
publish.sh                 검증(--stamp) → commit → push(main, gh-pages)
```

## 갱신 규율

- **새 리서치는 `data/world.json`에 장(章)을 더하거나 고친다.** 사이트는 데이터만 읽으므로 `app.js`를 고칠 일은 거의 없다.
- 블록 종류는 여섯 개뿐이다: `p`(문단) · `pull`(인용) · `table`(표) · `entries`(번호 항목) · `list`(키–값) · `note`(각주 박스).
- Step 2 결과가 나오면 `data/candidates.json`의 `status`를 `완료`로 바꾸고 `examples`를 선정 결과로 교체한다.
- 공개 페이지다. 실명·전화·이메일·계좌 규모·원화 금액·목표 배수(4,000만·4억·500억·1,250배)는 넣지 않는다. `selfcheck.py`가 막는다.
- 배포는 `./publish.sh "data: …"` 하나. selfcheck가 실패하면 푸시되지 않는다.
