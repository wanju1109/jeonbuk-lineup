"""특집 '벤투의 전북' 작업 도구. 사용법은 newspaper/special/BENTO.md.

  positions                      전북 리그 경기마다 선발 선수가 실제로 선 자리(전반전 패스 평균 위치)
  fotmob --pos 38 [--min 800]    FotMob 주 포지션으로 리그 비교 후보를 뽑고, 포털 이름 후보를 붙인다
  leagueset --names names.json   포털 기록으로 90분당 표와 순위 (names.json = [["최우진","전북"], ...])
  check special/bento-N.json     게시 전 형식·금지어 검사
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
NP = HERE.parent
SPECIAL_DIR = NP / "special"
DATA = NP / "special" / "data"
sys.path.insert(0, str(HERE))

TEAM_EN = {"FC Seoul": "서울", "Daejeon Hana Citizen": "대전", "Gwangju": "광주", "Gimcheon Sangmu": "김천", "Ulsan Hyundai": "울산",
           "Pohang Steelers": "포항", "Incheon United": "인천", "Anyang": "안양", "Jeju United": "제주", "Jeonbuk Hyundai Motors": "전북",
           "Gangwon": "강원", "Bucheon FC": "부천"}


def num(x) -> float:
    try:
        return float(str(x).replace(",", "") or 0)
    except ValueError:
        return 0.0


def portal():
    d = json.loads((DATA / "kleague_portal_2026.json").read_text(encoding="utf-8"))
    return d["columns"], d["rows"]


# ---------- positions ----------
def cmd_positions(a):
    from season_player import matches, TEAM
    roles = defaultdict(Counter)
    for m, d in matches():
        meta = d["meta"]
        side = "home" if meta["home"]["team_id"] == TEAM else "away"
        o = "away" if side == "home" else "home"
        gf, ga = meta["score"][side], meta["score"][o]
        gk = {p["player_id"] for s in ("home", "away") for p in d["lineup"][s] if p["position"] == "GK"}
        gx = defaultdict(list)
        for e in d["events"]:
            if str(e.get("PLAYER_ID")) in gk and e.get("START_POINT_X") is not None:
                gx[(e["TEAM_ID"], e["PERIOD_ID"])].append(e["START_POINT_X"])
        flip = {k: mean(v) > 50 for k, v in gx.items()}
        pos = []
        for p in d["lineup"][side]:
            if not p.get("starter") or p["position"] == "GK":
                continue
            xs, ys = [], []
            for e in d["events"]:
                if str(e.get("PLAYER_ID")) != p["player_id"] or e.get("TYPE_DETAIL_CD") not in ("PSS", "PSU") or e.get("PERIOD_ID") not in (1, "1"):
                    continue
                x, y = e.get("START_POINT_X"), e.get("START_POINT_Y")
                if x is None or y is None:
                    continue
                if flip.get((TEAM, e["PERIOD_ID"]), False):
                    x, y = 100 - x, 100 - y
                xs.append(x * 1.05); ys.append(y * 0.68)
            if xs:
                pos.append({"name": p["name"], "pos": p["position"], "x": round(mean(xs), 1), "y": round(mean(ys), 1)})
        # 대략의 자리 이름: 수비 넷(x가 낮은 DF) → 왼쪽(y 작음)부터 LB, CB, CB, RB. 나머지는 x 순서와 y로 나눈다.
        dfs = sorted([q for q in pos if q["pos"] == "DF"], key=lambda q: q["x"])[:4]
        dfs = sorted(dfs, key=lambda q: q["y"])
        labels = {}
        if len(dfs) == 4:
            for q, lab in zip(dfs, ("LB", "CB-L", "CB-R", "RB")):
                labels[q["name"]] = lab
        elif len(dfs) == 3:
            for q, lab in zip(dfs, ("CB-L", "CB", "CB-R")):
                labels[q["name"]] = lab
        rest = sorted([q for q in pos if q["name"] not in labels], key=lambda q: q["x"])
        if rest:
            labels[rest[-1]["name"]] = "ST"
            for q in rest[:-1]:
                if q["y"] < 17:
                    labels[q["name"]] = "LW"
                elif q["y"] > 51:
                    labels[q["name"]] = "RW"
                else:
                    labels[q["name"]] = "CM"
            mids = [q for q in rest[:-1] if labels[q["name"]] == "CM"]
            if mids:
                labels[mids[0]["name"]] = "DM"
        for q in pos:
            q["role"] = labels.get(q["name"], "?")
            roles[q["name"]][q["role"]] += 1
        row = {"date": meta["date"], "opp": meta[o]["short"], "gf": gf, "ga": ga, "players": pos}
        if a.json:
            print(json.dumps(row, ensure_ascii=False))
        else:
            print(row["date"], row["opp"], f"{gf}-{ga}", " | ".join(f"{q['role']} {q['name']}({q['x']:.0f},{q['y']:.0f})" for q in sorted(pos, key=lambda q: (q['x'], q['y']))))
    print("\n# 선수별 자리 횟수 (자동 이름표라 틀릴 수 있다. 경기 줄을 보고 확인할 것)")
    for n, c in sorted(roles.items(), key=lambda kv: -sum(kv[1].values())):
        print(n, dict(c.most_common()))


# ---------- fotmob ----------
def cmd_fotmob(a):
    P = json.loads((DATA / "fotmob_2026.json").read_text(encoding="utf-8"))["players"]
    cols, rows = portal()
    want = {int(x) for x in a.pos.split(",")}
    out = []
    for pid, p in P.items():
        if p["pos"] and p["pos"][0] in want and p["m"] >= a.min:
            team = TEAM_EN.get(p["t"], p["t"])
            cand = sorted([r for r in rows if r[0] == team], key=lambda r: abs(num(r[cols["minutes"]]) - p["m"]))[:3]
            out.append((p["m"], p["n"], team, p["pos"], [(r[2], r[3], int(num(r[cols["minutes"]]))) for r in cand]))
    for m, n, t, pos, cand in sorted(out, reverse=True):
        print(f"{n} | {t} | FotMob {m}분 | pos {pos} | 포털 후보(분이 가까운 순): {cand}")
    print(f"\n{len(out)}명. 시즌 중 팀을 옮긴 선수는 FotMob 팀이 마지막 팀이다. 포털에서 모든 팀 줄을 찾아 합친다.")


# ---------- leagueset ----------
STATS = {
    "pct": ("패스 성공률(%)", lambda v, m: 100 * v["pass_cmp"] / v["pass_att"] if v["pass_att"] else 0),
    "f90": ("앞으로 성공한 패스/90", lambda v, m: v["fwd_pass_cmp"] / m * 90),
    "fpct": ("앞으로 패스 성공률(%)", lambda v, m: 100 * v["fwd_pass_cmp"] / v["fwd_pass_att"] if v["fwd_pass_att"] else 0),
    "l90": ("긴 패스 성공/90", lambda v, m: v["long_pass_cmp"] / m * 90),
    "lpct": ("긴 패스 성공률(%)", lambda v, m: 100 * v["long_pass_cmp"] / v["long_pass_att"] if v["long_pass_att"] else 0),
    "kp": ("키패스/90", lambda v, m: v["key_passes"] / m * 90),
    "cr": ("크로스 시도/90", lambda v, m: v["cross_att"] / m * 90),
    "crp": ("크로스 성공률(%)", lambda v, m: 100 * v["cross_cmp"] / v["cross_att"] if v["cross_att"] else 0),
    "dr": ("드리블 성공/90", lambda v, m: v["dribble_won"] / m * 90),
    "sh": ("슈팅/90", lambda v, m: v["shots"] / m * 90),
    "son": ("유효 슈팅/90", lambda v, m: v["shots_on"] / m * 90),
    "tk": ("태클 성공/90", lambda v, m: v["tackle_won"] / m * 90),
    "int": ("인터셉트/90", lambda v, m: v["interceptions"] / m * 90),
    "air": ("공중볼 승률(%)", lambda v, m: 100 * v["aerial_won"] / v["aerial_att"] if v["aerial_att"] else 0),
    "gd": ("지상 경합 승률(%)", lambda v, m: 100 * v["ground_duel_won"] / v["ground_duel_att"] if v["ground_duel_att"] else 0),
    "rec": ("획득/90", lambda v, m: v["recoveries"] / m * 90),
    "g": ("골", lambda v, m: v["goals"]),
    "a": ("도움", lambda v, m: v["assists"]),
}


def cmd_leagueset(a):
    cols, rows = portal()
    names = json.loads(Path(a.names).read_text(encoding="utf-8"))
    out = []
    for n, teams in names:
        use = [r for r in rows if r[2].replace(" ", "") == n.replace(" ", "") and r[0] in teams.split()]
        if not use:
            print("!! 포털에 없음:", n, teams); continue
        v = {k: sum(num(r[i]) for r in use) for k, i in cols.items() if k not in ("team", "season", "name", "pos", "back_no")}
        m = v["minutes"]
        o = {"n": n, "team": "·".join(r[0] for r in use), "min": int(m), "pos": use[0][3]}
        for k, (_, f) in STATS.items():
            o[k] = round(f(v, m), 2) if m else 0
        out.append(o)
    S = [o for o in out if o["min"] >= a.min]
    print(f"{a.min}분 이상 {len(S)}명 / 미만 {[(o['n'], o['min']) for o in out if o['min'] < a.min]}")
    for k, (lab, _) in STATS.items():
        r = sorted(S, key=lambda o: -o[k])
        print(f"[{k}] {lab}: " + " / ".join(f"{i + 1}.{o['n']} {o[k]}" for i, o in enumerate(r)))
    if a.out:
        Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("저장:", a.out)


# ---------- check ----------
BAD = ("jeonbuk-lineup", "미리보기", "비공개", "FM20", "풋볼매니저", "TODO", "XX")
BLOCKS = {"hero", "article", "index", "odds", "figs", "pitch", "list", "table", "bars", "timeline", "signal", "cutout", "scatter", "box", "quiz", "photo", "quote"}


def cmd_check(a):
    p = Path(a.file)
    d = json.loads(p.read_text(encoding="utf-8"))
    err = []
    s = json.dumps(d, ensure_ascii=False)
    for b in BAD:
        if b in s:
            err.append(f"금지어 '{b}'")
    for k in ("no", "date", "headline", "summary", "strip", "pages", "assets", "special", "post_title", "publish_date"):
        if k not in d:
            err.append(f"키 없음: {k}")
    sp = d.get("special", {})
    if d.get("no") != p.stem:
        err.append("no가 파일 이름과 다르다")
    extra = sp.get("label")  # 연재 밖의 특별호(예: bento-book). 면 수가 더 많다
    kind, name = sp.get("kind", "특집"), sp.get("name", "벤투의 전북")  # 다른 칼럼(예: easy-1)은 kind와 name을 따로 둔다
    want = f"[{kind}] {name} {extra} - {sp.get('part')}" if extra else f"[{kind}] {name} {sp.get('seq')}/{sp.get('total')} - {sp.get('part')}"
    if sp.get("title_tag"):  # 제목 틀을 따로 정한 연재. 예: "[알고보면 쉬운 축구 시리즈] 2편 - 제목"
        want = f"[{sp['title_tag']}] {sp.get('label')} - {sp.get('title')}"
    if sp.get("key") == "easy":  # 칼럼 '알고 보면 쉬운 축구' (special/EASY.md)
        for k, v in (("kind", "칼럼"), ("category", "팁/정보"), ("name", "알고 보면 쉬운 축구"), ("title_tag", "알고보면 쉬운 축구 시리즈"),
                     ("post_at", "10:00"), ("label", f"{sp.get('seq')}편")):
            if sp.get(k) != v:
                err.append(f"special.{k}는 '{v}'")
        if d.get("no") != f"easy-{sp.get('seq')}":
            err.append("no는 easy-{seq}")
        if not sp.get("title") or not sp.get("part"):
            err.append("special.title, part 필요")
        if not sp.get("heights") and not sp.get("fit"):
            err.append("special.fit: true 필요(게시할 때 높이를 잰다)")
        if d.get("date") != d.get("publish_date"):
            err.append("date와 publish_date가 다르다")
        for q in SPECIAL_DIR.glob("easy-*.json"):
            if q.name in (p.name, "easy-series.json"):
                continue
            o = json.loads(q.read_text(encoding="utf-8"))
            if o.get("publish_date") == d.get("publish_date") or (o.get("special") or {}).get("part") == sp.get("part"):
                err.append(f"{q.name}과 게시일 또는 주제가 같다")
        if not any(b.get("type") == "pitch" and b.get("vertical") for pg in d.get("pages", []) for b in pg.get("blocks", [])):
            err.append("세로 경기장 그림(pitch, vertical)이 하나도 없다")
        if not any(b.get("type") == "quiz" for pg in d.get("pages", []) for b in pg.get("blocks", [])):
            err.append("퀴즈가 없다")
    if d.get("post_title") != want:
        err.append(f"post_title은 '{want}'")
    if not (9 <= len(d.get("pages", [])) <= (22 if extra else 13)):
        err.append(f"면 수 {len(d.get('pages', []))} (9~{22 if extra else 13}면)")
    lib = json.loads((NP / "img" / "library.json").read_text(encoding="utf-8"))["images"]
    for i, pg in enumerate(d.get("pages", []), 1):
        for b in pg.get("blocks", []):
            t = b.get("type")
            if t not in BLOCKS:
                err.append(f"{i}면 모르는 블록 {t}")
            img = b.get("image")
            if img and img not in d["assets"] and img not in lib:
                err.append(f"{i}면 사진 키 {img}가 assets/library에 없다")
            for it in b.get("items", []) or []:
                if isinstance(it, dict) and it.get("image") and it["image"] not in d["assets"] and it["image"] not in lib:
                    err.append(f"{i}면 사진 키 {it['image']}가 assets에 없다")
            if t == "odds" and i == 1:
                tot = sum(it["value"] for it in b["items"])
                if tot not in (100, 200):
                    err.append(f"1면 확률 합계 {tot}")
    srcs = [it for pg in d["pages"] for b in pg["blocks"] if b.get("kicker") == "출처" for it in b.get("items", [])]
    if len(srcs) < 8:
        err.append(f"출처 모음 {len(srcs)}개 (8개 이상)")
    if err:
        print("검사 실패:\n- " + "\n- ".join(err)); sys.exit(1)
    print(f"검사 통과: {p.name} · {d['post_title']} · {len(d['pages'])}면 · 출처 {len(srcs)}개")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("positions"); s.add_argument("--json", action="store_true"); s.set_defaults(f=cmd_positions)
    s = sub.add_parser("fotmob"); s.add_argument("--pos", required=True); s.add_argument("--min", type=int, default=800); s.set_defaults(f=cmd_fotmob)
    s = sub.add_parser("leagueset"); s.add_argument("--names", required=True); s.add_argument("--min", type=int, default=1000); s.add_argument("--out"); s.set_defaults(f=cmd_leagueset)
    s = sub.add_parser("check"); s.add_argument("file"); s.set_defaults(f=cmd_check)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
