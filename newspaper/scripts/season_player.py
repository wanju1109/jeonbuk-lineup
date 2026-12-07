"""2026 시즌결산 연재: 선수 순서와 선수별 시즌 기록(도시에)을 만든다.

올 시즌 K리그1에서 전북 1군으로 1분이라도 뛴 선수를 출전 시간이 짧은 순서로 하루 한 명씩 다룬다.
순서는 newspaper/season_review.json 에 고정해 두고(start 날짜에 1/전체, 하루에 1씩 늘어 전체/전체로 끝), 날마다 그 날의 선수 기록을 계산한다.

usage:
  python newspaper/scripts/season_player.py list            # K리그 기록으로 순서를 다시 만든다(season_review.json)
  python newspaper/scripts/season_player.py today [--date D] # 그날의 연재 정보(선수 도시에 포함) JSON 출력
  python newspaper/scripts/season_player.py dossier --player ID
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERIES = ROOT / "newspaper" / "season_review.json"
TEAM = "K05"
KST = dt.timezone(dt.timedelta(hours=9))

# K리그 부가기록(비프로11) 상세 코드. c_report/js/analyze.js 와 같은 뜻.
CODE = {
    "PSS": "패스 성공", "PSU": "패스 실패", "GL": "골", "AST": "유효 슈팅(막힘)", "MST": "벗어난 슈팅", "BT": "막힌 슈팅",
    "TKS": "태클 성공", "TKU": "태클 실패", "INT": "인터셉트", "CUT": "패스 차단", "CLG": "클리어링", "RCV": "볼 획득",
    "DS": "드리블 성공", "DU": "드리블 실패", "FOC": "파울", "FOW": "파울 얻음", "OFS": "오프사이드", "YLC": "경고",
    "ADW": "공중볼 경합 승", "ADL": "공중볼 경합 패", "GDW": "지상 경합 승", "GDL": "지상 경합 패",
    "OPCS": "압박 성공", "OPCU": "압박", "STB": "슈팅 막음", "MISS": "수비 실수",
    "GC": "실점", "CT": "선방(캐치)", "PC": "선방(쳐내기)", "STCS": "세트피스 패스 성공", "STCU": "세트피스 패스 실패",
}


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def matches() -> list[tuple[dict, dict]]:
    """올 시즌 전북 K리그1 경기 (index 항목, 경기 데이터), 날짜순."""
    out = []
    for m in sorted(load("c_report/data/index.json")["matches"], key=lambda m: m["date"]):
        d = load("c_report/" + m["file"].removeprefix("./"))
        out.append((m, d))
    return out


def appeared(p: dict) -> bool:
    return bool(p.get("starter")) or (p.get("minutes") or 0) > 0


def build_list(start: str) -> dict:
    mins, apps, info = Counter(), Counter(), {}
    for _, d in matches():
        for side in ("home", "away"):
            for p in d["lineup"][side]:
                if p["team_id"] == TEAM and appeared(p):
                    mins[p["player_id"]] += p.get("minutes") or 0
                    apps[p["player_id"]] += 1
                    info[p["player_id"]] = p
    ids = sorted(mins, key=lambda i: (mins[i], apps[i], info[i]["name"]))
    total = len(ids)
    order = [{"n": total - k, "player_id": i, "name": info[i]["name"], "back_no": info[i].get("back_no"),
              "minutes": mins[i], "apps": apps[i]} for k, i in enumerate(ids)]
    return {"note": "2026 시즌결산 연재 순서. 출전 시간이 짧은 선수부터. start 날짜에 #total, 하루에 한 명씩.",
            "start": start, "total": total, "order": order}


def profile(pid: str) -> dict:
    p = ROOT / "player_report" / "data" / "players" / f"{pid}.json"
    if not p.exists():
        return {}
    x = json.loads(p.read_text(encoding="utf-8"))
    keep = ("name", "name_en", "position", "back_no", "nation", "height", "weight", "birth", "age", "photos", "kleague_url", "summary", "seasons", "teams")
    return {k: x.get(k) for k in keep}


def dossier(pid: str) -> dict:
    rows, ev_count, partners_to, partners_from = [], Counter(), Counter(), Counter()
    by15, shots = Counter(), []
    with_rec, without_rec = Counter(), Counter()
    name = None
    for m, d in matches():
        meta = d["meta"]
        side = "home" if meta["home"]["team_id"] == TEAM else "away"
        opp = meta["away" if side == "home" else "home"]["short"]
        gf, ga = meta["score"][side], meta["score"]["away" if side == "home" else "home"]
        res = "승" if gf > ga else "무" if gf == ga else "패"
        me = next((p for p in d["lineup"][side] if p["player_id"] == pid), None)
        played = bool(me and appeared(me))
        (with_rec if played else without_rec)[res] += 1
        if not played:
            continue
        name = me["name"]
        evs = [e for e in d["events"] if str(e.get("PLAYER_ID")) == pid]
        c = Counter(e.get("TYPE_DETAIL_CD") for e in evs if e.get("TYPE_DETAIL_CD"))
        ev_count.update(c)
        for e in evs:
            mn = (e.get("MIN_TIME") or 0)
            per, mn_i = e.get("PERIOD_ID") or 1, int(mn)
            if per == 1:
                by15["전반 추가시간" if mn_i >= 45 else f"{mn_i // 15 * 15}-{mn_i // 15 * 15 + 15}분"] += 1
            elif per == 2:
                by15["후반 추가시간" if mn_i >= 90 else f"{max(mn_i, 45) // 15 * 15}-{max(mn_i, 45) // 15 * 15 + 15}분"] += 1
            if e.get("TYPE_CD") == "ST":
                shots.append({"game_id": meta["game_id"], "date": meta["date"], "min": mn, "result": CODE.get(e.get("TYPE_DETAIL_CD"), e.get("TYPE_DETAIL_CD")),
                              "pk": e.get("TYPE_DETAIL_CD2") == "PK", "x": e.get("START_POINT_X"), "y": e.get("START_POINT_Y")})
        pm = (d.get("pass_matrix") or {}).get(side) or {}
        for ed in pm.get("edges", []):
            if ed["from"] == name:
                partners_to[ed["to"]] += ed["count"]
            if ed["to"] == name:
                partners_from[ed["from"]] += ed["count"]
        goals = c.get("GL", 0)
        rows.append({
            "date": meta["date"], "round": meta["round"], "game_id": meta["game_id"], "ha": "홈" if side == "home" else "원정",
            "opp": opp, "score": f"{gf}-{ga}", "result": res, "venue": meta.get("venue"), "attendance": meta.get("attendance"),
            "starter": bool(me.get("starter")), "position": me.get("position"), "minutes": me.get("minutes") or 0,
            "in": me.get("in_label") or None, "out": me.get("out_label") or None, "captain": bool(me.get("captain")),
            "goals": goals, "yellow": me.get("yellow") or 0, "red": me.get("red") or 0,
            "events": {CODE.get(k, k): v for k, v in c.most_common()},
        })
    if not rows:
        return {"player_id": pid, "found": False}

    def rec(cn):
        w, dr, l = cn["승"], cn["무"], cn["패"]
        n = w + dr + l
        return {"w": w, "d": dr, "l": l, "games": n, "pts_per_game": round((w * 3 + dr) / n, 2) if n else None}

    tot = lambda k: sum(r[k] for r in rows)
    passes = ev_count["PSS"] + ev_count["PSU"]
    best = max(rows, key=lambda r: (r["goals"], sum(r["events"].values()), r["minutes"]))
    out = {
        "player_id": pid, "found": True, "name": name, "profile": profile(pid),
        "season": {
            "apps": len(rows), "starts": sum(r["starter"] for r in rows), "minutes": tot("minutes"), "goals": tot("goals"),
            "yellow": tot("yellow"), "red": tot("red"), "first": rows[0]["date"], "last": rows[-1]["date"],
            "minutes_per_app": round(tot("minutes") / len(rows), 1),
        },
        "events_total": {CODE.get(k, k): v for k, v in ev_count.most_common()},
        "pass_success_pct": round(ev_count["PSS"] * 100 / passes, 1) if passes else None,
        "shots": shots,
        "pass_to_top": partners_to.most_common(5),
        "pass_from_top": partners_from.most_common(5),
        "events_by_15min": {k: by15[k] for k in ("0-15분", "15-30분", "30-45분", "전반 추가시간", "45-60분", "60-75분", "75-90분", "후반 추가시간")},
        "team_when_played": rec(with_rec),
        "team_when_not_played": rec(without_rec),
        "best_match_guess": {"date": best["date"], "opp": best["opp"], "score": best["score"], "why": "골 → 기록된 플레이 수 → 출전 시간 순으로 고름. 기사·장면으로 확인해서 쓴다."},
        "matches": rows,
        "notes": [
            "숫자는 K리그 공식 경기 기록과 부가기록(비프로11) 기준. 리그 경기만 포함(슈퍼컵·코리아컵·ACL 제외).",
            "도움(어시스트)은 부가기록에 없다. 도움은 profile.summary/seasons(K리그 공식)나 kleague.com 선수 기록에서 확인한다.",
            "좌표(x, y)는 경기장 기준값이며 공격 방향 보정 여부가 확인되지 않았다. 위치를 해석해 쓰지 않는다.",
        ],
    }
    return out


def today_info(day: dt.date) -> dict | None:
    if not SERIES.exists():
        return None
    s = json.loads(SERIES.read_text(encoding="utf-8"))
    k = (day - dt.date.fromisoformat(s["start"])).days
    if k < 0 or k >= len(s["order"]):
        return None
    cur = s["order"][k]
    nxt = s["order"][k + 1] if k + 1 < len(s["order"]) else None
    prev = {**s["order"][k - 1], "seq": k} if k > 0 else None
    # seq: 연재 몇 번째 날(1/32, 2/32 …). 제목·탭·힌트에 쓴다. n은 출전 시간 순위(32가 가장 짧음).
    info = {"kind": "season", "seq": k + 1, "n": cur["n"], "total": s["total"], "player_id": cur["player_id"], "player": cur["name"],
            "dossier": dossier(cur["player_id"]), "prev": prev, "next": None}
    oc = s.get("other_competitions") or {}
    nm = cur["name"]
    info["other_competitions"] = {
        "note": oc.get("note"),
        "matches": [m for m in oc.get("matches", []) if any(x.split(" ")[0] == nm for x in m.get("starters", []) + m.get("subs", []))],
        "in_acle_squad_minutes": nm in oc.get("acle_players", []),
    }
    if nxt:
        nd = dossier(nxt["player_id"])
        info["next"] = {**nxt, "seq": k + 2, "hint_facts": {"profile": {k: (nd.get("profile") or {}).get(k) for k in ("position", "nation", "birth", "height", "back_no")},
                                              "season": nd.get("season"), "first_match": (nd.get("matches") or [{}])[0]}}
    return info


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "today", "dossier"])
    ap.add_argument("--date")
    ap.add_argument("--start", default="2026-12-08")
    ap.add_argument("--player")
    a = ap.parse_args()
    if a.cmd == "list":
        s = build_list(a.start)
        SERIES.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{s['total']}명 → {SERIES.relative_to(ROOT)} ({s['order'][0]['name']} #{s['order'][0]['n']} … {s['order'][-1]['name']} #1)")
    elif a.cmd == "today":
        day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()
        print(json.dumps(today_info(day), ensure_ascii=False, indent=1))
    else:
        if not a.player:
            sys.exit("--player 가 필요합니다")
        print(json.dumps(dossier(a.player), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
