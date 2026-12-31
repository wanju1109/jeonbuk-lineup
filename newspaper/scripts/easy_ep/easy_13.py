"""칼럼 '알고 보면 쉬운 축구' 13편 '세트피스'를 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_13.py special/easy-13.json
    python scripts/bento_tools.py check special/easy-13.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 코너킥: 부가기록에서 TYPE_DETAIL_CD2 가 'CK'인 이벤트(모두 패스 기록). 프리킥: 'FK'. 페널티킥 골: 골(GL) + 'PK'.
- 코너킥이 끝난 자리: 이벤트의 끝 좌표. 페널티 박스(골라인에서 16.5m, 골대 안쪽에서 옆으로 16.5m) 밖이면 '박스 밖'.
  박스 안이면 골대 기둥(골문 가운데에서 3.66m)을 기준으로 차는 쪽 기둥 바깥 = 니어 포스트 쪽, 두 기둥 사이 = 골대 사이,
  먼 쪽 기둥 바깥 = 파 포스트 쪽. 왼쪽에서 찬 것과 오른쪽에서 찬 것을 같은 기준(차는 쪽에서 가까운가 먼가)으로 합친다.
- 세트피스 골: 페널티킥이 아닌 골 가운데, 득점한 팀이 같은 전·후반에 코너킥 또는 프리킥을 찬 뒤 10초 안에 들어간 골.
  자책골은 득을 본 팀의 골로 본다. 이 기준으로 걸리는 자책골은 없다.
- 공은 사람이 뛴 길이 아니라 부가기록에 남은 행동만 센다. 지역 방어인지 대인 방어인지는 이 자료로 알 수 없다.
- 9월 9일 강원 원정은 전반 기록만 남아 있다(4편과 같다). 3월 18일 안양 홈은 부가기록의 골이 경기 결과와 다르다(12편).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events

NP = Path(__file__).resolve().parents[2]
PUB = "2027-01-03"
SEQ, LABEL, PART = 13, "13편", "세트피스"
TITLE = "세트피스"

E.PLAYERS.update({"이영재": ("20150104", 28), "모따": ("20230224", 99), "박지수": ("20130142", 5)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

# ---------------------------------------------------------------- 숫자
EV = list(events())
GAMES = {e["GAME_ID"] for e in EV}
assert len(GAMES) == 38
MATCH = {e["GAME_ID"]: e["match"] for e in EV}


def tt(e):
    return e["PERIOD_ID"], e["MIN_TIME"] * 60 + e["SEC_TIME"]


PW = 3.66 / 68 * 100                     # 골문 가운데에서 기둥까지(y, %)
BOXX, BOXY = 100 - 16.5 / 105 * 100, (3.66 + 16.5) / 68 * 100
CK = [e for e in EV if e["TYPE_DETAIL_CD2"] == "CK"]
FK = [e for e in EV if e["TYPE_DETAIL_CD2"] == "FK"]
assert all(e["kind"] == "PS" for e in CK)


def zone(e):
    """코너킥이 끝난 자리: out(박스 밖) / near / mid / far"""
    side = -1 if e["y"] < 50 else 1
    if not (e["ex"] >= BOXX and abs(e["ey"] - 50) <= BOXY):
        return "out"
    off = (e["ey"] - 50) * side   # +면 차는 쪽
    return "near" if off > PW else "far" if off < -PW else "mid"


ZN = ("near", "mid", "far", "out")
C = {}
for us in (True, False):
    ck = [e for e in CK if e["us"] == us]
    assert all(e["ex"] is not None for e in ck)
    z = Counter(zone(e) for e in ck)
    C[us] = {"n": len(ck), "z": z, "left": sum(e["y"] < 50 for e in ck), "right": sum(e["y"] >= 50 for e in ck),
             "ok": sum(e["detail"] in ("PSS", "STCS", "OPCS") for e in ck), "kp": sum(e["KEYPASS_YN_CD"] == "Y" for e in ck),
             "who": Counter(e["name"] for e in ck),
             "kpz": Counter(zone(e) for e in ck if e["KEYPASS_YN_CD"] == "Y")}
    assert sum(z.values()) == len(ck) and C[us]["left"] + C[us]["right"] == len(ck)
    fa = [e for e in FK if e["us"] == us and e["x"] >= 200 / 3]
    # 짧은 코너(편집부 기준): 박스 밖에서 끝났고, 찬 자리에서 끝난 자리까지 25m 안쪽(105m × 68m로 환산)
    C[us]["short"] = sum(1 for e in ck if zone(e) == "out" and (((e["ex"] - e["x"]) * 1.05) ** 2 + ((e["ey"] - e["y"]) * 0.68) ** 2) ** 0.5 <= 25)
    C[us]["out_ok"] = sum(1 for e in ck if zone(e) == "out" and e["detail"] in ("PSS", "STCS", "OPCS"))
    C[us]["fk"] = sum(1 for e in FK if e["us"] == us)
    C[us]["fk3"] = len(fa)
    C[us]["fk3who"] = Counter(e["name"] for e in fa)
    C[us]["fk3pass"] = sum(1 for e in fa if e["kind"] == "PS")
    C[us]["fk3shot"] = sum(1 for e in fa if e["kind"] == "ST")
    assert C[us]["fk3pass"] + C[us]["fk3shot"] == len(fa)

# 골과 세트피스 골
G = [e for e in EV if e["kind"] == "ST" and e["detail"] == "GL"]


def ben(g):  # 득을 본 팀이 전북인가
    return g["us"] != (g["OWN_GOAL_CODE"] == "Y")


SP = CK + FK
SPG = []   # (종류, 골, 직전 세트피스)
for g in G:
    if g["TYPE_DETAIL_CD2"] == "PK":
        continue
    p, s = tt(g)
    c = [e for e in SP if e["GAME_ID"] == g["GAME_ID"] and e["us"] == ben(g) and e["PERIOD_ID"] == p and 0 <= s - tt(e)[1] <= 10]
    if c:
        SPG.append((c[-1]["TYPE_DETAIL_CD2"], g, c[-1]))
assert all(g["OWN_GOAL_CODE"] == "N" for _, g, _ in SPG)
GS = {}
for us in (True, False):
    allg = [g for g in G if ben(g) == us]
    pk = [g for g in allg if g["TYPE_DETAIL_CD2"] == "PK"]
    og = [g for g in allg if g["OWN_GOAL_CODE"] == "Y"]
    sp = [(k, g, c) for k, g, c in SPG if ben(g) == us]
    GS[us] = {"all": len(allg), "pk": len(pk), "og": len(og), "np": len(allg) - len(pk) - len(og),
              "ck": sum(k == "CK" for k, _, _ in sp), "fk": sum(k == "FK" for k, _, _ in sp), "list": sp}
    GS[us]["sp"] = GS[us]["ck"] + GS[us]["fk"]
    GS[us]["share"] = 100 * GS[us]["sp"] / GS[us]["np"]
J, O, JG, OG = C[True], C[False], GS[True], GS[False]
SCORER = Counter(g["name"] for _, g, _ in JG["list"])
SCK = Counter(g["name"] for k, g, _ in JG["list"] if k == "CK")
KICKER = Counter(c["name"] for _, _, c in JG["list"])
KICK_CK = Counter(c["name"] for k, _, c in JG["list"] if k == "CK")
DEFG = sum(SCORER[n] for n in ("조위제", "김영빈", "박지수", "최우진"))
assert DEFG == 5

# 코너킥 수비: 상대 코너킥 뒤 10초 안, 전북 페널티 박스 안에서 전북 선수가 한 클리어링
BYG = defaultdict(list)
for e in EV:
    BYG[e["GAME_ID"]].append(e)


def after(c, w=10):
    p, s = tt(c)
    return [e for e in BYG[c["GAME_ID"]] if e is not c and e["PERIOD_ID"] == p and 0 < tt(e)[1] - s <= w]


DCL = Counter()
ACL = Counter()   # 같은 기준의 상대 팀(전북 코너킥 때 상대가 자기 박스에서 걷어 낸 것)
for c in CK:
    for e in after(c):
        if e["detail"] == "CLG" and e["us"] != c["us"] and e["x"] <= 100 - BOXX:
            (DCL if e["us"] else ACL)[e["name"]] += 1
DCL_N, ACL_N = sum(DCL.values()), sum(ACL.values())

# 포털 합계와 견주기
_P = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
_c = _P["columns"]
PORT_CK = {r[_c["name"]]: int(r[_c["corners"]]) for r in _P["rows"] if r[0] == "전북" and r[1] == "2026"}


def f1(v):
    return f"{v:.1f}"


def pct(z, n):
    """소수 첫째 자리 비율. 합이 100.0 이 되게 나머지가 큰 순서로 0.1씩 더한다(최대 나머지 방식)."""
    raw = [1000 * z[k] / n for k in ZN]
    fl = [int(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - fl[i]))[:1000 - sum(fl)]:
        fl[i] += 1
    return [v / 10 for v in fl]


JZ, OZ = pct(J["z"], J["n"]), pct(O["z"], O["n"])

# 본문에 쓰는 핵심 숫자 확인
assert (J["n"], O["n"]) == (158, 158) and (J["left"], J["right"]) == (74, 84)
assert [J["z"][k] for k in ZN] == [42, 75, 23, 18] and [O["z"][k] for k in ZN] == [62, 57, 31, 8]
assert round(sum(JZ), 1) == 100.0 and round(sum(OZ), 1) == 100.0
assert (J["short"], O["short"], J["out_ok"]) == (14, 7, 18)
assert (J["ok"], O["ok"]) == (68, 55) and (J["kp"], O["kp"]) == (28, 28)
assert J["who"].most_common(2) == [("김진규", 101), ("이영재", 40)] and PORT_CK["김진규"] == 101 and PORT_CK["이영재"] == 40
assert sum(PORT_CK.values()) == 159
assert (JG["ck"], JG["fk"], OG["ck"], OG["fk"]) == (8, 3, 3, 1)
assert (JG["all"], JG["pk"], JG["og"], JG["np"]) == (48, 2, 1, 45) and (OG["all"], OG["pk"], OG["og"], OG["np"]) == (38, 7, 1, 30)
assert SCORER.most_common(1) == [("티아고", 3)] and SCK["티아고"] == 2 and sorted(n for n, v in SCORER.items() if v == 2) == ["김영빈", "이동준"]
assert KICKER["이영재"] == 5 and KICKER["김진규"] == 5 and KICK_CK["김진규"] == 4 and KICK_CK["이영재"] == 3
assert DCL.most_common(1) == [("모따", 22)] and DCL["티아고"] == 10
assert (J["fk3"], O["fk3"]) == (73, 66) and J["fk3who"].most_common(2) == [("김진규", 35), ("이영재", 22)]
SHARE_J, SHARE_O = f1(JG["share"]), f1(OG["share"])
assert (SHARE_J, SHARE_O) == ("24.4", "13.3")
PER_J, PER_O = J["n"] / JG["ck"], O["n"] / OG["ck"]

# ---------------------------------------------------------------- 지면 도구
U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "국제축구평의회 경기 규칙 8조": "https://www.theifab.com/laws/latest/the-start-and-restart-of-play/",
    "국제축구평의회 경기 규칙 11조": "https://www.theifab.com/laws/latest/offside/",
    "국제축구평의회 경기 규칙 12조": "https://www.theifab.com/laws/latest/fouls-and-misconduct/",
    "국제축구평의회 경기 규칙 13조": "https://www.theifab.com/laws/latest/free-kicks/",
    "국제축구평의회 경기 규칙 14조": "https://www.theifab.com/laws/latest/the-penalty-kick/",
    "국제축구평의회 경기 규칙 17조": "https://www.theifab.com/laws/latest/the-corner-kick/",
    "FIFA '런던과 경기 규칙의 역사' (2017)": "https://inside.fifa.com/news/london-s-football-history-laws-of-the-game-2902981",
    "셰필드 홈 오브 풋볼 '코너킥의 역사'": "https://sheffieldhomeoffootball.org/museum/a-brief-history-of-the-corner",
    "케임브리지 사전 'near post'": "https://dictionary.cambridge.org/dictionary/english/near-post",
    "케임브리지 사전 'far post'": "https://dictionary.cambridge.org/dictionary/english/far-post",
    "FIFA 트레이닝 센터 '코너킥 수비: 지역인가 대인인가' (2023.10.24)": "https://www.fifatrainingcentre.com/en/game/game-analysis/set-plays/corners/defending-corners-zonal-or-player-to-player.php",
    "FIFA 트레이닝 센터 '클럽 월드컵 코너킥 수비' (2025.09.24)": "https://www.fifatrainingcentre.com/en/game/tournaments/fcwc/2025/team-analyses/set-plays-defending-corner-strategies.php",
    "FIFA 트레이닝 센터 '여자 월드컵 인스윙' (2024.01.24)": "https://www.fifatrainingcentre.com/en/game/tournaments/fifa-womens-world-cup/2023/post-tournament-analysis/more-goals-from-corners-and-the-impact-of-in-swingers.php",
    "FIFA 트레이닝 센터 '니어 포스트 노리기' (2024.01.09)": "https://www.fifatrainingcentre.com/en/game/game-analysis/set-plays/corners/targeting-the-front-post.php",
    "FIFA 트레이닝 센터 '기차와 블로커' (2024.03.05)": "https://www.fifatrainingcentre.com/en/game/game-analysis/set-plays/corners/the-train-and-blocker.php",
    "FIFA 트레이닝 센터 '첼시의 짧은 코너' (2026.01.06)": "https://www.fifatrainingcentre.com/en/game/game-analysis/set-plays/set-play-routines/short-corners-structure-and-decision-making-in-chelseas-set-plays.php",
    "프리미어리그 공식 홈페이지 (2023.02)": "https://www.premierleague.com/news/3071376",
    "ESPN (2025.11.04)": "https://africa.espn.com/football/story/_/id/46845235/sir-david-beckham-holds-epic-free-kick-record-only-just",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
L8, L11, L12, L13, L14, L17 = (f"국제축구평의회 경기 규칙 {n}조" for n in (8, 11, 12, 13, 14, 17))
FH, SH = "FIFA '런던과 경기 규칙의 역사' (2017)", "셰필드 홈 오브 풋볼 '코너킥의 역사'"
CN, CF = "케임브리지 사전 'near post'", "케임브리지 사전 'far post'"
FZ = "FIFA 트레이닝 센터 '코너킥 수비: 지역인가 대인인가' (2023.10.24)"
FC = "FIFA 트레이닝 센터 '클럽 월드컵 코너킥 수비' (2025.09.24)"
FW = "FIFA 트레이닝 센터 '여자 월드컵 인스윙' (2024.01.24)"
FP = "FIFA 트레이닝 센터 '니어 포스트 노리기' (2024.01.09)"
FT = "FIFA 트레이닝 센터 '기차와 블로커' (2024.03.05)"
FS = "FIFA 트레이닝 센터 '첼시의 짧은 코너' (2026.01.06)"
PLB, ESP = "프리미어리그 공식 홈페이지 (2023.02)", "ESPN (2025.11.04)"
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록으로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
RULE_Z = ("끝난 자리는 부가기록에 남은 코너킥의 끝 좌표다. 페널티 박스 밖이면 '박스 밖', 박스 안이면 골대 기둥을 기준으로 "
          "차는 쪽 기둥 바깥은 니어 포스트 쪽, 두 기둥 사이는 골대 사이, 먼 쪽 기둥 바깥은 파 포스트 쪽으로 나눴다. 왼쪽과 오른쪽에서 찬 것을 합쳤다")
RULE_G = ("세트피스 골은 페널티킥을 뺀 골 가운데, 넣은 팀이 코너킥이나 프리킥을 찬 뒤 10초 안에 들어간 골이다. "
          "골이 공을 찬 사람의 직접 도움이었는지는 따지지 않았다")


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


# 그림 좌표: 상대 골문은 x=100, 골문 가운데 y=32. 기둥은 y 28.6(왼쪽)·35.4(오른쪽). 오른쪽 코너에서 차면 35.4가 니어 포스트
KR = (99.2, 63)          # 오른쪽 코너킥 자리(위쪽 상대 골문)
KD = (0.8, 63)           # 오른쪽 코너킥 자리(아래쪽 우리 골문)
GKT = opp(99.3, 32)      # 위쪽 골키퍼(상대)
GKB = pl(1.2, 32, "GK", "sub")  # 아래쪽 골키퍼(우리)

SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 코너킥·프리킥·골 기록, 선수 출전 기록", "K리그 데이터포털"),
    ("다시 시작하는 방법의 종류", L8),
    ("코너킥에서 바로 받으면 오프사이드가 아니다", L11),
    ("직접 프리킥과 간접 프리킥이 나오는 반칙", L12),
    ("프리킥의 절차, 9.15m와 벽에서 1m", L13),
    ("페널티킥이 나오는 경우", L14),
    ("코너킥의 절차와 반칙", L17),
    ("1872년 경기 규칙에 들어간 코너킥, 1891년 페널티킥", FH),
    ("1868년 셰필드의 코너킥", SH),
    ("니어 포스트의 뜻", CN), ("파 포스트의 뜻", CF),
    ("지역 방어와 대인 방어의 정의, 2022년 월드컵 세트피스 골", FZ),
    ("2025년 클럽 월드컵의 코너킥 수비", FC),
    ("인스윙과 아웃스윙, 니어 포스트 지역", FW),
    ("2022년 월드컵 한국의 니어 포스트 코너킥", FP),
    ("세네갈의 '기차'", FT),
    ("첼시의 짧은 코너", FS),
    ("베컴의 프리미어리그 직접 프리킥 18골", PLB),
    ("베컴 기록의 2025년 상황", ESP),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def md(g):
    _, mo, d = MATCH[g["GAME_ID"]]["date"].split("-")
    return f"{int(mo)}월 {int(d)}일"


def opp_name(m):
    return m["away"] if m["home"] in ("전북", "전북현대") else m["home"]


def ha(m):
    return "홈" if m["home"] in ("전북", "전북현대") else "원정"


def build_pages():
    PGS = []
    jz, oz = J["z"], O["z"]
    kjg, lyj, tg, md_ = "김진규", "이영재", "티아고", "모따"

    # ---------- 1면 ----------
    PGS.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:이영재:250702-2",
         "kicker": f"칼럼 {LABEL} · 멈춘 공에서 시작하는 공격", "title": TITLE,
         "dek": "코너킥과 프리킥. 공이 멈춘 몇십 초 동안 두 팀이 무엇을 약속하고 어떻게 맞서는지 그림으로 푼다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 이영재. 2026 시즌 전북에서 코너킥을 두 번째로 많이 찼다(부가기록 {J['who'][lyj]}개, 8면)"},
        art([
            "후반 막판, 전북의 코너킥. 키커가 공을 코너 에어리어에 내려놓고 한 손을 든다. 페널티 박스 안의 전북 선수들이 한 줄로 모였다가 신호와 함께 흩어진다. 해설자가 말한다. \"약속된 움직임이 있겠죠. 니어 포스트 쪽으로 몇 명이 뛰어 들어갑니다.\"",
            "세트피스는 보통 경기가 멈췄다가 공을 제자리에 놓고 다시 시작하는 장면을 두루 가리킨다. 국제축구평의회(IFAB) 경기 규칙 8조는 킥오프 말고도 직접·간접 프리킥, 페널티킥, 스로인, 골킥, 코너킥을 '다시 시작하는 방법'으로 든다. 이번 편은 그 가운데 코너킥과 프리킥을 다룬다.",
            "세트피스가 특별한 까닭은 공이 멈춰 있다는 데 있다. 경기 중에는 공이 어디로 갈지 아무도 모른다. 코너킥과 프리킥은 공이 출발하는 자리가 정해져 있고, 차기 전에 모두가 자리를 잡을 시간이 있다. 그래서 미리 연습한 움직임, 이른바 '약속된 플레이'를 쓸 수 있다.",
            f"뒤쪽에서는 2026 시즌 전북이 코너킥을 몇 번 찼고 공이 어디로 갔는지, 세트피스에서 골이 몇 개 나왔는지 직접 셌다(7면).",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("코너킥 한 장으로 보기",
           "위가 상대 골문이다. 오른쪽 코너에서 찰 때, 차는 쪽에서 가까운 골대가 니어 포스트, 먼 골대가 파 포스트다. 화살표 셋은 공을 보낼 수 있는 대표적인 곳을 곧게 그린 것으로, 실제 공은 휘어서 날아갈 수 있다. 금색은 공격팀, 회색은 상대 골키퍼. 쉽게 그린 그림이다",
           players=[pl(*KR, "", "hot"), pl(95.5, 38.5, "", "hot"), pl(92, 30, "", "hot"), pl(95, 22, "", "hot"), pl(91.5, 56, "", "hot"), GKT],
           arrows=[(KR[0], KR[1], 96.5, 37.5, "hot", None, True, True), (KR[0], KR[1], 95.8, 24, "hot", None, True, True), (KR[0], KR[1], 92.5, 56.5, "", None, True, True)],
           notes=[(98, 46.5, "니어 포스트", "hot"), (98, 16.5, "파 포스트", "hot"), (87.5, 56, "짧은 코너", "")],
           anim=False, span=7),
        table("30초 요약", [
            ("세트피스", "공을 멈춰 놓고 다시 시작하는 장면. 이번 편은 코너킥과 프리킥"),
            ("니어 · 파 포스트", "공을 차는 쪽에서 가까운 골대와 먼 골대"),
            ("인스윙 · 아웃스윙", "골문 쪽으로 휘어 들어오는 공, 골문에서 멀어지며 휘는 공"),
            ("막는 법", "자리를 맡는 지역 방어, 사람을 맡는 대인 방어, 둘을 섞는 혼합"),
            ("2026 전북", f"코너킥 {J['n']}개, 세트피스 골 {JG['sp']}골(페널티킥·자책골을 뺀 골의 {SHARE_J}%)"),
            ("가장 많이 찬 선수", f"{kjg} 코너킥 {J['who'][kjg]}개"),
        ], span=5, caption="규칙은 국제축구평의회 경기 규칙, 2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PGS.append(page("세트피스는 무슨 말인가", [
        art([
            "경기 규칙은 이런 장면들을 '다시 시작하는 방법(restart)'이라고 부른다. 8조는 킥오프가 전반과 후반, 그리고 골이 들어간 뒤를 시작하게 하고, 직접·간접 프리킥, 페널티킥, 스로인, 골킥, 코너킥이 그 밖의 다시 시작하는 방법이라고 적는다.",
            "코너킥은 공 전체가 땅으로든 공중으로든 골라인을 넘었고, 마지막으로 닿은 선수가 수비하는 팀 선수이며, 골이 되지 않았을 때 주어진다(17조). 주심이 골키퍼가 공을 손이나 팔로 8초 넘게 갖고 있는 것을 반칙으로 잡거나, 선수가 자기 팀 골킥을 늦춘 것을 반칙으로 잡을 때도 코너킥이 된다.",
            "프리킥은 반칙을 한 선수(교체 선수, 팀 임원 등도 포함)의 상대 팀에게 주어진다(13조). 직접 프리킥과 간접 프리킥 두 가지다. 직접 프리킥은 상대 골문에 바로 들어가면 골이다. 간접 프리킥은 상대 골문에 바로 들어가면 골이 아니라 골킥이 된다. 간접 프리킥 때 주심은 팔을 머리 위로 들어 알린다.",
            "어느 반칙에 어느 프리킥이 나오는지는 12조에 있다. 주심이 보기에 부주의하거나 무모하거나 지나친 힘으로 상대에게 달려들거나, 차거나, 밀거나, 걸거나, 태클하면 직접 프리킥이다. 상대를 잡거나, 몸을 부딪쳐 진로를 막거나, 핸드볼 반칙(골키퍼가 자기 페널티 지역 안에서 한 것은 빼고)을 해도 직접 프리킥이다. 위험한 방법으로 경기하거나, 몸이 닿지 않게 상대의 진로를 막으면 간접 프리킥이다. 오프사이드 반칙도 간접 프리킥이다(11조). 직접 프리킥이 나올 반칙을 자기 페널티 지역 안에서 하면 페널티킥이 된다(14조).",
        ], span=7, title="공이 멈춘 뒤 다시 시작하는 장면"),
        {"type": "timeline", "span": 5, "rule_top": False, "kicker": "말의 유래", "title": "코너킥과 페널티킥이 생긴 해", "items": [
            {"date": "1863", "title": "경기 규칙의 시작", "text": "10월 26일 런던에서 잉글랜드축구협회가 생기고 첫 경기 규칙이 꼴을 갖추기 시작했다.", "source_name": FH, "source_url": U[FH]},
            {"date": "1868", "title": "셰필드의 코너킥", "text": "셰필드축구협회가 10월 셰필드 노퍽 구단이 낸 코너킥 규칙을 받아들였다. 이때는 공을 골라인 밖으로 내보낸 팀의 상대가 찼다.", "source_name": SH, "source_url": U[SH]},
            {"date": "1872", "title": "경기 규칙에 들어간 코너킥", "text": "코너킥이 경기 규칙에 적혔다.", "source_name": FH, "source_url": U[FH]},
            {"date": "1873", "title": "공격하는 팀의 코너킥", "text": "그레이트 말로 구단의 제안으로 런던 축구협회의 코너킥 규칙이 바뀌었다. 공격팀에는 코너킥, 수비팀에는 골킥이라는 지금의 꼴에 가까워졌다.", "source_name": SH, "source_url": U[SH]},
            {"date": "1891", "title": "페널티킥", "text": "페널티킥이 생겼다.", "source_name": FH, "source_url": U[FH]},
        ]},
        box("헷갈리는 말", "니어와 파, 인스윙과 아웃스윙", [
            "니어 포스트는 공을 골문 쪽으로 찰 때 공에서 가장 가까운 골대, 파 포스트는 가장 먼 골대다(케임브리지 사전). 공격하는 쪽에서 상대 골문을 바라볼 때 오른쪽 코너에서 차면 오른쪽 골대가 니어, 왼쪽 골대가 파다. FIFA 자료에서는 니어 포스트를 '앞 기둥(front post)', 파 포스트를 '뒤 기둥(back post)'이라고도 쓴다.",
            "인스윙은 골문 쪽으로 휘어 들어오는 공, 아웃스윙은 골문에서 멀어지며 휘는 공이다. 독일 대표팀 골키퍼였던 나디네 앙게러는 FIFA 트레이닝 센터에서 인스윙은 '공이 어느 순간 골키퍼에게 오기' 때문에 골키퍼에게 낫고, 아웃스윙은 '휘는 방향이 공을 골키퍼에게서 멀어지게 해' 더 어렵다고 설명했다.",
            "FIFA 트레이닝 센터는 세트피스(set piece)와 셋 플레이(set play)라는 말을 함께 쓴다.",
        ], span=6),
        box("규칙", "코너킥과 프리킥, 이것만은 정확히", [
            "코너킥: 공은 골라인을 넘은 곳에서 가장 가까운 코너 에어리어 안에 둔다. 공은 멈춰 있어야 하고 공격팀 선수가 찬다. 차서 공이 분명히 움직이면 경기 중이 되고, 코너 에어리어를 벗어나지 않아도 된다. 코너 깃대는 옮기면 안 된다. 상대 선수는 공이 경기 중이 될 때까지 코너 아크에서 9.15m 이상 떨어져 있어야 한다. 이를 어기는 등 다른 반칙이 있으면 다시 찬다(17조).",
            "코너킥으로 바로 골을 넣을 수 있다. 단 상대 골문에만이다. 공이 찬 팀의 골문으로 바로 들어가면 상대에게 코너킥을 준다. 공이 경기 중이 된 뒤 찬 선수가 다른 선수가 닿기 전에 공을 다시 건드리면 상대에게 간접 프리킥이다. 그 접촉이 핸드볼 반칙이면 직접 프리킥(자기 페널티 지역 안이면 페널티킥, 찬 선수가 골키퍼면 간접 프리킥)이다(17조). 코너킥을 바로 받은 선수는 오프사이드 반칙이 되지 않는다(11조). 프리킥은 이 예외에 들어 있지 않다.",
            "프리킥: 공은 멈춰 있어야 하고, 찬 선수는 다른 선수가 닿기 전에 다시 건드리면 안 된다. 차서 분명히 움직이면 경기 중이다. 상대 선수는 공에서 9.15m 이상 떨어져야 한다. 자기 골대 사이의 골라인 위에 서 있으면 그보다 가까워도 되고, 상대 페널티 지역 안의 프리킥이면 페널티 지역 밖에 있어야 한다. 상대가 9.15m보다 가까이 있으면 보통 다시 찬다. 상대 팀에 이득이 되면 그대로 진행할 수 있고, 빨리 찬 프리킥을 9.15m 안의 상대가 가로채면 경기는 이어진다. 수비팀 선수 셋 이상이 '벽'을 만들면, 공이 경기 중이 될 때까지 공격팀 선수는 모두 벽에서 1m 이상 떨어져야 한다. 1m 안에 들어가 있으면 상대에게 간접 프리킥이다(13조).",
        ], span=6),
    ], teaser="공이 멈춘 뒤 다시 시작하는 장면"))

    # ---------- 3면 왜 쓰나 ① 공격 ----------
    PGS.append(page("세트피스는 왜 무기가 되나", [
        art([
            "세트피스가 무기가 되는 첫째 까닭은 숫자에 있다. FIFA 트레이닝 센터의 2023년 글에 따르면 2022년 카타르 월드컵에서 자책골과 페널티킥을 뺀 골의 19%가 세트피스에서 나왔다. 코너킥 35개에 1골, 프리킥 27개에 1골꼴이었다.",
            "둘째는 준비할 수 있다는 점이다. 공이 멈춘 동안 공격하는 팀은 누가 어디에 서고 언제 뛸지 미리 정해 둘 수 있다. 공이 쉬지 않고 움직이는 경기 중과 달리, 연습한 움직임을 그대로 꺼낼 수 있다.",
            "셋째는 수비수도 골문 앞에 설 수 있다는 점이다. 경기 중에는 센터백이 상대 박스 안까지 올라갈 일이 많지 않다. 코너킥에서는 센터백이 올라가 공을 노리는 장면이 흔하다. 8면에서 보듯 2026 전북의 세트피스 골에도 수비수의 골이 많다.",
            "어디로 보내느냐도 고른다. FIFA 트레이닝 센터의 2023년 여자 월드컵 분석은 니어 포스트 지역을 '중요한 곳'으로 꼽았다. 공격 선수가 니어 포스트 지역에 많을수록 슈팅과 골이 나올 가능성이 컸고, 그곳에서 머리로 방향을 바꿔(플릭) 다른 곳의 동료에게 보내는 데도 효과가 있었다고 썼다. 앙게러는 니어 포스트로 오는 공은 골키퍼가 그곳까지 갈 시간이 짧아 막기 어렵다고 했다.",
            "짧은 코너도 있다. FIFA 트레이닝 센터의 2026년 1월 글은 짧은 코너가 공중볼 다툼을 피하거나 상대의 허를 찌르는 데 쓰일 수 있다고 썼다.",
        ], span=12, title="멈춘 공은 준비할 수 있다"),
        vp("① 약속된 움직임",
           "키커가 공을 차는 순간 페널티킥 지점 근처에 모여 있던 금색 공격수 넷이 같은 때에 흩어진다. 니어 포스트, 골문 앞, 파 포스트, 박스 가장자리로 한 명씩 간다. 공은 니어 포스트 쪽으로 간다. 회색은 상대 골키퍼. 쉽게 그린 그림이다",
           players=[pl(*KR, "", "hot"), pl(96, 38, "", "hot", fx=88, fy=36), pl(93.5, 30, "", "hot", fx=88, fy=29), pl(95.5, 22, "", "hot", fx=86, fy=23),
                    pl(84, 44, "", "hot", fx=85, fy=35), GKT],
           arrows=[(KR[0], KR[1], 96.6, 37.6, "hot")], sync=True, span=4),
        vp("② 니어 포스트에서 방향 바꾸기",
           "니어 포스트로 뛰어든 금색 선수가 날아온 공에 먼저 머리를 댄다. 공은 방향을 바꿔 파 포스트 쪽으로 가고, 그쪽으로 뛰던 동료가 받는다. 공이 니어 포스트에 닿은 다음에야 방향이 바뀌므로 두 단계로 그렸다. 쉽게 그린 그림이다",
           players=[pl(*KR, "", "hot"), pl(96, 37.5, "", "hot", fx=89, fy=40, step=0), pl(96.5, 25, "", "hot", fx=90, fy=27, step=1), GKT],
           arrows=[(KR[0], KR[1], 96.4, 37.2, "hot", 0), (96, 37.5, 96.4, 25.6, "hot", 1)], span=4),
        vp("③ 짧은 코너",
           "키커가 곁으로 다가온 동료에게 짧게 준다. 공이 가는 동안 그 동료는 키커 쪽으로 다가가 받는다. 받은 선수가 다시 골문 앞으로 올리고, 그 공을 향해 금색 선수가 뛰어든다. 회색은 상대. 쉽게 그린 그림이다",
           players=[pl(*KR, "", "hot"), pl(94, 56, "", "hot", fx=90, fy=50, step=0), pl(91.5, 33, "", "hot", fx=85, fy=33, step=1), opp(89, 53), GKT],
           arrows=[(KR[0], KR[1], 94.4, 56.6, "hot", 0), (94, 56, 91.9, 33.8, "hot", 1)], span=4),
    ], teaser="멈춘 공은 준비할 수 있다"))

    # ---------- 4면 왜 쓰나 ② 수비 ----------
    PGS.append(page("막는 쪽의 선택", [
        art([
            "코너킥을 막는 방법은 크게 둘이다. 정해진 자리를 맡는 지역 방어와, 정해진 상대 선수를 맡는 대인 방어다. FIFA 트레이닝 센터는 2022년 월드컵을 분석한 글에서 기준을 정해 두었다. 선수 넷 이상에게 자리를 맡기면 지역 방어, 자리를 맡는 선수가 셋 이하이고 나머지 대부분이 사람을 맡으면 대인 방어다. 두 가지를 섞은 혼합 방식도 있다.",
            "지역 방어의 선수는 상대가 어디로 뛰는지보다 공이 날아오는 길을 본다. 자기 자리에 온 공만 먼저 따내면, 누가 그 자리로 뛰어들든 골을 넣을 수 없다는 생각이다. 약점도 있다. 같은 글은 지역 방어의 선수가 거의 서 있는 자리에서 공을 다투기 때문에 뛰어오르는 높이가 낮아질 수 있고, 두 선수 사이로 정확히 온 공에 공격수가 때맞춰 뛰어들면 큰 기회가 된다고 썼다.",
            "대인 방어의 선수는 맡은 상대를 끝까지 따라가 먼저 공에 닿거나, 슈팅을 못 하게 막는다. 상대는 이를 노려 '블로커'를 쓴다. 같은 편의 길을 열어 주려고 수비수의 앞을 막아서는 선수다(5면).",
            "어느 쪽이 낫다고 잘라 말할 수는 없다. FIFA는 2022년 월드컵에서 지역 방어와 대인 방어가 똑같이 효과적일 수 있었고 한쪽이 본래 더 낫다는 통계적 근거는 없다고 썼다. 가장 많이 쓰인 것은 지역 방어, 대인 방어, 박스 가장자리를 지키는 선수를 섞은 혼합 방식이었다. 2025년 클럽 월드컵에서는 지역 방어가 코너킥 수비의 60%로 가장 많았다고 FIFA가 따로 분석했다.",
        ], span=12, title="자리를 맡나, 사람을 맡나"),
        vp("① 지역 방어의 틈",
           "아래가 우리 골문이다. 금색 넷이 골 에어리어 앞에 자리를 잡았다. 상대(회색)의 코너킥이 금색 두 명 사이로 오고, 같은 때에 상대 공격수가 그 틈으로 뛰어든다. 파란색은 우리 골키퍼. 쉽게 그린 그림이다",
           players=[GKB, pl(7, 20, "", "hot"), pl(7, 28, "", "hot"), pl(7, 36, "", "hot"), pl(7, 44, "", "hot"),
                    opp(*KD), opp(10, 32, fx=17, fy=33), opp(15, 24), opp(15, 42)],
           arrows=[(KD[0], KD[1], 10, 32.6, "")], sync=True, span=4),
        vp("② 대인 방어와 블로커",
           "금색 둘은 맡은 상대(회색)를 따라 골문 쪽으로 붙어 간다. 파란색 수비수는 앞을 막아선 상대 블로커에 걸려 따라가지 못하고, 그가 맡은 상대가 혼자 골문 앞으로 들어가 공을 받는다. 모두 같은 순간이다. 쉽게 그린 그림이다",
           players=[GKB, opp(*KD), opp(8, 24, fx=16, fy=22), pl(11, 19, "", "hot", fx=15, fy=17), opp(8, 31, fx=16, fy=30), pl(12, 27.5, "", "hot", fx=15, fy=26),
                    opp(7, 38, fx=16, fy=39), pl(15, 43, "", "sub"), opp(12, 41)],
           arrows=[(KD[0], KD[1], 7.4, 37.6, "")], sync=True, span=4),
        vp("③ 크로아티아의 코너킥 수비 (2022)",
           "FIFA 트레이닝 센터가 소개한 크로아티아의 출발 자리를 쉽게 그렸다. 금색 넷이 골 에어리어 언저리에서 자리를 맡고, 흰색 한 명이 니어 포스트에 선다. 파란색 셋은 사람을 맡고, 테두리 없는 둘은 박스 가장자리를 지킨다. 상대 선수는 키커만 그렸다. 실제 경기의 정확한 위치는 아니다",
           players=[pl(1.0, 31.5, "GK", "sub"), opp(*KD), pl(6, 21, "", "hot"), pl(6, 28, "", "hot"), pl(6, 35, "", "hot"), pl(6, 42, "", "hot"), pl(1.0, 39, ""),
                    pl(12, 24.5, "", "sub"), pl(12, 31.5, "", "sub"), pl(12, 38.5, "", "sub"), pl(18, 25, ""), pl(18, 39, "")],
           anim=False, span=4),
    ], teaser="자리를 맡나, 사람을 맡나"))

    # ---------- 5면 어떻게 ----------
    PGS.append(page("약속된 움직임은 어떻게 짜나", [
        art([
            "코너킥의 약속은 팀마다 다르다. FIFA 트레이닝 센터가 2022년 월드컵에서 골라 소개한 두 가지를 보면 뼈대가 보인다.",
            "첫째는 '기차'다. 공격 선수들이 한 줄로 서 있다가(그래서 기차) 저마다 다른 곳으로 뛰어든다. 줄에서 골문에 가장 가까운 선수는 보통 공을 보지 않고, 골문을 등지기도 한다. 뒤에서 뛰어 나오는 동료를 위해 수비수를 막아서는 일을 맡기 때문이다. 이렇게 서 있으면 대인 방어의 수비수는 공과 자기가 맡은 선수를 한꺼번에 보기 어렵다. FIFA는 이 방식을 가장 잘 쓴 팀이 아마 세네갈이었을 것이라고 썼다.",
            "둘째는 니어 포스트 노리기다. 한국 대표팀은 2022년 월드컵에서 니어 포스트 지역으로 공을 보내 머리로 방향을 바꾸는 약속을 썼다. 목표가 된 선수는 수비수를 떼어 내려고 뛰는 박자를 바꾸고, 가장 가까운 지역 방어 선수보다 먼저 그 자리에 들어간다. 그사이 동료들은 골문 폭 전체를 가로질러 뛰며 방향이 바뀐 공이나 튀어나온 공을 노린다. FIFA는 한국이 코너킥에서 90분마다 슈팅 3.2개를 만들어 그 대회 모든 팀 가운데 가장 많았다고 썼다.",
            "프리킥은 반칙이 일어난 자리에서 찬다(13조). 그래서 차는 자리와 거리가 그때그때 다르다. 골문을 직접 노리는 프리킥을 막으려고 수비가 '벽'을 세울 때에도 지켜야 할 거리가 있다(그림 ③).",
        ], span=12, title="한 줄로 섰다가 흩어지거나, 한 곳을 노리거나"),
        vp("① 기차",
           "FIFA 트레이닝 센터의 세네갈 설명을 보고 쉽게 그렸다. 금색 넷이 비스듬히 한 줄로 섰다가 키커가 차는 순간 같은 때에 흩어진다. 골문에 가장 가까운 파란색은 블로커로, 그 자리에서 수비수를 막아선다. 흰색 하나는 니어 포스트, 둘은 박스 가장자리. 공은 박스 가운데로 간다. 수비는 골키퍼만 그렸다",
           players=[pl(*KR, "", "hot"), pl(90.5, 31.5, "", "sub"), pl(96, 37.5, "", "hot", fx=87, fy=35), pl(95, 26.5, "", "hot", fx=83, fy=40), pl(92.5, 20, "", "hot", fx=79, fy=45),
                    pl(97.5, 42.5, ""), pl(82, 26, ""), pl(81, 52, ""), GKT],
           arrows=[(KR[0], KR[1], 95.3, 27.1, "hot")], sync=True, span=4),
        vp("② 니어 포스트 노리기 (한국, 2022)",
           "FIFA 트레이닝 센터의 한국 설명을 보고 쉽게 그렸다. 금색 목표 선수가 니어 포스트 지역으로 뛰어 들어가는 동안 동료 둘이 골문 앞을 가로질러 뛴다. 공은 회색 지역 방어 선수보다 먼저 닿은 목표 선수에게 가고, 그가 머리로 골문 쪽으로 방향을 바꾼다. 실제 경기의 정확한 위치는 아니다",
           players=[pl(*KR, "", "hot"), pl(97, 40.5, "", "hot", fx=86, fy=45, step=0), pl(90.5, 31, "", "hot", fx=85, fy=38, step=0), pl(90.5, 22, "", "hot", fx=85, fy=30, step=0),
                    opp(95.5, 35), opp(95.5, 28), opp(95.5, 21), GKT],
           arrows=[(KR[0], KR[1], 97, 40.5, "hot", 0), (97, 40.5, 99.6, 30.6, "hot", 1)], span=4),
        vp("③ 프리킥과 벽",
           "상대 골문에서 약 23m 떨어진 곳의 직접 프리킥. 회색 넷이 공에서 9.15m 이상 떨어져 벽을 만들었다. 벽이 셋 이상이면 공격팀 선수는 공이 경기 중이 될 때까지 벽에서 1m 이상 떨어져야 한다(13조). 점선은 9.15m. 쉽게 그린 그림이다",
           players=[pl(78, 32, "", "hot"), opp(86.8, 27.5), opp(86.8, 31), opp(86.8, 34.5), opp(86.8, 38), pl(89, 45, "", "hot"), GKT],
           arrows=[(78, 32, 86.7, 32, "mv", None, False, True)],
           notes=[(82.4, 26, "9.15m", ""), (91.5, 52, "벽에서 1m 이상", "")],
           anim=False, span=4),
    ], teaser="한 줄로 섰다가 흩어지거나, 한 곳을 노리거나"))

    # ---------- 6면 세계 ----------
    PGS.append(page("세계의 본보기", [
        lst("세계의 본보기", "세트피스를 이야기할 때 나오는 이름", [
            it("잉글랜드", "데이비드 베컴", "프리킥의 상징 같은 이름이다. 프리미어리그 공식 홈페이지는 2023년 2월, 베컴이 맨체스터 유나이티드에서 뛴 11시즌 동안 프리미어리그에서 직접 프리킥으로 18골을 넣었다고 썼다. ESPN은 2025년 11월에도 이 18골이 프리미어리그 직접 프리킥 최다 골 기록이고, 제임스 워드프라우스가 한 골 차로 뒤쫓고 있다고 썼다.", PLB),
            it("대한민국 대표팀 (2022)", "니어 포스트 코너킥", "카타르 월드컵에서 니어 포스트 지역으로 공을 보내 머리로 방향을 바꾸는 약속을 썼다. 포르투갈과의 조별리그 마지막 경기에서는 니어 포스트 쪽으로 곧장 올린 코너킥이 골 에어리어 가운데로 떨어졌고, 김영권이 넣어 1-1을 만들었다(5면).", FP),
            it("세네갈 (2022)", "기차와 블로커", "FIFA 트레이닝 센터는 한 줄로 섰다가 흩어지는 '기차'를 가장 잘 쓴 팀이 아마 세네갈이었을 것이라고 썼다(5면).", FT),
            it("첼시 (2025)", "짧은 코너", "FIFA 트레이닝 센터는 2025년 클럽 월드컵의 첼시가 짧은 코너에서 수적 우위를 만들어 상대 수비를 흔들고, 결정적인 공간을 비우고, 콜 파머 같은 핵심 공격수를 살렸다고 분석했다.", FS),
        ], span=6, rule=False, caption="본보기는 편집부가 공식 기관의 분석과 기록을 보고 골랐다. 자유 라이선스 얼굴 사진은 이번에 확인하지 못해 이름만 적었다"),
        box("숫자로 본 세계", "코너킥 몇 개에 한 골인가", [
            "FIFA 트레이닝 센터의 2023년 글: 2022년 남자 월드컵에서 자책골과 페널티킥을 뺀 골의 19%가 세트피스에서 나왔다. 코너킥 35개에 1골, 프리킥 27개에 1골꼴이었다.",
            "같은 곳의 2024년 글: 2023년 여자 월드컵에서는 페널티킥을 뺀 골의 20%가 공격팀 코너킥 장면에서 나왔다. 코너킥 21.3개에 1골꼴이었고, 코너킥의 86.6%가 페널티 지역 안으로 곧장 올라갔다.",
            "FIFA는 코너킥 장면을 공을 찬 순간부터 공이 밖으로 나가거나 골이 되거나, 공격팀 센터백이 제자리로 돌아가거나, 상대가 공을 확실히 가질 때까지로 본다. 7면의 전북 숫자는 이보다 단순한 기준(찬 뒤 10초 안)으로 셌으니 나란히 견주기만 한다.",
        ], span=6, rule=False),
        vp("한국의 동점골, 포르투갈전 (2022)",
           "FIFA 트레이닝 센터의 설명을 보고 쉽게 그렸다. 위가 포르투갈 골문, 회색은 지역 방어로 선 포르투갈이다. 한국(금색)은 니어 포스트 지역으로 곧장 코너킥을 올렸다. 그곳의 첫 접촉은 따내지 못했지만, 공이 골 에어리어 가운데로 떨어졌고 김영권이 차 넣었다. 실제 경기의 정확한 위치와 사람 수는 아니다",
           players=[pl(*KR, "", "hot"), pl(96, 40, "", "hot", fx=88, fy=43, step=0), pl(95.5, 30.5, "", "hot", n="김영권", fx=88, fy=30, step=1),
                    opp(95, 36), opp(95, 25), opp(95, 18), opp(99.4, 34)],
           arrows=[(KR[0], KR[1], 96.5, 39.5, "hot", 0), (96.5, 39.5, 95.8, 31, "", 1), (95.5, 30.5, 99.6, 29.5, "hot", 2)], span=12),
    ], teaser="세트피스를 이야기할 때 나오는 이름"))

    # ---------- 7면 2026 전북 ----------
    rows = []
    for k, g, c in sorted(JG["list"], key=lambda r: (r[1]["match"]["date"], tt(r[1]))):
        m = g["match"]
        rows.append((f"{md(g)} {opp_name(m)} {ha(m)}", f"{g['name']} ({'전반' if g['PERIOD_ID'] == 1 else '후반'}) · {'코너킥' if k == 'CK' else '프리킥'} {c['name']}"))
    PGS.append(page("2026 전북의 세트피스", [
        art([
            f"2026 시즌 리그 38경기에서 전북은 코너킥을 {J['n']}번 찼다. 왼쪽에서 {J['left']}번, 오른쪽에서 {J['right']}번이다. 경기마다 {f1(J['n'] / 38)}번꼴이다. 상대 팀도 같은 38경기에서 꼭 {O['n']}번 찼다. K리그 데이터포털의 선수별 코너킥 합계는 전북 {sum(PORT_CK.values())}개로 한 개 차이가 난다. 이 편은 공이 끝난 자리를 알 수 있는 부가기록을 썼다.",
            f"공이 어디서 끝났는지 나눠 보면 전북은 골대 사이가 {jz['mid']}번({JZ[1]}%)으로 가장 많았다. 니어 포스트 쪽 {jz['near']}번({JZ[0]}%), 파 포스트 쪽 {jz['far']}번({JZ[2]}%), 페널티 박스 밖 {jz['out']}번({JZ[3]}%)이었다. 상대 팀은 니어 포스트 쪽이 {oz['near']}번({OZ[0]}%)으로 가장 많았고, 박스 밖은 {oz['out']}번({OZ[3]}%)뿐이었다. 박스 밖에서 끝난 전북 코너킥 {jz['out']}개는 모두 같은 편에게 갔고, 그 가운데 {J['short']}개는 찬 자리에서 25m 안쪽에서 끝났다. 이것을 짧은 코너로 보면 전북은 {J['short']}번, 상대 팀은 {O['short']}번이다. 전북이 짧은 코너를 두 배 자주 썼다.",
            f"코너킥이 같은 편에게 간 것(부가기록의 패스 성공)은 전북 {J['ok']}번({f1(100 * J['ok'] / J['n'])}%), 상대 팀 {O['ok']}번({f1(100 * O['ok'] / O['n'])}%)이다. 슈팅으로 이어진 코너킥(부가기록의 키패스 표시)은 두 팀 모두 {J['kp']}번이었다.",
            f"세트피스 골은 차이가 컸다. 코너킥이나 프리킥을 찬 뒤 10초 안에 들어간 골이 전북은 {JG['sp']}골(코너킥 {JG['ck']}, 프리킥 {JG['fk']}), 상대 팀은 {OG['sp']}골(코너킥 {OG['ck']}, 직접 프리킥 {OG['fk']})이다. 부가기록에 남은 전북 골 가운데 페널티킥과 자책골을 뺀 {JG['np']}골의 {SHARE_J}%가 세트피스 골이었다. 상대 팀은 {OG['np']}골 가운데 {SHARE_O}%다.",
            f"코너킥만 보면 전북은 {f1(PER_J)}개에 1골, 상대 팀은 {f1(PER_O)}개에 1골꼴이다. 6면에서 본 2022년 월드컵(35개에 1골)과는 세는 기준이 달라 바로 견줄 수 없다. 같은 기준으로 센 상대 팀보다는 전북의 코너킥이 훨씬 자주 골로 이어졌다.",
            "어떤 수비 방식을 썼는지, 공이 인스윙이었는지 아웃스윙이었는지는 이 자료로 알 수 없다. 부가기록은 공이 시작하고 끝난 자리만 남기고, 선수가 선 자리나 공이 휜 방향은 남기지 않는다.",
        ], span=6, title=f"코너킥 {J['n']}번, 세트피스 골 {JG['sp']}골"),
        vp("전북 코너킥이 끝난 자리",
           f"위가 상대 골문이다. 전북 코너킥 {J['n']}개가 끝난 자리의 비율. 모두 오른쪽에서 찼다고 보고 그렸다(왼쪽에서 찬 {J['left']}개는 좌우를 뒤집었다). {RULE_Z}. {NOTE}",
           players=[pl(*KR, "", "hot")],
           notes=[(92.5, 45.5, f"{JZ[0]}%", "hot", True), (92.5, 32, f"{JZ[1]}%", "hot", True), (92.5, 18.5, f"{JZ[2]}%", "hot", True), (83, 56, f"{JZ[3]}%", "", True),
                  (97.8, 45.5, "니어 쪽", ""), (97.8, 32, "골대 사이", ""), (97.8, 18.5, "파 쪽", ""), (78.5, 56, "박스 밖", "")],
           anim=False, span=6, rule=False),
        vp("상대 팀 코너킥이 끝난 자리",
           f"같은 38경기에서 전북을 상대한 팀들의 코너킥 {O['n']}개. 그림은 전북 그림과 같은 방향(위가 공격하는 쪽 골문)으로 그렸다. 니어 포스트 쪽이 가장 많다. {RULE_Z}. {NOTE}",
           players=[pl(*KR, "", "sub")],
           notes=[(92.5, 45.5, f"{OZ[0]}%", "hot", True), (92.5, 32, f"{OZ[1]}%", "", True), (92.5, 18.5, f"{OZ[2]}%", "", True), (83, 56, f"{OZ[3]}%", "", True),
                  (97.8, 45.5, "니어 쪽", ""), (97.8, 32, "골대 사이", ""), (97.8, 18.5, "파 쪽", ""), (78.5, 56, "박스 밖", "")],
           anim=False, span=6),
        {"type": "bars", "span": 6, "rule_top": True, "title": "페널티킥·자책골을 뺀 골 가운데 세트피스 골의 비율", "items": [
            {"label": "전북", "value": round(JG["share"], 1), "text": f"{SHARE_J}% ({JG['sp']}/{JG['np']}골)", "state": "hot"},
            {"label": "상대 팀", "value": round(OG["share"], 1), "text": f"{SHARE_O}% ({OG['sp']}/{OG['np']}골)"},
            {"label": "2022 월드컵 (FIFA)", "value": 19, "text": "19%"},
        ], "caption": f"{RULE_G}. 골 수는 부가기록에 남은 골이다. 부가기록의 골은 3월 18일 안양 홈 경기에서 경기 결과와 다르고, 9월 9일 강원 원정은 후반 기록이 없어 실제 시즌 득실(전북 47골, 상대 40골)과 조금 다르다. 월드컵 숫자는 FIFA 트레이닝 센터(2023)의 집계로 기준이 다르다. {NOTE}"},
        table("전북과 상대 팀 (편집부 계산)", [
            ("코너킥", f"전북 {J['n']}번 · 상대 {O['n']}번"),
            ("같은 편에게 간 코너킥", f"전북 {J['ok']}번 · 상대 {O['ok']}번"),
            ("슈팅으로 이어진 코너킥", f"전북 {J['kp']}번 · 상대 {O['kp']}번"),
            ("코너킥 뒤 10초 안의 골", f"전북 {JG['ck']}골 · 상대 {OG['ck']}골"),
            ("프리킥 뒤 10초 안의 골", f"전북 {JG['fk']}골 · 상대 {OG['fk']}골(직접 프리킥)"),
            ("상대 진영 3분의 1에서 찬 프리킥", f"전북 {J['fk3']}번 · 상대 {O['fk3']}번"),
            ("페널티킥 골", f"전북 {JG['pk']}골 · 상대 {OG['pk']}골"),
        ], span=6, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. 같은 편에게 간 코너킥은 부가기록의 패스 성공, 슈팅으로 이어진 코너킥은 키패스 표시. 프리킥은 골키퍼가 찬 것까지 모든 프리킥 가운데 경기장 길이를 셋으로 나눈 앞쪽 3분의 1에서 찬 것이다. {RULE_G}. {NOTE}"),
        table(f"전북의 세트피스 골 {JG['sp']}골 (편집부 기준)", rows, span=12,
              caption=f"넣은 선수와 그 직전에 코너킥·프리킥을 찬 선수. 찬 선수가 골의 도움을 기록했다는 뜻은 아니다. {RULE_G}. {NOTE}"),
    ], teaser=f"코너킥 {J['n']}번, 세트피스 골 {JG['sp']}골"))

    # ---------- 8면 선수 ----------
    FIG = {kjg: (94, 57), lyj: (94, 7), tg: (93, 32), "조위제": (77, 32), "김영빈": (86, 20), "이동준": (86, 44), md_: (7, 40)}
    for a in FIG:
        for b in FIG:
            if a < b:
                assert ((FIG[a][0] - FIG[b][0]) ** 2 + (FIG[a][1] - FIG[b][1]) ** 2) ** 0.5 >= 9, (a, b)
    top_ck = J["who"].most_common(5)
    PGS.append(page("전북 세트피스의 사람들", [
        art([
            f"2026 전북의 코너킥은 대부분 {kjg}의 발에서 나왔다. 부가기록으로 {J['who'][kjg]}개, K리그 데이터포털의 합계로도 {PORT_CK[kjg]}개다. 팀 코너킥 {J['n']}개의 {f1(100 * J['who'][kjg] / J['n'])}%다. 상대 진영 3분의 1에서 찬 프리킥도 {J['fk3who'][kjg]}번으로 팀에서 가장 많다. 그래서 이 일을 가장 많이 한 선수로 {kjg}를 꼽았다. 기준은 코너킥을 찬 횟수다.",
            f"두 번째 키커는 {lyj}다. 코너킥 {J['who'][lyj]}개, 상대 진영 3분의 1의 프리킥 {J['fk3who'][lyj]}번이다. 세트피스 골 {JG['sp']}골 가운데 {KICKER[kjg]}골이 {kjg}, {KICKER[lyj]}골이 {lyj}가 찬 공 뒤에 나왔다. {lyj}는 코너킥 수가 {kjg}의 절반이 안 되는데, 코너킥 뒤 골은 {KICK_CK[lyj]}골로 {kjg}({KICK_CK[kjg]}골)와 비슷했다.",
            f"넣은 쪽에서는 {tg}가 {SCORER[tg]}골로 가장 많다. 코너킥 뒤 {SCK[tg]}골, 프리킥 뒤 1골이다. 이동준과 김영빈이 2골씩으로 뒤를 잇고, 조위제·박지수·최우진·강상윤이 1골씩이다. 수비수 넷(센터백 조위제·김영빈·박지수, 풀백 최우진)이 넣은 골이 {DEFG}골이다. 3면에서 말한 대로 세트피스는 수비수도 골을 노리는 시간이다.",
            f"막는 쪽에서 눈에 띄는 이름은 공격수 {md_}다. 상대 코너킥 뒤 10초 안에 전북 페널티 박스 안에서 걷어 낸 클리어링이 {DCL[md_]}번으로 팀에서 가장 많다. 두 번째가 역시 공격수인 {tg}({DCL[tg]}번)다. 상대 코너킥 때는 공격수도 내려와 골문 앞에서 많이 걷어 냈다는 뜻이다. 어떤 자리를 맡았는지는 이 자료로 알 수 없다. 전북 전체로는 같은 기준의 클리어링이 {DCL_N}번이었다.",
        ], span=12, title=f"{kjg}가 차고, {tg}가 넣고, {md_}가 걷어 냈다"),
        cut(kjg, f"{J['who'][kjg]}", ["코너킥 팀 1위", f"팀 코너킥의 {f1(100 * J['who'][kjg] / J['n'])}%"], span=4),
        cut(tg, f"{SCORER[tg]}", ["세트피스 골 팀 1위", f"코너킥 뒤 {SCK[tg]} · 프리킥 뒤 1"], span=4),
        cut(md_, f"{DCL[md_]}", ["상대 코너킥 때 클리어링 1위", "자기 페널티 박스 안, 10초 안"], span=4),
        table("코너킥을 많이 찬 전북 선수 (부가기록)", [
            (n, f"코너킥 {v}개 · 상대 진영 3분의 1 프리킥 {J['fk3who'][n]}번 · 그 뒤 10초 안의 골 {KICKER[n]}골") for n, v in top_ck
        ], span=7, caption=f"코너킥 수는 부가기록. K리그 데이터포털 합계는 {kjg} {PORT_CK[kjg]}, {lyj} {PORT_CK[lyj]}, 이승우 {PORT_CK['이승우']}, 도도 {PORT_CK['도도']}, 최우진 {PORT_CK['최우진']}개다. {RULE_G}. {NOTE}"),
        vp("세트피스에서 전북이 맡긴 일",
           f"선수마다 세트피스에서 많이 한 일을 쉽게 그린 역할 그림이다. 위 두 모서리 가까이 키커 {kjg}와 {lyj}, 상대 골문 앞에 세트피스 골을 넣은 {tg}·이동준·김영빈·조위제, 아래 우리 골문 앞에 상대 코너킥을 걷어 낸 {md_}. 실제로 그 자리에 서 있었다는 뜻은 아니다. 숫자는 7면과 이 면의 편집부 계산이다",
           players=[pl(*FIG[n], str(E.PLAYERS[n][1]), "hot" if n in (kjg, tg, md_) else None, n=n, image=img(n)) for n in FIG],
           anim=False, span=5),
    ], teaser=f"{kjg}가 차고, {tg}가 넣고, {md_}가 걷어 냈다"))

    # ---------- 9면 중계 ----------
    PGS.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "세트피스가 들어간 말", [
            it("공격", "\"약속된 플레이가 나왔습니다\"", "미리 연습한 움직임대로 세트피스를 풀었다는 뜻이다(3면, 5면)."),
            it("공격", "\"니어 포스트에서 방향만 바꿨어요\"", "가까운 골대 쪽으로 뛰어든 선수가 머리로 공의 방향을 바꿔 골문이나 동료 쪽으로 보냈다는 말이다(3면)."),
            it("공격", "\"짧게 풀어 갑니다\"", "코너킥을 골문 앞으로 바로 올리지 않고 가까이 다가온 동료에게 짧게 줬다는 뜻이다(3면)."),
            it("공격", "\"감아 차는 인스윙\"", "골문 쪽으로 휘어 들어오는 공이다. 반대로 휘어 나가는 공은 아웃스윙이다(2면)."),
            it("수비", "\"벽을 쌓습니다\"", "직접 프리킥을 막으려고 수비 선수들이 나란히 서는 것이다. 공에서 9.15m 이상 떨어져야 한다(2면)."),
            it("수비", "\"지역 방어로 서 있네요\"", "선수 몇 명이 사람이 아니라 골문 앞의 자리를 맡았다는 말이다(4면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 코너킥을 볼 때", [
            "첫째, 공이 날아가는 길을 본다. 골문 쪽으로 휘어 오면 인스윙, 골문에서 멀어지며 휘면 아웃스윙이다(2면). 같은 키커가 왼쪽과 오른쪽 코너에서 찰 때 공이 어떻게 달라지는지 견줘 보면 재미있다.",
            "둘째, 차기 직전 박스 안 공격 선수들이 어디에 모여 있는지 본다. 한 줄로 서 있다면 기차, 니어 포스트 근처에 몰려 있다면 니어 포스트를 노린다는 신호일 수 있다(5면).",
            "셋째, 수비 쪽에서 골 에어리어 앞에 일렬로 서서 움직이지 않는 선수가 몇 명인지 센다. 넷 이상이 사람 대신 자리를 지키고 있다면 FIFA가 지역 방어라고 부르는 모양에 가깝다(4면).",
            "넷째, 프리킥 때는 벽과 공 사이 거리, 벽 옆에 붙은 공격 선수를 본다(2면, 5면).",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 코너킥과 프리킥을 맡은 선수를 고르려 했다. 그러나 누가 몇 번 찼고 그 뒤에 골이 났는지는 부가기록이 있어야 알 수 있고, 편집부가 가진 그런 기록은 2026 시즌뿐이다. 프리킥 골 수를 구단·연맹 자료나 기사로 확인한 선수도 이번에는 찾지 못했다.",
            "확인되지 않은 것을 적을 수는 없어 비워 둔다. 전주성을 흔든 전북의 프리킥 골이나 코너킥 골, 그 공을 찬 선수가 떠오른다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="세트피스가 들어간 말"))

    # ---------- 10면 정리 ----------
    PGS.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("세트피스", "공을 멈춰 놓고 다시 시작하는 장면. 경기 규칙은 '다시 시작하는 방법'으로 부른다(8조)"),
            ("코너킥", "수비팀 선수가 마지막으로 닿은 공 전체가 골라인을 넘고 골이 되지 않으면 공격팀이 찬다. 상대는 코너 아크에서 9.15m 이상(17조)"),
            ("프리킥", "직접은 바로 들어가면 골, 간접은 바로 들어가면 골킥. 상대는 공에서 9.15m 이상, 셋 이상의 벽에서 공격팀은 1m 이상(13조)"),
            ("니어 · 파 포스트", "공을 차는 쪽에서 가까운 골대와 먼 골대"),
            ("인스윙 · 아웃스윙", "골문 쪽으로 휘어 오는 공, 골문에서 멀어지며 휘는 공"),
            ("지역 · 대인 방어", "넷 이상이 자리를 맡으면 지역 방어, 자리를 맡는 선수가 셋 이하이고 대부분이 사람을 맡으면 대인 방어(FIFA)"),
            ("2026 전북", f"코너킥 {J['n']}번, 세트피스 골 {JG['sp']}골(페널티킥·자책골을 뺀 골의 {SHARE_J}%, 상대 팀 {SHARE_O}%)"),
            ("전북의 사람들", f"코너킥 {kjg} {J['who'][kjg]}개 · 세트피스 골 {tg} {SCORER[tg]}골 · 상대 코너킥 클리어링 {md_} {DCL[md_]}번"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "세트피스 퀴즈", "items": [
            {"title": "코너킥을 찰 때 상대 선수는 공이 경기 중이 될 때까지 코너 아크에서 몇 m 이상 떨어져야 하나?", "text": "9.15m (경기 규칙 17조)"},
            {"title": "간접 프리킥이 다른 선수에게 닿지 않고 상대 골문에 바로 들어가면?", "text": "골이 아니고 골킥 (경기 규칙 13조)"},
            {"title": "코너킥을 바로 받은 선수는 오프사이드 반칙이 될 수 있나?", "text": "아니다. 코너킥에서 바로 받으면 오프사이드 반칙이 아니다 (경기 규칙 11조)"},
            {"title": "2026 전북에서 코너킥을 가장 많이 찬 선수는?", "text": f"{kjg} (부가기록 {J['who'][kjg]}개, 편집부 계산)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '기대 득점(xG)'이다.",
            "12편 '수비 블록', 4편 '전방 압박'을 함께 읽으면 경기 중의 수비와 세트피스 수비가 어떻게 다른지 더 잘 보인다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PGS


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 멈춘 공에서 시작하는 약속",
        "summary": "코너킥과 프리킥의 규칙, 니어 포스트와 파 포스트, 인스윙과 아웃스윙, 지역 방어와 대인 방어를 그림으로 풀었다. 2026 전북과 상대 팀의 코너킥이 어디로 갔고 세트피스에서 골이 몇 개 나왔는지 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "공이 멈춘 몇십 초의 약속"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 세트피스", "tagline": "SET PIECES"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_13"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
