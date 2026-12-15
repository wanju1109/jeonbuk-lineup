"""전북 이적 루머 타임라인 자료(newspaper/rumors/rumors.json)를 고치는 도구.

한 줄(사건) = 어떤 선수·감독에 대해 어느 날 나온 루머·보도·단독·오피셜·반박 하나.
페이지(newspaper/rumors/)는 이 파일을 선수별·날짜별·팀별로 묶어 보여 준다.

  add  --json '{...}' 또는 --file 사건들.json   사건 추가(같은 url이면 건너뜀)
  check                                         파일 전체 검사
  list [--player 이름]                          확인용 출력
  patch --id ID --set key=value ...             한 줄 고치기(잘못 넣은 것)

사건 필드
  date       기사·글이 나온 날 YYYY-MM-DD (KST)
  player     선수·감독 한글 이름
  role       player | coach
  direction  in(영입설) | out(이탈설) | stay(재계약·잔류) | coach(감독)
  club       상대 구단(가는 곳·오는 곳). 없으면 null
  stage      설(커뮤니티만) | 보도 | 단독 | 오피셜 | 반박
  title      40자 안의 중립적인 요약. 물음표·자극적인 말 금지
  outlet     매체명(설이면 게시판 이름)
  url        원문 주소(필수)
  note       한두 문장 설명(원문 문장을 그대로 옮기지 않는다)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "newspaper" / "rumors" / "rumors.json"
PLAYERS = ROOT / "player_report" / "data" / "players"
STAGES = ("설", "보도", "단독", "오피셜", "반박")
DIRS = ("in", "out", "stay", "coach")
BAD = ("jeonbuk-lineup", "?", "충격", "경악", "헐", "ㄷㄷ", "FM20", "풋볼매니저")


def load() -> dict:
    if DB.exists():
        return json.loads(DB.read_text(encoding="utf-8"))
    return {"updated": None, "events": []}


def save(d: dict) -> None:
    d["events"].sort(key=lambda e: (e["date"], e["player"], STAGES.index(e["stage"])))
    d["updated"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    DB.parent.mkdir(parents=True, exist_ok=True)
    DB.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


_pl = None


def player_index() -> dict:
    global _pl
    if _pl is None:
        _pl = {}
        for f in PLAYERS.glob("*.json"):
            try:
                p = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            _pl.setdefault(p["name"].replace(" ", ""), []).append(p)
    return _pl


def photo_for(e: dict) -> tuple[str | None, str | None]:
    """K리그 선수면 (id, 사진 주소). 같은 이름이 여럿이면 전북 선수를, 그래도 여럿이면 상대 구단 선수를 고른다."""
    if e["role"] != "player":
        return None, None
    c = player_index().get(e["player"].replace(" ", ""), [])
    if len(c) > 1:
        jb = [p for p in c if p.get("team_id") == "K05"]
        c = jb or [p for p in c if e.get("club") and e["club"] in (p.get("team_name") or "")] or c
    if len(c) != 1:
        return None, None
    p = c[0]
    return p["id"], (p.get("photos") or {}).get("kleague")


def validate(e: dict) -> list[str]:
    err = []
    for k in ("date", "player", "role", "direction", "stage", "title", "outlet", "url"):
        if not e.get(k):
            err.append(f"{k} 없음")
    if e.get("date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]):
        err.append("date 형식")
    if e.get("stage") not in STAGES:
        err.append(f"stage는 {STAGES}")
    if e.get("direction") not in DIRS:
        err.append(f"direction은 {DIRS}")
    if e.get("role") not in ("player", "coach"):
        err.append("role은 player|coach")
    if e.get("url") and not e["url"].startswith("http"):
        err.append("url")
    if len(e.get("title") or "") > 40:
        err.append("title 40자 넘음")
    s = json.dumps(e, ensure_ascii=False)
    for b in BAD:
        if b in (e.get("title") or "") or (b != "?" and b in s):
            err.append(f"금지어 {b!r}")
    if e.get("date") and e["date"] > dt.date.today().isoformat():
        err.append("미래 날짜")
    return err


def eid(e: dict) -> str:
    return hashlib.sha1((e["url"] + e["player"]).encode()).hexdigest()[:10]


def add(events: list[dict]) -> None:
    d = load()
    have = {(x["url"], x["player"]) for x in d["events"]}
    n = 0
    for e in events:
        e = {k: e.get(k) for k in ("date", "player", "role", "direction", "club", "stage", "title", "outlet", "url", "note")}
        e["role"] = e["role"] or ("coach" if e.get("direction") == "coach" else "player")
        err = validate(e)
        if err:
            print("넣지 않음:", e.get("player"), e.get("title"), "-", ", ".join(err))
            continue
        if (e["url"], e["player"]) in have:
            print("이미 있음:", e["player"], e["title"])
            continue
        e["id"] = eid(e)
        e["pid"], e["photo"] = photo_for(e)
        d["events"].append(e)
        have.add((e["url"], e["player"]))
        n += 1
        print("추가:", e["date"], e["player"], e["stage"], e["title"])
    save(d)
    print(f"{n}건 추가, 모두 {len(d['events'])}건")


def cmd_check(_a) -> None:
    d = load()
    bad = 0
    seen = set()
    for e in d["events"]:
        err = validate(e)
        if (e["url"], e["player"]) in seen:
            err.append("중복")
        seen.add((e["url"], e["player"]))
        if err:
            bad += 1
            print("문제:", e.get("id"), e.get("player"), e.get("title"), "-", ", ".join(err))
    players = {e["player"] for e in d["events"]}
    print(f"검사 {'통과' if not bad else '실패'}: {len(d['events'])}건, {len(players)}명, 문제 {bad}건")
    if bad:
        sys.exit(1)


def cmd_list(a) -> None:
    for e in load()["events"]:
        if a.player and e["player"] != a.player:
            continue
        print(e["id"], e["date"], e["player"], e["direction"], e.get("club") or "-", e["stage"], e["title"], "·", e["outlet"])


def cmd_patch(a) -> None:
    d = load()
    hit = [e for e in d["events"] if e["id"] == a.id]
    if not hit:
        sys.exit("그 id가 없다")
    for kv in a.set:
        k, v = kv.split("=", 1)
        hit[0][k] = None if v == "null" else v
    err = validate(hit[0])
    if err:
        sys.exit("고친 줄이 검사를 통과하지 못함: " + ", ".join(err))
    save(d)
    print("고침:", hit[0])


PAGE_URL = "https://wanju1109.github.io/jeonbuk-lineup/newspaper/rumors/"
DIR_KO = {"in": "영입설", "out": "이탈설", "stay": "재계약", "coach": "감독"}


def status(evs: list[dict]) -> str:
    if any(e["stage"] == "오피셜" for e in evs):
        return "확정"
    if evs[-1]["stage"] == "반박":
        return "반박됨"
    if all(e["stage"] == "설" for e in evs):
        return "설"
    return "진행 중"


def page_blocks(date: str, days: int = 14, max_threads: int = 6, per_thread: int = 5) -> list[dict]:
    """신문 마지막 면 '루머 따라가기' 블록. 최근 days일 안에 소식이 나온 사람을 선수별 timeline으로.
    오늘·어제 날짜 소식은 state hot(점 색이 다르다). 모든 줄에 출처(매체 + 원문 링크)를 단다."""
    today = dt.date.fromisoformat(date)
    since = (today - dt.timedelta(days=days)).isoformat()
    fresh = (today - dt.timedelta(days=1)).isoformat()
    evs = [e for e in load()["events"] if e["date"] <= date]
    by: dict[str, list[dict]] = {}
    for e in evs:
        by.setdefault(e["player"], []).append(e)
    threads = [(p, l) for p, l in by.items() if l[-1]["date"] >= since]
    threads.sort(key=lambda t: (t[1][-1]["date"], len(t[1])), reverse=True)
    threads = threads[:max_threads]
    new = sum(1 for e in evs if e["date"] >= fresh)
    md = lambda d: f"{int(d[5:7])}.{int(d[8:10])}"
    intro = {
        "type": "box", "span": 12, "kicker": "루머 따라가기",
        "title": f"최근 {days}일 동안 움직인 이적 소식" if threads else f"최근 {days}일 동안 새 이적 소식이 없었다",
        "paragraphs": [
            "선수·감독별로 소식이 나온 순서대로 이었다. 단계는 설(커뮤니티) · 보도 · 단독 · 오피셜 · 반박이고, 줄마다 매체 이름을 누르면 원문이 열린다.",
            f"어제와 오늘 새로 나온 소식 {new}건은 색이 다른 점으로 표시했다." if new else "어제와 오늘 새로 나온 소식은 없다.",
        ],
        "items": [{"title": "전체 타임라인", "text": "지금까지 모은 소식을 선수별·날짜별·팀별로 본다.",
                   "source_name": "루머 타임라인 열기", "source_url": PAGE_URL}],
    }
    blocks = [intro]
    for k, (p, l) in enumerate(threads):
        dirs = " · ".join(dict.fromkeys(DIR_KO[e["direction"]] for e in l))
        clubs = " · ".join(dict.fromkeys(e["club"] for e in l if e.get("club")))
        shown = l[-per_thread:]
        span = 12 if (k == len(threads) - 1 and k % 2 == 0) else 6
        blocks.append({
            "type": "timeline", "span": span, "rule_top": True,
            "kicker": dirs + (f" · {clubs}" if clubs else ""),
            "title": f"{p} · {status(l)}",
            "dek": f"앞선 소식 {len(l) - len(shown)}건은 전체 타임라인에" if len(l) > len(shown) else None,
            "items": [{"date": md(e["date"]), "tag": e["stage"], "title": e["title"], "text": e.get("note") or "",
                       "source_name": e["outlet"], "source_url": e["url"],
                       "state": "hot" if e["date"] >= fresh else None} for e in shown],
        })
    return blocks


def cmd_page(a) -> None:
    print(json.dumps(page_blocks(a.date), ensure_ascii=False, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add"); s.add_argument("--json"); s.add_argument("--file")
    s.set_defaults(f=lambda a: add(([json.loads(a.json)] if a.json and a.json.strip().startswith("{") else json.loads(a.json)) if a.json else json.loads(Path(a.file).read_text(encoding="utf-8"))))
    s = sub.add_parser("check"); s.set_defaults(f=cmd_check)
    s = sub.add_parser("list"); s.add_argument("--player"); s.set_defaults(f=cmd_list)
    s = sub.add_parser("patch"); s.add_argument("--id", required=True); s.add_argument("--set", nargs="+", required=True); s.set_defaults(f=cmd_patch)
    s = sub.add_parser("page"); s.add_argument("--date", required=True); s.set_defaults(f=cmd_page)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
