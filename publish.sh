#!/usr/bin/env bash
# ============================================================================
#  10X Research Desk — publish to GitHub Pages
#  사용법:  ./publish.sh "data: 2026-11-30 훈련카드 #002"
#  하는 일: ① radar.json 재생성(데스크 실측 이관) ② 검증(+프라이버시 lint, meta 스탬프)
#          ③ commit ④ push(main + gh-pages)  → gh-pages 브랜치가 Pages 소스다.
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")"

NAME="10X Research Desk"
EMAIL="10x-research-desk@users.noreply.github.com"
MSG="${1:-data: desk update $(date -u '+%Y-%m-%d %H:%M UTC')}"
URL="https://paperbags1103-hash.github.io/10x-research-desk/"

echo "▸ 1/4  레이더 데이터 재생성 (DESK 실측 → data/radar.json)"
if [ -f ../investment-desk/data/capex_cycle_latest.json ]; then
  python3 tools/sync_v3.py
else
  echo "! ../investment-desk 실측 파일 없음 — 기존 data/radar.json 유지"
fi

echo "▸ 2/4  데이터 검증 + 스탬프"
python3 tools/selfcheck.py --stamp

echo "▸ 3/4  스테이징"
git add -A
if git diff --cached --quiet; then
  echo "• 변경 없음 — 배포 생략"
  exit 0
fi
git diff --cached --stat | tail -n 8

echo "▸ 4/4  커밋 & 푸시"
git -c user.name="$NAME" -c user.email="$EMAIL" commit -q -m "$MSG"
git push -q origin HEAD
git push -q origin HEAD:gh-pages   # Pages 배포 소스 = gh-pages 브랜치
echo "✓ 푸시 완료 — Pages 반영까지 보통 30~60초"
echo "  $URL"
