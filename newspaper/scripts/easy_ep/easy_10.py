"""칼럼 '알고 보면 쉬운 축구' 10편 '컷백'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_10.py special/easy-10.json
    python scripts/bento_tools.py check special/easy-10.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 부가기록에는 '컷백'이라는 항목이 없다. 그래서 출발점과 도착점 좌표로 골랐다(105m × 68m 경기장으로 바꿔 잰다).
- 대상: 경기 중 패스와 크로스(PSS·PSU·OPCS·OPCU). 프리킥·코너킥·스로인에서 찬 공(TYPE_DETAIL_CD2 가 있는 것)은 뺀다.
- 컷백: ① 골라인에서 11m(페널티 마크 높이) 안에서 출발 ② 출발점이 골 에어리어 옆선을 길게 늘인 선의 바깥쪽
  ③ 도착점이 페널티 지역 안 ④ 도착점이 출발점보다 골라인에서 2m 이상 먼 곳.
- 페널티 지역 안으로 간 다른 공: 부가기록이 크로스(OPCS·OPCU)로 적은 것은 '크로스', 나머지(PSS·PSU)는 '다른 패스'.
- 슈팅으로 이어진 공 = 부가기록의 키패스 표시(KEYPASS_YN_CD == 'Y'). 성공 = PSS·OPCS.
- 골 직전 패스: 골(자책골 제외)을 넣은 슈팅 전 15초 안에 같은 팀 다른 선수가 성공한 마지막 패스이고,
  그 패스가 끝난 자리에서 3m 안에서 슈팅한 것. 페널티킥 골은 따로 둔다.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events
from season_player import TEAM

PUB = "2026-12-31"
SEQ, LABEL, PART = 10, "10편", "컷백"
TITLE = "컷백"

E.PLAYERS.update({"이탈로": ("20260365", 95), "모따": ("20230224", 99), "김태현": ("20180185", 77)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "국제축구평의회 경기 규칙 11조": "https://www.theifab.com/laws/latest/offside/",
    "국제축구평의회 경기 규칙 1조": "https://www.theifab.com/laws/latest/the-field-of-play/",
    "FIFA 경기장 지침": "https://publications.fifa.com/de/football-stadiums-guidelines/technical-guideline/stadium-guidelines/pitch-dimensions-and-surrounding-areas",
    "FIFA 트레이닝 센터 (2021.11.08)": "https://www.fifatrainingcentre.com/en/game/game-insights/using-wide-areas.php",
    "UEFA 기술 보고서 2015/16 (2016.09.10)": "https://www.uefa.com/uefachampionsleague/news/0231-0e94e1cc6e38-b0751d4ca431-1000--champions-league-technical-report-4-how-the-goals-were-scored/",
    "UEFA 기술 보고서 2021/22 (2022.08.24)": "https://www.uefa.com/uefachampionsleague/news/0278-15f131fd2b39-b45da4340307-1000--uefa-champions-league-technical-report-life-after-the-away-goals-rule/",
    "UEFA 퍼포먼스 인사이트 (2025.09.29)": "https://www.uefa.com/uefachampionsleague/news/029d-1ed6577d678b-a8e995ccd337-1000--champions-league-performance-insights-the-art-of-wing-play/",
    "Learn English through Football 용어집 (2013.09.24)": "https://learnenglishthroughfootball.com/football-glossary-cut-back/",
    "The Football Analyst (2025.02.17)": "https://the-footballanalyst.com/?p=7281",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
LAW11, LAW1, FTC = "국제축구평의회 경기 규칙 11조", "국제축구평의회 경기 규칙 1조", "FIFA 트레이닝 센터 (2021.11.08)"
U16, U22, U25 = "UEFA 기술 보고서 2015/16 (2016.09.10)", "UEFA 기술 보고서 2021/22 (2022.08.24)", "UEFA 퍼포먼스 인사이트 (2025.09.29)"
LET, TFA = "Learn English through Football 용어집 (2013.09.24)", "The Football Analyst (2025.02.17)"
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록의 좌표로 센 편집부 계산이다"
RULE = ("편집부 기준의 컷백: 경기 중 패스·크로스 가운데 골라인에서 11m 안, 골 에어리어 옆선을 늘인 선의 바깥쪽에서 출발해 "
        "페널티 지역 안, 출발점보다 골라인에서 2m 이상 먼 곳으로 간 공. 프리킥·코너킥·스로인은 뺐다")
L, W = 105, 68  # 경기장(m)


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True, anim=None, sync=False, lanes=None, lane_from=None):
    """세로 경기장 그림. arrows: (x1, y1, x2, y2, s, step, ball, still)"""
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": list(players)}
    if lanes:
        b["lanes"], b["lane_from"] = lanes, lane_from or 0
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


def f1(v):
    return f"{v:.1f}"


def py(y):  # 부가기록 y(0~100) -> 그림 y(0~64)
    return round(y * 0.64, 1)


# ---------------------------------------------------------------- 숫자
BX = (L - 16.5) / L * 100                 # 페널티 지역 앞선(x)
BY1, BY2 = (W / 2 - 20.16) / W * 100, (W / 2 + 20.16) / W * 100   # 페널티 지역 옆선(y): 골대 안쪽에서 16.5m + 골대 폭 절반 3.66m
GY1, GY2 = (W / 2 - 9.16) / W * 100, (W / 2 + 9.16) / W * 100     # 골 에어리어 옆선(y): 5.5m + 3.66m
NEAR = (L - 11) / L * 100                 # 골라인에서 11m(페널티 마크 높이)
OPEN = ("PSS", "PSU", "OPCS", "OPCU")


def inbox(x, y):
    return x >= BX and BY1 <= y <= BY2


def is_cb(e):
    return (e["x"] >= NEAR and (e["y"] < GY1 or e["y"] > GY2) and inbox(e["ex"], e["ey"])
            and (e["x"] - e["ex"]) * L / 100 >= 2)


def cat(e):
    return "cb" if is_cb(e) else "cross" if e["detail"] in ("OPCS", "OPCU") else "pass"


def sec(e):
    return e["MIN_TIME"] * 60 + e["SEC_TIME"]


EV = sorted(events(), key=lambda e: (int(e["GAME_ID"]), e["PERIOD_ID"], e["MIN_TIME"], e["SEC_TIME"], e["SEQ"]))
assert len({e["GAME_ID"] for e in EV}) == 38
OP = [e for e in EV if e["detail"] in OPEN and e["TYPE_DETAIL_CD2"] == "" and e["ex"] is not None]
IB = [e for e in OP if inbox(e["ex"], e["ey"])]
S = {}
for _us in (True, False):
    for _c in ("cb", "cross", "pass"):
        _s = [e for e in IB if e["us"] == _us and cat(e) == _c]
        S[(_us, _c)] = {"n": len(_s), "ok": sum(e["detail"] in ("PSS", "OPCS") for e in _s), "key": sum(e.get("KEYPASS_YN_CD") == "Y" for e in _s)}
        S[(_us, _c)]["kr"] = 100 * S[(_us, _c)]["key"] / S[(_us, _c)]["n"]
        S[(_us, _c)]["okr"] = 100 * S[(_us, _c)]["ok"] / S[(_us, _c)]["n"]
JCB = [e for e in IB if e["us"] and is_cb(e)]
JCB_CODE = Counter("크로스" if e["detail"] in ("OPCS", "OPCU") else "패스" for e in JCB)
JCB_SIDE = Counter("왼쪽" if e["y"] < 50 else "오른쪽" for e in JCB)

# 골 직전 패스
GOALS = []
for i, g in enumerate(EV):
    if not (g["kind"] == "ST" and g["detail"] == "GL" and g["OWN_GOAL_CODE"] == "N"):
        continue
    lp = None
    for j in range(i - 1, -1, -1):
        e = EV[j]
        if e["GAME_ID"] != g["GAME_ID"] or e["PERIOD_ID"] != g["PERIOD_ID"] or sec(g) - sec(e) > 15:
            break
        if e["us"] == g["us"] and e["kind"] == "PS" and e["detail"] in ("PSS", "OPCS", "STCS") and e["name"] != g["name"]:
            lp = e
            break
    if lp and math.hypot((lp["ex"] - g["x"]) * L / 100, (lp["ey"] - g["y"]) * W / 100) > 3:
        lp = None
    if g["TYPE_DETAIL_CD2"] == "PK":
        k = "pk"
    elif lp is None:
        k = "none"
    elif lp["TYPE_DETAIL_CD2"]:
        k = "set"
    elif inbox(lp["ex"], lp["ey"]):
        k = cat(lp)
    else:
        k = "out"
    GOALS.append({"g": g, "lp": lp, "k": k})
GJ = Counter(r["k"] for r in GOALS if r["g"]["us"])
GO = Counter(r["k"] for r in GOALS if not r["g"]["us"])
CBG = [r for r in GOALS if r["g"]["us"] and r["k"] == "cb"]


def opp_name(m):
    return m["away"] if m["home"] in ("전북", "전북현대") else m["home"]


# 선수별
PN = Counter(e["name"] for e in JCB)
PK_ = Counter(e["name"] for e in JCB if e.get("KEYPASS_YN_CD") == "Y")
POK = Counter(e["name"] for e in JCB if e["detail"] in ("PSS", "OPCS"))
PSIDE = {n: Counter("왼쪽" if e["y"] < 50 else "오른쪽" for e in JCB if e["name"] == n) for n in PN}
_P = json.loads((Path(__file__).resolve().parents[2] / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
_c = _P["columns"]
MIN = {r[_c["name"]]: int(r[_c["minutes"]].replace(",", "")) for r in _P["rows"] if r[0] == "전북" and r[1] == "2026"}
TOP = PN.most_common(7)

# 본문에 쓰는 핵심 숫자 확인
assert (S[(True, "cb")]["n"], S[(True, "cb")]["ok"], S[(True, "cb")]["key"]) == (100, 49, 26)
assert (S[(True, "cross")]["n"], S[(True, "cross")]["ok"], S[(True, "cross")]["key"]) == (540, 118, 70)
assert (S[(True, "pass")]["n"], S[(True, "pass")]["ok"], S[(True, "pass")]["key"]) == (475, 247, 58)
assert (S[(False, "cb")]["n"], S[(False, "cb")]["ok"], S[(False, "cb")]["key"]) == (98, 40, 15)
assert (S[(False, "cross")]["n"], S[(False, "cross")]["key"]) == (414, 41) and (S[(False, "pass")]["n"], S[(False, "pass")]["key"]) == (498, 64)
assert sum(S[(True, c)]["n"] for c in ("cb", "cross", "pass")) == len([e for e in IB if e["us"]]) == 1115
assert sum(S[(False, c)]["n"] for c in ("cb", "cross", "pass")) == len([e for e in IB if not e["us"]]) == 1010
assert round(S[(True, "cb")]["kr"], 1) == 26.0 and round(S[(True, "cross")]["kr"], 1) == 13.0 and round(S[(True, "pass")]["kr"], 1) == 12.2
assert round(S[(False, "cb")]["kr"], 1) == 15.3
assert JCB_CODE == Counter({"크로스": 76, "패스": 24}) and JCB_SIDE == Counter({"오른쪽": 60, "왼쪽": 40})
assert sum(GJ.values()) == 47 and GJ == Counter({"none": 27, "cross": 7, "set": 4, "cb": 3, "pk": 2, "out": 2, "pass": 2})
assert sum(GO.values()) == 37 and GO["cb"] == 0 and GO["cross"] == 7 and GO["pk"] == 7
assert [(r["lp"]["name"], r["g"]["name"], r["g"]["match"]["date"]) for r in CBG] == [
    ("강상윤", "조위제", "2026-04-21"), ("이동준", "김진규", "2026-05-02"), ("이탈로", "모따", "2026-09-12")]
assert all(math.hypot(r["lp"]["ex"] - r["g"]["x"], r["lp"]["ey"] - r["g"]["y"]) < 0.5 for r in CBG)  # 공이 끝난 자리에서 슈팅
assert TOP[0] == ("이동준", 24) and PN["강상윤"] == 14 and PN["김승섭"] == 12
assert PK_["이동준"] == 6 and PK_["김승섭"] == 7 and PK_.most_common(1)[0] == ("김승섭", 7) and PK_["강상윤"] == 2
assert PSIDE["이동준"] == Counter({"오른쪽": 23, "왼쪽": 1}) and PSIDE["김승섭"] == Counter({"왼쪽": 10, "오른쪽": 2})
assert MIN["이동준"] == 2465 and MIN["김승섭"] == 1556 and MIN["강상윤"] == 2837

P90 = {n: 90 * PN[n] / MIN[n] for n in PN if n in MIN}
P90_TOP = max((n for n in P90 if MIN[n] >= 1000), key=lambda n: P90[n])
assert P90_TOP == "이동준" and round(P90["이동준"], 2) == 0.88

GK = [opp(98, 32)]
SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 패스·크로스 위치, 키패스 표시, 골", "K리그 데이터포털"),
    ("오프사이드 위치의 조문(머리·몸통·발, 공과 뒤에서 둘째 상대 선수)", LAW11),
    ("페널티 지역(16.5m), 골 에어리어(5.5m), 페널티 마크(11m)", LAW1),
    ("권장 경기장 크기 105m × 68m", "FIFA 경기장 지침"),
    ("컷백이 위험한 까닭, 미드필더와 센터백의 수비, U-17 월드컵 장면", FTC),
    ("2015/16 챔피언스리그 컷백 골 21% 증가", U16),
    ("2021/22 챔피언스리그 크로스와 컷백 골 89골(23%)", U22),
    ("사우스게이트의 '컷백 또는 먼 쪽 골대', 트로사르의 골", U25),
    ("컷백의 뜻과 예문", LET),
    ("컷백의 뜻, 빈 곳(골 에어리어 가장자리와 페널티 마크)", TFA),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    cb, cr, ps = S[(True, "cb")], S[(True, "cross")], S[(True, "pass")]
    ocb, ocr, ops = S[(False, "cb")], S[(False, "cross")], S[(False, "pass")]

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:이동준:260411",
         "kicker": f"칼럼 {LABEL} · 골라인에서 뒤로", "title": TITLE,
         "dek": "측면을 파고든 선수가 골라인 가까이에서 공을 뒤로 내준다. 달려오던 동료가 골문을 보고 찬다. 중계에서 자주 듣는 컷백을 그림으로 푼다",
         "caption": f"2026년 4월 11일 서울 원정 경기의 이동준. 2026 시즌 전북에서 편집부 기준의 컷백을 가장 많이 시도한 선수다({PN['이동준']}개, 8면)"},
        art([
            "오른쪽 윙어가 수비를 등지고 골라인 쪽으로 파고든다. 상대 수비는 모두 자기 골문을 향해 뛰어 내려간다. 윙어가 공을 멈추고 뒤로 내준다. 페널티 지역 안으로 달려 들어오던 미드필더가 그대로 찬다. 해설자가 말한다. \"컷백! 완벽한 컷백이었습니다.\"",
            "컷백(cut-back)은 골라인 가까이까지 들어간 선수가 공을 뒤로, 곧 상대 골라인에서 멀어지는 쪽으로 내주는 패스를 말한다. 영어 축구 용어집은 '경기장 끝까지 간 선수가 박스 안의 공격수 쪽으로 공을 뒤로 내줄 때 흔히 쓰는 패스'라고 풀고, 수비가 막기 어렵다고 쓴다.",
            "2편 하프 스페이스의 '한 걸음 더' 상자에서 이 말을 잠깐 소개했다. 이번에는 컷백이 크로스와 무엇이 다른지, 왜 골이 잘 나는지, 어떻게 만들고 어떻게 막는지를 차례로 본다.",
            "뒤쪽에서는 2026 시즌 전북과 상대 팀이 페널티 지역 안으로 보낸 공을 좌표로 나눠 직접 셌다. 부가기록에는 컷백이라는 항목이 없어, 편집부가 기준을 세우고 골랐다(7면).",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("컷백 한 장면",
           "아래가 우리 골문, 위가 상대 골문이다. 윙어(금색)가 골라인 쪽으로 파고드는 동안 상대 수비(회색)는 자기 골문 쪽으로 물러선다. 윙어가 공을 뒤로 내주는 순간 미드필더(파란색)가 달려 들어와 받는다. 사진은 2026 시즌 전북 선수다. 실제 경기 장면은 아니고 쉽게 그린 그림이다",
           players=GK + [pl(95, 51, "7", "hot", n="이동준", image=img("이동준"), fx=80, fy=56, step=0),
                         opp(95, 41, fx=86, fy=44, step=0), opp(96, 30, fx=86, fy=32, step=0), opp(95, 20, fx=86, fy=20, step=0),
                         pl(86, 33, "8", "sub", n="김진규", image=img("김진규"), fx=72, fy=36, step=1), pl(84, 12, "9")],
           arrows=[(80, 56, 95, 51, "hot", 0, False), (95, 51, 86, 33, "hot", 1)], span=7),
        table("30초 요약", [
            ("컷백", "골라인 가까이까지 들어간 선수가 공을 뒤로(상대 골라인에서 멀어지는 쪽으로) 내주는 패스"),
            ("크로스와 다른 점", "크로스는 측면에서 골문 앞으로 보내고, 컷백은 골라인 쪽에서 뒤로 내준다"),
            ("왜 골이 잘 나나", "수비는 자기 골문 쪽으로 뛰고, 받는 사람은 골문을 보고 찬다"),
            ("오프사이드", "받는 선수의 머리·몸통·발 어느 부분도 공보다 상대 골라인에 가깝지 않으면 오프사이드 위치가 아니다"),
            ("2026 전북", f"컷백 {cb['n']}개 중 {cb['key']}개가 슈팅으로 이어졌다(100개당 {f1(cb['kr'])}개). 크로스는 {f1(cr['kr'])}개"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("컷백은 어떤 패스인가", [
        art([
            "컷백은 경기 규칙에 나오는 말이 아니다. 경기를 설명하려고 쓰는 말이다. 그래서 '어디서부터 컷백이냐'를 정한 선은 없다.",
            "2013년 영어 학습 사이트 'Learn English through Football'의 축구 용어집은 컷백을 '경기장 끝까지 간 선수가 박스 안의 공격수 쪽으로 공을 뒤로 내줄 때 흔히 쓰는 패스'라고 풀었다. 수비수가 엉뚱한 쪽으로 몸이 쏠려 있기 일쑤라 막기 어려운 패스라고 덧붙였다. 예문은 \"윙어가 공격수에게 공을 뒤로 내줬고, 공격수가 가볍게 밀어 넣었다\"다.",
            "전술 설명 사이트 The Football Analyst(2025년 2월)는 '선수가 측면, 보통 골라인(바이라인) 근처까지 들어간 뒤' 박스 안이나 그 주변으로 달려오는 동료에게 공을 뒤로 내주는 것이라고 쓴다.",
            "두 설명이 함께 말하는 것은 셋이다. 공을 내주는 사람은 골라인 가까이 있다. 공은 뒤로 간다. 받는 사람은 페널티 지역 안이나 그 앞에서 달려 들어온다. 이 칼럼이 2026 전북의 컷백을 셀 때도 이 셋을 기준으로 삼았다(7면).",
        ], span=7, title="골라인 가까이에서, 뒤로"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "기록에 남은 컷백", "title": "UEFA와 FIFA가 따로 센 패스", "items": [
            {"date": "2015/16", "title": "컷백 골 21% 증가", "text": "UEFA의 챔피언스리그 기술 보고서는 이 시즌 크로스로 시작된 골이 24% 늘었고, 컷백으로 만든 골도 21% 늘었다고 썼다. 경기 중 골의 35%가 측면에서 온 공에서 시작됐다고 했다.", "source_name": U16, "source_url": U[U16]},
            {"date": "2021.11", "title": "FIFA의 해설 '측면 쓰기'", "text": "FIFA 트레이닝 센터는 컷백이 위험한 까닭을 '컷백이 나올 때 수비수들은 전속력으로 자기 골문 쪽으로 달리고 있기' 때문이라고 설명했다.", "source_name": FTC, "source_url": U[FTC]},
            {"date": "2021/22", "title": "크로스와 컷백 89골", "text": "같은 보고서는 크로스와 컷백을 골이 나온 길로 따로 세어, 두 가지를 합쳐 89골로 전체 골의 23%였다고 썼다. 아약스, 레알 마드리드, 맨체스터 시티는 크로스 골 여섯 개에 컷백 골을 하나씩 더했다.", "source_name": U22, "source_url": U[U22]},
            {"date": "2025/26", "title": "사우스게이트의 두 가지 선택", "text": "UEFA 기술 관찰관 개러스 사우스게이트는 측면 선수가 공격 지역에 이르렀을 때 성공 가능성이 가장 높은 기본 선택 둘이 '컷백 또는 먼 쪽 골대로 띄운 공'이라고 짚었다.", "source_name": U25, "source_url": U[U25]},
        ]},
        vp("크로스와 컷백",
           "왼쪽은 크로스다. 측면(금색)에서 골문 앞으로 공을 보낸다. 오른쪽은 컷백이다. 골라인 가까이 간 선수(금색)가 공을 뒤로 내준다. 공이 가는 방향이 다르다",
           players=GK + [pl(72, 6, "", "hot"), pl(91, 30, ""), pl(96, 54, "", "hot"), pl(86, 42, ""), opp(94, 40), opp(95, 22)],
           arrows=[(72, 6, 91, 28, "hot"), (96, 54, 87, 43, "hot")],
           notes=[(62, 10, "크로스", "hot", True), (80, 54, "컷백", "hot", True)], anim=False, span=6),
        box("헷갈리는 말", "크로스, 컷백, 땅볼 크로스", [
            "크로스는 측면에서 골문 앞으로 보내는 공을 넓게 이르는 말이다. 컷백도 측면에서 페널티 지역 안으로 가는 공이라 크로스와 섞여 쓰인다. K리그 부가기록도 그렇다. 7면에서 편집부 기준으로 고른 전북의 컷백 100개 가운데 76개는 기록지에 '크로스'로 적혀 있었다.",
            "둘을 가르는 것은 방향이다. 컷백은 공이 상대 골라인에서 멀어지는 쪽, 곧 뒤로 간다. 그래서 받는 사람은 공을 마주 보며 골문 쪽으로 차게 된다.",
            "'땅볼 크로스'는 공의 높이를 말한다. 컷백은 낮게 굴려 주기도 하지만, 낮은 공이라고 모두 컷백은 아니다. 측면에서 골문 앞으로 낮게 보내는 공은 땅볼 크로스다. 부가기록에는 공의 높이가 없어 이 칼럼은 높이를 따지지 않았다.",
        ], span=6),
    ], teaser="골라인 가까이에서, 뒤로"))

    # ---------- 3면 왜 골이 잘 나나 ----------
    PG.append(page("왜 골이 잘 나나", [
        art([
            "FIFA 트레이닝 센터의 해설은 컷백이 위험한 까닭을 수비수의 방향에서 찾는다. 컷백이 나올 때 수비수들은 전속력으로 자기 골문 쪽으로 달리고 있고, 그쪽을 봐야 하니 등 뒤에서 일어나는 일을 알 수 없다는 것이다.",
            "받는 사람은 반대다. 공이 뒤에서 앞으로 오는 게 아니라 앞에서 자기 쪽으로 온다. 몸을 돌릴 필요 없이 골문을 보고 찬다. The Football Analyst는 컷백이 수비 대형을 흐트러뜨리고, 골 에어리어 가장자리와 페널티 마크 부근에 빈 곳을 남긴다고 쓴다.",
            "오프사이드에서도 유리하다. 국제축구평의회 경기 규칙 11조는 머리·몸통·발의 어느 부분이 상대 진영에 있고(하프라인 제외), 공과 뒤에서 둘째 상대 선수 둘 모두보다 상대 골라인에 더 가까울 때 오프사이드 위치라고 정한다. 손과 팔은 따지지 않는다. 컷백을 받는 선수는 보통 공보다 뒤에 있다. 동료가 공을 차거나 건드리는 순간 머리·몸통·발 어느 부분도 공보다 상대 골라인에 가깝지 않으면, 상대 선수가 어디에 있든 오프사이드 위치가 아니다.",
            "다만 공보다 골라인 쪽에 서 있던 동료가 그 공을 받는다면 다시 공과 뒤에서 둘째 상대 선수를 함께 따져야 한다(5편). 오프사이드 위치에 있는 것만으로는 반칙이 아니고, 그 선수가 적극적으로 플레이에 관여하게 될 때만 반칙이 된다는 점도 같다.",
        ], span=12, title="수비는 골문을 보고, 공격은 골문을 보고 찬다"),
        vp("① 수비는 자기 골문 쪽으로 뛴다",
           "윙어(금색)가 골라인 쪽으로 파고드는 같은 순간, 상대 수비(회색)도 자기 골문 쪽으로 물러선다. 수비는 골문을 봐야 해서 등 뒤에서 달려오는 선수를 보기 어렵다",
           players=GK + [pl(95, 52, "", "hot", fx=80, fy=57), opp(94, 42, fx=84, fy=44), opp(95, 31, fx=84, fy=32), opp(94, 20, fx=84, fy=20),
                         pl(80, 34, "", "sub", fx=68, fy=36)],
           arrows=[(80, 57, 95, 52, "hot", None, False)], sync=True, span=4),
        vp("② 공보다 뒤에서 받는다",
           "가로선은 공을 차는 순간 공의 높이다. 받는 선수(파란색)는 이 선보다 아래, 곧 공보다 상대 골라인에서 멀다. 상대 선수가 어디에 있든 오프사이드 위치가 아니다",
           players=GK + [pl(95, 52, "", "hot"), pl(86, 36, "", "sub"), opp(96, 40), opp(97, 26)],
           arrows=[(95, 0, 95, 64, "mv"), (95, 52, 86, 37, "hot")],
           notes=[(92, 10, "공의 높이", "")], anim=False, span=4),
        vp("③ 받는 사람은 골문을 본다",
           "공(금색 화살표)이 앞에서 받는 사람 쪽으로 온다. 받은 선수(파란색)는 몸을 돌리지 않고 그대로 골문을 향해 찬다",
           players=GK + [pl(95, 52, "", "hot"), pl(87, 34, "", "sub"), opp(95, 40), opp(96, 22)],
           arrows=[(95, 52, 87, 35, "hot"), (87, 34, 99, 34, "sub")], span=4),
    ], teaser="수비는 골문을 보고, 공격은 골문을 보고 찬다"))

    # ---------- 4면 막는 법 ----------
    PG.append(page("컷백을 막는 법", [
        art([
            "컷백의 약점은 뒤로 가는 공이라는 점이다. 공이 가는 곳을 누군가 먼저 막고 있으면 슈팅이 나오기 어렵다. 그래서 FIFA 트레이닝 센터는 이런 상황에서 미드필더가 함께 뛰어 내려와 돕는 일이 꼭 필요하다고 쓴다.",
            "같은 해설은 2019년 FIFA U-17 월드컵 프랑스와 네덜란드의 경기 장면을 보여 준다. 네덜란드 미드필더들이 침투 패스 뒤에 충분히 따라 내려오지 못하자 프랑스가 골을 넣었다. 다른 장면에서는 '적어도 센터백 한 명은 나와서 컷백을 막을 수 있었어야 했다'고 짚는다. 낮게 오는 크로스를 먼 쪽 골대에서 처리하는 데는 한 명이면 되기 때문이다. 이를 위해서는 공이 가로질러 오는 순간을 미리 읽어야 한다고 덧붙였다.",
            "수비가 골문 앞만 지키면 뒤가 비고, 뒤를 지키면 골문 앞이 빈다. 컷백을 막는 것은 결국 '누가 그 빈 곳에 먼저 서느냐'의 싸움이다.",
        ], span=12, title="빈 곳에 누가 먼저 서느냐"),
        vp("① 미드필더가 따라 내려온다",
           "상대 미드필더(회색, 아래쪽)가 우리 미드필더(파란색)를 따라 같은 순간 내려와 컷백이 올 자리를 막는다",
           players=GK + [pl(95, 52, "", "hot"), opp(95, 40), opp(96, 26), pl(86, 34, "", "sub", fx=72, fy=36), opp(84, 40, fx=70, fy=44)],
           arrows=[(72, 36, 86, 34, "sub", None, False), (70, 44, 84, 40, "", None, False)], sync=True, span=4),
        vp("② 센터백 한 명이 나온다",
           "공이 뒤로 가는 순간을 읽은 센터백(회색)이 한 명 앞으로 나와 받는 선수를 막는다. 먼 쪽 골대는 다른 수비 한 명이 맡는다",
           players=GK + [pl(95, 52, "", "hot"), pl(86, 34, "", "sub"), opp(89, 37, fx=95, fy=38, step=0), opp(96, 22), pl(92, 14, "")],
           arrows=[(95, 52, 88, 38, "hot", 1)], span=4),
        vp("③ 컷백이 노리는 빈 곳",
           "The Football Analyst가 꼽은 빈 곳이다. 골 에어리어 가장자리와 페널티 마크 부근. 수비가 골문 쪽으로 물러서면 이곳이 빈다",
           players=GK + [opp(96, 40), opp(97, 26)],
           notes=[(94, 50, "골 에어리어 가장자리", "hot"), (88, 32, "페널티 마크", "hot")], anim=False, span=4),
    ], teaser="빈 곳에 누가 먼저 서느냐"))

    # ---------- 5면 어떻게 만드나 ----------
    PG.append(page("누가, 어떻게 만드나", [
        art([
            "컷백을 하려면 먼저 누군가 골라인 가까이까지 공을 가지고 들어가야 한다. 방법은 크게 셋이다.",
            "첫째, 윙어가 측면을 따라 끝까지 간다. 수비를 제치거나, 수비 뒤로 들어간 공을 쫓아 골라인 쪽에 닿는다. 가장 흔한 길이다.",
            "둘째, 풀백이 올라와 겹쳐 뛴다. 윙어가 공을 잡고 있는 사이 풀백이 바깥으로 돌아 나가 공을 받고 골라인까지 간다(오버래핑, 2편). FIFA 트레이닝 센터가 보여 준 장면에서도 풀백이 컷백을 했고, 먼 쪽 골대의 공격수가 한 번에 차 넣었다.",
            "셋째, 공격수가 직접 파고든다. 같은 해설의 다른 장면에서는 공격수가 수비수 셋을 상대로 파고든 뒤 달려오던 미드필더에게 공을 뒤로 내줬다.",
            "받는 쪽에서는 '어디로 뛰느냐'가 중요하다. 사우스게이트는 측면 선수가 공격 지역에 이르면 공격수가 그걸 알아채고 뛰는 길을 맞춰야 한다고 말했다.",
        ], span=12, title="골라인까지 가는 세 가지 길"),
        vp("① 윙어가 끝까지",
           "윙어(금색)가 측면을 따라 골라인 쪽까지 간 뒤 공을 뒤로 내준다. 그사이 미드필더(파란색)가 달려 들어온다",
           players=GK + [pl(95, 54, "7", "hot", fx=76, fy=58, step=0), pl(86, 34, "8", "sub", fx=72, fy=36, step=1), opp(95, 40), opp(96, 26)],
           arrows=[(76, 58, 95, 54, "hot", 0, False), (95, 54, 86, 35, "hot", 1)], span=4),
        vp("② 풀백이 겹쳐 뛴다",
           "윙어(7번)가 공을 안쪽으로 내주는 동안 풀백(금색 2번)이 바깥으로 돌아 올라간다. 풀백이 골라인 쪽에서 공을 뒤로 내주고 먼 쪽 골대의 공격수(9번)가 받는다",
           players=GK + [pl(78, 46, "7"), pl(95, 55, "2", "hot", fx=62, fy=58, step=0), pl(93, 22, "9", "sub"), opp(95, 40), opp(97, 30)],
           arrows=[(62, 58, 95, 55, "hot", 0, False), (78, 46, 94, 55, "hot", 1), (95, 55, 93, 23, "hot", 2)], span=4),
        vp("③ 공격수가 파고든다",
           "공격수(금색 9번)가 수비 사이로 파고들어 골라인 쪽에 닿은 뒤, 뒤에서 달려오던 미드필더(파란색)에게 공을 내준다",
           players=GK + [pl(95, 40, "9", "hot", fx=84, fy=30, step=0), pl(85, 30, "8", "sub", fx=70, fy=30, step=1), opp(92, 30), opp(96, 22), opp(90, 46)],
           arrows=[(84, 30, 95, 40, "hot", 0, False), (95, 40, 85, 31, "hot", 1)], span=4),
        vp("받는 사람은 세 곳으로",
           "컷백을 기다리는 세 자리(파란색). 가까운 골대 앞, 페널티 마크 부근, 페널티 지역 앞. 셋이 같은 순간 서로 다른 높이로 달려 들어간다. 쉽게 그린 그림이다",
           players=GK + [pl(95, 54, "", "hot"), pl(94, 42, "", "sub", fx=84, fy=44), pl(89, 32, "", "sub", fx=76, fy=32), pl(80, 26, "", "sub", fx=68, fy=26),
                         opp(96, 30), opp(95, 20)],
           arrows=[(84, 44, 94, 42, "sub", None, False), (76, 32, 89, 32, "sub", None, False), (68, 26, 80, 26, "sub", None, False)], sync=True, span=12),
    ], teaser="골라인까지 가는 세 가지 길"))

    # ---------- 6면 세계의 본보기 ----------
    PG.append(page("세계의 본보기", [
        lst("세계의 본보기", "공식 기관이 컷백의 본보기로 든 장면", [
            it("UEFA 퍼포먼스 인사이트 · 2025/26", "트로사르의 골 (아스널, 아틀레틱 클루브 원정)", "UEFA는 레안드로 트로사르가 수비수 아이토르 파레데스에게서 떨어져 나오는 움직임이 '가까운 골대 쪽 컷백'을 받을 자리로 가는 데 결정적이었다고 짚었다. 공을 찾아 준 선수는 가브리엘 마르티넬리다.", U25),
            it("UEFA 기술 관찰관", "개러스 사우스게이트", "잉글랜드 대표팀 감독을 지냈다. 측면 선수가 공격 지역에 이르렀을 때 기본 선택은 '컷백 또는 먼 쪽 골대로 띄운 공'이고, 공격수가 그걸 알아채고 뛰는 길을 맞춰야 한다고 말했다.", U25),
            it("챔피언스리그 · 2021/22", "아약스, 레알 마드리드, 맨체스터 시티", "UEFA 기술 보고서는 세 팀이 크로스로 여섯 골씩 넣고 컷백으로 한 골씩을 더했다고 적었다.", U22),
            it("FIFA U-17 월드컵 · 2019", "프랑스와 네덜란드", "FIFA 트레이닝 센터가 컷백의 위험과 수비를 설명하려고 고른 경기다. 한 장면에서는 센터백이 나와 컷백을 막지 못했고, 프랑스는 박스 안에서 수가 적었는데도 골을 넣었다.", FTC),
        ], span=6, rule=False, caption="컷백 한 가지를 상징하는 선수를 꼽은 공식 자료는 이번에 찾지 못했다. 그래서 사람 대신, UEFA와 FIFA가 컷백의 본보기로 직접 든 장면과 해설을 골랐다. 자유 라이선스 얼굴 사진은 이번에 확인하지 못해 이름만 적었다"),
        vp("사우스게이트가 말한 두 가지 선택",
           "측면 선수(금색)가 공격 지역에 이르렀을 때. 하나는 뒤로 내주는 컷백(금색 화살표), 다른 하나는 먼 쪽 골대로 띄운 공(흰 화살표)이다. 공격수(파란색)는 어느 쪽이 올지 보고 뛰는 길을 맞춘다. 쉽게 그린 그림이다",
           players=GK + [pl(95, 55, "", "hot"), pl(87, 38, "", "sub"), pl(92, 10, "", "sub"), opp(96, 40), opp(97, 26)],
           arrows=[(95, 55, 88, 39, "hot"), (95, 55, 93, 11, "")],
           notes=[(82, 40, "컷백", "hot"), (86, 10, "먼 쪽 골대", "")], anim=False, span=6),
        box("컷백이냐 크로스냐", "정답은 없다", [
            "사우스게이트가 짚은 대로 측면 선수에게는 컷백과 먼 쪽 골대로 띄운 공이라는 두 가지 기본 선택이 있다. 어느 쪽을 고를지는 그 순간 수비와 동료의 자리에 달렸다.",
            "UEFA 기술 보고서도 크로스와 컷백을 골이 나온 길로 따로 센다. 전북도 두 가지를 다 썼다(7면).",
        ], span=12),
    ], teaser="공식 기관이 든 본보기"))

    # ---------- 7면 2026 전북 ----------
    gj = GJ
    PG.append(page("2026 전북의 컷백", [
        art([
            f"2026 시즌 리그 38경기에서 전북이 경기 중(세트피스와 스로인 제외)에 페널티 지역 안으로 보낸 패스와 크로스는 {cb['n'] + cr['n'] + ps['n']:,}개다. 이 가운데 편집부 기준의 컷백은 {cb['n']}개다. 오른쪽에서 {JCB_SIDE['오른쪽']}개, 왼쪽에서 {JCB_SIDE['왼쪽']}개였다.",
            f"기준은 이렇다. 골라인에서 11m(페널티 마크 높이) 안, 골 에어리어 옆선을 길게 늘인 선의 바깥쪽에서 출발해, 페널티 지역 안, 출발점보다 골라인에서 2m 이상 먼 곳으로 간 공이다. 부가기록은 이 {cb['n']}개 가운데 {JCB_CODE['크로스']}개를 크로스로, {JCB_CODE['패스']}개를 패스로 적었다.",
            f"컷백은 슈팅으로 잘 이어졌다. {cb['n']}개 가운데 {cb['key']}개, 100개당 {f1(cb['kr'])}개가 슈팅으로 이어졌다. 페널티 지역 안으로 간 다른 크로스는 100개당 {f1(cr['kr'])}개, 다른 패스는 {f1(ps['kr'])}개였다. 동료에게 닿은 비율(성공)은 컷백 {f1(cb['okr'])}%, 크로스 {f1(cr['okr'])}%, 다른 패스 {f1(ps['okr'])}%다.",
            f"상대 팀은 같은 38경기에서 컷백 {ocb['n']}개를 했고, 100개당 {f1(ocb['kr'])}개가 슈팅으로 이어졌다. 시도 수는 비슷했지만 슈팅으로 이어진 비율은 전북이 높았다.",
            f"골로 보면 이렇다. 전북의 리그 골(자책골 제외) {sum(gj.values())}골 가운데, 동료의 패스가 끝난 자리에서 3m 안에서 찬 골은 {sum(v for k, v in gj.items() if k not in ('none', 'pk'))}골이다. 그 직전 패스가 컷백인 골이 {gj['cb']}골, 크로스가 {gj['cross']}골, 세트피스가 {gj['set']}골이었다. 상대 팀은 {sum(GO.values())}골 가운데 컷백이 끝난 자리에서 찬 골이 없었다.",
            "다만 골은 숫자가 작아 우연이 크게 섞인다. 슈팅 하나하나가 얼마나 좋은 기회였는지는 이 자료로는 알 수 없다. 공의 높이도 기록에 없어, 낮게 굴린 공과 띄운 공을 나누지 못했다.",
        ], span=6, title=f"100개 중 {cb['key']}개가 슈팅으로"),
        vp("편집부가 센 컷백의 출발 자리",
           f"금색으로 칠한 곳이 출발 자리다. 골라인에서 11m 안, 골 에어리어 옆선을 늘인 선의 바깥쪽(양쪽). 여기서 페널티 지역 안, 출발점보다 골라인에서 2m 이상 먼 곳으로 간 공을 셌다. 숫자는 전북이 그쪽에서 한 컷백 수. {NOTE}",
           lanes=["hot", "hot", "", "hot", "hot"], lane_from=round(NEAR, 1),
           notes=[(80, 12, f"왼쪽 {JCB_SIDE['왼쪽']}개", "hot", True), (80, 52, f"오른쪽 {JCB_SIDE['오른쪽']}개", "hot", True)],
           anim=False, span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "페널티 지역 안으로 간 공 100개당 슈팅으로 이어진 수 (전북)", "items": [
            {"label": "컷백", "value": round(cb["kr"], 1), "text": f"{f1(cb['kr'])}개", "state": "hot"},
            {"label": "크로스", "value": round(cr["kr"], 1), "text": f"{f1(cr['kr'])}개"},
            {"label": "다른 패스", "value": round(ps["kr"], 1), "text": f"{f1(ps['kr'])}개"},
        ], "caption": f"경기 중 패스·크로스. 컷백 {cb['n']}개 중 {cb['key']}개, 크로스 {cr['n']}개 중 {cr['key']}개, 다른 패스 {ps['n']}개 중 {ps['key']}개. 슈팅으로 이어진 공은 부가기록의 키패스 표시. {RULE}. {NOTE}"},
        table("전북과 상대 팀 (페널티 지역 안으로 간 경기 중 패스·크로스)", [
            ("컷백", f"전북 {cb['n']}개 · 상대 {ocb['n']}개"),
            ("컷백 100개당 슈팅", f"전북 {f1(cb['kr'])}개 · 상대 {f1(ocb['kr'])}개"),
            ("컷백 성공", f"전북 {f1(cb['okr'])}% · 상대 {f1(ocb['okr'])}%"),
            ("크로스 100개당 슈팅", f"전북 {f1(cr['kr'])}개 · 상대 {f1(ocr['kr'])}개 (전북 {cr['n']}개 · 상대 {ocr['n']}개)"),
            ("다른 패스 100개당 슈팅", f"전북 {f1(ps['kr'])}개 · 상대 {f1(ops['kr'])}개 (전북 {ps['n']}개 · 상대 {ops['n']}개)"),
            ("컷백이 끝난 자리 3m 안에서 찬 골", f"전북 {gj['cb']}골 · 상대 {GO['cb']}골"),
            ("크로스가 끝난 자리 3m 안에서 찬 골", f"전북 {gj['cross']}골 · 상대 {GO['cross']}골"),
        ], span=6, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. '끝난 자리 3m 안에서 찬 골'은 골 전 15초 안에 동료가 성공한 마지막 패스가 끝난 자리에서 3m 안에서 찬 골(자책골·페널티킥 제외). {RULE}. {NOTE}"),
    ], teaser=f"100개 중 {cb['key']}개가 슈팅으로"))

    # ---------- 8면 선수 ----------
    g1, g2, g3 = CBG  # 5월 2일·9월 12일 장면은 두 사람의 좌표가 가까워 사진이 겹쳐 그림에서 뺐다
    dj, ks, ksy = "이동준", "김승섭", "강상윤"

    def scene(r, title, cap):
        lp, g = r["lp"], r["g"]
        return vp(title, cap,
                  players=[pl(round(lp["x"], 1), py(lp["y"]), str(E.PLAYERS[lp["name"]][1]), "hot", n=lp["name"], image=img(lp["name"])),
                           pl(round(g["x"], 1), py(g["y"]), str(E.PLAYERS[g["name"]][1]), "sub", n=g["name"], image=img(g["name"]))],
                  arrows=[(round(lp["x"], 1), py(lp["y"]), round(lp["ex"], 1), py(lp["ey"]), "hot", 0), (round(g["x"], 1), py(g["y"]), 100, 32, "sub", 1)],
                  span=6)

    PG.append(page("전북에서 컷백을 가장 많이 한 선수", [
        art([
            f"편집부 기준의 컷백을 가장 많이 시도한 전북 선수는 이동준이다. {PN[dj]}개로 팀 전체({cb['n']}개)의 4분의 1에 가깝다. {PSIDE[dj]['오른쪽']}개가 오른쪽 골라인 가까이에서 내준 공이다. 5면 첫째 그림과 같은 자리다. {PK_[dj]}개가 슈팅으로 이어졌고, 1,000분 넘게 뛴 선수 가운데 90분당 시도({P90[dj]:.2f}개)도 가장 많다.",
            f"슈팅으로 이어진 컷백이 가장 많은 선수는 김승섭이다. {PN[ks]}개 가운데 {PK_[ks]}개가 슈팅으로 이어졌다. {PSIDE[ks]['왼쪽']}개가 왼쪽이다. 강상윤은 {PN[ksy]}개로 시도 2위다. 왼쪽 {PSIDE[ksy]['왼쪽']}개, 오른쪽 {PSIDE[ksy]['오른쪽']}개로 양쪽을 다 썼다.",
            f"컷백이 끝난 자리에서 3m 안에서 찬 전북의 골은 {len(CBG)}골이다. 4월 21일 {opp_name(g1['g']['match'])}전 강상윤의 컷백을 조위제가, 5월 2일 {opp_name(g2['g']['match'])}전 이동준의 컷백을 김진규가, 9월 12일 {opp_name(g3['g']['match'])}전 이탈로의 컷백을 모따가 마무리했다.",
            "그래서 이 일을 가장 많이 한 선수로 이동준을 꼽았다. 기준은 편집부가 정한 컷백의 시도 수다.",
        ], span=12, title=f"이동준, 컷백 {PN[dj]}개"),
        cut(dj, f"{PN[dj]}", ["컷백 시도 팀 1위", f"오른쪽 {PSIDE[dj]['오른쪽']} · 슈팅으로 {PK_[dj]}개"], span=4),
        cut(ks, f"{PK_[ks]}", ["슈팅으로 이어진 컷백 팀 1위", f"{PN[ks]}개 중 · 왼쪽 {PSIDE[ks]['왼쪽']}개"], span=4),
        cut(ksy, f"{PN[ksy]}", ["컷백 시도 팀 2위", f"왼쪽 {PSIDE[ksy]['왼쪽']} · 오른쪽 {PSIDE[ksy]['오른쪽']}"], span=4),
        table("2026 전북 컷백 많은 순 (편집부 기준)", [
            (n, f"{v}개 (왼 {PSIDE[n]['왼쪽']} · 오 {PSIDE[n]['오른쪽']}) · 성공 {POK[n]}개 · 슈팅으로 이어진 공 {PK_[n]}개"
                + (f" · 90분당 {P90[n]:.2f}개" if n in P90 else ""))
            for n, v in TOP
        ], span=12, caption=f"{RULE}. 90분당은 K리그 데이터포털의 출전 시간으로 나눴다. 90분당 1위는 1,000분 이상 뛴 선수 가운데서 골랐다. {NOTE}"),
        scene(g1, "4월 21일, 강상윤의 컷백과 조위제의 골",
              f"부가기록 좌표 그대로 그렸다. 강상윤(금색)이 오른쪽 골라인 가까이에서 뒤로 내준 공을 조위제(파란색)가 공이 멈춘 그 자리에서 찼다. 아래가 전북 골문 쪽. 상대 선수 위치는 기록에 없어 그리지 않았다. {opp_name(g1['g']['match'])}전. 편집부 계산"),
        vp("이동준과 김승섭의 컷백 전부",
           f"부가기록 좌표 그대로 그렸다. 금색 화살표는 이동준의 컷백 {PN[dj]}개, 파란 화살표는 김승섭의 컷백 {PN[ks]}개다. 사진은 두 사람이 컷백을 시작한 자리의 평균에 놓았다. 아래가 전북 골문 쪽. {RULE}. 편집부 계산",
           players=[pl(round(mean(e["x"] for e in JCB if e["name"] == n), 1), py(mean(e["y"] for e in JCB if e["name"] == n)),
                       str(E.PLAYERS[n][1]), s, n=n, image=img(n)) for n, s in ((dj, "hot"), (ks, "sub"))],
           arrows=[(round(e["x"], 1), py(e["y"]), round(e["ex"], 1), py(e["ey"]), "hot" if e["name"] == dj else "sub", None, False, True)
                   for e in JCB if e["name"] in (dj, ks)],
           anim=False, span=6),
    ], teaser=f"이동준, 컷백 {PN[dj]}개"))

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "컷백이 들어간 말", [
            it("공격", "\"컷백! 완벽한 컷백이었습니다\"", "골라인 가까이까지 간 선수가 공을 뒤로 내줘 동료가 골문을 보고 찼다는 뜻이다(1면)."),
            it("공격", "\"바이라인까지 파고듭니다\"", "측면 선수가 골라인(바이라인) 쪽까지 들어갔다는 말이다. 컷백이나 먼 쪽 골대로 보내는 공이 나올 수 있다(5면)."),
            it("공격", "\"뒤로 내줬어요\"", "컷백을 짧게 부르는 말이다. 받는 사람의 머리·몸통·발 어느 부분도 공보다 상대 골라인에 가깝지 않으면 오프사이드 위치가 아니다(3면)."),
            it("수비", "\"컷백 자리를 아무도 안 막았어요\"", "수비가 모두 골문 쪽으로 물러서는 사이 페널티 마크 부근이 비었다는 뜻이다(4면)."),
            it("수비", "\"미드필더가 끝까지 따라 들어와야죠\"", "컷백이 올 자리로 뛰어드는 상대를 미드필더가 따라 내려와 막아야 한다는 말이다(4면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 컷백을 볼 때", [
            "첫째, 측면 선수가 페널티 지역 옆으로 파고들면 골문 앞이 아니라 페널티 마크 부근을 본다. 거기로 달려 들어오는 선수가 있으면 컷백이 나올 수 있다.",
            "둘째, 상대 수비의 몸 방향을 본다. 모두 자기 골문을 보고 뛰고 있으면 뒤에서 오는 선수를 놓치기 쉽다.",
            "셋째, 공이 뒤로 간 순간 받는 선수의 발을 본다. 공을 멈추지 않고 그대로 차면 수비가 다시 자리를 잡을 틈이 없다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 컷백으로 이름난 선수를 고르려 했다. 그러나 누가 컷백을 많이 했는지는 패스 위치 기록이 있어야 알 수 있고, 편집부가 가진 위치 기록은 2026 시즌뿐이다. 구단·연맹 자료나 기사로 확인한 것도 없었다.",
            "확인되지 않은 것을 적을 수는 없어 이번에는 비워 둔다. 골라인 앞에서 뒤로 내주던 전북 선수가 떠오른다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="컷백이 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("컷백", "골라인 가까이까지 들어간 선수가 공을 뒤로(상대 골라인에서 멀어지는 쪽으로) 내주는 패스"),
            ("크로스와 다른 점", "방향. 크로스는 측면에서 골문 앞으로, 컷백은 골라인 쪽에서 뒤로"),
            ("왜 골이 잘 나나", "수비는 자기 골문 쪽으로 달리며 등 뒤를 못 보고, 받는 사람은 골문을 보고 찬다(FIFA)"),
            ("오프사이드", "동료가 공을 차는 순간 머리·몸통·발 어느 부분도 공보다 상대 골라인에 가깝지 않으면 오프사이드 위치가 아니다(경기 규칙 11조)"),
            ("막는 법", "미드필더가 따라 내려오고, 센터백 한 명이 나와 막는다(FIFA)"),
            ("만드는 길", "윙어가 끝까지 · 풀백이 겹쳐 뛴다 · 공격수가 파고든다"),
            ("2026 전북", f"컷백 {cb['n']}개, 100개당 슈팅 {f1(cb['kr'])}개(크로스 {f1(cr['kr'])}개). 컷백을 받은 자리에서 찬 골 {GJ['cb']}골"),
            ("컷백 1위", f"이동준 {PN['이동준']}개 · 슈팅으로 이어진 컷백 1위 김승섭 {PK_['김승섭']}개"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "컷백 퀴즈", "items": [
            {"title": "컷백과 크로스를 가르는 가장 큰 차이는?", "text": "공이 가는 방향. 컷백은 골라인 쪽에서 뒤로 내준다"},
            {"title": "컷백을 받는 선수의 머리·몸통·발이 모두 공보다 상대 골라인에서 멀다. 오프사이드 위치인가?", "text": "아니다. 오프사이드 위치는 상대 진영에서 공과 뒤에서 둘째 상대 선수 둘 모두보다 상대 골라인에 가까울 때다"},
            {"title": "FIFA 트레이닝 센터가 꼽은, 컷백이 위험한 까닭은?", "text": "수비수들이 전속력으로 자기 골문 쪽으로 달리고 있어 등 뒤를 볼 수 없기 때문"},
            {"title": "2026 전북에서 컷백을 가장 많이 시도한 선수는?", "text": f"이동준 ({PN['이동준']}개, 편집부 기준)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '역습과 전환'이다.",
            "2편 '하프 스페이스', 5편 '오프사이드'를 함께 읽으면 이번 편의 컷백 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 골라인에서 뒤로 내주는 패스",
        "summary": "골라인 가까이까지 들어간 선수가 공을 뒤로 내주는 컷백이 크로스와 무엇이 다른지, 왜 골이 잘 나는지, 어떻게 만들고 막는지 그림으로 풀었다. 2026 전북과 상대 팀이 페널티 지역 안으로 보낸 공을 좌표로 나눠 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "골라인에서 뒤로 내주는 패스"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 컷백", "tagline": "THE CUT-BACK"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_10"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
