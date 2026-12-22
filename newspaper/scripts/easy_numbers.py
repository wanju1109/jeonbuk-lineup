"""칼럼 '알고 보면 쉬운 축구' 1편 '6번 자리, 8번 자리'를 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_numbers.py special/easy-1.json
    python scripts/bento_tools.py check special/easy-1.json

2026 전북 기록은 '벤투의 전북' 1~8편에서 확인한 숫자(K리그 데이터포털, 부가기록)를 그대로 쓴다.
역대 선수와 등번호의 역사는 SRC 의 출처로 확인한 것만 쓴다.
"""
import json
import sys
from pathlib import Path

PUB = "2026-12-22"  # 게시일
NAME, LABEL, PART = "알고 보면 쉬운 축구", "1편", "6번 자리, 8번 자리"

JB = "https://jbhd-upload-file.s3.ap-northeast-2.amazonaws.com/images/player/2026/{}.png"
PLAYERS = {  # 이름: (선수 id, 등번호)
    "송범근": ("20180025", 31), "김태환": ("20100052", 23), "최우진": ("20230029", 66),
    "김영빈": ("20140143", 2), "조위제": ("20220174", 4), "맹성웅": ("20190084", 6),
    "강상윤": ("20220276", 13), "이승우": ("20220042", 10), "이동준": ("20170121", 7),
    "김승섭": ("20180212", 11), "티아고": ("20220244", 9),
    "오베르단": ("20230043", 8), "김진규": ("20150052", 97),
}
ASSETS = {f"player:{i}": {"src": JB.format(i), "alt": n, "back_no": no, "credit": "사진 전북현대 공식 선수 프로필"} for n, (i, no) in PLAYERS.items()}

SRC = {}  # 이름: url. 아래에서 채운다

# 세계·역대 전북 선수 얼굴(위키미디어 공용, 자유 라이선스). img/faces/faces.json
FACES = json.loads((Path(__file__).resolve().parents[1] / "img" / "faces" / "faces.json").read_text(encoding="utf-8"))["faces"]
for _n, _f in FACES.items():
    ASSETS[f"face:{_n}"] = {"src": _f["src"], "alt": _n, "square": True, "credit": "" if _f.get("provided") else f"사진 {_f['artist']} / Wikimedia Commons ({_f['license']})"}


def img(name):
    return "player:" + PLAYERS[name][0]


def art(paras, span=12, title=None, rule=False, **kw):
    return {"type": "article", "span": span, "rule_top": rule, "title": title, "paragraphs": paras, **kw}


def box(kicker, title, paras, span=12, rule=True, **kw):
    return {"type": "box", "span": span, "rule_top": rule, "kicker": kicker, "title": title, "paragraphs": paras, **kw}


def lst(kicker, title, items, span=6, rule=True, caption=None):
    b = {"type": "list", "span": span, "rule_top": rule, "kicker": kicker, "title": title, "items": items}
    if caption:
        b["caption"] = caption
    return b


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, SRC[src]
    return d


def table(title, rows, span=12, rule=True, caption=None):
    b = {"type": "table", "span": span, "rule_top": rule, "title": title, "items": [{"label": a, "value": v} for a, v in rows]}
    if caption:
        b["caption"] = caption
    return b


def cut(name, big, lines, span=4):
    return {"type": "cutout", "span": span, "rule_top": False, "image": img(name), "big": big, "paragraphs": lines, "caption": name}


# 4-3-3 기본 자리. x: 0(우리 골문)~100, y: 0(왼쪽)~64(오른쪽)
BASE = {1: (6, 32), 2: (27, 57), 3: (27, 7), 4: (20, 42), 5: (20, 22), 6: (38, 32),
        8: (54, 44), 10: (64, 22), 7: (79, 56), 11: (79, 8), 9: (89, 32)}


XI26 = {1: "송범근", 2: "김태환", 3: "최우진", 4: "조위제", 5: "김영빈", 6: "오베르단",
        8: "김진규", 10: "강상윤", 7: "이동준", 11: "이승우", 9: "티아고"}


def squad(title, caption, names, photos=False, hot=(), span=12, rule=True):
    """자리 번호마다 선수 이름(과 사진)을 놓은 스쿼드 그림."""
    ps = []
    for n, (x, y) in BASE.items():
        p = {"x": x, "y": y, "t": str(n), "n": names[n]}
        if photos and names[n] in PLAYERS:
            p["image"] = img(names[n])
        elif photos and names[n] in FACES:
            p["image"] = "face:" + names[n]
        if n in hot:
            p["s"] = "hot"
        ps.append(p)
    return {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": ps}


def pitch(title, caption, hot=(), arrows=(), span=6, rule=True, move=None, faces=True):
    ps = []
    for n, (x, y) in BASE.items():
        p = {"x": x, "y": y, "t": str(n)}
        if faces and n in hot:  # 금색 자리에는 2026 전북의 그 자리 선수 얼굴
            p["image"], p["n"] = img(XI26[n]), XI26[n]
        if n in hot:
            p["s"] = "hot"
        if move and n in move:
            p["fx"], p["fy"] = x, y
            p["x"], p["y"] = move[n]
            if n not in hot:
                p["s"] = "sub"  # 함께 움직이는 선수는 파란색
        if "image" in p:  # 사진이 터치라인 밖으로 나가지 않게
            p["y"] = min(max(p["y"], 7), 57)
        ps.append(p)
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": ps}
    if arrows:
        b["arrows"] = [{"x1": a, "y1": c, "x2": d, "y2": e, "s": "hot"} for a, c, d, e in arrows]
    return b


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{NAME} · {tab}", "blocks": blocks}


def build():
    from easy_numbers_pages import pages  # 본문
    pgs = pages(sys.modules[__name__])
    return {
        "no": "easy-1",
        "date": PUB,
        "headline": f"{NAME} · {LABEL} {PART}, 등번호는 어떻게 자리 이름이 됐나",
        "summary": "6번 자리, 8번 자리가 무슨 말인지 1번부터 11번까지 쉽게 풀었다. 자리마다 세계의 대표 선수, 2026 전북의 선수, 역대 전북의 선수를 한 명씩 골랐다",
        "strip": [f"칼럼 · {NAME}", f"{LABEL} · {PART}", "1번부터 11번까지, 열두 면"],
        "pages": pgs,
        "assets": ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보", "name": NAME, "seq": 1, "total": 1, "label": LABEL, "part": PART,
                    "ear": "전북현대 칼럼 / 등번호와 자리", "tagline": "FOOTBALL BY NUMBERS"},
        "post_title": f"[칼럼] {NAME} {LABEL} - {PART}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    sys.modules["easy_numbers"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
