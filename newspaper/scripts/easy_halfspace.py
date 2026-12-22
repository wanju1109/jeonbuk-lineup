"""칼럼 '알고 보면 쉬운 축구' 2편 '하프 스페이스'를 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_halfspace.py special/easy-2.json
    python scripts/bento_tools.py check special/easy-2.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표)을 다섯 줄로 나눠 센 편집부 계산이다.
줄의 경계는 페널티 박스 옆선(13.85m)과 골 에어리어 옆선(24.84m). '상대 1/3'은 경기장 길이의 앞쪽 3분의 1.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import easy_numbers as E  # 1편의 도구를 같이 쓴다

PUB = "2026-12-23"
LABEL, PART = "2편", "하프 스페이스"
TITLE = "하프 스페이스가 대체 어딘데?"
HEIGHTS = {360: 27464, 390: 26154, 900: 13167, 920: 13122, 940: 13159, 960: 13227, 980: 13269, 1000: 13260, 1020: 13289, 1040: 13303, 1060: 13345, 1080: 13436, 1100: 13471}  # 폭별 전체 높이. 본문이 정해지면 잰다(easy_numbers.py 참고)

E.PLAYERS.update({"이영재": ("20150104", 28), "이탈로": ("20260365", 95)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}

U = {
    "K리그 데이터포털": "https://data.kleague.com",
}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img
LANES_ALL = ["", "hot", "", "hot", ""]
LW, LH, C, RH, RW = 6.5, 18.2, 32, 45.8, 57.5  # 다섯 줄의 가운데(y)
NOTE = "2026 K리그1 전북 38경기. K리그 부가기록의 좌표를 다섯 줄로 나눈 편집부 계산이다. 상대 1/3은 경기장 길이의 앞쪽 3분의 1"


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), lanes=LANES_ALL, notes=(), arrows=(), span=6, rule=True, lane_from=0):
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption,
         "players": list(players), "lanes": lanes, "lane_from": lane_from}
    if notes:
        b["notes"] = [dict(zip(("x", "y", "t", "s", "big"), n)) for n in notes]
    if arrows:
        b["arrows"] = [{"x1": a[0], "y1": a[1], "x2": a[2], "y2": a[3], "s": a[4] if len(a) > 4 else "hot"} for a in arrows]
    return b


def pl(x, y, t="", s=None, n=None, face=None, fx=None, fy=None):
    p = {"x": x, "y": y, "t": t}
    if s:
        p["s"] = s
    if n:
        p["n"] = n
    if face:
        p["image"] = img(face)
    if fx is not None:
        p["fx"], p["fy"] = fx, fy
    return p


def opp(x, y):
    return {"x": x, "y": y, "s": "opp"}


def pages():
    from easy_halfspace_pages import build_pages
    return build_pages(sys.modules[__name__])


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{E.NAME} · {tab}", "blocks": blocks}


def build():
    pgs = pages()
    return {
        "no": "easy-2",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 윙도 아니고 중앙도 아닌 곳",
        "summary": "하프 스페이스가 어디인지, 왜 요즘 축구가 그곳을 노리는지 그림으로 풀었다. 2026 전북이 그 자리를 얼마나 썼는지도 세어 봤다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "경기장을 다섯 줄로 나누면 보이는 것"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보", "heights": {str(k): v for k, v in HEIGHTS.items()},
                    "name": E.NAME, "seq": 2, "total": 2, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 하프 스페이스", "tagline": "THE HALF-SPACE"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_halfspace"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    if not d["special"]["heights"]:
        del d["special"]["heights"]
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
