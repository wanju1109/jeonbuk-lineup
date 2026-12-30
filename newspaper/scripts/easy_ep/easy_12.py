"""칼럼 '알고 보면 쉬운 축구' 12편 '수비 블록'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_12.py special/easy-12.json
    python scripts/bento_tools.py check special/easy-12.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 수비 행동: 태클(성공·실패, TKS·TKU), 인터셉트(INT), 패스 차단(CUT), 클리어링(CLG), 슈팅 막음(STB), 파울(FOC).
  골키퍼 행동(TYPE_CD 'GK')은 뺀다. 볼 획득(RCV)은 흘러나온 공을 주운 기록이라 넣지 않는다.
- 높이: 수비 행동이 일어난 자리가 자기 골문에서 얼마나 떨어졌나(x, 각 팀 공격 방향 기준). 경기장 길이 105m로 보고 m로 바꾼다.
- 구역: 경기장 길이를 셋으로 나눈다(x < 33.3 자기 진영 3분의 1, x ≥ 66.7 상대 진영 3분의 1).
- 점수 상황: 그 수비 행동이 일어나기 전까지 들어간 골(자책골은 상대 골)로 앞섬·같음·뒤짐을 가린다.
  부가기록의 골이 경기 결과와 맞지 않는 두 경기(3월 18일 안양 홈, 9월 9일 강원 원정)는 점수 상황 계산에서만 뺀다.
- 9월 9일 강원 원정은 전반 기록만 남아 있다(4편과 같다). 그대로 센다.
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
PUB = "2027-01-02"
SEQ, LABEL, PART = 12, "12편", "수비 블록"
TITLE = "수비 블록"

E.PLAYERS.update({"이영재": ("20150104", 28), "이탈로": ("20260365", 95), "모따": ("20230224", 99), "김태현": ("20180185", 77),
                  "감보아": ("20250353", 16), "박지수": ("20130142", 5)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

# ---------------------------------------------------------------- 숫자
T1, T2 = 100 / 3, 200 / 3
DA = {"TKS", "TKU", "INT", "CUT", "CLG", "STB", "FOC"}
M = 1.05  # x(%) -> m


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


def is_da(e):
    return e["detail"] in DA and e["kind"] != "GK"


def tt(e):
    return e["PERIOD_ID"], e["MIN_TIME"] * 60 + e["SEC_TIME"]


EV = list(events())
assert len({e["GAME_ID"] for e in EV}) == 38
D = [e for e in EV if is_da(e)]

# 골(자책골은 상대 골)과 경기 결과 맞춰 보기
GOALS = defaultdict(list)
for e in EV:
    if e["kind"] == "ST" and e["detail"] == "GL":
        GOALS[e["GAME_ID"]].append((tt(e), e["us"] != (e["OWN_GOAL_CODE"] == "Y")))
MATCH = {e["GAME_ID"]: e["match"] for e in EV}
BAD = set()
for g, m in MATCH.items():
    a, b = map(int, m["score"].split(":"))
    gf, ga = (a, b) if m["home"] == "전북" else (b, a)
    if (sum(u for _, u in GOALS[g]), sum(not u for _, u in GOALS[g])) != (gf, ga):
        BAD.add(g)
assert sorted(MATCH[g]["date"] for g in BAD) == ["2026-03-18", "2026-09-09"]


def state(e):
    gs = GOALS[e["GAME_ID"]]
    f = sum(1 for t_, u in gs if t_ < tt(e) and u == e["us"])
    a = sum(1 for t_, u in gs if t_ < tt(e) and u != e["us"])
    return "lead" if f > a else "level" if f == a else "trail"


K = {}
for us in (True, False):
    d = [e for e in D if e["us"] == us]
    xs = [e["x"] for e in d]
    z = Counter(third(x) for x in xs)
    st = defaultdict(list)
    for e in d:
        if e["GAME_ID"] not in BAD:
            st[state(e)].append(e["x"])
    K[us] = {"n": len(d), "avg": mean(xs) * M, "z": z, "zp": {k: 100 * z[k] / len(d) for k in range(3)},
             "kind": Counter(e["detail"] for e in d),
             "st_n": {k: len(v) for k, v in st.items()}, "st_avg": {k: mean(v) * M for k, v in st.items()},
             "st_low": {k: 100 * sum(x < T1 for x in v) / len(v) for k, v in st.items()},
             "half": 100 * sum(x >= 50 for x in xs) / len(d)}
    assert sum(z.values()) == len(d) and sum(K[us]["kind"].values()) == len(d)
    assert sum(len(v) for v in st.values()) == sum(1 for e in d if e["GAME_ID"] not in BAD)

# 경기별 평균 높이(전북)
PM = defaultdict(list)
for e in D:
    if e["us"]:
        PM[e["GAME_ID"]].append(e["x"])
PMA = {g: mean(v) * M for g, v in PM.items()}
HI_G, LO_G = max(PMA, key=PMA.get), min(PMA, key=PMA.get)

# 선발 명단의 자리(DF·MF·FW)별 평균 높이: 교체로 들어온 선수('대기')는 뺀다
POS = {}
for m, d in matches():
    for s in ("home", "away"):
        for p in d["lineup"][s]:
            POS[(str(m["game_id"]), str(p["player_id"]))] = p["position"]
PG = {us: defaultdict(list) for us in (True, False)}
for e in D:
    PG[e["us"]][POS.get((str(e["GAME_ID"]), str(e["PLAYER_ID"])), "")].append(e["x"])
LINE = {us: {k: mean(PG[us][k]) * M for k in ("DF", "MF", "FW")} for us in (True, False)}

# 선수별(전북)
_P = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
_c = _P["columns"]
MIN = {r[_c["name"]]: int(r[_c["minutes"]].replace(",", "")) for r in _P["rows"] if r[0] == "전북" and r[1] == "2026"}
PX, PY = defaultdict(list), defaultdict(list)
for e in D:
    if e["us"]:
        PX[e["name"]].append(e["x"])
        PY[e["name"]].append(e["y"])
PN = {n: len(v) for n, v in PX.items()}
PA = {n: mean(v) * M for n, v in PX.items()}
PZ = {n: Counter(third(x) for x in v) for n, v in PX.items()}
P90 = {n: 90 * PN[n] / MIN[n] for n in PN if MIN.get(n, 0) >= 1000}
REG = [n for n in PN if MIN.get(n, 0) >= 1000]
TOP = sorted(PN, key=lambda n: -PN[n])[:10]
MID1 = max(PN, key=lambda n: PZ[n][1])
HIGH1 = max(REG, key=lambda n: PA[n])


def f1(v):
    return f"{v:.1f}"


def opp_name(m):
    return m["away"] if m["home"] in ("전북", "전북현대") else m["home"]


J, O = K[True], K[False]
OPP3 = {n: PZ[n][2] for n in PN}
OPP3_TOP = max(OPP3.values())
GAME_SCORE = {g: MATCH[g]["score"] for g in MATCH}

# 본문에 쓰는 핵심 숫자 확인
assert (J["n"], O["n"]) == (3307, 3506)
assert [J["z"][k] for k in range(3)] == [1832, 1038, 437] and [O["z"][k] for k in range(3)] == [1894, 1124, 488]
assert f1(J["avg"]) == "35.5" and f1(O["avg"]) == "36.6"
assert f1(J["st_avg"]["lead"]) == "30.3" and f1(J["st_avg"]["level"]) == "37.1" and f1(J["st_avg"]["trail"]) == "38.4"
assert f1(O["st_avg"]["lead"]) == "33.3" and f1(O["st_avg"]["level"]) == "35.5" and f1(O["st_avg"]["trail"]) == "43.3"
assert f1(J["st_low"]["lead"]) == "65.7" and f1(J["st_low"]["level"]) == "52.1" and f1(J["st_low"]["trail"]) == "49.7"
assert J["st_avg"]["lead"] < J["st_avg"]["level"] < J["st_avg"]["trail"] and O["st_avg"]["lead"] < O["st_avg"]["level"] < O["st_avg"]["trail"]
assert TOP[:2] == ["조위제", "김영빈"] and PN["조위제"] == 325 and PN["김영빈"] == 301 and PZ["조위제"][0] == 220 and PZ["조위제"][1] == 91
assert MID1 == "조위제" and max(P90, key=P90.get) == "오베르단" and f1(P90["오베르단"]) == "11.3" and MIN["오베르단"] == 1982
assert HIGH1 == "이승우" and f1(PA["이승우"]) == "54.3" and PN["이승우"] == 135 and OPP3["이승우"] == 49 == OPP3_TOP
assert sorted(n for n, v in OPP3.items() if v == OPP3_TOP) == ["강상윤", "이승우"]
assert MATCH[HI_G]["date"] == "2026-05-13" and MATCH[LO_G]["date"] == "2026-10-18"
assert f1(LINE[True]["DF"]) == "28.5" and f1(LINE[True]["MF"]) == "41.4" and f1(LINE[False]["DF"]) == "28.7" and f1(LINE[False]["MF"]) == "41.7"
ZP = [round(J["zp"][k], 1) for k in range(3)]
OZP = [round(O["zp"][k], 1) for k in range(3)]
assert round(sum(ZP), 1) == 100.0 and round(sum(OZP), 1) == 100.0


def py(y):  # 부가기록 y(0~100) -> 그림 y(0~64)
    return round(y * 0.64, 1)


# ---------------------------------------------------------------- 지면 도구
U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "코치스 보이스 '미들 블록' (2022.02.15)": "https://learning.coachesvoice.com/cv/mid-block-football-tactics-explained/",
    "코치스 보이스 '로우 블록 수비' (2026.04.15)": "https://learning.coachesvoice.com/cv/in-focus-defending-in-a-low-block/",
    "코치스 보이스 '시메오네' (2021.01.06)": "https://learning.coachesvoice.com/atletico-madrid-diego-simeone-la-liga-real-madrid/",
    "잉글랜드축구협회 부트룸 '미들 블록' (2020.06.19)": "https://www.thefa.com/bootroom/resources/coaching/what-is-defending-in-a-mid-block",
    "잉글랜드축구협회 부트룸 '로우 블록 30문' (2020.06.24)": "https://www.thefa.com/bootroom/resources/coaching/30-questions-to-help-you-understand-the-low-block",
    "FIFA 트레이닝 센터 '로우 블록' (2022.06.15)": "https://www.fifatrainingcentre.com/en/practice/elite-sessions/out-of-possession/collective-ball-recovery-in-a-low-block.php",
    "FIFA 트레이닝 센터 '미들 블록' (2022.06.14)": "https://www.fifatrainingcentre.com/en/practice/elite-sessions/out-of-possession/chiba_said-defending-in-a-mid-block.php",
    "FIFA 트레이닝 센터 '공이 없을 때의 팀 조직' (2021.11.08)": "https://www.fifatrainingcentre.com/en/game/game-analysis/out-of-possession/team-organisation--out-of-possession-.php",
    "슈필페어라거룽 (2014.07.16)": "https://spielverlagerung.com/2014/07/16/atletico-madrid-under-diego-simeone-2014/",
    "미네소타 유나이티드 공식 홈페이지": "https://www.mnufc.com/news/understanding-game-parking-bus",
    "포포투 (2022.10.05)": "https://www.fourfourtwo.com/news/sir-alex-fergusons-infamous-squeaky-bum-time-phrase-added-to-oxford-english-dictionary",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
CVM, CVL, CVS = "코치스 보이스 '미들 블록' (2022.02.15)", "코치스 보이스 '로우 블록 수비' (2026.04.15)", "코치스 보이스 '시메오네' (2021.01.06)"
FAM, FAL = "잉글랜드축구협회 부트룸 '미들 블록' (2020.06.19)", "잉글랜드축구협회 부트룸 '로우 블록 30문' (2020.06.24)"
FIL, FIM, FIO = "FIFA 트레이닝 센터 '로우 블록' (2022.06.15)", "FIFA 트레이닝 센터 '미들 블록' (2022.06.14)", "FIFA 트레이닝 센터 '공이 없을 때의 팀 조직' (2021.11.08)"
SV, MNU, FFT = "슈필페어라거룽 (2014.07.16)", "미네소타 유나이티드 공식 홈페이지", "포포투 (2022.10.05)"
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록 좌표로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
RULE = ("'수비 행동'은 부가기록의 태클(성공·실패), 인터셉트, 패스 차단, 클리어링, 슈팅 막음, 파울을 더한 것이다. 골키퍼 기록과 흘러나온 공을 주운 볼 획득은 넣지 않았다. "
        "높이는 그 행동이 일어난 자리가 자기 골문에서 떨어진 거리로, 경기장 길이를 105m로 보고 바꿨다")


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True, anim=None, sync=False):
    """세로 경기장 그림. arrows: (x1, y1, x2, y2, s, step, ball, still)"""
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
            if len(a) > 7 and a[7]:
                d["still"] = True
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


def line(x):  # 옆줄까지 곧게 그은 기준선(움직이지 않는다)
    return (x, 0, x, 64, "mv")


W4 = (10, 24, 40, 54)  # 네 명이 한 줄로 설 때의 좌우 자리
W2 = (26, 38)
GK = [pl(4, 32, "")]


def block(xd, xm, xf, s="hot", fd=None, fm=None, ff=None, dy=0, mid=W4, fwd=True):
    """4-4-2 수비 블록. fd/fm/ff: 각 줄이 움직여 오기 전 높이(점선). dy: 옆으로 옮겨 간 거리."""
    out = []
    rows = ((xd, fd, W4), (xm, fm, mid), (xf, ff, W2)) if fwd else ((xd, fd, W4), (xm, fm, mid))
    for xs, fr, ws in rows:
        for y in ws:
            out.append(pl(xs, y + dy, "", s, fx=fr, fy=(y if fr is not None else None)))
    return out


SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 수비 행동 위치, 선수 출전 시간", "K리그 데이터포털"),
    ("미들·로우·하이 블록의 뜻, 장단점, 잉글랜드와 무리뉴", CVM),
    ("로우 블록의 뜻과 원칙, 다이치의 'V'", CVL),
    ("시메오네의 아틀레티코가 쓴 세 가지 블록", CVS),
    ("미들 블록의 맨 뒷줄 높이, 장점과 어려움", FAM),
    ("로우 블록을 이해하는 질문", FAL),
    ("로우 블록의 목표, 두 줄의 4명, 함께 옆으로", FIL),
    ("미들 블록에서 공 쪽으로 함께 움직이기", FIM),
    ("가로·세로로 좁히기, 세 줄", FIO),
    ("2014년 아틀레티코의 4-4-2", SV),
    ("2004년 무리뉴의 '버스' 발언", MNU),
    ("옥스퍼드 영어사전의 'park the bus'", FFT),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def res(g):
    m = MATCH[g]
    a, b = map(int, m["score"].split(":"))
    gf, ga = (a, b) if m["home"] == "전북" else (b, a)
    ha = "홈" if m["home"] == "전북" else "원정"
    r = "승" if gf > ga else "무" if gf == ga else "패"
    return f"{opp_name(m)} {ha}, {gf}-{ga} {r}"


def md(g):
    y, mo, d = MATCH[g]["date"].split("-")
    return f"{int(mo)}월 {int(d)}일"


def build_pages():
    PGS = []
    ja, oa = J["avg"], O["avg"]
    jl, jv, jt = (J["st_avg"][k] for k in ("lead", "level", "trail"))
    ol, ov, ot = (O["st_avg"][k] for k in ("lead", "level", "trail"))
    zw, km, lsw, ob = "조위제", "김영빈", "이승우", "오베르단"

    # ---------- 1면 ----------
    PGS.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:김영빈:250702",
         "kicker": f"칼럼 {LABEL} · 공이 없을 때의 모양", "title": TITLE,
         "dek": "로우 블록, 미들 블록, 하이 블록. 공을 갖지 않은 열 명이 어디에, 어떤 모양으로 서는지 그림으로 푼다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 김영빈. 2026 시즌 전북에서 수비 행동을 두 번째로 많이 한 선수다(편집부 기준 {PN[km]}번, 8면)"},
        art([
            "전북이 한 골 앞선 후반 막판. 상대가 공을 돌리는 동안 전북 선수들이 한 걸음씩 물러선다. 수비수 넷이 페널티 박스 앞에 한 줄로 서고, 그 바로 앞에 미드필더 넷이 또 한 줄을 만든다. 해설자가 말한다. \"전북이 내려섰습니다. 두 줄 수비로 블록을 단단히 세웠어요.\"",
            "블록은 공이 없는 팀이 만드는 덩어리다. 선수 열 명이 줄을 맞춰 서서 상대가 그 사이로 공을 넣지 못하게 막는다. 이 덩어리를 경기장 어느 높이에 세우느냐에 따라 이름이 붙는다. 자기 골문 가까이에 세우면 로우 블록, 경기장 가운데에 세우면 미들 블록, 상대 골문 쪽으로 높이 올려 세우면 하이 블록이다.",
            "축구 지도자들의 이야기를 싣는 영국 매체 코치스 보이스는 미들 블록을 '경기장의 가운데 3분의 1을 지키는 데 초점을 둔' 공이 없을 때의 전략으로, 로우 블록을 그보다 '자기 진영에서 훨씬 깊이' 수비하는 것으로, 하이 블록을 '훨씬 앞에서' 공에 맞서는 것으로 풀었다.",
            f"4편 '전방 압박'에서 앞에서부터 공을 빼앗는 수비를, 11편 '역습과 전환'에서 공이 바뀌는 몇 초를 다뤘다. 이번에는 그 사이, 상대가 공을 갖고 있고 우리가 자리를 잡은 시간을 본다. 뒤쪽에서는 2026 시즌 전북이 수비 행동을 경기장 어느 높이에서 했는지 직접 셌다(7면).",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("같은 4-4-2, 세 가지 높이",
           "아래가 우리 골문, 위가 상대 골문이다. 금색 열 명은 미들 블록으로 선 4-4-2다. 수비수 넷과 미드필더 넷이 두 줄을 만들고 공격수 둘이 그 앞에 선다. 옆으로 그은 점선 세 줄은 블록마다 맨 뒷줄이 대략 서는 높이를 쉽게 그린 것이다. 정해진 규칙이 아니라 팀마다 다르다",
           players=GK + block(33, 45, 58) + [opp(97, 32)],
           arrows=[line(13), line(33), line(52)],
           notes=[(16.5, 32, "로우 블록의 뒷줄", ""), (29, 32, "미들 블록의 뒷줄", "hot"), (55.5, 32, "하이 블록의 뒷줄", "")],
           anim=False, span=7),
        table("30초 요약", [
            ("수비 블록", "공이 없는 팀이 줄을 맞춰 만드는 덩어리"),
            ("로우 블록", "자기 골문 가까이, 자기 진영 3분의 1에 깊이 내려선다"),
            ("미들 블록", "경기장 가운데 3분의 1을 지킨다"),
            ("하이 블록", "상대 골문 쪽 높은 곳에서부터 맞선다"),
            ("두 줄 수비", "수비수 넷, 미드필더 넷이 두 줄로 서는 4-4-2 수비"),
            ("2026 전북", f"수비 행동 평균 높이 {f1(ja)}m(상대 팀 {f1(oa)}m). 앞설 때 {f1(jl)}m로 내려갔다"),
        ], span=5, caption="뜻은 코치스 보이스와 FIFA 트레이닝 센터의 설명. 2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PGS.append(page("수비 블록은 무슨 말인가", [
        art([
            "수비 블록은 경기 규칙에 나오는 말이 아니다. 공이 없을 때 팀이 어떻게 서는지를 설명하려고 지도자와 분석가들이 쓰는 말이다. 블록이라는 말을 누가 처음 썼는지는 이번에 확인하지 못했다.",
            "블록의 높이를 나누는 기준도 규칙처럼 정해져 있지 않다. 코치스 보이스의 2022년 글은 경기장을 길이로 셋으로 나눠, 가운데 3분의 1을 지키면 미들 블록, 그보다 깊이 자기 진영에서 수비하면 로우 블록, 훨씬 앞에서 공에 맞서면 하이 블록이라고 설명했다. 하이 블록은 맨 뒷줄도 훨씬 높이 올라가 나머지 선수들을 앞으로 민다고 썼다.",
            "같은 사이트의 2026년 글은 로우 블록을 '수비하는 팀이 선수 대부분 또는 모두를 자기 진영 3분의 1 깊은 곳에 두는' 전략으로 풀었다. 맨 뒷줄을 깊이 두어 뒤 공간을 줄이고, 그 바로 앞의 미드필더와 공격수는 줄과 줄 사이 거리를 되도록 좁힌다.",
            "잉글랜드축구협회의 지도자 교육 자료 부트룸은 미들 블록의 맨 뒷줄이 보통 페널티 박스 앞 20야드(약 18m)쯤에 선다고 썼다. 페널티 박스 끝이 골라인에서 16.5m이니, 골라인에서 35m쯤 떨어진 곳이다. 같은 글은 팀마다 다르고 더 깊이 서는 팀도 있다고 덧붙였다.",
        ], span=7, title="공이 없는 열 명의 덩어리"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "말과 기록", "title": "블록과 '버스'", "items": [
            {"date": "2004.09", "title": "\"골문 앞에 버스를\"", "text": "9월 19일 첼시와 토트넘이 스탬퍼드 브리지에서 0-0으로 비겼다. 첼시 감독 무리뉴는 토트넘이 골문 앞에 팀 버스를 세워 둔 것이나 다름없었다고 말했다.", "source_name": MNU, "source_url": U[MNU]},
            {"date": "2014.07", "title": "곧게 그은 두 줄", "text": "슈필페어라거룽은 시메오네 감독의 아틀레티코 마드리드가 자주 4-4-2로 깊은 미드필드 압박을 한다고 분석했다. 가로줄들이 경기장을 가로질러 거의 곧게 그어 놓은 것처럼 보였다는 대목도 있다.", "source_name": SV, "source_url": U[SV]},
            {"date": "2020.06", "title": "부트룸의 미들 블록", "text": "잉글랜드축구협회가 미들 블록 수비를 지도자 교육 자료로 풀었다.", "source_name": FAM, "source_url": U[FAM]},
            {"date": "2022.10", "title": "사전에 오른 'park the bus'", "text": "옥스퍼드 영어사전이 '버스를 세우다(park the bus)'를 새로 실었다. 아주 수비적으로, 보통 필드 선수 대부분을 자기 골문 가까이 두고 공격하려는 뜻을 거의 보이지 않으며 경기하는 것이라고 풀었다.", "source_name": FFT, "source_url": U[FFT]},
        ]},
        box("헷갈리는 말", "블록, 수비 라인, 전방 압박, 버스", [
            "수비 블록은 공이 없는 팀 전체의 덩어리다. 수비 라인은 그 가운데 맨 뒷줄, 보통 수비수들의 줄만 가리킨다. '라인을 올렸다'는 맨 뒷줄을, '블록을 올렸다'는 팀 전체를 앞으로 옮겼다는 말에 가깝다.",
            "전방 압박(4편)은 하이 블록과 자주 함께 나온다. 블록은 '어디에 서느냐', 압박은 '공을 가진 선수에게 얼마나 달려드느냐'의 말이다. 잉글랜드축구협회 부트룸은 미들 블록 안에서도 달려들지 물러설지를 고른다고 썼고, 코치스 보이스는 미들 블록이 압박하기 전이나 뒤에 물러나 숨을 고르는 바탕이 된다고 썼다.",
            "'버스를 세웠다'는 아주 깊이 내려앉은 수비를 꼬집는 말이다. 로우 블록이라고 다 버스는 아니다. 로우 블록도 공을 되찾으면 역습을 노린다(3면).",
        ], span=12),
    ], teaser="공이 없는 열 명의 덩어리"))

    # ---------- 3면 장점 ----------
    PGS.append(page("블록은 왜 세우나", [
        art([
            "블록을 세우는 까닭은 높이마다 조금씩 다르다. 그래도 바탕은 같다. 상대가 가장 위험한 곳, 곧 우리 골문 앞 가운데로 공을 넣지 못하게 하는 것이다.",
            "로우 블록은 공간을 지운다. 니제르 감독을 지낸 우마루 디아바테는 FIFA 트레이닝 센터에 실은 훈련 글에서 로우 블록의 목표를 '맨 뒷줄 뒤 공간과 줄 사이 공간을 줄이는 것'이라고 썼다. 그러면 상대는 골문 쪽으로 나아갈 공간을 찾기 어렵다. 상대를 높이 끌어올려 두면 공을 되찾았을 때 빠르게 역습할 공간도 생긴다고 덧붙였다(11편).",
            "코치스 보이스는 로우 블록이 지킬 점수가 있을 때, 공을 오래 가질 것 같은 상대를 만날 때 좋은 전략이 될 수 있다고 썼다. 높은 압박보다 힘을 덜 써 선수들이 숨을 고를 수 있다고도 했다.",
            "미들 블록은 가운데를 지키고 상대를 바깥으로 민다. 잉글랜드축구협회 부트룸은 미들 블록이 상대를 측면으로 몰아내고, 그곳에서는 터치라인이 수비수 한 명 몫을 할 수 있다고 썼다. 90분 내내 압박할 수 있는 팀은 많지 않아 힘을 아끼고 앞선 점수를 지키는 데도 쓰인다고 했다.",
            "하이 블록은 상대 골문 가까이에서 공을 빼앗을 수 있다. 코치스 보이스는 하이 블록의 팀이 높은 곳에서 압박하고, 그래서 골문 가까이에서 공을 되찾을 수 있다고 썼다. 4편 '전방 압박'이 이 이야기다.",
        ], span=12, title="골문 앞 가운데를 닫는다"),
        vp("① 로우 블록: 틈이 없다",
           "금색 블록이 자기 골문 가까이 내려섰다. 뒷줄 뒤에도, 두 줄 사이에도 공을 받을 빈 곳이 거의 없다. 상대(회색)는 블록 앞에서 공을 돌린다. 쉽게 그린 그림이다",
           players=GK + block(13, 25, 40) + [opp(52, 32), opp(50, 14), opp(50, 50), opp(33, 6), opp(33, 58), opp(46, 26)],
           anim=False, span=4),
        vp("② 미들 블록: 바깥으로 민다",
           "상대 센터백(회색)이 측면으로 공을 주는 순간 금색 블록 전체가 함께 공 쪽으로 옮겨 간다. 가운데 길은 닫히고, 공을 받은 상대 등 뒤는 터치라인이다. 쉽게 그린 그림이다",
           players=GK + block(33, 45, 58, fd=33, fm=45, ff=58, dy=4) + [opp(76, 34), opp(64, 61), opp(72, 18)],
           arrows=[(76, 34, 64, 61, "", 0)], sync=True, span=4),
        vp("③ 하이 블록: 높은 곳에서 맞선다",
           "상대 골키퍼가 센터백에게 공을 주는 순간 금색 공격수 둘이 같은 때에 달려든다. 블록 전체가 상대 진영으로 올라와 있다. 쉽게 그린 그림이다",
           players=GK + block(52, 66, 0, fwd=False) + [pl(84, 40, "", "hot", fx=76, fy=38, step=0), pl(84, 26, "", "hot", fx=76, fy=26, step=0),
                                                      opp(97, 32), opp(91, 46), opp(91, 16)],
           arrows=[(97, 32, 91, 46, "", 0)], sync=True, span=4),
    ], teaser="골문 앞 가운데를 닫는다"))

    # ---------- 4면 약점 ----------
    PGS.append(page("블록의 약점", [
        art([
            "어느 높이에도 대가가 있다. 블록을 어디에 세우든 상대에게 어딘가를 내준다.",
            "로우 블록은 상대에게 땅을 내준다. 코치스 보이스는 로우 블록을 만난 상대가 자주 그 둘레를 돌아 페널티 박스로 크로스를 올려야 한다고 썼다. 같은 글은 크로스를 처음부터 막는 법과 페널티 박스 안에서 여러 크로스를 막는 법을 연습하는 훈련도 함께 소개했다.",
            "미들 블록은 뒤에 공간을 남긴다. 코치스 보이스는 미들 블록이 상대가 수비 뒤로 길게 넘기는 공에 쓸 공간을 남기며, 로우 블록이라면 그럴 수 없다고 썼다. 또 상대가 공격 진영으로 비교적 쉽게 공을 끌고 들어오게 두고, 공을 되찾았을 때 하이 블록보다 상대 골문까지 가야 할 거리가 길다고 했다.",
            "잉글랜드축구협회 부트룸은 미들 블록이 머리를 많이 쓰게 한다고 썼다. 달려들지, 뛰어드는 상대를 따라갈지, 그 상대를 동료에게 넘길지를 쉬지 않고 정해야 하고, 오랫동안 공을 한 번도 만지지 못할 때도 있다.",
            "하이 블록은 몸이 힘들다. 코치스 보이스는 하이 블록이 전력 질주와 가속을 훨씬 많이 요구해 선수들에게 몸의 부담을 크게 준다고 썼다.",
        ], span=12, title="어디에 서든 어딘가는 내준다"),
        vp("① 로우 블록: 둘레를 돌아 크로스",
           "가운데가 닫힌 상대(회색)가 측면으로 공을 돌린 뒤 페널티 박스로 크로스를 올린다. 금색 블록은 크로스를 머리로 걷어 내야 한다. 쉽게 그린 그림이다",
           players=GK + block(13, 25, 40) + [opp(46, 40), opp(31, 62), opp(21, 32), opp(50, 20)],
           arrows=[(46, 40, 31, 62, "", 0), (31, 62, 17, 32, "", 1)], span=4),
        vp("② 미들 블록: 뒤로 넘기는 긴 공",
           "상대 센터백(회색)이 금색 수비 줄 뒤로 길게 차는 순간, 상대 공격수가 같은 때에 그 뒤로 달린다. 공이 나갈 때 공격수는 금색 수비 줄보다 상대 골문 쪽(위)에 있어 오프사이드가 아니다. 쉽게 그린 그림이다",
           players=GK + block(33, 45, 58) + [opp(74, 28), opp(14, 47, fx=37, fy=47, step=0)],
           arrows=[(74, 28, 14, 47, "", 0)], sync=True, span=4),
        vp("③ 미들 블록: 앞까지는 편하게 온다",
           "금색 공격수 둘은 가운데 3분의 1을 지키느라 더 올라가지 않는다. 상대 센터백(회색)은 압박 없이 공을 주고받고, 공을 몰고 금색 공격수 줄 앞까지 올라온다. 쉽게 그린 그림이다",
           players=GK + block(33, 45, 58) + [opp(90, 46), opp(68, 20, fx=88, fy=20, step=1), opp(97, 32)],
           arrows=[(90, 46, 88, 20, "", 0)], span=4),
    ], teaser="어디에 서든 어딘가는 내준다"))

    # ---------- 5면 어떻게 ----------
    press = [pl(30, 10, "", "hot", fx=30, fy=10), pl(30, 26, "", "hot", fx=30, fy=24), pl(30, 44, "", "hot", fx=30, fy=40), pl(32, 58, "", "sub", fx=30, fy=54),
             pl(42, 14, "", "hot", fx=42, fy=10), pl(42, 30, "", "hot", fx=42, fy=24), pl(42, 44, "", "hot", fx=42, fy=40), pl(50, 56, "", "sub", fx=42, fy=54),
             pl(56, 30, "", "hot", fx=56, fy=26), pl(56, 42, "", "hot", fx=56, fy=38)]
    PGS.append(page("블록은 어떻게 세우나", [
        art([
            "가장 흔한 모양은 4-4-2다. FIFA 트레이닝 센터의 2021년 분석 글은 공이 없을 때의 단단한 4-4-2가 여전히 아주 인기 있는 수비 모양이라고 썼다. 수비수 넷이 한 줄, 미드필더 넷이 또 한 줄을 만든다. 중계에서 '두 줄 수비'라고 부르는 모양이다. 디아바테 감독의 훈련 글도 수비수가 바로 앞의 미드필더를 따라 움직여 '4명씩 두 줄'을 지키라고 썼다.",
            "첫째 원칙은 좁히기다. 같은 FIFA 분석 글은 두 방향을 말한다. 가로로는 경기장을 좁게 만들고, 세로로는 세 줄 사이가 너무 벌어지지 않게 한다. 코치스 보이스도 로우 블록이 성공하려면 같은 줄 안의 선수 사이, 그리고 줄과 줄 사이 거리를 되도록 좁히는 것이 결정적이라고 썼다.",
            "둘째는 함께 움직이기다. 디아바테 감독은 공을 가진 선수에게 누군가 달려들면 블록 전체가 옆으로 옮겨 가 그 선수를 받쳐 줘야 하고, 같은 줄의 선수들은 가운데를 좁게 지키며 함께 옆으로 옮겨 가야 한다고 썼다. 모로코 대표팀 코치를 지낸 사이드 치바는 미들 블록 훈련 글에서 공에 가장 가까운 선수가 공을 가진 상대에게 다가가고, 수비 줄은 늘 함께, 공 쪽으로 움직여야 한다고 썼다.",
            "셋째는 참기다. 디아바테 감독은 서두르지 말고 함부로 달려들지 말라고 썼다.",
        ], span=12, title="좁히고, 함께 움직이고, 참는다"),
        vp("① 두 줄 수비",
           "금색 4-4-2. 아래 줄이 수비수 넷, 그 위 줄이 미드필더 넷이다. 두 줄 사이를 좁게 지키고, 공격수 둘이 그 앞에 선다. 쉽게 그린 그림이다",
           players=GK + block(30, 42, 56),
           notes=[(25.5, 32, "수비수 넷", ""), (47, 32, "미드필더 넷", "")], anim=False, span=6),
        vp("② 공 쪽으로 다 함께",
           "상대(회색)가 오른쪽 측면으로 공을 보내는 순간, 금색 열 명이 줄을 지킨 채 같은 때에 공 쪽으로 옮겨 간다. 반대편 측면은 조금 비워 둔다. 쉽게 그린 그림이다",
           players=GK + block(30, 42, 56, fd=30, fm=42, ff=56, dy=6) + [opp(66, 30), opp(53, 62)],
           arrows=[(66, 30, 53, 62, "", 0)], sync=True, span=6),
        vp("③ 한 명이 나가면 모두가 메운다",
           "공을 받은 상대(회색) 측면 선수에게 가장 가까운 금색 미드필더(파란색)가 다가간다. 같은 때에 그 뒤의 수비수(파란색)가 받쳐 주고, 나머지는 모두 그쪽으로 옮겨 틈을 메운다. 쉽게 그린 그림이다",
           players=GK + press + [opp(57, 61)], sync=True, span=6),
        vp("④ 세로로 좁히기",
           "벌어져 있던 세 줄이 같은 때에 가까워진다. 수비수 줄은 앞으로, 공격수 둘은 뒤로 움직여 줄 사이 빈 곳을 줄인다. 쉽게 그린 그림이다",
           players=GK + block(30, 42, 56, fd=20, fm=42, ff=68),
           sync=True, span=6),
    ], teaser="좁히고, 함께 움직이고, 참는다"))

    # ---------- 6면 세계 ----------
    atm = ([pl(22, y, "", "hot") for y in (8, 22, 42, 56)] + [pl(34, y, "", "hot") for y in (14, 26, 38, 50)] +
           [pl(48, 26, ""), pl(48, 38, "")])
    PGS.append(page("세계의 본보기", [
        lst("세계의 본보기", "블록을 이야기할 때 나오는 이름", [
            it("스페인 · 아틀레티코 마드리드", "디에고 시메오네", "슈필페어라거룽은 2014년 7월 글에서 시메오네의 아틀레티코가 자주 4-4-2로 깊이 내려선 미드필드 압박을 한다고 썼다. 측면 미드필더가 측면이 아니라 하프 스페이스(2편)를 차지하고, 미드필더 줄이 수비 줄보다 좁았다. 코치스 보이스는 2021년 글에서 아틀레티코가 하이·미들·로우 블록을 모두 썼고, 로우 블록은 주로 앞선 점수를 지킬 때 썼다고 정리했다.", SV),
            it("잉글랜드 대표팀", "개러스 사우스게이트", "코치스 보이스는 잉글랜드가 2018년 월드컵과 유로 2020에서 사우스게이트 감독 아래 미들 블록을 썼다고 썼다. 미드필더 둘을 나란히 세운 더블 피벗(8편 '볼란치')이 가운데를 지키는 데 중요했다고 했다.", CVM),
            it("잉글랜드 · 번리 등", "션 다이치", "번리, 에버턴, 노팅엄 포리스트를 이끈 다이치 감독은 코치스 보이스의 영상에서 골문 앞 공간을 'V'라고 부르며, 로우 블록에서 그곳을 지키는 법을 설명했다.", CVL),
            it("포르투갈", "조제 무리뉴", "'버스를 세웠다'는 말을 퍼뜨린 사람으로 꼽힌다(2면). 그런데 코치스 보이스는 미들 블록을 쓴 감독의 예를 들며 첼시, 인테르, 레알 마드리드, 토트넘, 로마 시절의 무리뉴를 함께 적었다. 한 감독도 경기와 상대에 따라 블록의 높이를 바꾼다.", CVM),
        ], span=6, rule=False, caption="대표는 편집부가 공식 기관과 지도자 매체의 설명을 보고 골랐다. 자유 라이선스 얼굴 사진은 이번에 확인하지 못해 이름만 적었다"),
        vp("아틀레티코의 4-4-2 (2014)",
           "슈필페어라거룽의 2014년 분석을 보고 쉽게 그린 그림이다. 아래가 아틀레티코 골문이다. 금색 미드필더 넷은 수비수 넷보다 좁게 서고, 좌우 끝의 둘은 측면이 아니라 하프 스페이스에 선다. 흰색은 공격수 둘. 실제 경기의 정확한 위치는 아니다",
           players=GK + atm, anim=False, span=6, rule=False),
        box("한 걸음 더", "높이는 경기 중에도 바뀐다", [
            "블록의 높이는 한 경기 안에서도 바뀐다. 코치스 보이스는 아틀레티코가 높은 압박 대신 더 좁고 깊은 블록으로 다시 모이는 방법도 썼다고 정리했다. 디아바테 감독은 로우 블록의 팀이 상대를 높이 끌어들여 역습할 공간을 만든다고 썼다.",
            "그래서 '이 팀은 로우 블록 팀'이라고 못 박기보다 '이 장면에서는 로우 블록'이라고 보는 편이 정확하다. 7면에서 전북도 점수에 따라 수비하는 높이가 달랐다.",
        ], span=12),
    ], teaser="블록을 이야기할 때 나오는 이름"))

    # ---------- 7면 2026 전북 ----------
    clg = mean(e["x"] for e in D if e["us"] and e["detail"] == "CLG") * M
    tkl = mean(e["x"] for e in D if e["us"] and e["detail"] in ("TKS", "TKU")) * M
    ldf, lmf = LINE[True]["DF"], LINE[True]["MF"]
    odf, omf = LINE[False]["DF"], LINE[False]["MF"]
    PGS.append(page("2026 전북의 블록", [
        art([
            f"2026 시즌 리그 38경기에서 전북은 수비 행동을 {J['n']:,}번 했다. 태클, 인터셉트, 패스 차단, 클리어링, 슈팅 막음, 파울을 더한 숫자다. 상대 팀은 같은 38경기에서 {O['n']:,}번이었다.",
            f"그 자리를 자기 골문에서 잰 평균 높이는 전북 {f1(ja)}m, 상대 팀 {f1(oa)}m다. 경기장 길이를 105m로 보면, 자기 진영 3분의 1이 끝나는 35m 언저리다. 자기 진영 3분의 1에서 한 것이 전북 {ZP[0]}%, 상대 팀 {OZP[0]}%로 두 팀 모두 절반이 넘었다. 상대 진영 3분의 1에서 한 것은 전북 {ZP[2]}%, 상대 팀 {OZP[2]}%다. 두 팀이 거의 같고, 평균은 전북이 {f1(oa - ja)}m 낮다.",
            f"이 숫자는 블록의 높이 그 자체가 아니다. 수비 행동은 상대가 공을 가지고 온 곳에서 일어난다. 상대가 우리 골문 앞까지 오면 그곳에서 걷어 내야 한다. 전북의 클리어링은 평균 {f1(clg)}m, 태클은 평균 {f1(tkl)}m에서 나왔다. 그래서 이 숫자는 '전북이 주로 어디에서 막았나'로 읽어야 한다. 블록이 어디에 섰는지는 선수 위치를 계속 기록한 자료가 있어야 정확히 알 수 있다.",
            f"점수에 따라서는 차이가 컸다. 전북이 앞서고 있을 때 수비 행동의 평균 높이는 {f1(jl)}m였고, {f1(J['st_low']['lead'])}%를 자기 진영 3분의 1에서 했다. 비기고 있을 때는 {f1(jv)}m, 뒤지고 있을 때는 {f1(jt)}m였다. 상대 팀도 앞설 때 {f1(ol)}m, 비길 때 {f1(ov)}m, 뒤질 때 {f1(ot)}m로 같은 방향이었다.",
            "코치스 보이스가 로우 블록이 지킬 점수가 있을 때 좋은 전략이 될 수 있다고 쓴 것과 같은 방향이다. 다만 앞서는 팀을 상대가 더 몰아붙여서 수비 행동이 뒤로 밀린 것일 수도 있다. 이 숫자만으로 전북이 일부러 내려섰다고 할 수는 없다.",
            f"경기별로는 {md(HI_G)} {res(HI_G)} 경기가 평균 {f1(PMA[HI_G])}m로 가장 높았고, {md(LO_G)} {res(LO_G)} 경기가 {f1(PMA[LO_G])}m로 가장 낮았다.",
        ], span=6, title=f"평균 {f1(ja)}m, 앞설 때는 {f1(jl)}m"),
        vp("전북 수비 행동은 어디서 나왔나",
           f"아래가 전북 골문, 위가 상대 골문이다. 경기장 길이를 셋으로 나눠 그 구역에서 한 수비 행동의 비율을 적었다. 가로 점선은 평균 높이({f1(ja)}m)다. {RULE}. {NOTE}",
           notes=[(84, 32, f"상대 진영 3분의 1 · {ZP[2]}%", "", True), (52, 32, f"가운데 3분의 1 · {ZP[1]}%", "", True),
                  (16, 32, f"자기 진영 3분의 1 · {ZP[0]}%", "hot", True), (ja / M + 3, 52, f"평균 {f1(ja)}m", "hot")],
           arrows=[line(round(ja / M, 1))], anim=False, span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "점수에 따른 수비 행동의 평균 높이 (자기 골문에서, m)", "items": [
            {"label": "전북 · 앞설 때", "value": round(jl, 1), "text": f"{f1(jl)}m", "state": "hot"},
            {"label": "상대 팀 · 앞설 때", "value": round(ol, 1), "text": f"{f1(ol)}m"},
            {"label": "전북 · 비길 때", "value": round(jv, 1), "text": f"{f1(jv)}m", "state": "hot"},
            {"label": "상대 팀 · 비길 때", "value": round(ov, 1), "text": f"{f1(ov)}m"},
            {"label": "전북 · 뒤질 때", "value": round(jt, 1), "text": f"{f1(jt)}m", "state": "hot"},
            {"label": "상대 팀 · 뒤질 때", "value": round(ot, 1), "text": f"{f1(ot)}m"},
        ], "caption": f"점수는 그 수비 행동 직전까지 들어간 골로 가렸다(자책골은 상대 골). 부가기록의 골이 경기 결과와 맞지 않는 두 경기(3월 18일 안양 홈, 9월 9일 강원 원정)는 이 그림에서만 뺐다. 전북 수비 행동 {sum(J['st_n'].values()):,}번 중 앞설 때 {J['st_n']['lead']}번, 비길 때 {J['st_n']['level']:,}번, 뒤질 때 {J['st_n']['trail']}번. {RULE}. {NOTE}"},
        table("전북과 상대 팀 (편집부 계산)", [
            ("수비 행동", f"전북 {J['n']:,}번 · 상대 {O['n']:,}번"),
            ("평균 높이(자기 골문에서)", f"전북 {f1(ja)}m · 상대 {f1(oa)}m"),
            ("자기 진영 3분의 1", f"전북 {J['z'][0]:,}번({ZP[0]}%) · 상대 {O['z'][0]:,}번({OZP[0]}%)"),
            ("가운데 3분의 1", f"전북 {J['z'][1]:,}번({ZP[1]}%) · 상대 {O['z'][1]:,}번({OZP[1]}%)"),
            ("상대 진영 3분의 1", f"전북 {J['z'][2]}번({ZP[2]}%) · 상대 {O['z'][2]}번({OZP[2]}%)"),
            ("선발 수비수 · 선발 미드필더의 평균 높이", f"전북 {f1(ldf)}m · {f1(lmf)}m / 상대 {f1(odf)}m · {f1(omf)}m"),
        ], span=6, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. 마지막 줄은 경기 기록지에 수비수(DF)·미드필더(MF)로 적힌 선발 선수의 수비 행동만 따로 잰 것으로, 교체 선수는 뺐다. 두 줄이 실제로 얼마나 떨어져 섰는지(줄 사이 간격)는 이 자료로는 알 수 없다. {RULE}. {NOTE}"),
        vp("가장 높았던 경기, 가장 낮았던 경기",
           f"가로 점선 셋은 전북 수비 행동의 평균 높이다. 위부터 {md(HI_G)} {opp_name(MATCH[HI_G])}전({f1(PMA[HI_G])}m), 시즌 전체({f1(ja)}m), {md(LO_G)} {opp_name(MATCH[LO_G])}전({f1(PMA[LO_G])}m). {NOTE}",
           arrows=[line(round(PMA[HI_G] / M, 1)), line(round(ja / M, 1)), line(round(PMA[LO_G] / M, 1))],
           notes=[(PMA[HI_G] / M + 3, 32, f"{md(HI_G)} {opp_name(MATCH[HI_G])}전 {f1(PMA[HI_G])}m", "hot"), (ja / M + 3, 32, f"시즌 평균 {f1(ja)}m", ""),
                  (PMA[LO_G] / M - 3, 32, f"{md(LO_G)} {opp_name(MATCH[LO_G])}전 {f1(PMA[LO_G])}m", "hot")],
           anim=False, span=6),
    ], teaser=f"평균 {f1(ja)}m, 앞설 때는 {f1(jl)}m"))

    # ---------- 8면 선수 ----------
    FIG = ["조위제", "김영빈", "최우진", "김태환", "강상윤", "이동준", "이승우"]
    pos = {n: (round(PA[n] / M, 1), py(mean(PY[n]))) for n in FIG}
    assert all(PN[n] > 100 for n in FIG)
    for a in FIG:
        for b in FIG:
            if a < b:
                assert ((pos[a][0] - pos[b][0]) ** 2 + (pos[a][1] - pos[b][1]) ** 2) ** 0.5 >= 9, (a, b)
    PGS.append(page("전북 블록에서 가장 많이 막은 선수", [
        art([
            f"수비 행동을 가장 많이 한 전북 선수는 센터백 {zw}다. {PN[zw]}번이다. 그 가운데 {PZ[zw][0]}번이 자기 진영 3분의 1, {PZ[zw][1]}번이 가운데 3분의 1, {PZ[zw][2]}번이 상대 진영 3분의 1이었다. 가운데 3분의 1의 {PZ[zw][1]}번도 팀에서 가장 많다. 블록의 맨 뒷줄에 서면서 앞으로 나와 막는 일도 많았다는 뜻이다.",
            f"다른 센터백 {km}이 {PN[km]}번으로 바로 뒤다. 두 선수의 평균 높이는 {f1(PA[zw])}m와 {f1(PA[km])}m로, 블록의 맨 뒷줄답게 팀에서 가장 낮은 편이다.",
            f"뛴 시간을 고려하면 {ob}이 앞선다. 1,000분 넘게 뛴 선수 가운데 90분마다 {f1(P90[ob])}번으로 가장 잦다({PN[ob]}번, {MIN[ob]:,}분). 8월에 팀을 떠나기 전까지 수비 바로 앞, 6번 자리를 지킨 미드필더다(1편, 8편).",
            f"블록의 맨 앞에서 막은 선수는 {lsw}다. 1,000분 넘게 뛴 선수 가운데 수비 행동의 평균 높이가 {f1(PA[lsw])}m로 가장 높다. 상대 진영 3분의 1에서 한 수비 행동 {OPP3[lsw]}번은 강상윤과 함께 팀에서 가장 많다.",
            f"그래서 이 일을 가장 많이 한 선수로 {zw}를 꼽았다. 기준은 편집부가 센 수비 행동의 횟수다.",
        ], span=12, title=f"{zw}, 수비 행동 {PN[zw]}번"),
        cut(zw, f"{PN[zw]}", ["수비 행동 팀 1위", f"가운데 3분의 1에서도 {PZ[zw][1]}번 1위"], span=4),
        cut(ob, f1(P90[ob]), ["90분당 수비 행동 팀 1위", f"1,000분 이상 · {MIN[ob]:,}분"], span=4),
        cut(lsw, f1(PA[lsw]), [f"수비 행동 평균 높이 {f1(PA[lsw])}m", "팀 1위 · 1,000분 이상"], span=4),
        table("2026 전북 수비 행동이 많은 선수 (편집부 계산)", [
            (n, f"{PN[n]}번 · 평균 {f1(PA[n])}m · 자기 진영 {PZ[n][0]} / 가운데 {PZ[n][1]} / 상대 진영 {PZ[n][2]}" + (f" · 90분당 {f1(P90[n])}번" if n in P90 else ""))
            for n in TOP[:8]
        ], span=7, caption=f"구역은 경기장 길이를 셋으로 나눈 3분의 1 지역. 90분당은 K리그 데이터포털의 출전 시간으로 나눴고, 1,000분 이상 뛴 선수만 적었다. {RULE}. {NOTE}"),
        vp("수비 행동의 평균 자리",
           f"수비 행동이 100번 넘는 선수 가운데 사진이 서로 겹치지 않는 일곱 명을 그 행동의 평균 자리(앞뒤·좌우)에 세웠다. 아래가 전북 골문이다. 실제로 그 자리에 서 있었다는 뜻은 아니고, 막은 곳의 평균이다. 금색 {zw}가 수비 행동 1위. {NOTE}",
           players=GK + [pl(pos[n][0], pos[n][1], str(E.PLAYERS[n][1]), "hot" if n == zw else None, n=n, image=img(n)) for n in FIG],
           anim=False, span=5),
    ], teaser=f"{zw}, 수비 행동 {PN[zw]}번"))

    # ---------- 9면 중계 ----------
    PGS.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "블록이 들어간 말", [
            it("수비", "\"전북이 내려섰습니다\"", "블록을 자기 골문 쪽으로 낮췄다는 뜻이다. 로우 블록에 가까워졌다는 말이다(1면)."),
            it("수비", "\"두 줄 수비가 단단해요\"", "수비수 넷과 미드필더 넷이 줄을 지키며 줄 사이를 좁게 유지한다는 뜻이다(5면)."),
            it("수비", "\"라인 사이 간격이 벌어졌어요\"", "수비수 줄과 미드필더 줄 사이가 멀어져 상대가 그 틈에서 공을 받을 수 있게 됐다는 말이다(5면)."),
            it("수비", "\"블록을 올렸습니다\"", "팀 전체가 앞으로 올라가 더 높은 곳에서 맞선다는 뜻이다. 하이 블록과 전방 압박(4편)으로 가는 말이다."),
            it("수비", "\"버스를 세웠네요\"", "상대가 아주 깊이 내려앉아 골문 앞을 막는다는 말이다. 꼬집는 뜻이 담겨 있다(2면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 블록을 볼 때", [
            "첫째, 상대 센터백이 공을 잡았을 때 전북 공격수가 어디에 서 있는지 본다. 하프라인 근처면 미들 블록, 상대 박스 가까이 달려들면 하이 블록, 우리 진영까지 내려와 있으면 로우 블록에 가깝다.",
            "둘째, 줄과 줄 사이를 본다. 잉글랜드축구협회 부트룸은 로우 블록을 이해하는 질문으로 '뒷줄과 앞줄 사이 거리는 얼마인가', '줄과 줄 사이 거리는 얼마인가'를 들었다.",
            "셋째, 공이 측면으로 갈 때 블록 전체가 함께 옮겨 가는지 본다(5면).",
            "넷째, 골이 들어간 뒤를 본다. 7면에서 본 대로 전북은 앞설 때 더 낮은 곳에서 막았다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 블록 수비로 이름난 선수와 시즌을 고르려 했다. 그러나 누가 어디에서 막았는지는 위치가 남은 기록이 있어야 알 수 있고, 편집부가 가진 그런 기록은 2026 시즌뿐이다. 구단·연맹 자료나 기사로 확인한 것도 없었다.",
            "확인되지 않은 것을 적을 수는 없어 이번에는 비워 둔다. 두 줄을 단단히 세워 리드를 지켜 내던 전북의 경기나 선수가 떠오른다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="블록이 들어간 말"))

    # ---------- 10면 정리 ----------
    PGS.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("수비 블록", "공이 없는 팀이 줄을 맞춰 만드는 덩어리"),
            ("로우 블록", "선수 대부분 또는 모두를 자기 진영 3분의 1 깊은 곳에 둔다. 뒤 공간과 줄 사이 공간을 줄인다(코치스 보이스, FIFA)"),
            ("미들 블록", "가운데 3분의 1을 지킨다. 상대를 측면으로 몬다(코치스 보이스, 잉글랜드축구협회)"),
            ("하이 블록", "훨씬 앞에서 맞선다. 골문 가까이에서 되찾을 수 있지만 몸의 부담이 크다(코치스 보이스)"),
            ("두 줄 수비", "4명씩 두 줄. 좁히고, 공 쪽으로 함께 움직이고, 함부로 달려들지 않는다(FIFA)"),
            ("2026 전북", f"수비 행동 {J['n']:,}번, 평균 높이 {f1(ja)}m(상대 팀 {f1(oa)}m). 앞설 때 {f1(jl)}m, 뒤질 때 {f1(jt)}m"),
            ("가장 많이 막은 선수", f"{zw} {PN[zw]}번 · 90분당 1위 {ob} {f1(P90[ob])}번 · 가장 높은 곳에서 막은 선수 {lsw} {f1(PA[lsw])}m"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "수비 블록 퀴즈", "items": [
            {"title": "코치스 보이스가 '경기장의 가운데 3분의 1을 지키는 데 초점을 둔' 전략이라고 설명한 블록은?", "text": "미들 블록"},
            {"title": "수비수 넷과 미드필더 넷이 두 줄로 서는 4-4-2 수비를 중계에서는 무엇이라고 부르나?", "text": "두 줄 수비"},
            {"title": "2026 전북의 수비 행동 평균 높이는 앞설 때와 뒤질 때 어느 쪽이 더 낮았나?", "text": f"앞설 때 ({f1(jl)}m, 뒤질 때는 {f1(jt)}m. 편집부 계산)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '세트피스'다.",
            "4편 '전방 압박', 11편 '역습과 전환'을 함께 읽으면 이번 편의 블록 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PGS


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 공이 없는 열 명의 모양",
        "summary": "로우 블록, 미들 블록, 하이 블록이 무엇인지, 두 줄 수비는 어떻게 서고 움직이는지, 높이마다 무엇을 얻고 내주는지 그림으로 풀었다. 2026 전북과 상대 팀의 수비 행동이 경기장 어느 높이에서 나왔는지 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "공이 없을 때 열 명은 어디에 서나"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 수비 블록", "tagline": "THE DEFENSIVE BLOCK"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_12"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
