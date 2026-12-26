"""칼럼 '알고 보면 쉬운 축구' 6편 '인버티드 풀백'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_6.py special/easy-6.json
    python scripts/bento_tools.py check special/easy-6.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 기준:
- 풀백: 그 경기에 수비수(DF)로 선발 출전한 선수가 네 명인 팀에서, 그 경기 모든 이벤트의 평균 좌우 위치가
  가장 왼쪽인 선수를 왼쪽 풀백, 가장 오른쪽인 선수를 오른쪽 풀백으로 봤다. 전북은 38경기 모두 선발 수비수가 넷이다.
  상대는 선발 수비수가 넷인 경기만 센다(셋이나 다섯인 경기는 뺀다). 교체로 들어온 풀백은 세지 않는다.
- 패스: 경기 중 패스와 크로스(TYPE_CD 'PS', 상세 PSS·PSU·OPCS·OPCU)에서 스로인·프리킥·코너킥(TYPE_DETAIL_CD2 TH·FK·CK)은 뺐다.
  크로스 = 상세 OPCS·OPCU.
- 줄: 패스를 시작한 자리를 2편의 다섯 줄로 나눴다(easy_tools.lane). '바깥 줄' = 양쪽 윙 두 줄,
  '안쪽 줄' = 하프 스페이스 두 줄과 중앙.
- 좌표는 각 팀의 공격 방향으로 돌렸다(x 0 = 자기 골문, 100 = 상대 골문). 3분의 1은 경기장 길이를 셋으로 나눴다.
- 9월 9일 강원 원정은 전반 기록만 남아 있다. 그대로 센다.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events, lane
from season_player import matches

NP = Path(__file__).resolve().parents[2]
PUB = "2026-12-27"
SEQ, LABEL, PART = 6, "6편", "인버티드 풀백"
TITLE = "인버티드 풀백이 대체 뭔데?"

E.PLAYERS.update({"김태현": ("20180185", 77), "이영재": ("20150104", 28)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "코치스 보이스 (2022.10.19)": "https://learning.coachesvoice.com/cv/inverted-full-backs-guardiola-cancelo-trent-alexander-arnold-lahm-football-tactics/",
    "코치스 보이스 (2021.07.14)": "https://learning.coachesvoice.com/cv/modern-full-back-explained-alexander-arnold-robertson-alba/",
    "UEFA 공식 홈페이지 (2021.09.28)": "https://www.uefa.com/uefachampionsleague/news/026d-135a2341dcad-6529391e42e4-1000--false-full-backs",
    "스카이스포츠 (2023.02.15)": "https://www.skysports.com/football/news/12040/12810573/pep-guardiola-exclusive-interview-man-city-coach-explains-those-inverted-full-backs-and-why-he-trusts-rico-lewis",
    "프리미어리그 공식 홈페이지 (2023.09.01)": "https://premierleague.com/news/3662628",
    "포포투 (2025.02.16 수정)": "https://www.fourfourtwo.com/features/football-tactics-overlap",
    "FIFA (2017.04.10)": "https://inside.fifa.com/news/behind-the-world-cup-record-cafu-2878937",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
FBNOTE = "풀백은 선발 수비수가 넷인 팀에서 그 경기 평균 위치가 가장 왼쪽·오른쪽인 선수(교체 선수 제외). 상대는 선발 수비수가 넷인 경기만 셌다. 패스는 경기 중 패스와 크로스(스로인·프리킥·코너킥 제외)"
LANES = ["L윙", "L하프", "중앙", "R하프", "R윙"]
LY = {"L윙": 6.5, "L하프": 18.2, "중앙": 32, "R하프": 45.8, "R윙": 57.5}  # 다섯 줄의 가운데(그림 y)
OPEN = {"PSS", "PSU", "OPCS", "OPCU"}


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


def opp(x, y, fx=None, fy=None):
    p = {"x": x, "y": y, "s": "opp"}
    if fx is not None:
        p["fx"], p["fy"] = fx, fy
    return p


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{E.NAME} · {tab}", "blocks": blocks}


def pct(a, b):
    return 100 * a / b if b else 0.0


# ---------------------------------------------------------------- 숫자
T1, T2 = 100 / 3, 200 / 3


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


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
    dfs = defaultdict(list)
    for (g, us, pid), v in ys.items():
        p = lineup.get((g, pid))
        if p and p["position"] == "DF" and p["starter"]:
            dfs[(g, us)].append((mean(v), pid))
    FB = {}  # (경기, 전북 여부, 선수 id) -> "L" / "R"
    four = Counter()
    for (g, us), v in dfs.items():
        if len(v) != 4:
            continue
        four[us] += 1
        v.sort()
        FB[(g, us, v[0][1])], FB[(g, us, v[-1][1])] = "L", "R"
    assert four[True] == 38  # 전북은 38경기 모두 선발 수비수 넷
    idx = {m["game_id"]: m for m in json.loads((NP.parent / "c_report" / "data" / "index.json").read_text(encoding="utf-8"))["matches"]}

    def blank():
        return {"n": 0, "lanes": Counter(), "out": 0, "in": 0, "cross": 0, "thirds": Counter(), "in_up": 0, "up": 0,
                "fin": 0, "fin_in": 0, "games": set(), "in_t": Counter()}

    R = defaultdict(blank)
    starts = Counter()  # 전북 풀백 선발 (이름, 쪽)
    for (g, us, pid), s in FB.items():
        if us:
            starts[(lineup[(g, pid)]["name"], s)] += 1
    for e in EV:
        s = FB.get((e["GAME_ID"], e["us"], str(e["PLAYER_ID"])))
        if not s or e["kind"] != "PS" or e["detail"] not in OPEN or e.get("TYPE_DETAIL_CD2"):
            continue
        l = lane(e["y"])
        inside = l in ("L하프", "중앙", "R하프")
        team = "jb" if e["us"] else "op"
        opp_name = None if e["us"] else (idx[e["GAME_ID"]]["away"] if idx[e["GAME_ID"]]["home"] == "전북" else idx[e["GAME_ID"]]["home"])
        keys = [team, (team, s)] + ([("p", str(e["PLAYER_ID"]))] if e["us"] else [("t", opp_name)])
        for k in keys:
            r = R[k]
            r["n"] += 1
            r["lanes"][l] += 1
            r["in" if inside else "out"] += 1
            r["thirds"][third(e["x"])] += 1
            r["games"].add(e["GAME_ID"])
            r["in_t"][third(e["x"])] += inside
            if third(e["x"]) >= 1:
                r["up"] += 1
                r["in_up"] += inside
            if third(e["x"]) == 2:
                r["fin"] += 1
                r["fin_in"] += inside
            if e["detail"] in ("OPCS", "OPCU"):
                r["cross"] += 1
            if e["us"]:
                r["name"] = e["name"]
    for k, r in R.items():
        assert r["in"] + r["out"] == r["n"] == sum(r["lanes"].values()) == sum(r["thirds"].values())
    assert R["jb"]["n"] == R[("jb", "L")]["n"] + R[("jb", "R")]["n"]
    assert R["op"]["n"] == R[("op", "L")]["n"] + R[("op", "R")]["n"]
    assert R["jb"]["n"] == sum(r["n"] for k, r in R.items() if k[0] == "p")
    assert R["op"]["n"] == sum(r["n"] for k, r in R.items() if k[0] == "t")
    # 데이터포털 출전 시간
    d = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
    c = d["columns"]
    mins = {row[c["name"]]: int(str(row[c["minutes"]]).replace(",", "")) for row in d["rows"]
            if row[c["team"]] == "전북" and row[c["season"]] != "합계"}
    return R, starts, four, mins


R, STARTS, FOUR, MINS = count()
JB, OP = R["jb"], R["op"]
JL, JR, OL, OR = R[("jb", "L")], R[("jb", "R")], R[("op", "L")], R[("op", "R")]
PLY = sorted([r for k, r in R.items() if k[0] == "p"], key=lambda r: -r["n"])
MAIN = [r for r in PLY if r["n"] >= 300]  # 패스 300개 이상
BY_IN = sorted(MAIN, key=lambda r: -pct(r["in"], r["n"]))
TEAMS = sorted([(k[1], r) for k, r in R.items() if k[0] == "t"], key=lambda t: -pct(t[1]["in"], t[1]["n"]))
P = {r["name"]: r for r in PLY}


def ip(r):
    return pct(r["in"], r["n"])


def iu(r):
    return pct(r["in_up"], r["up"])




KTH, KTW, CWJ = P["김태현"], P["김태환"], P["최우진"]
TOP_TEAM, LOW_TEAM = TEAMS[0], TEAMS[-1]

# 본문에 쓰는 핵심 숫자 확인
assert FOUR[False] == 30
assert JB["n"] == 2872 and OP["n"] == 1852 and len(OP["games"]) == 30
assert round(ip(JB), 1) == 14.8 and round(ip(OP), 1) == 30.5
assert [round(pct(JB["in_t"][t], JB["thirds"][t]), 1) for t in range(3)] == [17.4, 13.3, 15.4]
assert [round(pct(OP["in_t"][t], OP["thirds"][t]), 1) for t in range(3)] == [36.2, 33.3, 18.7]
assert JB["cross"] == 197 and OP["cross"] == 121
assert [r["name"] for r in MAIN] == ["김태환", "김태현", "최우진"]
assert BY_IN[0] is KTH and round(ip(KTH), 1) == 19.7 and BY_IN[-1] is CWJ and round(ip(CWJ), 1) == 11.8
assert max(PLY, key=lambda r: r["cross"]) is KTW and KTW["cross"] == 74
assert STARTS[("김태환", "R")] == 23 and STARTS[("최우진", "L")] == 23 and STARTS[("김태현", "L")] == STARTS[("김태현", "R")] == 10
assert TOP_TEAM[0] == "서울" and LOW_TEAM[0] == "제주" and ip(JB) < ip(LOW_TEAM[1])  # 전북이 어느 상대보다도 낮다
assert JL["lanes"]["L윙"] == 1195 and JR["lanes"]["R윙"] == 1234


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


# 그림에 자주 쓰는 사람들(세로 경기장: x 0 우리 골문 ~ 100 상대 골문, y 0 왼쪽 ~ 64 오른쪽)
GK = pl(5, 32, "1")
CB = [pl(20, 24, "5"), pl(20, 40, "4")]
OPP_MID = [opp(62, 14), opp(60, 32), opp(62, 50), opp(76, 32), opp(78, 12), opp(78, 52)]

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북 풀백과 상대 풀백의 패스 위치, 선수 출전 시간", "K리그 데이터포털"),
    ("인버티드 풀백의 뜻, 크루이프·과르디올라·람·알라바·칸셀루·알렉산더아널드, 장점과 약점", "코치스 보이스 (2022.10.19)"),
    ("요즘 풀백의 뜻, 오버래핑·언더래핑, 1958년 브라질의 두 산투스, 바깥 뒤 공간", "코치스 보이스 (2021.07.14)"),
    ("칸셀루가 미드필더처럼 뛴 경기, 람이 안으로 들어온 이유, 과르디올라 '공을 가지고 수비한다'", "UEFA 공식 홈페이지 (2021.09.28)"),
    ("과르디올라가 직접 밝힌 세 가지 이유, 리코 루이스와 람", "스카이스포츠 (2023.02.15)"),
    ("아스널 진첸코의 인버티드 왼쪽 풀백(2022/23)", "프리미어리그 공식 홈페이지 (2023.09.01)"),
    ("오버래핑과 언더래핑의 뜻", "포포투 (2025.02.16 수정)"),
    ("카푸, 월드컵 결승 세 번(1994·1998·2002)", "FIFA (2017.04.10)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    jin, oin = ip(JB), ip(OP)
    jt = [pct(JB["in_t"][t], JB["thirds"][t]) for t in range(3)]
    ot = [pct(OP["in_t"][t], OP["thirds"][t]) for t in range(3)]

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:최우진:260411-1",
         "kicker": f"칼럼 {LABEL} · 안으로 들어오는 수비수", "title": TITLE,
         "dek": "터치라인을 오르내리던 풀백이 경기장 안쪽에 서 있다. 요즘 축구가 풀백에게 맡긴 새 일을 그림으로 푼다",
         "caption": f"2026년 4월 11일 서울 원정 경기의 최우진. 2026 시즌 전북의 왼쪽 풀백으로 가장 많이 선발로 나왔다({STARTS[('최우진', 'L')]}경기, 8면)"},
        art([
            "공을 가진 쪽은 맨체스터 시티다. 그런데 오른쪽 풀백이 터치라인에 없다. 수비형 미드필더 옆, 경기장 안쪽에 서서 공을 받는다. 해설자가 말한다. \"풀백이 안으로 들어왔습니다. 인버티드 풀백이죠.\"",
            "풀백은 수비 네 명 가운데 양쪽 끝에 서는 수비수다. 1편에서 본 2번(오른쪽)과 3번(왼쪽) 자리다. 현대 축구에서 풀백은 흔히 공격할 때 터치라인을 따라 앞으로 달려 나가 크로스를 올린다.",
            "인버티드 풀백은 반대로 움직인다. 우리 팀이 공을 가지면 바깥이 아니라 안쪽으로 들어온다. '인버티드(inverted)'는 '뒤집힌'이라는 뜻이다. 늘 하던 움직임을 뒤집었다는 말로 보면 쉽다.",
            "이 칼럼은 인버티드 풀백이 무엇인지, 바깥으로 달리는 오버래핑 풀백과 무엇이 다른지, 왜 생겼는지를 차례로 본다. 뒤쪽에서는 2026 시즌 전북 풀백들이 어디서 패스했는지 직접 세어 상대 팀 풀백과 견줬다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("인버티드 풀백을 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 우리 팀이 공을 잡자 오른쪽 풀백(금색 2번)이 터치라인에서 안쪽으로 들어와 6번 옆에 선다(점선은 원래 자리). 오른쪽 바깥은 윙어 7번이 넓게 지킨다",
           players=[GK] + CB + [pl(26, 8, "3"), pl(40, 42, "2", "hot", fx=30, fy=58), pl(38, 26, "6", "sub"),
                                pl(58, 20, "8"), pl(58, 44, "10"), pl(80, 6, "11"), pl(80, 58, "7"), pl(88, 32, "9")],
           arrows=[(20, 40, 38, 41)], notes=[(30, 60, "원래 자리", ""), (48, 52, "안으로", "hot")], span=7),
        table("30초 요약", [
            ("뜻", "우리 팀이 공을 가지면 터치라인을 떠나 경기장 안쪽(미드필더 자리)으로 들어오는 풀백"),
            ("견줄 말", "오버래핑 풀백. 윙어 바깥으로 돌아 앞으로 달린다"),
            ("왜", "가운데에 패스할 사람을 늘리고, 공을 잃었을 때 역습을 먼저 막는다"),
            ("약점", "맨 뒤 수비 줄이 한 명 줄고, 여러 자리를 소화하는 선수가 필요하다"),
            ("대표", "과르디올라의 바이에른 뮌헨과 맨체스터 시티, 필리프 람, 주앙 칸셀루"),
            ("2026 전북", f"풀백 패스의 {f1(jin)}%가 안쪽 세 줄에서 나왔다. 상대 풀백은 {f1(oin)}%"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("바깥으로 달리나, 안으로 들어오나", [
        art([
            "코치스 보이스는 인버티드 풀백을 이렇게 정의한다. '자기 팀이 공을 가졌을 때 가운데 공간으로 들어오는 풀백.' 여기서 중요한 말은 '공을 가졌을 때'다. 같은 글은 공을 잃으면 이 풀백이 잠시 가운데에 남아 역습을 늦춘 뒤, 결국 수비 줄의 원래 자리로 돌아간다고 쓴다.",
            "비교할 대상은 오버래핑 풀백이다. 같은 매체는 요즘 풀백을 '넷이 서는 수비 줄의 바깥 수비수이면서 공격에도 끼어드는 선수'로 설명하고, 앞에 있는 바깥 미드필더를 지나쳐 달리는 오버래핑과 언더래핑을 끊임없이 해야 한다고 쓴다.",
            "축구 잡지 포포투의 설명으로 오버래핑은 공을 가진 동료 바깥으로 돌아 달리는 것이다. 예를 들면 윙어가 공을 잡고 안으로 들어올 때 풀백이 그 바깥 터치라인을 따라 앞으로 달려 크로스를 노린다(이 예는 편집부 설명이다). 언더래핑은 동료 안쪽으로 파고드는 달리기다. 포포투는 언더래핑이 인버티드 풀백에게서 볼 만한 움직임이라고도 쓴다. 둘 다 앞으로 달리는 움직임이다.",
            "인버티드 풀백은 앞으로 달리기보다 '안으로 들어와 선다'. 2편에서 하프 스페이스로 들어가는 세 가지 방법 가운데 하나로 잠깐 본 그 움직임이다. 풀백이 미드필더 줄에 서면 수비 넷이 셋으로 줄고, 가운데 미드필더가 한 명 늘어난다.",
        ], span=12, title="같은 2번, 다른 길"),
        vp("① 보통의 풀백 자리",
           "수비 넷이 한 줄로 선다. 양쪽 끝(금색 2번, 3번)이 풀백이다",
           players=[GK] + CB + [pl(24, 8, "3", "hot"), pl(24, 56, "2", "hot"), pl(40, 32, "6", "sub")], anim=False, span=4),
        vp("② 오버래핑",
           "윙어 7번이 안으로 좁혀 오자, 풀백 2번이 그 바깥 터치라인을 따라 앞으로 달린다",
           players=[GK] + CB + [pl(24, 8, "3"), pl(76, 58, "2", "hot", fx=30, fy=58, step=0), pl(70, 44, "7", "sub", fx=70, fy=58, step=0),
                                pl(40, 32, "6")],
           arrows=[(70, 44, 82, 58, "hot", 1)], span=4),
        vp("③ 인버티드",
           "풀백 2번이 안으로 들어와 6번 옆에 선다. 바깥은 윙어 7번 몫이다",
           players=[GK] + CB + [pl(24, 8, "3"), pl(40, 44, "2", "hot", fx=26, fy=58), pl(76, 58, "7", "sub"), pl(40, 26, "6")],
           arrows=[(20, 40, 38, 43)], span=4),
        {"type": "timeline", "span": 6, "rule_top": True, "kicker": "역할의 역사", "title": "앞으로 달리던 풀백이 안으로", "items": [
            {"date": "1958", "title": "공격하는 풀백", "text": "코치스 보이스는 1958년 월드컵 우승팀 브라질이 공격적인 풀백 니우통 산투스와 자우마 산투스를 썼다고 적는다.", "source_name": "코치스 보이스 (2021.07.14)", "source_url": U["코치스 보이스 (2021.07.14)"]},
            {"date": "크루이프 시절", "title": "바르셀로나", "text": "같은 매체는 과르디올라보다 여러 해 앞서 요한 크루이프가 바르셀로나에서 인버티드 풀백을 썼다고 쓴다.", "source_name": "코치스 보이스 (2022.10.19)", "source_url": U["코치스 보이스 (2022.10.19)"]},
            {"date": "바이에른", "title": "람이 안으로", "text": "과르디올라는 바이에른 뮌헨에서 필리프 람을 인버티드 오른쪽 풀백으로 썼다. 왼쪽 풀백 다비드 알라바도 안으로 들어왔다.", "source_name": "코치스 보이스 (2022.10.19)", "source_url": U["코치스 보이스 (2022.10.19)"]},
            {"date": "2020/21", "title": "칸셀루", "text": "UEFA는 맨체스터 시티의 주앙 칸셀루가 묀헨글라트바흐와의 챔피언스리그 16강 1차전에서 사실상 미드필더로 뛰었다고 썼다.", "source_name": "UEFA 공식 홈페이지 (2021.09.28)", "source_url": U["UEFA 공식 홈페이지 (2021.09.28)"]},
            {"date": "2023.02", "title": "리코 루이스", "text": "스카이스포츠 인터뷰에서 과르디올라가 인버티드 풀백을 쓰는 이유를 직접 밝혔다. 그 자리의 리코 루이스는 '랭커셔의 람'으로 불렸다.", "source_name": "스카이스포츠 (2023.02.15)", "source_url": U["스카이스포츠 (2023.02.15)"]},
        ]},
        box("헷갈리는 말", "오버래핑, 언더래핑, 인버티드 윙어", [
            "오버래핑은 동료 바깥으로, 언더래핑은 동료 안쪽으로 달려 앞으로 나가는 것이다. 둘 다 풀백만 하는 것은 아니다.",
            "인버티드 풀백은 앞으로 달리는 것보다 안쪽 미드필더 자리에 서는 것이 핵심이다. 공을 잃으면 잠시 가운데에서 역습을 늦춘 뒤 수비 줄로 돌아가야 한다.",
            "'인버티드 윙어'는 다른 말이다. 주로 쓰는 발과 반대쪽 측면에 서는 윙어를 가리킨다. 이 연재의 '윙어의 발' 편에서 따로 다룬다.",
        ], span=6),
    ], teaser="같은 2번, 다른 길"))

    # ---------- 3면 왜 ① ----------
    PG.append(page("왜 안으로 들어오나", [
        art([
            "과르디올라 감독은 2023년 2월 스카이스포츠 인터뷰에서 이유를 셋으로 들었다. 첫째는 선수의 능력이다. 둘째는 '윙어를 높고 넓게 세우는 것을 좋아해서'다. 셋째는 '짧은 패스를 아주 좋아해서'다.",
            "UEFA 공식 홈페이지가 전한 말도 같은 쪽을 가리킨다. 2020/21 챔피언스리그 16강에서 묀헨글라트바흐와 2차전을 치른 뒤 BT 스포츠 인터뷰에서 그는 가운데에 사람을 더 두는 주된 이유가 '짧은 패스를 주고받을 선수를 넷, 다섯, 혹은 여섯 명 두어 경기를 더 잘 다스리는 것'이라고 했고, 큰 생각은 '공을 가지고 수비한다'는 것이라고 덧붙였다. 풀어 말하면, 우리가 공을 가진 동안에는 상대가 공격할 수 없다는 말이다.",
            "그림으로 보면 쉽다. 풀백 한 명이 안으로 들어오면 가운데에서 패스할 사람이 한 명 늘어난다. 6번 혼자 서 있던 자리에 둘이 서고, 공을 가진 수비수 앞에 보낼 곳이 더 생긴다. 코치스 보이스도 인버티드 풀백이 '가운데 미드필더 자리에 한 명을 더해' 그곳에서 상대보다 숫자를 많게 만들 수 있다고 쓴다.",
            "윙어의 자리도 달라진다. 풀백이 바깥 길을 비워 주니 윙어는 터치라인에 붙어 높이 머문다. 상대 풀백은 윙어를 막느라 넓게 서야 하고, 그만큼 안쪽 틈이 벌어진다.",
        ], span=12, title="가운데 한 명 더, 바깥은 윙어에게"),
        vp("① 가운데 한 명 더",
           "6번 혼자 서 있던 줄에 풀백 2번이 들어와 둘이 된다. 그 앞의 상대(회색)는 하나다. 공을 가진 4번이 보낼 곳이 늘어난다",
           players=[GK] + CB + [pl(26, 8, "3"), pl(40, 42, "2", "hot", fx=26, fy=58, step=0), pl(40, 24, "6", "sub"),
                                opp(54, 32)],
           arrows=[(20, 40, 38, 42, "hot", 1), (40, 42, 40, 26, "hot", 2)], span=4),
        vp("② 윙어는 높고 넓게",
           "풀백이 안으로 들어가 바깥 길이 비었다. 윙어 7번이 터치라인에 붙어 높이 선다. 상대 풀백(회색)이 따라 나오면 안쪽 틈이 벌어진다",
           players=[pl(42, 44, "2", "sub"), pl(80, 58, "7", "hot", fx=68, fy=50), pl(80, 20, "9"),
                    opp(84, 52, fx=84, fy=44), opp(82, 32), opp(96, 32)],
           arrows=[(42, 44, 78, 57)], notes=[(88, 42, "틈", "hot")], span=4),
        vp("③ 공을 가지고 수비한다",
           "가운데 짧은 패스 길이 촘촘해지면(금색 화살표) 공을 오래 지킨다. 공을 가진 동안에는 상대가 공격하지 못한다",
           players=[pl(22, 24, "5"), pl(22, 40, "4"), pl(40, 44, "2", "hot"), pl(40, 24, "6", "hot"), pl(56, 34, "8", "sub"),
                    opp(56, 18), opp(54, 50)],
           arrows=[(22, 24, 38, 24), (40, 24, 40, 42), (40, 44, 54, 34), (56, 34, 24, 40)], span=4),
    ], teaser="가운데 한 명 더, 바깥은 윙어에게"))

    # ---------- 4면 왜 ② 역습, 그리고 약점 ----------
    PG.append(page("역습을 먼저 막는다, 그리고 약점", [
        art([
            "인버티드 풀백의 또 다른 쓸모는 공을 잃은 다음에 보인다. 공을 빼앗긴 순간 상대는 가장 빠른 길, 흔히 가운데로 공을 몰고 나온다. 이때 풀백이 이미 가운데에 서 있으면 그 길을 먼저 막는다.",
            "UEFA 공식 홈페이지는 바이에른 뮌헨에서 람이 안으로 들어온 것이, 풀백이 바깥에 넓게 있을 때 생기는 상대 역습의 위험을 줄이려는 것이었다고 적는다. 코치스 보이스는 인버티드 풀백을 쓰는 팀은 공을 오래 가지는 팀이어서 상대의 주된 공격이 깊은 곳에서 시작하는 역습이 된다고 설명한다. 그 역습을 끊는 데 가운데의 풀백이 쓸모 있다는 것이다.",
            "약점도 같은 글에 있다. 코치스 보이스는 가장 큰 약점으로 '여러 자리를 아주 잘 소화하는 선수가 필요하다'는 점을 꼽는다. 수비수이면서 미드필더처럼 좁은 곳에서 몸을 돌려 패스해야 하기 때문이다. 또 풀백이 둘째 줄로 올라서면 맨 뒤 수비 줄에 한 명이 줄어든다.",
            "오버래핑 풀백에도 약점이 있다. 같은 매체는 풀백이 앞으로 나간 사이 바깥에 큰 빈틈이 생기고, 상대가 그곳으로 역습하면 센터백들이 빠르게 몰고 오는 공격수 앞에 그대로 노출될 수 있다고 쓴다. 어느 쪽이든 공짜는 없다. 바깥 뒤를 비우느냐, 맨 뒤 한 명을 비우느냐의 선택이다.",
        ], span=12, title="공을 잃은 다음을 미리 준비한다"),
        vp("① 가운데 길을 먼저 막는다",
           "공을 잃었다(회색 상대가 공을 잡음). 가운데에 미리 서 있던 풀백 2번(금색)이 6번과 함께 가운데 길을 좁힌다",
           players=[GK] + CB + [pl(42, 40, "2", "hot", fx=44, fy=44), pl(44, 22, "6", "sub"), opp(56, 32, fx=64, fy=34)],
           arrows=[(64, 34, 56, 32, "mv", 0), (56, 32, 46, 34, "mv", 1)], notes=[(50, 50, "좁힌다", "hot")], span=4),
        vp("② 오버래핑의 빈틈",
           "풀백 2번이 앞으로 나간 사이 공을 잃었다. 상대가 비어 있는 바깥 뒤(오른쪽 아래)로 공을 보낸다. 풀백이 없으니 센터백 4번이 바깥으로 끌려 나가 막아야 한다",
           players=[GK] + CB + [pl(78, 58, "2", "sub"), opp(56, 40), opp(30, 54, fx=50, fy=56)],
           arrows=[(56, 40, 32, 54, "hot")], notes=[(24, 58, "빈 곳", "hot")], span=4),
        vp("③ 인버티드의 빈틈",
           "풀백이 안에 있는 동안 공이 상대 윙어(회색)에게 넘어가면, 맨 뒤 수비 줄에는 셋만 남는다. 4번이 바깥쪽으로 끌려 나가야 한다",
           players=[GK, pl(20, 24, "5"), pl(24, 50, "4", "hot", fx=20, fy=40), pl(24, 8, "3"), pl(42, 40, "2", "sub"), opp(30, 57, fx=40, fy=58), opp(26, 34)],
           notes=[(12, 56, "수비 셋", "")], span=4),
    ], teaser="공을 잃은 다음을 미리 준비한다"))

    # ---------- 5면 어떻게 하나 ----------
    PG.append(page("어떻게 움직이나", [
        art([
            "인버티드 풀백은 혼자 움직이지 않는다. 풀백이 들어오면 다른 선수들이 그 빈자리를 채우거나 자리를 바꾼다. 흔히 보는 순서를 그림으로 옮겼다. 팀마다 세부는 다르다.",
            "첫째, 공이 골키퍼나 센터백에게 있다. 이때 풀백은 아직 바깥에 서서 상대 윙어를 넓게 끌어낸다. 둘째, 공이 센터백에게서 앞으로 나갈 때 풀백이 안으로 들어와 6번 옆에 선다. 셋째, 윙어가 터치라인 높은 곳에서 바깥을 맡는다.",
            "코치스 보이스는 바이에른 뮌헨의 알라바가 하나뿐인 수비형 미드필더가 두 센터백 사이로 내려가면 안으로 들어왔다고 설명한다. 편집부가 풀어 보면, 6번이 뒤로 내려가 두 센터백 사이에 서고 풀백이 비워진 미드필더 자리로 들어가는 식이다.",
            "같은 글(2022년)은 당시 리버풀의 트렌트 알렉산더아널드도 다룬다. 처음에는 오버래핑하는 오른쪽 풀백으로 이름을 알렸지만 점점 안쪽으로 움직임을 넓혔다. 한 선수가 두 가지를 다 하는 경우도 있다는 뜻이다.",
        ], span=12, title="풀백이 들어오면 누가 나가나"),
        vp("① 공은 뒤에, 풀백은 바깥",
           "골키퍼가 센터백 4번에게 공을 준다. 풀백 2번은 아직 터치라인에 서서 상대 윙어(회색)를 바깥으로 끌어낸다",
           players=[GK] + CB + [pl(26, 8, "3"), pl(30, 58, "2", "hot"), pl(40, 32, "6", "sub"), pl(66, 58, "7"),
                                opp(40, 52)],
           arrows=[(5, 32, 18, 40)], span=4),
        vp("② 풀백이 안으로",
           "공이 앞으로 나가는 순간 2번이 안쪽 6번 옆으로 들어온다. 상대 윙어는 따라갈지 말지 정해야 한다",
           players=[GK] + CB + [pl(26, 8, "3"), pl(42, 44, "2", "hot", fx=30, fy=58), pl(40, 26, "6", "sub"), pl(66, 58, "7"),
                                opp(40, 52)],
           arrows=[(20, 40, 40, 43)], span=4),
        vp("덧붙임 · 6번이 내려가는 짝",
           "알라바의 경우를 편집부가 그림으로 풀었다. 6번이 두 센터백 사이로 내려가고(점선 원이 원래 자리), 왼쪽 풀백 3번이 안으로 들어와 6번이 있던 자리 근처에 선다. 오른쪽 풀백 2번은 앞으로 올라가 있다",
           players=[GK, pl(20, 16, "5", fx=20, fy=24, step=0), pl(20, 48, "4", fx=20, fy=40, step=0), pl(18, 32, "6", "sub", fx=38, fy=32, step=0),
                    pl(38, 26, "3", "hot", fx=26, fy=8, step=1), pl(58, 58, "2")],
           arrows=[(18, 32, 36, 27, "hot", 2)], span=4),
    ], teaser="풀백이 들어오면 누가 나가나"))

    # ---------- 6면 세계의 대표 ----------
    PG.append(page("세계의 대표 선수", [
        lst("세계의 대표", "인버티드 풀백을 상징하는 선수", [
            it("독일 · 바이에른 뮌헨", "필리프 람", "과르디올라가 바이에른 뮌헨에서 인버티드 오른쪽 풀백으로 쓴 선수. 코치스 보이스는 압박 속에서 공을 받는 능력 덕에 이 자리에서 매우 효과적이었다고 쓴다.", "코치스 보이스 (2022.10.19)"),
            it("포르투갈 · 맨체스터 시티", "주앙 칸셀루", "2020/21 챔피언스리그 16강 1차전에서 사실상 미드필더로 뛰었다.", "UEFA 공식 홈페이지 (2021.09.28)"),
            it("잉글랜드 · 맨체스터 시티", "리코 루이스", "과르디올라가 믿고 맡긴 인버티드 풀백. '랭커셔의 람'으로 불렸다.", "스카이스포츠 (2023.02.15)"),
            it("우크라이나 · 아스널", "올렉산드르 진첸코", "프리미어리그 공식 홈페이지는 아르테타 감독이 2022/23 시즌 그를 인버티드 왼쪽 풀백으로 성공적으로 썼다고 평가했다.", "프리미어리그 공식 홈페이지 (2023.09.01)"),
        ], span=6, rule=False, caption="대표는 편집부가 골랐다. 인버티드 풀백을 상징하는 선수를 골랐다. 자유 라이선스 얼굴 사진을 이번에 확인하지 못해 이 네 명은 이름만 적었다"),
        lst("세계의 대표", "오버래핑 풀백을 상징하는 선수", [
            it("브라질 · 1958 월드컵", "니우통 산투스, 자우마 산투스", "1958년 월드컵 우승팀 브라질의 공격적인 두 풀백.", "코치스 보이스 (2021.07.14)"),
            it("브라질 · 풀백", "카푸", "FIFA는 그를 역대 가장 뛰어난 풀백 가운데 한 명으로 꼽고, 30대 후반까지 터치라인을 오르내렸다고 썼다. 월드컵 결승을 세 번 연속(1994·1998·2002) 뛰었다.", "FIFA (2017.04.10)"),
        ], span=6, rule=False),
        vp("두 풀백, 두 길",
           "한 그림에 두 길을 나란히 놓으려고 카푸의 길(바깥 터치라인을 따라 앞으로)은 오른쪽에, 람의 길(안쪽 미드필더 자리로)은 왼쪽에 그렸다. 람은 실제로는 오른쪽 풀백이었고, 그림에서만 자리를 왼쪽으로 옮겼다. 두 선수가 같은 팀에서 뛴 것은 아니다",
           players=[GK] + CB + [pl(74, 56, "", "hot", n="카푸", image="face:카푸", fx=26, fy=56),
                                pl(42, 20, "", "sub", n="람", fx=26, fy=8), pl(40, 36, "6")],
           notes=[(56, 46, "바깥으로 앞으로", "hot"), (50, 10, "안으로", "")], span=12),
    ], teaser="람과 카푸"))

    # ---------- 7면 2026 전북 ----------
    jl = JB["lanes"]
    PG.append(page("2026 전북 풀백은 어디서 패스했나", [
        art([
            f"2026 시즌 전북은 리그 38경기 모두 수비수 넷으로 선발을 짰다. 경기마다 그 넷 가운데 가장 왼쪽과 가장 오른쪽에서 뛴 선수를 풀백으로 보고, 그들이 패스를 시작한 자리를 2편의 다섯 줄로 나눴다. 상대 팀 풀백도 같은 기준으로 셌다(수비수 넷으로 시작한 {len(OP['games'])}경기).",
            f"전북 풀백의 경기 중 패스는 {f0(JB['n'])}개다. 그 가운데 양쪽 바깥 두 줄(윙)에서 시작한 패스가 {f0(JB['out'])}개, 안쪽 세 줄(하프 스페이스 둘과 중앙)에서 시작한 패스가 {f0(JB['in'])}개다. 안쪽 비율은 {f1(jin)}%다.",
            f"전북을 상대한 풀백들은 수비수 넷으로 시작한 {len(OP['games'])}경기에서 {f0(OP['n'])}개 가운데 {f0(OP['in'])}개, {f1(oin)}%를 안쪽에서 시작했다. 전북의 두 배쯤이다. 집계한 열 팀(부천 제외) 가운데 전북보다 안쪽 비율이 낮은 팀은 없었다.",
            f"차이는 자기 진영과 가운데에서 크다. 경기장 길이를 셋으로 나누면 자기 진영 3분의 1에서 안쪽 비율은 전북 {f1(jt[0])}%, 상대 {f1(ot[0])}%, 가운데 3분의 1에서는 전북 {f1(jt[1])}%, 상대 {f1(ot[1])}%다. 공격하는 쪽 3분의 1에서는 전북 {f1(jt[2])}%, 상대 {f1(ot[2])}%로 가까워진다.",
            f"숫자로 보면 2026 전북 풀백은 인버티드보다 바깥 길을 지키는 쪽이었다. 크로스(경기 중)는 전북 풀백이 38경기 {JB['cross']}개(경기당 {JB['cross']/38:.1f}개), 상대 풀백이 {len(OP['games'])}경기 {OP['cross']}개(경기당 {OP['cross']/len(OP['games']):.1f}개)다. 패스 가운데 크로스의 비율은 {100*JB['cross']/JB['n']:.1f}%와 {100*OP['cross']/OP['n']:.1f}%로 비슷하다. 다만 이 자료에는 감독의 지시가 남지 않는다. 일부러 바깥에 세웠는지는 이 숫자로는 알 수 없다.",
        ], span=6, title="바깥 길을 지킨 풀백"),
        {"type": "bars", "span": 6, "rule_top": False, "title": "풀백 패스 가운데 안쪽 세 줄에서 시작한 비율", "items": [
            {"label": "전북", "value": round(jin, 1), "text": f"{f1(jin)}%", "state": "hot"},
            {"label": "상대 팀 합계", "value": round(oin, 1), "text": f"{f1(oin)}%"},
        ] + [{"label": f"{t} ({len(r['games'])}경기)", "value": round(ip(r), 1), "text": f"{f1(ip(r))}%"} for t, r in TEAMS],
         "caption": f"전북과의 경기에서 상대 팀 풀백이 한 패스. 부천은 전북전에 수비수 넷으로 시작한 경기가 없어 빠졌다. 경기 수가 적은 팀은 숫자가 크게 흔들린다. {FBNOTE}. {NOTE}"},
        vp("전북 풀백의 패스는 어느 줄에서",
           f"2026 전북 풀백의 경기 중 패스 {f0(JB['n'])}개를 시작한 줄로 나눴다. 숫자는 개수. 왼쪽은 주로 최우진, 오른쪽은 주로 김태환이다. 편집부 계산",
           lanes=["hot", "", "", "", "hot"],
           players=[pl(30, 8, "66", "hot", n="최우진", image=img("최우진")), pl(30, 56, "23", "hot", n="김태환", image=img("김태환"))],
           notes=[(60, LY[l], f0(jl[l]), "hot" if l in ("L윙", "R윙") else "", True) for l in LANES], anim=False, span=6),
        table("전북 풀백과 상대 풀백", [
            ("경기 중 패스", f"전북 {f0(JB['n'])}개 (38경기) · 상대 {f0(OP['n'])}개 ({len(OP['games'])}경기)"),
            ("안쪽 세 줄에서", f"전북 {f0(JB['in'])}개 ({f1(jin)}%) · 상대 {f0(OP['in'])}개 ({f1(oin)}%)"),
            ("자기 진영 3분의 1 안쪽 비율", f"전북 {f1(jt[0])}% · 상대 {f1(ot[0])}%"),
            ("가운데 3분의 1 안쪽 비율", f"전북 {f1(jt[1])}% · 상대 {f1(ot[1])}%"),
            ("공격하는 쪽 3분의 1 안쪽 비율", f"전북 {f1(jt[2])}% · 상대 {f1(ot[2])}%"),
            ("왼쪽 풀백 / 오른쪽 풀백 안쪽 비율", f"전북 {f1(ip(JL))}% / {f1(ip(JR))}% · 상대 {f1(ip(OL))}% / {f1(ip(OR))}%"),
            ("경기 중 크로스", f"전북 {JB['cross']}개 (38경기) · 상대 {OP['cross']}개 ({len(OP['games'])}경기)"),
        ], span=6, caption=f"{FBNOTE}. 줄은 2편과 같은 기준(페널티 박스 옆선, 골 에어리어 옆선). {NOTE}"),
    ], teaser="바깥 길을 지킨 풀백"))

    # ---------- 8면 선수 ----------
    PG.append(page("전북에서 가장 안으로 들어온 풀백", [
        art([
            f"풀백으로 선발 출전해 경기 중 패스를 300개 넘게 한 전북 선수는 셋이다. 김태환({STARTS[('김태환', 'R')]}경기 오른쪽), 최우진({STARTS[('최우진', 'L')]}경기 왼쪽), 김태현(왼쪽 {STARTS[('김태현', 'L')]}경기, 오른쪽 {STARTS[('김태현', 'R')]}경기)이다.",
            f"안쪽 세 줄에서 시작한 패스의 비율이 가장 높은 선수는 김태현이다. {f0(KTH['n'])}개 가운데 {f0(KTH['in'])}개, {f1(ip(KTH))}%다. 왼쪽과 오른쪽을 오가며 뛴 유일한 선수이기도 하다. 그래도 상대 팀 풀백 평균({f1(oin)}%)보다는 낮다.",
            f"김태환은 패스 {f0(KTW['n'])}개로 셋 가운데 가장 많고, 경기 중 크로스도 {KTW['cross']}개로 가장 많다. 안쪽 비율은 {f1(ip(KTW))}%다. 최우진은 안쪽 비율이 {f1(ip(CWJ))}%로 셋 가운데 가장 낮다. 패스 {f0(CWJ['n'])}개 가운데 {f0(CWJ['lanes']['L윙'])}개를 왼쪽 바깥 줄에서 시작했다.",
            "이 기준은 '패스를 시작한 자리'다. 공을 갖지 않았을 때 어디 서 있었는지는 부가기록에 남지 않는다. 그래서 공 없이 안으로 들어와 서 있던 시간은 이 숫자로는 알 수 없다.",
        ], span=12, title="김태현, 안쪽 비율 1위"),
        cut("김태현", f"{f1(ip(KTH))}%", ["안쪽 세 줄 패스 비율 팀 1위", f"패스 {f0(KTH['n'])}개 중 {f0(KTH['in'])}개 · 좌우 {STARTS[('김태현', 'L')] + STARTS[('김태현', 'R')]}경기"], span=4),
        cut("김태환", str(KTW["cross"]), ["풀백 경기 중 크로스 팀 1위", f"패스 {f0(KTW['n'])}개 · 오른쪽 {STARTS[('김태환', 'R')]}경기"], span=4),
        cut("최우진", f"{f1(pct(CWJ['lanes']['L윙'], CWJ['n']))}%", ["왼쪽 바깥 줄 패스 비율", f"패스 {f0(CWJ['n'])}개 · 왼쪽 {STARTS[('최우진', 'L')]}경기"], span=4),
        table("전북 풀백별 패스", [
            (r["name"], f"{f0(r['n'])}개 · 안쪽 {f1(ip(r))}% · 크로스 {r['cross']}개 · 풀백 선발 {len(r['games'])}경기") for r in PLY if r["n"] >= 100
        ], span=6, caption=f"풀백으로 선발 출전한 경기의 패스만 셌다(패스 100개 이상). {FBNOTE}. {NOTE}"),
        vp("세 풀백의 안쪽 비율",
           "세 선수의 '안쪽 세 줄 패스 비율'을 사진 옆에 적었다. 오른쪽 아래 김태환, 왼쪽 아래 최우진, 가운데로 한 걸음 들어온 김태현. 비율이 가장 높은 김태현만 한 줄 안쪽에 세웠다. 실제 경기 대형은 아니다",
           players=[pl(30, 8, "66", "hot", n=f"최우진 {f1(ip(CWJ))}%", image=img("최우진")),
                    pl(30, 56, "23", "hot", n=f"김태환 {f1(ip(KTW))}%", image=img("김태환")),
                    pl(44, 20, "77", "hot", n=f"김태현 {f1(ip(KTH))}%", image=img("김태현")),
                    pl(20, 32, "", "sub", n="센터백")],
           lanes=["", "sub", "sub", "sub", ""], anim=False, span=6),
    ], teaser="김태현, 안쪽 비율 1위"))

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "인버티드 풀백이 들어간 말", [
            it("공격", "\"풀백이 안으로 좁혀 들어옵니다\"", "공을 가진 동안 풀백이 미드필더 자리에 선다는 뜻이다(2면)."),
            it("공격", "\"풀백이 오버래핑합니다\"", "윙어 바깥으로 돌아 터치라인을 따라 달린다는 뜻이다(2면)."),
            it("공격", "\"윙어가 넓게 서 있어요\"", "풀백이 안으로 들어간 대신 윙어가 바깥을 맡았다는 뜻이다(3면)."),
            it("수비", "\"역습 대비가 돼 있네요\"", "공을 잃었을 때 가운데 길을 먼저 막을 사람이 있다는 뜻이다(4면)."),
            it("수비", "\"풀백 뒤 공간이 비었습니다\"", "풀백이 앞으로 나간 사이 바깥 뒤가 열렸다는 뜻이다(4면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 풀백을 볼 때", [
            "첫째, 우리 골키퍼나 센터백이 공을 잡았을 때 풀백이 터치라인에 남는지, 공이 앞으로 나갈 때 안쪽으로 들어오는지 본다.",
            "둘째, 풀백이 들어오면 6번과 윙어를 본다. 6번이 내려가는지, 윙어가 터치라인에 붙어 높이 서는지 보면 팀의 약속이 보인다.",
            "셋째, 공을 잃은 순간 풀백이 어디 있는지 본다. 가운데에 있으면 역습 길을 막고, 바깥 앞에 있으면 그 뒤가 비어 있다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 인버티드 풀백 역할을 맡은 선수를 고르려 했다. 그런데 지난 시즌들의 전북 풀백이 안으로 들어와 미드필더처럼 뛰었다고 짚은 구단·연맹 자료나 기사를 이번에 찾지 못했다.",
            "확인되지 않은 이름을 적을 수는 없어 이번에는 비워 둔다. 기억 속 '안으로 들어오던 풀백'이 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="인버티드 풀백이 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("인버티드 풀백", "우리 팀이 공을 가지면 안쪽 미드필더 자리로 들어오는 풀백"),
            ("오버래핑 풀백", "윙어 바깥으로 돌아 터치라인을 따라 앞으로 달리는 풀백"),
            ("언더래핑", "동료 안쪽으로 파고들어 앞으로 달리는 것"),
            ("왜", "가운데 패스할 사람을 늘리고, 윙어를 넓게 세우고, 역습을 먼저 막는다"),
            ("약점", "맨 뒤 수비 줄이 한 명 줄고, 수비와 미드필드를 다 하는 선수가 필요하다"),
            ("대표", "람(바이에른 뮌헨), 칸셀루·리코 루이스(맨체스터 시티), 진첸코(아스널)"),
            ("2026 전북", f"풀백 패스의 안쪽 비율 {f1(jin)}% · 상대 풀백 {f1(oin)}%"),
            ("전북에서 가장 안쪽", f"김태현 {f1(ip(KTH))}% · 크로스 1위 김태환 {KTW['cross']}개"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "인버티드 풀백 퀴즈", "items": [
            {"title": "인버티드 풀백은 언제 안으로 들어올까?", "text": "우리 팀이 공을 가졌을 때"},
            {"title": "윙어 바깥으로 돌아 달리는 풀백의 움직임은?", "text": "오버래핑"},
            {"title": "과르디올라가 바이에른 뮌헨에서 인버티드 풀백으로 쓴 선수는?", "text": "필리프 람"},
            {"title": "2026 전북 풀백 가운데 안쪽 패스 비율이 가장 높은 선수는?", "text": f"김태현 ({f1(ip(KTH))}%)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '가짜 9번'이다.",
            "2편 '하프 스페이스'와 3편 '빌드업'을 함께 읽으면 이번 편의 풀백 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 터치라인을 떠나 안쪽으로",
        "summary": "안으로 들어오는 풀백이 무엇인지, 바깥으로 달리는 오버래핑 풀백과 무엇이 다른지, 왜 생겼는지 그림으로 풀었다. 2026 전북 풀백이 어디서 패스했는지 직접 세어 상대 풀백과 견줬다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "안으로 들어오는 수비수"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 인버티드 풀백", "tagline": "THE INVERTED FULL-BACK"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_6"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
