"""영입 특집 · 서재민 (2026-12-26 발표, 2026-12-27 게시). 안내는 special/BENTO.md '영입 선수 특집'.

  python newspaper/scripts/signing/seo_jaemin.py newspaper/special/signing-seo-jaemin.json

숫자는 손으로 옮기지 않는다. 포털 기록(special/data), 전북 경기 자료(c_report), 5편의 비교 집합에서 계산해 넣고 assert로 다시 확인한다.
"""
from __future__ import annotations

import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
NP = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import bento_tools as bt  # noqa: E402
from season_player import matches  # noqa: E402

PID, NAME, DATE = "20220279", "서재민", "2026-12-27"
FOLIO = "영입 특집 · 서재민"

# ---------- 출처 ----------
U_CLUB = "https://hyundai-motorsfc.com/media/news/100939"
U_KL = "https://www.kleague.com/record/playerDetail.do?playerId=20220279"
U_PORTAL = "https://data.kleague.com"
U_MT = "https://www.mt.co.kr/sports/2026/03/17/2026031714223234445"
U_YNA = "https://v.daum.net/v/80or4LyO1I"
U_SS = "https://www.sportsseoul.com/news/read/1658344"
U_IS2 = "https://isplus.com/article/view/isp202611300154"
U_IS3 = "https://isplus.com/article/view/isp202612070129"
U_MT2 = "https://www.mt.co.kr/article/2026072215561886010"
U_KL4 = "https://www.kleague.com/news_view.do?seq=95118&orderBy=seq&viewOption=album"
U_KL11 = "https://www.kleague.com/news_view.do?seq=96991&orderBy=seq&viewOption=album"
U_NEWSPIM = "https://www.newspim.com/news/view/20261226000071"
U_FAIR = "https://www.youtube.com/watch?v=eh_GFVs2BRM"
U_FIFA = "https://www.fifatrainingcentre.com/media/native/world-cup-2022/report_133040.pdf"


def src(name, url):
    return {"source_name": name, "source_url": url}


# ---------- 1. 5편의 비교 집합 36명 ----------
cols, rows = bt.portal()
b5 = json.loads((NP / "special" / "bento-5.json").read_text(encoding="utf-8"))
b11 = json.loads((NP / "special" / "bento-11.json").read_text(encoding="utf-8"))
scatter5 = [b for pg in b5["pages"] for b in pg["blocks"] if b["type"] == "scatter"][0]
SKIP = ("team", "season", "name", "pos", "back_no")


def total(use):
    return {c: sum(bt.num(r[i]) for r in use) for c, i in cols.items() if c not in SKIP}


EXTRA = {
    "p90": lambda v, m: v["pass_att"] / m * 90,
    "fshare": lambda v, m: 100 * v["fwd_pass_att"] / v["pass_att"],
    "airn": lambda v, m: v["aerial_att"] / m * 90,
    "min": lambda v, m: m,
}
SET = []
for it in scatter5["items"]:
    cand = [r for r in rows if r[2].replace(" ", "") == it["label"].replace(" ", "")]
    hit = None
    for k in range(1, len(cand) + 1):
        for use in itertools.combinations(cand, k):
            v = total(use)
            m = v["minutes"]
            if m and v["pass_att"] and abs(100 * v["pass_cmp"] / v["pass_att"] - it["x"]) < 0.11 and abs(v["fwd_pass_cmp"] / m * 90 - it["y"]) < 0.11:
                hit = (use, v)
                break
        if hit:
            break
    assert hit, f"5편 비교 집합과 맞지 않는다: {it['label']}"
    use, v = hit
    o = {"n": it["label"], "team": "·".join(r[0] for r in use), "raw": v}
    for k, (_, f) in bt.STATS.items():
        o[k] = f(v, v["minutes"])
    for k, f in EXTRA.items():
        o[k] = f(v, v["minutes"])
    SET.append(o)
assert len(SET) == 36
BY = {o["n"]: o for o in SET}
S = BY[NAME]
assert S["team"] == "인천"


def rank(name, key):
    return 1 + sum(1 for o in SET if o[key] > BY[name][key] + 1e-9)


def R(key, name=NAME):
    return f"{rank(name, key)}위"


def jb(name):
    """비교 집합에 없는 전북 선수(감보아, 맹성웅)의 포털 기록."""
    use = [r for r in rows if r[2] == name and r[0] == "전북"]
    assert use, name
    v = total(use)
    o = {"n": name, "raw": v}
    for k, (_, f) in bt.STATS.items():
        o[k] = f(v, v["minutes"])
    for k, f in EXTRA.items():
        o[k] = f(v, v["minutes"])
    return o


raw = S["raw"]
MIN = int(raw["minutes"])
assert (MIN, int(raw["goals"]), int(raw["assists"])) == (3551, 1, 2)
assert rank(NAME, "min") == 1 and rank(NAME, "pct") == 8 and rank(NAME, "air") == 3
assert rank(NAME, "f90") == 14 and rank(NAME, "lpct") == 6 and rank(NAME, "tk") == 9 and rank(NAME, "dr") == 4
assert rank(NAME, "sh") == 27 and rank(NAME, "son") == 26 and rank(NAME, "fshare") == 27 and rank(NAME, "p90") == 10
assert rank(NAME, "rec") == 14 and rank(NAME, "int") == 16 and rank(NAME, "kp") == 16 and rank(NAME, "fpct") == 12
assert rank("강상윤", "air") == 35 and rank("강상윤", "rec") == 33 and rank("강상윤", "p90") == 26 and rank("강상윤", "fpct") == 4
PCT, F90, FPCT, LPCT, AIR = S["pct"], S["f90"], S["fpct"], S["lpct"], S["air"]
assert (round(PCT, 1), round(F90, 1), round(FPCT, 1), round(LPCT, 1), round(AIR, 1)) == (88.2, 12.6, 72.6, 74.4, 64.1)


def f1(x):
    return f"{x:.1f}"


def f2(x):
    return f"{x:.2f}"


# ---------- 2. 전북과 만난 네 경기 ----------
def vs_jeonbuk():
    out = []
    for m, d in matches():
        meta = d["meta"]
        if "K18" not in (meta["home"]["team_id"], meta["away"]["team_id"]):
            continue
        side = "home" if meta["home"]["team_id"] == "K18" else "away"
        other = "away" if side == "home" else "home"
        gk = {p["player_id"] for s in ("home", "away") for p in d["lineup"][s] if p["position"] == "GK"}
        gx = defaultdict(list)
        for e in d["events"]:
            if str(e.get("PLAYER_ID")) in gk and e.get("START_POINT_X") is not None:
                gx[(e["TEAM_ID"], e["PERIOD_ID"])].append(e["START_POINT_X"])
        flip = {k: mean(v) > 50 for k, v in gx.items()}

        def norm(e):
            x, y = e.get("START_POINT_X"), e.get("START_POINT_Y")
            if x is None or y is None:
                return None
            if flip.get(("K18", e["PERIOD_ID"]), False):
                x, y = 100 - x, 100 - y
            return x * 1.05, y * 0.68  # m: 인천 골문에서, 왼쪽 터치라인에서

        passes = [e for e in d["events"] if e.get("TEAM_ID") == "K18" and e.get("TYPE_DETAIL_CD") in ("PSS", "PSU")]
        pos = []
        for p in d["lineup"][side]:
            if p["position"] == "GK" or not p.get("starter"):
                continue
            pts = [norm(e) for e in passes if str(e.get("PLAYER_ID")) == p["player_id"] and e.get("PERIOD_ID") in (1, "1")]
            pts = [q for q in pts if q]
            if len(pts) >= 5:
                pos.append({"name": p["name"], "pos": p["position"], "x": mean(q[0] for q in pts), "y": mean(q[1] for q in pts), "n": len(pts)})
        me_l = [p for p in d["lineup"][side] if p["player_id"] == PID][0]
        assert me_l["starter"] and me_l["out_minute"] is None, "네 경기 모두 선발로 나서 교체 없이 끝까지 뛰었다"
        mine = [e for e in passes if str(e.get("PLAYER_ID")) == PID]
        ok = sum(e["TYPE_DETAIL_CD"] == "PSS" for e in mine)
        starts = [norm(e) for e in mine]
        cnt = Counter(str(e.get("PLAYER_ID")) for e in passes)
        nm = {p["player_id"]: p for p in d["lineup"][side]}
        field = sorted(((v, nm[k]["name"]) for k, v in cnt.items() if k in nm and nm[k]["position"] not in ("GK", "DF")), reverse=True)
        me = [q for q in pos if q["name"] == NAME][0]
        mids = [q for q in pos if q["pos"] == "MF" and q["name"] != NAME and 17 <= q["y"] <= 51]
        partner = min(mids, key=lambda q: abs(q["x"] - me["x"]))
        out.append({
            "date": m["date"], "round": meta["round"], "venue": meta["venue"], "home": side == "home",
            "gf": meta["score"][side], "ga": meta["score"][other], "pos": pos, "me": me, "partner": partner,
            "side": "왼쪽" if me["y"] < partner["y"] else "오른쪽", "ok": ok, "att": len(mine), "minutes": me_l["minutes"],
            "thirds": Counter("own" if q[0] < 35 else "mid" if q[0] < 70 else "opp" for q in starts),
            "field_top": field[0], "field_rank": 1 + sum(1 for v, _ in field if v > len(mine)),
        })
    return out


VS = vs_jeonbuk()
assert [g["date"] for g in VS] == ["2026-04-21", "2026-07-18", "2026-08-30", "2026-12-06"]
assert [(g["gf"], g["ga"]) for g in VS] == [(2, 1), (1, 0), (1, 1), (1, 2)]
assert [g["side"] for g in VS] == ["왼쪽", "오른쪽", "왼쪽", "오른쪽"]
assert [g["partner"]["name"] for g in VS] == ["이명주", "이명주", "이명주", "이민혁"]
assert [(g["ok"], g["att"]) for g in VS] == [(51, 58), (42, 49), (39, 44), (54, 58)]
assert all(g["field_rank"] == 1 for g in VS), "수비수·골키퍼를 뺀 인천 선수 가운데 패스 시도 1위(공동 포함)"
V_OK, V_ATT = sum(g["ok"] for g in VS), sum(g["att"] for g in VS)
assert (V_OK, V_ATT) == (186, 209)
V_PCT = 100 * V_OK / V_ATT
V_MIN = sum(g["minutes"] for g in VS)
TH = sum((g["thirds"] for g in VS), Counter())
assert (TH["own"], TH["mid"], TH["opp"]) == (34, 130, 45)
XS = [g["me"]["x"] for g in VS]
assert (round(min(XS), 1), round(max(XS), 1)) == (51.9, 54.2)
DEEPER = sum(1 for g in VS if g["me"]["x"] < g["partner"]["x"])
assert DEEPER == 3

# ---------- 3. 활동량(보도에 실린 연맹 자료) ----------
KM_TOTAL, KM_GAMES = 395.382, 36  # 일간스포츠 2026.12.01, 37라운드 기준
KM_AVG = KM_TOTAL / KM_GAMES
assert round(KM_AVG, 2) == 10.98

# ---------- 4. 다시 계산한 확률(편집부 전망) ----------
ODDS = [("강상윤", "player:20220276", 72, 75), ("서재민", "kl:20220279", 62, None), ("이영재", "player:20150104", 28, 35),
        ("김진규", "player:20150052", 14, 30), ("이수빈", "player:20190124", 8, 15), ("새 영입", None, 16, 45)]
assert sum(o[2] for o in ODDS) == 200
old5 = {i["label"]: i["value"] for i in [b for b in b5["pages"][0]["blocks"] if b["type"] == "odds"][0]["items"]}
assert all(old5[n] == o for n, _, _, o in ODDS if o is not None)

# ---------- 사진 ----------
assets = {"kl:20220279": {"src": "https://d2tfp74nsbbrkr.cloudfront.net/v1/player/2026/K18/player_20220279.png", "alt": "서재민",
                          "credit": "사진 K리그 공식 선수 프로필(2026시즌 인천)"}}
for src_file in (b5, b11):
    for k, v in src_file["assets"].items():
        if k.startswith("player:"):
            assets[k] = v
P = {v["alt"]: k for k, v in assets.items()}
for need in ("송범근", "조위제", "박지수", "최우진", "김태현", "감보아", "강상윤", "이영재", "이승우", "이동준", "티아고", "김진규", "이수빈"):
    assert need in P, need


# ---------- 그림 ----------
def data_pitch(g, title, caption):
    """전반전 패스 평균 위치(m)를 경기장 좌표(x 0~100, y 0~64)로."""
    players = []
    order = sorted(g["pos"], key=lambda q: (q["name"] == NAME, q["name"] == g["partner"]["name"]))  # 서재민을 맨 위에 그린다
    for q in order:
        p = {"x": round(q["x"] / 105 * 100, 1), "y": round(q["y"] / 68 * 64, 1), "t": q["name"].split()[-1], "w": 1}
        if q["name"] == NAME:
            p["s"] = "hot"
        elif q["name"] == g["partner"]["name"]:
            p["s"] = "sub"
        players.append(p)
    return {"type": "pitch", "span": 6, "rule_top": True, "anim": False, "title": title, "caption": caption, "players": players}


G1, G4 = VS[0], VS[3]

pitch_build = {
    "type": "pitch", "span": 12, "rule_top": True,
    "title": "역할 ① 공을 잡았을 때 · 내려와서 받고, 앞으로 잇는다",
    "caption": "왼쪽이 우리 골문. 점선 원이 4-3-3으로 선 처음 자리다. 두 센터백이 벌어지고 수비형 미드필더(DM)가 그 사이로 내려가면, 서재민(금색)도 왼쪽 센터백 앞까지 내려온다. "
               "같은 때 강상윤은 상대 미드필더 뒤로 올라간다. 공은 골키퍼에서 왼쪽 센터백, 서재민을 거쳐 강상윤에게 간다. 5편 설계도의 '낮은 중앙 미드필더' 자리에 서재민을 세웠다. "
               "다른 이름은 11편의 자리별 1순위다. 수비형 미드필더는 정해지지 않아 이름을 비웠다. 편집부 전망",
    "players": [
        {"x": 10, "y": 32, "t": "송범근", "w": 1, "fx": 5, "fy": 32},
        {"x": 20, "y": 12, "t": "박지수", "w": 1, "fx": 22, "fy": 24},
        {"x": 20, "y": 52, "t": "조위제", "w": 1, "fx": 22, "fy": 40},
        {"x": 27, "y": 32, "t": "DM", "fx": 38, "fy": 32},
        {"x": 56, "y": 5, "t": "최우진", "w": 1, "fx": 30, "fy": 8},
        {"x": 56, "y": 59, "t": "김태현", "w": 1, "fx": 30, "fy": 56},
        {"x": 36, "y": 20, "t": "서재민", "w": 1, "s": "hot", "fx": 50, "fy": 22},
        {"x": 62, "y": 40, "t": "강상윤", "w": 1, "s": "sub", "fx": 52, "fy": 42},
        {"x": 76, "y": 12, "t": "LW"}, {"x": 76, "y": 52, "t": "RW"}, {"x": 86, "y": 32, "t": "ST"},
        {"x": 48, "y": 26, "s": "opp"}, {"x": 50, "y": 40, "s": "opp"}, {"x": 30, "y": 26, "s": "opp"},
    ],
    "arrows": [{"x1": 11, "y1": 31, "x2": 19, "y2": 14, "s": "hot"}, {"x1": 21, "y1": 13, "x2": 35, "y2": 19, "s": "hot"},
               {"x1": 37, "y1": 21, "x2": 61, "y2": 39, "s": "hot"}],
}

pitch_press = {
    "type": "pitch", "span": 6, "rule_top": True, "sync": True,
    "title": "공을 잃은 바로 뒤 · 가까운 사람이 먼저 누른다",
    "caption": "오른쪽이 상대 골문. 상대 진영 왼쪽에서 공을 잃었다. 가장 가까운 서재민(금색)이 물러서지 않고 공을 가진 상대(바로 앞의 회색)에게 다가간다. 같은 순간 강상윤은 가운데로 나가는 패스 길을 막고, "
               "수비형 미드필더(DM)는 한 칸 올라와 뒤를 받친다. 세 사람이 함께 움직인다. 벤투가 인터뷰에서 말한 '공을 잃은 바로 뒤의 반응'을 그렸다. 편집부 풀이",
    "players": [
        {"x": 63, "y": 22, "t": "서재민", "w": 1, "s": "hot", "fx": 55, "fy": 20},
        {"x": 65, "y": 32, "t": "강상윤", "w": 1, "s": "sub", "fx": 62, "fy": 42},
        {"x": 50, "y": 30, "t": "DM", "fx": 42, "fy": 32},
        {"x": 67, "y": 20, "s": "opp"}, {"x": 72, "y": 34, "s": "opp"}, {"x": 60, "y": 36, "s": "opp"},
    ],
}

pitch_cover = {
    "type": "pitch", "span": 6, "rule_top": True, "sync": True,
    "title": "풀백이 올라간 뒤 · 빈 곳으로 달려간다",
    "caption": "오른쪽이 상대 골문. 왼쪽 풀백 최우진이 높이 올라간 사이 공을 잃었고, 상대(회색)가 그 뒤 빈 곳으로 달린다. 서재민(금색)이 같은 순간 왼쪽 뒤로 달려 그 길을 막는다. "
               "수비형 미드필더(DM)는 가운데 자리를 지킨다. 구단이 발표문에서 꼽은 '넓은 활동 반경을 바탕으로 한 수비 커버'를 그렸다. 편집부 풀이",
    "players": [
        {"x": 70, "y": 6, "t": "최우진", "w": 1},
        {"x": 24, "y": 22, "t": "박지수", "w": 1},
        {"x": 34, "y": 32, "t": "DM"},
        {"x": 38, "y": 12, "t": "서재민", "w": 1, "s": "hot", "fx": 52, "fy": 24},
        {"x": 44, "y": 7, "s": "opp", "fx": 58, "fy": 9},
    ],
}

pitch_4231 = {
    "type": "pitch", "span": 7, "rule_top": True,
    "title": "역할 ② 4-2-3-1이라면 · 3선의 둘 가운데 한 명",
    "caption": "왼쪽이 우리 골문. 점선 원이 4-3-3 자리다. 강상윤이 최전방 바로 뒤로 올라가고, 서재민(금색)이 수비형 미드필더(DM) 옆으로 내려와 3선을 둘로 만든다. "
               "11편의 4-2-3-1 그림에서 이영재가 서던 자리에 서재민을 세웠다. 편집부 전망",
    "players": [
        {"x": 5, "y": 32, "t": "송범근", "w": 1}, {"x": 22, "y": 24, "t": "박지수", "w": 1}, {"x": 22, "y": 40, "t": "조위제", "w": 1},
        {"x": 30, "y": 8, "t": "최우진", "w": 1}, {"x": 30, "y": 56, "t": "김태현", "w": 1},
        {"x": 38, "y": 39, "t": "DM", "fx": 38, "fy": 32},
        {"x": 40, "y": 25, "t": "서재민", "w": 1, "s": "hot", "fx": 50, "fy": 22},
        {"x": 66, "y": 32, "t": "강상윤", "w": 1, "s": "sub", "fx": 52, "fy": 42},
        {"x": 72, "y": 10, "t": "LW"}, {"x": 72, "y": 54, "t": "RW"}, {"x": 86, "y": 32, "t": "ST"},
    ],
}

pitch_xi = {
    "type": "pitch", "vertical": True, "span": 7, "rule_top": True, "anim": False,
    "title": "서재민이 들어간 4-3-3",
    "caption": "아래가 우리 골문, 위가 상대 골문이다. 11편 '벤투의 베스트 11'에서 왼쪽 중앙 미드필더 자리만 서재민(금색)으로 바꿨다. 나머지 열 명은 11편의 자리별 1순위 그대로다. "
               "서재민의 사진은 2026시즌 인천 프로필이다. 편집부 전망",
    "players": [
        {"x": 6, "y": 32, "n": "송범근", "image": P["송범근"]},
        {"x": 22, "y": 22, "n": "박지수", "image": P["박지수"]}, {"x": 22, "y": 42, "n": "조위제", "image": P["조위제"]},
        {"x": 30, "y": 7, "n": "최우진", "image": P["최우진"]}, {"x": 30, "y": 57, "n": "김태현", "image": P["김태현"]},
        {"x": 40, "y": 32, "n": "감보아", "image": P["감보아"]},
        {"x": 54, "y": 20, "n": "서재민", "image": "kl:20220279", "s": "hot"},
        {"x": 60, "y": 44, "n": "강상윤", "image": P["강상윤"]},
        {"x": 78, "y": 8, "n": "이승우", "image": P["이승우"]}, {"x": 78, "y": 56, "n": "이동준", "image": P["이동준"]},
        {"x": 88, "y": 32, "n": "티아고", "image": P["티아고"]},
    ],
}

# ---------- 표에 넣을 값 ----------
GAM, MAENG = jb("감보아"), jb("맹성웅")


def cmp_row(o, extra=""):
    return (f"패스 시도 {f1(o['p90'])}개 · 성공률 {f1(o['pct'])}% · 앞으로 성공한 패스 {f1(o['f90'])}개 · 키패스 {f2(o['kp'])}개 · "
            f"태클 성공 {f2(o['tk'])}개 · 획득 {f1(o['rec'])}개 · 공중볼 {f1(o['air'])}%{extra}")


def result(g):
    if g["gf"] > g["ga"]:
        return f"인천 {g['gf']}-{g['ga']} 승"
    if g["gf"] < g["ga"]:
        return f"전북 {g['ga']}-{g['gf']} 승"
    return f"{g['gf']}-{g['ga']} 무"


def md(d):
    return f"{int(d[5:7])}월 {int(d[8:10])}일"


vs_items = [{"label": f"{g['round']}라운드 · {md(g['date'])} · {'인천' if g['home'] else '전주'}",
             "value": f"{result(g)} · 중앙의 {g['side']} (짝 {g['partner']['name']}) · 패스 {g['att']}개 중 {g['ok']}개 성공 · {g['minutes']}분"} for g in VS]

scatter = {
    "type": "scatter", "span": 12, "rule_top": True,
    "title": "K리그1 중앙 미드필더 36명 · 패스 성공률과 앞으로 성공한 패스",
    "caption": "5편과 같은 36명, 같은 그림이다. 파란색이 서재민(인천 기록), 금색은 올 시즌 전북 선수(이수빈은 김천 기록)다. 오른쪽 위일수록 잘 잃지 않고 공을 많이 앞으로 옮긴다. "
               "5편 그림에는 서재민의 앞으로 성공한 패스가 12.7개로 찍혔는데, 반올림을 바로잡아 12.6개로 옮겼다. 기록 출처 K리그 데이터포털",
    "axes": scatter5["axes"], "xlabel": scatter5["xlabel"], "ylabel": scatter5["ylabel"],
    "items": [{"label": o["n"], "x": round(o["pct"], 1), "y": round(o["f90"], 1),
               "state": "pick" if o["n"] == NAME else "hot" if o["n"] in ("강상윤", "이영재", "김진규", "이수빈") else ""} for o in SET],
}
assert sum(1 for i in scatter["items"] if i["state"] == "hot") == 4

# ---------- 본문 ----------
pages = []


def page(tab, teaser, blocks):
    pages.append({"tab": tab, "teaser": teaser, "folio": FOLIO, "blocks": blocks})


# 1면
page(FOLIO, "", [
    {"type": "hero", "span": 12, "rule_top": False, "image": "interior", "kicker": "영입 특집 · 서재민",
     "title": "가장 오래 뛴 미드필더가 왔다. 벤투의 중원에서 맡을 일",
     "dek": "12월 26일 전북이 인천의 미드필더 서재민 영입을 발표했다. 어떤 선수인지, 벤투 감독 아래서 어떤 일을 맡을 수 있는지 기록과 그림으로 풀었다",
     "caption": "전주월드컵경기장. 서재민은 올 시즌 이곳에서 인천 선수로 두 번 뛰었다(4월 21일, 12월 6일)"},
    {"type": "article", "span": 8, "rule_top": False, "title": None, "variant": "lead", "byline": "특집 편집부", "paragraphs": [
        "12월 26일 전북현대가 인천 유나이티드 미드필더 서재민의 영입을 발표했다. 12월 10일 파울루 벤투 감독을 선임한 뒤 구단이 발표한 첫 선수 영입이다. 구단은 발표문 제목에 '활동량 1위'라는 말을 붙였다.",
        f"2003년 9월 16일생, 178cm. 올 시즌 K리그1 37경기에서 1골 2도움을 남겼다. 골과 도움만 보면 눈에 띄는 숫자가 아니다. 그런데 K리그 데이터포털 기준 출전 시간 {MIN:,}분은 "
        "리그 중앙 미드필더 36명 가운데 가장 길었다. 한국프로축구연맹이 라운드마다 발표하는 '베스트 러너'에서는 개막 뒤 세 라운드 연속 리그 1위였다.",
        "'벤투의 전북' 5편은 벤투의 중앙 미드필더를 가장 많이 뛰고, 어디에나 서는 선수로 정리했다. 그 자리의 '새 영입' 몫은 두 자리 200% 가운데 45%로 봤다. "
        "11편은 공식 발표가 나오면 다시 계산하겠다고 적었다. 이번 특집이 그 계산이다.",
        "역할과 확률은 감독이나 구단이 밝힌 기용 계획이 아니다. 지난 기록과 벤투 감독이 대표팀에서 맡긴 일을 맞춰 본 편집부의 풀이다.",
    ]},
    {"type": "index", "span": 4, "rule_top": False},
    {"type": "odds", "span": 12, "rule_top": True, "title": "한눈에 보는 결론 · 다시 계산한 벤투의 주전 중앙 미드필더 확률",
     "caption": "2027시즌 리그 경기의 절반 이상을 중앙 미드필더(수비형 미드필더 앞의 두 자리)로 선발 출전할 확률. 두 자리라서 합계는 200%다. "
                "5편(12월 19일)의 숫자는 강상윤 75%, 이영재 35%, 김진규 30%, 이수빈 15%, 새 영입 45%였다. 편집부 전망",
     "items": [{**({"image": img} if img else {}), "label": n, "value": v} for n, img, v, _ in ODDS]},
])

# 2면
page("서재민은 누구인가", "2003년생, 프로 리그 101경기", [
    {"type": "cutout", "span": 4, "rule_top": False, "image": "kl:20220279", "big": "101",
     "paragraphs": ["서재민 · 통산 101경기", "2003년 9월 16일생 · 178cm 73kg", "미드필더 · 5골 5도움"], "caption": "서재민"},
    {"type": "article", "span": 8, "rule_top": False, "kicker": "이력", "title": "서울 유스에서 이랜드, 인천을 거쳐 전주로", "paragraphs": [
        "구단 발표문에 따르면 서재민은 오산고 출신이다. 오산고는 FC서울의 유스팀이다. K리그 공식 기록에는 2023년 FC서울 소속으로 올라 있지만 그해 리그 출전은 없다.",
        "2024년 K리그2 서울 이랜드로 옮겨 리그 29경기에서 2골 1도움을 남겼다. 그해 K리그2 영플레이어상을 받았다. 2025년에도 서울 이랜드에서 리그 31경기 2골 2도움을 기록했다. "
        "두 시즌 동안 플레이오프에도 4경기(2024년 3경기, 2025년 1경기) 나섰다.",
        "2026년 인천 유나이티드로 옮겨 처음 K리그1 경기에 나섰다. 37경기 1골 2도움이다. 한국프로축구연맹 발표에 따르면 올 시즌 4월과 11월 두 차례 K리그 이달의 영플레이어상을 받았다. "
        "4월에는 연맹 기술연구그룹(TSG) 평균 평점이 7.32점으로 후보 가운데 1위였다. "
        "K리그1과 K리그2, 플레이오프를 더한 통산 기록은 101경기 5골 5도움이다.",
        "계약 기간과 조건은 구단 발표문에 없다. 스포츠서울은 12월 23일 전북이 서재민에게 걸린 바이아웃 금액을 내고 영입한다고 보도했다. 금액은 기사에 없다.",
    ]},
    {"type": "table", "span": 7, "rule_top": True, "title": "시즌별 기록", "caption": "K리그 공식 선수 기록. 2023년은 FC서울 소속으로 리그 출전이 없다",
     "items": [{"label": "2023 · FC서울", "value": "리그 출전 없음"},
               {"label": "2024 · 서울 이랜드 (K리그2)", "value": "29경기 2골 1도움 · 플레이오프 3경기"},
               {"label": "2025 · 서울 이랜드 (K리그2)", "value": "31경기 2골 2도움 · 플레이오프 1경기"},
               {"label": "2026 · 인천 (K리그1)", "value": "37경기 1골 2도움"},
               {"label": "통산", "value": "101경기 5골 5도움"}]},
    {"type": "box", "span": 5, "rule_top": True, "variant": "light", "kicker": "구단이 꼽은 장점", "title": "활동량, 축구 지능, 간결한 볼 배급", "paragraphs": [
        "전북은 발표문에서 서재민을 왕성한 활동량과 뛰어난 축구 지능, 간결한 볼 배급 능력을 갖춘 중앙 미드필더라고 소개했다.",
        "가장 큰 장점으로는 세 가지를 들었다. 상대 공격을 끊기 위한 적극적인 압박, 넓은 활동 반경을 바탕으로 한 수비 커버, 공격 전개 과정에서의 끊임없는 움직임이다.",
        "발표문은 벤투 감독의 전술 구상 아래 그가 새로운 중원 핵심 자원으로 성장할 수 있을 것으로 전망한다고도 적었다. 어느 자리에 세울지는 적지 않았다.",
    ]},
])

# 3면
page("'활동량 1위'의 근거", "연맹이 잰 거리, 한 경기 13km", [
    {"type": "article", "span": 7, "rule_top": False, "kicker": "뛴 거리", "title": "'활동량 1위'는 어디서 나온 말인가", "paragraphs": [
        "한국프로축구연맹은 라운드마다 가장 많은 거리를 뛴 여섯 명을 '베스트 러너'로 발표한다. 구단 발표문 제목의 '활동량'은 이 자료에서 쓰는 말이다.",
        "3월 17일 머니투데이에 따르면 서재민은 1라운드 서울전에서 12.288km, 3라운드 포항전에서 12.841km를 뛰었고, 2라운드까지 더해 개막 뒤 세 라운드 연속 리그 1위였다. "
        "연맹은 이 자료를 공개하기 시작한 2025시즌 30라운드 이후 세 라운드 연속 1위는 처음이라고 밝혔다.",
        "4월 29일 연합뉴스는 연맹 자료를 인용해, 그가 10라운드까지 여섯 번 라운드 1위에 올랐고 10라운드까지 나온 한 경기 기록 가운데 1~3위가 모두 그의 것이라고 전했다. "
        "7라운드 울산전 13.411km, 4라운드 대전전 13.297km가 그 안에 있다.",
        f"12월 1일 일간스포츠는 37라운드 기준으로 그가 {KM_GAMES}경기에서 {KM_TOTAL}km를 뛰어 이 부문 1위라고 전했다. 한 경기에 {KM_AVG:.2f}km다. 머니투데이(7월 22일)에 따르면 개막 뒤 19경기를 모두 선발로 나서 끝까지 뛰었다.",
        "확인하지 못한 것도 있다. 마지막 38라운드까지 더한 숫자는 찾지 못했다. 구단 발표문도 '활동량 1위'가 어느 기간의 순위인지는 적지 않았다.",
    ]},
    {"type": "figs", "span": 5, "rule_top": False, "title": "오래, 그리고 많이", "items": [
        {"value": f"{MIN:,}분", "label": "2026 K리그1 출전 시간 · 중앙 미드필더 36명 중 1위 (데이터포털)"},
        {"value": "37경기", "label": "인천의 리그 38경기 가운데"},
        {"value": f"{KM_TOTAL}km", "label": f"37라운드까지 {KM_GAMES}경기에서 뛴 거리 (일간스포츠)"},
        {"value": "6번", "label": "1~10라운드 '베스트 러너' 라운드 1위 (연합뉴스)"}]},
    {"type": "bars", "span": 7, "rule_top": True, "title": "서재민이 한 경기에 뛴 거리",
     "caption": "연맹 '베스트 러너' 자료를 전한 머니투데이(3월 17일, 7월 22일), 연합뉴스(4월 29일), 일간스포츠(12월 1일). 2라운드 광주전은 두 매체의 숫자가 13.443km와 13.433km로 달라 싣지 않았다",
     "items": [{"label": "7라운드 울산전", "value": 13.411, "text": "13.411km", "state": "green"},
               {"label": "4라운드 대전전", "value": 13.297, "text": "13.297km"},
               {"label": "3라운드 포항전", "value": 12.841, "text": "12.841km"},
               {"label": "1라운드 서울전", "value": 12.288, "text": "12.288km"},
               {"label": "18라운드 전북전", "value": 11.983, "text": "11.983km (라운드 1위)", "state": "hot"},
               {"label": "37라운드까지 평균", "value": round(KM_AVG, 2), "text": f"{KM_AVG:.2f}km"}]},
    {"type": "box", "span": 5, "rule_top": True, "variant": "dark", "kicker": "벤투와 이어지는 곳", "title": "벤투의 중원도 가장 많이 뛰었다", "paragraphs": [
        "5편에서 본 대로 2022년 카타르 월드컵 조별리그 세 경기에서 한국 선수 가운데 가장 많이 뛴 선수는 중앙 미드필더 황인범이었다. 우루과이전 11.8km, 가나전 11.9km, 포르투갈전 12.6km다(FIFA 경기 보고서).",
        "대회도, 거리를 재는 장비도 다르다. 두 선수의 숫자를 그대로 견줄 수는 없다. 벤투의 팀에서 가장 많이 뛴 자리가 중앙 미드필더였다는 점만 같다.",
    ]},
])

# 4면
page("기록으로 본 서재민", "잘 잃지 않고, 몸싸움에서 이긴다", [
    {"type": "article", "span": 7, "rule_top": False, "kicker": "리그 안의 자리", "title": "잘 잃지 않는다. 앞으로 보내는 일은 가운데쯤이다", "paragraphs": [
        "5편에서 쓴 비교 집합을 그대로 썼다. FotMob이 주 포지션을 중앙 미드필더로 적고 K리그 데이터포털 기준 1,000분 이상 뛴 K리그1 선수에 전북의 강상윤과 김진규를 더한 36명이다. 서재민은 그때도 이 안에 있었다.",
        f"앞쪽에 있는 기록은 정확도와 경합이다. 패스 성공률 {f1(PCT)}%는 {R('pct')}, 긴 패스 성공률 {f1(LPCT)}%는 {R('lpct')}다. 공중볼은 {int(raw['aerial_att'])}번 다퉈 {int(raw['aerial_won'])}번 이겼다. "
        f"승률 {f1(AIR)}%로 {R('air')}다. 다만 공중볼을 다툰 횟수는 90분당 {f2(S['airn'])}번으로 {R('airn')}다. 자주 뜨는 선수는 아니다. 태클 성공은 90분당 {f2(S['tk'])}개로 {R('tk')}, "
        f"드리블 성공은 {f2(S['dr'])}개로 {R('dr')}다.",
        f"가운데쯤인 기록은 공을 앞으로 옮기는 일이다. 앞으로 성공한 패스는 90분당 {f1(F90)}개로 {R('f90')}, 그 성공률 {f1(FPCT)}%는 {R('fpct')}다. "
        f"키패스 {f2(S['kp'])}개는 {R('kp')}, 획득 {f1(S['rec'])}개는 {R('rec')}, 인터셉트 {f2(S['int'])}개는 {R('int')}다.",
        f"뒤쪽에 있는 기록은 마무리다. 슈팅은 90분당 {f2(S['sh'])}개로 {R('sh')}, 유효 슈팅은 {f2(S['son'])}개로 {R('son')}다. 전체 패스 가운데 앞으로 보낸 패스의 비중은 {f1(S['fshare'])}%로 {R('fshare')}다. "
        "옆과 뒤로 안전하게 잇는 패스가 많았다는 뜻이다.",
    ]},
    {"type": "table", "span": 5, "rule_top": False, "title": "36명 가운데 서재민의 순위",
     "caption": "2026 K리그1, 인천 기록. 90분당 숫자는 데이터포털의 출전 시간으로 나눴다. 순위는 5편 비교 집합 36명 안의 순위",
     "items": [{"label": "출전 시간", "value": f"{MIN:,}분 · {R('min')}"},
               {"label": "패스 성공률", "value": f"{f1(PCT)}% · {R('pct')}"},
               {"label": "패스 시도 (90분당)", "value": f"{f1(S['p90'])}개 · {R('p90')}"},
               {"label": "긴 패스 성공률", "value": f"{f1(LPCT)}% · {R('lpct')}"},
               {"label": "공중볼 승률", "value": f"{f1(AIR)}% · {R('air')}"},
               {"label": "태클 성공 (90분당)", "value": f"{f2(S['tk'])}개 · {R('tk')}"},
               {"label": "앞으로 성공한 패스 (90분당)", "value": f"{f1(F90)}개 · {R('f90')}"},
               {"label": "획득 (90분당)", "value": f"{f1(S['rec'])}개 · {R('rec')}"},
               {"label": "키패스 (90분당)", "value": f"{f2(S['kp'])}개 · {R('kp')}"},
               {"label": "슈팅 (90분당)", "value": f"{f2(S['sh'])}개 · {R('sh')}"}]},
    scatter,
])

# 5면
page("전북이 직접 본 서재민", "올 시즌 네 번 만나 네 번 모두 끝까지 뛰었다", [
    {"type": "article", "span": 7, "rule_top": False, "kicker": "맞대결", "title": "네 경기, 왼쪽에 두 번 오른쪽에 두 번", "paragraphs": [
        f"서재민은 올 시즌 전북과의 리그 네 경기에 모두 선발로 나서 교체 없이 끝까지 뛰었다. 추가 시간을 더해 {V_MIN}분이다. 인천은 이 네 경기에서 2승 1무 1패를 했다. "
        "인천이 1-0으로 이긴 7월 18일 경기에서 그는 11.983km를 뛰어 그 라운드 리그 전체 1위였다(머니투데이 7월 22일).",
        "인천은 네 경기 모두 수비 넷 앞에 중앙 미드필더 둘을 세웠다. 서재민은 그 둘 가운데 한 명이었다. 전반전 패스를 시작한 자리의 평균으로 보면 4월과 8월에는 왼쪽, 7월과 12월에는 오른쪽에 섰다. "
        "짝은 세 번이 이명주, 마지막 경기가 이민혁이었다.",
        f"높이는 거의 같았다. 네 경기 전반전 평균 위치는 인천 골문에서 {f1(min(XS))}~{f1(max(XS))}m였다. 경기장 길이를 105m로 보면 하프라인(52.5m) 언저리다. "
        f"네 번 가운데 세 번은 짝보다 조금 뒤였다.",
        f"패스는 네 경기에서 {V_ATT}개를 시도해 {V_OK}개를 성공했다. 성공률 {f1(V_PCT)}%다. 패스를 시작한 곳은 경기장을 셋으로 나눈 가운데 구역이 {TH['mid']}개로 가장 많았고, "
        f"상대 쪽 구역이 {TH['opp']}개, 인천 쪽 구역이 {TH['own']}개였다. 네 경기 모두 인천에서 수비수와 골키퍼를 뺀 선수 가운데 패스를 가장 많이 시도했다. 8월 경기는 이청용과 같은 44개였다.",
    ]},
    {"type": "table", "span": 5, "rule_top": False, "title": "2026 K리그1 전북전의 서재민",
     "caption": "자리는 전반전 패스를 시작한 곳의 평균으로 가렸다. 출전 시간은 추가 시간 포함. 전북 경기 기록 자료(K리그 데이터포털)에서 직접 셌다",
     "items": vs_items + [{"label": "네 경기 합계", "value": f"패스 {V_ATT}개 중 {V_OK}개 성공 ({f1(V_PCT)}%) · {V_MIN}분"}]},
    data_pitch(G1, "4월 21일 전주 · 왼쪽에 섰다",
               f"왼쪽이 인천 골문. 인천 2-1 승. 인천 선발 선수들이 전반전에 패스를 시작한 자리의 평균이다. 서 있던 자리 그대로는 아니다. 금색이 서재민, 진한 색이 짝 {G1['partner']['name']}. "
               "골키퍼와, 전반전 패스가 5개에 못 미친 선수는 뺐다"),
    data_pitch(G4, "12월 6일 전주 · 오른쪽에 섰다",
               f"왼쪽이 인천 골문. 전북 2-1 승, 시즌 마지막 경기다. 같은 방법으로 그렸다. 금색이 서재민, 진한 색이 짝 {G4['partner']['name']}. 서재민과 이청용은 평균 자리가 가까워 겹쳐 보인다. 골키퍼는 뺐다"),
])

# 6면
page("벤투의 다섯 가지 일과 서재민", "되는 것, 더 봐야 하는 것, 알 수 없는 것", [
    {"type": "list", "span": 12, "rule_top": False, "kicker": "맞춰 보기", "title": "벤투의 중앙 미드필더가 하는 다섯 가지 일, 서재민의 기록",
     "caption": "다섯 가지 일은 5편이 벤투의 인터뷰와 FIFA 경기 보고서로 정리한 것이다. 오른쪽 기록은 2026 K리그1 인천에서의 숫자다",
     "items": [
         {"tag": "1", "title": "여러 자리에 선다", "text": "5편: 벤투는 황인범을 6번, 8번, 10번을 모두 할 수 있는 선수로 설명했다. 서재민: 전북전 네 경기에서 중앙의 왼쪽과 오른쪽에 두 번씩 섰다. "
          "다만 네 번 모두 둘이 서는 중원의 한 자리였다. 혼자 서는 3선이나 10번 자리는 이 자료로 확인하지 못했다.", **src("페어포인트 인터뷰 (2025, 1:15:37)", U_FAIR + "&t=4537s")},
         {"tag": "2", "title": "상대 사이에서 받는다", "text": "5편: FIFA 보고서는 패스를 받으려는 움직임을 방향별로 센다. 우루과이전 황인범은 상대 사이에서 받으려 한 움직임이 36번으로 팀 1위였다. "
          "서재민: K리그 공개 자료에는 같은 집계가 없다. 기록으로는 알 수 없다.", **src("FIFA 경기 보고서 (우루과이전)", "https://www.fifatrainingcentre.com/media/native/world-cup-2022/report_133008.pdf")},
         {"tag": "3", "title": "라인을 넘기는 패스", "text": f"5편: 가나전 황인범은 상대 라인을 넘기는 패스를 29번 시도해 23번 성공했다. 서재민: 라인을 넘긴 패스 집계는 없다. 가장 가까운 기록인 앞으로 성공한 패스는 90분당 {f1(F90)}개로 "
          f"36명 중 {R('f90')}, 앞으로 보낸 패스의 비중은 {R('fshare')}다. 긴 패스 성공률은 {R('lpct')}다.", **src("K리그 데이터포털", U_PORTAL)},
         {"tag": "4", "title": "가장 많이 뛰고 먼저 누른다", "text": f"5편: 황인범은 월드컵 첫 세 경기에서 팀에서 가장 많이 뛰었다. 서재민: 37라운드까지 {KM_GAMES}경기 {KM_TOTAL}km로 리그에서 가장 많이 뛰었다(일간스포츠). "
          "압박한 횟수를 센 공개 자료는 없다.", **src("일간스포츠 (2026.12.01)", U_IS2)},
         {"tag": "5", "title": "잃으면 곧바로 되찾는다", "text": f"5편: 벤투는 공을 잃은 바로 뒤의 반응을 강하게 만들었다고 설명했다. 서재민: 획득은 90분당 {f1(S['rec'])}개로 36명 중 {R('rec')}, 태클 성공은 {R('tk')}, 인터셉트는 {R('int')}다. "
          "잃은 직후에 되찾은 횟수만 따로 센 자료는 없다.", **src("페어포인트 인터뷰 (2025, 40:06)", U_FAIR + "&t=2406s")},
     ]},
    {"type": "signal", "span": 12, "rule_top": True, "title": "다섯 가지 일, 기록이 말해 주는 만큼만",
     "items": [{"state": "yes", "title": "가장 많이 뛴다", "text": "연맹 자료를 전한 보도로 확인된다"},
               {"state": "yes", "title": "잘 잃지 않는다", "text": f"패스 성공률 {f1(PCT)}%, 36명 중 {R('pct')}"},
               {"state": "maybe", "title": "되찾는다", "text": f"획득 {R('rec')}, 태클 성공 {R('tk')}. 가운데보다 위다"},
               {"state": "maybe", "title": "앞으로 옮긴다", "text": f"앞으로 성공한 패스 {R('f90')}, 앞으로 보낸 비중 {R('fshare')}"},
               {"state": "maybe", "title": "여러 자리에 선다", "text": "전북전에서는 중앙의 좌우만 확인했다"},
               {"state": "no", "title": "골문 앞에서 마무리한다", "text": f"슈팅 {R('sh')}. 벤투의 다섯 가지 일에는 없는 항목이다"}]},
    {"type": "article", "span": 12, "rule_top": True, "title": "황인범과 같은 선수라는 뜻은 아니다", "paragraphs": [
        "다섯 가지 일은 벤투가 대표팀에서 황인범에게 맡긴 일이다. 서재민의 기록이 그 가운데 몇 가지와 겹친다는 것이지, 두 선수가 닮았다는 뜻은 아니다. "
        "뛴 거리와 정확도는 겹치고, 상대 사이에서 받는 일과 라인을 넘기는 패스는 K리그 공개 자료로는 견줄 수 없다.",
        "벤투는 2025년 페어포인트 인터뷰에서 선수를 고를 때 공을 다루는 재능만 보지 않고 위치 감각과 경험, 속도를 한 묶음으로 본다고 설명했다. 이 인터뷰는 전북에 오기 전에 한 것이고, 서재민을 두고 한 말이 아니다.",
    ]},
])

# 7면
page("역할 1 · 4-3-3의 낮은 8번", "강상윤 옆에서 한 칸 아래", [
    {"type": "article", "span": 12, "rule_top": False, "kicker": "편집부 풀이", "title": "첫 번째 쓰임새는 강상윤 옆의 낮은 중앙 미드필더다", "paragraphs": [
        "5편의 설계도에서 벤투의 4-3-3은 수비형 미드필더 한 명 앞에 중앙 미드필더 둘을 세운다. 둘의 높이가 다르다. 한 명은 3선 옆까지 내려와 빌드업을 돕고, 다른 한 명은 상대 미드필더 사이로 올라간다.",
        "올 시즌 전북에서는 강상윤이 높은 쪽이었다. 가장 깊이 선 미드필더보다 평균 11.2m 앞에 섰다. 낮은 쪽은 6.2m 앞에 선 김진규였다(5편). 김진규는 올해로 계약이 끝난다.",
        f"서재민의 기록은 낮은 쪽에 가깝다. 패스를 많이 하고(90분당 {f1(S['p90'])}개, {R('p90')}) 잘 잃지 않으며({R('pct')}), 슈팅은 적다({R('sh')}). 전북전 네 경기의 전반전 평균 위치도 하프라인 언저리였다.",
        f"강상윤과는 잘하는 일이 다르다. 강상윤은 앞으로 보낸 패스의 성공률이 36명 중 {R('fpct', '강상윤')}지만 공중볼 승률은 {R('air', '강상윤')}, 획득은 {R('rec', '강상윤')}, 패스 시도는 {R('p90', '강상윤')}다. "
        f"서재민은 공중볼 승률 {R('air')}, 획득 {R('rec')}, 패스 시도 {R('p90')}다. 한 명이 올라가고 한 명이 받쳐 주는 그림이 기록으로는 맞는다.",
        "아래 그림 셋은 그 자리에서 할 일을 공이 있을 때와 없을 때로 나눠 그린 것이다. 감독이 이렇게 쓰겠다고 말한 것이 아니다.",
    ]},
    pitch_build, pitch_press, pitch_cover,
])

# 8면
page("역할 2와 3", "3선의 둘 중 한 명, 그리고 혼자 서는 6번", [
    {"type": "article", "span": 5, "rule_top": False, "kicker": "편집부 풀이", "title": "인천에서 하던 일과 가장 닮은 모양", "paragraphs": [
        "벤투는 2025년 페어포인트 인터뷰에서 대표팀 시절 4-3-3과 4-2-3-1, 4-4-2를 썼고 대형은 바꿔도 생각은 바꾸지 않는다고 설명했다(31:39).",
        "4-2-3-1이 되면 3선에 두 명이 나란히 선다. 서재민이 올 시즌 전북전 네 경기에서 선 자리가 바로 둘이 서는 중원의 한 자리였다. 새로 배울 것이 가장 적은 모양이다.",
        "이때 강상윤은 최전방 바로 뒤 10번으로 올라간다. 6편은 공격형 미드필더 1순위도 강상윤으로 봤다.",
    ]},
    pitch_4231,
    {"type": "table", "span": 12, "rule_top": True, "title": "역할 ③ 혼자 서는 6번이라면 · 4편의 다섯 가지 일에 맞춰 보면",
     "caption": "4편이 정리한 벤투의 수비형 미드필더가 하는 일. 오베르단(8월 이적)과 감보아, 맹성웅은 전북 기록, 서재민은 인천 기록. 2026 K리그1, 데이터포털",
     "items": [{"label": "잃지 않는 패스", "value": f"서재민 {f1(PCT)}% · 오베르단 {f1(jb('오베르단')['pct'])}% · 맹성웅 {f1(MAENG['pct'])}% · 감보아 {f1(GAM['pct'])}%"},
               {"label": "긴 패스 성공률", "value": f"서재민 {f1(LPCT)}% · 오베르단 {f1(jb('오베르단')['lpct'])}% · 맹성웅 {f1(MAENG['lpct'])}% · 감보아 {f1(GAM['lpct'])}%"},
               {"label": "인터셉트 (90분당)", "value": f"서재민 {f2(S['int'])}개 · 오베르단 {f2(jb('오베르단')['int'])}개 · 맹성웅 {f2(MAENG['int'])}개 · 감보아 {f2(GAM['int'])}개"},
               {"label": "공중볼 승률", "value": f"서재민 {f1(AIR)}% · 오베르단 {f1(jb('오베르단')['air'])}% · 맹성웅 {f1(MAENG['air'])}% · 감보아 {f1(GAM['air'])}%"},
               {"label": "혼자 3선에 선 경험", "value": "서재민은 전북전 네 경기에서 한 번도 없었다. 올 시즌 전북에서는 오베르단 15경기, 감보아 9경기, 맹성웅 8경기 (4편)"}]},
    {"type": "article", "span": 7, "rule_top": True, "title": "6번은 가능성이 가장 낮다고 본다", "paragraphs": [
        "4편에서 벤투의 수비형 미드필더는 혼자 3선을 지키는 선수였다. 벤투는 인터뷰에서 정우영의 가장 중요한 특징으로 경기를 읽는 눈과 자리 잡기를 들었다. 많이 움직이는 것보다 제자리를 지키는 것이 먼저인 자리다.",
        f"패스 숫자만 보면 서재민은 지금 전북의 3선 후보들보다 앞선다. 패스 성공률과 긴 패스 성공률이 감보아와 맹성웅보다 높다. 수비형 미드필더는 11편에서 새 영입 몫(30%)이 1순위 감보아(22%)보다 컸던 자리다.",
        "그래도 편집부는 이 쓰임새를 셋 가운데 가장 낮게 본다. 구단이 꼽은 장점이 넓은 활동 반경과 끊임없는 움직임이고, 전북전 네 경기에서 혼자 3선에 선 적이 없기 때문이다. "
        "일간스포츠(12월 1일)는 그가 올 시즌 주로 수비형 미드필더로 뛰었다고 썼다. 전북전 자료로 보면 그 자리는 혼자 서는 3선이 아니라 둘이 서는 중원의 한 자리였다. "
        "벤투는 한 선수를 여러 자리에 세운 감독이다. 전지훈련에서 확인할 일이다.",
    ]},
    {"type": "signal", "span": 5, "rule_top": True, "title": "세 가지 쓰임새, 편집부가 보는 순서",
     "items": [{"state": "yes", "title": "4-3-3의 낮은 중앙 미드필더", "text": "강상윤 옆에서 받치는 자리. 기록과 가장 잘 맞는다"},
               {"state": "yes", "title": "4-2-3-1의 3선 둘 중 한 명", "text": "인천에서 선 자리와 가장 닮았다"},
               {"state": "maybe", "title": "혼자 서는 수비형 미드필더", "text": "패스 숫자는 되지만 확인된 경험이 없다"}]},
])

# 9면
page("누구와 짝이 되나", "다시 계산한 확률", [
    {"type": "odds", "span": 12, "rule_top": False, "title": "다시 계산한 2027시즌 벤투의 주전 중앙 미드필더",
     "caption": "리그 경기의 절반 이상을 중앙 미드필더로 선발 출전할 확률. 두 자리라서 합계는 200%다. 1면과 같은 숫자. 편집부 전망",
     "items": [
         {"image": ODDS[0][1], "label": "강상윤", "value": 72, "text": "5편 75%. 올 시즌 이 자리 선발 28경기. 높이 서는 쪽이라 서재민과 겹치지 않는다"},
         {"image": ODDS[1][1], "label": "서재민", "value": 62, "text": f"새 이름. 리그에서 가장 오래 뛴 중앙 미드필더({MIN:,}분). 낮은 쪽 자리의 첫 후보"},
         {"image": ODDS[2][1], "label": "이영재", "value": 28, "text": "5편 35%. 키패스 36명 중 1위. 낮은 쪽 자리를 서재민과 다툰다"},
         {"image": ODDS[3][1], "label": "김진규", "value": 14, "text": "5편 30%. 계약이 올해로 끝난다. 같은 낮은 쪽 자리다"},
         {"image": ODDS[4][1], "label": "이수빈", "value": 8, "text": "5편 15%. 올해 전북 리그 출전이 없다"},
         {"label": "새 영입", "value": 16, "text": "5편 45%. 그 가운데 큰 몫이 서재민의 이름으로 옮겨 갔다"}]},
    {"type": "article", "span": 7, "rule_top": True, "title": "숫자를 매긴 방법", "paragraphs": [
        "5편과 같은 방법이다. 벤투가 중앙 미드필더에게 맡긴 다섯 가지 일을 기록으로 바꾸고, 실제로 그 자리에 선 경기와 계약 상황을 함께 봤다. 공식이 있는 숫자는 아니다. 편집부가 무게를 달았다.",
        "서재민을 62%로 본 까닭은 세 가지다. 구단이 발표문에서 중원의 핵심 자원이라고 불렀다. 올 시즌 리그에서 가장 오래 뛴 중앙 미드필더다. 그리고 낮은 쪽 자리의 경쟁자 가운데 김진규는 계약이 끝나고 이영재는 1994년생이다.",
        "100%에 못 미치는 까닭도 있다. K리그1 경기에 나선 것은 올해 한 시즌이다. 벤투 감독의 팀에서 뛴 기록이 없다. 그리고 이영재는 키패스와 앞으로 성공한 패스에서 서재민보다 앞선다.",
        "강상윤은 3%포인트만 내렸다. 높은 쪽 자리는 그대로이기 때문이다. 이영재와 김진규, 이수빈의 몫이 준 것은 낮은 쪽 한 자리에 이름이 하나 더 생겼기 때문이다. "
        "새 영입 몫 16%는 겨울 이적시장이 아직 끝나지 않아 남겨 뒀다.",
    ]},
    pitch_xi,
    {"type": "table", "span": 12, "rule_top": True, "title": "한 장으로 보는 전북 중원 (2026 K리그1, 90분당)",
     "caption": "서재민은 인천 기록, 나머지는 전북 기록. 감보아와 맹성웅은 올 시즌 주로 3선에 섰다(4편). K리그 데이터포털",
     "items": [{"label": f"서재민 · {MIN:,}분", "value": cmp_row(S)},
               {"label": f"강상윤 · {int(BY['강상윤']['min']):,}분", "value": cmp_row(BY["강상윤"])},
               {"label": f"이영재 · {int(BY['이영재']['min']):,}분", "value": cmp_row(BY["이영재"])},
               {"label": f"김진규 · {int(BY['김진규']['min']):,}분", "value": cmp_row(BY["김진규"])},
               {"label": f"감보아 · {int(GAM['min']):,}분", "value": cmp_row(GAM)},
               {"label": f"맹성웅 · {int(MAENG['min']):,}분", "value": cmp_row(MAENG)}]},
])

# 10면
page("숙제와 지켜볼 날", "골문 앞, 그리고 전지훈련", [
    {"type": "list", "span": 7, "rule_top": False, "kicker": "숙제", "title": "기록이 남긴 물음 세 가지",
     "items": [
         {"tag": "1", "title": "골문 앞의 숫자", "text": f"프로 리그 101경기에서 5골 5도움이다. 올 시즌 슈팅은 90분당 {f2(S['sh'])}개로 36명 중 {R('sh')}였다. 강상윤도 올 시즌 1골 2도움이었다. 서재민도 12월 7일 K리그 대상 시상식을 앞두고 공격 포인트와 박스 근처에서의 적극성을 보완할 점으로 꼽았다(일간스포츠).",
          **src("일간스포츠 (2026.12.07)", U_IS3)},
         {"tag": "2", "title": "앞으로 보내는 패스", "text": f"앞으로 보낸 패스의 비중이 {f1(S['fshare'])}%로 36명 중 {R('fshare')}다. 벤투는 인터뷰에서 패스 세 번으로 상대 골문에 갈 수 있으면 더 돌릴 까닭이 없다고 설명했다. "
          "인천에서 맡은 역할 때문인지, 선수의 습관인지는 기록만으로는 알 수 없다.", **src("페어포인트 인터뷰 (2025, 31:09)", U_FAIR + "&t=1869s")},
         {"tag": "3", "title": "K리그1 두 번째 시즌", "text": "K리그1 경기에 나선 것은 2026년 한 시즌이다. 그 한 시즌에 리그 38경기 가운데 37경기를 뛰었다. 같은 일을 다른 팀, 다른 감독 아래서 다시 하는지가 남았다.",
          **src("K리그 공식 선수 기록", U_KL)},
     ]},
    {"type": "timeline", "span": 5, "rule_top": False, "kicker": "지켜볼 날", "title": "답이 나오는 순서", "items": [
        {"date": "12월~1월", "title": "김진규 재계약 여부", "text": "같은 낮은 쪽 자리의 경쟁자다. 계약은 올해까지다", "state": "hot"},
        {"date": "겨울", "title": "수비형 미드필더와 최전방 영입", "text": "11편이 새 영입 몫을 가장 크게 본 다른 두 자리다"},
        {"date": "전지훈련", "title": "연습경기 중원", "text": "서재민이 강상윤 옆에 서는지, 3선에 혼자 서는지"},
        {"date": "개막", "title": "첫 선발 명단", "text": "중원을 셋으로 짜는지 둘로 짜는지"}]},
    {"type": "quiz", "span": 6, "rule_top": True, "title": "서재민 퀴즈", "items": [
        {"title": "서재민이 2024년 서울 이랜드에서 받은 상은?", "text": "K리그2 영플레이어상"},
        {"title": "올 시즌 서재민의 리그 출전 시간은 중앙 미드필더 36명 가운데 몇 위였나?", "text": f"1위 ({MIN:,}분, K리그 데이터포털)"},
        {"title": "올 시즌 전북전 네 경기에서 서재민의 패스 성공률은?", "text": f"{f1(V_PCT)}% ({V_ATT}개 중 {V_OK}개)"}]},
    {"type": "box", "span": 6, "rule_top": True, "variant": "dark", "kicker": "영입 특집", "title": "발표가 나오면 다음 날 싣는다", "paragraphs": [
        "구단이 선수 영입을 공식 발표하면 그다음 날 같은 방식으로 그 선수를 다룬다. 보도나 소문 단계에서는 싣지 않는다. 확률은 발표가 쌓일 때마다 다시 계산한다."]},
    {"type": "box", "span": 12, "rule_top": True, "kicker": "출처", "title": "이번 특집 출처 모음", "items": [
        {"title": "전북현대, '활동량 1위' 미드필더 서재민 영입", "text": "2026.12.26", **src("전북현대 구단뉴스", U_CLUB)},
        {"title": "서재민 선수 기록 (생년월일, 키, 시즌별 출전)", "text": "2026.12.26 확인", **src("K리그 공식 홈페이지", U_KL)},
        {"title": "2026 K리그1 선수별 시즌 기록, 전북 경기 기록 자료", "text": "2026시즌", **src("K리그 데이터포털", U_PORTAL)},
        {"title": "개막 3경기 연속 활동량 1위 '진기록'... 인천 서재민 '엄청난 활동량'", "text": "2026.03.17", **src("머니투데이", U_MT)},
        {"title": "많이 뛰는 서재민·엄청 빠른 엘쿠라노…K리그1 '체력왕은 나!'", "text": "2026.04.29", **src("연합뉴스", U_YNA)},
        {"title": "전북·울산 상대로 펄펄 나는데 아시안게임 탈락 (전북전 11.983km, 19경기 연속 풀타임)", "text": "2026.07.22", **src("머니투데이", U_MT2)},
        {"title": "'韓 최초 1·2부 수상 도전' 서재민 (37라운드 기준 뛴 거리)", "text": "2026.12.01", **src("일간스포츠", U_IS2)},
        {"title": "서재민 \"내년에는 국가대표에 가고 싶어\" (보완할 점)", "text": "2026.12.07", **src("일간스포츠", U_IS3)},
        {"title": "인천 서재민, 2026시즌 4월·11월 K리그 '이달의 영플레이어 상' 수상", "text": "2026.05.06, 2026.12.08", **src("한국프로축구연맹", U_KL11)},
        {"title": "[단독] 인천 서재민, 벤투 감독 품으로…전북 바이아웃 지급", "text": "2026.12.23", **src("스포츠서울", U_SS)},
        {"title": "벤투호 1호 영입 발표…전북, 미드필더 서재민 영입", "text": "2026.12.26", **src("뉴스핌", U_NEWSPIM)},
        {"title": "파울루 벤투 인터뷰 (대형 31:39, 패스 31:09, 공을 잃은 뒤 40:06, 황인범 1:15:37, 정우영 1:19:16, 선수 선발 1:24:31)", "text": "2025.05.26 공개", **src("페어포인트 (YouTube)", U_FAIR)},
        {"title": "카타르 월드컵 경기 보고서 (황인범이 뛴 거리)", "text": "2022.11~12", **src("FIFA 트레이닝센터", U_FIFA)},
        {"title": "벤투의 전북 4편 수비형 미드필더, 5편 중앙 미드필더, 6편 공격형 미드필더, 11편 벤투의 베스트 11", "text": "2026.12.18~12.25", "source_name": "전주성 조간 특집", "source_url": ""},
    ]},
])

issue = {
    "no": "signing-seo-jaemin", "date": DATE,
    "headline": "영입 특집 · 서재민, 가장 오래 뛴 미드필더가 왔다. 벤투의 중원에서 맡을 일",
    "summary": "12월 26일 전북이 발표한 미드필더 서재민을 기록으로 살폈다. 뛴 거리와 리그 안의 순위, 올 시즌 전북전 네 경기, 벤투 감독 아래서 맡을 수 있는 세 가지 역할을 그림으로 풀었다",
    "strip": ["영입 특집", "서재민 · 인천 → 전북", "벤투의 중원에서 맡을 일"],
    "assets": assets, "data": {},
    "special": {"key": "signing", "kind": "특집", "name": "영입 특집", "label": "서재민", "part": "벤투의 중원에서 맡을 일",
                "title_tag": "영입 특집", "title": "벤투의 중원에서 맡을 일", "fit": True,
                "ear": "전북현대 특집 / 영입 선수 분석", "tagline": "NEW SIGNING"},
    "post_title": "[영입 특집] 서재민 - 벤투의 중원에서 맡을 일",
    "publish_date": DATE, "pages": pages,
}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.write_text(json.dumps(issue, ensure_ascii=False, indent=1), encoding="utf-8")
    print("저장:", out, f"{len(pages)}면")
