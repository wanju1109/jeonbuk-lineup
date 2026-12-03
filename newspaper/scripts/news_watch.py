"""'단독'·'벤투' 전북 기사가 네이버 뉴스에 나오면 에버그린 자유-기사 탭에 올린다. 집 PC 작업 스케줄러가 5분마다 실행한다.

- 찾기: 네이버 검색 API(뉴스). 제목에 '단독' 또는 '벤투'가 있고, 제목이나 요약에 '전북'이 있는 기사. 나온 지 3시간 안.
- 글: 제목 = 기사 제목 그대로. 본문 = 기사 링크, 링크 미리보기 카드(에버그린 편집기가 만드는 것과 같은 모양), 기사 요약문(완결된 문장까지).
- 올리기 전: 같은 기사(제목이 같은 글)가 이미 있으면 올리지 않는다. 벤투 기사는 24시간 안에 제목에 '벤투'가 들어간 기사 탭 글이 있으면 올리지 않는다.
- 올린 뒤: 같은 기사가 내 글보다 먼저 올라와 있었으면 내 글을 지운다.
- 올리고 남으면 저장소 news/alerts.json에 기록해 push한다. 그 push로 클라우드 루틴이 깨어나 클로드 앱 알림을 보낸다.
- 네이버 검색 API 키는 윈도우 자격 증명 관리자에서 읽는다. 처음 한 번:
    python -m keyring set jeonju-morning NAVER_CLIENT_ID
    python -m keyring set jeonju-morning NAVER_CLIENT_SECRET

usage: python newspaper/scripts/news_watch.py [--dry-run] [--max-age-hours 3]
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

if sys.stdout is None:  # 작업 스케줄러(pythonw)에는 콘솔이 없다
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import requests  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from evergreen import BASE, CATEGORIES, Evergreen, EvergreenError  # noqa: E402
from post_local import LOG, apply_backspaces, load_credentials  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
STATE = LOG.with_name("news_posted.json")
NEWS_LOG = LOG.with_name("news.log")
KST = dt.timezone(dt.timedelta(hours=9))
CAT = CATEGORIES["기사"]  # 자유 - 기사
QUERIES = ["전북 단독", "전북 벤투", "전북현대 단독", "전북현대 벤투"]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def log(msg: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line)
    with NEWS_LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def naver_keys() -> tuple[str, str]:
    cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    if cid and sec:
        return cid, sec
    import keyring

    cid = apply_backspaces(keyring.get_password("jeonju-morning", "NAVER_CLIENT_ID") or "")
    sec = apply_backspaces(keyring.get_password("jeonju-morning", "NAVER_CLIENT_SECRET") or "")
    if not cid or not sec:
        sys.exit("자격 증명 관리자에 네이버 검색 API 키가 없습니다: python -m keyring set jeonju-morning NAVER_CLIENT_ID (SECRET도)")
    return cid, sec


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def norm(title: str) -> str:
    """제목 비교용: 괄호 머리말([단독] 등)·문장부호·공백을 뺀다."""
    t = re.sub(r"^\s*[\[［(【<〈]\s*[^\]］)】>〉]{1,8}[\]］)】>〉]\s*", "", clean(title))
    return re.sub(r"[^0-9A-Za-z가-힣]", "", t)


def search(cid: str, sec: str) -> list[dict]:
    out, seen = [], set()
    for q in QUERIES:
        r = requests.get("https://openapi.naver.com/v1/search/news.json", params={"query": q, "display": 50, "sort": "date"},
                         headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec}, timeout=20)
        r.raise_for_status()
        for it in r.json().get("items", []):
            link = it.get("link") or it.get("originallink")
            if link in seen:
                continue
            seen.add(link)
            out.append({"title": clean(it["title"]), "desc": clean(it.get("description")), "link": link,
                        "origin": it.get("originallink") or link, "pub": email.utils.parsedate_to_datetime(it["pubDate"])})
    return out


def wanted(a: dict) -> str | None:
    """올릴 기사면 그 이유('단독' 또는 '벤투'), 아니면 None."""
    if "전북" not in a["title"] + a["desc"]:
        return None
    if "벤투" in a["title"]:
        return "벤투"
    if "단독" in a["title"]:
        return "단독"
    return None


def og(url: str) -> dict:
    page = requests.get(url, headers={"User-Agent": UA}, timeout=20).text
    meta = {k: html.unescape(v) for k, v in re.findall(r'<meta\s+property="og:([a-z:_]+)"\s+content="([^"]*)"', page)}
    return meta


def lead(desc: str) -> str:
    """요약문에서 완결된 문장까지만(끝이 잘린 문장은 뺀다)."""
    desc = clean(desc)
    ends = [m.end() for m in re.finditer(r"(?:다|요|음|함)\.(?=\s|$)|[.!?…](?=\s|$)", desc)]
    return desc[:ends[-1]].strip() if ends else desc


def card(url: str, title: str, image: str, host: str) -> str:
    """에버그린 편집기가 링크를 붙였을 때 만드는 미리보기 카드와 같은 모양."""
    u, t, h = html.escape(url, quote=True), html.escape(title), html.escape(host)
    img = (f'<div class="bl-float-left"><a href="{u}" class="bl-link" target="_blank" rel="nofollow noreferrer noopener">'
           f'<span class="bl-link-image" style="background-image:url(&quot;{html.escape(image, quote=True)}&quot;);"> </span></a></div>') if image else ""
    return (f'<div class="bl-url-card bl-box_shadow">{img}'
            f'<a href="{u}" class="bl-view-ct" target="_blank" rel="nofollow noreferrer noopener"><span>'
            f'<span class="bl-link-title">{t}</span><span class="bl-link-url"><span class="normalfont">{h}</span></span>'
            f'<span class="bl-link-description"> </span></span></a><span class="bl-clear-both"> </span></div>')


def body(a: dict, meta: dict) -> str:
    url = a["link"]
    host = re.sub(r"^https?://([^/]+).*$", r"\1", url)
    text = lead(meta.get("description") or a["desc"])
    return (f'<p>{html.escape(url)}</p>'
            + card(url, meta.get("title") or a["title"], meta.get("image", ""), host)
            + f"<p>{html.escape(text)}</p>")


def age_hours(when: str, now: dt.datetime) -> float:
    """게시판 목록의 시각 표시('3 분 전', '2 시간 전', '26.12.02.')를 시간 단위로."""
    w = when.replace(" ", "")
    if m := re.match(r"(\d+)초전", w):
        return 0
    if m := re.match(r"(\d+)분전", w):
        return int(m.group(1)) / 60
    if m := re.match(r"(\d+)시간전", w):
        return int(m.group(1))
    if m := re.match(r"(\d{2})\.(\d{2})\.(\d{2})", w):
        d = dt.datetime(2000 + int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=KST)
        return (now - d).total_seconds() / 3600
    return 999


def board(eg: Evergreen) -> list:
    """자유게시판 전체와 기사 탭 앞쪽 두 쪽. 공지는 뺀다."""
    posts = {}
    for cat in (None, CAT):
        for page in (1, 2):
            for p in eg.list_posts(cat, page):
                if p.category != "공지":
                    posts[p.url] = p
    return list(posts.values())


def srl(url: str) -> int:
    m = re.search(r"/(\d+)$", url)
    return int(m.group(1)) if m else 0


def record_alert(a: dict, url: str, deleted: bool) -> None:
    """저장소 news/alerts.json에 남기고 push한다. 이 push가 클로드 앱 알림 루틴을 깨운다."""
    git = ["git", "-C", str(ROOT)]
    run = lambda *x: subprocess.run(git + list(x), capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)  # noqa: E731
    run("pull", "-q", "--ff-only")
    p = ROOT / "news" / "alerts.json"
    p.parent.mkdir(exist_ok=True)
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"alerts": []}
    data["alerts"] = (data["alerts"] + [{"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "title": a["title"],
                                         "article": a["link"], "post": url, "deleted": deleted}])[-50:]
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    run("add", str(p))
    if run("commit", "-q", "-m", f"chore(news): 에버그린 기사 게시 {a['title'][:40]}").returncode == 0:
        run("pull", "-q", "--rebase")
        r = run("push", "-q")
        if r.returncode != 0:
            log(f"알림 기록 push 실패: {(r.stdout + r.stderr).strip()[:200]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="찾고 거르기까지만 하고 올리지 않는다")
    ap.add_argument("--max-age-hours", type=float, default=3)
    args = ap.parse_args()
    now = dt.datetime.now(KST)
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    cid, sec = naver_keys()
    try:
        found = search(cid, sec)
    except requests.RequestException as e:
        log(f"네이버 검색 실패: {e}")
        sys.exit(1)
    cands = []
    for a in sorted(found, key=lambda x: x["pub"]):
        why = wanted(a)
        if why and (now - a["pub"]).total_seconds() <= args.max_age_hours * 3600 and a["link"] not in state and norm(a["title"]) not in state.values():
            cands.append((why, a))
    if not cands:
        return
    if not args.dry_run:
        load_credentials()
    eg = Evergreen()
    try:
        if not args.dry_run:
            eg.login()
        for why, a in cands:
            key = norm(a["title"])
            posts = board(eg)
            same = [p for p in posts if norm(p.title) == key]
            if same:
                log(f"이미 게시판에 있음, 건너뜀: {a['title']} ({same[0].url})")
                state[a["link"]] = key
                continue
            if why == "벤투":
                recent = [p for p in posts if "벤투" in p.title and p.category in ("기사", "자유 - 기사") and age_hours(p.when, now) <= 24]
                if recent:
                    log(f"24시간 안에 벤투 기사 글이 있어 건너뜀: {a['title']} (있는 글: {recent[0].title})")
                    state[a["link"]] = key
                    continue
            meta = og(a["link"])
            content = body(a, meta)
            if args.dry_run:
                log(f"[dry-run] 올릴 기사({why}): {a['title']} · {a['link']}\n{content}")
                continue
            url = eg.post(a["title"], content, CAT)
            log(f"게시({why}): {a['title']} · {url}")
            state[a["link"]] = key
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            # 올린 뒤 다시 본다. 같은 기사가 내 글보다 먼저 올라와 있었으면 내 글을 지운다
            time.sleep(20)
            mine = srl(url)
            earlier = [p for p in board(eg) if norm(p.title) == key and 0 < srl(p.url) < mine]
            deleted = False
            if earlier:
                eg.delete(str(mine))
                deleted = True
                log(f"먼저 올라온 글이 있어 내 글을 지움: {earlier[0].url}")
            record_alert(a, earlier[0].url if deleted else url, deleted)
    except (EvergreenError, requests.RequestException) as e:
        log(f"기사 게시 실패: {e}")
        sys.exit(1)
    finally:
        if not args.dry_run:
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
