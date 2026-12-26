"""칼럼 '알고 보면 쉬운 축구' 7편 '가짜 9번'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_7.py special/easy-7.json
    python scripts/bento_tools.py check special/easy-7.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 기준:
- 최전방(9번): 그 경기에 공격수(FW)로 선발 출전한 선수 가운데, 그 경기 모든 이벤트의 평균 좌우 위치가
  경기장 한가운데(y 50)에 가장 가까운 한 명. 팀마다 경기마다 한 명이다. 교체로 들어온 선수는 세지 않는다.
  상대 팀도 같은 기준으로 센다.
- 공을 다룬 기록(이 편의 '터치'): 경기 중 패스와 크로스(PS: PSS·PSU·OPCS·OPCU), 슈팅(ST: GL·MST·AST·BT),
  드리블(SR: DS·DU). 스로인·프리킥·코너킥·페널티킥(TYPE_DETAIL_CD2 값이 있는 것)은 뺐다.
  킥오프로 볼 수 있는 패스(경기장 한가운데 점, x 48.5~51.5, y 48~52에서 시작)도 뺐다.
  부가기록에는 '공을 받은 자리'가 따로 남지 않는다. 그래서 공을 받고 바로 한 행동(패스·슈팅·드리블)의 자리를 쓴다.
- 높이 네 칸: 우리 진영(x < 50), 상대 진영 가운데 3분의 1(50 ≤ x < 66.7), 상대 1/3의 페널티 박스 밖, 페널티 박스 안
  (골라인에서 16.5m, 골대 가운데에서 좌우 20.16m. 105m × 68m 기준).
- 공중볼 경합: DU의 ADW·ADL. 출전 시간은 9번으로 선발 출전한 경기의 그 선수 출전 시간(라인업 기록).
- 좌표는 각 팀의 공격 방향으로 돌렸다(x 0 = 자기 골문, 100 = 상대 골문).
- 9월 9일 강원 원정은 전반 기록만 남아 있다. 그대로 센다.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events
from season_player import matches

NP = Path(__file__).resolve().parents[2]
PUB = "2026-12-28"
SEQ, LABEL, PART = 7, "7편", "가짜 9번"
TITLE = "가짜 9번이 대체 뭔데?"

E.PLAYERS.update({"모따": ("20230224", 99), "기티스": ("20260224", 81), "콤파뇨": ("20250061", 96)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "코치스 보이스 (2022.05.23)": "https://learning.coachesvoice.com/cv/what-is-a-false-nine-explained-messi-kane-firmino-fabregas/",
    "포포투 가짜 9번 (2025.02.11 수정)": "https://www.fourfourtwo.com/features/false-nine-football-tactics-explained",
    "포포투 타깃맨 (2025.02.16 수정)": "https://www.fourfourtwo.com/features/football-tactics-target-man",
    "포포투 마이클 콕스 (2016.01.18)": "https://www.fourfourtwo.com/features/michael-cox-how-firminos-excellent-false-nine-display-almost-led-liverpool-victory",
    "UEFA 공식 홈페이지 (2002.02.14)": "https://www.uefa.com/insideuefa/about-uefa/news/0182-0f843740d946-db3d74ac82d3-1000--magic-magyar-hidegkuti-dies",
    "UEFA 공식 홈페이지 (2015.06.15)": "https://www.uefa.com/uefaeuro/history/news/0253-0d8026b8531a-6be6e23436d1-1000--the-greatest-teams-of-all-time-hungary-1950-56",
    "UEFA 공식 홈페이지 (2016.10.20)": "https://www.uefa.com/uefachampionsleague/news/0232-0e9549837919-431f796dffe5-1000--pupil-messi-teaches-old-barcelona-master-guardiola-a-lesson",
    "FC 바르셀로나 공식 홈페이지 (2020.05.02)": "https://www.fcbarcelona.es/es/futbol/primer-equipo/noticies/1663569/onze-anys-del-2-6-al-santiago-bernabeu",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
NINE = ("9번은 그 경기 선발 공격수 가운데 평균 좌우 위치가 한가운데에 가장 가까운 한 명(교체 선수 제외, 상대 팀도 같은 기준). "
        "공을 다룬 기록은 경기 중 패스·크로스·슈팅·드리블을 시작한 자리(스로인·프리킥·코너킥·페널티킥·킥오프 제외)")
OPEN = {"PSS", "PSU", "OPCS", "OPCU"}
SHOT = {"GL", "MST", "AST", "BT"}
BOX_X, BOX_Y = 100 - 16.5 / 105 * 100, 20.16 / 68 * 100
BANDS = ["우리 진영", "가운데 3분의 1", "상대 1/3 박스 밖", "페널티 박스 안"]
BX = [36, 58, 76, 92]  # 네 칸의 그림 높이(x)


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True, lanes=None, lane_from=0, anim=None):
    """세로 경기장 그림."""
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": list(players)}
    if lanes:
        b["lanes"], b["lane_from"] = lanes, lane_from
    if notes:
        b["notes"] = [dict(zip(("x", "y", "t", "s", "big"), n)) for n in notes]
    if arrows:
        b["arrows"] = []
        for a in arrows:
            d = {"x1": a[0], "y1": a[1], "x2": a[2], "y2": a[3], "s": a[4] if len(a) > 4 else "hot"}
            if len(a) > 5:
                d["step"] = a[5]
            b["arrows"].append(d)
    if anim is False:
        b["anim"] = False
    return b


def pl(x, y, t="", s=None, n=None, image=None, fx=None, fy=None, step=None):
    p = {"x": x, "y": y, "t": t}
    if s:
        p["s"] = s
    if n:
        p["n"] = n
    if image:
        p["image"] = image
        p["y"] = min(max(y, 7), 57)
    if fx is not None:
        p["fx"], p["fy"] = fx, fy
    if step is not None:
        p["step"] = step
    return p


def opp(x, y, fx=None, fy=None, step=None):
    p = {"x": x, "y": y, "s": "opp"}
    if fx is not None:
        p["fx"], p["fy"] = fx, fy
    if step is not None:
        p["step"] = step
    return p


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{E.NAME} · {tab}", "blocks": blocks}


def pct(a, b):
    return 100 * a / b if b else 0.0


# ---------------------------------------------------------------- 숫자
def band(x, y):
    if x < 50:
        return 0
    if x < 200 / 3:
        return 1
    if x >= BOX_X and abs(y - 50) <= BOX_Y:
        return 3
    return 2


def touch(e):
    if e.get("TYPE_DETAIL_CD2"):
        return False
    if e["kind"] == "PS" and e["detail"] in OPEN:
        return not (abs(e["x"] - 50) < 1.5 and abs(e["y"] - 50) < 2)  # 킥오프 자리
    return (e["kind"] == "ST" and e["detail"] in SHOT) or (e["kind"] == "SR" and e["detail"] in ("DS", "DU"))


def count():
    EV = list(events())
    assert len({e["GAME_ID"] for e in EV}) == 38
    lineup = {}
    for m, d in matches():
        for s in ("home", "away"):
            for p in d["lineup"][s]:
                lineup[(m["game_id"], str(p["player_id"]))] = p
    ys = defaultdict(list)
    for e in EV:
        ys[(e["GAME_ID"], e["us"], str(e["PLAYER_ID"]))].append(e["y"])
    cand = defaultdict(list)
    for (g, us, pid), v in ys.items():
        p = lineup.get((g, pid))
        if p and p["starter"] and p["position"] == "FW":
            cand[(g, us)].append((abs(mean(v) - 50), pid))
    NINE9 = {}  # (경기, 전북 여부, 선수 id) -> True
    nfw = {True: Counter(), False: Counter()}
    for (g, us), v in cand.items():
        v.sort()
        NINE9[(g, us, v[0][1])] = True
        nfw[us][len(v)] += 1
    assert sum(nfw[True].values()) == 38 and sum(nfw[False].values()) == 38  # 두 팀 모두 38경기에 9번이 있다
    idx = {m["game_id"]: m for m in json.loads((NP.parent / "c_report" / "data" / "index.json").read_text(encoding="utf-8"))["matches"]}

    def blank():
        return {"t": 0, "bands": Counter(), "xs": 0.0, "air": 0, "airw": 0, "ofs": 0, "gl": 0, "kp": 0, "mins": 0, "games": set(), "name": ""}

    R = defaultdict(blank)
    for (g, us, pid) in NINE9:
        p = lineup[(g, pid)]
        oname = None if us else (idx[g]["away"] if idx[g]["home"] == "전북" else idx[g]["home"])
        for k in ["jb" if us else "op"] + ([("p", p["name"])] if us else [("t", oname)]):
            R[k]["mins"] += p.get("minutes") or 0
            R[k]["games"].add(g)
            if us:
                R[k]["name"] = p["name"]
    for e in EV:
        key = (e["GAME_ID"], e["us"], str(e["PLAYER_ID"]))
        if key not in NINE9:
            continue
        g = e["GAME_ID"]
        oname = None if e["us"] else (idx[g]["away"] if idx[g]["home"] == "전북" else idx[g]["home"])
        for k in ["jb" if e["us"] else "op"] + ([("p", e["name"])] if e["us"] else [("t", oname)]):
            r = R[k]
            if touch(e):
                r["t"] += 1
                r["bands"][band(e["x"], e["y"])] += 1
                r["xs"] += e["x"]
                if e["kind"] == "ST" and e["detail"] == "GL":
                    r["gl"] += 1
                if e["kind"] == "PS" and e.get("KEYPASS_YN_CD") == "Y":
                    r["kp"] += 1
            if e["kind"] == "DU" and e["detail"] in ("ADW", "ADL"):
                r["air"] += 1
                r["airw"] += e["detail"] == "ADW"
            if e["detail"] == "OFS":
                r["ofs"] += 1
    for k, r in R.items():
        assert sum(r["bands"].values()) == r["t"]
    assert R["jb"]["t"] == sum(r["t"] for k, r in R.items() if k[0] == "p")
    assert R["op"]["t"] == sum(r["t"] for k, r in R.items() if k[0] == "t")
    assert R["jb"]["mins"] == sum(r["mins"] for k, r in R.items() if k[0] == "p")
    return R, nfw


R, NFW = count()
JB, OP = R["jb"], R["op"]
PLY = sorted([r for k, r in R.items() if k[0] == "p"], key=lambda r: -r["mins"])
P = {r["name"]: r for r in PLY}
TEAMS = sorted([(k[1], r) for k, r in R.items() if k[0] == "t"], key=lambda t: -pct(t[1]["bands"][3], t[1]["t"]))


def bp(r, b):
    return pct(r["bands"][b], r["t"])


def low(r):  # 가운데 3분의 1과 우리 진영(내려와서 공을 다룬 기록)
    return r["bands"][0] + r["bands"][1]


def p90(v, r):
    return v * 90 / r["mins"] if r["mins"] else 0.0


def ax(r):
    return r["xs"] / r["t"]


TG, MT, GT = P["티아고"], P["모따"], P["기티스"]
MAIN = [r for r in PLY if r["mins"] >= 1000]
BY_LOW90 = sorted([r for r in PLY if r["mins"] >= 300], key=lambda r: -p90(low(r), r))
BY_AIR90 = sorted(MAIN, key=lambda r: -p90(r["air"], r))

# 본문에 쓰는 핵심 숫자 확인
assert NFW[True] == Counter({1: 30, 3: 8})
assert [r["name"] for r in PLY] == ["모따", "티아고", "기티스", "콤파뇨"] and [len(r["games"]) for r in PLY] == [17, 16, 4, 1]
assert JB["t"] == 557 and OP["t"] == 592 and JB["mins"] == 2993 and OP["mins"] == 2869
assert [JB["bands"][b] for b in range(4)] == [142, 113, 169, 133]
assert round(bp(JB, 3), 1) == 23.9 and round(bp(OP, 3), 1) == 14.2
assert round(pct(low(JB), JB["t"]), 1) == 45.8 and round(pct(low(OP), OP["t"]), 1) == 48.0
assert round(p90(JB["air"], JB), 1) == 8.0 and round(p90(OP["air"], OP), 1) == 5.3
assert JB["gl"] == 14 and OP["gl"] == 6
assert [r["name"] for r in MAIN] == ["모따", "티아고"]
assert BY_LOW90[0] is TG and round(p90(low(TG), TG), 1) == 8.6
assert BY_AIR90[0] is MT and round(p90(MT["air"], MT), 1) == 9.9
assert TG["gl"] == 10 and max(PLY, key=lambda r: r["gl"]) is TG
assert ax(JB) > ax(OP)
assert max(PLY, key=lambda r: pct(low(r), r["t"]) if r["mins"] >= 300 else 0) is GT


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


# 그림에 자주 쓰는 사람들(세로 경기장: x 0 우리 골문 ~ 100 상대 골문, y 0 왼쪽 ~ 64 오른쪽)
OPP_BACK = [opp(84, 8), opp(84, 24), opp(84, 40), opp(84, 56), opp(97, 32)]  # 상대 수비 넷과 골키퍼
OPP_MID = [opp(70, 18), opp(70, 32), opp(70, 46)]

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀 최전방의 공을 다룬 자리, 공중볼 경합, 선수 출전 시간", "K리그 데이터포털"),
    ("가짜 9번의 뜻, 1890년대 코린티언·진델라어·히데그쿠티, 크루이프와 라우드루프, 센터백의 딜레마, 장점과 약점", "코치스 보이스 (2022.05.23)"),
    ("센터백이 따라갈지 둘지 정하는 문제, 공을 오래 가져야 통한다", "포포투 가짜 9번 (2025.02.11 수정)"),
    ("타깃맨의 뜻과 대표 선수", "포포투 타깃맨 (2025.02.16 수정)"),
    ("피르미누가 맨체스터 유나이티드전에서 내려와 블린트를 끌어낸 장면, 콕스의 정의", "포포투 마이클 콕스 (2016.01.18)"),
    ("히데그쿠티, 1953년 웸블리 6-3과 해트트릭, 내려선 센터포워드", "UEFA 공식 홈페이지 (2002.02.14)"),
    ("히데그쿠티가 수비수를 끌어내 푸슈카시·코치시에게 공간을 만든 것", "UEFA 공식 홈페이지 (2015.06.15)"),
    ("과르디올라가 메시를 가운데로 옮기며 한 말", "UEFA 공식 홈페이지 (2016.10.20)"),
    ("메시를 가운데로 옮긴 과르디올라의 말", "UEFA 공식 홈페이지 (2016.10.20)"),
    ("2009년 5월 2일 레알 마드리드 2-6 바르셀로나, 메시의 '가짜 9번' 자리", "FC 바르셀로나 공식 홈페이지 (2020.05.02)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    jbox, obox = bp(JB, 3), bp(OP, 3)
    jlow, olow = pct(low(JB), JB["t"]), pct(low(OP), OP["t"])

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:Bruno Mota:260411",
         "kicker": f"칼럼 {LABEL} · 내려오는 최전방", "title": TITLE,
         "dek": "골문 앞에 있어야 할 공격수가 미드필더 자리로 걸어 내려온다. 상대 센터백은 따라갈까, 남을까. 그 고민을 그림으로 푼다",
         "caption": f"2026년 4월 11일 서울 원정 경기의 모따. 2026 시즌 전북에서 9번 자리로 가장 많이 선발 출전했다({len(MT['games'])}경기, 8면)"},
        art([
            "9번이 공을 받으러 하프라인 쪽으로 내려온다. 상대 센터백 한 명이 따라 올라온다. 그 순간 윙어가 비어 있는 센터백 자리로 달려 들어간다. 해설자가 말한다. \"가짜 9번이 센터백을 끌어냈습니다.\"",
            "9번은 1편에서 본 최전방 공격수의 자리 번호다. 보통 9번은 상대 골문 앞에 머문다. 수비수와 몸을 부딪치며 크로스를 기다리고, 수비 뒤로 빠져나갈 틈을 노린다.",
            "가짜 9번은 반대로 움직인다. 9번 자리에서 출발하지만 공을 받으러 자꾸 아래로, 미드필더 쪽으로 내려온다. 이름은 9번인데 공을 받는 자리는 미드필더에 가깝다. 그래서 '가짜'다.",
            "이 칼럼은 가짜 9번이 무엇인지, 등지고 받아 주는 타깃맨이나 수비 뒤로 뛰는 침투형과 무엇이 다른지, 왜 센터백이 괴로운지를 차례로 본다. 뒤쪽에서는 2026 시즌 전북 최전방이 어디서 공을 다뤘는지 직접 세어 상대 팀 최전방과 견줬다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("가짜 9번을 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 금색 9번이 미드필더 자리로 내려와(점선 원이 원래 자리) 8번의 패스를 받는다. 상대 센터백(회색) 하나가 따라 나오자, 그 빈자리로 파란 윙어 7번이 뛰어들고 같은 순간 9번의 패스가 그 앞으로 나간다",
           players=OPP_BACK[:2] + [opp(76, 40, fx=84, fy=40, step=1), OPP_BACK[3], OPP_BACK[4], opp(66, 20), opp(66, 44),
                                   pl(68, 32, "9", "hot", fx=84, fy=32, step=0), pl(88, 44, "7", "sub", fx=74, fy=58, step=2),
                                   pl(74, 6, "11"), pl(52, 32, "8")],
           arrows=[(52, 32, 66, 32, "hot", 1), (68, 32, 86, 44, "hot", 3)],
           notes=[(90, 32, "빈 자리", "hot")], span=7),
        table("30초 요약", [
            ("뜻", "9번 자리에서 출발해 공을 받으러 미드필더 쪽으로 자꾸 내려오는 최전방 공격수"),
            ("비교", "타깃맨은 최전방에서 수비수를 등지고 받고, 침투형은 수비 뒤로 뛴다"),
            ("왜", "센터백이 따라 나오면 뒤가 비고, 안 나오면 9번이 공을 편하게 받는다"),
            ("약점", "공 다루는 솜씨가 좋아야 하고, 골문 앞에 크로스 받을 사람이 줄어든다"),
            ("대표", "히데그쿠티(1953 헝가리), 메시(2009 바르셀로나), 피르미누(리버풀)"),
            ("2026 전북", f"9번이 공을 다룬 기록의 {f1(jbox)}%가 페널티 박스 안. 상대 팀 9번은 {f1(obox)}%"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("진짜 9번, 가짜 9번", [
        art([
            "코치스 보이스는 가짜 9번을 '높은 곳에서 출발해, 더 깊은 자리로 공을 향해 거듭 움직이는 센터포워드'로 설명한다. 대개 가운데에서 공을 받고 상대 센터백에게서 떨어지려고 내려온다는 것이다.",
            "축구 잡지 포포투의 정의도 거의 같다. 전통적인 공격수보다 수비 뒤로 뛰는 일이 적고, 높은 자리에서 출발해 미드필더가 한 명 더 생긴 것처럼 깊이 내려온다. 같은 글은 임시로 최전방에 선 선수를 아무나 가짜 9번이라고 부르는 것은 잘못이라고 짚는다. 축구 기자 마이클 콕스도 2016년 포포투 칼럼에서 가짜 9번은 단순히 미드필더가 최전방에 선 것이 아니라, 팀의 공격수로 나선 선수가 센터포워드 자리가 아닌 미드필더 자리를 스스로 잡는 것이라는 뜻으로 썼다.",
            "견줄 대상은 두 가지다. 하나는 타깃맨이다. 포포투는 타깃맨을 '이름처럼 팀의 목표물이 되는 공격수'로 설명한다. 높이 오는 공중볼을 따내고, 공을 지켜 동료가 올라올 시간을 번다. 키가 꼭 클 필요는 없지만 큰 편이 낫다고 쓴다.",
            "다른 하나는 수비 뒤로 뛰는 침투형이다. 상대 수비 줄과 같은 높이에 서 있다가 수비수 등 뒤로 달려 나가 패스를 받는다. 가짜 9번과 정반대 방향으로 움직이는 셈이다. 코치스 보이스는 가짜 9번의 약점으로, 수비 뒤를 바로 위협하는 가운데 공격수가 없어 상대 수비가 물러설 부담이 줄어든다는 점을 든다.",
        ], span=12, title="같은 9번, 세 가지 길"),
        vp("① 타깃맨",
           "센터백 4번의 긴 패스를 9번이 최전방에서 수비수를 등지고 받아 떨군다. 올라온 8번이 받는다",
           players=OPP_BACK + [pl(82, 32, "9", "hot"), pl(70, 40, "8", "sub", fx=56, fy=40, step=0), pl(20, 40, "4")],
           arrows=[(20, 40, 80, 32, "hot", 1), (82, 32, 72, 39, "hot", 2)], span=4),
        vp("② 침투형",
           "9번이 수비 줄과 같은 높이에서 수비수 등 뒤로 뛰어든다. 패스는 그 앞 빈 곳으로 간다",
           players=OPP_BACK + [pl(92, 30, "9", "hot", fx=82, fy=32, step=0), pl(62, 34, "8", "sub")],
           arrows=[(62, 34, 92, 30, "hot", 1)], notes=[(92, 44, "수비 뒤", "hot")], span=4),
        vp("③ 가짜 9번",
           "9번이 미드필더 자리로 내려와 발밑으로 받는다. 몸을 돌리면 앞이 열려 있다",
           players=OPP_BACK + [pl(66, 32, "9", "hot", fx=84, fy=32, step=0), pl(48, 32, "6", "sub")],
           arrows=[(48, 32, 64, 32, "hot", 1)], notes=[(74, 46, "내려온다", "hot")], span=4),
        {"type": "timeline", "span": 6, "rule_top": True, "kicker": "역할의 역사", "title": "100년이 넘은 움직임", "items": [
            {"date": "1890년대", "title": "코린티언", "text": "코치스 보이스는 이 역할이 1890년대 후반 잉글랜드 아마추어 팀 코린티언까지 거슬러 올라갈 수 있다고 쓴다. 센터포워드 G.O. 스미스가 윙어에게 침투 패스를 넣는 쪽을 좋아했다는 것이다. '가짜 9번'이라는 말 자체는 요즘 들어 쓰기 시작했다고 같은 글은 적는다.", "source_name": "코치스 보이스 (2022.05.23)", "source_url": U["코치스 보이스 (2022.05.23)"]},
            {"date": "1930년대", "title": "진델라어", "text": "같은 글은 1930년대 오스트리아 대표팀의 마티아스 진델라어를 같은 역할로 꼽는다.", "source_name": "코치스 보이스 (2022.05.23)", "source_url": U["코치스 보이스 (2022.05.23)"]},
            {"date": "1953.11.25", "title": "웸블리의 히데그쿠티", "text": "헝가리가 웸블리에서 잉글랜드를 6-3으로 이겼다. UEFA는 히데그쿠티가 이 경기에서 '내려선 센터포워드' 역할을 굳혔다고 쓴다. 그는 해트트릭을 기록했다.", "source_name": "UEFA 공식 홈페이지 (2002.02.14)", "source_url": U["UEFA 공식 홈페이지 (2002.02.14)"]},
            {"date": "크루이프 시절", "title": "라우드루프", "text": "코치스 보이스는 요즘 대형에서 가짜 9번을 쓴 첫 예로 요한 크루이프 감독이 바르셀로나에서 미카엘 라우드루프를 쓴 것을 든다.", "source_name": "코치스 보이스 (2022.05.23)", "source_url": U["코치스 보이스 (2022.05.23)"]},
            {"date": "2009.05.02", "title": "베르나베우의 메시", "text": "바르셀로나가 레알 마드리드 원정에서 6-2로 이겼다. 구단은 메시가 오른쪽에서 공격 한가운데로 옮겨 '가짜 9번 자리'에서 뛰었다고 쓴다.", "source_name": "FC 바르셀로나 공식 홈페이지 (2020.05.02)", "source_url": U["FC 바르셀로나 공식 홈페이지 (2020.05.02)"]},
        ]},
        box("헷갈리는 말", "가짜 9번, 10번, 미드필더 공격수", [
            "가짜 9번은 공격수로 나서서 아래로 내려오는 선수다. 출발점이 9번 자리라는 것이 핵심이다.",
            "10번은 처음부터 미드필더 줄과 공격수 줄 사이에 서는 공격형 미드필더다(1편). 가짜 9번이 내려오면 10번이 서던 곳과 겹치기도 한다.",
            "포포투는 임시로 최전방에 선 선수를 아무나 가짜 9번이라고 잘못 부르는 일이 많다고 짚는다. 누가 섰는지보다 어디서 출발해 어디로 움직이는지를 보면 된다.",
        ], span=6),
    ], teaser="같은 9번, 세 가지 길"))

    # ---------- 3면 왜 ① 센터백의 고민 ----------
    PG.append(page("센터백의 고민", [
        art([
            "가짜 9번이 노리는 것은 상대 센터백이다. 센터백은 원래 상대 9번을 막는 사람이다. 그런데 그 9번이 자꾸 자기 앞에서 멀어진다.",
            "코치스 보이스는 이 움직임이 '상대 센터백에게 공격수를 미드필드까지 따라가야 하는지 딜레마를 안길 수 있다'고 쓴다. 포포투도 '상대 센터백의 문제는 언제 따라가고 언제 내버려 둘지 아는 것'이라고 쓴다.",
            "따라가면 센터백이 있던 자리가 빈다. 수비 넷 가운데 한가운데 한 명이 빠진 것이다. 윙어나 미드필더가 그 빈 곳으로 달려 들어가 패스를 받으면 골키퍼와 마주할 수 있다.",
            "따라가지 않으면 가짜 9번은 수비 줄과 미드필더 줄 사이에서 편하게 공을 받는다. 2편에서 본 '포켓'이다. 거기서 몸을 돌리면 슈팅도, 마지막 패스도, 드리블도 된다. 어느 쪽을 골라도 한 곳은 열린다.",
        ], span=12, title="따라갈까, 남을까"),
        vp("① 따라가면",
           "센터백(회색)이 내려온 9번을 따라 올라왔다. 수비 줄 한가운데가 비고, 윙어 11번이 그곳으로 뛴다",
           players=OPP_BACK[:1] + [opp(74, 26, fx=84, fy=24, step=1)] + OPP_BACK[2:] +
                   [pl(63, 30, "9", "hot", fx=84, fy=28, step=0), pl(88, 22, "11", "sub", fx=76, fy=6, step=2)],
           arrows=[(63, 30, 86, 22, "hot", 3)], notes=[(92, 30, "빈 곳", "hot")], span=6),
        vp("② 남으면",
           "센터백이 자리를 지켰다. 9번은 미드필더 줄(회색 셋)과 수비 줄 사이에서 아무도 붙지 않은 채 공을 받고 돌아선다",
           players=OPP_BACK + OPP_MID + [pl(76, 38, "9", "hot", fx=84, fy=32, step=0), pl(56, 30, "8", "sub")],
           arrows=[(56, 30, 74, 38, "hot", 1), (76, 38, 92, 34, "hot", 2)], notes=[(78, 52, "포켓", "hot")], span=6),
        box("실제 장면", "피르미누와 블린트", [
            "마이클 콕스는 2016년 1월 리버풀과 맨체스터 유나이티드의 경기를 예로 들었다. 리버풀의 가운데 공격수 피르미누가 미드필더 자리로 거듭 내려오자 유나이티드 센터백 데일리 블린트가 그를 막으려고 앞으로 끌려 나왔다고 썼다.",
            "콕스는 센터백 블린트가 끌려 나오자 왼쪽 풀백 다르미안이 안으로 좁혀 그 자리를 메웠고, 그래서 리버풀이 오른쪽으로 파고들 공간이 열렸다고 분석했다. 경기는 유나이티드가 1-0으로 이겼다(포포투 마이클 콕스, 2016.01.18).",
        ], span=12),
    ], teaser="따라갈까, 남을까"))

    # ---------- 4면 왜 ② 장점과 약점 ----------
    PG.append(page("무엇을 얻고 무엇을 잃나", [
        art([
            "코치스 보이스가 든 이득 가운데 셋을 옮긴다. 첫째, 센터백이 따라 나오면 측면 공격수나 공격형 미드필더가 뛰어들 틈이 생긴다. 둘째, 그때 상대 풀백이 안으로 좁히면 좁아진 수비 줄 바깥이 열린다. 셋째, 상대 미드필더가 가짜 9번을 막느라 자리를 옮기면, 그가 떠난 자리로 우리 가운데 미드필더가 올라갈 수 있다. 아무도 따라붙지 않으면 가짜 9번이 두 줄 사이에서 자유롭게 받아 돌아선다.",
            "약점도 같은 글에 있다. 가장 먼저, 공을 아주 잘 다루는 센터포워드가 있어야 한다고 쓴다. 그런 선수가 없으면 이 역할은 쓸모가 없다는 것이다. 수비 뒤로 뛰는 가운데 공격수가 없으니 상대 수비는 뒤로 물러설 부담이 적고, 가운데로 올리는 크로스도 덜 위험해진다. 센터백을 셋 세우는 팀은 한 명이 따라 나와도 둘이 남아서 이 역할을 막기 쉽다고도 쓴다.",
            "포포투는 조건을 하나 더 단다. 가짜 9번이 제대로 통하려면 팀이 공을 오래 가져야 한다. 공을 갖지 못하면 이 선수가 주는 위협은 크게 줄어든다.",
        ], span=12, title="틈을 만들고, 골문 앞을 비운다"),
        vp("① 미드필더가 올라간다",
           "상대 미드필더(회색)가 내려온 9번을 막으려고 붙었다. 그 사이 우리 8번이 비어 있는 앞쪽으로 올라간다",
           players=OPP_BACK + [opp(64, 30, fx=70, fy=32, step=1), pl(58, 40, "9", "hot", fx=84, fy=32, step=0), pl(80, 22, "8", "sub", fx=56, fy=20, step=2)],
           arrows=[(58, 40, 78, 22, "hot", 3)], span=4),
        vp("② 크로스 받을 사람이 없다",
           "9번이 내려와 있을 때 윙어가 크로스를 올리면 골문 앞에 우리 편이 없다. 상대 센터백은 편하게 걷어 낸다",
           players=OPP_BACK + [pl(66, 32, "9", "sub"), pl(86, 60, "7", "hot")],
           arrows=[(86, 60, 92, 32, "hot")], notes=[(92, 20, "아무도 없다", "")], span=4),
        vp("③ 센터백이 셋이면",
           "상대가 센터백 셋을 세웠다(가운데 회색 셋. 양 끝 둘은 윙백이다). 가운데 한 명이 9번을 따라 나와도 두 명이 남아 뒤를 지킨다",
           players=[opp(84, 6), opp(86, 20), opp(74, 32, fx=86, fy=32, step=1), opp(86, 44), opp(84, 58), opp(97, 32),
                    pl(63, 32, "9", "hot", fx=84, fy=32, step=0), pl(80, 14, "11")],
           notes=[(92, 32, "둘이 남는다", "")], span=4),
    ], teaser="틈을 만들고, 골문 앞을 비운다"))

    # ---------- 5면 어떻게 하나 ----------
    PG.append(page("어떻게 움직이나", [
        art([
            "가짜 9번은 혼자서 완성되지 않는다. 9번이 비운 골문 앞을 누군가 채워야 한다. 그래서 가짜 9번을 쓰는 팀은 9번이 내려오는 순간 다른 선수가 앞으로 뛰는 약속을 함께 둔다.",
            "1953년 헝가리가 좋은 예다. UEFA는 히데그쿠티가 뒤로 내려서는 동안 두 인사이드 포워드(지금의 공격형 미드필더에 가까운 자리)가 앞으로 올라갔다고 쓴다. 다른 UEFA 기사는 히데그쿠티가 수비수를 자리에서 끌어내 푸슈카시와 코치시에게 공간을 만들었다고 설명한다.",
            "흔히 보는 순서를 그림으로 옮겼다. 팀마다 세부는 다르다. 첫째, 9번이 내려와 공을 받는다. 둘째, 9번이 몸을 돌리거나 한 번에 내준다. 셋째, 양쪽 윙어나 미드필더가 9번이 비운 골문 앞으로 뛰어든다.",
            "공을 잃었을 때는 다르다. 코치스 보이스는 공을 갖지 않을 때 가짜 9번은 대개 보통 공격수의 일, 곧 공을 잃은 직후 다시 압박하고 상대 센터백을 압박하는 일을 한다고 쓴다. 가짜 9번은 '우리 팀이 공을 가졌을 때' 움직임의 이름이다.",
        ], span=12, title="9번이 비우면 누가 채우나"),
        vp("① 내려와서 받는다",
           "9번이 미드필더 자리로 내려오고, 6번이 그 발밑으로 패스한다",
           players=OPP_BACK + OPP_MID[::2] + [pl(66, 32, "9", "hot", fx=84, fy=32, step=0), pl(46, 32, "6", "sub"), pl(76, 8, "11"), pl(76, 56, "7")],
           arrows=[(46, 32, 64, 32, "hot", 1)], span=4),
        vp("② 돌아서거나 내준다",
           "9번이 몸을 돌려 앞을 본다. 상대 센터백이 따라 나오면 그 뒤가 빈다",
           players=OPP_BACK[:1] + [opp(76, 26, fx=84, fy=24, step=0)] + OPP_BACK[2:] + [pl(66, 32, "9", "hot"), pl(76, 8, "11"), pl(76, 56, "7")],
           notes=[(90, 26, "빈 곳", "hot")], span=4),
        vp("③ 윙어가 뛰어든다",
           "윙어 11번과 7번이 9번이 비운 자리로 뛰어들고, 9번이 11번 쪽으로 패스를 넣는다",
           players=OPP_BACK[:1] + [opp(76, 26)] + OPP_BACK[2:] +
                   [pl(66, 32, "9", "hot"), pl(90, 20, "11", "sub", fx=76, fy=8, step=0), pl(88, 46, "7", "sub", fx=76, fy=56, step=0)],
           arrows=[(66, 32, 88, 22, "hot", 1)], span=4),
    ], teaser="9번이 비우면 누가 채우나"))

    # ---------- 6면 세계의 대표 ----------
    PG.append(page("세계의 대표 선수", [
        lst("세계의 대표", "가짜 9번을 상징하는 선수", [
            it("헝가리 · 1953", "난도르 히데그쿠티", "웸블리에서 잉글랜드를 6-3으로 꺾은 경기에서 해트트릭을 기록했다. UEFA는 그가 이 경기에서 '내려선 센터포워드' 역할을 굳혔다고 쓴다. 헝가리는 브리튼 제도(영국과 아일랜드) 밖의 팀으로는 처음 잉글랜드를 그 홈에서 이겼다.", "UEFA 공식 홈페이지 (2002.02.14)"),
            it("아르헨티나 · 바르셀로나", "리오넬 메시", "2009년 5월 2일 레알 마드리드 원정 6-2 승리에서 가짜 9번 자리로 옮겨 두 골을 넣었다. UEFA는 과르디올라가 메시를 가운데로 옮기며, 팀에서 가장 좋은 선수인 그를 상대 골문 가까이에서 자주 쓸수록 골을 넣을 가능성이 커진다는 말을 늘 했다고 쓴다(UEFA 공식 홈페이지, 2016.10.20).", "FC 바르셀로나 공식 홈페이지 (2020.05.02)"),
            it("브라질 · 리버풀", "호베르투 피르미누", "클롭 감독의 리버풀에서 가운데 공격수로 나서 미드필더 자리로 거듭 내려왔다. 상대 센터백을 끌어내 그 옆으로 파고들 공간을 연 장면이 분석 기사에 남아 있다.", "포포투 마이클 콕스 (2016.01.18)"),
            it("덴마크 · 바르셀로나", "미카엘 라우드루프", "코치스 보이스가 요즘 대형에서 쓴 첫 가짜 9번으로 꼽은 선수. 크루이프 감독이 썼다.", "코치스 보이스 (2022.05.23)"),
        ], span=6, rule=False, caption="대표는 편집부가 골랐다. 가짜 9번이라는 역할을 상징하는 선수를 골랐다. 히데그쿠티·피르미누·라우드루프는 자유 라이선스 얼굴 사진을 이번에 확인하지 못해 이름만 적었다"),
        lst("비교", "다른 길의 대표", [
            it("타깃맨", "디디에 드로그바", "포포투는 2012년 챔피언스리그 준결승 바르셀로나전의 드로그바를 요즘 시대 최고의 타깃맨 경기 가운데 하나로 꼽는다. 올리비에 지루, 앨런 시어러도 같은 글에 나온다.", "포포투 타깃맨 (2025.02.16 수정)"),
        ], span=6, rule=False),
        vp("2009년 5월 2일, 메시의 자리",
           "바르셀로나 구단 설명대로 메시가 오른쪽에서 공격 한가운데로 옮긴 것을 그렸다(점선이 오른쪽 자리). 바르셀로나의 다른 선수는 그리지 않았다. 회색 상대 수비 넷과 골키퍼는 높이를 가늠하는 기준일 뿐 실제 위치가 아니다. 실제 경기 장면이 아니라 자리를 옮긴 방향만 보여 준다",
           players=OPP_BACK + [pl(70, 32, "", "hot", n="메시", image="face:메시", fx=80, fy=56)],
           notes=[(78, 46, "오른쪽에서 한가운데로", "hot")], span=6),
    ], teaser="히데그쿠티에서 메시까지"))

    # ---------- 7면 2026 전북 ----------
    jb, ob = JB["bands"], OP["bands"]
    PG.append(page("2026 전북 최전방은 어디서 공을 다뤘나", [
        art([
            f"2026 시즌 전북은 리그 38경기 가운데 {NFW[True][1]}경기를 공격수 한 명, {NFW[True][3]}경기를 공격수 셋으로 시작했다. 경기마다 선발 공격수 가운데 평균 좌우 위치가 한가운데에 가장 가까운 선수를 그날의 9번으로 보고, 그가 공을 다룬 자리(패스·슈팅·드리블을 시작한 자리)를 네 칸으로 나눴다. 상대 팀 9번도 같은 기준으로 셌다.",
            f"전북 9번이 공을 다룬 기록은 {f0(JB['t'])}개다. 우리 진영에서 {jb[0]}개, 경기장 가운데 3분의 1 가운데 상대 쪽 절반(하프라인 위)에서 {jb[1]}개, 상대 골문 쪽 3분의 1의 페널티 박스 밖에서 {jb[2]}개, 페널티 박스 안에서 {jb[3]}개다.",
            f"내려와서 공을 다룬 비율(우리 진영과 가운데 3분의 1)은 전북 {f1(jlow)}%, 상대 팀 9번 {f1(olow)}%로 거의 같다. 차이는 골문 앞이다. 페널티 박스 안 비율이 전북 {f1(jbox)}%, 상대 {f1(obox)}%다. 공중볼 경합도 90분마다 전북 9번 {f1(p90(JB['air'], JB))}번, 상대 9번 {f1(p90(OP['air'], OP))}번이다.",
            f"숫자로 보면 2026 전북의 9번은 가짜 9번보다 골문 앞을 지키는 쪽이었다. 페널티킥을 뺀 경기 중 골도 전북 9번 {JB['gl']}골, 상대 9번 {OP['gl']}골이다. 다만 이 자료에는 공을 받지 않을 때 서 있던 자리가 남지 않는다. 공 없이 내려와 센터백을 끌어낸 움직임은 이 숫자로는 알 수 없다.",
        ], span=6, title="내려오기보다 골문 앞"),
        vp("전북 9번이 공을 다룬 자리",
           f"2026 전북 9번이 공을 다룬 기록 {f0(JB['t'])}개를 네 칸으로 나눈 비율(왼쪽 금색)과 상대 팀 9번 {f0(OP['t'])}개의 비율(오른쪽 흰색). 아래부터 우리 진영, 가운데 3분의 1의 상대 쪽 절반, 상대 1/3의 박스 밖, 페널티 박스 안. 편집부 계산",
           notes=[(BX[b], 20, f"{f1(bp(JB, b))}%", "hot", True) for b in range(4)] + [(BX[b], 46, f"{f1(bp(OP, b))}%", "", True) for b in range(4)] +
                 [(4, 20, "전북", "hot"), (4, 46, "상대", "")],
           anim=False, span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "9번이 공을 다룬 기록 가운데 페널티 박스 안 비율", "items": [
            {"label": "전북", "value": round(jbox, 1), "text": f"{f1(jbox)}%", "state": "hot"},
            {"label": "상대 팀 합계", "value": round(obox, 1), "text": f"{f1(obox)}%"},
        ] + [{"label": f"{t} ({len(r['games'])}경기)", "value": round(bp(r, 3), 1), "text": f"{f1(bp(r, 3))}%"} for t, r in TEAMS],
         "caption": f"전북과의 경기에서 상대 팀 9번이 공을 다룬 기록. 경기 수가 적고 기록이 적은 팀은 숫자가 크게 흔들린다. {NINE}. {NOTE}"},
        table("전북 9번과 상대 팀 9번", [
            ("9번으로 뛴 시간", f"전북 {f0(JB['mins'])}분 · 상대 {f0(OP['mins'])}분 (각 38경기)"),
            ("공을 다룬 기록", f"전북 {f0(JB['t'])}개 · 상대 {f0(OP['t'])}개"),
            ("평균 높이", f"전북 {f1(ax(JB))} · 상대 {f1(ax(OP))} (0 우리 골라인, 100 상대 골라인)"),
            ("우리 진영 + 가운데 3분의 1", f"전북 {f1(jlow)}% · 상대 {f1(olow)}%"),
            ("페널티 박스 안", f"전북 {f1(jbox)}% · 상대 {f1(obox)}%"),
            ("공중볼 경합 (90분당)", f"전북 {f1(p90(JB['air'], JB))}번 · 상대 {f1(p90(OP['air'], OP))}번"),
            ("경기 중 골 (페널티킥 제외)", f"전북 {JB['gl']}골 · 상대 {OP['gl']}골"),
        ], span=6, caption=f"{NINE}. 페널티 박스는 105m × 68m 경기장 기준으로 그었다. {NOTE}"),
    ], teaser="내려오기보다 골문 앞"))

    # ---------- 8면 선수 ----------
    tg_low, mt_low, gt_low = (pct(low(r), r["t"]) for r in (TG, MT, GT))
    PG.append(page("전북 9번, 누가 내려와서 공을 다뤘나", [
        art([
            f"2026 시즌 전북에서 9번으로 선발 출전한 선수는 넷이다. 모따({len(MT['games'])}경기), 티아고({len(TG['games'])}경기), 기티스({len(GT['games'])}경기), 콤파뇨({len(P['콤파뇨']['games'])}경기)다. 9번으로 1,000분 넘게 뛴 선수는 모따와 티아고 둘이다.",
            f"9번으로 300분 넘게 뛴 세 선수의 내려와서 공을 다룬 횟수(우리 진영과 가운데 3분의 1)를 90분마다 따지면 티아고가 {f1(p90(low(TG), TG))}번으로 가장 많다. 모따는 {f1(p90(low(MT), MT))}번, 기티스는 {f1(p90(low(GT), GT))}번이다. 티아고는 공을 다룬 기록 자체가 가장 많고, 페널티킥을 뺀 경기 중 골도 9번으로 뛴 경기에서 {TG['gl']}골로 가장 많다. 내려오기도 하고 골문 앞에서도 마무리한 셈이다.",
            f"모따는 공중볼 경합이 90분마다 {f1(p90(MT['air'], MT))}번으로 티아고({f1(p90(TG['air'], TG))}번)보다 잦다. 2면에서 본 타깃맨에 가까운 숫자다. 공을 다룬 기록 가운데 내려와서 다룬 비율은 기티스가 {f1(gt_low)}%로 가장 높지만, 9번으로 뛴 시간이 {f0(GT['mins'])}분뿐이라 숫자가 흔들릴 수 있다.",
            "이 숫자에도 같은 한계가 있다. 부가기록에는 공을 받기 전에 서 있던 자리가 남지 않는다. 내려와서 센터백을 끌어냈지만 공은 받지 않은 움직임은 세지 못했다.",
        ], span=12, title="티아고, 내려와서 다룬 횟수 1위"),
        cut("티아고", f1(p90(low(TG), TG)), ["90분당 내려와서 공을 다룬 횟수 팀 1위(300분 이상)", f"9번 선발 {len(TG['games'])}경기 · {f0(TG['mins'])}분 · 경기 중 {TG['gl']}골"], span=4),
        cut("모따", f1(p90(MT["air"], MT)), ["90분당 공중볼 경합 팀 1위(1,000분 이상)", f"9번 선발 {len(MT['games'])}경기 · {f0(MT['mins'])}분"], span=4),
        cut("기티스", f"{gt_low:.0f}%", ["내려와서 다룬 비율 팀 1위(300분 이상)", f"9번 선발 {len(GT['games'])}경기 · {f0(GT['mins'])}분"], span=4),
        table("전북 9번별 기록", [
            (r["name"], f"{len(r['games'])}경기 {f0(r['mins'])}분 · 공을 다룬 기록 {r['t']}개 · 내려와서 90분당 {f1(p90(low(r), r))}번({f1(pct(low(r), r['t']))}%) · 박스 안 {f1(bp(r, 3))}% · 공중볼 90분당 {f1(p90(r['air'], r))}번")
            for r in PLY
        ], span=6, caption=f"9번으로 선발 출전한 경기만 셌다. 콤파뇨는 1경기뿐이라 비교에서 뺐다. {NINE}. {NOTE}"),
        vp("세 9번의 자리",
           "세 선수를 '내려와서 공을 다룬 비율'에 맞춰 높이를 달리해 세웠다. 비율이 높을수록 아래(우리 골문 쪽)에 있다. 실제 경기 대형은 아니다",
           players=[pl(round(88 - (tg_low - 40) * 3), 12, "9", "hot", n=f"티아고 {f1(tg_low)}%", image=img("티아고")),
                    pl(round(88 - (mt_low - 40) * 3), 32, "99", "hot", n=f"모따 {f1(mt_low)}%", image=img("모따")),
                    pl(round(88 - (gt_low - 40) * 3), 52, "81", "hot", n=f"기티스 {f1(gt_low)}%", image=img("기티스"))]
                   + OPP_BACK,
           anim=False, span=6),
    ], teaser="티아고, 내려와서 다룬 횟수 1위"))

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "가짜 9번이 들어간 말", [
            it("공격", "\"원톱이 내려와서 받아 줍니다\"", "최전방 공격수가 미드필더 자리까지 내려와 발밑으로 공을 받았다는 뜻이다(2면)."),
            it("공격", "\"센터백을 끌고 나왔어요\"", "내려오는 9번을 상대 센터백이 따라 나와서 수비 줄 한가운데가 비었다는 뜻이다(3면)."),
            it("공격", "\"2선이 침투합니다\"", "9번이 비운 골문 앞으로 윙어나 미드필더가 뛰어든다는 뜻이다(5면)."),
            it("공격", "\"등지고 버텨 줍니다\"", "타깃맨처럼 골문을 등진 채 공을 지켜 동료가 올라올 시간을 번다는 뜻이다(2면)."),
            it("수비", "\"라인 사이에서 놓쳤어요\"", "수비 줄과 미드필더 줄 사이에서 내려온 9번을 아무도 잡지 못했다는 뜻이다(3면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 9번을 볼 때", [
            "첫째, 우리 팀이 공을 가졌을 때 9번이 상대 센터백 옆에 붙어 있는지, 하프라인 쪽으로 걸어 내려오는지 본다.",
            "둘째, 9번이 내려오면 상대 센터백을 본다. 따라 나오면 그 뒤를, 남아 있으면 9번의 발밑을 본다.",
            "셋째, 9번이 비운 골문 앞을 누가 채우는지 본다. 윙어가 안으로 뛰어드는지, 미드필더가 올라가는지 보면 팀의 약속이 보인다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 가짜 9번 역할을 맡은 선수를 고르려 했다. 그런데 전북의 최전방 공격수가 미드필더 자리로 내려와 가짜 9번으로 뛰었다고 짚은 구단·연맹 자료나 기사를 이번에 찾지 못했다.",
            "확인되지 않은 이름을 적을 수는 없어 이번에는 비워 둔다. 기억 속 '내려와서 받아 주던 공격수'가 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="가짜 9번이 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("가짜 9번", "9번 자리에서 출발해 공을 받으러 미드필더 쪽으로 내려오는 최전방 공격수"),
            ("타깃맨", "최전방에서 공중볼을 따내고 수비수를 등지고 공을 지키는 공격수"),
            ("침투형", "수비 줄과 같은 높이에서 수비 뒤로 뛰어 패스를 받는 공격수"),
            ("센터백의 고민", "따라가면 뒤가 비고, 남으면 9번이 공을 편하게 받는다"),
            ("약점", "공 다루는 솜씨가 필요하고, 골문 앞 크로스가 덜 위험해지며, 센터백 셋에 막히기 쉽다"),
            ("대표", "히데그쿠티(1953 헝가리), 라우드루프(크루이프의 바르셀로나), 메시(2009), 피르미누(리버풀)"),
            ("2026 전북", f"9번 기록의 박스 안 비율 {f1(jbox)}% · 상대 9번 {f1(obox)}%"),
            ("내려와서 공을 가장 자주 다룬 전북 9번", f"티아고 90분당 {f1(p90(low(TG), TG))}번 · 공중볼은 모따 90분당 {f1(p90(MT['air'], MT))}번"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "가짜 9번 퀴즈", "items": [
            {"title": "가짜 9번은 어느 쪽으로 움직일까?", "text": "9번 자리에서 아래로, 미드필더 쪽으로 내려온다"},
            {"title": "1953년 웸블리에서 잉글랜드를 6-3으로 꺾은 헝가리의 '내려선 센터포워드'는?", "text": "난도르 히데그쿠티"},
            {"title": "가짜 9번이 내려왔을 때 상대 센터백이 따라 나오면 어디가 빌까?", "text": "수비 줄 한가운데(센터백이 있던 자리)"},
            {"title": "2026 전북 9번 가운데 90분마다 내려와서 공을 다룬 횟수가 가장 많은 선수는?", "text": f"티아고 ({f1(p90(low(TG), TG))}번)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '볼란치'다.",
            "1편 '6번 자리, 8번 자리'와 2편 '하프 스페이스'를 함께 읽으면 이번 편의 9번 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 내려오는 최전방과 센터백의 고민",
        "summary": "골문 앞을 떠나 미드필더 자리로 내려오는 최전방 공격수가 무엇인지, 타깃맨·침투형과 무엇이 다른지, 왜 센터백이 괴로운지 그림으로 풀었다. 2026 전북 9번이 어디서 공을 다뤘는지 직접 세어 상대 9번과 견줬다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "내려오는 최전방"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 가짜 9번", "tagline": "THE FALSE NINE"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_7"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
