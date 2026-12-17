"""편집장(Claude 루틴)이 쓴 초고 JSON을 검사하고 발행 파일로 만든다.

- 블록 형식, span, 사진 키를 검사한다. 빠진 필드는 null로 채운다.
- 사실표(facts.json)에 어긋나는 표현, 출처와 맞지 않는 등급(공식/보도), 주제에 안 맞는 자료 사진을 막는다.
- 검수표(review.py가 만든 review.json)가 다 채워졌는지 본다. 검수가 안 끝난 초고는 발행하지 않는다.
- build_context.py가 계산한 기록(data)과 사용한 사진 정보(assets)를 붙여
  newspaper/issues/{no}.json 을 쓰고 issues/index.json 을 갱신한다. 검수 기록은 issues/checks/{no}.json 에 남긴다.

usage: python newspaper/scripts/finalize_issue.py --context ctx.json --draft draft.json --review review.json
       python newspaper/scripts/finalize_issue.py --context ctx.json --draft draft.json --check   (형식만 검사)
종료 코드 1 = 고쳐야 할 문제가 있음 (메시지를 보고 초고를 고친 뒤 다시 실행)
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
NP = ROOT / "newspaper"

BLOCK_TYPES = {"hero", "article", "photo", "cutout", "figs", "list", "timeline", "signal", "talk", "quiz", "table", "quote", "box", "bars", "chart", "index"}
BLOCK_FIELDS = ("type", "span", "rule_top", "variant", "kicker", "title", "dek", "byline", "paragraphs", "image", "caption", "big", "chart", "items", "profile")
ITEM_FIELDS = ("tag", "title", "text", "label", "date", "state", "source_name", "source_url", "value")
CHARTS = {"standings", "next", "form", "scoreboard", "goal_timeline", "shotmap", "compare"}
MATCH_CHARTS = {"scoreboard", "goal_timeline", "shotmap", "compare"}
BANNED = ["jeonbuk-lineup", "—"]


def recent_heroes(no: int, n: int = 3) -> set[str]:
    """직전 n개 호의 1면 사진 key."""
    out = set()
    for k in range(no - n, no):
        f = NP / "issues" / f"{k}.json"
        if k >= 1 and f.exists():
            blocks = json.loads(f.read_text(encoding="utf-8"))["pages"][0]["blocks"]
            if blocks and blocks[0].get("image"):
                out.add(blocks[0]["image"])
    return out


def fact_errors(issue: dict, ctx: dict, lib: dict, facts: dict) -> list[str]:
    """사실표에 어긋나는 표현, 등급과 안 맞는 출처, 주제에 안 맞는 자료 사진."""
    errs: list[str] = []
    for pi, page in enumerate(issue["pages"], 1):
        page_text = " ".join(str(page.get(k) or "") for k in ("tab", "teaser", "folio"))
        for bi, b in enumerate(page.get("blocks", []), 1):
            where = f"{pi}면 {bi}번째 블록({b.get('type')})"
            if not review.is_correction(b):  # 바로잡습니다는 틀렸던 표현을 인용할 수 있다
                text = json.dumps(b, ensure_ascii=False)
                for w in facts.get("wrong", []):
                    if (not w.get("until") or ctx["date"] <= w["until"]) and re.search(w["pattern"], text):
                        errs.append(f"{where}: 사실표와 다른 표현이 있습니다. {w['why']}")
            ban = (lib.get(b.get("image") or "") or {}).get("not_for") or []
            around = page_text + " " + " ".join(str(b.get(k) or "") for k in ("kicker", "title", "dek"))
            hit = [k for k in ban if k in around]
            if hit:
                errs.append(f"{where}: 사진 {b['image']!r}는 {'·'.join(hit)} 기사에 쓸 수 없습니다. {lib[b['image']].get('note', '')}")
            for it in b.get("items") or []:
                u, tag = it.get("source_url") or "", it.get("tag") or ""
                if tag == "공식" and not review.host_in(u, facts["official_hosts"]):
                    errs.append(f"{where}: '{(it.get('title') or '')[:20]}'의 tag '공식'은 구단·연맹·협회 페이지를 직접 출처로 달았을 때만 씁니다. 언론 기사면 '보도'로 바꾸세요")
                if tag in ("공식", "보도") and review.host_in(u, facts["community_hosts"]):
                    errs.append(f"{where}: '{(it.get('title') or '')[:20]}'의 출처가 커뮤니티·위키입니다. tag를 '설'로 바꾸거나 기사 출처를 다세요")
    return errs


def series_filler(issue: dict, ss: dict) -> list[str]:
    """시즌결산에서 매일 되풀이되는 빈 문장: 지난 선수 이름 나열, 소식 없는 '거취는 구단 발표를 기다린다'."""
    order = json.loads((NP / "season_review.json").read_text(encoding="utf-8"))["order"]
    past = [o["name"] for o in order[:ss["seq"] - 1]]
    errs: list[str] = []

    def walk(o) -> None:
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            for sent in re.split(r"(?<=[.?!])\s+", o):
                if "에 이어" in sent and sum(n in sent for n in past) >= 2:
                    errs.append(f"지난 선수 이름을 늘어놓지 않습니다. 어제 정답만 쓰세요: {sent!r}")
                if re.search(r"거취.{0,30}기다린다|구단 발표가 나오(면|는 대로).{0,12}전한다", sent):
                    errs.append(f"소식이 없으면 거취를 쓰지 않습니다(있으면 보도·공식 내용을 쓰세요): {sent!r}")

    walk(issue)
    return errs


def check(issue: dict, ctx: dict, lib: dict) -> list[str]:
    errs: list[str] = []
    for k in ("headline", "summary", "strip", "pages"):
        if k not in issue:
            errs.append(f"issue.{k} 없음")
    if errs:
        return errs
    if len(issue["headline"]) > 40:
        errs.append(f"headline이 너무 깁니다({len(issue['headline'])}자, 40자 이내)")
    live = bool(ctx.get("live"))  # 경기 중 정리 글(전반·후반 총정리). newspaper/LIVE.md
    lo, hi = (2, 4) if live else (4, 8)
    if not lo <= len(issue["pages"]) <= hi:
        errs.append(f"면 수 {len(issue['pages'])} ({lo}~{hi}면)")
    text = json.dumps(issue, ensure_ascii=False)
    for w in BANNED:
        if w in text:
            errs.append(f"쓰면 안 되는 표현이 있습니다: {w!r}")
    known = set(lib) | set(ctx["assets"])
    has_last = bool(ctx["data"].get("last"))
    for pi, page in enumerate(issue["pages"], 1):
        for k in ("tab", "teaser", "folio", "blocks"):
            if k not in page:
                errs.append(f"{pi}면: {k} 없음")
        photos = 0
        for bi, b in enumerate(page.get("blocks", []), 1):
            where = f"{pi}면 {bi}번째 블록({b.get('type')})"
            if b.get("type") not in BLOCK_TYPES:
                errs.append(f"{where}: 알 수 없는 type")
            if b.get("span", 12) not in (12, 8, 7, 6, 5, 4):
                errs.append(f"{where}: span은 12/8/7/6/5/4")
            img = b.get("image")
            if img:
                if img not in known:
                    errs.append(f"{where}: 사진 키 {img!r}가 목록에 없습니다")
                else:
                    photos += 1
            if b.get("type") in ("hero", "photo", "cutout") and not img:
                errs.append(f"{where}: image가 필요합니다")
            if b.get("type") == "chart":
                if b.get("chart") not in CHARTS:
                    errs.append(f"{where}: chart는 {sorted(CHARTS)} 중 하나")
                elif b["chart"] in MATCH_CHARTS and not has_last:
                    errs.append(f"{where}: 지난 경기 기록이 없어 {b['chart']}를 쓸 수 없습니다")
                elif (b["chart"] in MATCH_CHARTS - {"scoreboard"} and (ctx["data"].get("last") or {}).get("partial")
                      and not (b["chart"] == "compare" and (ctx["data"].get("last") or {}).get("compare"))):
                    errs.append(f"{where}: 어제 경기의 부가기록이 아직 없어 {b['chart']}를 쓸 수 없습니다(scoreboard만 가능). "
                                "득점자와 장면은 공식 기록과 기사로 확인해 글로 씁니다")
            for it in b.get("items") or []:
                u = it.get("source_url")
                if u and not re.match(r"^https?://", u):
                    errs.append(f"{where}: source_url이 주소 형식이 아닙니다: {u}")
        if photos == 0 and pi < len(issue["pages"]):  # 마지막 인앤아웃 면은 사진 없이도 된다
            errs.append(f"{pi}면: 사진이 없습니다(면마다 1개 이상)")
    # 경기 다음 날: 기록에서 찾은 데뷔·첫 골·복귀 선수는 반드시 기사로 다룬다(이름만 스쳐 지나가면 안 된다)
    for n in ctx.get("notables", []):
        mentioned = sum(1 for page in issue["pages"] for b in page.get("blocks", [])
                        if n["name"] in json.dumps(b, ensure_ascii=False))
        has_story = any(n["name"] in (b.get("title") or "") or (b.get("type") == "cutout" and n["player_id"] in (b.get("image") or ""))
                        for page in issue["pages"] for b in page.get("blocks", []))
        if not has_story:
            errs.append(f"{n['name']}({n['kind']})를 다룬 기사가 없습니다. 제목에 이름이 들어간 기사나 사진(cutout)으로 비중 있게 써 주세요(지금 언급 {mentioned}곳)")
    # 2026 시즌결산 연재: 그날의 선수 면(사진 포함)과 내일의 선수 힌트가 있어야 한다. 제목 머리는 게시할 때 붙는다.
    ss = ctx.get("season_series")
    if ss and not live:
        pkey = f"player:{ss['player_id']}"
        blocks = [b for page in issue["pages"] for b in page.get("blocks", [])]
        errs += series_filler(issue, ss)
        if not any(page.get("tab", "").startswith("시즌결산") for page in issue["pages"]):
            errs.append(f"시즌결산 {ss['seq']}/{ss['total']} {ss['player']} 면이 없습니다(tab을 '시즌결산'으로 시작)")
        if not any(b.get("image") == pkey for b in blocks):
            errs.append(f"시즌결산 면에 {ss['player']} 사진({pkey})이 없습니다")
        if ss.get("next") and not any(b.get("type") == "quiz" and "내일의 선수" in (b.get("title") or "") for b in blocks):
            errs.append(f"'내일의 선수 {ss['next']['seq']}/{ss['total']}' 힌트 quiz가 없습니다")
        if "시즌결산" in issue["headline"] or ss["player"] in issue["headline"]:
            errs.append("headline에는 '시즌결산 1/32 이름'을 넣지 않습니다(게시할 때 자동으로 붙습니다). 그 선수의 이야기 한 줄만 쓰세요")
        for b in blocks:
            for x in b.get("profile") or []:
                if set(x) - {"label", "value"}:
                    errs.append("hero profile 항목은 label, value만 씁니다")
    if "루머 데스크" in text:
        errs.append("마지막 면 이름은 '인앤아웃'입니다('루머 데스크'가 아니다)")
    if "루머 등급표" in text:
        errs.append("등급표 제목은 '오늘의 이야기 등급표'로 씁니다(공식·보도·설·바람이 함께 있어 '루머 등급표'가 아니다)")
    first = issue["pages"][0].get("blocks", []) if issue["pages"] else []
    if not first or first[0].get("type") != "hero":
        errs.append("1면 첫 블록은 hero여야 합니다")
    else:
        recent = set() if live else recent_heroes(ctx["no"])
        if first[0].get("image") in recent:
            errs.append(f"1면 사진 {first[0].get('image')!r}는 최근 3호에서 이미 썼습니다. 오늘 주제에 맞는 다른 사진을 고르세요"
                        f"(선수 이야기면 library.json people의 경기 사진이나 player: 사진)")
    return errs + fact_errors(issue, ctx, lib, review.load_facts())


def normalize(issue: dict) -> None:
    for page in issue["pages"]:
        for b in page["blocks"]:
            for f in BLOCK_FIELDS:
                b.setdefault(f, None)
            b["span"] = b["span"] or 12
            b["rule_top"] = bool(b["rule_top"])
            for it in b["items"] or []:
                for f in ITEM_FIELDS:
                    it.setdefault(f, None)


INOUT_TAB = "인앤아웃"


def rumor_page(issue: dict, date: str) -> None:
    """마지막 면을 '인앤아웃'으로 만든다. 공식 발표된 IN/OUT은 transfers.json에서, 어제·오늘 새로 나온 루머는 rumors.json에서 바로 만들고,
    초고 마지막 면의 커뮤니티 온도(talk)·퀴즈(quiz)·출처 모음(box)은 그 아래에 둔다. 검수 뒤에 붙이므로 검수표에는 들어가지 않는다."""
    import rumor_db
    import transfer_db
    last = issue["pages"][-1]
    talk = [b for b in last["blocks"] if b.get("type") == "talk"][:1]
    quiz = [b for b in last["blocks"] if b.get("type") == "quiz"][:1]
    boxes = [b for b in last["blocks"] if b.get("type") == "box" and b.get("kicker") != INOUT_TAB]
    tail = []
    if talk and quiz:
        talk[0]["span"], quiz[0]["span"] = 7, 5
    elif talk or quiz:
        (talk or quiz)[0]["span"] = 12
    for b in talk + quiz + boxes:
        b["rule_top"] = True
        tail.append(b)
    last["tab"] = INOUT_TAB
    last["teaser"] = "이번 겨울 들어온 사람, 나간 사람"
    last["folio"] = "인앤아웃 · 이번 겨울 이적시장"
    last["blocks"] = transfer_db.blocks(date) + rumor_db.page_blocks(date) + tail


def finalize(ctx: dict, issue: dict, lib: dict, rows: list[dict]) -> Path:
    if ctx.get("live"):
        return finalize_live(ctx, issue, lib, rows)
    checks = NP / "issues" / "checks"
    checks.mkdir(exist_ok=True)
    (checks / f"{ctx['no']}.json").write_text(json.dumps({"no": ctx["no"], "date": ctx["date"], "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    used = {}
    for page in issue["pages"]:
        for b in page["blocks"]:
            if b.get("image") and b["image"] not in lib:
                used[b["image"]] = ctx["assets"][b["image"]]
    data = copy.deepcopy(ctx["data"])
    if data.get("last"):
        data["last"].pop("lineup", None)
        data["last"].pop("players", None)
        data["last"]["shots"] = [s[:6] for s in data["last"].get("shots", [])]
    out = {"no": ctx["no"], "date": ctx["date"], "matchday_after": ctx["matchday_after"], **issue, "assets": used, "data": data}
    ss = ctx.get("season_series")
    if ss:
        # 뷰어가 시즌결산 디자인(어두운 지면, 1/32 띠)을 쓰고, 게시 스크립트가 제목에 '시즌결산 1/32 이름'을 붙인다
        first = issue["pages"][0]["blocks"][0] if issue["pages"] and issue["pages"][0].get("blocks") else {}
        out["series"] = {"kind": "season", "seq": ss["seq"], "n": ss["n"], "total": ss["total"], "player": ss["player"], "player_id": ss["player_id"],
                         "lead": first.get("image") == f"player:{ss['player_id']}"}
    path = NP / "issues" / f"{ctx['no']}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    idx_path = NP / "issues" / "index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"issues": []}
    idx["issues"] = [i for i in idx["issues"] if str(i["no"]) != str(ctx["no"])] + [{"no": ctx["no"], "date": ctx["date"], "headline": issue["headline"]}]
    # 특별호("4-1")가 섞여 있어도 4 → 4-1 → 5 순서가 되게
    idx["issues"].sort(key=lambda i: tuple(int(x) for x in str(i["no"]).split("-")))
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def finalize_live(ctx: dict, issue: dict, lib: dict, rows: list[dict]) -> Path:
    """경기 중 정리 글: newspaper/live/{경기}-{half|full}.json 과 live/index.json. 집 PC가 index를 보고 에버그린에 올린다."""
    lv, d = ctx["live"], NP / "live"
    (d / "checks").mkdir(parents=True, exist_ok=True)
    key = lv["key"]
    (d / "checks" / f"{key}.json").write_text(json.dumps({"key": key, "date": ctx["date"], "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    used = {b["image"]: ctx["assets"][b["image"]] for page in issue["pages"] for b in page["blocks"] if b.get("image") and b["image"] not in lib}
    data = copy.deepcopy(ctx["data"])
    out = {"no": key, "live": key, "date": ctx["date"], "matchday_after": False, **issue, "assets": used, "data": data}
    path = d / f"{key}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    last = data["last"]
    word = "전반 총정리" if lv["phase"] == "half" else "후반 총정리"
    title = f"[JEONBUK MATCH {'HALF TIME' if lv['phase'] == 'half' else 'FULL TIME'}] 하나은행 K리그1 {last['round']}라운드 · {last['home']} vs {last['away']} {word}"
    ip = d / "index.json"
    idx = json.loads(ip.read_text(encoding="utf-8")) if ip.exists() else {"posts": []}
    idx["posts"] = [p for p in idx["posts"] if p["key"] != key] + [{
        "key": key, "game_id": last["game_id"], "phase": lv["phase"], "date": ctx["date"], "title": title,
        "headline": issue["headline"], "summary": issue.get("summary", ""), "made_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")}]
    ip.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--context", required=True)
    ap.add_argument("--draft", required=True)
    ap.add_argument("--review", help="review.py로 만들고 검수자가 채운 검수표. 발행하려면 필수")
    ap.add_argument("--check", action="store_true", help="검사만 하고 저장하지 않는다")
    args = ap.parse_args()
    ctx = json.loads(Path(args.context).read_text(encoding="utf-8"))
    try:
        issue = json.loads(Path(args.draft).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"초고 JSON 문법 오류: {e}")
    lib = json.loads((NP / "img" / "library.json").read_text(encoding="utf-8"))["images"]
    errs = check(issue, ctx, lib)
    need, rows = [], []
    if not errs and (args.review or not args.check):
        if not args.review or not Path(args.review).exists():
            errs.append("검수표가 없습니다. python newspaper/scripts/review.py --context … --draft … --out /tmp/review.json 으로 만들고, "
                        "EDITOR.md '검수'대로 채운 뒤 --review 로 넘기세요")
        else:
            need = review.units(issue, lib, ctx.get("assets", {}))
            rows = json.loads(Path(args.review).read_text(encoding="utf-8")).get("rows", [])
            errs += review.check_rows(need, rows, review.load_facts())
    if errs:
        print("고칠 것:\n- " + "\n- ".join(errs))
        sys.exit(1)
    if need:
        print(review.summary(need, rows))
    if not ctx.get("live"):
        rumor_page(issue, ctx["date"])
    normalize(issue)
    if args.check:
        print("검사 통과" + ("" if args.review else " (형식만 봤습니다. 발행하려면 검수표가 필요합니다)"))
        return
    keep = {n["id"] for n in need}
    path = finalize(ctx, issue, lib, [r for r in rows if r.get("id") in keep])
    print(f"완성: {path.relative_to(ROOT)} · {ctx['no']} · {issue['headline']} · {len(issue['pages'])}면")


if __name__ == "__main__":
    main()
