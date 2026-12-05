#!/usr/bin/env python3
"""10X Research Desk — 3탭 구조 self-check.

사이트는 세 개의 탭만 갖는다:  #world(세계 변화) · #macro(매크로 분석) ·
#companies(기업 분석).

  1. 스키마    — data/world.json · data/macro.json · data/companies.json · data/meta.json이
                 렌더러가 기대하는 키를 갖는가. 블록(t)은 p/pull/table/entries/list/note만.
  2. 페이지 계약 — index.html 내비 · app.js FILES/ROUTES · 옛 해시 호환이 같은 세 탭을
                 가리키는가.
  3. 청소 상태 — 옛 탭의 데이터 파일(backtest·candidates·thesis·radar·conviction·journal·
                 training·letter·insider·archive/*)이 남아 있지 않은가.
  4. PWA      — manifest·아이콘·iOS 홈화면 태그.
  5. 프라이버시 lint — 공개 페이지다. 실명·전화·이메일·계좌 규모·시드·목표 금액
                 (4,000만·4억·500억·1,250배)·개인정보 표현 0건.

Usage:
    python3 tools/selfcheck.py            # 검사만
    python3 tools/selfcheck.py --stamp    # 검사 + meta.json·index.html 캐시 버스터 갱신
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
KST = dt.timezone(dt.timedelta(hours=9))

TABS = ["world", "macro", "companies"]
LEGACY = ["letter", "thesis", "memos", "conviction", "tiers", "archive",
          "backtest", "candidates", "backtest_cross", "cross", "screener", "rally"]
BLOCK_TYPES = {"p", "h", "pull", "table", "entries", "list", "note"}

REQUIRED = {
    "meta": ["title", "updatedAt", "dataVersion"],
    "world": ["eyebrow", "title", "dek", "meta", "figures", "lede", "sections", "colophon"],
    "macro": ["eyebrow", "title", "status", "dek", "figures", "paras", "blocks", "note"],
    "companies": ["eyebrow", "title", "status", "dek", "figures", "paras", "blocks", "note"],
}

PRIVACY = [
    (re.compile(r"(?<![\dA-Za-z])01[016789][-.\s]\d{3,4}[-.\s]\d{4}(?!\d)"), "휴대폰 번호 형태"),
    (re.compile(r"(?<![\dA-Za-z])01[016789]\d{7,8}(?![\dA-Za-z])"), "휴대폰 번호 형태"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}"), "이메일 주소"),
    (re.compile(r"\d[\d,]*\s*만\s*원"), "원화 금액(계좌 규모 노출)"),
    (re.compile(r"\d[\d,]*\s*억\s*원(?!\s*(?:규모|이상|이하|대))"), "원화 금액(계좌 규모 노출)"),
    (re.compile(r"시드\s*(?:금액|자금)"), "시드 금액 표현"),
    (re.compile(r"(?<![\d,])(?:4,?000)\s*만"), "시드 금액 표현(4,000만)"),
    (re.compile(r"(?<![\d,])(?:4|40)\s*억"), "목표 금액 표현(4억·40억)"),
    (re.compile(r"(?<![\d,])500\s*억"), "목표 금액 표현(500억)"),
    (re.compile(r"1,?250\s*배"), "복리 목표 표현(1,250배)"),
    (re.compile(r"개인\s*정보"), "개인정보 표현"),
    (re.compile(r"계좌\s*잔고"), "계좌 잔고 표현"),
    (re.compile(r"(?:^|[^가-힣])시드(?![가-힣])"), "시드 표현"),
    (re.compile(r"(?:목표|최종)\s*자산\s*(?:[\d,]|억|조)"), "목표 자산 금액"),
]

# 실명·호칭 차단 목록 — 평문 대신 소금 섞은 SHA-256 앞 16자리만 보관한다.
PII_SALT = "10x-research-desk/pii-guard/v1"
PII_NAME_HASHES = {
    "b46a0dc268babbe6",  # 본인 실명
    "9c26ad68000887cf",  # 배우자 호칭
    "c888263d30d09278",  # 배우자 애칭
    "2395d7f3d72fb7d3",  # 앱 닉네임
    "c363a1f4b4e41722",  # 비서 이름
    "d8568173d2d6ef36",  # 가족 애칭
    "2c12ca4fb3eb34c7",  # 지인 이름
}
PII_WORD_HASHES = {"2709fdd28970b860"}
PII_NAME_MIN, PII_NAME_MAX = 3, 5
PII_JOIN_GAP = 2
PII_RUN = re.compile(r"[0-9A-Za-z\uac00-\ud7a3]+")
_hash_cache: dict[str, str] = {}

errors: list[str] = []
warnings: list[str] = []


def pii_hash(word: str) -> str:
    return hashlib.sha256((PII_SALT + word.lower()).encode("utf-8")).hexdigest()[:16]


def blocked_name_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []

    def scan(positions: list[int], body: str, base: int) -> None:
        s = "".join(body[p] for p in positions)
        for size in range(PII_NAME_MIN, PII_NAME_MAX + 1):
            for i in range(len(s) - size + 1):
                w = s[i:i + size]
                h = _hash_cache.get(w)
                if h is None:
                    h = _hash_cache[w] = pii_hash(w)
                if h in PII_NAME_HASHES:
                    spans.append((base + positions[i], base + positions[i + size - 1] + 1))

    base = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        for m in PII_RUN.finditer(body):
            if pii_hash(m.group()) in PII_WORD_HASHES:
                spans.append((base + m.start(), base + m.end()))
        positions = [i for i, ch in enumerate(body) if PII_RUN.match(ch)]
        if positions:
            segment = [positions[0]]
            for prev, cur in zip(positions, positions[1:]):
                gap = body[prev + 1:cur]
                if len(gap) <= PII_JOIN_GAP and not gap.strip():
                    segment.append(cur)
                else:
                    if len(segment) >= PII_NAME_MIN:
                        scan(segment, body, base)
                    segment = [cur]
            if len(segment) >= PII_NAME_MIN:
                scan(segment, body, base)
        base += len(line)
    spans.sort()
    merged: list[tuple[int, int]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def load(name: str):
    path = DATA / f"{name}.json"
    if not path.exists():
        errors.append(f"{name}.json 파일 없음")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{name}.json JSON 오류 — line {exc.lineno}: {exc.msg}")
        return None


def check_blocks(name: str, blocks, where: str) -> None:
    if not isinstance(blocks, list) or not blocks:
        errors.append(f"{name}: {where} 블록 없음")
        return
    for i, b in enumerate(blocks, 1):
        t = b.get("t")
        if t not in BLOCK_TYPES:
            errors.append(f"{name}: {where}[{i}] 알 수 없는 블록 '{t}'")
            continue
        if t in ("p", "h", "pull", "note") and not b.get("v"):
            errors.append(f"{name}: {where}[{i}] '{t}' 본문 없음")
        if t == "table":
            cols = b.get("cols") or []
            rows = b.get("rows") or []
            if len(cols) < 2:
                errors.append(f"{name}: {where}[{i}] 표 열 {len(cols)}개 — 2개 이상")
            if not rows:
                errors.append(f"{name}: {where}[{i}] 표 행 없음")
            for r in rows:
                if len(r) != len(cols):
                    errors.append(f"{name}: {where}[{i}] 표 행 길이 {len(r)} ≠ 열 {len(cols)}")
        if t in ("entries", "list"):
            items = b.get("items") or []
            if not items:
                errors.append(f"{name}: {where}[{i}] '{t}' 항목 없음")
            for it in items:
                if t == "entries":
                    for k in ("n", "name", "evidence", "body"):
                        if not it.get(k):
                            errors.append(f"{name}: {where}[{i}] entry '{it.get('name')}': '{k}' 누락")
                else:
                    for k in ("k", "v"):
                        if not it.get(k):
                            errors.append(f"{name}: {where}[{i}] list 항목: '{k}' 누락")


def check_structure(store: dict) -> None:
    for name, keys in REQUIRED.items():
        obj = store.get(name)
        if obj is None:
            continue
        for k in keys:
            if k not in obj or obj[k] in (None, "", [], {}):
                errors.append(f"{name}.json: 필수 키 누락/빈 값 '{k}'")

    w = store.get("world") or {}
    for f in w.get("figures") or []:
        if not f.get("v") or not f.get("k"):
            errors.append("world.figures: v/k 누락")
    if len(w.get("figures") or []) not in (0, 4):
        warnings.append(f"world.figures: {len(w.get('figures'))}개 — 4개가 한 줄에 맞는다")
    if len(w.get("lede") or []) < 1:
        errors.append("world.lede: 도입 문단 없음")
    secs = w.get("sections") or []
    if len(secs) < 5:
        errors.append(f"world.sections: {len(secs)}개 — 5개 이상 필요")
    nos = [s.get("no") for s in secs]
    if len(set(nos)) != len(nos):
        errors.append(f"world.sections: 중복 번호 {nos}")
    for s in secs:
        for k in ("no", "kicker", "title"):
            if not s.get(k):
                errors.append(f"world.sections[{s.get('no')}]: '{k}' 누락")
        check_blocks("world", s.get("blocks"), f"§{s.get('no')}")

    for name in ("macro", "companies"):
        e = store.get(name) or {}
        figs = e.get("figures") or []
        if len(figs) not in (0, 4):
            warnings.append(f"{name}.figures: {len(figs)}개 — 0 또는 4개(한 줄)가 맞는다")
        for f in figs:
            if not f.get("v") or not f.get("k"):
                errors.append(f"{name}.figures: v/k 누락")
        if len(e.get("paras") or []) < 1:
            errors.append(f"{name}.paras: 도입 문단 없음")
        if e.get("status") and not any(w in e["status"] for w in ("발행", "선정 중", "완료", "검증")):
            warnings.append(f"{name}.status: '{e.get('status')}' — 발행/선정 중/완료/검증 중")
        check_blocks(name, e.get("blocks"), name)


def check_pages(store: dict) -> None:
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    navs = re.findall(r'data-nav="([a-z]+)"', index)
    if sorted(set(navs)) != sorted(TABS):
        errors.append(f"index.html: data-nav {sorted(set(navs))} — {TABS}와 불일치")
    for tab in TABS:
        if f'href="#{tab}"' not in index:
            errors.append(f"index.html: #{tab} 링크 없음")

    js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    m = re.search(r"var FILES = \[([^\]]+)\]", js)
    if not m:
        errors.append("app.js: FILES 목록을 찾지 못함")
    else:
        files = [x.strip().strip('"') for x in m.group(1).split(",")]
        missing = [x for x in files if x not in store]
        if missing:
            errors.append(f"app.js FILES {missing} — data에 없음")
        for need in ("world", "macro", "companies", "meta"):
            if need not in files:
                errors.append(f"app.js FILES: '{need}' 데이터가 로드되지 않음")
    for tab, view in (("world", "world"), ("macro", "macro"), ("companies", "companies")):
        if f'{tab}: {{ view: "{view}"' not in js:
            errors.append(f"app.js ROUTES에 #{tab} 경로 없음")
    # 옛 탭 해시는 새 탭으로 넘어가야 한다
    for old, new in (("backtest", "macro"), ("candidates", "companies")):
        if f'{old}: {{ view: "{new}"' not in js:
            errors.append(f"app.js: #{old} → #{new} 리다이렉트 없음")
    for old in LEGACY:
        if f"{old}: {{ view:" not in js:
            errors.append(f"app.js: 옛 해시 #{old} 호환 경로 없음")


def check_clean() -> None:
    legacy = ["backtest", "candidates", "thesis", "radar", "conviction", "journal",
              "training", "letter", "insider"]
    for name in legacy:
        if (DATA / f"{name}.json").exists():
            errors.append(f"data/{name}.json — 옛 탭 데이터가 남아 있다(대청소 대상)")
    arch = DATA / "archive"
    if arch.exists() and any(arch.iterdir()):
        errors.append("data/archive/ — 옛 탭 데이터가 남아 있다")


def check_pwa() -> None:
    path = ROOT / "manifest.webmanifest"
    if not path.exists():
        errors.append("manifest.webmanifest 없음")
        return
    try:
        man = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"manifest.webmanifest JSON 오류 — line {exc.lineno}: {exc.msg}")
        return
    for k in ("name", "short_name", "start_url", "display", "background_color", "theme_color", "icons"):
        if not man.get(k):
            errors.append(f"manifest.webmanifest: '{k}' 누락")
    if man.get("display") != "standalone":
        errors.append(f"manifest.display '{man.get('display')}' — standalone이어야 앱처럼 뜬다")
    if man.get("start_url") not in ("/10x-research-desk/", "./", "/10x-research-desk/index.html"):
        warnings.append(f"manifest.start_url '{man.get('start_url')}' — 기본 홈(#world)으로 열리는지 확인")
    if man.get("background_color", "").upper() != "#F4F2EC" or man.get("theme_color", "").upper() != "#F4F2EC":
        warnings.append("manifest: 배경/테마 색이 페이퍼(#F4F2EC)와 다르다")

    sizes = set()
    for ic in man.get("icons") or []:
        src = ic.get("src") or ""
        p = ROOT / src
        if not p.exists():
            errors.append(f"manifest icon 파일 없음: {src}")
            continue
        sizes.add(ic.get("sizes"))
        head = p.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"manifest icon {src}: PNG 아님")
            continue
        w, h = struct.unpack(">II", head[16:24])
        if f"{w}x{h}" not in (ic.get("sizes") or ""):
            errors.append(f"manifest icon {src}: 실제 {w}x{h} ≠ 선언 {ic.get('sizes')}")
    for need in ("180x180", "512x512"):
        if need not in sizes:
            errors.append(f"manifest icons: {need} 아이콘 필요(iOS 홈화면 180 · 설치 배너 512)")

    index = (ROOT / "index.html").read_text(encoding="utf-8")
    for tag in ('rel="manifest"', 'rel="apple-touch-icon"', 'apple-mobile-web-app-capable',
                'apple-mobile-web-app-status-bar-style', 'apple-mobile-web-app-title'):
        if tag not in index:
            errors.append(f"index.html: {tag} 누락 — iOS 홈 화면 설치 조건")
    if not re.search(r'assets/style\.css\?v=[\w.-]+', index) or not re.search(r'assets/app\.js\?v=[\w.-]+', index):
        errors.append("index.html: 캐시 버스터(?v=) 누락 — style.css/app.js")


def lint_one(rel: str, text: str) -> None:
    for rx, label in PRIVACY:
        for m in rx.finditer(text):
            start = max(0, m.start() - 40)
            snippet = text[start:m.end() + 40].replace("\n", " ")
            errors.append(f"{rel}: {label} 의심 — …{snippet}…")
    for start, end in blocked_name_spans(text):
        before = text[max(0, start - 30):start].replace("\n", " ")
        after = text[end:end + 30].replace("\n", " ")
        errors.append(f"{rel}: 실명/호칭 의심 — …{before}[차단어]{after}…")


def lint_privacy() -> None:
    for path in sorted(DATA.rglob("*.json")):
        if path.name == "meta.json":
            continue
        lint_one(f"data/{path.relative_to(DATA)}", path.read_text(encoding="utf-8"))
    for name in ("index.html", "manifest.webmanifest"):
        lint_one(name, (ROOT / name).read_text(encoding="utf-8"))


def stamp() -> None:
    path = DATA / "meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    now = dt.datetime.now(KST)
    day = now.strftime("%Y.%m.%d")
    prev = str(meta.get("dataVersion", ""))
    letter = "a"
    if prev.startswith(day + "-"):
        tail = prev.split("-")[-1]
        if len(tail) == 1 and tail.isalpha() and tail < "z":
            letter = chr(ord(tail) + 1)
        elif tail.startswith("world"):
            letter = "world"
    version = f"{day}-world" if letter == "world" else f"{day}-{letter}"
    meta["updatedAt"] = now.replace(microsecond=0).isoformat()
    meta["dataVersion"] = version
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    index_path = ROOT / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index = re.sub(r"(assets/style\.css\?v=)[\w.-]+", r"\g<1>" + version, index)
    index = re.sub(r"(assets/app\.js\?v=)[\w.-]+", r"\g<1>" + version, index)
    index_path.write_text(index, encoding="utf-8")
    print(f"· stamped meta.json → {version} ({meta['updatedAt']}) · 캐시 버스터 갱신")


def main() -> int:
    store = {}
    for name in REQUIRED:
        obj = load(name)
        if obj is not None:
            store[name] = obj

    if not errors:
        check_structure(store)
        check_pages(store)
        check_clean()
    check_pwa()
    lint_privacy()

    for w in warnings:
        print(f"! {w}")
    for e in errors:
        print(f"✗ {e}")

    if errors:
        print(f"\nFAIL — {len(errors)}개 오류. 수정 후 다시 실행할 것.")
        return 1

    w = store.get("world") or {}
    m = store.get("macro") or {}
    c = store.get("companies") or {}
    print(f"✓ 3탭 OK — 세계 변화 {len(w.get('sections') or [])}장 · "
          f"매크로 블록 {len(m.get('blocks') or [])}개 · "
          f"기업 '{c.get('status', '—')}' · 경고 {len(warnings)}")

    if "--stamp" in sys.argv:
        stamp()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
