FOLIO = "벤투의 전북 · 특별호 벤투 축구 해설서"
BV, CV = "https://www.youtube.com/watch?v=eh_GFVs2BRM", "https://www.youtube.com/watch?v=LMjbL97thoQ"
USED = {"B": set(), "C": set()}

def _sec(ts):
    p = [int(x) for x in ts.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]

def B(ts):
    USED["B"].add(ts)
    return {"source_name": f"벤투 인터뷰 {ts}", "source_url": f"{BV}&t={_sec(ts)}s"}

def C(ts):
    USED["C"].add(ts)
    return {"source_name": f"코스타 인터뷰 {ts}", "source_url": f"{CV}&t={_sec(ts)}s"}

def S(name, url):
    return {"source_name": name, "source_url": url}

def art(span, title, paras, kicker=None, variant=None, byline=None, rule=False, src=None):
    b = {"type": "article", "span": span, "rule_top": rule, "title": title, "paragraphs": paras}
    if kicker: b["kicker"] = kicker
    if variant: b["variant"] = variant
    if byline: b["byline"] = byline
    if src: b.update(src)
    return b

def it(title, text, src=None, tag=None, **kw):
    d = {"title": title, "text": text}
    if tag: d["tag"] = tag
    if src: d.update(src)
    d.update(kw)
    return d

def lst(span, kicker, title, items, rule=False, cap=None):
    b = {"type": "list", "span": span, "rule_top": rule, "kicker": kicker, "title": title, "items": items}
    if cap: b["caption"] = cap
    return b

def P(x, y, t=None, s=None, fx=None, fy=None):
    d = {"x": x, "y": y}
    if t: d["t"] = t
    if s: d["s"] = s
    if fx is not None: d["fx"], d["fy"] = fx, fy
    return d

def pitch(span, title, caption, players, arrows=(), rule=False):
    return {"type": "pitch", "span": span, "rule_top": rule, "title": title, "caption": caption, "players": players,
            "arrows": [dict(x1=a[0], y1=a[1], x2=a[2], y2=a[3], **({"s": a[4]} if a[4] else {})) for a in arrows]}

def box(span, kicker, title, paras=None, items=None, rule=True, variant=None):
    b = {"type": "box", "span": span, "rule_top": rule, "kicker": kicker, "title": title}
    if paras: b["paragraphs"] = paras
    if items: b["items"] = items
    if variant: b["variant"] = variant
    return b

def figs(span, title, items, rule=False):
    return {"type": "figs", "span": span, "rule_top": rule, "title": title, "items": [{"value": v, "label": l} for v, l in items]}

def table(span, title, rows, cap=None, rule=False):
    b = {"type": "table", "span": span, "rule_top": rule, "title": title, "items": [{"label": l, "value": v} for l, v in rows]}
    if cap: b["caption"] = cap
    return b

def bars(span, title, rows, cap=None, rule=False):
    b = {"type": "bars", "span": span, "rule_top": rule, "title": title, "items": [dict(label=r[0], value=r[1], text=r[2], **({"state": r[3]} if len(r) > 3 else {})) for r in rows]}
    if cap: b["caption"] = cap
    return b

def tl(span, kicker, title, items, rule=False):
    return {"type": "timeline", "span": span, "rule_top": rule, "kicker": kicker, "title": title, "items": items}

def ev(date, title, text, src=None, hot=False):
    d = {"date": date, "title": title, "text": text}
    if hot: d["state"] = "hot"
    if src: d.update(src)
    return d
