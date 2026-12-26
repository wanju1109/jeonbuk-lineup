"""이미 써 둔 '쉬운 축구' 그림의 움직임 차례를 손본다(사용자 요청 2026-12-26).

패스와 침투처럼 같은 순간에 일어나야 이해되는 장면은 함께 움직이게 한다.
편별 작성 스크립트(scripts/easy_ep/)를 다시 돌린 뒤에는 이 스크립트도 다시 돌린다.

    python scripts/easy_sync.py

값: "sync" = 그림 안의 모든 움직임을 동시에.
    {"p": {선수 번호(t): step}, "a": {화살표 차례(0부터, 기준선 제외): step 또는 [step, 공 없음]}}
"""
import json
from pathlib import Path

SP = Path(__file__).resolve().parents[1] / "special"
NB = "noball"

FIX = {
    3: {"끌어낸 뒤 한 번에": "sync"},
    4: {
        "전방 압박을 한 장으로": {"sync": True, "a": {0: NB, 1: NB, 2: NB}},
        "신호 ① 뒤로 가는 패스": {"p": {"9": 1, "8": 1}, "a": {0: 0, 1: [1, NB]}},
        "신호 ② 흘린 첫 터치": {"a": {0: NB}},
        "신호 ③ 터치라인 쪽 패스": "sync",
        "도르트문트가 공을 빼앗던 모양": {"p": {"11": 0, "7": 0}, "a": {0: 0, 1: [1, NB]}},
    },
    5: {
        "오프사이드를 한 장으로": "sync",
        "차는 순간에는 괜찮았다": "sync",
        "한 명이 늦으면": "sync",
        "차는 순간 뛴다": "sync",
    },
    6: {
        "② 풀백이 안으로": "sync",
        "② 오버래핑의 빈틈": "sync",
        "③ 인버티드의 빈틈": "sync",
    },
    7: {
        "가짜 9번을 한 장으로": {"p": {"7": 3}},
        "① 타깃맨": {"p": {"8": 1}},
        "② 침투형": "sync",
        "③ 가짜 9번": "sync",
        "① 따라가면": {"p": {"11": 3}},
        "② 남으면": {"p": {"9": 1}},
        "① 미드필더가 올라간다": {"p": {"8": 3}},
        "① 내려와서 받는다": "sync",
        "③ 윙어가 뛰어든다": "sync",
    },
}


def is_line(a):
    return a.get("s") == "mv" and a["x1"] == a["x2"] and (a["y2"] <= 1 or a["y2"] >= 63)


def pitches(o):
    if isinstance(o, dict):
        if o.get("type") == "pitch":
            yield o
        for v in o.values():
            yield from pitches(v)
    elif isinstance(o, list):
        for v in o:
            yield from pitches(v)


def apply(b, fix):
    if fix == "sync":
        b["sync"] = True
        return
    if fix.get("sync"):
        b["sync"] = True
    for t, st in fix.get("p", {}).items():
        hit = [p for p in b["players"] if str(p.get("t")) == t and "fx" in p]
        assert len(hit) == 1, (b["title"], t)
        hit[0]["step"] = st
    real = [a for a in b.get("arrows", []) if not is_line(a)]
    for k, v in fix.get("a", {}).items():
        a = real[k]
        for x in v if isinstance(v, list) else [v]:
            if x == NB:
                a["ball"] = False
            else:
                a["step"] = x


def main():
    for seq, table in FIX.items():
        f = SP / f"easy-{seq}.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        left = dict(table)
        for b in pitches(d):
            if b.get("title") in left:
                apply(b, left.pop(b["title"]))
        assert not left, (seq, list(left))
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"easy-{seq}: {len(table)}개 그림")


if __name__ == "__main__":
    main()
