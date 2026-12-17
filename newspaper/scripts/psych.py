"""에버그린 '내 글로 보는 성향 테스트' 도우미(집 PC에서 실행).

신청 글에 달린 댓글을 읽어 신청자를 찾고, 신청자 본인의 2026년 작성글 목록을 모으고, 결과를 답글로 단다.
분석(결과 문장 쓰기)은 이 파일이 하지 않는다.

  applicants --doc 64919286              신청 댓글 목록(이미 답한 것은 state에 표시)
  collect --doc 64919286 --comment N     그 댓글 쓴 사람의 2026년 글 목록을 JSON으로 저장
  reply --doc 64919286 --comment N --file result.txt   답글 달기(한 번만)
  edit --doc N --comment A B …           이미 단 답글을 result_{번호}.txt 내용으로 고치기
  delete-comment --doc 64919286 --comment N            내 댓글 지우기(시험용)
  watch --doc N [--every 60]             새 신청이 오면 collect까지 해 두고 'NEW req_…json' 한 줄을 찍는다(멈출 때까지)

신청자 자료와 처리 기록은 %LOCALAPPDATA%\\JeonjuMorning\\psych\\ 에만 둔다(공개 저장소에 올리지 않는다).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import evergreen  # noqa: E402
from evergreen import BASE, Evergreen, EvergreenError, _text  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
HOME = Path(os.environ.get("PSYCH_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "JeonjuMorning" / "psych")
STATE = HOME / "state.json"
APPLY = re.compile(r"신청|심리\s*테스트|성향")
BOT_TITLES = re.compile(r"전주성 조간|벤투의 전북|JEONBUK MATCH|^\[특집\]")
YEAR = "26."


def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"done": {}}


def save_state(s: dict) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def connect() -> Evergreen:
    import post_local
    post_local.load_credentials()
    eg = Evergreen()
    eg.login()
    return eg


def comments(eg: Evergreen, doc: str) -> list[dict]:
    """글의 모든 댓글(쪽 넘김 포함). depth 0이 원댓글."""
    out, seen, cpage = [], set(), 1
    while cpage <= 50:
        page = eg.get(f"/free/{doc}", cpage=cpage) if cpage > 1 else eg.get(f"/free/{doc}")
        arts = re.findall(r'<article class="cmtu([^"]*)" id="comment_(\d+)">(.*?)</article>', page, re.S)
        new = 0
        for cls, srl, body in arts:
            if srl in seen:
                continue
            seen.add(srl)
            new += 1
            m = re.search(r'class="member_(\d+)"[^>]*>(.*?)</a>', body, re.S)
            c = re.search(r'<div class="comment_\d+_\d+[^"]*xe_content">(.*?)</div>', body, re.S)
            d = re.search(r'cmtu--depth(\d+)|cmtu--no_depth', cls)
            out.append({"comment": srl, "member": m.group(1) if m else None, "nick": _text(m.group(2)) if m else "",
                        "text": _text(c.group(1)) if c else "", "top": "no_depth" in cls or (d and d.group(1) in (None, "0"))})
        if not new or not re.search(rf"cpage={cpage + 1}\b", page):
            break
        cpage += 1
    return out


def collect(eg: Evergreen, nick: str, member: str, max_pages: int = 250) -> list[dict]:
    """그 회원의 자유게시판 작성글(작성 글 보기) 가운데 2026년 글만."""
    posts, pg = [], 1
    while pg <= max_pages:
        page = eg.get("/free", member_srl=member, page=pg)  # 회원 메뉴의 '작성 글 보기'와 같은 목록(예전 닉네임 글 포함)
        rows = [r for r in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S) if "ldtu-notice_text" not in r and "lu-title" in r]
        if not rows:
            break
        stop = False
        for r in rows:
            if f"member_{member}" not in r:
                continue
            t = re.search(r'href="/free/(\d+)\?[^"]*"[^>]*class="lu-title[^"]*"[^>]*>(.*?)</a>', r, re.S)
            d = re.search(r'<td class="ldtu-date[^>]*>(.*?)</td>', r, re.S)
            cat = re.search(r'class="lu-category"[^>]*>(.*?)</a>', r, re.S)
            cm = re.search(r'class="lu-comment">(\d+)<', r)
            tm = re.search(r'date-msover-time[^>]*>([\d:]+)<', r)
            ds = _text(d.group(1)) if d else ""
            date = re.search(r"(\d\d)\.(\d\d)\.(\d\d)\.", ds)
            if date and not ds.startswith(YEAR):
                stop = True
                break
            if not t:
                continue
            title = _text(t.group(2))
            if BOT_TITLES.search(title):
                continue
            posts.append({"srl": t.group(1), "title": title, "category": _text(cat.group(1)) if cat else "",
                          "date": f"20{date.group(1)}-{date.group(2)}-{date.group(3)}" if date else "최근",
                          "time": tm.group(1) if tm else "", "comments": int(cm.group(1)) if cm else 0})
        if stop:
            break
        pg += 1
        time.sleep(0.4)
    return posts


def insert_comment(eg: Evergreen, doc: str, parent: str | None, text: str, edit: str = "") -> str:
    """댓글을 쓴다. edit에 내 댓글 번호를 주면 새로 쓰지 않고 그 댓글을 고친다."""
    page = eg.get(f"/free/{doc}")
    token = eg._csrf(page)
    body = "".join(f"<p>{html.escape(line) or '&nbsp;'}</p>" for line in text.strip().split("\n"))
    data = {"module": "board", "act": "procBoardInsertComment", "mid": "free", "document_srl": doc,
            "comment_srl": edit, "content": body, "use_html": "Y", "_rx_csrf_token": token}
    if parent:
        data["parent_srl"] = parent
    r = eg.s.post(BASE + "/", data=data, headers={
        "Referer": f"{BASE}/free/{doc}", "X-CSRF-Token": token, "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json, text/javascript, */*; q=0.01"}, timeout=60)
    r.raise_for_status()
    res = r.json()
    if str(res.get("error", "0")) != "0":
        raise EvergreenError(f"댓글 쓰기 실패: {res.get('message')}")
    return str(res.get("comment_srl") or "")


def delete_comment(eg: Evergreen, doc: str, comment: str) -> None:
    page = eg.get(f"/free/{doc}")
    token = eg._csrf(page)
    r = eg.s.post(BASE + "/", data={"module": "board", "act": "procBoardDeleteComment", "mid": "free",
                                     "document_srl": doc, "comment_srl": comment, "_rx_csrf_token": token},
                  headers={"Referer": f"{BASE}/free/{doc}", "X-CSRF-Token": token, "X-Requested-With": "XMLHttpRequest",
                           "Accept": "application/json, text/javascript, */*; q=0.01"}, timeout=60)
    r.raise_for_status()
    res = r.json()
    if str(res.get("error", "0")) != "0":
        raise EvergreenError(f"댓글 삭제 실패: {res.get('message')}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("applicants"); s.add_argument("--doc", required=True)
    s = sub.add_parser("collect"); s.add_argument("--doc", required=True); s.add_argument("--comment", required=True)
    s = sub.add_parser("reply"); s.add_argument("--doc", required=True); s.add_argument("--comment", required=True); s.add_argument("--file", required=True)
    s = sub.add_parser("edit"); s.add_argument("--doc", required=True); s.add_argument("--comment", required=True, nargs="+", help="신청 댓글 번호. result_번호.txt 로 답글을 고친다")
    s = sub.add_parser("watch"); s.add_argument("--doc", required=True); s.add_argument("--every", type=int, default=60); s.add_argument("--any", action="store_true", help="말 상관없이 원댓글이면 모두 신청"); s.add_argument("--until", help="HH:MM 이 되면 멈춘다")
    s = sub.add_parser("delete-comment"); s.add_argument("--doc", required=True); s.add_argument("--comment", required=True)
    a = ap.parse_args()
    eg = connect()
    st = load_state()
    if a.cmd == "applicants":
        for c in comments(eg, a.doc):
            if c["top"] and APPLY.search(c["text"]):
                print(json.dumps(c | {"done": c["comment"] in st["done"]}, ensure_ascii=False))
    elif a.cmd == "collect":
        c = next((x for x in comments(eg, a.doc) if x["comment"] == a.comment), None)
        if not c:
            sys.exit("그 댓글이 없다")
        posts = collect(eg, c["nick"], c["member"])
        HOME.mkdir(parents=True, exist_ok=True)
        out = HOME / f"req_{a.comment}.json"
        out.write_text(json.dumps({"nick": c["nick"], "member": c["member"], "comment": c["comment"], "posts": posts},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{c['nick']}: 2026년 글 {len(posts)}개 → {out}")
    elif a.cmd == "reply":
        if a.comment in st["done"]:
            sys.exit(f"이미 답함: {st['done'][a.comment]}")
        text = Path(a.file).read_text(encoding="utf-8")
        srl = insert_comment(eg, a.doc, a.comment, text)
        st["done"][a.comment] = {"reply": srl, "member": (json.loads((HOME / f"req_{a.comment}.json").read_text(encoding="utf-8")).get("member") if (HOME / f"req_{a.comment}.json").exists() else None), "at": time.strftime("%Y-%m-%d %H:%M")}
        save_state(st)
        print(f"답글 달기 완료: {BASE}/free/{a.doc}#comment_{srl}")
    elif a.cmd == "edit":
        for cid in a.comment:
            rid = st["done"][cid]["reply"]
            insert_comment(eg, a.doc, cid, (HOME / f"result_{cid}.txt").read_text(encoding="utf-8"), edit=rid)
            print(f"답글 수정 완료: {BASE}/free/{a.doc}#comment_{rid}", flush=True)
            time.sleep(2)
    elif a.cmd == "watch":
        HOME.mkdir(parents=True, exist_ok=True)
        print(f"감시 시작: {BASE}/free/{a.doc} ({a.every}초마다)", flush=True)
        while True:
            if a.until and time.strftime("%H:%M") >= a.until:
                print(time.strftime("%H:%M:%S"), "STOP", a.until, flush=True)
                break
            try:
                st = load_state()
                for c in comments(eg, a.doc):
                    out = HOME / f"req_{c['comment']}.json"
                    if not c["top"] or not (a.any or APPLY.search(c["text"])) or c["comment"] in st["done"] or out.exists():
                        continue
                    if any(x.get("member") == c["member"] for x in st["done"].values()):
                        out.write_text(json.dumps({"nick": c["nick"], "member": c["member"], "comment": c["comment"], "repeat": True}, ensure_ascii=False), encoding="utf-8")
                    else:
                        posts = collect(eg, c["nick"], c["member"])
                        out.write_text(json.dumps({"nick": c["nick"], "member": c["member"], "comment": c["comment"], "posts": posts},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
                    print(time.strftime("%H:%M:%S"), "NEW", out.name, c["nick"], flush=True)
            except Exception as e:  # 한 번 실패해도 감시는 계속
                print(time.strftime("%H:%M:%S"), "ERROR", type(e).__name__, str(e)[:200], flush=True)
                try:
                    eg = connect()
                except Exception:
                    pass
            time.sleep(a.every)
    elif a.cmd == "delete-comment":
        delete_comment(eg, a.doc, a.comment)
        print("삭제 완료", a.comment)


if __name__ == "__main__":
    main()
