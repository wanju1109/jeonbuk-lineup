"""칼럼 '알고 보면 쉬운 축구' 연재 도구. 작성 안내는 special/EASY.md.

usage (newspaper/ 에서):
  python scripts/easy_tools.py next [--date YYYY-MM-DD]   # 이번에 쓸 편(JSON). 쓸 것이 없으면 {"write": false}
  python scripts/easy_tools.py done                       # 지금까지 나온 편과 주제

빌드 스크립트에서:
  from easy_tools import events, lane
  for e in events(): ...   # 2026 K리그1 전북 38경기의 모든 이벤트(두 팀)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent))
NP = Path(__file__).resolve().parents[1]
SPECIAL = NP / "special"
QUEUE = SPECIAL / "easy-series.json"
KST = dt.timezone(dt.timedelta(hours=9))

# 다섯 줄의 경계(폭 68m 기준 %): 페널티 박스 옆선 13.85m, 골 에어리어 옆선 24.84m
E1, E2 = 13.85 / 68 * 100, 24.84 / 68 * 100


def lane(y: float) -> str:
    """y(0=왼쪽 터치라인, 100=오른쪽)를 다섯 줄 이름으로."""
    return "L윙" if y < E1 else "L하프" if y < E2 else "중앙" if y <= 100 - E2 else "R하프" if y <= 100 - E1 else "R윙"


def events():
    """전북 2026 K리그1 경기의 이벤트를 '공격 방향이 x 증가'가 되게 돌려서 하나씩 준다.

    돌려주는 dict: 원래 이벤트 키에 더해
      us(전북이면 True), x, y(시작 0~100, x는 자기 골문→상대 골문, y는 왼쪽→오른쪽), ex, ey(끝, 없으면 None),
      name(선수 이름), match(경기 index 항목), detail(TYPE_DETAIL_CD), kind(TYPE_CD)
    주요 코드: 패스 PSS/PSU, 경기 중 크로스 OPCS/OPCU, 세트피스 패스 STCS/STCU (모두 kind 'PS'),
      슈팅으로 이어진 패스 KEYPASS_YN_CD == 'Y', 골 kind 'ST' + detail 'GL'. 나머지 코드는 season_player.CODE.
    슈팅 횟수는 포털 합계와 맞지 않아 쓰지 않는다(골만 쓴다).
    """
    from season_player import TEAM, matches
    for m, d in matches():
        names = {str(p["player_id"]): p["name"] for s in ("home", "away") for p in d["lineup"][s]}
        gk = {str(p["player_id"]) for s in ("home", "away") for p in d["lineup"][s] if p["position"] == "GK"}
        gx = defaultdict(list)
        for e in d["events"]:
            if str(e.get("PLAYER_ID")) in gk and e.get("START_POINT_X") is not None:
                gx[(e["TEAM_ID"], e["PERIOD_ID"])].append(e["START_POINT_X"])
        flip = {k: mean(v) > 50 for k, v in gx.items()}
        for e in d["events"]:
            x, y = e.get("START_POINT_X"), e.get("START_POINT_Y")
            if x is None or y is None:
                continue
            ex, ey = e.get("END_POINT_X"), e.get("END_POINT_Y")
            if flip.get((e["TEAM_ID"], e["PERIOD_ID"]), False):
                x, y = 100 - x, 100 - y
                if ex is not None and ey is not None:
                    ex, ey = 100 - ex, 100 - ey
            yield {**e, "us": e["TEAM_ID"] == TEAM, "x": x, "y": y, "ex": ex, "ey": ey, "name": names.get(str(e.get("PLAYER_ID")), ""),
                   "match": m, "detail": e.get("TYPE_DETAIL_CD"), "kind": e.get("TYPE_CD")}


def episodes() -> list[dict]:
    out = []
    for f in SPECIAL.glob("easy-*.json"):
        if f.name == QUEUE.name:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        sp = d.get("special") or {}
        out.append({"seq": sp.get("seq"), "part": sp.get("part"), "title": sp.get("title"), "publish_date": d.get("publish_date"), "file": f.name})
    return sorted(out, key=lambda e: e["seq"])


def next_episode(today: dt.date) -> dict:
    eps = episodes()
    last = eps[-1]
    seq = last["seq"] + 1
    pub = max(dt.date.fromisoformat(last["publish_date"]) + dt.timedelta(days=1), today)
    if pub > today + dt.timedelta(days=2):  # 모레 것까지만 미리 쓴다(하루 이틀 앞서 써 두면 올리기 전에 볼 수 있다)
        return {"write": False, "reason": f"{seq}편은 {pub} 게시분이다. 아직 쓰지 않는다", "last": last}
    q = json.loads(QUEUE.read_text(encoding="utf-8"))
    used = {e["part"] for e in eps}
    topic = next((t for t in q["topics"] if t["part"] not in used and not t.get("done")), None)
    return {"write": True, "seq": seq, "label": f"{seq}편", "publish_date": pub.isoformat(), "file": f"special/easy-{seq}.json",
            "topic": topic or "목록이 비었다. EASY.md '주제 고르기'대로 새 주제를 정하고 easy-series.json 에 적는다",
            "previous": [f"{e['seq']}편 {e['part']}" for e in eps]}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("next"); s.add_argument("--date")
    sub.add_parser("done")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "next":
        today = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()
        print(json.dumps(next_episode(today), ensure_ascii=False, indent=1))
    else:
        for e in episodes():
            print(f"{e['seq']}편 · {e['part']} · {e['title']} · {e['publish_date']}")


if __name__ == "__main__":
    main()
