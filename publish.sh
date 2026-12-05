#!/usr/bin/env bash
# ============================================================================
#  10X Research Desk — publish to GitHub Pages  (3탭: #world · #macro · #companies)
#  사용법:  ./publish.sh "data: 2026-11-30 세계 변화 Step 1"
#  하는 일: ① 검증(스키마·페이지 계약·프라이버시 lint) + meta·캐시 버스터 스탬프
#          ② commit ③ push(main + gh-pages)  → gh-pages 브랜치가 Pages 소스다.
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")"

NAME="10X Research Desk"
EMAIL="10x-research-desk@users.noreply.github.com"
MSG="${1:-data: desk update $(date -u '+%Y-%m-%d %H:%M UTC')}"
URL="https://paperbags1103-hash.github.io/10x-research-desk/"

echo "▸ 1/3  검증 + 스탬프 (data/world · data/macro · data/companies · 카피 lint)"
python3 tools/selfcheck.py --stamp

echo "▸ 2/3  스테이징"
git add -A
if git diff --cached --quiet; then
  echo "• 변경 없음 — 배포 생략"
  exit 0
fi
git diff --cached --stat | tail -n 8

echo "▸ 3/3  커밋 & 푸시"
git -c user.name="$NAME" -c user.email="$EMAIL" commit -q -m "$MSG"
git push -q origin HEAD
git push -q origin HEAD:gh-pages   # Pages 배포 소스 = gh-pages 브랜치
echo "✓ 푸시 완료 — Pages 반영까지 보통 30~60초"
echo "  $URL"
