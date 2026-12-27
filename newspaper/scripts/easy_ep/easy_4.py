# [2026-12-27 정확성 검토] 게시본(special/*.json)의 문장·그림 글자를 JSON에서 직접 고쳤다. 이 스크립트의 f-string 문장 일부는 옛 표현 그대로다.
# 다시 빌드하면 고친 내용이 사라지니 다시 빌드하지 말 것. 고친 내용은 git log 와 EASY.md "1~4편 검토에서 나온 것" 참고.
"""칼럼 '알고 보면 쉬운 축구' 4편 '전방 압박'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_4.py special/easy-4.json
    python scripts/bento_tools.py check special/easy-4.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표)으로 센 편집부 계산이다. 기준:
- 좌표는 각 팀의 공격 방향으로 돌렸다(x 0 = 자기 골문, 100 = 상대 골문). 구역은 경기장 길이를 셋으로 나눈다.
- 공을 되찾은 행동: 태클 성공(TKS), 인터셉트(INT), 패스 차단(CUT), 볼 획득(RCV). 골키퍼 행동(TYPE_CD 'GK')은 뺀다.
- 상대 진영에서 되찾음: 위 행동이 상대 진영 3분의 1(x ≥ 66.7)에서 일어난 것.
- PPDA: 상대가 자기 골문 쪽 60%(우리 쪽에서 보면 x > 40)에서 한 경기 중 패스(PSS/PSU, 크로스 OPCS/OPCU, 세트피스 제외)
  ÷ 같은 구역에서 우리 수비 행동(태클 성공·실패, 인터셉트, 패스 차단, 파울). 프리미어리그 공식 홈페이지 설명을 따랐다.
- 공을 잃음: 경기 중 패스·크로스 실패(PSU/OPCU, 세트피스 제외), 드리블 실패(SR DU).
  그 뒤 5초 안에(같은 하프, 기록 시각 기준) 같은 팀이 공을 되찾은 행동을 하면 '5초 안에 되찾음'. 5초는 이 칼럼이 정했다.
- 되찾은 뒤 골: 상대 진영 3분의 1에서 되찾고 15초 안에 같은 팀이 넣은 골. 골 하나는 한 번만 센다.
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

NP = Path(__file__).resolve().parents[2]
PUB = "2026-12-25"
SEQ, LABEL, PART = 4, "4편", "전방 압박"
TITLE = "전방 압박"

E.PLAYERS.update({"이영재": ("20150104", 28), "박지수": ("20130142", 5)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "프리미어리그 공식 홈페이지 (카운터 프레싱)": "https://www.premierleague.com/en/news/4244321",
    "프리미어리그 공식 홈페이지 (PPDA)": "https://www.premierleague.com/en/news/4250153",
    "와이스카우트 용어 사전 (PPDA)": "https://dataglossary.wyscout.com/ppda/",
    "코치스 보이스 (하이 프레스)": "https://learning.coachesvoice.com/cv/in-focus-high-press/",
    "잉글랜드축구협회 부트룸 (압박)": "https://www.thefa.com/bootroom/resources/coaching/spotlight-on-pressing",
    "분데스리가 공식 홈페이지 (클롭의 도르트문트)": "https://bundesliga.com/en/bundesliga/news/jurgen-klopp-liverpool-manager-the-borussia-dortmund-years-3211-2122",
    "스카이스포츠 (2020.04.17)": "https://www.skysports.com/football/news/11669/11729575/why-jurgen-klopps-gegenpressing-with-dortmund-was-revolutionary",
    "IB타임스 (2016.09.27)": "https://www.ibtimes.co.uk/jurgen-klopp-earns-widespread-praise-fascinating-guest-stint-monday-night-football-1583429",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록 좌표로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"
WIN_NOTE = "'공을 되찾은 행동'은 부가기록의 태클 성공, 인터셉트, 패스 차단, 볼 획득을 더한 것(골키퍼 제외)"


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True):
    """세로 경기장 그림. 줄 색칠은 쓰지 않는다."""
    b = {"type": "pitch", "vertical": True, "span": span, "rule_top": rule, "title": title, "caption": caption, "players": list(players)}
    if notes:
        b["notes"] = [dict(zip(("x", "y", "t", "s", "big"), n)) for n in notes]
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


def page(tab, blocks, teaser=""):
    return {"tab": tab, "teaser": teaser, "folio": f"{E.NAME} · {tab}", "blocks": blocks}


def pct(a, b):
    return 100 * a / b if b else 0.0


# ---------------------------------------------------------------- 숫자
T1, T2 = 100 / 3, 200 / 3
WIN = {"TKS", "INT", "CUT", "RCV"}
DA = {"TKS", "TKU", "INT", "CUT", "FOC"}


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


def tsec(e):
    return e["PERIOD_ID"], e["MIN_TIME"] * 60 + e["SEC_TIME"]


def is_win(e):
    return e["detail"] in WIN and e["kind"] != "GK"


def is_loss(e):
    return (e["kind"] == "PS" and e["detail"] in ("PSU", "OPCU") and not e["TYPE_DETAIL_CD2"]) or (e["kind"] == "SR" and e["detail"] == "DU")


def is_open_pass(e):
    return e["kind"] == "PS" and e["detail"] in ("PSS", "PSU", "OPCS", "OPCU") and not e["TYPE_DETAIL_CD2"]


def count():
    EV = list(events())
    games = {e["GAME_ID"] for e in EV}
    assert len(games) == 38, len(games)
    R = {}
    for us in (True, False):
        k = "jb" if us else "op"
        w = [e for e in EV if e["us"] == us and is_win(e)]
        z = Counter(third(e["x"]) for e in w)
        assert sum(z.values()) == len(w)
        # PPDA
        opp_pass = sum(1 for e in EV if e["us"] != us and is_open_pass(e) and e["x"] < 60)
        da = [e for e in EV if e["us"] == us and e["detail"] in DA and e["kind"] != "GK" and e["x"] > 40]
        # 상대가 자기 진영 1/3에서 시작한 경기 중 패스(3편과 같은 기준: PSS/PSU, 세트피스 제외)
        opp_back = sum(1 for e in EV if e["us"] != us and e["kind"] == "PS" and e["detail"] in ("PSS", "PSU") and not e["TYPE_DETAIL_CD2"] and e["x"] < T1)
        R[k] = {"win": len(w), "z": {t: z[t] for t in range(3)}, "zp": {t: pct(z[t], len(w)) for t in range(3)},
                "high": z[2], "high_pm": z[2] / 38, "x": mean(e["x"] for e in w),
                "opp_pass": opp_pass, "da": len(da), "ppda": opp_pass / len(da),
                "opp_back": opp_back, "high_per100": pct(z[2], opp_back),
                "high_by": Counter(e["detail"] for e in w if third(e["x"]) == 2)}
    # 시간순으로 다시 늘어놓고 '5초 안에 되찾음', '되찾고 15초 안에 골'
    byg = defaultdict(list)
    for e in EV:
        byg[e["GAME_ID"]].append(e)
    for k in ("jb", "op"):
        R[k].update(loss=0, re5=0, re5z=Counter(), goals=0, hgoals=set(), hgoal_list=[])
    re5_by = Counter()
    for g, ev in byg.items():
        ev.sort(key=tsec)
        for i, e in enumerate(ev):
            k = "jb" if e["us"] else "op"
            p, s = tsec(e)
            if is_loss(e):
                R[k]["loss"] += 1
                for o in ev[i + 1:]:
                    po, so = tsec(o)
                    if po != p or so - s > 5:
                        break
                    if o["us"] == e["us"] and is_win(o):
                        R[k]["re5"] += 1
                        R[k]["re5z"][third(o["x"])] += 1
                        if e["us"]:
                            re5_by[o["name"]] += 1
                        break
            if is_win(e) and third(e["x"]) == 2:
                for o in ev[i + 1:]:
                    po, so = tsec(o)
                    if po != p or so - s > 15:
                        break
                    if o["us"] == e["us"] and o["kind"] == "ST" and o["detail"] == "GL" and o["OWN_GOAL_CODE"] != "Y":
                        gid = (g, o["PERIOD_ID"], o["MIN_TIME"], o["SEC_TIME"], o["PLAYER_ID"])
                        if gid not in R[k]["hgoals"]:
                            R[k]["hgoals"].add(gid)
                            R[k]["hgoal_list"].append({"date": o["match"]["date"], "scorer": o["name"], "winner": e["name"], "min": o["MIN_TIME"]})
                        break
    # 리그 득점·실점은 경기 결과(스코어)로 센다
    idx = json.loads((NP.parent / "c_report" / "data" / "index.json").read_text(encoding="utf-8"))["matches"]
    assert len(idx) == 38
    for m in idx:
        h, a = map(int, m["score"].split(":"))
        R["jb"]["goals"] += h if m["home"] == "전북" else a
        R["op"]["goals"] += a if m["home"] == "전북" else h
    for k in ("jb", "op"):
        r = R[k]
        r["re5p"] = pct(r["re5"], r["loss"])
        r["hg"] = len(r["hgoals"])
        assert sum(r["re5z"].values()) == r["re5"]
    # 선수별(전북)
    d = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
    c = d["columns"]
    mins = {r[c["name"]]: int(str(r[c["minutes"]]).replace(",", "")) for r in d["rows"] if r[c["team"]] == "전북"}
    st = defaultdict(Counter)
    ys, xs = defaultdict(list), defaultdict(list)
    for e in EV:
        if e["us"] and is_win(e) and third(e["x"]) == 2:
            st[e["name"]]["high"] += 1
            st[e["name"]][e["detail"]] += 1
            ys[e["name"]].append(e["y"])
            xs[e["name"]].append(e["x"])
    assert sum(s["high"] for s in st.values()) == R["jb"]["high"]
    rows = []
    for n, s in st.items():
        m = mins.get(n, 0)
        rows.append({"name": n, **s, "min": m, "p90": s["high"] / m * 90 if m else 0, "re5": re5_by[n], "y": mean(ys[n]), "x": mean(xs[n])})
    rows.sort(key=lambda r: (-r["high"], r["name"]))
    R["players"] = rows
    R["re5_by"] = re5_by
    R["mins"] = mins
    return R


R = count()
JB, OP = R["jb"], R["op"]
P = {r["name"]: r for r in R["players"]}
TOP = R["players"][0]
P90 = sorted([r for r in R["players"] if r["min"] >= 1000], key=lambda r: -r["p90"])
RE5 = R["re5_by"].most_common()

# 본문에 쓰는 핵심 숫자 확인
assert JB["high"] == 764 and OP["high"] == 809
assert round(JB["ppda"], 1) == 9.3 and round(OP["ppda"], 1) == 11.1 and JB["ppda"] < OP["ppda"]
assert JB["high_per100"] > OP["high_per100"] and JB["opp_back"] < OP["opp_back"]
assert TOP["name"] == "강상윤" and TOP["high"] == 77
assert P90[0]["name"] == "이영재" and round(P90[0]["p90"], 1) == 3.0
assert JB["hg"] == 16 and OP["hg"] == 8 and JB["goals"] == 47 and OP["goals"] == 40
assert RE5[0] == ("김진규", 67)
assert all(P[n]["high"] < P["이승우"]["high"] for n in ("티아고", "모따"))
assert [r["name"] for r in R["players"][:4]] == ["강상윤", "김진규", "이동준", "이승우"]
assert JB["x"] < OP["x"]  # 전체 되찾은 위치 평균은 전북이 더 낮다(본문에 그대로 쓴다)


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


# ---------------------------------------------------------------- 지면
SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북 수비·패스 위치 기록, 선수 출전 시간", "K리그 데이터포털"),
    ("카운터 프레싱의 뜻, 장점과 약점, 쓰는 감독들", "프리미어리그 공식 홈페이지 (카운터 프레싱)"),
    ("PPDA 계산법과 2021-22 팀별 숫자", "프리미어리그 공식 홈페이지 (PPDA)"),
    ("PPDA를 처음 내놓은 사람과 해", "와이스카우트 용어 사전 (PPDA)"),
    ("하이 프레스의 뜻, 압박 신호, 약점", "코치스 보이스 (하이 프레스)"),
    ("압박 신호와 '한 명이 가면 모두 간다'", "잉글랜드축구협회 부트룸 (압박)"),
    ("클롭의 도르트문트 시절(2008~2015)과 우승", "분데스리가 공식 홈페이지 (클롭의 도르트문트)"),
    ("도르트문트의 게겐프레싱, 클롭이 본 바르셀로나", "스카이스포츠 (2020.04.17)"),
    ("클롭의 '최고의 플레이메이커' 발언(2016.09.26)", "IB타임스 (2016.09.27)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    kss, lyj = P["강상윤"], P["이영재"]
    re5_top, re5_n = RE5[0]
    r5 = P[re5_top]
    hg_list = JB["hgoal_list"]
    hg_scorers = Counter(g["scorer"] for g in hg_list).most_common()

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:이영재:250702-1",
         "kicker": f"칼럼 {LABEL} · 앞에서부터 하는 수비", "title": TITLE,
         "dek": "공격수가 상대 골키퍼에게 달려든다. 수비는 뒤에서만 하는 것이 아니다",
         "caption": f"2025년 7월 2일 서울 원정 경기의 이영재. 2026 시즌 1,000분 넘게 뛴 전북 선수 가운데 90분마다 상대 진영에서 공을 가장 자주 되찾았다({f1(lyj['p90'])}번, 9면)"},
        art([
            "상대 골킥이다. 상대 골키퍼가 센터백에게 짧게 준다. 그 순간 전북 공격수가 전력으로 달려든다. 미드필더들도 한 칸씩 따라 올라간다. 센터백은 급하게 옆으로 공을 넘긴다. 받은 선수가 공을 놓친다. 전북 선수가 공을 가로챈다. 상대 골문까지 20m다. 해설자가 외친다. \"전방 압박으로 만든 기회입니다!\"",
            "전방 압박은 상대 진영 앞쪽에서부터 공을 빼앗으러 가는 수비다. 우리 골문 앞에서 기다리지 않는다. 공이 상대 골문 근처에 있을 때 먼저 달려든다.",
            "3편에서 본 빌드업의 정반대 편에 서 있는 수비다. 상대가 뒤에서부터 짧게 풀어 나오려 할 때, 그 길을 막고 공을 빼앗는 것이 전방 압박이다.",
            "이 칼럼은 전방 압박이 무슨 뜻인지, 왜 하는지, 어떻게 하는지를 차례로 푼다. 뒤쪽에서는 2026 시즌 전북이 공을 몇 번, 어디서, 누가 되찾았는지 직접 세어 봤다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("전방 압박을 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 회색 상대가 골키퍼부터 공을 풀어 나오려 한다. 금색 전북 공격수 셋이 받을 사람 앞을 막고, 미드필더(파랑)가 한 칸씩 따라 올라간다",
           players=[opp(95, 32), opp(87, 14), opp(87, 50), opp(78, 32), opp(80, 4), opp(80, 60),
                    pl(88, 32, "9", "hot", fx=78, fy=32), pl(84, 22, "11", "hot", fx=74, fy=8), pl(84, 42, "7", "hot", fx=74, fy=56),
                    pl(72, 22, "8", "sub", fx=58, fy=22), pl(72, 42, "10", "sub", fx=58, fy=42), pl(58, 32, "6"),
                    pl(48, 14, "5"), pl(48, 50, "4"), pl(6, 32, "1")],
           arrows=[(80, 32, 87, 32), (76, 10, 84, 20), (76, 54, 84, 44)],
           notes=[(66, 32, "여기서 빼앗는다", "hot")], span=7),
        table("30초 요약", [
            ("뜻", "상대 진영 앞쪽에서부터 공을 빼앗으러 가는 수비"),
            ("게겐프레싱", "공을 잃은 바로 그 순간 다시 빼앗으러 가는 것. 영어로는 카운터 프레싱"),
            ("왜", "상대 골문 가까이서 공을 되찾으면 골까지 한두 번의 패스면 된다"),
            ("약점", "앞으로 몰려간 만큼 뒤가 빈다. 체력도 많이 든다"),
            ("신호", "뒤로 가는 패스, 느린 패스, 흘린 첫 터치, 압박 속에서 공을 받는 골키퍼"),
            ("2026 전북", f"PPDA {f1(JB['ppda'])}로 상대 팀들({f1(OP['ppda'])})보다 더 바짝 압박했다"),
        ], span=5, caption="PPDA는 7면에서 푼다. 낮을수록 압박이 세다"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("전방 압박은 무슨 뜻인가", [
        art([
            "압박(프레싱)은 공을 가진 상대에게 다가가 시간과 공간을 빼앗는 일이다. 잉글랜드축구협회의 지도자 교육 자료는 압박을 '공을 가진 선수나 팀에 압력을 가하는 것'이라고 정의하고, 목적으로 공을 되찾는 것, 경기 흐름을 쥐는 것, 상대를 늦추는 것을 든다.",
            "압박은 어디서 시작하느냐에 따라 이름이 달라진다. 상대 진영, 그것도 상대 골문 가까운 곳에서부터 하는 압박이 전방 압박이다. 영어로는 하이 프레스(high press)라고 한다. 코치스 보이스는 하이 프레스를 상대 진영에서 팀 전체가 함께 거는 수비 압박이라고 설명한다.",
            "게겐프레싱(Gegenpressing)은 조금 다르다. 이 독일어를 영어로 옮긴 말이 카운터 프레싱이다. 프리미어리그 공식 홈페이지는 '공을 잃자마자 상대를 흔들어 놓는 전략'이라고 설명한다. 상대가 공을 잡고 자리를 잡기 전에 바로 다시 빼앗는 것이 목표다.",
            "둘을 가르는 것은 '언제'다. 전방 압박은 상대가 뒤에서부터 공격을 시작할 때 거는 압박이다. 게겐프레싱은 우리가 공을 잃은 바로 그 순간 거는 압박이다. 공을 잃은 곳이 상대 진영이면 게겐프레싱도 상대 진영 앞쪽에서 벌어진다.",
        ], span=7, title="어디서, 언제 빼앗으러 가나"),
        vp("전방 압박과 게겐프레싱",
           "왼쪽 위: 상대 골킥 뒤 빌드업을 막는 전방 압박(금색). 오른쪽 아래: 우리가 공을 잃은 자리(×)에서 바로 둘러싸는 게겐프레싱(파랑). 둘이 같은 경기장에서 따로 일어나는 장면이다",
           players=[opp(93, 18), opp(86, 8), pl(90, 14, "9", "hot", fx=80, fy=18), pl(82, 24, "11", "hot"),
                    opp(56, 46), pl(62, 46, "8", "sub", fx=66, fy=50), pl(54, 54, "7", "sub", fx=60, fy=60), pl(50, 38, "6", "sub", fx=44, fy=36)],
           notes=[(78, 8, "전방 압박", "hot"), (56, 46, "×", "sub", True), (44, 54, "게겐프레싱", "sub")],
           span=5, rule=False),
        {"type": "timeline", "span": 6, "rule_top": True, "kicker": "말의 유래", "title": "압박은 오래됐고, 이름은 독일에서", "items": [
            {"date": "1960년대~", "title": "압박이 눈에 띄기 시작", "text": "프리미어리그 공식 홈페이지는 압박이 1960년대부터 두드러졌다고 쓰고, 마슬로프, 하펠, 미헐스, 로바놉스키, 사키 같은 감독을 든다.", "source_name": "프리미어리그 공식 홈페이지 (카운터 프레싱)", "source_url": U["프리미어리그 공식 홈페이지 (카운터 프레싱)"]},
            {"date": "2008~2015", "title": "클롭의 도르트문트", "text": "위르겐 클롭이 도르트문트를 이끈 기간이다. 분데스리가 공식 홈페이지는 이 팀의 축구를 '게겐프레싱 중심의 헤비메탈 축구'라고 불렀다. 2011년 우승, 2011-12 시즌 리그·컵 2관왕을 했다.", "source_name": "분데스리가 공식 홈페이지 (클롭의 도르트문트)", "source_url": U["분데스리가 공식 홈페이지 (클롭의 도르트문트)"]},
            {"date": "2014", "title": "압박을 숫자로", "text": "압박의 세기를 재는 PPDA를 콜린 트레이너가 내놓았다고 와이스카우트 용어 사전은 적었다(7면).", "source_name": "와이스카우트 용어 사전 (PPDA)", "source_url": U["와이스카우트 용어 사전 (PPDA)"]},
            {"date": "2016.09.26", "title": "\"어떤 플레이메이커도…\"", "text": "리버풀 감독이던 클롭이 영국 스카이스포츠의 '먼데이 나이트 풋볼'에 나와 \"세상 어떤 플레이메이커도 좋은 카운터 프레싱 상황만큼 좋을 수는 없다\"고 말했다.", "source_name": "IB타임스 (2016.09.27)", "source_url": U["IB타임스 (2016.09.27)"]},
        ]},
        box("헷갈리는 말", "전방 압박, 게겐프레싱, 지연 수비", [
            "전방 압박(하이 프레스)은 압박을 시작하는 '높이' 이야기다. 상대 진영 앞쪽에서부터 빼앗으러 간다.",
            "게겐프레싱(카운터 프레싱)은 압박을 시작하는 '때' 이야기다. 공을 잃은 직후에 빼앗으러 간다.",
            "지연 수비는 반대 방향이다. 프리미어리그 공식 홈페이지는 공을 꼭 빼앗으려 하기보다 상대를 늦추고 앞으로 가는 패스를 막은 뒤, 물러나 수비 대형을 갖추는 방법으로 설명한다.",
        ], span=6),
    ], teaser="어디서, 언제 빼앗으러 가나"))

    # ---------- 3면 왜 ----------
    PG.append(page("왜 앞에서 빼앗나", [
        art([
            "답은 거리에 있다. 우리 골문 앞에서 공을 빼앗으면 상대 골문까지 100m 가까이 가야 한다. 상대 골문 앞에서 빼앗으면 20~30m면 된다. 클롭은 2016년 9월 26일 영국 방송에서 \"높은 곳에서 공을 되찾으면 골문과 가까워서, 대부분 정말 좋은 기회까지 패스 한 번만 남는다\"고 설명했다. 그는 이어서, 그래서 세상 어떤 플레이메이커도 좋은 카운터 프레싱 상황만큼 좋을 수는 없다고 말한 것이라고 덧붙였다.",
            "때도 중요하다. 프리미어리그 공식 홈페이지는 공을 막 빼앗은 팀이 공격할 때의 대형으로 바꾸기 시작했을 수 있어서 대형에 틈이 생길 수 있다고 설명한다. 수비하려고 좁혀 섰던 선수들이 공격하려고 벌어지는 순간이다. 그때 다시 빼앗으면 상대는 수비할 준비가 안 된 상태다.",
            "빼앗지 못해도 얻는 것이 있다. 같은 글은 압박이 상대 역습을 늦추고, 공을 뒤로 돌리게 하거나 밖으로 차내게 만든다고 쓴다.",
        ], span=12, title="골문까지 가까운 곳에서"),
        vp("우리 골문 앞에서 빼앗으면", "공을 되찾아도 상대 골문까지 멀다. 그사이 상대는 수비 대형을 다시 갖춘다",
           players=[pl(14, 30, "4", "hot"), opp(20, 34), opp(66, 20), opp(66, 44), opp(80, 32), pl(40, 30, "9")],
           arrows=[(16, 30, 38, 30)], notes=[(52, 50, "골문까지 멀다", "")], span=4),
        vp("상대 진영에서 빼앗으면", "되찾은 자리에서 상대 골문까지 몇 걸음이다. 패스 한 번이면 슈팅이다",
           players=[pl(80, 40, "8", "hot"), opp(82, 34), opp(90, 20), pl(88, 28, "9", "sub"), opp(97, 32)],
           arrows=[(80, 40, 87, 30)], notes=[(70, 52, "골문까지 가깝다", "hot")], span=4),
        vp("빼앗지 못해도", "몰린 상대가 공을 터치라인 밖으로 차낸다. 공은 다시 우리 것이 된다",
           players=[opp(84, 54), pl(86, 44, "7", "hot", fx=82, fy=36), pl(76, 50, "8", "hot", fx=70, fy=44), opp(94, 32)],
           arrows=[(84, 54, 82, 64, "mv")], notes=[(70, 60, "밖으로", "hot")], span=4),
    ], teaser="골문까지 가까운 곳에서"))

    # ---------- 4면 약점 ----------
    PG.append(page("대신 치르는 값", [
        art([
            "전방 압박에도 값이 있다. 코치스 보이스는 높은 곳에서 압박할 때 가장 큰 위험으로 수비 줄 뒤에 생기는 공간을 꼽는다. 모두 앞으로 올라갔는데 상대가 압박을 한 번에 벗겨 내면, 우리 골문까지 빈 땅이 펼쳐진다.",
            "한 명이 늦어도 무너진다. 프리미어리그 공식 홈페이지는 압박이 조직에 크게 기대는 수비라서 한 선수가 자기 몫을 못 하면 전체가 깨질 수 있다고 쓴다. 공격수 셋이 앞을 막아도 미드필더 한 명이 따라오지 않으면 그 자리로 패스가 나간다.",
            "체력도 문제다. 코치스 보이스는 온 힘을 다하는 전방 압박을 90분 내내 유지하기는 거의 불가능하다고 쓴다. 그래서 같은 글은 경기 중 정해 둔 순간에만 반응해 압박하는 방법을 소개한다. 그 순간이 다음 면의 '신호'다.",
        ], span=7, title="벗겨지면 뒤가 빈다"),
        box("한 걸음 더", "압박을 피하는 쪽의 답", [
            "3편의 빌드업이 바로 압박을 피하는 쪽의 이야기다. 골키퍼까지 끼워 한 명을 더 만들고, 상대가 몰려나오면 그 뒤 공간으로 길게 찬다.",
            "압박하는 팀은 그 한 명을 지우려고 골키퍼에게 가는 길까지 막으러 간다. 코치스 보이스도 '압박 속에서 공을 받는 골키퍼'를 신호로 꼽는다(5면).",
        ], span=5, rule=False),
        vp("한 번에 벗겨지면", "금색 압박조가 모두 앞으로 나갔다. 상대가 그 사이로 패스 한 번을 넣자 우리 수비 앞이 텅 비었다",
           players=[pl(86, 20, "9", "hot"), pl(84, 40, "11", "hot"), pl(76, 30, "8", "hot"), opp(90, 30), opp(62, 30),
                    pl(40, 18, "5"), pl(40, 46, "4"), pl(6, 32, "1")],
           arrows=[(88, 30, 64, 30, "mv"), (62, 30, 44, 32, "mv")], notes=[(54, 52, "빈 땅", "")], span=6),
        vp("한 명이 늦으면", "공격수 셋은 올라갔는데 파란 8번이 따라오지 못했다. 그 자리의 상대가 공을 받아 돌아선다",
           players=[pl(88, 22, "9", "hot"), pl(86, 42, "11", "hot"), pl(80, 32, "7", "hot"), pl(58, 24, "8", "sub", fx=56, fy=24), opp(92, 32), opp(70, 26)],
           arrows=[(92, 32, 72, 27, "mv")], notes=[(68, 40, "빈자리", "")], span=6),
    ], teaser="벗겨지면 뒤가 빈다"))

    # ---------- 5면 어떻게 ----------
    PG.append(page("언제, 어떻게 달려드나", [
        art([
            "전방 압박은 아무 때나 달려드는 것이 아니다. 신호가 왔을 때 모두 함께 간다. 이 신호를 영어로 트리거(trigger)라고 한다. 총의 방아쇠라는 뜻이다.",
            "코치스 보이스가 꼽는 신호는 이렇다. 뒤로 가는 패스, 느리거나 부정확한 패스, 압박 속에서 공을 받는 골키퍼, 수비 줄을 가로지르는 긴 가로 패스다. 잉글랜드축구협회 자료는 엉성한 첫 터치와 패스를 든다. 모두 '지금 빼앗을 수 있다'는 뜻이다.",
            "신호가 오면 한 사람만 가서는 안 된다. 잉글랜드축구협회 자료는 동료가 같은 신호를 읽고 하나처럼 움직일 때 압박이 훨씬 잘 통한다며 '한 명이 가면 모두 간다(one in, all in)'를 강조한다. 가장 가까운 선수가 공을 가진 상대에게 달려들고, 나머지는 받을 사람과 패스 길을 막는다.",
            "터치라인도 수비수 한 명 몫을 한다. 스카이스포츠에 실린 마이클 콕스의 글은 클롭의 도르트문트가 양쪽 미드필더를 안으로 좁혀 공간을 줄이고, 상대를 터치라인 쪽으로 몰아 공을 빼앗곤 했다고 쓴다. 터치라인에 몰린 선수는 갈 곳이 반으로 줄어든다(2편).",
        ], span=12, title="신호가 오면 다 함께"),
        vp("신호 ① 뒤로 가는 패스", "상대가 자기 골문 쪽으로 공을 돌린다. 공이 뒤로 가는 동안 우리는 그만큼 앞으로 올라설 수 있다. 이때 달려든다",
           players=[opp(78, 40), opp(88, 26), pl(80, 30, "9", "hot", fx=72, fy=32), pl(70, 46, "8", "sub", fx=62, fy=48), opp(96, 32)],
           arrows=[(78, 40, 87, 28, "mv"), (74, 31, 85, 27)], span=4),
        vp("신호 ② 흘린 첫 터치", "받은 공이 발에서 멀어졌다. 공을 다시 잡기 전에 가장 가까운 선수가 붙는다",
           players=[opp(74, 32), pl(66, 30, "8", "hot", fx=60, fy=28), pl(72, 44, "10", "sub", fx=66, fy=48), pl(80, 22, "9", "sub", fx=84, fy=20)],
           notes=[(78, 36, "●", "hot")], arrows=[(66, 30, 76, 35)], span=4),
        vp("신호 ③ 터치라인 쪽 패스", "공이 터치라인 쪽 풀백에게 간다. 안쪽 길을 막고 바깥으로 몬다. 터치라인이 수비 한 명 몫이다",
           players=[opp(80, 58), opp(90, 40), pl(84, 48, "7", "hot", fx=80, fy=42), pl(72, 52, "8", "sub", fx=64, fy=46), pl(88, 32, "9", "sub", fx=84, fy=30)],
           arrows=[(90, 40, 81, 56, "mv")], span=4),
    ], teaser="신호가 오면 다 함께"))

    # ---------- 6면 세계의 대표 ----------
    PG.append(page("전방 압박의 얼굴들", [
        art([
            "전방 압박을 상징하는 이름은 선수보다 감독과 팀이다. 압박은 한 사람이 아니라 열한 명이 함께 하는 수비이기 때문이다.",
            "가장 먼저 떠오르는 이름은 위르겐 클롭이다. 분데스리가 공식 홈페이지는 2008년부터 2015년까지 그가 이끈 도르트문트의 축구를 '게겐프레싱 중심의 헤비메탈 축구'라고 불렀다. 프리미어리그 공식 홈페이지는 그 뒤 리버풀이 경기장 모든 곳에서 숨 막히는 카운터 프레싱으로 알려졌다고 쓴다.",
            "클롭이 본보기로 삼은 팀도 있다. 마이클 콕스의 글은 클롭이 과르디올라의 바르셀로나에서 감탄한 것은 공 돌리기가 아니라 공을 잃자마자 압박하는 모습이었다고 쓴다. 다만 같은 글은 두 팀이 달랐다고 본다. 바르셀로나에게 압박은 먼저 나서서 하는 수비 방법이었고, 도르트문트에게는 값진 공격 방법이었다는 것이다.",
            "숫자로 압박의 세기를 재면 다른 이름도 나온다. 프리미어리그 공식 홈페이지가 와이스카우트 자료로 정리한 2021-22 시즌 유럽 5대 리그에서 PPDA가 가장 낮은 팀, 곧 가장 바짝 압박한 팀은 바르셀로나(7.26)였다. 프리미어리그에서는 리버풀(8.62)이 가장 낮았다.",
        ], span=6, title="선수보다 팀의 이름"),
        vp("도르트문트가 공을 빼앗던 모양",
           "마이클 콕스의 설명을 그림으로 옮겼다. 양쪽 미드필더(금색)가 안으로 좁혀 가운데 길을 막고, 상대를 터치라인 쪽으로 몬다. 선수 배치는 보기 위한 그림이다",
           players=[opp(80, 56), opp(92, 40), opp(92, 22), pl(86, 32, "9", "sub"), pl(76, 20, "11", "hot", fx=76, fy=8), pl(78, 48, "7", "hot", fx=74, fy=58),
                    pl(66, 26, "8", "sub"), pl(66, 40, "10", "sub")],
           arrows=[(92, 40, 82, 55, "mv"), (78, 48, 80, 54)], notes=[(56, 56, "터치라인 쪽으로", "hot")], span=6, rule=False),
        lst("세계의 대표", "전방 압박으로 이름난 팀", [
            it("독일 · 2008~2015", "클롭의 도르트문트", "'헤비메탈 축구'. 이 압박으로 2011년과 2012년 분데스리가 우승을 했다.", "분데스리가 공식 홈페이지 (클롭의 도르트문트)"),
            it("잉글랜드", "클롭의 리버풀", "경기장 모든 곳에서 숨 막히는 카운터 프레싱으로 알려졌다. 2021-22 프리미어리그에서 PPDA가 가장 낮았다(8.62).", "프리미어리그 공식 홈페이지 (카운터 프레싱)"),
            it("스페인", "과르디올라의 바르셀로나", "공을 잃자마자 압박했다. 클롭이 감탄한 장면이다.", "스카이스포츠 (2020.04.17)"),
        ], span=12, caption="대표는 편집부가 골랐다. 요즘 유명한 팀보다 이 말을 상징하는 팀을 골랐다. 리버풀의 PPDA는 프리미어리그 공식 홈페이지(PPDA) 기사의 숫자. 감독 사진은 자유 라이선스 사진을 따로 확인하지 못해 넣지 않았다"),
    ], teaser="선수보다 팀의 이름"))

    # ---------- 7면 2026 전북 ① PPDA ----------
    PG.append(page("2026 전북은 얼마나 압박했나", [
        art([
            "압박의 세기는 어떻게 잴까. 많이 쓰는 숫자가 PPDA다. '수비 행동 한 번에 상대가 한 패스 수(Passes Per Defensive Action)'라는 뜻이다.",
            "프리미어리그 공식 홈페이지의 설명을 따르면 이렇게 센다. 경기장을 상대 골문 쪽에서 60%만 본다. 그 안에서 상대가 한 패스 수를, 같은 구역에서 우리가 한 수비 행동(태클, 인터셉트, 실패한 태클 시도, 파울) 수로 나눈다. 숫자가 낮을수록 상대가 패스 몇 번 하기도 전에 우리가 달려들었다는 뜻, 곧 압박이 세다는 뜻이다.",
            f"2026 시즌 전북 38경기를 이 방법에 가깝게 셌다. K리그 부가기록의 태클 성공과 실패, 인터셉트, 패스 차단, 파울을 수비 행동으로 봤다. 패스 차단은 원래 정의에 없는 항목이어서 원래 PPDA와 똑같은 숫자는 아니다. 그 구역에서 상대 팀들은 패스 {f0(JB['opp_pass'])}개를 했고 전북은 수비 행동 {f0(JB['da'])}번을 했다. 전북의 PPDA는 {f1(JB['ppda'])}다. 같은 경기에서 상대 팀들의 PPDA는 {f1(OP['ppda'])}였다. 전북이 상대보다 더 앞에서, 더 자주 달려들었다.",
            "다만 같은 글은 상대 진영을 크게 차지하는 팀은 그것만으로 PPDA가 낮게 나올 수 있다고 경고한다. 파리 생제르맹을 예로 든다. 3편에서 본 것처럼 전북은 뒤에서 공을 많이 돌린 팀이다. 이 숫자 하나로 전북을 '압박 팀'이라고 못 박을 수는 없다.",
            "유럽 팀 숫자와 바로 견줄 수도 없다. 자료 회사마다 수비 행동을 세는 기준이 조금씩 다르기 때문이다. 이 칼럼은 전북과 상대를 같은 기록, 같은 기준으로 셌다.",
        ], span=6, title="PPDA, 낮을수록 세다"),
        vp("PPDA를 세는 구역",
           "금색 글자 위쪽이 상대 골문 쪽 60%다. 이 안에서 상대가 한 패스를 우리 수비 행동 수로 나눈다. 회색이 상대, 금색이 압박하는 전북",
           players=[opp(94, 32), opp(84, 14), opp(84, 50), opp(70, 32), pl(83, 32, "9", "hot", n="티아고", image=img("티아고")),
                    pl(74, 18, "13", "hot", n="강상윤", image=img("강상윤")), pl(56, 46, "28", "hot", n="이영재", image=img("이영재"))],
           notes=[(40, 32, "— 여기부터 60% —", "hot"), (20, 32, "세지 않는 40%", "")],
           span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "PPDA (낮을수록 압박이 세다)", "items": [
            {"label": "전북", "value": round(JB["ppda"], 2), "text": f1(JB["ppda"]), "state": "hot"},
            {"label": "상대 팀", "value": round(OP["ppda"], 2), "text": f1(OP["ppda"])},
        ], "caption": "상대 골문 쪽 60%에서 상대가 한 경기 중 패스(크로스 포함, 세트피스 제외) ÷ 같은 구역에서 한 태클(성공·실패), 인터셉트, 패스 차단, 파울. " + NOTE},
        table("전북과 상대 팀 견주기", [
            ("상대 골문 쪽 60%에서 상대가 한 패스", f"전북이 막을 때 {f0(JB['opp_pass'])}개 · 상대가 막을 때 {f0(OP['opp_pass'])}개"),
            ("같은 구역의 수비 행동", f"전북 {f0(JB['da'])}번 · 상대 {f0(OP['da'])}번"),
            ("PPDA", f"전북 {f1(JB['ppda'])} · 상대 {f1(OP['ppda'])}"),
            ("참고: 2021-22 리버풀", "8.62 (와이스카우트 자료, 기준이 달라 바로 견줄 수 없다)"),
        ], span=6, caption="상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계다. 편집부 계산"),
    ], teaser="PPDA, 낮을수록 세다"))

    # ---------- 8면 2026 전북 ② 어디서 되찾았나 ----------
    jz, oz = JB["zp"], OP["zp"]
    PG.append(page("상대 진영에서 되찾은 공", [
        art([
            f"이번에는 공을 되찾은 자리를 셌다. 태클 성공, 인터셉트, 패스 차단, 볼 획득을 모두 '공을 되찾은 행동'으로 보고 38경기를 셌다. 전북은 {f0(JB['win'])}번, 상대 팀들은 {f0(OP['win'])}번이다.",
            f"그 가운데 상대 진영 3분의 1에서 되찾은 것은 전북 {JB['high']}번(경기당 {f1(JB['high_pm'])}번), 상대 팀 {OP['high']}번(경기당 {f1(OP['high_pm'])}번)이다. 횟수만 보면 전북이 조금 적다.",
            f"그런데 상대 팀들은 전북을 만나 자기 진영 3분의 1에서 패스를 {f0(JB['opp_back'])}개밖에 하지 않았다. 전북이 상대를 만나 그 구역에서 한 패스({f0(OP['opp_back'])}개)보다 적다. 빼앗을 기회 자체가 적었던 셈이다. 상대가 그 구역에서 패스 100개를 할 때 전북이 그 구역에서 공을 되찾은 횟수로 바꿔 보면 전북 {f1(JB['high_per100'])}번, 상대 팀 {f1(OP['high_per100'])}번이다. 상대가 뒤에서 공을 잡았을 때는 전북이 더 자주 되찾았다. 여기서 되찾았다는 것은 태클, 인터셉트, 패스 차단뿐 아니라 흘러나온 공을 잡은 것(볼 획득)까지 더한 숫자다.",
            f"게겐프레싱도 세어 봤다. 공을 잃은 뒤(패스·크로스 실패, 드리블 실패) 5초 안에 다시 공을 되찾은 비율이다. 전북은 {f0(JB['loss'])}번 잃고 {JB['re5']}번({f1(JB['re5p'])}%) 5초 안에 되찾았다. 상대 팀은 {f1(OP['re5p'])}%로 거의 같다. 그 가운데 상대 진영 3분의 1에서 되찾은 것이 전북 {JB['re5z'][2]}번, 상대 {OP['re5z'][2]}번이다.",
            f"되찾은 공이 골이 됐을까. 상대 진영 3분의 1에서 공을 되찾고 15초 안에 넣은 골이 전북 {JB['hg']}골, 상대 팀 {OP['hg']}골이었다. 전북의 리그 득점 {JB['goals']}골 가운데 {f0(pct(JB['hg'], JB['goals']))}%다(자책골 제외). 5초, 15초라는 기준은 이 칼럼이 정했다.",
        ], span=6, title="횟수는 비슷, 비율은 전북"),
        vp("전북이 공을 되찾은 자리",
           f"2026 전북이 공을 되찾은 {f0(JB['win'])}번이 일어난 구역의 비율. {WIN_NOTE}. 편집부 계산",
           players=[pl(84, 32, "13", "hot", n="강상윤", image=img("강상윤")), pl(50, 32, "8", n="오베르단", image=img("오베르단"))],
           notes=[(18, 32, f"{f0(jz[0])}%", "", True), (50, 50, f"{f0(jz[1])}%", "", True), (84, 50, f"{f0(jz[2])}%", "hot", True),
                  (92, 12, "상대 진영", "hot"), (58, 12, "가운데", ""), (26, 12, "우리 진영", "")],
           span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "상대 뒤 패스 100개당 상대 진영 3분의 1에서 되찾은 횟수", "items": [
            {"label": "전북", "value": round(JB["high_per100"], 1), "text": f"{f1(JB['high_per100'])}번", "state": "hot"},
            {"label": "상대 팀", "value": round(OP["high_per100"], 1), "text": f"{f1(OP['high_per100'])}번"},
        ], "caption": f"상대 진영 3분의 1에서 되찾은 횟수 ÷ 상대가 자기 진영 3분의 1에서 시작한 경기 중 패스(전북이 막을 때 {f0(JB['opp_back'])}개, 상대가 막을 때 {f0(OP['opp_back'])}개, 3편과 같은 기준) × 100"},
        table("전북과 상대 팀 견주기", [
            ("공을 되찾은 행동", f"전북 {f0(JB['win'])}번 · 상대 {f0(OP['win'])}번"),
            ("상대 진영 1/3에서", f"전북 {JB['high']}번({f1(jz[2])}%) · 상대 {OP['high']}번({f1(oz[2])}%)"),
            ("경기당", f"전북 {f1(JB['high_pm'])}번 · 상대 {f1(OP['high_pm'])}번"),
            ("잃은 뒤 5초 안에 되찾음", f"전북 {f1(JB['re5p'])}% · 상대 {f1(OP['re5p'])}%"),
            ("되찾고 15초 안에 골", f"전북 {JB['hg']}골 · 상대 {OP['hg']}골"),
        ], span=6, caption=f"{WIN_NOTE}. 시간은 부가기록의 초 단위 기록으로 쟀다. " + NOTE),
    ], teaser="횟수는 비슷, 비율은 전북"))

    # ---------- 9면 선수 ----------
    top = R["players"][:7]
    PG.append(page("전북에서 가장 앞에서 빼앗은 선수", [
        art([
            "그러면 전북에서 상대 진영 3분의 1에서 공을 가장 많이 되찾은 선수는 누구일까. 선수별로 세고, 뛴 시간으로도 나눠 봤다.",
            f"횟수 1위는 강상윤이다. {kss['high']}번이다. 2편에서 상대 진영 하프 스페이스의 패스가 가장 많았던 선수로 만났다. 공을 가질 때도 되찾을 때도 상대 진영 앞쪽에서 자주 이름이 나온다.",
            f"뛴 시간을 고려하면 이영재가 1위다. 1,000분 넘게 뛴 선수 가운데 90분마다 {f1(lyj['p90'])}번꼴로 상대 진영에서 공을 되찾았다. {f0(lyj['min'])}분을 뛰었다.",
            f"공을 잃은 뒤 5초 안에 되찾은 횟수는 {re5_top}가 {re5_n}번으로 가장 많다. 잃은 공을 가장 자주 곧바로 되찾아 온 선수다.",
            f"상위 이름을 보면 미드필더와 윙어가 많다. 김진규({P['김진규']['high']}번), 이동준({P['이동준']['high']}번), 이승우({P['이승우']['high']}번)가 뒤를 잇는다. 최전방 공격수보다 그 뒤 2선의 선수들이 공을 더 많이 되찾았다.",
        ], span=12, title="앞에서 빼앗은 2선"),
        cut("강상윤", str(kss["high"]), ["상대 진영 3분의 1에서 되찾은 공 팀 1위", f"90분당 {f1(kss['p90'])}번"], span=4),
        cut("이영재", f1(lyj["p90"]), ["90분당 상대 진영 되찾기 1위", f"{lyj['high']}번 · {f0(lyj['min'])}분"], span=4),
        cut(re5_top, str(re5_n), ["잃은 뒤 5초 안에 되찾기 팀 1위", f"상대 진영 되찾기 {r5['high']}번"], span=4),
        table("상대 진영 1/3에서 공을 되찾은 횟수", [
            (r["name"], f"{r['high']}번 · 90분당 {f1(r['p90'])}번 · 잃은 뒤 5초 안에 되찾음 {r['re5']}번")
            for r in top
        ], span=7, caption=f"{WIN_NOTE}. 90분당 숫자는 K리그 데이터포털의 출전 시간으로 나눴다. " + NOTE),
        vp("전북의 압박 일꾼들",
           "상대 진영 1/3에서 공을 많이 되찾은 다섯 명. 숫자는 되찾은 횟수다. 많이 되찾은 선수일수록 위에 세웠고, 좌우 자리는 보기 좋게 정했다. 실제 경기 대형은 아니다",
           players=[pl(88, 32, "13", "hot", n=f"강상윤 {kss['high']}번", image=img("강상윤")),
                    pl(70, 16, "97", "hot", n=f"김진규 {P['김진규']['high']}번", image=img("김진규")),
                    pl(70, 48, "7", n=f"이동준 {P['이동준']['high']}번", image=img("이동준")),
                    pl(52, 16, "10", n=f"이승우 {P['이승우']['high']}번", image=img("이승우")),
                    pl(52, 48, "28", "hot", n=f"이영재 {lyj['high']}번", image=img("이영재"))],
           notes=[(40, 48, "90분당 1위", "hot")],
           span=5),
    ], teaser="앞에서 빼앗은 2선"))

    # ---------- 10면 중계·보는 법·역대 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "압박이 들어간 말", [
            it("수비", "\"전방에서부터 강하게 압박합니다\"", "공격수와 미드필더가 상대 진영 앞쪽까지 올라가 공을 빼앗으러 간다는 뜻이다."),
            it("수비", "\"압박 강도가 떨어졌어요\"", "선수들이 덜 달려든다는 뜻이다. 체력이 떨어지는 경기 막판에 자주 들린다(4면)."),
            it("수비", "\"압박이 벗겨졌습니다\"", "상대가 패스나 드리블로 압박을 빠져나왔다는 뜻이다. 이때 수비 뒤가 가장 위험하다."),
            it("공격", "\"압박으로 만든 골이에요\"", "상대 진영에서 공을 되찾아 바로 넣은 골이다. 2026 전북은 이런 골이 상대보다 많았다(8면)."),
            it("공격", "\"압박을 풀어 나옵니다\"", "압박을 받는 팀이 짧은 패스로 빠져나온다는 뜻이다. 3편 빌드업의 장면이다."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 상대 골킥 때 볼 것", [
            "첫째, 상대 골킥 때 전북 공격수가 몇 명이나 상대 페널티 박스 앞까지 올라가는지 센다. 많이 올라갈수록 앞에서 빼앗겠다는 뜻이다.",
            "둘째, 상대가 뒤로 패스하는 순간을 본다. 그때 전북 선수 여럿이 동시에 달려드는지, 한 명만 가는지 보면 압박이 '약속'인지 알 수 있다(5면).",
            "셋째, 전북이 공을 잃은 직후 5초를 본다. 가까운 두세 명이 바로 둘러싸면 게겐프레싱이다. 모두 뒤로 뛰어 돌아가면 물러서는 수비를 고른 것이다.",
        ], span=5, rule=False),
        box("역대 전북에서는", "고르지 못한 이유", [
            "역대 전북에서 전방 압박을 대표하는 선수를 고르려 했다. 그런데 지난 시즌들의 상대 진영 공 되찾기 기록이나, 한 선수의 압박을 구단·연맹 기록으로 짚은 기사를 이번에 찾지 못했다.",
            "확인되지 않은 이름을 적을 수는 없어 이번에는 비워 둔다. 기억 속 '압박 장인'이 있다면 댓글로 남겨 주기 바란다. 기록이 확인되면 다음에 소개한다.",
        ], span=12),
    ], teaser="압박이 들어간 말"))

    # ---------- 11면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("전방 압박", "상대 진영 앞쪽에서부터 공을 빼앗으러 가는 수비(하이 프레스)"),
            ("게겐프레싱", "공을 잃은 직후 바로 다시 빼앗으러 가는 압박(카운터 프레싱)"),
            ("왜", "상대 골문 가까이서 되찾으면 골까지 짧다. 상대 대형이 흐트러진 순간이다"),
            ("약점", "벗겨지면 뒤가 빈다. 한 명이 늦으면 깨진다. 체력이 많이 든다"),
            ("신호", "뒤로 가는 패스, 느린 패스, 흘린 첫 터치, 압박 속의 골키퍼"),
            ("PPDA", "상대 패스 ÷ 우리 수비 행동. 낮을수록 압박이 세다"),
            ("2026 전북 PPDA", f"{f1(JB['ppda'])} (상대 팀 {f1(OP['ppda'])})"),
            ("상대 진영에서 되찾기", f"{JB['high']}번, 상대 뒤 패스 100개당 {f1(JB['high_per100'])}번(상대 팀 {f1(OP['high_per100'])}번)"),
            ("전북의 압박 일꾼", f"강상윤 {kss['high']}번, 이영재 90분당 {f1(lyj['p90'])}번"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "전방 압박 퀴즈", "items": [
            {"title": "공을 잃은 직후 바로 다시 빼앗으러 가는 압박을 독일어로 무엇이라 하나?", "text": "게겐프레싱 (카운터 프레싱)"},
            {"title": "PPDA는 낮을수록 압박이 셀까, 약할까?", "text": "세다 (상대가 패스 몇 번 하기 전에 수비 행동이 나온다는 뜻)"},
            {"title": "2008~2015년 '헤비메탈 축구'로 불린 클롭의 팀은?", "text": "도르트문트"},
            {"title": "2026 전북에서 상대 진영 1/3에서 공을 가장 많이 되찾은 선수는?", "text": f"강상윤 ({kss['high']}번)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '오프사이드'다.",
            "3편 '빌드업'과 함께 읽으면 이번 편이 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 수비는 상대 골문 앞에서부터",
        "summary": "전방 압박과 게겐프레싱이 무슨 뜻인지, 왜 앞에서 공을 빼앗으려 하는지 그림으로 풀었다. 2026 전북이 상대 진영 3분의 1에서 공을 몇 번, 누가 되찾았는지도 직접 세어 봤다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "공을 잃은 그 자리에서 다시"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 전방 압박", "tagline": "THE HIGH PRESS"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_4"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
