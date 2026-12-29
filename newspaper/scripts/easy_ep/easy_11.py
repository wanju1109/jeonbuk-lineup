"""칼럼 '알고 보면 쉬운 축구' 11편 '역습과 전환'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_11.py special/easy-11.json
    python scripts/bento_tools.py check special/easy-11.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표와 기록 시각)으로 센 편집부 계산이다. 두 팀에 같은 기준을 쓴다.
- 공을 되찾은 행동: 태클 성공(TKS), 인터셉트(INT), 패스 차단(CUT), 볼 획득(RCV). 골키퍼 행동(TYPE_CD 'GK')은 뺀다(4편과 같다).
- 전환(공격으로 바뀐 순간): 위 행동 가운데, 바로 앞에 공을 다룬 쪽이 상대였던 것. '공을 다룬 기록'은 파울·경고·오프사이드(FO),
  팀 기록(TS), 경합에서 진 기록(ADL·GDL), 태클 실패(TKU), 실점(GC), 빈 코드를 뺀 모든 이벤트다.
  같은 초에 찍힌 기록은 순서가 뒤바뀔 수 있어, 앞선 기록은 '더 이른 초의 기록이거나 같은 초의 상대 기록'에서 찾는다.
  우리 코너킥·프리킥 뒤 10초 안에 되찾은 것은 뺀다(세트피스 뒤 흘러나온 공).
- 역습 장면(편집부 기준): 전환 뒤 15초 안에, 상대가 공을 다루기 전에(같은 초 뒤의 상대 기록 없음), 파울·세트피스 없이
  우리 팀이 '슈팅으로 이어진 패스'(키패스 표시)를 하거나 골(자책골·페널티킥·프리킥 직접 슈팅 제외)을 넣은 것.
  부가기록의 슈팅 횟수는 포털 합계와 맞지 않아(easy_tools.events 설명) 패스 없이 혼자 찬 슈팅은 골만 센다.
- 구역: 경기장 길이를 셋으로 나눈다(x < 33.3 자기 진영 3분의 1, x ≥ 66.7 상대 진영 3분의 1).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import easy_numbers as E  # 1편의 도구를 같이 쓴다
from easy_tools import events

NP = Path(__file__).resolve().parents[2]
PUB = "2027-01-01"
SEQ, LABEL, PART = 11, "11편", "역습과 전환"
TITLE = "역습과 전환"

E.PLAYERS.update({"이영재": ("20150104", 28), "이탈로": ("20260365", 95), "모따": ("20230224", 99), "김태현": ("20180185", 77),
                  "감보아": ("20250353", 16), "김예건": ("20260293", 73), "기티스": ("20260224", 81), "전병관": ("20210124", 14),
                  "김하준": ("20230250", 15), "박지수": ("20130142", 5)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

# ---------------------------------------------------------------- 숫자
T1, T2 = 100 / 3, 200 / 3
W = 15  # 초
WIN = {"TKS", "INT", "CUT", "RCV"}


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


def ts(e):
    return e["MIN_TIME"] * 60 + e["SEC_TIME"]


def is_win(e):
    return e["detail"] in WIN and e["kind"] != "GK"


def touch(e):
    return e["kind"] not in ("FO", "TS") and e["detail"] not in ("ADL", "GDL", "TKU", "GC", "")


def is_goal(e):
    return e["kind"] == "ST" and e["detail"] == "GL" and e["OWN_GOAL_CODE"] == "N" and e["TYPE_DETAIL_CD2"] == ""


EV = sorted(events(), key=lambda e: (int(e["GAME_ID"]), e["PERIOD_ID"], ts(e), e["SEQ"]))
assert len({e["GAME_ID"] for e in EV}) == 38


def same(a, b):
    return a["GAME_ID"] == b["GAME_ID"] and a["PERIOD_ID"] == b["PERIOD_ID"]


TR = []  # 전환 목록: {r, us, z, scene, goal, chain}
for i, r in enumerate(EV):
    if not is_win(r):
        continue
    us = r["us"]
    prev, setp = None, False
    for j in range(i - 1, -1, -1):
        e = EV[j]
        if not same(e, r) or ts(r) - ts(e) > 60:
            break
        if e["us"] == us and e["kind"] == "PS" and e["TYPE_DETAIL_CD2"] in ("CK", "FK") and ts(r) - ts(e) <= 10:
            setp = True
        if prev is None and (ts(e) < ts(r) or e["us"] != us) and touch(e):
            prev = e
    if prev is None or prev["us"] == us or setp:
        continue
    sc, gl, chain = None, None, [r]
    for e in EV[i + 1:]:
        if not same(e, r) or ts(e) - ts(r) > W:
            break
        if e["us"] != us:
            if ts(e) > ts(r) and touch(e):
                break
            continue
        if e["kind"] == "FO" and ts(e) > ts(r):
            break
        if e["kind"] in ("PS", "ST") and e["TYPE_DETAIL_CD2"]:
            break
        if e["kind"] in ("PS", "ST", "SR"):
            chain.append(e)
        if e["kind"] == "PS" and e.get("KEYPASS_YN_CD") == "Y" and sc is None:
            sc = e
        if is_goal(e):
            gl = e
            break
    TR.append({"r": r, "us": us, "z": third(r["x"]), "half": r["x"] < 50, "scene": bool(sc or gl), "goal": gl, "chain": chain,
               "sec": ts(gl) - ts(r) if gl else None})

K = {}
for us in (True, False):
    t = [x for x in TR if x["us"] == us]
    K[us] = {
        "n": len(t), "z": Counter(x["z"] for x in t), "sz": Counter(x["z"] for x in t if x["scene"]),
        "gz": Counter(x["z"] for x in t if x["goal"]), "s": sum(x["scene"] for x in t), "g": sum(bool(x["goal"]) for x in t),
        "hs": sum(x["scene"] for x in t if x["half"]), "hg": sum(bool(x["goal"]) for x in t if x["half"]), "hn": sum(x["half"] for x in t),
    }
    k = K[us]
    k["rate"] = {z: 100 * k["sz"][z] / k["z"][z] for z in range(3)}
    k["all_rate"] = 100 * k["s"] / k["n"]
    assert sum(k["z"].values()) == k["n"] and sum(k["sz"].values()) == k["s"] and sum(k["gz"].values()) == k["g"]
# 골은 한 번만 센다
for us in (True, False):
    gids = [(x["goal"]["GAME_ID"], x["goal"]["PERIOD_ID"], ts(x["goal"]), x["goal"]["PLAYER_ID"]) for x in TR if x["us"] == us and x["goal"]]
    assert len(gids) == len(set(gids))

# 리그 득점·실점(경기 결과)
IDX = json.loads((NP.parent / "c_report" / "data" / "index.json").read_text(encoding="utf-8"))["matches"]
GF = sum(int(m["score"].split(":")[0 if m["home"] == "전북" else 1]) for m in IDX)
GA = sum(int(m["score"].split(":")[1 if m["home"] == "전북" else 0]) for m in IDX)

JG = [x for x in TR if x["us"] and x["goal"]]
SEC_MED = median(x["sec"] for x in JG)
NPASS = Counter(sum(1 for e in x["chain"] if e["kind"] == "PS" and e["detail"] in ("PSS", "OPCS")) for x in JG)

# 선수별(전북): 전환을 시작한 선수
PT = Counter(x["r"]["name"] for x in TR if x["us"])
PS_ = Counter(x["r"]["name"] for x in TR if x["us"] and x["scene"])
PG_ = Counter(x["r"]["name"] for x in TR if x["us"] and x["goal"])
PH = Counter(x["r"]["name"] for x in TR if x["us"] and x["scene"] and x["half"])
SCORER = Counter(x["goal"]["name"] for x in JG)
_P = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
_c = _P["columns"]
MIN = {r[_c["name"]]: int(r[_c["minutes"]].replace(",", "")) for r in _P["rows"] if r[0] == "전북" and r[1] == "2026"}
P90 = {n: 90 * PS_[n] / MIN[n] for n in PS_ if MIN.get(n, 0) >= 1000}


# 본문에 쓰는 핵심 숫자 확인
JB, OP = K[True], K[False]
assert (JB["n"], JB["s"], JB["g"]) == (2761, 146, 20) and (OP["n"], OP["s"], OP["g"]) == (2698, 116, 13)
assert [JB["z"][z] for z in range(3)] == [1176, 1083, 502] and [JB["sz"][z] for z in range(3)] == [20, 55, 71] and [JB["gz"][z] for z in range(3)] == [6, 4, 10]
assert [OP["z"][z] for z in range(3)] == [1063, 1143, 492] and [OP["sz"][z] for z in range(3)] == [18, 59, 39] and [OP["gz"][z] for z in range(3)] == [1, 10, 2]
assert round(JB["rate"][2], 1) == 14.1 and round(OP["rate"][2], 1) == 7.9 and round(JB["rate"][0], 1) == 1.7 and round(JB["rate"][1], 1) == 5.1
assert (JB["hn"], JB["hs"], JB["hg"]) == (1766, 38, 7) and (OP["hn"], OP["hs"], OP["hg"]) == (1647, 37, 4)
assert GF == 47 and GA == 40 and SEC_MED == 5.5 and sum(NPASS.values()) == 20 and NPASS[0] == 6 and NPASS[3] == 2 and max(NPASS) == 3
assert PS_.most_common(2) == [("김진규", 18), ("강상윤", 18)] and PS_.most_common(3)[2][1] < 18
assert PG_.most_common(1) == [("이승우", 4)] and PG_["김진규"] == 2 and PG_["강상윤"] == 2 and PS_["이승우"] == 8
assert SCORER.most_common(1) == [("티아고", 7)]
assert max(P90, key=P90.get) == "이영재" and round(P90["이영재"], 2) == 0.74 and PS_["이영재"] == 12 and MIN["이영재"] == 1457
assert PT.most_common(1) == [("김영빈", 251)] and PS_["김영빈"] == 6
assert MIN["김진규"] == 2677 and MIN["강상윤"] == 2837

TOP = sorted(PS_.items(), key=lambda kv: (-kv[1], -PG_[kv[0]], kv[0]))[:8]


def scene_of(date, name, z):
    return next(x for x in JG if x["goal"]["match"]["date"] == date and x["r"]["name"] == name and x["z"] == z)


SC1 = scene_of("2026-05-05", "오베르단", 0)   # 자기 진영 3분의 1에서 시작해 패스 세 번
SC2 = scene_of("2026-03-21", "김영빈", 0)     # 자기 진영에서 긴 패스로
assert SC1["sec"] == 12 and SC2["sec"] == 7 and SC1["r"]["detail"] == "INT" and SC1["z"] == 0 and SC2["z"] == 0
assert [e["name"] for e in SC1["chain"]] == ["오베르단", "오베르단", "이승우", "이영재", "티아고"]
assert [e["name"] for e in SC2["chain"]] == ["김영빈", "김영빈", "모따", "이동준"]


def opp_name(m):
    return m["away"] if m["home"] in ("전북", "전북현대") else m["home"]


def f1(v):
    return f"{v:.1f}"


def py(y):  # 부가기록 y(0~100) -> 그림 y(0~64)
    return round(y * 0.64, 1)


# ---------------------------------------------------------------- 지면 도구
U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "FIFA 트레이닝 센터 '역습' (2021.11.08)": "https://www.fifatrainingcentre.com/en/game/game-analysis/transition-to-attacking/the-counter-attack.php",
    "FIFA 트레이닝 센터 '공을 잃은 뒤의 반응' (2021.11.08)": "https://www.fifatrainingcentre.com/en/game/game-analysis/transition-to-defending/the-reaction-to-losing-the-ball.php",
    "프리미어리그 공식 홈페이지 (2025.03.26)": "https://www.premierleague.com/en/news/4272576",
    "프리미어리그 공식 홈페이지 (2024.05.29)": "https://www.premierleague.com/en/news/4028988",
    "프리미어리그 공식 홈페이지 (2023.06.13)": "https://www.premierleague.com/en/news/3535482",
    "프리미어리그 공식 홈페이지 (2022.04.12)": "https://www.premierleague.com/en/news/2554989",
    "프리미어리그 공식 홈페이지 (2025.06.22)": "https://www.premierleague.com/en/news/4244321",
    "슈필페어라거룽 용어집 '전환의 순간'": "https://spielverlagerung.com/glossary/tactical-terms/transition-moment/",
    "슈필페어라거룽 용어집 '역습 축구'": "https://spielverlagerung.com/glossary/philosophies/counterattacking-football/",
    "슈필페어라거룽 용어집 '카운터 프레싱'": "https://spielverlagerung.com/glossary/tactical-methods/counterpressing/",
    "슈필페어라거룽 (2022.06.16)": "https://spielverlagerung.com/2022/06/16/tactical-theory-rest-attack%EF%BF%BC/",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
FCA, FLB = "FIFA 트레이닝 센터 '역습' (2021.11.08)", "FIFA 트레이닝 센터 '공을 잃은 뒤의 반응' (2021.11.08)"
PL25, PL24, PL23, PL22, PLCP = ("프리미어리그 공식 홈페이지 (2025.03.26)", "프리미어리그 공식 홈페이지 (2024.05.29)",
                                "프리미어리그 공식 홈페이지 (2023.06.13)", "프리미어리그 공식 홈페이지 (2022.04.12)", "프리미어리그 공식 홈페이지 (2025.06.22)")
SVT, SVC, SVP, SVR = ("슈필페어라거룽 용어집 '전환의 순간'", "슈필페어라거룽 용어집 '역습 축구'", "슈필페어라거룽 용어집 '카운터 프레싱'", "슈필페어라거룽 (2022.06.16)")
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록의 좌표와 기록 시각으로 센 편집부 계산이다"
RULE = ("편집부 기준. '전환'은 상대가 공을 다룬 바로 다음에 태클 성공·인터셉트·패스 차단·볼 획득으로 공을 되찾은 순간(골키퍼 제외, 우리 코너킥·프리킥 뒤 10초 안은 뺐다). "
        "'역습 장면'은 그 뒤 15초 안에, 상대가 공을 다시 다루기 전에, 파울이나 세트피스 없이 슈팅으로 이어진 패스(부가기록의 키패스 표시)가 나오거나 골이 들어간 것. "
        "부가기록의 슈팅 횟수는 공식 합계와 맞지 않아 패스 없이 혼자 찬 슈팅은 골만 셌다")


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


GK = [opp(98, 32)]
SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북과 상대 팀의 수비·패스·골 기록, 선수 출전 시간", "K리그 데이터포털"),
    ("역습의 뜻과 네 단계, 하우 감독의 코너킥 이야기, 벨기에", FCA),
    ("개인·집단 카운터 프레스, 공을 잃은 뒤의 반응", FLB),
    ("옵타의 '빠른 역습' 정의, 무리뉴와 과르디올라, 2024/25 숫자", PL25),
    ("2023/24 빠른 역습 599회, 본머스 슈팅 47개", PL24),
    ("2018/19~2022/23 빠른 역습 골", PL23),
    ("2021/22 아스널의 역습 골, 스미스 로우의 골", PL22),
    ("카운터 프레싱의 뜻과 약점", PLCP),
    ("'전환의 순간'의 뜻", SVT),
    ("'역습 축구'의 뜻", SVC),
    ("'카운터 프레싱'의 뜻", SVP),
    ("레스트 디펜스(남는 수비)의 뜻", SVR),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]
if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "--dump":  # 숫자만 찍어 본다
    for us in (True, False):
        print(us, {k: v for k, v in K[us].items()})
    print("GF/GA", GF, GA, "med", SEC_MED, NPASS)
    print("PT", PT.most_common(8)); print("PS", PS_.most_common(10)); print("PG", PG_.most_common(6)); print("PH", PH.most_common(6))
    print("SCORER", SCORER.most_common(6)); print("P90", sorted(P90.items(), key=lambda kv: -kv[1])[:6])
    for x in JG:
        r, g = x["r"], x["goal"]
        print(g["match"]["date"], g["match"]["home"], g["match"]["away"], r["name"], r["detail"], round(r["x"], 1), round(r["y"], 1), "->", g["name"], x["sec"], "s", g["MIN_TIME"], "분",
              [(e["name"], e["detail"], round(e["x"]), round(e["y"]), e["ex"] and round(e["ex"]), e["ey"] and round(e["ey"]), ts(e) - ts(r)) for e in x["chain"]])
    sys.exit()


def build_pages():
    PG = []
    z0, z1, z2 = (JB["z"][z] for z in range(3))
    s0, s1, s2 = (JB["sz"][z] for z in range(3))
    g0, g1, g2 = (JB["gz"][z] for z in range(3))
    o0, o1, o2 = (OP["z"][z] for z in range(3))
    os0, os1, os2 = (OP["sz"][z] for z in range(3))
    og0, og1, og2 = (OP["gz"][z] for z in range(3))
    r0, r1, r2 = (JB["rate"][z] for z in range(3))
    q0, q1, q2 = (OP["rate"][z] for z in range(3))
    kj, ksy, lsw, lyj = "김진규", "강상윤", "이승우", "이영재"

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:이승우:250702-1",
         "kicker": f"칼럼 {LABEL} · 공이 바뀌는 순간", "title": TITLE,
         "dek": "공을 빼앗은 직후, 그리고 잃은 직후. 경기에서 가장 짧고 가장 위험한 몇 초를 그림으로 푼다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 이승우. 2026 시즌 전북에서 골로 이어진 역습 장면을 가장 많이 시작한 선수다(편집부 기준 {PG_[lsw]}골, 8면)"},
        art([
            "상대 코너킥이 끝나고 공이 흘러나온다. 전북 미드필더가 발을 뻗어 끊어 낸다. 고개를 들자마자 앞으로 길게 찬다. 측면에서 윙어가 달려 나가고, 상대 수비는 뒤로 돌아 뛴다. 해설자의 목소리가 높아진다. \"역습! 전북의 빠른 역습입니다.\"",
            "공은 경기 내내 두 팀 사이를 오간다. 공을 되찾는 순간 수비하던 팀은 공격하는 팀이 되고, 공을 잃는 순간 공격하던 팀은 수비하는 팀이 된다. 이 바뀌는 순간을 전환(트랜지션)이라고 한다. 독일 전술 분석 사이트 슈필페어라거룽의 용어집은 '공을 얻거나 잃는 순간이 전환의 순간'이라고 쓰고, 그때 팀은 모양을 바꾸려는 참이라 흐트러져 있을 수 있다고 덧붙인다.",
            "역습은 그 순간을 공격에 쓰는 일이다. FIFA 트레이닝 센터는 역습을 '공을 되찾은 팀이 곧바로 빠르고 강하게 상대를 공격하는 것'이라고 풀었다.",
            "4편 '전방 압박'에서 공을 잃은 직후 다시 빼앗으러 가는 게겐프레싱(카운터 프레싱)을 다뤘다. 이번에는 그 반대편, 공을 되찾은 직후의 몇 초를 중심으로 본다. 뒤쪽에서는 2026 시즌 전북과 상대 팀이 공을 되찾은 뒤 15초 안에 무엇을 했는지 직접 셌다(7면).",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("역습 한 장면",
           "아래가 우리 골문, 위가 상대 골문이다. 미드필더(금색)가 공을 끊자마자 측면의 빈 곳으로 길게 차고, 같은 순간 윙어가 그곳으로 달려 나간다. 공격하던 상대(회색)도 같은 순간 자기 골문 쪽으로 돌아 뛴다. 윙어가 공을 받으면 최전방 공격수(파란색)가 골문 앞으로 뛰어들며 마지막 패스를 받는다. 사진은 2026 시즌 전북 선수다. 실제 경기 장면은 아니고 쉽게 그린 그림이다",
           players=GK + [pl(34, 30, "8", "hot", n="오베르단", image=img("오베르단")),
                         pl(80, 14, "10", "hot", n="이승우", image=img("이승우"), fx=52, fy=8, step=0),
                         opp(62, 30, fx=44, fy=30, step=0), opp(60, 46, fx=42, fy=48, step=0),
                         opp(90, 24, fx=82, fy=24, step=0), opp(91, 44, fx=82, fy=42, step=0),
                         pl(86, 34, "9", "sub", n="티아고", image=img("티아고"), fx=68, fy=36, step=1)],
           arrows=[(34, 30, 80, 14, "hot", 0), (80, 14, 86, 34, "hot", 1), (86, 34, 100, 32, "sub", 2)],
           span=7),
        table("30초 요약", [
            ("전환", "공을 얻거나 잃는 순간. 두 팀 모두 모양이 바뀌는 중이라 흐트러져 있다"),
            ("역습", "공을 되찾은 팀이 곧바로 빠르고 강하게 공격하는 것(FIFA)"),
            ("카운터 프레싱", "공을 잃자마자 다시 빼앗으러 가는 것. 4편에서 다뤘다"),
            ("왜 무섭나", "상대가 자리를 잡기 전에 수비 뒤 빈 곳을 노린다"),
            ("2026 전북", f"상대 진영 3분의 1에서 되찾은 전환 {z2}번 중 {s2}번이 역습 장면이 됐다(100번당 {f1(r2)}번). 상대 팀은 {f1(q2)}번"),
        ], span=5, caption="2026 전북 숫자는 7면의 편집부 계산"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("전환과 역습은 무슨 말인가", [
        art([
            "전환은 경기 규칙에 나오는 말이 아니다. 경기를 나눠서 설명하려고 쓰는 말이다. FIFA가 지도자에게 경기 분석을 보여 주는 FIFA 트레이닝 센터는 글을 '공을 가졌을 때', '공이 없을 때', '공격으로 전환', '수비로 전환', '세트피스'로 나눠 싣는다. 공을 가진 시간과 공이 없는 시간 사이에 바뀌는 순간 둘을 따로 떼어 본다는 뜻이다.",
            "공격으로 전환은 공을 되찾은 순간이다. 수비로 전환은 공을 잃은 순간이다. 슈필페어라거룽의 용어집은 그 순간 팀이 모양을 바꾸려는 참이라 흐트러져 있을 수 있다고 쓴다. 보통 팀은 공을 가지면 경기장을 넓게 쓰려고 벌려 서고, 수비할 때는 간격을 좁힌다. 바뀌는 중에는 둘 다 아니다.",
            "역습(카운터어택)은 공격으로 전환한 순간을 살리는 공격이다. FIFA 트레이닝 센터는 역습이 '직접적이고, 수비 줄 뒤의 공간을 노리는 것'이라고 썼다. 역습하는 팀이 빠르면 상대는 자리를 잡을 틈도 없이 기회를 내준다고도 썼다.",
            "기록하는 쪽에도 기준이 있다. 프리미어리그 공식 홈페이지에 실린 축구 기록 회사 옵타의 분석 글은 '빠른 역습(fast break)'을 '자기 진영에서 시작해, 적어도 일부가 정리되지 않은 상대 수비를 상대로 빠르게 하는 역습'으로 정의했다.",
        ], span=7, title="공이 바뀌는 두 순간"),
        table("경기를 나누는 다섯 갈래 (FIFA 트레이닝 센터)", [
            ("공을 가졌을 때", "우리가 공격한다"),
            ("공격으로 전환", "공을 되찾은 순간. 역습이 여기서 나온다"),
            ("공이 없을 때", "상대가 공격하고 우리가 수비한다"),
            ("수비로 전환", "공을 잃은 순간. 카운터 프레싱이 여기서 나온다(4편)"),
            ("세트피스", "코너킥·프리킥처럼 멈춘 공에서 시작하는 장면"),
        ], span=5, rule=False, caption="FIFA 트레이닝 센터의 경기 분석 글 분류. 설명은 편집부가 붙였다"),
        vp("전환의 순간, 상대는 흐트러져 있다",
           "공격하던 상대(회색)는 넓게 퍼져 있었다. 전북(금색)이 공을 끊는 순간 상대는 모두 같은 때에 자기 골문 쪽으로 돌아 뛴다. 아직 수비 모양을 갖추지 못했다. 쉽게 그린 그림이다",
           players=GK + [pl(36, 32, "", "hot"),
                         opp(58, 8, fx=34, fy=6), opp(54, 26, fx=30, fy=22), opp(55, 42, fx=32, fy=44), opp(60, 58, fx=38, fy=58),
                         opp(78, 26, fx=66, fy=26), opp(80, 40, fx=68, fy=40)],
           arrows=[(34, 6, 58, 8, "", None, False), (30, 22, 54, 26, "", None, False), (32, 44, 55, 42, "", None, False), (38, 58, 60, 58, "", None, False)],
           sync=True, span=6),
        box("헷갈리는 말", "역습 축구, 전환 축구, 카운터 프레싱", [
            "역습은 '언제' 공격하느냐의 말이다. 공을 되찾은 바로 그 순간을 쓴다. 슈필페어라거룽의 용어집은 '역습 축구'를 깊이 내려앉아 수비하던 팀이 공을 너무 많이 만지지 않고 빠르게 앞으로 옮기려는 경기 방식이라고 설명한다.",
            "같은 용어집은 이것을 '전환 축구'와 헷갈리지 말라고 쓴다. 전환 축구는 미드필드에서 압박과 카운터 프레싱으로 상대 골문에서 비교적 가까운 곳에서 공을 따내, 흐트러진 상대를 노리는 방식이다.",
            "카운터 프레싱은 공을 잃은 쪽의 말이다. 공을 잃자마자 다시 빼앗으러 가서 상대의 역습을 막는다(4편). 그래서 역습과 카운터 프레싱은 같은 순간을 서로 반대편에서 본 말이다.",
        ], span=6),
    ], teaser="공이 바뀌는 두 순간"))

    # ---------- 3면 왜 무섭나 ----------
    PG.append(page("역습은 왜 무섭나", [
        art([
            "역습이 무서운 까닭은 공을 잃은 팀의 모양에 있다. 공격하는 팀은 경기장을 넓게 쓰려고 선수를 곳곳에 벌려 세운다. 풀백도 높이 올라간다. 그 순간 공을 잃으면 그 넓은 모양 그대로 수비를 해야 한다.",
            "프리미어리그 공식 홈페이지는 2021-22 시즌 아스널을 예로 들었다. 아스널은 그 시즌(기사가 나온 4월까지) 역습 골 6개로 리그에서 가장 많았고, 그중 4개가 높이 올라간 상대 풀백이 비워 둔 곳을 파고들어 나왔다.",
            "FIFA 트레이닝 센터는 빠르게 해낸 역습이 공격하는 팀에 수적 우위를 가져다준다고 쓴다. 공을 되찾은 순간 앞쪽의 모든 선수가 곧바로 앞으로 나서야 한다고도 했다.",
            "같은 글은 에디 하우 감독의 말을 소개한다. 본머스를 이끌 때 그는 자기 팀이 코너킥을 얻은 직후가 늘 가장 약한 때라고 말했다. 맨체스터 시티, 리버풀, 레스터 시티, 첼시 같은 강팀과의 경기를 분석해 보니, 코너킥처럼 공격하기 좋은 순간에 역습으로 골을 내주는 일이 늘고 있었다는 것이다. 글은 네 팀 모두 수비를 공격으로 바꾸는 속도로 이름났고, 특히 지친 경기 막판에 자리를 비운 수비수들의 틈을 파고들었다고 썼다.",
        ], span=12, title="넓게 퍼진 채로 공을 잃으면"),
        vp("① 풀백이 비운 곳",
           "상대 풀백(회색, 오른쪽 하프라인 근처)이 높이 올라가 있다가 공을 잃었다. 공을 받은 전북 공격수(금색)가 그 풀백 뒤 빈 곳으로 패스하고, 미드필더(파란색)가 같은 순간 그곳으로 뛰어든다. 쉽게 그린 그림이다",
           players=GK + [opp(46, 52), opp(84, 30), opp(84, 44), opp(80, 16),
                         pl(58, 34, "9", "hot"), pl(76, 52, "", "sub", fx=50, fy=40, step=0)],
           arrows=[(58, 34, 76, 53, "hot", 0), (50, 40, 76, 52, "sub", 0, False)], span=4),
        vp("② 앞으로 뛰는 쪽이 많다",
           "공을 끊은 순간 전북(금색·파란색) 셋이 앞으로, 상대(회색) 수비는 둘만 남아 뒤로 뛴다. 같은 순간 모두 함께 움직인다. 셋 대 둘이다. 쉽게 그린 그림이다",
           players=GK + [pl(68, 32, "", "hot", fx=50, fy=32), pl(70, 12, "", "sub", fx=52, fy=10), pl(70, 52, "", "sub", fx=52, fy=54),
                         opp(80, 24, fx=68, fy=24), opp(80, 40, fx=68, fy=40)],
           arrows=[(50, 32, 70, 32, "hot", None, False)], sync=True, span=4),
        vp("③ 코너킥 뒤가 위험하다",
           "회색 팀의 코너킥이 막혔다. 회색 선수 다섯이 전북 골문 앞(아래쪽)에 몰려 있다. 공을 걷어 낸 전북(금색)이 앞으로 차고, 같은 순간 공격수(파란색)가 빈 상대 진영으로 달린다. 쉽게 그린 그림이다",
           players=[pl(4, 32, "", "")] + [opp(10, 24), opp(9, 34), opp(12, 42), opp(16, 30), opp(20, 50), opp(60, 34)] +
                   [pl(18, 38, "", "hot"), pl(68, 22, "", "sub", fx=40, fy=20, step=0)],
           arrows=[(18, 38, 68, 22, "hot", 0), (40, 20, 68, 22, "sub", 0, False)], span=4),
    ], teaser="넓게 퍼진 채로 공을 잃으면"))

    # ---------- 4면 막는 법 ----------
    PG.append(page("역습을 막는 법", [
        art([
            "역습을 막는 길은 크게 둘이다. 공을 잃자마자 다시 빼앗는 것, 그리고 공을 잃기 전부터 뒤를 챙겨 두는 것이다.",
            "첫째는 카운터 프레싱이다(4편). 프리미어리그 공식 홈페이지에 실린 코치스 보이스의 해설은 카운터 프레싱이 성공하면 상대가 역습을 시작하지 못한다고 쓴다. FIFA 트레이닝 센터는 두 가지를 나눈다. 공을 잃은 선수가 혼자 바로 달려드는 '개인 카운터 프레스', 여러 명, 때로는 필드 선수 모두가 정해진 신호에 따라 함께 조이는 '집단 카운터 프레스'다.",
            "둘째는 공격하는 동안 남겨 두는 수비다. 슈필페어라거룽의 2022년 글은 이것을 '레스트 디펜스'라고 부른다. 공격에 더 보탬이 되지 못하는 선수들이 공을 가진 동안 미리 자리를 잡아 상대 역습에 대비하는 것이다. 같은 글은 공 가까이 있는 선수들은 카운터 프레싱을, 공에서 먼 선수들은 레스트 디펜스를 맡는다고 정리한다.",
            "약점도 있다. 코치스 보이스의 해설은 카운터 프레싱을 하는 팀의 가장 큰 문제가 상대에게 파고들 공간을 남기는 것이라고 쓴다. FIFA 트레이닝 센터는 혼자 거는 카운터 프레스는 상대가 빠져나가도 팀 수비가 덜 흔들린다고 쓴다. 관여한 선수가 적기 때문이다. 여럿이 함께 달려들수록 빠져나갔을 때 뒤가 더 엷어진다는 뜻이다.",
        ], span=12, title="곧바로 빼앗거나, 미리 남겨 두거나"),
        vp("① 잃은 자리에서 곧바로",
           "전북(금색)이 상대 진영에서 공을 잃었다. 공을 잃은 선수와 가까운 둘이 같은 순간 공을 가진 상대(회색)를 둘러싼다. 4편에서 본 카운터 프레싱이다. 쉽게 그린 그림이다",
           players=GK + [opp(72, 32), pl(76, 34, "", "hot", fx=80, fy=36), pl(70, 24, "", "sub", fx=64, fy=18), pl(68, 40, "", "sub", fx=62, fy=46), opp(84, 24), opp(84, 44)],
           arrows=[(80, 36, 76, 34, "hot", None, False), (64, 18, 70, 24, "sub", None, False), (62, 46, 68, 40, "sub", None, False)], sync=True, span=4),
        vp("② 공격하는 동안 남겨 둔 수비",
           "전북이 상대 진영에서 공격하고 있다. 금색 네 명은 공격에 가담하지 않고 뒤에 남아, 공을 잃으면 막을 자리를 미리 잡았다(레스트 디펜스). 아래쪽 회색 둘은 역습을 노리고 남아 있는 상대 공격수다",
           players=GK + [pl(80, 50, ""), pl(82, 32, ""), pl(80, 12, ""), pl(72, 40, ""),
                         pl(44, 22, "", "hot"), pl(44, 42, "", "hot"), pl(58, 32, "", "hot"), pl(58, 54, "", "hot"),
                         opp(52, 26), opp(52, 40), opp(86, 40), opp(86, 22)],
           anim=False, span=4),
        vp("③ 늦으면 상대가 자리를 잡는다",
           "공을 되찾은 전북(금색)이 머뭇거리는 사이 상대(회색)가 모두 같은 때에 돌아와 수비 줄을 맞춘다. 수비 뒤 빈 곳이 사라진다. 쉽게 그린 그림이다",
           players=GK + [pl(52, 32, "", "hot"),
                         opp(80, 12, fx=60, fy=8), opp(80, 26, fx=58, fy=24), opp(80, 40, fx=60, fy=42), opp(80, 54, fx=62, fy=58),
                         opp(68, 22, fx=50, fy=18), opp(68, 42, fx=48, fy=46)],
           arrows=[(60, 8, 80, 12, "", None, False), (58, 24, 80, 26, "", None, False), (60, 42, 80, 40, "", None, False), (62, 58, 80, 54, "", None, False)],
           sync=True, span=4),
    ], teaser="곧바로 빼앗거나, 미리 남겨 두거나"))

    # ---------- 5면 어떻게 하나 ----------
    PG.append(page("역습은 어떻게 하나", [
        art([
            "FIFA 트레이닝 센터는 역습을 네 단계로 나눈다. 공을 되찾는다. 공을 빠르게 앞으로 옮긴다. 공 없는 선수가 영리하게 움직인다. 마지막 패스를 정확하게 넣는다. 둘째와 셋째는 대개 같은 순간에 일어난다고 덧붙였다.",
            "첫째, 되찾기. 같은 글은 상대의 나쁜 패스, 좋은 태클, 인터셉트, 잘 걷어 낸 공 등 공이 넘어오는 길은 여러 가지라고 쓴다. 그리고 되도록 높은 곳, 곧 상대 골문 가까이에서 되찾으라고 했다.",
            "둘째, 앞으로. 공을 몰고 가거나 곧장 앞으로 패스한다. 공을 처음 되찾은 선수가 팀에서 공을 가장 잘 모는 동료를 첫 패스로 찾기도 한다. 되도록 적은 터치로 옮기라고 했다. 측면 공격수가 상대를 넓게 벌려 놓는 가장 중요한 선수인 경우가 많다고도 썼다.",
            "셋째, 공 없는 움직임. 최전방 공격수가 공 쪽으로 다가와 받아서 내준 뒤 곧바로 수비 뒤로 돌아 뛰는 장면을 예로 들었다. 그러면 적어도 두 명이 수비 뒤 공간을 노린다.",
            "넷째, 마지막 패스. 좋은 패스 하나가 수비수 두세 명을 한꺼번에 경기에서 지운다고 썼다. 역습의 성패가 패스의 정확도와 뛰는 길의 영리함에 달려 있다고도 했다.",
        ], span=12, title="되찾고, 앞으로, 뛰고, 넣는다"),
        vp("① 첫 패스는 앞으로",
           "공을 끊은 수비수(금색)가 곧장 앞의 미드필더(파란색)에게 준다. 미드필더는 같은 순간 받으러 내려오며 몸을 앞으로 연다. 쉽게 그린 그림이다",
           players=GK + [pl(30, 34, "", "hot"), pl(48, 30, "", "sub", fx=56, fy=28, step=0), opp(40, 40), opp(56, 44)],
           arrows=[(30, 34, 48, 30, "hot", 0), (56, 28, 48, 30, "sub", 0, False)], span=6),
        vp("② 측면으로 벌린다",
           "미드필더(파란색)가 공을 몰고 올라가는 동안 양쪽 윙어(금색)가 같은 순간 터치라인 쪽으로 벌려 달린다. 상대 수비(회색) 둘이 넓게 갈라진다. 쉽게 그린 그림이다",
           players=GK + [pl(62, 32, "", "sub", fx=48, fy=30), pl(76, 8, "", "hot", fx=60, fy=18), pl(76, 56, "", "hot", fx=60, fy=46),
                         opp(80, 24, fx=82, fy=28), opp(80, 40, fx=82, fy=36)],
           arrows=[(48, 30, 62, 32, "sub", None, False)], sync=True, span=6),
        vp("③ 받아서 내주고 뒤로",
           "최전방 공격수(금색 9번)가 내려와 공을 받아 옆의 동료(파란색)에게 내준다. 내주자마자 수비 뒤 공간을 향해 돌아 뛰고, 같은 순간 윙어도 뛰어든다. 둘이 수비 뒤를 노린다. 쉽게 그린 그림이다",
           players=GK + [pl(80, 30, "9", "hot", fx=70, fy=32, step=1), pl(64, 40, "", "sub"), pl(80, 52, "", "", fx=70, fy=56, step=1),
                         opp(84, 24), opp(84, 44)],
           arrows=[(64, 40, 70, 32, "sub", 0), (70, 32, 66, 40, "hot", 1), (70, 32, 80, 30, "hot", 1, False), (70, 56, 80, 52, "", 1, False)],
           span=6),
        vp("④ 수비 두세 명을 지우는 패스",
           "공을 가진 동료(파란색)가 수비 셋(회색) 사이로 찔러 넣는다. 패스가 나가는 순간 공격수(금색)가 수비 뒤로 달려 받는다. 패스 한 번에 수비 셋이 뒤에 남는다. 공격수는 패스가 나갈 때 수비 줄보다 뒤에서 출발한다. 쉽게 그린 그림이다",
           players=GK + [pl(68, 30, "", "sub"), pl(90, 36, "", "hot", fx=78, fy=40, step=0),
                         opp(80, 22), opp(80, 34), opp(80, 46)],
           arrows=[(68, 30, 90, 36, "hot", 0), (78, 40, 90, 36, "hot", 0, False)], span=6),
    ], teaser="되찾고, 앞으로, 뛰고, 넣는다"))

    # ---------- 6면 세계 ----------
    PG.append(page("세계의 본보기", [
        lst("세계의 본보기", "공식 기관이 역습의 본보기로 든 팀과 사람", [
            it("FIFA 트레이닝 센터 · 2021", "벨기에 대표팀", "FIFA 트레이닝 센터는 요즘 국가대표 축구에서 역습을 가장 잘하는 팀으로 벨기에를 꼽을 만하다고 썼다. 에덴 아자르, 케빈 더브라위너 같은 공을 잘 모는 선수에 로멜루 루카쿠의 빠른 발과 드리블이 더해져, 공이 넘어온 뒤 막기가 무척 어렵다고 했다.", FCA),
            it("프리미어리그 · 옵타 분석", "주제 무리뉴와 펩 과르디올라", "옵타 분석가 알리 트위데일은 과르디올라가 가장 두려워한 것이 전환이었다고 썼다. 반대로 무리뉴에게는 공을 갖는 것이 위험이고, 공을 갖지 않는 것은 빠른 전환으로 살릴 수 있는 강점이었다고 풀었다.", PL25),
            it("프리미어리그 · 2023/24", "본머스", "프리미어리그 공식 홈페이지는 새 감독 안도니 이라올라가 온 본머스가 이 시즌 빠른 역습에서 나온 슈팅 47개로 리그 1위에 올랐다고 썼다. 한 시즌 전에는 11개로 가장 적은 20위였다.", PL24),
            it("프리미어리그 · 2024/25", "노팅엄 포리스트", "같은 홈페이지의 옵타 분석은 이 시즌 노팅엄 포리스트가 극단적인 역습 축구로 3위를 달렸다고 썼다(기사가 나온 2025년 3월 기준). 평균 점유율은 39.5%로 리그에서 가장 낮았다.", PL25),
        ], span=6, rule=False, caption="대표는 편집부가 공식 기관의 설명을 보고 골랐다. 자유 라이선스 얼굴 사진은 이번에 확인하지 못해 이름만 적었다"),
        {"type": "timeline", "span": 6, "rule_top": False, "kicker": "숫자로 본 역습", "title": "프리미어리그의 빠른 역습", "items": [
            {"date": "2008/09", "title": "빠른 역습 골 84골", "text": "기록이 남은 뒤 한 시즌 최다였다(2023년 6월 기사 기준).", "source_name": PL23, "source_url": U[PL23]},
            {"date": "2021/22", "title": "54골", "text": "빠른 역습 404번에서 54골이 나왔다.", "source_name": PL23, "source_url": U[PL23]},
            {"date": "2022/23", "title": "83골", "text": "한 시즌 만에 53.7% 늘었다. 기록이 시작된 17년 전 이후 2008/09 다음으로 많았다.", "source_name": PL23, "source_url": U[PL23]},
            {"date": "2023/24", "title": "빠른 역습 599번", "text": "한 시즌 전(451번)보다 32.8% 늘었고, 빠른 역습에서 나온 슈팅은 526개, 골은 81골이었다.", "source_name": PL24, "source_url": U[PL24]},
            {"date": "2024/25", "title": "경기당 1.84번", "text": "슈팅으로 끝난 빠른 역습이 경기당 1.84번으로 2006/07 이후 가장 많았다(2025년 3월 기사 기준). 골은 경기당 0.30골이었다.", "source_name": PL25, "source_url": U[PL25]},
        ]},
        vp("아스널, 올라간 풀백의 뒤로",
           "프리미어리그 공식 홈페이지가 설명한 2021-22 시즌 아스널 홈 경기, 애스턴 빌라전(아스널 3-1 승)의 스미스 로우 골. 공이 넘어온 뒤 빌라의 오른쪽 풀백 캐시(회색, 왼쪽 아래)가 높이 올라와 아스널 왼쪽 풀백 타바레스(흰색)와 맞섰다가, 오바메양(파란색)에게 들어간 공에 지나쳐졌다. 같은 순간 스미스 로우(금색)가 뒤에서 안쪽에서 바깥쪽으로 달려 캐시가 비운 곳으로 들어가, 오바메양이 한 번에 내준 패스를 받았다. 아래가 아스널 골문 쪽이다. 위치는 기사 설명을 보고 쉽게 그린 그림이다",
           players=GK + [opp(40, 10), pl(36, 16, "", n="타바레스"), pl(58, 22, "", "sub", n="오바메양"), pl(80, 10, "", "hot", n="스미스 로우", fx=50, fy=30, step=1),
                         opp(84, 26), opp(84, 40), opp(60, 34)],
           arrows=[(36, 16, 58, 22, "hot", 0), (50, 30, 80, 10, "hot", 1, False), (58, 22, 80, 10, "hot", 1)], span=12),
    ], teaser="공식 기관이 든 본보기"))

    # ---------- 7면 2026 전북 ----------
    PG.append(page("2026 전북의 역습", [
        art([
            f"2026 시즌 리그 38경기에서 전북이 상대에게서 공을 되찾은 '전환'은 {JB['n']:,}번이다. 자기 진영 3분의 1에서 {z0:,}번, 가운데 3분의 1에서 {z1:,}번, 상대 진영 3분의 1에서 {z2}번이었다. 상대 팀은 같은 38경기에서 {OP['n']:,}번으로 비슷했다.",
            f"그 뒤 15초 안에, 상대가 공을 다시 다루기 전에 슈팅으로 이어진 패스가 나오거나 골이 들어간 '역습 장면'은 {JB['s']}번이다. 상대 팀은 {OP['s']}번이었다.",
            f"차이는 상대 진영 3분의 1에서 났다. 전북은 그곳에서 되찾은 {z2}번 가운데 {s2}번, 100번당 {f1(r2)}번이 역습 장면이 됐다. 상대 팀은 {o2}번 가운데 {os2}번, 100번당 {f1(q2)}번이다. 자기 진영 3분의 1(전북 {f1(r0)}번, 상대 {f1(q0)}번)과 가운데 3분의 1(전북 {f1(r1)}번, 상대 {f1(q1)}번)에서는 거의 같았다.",
            f"전북 안에서 보면 상대 진영 3분의 1에서 되찾은 전환은 자기 진영 3분의 1에서 되찾은 전환보다 {int(r2 / r0)}배 넘게 자주 역습 장면이 됐다. FIFA 트레이닝 센터가 되도록 높은 곳에서 되찾으라고 한 것과 같은 방향이다.",
            f"골로 보면 리그 득점 {GF}골 가운데 {JB['g']}골이 역습 장면에서 나왔다. 상대 진영 3분의 1에서 시작한 골이 {g2}골, 가운데 3분의 1에서 {g1}골, 자기 진영 3분의 1에서 {g0}골이다. 되찾고 골이 들어가기까지 걸린 시간은 가운데 값이 {f1(SEC_MED)}초였고, 그사이 성공한 패스는 많아야 {max(NPASS)}번이었다.",
            f"반대로 전북이 공을 잃은 뒤 상대가 역습 장면에서 넣은 골은 {OP['g']}골이다. 전북의 리그 실점 {GA}골 가운데 그만큼이다. 그중 {og1}골은 상대가 가운데 3분의 1에서 공을 되찾아 시작했다.",
            f"4편에서는 상대 진영 3분의 1에서 공을 되찾고 15초 안에 넣은 골을 16골로 셌다. 이번에는 상대가 공을 다룬 바로 다음에 되찾은 것만 전환으로 셌고, 그 뒤 상대가 다시 공을 다뤘거나 세트피스 뒤에 흘러나온 공을 다시 잡은 경우를 뺐다. 기준이 달라 숫자가 다르다(이번 기준으로는 {g2}골). 기준은 아래 캡션에 적었다.",
        ], span=6, title=f"상대 진영에서 되찾으면 100번 중 {f1(r2)}번"),
        vp("전북: 되찾은 곳별 전환과 역습 장면",
           f"아래가 전북 골문, 위가 상대 골문이다. 경기장 길이를 셋으로 나눠, 그 구역에서 공을 되찾은 전환 수와 그중 역습 장면이 된 수, 그 장면의 골을 적었다. {NOTE}",
           notes=[(85, 32, f"{z2}번 → {s2}장면", "hot", True), (77, 32, f"골 {g2}", "hot"),
                  (52, 32, f"{z1:,}번 → {s1}장면", "", True), (44, 32, f"골 {g1}", ""),
                  (18, 32, f"{z0:,}번 → {s0}장면", "", True), (10, 32, f"골 {g0}", "")],
           anim=False, span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "되찾은 곳별 전환 100번당 역습 장면", "items": [
            {"label": "전북 · 상대 진영 3분의 1", "value": round(r2, 1), "text": f"{f1(r2)}번", "state": "hot"},
            {"label": "상대 팀 · 상대 진영 3분의 1", "value": round(q2, 1), "text": f"{f1(q2)}번"},
            {"label": "전북 · 가운데 3분의 1", "value": round(r1, 1), "text": f"{f1(r1)}번", "state": "hot"},
            {"label": "상대 팀 · 가운데 3분의 1", "value": round(q1, 1), "text": f"{f1(q1)}번"},
            {"label": "전북 · 자기 진영 3분의 1", "value": round(r0, 1), "text": f"{f1(r0)}번", "state": "hot"},
            {"label": "상대 팀 · 자기 진영 3분의 1", "value": round(q0, 1), "text": f"{f1(q0)}번"},
        ], "caption": f"구역은 공을 되찾은 팀의 공격 방향 기준. 전북 {z2}번 중 {s2}번, {z1:,}번 중 {s1}번, {z0:,}번 중 {s0}번. 상대 팀 {o2}번 중 {os2}번, {o1:,}번 중 {os1}번, {o0:,}번 중 {os0}번. {RULE}. {NOTE}"},
        table("전북과 상대 팀 (편집부 기준)", [
            ("전환(상대에게서 되찾음)", f"전북 {JB['n']:,}번 · 상대 {OP['n']:,}번"),
            ("역습 장면", f"전북 {JB['s']}번 · 상대 {OP['s']}번"),
            ("전환 100번당 역습 장면", f"전북 {f1(JB['all_rate'])}번 · 상대 {f1(OP['all_rate'])}번"),
            ("역습 장면의 골", f"전북 {JB['g']}골 (리그 득점 {GF}골) · 상대 {OP['g']}골 (전북의 리그 실점 {GA}골)"),
            ("자기 진영(하프라인 아래)에서 되찾은 뒤", f"전북 {JB['hn']:,}번 중 {JB['hs']}장면·{JB['hg']}골 · 상대 {OP['hn']:,}번 중 {OP['hs']}장면·{OP['hg']}골"),
        ], span=6, caption=f"상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계. 리그 득점·실점은 경기 결과로 셌다(자책골 포함). 마지막 줄은 옵타의 '빠른 역습'처럼 자기 진영에서 시작한 것만 골랐지만, 옵타의 정의(상대 수비가 정리되지 않았는지 등)와 같은 방법은 아니다. {RULE}. {NOTE}"),
    ], teaser=f"상대 진영에서 되찾으면 100번 중 {f1(r2)}번"))

    # ---------- 8면 선수 ----------
    def chain_fig(x, title, cap):
        ps, ar, step, seen = [], [], 0, {}
        ch = [e for e in x["chain"] if e["kind"] != "SR"]
        passes = [e for e in ch if e["kind"] == "PS" and e["detail"] in ("PSS", "OPCS")]
        g = x["goal"]
        # 패스한 자리에 선수를 세우고, 마지막 선수는 받은 자리에서 슛한 자리로 걸어간다
        for p_ in passes:
            n = p_["name"]
            if n not in seen:
                seen[n] = (round(p_["x"], 1), py(p_["y"]))
        recv = (round(passes[-1]["ex"], 1), py(passes[-1]["ey"]))
        for k, p_ in enumerate(passes):
            ar.append((round(p_["x"], 1), py(p_["y"]), round(p_["ex"], 1), py(p_["ey"]), "hot", k))
        step = len(passes)
        for n, (xx, yy) in seen.items():
            s = "hot" if n == x["r"]["name"] else None
            ps.append(pl(xx, yy, str(E.PLAYERS[n][1]), s, n=n, image=img(n)))
        ps.append(pl(round(g["x"], 1), py(g["y"]), str(E.PLAYERS[g["name"]][1]), "sub", n=g["name"], image=img(g["name"]), fx=recv[0], fy=recv[1], step=step))
        ar.append((round(g["x"], 1), py(g["y"]), 100, py(g["ey"]), "sub", step + 1))
        return vp(title, cap, players=ps, arrows=ar, span=6)

    m1, m2 = SC1["goal"]["match"], SC2["goal"]["match"]
    PG.append(page("전북에서 역습을 가장 많이 시작한 선수", [
        art([
            f"역습 장면을 가장 많이 시작한 전북 선수는 {kj}와 {ksy}이다. 둘 다 {PS_[kj]}번이다. 공을 되찾은 선수를 기준으로 셌다. 둘이 시작한 역습 장면에서 각각 {PG_[kj]}골이 나왔다. 4편에서 {kj}는 공을 잃은 뒤 5초 안에 되찾은 횟수가, {ksy}은 상대 진영 3분의 1에서 되찾은 횟수가 팀에서 가장 많았던 선수다.",
            f"골로 이어진 역습을 가장 많이 시작한 선수는 {lsw}다. 그가 공을 되찾아 시작한 역습 장면 {PS_[lsw]}번 가운데 {PG_[lsw]}번이 골이 됐다. 역습 장면에서 골을 가장 많이 넣은 선수는 티아고({SCORER['티아고']}골)다.",
            f"뛴 시간을 고려하면 {lyj}가 앞선다. 1,000분 넘게 뛴 선수 가운데 90분마다 {P90[lyj]:.2f}번으로 가장 잦다({PS_[lyj]}번, {MIN[lyj]:,}분).",
            f"전환 자체는 수비수가 많이 시작했다. 상대에게서 공을 가장 많이 되찾은 선수는 센터백 김영빈({PT['김영빈']}번)이지만, 그 가운데 역습 장면이 된 것은 {PS_['김영빈']}번이다. 7면에서 본 대로 우리 골문 쪽에서 되찾은 전환은 역습 장면이 되는 비율이 낮다.",
            f"그래서 이 일을 가장 많이 한 선수로 {kj}와 {ksy}을 함께 꼽았다. 기준은 편집부가 센 역습 장면을 시작한 횟수다.",
        ], span=12, title=f"{kj}·{ksy}, 역습 장면 {PS_[kj]}번씩"),
        cut(kj, f"{PS_[kj]}", ["역습 장면 시작 팀 공동 1위", f"그중 골 {PG_[kj]}"], span=4),
        cut(ksy, f"{PS_[ksy]}", ["역습 장면 시작 팀 공동 1위", f"그중 골 {PG_[ksy]}"], span=4),
        cut(lsw, f"{PG_[lsw]}", ["골이 된 역습 시작 팀 1위", f"역습 장면 {PS_[lsw]}번 중"], span=4),
        table("2026 전북 역습 장면을 시작한 횟수 (편집부 기준)", [
            (n, f"{v}번 · 그중 골 {PG_[n]}골 · 자기 진영(하프라인 아래)에서 시작 {PH[n]}번" + (f" · 90분당 {P90[n]:.2f}번" if n in P90 else ""))
            for n, v in TOP
        ], span=12, caption=f"공을 되찾아 전환을 시작한 선수 기준. 90분당은 K리그 데이터포털의 출전 시간으로 나눴고 1,000분 이상 뛴 선수만 적었다. {RULE}. {NOTE}"),
        chain_fig(SC1, f"5월 5일 {opp_name(m1)}전, 끊고 세 번 만에",
                  f"부가기록 좌표 그대로 그렸다. 오베르단(금색)이 자기 진영 3분의 1에서 공을 끊고, 이승우와 이영재를 거쳐 티아고(파란색)가 공을 몰고 들어가 넣었다. 끊고 {SC1['sec']}초 만이다. 화살표는 동료에게 간 패스, 티아고의 점선은 받은 자리에서 찬 자리까지 몰고 간 길이다. 상대 선수 위치는 기록에 없어 그리지 않았다. 편집부 계산"),
        chain_fig(SC2, f"3월 21일 {opp_name(m2)}전, 긴 패스 한 번",
                  f"부가기록 좌표 그대로 그렸다. 김영빈(금색)이 자기 진영 3분의 1에서 공을 되찾자마자 앞으로 길게 찼고, 모따를 거쳐 이동준(파란색)이 몰고 들어가 넣었다. 되찾고 {SC2['sec']}초 만이다. 상대 선수 위치는 기록에 없어 그리지 않았다. 편집부 계산"),
    ], teaser=f"{kj}·{ksy}, 역습 장면 {PS_[kj]}번씩"))

    # ---------- 9면 중계 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "전환과 역습이 들어간 말", [
            it("공격", "\"빠른 역습입니다!\"", "공을 되찾은 팀이 상대가 자리를 잡기 전에 곧바로 앞으로 나간다는 뜻이다(1면)."),
            it("공격", "\"전환이 빨라요\"", "공을 되찾은 순간 공격으로, 잃은 순간 수비로 바꾸는 반응이 빠르다는 말이다(2면)."),
            it("공격", "\"수적 우위입니다, 셋 대 둘!\"", "역습에서 앞으로 뛰는 우리 선수가 뒤로 뛰는 상대 수비보다 많다는 뜻이다(3면)."),
            it("수비", "\"바로 압박해서 역습을 끊었어요\"", "공을 잃자마자 카운터 프레싱으로 다시 빼앗아 상대 역습을 막았다는 뜻이다(4편, 4면)."),
            it("수비", "\"뒤에 남은 숫자가 부족했어요\"", "공격하는 동안 남겨 둔 수비(레스트 디펜스)가 적어서 역습을 막지 못했다는 말이다(4면)."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 역습을 볼 때", [
            "첫째, 공이 바뀌는 순간 공이 아니라 선수들을 본다. 공을 되찾은 팀의 앞쪽 선수들이 곧바로 앞으로 뛰기 시작하는지 본다.",
            "둘째, 첫 패스의 방향을 본다. 되찾은 선수가 곧장 앞으로 차면 역습이고, 옆이나 뒤로 돌리면 팀이 자리를 다시 잡고 공격하겠다는 뜻이다.",
            "셋째, 전북이 코너킥을 찰 때 하프라인 근처를 본다. 뒤에 몇 명이 남아 있는지 세어 보면 팀이 상대 역습을 얼마나 경계하는지 짐작할 수 있다. 3면에서 본 대로 코너킥 직후는 역습을 맞기 쉬운 때다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 역습으로 이름난 선수를 고르려 했다. 그러나 누가 역습을 많이 시작하고 마무리했는지는 시각과 위치가 남은 기록이 있어야 알 수 있고, 편집부가 가진 그런 기록은 2026 시즌뿐이다. 구단·연맹 자료나 기사로 확인한 것도 없었다.",
            "확인되지 않은 것을 적을 수는 없어 이번에는 비워 둔다. 공을 끊자마자 전주성을 가로질러 달리던 전북 선수가 떠오른다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="전환과 역습이 들어간 말"))

    # ---------- 10면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("전환", "공을 얻거나 잃는 순간. 팀이 모양을 바꾸는 중이라 흐트러져 있을 수 있다(슈필페어라거룽)"),
            ("역습", "공을 되찾은 팀이 곧바로 빠르고 강하게 공격하는 것(FIFA)"),
            ("네 단계", "되찾기 · 빠르게 앞으로 · 공 없는 움직임 · 마지막 패스(FIFA)"),
            ("왜 무섭나", "넓게 퍼진 채 공을 잃은 상대는 수비 뒤가 비어 있고, 앞으로 뛰는 쪽이 수적으로 앞선다"),
            ("막는 법", "카운터 프레싱(4편)과 공격하는 동안 남겨 두는 수비(레스트 디펜스)"),
            ("2026 전북", f"전환 {JB['n']:,}번, 역습 장면 {JB['s']}번, 그 골 {JB['g']}골. 상대 진영 3분의 1에서 되찾으면 100번당 {f1(r2)}번(상대 팀 {f1(q2)}번)"),
            ("역습 시작 1위", f"{kj}·{ksy} {PS_[kj]}번 · 골이 된 역습 시작 1위 {lsw} {PG_[lsw]}번"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "역습과 전환 퀴즈", "items": [
            {"title": "FIFA 트레이닝 센터가 나눈 역습의 네 단계는?", "text": "공을 되찾는다 → 빠르게 앞으로 옮긴다 → 공 없는 선수가 움직인다 → 마지막 패스를 정확하게 넣는다"},
            {"title": "공을 잃자마자 다시 빼앗으러 가서 상대의 역습을 막는 것은?", "text": "카운터 프레싱(게겐프레싱). 4편에서 다뤘다"},
            {"title": "에디 하우 감독이 본머스 시절 자기 팀이 가장 약하다고 말한 때는?", "text": "코너킥을 얻은 직후"},
            {"title": "2026 전북에서 역습 장면을 가장 많이 시작한 선수는?", "text": f"{kj}와 {ksy} (각 {PS_[kj]}번, 편집부 기준)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '수비 블록'이다.",
            "4편 '전방 압박', 3편 '빌드업'을 함께 읽으면 이번 편의 전환 이야기가 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 공이 바뀌는 몇 초",
        "summary": "공을 되찾은 순간과 잃은 순간(전환), 그리고 그 순간을 쓰는 역습이 무엇인지, 왜 무섭고 어떻게 막는지 그림으로 풀었다. 2026 전북과 상대 팀이 공을 되찾은 뒤 15초 안에 슈팅까지 간 장면을 직접 셌다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "공을 되찾은 직후, 잃은 직후의 몇 초"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 역습과 전환", "tagline": "TRANSITIONS AND THE COUNTER-ATTACK"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_11"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
