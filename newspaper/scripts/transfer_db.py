"""이번 겨울 이적시장 인앤아웃 자료(newspaper/rumors/transfers.json)를 고치고, 신문 마지막 면 '인앤아웃' 블록을 만든다.

2026 시즌이 끝난 뒤부터 2027 시즌을 시작할 때까지, 선수와 감독·코치진이 들어오고 나간 것만 날짜순으로 적는다.
구단이 공식 발표한 것(basis "오피셜")과, 발표 없이 계약이 끝나는 것(basis "계약")만 넣는다. 그 밖의 단독·보도·설은 넣지 않는다(그건 rumors.json).
basis "계약"은 임대 종료·임대 복귀·계약 만료에만 쓰고, 계약이 끝나는 날(모르면 12월 31일)을 적는다.
계약 만료는 올해 계약이 끝난다는 것과 재계약하지 않는다는 것을 전한 기사가 있을 때만 넣는다.

  python newspaper/scripts/transfer_db.py list
  python newspaper/scripts/transfer_db.py set --file /tmp/inout.json     # [{...}] 같은 방향·이름이 있으면 고치고, 없으면 넣는다
  python newspaper/scripts/transfer_db.py remove --dir out --name 모따 --why "임대 연장 발표"
  python newspaper/scripts/transfer_db.py window --end 2027-02-27        # 2027 시즌 개막일이 나오면 그날로
  python newspaper/scripts/transfer_db.py check

필드: dir(in|out), group(player|coach), name, pos(GK|DF|MF|FW, 코치는 직책), club(상대 구단·전 소속, 없으면 null),
      how(이적, 자유계약, 임대, 임대 종료, 임대 복귀, 계약 만료, 계약 해지, 입대, 전역, 은퇴, 선임, 결별 …),
      date(발표일 또는 임대 종료일, 2026-12-10), basis(오피셜|계약), outlet, url, note(선택, 30자 안)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "newspaper" / "rumors" / "transfers.json"
KEYS = ("dir", "group", "name", "pos", "club", "how", "date", "basis", "outlet", "url", "note")
BY_CONTRACT = ("임대 종료", "임대 복귀", "계약 만료")
TAB = "인앤아웃"


def load() -> dict:
    return json.loads(DB.read_text(encoding="utf-8"))


def save(d: dict) -> None:
    d["moves"].sort(key=lambda m: (m["date"], m["group"] != "coach", m["dir"]))
    d["updated"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    DB.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def validate(m: dict, win: dict) -> list[str]:
    err = [f"{k} 없음" for k in KEYS if k not in ("club", "note") and not m.get(k)]
    if m.get("dir") not in ("in", "out"):
        err.append("dir은 in|out")
    if m.get("group") not in ("player", "coach"):
        err.append("group은 player|coach")
    if m.get("basis") not in ("오피셜", "계약"):
        err.append("basis는 오피셜|계약. 단독·보도·설은 여기 넣지 않고 rumors.json에만 둔다")
    if m.get("basis") == "계약" and m.get("how") not in BY_CONTRACT:
        err.append("basis 계약은 임대 종료·임대 복귀·계약 만료에만 쓴다")
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", str(m.get("date") or "")):
        err.append("date는 2026-12-10 꼴")
    elif not win["start"] <= m["date"] <= win["end"]:
        err.append(f"date가 이번 이적시장({win['start']}~{win['end']}) 밖")
    if not str(m.get("url") or "").startswith("http"):
        err.append("url")
    if len(m.get("note") or "") > 30:
        err.append("note 30자 넘음")
    text = " ".join(str(m.get(k) or "") for k in ("name", "pos", "club", "how", "outlet", "note"))
    if "jeonbuk-lineup" in text or "?" in text:
        err.append("금지어")
    return err


def key(m: dict) -> tuple:
    return m["dir"], m["group"], m["name"]


def put(rows: list[dict]) -> None:
    d = load()
    by = {key(m): m for m in d["moves"]}
    bad = 0
    for r in rows:
        r = {k: r.get(k) for k in KEYS}
        err = validate(r, d["window"])
        if err:
            bad += 1
            print("넣지 않음:", r.get("name"), "-", ", ".join(err))
            continue
        print("고침:" if key(r) in by else "추가:", r["date"], r["dir"], r["name"], r["how"], r["club"] or "")
        by[key(r)] = r
    d["moves"] = list(by.values())
    save(d)
    if bad:
        sys.exit(1)


def blocks(date: str) -> list[dict]:
    """마지막 면 맨 위 블록. 이적시장이 끝나면(window.end 다음 날부터) 빈 목록이라 면에 나오지 않는다."""
    if not DB.exists():
        return []
    d = load()
    if not d["window"]["start"] <= date <= d["window"]["end"]:
        return []
    fresh = (dt.date.fromisoformat(date) - dt.timedelta(days=1)).isoformat()
    groups = []
    for g, label in (("player", "선수"), ("coach", "감독·코치진")):
        side = {}
        for x in ("in", "out"):
            # 공식 발표는 그날까지 나온 것만, 계약이 끝나는 날은 앞날이어도 '예정'으로 보여 준다
            ms = [m for m in d["moves"] if m["group"] == g and m["dir"] == x and (m["basis"] == "계약" or m["date"] <= date)]
            side[x] = [{**{k: m[k] for k in ("name", "pos", "club", "how", "basis", "outlet", "url", "note")},
                        "date": f"{int(m['date'][5:7])}.{int(m['date'][8:10])}", "plan": m["date"] > date,
                        "fresh": m["basis"] == "오피셜" and m["date"] >= fresh} for m in ms]
        groups.append({"label": label, **side})
    return [{"type": "inout", "span": 12, "kicker": TAB, "title": d["window"]["name"], "groups": groups,
             "dek": "구단의 공식 발표와 계약 종료를 날짜순으로 적었다.",
             "caption": "임대나 계약이 끝나는 선수는 구단이 따로 발표하지 않는 일이 많아 계약이 끝나는 날로 적었다. 계약 만료는 재계약하지 않는다는 보도가 나온 선수만 넣었다. 매체 이름을 누르면 원문이 열린다."}]


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    p = sub.add_parser("set"); p.add_argument("--file", required=True)
    p = sub.add_parser("remove"); p.add_argument("--dir", required=True); p.add_argument("--name", required=True); p.add_argument("--why", required=True)
    p = sub.add_parser("window"); p.add_argument("--end", required=True)
    p = sub.add_parser("page"); p.add_argument("--date", required=True)
    a = ap.parse_args()
    d = load()
    if a.cmd == "list":
        for m in d["moves"]:
            print(m["date"], m["dir"], m["group"], m["name"], m["pos"], m["how"], m["club"] or "-", m["basis"], m["outlet"])
    elif a.cmd == "set":
        put(json.loads(Path(a.file).read_text(encoding="utf-8")))
    elif a.cmd == "remove":
        left = [m for m in d["moves"] if (m["dir"], m["name"]) != (a.dir, a.name)]
        if len(left) == len(d["moves"]):
            sys.exit("그런 줄이 없다")
        d["moves"] = left
        save(d)
        print("뺌:", a.dir, a.name, "·", a.why)
    elif a.cmd == "window":
        d["window"]["end"] = dt.date.fromisoformat(a.end).isoformat()
        save(d)
        print("이적시장 끝:", a.end)
    elif a.cmd == "page":
        print(json.dumps(blocks(a.date), ensure_ascii=False, indent=1))
    else:
        bad = [(m["name"], validate(m, d["window"])) for m in d["moves"] if validate(m, d["window"])]
        dup = len(d["moves"]) - len({key(m) for m in d["moves"]})
        for b in bad:
            print("문제:", *b)
        print(f"검사 {'실패' if bad or dup else '통과'}: {len(d['moves'])}줄, 문제 {len(bad)}, 중복 {dup}")
        if bad or dup:
            sys.exit(1)


if __name__ == "__main__":
    main()
