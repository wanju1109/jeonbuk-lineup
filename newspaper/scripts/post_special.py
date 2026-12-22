"""특집(예: 벤투의 전북)을 에버그린 자유게시판에 iframe 글로 올린다. 집 PC에서 실행한다.

특집은 조간과 따로 newspaper/special/{id}.json 에 있고, 뷰어 주소는 ?sp={id} 이다.
- 글 제목은 JSON의 post_title 을 그대로 쓴다. 예: "[특집] 벤투의 전북 1/11 - 센터백"
- --due: publish_date 가 오늘인 특집 가운데 아직 안 올린 것을 올린다(작업 스케줄러 07:30).
  Pages에 아직 안 올라왔으면 최대 3시간 기다린다.
- 한 번 올린 특집은 다시 올리지 않는다(newspaper/special/posted.json + 게시판 제목 확인).
- 계정은 윈도우 자격 증명 관리자(keyring)에서 읽는다(post_local.py와 같음).

- --update: 이미 올린 특집 글의 본문을 지금 형식으로 고친다(제목·주소는 그대로).

usage: python newspaper/scripts/post_special.py (--id bento-1 [--update] | --due) [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent))
from evergreen import CATEGORIES, Evergreen, EvergreenError  # noqa: E402
from post_local import load_credentials, log  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPECIAL = ROOT / "newspaper" / "special"
POSTED = SPECIAL / "posted.json"
PAGES = "https://wanju1109.github.io/jeonbuk-lineup/newspaper/"
IFRAME_HEIGHT = 1500


def fit_height(heights: dict) -> str:
    """폭별 높이표(special.heights)를 CSS 식으로 바꾼다. 글 안의 iframe이 폭에 맞는 전체 높이를 갖게 해
    안쪽 스크롤 없이 게시판 스크롤 하나로 읽게 한다. 게시판에는 스크립트를 쓸 수 없어서 컨테이너 폭 단위(cqw)와
    clamp()로 계단 함수를 만든다: 폭이 W를 넘으면 D만큼 더하거나 뺀다."""
    pts = sorted((int(w), int(h)) for w, h in heights.items())
    bands = [(pts[i][0], max(pts[i][1], pts[i + 1][1]) + 80) for i in range(len(pts) - 1)]  # (시작 폭, 그 구간 최대 높이 + 여유)
    bands.append((pts[-1][0], pts[-1][1] + 80))
    merged = [list(bands[0])]
    for w, h in bands[1:]:
        if abs(h - merged[-1][1]) < 200:
            merged[-1][1] = max(merged[-1][1], h)
        else:
            merged.append([w, h])
    # 높이를 올려 합친 구간 때문에 생긴 차이를 다시 계산
    expr = f"{merged[0][1]}px"
    for (w, h), (_, prev) in zip(merged[1:], merged):
        d = h - prev
        expr += f" {'+' if d > 0 else '-'} clamp(0px, (100cqw - {w}px) * 9999, {abs(d)}px)"
    return f"calc({expr})"


def body_html(sp: dict, url: str, summary: str) -> str:
    # 뷰어를 고친 뒤에도 브라우저가 예전 화면을 붙잡지 않도록 글을 쓸(고칠) 때마다 주소를 바꾼다
    url += f"&v={dt.datetime.now():%Y%m%d%H%M}"
    u = html.escape(url, quote=True)
    full = html.escape(url + "&all=1", quote=True)  # 새 창: 면 나눔 없이 처음부터 끝까지
    # label이 있으면 연재(1/11…) 밖의 특별호다
    kind = sp.get("kind", "특집")
    label = f"{kind} {sp['name']} {sp['label']} · {sp['part']}" if sp.get('label') else f"{kind} {sp['name']} {sp['seq']}/{sp['total']} · {sp['part']}"
    if sp.get("heights"):
        # 한 번에 보기를 기본으로 하고, 폭에 맞는 전체 높이로 펼친다(안쪽 스크롤 없음).
        # cqw를 모르는 옛 브라우저는 앞의 height(고정 높이, 안쪽 스크롤)를 쓴다
        return (
            f'<p><b>{html.escape(label)}</b>{" · " + html.escape(summary) if summary else ""}</p>'
            f'<p><a href="{full}" target="_blank">새창에서 보기</a></p>'
            '<div style="width:100%;max-width:1100px;margin:0 auto;box-sizing:border-box;container-type:inline-size;">'
            f'<iframe src="{full}" title="{html.escape(label, quote=True)}" width="100%" height="{IFRAME_HEIGHT}" '
            f'style="width:100%;height:{IFRAME_HEIGHT}px;height:{fit_height(sp["heights"])};border:0;border-radius:12px;background:#0b130e;display:block;" '
            'loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div>'
        )
    return (
        f'<p><b>{html.escape(label)}</b>{" · " + html.escape(summary) if summary else ""}</p>'
        f'<p><a href="{full}" target="_blank">새창에서 보기</a></p>'
        '<div style="width:100%;max-width:1100px;margin:0 auto;box-sizing:border-box;">'
        f'<iframe src="{u}" title="{html.escape(label, quote=True)}" width="100%" height="{IFRAME_HEIGHT}" '
        f'style="width:100%;max-width:1100px;height:{IFRAME_HEIGHT}px;border:0;border-radius:12px;overflow:hidden;background:#0b130e;display:block;" '
        'loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div>'
    )


def online(sid: str) -> bool:
    try:
        r = requests.get(f"{PAGES}special/{sid}.json", params={"t": int(time.time())}, timeout=20)
        return r.ok and r.json().get("no") == sid
    except (requests.RequestException, ValueError):
        return False


def update_one(sid: str, dry_run: bool) -> None:
    """이미 올린 특집 글의 본문만 다시 쓴다."""
    posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else {}
    if sid not in posted:
        raise SystemExit(f"특집 {sid}는 아직 올리지 않았습니다")
    srl = posted[sid].rstrip("/").rsplit("/", 1)[-1]
    issue = json.loads((SPECIAL / f"{sid}.json").read_text(encoding="utf-8"))
    cat = int(os.environ.get("EVERGREEN_CATEGORY") or CATEGORIES[issue["special"].get("category") or "칼럼/분석"])  # special.category: 말머리 이름
    eg = Evergreen()
    try:
        if not eg.login():
            raise SystemExit("에버그린 계정이 없습니다")
        result = eg.post(issue["post_title"], body_html(issue["special"], f"{PAGES}?sp={sid}", issue.get("summary", "")), cat, dry_run=dry_run, document_srl=srl)
    except EvergreenError as e:
        raise SystemExit(str(e))
    log(f"특집 {sid} 본문 수정 · {result}")


def post_one(sid: str, dry_run: bool) -> str | None:
    posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else {}
    if sid in posted and not dry_run:
        log(f"특집 {sid}는 이미 올렸음: {posted[sid]}")
        return None
    issue = json.loads((SPECIAL / f"{sid}.json").read_text(encoding="utf-8"))
    sp, title = issue["special"], issue["post_title"]
    cat = int(os.environ.get("EVERGREEN_CATEGORY") or CATEGORIES[issue["special"].get("category") or "칼럼/분석"])  # special.category: 말머리 이름
    url = f"{PAGES}?sp={sid}"
    eg = Evergreen()
    try:
        if not eg.login():
            raise SystemExit("에버그린 계정이 없습니다")
        dup = next((p for p in eg.list_posts(cat) + eg.list_posts() if p.title.strip() == title), None)
        if dup:
            log(f"이미 게시판에 있음: {dup.url}")
            result = dup.url
        else:
            result = eg.post(title, body_html(sp, url, issue.get("summary", "")), cat, dry_run=dry_run)
    except EvergreenError as e:
        raise SystemExit(str(e))
    log(f"특집 {sid} · {title} · 말머리 {cat} · {result}")
    if dry_run:
        return None
    posted[sid] = result
    POSTED.write_text(json.dumps(posted, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    git = ["git", "-C", str(ROOT)]
    subprocess.run(git + ["add", str(POSTED)], check=False)
    if subprocess.run(git + ["commit", "-q", "-m", f"chore(newspaper): 특집 {sid} 에버그린 게시 기록"], check=False).returncode == 0:
        subprocess.run(git + ["pull", "-q", "--rebase"], check=False)
        subprocess.run(git + ["push", "-q"], check=False)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--id", help="특집 id (special/{id}.json)")
    g.add_argument("--due", action="store_true", help="오늘 publish_date 인 특집을 올린다")
    ap.add_argument("--update", action="store_true", help="--id 와 함께: 이미 올린 글의 본문을 고친다")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--wait-hours", type=float, default=3)
    args = ap.parse_args()

    subprocess.run(["git", "-C", str(ROOT), "pull", "-q", "--ff-only"], check=False)
    if args.update:
        if not args.id:
            raise SystemExit("--update 는 --id 와 함께 씁니다")
        load_credentials()
        update_one(args.id, args.dry_run)
        return
    if args.id:
        ids = [args.id]
    else:
        today = dt.date.today().isoformat()
        posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else {}
        ids = []
        deadline = time.time() + args.wait_hours * 3600
        while True:
            for f in sorted(SPECIAL.glob("*.json")):
                if f.name == "posted.json":
                    continue
                d = json.loads(f.read_text(encoding="utf-8"))
                if d.get("publish_date") == today and d["no"] not in posted and d["no"] not in ids:
                    ids.append(d["no"])
            # 연재 중(어제나 그제 특집이 있었음)일 때만 오늘 파일을 기다린다
            recent = {(dt.date.today() - dt.timedelta(days=k)).isoformat() for k in (1, 2)}
            ongoing = any(json.loads(f.read_text(encoding="utf-8")).get("publish_date") in recent for f in SPECIAL.glob("*-*.json"))
            ser = SPECIAL / "series.json"
            expected = [e["file"][:-5] for e in json.loads(ser.read_text(encoding="utf-8")).get("episodes", []) if e.get("publish_date") == today] if ser.exists() else []
            missing = [x for x in expected if x not in ids and x not in posted]
            if (ids and not missing) or not ongoing or time.time() > deadline:
                break
            log("오늘 올릴 특집 파일 대기 중…")
            time.sleep(300)
            subprocess.run(["git", "-C", str(ROOT), "pull", "-q", "--ff-only"], check=False)
        if not ids:
            log(f"{today} 올릴 특집 없음")
            return
    load_credentials()
    for sid in ids:
        deadline = time.time() + args.wait_hours * 3600
        while not online(sid):
            if time.time() > deadline:
                log(f"특집 {sid}가 Pages에 올라오지 않아 그만둠")
                sys.exit(1)
            log(f"특집 {sid} Pages 반영 대기 중…")
            time.sleep(120)
        post_one(sid, args.dry_run)


if __name__ == "__main__":
    main()
