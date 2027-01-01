"""칼럼 '알고 보면 쉬운 축구' 14편 '기대 득점(xG)'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_14.py special/easy-14.json
    python scripts/bento_tools.py check special/easy-14.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 슈팅: TYPE_CD 'ST'. 자책골(OWN_GOAL_CODE 'Y')은 슈팅에서 뺀다. 골: TYPE_DETAIL_CD 'GL'.
- 기대 득점: 부가기록의 슈팅마다 붙은 EXPECTED_GOAL 값. 어떤 모델로 계산했는지는 자료에 적혀 있지 않다.
  값이 없는 슈팅(전북 2개, 상대 1개)은 기대 득점과 골을 견주는 숫자에서 뺀다. 페널티킥은 따로 센다.
- 슈팅 자리: 시작 좌표. 105m × 68m 경기장으로 환산. 골 에어리어(골라인에서 5.5m, 골대 안쪽에서 옆으로 5.5m),
  페널티 박스(16.5m). 박스 안은 골 에어리어 폭(두 옆선을 길게 늘인 것) 안쪽 = 박스 가운데, 바깥 = 박스 옆.
- 9월 9일 강원 원정은 전반 기록만 남아 있다(4편과 같다). 경기별 견주기에서는 뺀다.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events

NP = Path(__file__).resolve().parents[2]
PUB = "2027-01-04"
SEQ, LABEL, PART = 14, "14편", "기대 득점(xG)"
TITLE = "기대 득점(xG)"

E.PLAYERS.update({"이영재": ("20150104", 28), "모따": ("20230224", 99), "이탈로": ("20260365", 95)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

# ---------------------------------------------------------------- 숫자
EV = list(events())
GAMES = {e["GAME_ID"]: e["match"] for e in EV}
assert len(GAMES) == 38
HALF = "166"  # 9월 9일 강원 원정(전반 기록만)
assert GAMES[HALF]["date"] == "2026-09-09"

SH_ALL = [e for e in EV if e["kind"] == "ST"]
OWN = [e for e in SH_ALL if e["OWN_GOAL_CODE"] == "Y"]
SH = [e for e in SH_ALL if e["OWN_GOAL_CODE"] != "Y"]
assert len(OWN) == 2


def xg(e):
    return e["EXPECTED_GOAL"]


def has(e):
    return e.get("EXPECTED_GOAL") is not None


def gl(e):
    return e["detail"] == "GL"


def ispk(e):
    return e["TYPE_DETAIL_CD2"] == "PK"


GAX, GAY = 100 - 5.5 / 105 * 100, (3.66 + 5.5) / 68 * 100
BXX, BXY = 100 - 16.5 / 105 * 100, (3.66 + 16.5) / 68 * 100


def zone(e):
    x, d = e["x"], abs(e["y"] - 50)
    if x >= GAX and d <= GAY:
        return "ga"
    if x >= BXX and d <= BXY:
        return "boxc" if d <= GAY else "boxw"
    return "out"


def dist(e):
    return math.hypot((100 - e["x"]) * 1.05, (e["y"] - 50) * 0.68)


ZN = ("ga", "boxc", "boxw", "out")
ZNAME = {"ga": "골 에어리어 안", "boxc": "박스 가운데", "boxw": "박스 옆", "out": "박스 밖"}
DB = [(0, 6), (6, 11), (11, 16.5), (16.5, 25), (25, 200)]
DNAME = ["6m 안", "6~11m", "11~16.5m", "16.5~25m", "25m 넘게"]

T = {}
for us in (True, False):
    s = [e for e in SH if e["us"] == us]
    pk = [e for e in s if ispk(e)]
    npv = [e for e in s if not ispk(e) and has(e)]      # 견주는 데 쓰는 슈팅
    T[us] = {"shots": len(s), "goals": sum(map(gl, s)), "noval": sum(not has(e) for e in s), "noval_g": sum(gl(e) for e in s if not has(e)),
             "pk": len(pk), "pk_g": sum(map(gl, pk)), "pkx": sorted({round(xg(e), 3) for e in pk}),
             "n": len(npv), "g": sum(map(gl, npv)), "x": sum(map(xg, npv)),
             "z": {z: [e for e in npv if zone(e) == z] for z in ZN}, "list": npv}
    assert T[us]["n"] + T[us]["pk"] + T[us]["noval"] == T[us]["shots"]
    assert sum(len(v) for v in T[us]["z"].values()) == T[us]["n"]
J, O = T[True], T[False]
POOL = J["list"] + O["list"]
PZ = {z: [e for e in POOL if zone(e) == z] for z in ZN}
PD = [[e for e in POOL if lo <= dist(e) < hi] for lo, hi in DB]
assert sum(map(len, PD)) == len(POOL) == sum(map(len, PZ.values()))


def rate(l):
    return 100 * sum(map(gl, l)) / len(l)


def avgx(l):
    return sum(map(xg, l)) / len(l)


def f1(v):
    return f"{v:.1f}"


def f2(v):
    return f"{v:.2f}"


POOL_X, POOL_G = sum(map(xg, POOL)), sum(map(gl, POOL))

# 포털 합계와 견주기
_P = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
_c = _P["columns"]
_rows = [r for r in _P["rows"] if r[0] == "전북" and r[1] == "2026"]
PORT_SH = sum(int(r[_c["shots"]]) for r in _rows)
MIN = {r[_c["name"]]: int(r[_c["minutes"]]) for r in _rows}
PORT_G = {r[_c["name"]]: int(r[_c["goals"]]) for r in _rows}

# 선수
PL = defaultdict(list)
for e in J["list"]:
    PL[e["name"]].append(e)
PS = {n: {"n": len(l), "g": sum(map(gl, l)), "x": sum(map(xg, l)), "d": sum(map(dist, l)) / len(l),
          "box": sum(zone(e) != "out" for e in l), "m": MIN.get(n, 0)} for n, l in PL.items()}
BYX = sorted(PS, key=lambda n: -PS[n]["x"])
TOP = BYX[:7]
P90 = {n: 90 * PS[n]["x"] / PS[n]["m"] for n in PS if PS[n]["m"] >= 1000}
PER = {n: PS[n]["x"] / PS[n]["n"] for n in PS if PS[n]["n"] >= 20}
LOWG = Counter(e["name"] for e in J["list"] if gl(e) and xg(e) < 0.05)

# 경기별(9월 9일 강원 원정 제외): 기대 득점이 많았던 팀과 결과
XF, XA = defaultdict(float), defaultdict(float)
for e in SH:
    if has(e):
        (XF if e["us"] else XA)[e["GAME_ID"]] += xg(e)
RES, GF, GA = {}, 0, 0
for g, m in GAMES.items():
    h, a = map(int, m["score"].split(":"))
    f, c = (h, a) if m["home"] in ("전북", "전북현대") else (a, h)
    GF, GA = GF + f, GA + c
    RES[g] = "승" if f > c else "무" if f == c else "패"
MX = Counter((("앞" if XF[g] > XA[g] else "뒤"), RES[g]) for g in GAMES if g != HALF)
AHEAD = sum(v for (k, _), v in MX.items() if k == "앞")
BEHIND = sum(v for (k, _), v in MX.items() if k == "뒤")
G_MAX = max((g for g in GAMES if g != HALF), key=lambda g: XF[g])
G_LOW = max((g for g in GAMES if g != HALF), key=lambda g: XA[g] - XF[g] if RES[g] == "승" else -99)


def md(g):
    _, mo, d = GAMES[g]["date"].split("-")
    return f"{int(mo)}월 {int(d)}일"


def opp_name(m):
    return m["away"] if m["home"] in ("전북", "전북현대") else m["home"]


def ha(m):
    return "홈" if m["home"] in ("전북", "전북현대") else "원정"


def score(g):
    m = GAMES[g]
    h, a = m["score"].split(":")
    return f"{h}-{a}" if ha(m) == "홈" else f"{a}-{h}"


# 가장 큰 기회와 가장 작은 골
BIGMISS = max((e for e in J["list"] if not gl(e)), key=xg)
SMALLG = min((e for e in J["list"] if gl(e)), key=xg)

# 본문에 쓰는 핵심 숫자 확인
assert (J["shots"], O["shots"], PORT_SH) == (496, 432, 511)
assert (J["pk"], J["pk_g"], O["pk"], O["pk_g"]) == (4, 2, 7, 7) and J["pkx"] == O["pkx"] == [0.783]
assert (J["noval"], J["noval_g"], O["noval"], O["noval_g"]) == (2, 1, 1, 0)
assert (J["n"], J["g"], f1(J["x"])) == (490, 44, "53.6") and (O["n"], O["g"], f1(O["x"])) == (424, 30, "41.0")
assert (GF, GA) == (47, 40)
assert [len(PZ[z]) for z in ZN] == [69, 319, 172, 354] and [sum(map(gl, PZ[z])) for z in ZN] == [16, 39, 7, 12]
assert [f1(rate(PZ[z])) for z in ZN] == ["23.2", "12.2", "4.1", "3.4"]
assert [f2(avgx(PZ[z])) for z in ZN] == ["0.34", "0.13", "0.08", "0.04"]
RATIO = avgx(PZ["ga"]) / avgx(PZ["out"])
assert 7.5 < RATIO < 8.5  # 본문 "여덟 개쯤"
assert sum(map(gl, PD[4])) == 0 and len(PD[4]) == 130 and f1(rate(PD[0])) == "34.3"
# 각도 그림: 두 선수의 골문 가운데까지 거리가 비슷한지(105m × 68m, 그림 y는 0~64)
_d = lambda x, y: math.hypot((100 - x) * 1.05, (y - 32) / 64 * 68)
assert abs(_d(89, 32) - _d(98, 42.5)) < 1
assert TOP[:3] == ["티아고", "이승우", "모따"]
assert (PS["티아고"]["n"], PS["티아고"]["g"], f2(PS["티아고"]["x"])) == (51, 13, "9.38")
assert (PS["이승우"]["n"], PS["이승우"]["g"], f2(PS["이승우"]["x"])) == (58, 6, "6.76")
assert (PS["모따"]["n"], PS["모따"]["g"], f2(PS["모따"]["x"])) == (47, 5, "6.34")
assert max(P90, key=P90.get) == "티아고" and max(PER, key=PER.get) == "티아고"
assert sorted(PER, key=PER.get, reverse=True)[1] == "모따"
assert max(PS, key=lambda n: PS[n]["n"]) == "이승우" and max(PS, key=lambda n: PS[n]["g"] - PS[n]["x"]) == "티아고"
assert LOWG["이승우"] == 3
assert (MX[("앞", "승")], MX[("앞", "무")], MX[("앞", "패")], AHEAD) == (6, 8, 7, 21)
assert (MX[("뒤", "승")], MX[("뒤", "무")], MX[("뒤", "패")], BEHIND) == (7, 4, 5, 16)
assert GAMES[G_MAX]["date"] == "2026-11-21" and RES[G_MAX] == "패" and f2(XF[G_MAX]) == "3.25"
assert GAMES[G_LOW]["date"] == "2026-04-26" and RES[G_LOW] == "승"
assert BIGMISS["name"] == "이탈로" and BIGMISS["GAME_ID"] == G_MAX and SMALLG["name"] == "이탈로" and SMALLG["GAME_ID"] == HALF

# ---------------------------------------------------------------- 지면 도구
U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "Opta 애널리스트 '기대 득점이란' (2023.08.08)": "https://theanalyst.com/articles/what-is-expected-goals-xg",
    "분데스리가 공식 홈페이지 (2019.07.17)": "https://www.bundesliga.com/en/bundesliga/news/expected-goals-xg-model-what-is-it-and-why-is-it-useful-sportec-solutions-3177",
    "FIFA 트레이닝 센터 '기대 득점' (2022.11.11)": "https://fifatrainingcentre.com/en/fwc2022/efi-metrics/efi-metric--expected-goals.php",
    "국제축구평의회 경기 규칙 1조": "https://www.theifab.com/laws/latest/the-field-of-play/",
    "국제축구평의회 경기 규칙 10조": "https://www.theifab.com/laws/latest/determining-the-outcome-of-a-match/",
    "국제축구평의회 경기 규칙 14조": "https://www.theifab.com/laws/latest/the-penalty-kick/",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
OPTA, BL, FIFA = "Opta 애널리스트 '기대 득점이란' (2023.08.08)", "분데스리가 공식 홈페이지 (2019.07.17)", "FIFA 트레이닝 센터 '기대 득점' (2022.11.11)"
L1, L10, L14 = "국제축구평의회 경기 규칙 1조", "국제축구평의회 경기 규칙 10조", "국제축구평의회 경기 규칙 14조"
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
RULE_X = ("기대 득점은 부가기록이 슈팅마다 매긴 값을 더한 것이다. 어떤 모델로 계산했는지는 자료에 적혀 있지 않다. "
          "페널티킥과 자책골, 값이 없는 슈팅은 뺐다")
RULE_Z = ("자리는 슈팅을 찬 곳이다. 경기장을 105m × 68m로 보고, 골 에어리어 안, 페널티 박스 안에서 골 에어리어 폭 안쪽(박스 가운데)과 바깥쪽(박스 옆), "
          "박스 밖으로 나눴다")

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 슈팅·기대 득점·골 기록, 선수 출전 기록", "K리그 데이터포털"),
    ("기대 득점의 정의, 20개 넘는 변수, 페널티킥 0.79, 2012년 도입, 읽을 때 조심할 점", OPTA),
    ("분데스리가의 기대 득점 설명과 추적 자료", BL),
    ("FIFA의 기대 득점 정의", FIFA),
    ("골대 폭, 골 에어리어, 페널티 박스, 페널티 마크", L1),
    ("골의 정의", L10),
    ("페널티킥의 절차", L14),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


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
        assert 7 <= y <= 57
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


# 그림 좌표: 상대 골문 x=100, 골문 가운데 y=32. 기둥 y 28.6 · 35.4. 골 에어리어 x ≥ 94.8, y 23.4~40.6.
# 페널티 박스 x ≥ 84.3, y 13.0~51.0. 페널티 마크 x 89.5
GKT = opp(99.3, 32)
PL_, PR_ = 28.6, 35.4
PZN = {z: (f2(avgx(PZ[z])), f1(rate(PZ[z])), len(PZ[z]), sum(map(gl, PZ[z]))) for z in ZN}
# 구역 글자 자리 (x, y)
ZXY = {"ga": (97.2, 32), "boxc": (89, 32), "boxw": (90, 45.5), "out": (75, 32)}


def zone_notes(zs, key, s_hot="ga"):
    out = []
    for z in ZN:
        x, y = ZXY[z]
        out.append((x, y, key(z), "hot" if z == s_hot else "", True))
        if z == "boxw":
            out.append((x, 64 - y, key(z), "", True))
    out += [(99.0, 44, "골 에어리어", ""), (86, 24, "박스 가운데", ""), (86, 57, "박스 옆", ""), (86, 7, "박스 옆", ""), (70, 32, "박스 밖", "")]
    return out


def build_pages():
    PGS = []
    tg, lsw, mt = "티아고", "이승우", "모따"
    Tg = PS[tg]

    # ---------- 1면 ----------
    PGS.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:이승우:250702-2",
         "kicker": f"칼럼 {LABEL} · 슈팅 하나의 값", "title": TITLE,
         "dek": "같은 슈팅 한 개라도 골이 될 가능성은 다르다. 그 가능성을 숫자로 적은 것이 기대 득점이다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 이승우. 2026 시즌 전북에서 슈팅을 가장 많이 찼다(페널티킥을 뺀 부가기록 {PS[lsw]['n']}개, 8면)"},
        art([
            "경기가 끝나고 중계 화면에 숫자가 뜬다. 슈팅 15 대 6, 점유율 61 대 39, 그리고 xG 2.1 대 0.8. 해설자가 말한다. \"기대 득점으로는 훨씬 앞섰는데, 골이 안 들어갔네요.\"",
            "xG는 영어 expected goals를 줄인 말이다. 우리말로는 기대 득점이라고 한다. 슈팅 하나하나가 골이 될 가능성을 0에서 1 사이의 숫자로 매기고, 그것을 더한 값이다. 데이터 회사 Opta는 0.1짜리 기회라면 그런 자리에서 평균 열 번 차서 한 번 골이 된다는 뜻이라고 설명한다.",
            "슈팅 수만 세면 중거리 슈팅 한 개와 골문 앞 빈 골대에 미는 슈팅 한 개가 똑같이 '1'이다. 기대 득점은 두 슈팅을 다르게 센다. 그래서 어느 팀이 더 좋은 기회를 만들었는지 볼 때 쓴다.",
            "뒤쪽에서는 2026 시즌 전북 경기의 부가기록에 붙은 기대 득점 값과, 슈팅을 찬 자리마다 실제로 몇 번 골이 됐는지 직접 셌다(5면, 7면).",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("자리마다 다른 슈팅 한 개의 값",
           f"위가 상대 골문이다. 숫자는 그 구역에서 찬 슈팅 한 개의 평균 기대 득점이다. 2026 전북 경기에서 전북과 상대 팀이 찬 슈팅 {len(POOL)}개(페널티킥 제외)의 부가기록 값으로 셌다. "
           f"골문에 가까울수록, 가운데일수록 크다. {RULE_Z}. {NOTE}",
           players=[GKT], notes=zone_notes(ZN, lambda z: PZN[z][0]), anim=False, span=7),
        table("30초 요약", [
            ("기대 득점(xG)", "슈팅 하나가 골이 될 가능성을 0~1로 매긴 값. 그 합"),
            ("0.1이면", "비슷한 슈팅을 열 번 차면 평균 한 번 골"),
            ("무엇으로 매기나", "거리, 각도, 골키퍼 위치, 수비 압박, 슈팅 종류 등(Opta는 20개 넘는 변수)"),
            ("조심할 점", "한 경기 xG가 높다고 이겼어야 한다는 뜻은 아니다. 모델마다 값이 다르다"),
            ("2026 전북", f"기대 득점 {f1(J['x'])}, 실제 {J['g']}골 (페널티킥 뺌). 상대 팀 {f1(O['x'])}, {O['g']}골"),
            ("기대 득점 1위", f"{tg} {f2(Tg['x'])}, 실제 {Tg['g']}골"),
        ], span=5, caption="개념은 Opta·FIFA·분데스리가의 설명, 2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PGS.append(page("기대 득점은 무슨 말인가", [
        art([
            f"Opta는 기대 득점을 '과거의 비슷한 슈팅 정보를 써서 그 기회가 골이 될 가능성을 계산해 기회의 질을 재는 것'이라고 정의한다. 0은 골이 될 수 없는 기회, 1은 선수가 매번 넣을 것으로 기대되는 기회다. FIFA 트레이닝 센터는 '슈팅 한 번으로 골을 넣을 평균 확률'이라고 쓰고, 골 기회가 얼마나 어려운지 재는 '널리 받아들여진 기준'이 됐다고 덧붙였다.",
            "분데스리가 공식 홈페이지의 설명도 같다. 0.2짜리 기회는 20%의 확률로 골이 된다는 뜻이다. 같은 글은 가운데에서 가까이 찬 슈팅이 비스듬한 각도에서 머리로 한 슈팅보다 기대 득점이 높다고 예를 들었다.",
            "경기 규칙에는 기대 득점이 없다. 경기 규칙 10조가 정하는 것은 골 하나뿐이다. 공 전체가 두 골대 사이, 크로스바 아래로 골라인을 넘어야 골이다(골을 넣은 팀이 반칙이나 규칙 위반을 하지 않았어야 한다). 기대 득점은 골이 아니라, 골이 나올 가능성을 숫자로 적은 기록이다.",
            "한 팀의 기대 득점은 그 팀이 찬 슈팅의 값을 모두 더한 것이다. 0.3짜리 슈팅 세 개와 0.1짜리 슈팅 하나를 찼다면 그 경기 기대 득점은 1.0이다. 더한 값이 1이어도 꼭 한 골이 나온다는 뜻은 아니다. 0골일 수도, 세 골일 수도 있다.",
        ], span=7, title="슈팅 하나가 골이 될 가능성"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "말의 유래", "title": "기대 득점이 퍼진 길", "items": [
            {"date": "2012", "title": "Opta의 샘 그린", "text": "Opta는 기대 득점을 2012년 자사의 샘 그린이 처음 선보였다고 쓴다. 그 뒤 베팅 회사와 프로 구단이 먼저 받아들였다.", "source_name": OPTA, "source_url": U[OPTA]},
            {"date": "2019.07", "title": "분데스리가의 설명", "text": "분데스리가 공식 홈페이지가 독일축구리그(DFL) 그룹과 델타트레가 함께 세운 경기 데이터 회사 스포르텍 솔루션스(STS)의 기대 득점 모델을 소개했다. 사건 기록과 추적 자료를 합쳐 골키퍼 위치 같은 변수를 더한다고 썼다.", "source_name": BL, "source_url": U[BL]},
            {"date": "2022.11", "title": "FIFA의 월드컵 지표", "text": "FIFA 트레이닝 센터가 카타르 월드컵 분석 지표의 하나로 기대 득점을 정의했다.", "source_name": FIFA, "source_url": U[FIFA]},
            {"date": "2023.08", "title": "100만 개의 슈팅", "text": "Opta는 자기 모델이 40개 대회, 2018-19 시즌부터 2021-22 시즌까지의 슈팅 약 100만 개로 학습했다고 밝혔다. 스카이 스포츠, BBC '매치 오브 더 데이' 같은 방송도 기대 득점을 쓴다고 썼다.", "source_name": OPTA, "source_url": U[OPTA]},
        ]},
        box("헷갈리는 말", "슈팅 수, 유효 슈팅, 기대 득점", [
            "슈팅 수는 찬 횟수다. 먼 거리에서 찬 것과 골문 앞에서 찬 것이 똑같이 한 개다.",
            "유효 슈팅은 찬 뒤 공이 어디로 갔는지를 보고 센다. 기대 득점은 찬 순간까지의 정보로 매긴다. Opta는 모델이 '슈팅을 찬 바로 그 순간까지'의 변수를 쓴다고 썼다. 그래서 같은 슈팅이 골대를 맞든 골문 구석에 꽂히든 기대 득점은 같다.",
            "기대 득점은 골 가능성이다. 기대 득점 1.0은 '한 골을 넣어야 했다'가 아니라 '그런 기회를 여러 번 만들면 평균 한 골쯤 나온다'는 말이다.",
        ], span=6),
        box("규칙과 숫자", "골문 앞의 크기", [
            "골대 안쪽 사이는 7.32m, 크로스바 아래쪽 끝에서 땅까지는 2.44m다. 골 에어리어는 골대 안쪽에서 옆으로 5.5m, 골라인에서 앞으로 5.5m, 페널티 에어리어는 같은 방법으로 16.5m다. 페널티 마크는 두 골대 가운데에서 11m 떨어져 있다(경기 규칙 1조).",
            "이 칼럼은 슈팅 자리를 이 선들로 나눴다. 골 에어리어 안, 페널티 박스 안의 가운데(골 에어리어 두 옆선을 길게 늘인 사이)와 옆, 박스 밖이다(5면). 실제 경기장은 크기가 조금씩 다를 수 있어 105m × 68m로 보고 셌다.",
        ], span=6),
    ], teaser="슈팅 하나가 골이 될 가능성"))

    # ---------- 3면 왜 쓰나 ① ----------
    PGS.append(page("기대 득점은 왜 쓰나", [
        art([
            "기대 득점이 쓸모 있는 첫째 까닭은 슈팅 수가 숨기는 것을 보여 준다는 데 있다. 슈팅 20개를 모두 먼 거리에서 찬 팀과, 슈팅 5개를 모두 골문 앞에서 찬 팀이 있다고 하자. 슈팅 수로는 앞 팀이 네 배다. 그러나 골이 될 만한 기회는 뒤 팀이 더 많이 만들었을 수 있다.",
            f"1면 그림을 보자. 2026 전북 경기에서 박스 밖 슈팅 한 개의 평균 기대 득점은 {PZN['out'][0]}, 골 에어리어 안은 {PZN['ga'][0]}였다. 평균으로 치면 골 에어리어 안 슈팅 한 개가 박스 밖 슈팅 여덟 개쯤과 맞먹는다.",
            "무엇이 값을 바꾸나. Opta가 중요하다고 꼽은 변수는 골문까지의 거리와 각도, 골키퍼의 위치, 다른 선수들의 위치로 본 골문이 얼마나 트였는지, 상대 수비의 압박, 슈팅의 종류(어느 발로 찼는지, 발리나 헤더, 일대일인지), 경기 흐름(경기 중, 역습, 직접 프리킥, 코너킥, 스로인 등), 직전 행동(스루패스, 크로스 같은 도움의 종류)이다.",
            "역습은 11편, 코너킥과 프리킥은 13편에서 다뤘다. 같은 자리에서 찬 슈팅이라도 어떤 흐름에서 나왔느냐에 따라 값이 달라질 수 있다는 뜻이다.",
        ], span=12, title="슈팅 수가 숨기는 것"),
        vp("① 거리",
           f"금색 두 명이 같은 줄에서 찬다. 박스 밖에서 찬 슈팅과 골 에어리어 안에서 찬 슈팅이다. 1면의 구역 평균으로는 박스 밖 {PZN['out'][0]}, 골 에어리어 안 {PZN['ga'][0]}이다. 회색은 상대 골키퍼. 쉽게 그린 그림이다",
           players=[pl(74, 30, "", "hot"), pl(96, 33, "", "hot"), GKT],
           arrows=[(74, 30, 99.8, 30.5, "hot", 0), (96, 33, 99.8, 33.5, "hot", 0)],
           notes=[(70, 30, PZN["out"][0], "", True), (92, 39, PZN["ga"][0], "hot", True)], sync=True, span=4),
        vp("② 각도",
           "둘 다 골문에서 비슷하게 떨어져 있다. 가운데 선수에게는 두 골대 사이가 넓게 보이고, 골라인 가까이 옆에 선 선수에게는 좁게 보인다. 점선은 선수에서 두 골대까지 그은 선이다. 쉽게 그린 그림이다",
           players=[pl(89, 32, "", "hot"), pl(98, 42.5, "", "hot"), GKT],
           arrows=[(89, 32, 100, PL_, "", None, False, True), (89, 32, 100, PR_, "", None, False, True),
                   (98, 42.5, 100, PL_, "", None, False, True), (98, 42.5, 100, PR_, "", None, False, True)],
           notes=[(85, 32, "넓다", "hot"), (95, 47, "좁다", "")], anim=False, span=4),
        vp("③ 골문 앞의 사람들",
           "금색 선수가 슈팅하는 순간 회색 수비수가 달려와 앞을 막고, 골키퍼도 각도를 좁히러 나온다. 같은 자리라도 앞이 트였을 때보다 골이 될 가능성은 낮다. Opta는 수비 압박과 골키퍼 위치를 변수로 쓴다. 모두 같은 순간이다. 쉽게 그린 그림이다",
           players=[pl(87, 40, "", "hot"), opp(92, 35.5, fx=86, fy=47), opp(96.5, 33.5, fx=99.3, fy=32)],
           arrows=[(87, 40, 99.8, 30, "hot")], sync=True, span=4),
    ], teaser="슈팅 수가 숨기는 것"))

    # ---------- 4면 읽을 때 조심할 점 ----------
    gm, gl_ = G_MAX, G_LOW
    PGS.append(page("읽을 때 조심할 점", [
        art([
            "기대 득점은 편리하지만 잘못 읽기도 쉽다. Opta도 가장 흔한 오해가 한 경기 숫자를 읽을 때 나온다고 썼다. '한 경기에서 기대 득점이 더 높았다고 그 팀이 이겼어야 한다는 뜻은 아니다. 기대 득점은 기회의 질만 잴 뿐 경기의 예상 결과를 재지 않는다.'",
            f"2026 전북에도 본보기가 있다. {md(gm)} {opp_name(GAMES[gm])} {ha(GAMES[gm])} 경기에서 전북의 기대 득점은 {f2(XF[gm])}, 상대는 {f2(XA[gm])}이었다. 결과는 {score(gm)} 패배였다. 이 경기에는 부가기록이 {f2(xg(BIGMISS))}을 매긴 {BIGMISS['name']}의 슈팅도 있었지만 골이 되지 않았다. 반대로 {md(gl_)} {opp_name(GAMES[gl_])} {ha(GAMES[gl_])} 경기는 기대 득점 {f2(XF[gl_])} 대 {f2(XA[gl_])}로 뒤졌는데 {score(gl_)}로 이겼다.",
            "둘째, 이름에 속지 않는다. Opta는 '골이 확률 그대로 나오리라고 기대하는 것은 아니다'라고 썼다. 기대 득점 0.3짜리 슈팅에서 0.3골이 들어가지는 않는다. 슈팅 한 개에서 나오는 골은 0개 아니면 1개다.",
            "셋째, 모델마다 숫자가 다르다. 페널티킥은 공을 페널티 마크에 멈춰 놓고 차고, 수비팀 골키퍼는 공을 찰 때까지 차는 선수를 보고 두 골대 사이 골라인 위에 있어야 한다(경기 규칙 14조). Opta는 페널티킥을 축구에서 가장 한결같은 슈팅으로 보고 늘 0.79를 준다. 지난 기록에서 페널티킥이 골이 된 비율이다. 2026 K리그 부가기록은 페널티킥에 모두 0.783을 매겼다. 비슷하지만 같지 않다. 어떤 변수를 넣는지도 만드는 곳마다 다르다. 그래서 만든 곳이 다른 기대 득점을 나란히 놓고 견줄 때는 조심해야 한다.",
            "넷째, 슈팅이 없으면 기대 득점도 없다. 슈팅마다 값을 매기는 숫자여서, 골문 앞을 지나간 좋은 크로스도 아무도 차지 못하면 잡히지 않는다.",
        ], span=12, title="한 경기 숫자로 '이겼어야 했다'고 하지 않는다"),
        {"type": "bars", "span": 6, "rule_top": True, "title": "기대 득점과 결과가 엇갈린 두 경기", "items": [
            {"label": f"{md(gm)} 전북", "value": round(XF[gm], 2), "text": f"{f2(XF[gm])} · {score(gm).split('-')[0]}골", "state": "hot"},
            {"label": f"{md(gm)} {opp_name(GAMES[gm])}", "value": round(XA[gm], 2), "text": f"{f2(XA[gm])} · {score(gm).split('-')[1]}골"},
            {"label": f"{md(gl_)} 전북", "value": round(XF[gl_], 2), "text": f"{f2(XF[gl_])} · {score(gl_).split('-')[0]}골", "state": "hot"},
            {"label": f"{md(gl_)} {opp_name(GAMES[gl_])}", "value": round(XA[gl_], 2), "text": f"{f2(XA[gl_])} · {score(gl_).split('-')[1]}골"},
        ], "caption": f"경기 기대 득점은 부가기록이 두 팀의 슈팅마다 매긴 값을 더한 것이다(페널티킥 포함, 자책골 제외). 골은 경기 결과. {md(gm)}은 전북이 시즌에서 기대 득점이 가장 높았던 경기, {md(gl_)}은 이긴 경기 가운데 상대보다 기대 득점이 가장 많이 뒤졌던 경기다. {NOTE}"},
        vp("슈팅이 없으면 0",
           "오른쪽에서 금색 선수가 골문 앞을 가로지르는 낮은 크로스를 보낸다. 같은 순간 금색 공격수가 골문 앞으로 뛰어들지만 발이 닿지 않는다. 좋은 기회였지만 슈팅이 없어 기대 득점에는 아무것도 잡히지 않는다. 회색은 상대. 쉽게 그린 그림이다",
           players=[pl(94, 56, "", "hot"), pl(96.5, 30.5, "", "hot", fx=88, fy=34), opp(95, 37), GKT],
           arrows=[(94, 56, 97, 14, "hot")], sync=True, span=6),
    ], teaser="한 경기 숫자로 '이겼어야 했다'고 하지 않는다"))

    # ---------- 5면 어떻게 계산하나 ----------
    PGS.append(page("기대 득점은 어떻게 계산하나", [
        art([
            "원리는 단순하다. 지난 경기에서 나온 비슷한 슈팅을 많이 모아, 그 가운데 몇 번이 골이 됐는지 본다. 비슷한 자리에서 비슷하게 찬 슈팅 100개 가운데 12개가 골이었다면, 그런 슈팅 한 개의 값은 0.12쯤이 된다.",
            "실제 모델은 훨씬 많은 것을 함께 본다. Opta는 XGBoost라는 기계 학습 방법으로, 20개 넘는 변수가 골 가능성에 어떻게 영향을 주는지 계산한다고 밝혔다. 분데스리가의 STS는 선수들의 움직임을 따라간 추적 자료로 골키퍼 위치나 압박 같은 변수를 더한다. Opta는 여자 경기에는 따로 만든 모델을 쓴다고도 썼다.",
            f"편집부는 가장 단순한 방법을 직접 해 봤다. 2026 전북 리그 38경기에서 두 팀이 찬 슈팅 {len(POOL)}개(페널티킥 제외)를 찬 자리로 나누고, 실제로 골이 된 비율을 셌다. 골 에어리어 안은 {PZN['ga'][2]}개 가운데 {PZN['ga'][3]}골로 {PZN['ga'][1]}%, 박스 가운데는 {PZN['boxc'][1]}%, 박스 옆은 {PZN['boxw'][1]}%, 박스 밖은 {PZN['out'][1]}%였다.",
            f"골문까지의 거리로 나누면 더 뚜렷하다. 6m 안에서 찬 슈팅은 {f1(rate(PD[0]))}%가 골이 됐고, 25m를 넘는 곳에서 찬 {len(PD[4])}개는 한 골도 되지 않았다.",
            f"부가기록의 기대 득점 값도 구역의 순서가 골 비율과 같다. 골 에어리어 안이 가장 크고 박스 밖이 가장 작다. 다만 두 팀 슈팅의 기대 득점을 모두 더하면 {f1(POOL_X)}인데 실제 골은 {POOL_G}골로 더 적었다. 이 값이 K리그1 전체에서도 골보다 큰지는 전북 경기만으로는 알 수 없다.",
        ], span=12, title="비슷한 슈팅을 모아 골 비율을 본다"),
        vp("찬 자리별 실제 골 비율",
           f"위가 상대 골문이다. 큰 숫자는 그 구역에서 찬 슈팅 가운데 골이 된 비율이다. 전북과 상대 팀이 찬 {len(POOL)}개(페널티킥, 자책골, 값이 없는 슈팅 제외)를 합쳐 셌다. "
           + " · ".join(f"{ZNAME[z]} {PZN[z][2]}개 중 {PZN[z][3]}골" for z in ZN) + f". {RULE_Z}. {NOTE}",
           players=[GKT], notes=zone_notes(ZN, lambda z: PZN[z][1] + "%"), anim=False, span=6),
        {"type": "bars", "span": 6, "rule_top": True, "title": "골문까지 거리별 골 비율", "items": [
            {"label": DNAME[i], "value": round(rate(PD[i]), 1), "text": f"{f1(rate(PD[i]))}% ({sum(map(gl, PD[i]))}/{len(PD[i])})", "state": "hot" if i == 0 else ""} for i in range(5)
        ], "caption": f"거리는 슈팅을 찬 곳에서 골문 가운데까지다(105m × 68m로 환산). 전북과 상대 팀 슈팅 {len(POOL)}개를 합쳤다. {NOTE}"},
        table("구역별 골 비율과 부가기록 기대 득점 (편집부 계산)", [
            (ZNAME[z], f"슈팅 {PZN[z][2]}개 · 골 {PZN[z][3]} · 골 비율 {PZN[z][1]}% · 평균 기대 득점 {PZN[z][0]}") for z in ZN
        ], span=12, caption=f"골 비율은 실제로 골이 된 슈팅의 비율, 평균 기대 득점은 부가기록 값의 평균이다. {RULE_X}. {RULE_Z}. {NOTE}"),
    ], teaser="비슷한 슈팅을 모아 골 비율을 본다"))

    # ---------- 6면 세계 ----------
    PGS.append(page("세계는 어떻게 쓰나", [
        lst("세계의 본보기", "기대 득점을 만들고 쓰는 곳", [
            it("데이터 회사", "Opta", "2012년 샘 그린이 기대 득점을 선보였다고 쓰는 곳이다. 슈팅 약 100만 개로 학습한 모델에 20개 넘는 변수를 쓰고, 골키퍼 위치를 변수로 넣은 점을 특징으로 꼽는다. 페널티킥은 늘 0.79다.", OPTA),
            it("분데스리가", "스포르텍 솔루션스(STS)", "독일축구리그(DFL) 그룹과 델타트레가 함께 세운 경기 데이터 회사다. 분데스리가 공식 홈페이지는 STS가 사건 기록과 추적 자료를 합쳐 골키퍼 위치나 슈팅하는 선수가 받는 압박 같은 변수를 더한다고 설명했다.", BL),
            it("FIFA", "월드컵 분석 지표", "FIFA 트레이닝 센터는 2022년 카타르 월드컵 분석 지표를 소개하며 기대 득점을 '슈팅 한 번으로 골을 넣을 평균 확률'로 정의했다.", FIFA),
            it("방송", "중계 화면의 xG", "Opta는 스카이 스포츠, BBC '매치 오브 더 데이', beIN 스포츠, NBC 같은 방송이 기대 득점을 정규로 다룬다고 썼다.", OPTA),
        ], span=6, rule=False, caption="기대 득점은 선수의 역할이 아니라 기록이어서, 이번 편은 대표 선수 대신 그 기록을 만들고 쓰는 곳을 골랐다"),
        box("읽는 법", "시즌 숫자로 본다", [
            "Opta는 기대 득점이 '그래도 하나의 지표일 뿐'이고 '경기를 이기게 하는 것은 실제 골'이라고 썼다. 대신 골이 얼마나 뜻밖이었는지는 설명할 수 있다고 했다.",
            "한 경기보다 여러 경기를 모아 볼 때 쓸모가 커진다. 슈팅 하나의 결과는 0 아니면 1이어서 몇 경기만으로는 숫자가 크게 흔들린다. 수백 개를 모으면 그 팀이 어떤 기회를 얼마나 만드는지 더 잘 보인다. 7면과 8면의 전북 숫자도 시즌 전체로 셌다.",
            "선수의 골이 기대 득점보다 많으면 주어진 기회보다 많이 넣었다는 뜻이다. 그것이 마무리 솜씨 때문인지, 한 시즌의 운인지는 숫자 하나로 가를 수 없다.",
        ], span=6, rule=False),
        vp("같은 크로스, 다른 마무리",
           "분데스리가 공식 홈페이지가 든 예에 편집부가 크로스 장면을 붙여 쉽게 그렸다. 같은 글은 가운데에서 가까이 찬 슈팅이 비스듬한 각도의 헤더보다 기대 득점이 높다고 썼다. 두 경우를 차례로 보여 준다. 먼저 오른쪽 크로스를 금색 선수가 골대 옆 비스듬한 자리에서 머리로 받고, 다음에는 같은 크로스를 다른 금색 선수가 골문 가운데 가까이에서 발로 찬다",
           players=[pl(94, 58, "", "hot"), pl(97.5, 42, "", "hot", fx=92, fy=46, step=0), pl(94, 30, "", "hot", fx=86, fy=32, step=0), opp(95, 36), GKT],
           arrows=[(94, 58, 97.5, 42.5, "hot", 0), (97.5, 42, 99.8, 35, "", 1), (94, 58, 94.4, 30.5, "hot", 2), (94, 30, 99.8, 30, "hot", 3)], span=12),
    ], teaser="기대 득점을 만들고 쓰는 곳"))

    # ---------- 7면 2026 전북 ----------
    jz, oz = J["z"], O["z"]
    PGS.append(page("2026 전북의 기대 득점", [
        art([
            f"2026 K리그 부가기록에는 슈팅마다 기대 득점 값이 붙어 있다. 리그 38경기에서 전북은 슈팅 {J['shots']}개를 찼다(자책골 제외). K리그 데이터포털의 선수별 슈팅 합계는 {PORT_SH}개로 {PORT_SH - J['shots']}개 차이가 난다. 9월 9일 강원 원정의 후반 기록이 없는 것도 한 까닭이다.",
            f"페널티킥을 뺀 슈팅 {J['n']}개의 기대 득점을 더하면 {f1(J['x'])}이고, 그 슈팅에서 나온 골은 {J['g']}골이다. 같은 38경기의 상대 팀은 {O['n']}개, 기대 득점 {f1(O['x'])}, {O['g']}골이다. 기대 득점은 전북이 상대보다 {f1(J['x'] - O['x'])} 많았고, 골도 {J['g'] - O['g']}골 많았다.",
            f"두 팀 모두 골이 기대 득점보다 적었다. 5면에서 본 대로 이 자료에서는 두 팀을 합쳐도 골이 기대 득점보다 적다. 그래서 전북의 마무리가 나빴다고 바로 말할 수는 없다. 같은 자료로 견주면 전북은 기대 득점의 {f1(100 * J['g'] / J['x'])}%, 상대 팀은 {f1(100 * O['g'] / O['x'])}%를 골로 만들었다.",
            f"구역별로 보면 차이가 난 곳은 골 에어리어 안이다. 전북은 {len(jz['ga'])}개 가운데 {sum(map(gl, jz['ga']))}골({f1(rate(jz['ga']))}%), 상대 팀은 {len(oz['ga'])}개 가운데 {sum(map(gl, oz['ga']))}골({f1(rate(oz['ga']))}%)이었다. 다만 슈팅 수가 서른 개 남짓이어서 몇 골만 달라져도 비율이 크게 바뀐다.",
            f"경기별로는 9월 9일 강원 원정을 뺀 37경기 가운데 전북의 기대 득점이 상대보다 높았던 경기가 {AHEAD}경기다. 그 가운데 이긴 것은 {MX[('앞', '승')]}경기, 비긴 것 {MX[('앞', '무')]}경기, 진 것 {MX[('앞', '패')]}경기다. 기대 득점이 뒤졌던 {BEHIND}경기에서는 {MX[('뒤', '승')]}승 {MX[('뒤', '무')]}무 {MX[('뒤', '패')]}패였다. 4면에서 말한 대로 한 경기의 기대 득점은 결과를 말해 주지 않는다.",
            f"페널티킥은 전북이 {J['pk']}번 차서 {J['pk_g']}골, 상대 팀이 {O['pk']}번 차서 {O['pk_g']}골이다. 부가기록은 페널티킥 하나하나에 모두 {J['pkx'][0]}을 매겼다. 부가기록에는 어느 발로 찼는지, 수비가 어디 있었는지 같은 정보가 없어 그런 기준으로는 셀 수 없다.",
        ], span=6, title=f"기대 득점 {f1(J['x'])}, 실제 {J['g']}골"),
        vp("전북 슈팅, 찬 자리별 골 비율",
           f"위가 상대 골문이다. 전북 슈팅 {J['n']}개의 구역별 골 비율. " + " · ".join(f"{ZNAME[z]} {len(jz[z])}개 중 {sum(map(gl, jz[z]))}골" for z in ZN) + f". {RULE_X}. {RULE_Z}. {NOTE}",
           players=[GKT], notes=zone_notes(ZN, lambda z: f1(rate(jz[z])) + "%"), anim=False, span=6, rule=False),
        vp("상대 팀 슈팅, 찬 자리별 골 비율",
           f"같은 38경기에서 전북을 상대한 팀들의 슈팅 {O['n']}개. 위가 공격하는 쪽 골문이다. " + " · ".join(f"{ZNAME[z]} {len(oz[z])}개 중 {sum(map(gl, oz[z]))}골" for z in ZN) + f". {RULE_X}. {RULE_Z}. {NOTE}",
           players=[GKT], notes=zone_notes(ZN, lambda z: f1(rate(oz[z])) + "%", s_hot=None), anim=False, span=6),
        {"type": "bars", "span": 6, "rule_top": True, "title": "기대 득점과 실제 골 (페널티킥 제외)", "items": [
            {"label": "전북 기대 득점", "value": round(J["x"], 1), "text": f1(J["x"]), "state": "hot"},
            {"label": "전북 골", "value": J["g"], "text": f"{J['g']}골", "state": "hot"},
            {"label": "상대 기대 득점", "value": round(O["x"], 1), "text": f1(O["x"])},
            {"label": "상대 골", "value": O["g"], "text": f"{O['g']}골"},
        ], "caption": f"{RULE_X}. 값이 없는 슈팅은 전북 {J['noval']}개(그 가운데 골 {J['noval_g']}개), 상대 {O['noval']}개. 실제 시즌 득실은 전북 {GF}골, 상대 {GA}골이다. {NOTE}"},
        table("전북과 상대 팀 (편집부 계산)", [
            ("슈팅 (자책골 제외)", f"전북 {J['shots']}개 · 상대 {O['shots']}개"),
            ("페널티킥 뺀 슈팅 (값 있는 것)", f"전북 {J['n']}개 · 상대 {O['n']}개"),
            ("기대 득점", f"전북 {f1(J['x'])} · 상대 {f1(O['x'])}"),
            ("실제 골", f"전북 {J['g']}골 · 상대 {O['g']}골"),
            ("슈팅 한 개의 평균 기대 득점", f"전북 {f2(J['x'] / J['n'])} · 상대 {f2(O['x'] / O['n'])}"),
            ("박스 안에서 찬 슈팅의 비율", f"전북 {f1(100 * (J['n'] - len(jz['out'])) / J['n'])}% · 상대 {f1(100 * (O['n'] - len(oz['out'])) / O['n'])}%"),
            ("페널티킥", f"전북 {J['pk']}번 {J['pk_g']}골 · 상대 {O['pk']}번 {O['pk_g']}골"),
            ("기대 득점이 앞선 경기의 결과", f"{AHEAD}경기 {MX[('앞', '승')]}승 {MX[('앞', '무')]}무 {MX[('앞', '패')]}패 (9월 9일 제외)"),
        ], span=6, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. 경기별 견주기의 기대 득점은 페널티킥을 넣고 자책골을 뺀 값이다. {RULE_X}. {NOTE}"),
    ], teaser=f"기대 득점 {f1(J['x'])}, 실제 {J['g']}골"))

    # ---------- 8면 선수 ----------
    FIG_Y = [9, 20.5, 32, 43.5, 55]
    f5 = TOP[:5]
    FIG = {n: (round(100 - PS[n]["d"] / 1.05, 1), FIG_Y[i]) for i, n in enumerate(f5)}
    for a in FIG:
        for b in FIG:
            if a < b:
                assert ((FIG[a][0] - FIG[b][0]) ** 2 + (FIG[a][1] - FIG[b][1]) ** 2) ** 0.5 >= 9, (a, b)
    top_p90 = sorted(P90, key=P90.get, reverse=True)[:3]
    Ls, Mt = PS[lsw], PS[mt]
    assert min(f5, key=lambda n: PS[n]['d']) == mt
    PGS.append(page("전북에서 기회를 가장 많이 만난 선수", [
        art([
            f"2026 전북에서 기대 득점이 가장 높은 선수는 {tg}다. 페널티킥을 뺀 슈팅 {Tg['n']}개의 기대 득점이 {f2(Tg['x'])}이고, 그 슈팅으로 {Tg['g']}골을 넣었다. 팀 기대 득점 {f1(J['x'])}의 {f1(100 * Tg['x'] / J['x'])}%다. 그래서 골이 될 기회를 가장 많이 만난 선수로 {tg}를 꼽았다. 기준은 페널티킥을 뺀 기대 득점의 합이다.",
            f"{tg}는 다른 숫자에서도 1위다. 1,000분 이상 뛴 선수 가운데 90분당 기대 득점이 {f2(P90[tg])}로 가장 높고, 슈팅 20개 이상인 선수 가운데 슈팅 한 개의 평균 기대 득점도 {f2(PER[tg])}로 가장 높다. 슈팅을 찬 자리의 골문까지 평균 거리는 {f1(Tg['d'])}m였다. 골은 기대 득점보다 {f1(Tg['g'] - Tg['x'])}골 많았다. 팀에서 그 차이가 가장 큰 선수다.",
            f"슈팅을 가장 많이 찬 선수는 {lsw}다. {Ls['n']}개로 기대 득점 {f2(Ls['x'])}, {Ls['g']}골이다. 기대 득점과 골이 거의 같다. 평균 거리는 {f1(Ls['d'])}m로 {tg}보다 멀다. 그의 골 가운데 {LOWG[lsw]}골은 부가기록 값이 0.05에 못 미치는 슈팅에서 나왔다.",
            f"{mt}는 {Mt['n']}개로 기대 득점 {f2(Mt['x'])}, {Mt['g']}골이다. 슈팅 한 개의 평균 기대 득점 {f2(PER[mt])}는 {tg} 다음이다(슈팅 20개 이상). 슈팅을 찬 자리의 골문까지 평균 거리도 {f1(Mt['d'])}m로 기대 득점 상위 다섯 명 가운데 가장 가깝다.",
            f"기대 득점과 골이 가장 크게 엇갈린 장면도 전북에 있다. 시즌에서 가장 높은 값({f2(xg(BIGMISS))})이 매겨진 전북 슈팅은 {md(BIGMISS['GAME_ID'])} {opp_name(BIGMISS['match'])} {ha(BIGMISS['match'])} 경기의 {BIGMISS['name']} 슈팅으로, 골이 되지 않았다. 골이 된 전북 슈팅 가운데 가장 낮은 값({f2(xg(SMALLG))})도 {SMALLG['name']}의 {md(SMALLG['GAME_ID'])} {opp_name(SMALLG['match'])} {ha(SMALLG['match'])} 골이다.",
        ], span=12, title=f"{tg}, 기회를 가장 많이 만나고 가장 많이 넣었다"),
        cut(tg, f2(Tg["x"]), ["기대 득점 팀 1위", f"슈팅 {Tg['n']}개 · {Tg['g']}골"], span=4),
        cut(lsw, f"{Ls['n']}", ["슈팅 팀 1위", f"기대 득점 {f2(Ls['x'])} · {Ls['g']}골"], span=4),
        cut(mt, f2(PER[mt]), ["슈팅 한 개 평균 기대 득점 2위", f"슈팅 20개 이상 · {Mt['n']}개 {Mt['g']}골"], span=4),
        table("기대 득점이 높은 전북 선수 (페널티킥 제외)", [
            (n, f"슈팅 {PS[n]['n']}개 · 기대 득점 {f2(PS[n]['x'])} · {PS[n]['g']}골 · 평균 거리 {f1(PS[n]['d'])}m"
                + (f" · 90분당 {f2(P90[n])}" if n in P90 else "")) for n in TOP
        ], span=7, caption=f"90분당 숫자는 K리그 데이터포털의 출전 시간으로 나눴다(1,000분 이상만). 90분당 기대 득점 상위는 {', '.join(f'{n} {f2(P90[n])}' for n in top_p90)}. {RULE_X}. {NOTE}"),
        vp("골문까지 평균 거리로 세운 다섯 명",
           f"기대 득점이 높은 전북 선수 다섯 명을 세웠다. 위가 상대 골문이다. 위아래 높이는 그 선수가 찬 슈팅(페널티킥 제외)의 골문까지 평균 거리다. "
           + ", ".join(f"{n} {f1(PS[n]['d'])}m" for n in f5) + ". 좌우는 겹치지 않게 벌려 놓은 것으로 실제로 찬 쪽이 아니다. 금색은 기대 득점 상위 세 명. " + NOTE,
           players=[pl(*FIG[n], str(E.PLAYERS[n][1]), "hot" if n in TOP[:3] else None, n=n, image=img(n)) for n in f5] + [GKT],
           anim=False, span=5),
        {"type": "scatter", "span": 12, "rule_top": True, "title": "전북 선수의 기대 득점과 실제 골 (슈팅 10개 이상)",
         "xlabel": "기대 득점(페널티킥 제외)", "ylabel": "골(페널티킥 제외)",
         "axes": {"x0": 0, "x1": 10, "y0": 0, "y1": 14, "xstep": 2, "ystep": 2},
         "items": [{"label": n, "x": round(PS[n]["x"], 2), "y": PS[n]["g"], "state": "hot" if n in TOP[:3] else ""} for n in PS if PS[n]["n"] >= 10],
         "caption": f"점 하나가 선수 한 명이다. 오른쪽 위로 갈수록 기회도 골도 많다. 기대 득점과 골이 같은 선수는 가로 숫자와 세로 숫자가 같다. {RULE_X}. {NOTE}"},
    ], teaser=f"{tg}, 기회를 가장 많이 만나고 가장 많이 넣었다"))

    # ---------- 9면 중계 ----------
    PGS.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "기대 득점이 들어간 말", [
            it("경기 뒤", "\"기대 득점으로는 앞섰습니다\"", "더 좋은 기회를 더 많이 만들었다는 뜻이다. 이겼어야 했다는 뜻은 아니다(4면)."),
            it("슈팅", "\"xG 0.05짜리 슈팅이 들어갔어요\"", "그런 자리에서 평균 스무 번 차면 한 번 골이 되는 어려운 슈팅을 넣었다는 말이다(2면)."),
            it("슈팅", "\"슈팅은 많았지만 기대 득점은 낮네요\"", "먼 거리나 좁은 각도처럼 골이 되기 어려운 자리에서 많이 찼다는 뜻이다(3면)."),
            it("선수", "\"기대 득점보다 많이 넣고 있어요\"", "주어진 기회보다 골이 많다는 말이다. 솜씨인지 운인지는 숫자 하나로 가를 수 없다(6면)."),
            it("수비", "\"상대에게 준 기대 득점이 낮습니다\"", "상대가 골이 될 만한 자리에서 슈팅하지 못하게 막았다는 뜻이다."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 슈팅을 볼 때", [
            "첫째, 슈팅이 나올 때마다 찬 자리를 본다. 박스 밖인지, 박스 안 가운데인지, 골 에어리어 안인지만 가려도 그 슈팅의 값이 대강 보인다(5면).",
            "둘째, 슈팅 직전에 골문 앞이 트였는지 본다. 수비수가 앞을 막았는지, 골키퍼가 얼마나 나와 있었는지에 따라 같은 자리의 슈팅도 값이 달라진다(3면).",
            "셋째, 경기가 끝나면 점수와 기대 득점을 함께 본다. 한 경기로 판단하지 말고 몇 경기를 모아 본다(4면, 6면).",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 기대 득점이 높았던 선수를 고르려 했다. 그러나 편집부가 가진 슈팅별 기대 득점 값은 2026 시즌 부가기록뿐이다. 지난 시즌의 숫자를 확인할 공식 자료를 찾지 못했다.",
            "확인되지 않은 것을 적을 수는 없어 비워 둔다. 골문 앞에서 기회를 놓치지 않던 전북의 골잡이, 어려운 자리에서 넣던 선수가 떠오른다면 댓글로 남겨 주기 바란다.",
        ], span=12),
    ], teaser="기대 득점이 들어간 말"))

    # ---------- 10면 정리 ----------
    PGS.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("기대 득점(xG)", "슈팅 하나가 골이 될 가능성을 0~1로 매긴 값, 그리고 그 합"),
            ("계산하는 법", "비슷한 슈팅을 많이 모아 골이 된 비율을 본다. Opta는 20개 넘는 변수를 쓴다"),
            ("값을 바꾸는 것", "거리, 각도, 골키퍼 위치, 수비 압박, 슈팅 종류, 경기 흐름, 직전 패스"),
            ("조심할 점", "한 경기 숫자로 결과를 말하지 않는다. 모델마다 다르다. 슈팅이 없으면 잡히지 않는다"),
            ("찬 자리별 골 비율", " · ".join(f"{ZNAME[z]} {PZN[z][1]}%" for z in ZN) + " (2026 전북 경기 두 팀)"),
            ("2026 전북", f"기대 득점 {f1(J['x'])}, {J['g']}골. 상대 팀 {f1(O['x'])}, {O['g']}골 (페널티킥 제외)"),
            ("전북의 사람들", f"기대 득점 {tg} {f2(Tg['x'])} · 슈팅 {lsw} {Ls['n']}개 · 슈팅 한 개 평균 {mt} {f2(PER[mt])}"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "기대 득점 퀴즈", "items": [
            {"title": "기대 득점 0.1짜리 슈팅은 평균 몇 번 차면 한 번 골이 되나?", "text": "열 번 (Opta의 설명)"},
            {"title": "Opta가 페널티킥 하나에 늘 매기는 기대 득점은?", "text": "0.79 (2026 K리그 부가기록은 0.783)"},
            {"title": "한 경기에서 기대 득점이 더 높은 팀은 이겼어야 했나?", "text": "아니다. 기대 득점은 기회의 질을 잴 뿐 경기 결과를 재지 않는다 (Opta)"},
            {"title": "2026 전북에서 페널티킥을 뺀 기대 득점이 가장 높은 선수는?", "text": f"{tg} ({f2(Tg['x'])}, 편집부 계산)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '박스 투 박스'다.",
            "11편 '역습과 전환', 13편 '세트피스'를 함께 읽으면 어떤 흐름에서 좋은 슈팅이 나오는지 더 잘 보인다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PGS


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 슈팅 하나가 골이 될 가능성",
        "summary": "기대 득점(xG)이 무엇이고 어떻게 계산하며 읽을 때 무엇을 조심해야 하는지 그림으로 풀었다. 2026 전북과 상대 팀의 슈팅을 찬 자리별로 나눠 실제 골 비율과 부가기록의 기대 득점을 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "슈팅 하나에 매기는 값"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 기대 득점", "tagline": "EXPECTED GOALS"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_14"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
