"""칼럼 '알고 보면 쉬운 축구' 9편 '스리백과 포백'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_9.py special/easy-9.json
    python scripts/bento_tools.py check special/easy-9.json

2026 전북 숫자는 K리그 경기 기록(선발 명단)과 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 명단의 수비수: 경기 기록의 선발 명단에 수비수(DF)로 적힌 선수 수.
- 자리: 선발 선수(골키퍼 제외)마다 전반전 패스(PSS·PSU)를 시작한 자리의 평균(8편과 같다). 좌표는 각 팀의 공격 방향으로 돌렸고
  105m × 68m 경기장으로 바꿨다(x 0 = 자기 골라인, y 0 = 왼쪽 터치라인).
- 풀백과 센터백: 명단 수비수가 넷인 경기만 센다. 넷을 좌우 위치 순으로 늘어놓아 가운데 둘을 센터백, 양 끝을 풀백으로 본다.
- 풀백의 높이는 두 센터백 평균 높이에서 잰 차이(m). 두 풀백 가운데 더 낮은 쪽을 '더 뒤에 선 풀백'이라고 부른다.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events
from season_player import matches, TEAM

PUB = "2026-12-30"
SEQ, LABEL, PART = 9, "9편", "스리백과 포백"
TITLE = "스리백과 포백"

E.PLAYERS.update({"김태현": ("20180185", 77), "김하준": ("20230250", 15), "이상명": ("20250159", 24),
                  "박지수": ("20130142", 5), "연제운": ("20160157", 3)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "프리미어리그 공식 홈페이지 3-4-3 (2025.06.22)": "https://www.premierleague.com/en/news/4244194",
    "프리미어리그 공식 홈페이지 4-3-3 (2025.06.22)": "https://www.premierleague.com/en/news/4243812",
    "프리미어리그 공식 홈페이지 3-5-2 (2022.02.11)": "https://www.premierleague.com/en/news/4244123",
    "코치스 보이스 윙백 (2022.06.08)": "https://learning.coachesvoice.com/?p=57274",
    "코치스 보이스 포메이션 (2021.12.02)": "https://learning.coachesvoice.com/cv/formations-football-tactics-explained-best-most-used/",
    "아스널 공식 홈페이지 (2026.11.19)": "https://www.arsenal.com/feature/why-a-7-0-loss-at-newcastle-led-to-our-golden-era-ajy5Q5Z8Lbbg",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 경기 기록과 부가기록으로 센 편집부 계산이다"
RULE = ("명단 수비수가 넷인 경기만 셌다. 넷 가운데 좌우 가운데 둘을 센터백, 양 끝을 풀백으로 보고, 선발 선수의 전반전 패스 시작점 평균으로 "
        "높이를 쟀다. 풀백의 높이는 두 센터백 평균 높이에서 잰 차이")
L, W = 105, 68  # 경기장(m)
CPL3 = "프리미어리그 공식 홈페이지 3-4-3 (2025.06.22)"
CPL4 = "프리미어리그 공식 홈페이지 4-3-3 (2025.06.22)"
CPL5 = "프리미어리그 공식 홈페이지 3-5-2 (2022.02.11)"
CWB = "코치스 보이스 윙백 (2022.06.08)"
CFORM = "코치스 보이스 포메이션 (2021.12.02)"
ARS = "아스널 공식 홈페이지 (2026.11.19)"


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


def f1(v):
    return f"{v:.1f}"


def sg(v):  # 부호 붙인 m
    return f"{v:+.1f}m"


# ---------------------------------------------------------------- 숫자
def count():
    lineup, meta = {}, {}
    for m, d in matches():
        mt = d["meta"]
        side = "home" if mt["home"]["team_id"] == TEAM else "away"
        o = "away" if side == "home" else "home"
        meta[m["game_id"]] = {"date": mt["date"], "opp": mt[o]["short"], "gf": mt["score"][side], "ga": mt["score"][o]}
        for s in ("home", "away"):
            for p in d["lineup"][s]:
                lineup[(m["game_id"], str(p["player_id"]))] = p
    pos = defaultdict(list)
    EV = list(events())
    assert len({e["GAME_ID"] for e in EV}) == 38
    for e in EV:
        if e["PERIOD_ID"] == 1 and e["detail"] in ("PSS", "PSU"):
            pos[(e["GAME_ID"], e["us"], str(e["PLAYER_ID"]))].append((e["x"] * L / 100, e["y"] * W / 100))
    # 명단 수비수 수(선발, 골키퍼 제외)는 이벤트와 상관없이 명단에서 센다
    ndf = Counter()
    for (g, pid), p in lineup.items():
        if p["starter"] and p["position"] == "DF":
            ndf[(g, p["team_id"] == TEAM)] += 1
    G = defaultdict(list)
    for (g, us, pid), v in pos.items():
        p = lineup[(g, pid)]
        if not p["starter"] or p["position"] == "GK":
            continue
        G[(g, us)].append({"name": p["name"], "pos": p["position"], "x": mean(a for a, _ in v), "y": mean(b for _, b in v)})
    rows = {True: [], False: []}
    for (g, us), ps in G.items():
        dfs = [q for q in ps if q["pos"] == "DF"]
        assert len(dfs) == ndf[(g, us)]  # 선발 수비수는 모두 전반전 패스가 있다
        if len(dfs) != 4:
            continue
        dfs = sorted(dfs, key=lambda q: q["y"])
        lb, cl, cr, rb = dfs
        cbx = (cl["x"] + cr["x"]) / 2
        lo, hi = sorted((lb, rb), key=lambda q: q["x"])
        rows[us].append({"g": g, **meta[g], "cbx": cbx, "lb": lb, "rb": rb, "cl": cl, "cr": cr, "lo": lo, "hi": hi,
                         "lor": lo["x"] - cbx, "hir": hi["x"] - cbx, "gap": hi["x"] - lo["x"]})
    return ndf, rows, meta


NDF, ROWS, META = count()
JR, OR = ROWS[True], ROWS[False]
JDF = Counter(v for (g, us), v in NDF.items() if us)
ODF = Counter(v for (g, us), v in NDF.items() if not us)
ODD = sorted([g for (g, us), v in NDF.items() if not us and v != 4], key=lambda g: META[g]["date"])
ODD_REC = Counter("승" if META[g]["gf"] > META[g]["ga"] else "무" if META[g]["gf"] == META[g]["ga"] else "패" for g in ODD)
ODD_TEAMS = Counter(META[g]["opp"] for g in ODD)


def agg(rs):
    return {"n": len(rs), "cbx": mean(r["cbx"] for r in rs), "lor": mean(r["lor"] for r in rs), "hir": mean(r["hir"] for r in rs),
            "gap": mean(r["gap"] for r in rs), "left_hi": sum(1 for r in rs if r["hi"] is r["lb"])}


JA, OA = agg(JR), agg(OR)
LO = Counter(r["lo"]["name"] for r in JR)
HI = Counter(r["hi"]["name"] for r in JR)
FB = Counter(n for r in JR for n in (r["lb"]["name"], r["rb"]["name"]))


def fbp(name):
    xs = [q["x"] - r["cbx"] for r in JR for q in (r["lb"], r["rb"]) if q["name"] == name]
    side = Counter("왼쪽" if r["lb"]["name"] == name else "오른쪽" for r in JR if name in (r["lb"]["name"], r["rb"]["name"]))
    return {"name": name, "fb": FB[name], "lo": LO[name], "hi": HI[name], "rel": mean(xs), "side": side}


FBP = sorted([fbp(n) for n in FB], key=lambda r: (-r["lo"], -r["fb"]))
P = {r["name"]: r for r in FBP}
BY_GAP = sorted(JR, key=lambda r: -r["gap"])
EX1 = next(r for r in JR if r["date"] == "2026-04-11")  # 서울 원정: 두 풀백의 높이 차이가 가장 컸다
EX2 = next(r for r in JR if r["date"] == "2026-08-30")  # 인천: 더 뒤에 선 풀백이 센터백보다 낮았다
DEEPER = [r for r in JR if r["lor"] < 0]

# 본문에 쓰는 핵심 숫자 확인
assert sum(JDF.values()) == 38 and JDF == Counter({4: 38})                 # 전북은 38경기 모두 명단 수비수 넷
assert sum(ODF.values()) == 38 and ODF == Counter({4: 30, 3: 7, 5: 1})      # 상대 팀
assert len(ODD) == 8 and ODD_REC == Counter({"승": 4, "무": 1, "패": 3}) and sum(ODD_REC.values()) == len(ODD)
assert ODD_TEAMS == Counter({"부천": 3, "울산": 3, "안양": 1, "포항": 1})
assert JA["n"] == 38 and OA["n"] == 30
assert round(JA["cbx"], 1) == 37.0 and round(OA["cbx"], 1) == 39.1
assert round(JA["lor"], 1) == 9.3 and round(JA["hir"], 1) == 16.6 and round(JA["gap"], 1) == 7.3
assert round(OA["lor"], 1) == 6.5 and round(OA["hir"], 1) == 14.9 and round(OA["gap"], 1) == 8.4
assert JA["left_hi"] == 21 and OA["left_hi"] == 12
assert sum(LO.values()) == 38 and sum(HI.values()) == 38 and sum(FB.values()) == 76
assert [r["name"] for r in FBP[:3]] == ["김태현", "김태환", "최우진"]
assert (P["김태현"]["lo"], P["김태환"]["lo"], P["최우진"]["lo"]) == (14, 12, 8)
assert (P["김태현"]["fb"], P["김태환"]["fb"], P["최우진"]["fb"]) == (20, 23, 23)
assert HI.most_common(1)[0] == ("최우진", 15)
assert P["김태현"]["side"] == Counter({"왼쪽": 10, "오른쪽": 10}) and P["김태환"]["side"] == Counter({"오른쪽": 23}) and P["최우진"]["side"] == Counter({"왼쪽": 23})
assert max(r["rel"] for r in FBP if r["fb"] >= 10) == P["최우진"]["rel"]
assert BY_GAP[0] is EX1 and EX1["opp"] == "서울" and EX1["lo"]["name"] == "김태환" and EX1["hi"]["name"] == "최우진"
assert (EX1["cl"]["name"], EX1["cr"]["name"]) == ("김영빈", "조위제")
assert round(EX1["gap"], 1) == 25.8 and round(EX1["lor"], 1) == 7.3 and round(EX1["hir"], 1) == 33.0
assert EX2["opp"] == "인천" and EX2["lo"]["name"] == "김태환" and EX2["hi"]["name"] == "최우진" and EX2["lor"] < 0
assert (EX2["cl"]["name"], EX2["cr"]["name"]) == ("김영빈", "박지수")
assert len(DEEPER) == 1 and DEEPER[0] is EX2


# 그림에 자주 쓰는 사람(세로 경기장: x 0 우리 골문 ~ 100 상대 골문, y 0 왼쪽 ~ 64 오른쪽)
GK = [pl(5, 32, "1")]

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 선발 명단, 전반전 패스 위치, 경기 결과", "K리그 데이터포털"),
    ("3-4-3의 뜻과 유래, W-M, 크루이프의 바르셀로나, 콘테·포체티노, 수비할 때 5-2-3·5-4-1, 장점과 약점", CPL3),
    ("4-3-3의 쓰임, 풀백과 윙어의 짝, 미드필더가 풀백 뒤를 메우는 일", CPL4),
    ("3-5-2에서 센터백 셋이 첫 줄에서 수를 더하는 일, 윙백의 활동 거리", CPL5),
    ("윙백의 뜻과 말, 풀백과의 차이, 에레라의 인테르와 빌라르도의 아르헨티나, 콘테의 4-2-4", CWB),
    ("4-3-3·3-5-2·3-4-3의 강점과 약점, 다섯 줄 수비가 내주는 측면", CFORM),
    ("1925년 오프사이드 규칙 변경, 아스널의 깊은 센터하프 잭 버틀러와 W-M", ARS),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    ex1, ex2 = EX1, EX2

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:조위제:260411",
         "kicker": f"칼럼 {LABEL} · 뒤에 셋이냐 넷이냐", "title": TITLE,
         "dek": "수비 줄에 센터백 셋을 세우면 스리백, 센터백 둘과 풀백 둘을 세우면 포백이다. 그런데 공을 잡으면 넷이 셋이 되기도 하고, 공을 잃으면 셋이 다섯이 되기도 한다. 그 모양을 그림으로 푼다",
         "caption": f"2026년 4월 11일 서울 원정 경기의 조위제. 이 경기 전반전 전북은 수비수 넷으로 시작했지만, 공을 가졌을 때의 평균 자리로 보면 왼쪽 풀백이 높이 올라가 뒤에 셋이 남은 모양이었다(7면)"},
        art([
            "경기 전 화면에 두 팀의 선발 명단이 뜬다. 해설자가 말한다. \"오늘 상대는 스리백으로 나왔습니다. 우리는 포백이고요.\" 그런데 경기가 시작되자 우리 왼쪽 풀백은 상대 진영 깊이 올라가 있고, 뒤에는 수비수 셋만 남아 있다.",
            "스리백과 포백은 수비 맨 뒷줄에 몇 명을 세우느냐를 가리키는 말이다. 영어로는 백 스리(back three), 백 포(back four)라고 쓴다. 스리백은 센터백 셋을, 포백은 센터백 둘과 그 양옆의 풀백 둘을 세운다.",
            "스리백 팀의 양 측면에는 '윙백'이 선다. 풀백과 윙어를 합친 이름이다. 공격할 때는 윙어처럼 올라가고, 수비할 때는 내려와 센터백 셋과 함께 다섯 줄을 만든다.",
            "이 칼럼은 두 방식이 무엇이 다른지, 3-4-3과 4-3-3이 어떻게 생겼는지, 왜 공격 때와 수비 때 모양이 바뀌는지를 차례로 본다. 뒤쪽에서는 2026 시즌 전북과 상대 팀의 선발 명단, 풀백이 실제로 선 높이를 직접 셌다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("포백이 공을 잡으면",
           "아래가 우리 골문이다. 수비 넷(4-3-3의 뒷줄)으로 시작한 팀이 공을 잡는 순간, 왼쪽 풀백(금색)은 높이 올라가고 오른쪽 풀백은 센터백 둘 옆에 남는다. 뒤가 셋이 된다. 사진은 2026 시즌 전북에서 자주 선 네 수비수다. 실제 경기 장면은 아니고, 7면에서 본 4월 11일 서울 원정의 평균 자리를 쉽게 그렸다",
           players=GK + [pl(20, 16, "5", n="김영빈", image=img("김영빈")), pl(20, 40, "4", n="조위제", image=img("조위제")),
                         pl(26, 56, "2", "sub", n="김태환", image=img("김태환"), fx=22, fy=57),
                         pl(56, 7, "3", "hot", n="최우진", image=img("최우진"), fx=22, fy=7),
                         pl(38, 30, "6"), pl(66, 20, "8"), pl(64, 44, "8"), pl(76, 56, "7"), pl(84, 30, "9")],
           arrows=[(22, 7, 56, 7, "hot", None, False)], sync=True, span=7),
        table("30초 요약", [
            ("포백", "센터백 둘과 풀백 둘. 4-3-3, 4-2-3-1, 4-4-2의 앞 숫자 4"),
            ("스리백", "센터백 셋. 3-4-3, 3-5-2의 앞 숫자 3. 양 측면은 윙백이 맡는다"),
            ("윙백", "풀백과 윙어를 합친 말. 수비할 때 내려와 다섯 줄(파이브백)을 만든다"),
            ("모양이 바뀐다", "3-4-3은 수비할 때 5-2-3이나 5-4-1이 된다. 4-3-3도 공을 잡으면 3-4-3처럼 바뀔 수 있다"),
            ("2026 전북", f"38경기 모두 선발 명단에 수비수 넷. 상대 팀은 {ODF[3]}경기에 셋, {ODF[5]}경기에 다섯"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("셋과 넷은 어디서 왔나", [
        art([
            "대형을 적는 숫자는 보통 골키퍼를 빼고 뒤에서부터 센다. 4-3-3이면 수비 넷, 미드필더 셋, 공격 셋이다. 그래서 맨 앞 숫자가 3이면 스리백, 4면 포백이다.",
            "프리미어리그 공식 홈페이지에 실린 코치스 보이스의 해설은 3-4-3을 '센터백 셋을 세우고, 그 앞 가운데에 미드필더 둘(더블 피벗)을 두는 대형'이라고 설명한다. 측면의 폭은 윙백 둘이 맡고, 앞의 셋은 여러 모양으로 설 수 있다. 4-3-3은 1편에서 본 대로 수비 넷 앞에 미드필더 셋, 그 앞에 공격수 셋을 둔다.",
            "스리백은 생각보다 오래됐다. 같은 해설은 20세기 전반에 처음 쓰인 W-M 대형을 '스리백을 꾸준히 쓴 첫 예'로 든다. 그 뒤 대형은 포백으로, 다시 다섯 명의 뒷줄로 바뀌어 왔다고 쓴다. 3-4-3은 센터백 셋을 두는 3-5-2가 흔했던 이탈리아에서 처음 쓰였다고 여겨지고, 그 대형을 더 공격적으로 바꾼 것이라고 적었다.",
            "윙백은 그보다 늦게 나왔다. 코치스 보이스의 윙백 해설은 센터백 셋은 1920년대 중반 W-M에서 처음 쓰였지만 윙백은 한참 뒤에 나타났다고 쓴다. 1960년대 엘레니오 에레라 감독의 인테르가 다섯 명의 뒷줄을 여는 길을 텄다고 여겨진다고 적었다.",
        ], span=7, title="숫자는 뒤에서부터 센다"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "말의 유래", "title": "센터백 하나에서 셋, 다시 다섯으로", "items": [
            {"date": "1925", "title": "오프사이드 규칙이 바뀐 해", "text": "아스널 공식 홈페이지는 그해 시즌이 쉬는 동안 오프사이드 규칙이 바뀌어, 공격수와 골문 사이에 있어야 하는 수비수가 셋에서 둘로 줄었다고 쓴다. 9월 뉴캐슬 원정에서 0-7로 진 아스널은 전술을 크게 바꾸기로 했다.", "source_name": ARS, "source_url": U[ARS]},
            {"date": "1925~", "title": "깊이 내려선 센터하프", "text": "같은 글에 따르면 아스널은 센터하프를 깊이 내려 세웠다. 처음에는 잭 버틀러가 이 '깊이 내려선 센터하프'를 맡았고, 이 자리는 곧 센터백이라고 불리게 됐다. 그의 역할이 아스널의 W-M 대형에서 결정적이었다고 쓴다.", "source_name": ARS, "source_url": U[ARS]},
            {"date": "1960년대", "title": "에레라의 인테르, 다섯 명의 뒷줄", "text": "코치스 보이스는 에레라의 인테르가 측면 선수에게 넓은 땅을 맡긴 아주 깊은 역습형 5-3-2로 다섯 명의 뒷줄을 여는 길을 텄다고 여겨진다고 쓴다.", "source_name": CWB, "source_url": U[CWB]},
            {"date": "1980년대~1990년대", "title": "공격하는 윙백", "text": "같은 글은 1980년대 아르헨티나 대표팀의 카를로스 빌라르도 감독이 더 공격적인 윙백을 썼고, 1990년대에는 3-5-2가 유럽 곳곳에서 흔해졌다고 쓴다.", "source_name": CWB, "source_url": U[CWB]},
        ]},
        vp("포백: 4-3-3",
           "금색이 수비 넷이다. 가운데 센터백 둘(4·5번), 양 끝에 풀백 둘(2·3번). 그 앞에 미드필더 셋과 공격수 셋이 선다",
           players=GK + [pl(26, 6, "3", "hot"), pl(20, 22, "5", "hot"), pl(20, 42, "4", "hot"), pl(26, 58, "2", "hot"),
                         pl(38, 32, "6"), pl(54, 20, "8"), pl(54, 44, "8"), pl(78, 8, "11"), pl(86, 32, "9"), pl(78, 56, "7")],
           anim=False, span=6),
        vp("스리백: 3-4-3",
           "금색이 센터백 셋이다. 파란색이 양쪽 윙백, 가운데에 미드필더 둘이 선다. 앞의 셋은 여러 모양이 있다. 이 그림은 가운데 공격수 하나와 그 양옆의 둘이다",
           players=GK + [pl(20, 13, "", "hot"), pl(18, 32, "", "hot"), pl(20, 51, "", "hot"), pl(46, 5, "", "sub"), pl(46, 59, "", "sub"),
                         pl(40, 24, ""), pl(40, 40, ""), pl(74, 14, ""), pl(86, 32, ""), pl(74, 50, "")],
           notes=[(56, 5, "윙백", "sub"), (56, 59, "윙백", "sub")], anim=False, span=6),
        box("헷갈리는 말", "윙백과 풀백, 스리백과 파이브백", [
            "코치스 보이스는 윙백을 '스리백을 쓰는 대형(3-5-2, 3-4-3, 3-4-1-2)의 측면 선수'라고 정의한다. '윙백'이라는 말은 풀백(full-back)과 윙어(winger)를 합친 것이다. 그 자리가 둘을 섞은 일이기 때문이다.",
            "같은 글은 둘의 차이를 이렇게 적는다. 풀백은 수비 넷의 측면 수비수, 윙백은 수비 다섯의 측면 수비수다. 윙백은 옆에 센터백이 하나 더 있어 수비할 때도 더 넓게 서는 편이다.",
            "그래서 같은 스리백 팀이 경기 중에 파이브백이 되기도 한다. 코치스 보이스의 포메이션 해설도 윙백이 내려오면 뒷줄이 셋에서 다섯으로 빠르게 바뀔 수 있다고 쓴다. 중계에서 '파이브백으로 내려앉았다'고 하면 윙백까지 수비 줄에 들어왔다는 뜻이다.",
        ], span=12),
    ], teaser="숫자는 뒤에서부터 센다"))

    # ---------- 3면 스리백 ----------
    PG.append(page("스리백, 왜 세우나", [
        art([
            "프리미어리그 공식 홈페이지의 3-5-2 해설은 스리백이 빌드업, 곧 뒤에서부터 공을 풀어 나올 때(3편) 첫 줄에서 수를 더해 준다고 쓴다. 상대가 첫 줄을 압박하려고 세 명을 보내기가 어렵기 때문이다. 상대가 셋을 보내면 골키퍼가 끼어 4대3을 만들 수 있다.",
            "3-4-3 해설은 이 대형이 공격과 수비의 균형이 좋다고 쓴다. 필드 플레이어 다섯이 공격에 나서고, 나머지 다섯이 그 뒤를 받치며 수비에 더 힘을 쏟는다. 윙백이 공격에 가세하면 앞줄이 다섯으로 넓어져 상대 수비 줄을 옆으로 벌리고, 가운데에 공간이 생긴다.",
            "약점도 같은 글에 있다. 뒷줄 셋은 포백보다 옆으로 덮는 땅이 좁아, 상대 역습이 측면을 노릴 수 있다. 3-4-3은 가운데 미드필더가 둘이라 공을 잃은 뒤 그 둘이 수에서 밀릴 수 있다. 윙백은 양쪽 끝을 쉬지 않고 오가야 해 몸이 무척 힘들다. 3-5-2 해설은 윙백이 경기당 평균 가장 긴 거리를 뛰는 편이라고 쓴다.",
        ], span=12, title="첫 줄이 두껍고, 측면이 무겁다"),
        vp("① 첫 줄에서 한 명이 더 많다",
           "상대 공격수 둘(회색)이 압박해 와도 우리 센터백은 셋(금색)이다. 한 명은 늘 비어 있어 공을 받을 수 있다",
           players=GK + [pl(18, 12, "", "hot"), pl(14, 32, "", "hot"), pl(18, 52, "", "hot"), opp(28, 22), opp(28, 42)],
           arrows=[(14, 32, 18, 50, "hot", None)], span=4),
        vp("② 공격 다섯, 수비 다섯",
           "공을 잡으면 윙백 둘(파란색)이 앞으로 올라가 앞줄이 다섯이 된다. 뒤에는 센터백 셋과 미드필더 둘, 다섯이 남는다",
           players=GK + [pl(20, 13, "", "hot"), pl(18, 32, "", "hot"), pl(20, 51, "", "hot"), pl(38, 24, ""), pl(38, 40, ""),
                         pl(76, 5, "", "sub", fx=44, fy=5), pl(76, 59, "", "sub", fx=44, fy=59), pl(78, 18, ""), pl(84, 32, ""), pl(78, 46, "")],
           arrows=[(44, 5, 76, 5, "sub", None, False), (44, 59, 76, 59, "sub", None, False)], sync=True, span=4),
        vp("③ 윙백 뒤의 측면",
           "윙백이 올라가 있을 때 공을 잃으면, 상대(회색)가 윙백 뒤 측면으로 공을 보내고, 같은 순간 다른 상대가 그 공을 향해 달린다. 바깥쪽 센터백(금색)이 함께 따라 나가야 한다",
           players=GK + [pl(24, 8, "", "hot", fx=20, fy=13), pl(18, 32, "", "hot"), pl(20, 51, "", "hot"), pl(70, 5, "", "sub"),
                         opp(32, 6, fx=48, fy=8), opp(52, 26)],
           arrows=[(52, 26, 33, 7, "", None), (48, 8, 32, 6, "", None, False)], sync=True, span=4),
    ], teaser="첫 줄이 두껍고, 측면이 무겁다"))

    # ---------- 4면 포백 ----------
    PG.append(page("포백, 왜 세우나", [
        art([
            "포백은 수비 넷이 경기장 폭을 나눠 지킨다. 코치스 보이스의 윙백 해설은 풀백을 '수비 넷의 측면 수비수'라고 부르고, 풀백 둘은 윙백처럼 한꺼번에 그만큼 높이 공격하지는 않는다고 쓴다.",
            "프리미어리그 공식 홈페이지의 4-3-3 해설은 이 대형이 공격적인 축구에 잘 맞으면서도 수비로 바꾸기 쉽다고 쓴다. 공간을 효율적으로 덮고, 서로 수비를 도와주고, 경기장 곳곳에서 압박할 수 있다는 것이다. 가운데 미드필더가 셋이라 상대 미드필더가 둘이면 한 명이 더 많다(코치스 보이스 포메이션 해설).",
            "약점은 측면이다. 코치스 보이스 포메이션 해설은 4-3-3에서 풀백이 올라가지 않으면 공격의 폭이 모자라고, 수비할 때는 상대가 빠르게 반대쪽으로 공을 넘기면 풀백이 수에서 밀린다고 쓴다. 그러면 가까운 미드필더가 재빨리 옆으로 건너가야 한다. 4-3-3 해설도 미드필더가 풀백 뒤를 메워 줘야 센터백이 박스 밖으로 끌려 나가지 않는다고 쓴다.",
        ], span=12, title="넷이 폭을 나누고, 미드필더가 측면을 돕는다"),
        vp("① 넷이 폭을 나눈다",
           "수비 넷(금색)이 경기장 폭을 고르게 나눠 선다. 바깥쪽 풀백이 측면, 센터백 둘이 가운데를 맡는다",
           players=GK + [pl(22, 6, "3", "hot"), pl(18, 22, "5", "hot"), pl(18, 42, "4", "hot"), pl(22, 58, "2", "hot"), pl(36, 32, "6")],
           anim=False, span=4),
        vp("② 풀백이 올라가야 폭이 생긴다",
           "윙어(11번)가 안으로 좁혀 들어오는 사이, 같은 순간 왼쪽 풀백(금색)이 바깥으로 올라가 측면을 채운다",
           players=GK + [pl(64, 6, "3", "hot", fx=24, fy=6), pl(18, 22, "5"), pl(18, 42, "4"), pl(24, 58, "2"), pl(38, 32, "6"),
                         pl(72, 18, "11", "sub", fx=74, fy=7), pl(84, 32, "9")],
           arrows=[(24, 6, 64, 6, "hot", None, False), (74, 7, 72, 18, "sub", None, False)], sync=True, span=4),
        vp("③ 반대쪽으로 넘어온 공",
           "상대(회색)가 공을 반대쪽으로 길게 넘긴다. 공이 넘어가자 가까운 미드필더(금색 8번)가 옆으로 건너가 풀백을 돕는다",
           players=GK + [pl(18, 22, "5"), pl(18, 42, "4"), pl(26, 56, "2"), pl(40, 50, "8", "hot", fx=46, fy=36, step=1),
                         opp(54, 8), opp(36, 58), opp(46, 60)],
           arrows=[(54, 8, 45, 59, "", 0)], span=4),
    ], teaser="넷이 폭을 나누고, 미드필더가 측면을 돕는다"))

    # ---------- 5면 모양이 바뀐다 ----------
    PG.append(page("공격 때와 수비 때, 모양이 바뀐다", [
        art([
            "대형 숫자는 출발점일 뿐이다. 3-4-3 해설은 이 대형이 수비할 때 5-2-3이나 5-4-1이 된다고 쓴다. 윙백 둘이 내려와 다섯 명의 뒷줄을 만들고, 상대가 측면으로 공을 보내면 크로스를 막는다. 높이 압박할 때는 윙백이 앞으로 뛰어나가 상대 풀백까지 압박하기도 한다.",
            "거꾸로 포백 팀이 공을 잡으면 스리백처럼 바뀌기도 한다. 같은 해설에 따르면 포체티노 감독의 토트넘과 사우샘프턴은 4-3-3으로 시작해 공격적인 3-4-3으로 바꿔 쓰곤 했다. 혼자 선 볼란치(8편)가 센터백 둘 사이로 내려와 셋을 만들고, 풀백 둘은 윙백처럼 올라갔다. 요한 크루이프의 바르셀로나도 4-3-3으로 섰지만, 센터백 한 명이 미드필드로 올라서며 3-4-3으로 바뀌는 일이 많았다고 쓴다.",
            "스리백 팀도 공격 때 숫자가 바뀐다. 코치스 보이스는 콘테 감독의 3-5-2가 혼자 선 볼란치를 센터백 셋 사이 뒷줄로 내리며 공격 때 4-2-4 모양이 되곤 했다고 쓴다.",
            "한쪽 풀백만 올라가는 방법도 있다. 한 명이 남아 센터백 둘 옆에 서면 뒤가 셋이 된다. 6편에서 본 인버티드 풀백처럼 풀백 한 명이 안으로 들어와 미드필더 옆에 서는 방법도 있다. 중계에서 '포백인데 공격할 땐 스리백'이라고 하면 이런 모양을 가리킨다.",
        ], span=12, title="숫자는 출발점이다"),
        vp("① 3-4-3이 수비할 때",
           "공을 잃으면 윙백 둘(파란색)이 센터백 셋 양옆으로 내려와 다섯 명의 뒷줄이 된다. 5-2-3이다",
           players=GK + [pl(18, 16, "", "hot"), pl(16, 32, "", "hot"), pl(18, 48, "", "hot"),
                         pl(22, 5, "", "sub", fx=58, fy=5), pl(22, 59, "", "sub", fx=58, fy=59), pl(34, 24, ""), pl(34, 40, ""),
                         pl(60, 18, ""), pl(66, 32, ""), pl(60, 46, "")],
           arrows=[(58, 5, 22, 5, "sub", None, False), (58, 59, 22, 59, "sub", None, False)], sync=True, span=4),
        vp("② 볼란치가 내려와 셋",
           "4-3-3으로 시작한 팀. 볼란치(금색 6번)가 센터백 둘 사이로 내려오고, 같은 순간 센터백은 옆으로 벌어지고 풀백 둘은 윙백처럼 올라간다",
           players=GK + [pl(18, 32, "6", "hot", fx=36, fy=32), pl(20, 14, "5", fx=18, fy=22), pl(20, 50, "4", fx=18, fy=42),
                         pl(52, 5, "3", "sub", fx=24, fy=6), pl(52, 59, "2", "sub", fx=24, fy=58), pl(54, 22, "8"), pl(54, 42, "8"), pl(84, 32, "9")],
           arrows=[(36, 32, 19, 32, "hot", None, False), (24, 6, 52, 5, "sub", None, False), (24, 58, 52, 59, "sub", None, False)], sync=True, span=4),
        vp("③ 한쪽 풀백만 올라가 셋",
           "왼쪽 풀백(금색 3번)만 올라가고, 오른쪽 풀백(2번)은 센터백 둘 옆에 남는다. 2026 전북에서 자주 보인 모양이다(7면)",
           players=GK + [pl(20, 16, "5"), pl(20, 36, "4"), pl(24, 54, "2", "sub", fx=26, fy=58), pl(60, 5, "3", "hot", fx=26, fy=6),
                         pl(38, 30, "6"), pl(56, 44, "8")],
           arrows=[(26, 6, 60, 5, "hot", None, False)], sync=True, span=4),
    ], teaser="숫자는 출발점이다"))

    # ---------- 6면 세계의 대표 ----------
    PG.append(page("세계의 대표", [
        lst("세계의 대표", "스리백과 윙백을 상징하는 이름", [
            it("깊이 내려선 센터하프 · 아스널 1925", "잭 버틀러와 허버트 채프먼", "1925년 오프사이드 규칙이 바뀐 뒤 채프먼 감독의 아스널은 센터하프를 깊이 내려 세웠고, 처음에는 버틀러가 그 자리를 맡았다. 이 자리는 곧 센터백이라고 불리게 됐고, 아스널 공식 홈페이지는 그의 역할이 W-M 대형에서 결정적이었다고 쓴다.", ARS),
            it("다섯 명의 뒷줄 · 인테르 1960년대", "엘레니오 에레라", "아주 깊은 역습형 5-3-2로 다섯 명의 뒷줄을 여는 길을 텄다고 여겨진다.", CWB),
            it("공격하는 윙백 · 아르헨티나 1980년대", "카를로스 빌라르도", "더 공격적인 윙백을 쓴 감독으로 코치스 보이스가 꼽는다.", CWB),
            it("포백을 셋으로 · 바르셀로나", "요한 크루이프", "4-3-3으로 섰지만 센터백 한 명이 미드필드로 올라서며 3-4-3으로 바뀌는 일이 많았다.", CPL3),
            it("스리백 · 첼시", "안토니오 콘테", "3-4-3으로 프리미어리그와 FA컵을 차지했다. 윙백 마르코스 알론소와 빅터 모지스가 측면의 폭과 높이를 맡아, 공을 가졌을 때 앞줄을 다섯으로 만들었다.", CPL3),
        ], span=6, rule=False, caption="대표는 편집부가 골랐다. 스리백과 윙백이라는 말과 역할의 출발점이 된 사람, 그 모양을 상징하는 감독을 골랐다. 자유 라이선스 얼굴 사진을 이번에 확인하지 못해 이름만 적었다"),
        vp("콘테의 첼시 3-4-3",
           "프리미어리그 공식 홈페이지 해설에 나온 이름만 적었다. 가운데 공격수 디에고 코스타를 양옆 인사이드 포워드 둘이 받치고, 가운데 미드필더 캉테와 마티치, 윙백 알론소(왼쪽)와 모지스(오른쪽)가 선다. 센터백 셋(금색)은 이름을 적지 않았다. 실제 경기 장면은 아니다",
           players=GK + [pl(20, 13, "", "hot"), pl(18, 32, "", "hot"), pl(20, 51, "", "hot"),
                         pl(50, 5, "", "sub", n="알론소"), pl(50, 59, "", "sub", n="모지스"), pl(40, 24, "", n="캉테"), pl(40, 40, "", n="마티치"),
                         pl(72, 16, ""), pl(84, 32, "", n="코스타"), pl(72, 48, "")],
           anim=False, span=6),
        box("셋이냐 넷이냐", "정답은 없다", [
            "코치스 보이스의 윙백 해설은 윙백을 쓰면 뒷줄에 한 명이 더 있어 틈이 덜 생기고, 대신 다섯 명으로 수비하는 만큼 미드필드나 공격 쪽 사람이 줄어든다고 쓴다. 포메이션 해설은 3-4-3과 3-5-2가 다섯 줄로 바뀌면 미드필드 측면을 내주게 된다고 쓴다.",
            "포백은 반대다. 풀백이 올라가지 않으면 공격의 폭이 모자라고, 올라가면 그 뒤가 빈다. 결국 감독이 가진 선수와 상대에 따라 고른다. 같은 팀이 경기 중에 둘 사이를 오가기도 한다(5면).",
        ], span=12),
    ], teaser="첫 센터백에서 콘테까지"))

    # ---------- 7면 2026 전북 ----------
    rec = f"{ODD_REC['승']}승 {ODD_REC['무']}무 {ODD_REC['패']}패"
    teams = ", ".join(f"{t} {n}경기" for t, n in ODD_TEAMS.most_common())
    PG.append(page("2026 전북은 넷, 공을 잡으면", [
        art([
            f"먼저 선발 명단을 봤다. 2026 시즌 리그 38경기에서 전북은 한 번도 빠짐없이 선발 명단에 수비수(DF)로 적힌 선수가 넷이었다. 상대 팀은 {ODF[4]}경기가 넷, {ODF[3]}경기가 셋, {ODF[5]}경기가 다섯이었다. 넷이 아닌 {len(ODD)}경기는 {teams}이고, 전북은 이 경기에서 {rec}를 거뒀다.",
            "다만 명단의 숫자가 곧 경기장의 모양은 아니다. 명단에는 미드필더로 적혔지만 실제로는 윙백이나 풀백 자리에 서는 선수가 있을 수 있기 때문이다. 그래서 수비수가 넷인 경기만 골라, 그 넷이 공을 가졌을 때 실제로 어디에 섰는지를 쟀다.",
            f"방법은 8편과 같다. 선발 선수마다 전반전 패스를 시작한 자리의 평균을 냈다. 수비수 넷을 좌우로 늘어놓아 가운데 둘을 센터백, 양 끝을 풀백으로 봤다. 전북 센터백 둘은 평균 {f1(JA['cbx'])}m 높이에 섰다(자기 골라인에서). 두 풀백 가운데 더 뒤에 선 쪽은 센터백보다 평균 {f1(JA['lor'])}m, 더 앞에 선 쪽은 {f1(JA['hir'])}m 높았다.",
            f"상대 팀(수비수 넷인 {OA['n']}경기)은 센터백 {f1(OA['cbx'])}m, 더 뒤에 선 풀백 +{f1(OA['lor'])}m, 더 앞에 선 풀백 +{f1(OA['hir'])}m다. 두 풀백의 평균 자리는 전북 쪽이 모두 센터백에서 더 멀었다. 두 풀백의 높이 차이는 전북 {f1(JA['gap'])}m, 상대 {f1(OA['gap'])}m였다. 전북은 {JA['n']}경기 가운데 {JA['left_hi']}경기에서 왼쪽 풀백이 더 높이 섰다.",
            f"두 풀백의 높이 차이가 가장 컸던 경기는 4월 11일 서울 원정이다. 오른쪽 풀백 김태환은 센터백보다 {f1(ex1['lor'])}m 높은 데 머물렀고, 왼쪽 풀백 최우진은 {f1(ex1['hir'])}m 높이 올라갔다. 공을 가졌을 때 김영빈, 조위제, 김태환이 뒤에 셋으로 남은 모양이다. 8월 30일 인천전에서는 김태환이 센터백 평균보다 {f1(-ex2['lor'])}m 더 뒤에 섰다. 더 뒤에 선 풀백이 센터백보다 낮았던 경기는 이 한 경기다.",
            "다만 이 숫자는 공을 가졌을 때의 자리, 그것도 전반전 평균이다. 수비할 때 몇 명이 뒷줄에 섰는지는 이 자료로는 알 수 없다. 평균 자리라서 그 경기 내내 셋이었다는 뜻도 아니다.",
        ], span=6, title="명단은 넷, 공을 잡으면 한쪽이 오른다"),
        vp("평균으로 본 두 팀의 풀백 높이",
           f"왼쪽 절반은 전북(금색), 오른쪽 절반은 상대 팀(흰색). 'CB'는 두 센터백의 평균 높이, 그 위 둘은 더 뒤에 선 풀백과 더 앞에 선 풀백의 평균 높이다. 좌우 위치는 그림에서 나눠 놓았을 뿐 실제 좌우가 아니다. {RULE}. {NOTE}",
           players=[pl(gx(JA["cbx"]), 16, "CB"), pl(gx(JA["cbx"] + JA["lor"]), 7, "", "hot"), pl(gx(JA["cbx"] + JA["hir"]), 25, "", "hot"),
                    pl(gx(OA["cbx"]), 48, "CB"), pl(gx(OA["cbx"] + OA["lor"]), 39, ""), pl(gx(OA["cbx"] + OA["hir"]), 57, "")],
           notes=[(gx(JA["cbx"]) - 5, 16, f"{f1(JA['cbx'])}m", "hot"), (gx(JA["cbx"] + JA["lor"]) + 5, 7, f"+{f1(JA['lor'])}m", "hot"),
                  (gx(JA["cbx"] + JA["hir"]) + 5, 25, f"+{f1(JA['hir'])}m", "hot"),
                  (gx(OA["cbx"]) - 5, 48, f"{f1(OA['cbx'])}m", ""), (gx(OA["cbx"] + OA["lor"]) + 5, 39, f"+{f1(OA['lor'])}m", ""),
                  (gx(OA["cbx"] + OA["hir"]) + 5, 57, f"+{f1(OA['hir'])}m", ""),
                  (78, 16, "전북", "hot", True), (78, 48, "상대", "", True)],
           anim=False, span=6, rule=False),
        vp("4월 11일 서울 원정, 공을 가졌을 때",
           f"이 경기 전반전 전북 수비수 넷의 실제 평균 자리(패스 시작점 평균). 아래가 우리 골문이다. 최우진(금색)만 높이 올라가고 김태환은 센터백 둘 옆에 남았다. 동그라미 옆 숫자는 등번호, 사진 위 숫자는 자기 골라인에서 잰 높이. 편집부 계산",
           players=[pl(gx(q["x"]), gy(q["y"]), str(E.PLAYERS[q["name"]][1]), "hot" if q is ex1["hi"] else None, n=q["name"], image=img(q["name"]))
                    for q in (ex1["lb"], ex1["cl"], ex1["cr"], ex1["rb"])],
           notes=[(gx(q["x"]) + 9, gy(q["y"]), f"{f1(q['x'])}m", "hot" if q is ex1["hi"] else "") for q in (ex1["lb"], ex1["cl"], ex1["cr"], ex1["rb"])],
           anim=False, span=6),
        {"type": "bars", "span": 6, "rule_top": True, "title": "선발 명단에 수비수(DF)로 적힌 선수 수", "items": [
            {"label": "전북 · 넷", "value": JDF[4], "text": f"{JDF[4]}경기", "state": "hot"},
            {"label": "상대 · 넷", "value": ODF[4], "text": f"{ODF[4]}경기"},
            {"label": "상대 · 셋", "value": ODF[3], "text": f"{ODF[3]}경기"},
            {"label": "상대 · 다섯", "value": ODF[5], "text": f"{ODF[5]}경기"},
        ], "caption": f"골키퍼를 뺀 선발 선수 가운데 경기 기록의 명단에 수비수로 적힌 선수 수. 명단 표기라서 실제 대형과 다를 수 있다. {NOTE}"},
        table("전북 풀백과 상대 팀 풀백 (명단 수비수 넷인 경기)", [
            ("센 경기", f"전북 {JA['n']}경기 · 상대 {OA['n']}경기"),
            ("센터백 둘의 평균 높이", f"전북 {f1(JA['cbx'])}m · 상대 {f1(OA['cbx'])}m (자기 골라인에서)"),
            ("더 뒤에 선 풀백", f"전북 +{f1(JA['lor'])}m · 상대 +{f1(OA['lor'])}m (센터백보다)"),
            ("더 앞에 선 풀백", f"전북 +{f1(JA['hir'])}m · 상대 +{f1(OA['hir'])}m (센터백보다)"),
            ("두 풀백의 높이 차이", f"전북 {f1(JA['gap'])}m · 상대 {f1(OA['gap'])}m (평균)"),
            ("왼쪽 풀백이 더 높이 선 경기", f"전북 {JA['left_hi']}경기 · 상대 {OA['left_hi']}경기"),
            ("명단 수비수가 넷이 아닌 상대와의 경기", f"{len(ODD)}경기 {rec}"),
        ], span=6, caption=f"{RULE}. 높이는 105m 경기장 기준. {NOTE}"),
    ], teaser="명단은 넷, 공을 잡으면 한쪽이 오른다"))

    # ---------- 8면 선수 ----------
    tz, th, cw = P["김태현"], P["김태환"], P["최우진"]
    PG.append(page("뒤에 남은 풀백, 올라간 풀백", [
        art([
            f"공을 가졌을 때 두 풀백 가운데 더 뒤에 선 쪽, 곧 센터백 둘 옆에 남아 뒤를 셋으로 만들 수 있는 쪽을 경기마다 가렸다. 가장 많이 그쪽에 선 선수는 김태현이다. 풀백으로 선발 출전한 {tz['fb']}경기 가운데 {tz['lo']}경기에서 더 뒤에 섰다. 왼쪽과 오른쪽을 {tz['side']['왼쪽']}경기씩 맡았다.",
            f"오른쪽 풀백 김태환은 {th['fb']}경기 가운데 {th['lo']}경기에서 더 뒤에 섰다. 7면의 서울 원정과 인천전에서 뒤에 남은 선수도 김태환이다. 거꾸로 더 앞에 선 쪽을 가장 많이 맡은 선수는 왼쪽 풀백 최우진이다. {cw['fb']}경기 가운데 {cw['hi']}경기에서 더 높이 올라갔고, 센터백보다 평균 {f1(cw['rel'])}m 높이 섰다. 10경기 이상 풀백으로 선발 출전한 선수 가운데 가장 높다.",
            "그래서 이 일을 가장 많이 한 선수로 김태현을 꼽았다. 다만 '더 뒤에 선 쪽'은 두 사람을 견준 것이다. 두 풀백이 모두 높이 오른 경기도 있어, 더 뒤에 섰다고 늘 센터백 옆에 남았다는 뜻은 아니다.",
        ], span=12, title=f"김태현, 더 뒤에 선 풀백 {tz['lo']}경기"),
        cut("김태현", f"{tz['lo']}", ["더 뒤에 선 풀백 팀 1위", f"풀백 선발 {tz['fb']}경기 · 좌우 {tz['side']['왼쪽']}경기씩"], span=4),
        cut("김태환", f"{th['lo']}", ["더 뒤에 선 풀백 팀 2위", f"오른쪽 풀백 선발 {th['fb']}경기 · 등번호 23번"], span=4),
        cut("최우진", f"{cw['hi']}", ["더 앞에 선 풀백 팀 1위", f"왼쪽 풀백 선발 {cw['fb']}경기 · 등번호 66번"], span=4),
        table("2026 전북 풀백으로 선발 출전한 선수", [
            (r["name"], f"풀백 {r['fb']}경기 · 더 뒤에 선 쪽 {r['lo']}경기 · 더 앞에 선 쪽 {r['hi']}경기 · 센터백보다 평균 {sg(r['rel'])} · " + "·".join(f"{k} {v}" for k, v in r["side"].most_common()))
            for r in FBP
        ], span=6, caption=f"{RULE}. 연제운은 이 기준에서 한 경기 오른쪽 끝에 섰다. {NOTE}"),
        vp("8월 30일 인천전, 공을 가졌을 때",
           f"이 경기 전반전 전북 수비수 넷의 실제 평균 자리. 김태환이 센터백 평균보다 {f1(-ex2['lor'])}m 뒤에 서고, 최우진(금색)이 센터백보다 {f1(ex2['hir'])}m 높이 올라갔다. 동그라미 옆 숫자는 등번호, 사진 위 숫자는 자기 골라인에서 잰 높이. 아래가 우리 골문. 편집부 계산",
           players=[pl(gx(q["x"]), gy(q["y"]), str(E.PLAYERS[q["name"]][1]), "hot" if q is ex2["hi"] else None, n=q["name"], image=img(q["name"]))
                    for q in (ex2["lb"], ex2["cl"], ex2["cr"], ex2["rb"])],
           notes=[(gx(q["x"]) + 9, gy(q["y"]), f"{f1(q['x'])}m", "hot" if q is ex2["hi"] else "") for q in (ex2["lb"], ex2["cl"], ex2["cr"], ex2["rb"])],
           anim=False, span=6),
    ], teaser=f"김태현, 더 뒤에 선 풀백 {tz['lo']}경기"))

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "스리백과 포백이 들어간 말", [
            it("명단", "\"오늘은 스리백으로 나왔습니다\"", "센터백 셋을 세우고 측면은 윙백에게 맡겼다는 뜻이다(2면)."),
            it("수비", "\"파이브백으로 내려앉았네요\"", "윙백 둘이 내려와 센터백 셋과 함께 다섯 줄로 수비한다는 뜻이다(5면)."),
            it("공격", "\"포백인데 공격할 땐 스리백이에요\"", "한쪽 풀백만 올라가거나 볼란치가 센터백 사이로 내려와 뒤가 셋이 됐다는 뜻이다(5면, 7면)."),
            it("공격", "\"윙백이 높이 올라섰습니다\"", "윙백이 앞줄까지 올라가 공격이 다섯 명이 됐다는 뜻이다(3면)."),
            it("역습", "\"윙백 뒷공간을 노립니다\"", "윙백이 올라간 사이 비어 있는 측면 뒤로 상대가 공을 보낸다는 뜻이다(3면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 뒷줄을 볼 때", [
            "첫째, 우리 골키퍼가 공을 잡았을 때 가장 뒤에 선 사람을 센다. 셋이면 보통 스리백, 넷이면 포백이다.",
            "둘째, 공을 앞으로 보낸 뒤 양쪽 풀백을 본다. 둘 다 올라가는지, 한쪽만 올라가고 다른 쪽은 센터백 옆에 남는지 보면 공격 때의 모양이 보인다.",
            "셋째, 공을 잃은 순간 다시 센다. 상대가 스리백이면 윙백이 내려와 다섯 줄이 되는지 보면 된다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 스리백이나 윙백을 대표하는 선수와 시즌을 고르려 했다. 그러나 전북이 어느 시즌에 스리백을 주로 썼고 누가 윙백을 맡았는지 짚은 구단·연맹 자료나 기사를 이번에 확인하지 못했다.",
            "확인되지 않은 것을 적을 수는 없어 이번에는 비워 둔다. 기억에 남는 전북의 스리백이나 윙백이 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="스리백과 포백이 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("포백", "센터백 둘과 풀백 둘. 4-3-3, 4-2-3-1, 4-4-2"),
            ("스리백", "센터백 셋. 3-4-3, 3-5-2. 측면은 윙백"),
            ("윙백", "풀백과 윙어를 합친 말. 수비 다섯의 측면 수비수"),
            ("유래", "1925년 오프사이드 규칙이 바뀐 뒤 아스널이 센터하프를 깊이 내려 세웠고, 그 자리가 센터백이라고 불리게 됐다(아스널). 스리백을 꾸준히 쓴 첫 예는 W-M(프리미어리그 해설)"),
            ("스리백의 장단점", "첫 줄에서 수가 많고 공격·수비가 다섯씩 나뉜다 / 뒷줄 셋이 덮는 폭이 좁고 윙백이 무척 힘들다"),
            ("포백의 장단점", "넷이 폭을 나누고 압박하기 좋다 / 풀백이 올라가지 않으면 폭이 모자라고, 올라가면 그 뒤가 빈다"),
            ("모양이 바뀐다", "3-4-3은 수비할 때 5-2-3·5-4-1. 4-3-3은 볼란치가 내려오거나 한쪽 풀백이 남아 공격 때 셋이 된다"),
            ("2026 전북", f"38경기 모두 명단 수비수 넷. 더 뒤에 선 풀백 +{f1(JA['lor'])}m, 더 앞에 선 풀백 +{f1(JA['hir'])}m(센터백보다)"),
            ("더 뒤에 선 풀백 1위", f"김태현 {tz['lo']}경기 · 더 앞에 선 풀백 1위 최우진 {cw['hi']}경기"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "스리백과 포백 퀴즈", "items": [
            {"title": "4-3-3의 맨 앞 숫자 4는 무엇을 센 것일까?", "text": "수비 넷 (센터백 둘, 풀백 둘). 숫자는 골키퍼를 빼고 뒤에서부터 센다"},
            {"title": "'윙백'은 어떤 두 자리 이름을 합친 말일까?", "text": "풀백과 윙어"},
            {"title": "3-4-3이 수비할 때 흔히 바뀌는 모양은?", "text": "5-2-3 또는 5-4-1 (윙백이 내려와 다섯 줄)"},
            {"title": "2026 전북에서 두 풀백 가운데 더 앞에 선 쪽을 가장 많이 맡은 선수는?", "text": f"최우진 ({cw['hi']}경기)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '컷백'이다.",
            "5편 '오프사이드', 6편 '인버티드 풀백', 8편 '볼란치'를 함께 읽으면 이번 편의 뒷줄 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 뒤에 셋이냐 넷이냐",
        "summary": "수비 맨 뒷줄에 셋을 세우는 스리백과 넷을 세우는 포백이 무엇이 다른지, 윙백은 누구인지, 공격 때와 수비 때 모양이 왜 바뀌는지 그림으로 풀었다. 2026 전북과 상대 팀의 선발 명단, 풀백이 실제로 선 높이를 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "뒤에 셋이냐 넷이냐"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 스리백과 포백", "tagline": "BACK THREE, BACK FOUR"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_9"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
