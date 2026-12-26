"""칼럼 '알고 보면 쉬운 축구' 8편 '볼란치'를 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_8.py special/easy-8.json
    python scripts/bento_tools.py check special/easy-8.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 기준은 1편과 '벤투의 전북' 4편의 자리 가르기
(bento_tools.py positions)를 두 팀에 똑같이 쓴 것이다:
- 자리: 선발 선수(골키퍼 제외)마다 전반전 패스(PSS·PSU)를 시작한 자리의 평균. 좌표는 각 팀의 공격 방향으로 돌렸고
  105m × 68m 경기장으로 바꿨다(x 0 = 자기 골라인, y 0 = 왼쪽 터치라인).
- 수비 줄: 명단에 수비수(DF)로 오른 선수 가운데 평균 높이가 가장 낮은 넷까지. 맨 앞(평균 높이가 가장 높은) 선수는 최전방.
- 가운데 미드필더: 나머지 가운데 명단상 공격수(FW)가 아니고 평균 좌우 위치가 17m~51m인 선수.
- 볼란치 짝: 가운데 미드필더 가운데 평균 높이가 가장 낮은 두 명. 더 낮은 쪽이 '가장 깊이 선 미드필더'(1편의 6번 자리).
- 나란히: 두 사람의 평균 높이 차이가 3m 안쪽(벤투의 전북 4편과 같은 기준). 그 밖은 '한 명이 뒤'.
- 상대 팀도 같은 기준으로 센다. 가운데 미드필더가 한 명뿐인 경기는 짝을 셀 수 없어 뺀다.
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
PUB = "2026-12-29"
SEQ, LABEL, PART = 8, "8편", "볼란치"
TITLE = "볼란치가 대체 뭔데?"

E.PLAYERS.update({"감보아": ("20250353", 16), "이영재": ("20150104", 28)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "넘버 (2021.12.20) 초대 볼란치": "https://number.bunshun.jp/articles/-/851156",
    "넘버 (2021.12.20) 말의 유래": "https://number.bunshun.jp/articles/-/851155",
    "란시 (2025.05.01)": "https://www.lance.com.br/lancepedia/conheca-a-origem-do-temo-volante.html",
    "주간경향 (2014.06.02)": "https://weekly.khan.co.kr/article/201406021931461",
    "코치스 보이스 (2021.11.17)": "https://learning.coachesvoice.com/cv/double-pivot-football-tactics-explained-bayern-munich-chelsea/",
    "프리미어리그 공식 홈페이지 4-2-3-1 (2025.02.08)": "https://www.premierleague.com/en/news/4243785",
    "프리미어리그 공식 홈페이지 4-1-4-1 (2025.06.22)": "https://www.premierleague.com/en/news/4243851",
    "포포투 (2025.02.11 수정)": "https://www.fourfourtwo.com/features/football-tactics-double-pivot-midfield",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다"
RULE = ("자리는 선발 선수의 전반전 패스 시작점 평균. 볼란치 짝은 수비 줄과 최전방, 측면 선수, 명단상 공격수를 뺀 가운데 미드필더 가운데 "
        "가장 깊이 선 두 명. 두 사람의 높이 차이가 3m 안쪽이면 '나란히'로 셌다. 상대 팀도 같은 기준")
L, W = 105, 68  # 경기장(m)


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True, anim=None, sync=False):
    """세로 경기장 그림. arrows: (x1, y1, x2, y2, s, step, ball)"""
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": list(players)}
    if notes:
        b["notes"] = [dict(zip(("x", "y", "t", "s", "big"), n)) for n in notes]
    if arrows:
        b["arrows"] = []
        for a in arrows:
            d = {"x1": a[0], "y1": a[1], "x2": a[2], "y2": a[3], "s": a[4] if len(a) > 4 else "hot"}
            if len(a) > 5 and a[5] is not None:
                d["step"] = a[5]
            if len(a) > 6 and a[6] is False:
                d["ball"] = False
            b["arrows"].append(d)
    if anim is False:
        b["anim"] = False
    if sync:
        b["sync"] = True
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


def gx(m):  # 미터(길이) -> 그림 x
    return round(m / L * 100, 1)


def gy(m):  # 미터(폭) -> 그림 y
    return round(m / W * 64, 1)


# ---------------------------------------------------------------- 숫자
def count():
    lineup = {}
    for m, d in matches():
        for s in ("home", "away"):
            for p in d["lineup"][s]:
                lineup[(m["game_id"], str(p["player_id"]))] = (p, m)
    pos = defaultdict(list)
    tpass = Counter()  # (경기, 전북 여부) -> 전반전 패스 수(팀 전체)
    EV = list(events())
    assert len({e["GAME_ID"] for e in EV}) == 38
    for e in EV:
        if e["PERIOD_ID"] != 1 or e["detail"] not in ("PSS", "PSU"):
            continue
        tpass[(e["GAME_ID"], e["us"])] += 1
        pos[(e["GAME_ID"], e["us"], str(e["PLAYER_ID"]))].append((e["x"] * L / 100, e["y"] * W / 100))
    G = defaultdict(list)
    for (g, us, pid), v in pos.items():
        p, m = lineup[(g, pid)]
        if not p["starter"] or p["position"] == "GK":
            continue
        G[(g, us)].append({"name": p["name"], "pos": p["position"], "x": mean(a for a, _ in v), "y": mean(b for _, b in v),
                           "n": len(v), "date": m["date"], "game": g})
    duos = {True: [], False: []}
    dm = Counter()
    for (g, us), ps in sorted(G.items(), key=lambda kv: kv[1][0]["date"]):
        dfs = sorted([q for q in ps if q["pos"] == "DF"], key=lambda q: q["x"])[:4]
        rest = sorted([q for q in ps if q not in dfs], key=lambda q: q["x"])
        cms = [q for q in rest[:-1] if 17 <= q["y"] <= 51 and q["pos"] != "FW"]
        if us and cms:
            dm[cms[0]["name"]] += 1
        if len(cms) < 2:
            continue
        a, b = cms[0], cms[1]
        cbs = sorted(dfs, key=lambda q: q["y"])[1:-1] if len(dfs) == 4 else dfs
        duos[us].append({"g": g, "date": a["date"], "deep": a, "mate": b, "gap": b["x"] - a["x"], "lat": abs(a["y"] - b["y"]),
                         "side": b["n"] + a["n"], "team": tpass[(g, us)], "cbx": mean(q["x"] for q in cbs), "ncm": len(cms)})
    return duos, dm


DUOS, DM = count()
JD, OD = DUOS[True], DUOS[False]


def agg(ds):
    return {"n": len(ds), "side": sum(1 for d in ds if d["gap"] < 3), "gap": mean(d["gap"] for d in ds), "lat": mean(d["lat"] for d in ds),
            "deep": mean(d["deep"]["x"] for d in ds), "mate": mean(d["mate"]["x"] for d in ds), "cbx": mean(d["cbx"] for d in ds),
            "share": pct(sum(d["side"] for d in ds), sum(d["team"] for d in ds)), "ps": sum(d["side"] for d in ds), "tp": sum(d["team"] for d in ds)}


JA, OA = agg(JD), agg(OD)
PAIRS = Counter(tuple(sorted((d["deep"]["name"], d["mate"]["name"]))) for d in JD)
INDUO = Counter(n for d in JD for n in (d["deep"]["name"], d["mate"]["name"]))
SIDE_J = [d for d in JD if d["gap"] < 3]


def player(name):
    ds = [d for d in JD if name in (d["deep"]["name"], d["mate"]["name"])]
    me = [d["deep"] if d["deep"]["name"] == name else d["mate"] for d in ds]
    return {"name": name, "games": len(ds), "deep": DM[name], "x": mean(q["x"] for q in me), "y": mean(q["y"] for q in me),
            "pass": mean(q["n"] for q in me), "share": pct(sum(q["n"] for q in me), sum(d["team"] for d in ds))}


PLY = sorted([player(n) for n in INDUO], key=lambda r: (-r["games"], -r["deep"]))
P = {r["name"]: r for r in PLY}
OB, KJ, GB, MS, LY = P["오베르단"], P["김진규"], P["감보아"], P["맹성웅"], P["이영재"]
TOP = [d for d in JD if {d["deep"]["name"], d["mate"]["name"]} == {"오베르단", "김진규"}]
TOPA = agg(TOP)
OB_IN = [d for d in TOP]
ob_x = mean((d["deep"] if d["deep"]["name"] == "오베르단" else d["mate"])["x"] for d in TOP)
kj_x = mean((d["deep"] if d["deep"]["name"] == "김진규" else d["mate"])["x"] for d in TOP)
ob_y = mean((d["deep"] if d["deep"]["name"] == "오베르단" else d["mate"])["y"] for d in TOP)
kj_y = mean((d["deep"] if d["deep"]["name"] == "김진규" else d["mate"])["y"] for d in TOP)
OB_DEEP_IN_TOP = sum(1 for d in TOP if d["deep"]["name"] == "오베르단")

# 본문에 쓰는 핵심 숫자 확인
assert JA["n"] == 38 and OA["n"] == 34                      # 전북은 38경기 모두 짝이 있다. 상대는 4경기를 셀 수 없었다
assert DM == Counter({"오베르단": 15, "감보아": 9, "맹성웅": 8, "김진규": 4, "이영재": 2})  # 1편·벤투의 전북 4편과 같은 숫자
assert sum(DM.values()) == 38
assert JA["side"] == 9 and OA["side"] == 14                 # 나란히 선 경기(벤투의 전북 4편의 9경기와 같다)
assert sum(PAIRS.values()) == 38 and PAIRS[("김진규", "오베르단")] == 13 and PAIRS.most_common(1)[0][0] == ("김진규", "오베르단")
assert INDUO["오베르단"] == 20 and INDUO["김진규"] == 20 and INDUO["감보아"] == 10 and INDUO["맹성웅"] == 9
assert sum(INDUO.values()) == 76
assert [r["name"] for r in PLY[:3]] == ["오베르단", "김진규", "감보아"]
assert round(JA["gap"], 1) == 5.7 and round(OA["gap"], 1) == 5.2
assert round(JA["lat"], 1) == 8.6 and round(OA["lat"], 1) == 10.5
assert JA["share"] > OA["share"]
assert OB_DEEP_IN_TOP == 10 and len(TOP) == 13
AFTER = [d for d in JD if d["date"] > "2026-08-01"]  # 오베르단의 마지막 리그 경기는 8월 1일 서울전(벤투의 전북 4편)
assert max(d["date"] for d in TOP) <= "2026-08-01" and all("오베르단" not in (d["deep"]["name"], d["mate"]["name"]) for d in AFTER)
AFTER_PAIRS = Counter(tuple(sorted((d["deep"]["name"], d["mate"]["name"]))) for d in AFTER)
assert len(AFTER) == 17 and len(AFTER_PAIRS) == 9 and AFTER_PAIRS.most_common(1)[0][1] == 3
assert ob_x < kj_x and ob_y > kj_y  # 둘이 섰을 때 오베르단이 뒤, 김진규가 왼쪽 앞


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


# 그림에 자주 쓰는 사람(세로 경기장: x 0 우리 골문 ~ 100 상대 골문, y 0 왼쪽 ~ 64 오른쪽)
CB = [pl(20, 22, "5"), pl(20, 42, "4")]
FB_LOW = [pl(26, 6, "3"), pl(26, 58, "2")]
GK = [pl(5, 32, "1")]

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀 미드필더의 자리, 전반전 패스", "K리그 데이터포털"),
    ("카를로스 볼란치의 플라멩구 시절, 라이벌 감독들의 '볼란치처럼 뛰어라'", "넘버 (2021.12.20) 초대 볼란치"),
    ("volante가 포르투갈어로 핸들이라는 것, 조너선 윌슨이 적은 1941년 플라멩구", "넘버 (2021.12.20) 말의 유래"),
    ("브라질 축구의 '볼란치'는 선수 카를로스 볼란치에서 나왔다", "란시 (2025.05.01)"),
    ("수비수 앞 홀딩 미드필더를 포르투갈어로 볼란치라고 한다", "주간경향 (2014.06.02)"),
    ("원 볼란치와 더블 피벗의 뜻, 장점과 약점, 대표 짝", "코치스 보이스 (2021.11.17)"),
    ("4-2-3-1의 더블 피벗이 하는 일, 마켈렐레와 한 명의 수비형 미드필더", "프리미어리그 공식 홈페이지 4-2-3-1 (2025.02.08)"),
    ("4-1-4-1에서 혼자 선 수비형 미드필더가 하는 일", "프리미어리그 공식 홈페이지 4-1-4-1 (2025.06.22)"),
    ("더블 피벗의 뜻, 한 명이 표적이 되는 이유, 부스케츠, 짝의 역할 나누기", "포포투 (2025.02.11 수정)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    jside, oside = pct(JA["side"], JA["n"]), pct(OA["side"], OA["n"])

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:김진규:250503",
         "kicker": f"칼럼 {LABEL} · 수비 앞의 두 사람", "title": TITLE,
         "dek": "수비수 바로 앞, 가운데 미드필더 자리. 한 명을 세우면 원 볼란치, 두 명을 세우면 투 볼란치다. 그 차이를 그림으로 푼다",
         "caption": f"2025년 5월 3일 서울 원정 경기의 김진규. 2026 시즌 전북에서 볼란치 짝으로 가장 많이 선발 출전한 두 선수 가운데 한 명이다({KJ['games']}경기, 8면)"},
        art([
            "상대가 공을 잡자 우리 미드필더 둘이 수비수 앞에 나란히 선다. 한 명이 공 쪽으로 붙고, 다른 한 명은 그 뒤를 받친다. 해설자가 말한다. \"투 볼란치가 수비 앞을 단단히 막고 있습니다.\"",
            "볼란치는 1편에서 본 6번 자리의 다른 이름이다. 센터백 바로 앞, 미드필더 가운데 가장 뒤에 서는 선수다. 상대 패스를 끊고, 센터백에게 받은 공을 앞으로 넘긴다.",
            "이 자리에 한 명을 세우면 '원 볼란치', 두 명을 세우면 '투 볼란치' 또는 '더블 볼란치'라고 부른다. 영어로는 같은 두 명을 '더블 피벗'이라고 한다.",
            "이 칼럼은 볼란치라는 말이 어디서 왔는지, 한 명일 때와 두 명일 때 무엇이 다른지, 두 사람이 일을 어떻게 나누는지를 차례로 본다. 뒤쪽에서는 2026 시즌 전북의 중원 짝을 경기마다 직접 가려 상대 팀과 견줬다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("볼란치를 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 금색 두 명이 센터백(4·5번) 앞에 선 투 볼란치다. 센터백 4번의 패스를 오른쪽 볼란치가 받아 앞의 10번에게 넘긴다. 사진은 2026 시즌 전북에서 가장 자주 짝을 이룬 오베르단(오른쪽 뒤)과 김진규(왼쪽 앞)다. 실제 경기 장면은 아니다",
           players=GK + CB + FB_LOW + [pl(36, 40, "6", "hot", n="오베르단", image=img("오베르단")), pl(42, 22, "8", "hot", n="김진규", image=img("김진규")),
                                      pl(60, 32, "10"), pl(70, 8, "11"), pl(70, 56, "7"), pl(84, 32, "9")],
           arrows=[(20, 42, 35, 40, "hot", 0), (36, 40, 58, 33, "hot", 1)], span=7),
        table("30초 요약", [
            ("뜻", "센터백 바로 앞에 서는 가운데 미드필더. 1편의 6번 자리"),
            ("말", "포르투갈어 volante. 낱말 뜻은 자동차 핸들이고, 축구 말로는 1930~40년대 플라멩구의 선수 카를로스 볼란치의 이름에서 왔다는 설명이 있다"),
            ("원 볼란치", "한 명이 수비 앞을 혼자 맡는다. 앞쪽에 한 명을 더 쓸 수 있다"),
            ("투 볼란치", "두 명이 나눠 맡는다. 수비 앞이 두꺼워지는 대신 공격 줄에서 한 명이 빠진다"),
            ("대표", "부스케츠(원), 알론소와 마스체라노·캉테와 포그바(투)"),
            ("2026 전북", f"볼란치 짝이 나란히 선 경기는 {JA['side']}경기({f1(jside)}%). 상대 팀은 {f1(oside)}%"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("핸들일까, 사람 이름일까", [
        art([
            "볼란치는 포르투갈어 'volante'를 우리 식으로 읽은 말이다. 1편에서 6번 자리를 설명하며 '앵커', '홀딩 미드필더'와 같은 자리를 가리키는 말로 소개했다. 주간경향의 2014년 해설 기사도 수비수 앞에서 상대 공격을 방해하고, 공을 빼앗거나 상대 공격을 늦추는 홀딩 미드필더를 포르투갈어로 '볼란치'라고 한다고 썼다.",
            "1편에서는 이 말을 '포르투갈어로 자동차 핸들'이라고만 적었다. 낱말 뜻은 맞다. 일본 스포츠 잡지 넘버의 2021년 기사도 volante가 포르투갈어로 키잡이, 핸들이라는 뜻인 것은 맞다고 쓴다.",
            "그런데 같은 기사는 이 낱말이 축구 자리 이름이 된 까닭은 따로 있다고 짚는다. 1930~40년대 브라질 플라멩구에서 뛴 아르헨티나 태생의 수비형 미드필더 카를로스 볼란치(Carlos Volante)의 이름이라는 것이다. 브라질 스포츠 매체 란시도 브라질 축구의 '볼란치'라는 말이 이 선수에게서 나왔다고 쓴다.",
            "넘버는 일본에 널리 퍼진 '볼란치는 키잡이라는 뜻에서 왔다'는 설명에 물음표를 단다. 이번 편은 넘버와 란시가 쓴 선수 이름 쪽을 따른다. 1편의 '팀의 방향을 잡는다는 뜻'이라는 풀이는 낱말 뜻으로 본 해석이다.",
        ], span=7, title="volante의 두 가지 뜻"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "말의 유래", "title": "사람 이름이 자리 이름으로", "items": [
            {"date": "1938.08.18", "title": "카를로스 볼란치, 플라멩구 첫 출전", "text": "넘버는 플라멩구의 모든 경기를 담은 '플라멩구 연감'을 인용해, 그가 이날 아틀레치쿠 미네이루와의 연습 경기에서 처음 뛰었다고 쓴다.", "source_name": "넘버 (2021.12.20) 초대 볼란치", "source_url": U["넘버 (2021.12.20) 초대 볼란치"]},
            {"date": "1938~1943", "title": "중원 깊은 곳의 축", "text": "같은 기사는 그가 1943년까지 플라멩구의 확고한 주전이었고, 중원 깊은 자리에서 수비의 축이 되면서 넓은 시야와 기술로 공격의 출발점도 됐다고 쓴다. 그가 있던 여섯 시즌에 플라멩구는 리우 주 선수권을 세 번 차지했다. 넘버는 플라비우 코스타 감독이 만든 그 팀의 핵심이 볼란치였다고 쓴다.", "source_name": "넘버 (2021.12.20) 초대 볼란치", "source_url": U["넘버 (2021.12.20) 초대 볼란치"]},
            {"date": "1941", "title": "왼쪽 하프보다 깊은 오른쪽 하프", "text": "넘버는 영국 축구 작가 조너선 윌슨의 전술사 책 『Inverting the Pyramid』에 1941년 플라멩구의 오른쪽 하프 볼란치가 왼쪽 하프 자이미보다 깊은 자리에서 뛰었다고 적혀 있다고 소개한다.", "source_name": "넘버 (2021.12.20) 말의 유래", "source_url": U["넘버 (2021.12.20) 말의 유래"]},
            {"date": "그 뒤", "title": "'볼란치처럼 뛰어라'", "text": "넘버에 따르면 플라멩구를 당해 내지 못한 라이벌 팀 감독들이 자기 팀 수비형 미드필더에게 '너도 볼란치처럼 뛰어라'라고 지시했다. 이 '볼란치처럼'이 어느새 '볼란치로'가 되어 그의 이름이 자리와 역할을 뜻하게 됐다.", "source_name": "넘버 (2021.12.20) 초대 볼란치", "source_url": U["넘버 (2021.12.20) 초대 볼란치"]},
        ]},
        box("헷갈리는 말", "볼란치, 앵커, 피보테, 더블 피벗", [
            "볼란치, 앵커, 홀딩 미드필더는 모두 1편의 6번 자리, 곧 수비 바로 앞의 미드필더를 가리킨다. 말이 온 나라가 다를 뿐이다. 다만 주간경향 기사처럼 수비를 맡는 쪽을 '홀딩', 패스를 이어 주는 쪽을 '앵커'로 나눠 부르는 사람도 있다.",
            "스페인어권에서는 '피보테(pivote)'라는 말을 쓴다. 포포투는 과르디올라의 4-3-3에서 미드필더 셋 가운데 가장 깊은 선수를 '피보테'라고 썼다.",
            "영어 '싱글 피벗'은 원 볼란치, '더블 피벗'은 투 볼란치와 같은 뜻이다. 코치스 보이스는 더블 피벗을 '뒤로 물러선 가운데 미드필더 또는 수비형 미드필더 두 명의 짝'이라고 설명한다.",
        ], span=6),
        vp("원 볼란치와 투 볼란치",
           "왼쪽 절반은 원 볼란치(4-3-3), 오른쪽 절반은 투 볼란치(4-2-3-1)의 미드필더만 그렸다. 금색이 볼란치다. 원 볼란치는 혼자 가운데에 서고 앞에 8번 둘이 선다. 투 볼란치는 둘이 나란히 서고 앞에 10번 하나가 선다",
           players=[pl(20, 10, "5"), pl(20, 26, "4"), pl(36, 18, "6", "hot"), pl(54, 9, "8"), pl(54, 27, "8"),
                    pl(20, 38, "5"), pl(20, 54, "4"), pl(38, 39, "6", "hot"), pl(38, 53, "8", "hot"), pl(60, 46, "10")],
           notes=[(90, 18, "원 볼란치", "hot"), (90, 46, "투 볼란치", "hot")], anim=False, span=6),
    ], teaser="volante의 두 가지 뜻"))

    # ---------- 3면 원 볼란치 ----------
    PG.append(page("원 볼란치, 혼자 지키는 수비 앞", [
        art([
            "원 볼란치는 수비 앞을 한 명이 맡는 방식이다. 4-3-3이나 4-1-4-1처럼 미드필더 가운데 한 명만 뒤에 서는 대형에서 볼 수 있다.",
            "프리미어리그 공식 홈페이지에 실린 코치스 보이스의 4-1-4-1 해설은 이 선수의 일을 센터백 앞 공간을 '가리고, 메우고, 경합하고, 가로채고, 지키는 것'이라고 쓴다. 센터백은 그 덕분에 앞쪽에 덮개를 얻는다. 같은 글은 이 선수가 앞의 미드필더 넷과 함께 올라가는 일이 드물다고도 쓴다.",
            "코치스 보이스는 더블 피벗의 약점으로 '공격 줄에서 한 명을 빼 간다'는 점을 든다. 거꾸로 보면 원 볼란치는 그 한 명을 앞쪽에 더 쓸 수 있다. 대신 4-1-4-1 해설은 그 한 명을 수비 앞에 두는 만큼 다른 곳에서 한 명이 빠지고, 앞의 선수들이 한 명 적은 채로 공간을 지켜야 해 수비 부담이 커진다고 짚는다.",
            "약점은 넓은 땅을 혼자 맡는다는 것이다. 포포투는 축구가 더 거칠어지면서 혼자 선 볼란치가 '가장 노리기 쉬운 자리 가운데 하나'가 됐다고 쓴다. 한 명이 덮어야 할 땅이 넓기 때문이다. 같은 글은 클롭 감독 초기의 리버풀이 맨체스터 시티의 볼란치 페르난지뉴를 둘러싸 고립시킨 장면을 예로 든다.",
        ], span=12, title="앞에 한 명을 더 쓰는 대신"),
        vp("① 수비 앞을 혼자 지킨다",
           "상대(회색)가 우리 수비 앞의 동료에게 패스하는 순간, 금색 6번이 그 패스 길로 나선다. 센터백(4·5번)은 자리를 지킨다",
           players=GK + CB + [pl(52, 32, "6", "hot", fx=36, fy=32), pl(56, 18, "8"), pl(58, 48, "8"), opp(43, 25), opp(68, 42)],
           arrows=[(68, 42, 44, 26, "", None)], sync=True, span=4),
        vp("② 앞에 한 명을 더 쓴다",
           "6번 한 명이 뒤를 맡는 사이 8번 둘이 앞으로 올라가 공격에 더한다",
           players=GK + CB + [pl(36, 32, "6", "hot"), pl(70, 20, "8", "sub", fx=54, fy=18), pl(70, 44, "8", "sub", fx=54, fy=46), pl(86, 32, "9")],
           arrows=[(54, 18, 70, 20, "sub", None, False), (54, 46, 70, 44, "sub", None, False)], sync=True, span=4),
        vp("③ 혼자라서 노림수가 된다",
           "상대 셋(회색)이 6번을 둘러싼다. 6번 양옆의 빈 땅을 한 명이 다 덮을 수는 없다",
           players=GK + CB + [pl(38, 32, "6", "hot"), opp(48, 32, fx=62, fy=32), opp(40, 20, fx=56, fy=14), opp(40, 44, fx=56, fy=50)],
           notes=[(38, 10, "빈 땅", "hot"), (38, 54, "빈 땅", "hot")], sync=True, span=4),
    ], teaser="앞에 한 명을 더 쓰는 대신"))

    # ---------- 4면 투 볼란치 ----------
    PG.append(page("투 볼란치, 둘이 나눠 지키는 수비 앞", [
        art([
            "투 볼란치는 수비 앞에 두 명을 세우는 방식이다. 코치스 보이스는 이 짝이 '4-2-3-1에서 가장 흔히 쓰이고, 10번 한 명 뒤에서 움직인다'고 쓴다. 포포투는 4-4-2나 3-4-3에서도 두 미드필더가 수비 앞의 첫 덮개라면 더블 피벗이라고 설명한다.",
            "코치스 보이스가 든 장점은 이렇다. 수비 앞을 한 명일 때보다 더 두껍게 지킨다. 패스 길이 하나 더 생겨 가운데나 측면에서 수를 늘릴 수 있다. 두 사람이 공 아래를 받쳐 주니 양쪽 풀백이 함께 올라갈 수 있고, 상대가 역습해 오면 두 사람이 나눠서 끊거나 늦출 수 있다. 포포투도 뒤에서 공을 풀어 나오는 수비수에게 패스 길을 두 배로 준다고 쓴다.",
            "한 명이 올라가도 한 명은 남는다. 프리미어리그 공식 홈페이지에 실린 코치스 보이스의 4-2-3-1 해설은 공수가 바뀌는 순간 짝 가운데 한 명이 앞으로 올라가 역습에 힘을 보탤 수 있다고 쓴다. 수비할 때는 한 명이 10번이나 측면 미드필더와 함께 앞으로 나가 압박할 수도 있다.",
            "약점은 코치스 보이스의 더블 피벗 해설에 있다. 공격 줄에서 한 명이 빠진다. 그 수를 되찾으려고 풀백을 올리는 식으로 움직임이 복잡해지고, 이를 익히는 데 시간이 걸린다. 가운데가 붐벼, 혼자 서면 더 잘할 창의적인 깊은 자리 미드필더가 쓸 공간이 줄 수 있다. 두 사람이 비슷한 자리에 서면 '한 사람 몫의 일'밖에 못 한다. 공을 되찾은 뒤 역습에 낄 사람도 줄어든다.",
        ], span=12, title="두껍게 지키는 대신"),
        vp("① 패스 길이 둘",
           "센터백 5번에게 볼란치 둘이 각자 패스 길을 열어 준다. 상대 공격수(회색) 하나로는 두 길을 다 막지 못한다",
           players=GK + CB + [pl(36, 22, "6", "hot"), pl(36, 42, "8", "hot"), opp(30, 32)],
           arrows=[(20, 22, 35, 22, "hot", None, False), (20, 22, 35, 41, "hot", None, False)], anim=False, span=4),
        vp("② 한 명은 오르고 한 명은 남는다",
           "공을 빼앗은 순간 8번이 앞으로 뛰어 역습에 더하고, 6번은 수비 앞에 남는다",
           players=GK + CB + [pl(36, 24, "6", "hot"), pl(62, 40, "8", "hot", fx=38, fy=42), pl(70, 20, "10"), pl(84, 32, "9")],
           arrows=[(38, 42, 62, 40, "sub", None, False)], span=4),
        vp("③ 역습에 낄 사람이 준다",
           "공을 되찾은 순간 앞으로 뛰는 사람은 10번과 양쪽 윙어 셋이다(파란 줄). 볼란치 둘(금색)은 뒤에 남아 있어 상대 수비 넷(회색)을 셋이 상대한다",
           players=GK + CB + [pl(38, 22, "6", "hot"), pl(38, 42, "8", "hot"), pl(72, 32, "10", "sub", fx=56, fy=32), pl(76, 8, "11", "sub", fx=62, fy=8),
                              pl(76, 56, "7", "sub", fx=62, fy=56)] + [opp(88, 12), opp(86, 26), opp(86, 38), opp(88, 52)],
           arrows=[(56, 32, 72, 32, "sub", None, False), (62, 8, 76, 8, "sub", None, False), (62, 56, 76, 56, "sub", None, False)], sync=True, span=4),
    ], teaser="두껍게 지키는 대신"))

    # ---------- 5면 어떻게 나누나 ----------
    PG.append(page("두 볼란치는 일을 어떻게 나누나", [
        art([
            "투 볼란치의 두 사람은 같은 일을 하지 않는 경우가 많다. 포포투는 흔한 짝으로 공을 앞으로 운반하는 깊은 자리의 플레이메이커 한 명과, 공을 따내는 선수나 박스 투 박스 미드필더 한 명을 든다. 두 사람이 서로의 일을 일부 나눠 맡는 일도 많다고 덧붙인다.",
            "예전 4-4-2의 짝은 둘 다 모든 일을 하는 미드필더였다. 포포투는 그 예로 로이 킨과 폴 스콜스, 에마뉘엘 프티와 파트리크 비에이라를 든다. 지금은 한 사람이 한 가지 일을 맡는 시대라며, 세스크 파브레가스와 은골로 캉테 같은 짝을 예로 든다.",
            "그래서 경기 중에는 두 사람의 높이가 다르다. 공을 가졌을 때 한 명은 센터백 가까이 내려와 공을 받고, 다른 한 명은 조금 앞에서 다음 패스를 기다린다. 공을 잃으면 한 명이 먼저 공에 붙고, 다른 한 명은 그 뒤를 메운다. 아래 그림은 그 가운데 한 가지 예다. 팀마다 세부는 다르다.",
        ], span=12, title="패스를 잇는 쪽, 공을 따내는 쪽"),
        vp("① 공을 가졌을 때",
           "6번이 센터백 사이 앞으로 내려와 공을 받고, 같은 순간 8번은 한 칸 앞으로 올라가 다음 패스 길을 연다",
           players=GK + CB + [pl(28, 32, "6", "hot", fx=36, fy=30), pl(50, 40, "8", "hot", fx=38, fy=42), opp(40, 32), opp(58, 22)],
           arrows=[(36, 30, 28, 32, "hot", None, False), (38, 42, 50, 40, "hot", None, False)], sync=True, span=4),
        vp("② 앞으로 잇는다",
           "6번의 패스가 8번에게, 8번이 몸을 돌려 앞의 10번에게 잇는다",
           players=GK + CB + [pl(28, 32, "6", "hot"), pl(50, 40, "8", "hot"), pl(68, 26, "10"), opp(40, 32), opp(58, 22)],
           arrows=[(28, 32, 48, 40, "hot", 0), (50, 40, 66, 27, "hot", 1)], span=4),
        vp("③ 공을 잃었을 때",
           "공을 빼앗기자 8번이 곧바로 공을 가진 상대(회색)에게 붙고, 같은 순간 6번은 그 뒤 가운데로 옮겨 패스 길을 막는다",
           players=GK + CB + [pl(50, 34, "8", "hot", fx=46, fy=42), pl(36, 28, "6", "hot", fx=32, fy=36), opp(59, 34), opp(44, 18)],
           arrows=[(46, 42, 50, 35, "hot", None, False), (32, 36, 36, 29, "hot", None, False)], sync=True, span=4),
    ], teaser="패스를 잇는 쪽, 공을 따내는 쪽"))

    # ---------- 6면 세계의 대표 ----------
    PG.append(page("세계의 대표 선수", [
        lst("세계의 대표", "볼란치를 상징하는 선수", [
            it("이름의 주인 · 플라멩구", "카를로스 볼란치", "아르헨티나 태생의 수비형 미드필더. 1938년부터 1943년까지 플라멩구의 주전으로 뛰었다. 넘버는 라이벌 감독들이 '볼란치처럼 뛰어라'라고 지시한 데서 그의 이름이 자리 이름이 됐다고 쓴다.", "넘버 (2021.12.20) 초대 볼란치"),
            it("원 볼란치 · 바르셀로나", "세르히오 부스케츠", "포포투는 바르셀로나가 미드필드 맨 아래에 부스케츠를 세워 공격을 시작하고, 압박을 벗어나고, 팀 전체의 템포를 조절했다고 쓴다. 1편에서도 6번 자리의 세계 대표로 골랐다.", "포포투 (2025.02.11 수정)"),
            it("원 볼란치 · 2000년대", "클로드 마켈렐레", "코치스 보이스는 2000년대에 나온 4-2-3-1이 처음에는 수비형 미드필더 한 명으로 시작했고, 그 가장 이름난 예가 마켈렐레였다고 쓴다. 나중에 수비 앞에 한 명이 더해졌다.", "프리미어리그 공식 홈페이지 4-2-3-1 (2025.02.08)"),
            it("투 볼란치 · 리버풀 2008/09", "사비 알론소와 하비에르 마스체라노", "코치스 보이스가 더블 피벗의 예로 든 짝. 라파 베니테스 감독의 리버풀이다.", "코치스 보이스 (2021.11.17)"),
            it("투 볼란치 · 프랑스 2018", "은골로 캉테와 폴 포그바", "디디에 데샹 감독의 프랑스가 2018 월드컵에서 쓴 짝으로, 같은 글이 더블 피벗의 예로 든다.", "코치스 보이스 (2021.11.17)"),
        ], span=6, rule=False, caption="대표는 편집부가 골랐다. 볼란치라는 이름과 그 역할을 상징하는 선수를 골랐다. 부스케츠 말고는 자유 라이선스 얼굴 사진을 이번에 확인하지 못해 이름만 적었다"),
        vp("부스케츠의 자리",
           "포포투의 설명대로 바르셀로나 미드필드 맨 아래에 선 부스케츠를 그렸다. 금색 하나가 원 볼란치다. 다른 선수는 자리 번호만 적었고 실제 경기 장면은 아니다",
           players=GK + CB + FB_LOW + [pl(38, 32, "", "hot", n="부스케츠", image="face:부스케츠"), pl(56, 18, "8"), pl(56, 46, "8"),
                                      pl(76, 8, "11"), pl(76, 56, "7"), pl(86, 32, "9")],
           anim=False, span=6),
        box("한 명이냐 두 명이냐", "정답은 없다", [
            "포포투는 투 볼란치가 잘 통하려면 그 자리에 맞고 서로를 채워 주는 두 선수를 찾아야 한다고 쓴다. 가운데를 혼자 다스릴 수 있는 선수가 있다면 '한 명이면 될 자리에 왜 둘을 세우느냐'는 물음도 나온다고 적었다.",
            "결국 감독이 가진 선수와 상대에 따라 고른다. 7면에서 볼 2026 전북도 경기마다 중원의 모양이 달랐다.",
        ], span=12),
    ], teaser="이름의 주인에서 부스케츠까지"))

    # ---------- 7면 2026 전북 ----------
    PG.append(page("2026 전북의 볼란치 짝", [
        art([
            f"2026 시즌 리그 38경기에서 경기마다 전북과 상대 팀의 '볼란치 짝'을 가렸다. 선발 선수의 전반전 패스 시작점 평균으로 자리를 보고, 수비 줄과 최전방, 측면 선수를 뺀 가운데 미드필더 가운데 가장 깊이 선 두 명을 짝으로 봤다. 1편과 같은 방법이다. 전북은 38경기 모두 짝이 나왔고, 상대 팀은 가운데 미드필더가 한 명만 잡힌 4경기를 빼고 {OA['n']}경기를 셌다.",
            f"두 사람의 평균 높이 차이가 3m 안쪽이면 '나란히' 선 것으로 봤다. 투 볼란치에 가까운 모양이다. 전북이 나란히 선 경기는 {JA['side']}경기({f1(jside)}%)였다. 상대 팀은 {OA['side']}경기({f1(oside)}%)다. 평균 높이 차이는 전북 {f1(JA['gap'])}m, 상대 {f1(OA['gap'])}m였고, 두 사람의 좌우 간격은 전북 {f1(JA['lat'])}m, 상대 {f1(OA['lat'])}m였다.",
            f"숫자로 보면 2026 전북의 중원은 한 명이 조금 더 뒤에 서는 쪽이 많았다. 나란히 서기보다 한 명이 받치고 한 명이 앞에 서는 모양이다. 공을 만진 몫은 두 팀이 비슷했다. 전반전 팀 패스 가운데 볼란치 짝이 시작한 비율이 전북 {f1(JA['share'])}%, 상대 {f1(OA['share'])}%로 5분의 1쯤이다.",
            "다만 이 숫자는 공을 가졌을 때의 자리, 그것도 전반전 평균이다. 수비할 때 두 사람이 나란히 섰는지는 이 자료로는 알 수 없다. 경기 중에 대형을 바꾼 것도 섞여 있다.",
        ], span=6, title="나란히보다 앞뒤로"),
        vp("평균으로 본 두 팀의 짝",
           f"왼쪽 절반은 전북(금색), 오른쪽 절반은 상대 팀(흰색) 볼란치 짝의 평균 높이. 아래 동그라미가 더 깊은 쪽, 위가 짝이다. 맨 아래 'CB'는 두 센터백의 평균 높이. 좌우 위치는 그림에서 나눠 놓았을 뿐 실제 좌우가 아니다. {NOTE}",
           players=[pl(gx(JA["cbx"]), 16, "CB"), pl(gx(JA["deep"]), 16, "", "hot"), pl(gx(JA["mate"]), 16 + 9, "", "hot"),
                    pl(gx(OA["cbx"]), 48, "CB"), pl(gx(OA["deep"]), 48, ""), pl(gx(OA["mate"]), 48 + 9, "")],
           notes=[(gx(JA["deep"]) - 4, 8, f"{f1(JA['deep'])}m", "hot"), (gx(JA["mate"]) + 4, 26, f"{f1(JA['mate'])}m", "hot"),
                  (gx(OA["deep"]) - 4, 40, f"{f1(OA['deep'])}m", ""), (gx(OA["mate"]) + 4, 58, f"{f1(OA['mate'])}m", ""),
                  (70, 16, "전북", "hot", True), (70, 48, "상대", "", True)],
           anim=False, span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "볼란치 짝이 나란히(높이 차이 3m 안쪽) 선 경기 비율", "items": [
            {"label": f"전북 {JA['side']}/{JA['n']}경기", "value": round(jside, 1), "text": f"{f1(jside)}%", "state": "hot"},
            {"label": f"상대 {OA['side']}/{OA['n']}경기", "value": round(oside, 1), "text": f"{f1(oside)}%"},
        ], "caption": f"{RULE}. 높이 차이 3m는 '벤투의 전북' 4편과 같은 기준이다. {NOTE}"},
        table("전북 짝과 상대 팀 짝", [
            ("센 경기", f"전북 {JA['n']}경기 · 상대 {OA['n']}경기"),
            ("나란히 선 경기", f"전북 {JA['side']}경기({f1(jside)}%) · 상대 {OA['side']}경기({f1(oside)}%)"),
            ("두 사람의 높이 차이", f"전북 {f1(JA['gap'])}m · 상대 {f1(OA['gap'])}m (평균)"),
            ("두 사람의 좌우 간격", f"전북 {f1(JA['lat'])}m · 상대 {f1(OA['lat'])}m (평균)"),
            ("더 깊은 쪽의 높이", f"전북 {f1(JA['deep'])}m · 상대 {f1(OA['deep'])}m (자기 골라인에서)"),
            ("센터백 평균 높이", f"전북 {f1(JA['cbx'])}m · 상대 {f1(OA['cbx'])}m"),
            ("전반전 팀 패스 가운데 짝의 몫", f"전북 {f1(JA['share'])}%({f0(JA['ps'])}/{f0(JA['tp'])}) · 상대 {f1(OA['share'])}%({f0(OA['ps'])}/{f0(OA['tp'])})"),
        ], span=6, caption=f"{RULE}. 높이는 105m 경기장 기준. {NOTE}"),
    ], teaser="나란히보다 앞뒤로"))

    # ---------- 8면 선수 ----------
    top_pair = PAIRS.most_common()
    PG.append(page("전북 볼란치, 누가 가장 많이 섰나", [
        art([
            f"2026 시즌 전북에서 볼란치 짝으로 선발 출전한 경기가 가장 많은 선수는 오베르단과 김진규로 {OB['games']}경기씩이다. 둘 가운데 더 깊이 선 경기, 곧 1편의 6번 자리에 선 경기는 오베르단이 {OB['deep']}경기, 김진규가 {KJ['deep']}경기다. 그래서 이 일을 가장 많이 한 선수로 오베르단을 꼽았다. 오베르단은 8월에 일본 J리그 파지아노 오카야마로 떠났다('벤투의 전북' 4편).",
            f"가장 자주 나온 짝도 오베르단과 김진규다. {len(TOP)}경기에서 함께 섰다. 그 가운데 {OB_DEEP_IN_TOP}경기에서 오베르단이 더 뒤에 섰다. 평균으로 보면 오베르단이 {f1(ob_x)}m, 김진규가 {f1(kj_x)}m 높이에 섰고, 김진규가 왼쪽으로 조금 비켜 섰다. 한 명이 받치고 한 명이 앞에 서는 짝이다.",
            f"오베르단이 떠난 뒤 {len(AFTER)}경기에서는 짝이 {len(AFTER_PAIRS)}가지로 바뀌었고, 가장 오래 간 짝도 {AFTER_PAIRS.most_common(1)[0][1]}경기였다. 시즌 전체로는 감보아가 {GB['games']}경기(더 깊은 쪽 {GB['deep']}경기), 맹성웅이 {MS['games']}경기({MS['deep']}경기), 이영재가 {LY['games']}경기({LY['deep']}경기)를 볼란치 짝으로 시작했다. 앞쪽 미드필더로 더 많이 뛴 강상윤도 {P['강상윤']['games']}경기를 짝으로 섰다. 시즌 전체로 나온 짝의 조합은 {len(PAIRS)}가지다.",
        ], span=12, title="오베르단, 가장 깊은 자리 15경기"),
        cut("오베르단", f"{OB['deep']}", ["볼란치 중 더 깊은 쪽 선발 팀 1위", f"볼란치 짝 {OB['games']}경기 · 8월 이적"], span=4),
        cut("김진규", f"{KJ['games']}", ["볼란치 짝 선발 공동 1위", f"더 깊은 쪽 {KJ['deep']}경기 · 등번호 97번"], span=4),
        cut("감보아", f"{GB['games']}", ["볼란치 짝 선발 3위", f"더 깊은 쪽 {GB['deep']}경기 · 등번호 16번"], span=4),
        table("전북 볼란치 짝으로 선발 출전한 선수", [
            (r["name"], f"짝 {r['games']}경기 · 더 깊은 쪽 {r['deep']}경기 · 평균 높이 {f1(r['x'])}m · 전반전 패스 경기당 {f1(r['pass'])}개")
            for r in PLY
        ], span=6, caption=f"{RULE}. 평균 높이와 패스는 짝으로 선 경기의 전반전만 셌다. 오베르단은 8월 이적. {NOTE}"),
        vp("가장 자주 나온 짝",
           f"오베르단과 김진규가 함께 선 {len(TOP)}경기의 전반전 평균 자리. 숫자는 자기 골라인에서 잰 평균 높이. 두 사람의 높이는 실제 평균이고, 좌우는 사진이 겹치지 않게 조금 벌려 그렸다(실제 좌우 간격 {f1(abs(ob_y - kj_y))}m). CB 둘은 같은 경기 센터백의 평균 높이다. 아래가 우리 골문. 편집부 계산",
           players=[pl(gx(TOPA["cbx"]), 22, "CB"), pl(gx(TOPA["cbx"]), 42, "CB"),
                    pl(gx(ob_x), gy(ob_y) + 5, "8", "hot", n="오베르단", image=img("오베르단")),
                    pl(gx(kj_x), gy(kj_y) - 5, "97", "hot", n="김진규", image=img("김진규"))],
           notes=[(gx(ob_x), gy(ob_y) + 15, f"{f1(ob_x)}m", "hot"), (gx(kj_x), gy(kj_y) - 15, f"{f1(kj_x)}m", "hot")],
           anim=False, span=6),
        {"type": "bars", "span": 12, "rule_top": True, "title": "2026 전북 볼란치 짝 조합", "items": [
            {"label": f"{a} · {b}", "value": n, "text": f"{n}경기", **({"state": "hot"} if k == 0 else {})} for k, ((a, b), n) in enumerate(top_pair) if n >= 2
        ], "caption": f"2경기 이상 나온 {sum(1 for _, n in top_pair if n >= 2)}개 조합. 나머지 {sum(1 for _, n in top_pair if n == 1)}개 조합은 1경기씩이다. 모두 합쳐 {sum(PAIRS.values())}경기. {RULE}. {NOTE}"},
    ], teaser="오베르단, 가장 깊은 자리 15경기"))
    assert len(PAIRS) == 13 and sum(1 for _, n in top_pair if n >= 2) == 10

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "볼란치가 들어간 말", [
            it("수비", "\"투 볼란치가 수비 앞을 막고 있습니다\"", "수비형 미드필더 둘이 센터백 앞에 서서 상대 패스 길을 막고 있다는 뜻이다(4면)."),
            it("수비", "\"원 볼란치 양옆이 비었어요\"", "혼자 선 볼란치가 덮지 못하는 옆 공간으로 상대가 들어왔다는 뜻이다(3면)."),
            it("공격", "\"볼란치가 내려와서 받아 줍니다\"", "볼란치가 센터백 가까이 내려와 첫 패스를 받는다는 뜻이다(5면)."),
            it("공격", "\"한 명은 올라가고 한 명은 남네요\"", "투 볼란치 가운데 한 명이 공격에 더하고, 다른 한 명이 수비 앞을 지킨다는 뜻이다(4면)."),
            it("교체", "\"볼란치를 하나 더 세웁니다\"", "앞쪽 선수를 빼고 수비형 미드필더를 넣어 원 볼란치에서 투 볼란치로 바꾼다는 뜻이다."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 볼란치를 볼 때", [
            "첫째, 우리 골키퍼나 센터백이 공을 잡았을 때 그 바로 앞에 미드필더가 몇 명 서는지 센다. 한 명이면 원 볼란치, 두 명이면 투 볼란치다.",
            "둘째, 두 명이면 높이를 본다. 나란히 서는지, 한 명이 조금 더 뒤에 서는지 보면 누가 받치는 쪽인지 보인다.",
            "셋째, 공을 잃은 순간을 본다. 누가 먼저 공에 붙고, 누가 그 뒤를 메우는지 보면 두 사람이 일을 어떻게 나눴는지 알 수 있다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 볼란치 짝을 대표하는 두 사람을 고르려 했다. 1편에서 6번 자리의 역대 대표로 김상식과 손준호를 소개했지만, 두 명을 나란히 세운 '투 볼란치'로서 전북의 어느 짝을 짚은 구단·연맹 자료나 기사는 이번에 찾지 못했다.",
            "확인되지 않은 짝을 적을 수는 없어 이번에는 비워 둔다. 기억에 남는 전북의 중원 짝이 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="볼란치가 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("볼란치", "센터백 바로 앞에 서는 가운데 미드필더. 1편의 6번 자리, 앵커, 홀딩 미드필더와 같은 자리"),
            ("말의 유래", "volante는 포르투갈어로 핸들. 축구 말로는 플라멩구의 선수 카를로스 볼란치의 이름에서 왔다는 설명이 있다(넘버, 란시)"),
            ("원 볼란치", "한 명이 수비 앞을 맡는다. 앞쪽에 한 명을 더 쓰지만, 혼자라서 노림수가 되기 쉽다"),
            ("투 볼란치(더블 피벗)", "두 명이 나눠 맡는다. 수비 앞이 두꺼워지고 패스 길이 늘지만, 공격 줄에서 한 명이 빠진다"),
            ("짝의 역할", "보통 패스를 잇는 쪽과 공을 따내는 쪽으로 나눈다"),
            ("대표", "카를로스 볼란치, 부스케츠, 마켈렐레 / 알론소·마스체라노, 캉테·포그바"),
            ("2026 전북", f"짝이 나란히 선 경기 {JA['side']}경기({f1(jside)}%) · 상대 팀 {f1(oside)}%"),
            ("가장 많이 선 전북 볼란치", f"오베르단(더 깊은 쪽 {OB['deep']}경기) · 짝 경기는 오베르단·김진규 {OB['games']}경기씩"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "볼란치 퀴즈", "items": [
            {"title": "볼란치는 1편에서 본 몇 번 자리를 가리키는 말일까?", "text": "6번 자리 (수비형 미드필더)"},
            {"title": "볼란치라는 자리 이름의 주인으로 꼽히는, 1930~40년대 플라멩구의 아르헨티나 태생 미드필더는?", "text": "카를로스 볼란치"},
            {"title": "수비 앞에 두 명을 세우는 투 볼란치를 영어로는 무엇이라고 할까?", "text": "더블 피벗"},
            {"title": "2026 전북에서 볼란치 짝 가운데 더 깊은 쪽으로 가장 많이 선발 출전한 선수는?", "text": f"오베르단 ({OB['deep']}경기)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '스리백과 포백'이다.",
            "1편 '6번 자리, 8번 자리'와 3편 '빌드업'을 함께 읽으면 이번 편의 볼란치 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 수비 앞에 한 명이냐 두 명이냐",
        "summary": "센터백 바로 앞에 서는 미드필더, 볼란치가 무엇인지, 그 말이 어디서 왔는지, 한 명을 세울 때와 두 명을 세울 때 무엇이 다른지 그림으로 풀었다. 2026 전북의 중원 짝을 경기마다 가려 상대 팀과 견줬다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "수비 앞의 한 명, 두 명"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 볼란치", "tagline": "THE VOLANTE"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_8"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
