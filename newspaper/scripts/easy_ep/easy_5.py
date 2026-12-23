"""칼럼 '알고 보면 쉬운 축구' 5편 '오프사이드'를 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_5.py special/easy-5.json
    python scripts/bento_tools.py check special/easy-5.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 기준:
- 오프사이드: 부가기록의 오프사이드(TYPE_CD 'FO', TYPE_DETAIL_CD 'OFS'). 기록된 선수가 오프사이드에 걸린 선수다.
  전북 선수의 기록 = 전북이 걸린 횟수, 상대 선수의 기록 = 전북이 상대를 건 횟수.
- 전북이 걸린 횟수는 K리그 데이터포털 선수별 시즌 합계(오프사이드 칸)와 같은지 assert로 확인한다.
- 리그 12팀의 걸린 횟수는 데이터포털 선수별 기록을 팀마다 더했다('합계' 줄은 칸이 달라 쓰지 않는다).
- 좌표는 각 팀의 공격 방향으로 돌렸다(x 0 = 자기 골문, 100 = 상대 골문). 다섯 줄은 2편과 같은 기준(easy_tools.lane).
- 직전 패스: 오프사이드 기록 앞 5초 안(같은 하프)에서 같은 팀의 다른 선수가 한 마지막 패스 기록(TYPE_CD 'PS').
  앞에서 못 찾으면 같은 초에 기록된 같은 팀 다른 선수의 패스를 쓴다. 그래도 없으면 '못 찾음'으로 둔다.
  길이는 105m × 68m 경기장으로 바꿔 쟀다.
- 9월 9일 강원 원정은 전반 기록만 남아 있다. 그대로 센다.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events, lane

NP = Path(__file__).resolve().parents[2]
PUB = "2026-12-26"
SEQ, LABEL, PART = 5, "5편", "오프사이드"
TITLE = "오프사이드가 대체 뭔데?"

E.PLAYERS.update({"이영재": ("20150104", 28), "모따": ("20230224", 99), "김태현": ("20180185", 77)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "국제축구평의회 경기 규칙 11조": "https://www.theifab.com/laws/latest/offside/",
    "국제축구평의회 역사": "https://www.theifab.com/history/",
    "국제축구평의회 (2018.03.03)": "https://theifab.com/news/historic-step-for-greater-fairness-in-football",
    "FIFA (2022.07.01)": "https://inside.fifa.com/en/technical/media-releases/semi-automated-offside-technology-to-be-used-at-fifa-world-cup-2022-tm",
    "프리미어리그 공식 홈페이지 (2025.04.01)": "https://www.premierleague.com/en/news/4273447",
    "코치스 보이스 (2020.12.22)": "https://learning.coachesvoice.com/?p=37534",
    "UEFA 공식 홈페이지 (밀란 1988-90)": "https://www.uefa.com/uefachampionsleague/news/0253-0d7ff547ca01-af062fb1225f-1000--the-greatest-teams-of-all-time-ac-milan-1988-90/",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
LANES = ["L윙", "L하프", "중앙", "R하프", "R윙"]
LY = {"L윙": 6.5, "L하프": 18.2, "중앙": 32, "R하프": 45.8, "R윙": 57.5}  # 다섯 줄의 가운데(그림 y)


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True, lanes=None, lane_from=0):
    """세로 경기장 그림."""
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": list(players)}
    if lanes:
        b["lanes"], b["lane_from"] = lanes, lane_from
    arrows = list(arrows)
    for n in notes:  # line()이 만든 글자는 그 높이에 가로줄(옅은 선 두 개)을 함께 긋는다
        if len(n) == 6 and n[5] == "LINE":
            arrows = [(n[0] + 3, 32, n[0] + 3, 0.5, "mv"), (n[0] + 3, 32, n[0] + 3, 63.5, "mv")] + arrows
    if notes:
        b["notes"] = [dict(zip(("x", "y", "t", "s", "big"), n[:5])) for n in notes]
    if arrows:
        b["arrows"] = [{"x1": a[0], "y1": a[1], "x2": a[2], "y2": a[3], "s": a[4] if len(a) > 4 else "hot"} for a in arrows]
    return b


def pl(x, y, t="", s=None, n=None, image=None, fx=None, fy=None):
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
    return p


def opp(x, y):
    return {"x": x, "y": y, "s": "opp"}


def line(x, text="오프사이드 선", ly=56):
    """수비 라인 높이 x에 가로줄을 긋고, 줄 바로 아래(ly 자리)에 이름을 적는다."""
    return (x - 3, ly, text, "", None, "LINE")


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{E.NAME} · {tab}", "blocks": blocks}


def pct(a, b):
    return 100 * a / b if b else 0.0


# ---------------------------------------------------------------- 숫자
T1, T2 = 100 / 3, 200 / 3


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


def tsec(e):
    return e["MIN_TIME"] * 60 + e["SEC_TIME"]


def count():
    EV = list(events())
    assert len({e["GAME_ID"] for e in EV}) == 38
    byg = defaultdict(list)
    for e in EV:
        byg[e["GAME_ID"]].append(e)
    rows = []  # (오프사이드, 직전 패스 또는 None)
    for g, ev in byg.items():
        ev.sort(key=lambda e: (e["PERIOD_ID"], tsec(e)))
        for i, e in enumerate(ev):
            if not (e["kind"] == "FO" and e["detail"] == "OFS"):
                continue
            pas = None
            for o in reversed(ev[:i]):
                if o["PERIOD_ID"] != e["PERIOD_ID"] or tsec(e) - tsec(o) > 5:
                    break
                if o["us"] == e["us"] and o["kind"] == "PS" and o["PLAYER_ID"] != e["PLAYER_ID"]:
                    pas = o
                    break
            if pas is None:
                for o in ev[i + 1:]:
                    if o["PERIOD_ID"] != e["PERIOD_ID"] or tsec(o) != tsec(e):
                        break
                    if o["us"] == e["us"] and o["kind"] == "PS" and o["PLAYER_ID"] != e["PLAYER_ID"]:
                        pas = o
                        break
            rows.append((e, pas))
    R = {}
    for us in (True, False):
        k = "jb" if us else "op"
        rr = [(e, p) for e, p in rows if e["us"] == us]
        ps = [p for e, p in rr if p]
        L = [math.hypot((p["ex"] - p["x"]) * 1.05, (p["ey"] - p["y"]) * 0.68) for p in ps if p["ex"] is not None and p["ey"] is not None]
        lanes = Counter(lane(e["y"]) for e, p in rr)
        thirds = Counter(third(p["x"]) for p in ps)
        half = Counter(e["PERIOD_ID"] for e, p in rr)
        r = {"n": len(rr), "pm": len(rr) / 38, "lanes": {l: lanes[l] for l in LANES}, "half": half,
             "x": mean(e["x"] for e, p in rr), "final": sum(1 for e, p in rr if third(e["x"]) == 2),
             "found": len(ps), "pthird": {t: thirds[t] for t in range(3)},
             "fk": sum(1 for p in ps if p["TYPE_DETAIL_CD2"] == "FK"),
             "nlen": len(L), "long30": sum(1 for v in L if v >= 30),
             "caught": Counter(e["name"] for e, p in rr), "passer": Counter(p["name"] for p in ps),
             "bymatch": Counter(e["match"]["game_id"] for e, p in rr)}
        assert sum(r["lanes"].values()) == r["n"] and sum(r["pthird"].values()) == r["found"]
        assert sum(r["caught"].values()) == r["n"] and sum(r["passer"].values()) == r["found"]
        assert half[1] + half[2] == r["n"]
        R[k] = r
    # 데이터포털 선수별 시즌 합계
    d = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
    c = d["columns"]
    team, mins, ofs = Counter(), {}, Counter()
    for row in d["rows"]:
        if row[c["season"]] == "합계":  # 팀 합계 줄은 칸 순서가 달라 쓰지 않는다
            continue
        v = int(str(row[c["offsides"]]).replace(",", ""))
        team[row[c["team"]]] += v
        if row[c["team"]] == "전북":
            mins[row[c["name"]]] = int(str(row[c["minutes"]]).replace(",", ""))
            ofs[row[c["name"]]] += v
    assert len(team) == 12
    assert team["전북"] == R["jb"]["n"], (team["전북"], R["jb"]["n"])  # 부가기록 = 포털
    for n, v in R["jb"]["caught"].items():
        assert ofs[n] == v, (n, ofs[n], v)
    R["team"] = team
    R["mins"] = mins
    idx = {m["game_id"]: m for m in json.loads((NP.parent / "c_report" / "data" / "index.json").read_text(encoding="utf-8"))["matches"]}
    R["idx"] = idx
    return R


R = count()
JB, OP = R["jb"], R["op"]
TEAM = R["team"]
RANK = sorted(TEAM.items(), key=lambda t: -t[1])
LG_AVG = sum(TEAM.values()) / 12
CAUGHT = JB["caught"].most_common()
PASSER = JB["passer"].most_common()
M = R["mins"]
P90 = {n: v / M[n] * 90 for n, v in CAUGHT if M.get(n)}
JB_TOP_G, JB_TOP_N = JB["bymatch"].most_common(1)[0]
OP_TOP_G, OP_TOP_N = OP["bymatch"].most_common(1)[0]
MJ, MO = R["idx"][JB_TOP_G], R["idx"][OP_TOP_G]

# 본문에 쓰는 핵심 숫자 확인
assert JB["n"] == 54 and OP["n"] == 47
assert [n for n, _ in RANK].index("전북") == 5 and RANK[0] == ("강원", 80) and RANK[-1] == ("부천", 41)
assert round(LG_AVG, 1) == 55.7 and OP["n"] < LG_AVG
assert CAUGHT[:3] == [("티아고", 11), ("이동준", 10), ("모따", 6)]
assert round(P90["티아고"], 2) == 0.57
assert PASSER[0] == ("김진규", 11) and {n for n, _ in PASSER[1:3]} == {"김태환", "김태현"} and PASSER[1][1] == PASSER[2][1] == 5 > PASSER[3][1]
assert JB["lanes"]["중앙"] == 26 and JB["half"][1] == 25 and JB["half"][2] == 29
assert JB["found"] == 51 and OP["found"] == 44 and JB["fk"] == 2 and OP["fk"] == 8
assert JB["long30"] == 12 and OP["long30"] == 17 and JB["nlen"] == 51 and OP["nlen"] == 44
assert (JB_TOP_N, MJ["date"], MJ["home"]) == (5, "2026-07-18", "인천")
assert (OP_TOP_N, MO["date"], MO["away"]) == (6, "2026-08-22", "울산")


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


def res(m):
    """경기 결과를 전북 쪽에서. 예: '0-1 패'"""
    h, a = map(int, m["score"].split(":"))
    us, them = (h, a) if m["home"] == "전북" else (a, h)
    return f"{us}-{them} " + ("승" if us > them else "패" if us < them else "무")


def py(lname):
    return LY[lname]


# ---------------------------------------------------------------- 지면
SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북·리그 12팀 오프사이드 기록, 선수 출전 시간", "K리그 데이터포털"),
    ("오프사이드 위치·반칙·예외·벌칙(경기 규칙 11조)", "국제축구평의회 경기 규칙 11조"),
    ("1863년 첫 통일 규칙, 1925년 '세 명에서 두 명으로'", "국제축구평의회 역사"),
    ("VAR 승인(제132차 연차 총회)", "국제축구평의회 (2018.03.03)"),
    ("반자동 오프사이드 판독의 카메라·데이터·결정 방식", "FIFA (2022.07.01)"),
    ("프리미어리그 반자동 오프사이드 판독 도입", "프리미어리그 공식 홈페이지 (2025.04.01)"),
    ("사키의 밀란과 바레시의 수비 라인", "코치스 보이스 (2020.12.22)"),
    ("밀란(1988~90)의 높은 수비 라인과 오프사이드 트랩", "UEFA 공식 홈페이지 (밀란 1988-90)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    rank_jb = [n for n, _ in RANK].index("전북") + 1
    jl, ol = JB["lanes"], OP["lanes"]
    ty, ld, mt = CAUGHT[0], CAUGHT[1], CAUGHT[2]
    kjk = PASSER[0]
    right_jb = jl["R하프"] + jl["R윙"]
    left_jb = jl["L하프"] + jl["L윙"]

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:Tiago Orobó:250702",
         "kicker": f"칼럼 {LABEL} · 깃발이 올라가는 순간", "title": TITLE,
         "dek": "골망이 흔들렸는데 부심의 깃발이 올라간다. 축구에서 가장 많이 묻는 규칙을 그림으로 푼다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 티아고. 2026 시즌 전북에서 오프사이드에 가장 많이 걸린 선수다({ty[1]}번, 8면)"},
        art([
            "김진규가 고개를 든다. 상대 수비 뒤로 공을 띄운다. 티아고가 수비수 사이로 뛰어들어 공을 받는다. 골키퍼와 일대일, 슈팅, 골망이 흔들린다. 관중석이 일어선다. 그런데 부심이 깃발을 들고 서 있다. 해설자가 말한다. \"아, 오프사이드입니다. 반 발 빨랐어요.\"",
            "오프사이드는 공격수가 상대 수비보다 앞에서 기다리다가 공을 받는 것을 막는 규칙이다. 공격수가 상대 골문 앞에 미리 서 있다가 공만 받아 넣는다면 축구는 아주 다른 경기가 된다.",
            "뜻은 단순하지만 따질 것이 많다. 몸의 어느 부분을 보는지, 언제를 기준으로 보는지, 그 자리에 있기만 해도 반칙인지가 다 정해져 있다.",
            "이 칼럼은 경기 규칙의 문장을 하나씩 그림으로 옮긴다. 수비가 오프사이드를 무기로 쓰는 '오프사이드 트랩'과 카메라로 선을 긋는 반자동 판독도 본다. 뒤쪽에서는 2026 시즌 전북이 몇 번 걸렸고 상대를 몇 번 걸었는지 직접 세어 봤다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("오프사이드를 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 회색 상대 수비 가운데 골키퍼 다음으로 뒤에 있는 선수의 높이에 선이 생긴다. 패스가 나가는 순간 티아고(금색)는 그 선보다 앞에 있어 오프사이드, 이동준은 선과 같은 높이라 괜찮다",
           players=[opp(97, 32), opp(78, 12), opp(80, 26), opp(80, 40), opp(78, 54),
                    pl(87, 44, "9", "hot", n="티아고", image=img("티아고")),
                    pl(80, 12, "7", n="이동준", image=img("이동준"), fx=72, fy=8),
                    pl(58, 30, "97", "sub", n="김진규", image=img("김진규"))],
           arrows=[(60, 32, 85, 43)], notes=[line(80), (91, 56, "앞서 있다", "hot")], span=7),
        table("30초 요약", [
            ("뜻", "패스가 나가는 순간 상대 진영에서, 공과 뒤에서 둘째 상대보다 상대 골라인에 가까이 있던 선수가 공에 관여하면 반칙"),
            ("보는 몸", "머리, 몸통, 발. 손과 팔은 보지 않는다"),
            ("같은 높이", "뒤에서 둘째 상대와 같은 높이면 괜찮다"),
            ("예외", "골킥, 스로인, 코너킥을 바로 받으면 오프사이드가 아니다"),
            ("벌칙", "상대의 간접 프리킥"),
            ("2026 전북", f"{JB['n']}번 걸렸고, 상대를 {OP['n']}번 걸었다"),
        ], span=5, caption="국제축구평의회(IFAB) 경기 규칙 11조를 쉬운 말로 줄였다(2~3면)"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("규칙은 무엇을 보나", [
        art([
            "오프사이드는 경기 규칙 17개 조항 가운데 11조다. 규칙을 만드는 국제축구평의회(IFAB)의 문장은 이렇게 시작한다. '오프사이드 위치에 있는 것 자체는 반칙이 아니다.' 먼저 '오프사이드 위치'가 무엇인지 알아야 한다.",
            "세 가지가 모두 맞으면 오프사이드 위치다. 첫째, 상대 진영에 있다(하프라인 위는 상대 진영으로 치지 않는다). 둘째, 공보다 상대 골라인에 가깝다. 셋째, 뒤에서 둘째 상대보다 상대 골라인에 가깝다. 보통 맨 뒤에 상대 골키퍼가 있으니, 셋째는 '가장 뒤에 있는 상대 수비수보다 앞'이라는 뜻이 된다.",
            "몸은 머리, 몸통, 발을 본다. 손과 팔은 보지 않는다(골키퍼도 같다). 팔이 어디서 시작하는지도 정해 뒀다. 겨드랑이 맨 아래까지가 팔이다. 그래서 어깨는 본다.",
            "같은 높이는 괜찮다. 뒤에서 둘째 상대, 또는 마지막 두 상대와 나란히 서 있으면 오프사이드 위치가 아니다. 중계에서 '반 발' '어깨 하나'를 따지는 까닭이 여기에 있다.",
        ], span=7, title="오프사이드 위치의 세 조건"),
        vp("① 상대 진영에서, 선보다 앞",
           "회색 수비 넷 가운데 가장 뒤의 수비수 높이에 선이 생긴다. 금색 선수는 그 선과 공보다 앞에 있다. 오프사이드 위치다",
           players=[opp(97, 32), opp(76, 14), opp(78, 28), opp(76, 42), opp(78, 54), pl(86, 36, "9", "hot"), pl(60, 30, "8", "sub")],
           notes=[line(78), (92, 52, "위치 O", "hot")], span=5, rule=False),
        vp("② 같은 높이면 괜찮다",
           "공격수가 마지막 수비수와 나란히 섰다. 오프사이드 위치가 아니다. 몸 가운데 한 군데라도 선을 넘으면 그때부터 오프사이드 위치다",
           players=[opp(97, 32), opp(78, 22), opp(78, 44), pl(78, 33, "9", "hot"), pl(58, 30, "8", "sub")],
           notes=[line(78, "같은 높이"), (88, 50, "위치 X", "")], span=4),
        vp("③ 우리 진영에서는 없다",
           "하프라인보다 아래, 우리 진영에 있는 공격수는 상대 수비보다 앞에 있어도 오프사이드 위치가 아니다",
           players=[opp(56, 20), opp(56, 44), pl(47, 32, "9", "hot"), pl(30, 30, "6", "sub")],
           notes=[(50, 56, "하프라인", ""), (40, 50, "위치 X", "")], span=4),
        vp("④ 공보다 뒤에 있으면",
           "공을 가진 동료보다 뒤(우리 골문 쪽)에 있는 선수도 오프사이드 위치가 아니다. 뒤로 내준 공은 받아도 된다",
           players=[opp(97, 32), opp(80, 22), opp(80, 44), pl(88, 30, "10", "sub"), pl(82, 46, "9", "hot")],
           arrows=[(88, 31, 83, 44)], notes=[(70, 32, "뒤로 내주면 괜찮다", "")], span=4),
        {"type": "timeline", "span": 6, "rule_top": True, "kicker": "말의 유래", "title": "150년 넘게 고쳐 온 규칙", "items": [
            {"date": "1863", "title": "첫 통일 규칙", "text": "국제축구평의회는 처음으로 모두가 함께 쓰는 축구 규칙이 1863년 잉글랜드에서 만들어졌다고 적는다.", "source_name": "국제축구평의회 역사", "source_url": U["국제축구평의회 역사"]},
            {"date": "1925", "title": "세 명에서 두 명으로", "text": "온사이드가 되려면 공격수와 골라인 사이에 있어야 하는 상대 수가 셋에서 둘로 줄었다.", "source_name": "국제축구평의회 역사", "source_url": U["국제축구평의회 역사"]},
            {"date": "1987~1991", "title": "트랩을 무기로", "text": "사키 감독의 밀란이 수비 라인을 높이 올리고 오프사이드 규칙을 공격의 도구로 썼다(4면).", "source_name": "코치스 보이스 (2020.12.22)", "source_url": U["코치스 보이스 (2020.12.22)"]},
            {"date": "2018.03.03", "title": "비디오 판독", "text": "국제축구평의회 제132차 연차 총회가 비디오 보조 심판(VAR)을 만장일치로 승인했다.", "source_name": "국제축구평의회 (2018.03.03)", "source_url": U["국제축구평의회 (2018.03.03)"]},
            {"date": "2022", "title": "반자동 판독", "text": "FIFA가 카타르 월드컵에 반자동 오프사이드 판독을 쓴다고 발표했다(6면).", "source_name": "FIFA (2022.07.01)", "source_url": U["FIFA (2022.07.01)"]},
        ]},
        box("헷갈리는 말", "오프사이드 위치, 오프사이드 반칙, 예외", [
            "오프사이드 위치는 자리 이야기다. 그 자리에 서 있기만 하면 반칙이 아니다.",
            "오프사이드 반칙은 그 자리에 있던 선수가 플레이에 관여했을 때다(3면). 그래서 부심이 깃발을 늦게 드는 일이 많다. 누가 공에 관여하는지 보고 든다.",
            "골킥, 스로인, 코너킥을 바로 받은 선수는 오프사이드가 아니다. 반칙이 되면 상대가 반칙한 자리에서 간접 프리킥을 찬다.",
        ], span=6),
    ], teaser="오프사이드 위치의 세 조건"))

    # ---------- 3면 언제, 관여 ----------
    PG.append(page("언제를 보고, 무엇을 하면 반칙인가", [
        art([
            "기준이 되는 때는 '동료가 공을 차는 순간'이다. 경기 규칙은 동료가 공을 플레이하거나 건드린 첫 접촉 순간을 보라고 적는다. 공을 받는 순간이 아니다.",
            "그래서 이런 일이 생긴다. 패스가 나갈 때 수비와 같은 높이에 있던 공격수가 전력으로 뛰어 수비 뒤에서 공을 받는다. 받을 때는 수비보다 한참 앞이지만 오프사이드가 아니다. 반대로 패스가 나갈 때 반 발 앞에 있었다면, 뒤로 물러서서 받아도 오프사이드다.",
            "오프사이드 위치에 있던 선수가 반칙이 되는 것은 '관여'했을 때다. 경기 규칙은 세 가지를 든다. 동료가 준 공을 플레이하거나 건드리는 것(플레이 방해), 상대 시야를 가리거나 공을 두고 다투는 등 상대를 방해하는 것(상대 방해), 골대·크로스바·심판·상대에 맞고 나온 공이나 상대 골키퍼가 막아 낸 공을 플레이하는 것(이득)이다.",
            "다만 상대가 일부러 플레이한 공을 받으면 이득으로 보지 않는다. 상대 수비가 공을 걷어 내려다 잘못 찬 공이 그렇다. 상대 골키퍼가 일부러 막아 낸 공은 여기서 빠진다. 그 공을 받으면 오프사이드다.",
        ], span=12, title="차는 순간을 본다"),
        vp("차는 순간에는 괜찮았다",
           "점선이 공격수가 뛴 길이다. 패스가 나갈 때(점선 시작) 수비와 같은 높이였다. 받을 때는 수비보다 앞이지만 오프사이드가 아니다",
           players=[opp(97, 32), opp(76, 18), opp(76, 44), pl(90, 30, "9", "hot", fx=76, fy=31), pl(56, 30, "8", "sub")],
           arrows=[(58, 30, 88, 30)], notes=[line(76, "차는 순간"), (84, 52, "온사이드", "hot")], span=4),
        vp("상대 방해",
           "공을 건드리지 않아도, 골키퍼 눈앞에 서서 슈팅을 가리면 반칙이다. 금색 선수가 오프사이드 위치에서 골키퍼 시야를 막았다",
           players=[opp(97, 32), opp(80, 20), opp(80, 46), pl(92, 32, "9", "hot"), pl(72, 40, "10", "sub")],
           arrows=[(72, 40, 96, 34)], notes=[(88, 52, "시야를 가림", "hot")], span=4),
        vp("맞고 나온 공",
           "슈팅이 골대에 맞고 나왔다. 슈팅 순간 오프사이드 위치에 있던 금색 선수가 그 공을 차 넣으면 오프사이드다",
           players=[opp(97, 32), opp(84, 22), opp(84, 44), pl(90, 46, "9", "hot"), pl(74, 28, "10", "sub")],
           arrows=[(74, 28, 99, 36), (99, 36, 92, 44, "mv")], notes=[(80, 56, "이득", "hot")], span=4),
    ], teaser="차는 순간을 본다"))

    # ---------- 4면 오프사이드 트랩 ----------
    PG.append(page("오프사이드 트랩과 수비 라인", [
        art([
            "오프사이드는 수비가 쓰는 무기도 된다. 수비수들이 패스가 나가기 직전에 함께 앞으로 한 걸음 올라서면, 뒤에 있던 공격수가 순식간에 오프사이드 위치에 놓인다. 이것이 오프사이드 트랩이다. 트랩은 덫이라는 뜻이다.",
            "가장 이름난 예가 1987년부터 1991년까지 아리고 사키 감독이 이끈 밀란이다. 코치스 보이스는 이 팀이 수비 라인을 골문에서 멀리, 높이 세웠고 수비 리더 프랑코 바레시가 지시하면 수비 줄 전체가 한 몸처럼 올라섰다고 쓴다. 같은 글은 오프사이드 규칙이 '만들어 가는 도구'가 됐다고 표현한다.",
            "UEFA 공식 홈페이지도 사키의 팀이 4-4-2와 지역 방어를 썼고, 높은 수비 라인과 효율적인 오프사이드 트랩으로 서두르는 데 익숙하지 않던 상대를 계속 몰아붙였다고 쓴다. 밀란은 1980년대 말과 1990년대 초 유러피언컵(지금의 챔피언스리그)을 연달아 들었다.",
            "트랩의 값은 크다. 수비 넷이 한 줄로 올라서야 하는데 한 명만 늦어도 선은 그 선수의 높이에 생긴다. 공격수는 온사이드가 되고, 수비 뒤에는 넓은 땅이 비어 있다. 4편 전방 압박의 약점과 같은 이야기다.",
        ], span=12, title="수비가 다 함께 한 걸음"),
        vp("트랩이 걸리면",
           "패스 직전 수비 넷(회색)이 함께 올라섰다(점선). 가만히 있던 금색 공격수가 순식간에 오프사이드 위치에 놓였다",
           players=[{"x": 72, "y": 12, "s": "opp", "fx": 80, "fy": 12}, {"x": 72, "y": 26, "s": "opp", "fx": 80, "fy": 26},
                    {"x": 72, "y": 40, "s": "opp", "fx": 80, "fy": 40}, {"x": 72, "y": 54, "s": "opp", "fx": 80, "fy": 54},
                    opp(96, 32), pl(78, 33, "9", "hot"), pl(52, 30, "8", "sub")],
           notes=[line(72), (86, 50, "덫에 걸림", "hot")], span=6),
        vp("한 명이 늦으면",
           "세 명은 올라섰는데 오른쪽 수비 한 명이 뒤에 남았다. 선은 그 선수 높이에 생긴다. 공격수는 온사이드로 수비 뒤를 파고든다",
           players=[opp(72, 12), opp(72, 26), opp(72, 40), opp(82, 54),
                    opp(96, 32), pl(90, 46, "9", "hot", fx=80, fy=44), pl(52, 30, "8", "sub")],
           arrows=[(54, 32, 88, 44)], notes=[line(82, "늦은 수비의 선", ly=30), (64, 54, "뒤가 빈다", "")], span=6),
        lst("세계의 대표", "오프사이드 트랩으로 이름난 팀과 선수", [
            it("이탈리아 · 1987~1991", "사키의 밀란", "높은 수비 라인과 오프사이드 트랩. 4-4-2와 지역 방어.", "UEFA 공식 홈페이지 (밀란 1988-90)"),
            it("이탈리아 · 수비수", "프랑코 바레시", "사키 밀란의 수비 리더. 그의 지시에 수비 줄이 한 몸처럼 올라섰다.", "코치스 보이스 (2020.12.22)"),
        ], span=12, caption="대표는 편집부가 골랐다. 오프사이드 트랩을 상징하는 팀과 선수를 골랐다. 자유 라이선스 얼굴 사진을 이번에 확인하지 못해 사진은 넣지 않았다"),
    ], teaser="수비가 다 함께 한 걸음"))

    # ---------- 5면 공격수는 어떻게 ----------
    PG.append(page("공격수는 선 위에서 산다", [
        art([
            "공격수에게 오프사이드 선은 피해야 할 벽이자 노려야 할 출발선이다. 규칙이 '차는 순간'을 보기 때문에, 그 순간에만 선 뒤에 있으면 된다. 그다음에는 얼마든지 앞으로 달려도 된다.",
            "그래서 좋은 침투는 두 가지를 동시에 본다. 공을 가진 동료의 발과 마지막 수비수의 위치다. 동료가 공을 차기 직전까지 선 위에 머물다가, 차는 순간 뛰어나간다. 한 박자 빠르면 깃발이 오르고, 한 박자 늦으면 수비가 먼저 공에 닿는다.",
            "옆으로 비스듬히 뛰는 것도 방법이다. 선을 따라 옆으로 움직이면 앞으로 나가지 않고도 수비수 사이 틈을 찾을 수 있다. 그 틈에 공이 들어오는 순간 몸을 돌려 앞으로 뛴다.",
            "패스하는 선수의 몫도 크다. 공격수가 선 위에 있을 때 공을 차야 한다. 같은 침투도 공이 반 박자 늦게 나가면 오프사이드가 된다. 8면에서 전북의 오프사이드 직전 패스를 누가 가장 많이 줬는지 본다.",
        ], span=12, title="한 박자의 싸움"),
        vp("선 위에서 기다린다",
           "동료가 공을 차기 직전까지 공격수(금색)는 수비 줄과 같은 높이에 머문다. 수비가 올라서면 같이 물러나 선을 지킨다",
           players=[opp(97, 32), opp(76, 16), opp(76, 32), opp(76, 48), pl(76, 24, "9", "hot", n="티아고", image=img("티아고"), fx=82, fy=24),
                    pl(56, 40, "97", "sub", n="김진규", image=img("김진규"))],
           notes=[line(76, "선"), (66, 14, "물러난다", "hot")], span=4),
        vp("차는 순간 뛴다",
           "공이 발을 떠나는 순간 공격수가 수비 뒤로 뛰어든다. 이때는 수비보다 앞으로 나가도 된다",
           players=[opp(97, 32), opp(76, 16), opp(76, 32), opp(76, 48), pl(90, 26, "9", "hot", n="티아고", image=img("티아고"), fx=76, fy=24),
                    pl(56, 40, "97", "sub", n="김진규", image=img("김진규"))],
           arrows=[(58, 39, 88, 28)], notes=[line(76, "선")], span=4),
        vp("옆으로 틈을 찾는다",
           "선을 따라 옆으로 움직여 수비수 두 명 사이 틈에 선다. 공이 들어오면 몸을 돌려 앞으로 간다",
           players=[opp(97, 32), opp(76, 14), opp(76, 32), opp(76, 50), pl(75, 41, "7", "hot", n="이동준", image=img("이동준"), fx=75, fy=56),
                    pl(56, 22, "10", "sub")],
           arrows=[(58, 23, 74, 39), (77, 41, 88, 42, "mv")], notes=[line(76, "선", ly=8)], span=4),
    ], teaser="한 박자의 싸움"))

    # ---------- 6면 반자동 판독 ----------
    PG.append(page("카메라가 긋는 선", [
        art([
            "오프사이드는 눈으로 보기 가장 어려운 판정 가운데 하나다. 부심은 공을 차는 발과 수십 m 떨어진 공격수, 수비수를 한순간에 함께 봐야 한다. 그래서 비디오가 들어왔다. 국제축구평의회는 2018년 3월 3일 제132차 연차 총회에서 비디오 보조 심판(VAR)을 승인했다. 골, 페널티킥, 퇴장, 사람을 잘못 본 경우처럼 경기를 바꾸는 명백한 실수를 줄이는 것이 목적이다.",
            "그다음이 반자동 오프사이드 판독이다. FIFA가 2022년 7월 1일 발표한 카타르 월드컵 방식은 이렇다. 경기장 지붕 아래 전용 추적 카메라 12대가 공과 선수마다 몸의 점 29개를 1초에 50번 잡는다. 공 안의 센서는 1초에 500번 위치를 보낸다. 그래서 공을 찬 순간을 아주 정확하게 잡는다.",
            "기계가 혼자 판정하지는 않는다. 오프사이드 위치에 있던 공격수가 공을 받으면 비디오 판독실에 자동 알림이 간다. 비디오 심판이 공을 찬 순간과 자동으로 그어진 선을 확인하고 주심에게 알린다. 피에를루이지 콜리나 FIFA 심판위원장은 같은 발표에서 '경기장 위의 결정은 여전히 주심과 부심의 몫'이라고 말했다. 판정 뒤에는 같은 자료로 만든 3차원 그림이 전광판과 중계 화면에 나온다.",
            "프리미어리그는 2025년 4월 12일(32라운드)부터 반자동 판독을 썼다. 리그 공식 홈페이지는 이 기술이 선수 추적으로 가상의 오프사이드 선을 더 빨리 놓고, 판정을 더 빠르고 고르게 만든다고 설명한다.",
        ], span=7, title="12대의 카메라, 29개의 점"),
        table("반자동 판독 한눈에", [
            ("추적 카메라", "경기장 지붕 아래 12대"),
            ("선수 한 명당", "몸의 점 최대 29개, 1초에 50번"),
            ("공 안 센서", "1초에 500번 위치 전송"),
            ("하는 일", "공을 찬 순간을 잡고 선을 그어 비디오 심판에게 알린다"),
            ("결정", "비디오 심판 확인 → 주심이 최종 결정"),
            ("팬에게", "같은 자료로 만든 3차원 그림"),
        ], span=5, rule=False, caption="FIFA 2022년 7월 1일 발표(카타르 월드컵). 대회마다 장비는 다를 수 있다"),
        vp("선은 어디에 긋나",
           "공을 찬 순간, 공격수의 몸 가운데 상대 골라인에 가장 가까운 곳(손과 팔 제외)과 뒤에서 둘째 수비수의 가장 가까운 곳에 각각 선을 긋는다. 공격수의 선이 앞이면 오프사이드 위치다",
           players=[opp(97, 32), opp(79, 20), opp(79, 46), pl(84, 33, "99", "hot", n="모따", image=img("모따")), pl(56, 28, "10", "sub", n="이승우", image=img("이승우"))],
           arrows=[(58, 29, 81, 32)], notes=[line(84, "공격수의 선", ly=56), line(79, "수비수의 선", ly=8)], span=12),
    ], teaser="12대의 카메라, 29개의 점"))

    # ---------- 7면 2026 전북 ① ----------
    PG.append(page("2026 전북은 몇 번 걸렸나", [
        art([
            f"2026 시즌 전북은 리그 38경기에서 오프사이드에 {JB['n']}번 걸렸다. 경기당 {f1(JB['pm'])}번이다. 같은 38경기에서 상대 팀들은 {OP['n']}번 걸렸다(경기당 {f1(OP['pm'])}번). 전북이 상대를 오프사이드로 잡은 횟수다.",
            f"리그 12팀과 견주면 전북은 많이 걸린 순서로 {rank_jb}위다. 가장 많이 걸린 팀은 {RANK[0][0]}({RANK[0][1]}번), 가장 적은 팀은 {RANK[-1][0]}({RANK[-1][1]}번)이었다. 12팀 평균은 {f1(LG_AVG)}번이다. 전북을 만난 팀들이 걸린 {OP['n']}번은 이 평균보다 적다.",
            "오프사이드가 많다고 나쁜 것만은 아니다. 수비 뒤를 자주 노렸다는 흔적이기도 하다. 반대로 적다면 수비 뒤로 뛰는 일이 적었을 수도 있다. 숫자 하나로 공격의 좋고 나쁨을 말할 수는 없다.",
            f"상대를 건 {OP['n']}번이 수비가 일부러 올라선 트랩이었는지는 이 자료로는 알 수 없다. 부가기록에는 오프사이드에 걸린 선수만 남고, 그 순간 수비 줄이 어디 있었는지는 남지 않는다.",
            f"한 경기에 가장 많이 걸린 날은 {int(MJ['date'][5:7])}월 {int(MJ['date'][8:])}일 {MJ['home']} 원정({JB_TOP_N}번, {res(MJ)})이다. 상대를 가장 많이 건 날은 {int(MO['date'][5:7])}월 {int(MO['date'][8:])}일 {MO['away']}과의 홈 경기({OP_TOP_N}번, {res(MO)})였다.",
        ], span=6, title="걸린 횟수와 건 횟수"),
        {"type": "bars", "span": 6, "rule_top": False, "title": "2026 K리그1 팀별 오프사이드에 걸린 횟수", "items": [
            {"label": n, "value": v, "text": f"{v}번", **({"state": "hot"} if n == "전북" else {})} for n, v in RANK
        ], "caption": f"K리그 데이터포털 선수별 시즌 기록의 오프사이드를 팀마다 더한 편집부 계산(팀마다 38경기). 12팀 평균 {f1(LG_AVG)}번"},
        table("전북과 상대 팀 견주기", [
            ("오프사이드에 걸림", f"전북 {JB['n']}번 · 상대 {OP['n']}번"),
            ("경기당", f"전북 {f1(JB['pm'])}번 · 상대 {f1(OP['pm'])}번"),
            ("전반 / 후반", f"전북 {JB['half'][1]} / {JB['half'][2]} · 상대 {OP['half'][1]} / {OP['half'][2]}"),
            ("직전 패스가 프리킥", f"전북 {JB['fk']}번 · 상대 {OP['fk']}번"),
            ("직전 패스 길이 30m 이상", f"전북 {JB['long30']}번 / {JB['nlen']} · 상대 {OP['long30']}번 / {OP['nlen']}"),
        ], span=12, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. '직전 패스'는 오프사이드 기록 앞 5초 안에 같은 팀 다른 선수가 한 마지막 패스(전북 {JB['found']}번, 상대 {OP['found']}번에서 찾았다). 길이는 105m × 68m 경기장으로 바꿔 쟀다. " + NOTE),
    ], teaser="걸린 횟수와 건 횟수"))

    # ---------- 8면 2026 전북 ② 어디서, 누가 ----------
    ln = {l: jl[l] for l in LANES}
    PG.append(page("어디서, 누가 걸렸나", [
        art([
            f"오프사이드가 기록된 자리를 2편의 다섯 줄로 나눴다. 전북은 {JB['n']}번 가운데 {ln['중앙']}번이 가운데 줄이었다. 오른쪽 두 줄이 {right_jb}번, 왼쪽 두 줄이 {left_jb}번이다. 상대 골문 정면, 가운데 줄에서 가장 자주 깃발이 올랐다.",
            f"선수로는 티아고가 {ty[1]}번으로 가장 많다. 90분마다 {P90['티아고']:.2f}번꼴이다. 이동준({ld[1]}번), 모따({mt[1]}번)가 뒤를 잇는다. 세 명 모두 데이터포털에 공격수(FW)로 올라 있다. 수비 뒤로 가장 많이 뛰는 자리다.",
            f"오프사이드 직전 패스를 가장 많이 준 선수는 김진규다. {kjk[1]}번이다. 1편과 4편에서 만난 전북의 미드필더다. 다음은 김태환, 김태현({PASSER[1][1]}번씩)이다.",
            f"직전 패스가 어디서 나왔는지도 셌다. 직전 패스를 찾은 {JB['found']}번 가운데 우리 진영 3분의 1에서 {JB['pthird'][0]}번, 가운데에서 {JB['pthird'][1]}번, 상대 진영 3분의 1에서 {JB['pthird'][2]}번이다. 우리 진영 깊은 곳에서 나온 패스는 적었고, 대부분 가운데와 상대 진영에서 나온 패스였다.",
        ], span=6, title="가운데 줄의 최전방"),
        vp("전북이 오프사이드에 걸린 줄",
           f"2026 전북이 걸린 {JB['n']}번을 기록된 자리의 다섯 줄로 나눴다. 숫자는 횟수. 줄 경계는 2편과 같다(페널티 박스 옆선, 골 에어리어 옆선). 편집부 계산",
           lanes=["", "", "hot", "", ""], lane_from=50,
           players=[pl(86, 32, "9", "hot", n="티아고", image=img("티아고")), pl(62, 32, "97", "sub", n="김진규", image=img("김진규"))],
           notes=[(74, py(l), str(ln[l]), "hot" if l == "중앙" else "", True) for l in LANES] + [(96, 32, "상대 골문", "")],
           span=6, rule=False),
        cut("티아고", str(ty[1]), ["오프사이드에 걸린 횟수 팀 1위", f"90분당 {P90['티아고']:.2f}번 · {f0(M['티아고'])}분"], span=4),
        cut("이동준", str(ld[1]), ["오프사이드에 걸린 횟수 팀 2위", f"90분당 {P90['이동준']:.2f}번 · {f0(M['이동준'])}분"], span=4),
        cut("김진규", str(kjk[1]), ["오프사이드 직전 패스 팀 1위", "오프사이드 앞 5초 안의 마지막 패스"], span=4),
        table("오프사이드에 걸린 횟수", [
            (n, f"{v}번 · 90분당 {P90[n]:.2f}번 · {f0(M[n])}분") for n, v in CAUGHT[:6]
        ], span=6, caption="K리그 데이터포털 선수별 시즌 기록과 부가기록이 선수마다 같은지 확인했다. 출전 시간도 데이터포털. " + NOTE),
        vp("전북의 오프사이드 지도",
           f"많이 걸린 세 명과 직전 패스를 가장 많이 준 김진규. 이름 옆 숫자가 횟수다. 공격수는 주로 선 자리에, 김진규는 패스하는 자리에 세웠다. 실제 경기 대형은 아니다",
           players=[pl(84, 32, "9", "hot", n=f"티아고 {ty[1]}번", image=img("티아고")),
                    pl(80, 52, "7", "hot", n=f"이동준 {ld[1]}번", image=img("이동준")),
                    pl(80, 12, "99", "hot", n=f"모따 {mt[1]}번", image=img("모따")),
                    pl(56, 32, "97", "sub", n=f"김진규 {kjk[1]}번", image=img("김진규"))],
           arrows=[(58, 32, 82, 32), (58, 34, 78, 50), (58, 30, 78, 14)],
           span=6),
    ], teaser="가운데 줄의 최전방"))

    # ---------- 9면 중계·보는 법·역대 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "오프사이드가 들어간 말", [
            it("공격", "\"오프사이드 라인을 깨고 들어갑니다\"", "패스가 나가는 순간 선 뒤에 있다가 수비 뒤로 뛰어들었다는 뜻이다(5면)."),
            it("공격", "\"반 발 빨랐어요\"", "패스가 나갈 때 발이나 몸이 선을 조금 넘었다는 뜻이다. 손과 팔은 보지 않는다(2면)."),
            it("수비", "\"오프사이드 트랩에 걸렸습니다\"", "수비가 함께 올라서서 공격수를 오프사이드 위치에 남겨 뒀다는 뜻이다(4면)."),
            it("판정", "\"VAR이 오프사이드 여부를 확인하고 있습니다\"", "골이 들어간 뒤 비디오 심판이 공을 찬 순간의 위치를 다시 본다는 뜻이다(6면)."),
            it("판정", "\"부심이 깃발을 늦게 듭니다\"", "오프사이드 위치의 선수가 실제로 플레이에 관여하는지 보고 판단한다는 뜻이다(3면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 깃발이 오를 때 볼 것", [
            "첫째, 깃발이 오르면 바로 공 찬 사람 쪽을 본다. 판정은 공을 받은 순간이 아니라 찬 순간 기준이다.",
            "둘째, 상대 수비 줄을 본다. 네 명이 한 줄로 함께 올라서는지, 한 명이 늦는지 보면 트랩인지 알 수 있다.",
            "셋째, 김진규가 공을 잡으면 티아고와 이동준이 언제 뛰는지 본다. 공이 발을 떠나기 직전까지 선 위에 머무르면 잘 맞춘 침투다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 오프사이드 트랩을 이끈 수비수나 오프사이드 선을 잘 깨던 공격수를 고르려 했다. 그런데 지난 시즌들의 오프사이드 기록을 선수의 특징으로 짚은 구단·연맹 자료나 기사를 이번에 찾지 못했다.",
            "확인되지 않은 이름을 적을 수는 없어 이번에는 비워 둔다. 기억 속 '라인 브레이커'가 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="오프사이드가 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("오프사이드 위치", "상대 진영에서, 공과 뒤에서 둘째 상대보다 상대 골라인에 가까움"),
            ("보는 몸", "머리, 몸통, 발. 손과 팔은 보지 않는다(겨드랑이 아래까지가 팔)"),
            ("기준 순간", "동료가 공을 차는(건드리는) 첫 순간"),
            ("반칙이 되려면", "플레이 방해, 상대 방해, 맞고 나온 공으로 이득"),
            ("예외", "골킥, 스로인, 코너킥을 바로 받을 때"),
            ("오프사이드 트랩", "수비가 함께 올라서 공격수를 오프사이드 위치에 남기는 것. 한 명이 늦으면 깨진다"),
            ("반자동 판독", "카메라 12대·몸의 점 29개로 선을 긋고, 결정은 심판이 한다(2022 카타르 월드컵)"),
            ("2026 전북", f"걸림 {JB['n']}번(리그 {rank_jb}위) · 상대를 건 횟수 {OP['n']}번"),
            ("전북에서 가장 많이", f"걸림 티아고 {ty[1]}번 · 직전 패스 김진규 {kjk[1]}번"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "오프사이드 퀴즈", "items": [
            {"title": "오프사이드를 따질 때 손과 팔은 볼까?", "text": "보지 않는다 (머리, 몸통, 발만 본다)"},
            {"title": "패스를 받는 순간과 차는 순간 가운데 어느 때를 볼까?", "text": "동료가 공을 차는 순간"},
            {"title": "코너킥을 바로 받은 선수는 오프사이드일 수 있을까?", "text": "아니다 (골킥, 스로인, 코너킥은 예외)"},
            {"title": "2026 전북에서 오프사이드에 가장 많이 걸린 선수는?", "text": f"티아고 ({ty[1]}번)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '인버티드 풀백'이다.",
            "4편 '전방 압박'과 함께 읽으면 이번 편의 수비 라인 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 공을 차는 순간의 선 하나",
        "summary": "오프사이드 규칙이 몸의 어느 부분을, 언제를 보는지 그림으로 풀었다. 오프사이드 트랩과 반자동 판독도 보고, 2026 전북이 몇 번 걸렸고 상대를 몇 번 걸었는지 직접 세어 봤다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "깃발이 올라가는 이유"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 오프사이드", "tagline": "THE OFFSIDE LAW"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_5"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
