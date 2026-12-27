# [2026-12-27 정확성 검토] 게시본(special/*.json)의 문장·그림 글자를 JSON에서 직접 고쳤다. 이 스크립트의 f-string 문장 일부는 옛 표현 그대로다.
# 다시 빌드하면 고친 내용이 사라지니 다시 빌드하지 말 것. 고친 내용은 git log 와 EASY.md "1~4편 검토에서 나온 것" 참고.
"""칼럼 '알고 보면 쉬운 축구' 3편 '빌드업'을 만든다.

사용법 (newspaper/ 에서):
    python scripts/easy_ep/easy_3.py special/easy-3.json
    python scripts/bento_tools.py check special/easy-3.json

2026 전북 숫자는 K리그 부가기록(리그 38경기 이벤트의 좌표)으로 센 편집부 계산이다. 기준:
- 구역: 경기장 길이를 셋으로 나눈다. 우리 진영 1/3(x < 33.3), 가운데 1/3, 상대 진영 1/3(x ≥ 66.7).
- 후방 패스: 우리 진영 1/3에서 시작한 경기 중 패스(PSS/PSU, 스로인·프리킥·코너킥 제외, 크로스 제외).
  골킥도 기록에서 패스로 한 번 더 적히므로 여기에 들어간다. 끝 좌표가 있는 패스만 센다.
- 길이: 105m × 68m 경기장으로 환산한 시작점~끝점 거리(부가기록 PASS_LENGTH와 같다). 긴 패스 = 30m 이상.
- 골킥: 부가기록에 골킥 표시(TYPE_CD 'GK', 세부 코드 없음)가 남은 경기만 센다. 시즌 앞 18경기다.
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
from easy_tools import events

NP = Path(__file__).resolve().parents[2]
PUB = "2026-12-24"
SEQ, LABEL, PART = 3, "3편", "빌드업"
TITLE = "빌드업"

E.PLAYERS.update({"박지수": ("20130142", 5)})
for _n, (_i, _no) in E.PLAYERS.items():
    E.ASSETS[f"player:{_i}"] = {"src": E.JB.format(_i), "alt": _n, "back_no": _no, "credit": "사진 전북현대 공식 선수 프로필"}
art, box, lst, table, cut, img = E.art, E.box, E.lst, E.table, E.cut, E.img

U = {
    "K리그 데이터포털": "https://data.kleague.com",
    "국제축구평의회 경기 규칙 16조": "https://www.theifab.com/laws/latest/the-goal-kick/",
    "국제축구평의회 경기 규칙 12조": "https://www.theifab.com/laws/latest/fouls-and-misconduct/",
    "국제축구평의회 역사": "https://www.theifab.com/history/",
    "국제축구평의회 (2019 규칙 시행)": "https://www.theifab.com/news/laws-of-the-game-2019-20-coming-into-force-1-june-and-new-mobile-application/",
    "프리미어리그 공식 홈페이지": "https://www.premierleague.com/news/1292424",
    "J리그 공식 홈페이지": "https://www.jleague.jp/a-to-z/buildup/",
    "골닷컴 코리아 (2018.11.30)": "https://www.goal.com/kr/%EB%89%B4%EC%8A%A4/%EC%A0%95%EC%98%81%ED%99%98%EC%9D%98-%ED%92%8B%EB%B3%BC%EC%B1%8C%EB%A6%B0%EC%A7%80-%EC%84%BC%ED%84%B0%EB%B0%B1%EC%9D%98-%EB%B9%8C%EB%93%9C%EC%97%85-%EB%8A%A5%EB%A0%A5-%EC%A4%91%EC%9A%94%EC%84%B1-k%EB%A6%AC%EA%B7%B8%EB%8F%84-%EC%98%88%EC%99%B8-%EC%95%84%EB%8B%88%EB%8B%A4/1x8jcvedflki01d4pg67vlocic",
    "분데스리가 공식 홈페이지 (포지션)": "https://www.bundesliga.com/en/faq/all-you-need-to-know-about-soccer/soccer-positions-explained-names-numbers-and-what-they-do-10569",
    "분데스리가 공식 홈페이지 (후멜스)": "https://www.bundesliga.com/en/bundesliga/news/mats-hummels-soccer-s-best-quarter-back-borussia-dortmund-germany-9565",
    "슈필페어라거룽 (2015.02.19)": "https://spielverlagerung.com/2015/02/19/retro-in-depth-match-analysis-barcelona-80-osasuna/",
    "전북현대 공식 홈페이지": "https://hyundai-motorsfc.com",
}
NOTE = "2026 K리그1 전북 38경기, K리그 부가기록 좌표로 센 편집부 계산이다(9월 9일 강원 원정은 전반 기록만 있다)"


def it(tag, title, text, src=None):
    d = {"tag": tag, "title": title, "text": text}
    if src:
        d["source_name"], d["source_url"] = src, U[src]
    return d


def vp(title, caption, players=(), notes=(), arrows=(), span=6, rule=True):
    """세로 경기장 그림. 줄 색칠은 쓰지 않는다(이번 편은 가로 세 구역 이야기)."""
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


def third(x):
    return 0 if x < T1 else 1 if x < T2 else 2


def length(e):
    return math.hypot((e["ex"] - e["x"]) * 1.05, (e["ey"] - e["y"]) * 0.68)


def count():
    EV = list(events())
    games = {e["match"]["date"] for e in EV}
    assert len(games) == 38, len(games)
    PS = [e for e in EV if e["kind"] == "PS" and e["detail"] in ("PSS", "PSU") and not e["TYPE_DETAIL_CD2"]
          and e["ex"] is not None and e["ey"] is not None]
    for e in PS[:500]:  # 계산한 길이 = 부가기록의 패스 길이
        if e.get("PASS_LENGTH"):
            assert abs(length(e) - float(e["PASS_LENGTH"])) < 1, e
    R = {}
    for us in (True, False):
        k = "jb" if us else "op"
        p = [e for e in PS if e["us"] == us]
        z = {t: [e for e in p if third(e["x"]) == t] for t in range(3)}
        assert sum(len(v) for v in z.values()) == len(p)
        own = z[0]
        end = Counter(third(e["ex"]) for e in own)
        assert sum(end.values()) == len(own)
        short = [e for e in own if length(e) < 30]
        R[k] = {
            "own": len(own), "pm": len(own) / 38,
            "ok": pct(sum(e["detail"] == "PSS" for e in own), len(own)),
            "lost": sum(e["detail"] == "PSU" for e in own),
            "long": pct(sum(length(e) >= 30 for e in own), len(own)),
            "end": {t: pct(end[t], len(own)) for t in range(3)}, "endn": dict(end),
            "short_ok": pct(sum(e["detail"] == "PSS" for e in short), len(short)),
            "long_ok": pct(sum(e["detail"] == "PSS" for e in own if length(e) >= 30), len(own) - len(short)),
            "zone_ok": {t: pct(sum(e["detail"] == "PSS" for e in z[t]), len(z[t])) for t in range(3)},
            "zone_n": {t: len(z[t]) for t in range(3)},
        }
    # 골킥: 표시가 남은 경기만. 같은 장면이 바로 옆에 패스로 한 번 더 적혀 있어 성공·실패는 그 패스로 본다
    GK = []
    for i, e in enumerate(EV):
        if e["kind"] == "GK" and not e["detail"]:
            twin = next(o for o in EV[max(0, i - 3):i + 4] if o is not e and o["kind"] == "PS" and o["GAME_ID"] == e["GAME_ID"]
                        and abs(o["x"] - e["x"]) < 0.01 and abs(o["y"] - e["y"]) < 0.01)
            GK.append({**e, "ok": twin["detail"] == "PSS", "len": length(e)})
    gk_games = sorted({e["match"]["date"] for e in GK})
    for us in (True, False):
        k = "jb" if us else "op"
        g = [e for e in GK if e["us"] == us]
        end = Counter(third(e["ex"]) for e in g)
        lg = [e for e in g if third(e["ex"]) > 0]
        R[k]["gk"] = {"n": len(g), "pm": len(g) / len(gk_games), "len": mean(e["len"] for e in g),
                      "end": {t: pct(end[t], len(g)) for t in range(3)}, "endn": dict(end),
                      "ok": pct(sum(e["ok"] for e in g), len(g)), "long_ok": pct(sum(e["ok"] for e in lg), len(lg)),
                      "short_ok": pct(sum(e["ok"] for e in g if third(e["ex"]) == 0), end[0]), "box": sum(e["ex"] < 16.5 / 1.05 and abs(e["ey"] - 50) < 20.16 / 0.68 for e in g),
                      "by": Counter(e["name"] for e in g)}
        assert sum(end.values()) == len(g)
    R["gk_games"] = gk_games
    # 선수별(전북): 우리 진영 1/3에서 시작한 패스, 그중 가운데 1/3 이상으로 연결한 패스
    d = json.loads((NP / "special" / "data" / "kleague_portal_2026.json").read_text(encoding="utf-8"))
    c = d["columns"]
    mins = {r[c["name"]]: int(str(r[c["minutes"]]).replace(",", "")) for r in d["rows"] if r[c["team"]] == "전북"}
    st = defaultdict(lambda: Counter())
    ys = defaultdict(list)
    for e in PS:
        if e["us"] and third(e["x"]) == 0:
            s = st[e["name"]]
            s["n"] += 1
            s["ok"] += e["detail"] == "PSS"
            s["long"] += length(e) >= 30
            s["adv"] += e["detail"] == "PSS" and e["ex"] >= T1
            ys[e["name"]].append(e["y"])
    assert sum(s["n"] for s in st.values()) == R["jb"]["own"]
    rows = []
    for n, s in st.items():
        m = mins.get(n, 0)
        rows.append({"name": n, **s, "min": m, "okp": pct(s["ok"], s["n"]), "longp": pct(s["long"], s["n"]),
                     "adv90": s["adv"] / m * 90 if m else 0, "y": mean(ys[n])})
    rows.sort(key=lambda r: -r["n"])
    R["players"] = rows
    return R


R = count()
JB, OP = R["jb"], R["op"]
P = {r["name"]: r for r in R["players"]}
TOP = R["players"][0]
FIELD = [r for r in R["players"] if r["name"] not in ("송범근", "이주현")]
ADV90 = sorted([r for r in R["players"] if r["min"] >= 1000], key=lambda r: -r["adv90"])
ADV_FIELD = sorted(FIELD, key=lambda r: -r["adv"])

# 본문에 쓰는 핵심 숫자 확인
assert TOP["name"] == "송범근" and TOP["n"] == 1156
assert FIELD[0]["name"] == "김영빈" and FIELD[0]["n"] == 774 and ADV_FIELD[0]["name"] == "김영빈" and ADV_FIELD[0]["adv"] == 186
assert ADV90[0]["name"] == "박지수" and round(ADV90[0]["adv90"], 1) == 5.4
assert JB["own"] == 4940 and OP["own"] == 3828
assert len(R["gk_games"]) == 18 and JB["gk"]["n"] == 135 and OP["gk"]["n"] == 156
assert round(JB["gk"]["end"][0]) == 67 and round(OP["gk"]["end"][0]) == 44
assert JB["gk"]["short_ok"] == 100 and OP["gk"]["short_ok"] == 100  # "짧게 준 골킥은 모두 닿았다"
assert JB["short_ok"] > JB["zone_ok"][1] > JB["zone_ok"][0] and OP["end"][2] > JB["end"][2] and JB["pm"] > OP["pm"]
assert P["김영빈"]["y"] < 50 < P["조위제"]["y"]  # 김영빈은 왼쪽, 조위제는 오른쪽 센터백


def f0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


def py(n):  # 선수의 평균 좌우 위치(0~100)를 그림 좌표(0~64)로
    return P[n]["y"] * 0.64


# ---------------------------------------------------------------- 지면
SOURCES = [{"title": a, "text": "", "source_name": n, "source_url": U[n]} for a, n in [
    ("2026 전북 패스·골킥 위치 기록, 선수 출전 시간", "K리그 데이터포털"),
    ("골킥 규칙(공이 차여서 움직이면 경기 재개)", "국제축구평의회 경기 규칙 16조"),
    ("골키퍼가 손으로 잡을 수 없는 백패스", "국제축구평의회 경기 규칙 12조"),
    ("1992년 백패스 규칙", "국제축구평의회 역사"),
    ("2019년 6월 1일 새 골킥 규칙 시행", "국제축구평의회 (2019 규칙 시행)"),
    ("짧은 골킥이 가능해진 2019-20 규칙 변화", "프리미어리그 공식 홈페이지"),
    ("빌드업의 뜻, 골키퍼·센터백·풀백의 자리", "J리그 공식 홈페이지"),
    ("2018 김민재·홍정호의 상대 진영 진입 패스", "골닷컴 코리아 (2018.11.30)"),
    ("골키퍼 노이어의 빌드업", "분데스리가 공식 홈페이지 (포지션)"),
    ("후멜스의 '쿼터백' 비유와 롱패스", "분데스리가 공식 홈페이지 (후멜스)"),
    ("바르셀로나에서 센터백 사이로 내려간 부스케츠", "슈필페어라거룽 (2015.02.19)"),
    ("선수 사진과 등번호", "전북현대 공식 홈페이지"),
]]


def build_pages():
    PG = []
    jgk, ogk = JB["gk"], OP["gk"]
    sb, kyb, jwj, pjs = P["송범근"], P["김영빈"], P["조위제"], P["박지수"]
    sb_gk_share = pct(jgk["by"]["송범근"], jgk["n"])

    # ---------- 1면 ----------
    PG.append(page(f"{LABEL} {PART}", [
        {"type": "hero", "span": 12, "rule_top": False, "image": "commons:김영빈:260411",
         "kicker": f"칼럼 {LABEL} · 뒤에서부터 쌓는 공격", "title": TITLE,
         "dek": "골키퍼가 공을 멀리 차지 않고 바로 옆 수비수에게 준다. 왜 굳이 위험한 곳에서 짧게 시작할까",
         "caption": f"2026년 4월 11일 서울 원정 경기의 김영빈. 2026 시즌 전북 필드 플레이어 가운데 우리 진영에서 패스를 가장 많이 시도했다({f0(kyb['n'])}개, 9면)"},
        art([
            "골킥 상황이다. 골키퍼가 공을 내려놓는다. 관중은 멀리 차 주기를 기다린다. 그런데 골키퍼는 옆에 선 센터백에게 툭 밀어 준다. 상대 공격수가 달려든다. 관중석에서 탄식이 나온다. 중계 해설자는 이렇게 말한다. \"전북, 뒤에서부터 빌드업합니다.\"",
            "빌드업은 공격을 쌓아 올리는 일이다. 우리 골문 앞에서 시작해 패스로 한 칸씩 앞으로 나간다. 벽돌을 한 장씩 올리듯 공을 옮긴다고 생각하면 된다.",
            "보는 사람은 조마조마하다. 우리 골문 바로 앞에서 공을 잃으면 곧바로 실점 위기다. 그런데도 요즘 팀들은 이 방법을 고집한다. 이 칼럼은 그 이유를 풀고, 2026 시즌 전북이 골킥과 후방 패스를 어떻게 했는지 직접 세어 봤다.",
            "1편의 자리 번호와 2편의 하프 스페이스를 알면 더 쉽게 읽힌다. 1번 골키퍼, 4·5번 센터백, 6번 미드필더가 이번 편의 주인공이다.",
        ], span=8, variant="lead", byline="조간 편집부"),
        {"type": "index", "span": 4, "rule_top": False},
        vp("빌드업을 한 장으로",
           "아래가 우리 골문, 위가 상대 골문이다. 골키퍼(1)가 센터백(5)에게 짧게 주고, 6번을 거쳐 8번까지 한 칸씩 올라간다. 회색은 상대 공격수다. 경기장 길이를 셋으로 나눈 단계 이름은 이 칼럼이 붙였다",
           players=[pl(5, 32, "1", "hot"), pl(13, 14, "5", "hot"), pl(13, 50, "4"), pl(27, 32, "6", "hot"), pl(36, 5, "3"), pl(36, 59, "2"),
                    pl(50, 20, "8", "hot"), pl(50, 44, "10"), pl(74, 6, "11"), pl(74, 58, "7"), pl(84, 32, "9"),
                    opp(24, 20), opp(24, 44), opp(38, 32)],
           arrows=[(6, 30, 12, 17), (14, 16, 25, 30), (28, 30, 48, 22)],
           notes=[(18, 32, "1단계", "hot"), (58, 32, "2단계", ""), (93, 32, "3단계", "")], span=7),
        table("30초 요약", [
            ("뜻", "골키퍼와 수비수부터 패스로 공격을 쌓아 올리는 일"),
            ("왜", "멀리 차면 누가 공을 가질지 알 수 없다. 짧게 이어 가면 공을 지킨 채 상대를 끌어낸다"),
            ("위험", "우리 골문 앞에서 공을 잃으면 바로 실점 위기다"),
            ("규칙", "2019년부터 골킥을 페널티 박스 안에서 바로 받을 수 있다"),
            ("주인공", "골키퍼, 센터백, 그리고 그 사이로 내려오는 6번"),
            ("2026 전북", f"골킥 {f0(jgk['end'][0])}%를 우리 진영 안에 짧게 떨어뜨렸다. 상대 팀들은 {f0(ogk['end'][0])}%"),
        ], span=5, caption="골킥 숫자는 기록에 골킥 표시가 남은 앞 18경기 기준(7면)"),
    ]))

    # ---------- 2면 뜻 ----------
    PG.append(page("빌드업은 무슨 뜻인가", [
        art([
            "빌드업(build-up)은 영어로 '쌓아 올리다'라는 뜻이다. 일본 J리그 공식 홈페이지의 용어 풀이는 축구에서 이 말을 '공격을 구축한다'는 뜻으로 쓴다고 설명한다. 주로 수비수나 수비형 미드필더가 자기 진영에서 패스로 공을 앞으로 옮기는 것을 말한다.",
            "같은 풀이에 중요한 한 줄이 있다. 뒤에서 공을 돌리기만 하는 것은 빌드업이 아니라는 것이다. 공을 지키면서 상대의 빈틈을 찾아 앞으로 나가야 빌드업이다. 목적은 공을 오래 가지는 것이 아니라 골을 넣는 것이다.",
            "국내 분석가도 비슷하게 설명했다. 강원FC 전력분석관이던 정영환은 2018년 골닷컴 코리아 칼럼에 \"앞으로 전진하는 모든 플레이를 빌드업이라고 생각하면 된다\"고 썼다.",
            "중계에서는 '1차 빌드업', '2차 빌드업'처럼 단계를 붙여 부르기도 한다. 다만 단계를 나누는 공식 기준은 찾지 못했다. 이 칼럼은 경기장 길이를 셋으로 나눠 부른다. 우리 진영 3분의 1에서 상대의 첫 압박을 넘기는 것이 1단계, 가운데 3분의 1을 지나는 것이 2단계, 상대 진영 3분의 1에서 슈팅까지 만드는 것이 3단계다.",
        ], span=7, title="공격을 쌓아 올린다"),
        vp("세 단계로 나눠 보면",
           "경기장 길이를 셋으로 나눴다. 1단계는 골키퍼와 센터백, 2단계는 미드필더, 3단계는 공격수와 윙어가 주로 맡는다. 단계 이름은 이 칼럼이 붙였다",
           players=[pl(5, 32, "1", "hot"), pl(14, 14, "5", "hot"), pl(14, 50, "4", "hot"), pl(28, 32, "6", "hot"),
                    pl(50, 20, "8", "sub"), pl(50, 44, "10", "sub"), pl(80, 8, "11"), pl(80, 56, "7"), pl(86, 32, "9")],
           notes=[(22, 12, "1단계", "hot", True), (58, 32, "2단계", "", True), (92, 20, "3단계", "", True)], span=5, rule=False),
        {"type": "timeline", "span": 6, "rule_top": True, "kicker": "규칙이 바꾼 빌드업", "title": "골키퍼의 손과 골킥", "items": [
            {"date": "1992", "title": "백패스 규칙", "text": "같은 편이 일부러 발로 차 준 공을 골키퍼가 손이나 팔로 건드리지 못하게 됐다. 시간 끌기를 줄이려는 규칙이다. 이때부터 골키퍼는 같은 편이 발로 차 준 공을 손을 쓰지 않고 처리해야 했다.", "source_name": "국제축구평의회 역사", "source_url": U["국제축구평의회 역사"]},
            {"date": "지금 규칙", "title": "스로인도 마찬가지", "text": "지금 경기 규칙 12조는 같은 편의 스로인을 바로 받은 공도 골키퍼가 손이나 팔로 건드리지 못하게 한다. 어기면 상대에게 간접 프리킥을 준다.", "source_name": "국제축구평의회 경기 규칙 12조", "source_url": U["국제축구평의회 경기 규칙 12조"]},
            {"date": "2019.06.01", "title": "골킥은 차서 움직이면 시작", "text": "새 경기 규칙이 시행됐다. 골킥과 자기 페널티 박스 안 프리킥은 공을 차서 공이 분명히 움직이면 경기가 다시 시작된다. 공이 페널티 박스를 벗어나지 않아도 동료가 받을 수 있다.", "source_name": "국제축구평의회 (2019 규칙 시행)", "source_url": U["국제축구평의회 (2019 규칙 시행)"]},
            {"date": "지금 규칙", "title": "상대는 박스 밖에서", "text": "경기 규칙 16조. 골킥 때 상대 선수는 공이 경기 중이 될 때까지 페널티 박스 밖에 있어야 한다. 골킥을 차서 공이 움직이기 전까지는 상대가 박스 안에서 압박할 수 없다.", "source_name": "국제축구평의회 경기 규칙 16조", "source_url": U["국제축구평의회 경기 규칙 16조"]},
        ]},
        box("헷갈리는 말", "빌드업, 점유, 탈압박, 롱볼", [
            "점유는 공을 가지고 있는 것 자체다. 빌드업은 공을 가진 채 앞으로 나가는 과정이다. 점유율이 높아도 앞으로 못 나가면 빌드업이 막힌 것이다.",
            "탈압박은 달려드는 상대에게서 공을 지켜 빠져나오는 일이다. 빌드업 1단계에서 가장 자주 필요하다.",
            "롱볼은 뒤에서 앞으로 한 번에 길게 차는 공이다. 빌드업의 반대말처럼 쓰이지만, 짧은 패스로 상대를 끌어낸 뒤 그 뒤 공간으로 길게 차는 것도 빌드업의 한 방법이다.",
        ], span=6),
    ], teaser="공격을 쌓아 올린다"))

    # ---------- 3면 왜 ① ----------
    PG.append(page("왜 뒤에서 짧게 시작하나", [
        art([
            "골키퍼가 공을 멀리 차면 마음은 편하다. 공이 우리 골문에서 멀어진다. 하지만 공을 누가 가질지는 알 수 없다. 떨어지는 곳에서 양 팀 선수가 머리를 맞댄다. 이기면 공격이고 지면 다시 수비다.",
            "짧게 시작하면 공을 지킨 채 앞으로 나갈 수 있다. 골키퍼까지 공격에 쓰니 한 명이 더 생긴다. 상대 공격수 두 명이 달려들어도 골키퍼와 센터백 둘이면 셋이다. 셋이 둘을 상대하면 한 명은 늘 비어 있다.",
            "상대를 끌어내는 효과도 있다. 상대가 공을 빼앗으려고 앞으로 나오면 그 뒤가 빈다. 그 빈 곳으로 한 번에 공을 보내면 우리 공격수가 넓은 공간에서 공을 받는다. 짧은 패스는 미끼, 긴 패스는 한 방이 된다.",
            "J리그 공식 홈페이지의 풀이도 같은 점을 짚는다. 골키퍼는 빌드업의 출발점이고, 애매하게 멀리 차기보다 가까운 동료에게 연결하라고 한다.",
        ], span=12, title="알 수 없는 공보다 내 공"),
        vp("멀리 차면", "떨어지는 곳에서 공중볼 다툼이 벌어진다. 누가 공을 가질지 알 수 없다",
           players=[pl(5, 32, "1", "hot"), pl(14, 14, "5"), pl(14, 50, "4"), pl(60, 30, "9", "sub"), opp(62, 36), opp(66, 26), pl(54, 44, "8")],
           arrows=[(6, 32, 58, 32)], span=4),
        vp("짧게 주면", "골키퍼와 센터백 둘이 상대 공격수 둘을 상대한다. 셋 대 둘이라 한 명은 늘 비어 있다",
           players=[pl(5, 32, "1", "hot"), pl(13, 12, "5", "hot"), pl(13, 52, "4", "hot"), opp(22, 22), opp(22, 42), pl(36, 32, "6")],
           arrows=[(6, 30, 12, 15)], notes=[(23, 32, "3 대 2", "hot")], span=4),
        vp("끌어낸 뒤 한 번에", "상대가 앞으로 몰려나오면 뒤가 빈다. 그 공간으로 길게 찬다",
           players=[pl(10, 14, "5", "hot"), pl(5, 32, "1"), opp(18, 20), opp(20, 36), opp(30, 26), pl(62, 50, "7", "sub", fx=50, fy=58), opp(56, 28), opp(56, 40)],
           arrows=[(11, 16, 64, 48)], span=4),
    ], teaser="알 수 없는 공보다 내 공"))

    # ---------- 4면 왜 ② 위험 ----------
    PG.append(page("대신 치르는 값", [
        art([
            "물론 공짜는 없다. 짧게 시작하면 가장 위험한 곳에서 공을 다룬다. J리그 풀이도 자기 진영에서 패스를 잇다가 조금만 실수해도 단숨에 위기를 맞을 수 있다고 적는다. 패스가 조금 어긋나거나 공이 뜨기만 해도 상대 압박의 표적이 돼 공을 잃을 위험이 커진다는 것이다.",
            "상대도 이것을 안다. 골킥 때 공격수와 미드필더를 우리 페널티 박스 바로 앞까지 올려 세우기도 한다. 받을 사람을 모두 막아 버리면 골키퍼는 결국 멀리 찰 수밖에 없다. 이런 수비가 다음 편 주제인 전방 압박이다.",
            "그래서 빌드업하는 팀은 늘 두 가지를 같이 준비한다. 짧게 이어 갈 길, 그리고 막혔을 때 넘길 길이다.",
            f"숫자로 보면 위험이 보인다. 2026 시즌 전북이 우리 진영 3분의 1에서 시작한 패스는 성공률이 {f1(JB['zone_ok'][0])}%였다. 가운데 3분의 1({f1(JB['zone_ok'][1])}%)보다 낮다. 경기당 {f1(JB['lost'] / 38)}개꼴로 이 구역에서 패스가 끊겼다. 다만 짧은 패스만 보면 {f1(JB['short_ok'])}%로 높다. 성공률을 깎은 것은 30m 이상 긴 패스({f1(JB['long_ok'])}%)였다.",
        ], span=7, title="가장 위험한 곳에서 공을 다룬다"),
        {"type": "bars", "span": 5, "rule_top": False, "title": "어디서 시작한 패스가 더 잘 이어졌나", "items": [
            {"label": "우리 진영 1/3", "value": round(JB["zone_ok"][0], 1), "text": f"{f1(JB['zone_ok'][0])}%", "state": "hot"},
            {"label": "가운데 1/3", "value": round(JB["zone_ok"][1], 1), "text": f"{f1(JB['zone_ok'][1])}%"},
            {"label": "상대 진영 1/3", "value": round(JB["zone_ok"][2], 1), "text": f"{f1(JB['zone_ok'][2])}%"},
        ], "caption": f"2026 전북의 패스 성공률(스로인·프리킥·코너킥과 크로스 제외, 골킥 포함). 시도 수 {f0(JB['zone_n'][0])}개, {f0(JB['zone_n'][1])}개, {f0(JB['zone_n'][2])}개. " + NOTE},
        vp("상대가 막아 서면", "회색 상대가 받을 사람 앞을 모두 막았다. 짧게 줄 곳이 없으면 골키퍼는 길게 찰 수밖에 없다",
           players=[pl(5, 32, "1", "hot"), pl(11, 12, "5"), pl(11, 52, "4"), pl(24, 32, "6"), pl(30, 6, "3"), pl(30, 58, "2"),
                    opp(17, 14), opp(17, 50), opp(26, 26), opp(34, 10), opp(34, 54)],
           span=6),
        vp("한 번의 실수", "센터백에게 준 공이 짧거나 튀면 상대 공격수가 가로챈다. 골문까지 몇 걸음이다",
           players=[pl(5, 30, "1"), pl(13, 14, "5", "hot"), opp(16, 20, ), pl(13, 50, "4")],
           arrows=[(6, 29, 12, 17, "mv"), (16, 20, 6, 30)], span=6),
    ], teaser="가장 위험한 곳에서 공을 다룬다"))

    # ---------- 5면 어떻게 ① 모양 ----------
    PG.append(page("어떻게 서나", [
        art([
            "빌드업은 서는 자리에서 시작한다. J리그 풀이는 센터백 두 명이 페널티 박스 폭만큼 벌려 서라고 한다. 너무 붙어 서면 상대 공격수 한 명이 둘을 한꺼번에 압박한다. 풀백은 센터백보다 높은 곳에 서서 앞으로 나갈 길을 연다.",
            "가장 기본은 센터백 둘이 벌리고 6번이 그 앞에서 받는 모양이다. 뒤에 둘, 그 앞에 하나다. 상대 공격수가 둘이면 6번이 비고, 셋이면 골키퍼까지 끼워 넣는다.",
            "6번이 아예 센터백 둘 사이로 내려가는 방법도 있다. 뒤에 셋이 서니 상대 공격수 둘로는 막기 어렵다. 양쪽 센터백은 더 넓게 벌리고, 풀백은 더 높이 올라간다. 1편에서 본 6번 자리가 빌드업 때 하는 일이다.",
            "풀백 하나만 올리고 다른 하나는 남겨 뒤에 셋을 만드는 방법도 있다. 셋 모두 원리는 같다. 상대 첫 압박보다 한 명 많게 서는 것이다.",
        ], span=12, title="상대 첫 줄보다 한 명 많게"),
        vp("① 둘이 벌리고 하나가 받는다", "센터백 둘이 페널티 박스 폭만큼 벌리고 6번이 그 앞에 선다",
           players=[pl(5, 32, "1"), pl(13, 13, "5", "hot"), pl(13, 51, "4", "hot"), pl(26, 32, "6", "hot"), pl(32, 4, "3"), pl(32, 60, "2"), opp(24, 22), opp(24, 42)],
           arrows=[(14, 15, 24, 30)], span=4),
        vp("② 6번이 사이로 내려간다", "6번이 센터백 사이로 내려가 뒤에 셋을 만든다. 센터백은 더 넓게, 풀백은 더 높이",
           players=[pl(5, 32, "1"), pl(15, 32, "6", "hot", fx=28, fy=32), pl(17, 9, "5", "sub", fx=13, fy=15), pl(17, 55, "4", "sub", fx=13, fy=49),
                    pl(40, 4, "3", "sub", fx=30, fy=5), pl(40, 60, "2", "sub", fx=30, fy=59), opp(26, 22), opp(26, 42)], span=4),
        vp("③ 풀백 하나가 남는다", "한쪽 풀백은 올라가고 다른 쪽 풀백이 남아 뒤에 셋이 된다",
           players=[pl(5, 32, "1"), pl(14, 22, "5"), pl(14, 46, "4"), pl(20, 58, "2", "hot"), pl(44, 5, "3", "sub", fx=30, fy=5), pl(30, 32, "6"), opp(26, 22), opp(26, 42)], span=4),
    ], teaser="상대 첫 줄보다 한 명 많게"))

    # ---------- 6면 어떻게 ② 세계의 대표 ----------
    PG.append(page("빌드업의 얼굴들", [
        art([
            "빌드업을 상징하는 선수는 공격수가 아니다. 골키퍼, 센터백, 그리고 그 사이를 오가는 6번이다.",
            "골키퍼는 마누엘 노이어다. 분데스리가 공식 홈페이지는 골키퍼가 하는 일로 수비를 조직하고 뒤에서부터 공격을 만드는 것을 꼽고, 그 본보기로 노이어를 들었다.",
            "센터백은 마츠 후멜스다. 분데스리가 공식 홈페이지는 2020년 2월 그를 미식축구의 쿼터백에 빗댔다. 센터백은 경기장 대부분을 앞에 두고 보는 자리여서, 공을 뿌리는 쿼터백과 닮았다는 것이다. 그 시즌 그는 19라운드까지 긴 패스를 128번 시도했다.",
            "6번은 세르히오 부스케츠다. 독일 전술 분석 사이트 슈필페어라거룽은 바르셀로나가 공을 풀어 나오는 첫 단계에서 부스케츠가 센터백 사이로 내려가는 구조를 썼다고 적었다. 5면의 ② 모양이다.",
        ], span=6, title="골키퍼, 센터백, 그리고 6번"),
        vp("세 사람을 한 그림에",
           "역할을 보여 주려고 한 그림에 세웠다. 실제로 한 팀에서 이 모양으로 뛴 것은 아니다. 후멜스는 자유 라이선스 사진을 찾지 못해 이름만 적었다",
           players=[pl(5, 32, "1", "hot", n="노이어", image="face:노이어"), pl(25, 32, "6", "hot", n="부스케츠", image="face:부스케츠", fx=40, fy=32),
                    pl(22, 8, "5", "hot", n="후멜스"), pl(22, 56, "4"), opp(36, 20), opp(36, 44)],
           arrows=[(22, 12, 62, 20)], span=6, rule=False),
        lst("세계의 대표", "빌드업으로 이름난 세 사람", [
            it("독일 · 골키퍼", "마누엘 노이어", "분데스리가 공식 홈페이지가 수비를 조직하고 '뒤에서부터 공격을 만드는' 골키퍼의 본보기로 들었다.", "분데스리가 공식 홈페이지 (포지션)"),
            it("독일 · 센터백", "마츠 후멜스", "도르트문트에서 뛰던 2019-20 시즌, 패스 성공률이 90% 안팎이었다. 분데스리가 공식 홈페이지는 그를 '쿼터백'에 빗댔다.", "분데스리가 공식 홈페이지 (후멜스)"),
            it("스페인 · 6번", "세르히오 부스케츠", "바르셀로나에서 센터백 둘 사이로 내려가 빌드업을 시작했다. 6번이 수비 줄로 내려가는 모양의 대표 장면이다.", "슈필페어라거룽 (2015.02.19)"),
        ], span=12, caption="대표 선수는 편집부가 골랐다. 요즘 유명한 선수보다 그 역할을 상징하는 선수를 골랐다"),
    ], teaser="골키퍼, 센터백, 그리고 6번"))

    # ---------- 7면 2026 전북 ① 골킥 ----------
    PG.append(page("2026 전북의 골킥", [
        art([
            f"그러면 2026 시즌 전북은 골킥을 어떻게 찼을까. K리그 부가기록에는 골킥 표시가 시즌 앞 {len(R['gk_games'])}경기({R['gk_games'][0][5:7].lstrip('0')}월 {R['gk_games'][0][8:].lstrip('0')}일~{R['gk_games'][-1][5:7].lstrip('0')}월 {R['gk_games'][-1][8:].lstrip('0')}일)에만 남아 있다. 그 {len(R['gk_games'])}경기의 골킥을 모두 셌다.",
            f"전북은 골킥 {jgk['n']}개를 찼다. 그 가운데 {jgk['endn'].get(0, 0)}개({f0(jgk['end'][0])}%)가 우리 진영 3분의 1 안에 떨어졌다. {jgk['box']}개는 아예 우리 페널티 박스 안에 떨어졌다. 같은 경기에서 상대 팀들은 골킥 {ogk['n']}개 가운데 {f0(ogk['end'][0])}%만 짧게 줬다.",
            f"평균 길이도 차이가 난다. 전북 골킥은 평균 {f1(jgk['len'])}m, 상대 팀은 {f1(ogk['len'])}m였다. 전북은 뒤에서부터 짧게 시작하는 팀이었다.",
            f"짧게 준 골킥은 기록상 모두 동료에게 닿았다. 갈린 것은 길게 찬 골킥이다. 가운데 3분의 1보다 멀리 찬 공이 동료에게 닿은 비율이 전북은 {f1(jgk['long_ok'])}%, 상대 팀은 {f1(ogk['long_ok'])}%였다.",
            f"전북 골킥의 {f0(sb_gk_share)}%는 골키퍼 송범근이 찼다. 센터백 김영빈도 {jgk['by']['김영빈']}번 찼다. 골킥은 골키퍼가 아니어도 찰 수 있다.",
        ], span=6, title="열에 일곱은 짧게"),
        vp("전북 골킥이 떨어진 곳",
           f"2026 전북 골킥 {jgk['n']}개가 떨어진 구역의 비율. 기록에 골킥 표시가 남은 앞 {len(R['gk_games'])}경기 기준. 편집부 계산",
           players=[pl(5, 32, "1", "hot", n="송범근", image=img("송범근"))],
           notes=[(18, 32, f"{f0(jgk['end'][0])}%", "hot", True), (50, 32, f"{f0(jgk['end'][1])}%", "", True), (84, 32, f"{f0(jgk['end'][2])}%", "", True),
                  (26, 12, "우리 진영", "hot"), (58, 12, "가운데", ""), (92, 12, "상대 진영", "")],
           span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "골킥 평균 길이", "items": [
            {"label": "전북", "value": round(jgk["len"], 1), "text": f"{f1(jgk['len'])}m", "state": "hot"},
            {"label": "상대 팀", "value": round(ogk["len"], 1), "text": f"{f1(ogk['len'])}m"},
        ], "caption": f"찬 자리에서 공이 처음 떨어지거나 닿은 자리까지의 거리. 앞 {len(R['gk_games'])}경기 기준"},
        table("전북과 상대 팀 골킥 견주기", [
            ("골킥 수", f"전북 {jgk['n']}개 · 상대 {ogk['n']}개"),
            ("우리 진영 1/3 안에 떨어진 비율", f"전북 {f1(jgk['end'][0])}% · 상대 {f1(ogk['end'][0])}%"),
            ("가운데 1/3", f"전북 {f1(jgk['end'][1])}% · 상대 {f1(ogk['end'][1])}%"),
            ("상대 진영 1/3", f"전북 {f1(jgk['end'][2])}% · 상대 {f1(ogk['end'][2])}%"),
            ("동료에게 닿은 비율", f"전북 {f1(jgk['ok'])}% · 상대 {f1(ogk['ok'])}%"),
            ("길게 찬 골킥이 닿은 비율", f"전북 {f1(jgk['long_ok'])}% · 상대 {f1(ogk['long_ok'])}%"),
        ], span=6, caption=f"상대 팀은 같은 {len(R['gk_games'])}경기에서 전북과 맞선 팀들의 합계다. '닿은 비율'은 부가기록에서 그 골킥이 패스 성공으로 적힌 비율. 편집부 계산"),
    ], teaser="열에 일곱은 짧게"))

    # ---------- 8면 2026 전북 ② 후방 패스 ----------
    PG.append(page("2026 전북의 후방 패스", [
        art([
            f"골킥만이 빌드업은 아니다. 경기 중 우리 진영 3분의 1에서 시작한 패스를 38경기 모두 셌다. 골킥도 이 안에 들어간다.",
            f"전북은 이 구역에서 패스 {f0(JB['own'])}개를 시도했다. 경기당 {f0(JB['pm'])}개다. 상대 팀들은 같은 경기에서 {f0(OP['own'])}개, 경기당 {f0(OP['pm'])}개였다. 전북이 뒤에서 공을 더 많이 만졌다.",
            f"길이를 보면 전북은 짧은 쪽이었다. 30m 이상 긴 패스의 비율이 전북 {f1(JB['long'])}%, 상대 {f1(OP['long'])}%다. 성공률은 전북 {f1(JB['ok'])}%, 상대 {f1(OP['ok'])}%였다.",
            f"방향도 세었다. 전북의 후방 패스 가운데 {f0(JB['end'][0])}%는 우리 진영 안에서 다시 동료에게 갔다. {f0(JB['end'][1])}%는 가운데 3분의 1로, {f1(JB['end'][2])}%만 상대 진영까지 한 번에 날아갔다. 상대 팀은 상대 진영까지 한 번에 보낸 비율이 {f1(OP['end'][2])}%로 전북보다 높았다.",
            "정리하면 전북은 뒤에서 공을 많이 돌리며 짧게 올라간 팀이었다. 이 숫자로는 그 빌드업이 슈팅까지 몇 번 이어졌는지는 알 수 없다. 공을 잡은 장면을 처음부터 끝까지 이어 붙여야 하기 때문이다.",
        ], span=6, title="많이, 짧게, 차근차근"),
        vp("후방 패스가 간 곳",
           f"2026 전북이 우리 진영 3분의 1에서 시작한 패스 {f0(JB['own'])}개가 향한 구역의 비율. " + NOTE,
           players=[pl(10, 14, "5", "hot", n="김영빈", image=img("김영빈")), pl(10, 50, "4", "hot", n="조위제", image=img("조위제"))],
           notes=[(24, 32, f"{f0(JB['end'][0])}%", "hot", True), (50, 32, f"{f0(JB['end'][1])}%", "", True), (84, 32, f"{f1(JB['end'][2])}%", "", True)],
           arrows=[(12, 18, 46, 24), (12, 48, 80, 40, "mv")], span=6, rule=False),
        {"type": "bars", "span": 6, "rule_top": True, "title": "우리 진영 패스 가운데 30m 이상 긴 패스", "items": [
            {"label": "전북", "value": round(JB["long"], 1), "text": f"{f1(JB['long'])}%", "state": "hot"},
            {"label": "상대 팀", "value": round(OP["long"], 1), "text": f"{f1(OP['long'])}%"},
        ], "caption": "길이는 105m × 68m 경기장으로 환산한 시작점과 끝점 사이 거리"},
        table("전북과 상대 팀 견주기", [
            ("우리 진영 1/3에서 시작한 패스", f"전북 {f0(JB['own'])}개 · 상대 {f0(OP['own'])}개"),
            ("경기당", f"전북 {f1(JB['pm'])}개 · 상대 {f1(OP['pm'])}개"),
            ("성공률", f"전북 {f1(JB['ok'])}% · 상대 {f1(OP['ok'])}%"),
            ("30m 이상 긴 패스 비율", f"전북 {f1(JB['long'])}% · 상대 {f1(OP['long'])}%"),
            ("상대 진영까지 한 번에", f"전북 {f1(JB['end'][2])}% · 상대 {f1(OP['end'][2])}%"),
        ], span=6, caption="스로인·프리킥·코너킥과 크로스는 뺐고 골킥은 넣었다. 상대 팀은 같은 38경기에서 전북과 맞선 팀들의 합계다. " + NOTE),
    ], teaser="많이, 짧게, 차근차근"))

    # ---------- 9면 전북의 빌드업 주인 ----------
    top5 = R["players"][:7]
    PG.append(page("전북의 빌드업 주인", [
        art([
            "그러면 전북의 빌드업은 누가 시작했을까. 우리 진영 3분의 1에서 시작한 패스를 선수별로 세고, 그 가운데 가운데 3분의 1 이상으로 이어 준 성공 패스도 따로 셌다. 1단계를 넘긴 패스다.",
            f"가장 많은 선수는 골키퍼 송범근이다. {f0(sb['n'])}개다. 골킥도 여기 들어간다. 그의 후방 패스는 {f0(sb['longp'])}%가 30m 이상이었다. 짧게 줄 곳이 막히면 길게 넘기는 일도 그의 몫이었다.",
            f"필드 플레이어 가운데는 왼쪽 센터백 김영빈이 {f0(kyb['n'])}개로 가장 많다. 성공률도 {f1(kyb['okp'])}%로 높다. 1단계를 넘긴 패스도 {kyb['adv']}개로 필드 플레이어 가운데 1위다. 오른쪽 센터백 조위제가 {f0(jwj['n'])}개, {jwj['adv']}개로 뒤를 이었다.",
            f"뛴 시간을 고려하면 박지수가 1위다. 1,000분 넘게 뛴 선수 가운데 90분마다 {f1(pjs['adv90'])}개꼴로 1단계를 넘기는 패스를 넣었다. {f0(pjs['min'])}분을 뛰었다.",
            f"골키퍼 한 명과 센터백 셋이 전북 빌드업의 출발점이었다. 1편에서 6번 자리로 본 오베르단도 우리 진영에서 {P['오베르단']['n']}개를 시도해 성공률 {f1(P['오베르단']['okp'])}%를 기록했다.",
        ], span=12, title="골키퍼와 센터백 셋"),
        cut("송범근", f0(sb["n"]), ["우리 진영 3분의 1 패스 팀 1위", f"{f0(sb['longp'])}%가 30m 이상"], span=4),
        cut("김영빈", str(kyb["adv"]), ["1단계를 넘긴 패스 필드 1위", f"{f0(kyb['n'])}개 중 성공률 {f1(kyb['okp'])}%"], span=4),
        cut("박지수", f1(pjs["adv90"]), ["1단계를 넘긴 패스 90분당 1위(1,000분 이상)", f"{pjs['adv']}개 · {f0(pjs['min'])}분"], span=4),
        table("우리 진영 1/3에서 패스가 많은 순", [
            (r["name"], f"{f0(r['n'])}개 · 성공률 {f1(r['okp'])}% · 30m 이상 {f0(r['longp'])}% · 1단계를 넘긴 패스 {r['adv']}개 (90분당 {f1(r['adv90'])}개)")
            for r in top5
        ], span=7, caption="'1단계를 넘긴 패스'는 우리 진영 3분의 1에서 시작해 가운데 3분의 1 이상에서 동료에게 닿은 패스. 90분당 숫자는 K리그 데이터포털의 출전 시간으로 나눴다. " + NOTE),
        vp("전북 빌드업의 출발점",
           "후방 패스가 많았던 선수를 그 패스를 시작한 평균 좌우 위치에 세웠다. 앞뒤 간격은 보기 좋게 벌렸다. 숫자는 우리 진영 3분의 1에서 시작한 패스 수. 실제 경기의 선발 대형은 아니다",
           players=[pl(6, 32, "31", "hot", n="송범근", image=img("송범근")),
                    pl(25, py("김영빈"), "2", "hot", n="김영빈", image=img("김영빈")),
                    pl(25, py("조위제"), "4", "hot", n="조위제", image=img("조위제")),
                    pl(44, py("박지수"), "5", "hot", n="박지수", image=img("박지수")),
                    pl(63, py("오베르단"), "8", n="오베르단", image=img("오베르단"))],
           notes=[(6, 50, f"{sb['n']:,}개", "hot"), (34, 5, f"{kyb['n']}개", "hot"), (34, 59, f"{jwj['n']}개", "hot"), (44, 50, f"{pjs['n']}개", "hot"), (63, 50, f"{P['오베르단']['n']}개", "")],
           span=5),
    ], teaser="골키퍼와 센터백 셋"))
    assert py("박지수") > 20 and abs(py("오베르단") - 32) < 5  # 그림의 좌우 배치 확인

    # ---------- 10면 중계·보는 법·역대 ----------
    PG.append(page("중계에서 이렇게 들린다", [
        lst("응용 표현", "빌드업이 들어간 말", [
            it("공격", "\"뒤에서부터 풀어 나옵니다\"", "골키퍼나 센터백이 멀리 차지 않고 짧은 패스로 공격을 시작한다는 뜻이다."),
            it("공격", "\"빌드업이 매끄럽습니다\"", "1단계에서 상대 압박에 걸리지 않고 공이 미드필더까지 올라간다는 뜻이다."),
            it("공격", "\"6번이 내려와서 받아 줍니다\"", "수비형 미드필더가 센터백 근처까지 내려와 패스 길을 하나 더 만든다는 뜻이다(5면 ②)."),
            it("수비", "\"빌드업이 막혔어요\"", "상대가 받을 사람 앞을 모두 막아서 짧게 줄 곳이 없다는 뜻이다. 이럴 때 골키퍼가 길게 찬다."),
            it("수비", "\"빌드업 실수가 실점으로 이어졌습니다\"", "우리 진영에서 공을 잃어 곧바로 슈팅을 맞았다는 뜻이다. 짧게 시작하는 팀이 감수하는 위험이다."),
        ], span=7, rule=False),
        box("보는 법", "전주성에서 골킥 때 볼 것", [
            "첫째, 골킥 직전 센터백 두 명의 위치를 본다. 페널티 박스 양쪽 끝까지 벌려 서면 짧게 시작하겠다는 신호다.",
            "둘째, 6번을 본다. 센터백 앞에 서는지, 센터백 사이로 내려가는지 보면 오늘 전북의 빌드업 모양이 보인다.",
            "셋째, 상대 공격수 몇 명이 우리 박스 앞까지 올라오는지 센다. 골키퍼를 포함한 우리 뒤의 사람 수와 견줘 보면, 골키퍼가 왜 짧게 또는 길게 찼는지 짐작할 수 있다(3면).",
        ], span=5, rule=False),
        box("역대 전북에서는", "2018년의 두 센터백", [
            "역대 전북에서 빌드업을 맡은 선수로는 기록으로 확인되는 두 사람을 골랐다. 2018 시즌의 김민재와 홍정호다.",
            "정영환 분석관의 2018년 11월 골닷컴 코리아 칼럼은 그 시즌 K리그1에서 20경기 이상 뛴 센터백의 상대 진영 3분의 1 진입 패스를 비교했다. 경기당 1위는 울산의 리차드(9회)였고, 김민재(8.5회)와 홍정호(7.9회)가 2, 3위였다.",
            "칼럼은 전북이 자기 진영보다 상대 진영에서 시간을 더 쓰는 팀이고, 그 중앙 수비수들이 공격적으로 훌륭했다고 평가했다.",
        ], span=6),
        vp("2018 전북의 두 센터백",
           "숫자는 2018 K리그1 경기당 상대 진영 진입 패스(골닷컴 코리아 칼럼). 왼쪽·오른쪽 자리는 그림을 위해 정했다",
           players=[pl(20, 18, "", "hot", n="김민재", image="face:김민재"), pl(20, 46, "", "hot", n="홍정호", image="face:홍정호")],
           notes=[(36, 18, "8.5회", "hot", True), (36, 46, "7.9회", "hot", True)],
           arrows=[(22, 18, 66, 22), (22, 46, 66, 42)], span=6),
    ], teaser="빌드업이 들어간 말"))

    # ---------- 11면 정리 ----------
    PG.append(page("정리와 퀴즈", [
        table("한 장 정리", [
            ("빌드업", "골키퍼와 수비수부터 패스로 공격을 쌓아 올리는 일"),
            ("세 단계", "우리 진영에서 첫 압박 넘기기 · 가운데 지나기 · 상대 진영에서 마무리 (이 칼럼의 구분)"),
            ("왜 짧게", "멀리 차면 공을 가질지 알 수 없다. 짧게 주면 공을 지킨 채 상대를 끌어낸다"),
            ("위험", "우리 진영에서 공을 잃으면 곧바로 실점 위기"),
            ("규칙", "1992년 백패스 규칙, 2019년 골킥 규칙(박스 안에서 바로 받기)"),
            ("서는 법", "센터백은 박스 폭만큼 벌리고, 6번이 받거나 사이로 내려간다"),
            ("2026 전북 골킥", f"{f0(jgk['end'][0])}%를 짧게(상대 팀 {f0(ogk['end'][0])}%). 평균 {f1(jgk['len'])}m"),
            ("2026 전북 후방 패스", f"경기당 {f0(JB['pm'])}개(상대 {f0(OP['pm'])}개), 30m 이상 {f1(JB['long'])}%"),
            ("전북의 출발점", f"송범근 {f0(sb['n'])}개, 김영빈 {kyb['n']}개, 조위제 {jwj['n']}개"),
        ], span=12, rule=False),
        {"type": "quiz", "span": 6, "rule_top": True, "title": "빌드업 퀴즈", "items": [
            {"title": "2019년부터 골킥은 언제 경기가 다시 시작되나?", "text": "공을 차서 공이 분명히 움직인 순간 (페널티 박스를 벗어나지 않아도 된다)"},
            {"title": "골킥 때 상대 선수는 어디에 있어야 하나?", "text": "공이 경기 중이 될 때까지 페널티 박스 밖"},
            {"title": "1992년에 생긴 규칙으로, 같은 편이 일부러 발로 차 준 공을 골키퍼가 손이나 팔로 건드리지 못하게 한 것은?", "text": "백패스 규칙"},
            {"title": "2026 전북에서 우리 진영 3분의 1 패스가 가장 많았던 필드 플레이어는?", "text": f"김영빈 ({f0(kyb['n'])}개)"},
        ]},
        box("다음에는", "다음 편 주제", [
            "다음 편은 '전방 압박'이다.",
            "1편 '6번 자리, 8번 자리'와 2편 '하프 스페이스'를 함께 읽으면 이번 편이 더 쉽다. 궁금한 축구 말은 댓글로 남겨 주기 바란다.",
        ], span=6),
        box("출처", "이 칼럼이 확인한 자료", [], items=SOURCES),
    ], teaser="한 장 정리와 퀴즈"))
    return PG


def build():
    pgs = build_pages()
    return {
        "no": f"easy-{SEQ}",
        "date": PUB,
        "headline": f"{E.NAME} · {LABEL} {PART}, 골키퍼는 왜 멀리 차지 않나",
        "summary": "빌드업이 무슨 뜻인지, 왜 위험을 무릅쓰고 뒤에서 짧게 시작하는지 그림으로 풀었다. 2026 전북의 골킥과 후방 패스도 직접 세어 봤다",
        "strip": [f"칼럼 · {E.NAME}", f"{LABEL} · {PART}", "골키퍼에서 시작하는 공격"],
        "pages": pgs,
        "assets": E.ASSETS,
        "data": {},
        "special": {"key": "easy", "kind": "칼럼", "category": "팁/정보",
                    "name": E.NAME, "seq": SEQ, "total": SEQ, "label": LABEL, "part": PART,
                    "title_tag": E.TAG, "title": TITLE, "post_at": "10:00", "fit": True,
                    "ear": "전북현대 칼럼 / 빌드업", "tagline": "PLAYING OUT FROM THE BACK"},
        "post_title": f"[{E.TAG}] {LABEL} - {TITLE}",
        "publish_date": PUB,
    }


if __name__ == "__main__":
    sys.modules["easy_3"] = sys.modules[__name__]
    out = Path(sys.argv[1])
    d = build()
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len("".join(b.get("paragraphs") or [])) + sum(len(i.get("text") or "") for i in b.get("items") or []) for p in d["pages"] for b in p["blocks"])
    print(f"{out.name}: {len(d['pages'])}면, 본문 약 {n}자")
