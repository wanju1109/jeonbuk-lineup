"""특별호 '벤투 축구 해설서'(special/bento-book.json)를 다시 만든다.

usage: cd newspaper/scripts/bento_book && python build.py ../../special/bento-book.json
"""
import json, sys, importlib
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1])
pages = []
for m in ("book_a", "book_c1", "book_b", "book_d", "book_q", "book_c2"):
    try:
        pages += importlib.import_module(m).pages
    except ModuleNotFoundError as e:
        print("건너뜀", m, e)
order = ["벤투 축구 해설서", "1장", "2장", "3장", "4장", "5장", "6장", "7장", "8장", "4년의 흐름", "9장", "10장", "11장", "부록"]
pages.sort(key=lambda p: next(i for i, o in enumerate(order) if p["tab"].startswith(o)))
PART = "벤투 축구 해설서"
PUB = "2026-12-24"  # 게시일. book_c2.py의 연재 표도 이 날짜를 기준으로 삼는다
LABEL = "크리스마스 특별호"
d = {"no": "bento-book", "date": PUB, "headline": "벤투의 전북 · 특별호, 벤투는 자기 축구를 이렇게 설명했다",
     "summary": "솔로 크리스마스를 보내는 에그러들을 위한 긴 읽을거리. 벤투 본인과 수석코치의 설명, 카타르 월드컵 기록으로 풀어 쓴 벤투 축구의 원리",
     "strip": ["특집 · 벤투의 전북", "크리스마스 특별호 · 벤투 축구 해설서", "솔로 크리스마스를 보내는 에그러들을 위한 열아홉 면"],
     "data": {}, "pages": pages,
     "assets": {},
     "special": {"key": "bento", "name": "벤투의 전북", "seq": 12, "total": 11, "label": LABEL, "part": PART, "ear": "전북현대 특집 / 벤투 축구 해설서", "tagline": "BENTO'S FOOTBALL"},
     "post_title": f"[특집] 벤투의 전북 {LABEL} - {PART}", "publish_date": PUB}
out.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
txt = sum(len(x) for pg in pages for b in pg["blocks"] for x in (b.get("paragraphs") or []) + [i.get("text", "") + str(i.get("value", "")) for i in b.get("items", []) if isinstance(i, dict)] + [b.get("caption") or ""])
print(len(pages), "면 · 글자", txt, "· 그림", sum(b["type"] == "pitch" for pg in pages for b in pg["blocks"]))
for pg in pages:
    for b in pg["blocks"]:
        assert b["type"] != "pitch" or all(0 <= p["x"] <= 100 and 0 <= p["y"] <= 64 for p in b["players"]), b["title"]
