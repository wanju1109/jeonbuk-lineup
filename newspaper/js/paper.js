/* 전주성 조간 뷰어: issues/{no}.json 을 읽어 신문 면을 그린다.
   PC(>760px)는 면 탭으로 한 면씩, 모바일은 모든 면을 이어 붙여 읽는다. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "");
  const WD = "일월화수목금토";

  let ISSUE = null, LIB = {};
  // ?embed=1: 에버그린 게시글 iframe용. 탭 없이 모든 면을 이어 붙이고, 높이를 잴 수 있게 다 그린 뒤 data-ready를 단다.
  const EMBED = new URLSearchParams(location.search).get("embed") === "1";
  if (EMBED) document.documentElement.classList.add("embed");

  /* ---------- 이미지 ---------- */
  function asset(key) {
    if (!key) return null;
    return (ISSUE.assets && ISSUE.assets[key]) || LIB[key] || null;
  }
  function imgTag(a, extra) {
    return `<img src="${esc(a.src)}" alt="${esc(a.alt || "")}" loading="${EMBED ? "eager" : "lazy"}" ${extra || ""}>`;
  }
  function credit(a, caption) {
    const parts = [caption, a && a.credit].filter(Boolean).map(esc);
    return parts.length ? `<p class="cap">${parts.join(" · ")}</p>` : "";
  }

  /* ---------- SVG 도우미 ---------- */
  function el(tag, attrs, parent, text) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function svg(host, w, h, label) {
    const s = el("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", role: "img", "aria-label": label });
    host.appendChild(s);
    return s;
  }
  const col = (ha) => (ha === "H" ? "var(--green)" : "var(--away)");

  /* ---------- 차트 ---------- */
  const CHARTS = {
    standings(host) {
      const t = (ISSUE.data && ISSUE.data.standings) || [];
      if (!t.length) return false;
      const hi = new Set(["전북"].concat(ISSUE.data.next ? [ISSUE.data.next.opp_short] : []));
      const W = 640, rowH = 28, top = 6, left = 78, right = 44, H = top + t.length * rowH + 24;
      const s = svg(host, W, H, "K리그1 순위");
      const max = Math.ceil((Math.max(...t.map((r) => r.pts)) + 4) / 10) * 10, x = (v) => left + ((W - left - right) * v) / max;
      for (let v = 0; v <= max; v += 10) {
        el("line", { x1: x(v), x2: x(v), y1: top, y2: H - 22, stroke: "var(--rule)" }, s);
        el("text", { x: x(v), y: H - 6, "text-anchor": "middle", "font-size": 11, fill: "var(--muted)" }, s, v);
      }
      const left_games = ISSUE.data.games_left_to_split || 0;
      t.forEach((r, i) => {
        const y = top + i * rowH, me = r.short === "전북", h = hi.has(r.short);
        if (left_games) el("rect", { x: x(0), y: y + 5, width: x(r.pts + 3 * left_games) - x(0), height: rowH - 10, fill: "var(--rule)" }, s);
        el("rect", { x: x(0), y: y + 5, width: x(r.pts) - x(0), height: rowH - 10, fill: me ? "var(--green)" : h ? "var(--away)" : "var(--muted)", opacity: h ? 1 : 0.5 }, s);
        el("text", { x: left - 8, y: y + rowH / 2 + 5, "text-anchor": "end", "font-size": 14, "font-weight": h ? 700 : 400, fill: "var(--ink)" }, s, `${r.rank}. ${r.short}`);
        el("text", { x: x(r.pts + 3 * left_games) + 6, y: y + rowH / 2 + 5, "font-size": 13, "font-weight": 600, fill: "var(--ink)", "font-family": "var(--f-data)" }, s, r.pts);
        if (r.rank === 6) el("line", { x1: 4, x2: W - 4, y1: y + rowH, y2: y + rowH, stroke: "var(--green)", "stroke-width": 2, "stroke-dasharray": "6 5" }, s);
      });
      return true;
    },
    goal_timeline(host) {
      const m = ISSUE.data && ISSUE.data.last;
      if (!m || !m.shots) return false;
      const W = 560, H = 220, L = 24, R = 16, mid = 110, x = (v) => L + ((W - L - R) * Math.min(v, 96)) / 96;
      const s = svg(host, W, H, "득점 타임라인과 15분 구간별 슈팅");
      const binOf = (p, mm) => (p === 1 ? Math.min(2, Math.floor(mm / 15)) : Math.min(5, 3 + Math.floor(Math.max(0, mm - 45) / 15)));
      const cnt = { H: [0, 0, 0, 0, 0, 0], A: [0, 0, 0, 0, 0, 0] };
      m.shots.forEach((r) => cnt[r[0]][binOf(r[1], r[2])]++);
      [[0, 15], [15, 30], [30, 45], [45, 60], [60, 75], [75, 90]].forEach(([a, b], i) => {
        const bx = x(a) + 4, bw = x(b) - x(a) - 8;
        el("rect", { x: bx, y: mid - cnt.H[i] * 13, width: bw, height: cnt.H[i] * 13, fill: "var(--green)", opacity: 0.28 }, s);
        el("rect", { x: bx, y: mid, width: bw, height: cnt.A[i] * 13, fill: "var(--away)", opacity: 0.28 }, s);
        if (cnt.H[i]) el("text", { x: bx + bw / 2, y: mid - cnt.H[i] * 13 - 4, "text-anchor": "middle", "font-size": 11, fill: "var(--muted)" }, s, cnt.H[i]);
        if (cnt.A[i]) el("text", { x: bx + bw / 2, y: mid + cnt.A[i] * 13 + 13, "text-anchor": "middle", "font-size": 11, fill: "var(--muted)" }, s, cnt.A[i]);
      });
      el("line", { x1: L, x2: W - R, y1: mid, y2: mid, stroke: "var(--ink)", "stroke-width": 2 }, s);
      el("line", { x1: x(45), x2: x(45), y1: 16, y2: H - 20, stroke: "var(--rule)", "stroke-dasharray": "3 3" }, s);
      [0, 15, 30, 45, 60, 75, 90].forEach((v) => el("text", { x: x(v), y: H - 4, "text-anchor": "middle", "font-size": 11, fill: "var(--muted)" }, s, v + "'"));
      (m.goals || []).forEach((g) => {
        const up = g.side === "H", gx = x(g.minute), gy = up ? mid - 76 : mid + 76;
        el("line", { x1: gx, x2: gx, y1: mid, y2: gy, stroke: col(g.side), "stroke-width": 1.5 }, s);
        el("circle", { cx: gx, cy: gy, r: 7, fill: col(g.side) }, s);
        el("text", { x: gx, y: up ? gy - 12 : gy + 21, "text-anchor": gx > W - 80 ? "end" : gx < 60 ? "start" : "middle", "font-size": 12, "font-weight": 700, fill: "var(--ink)" }, s, g.player + (g.pk ? " PK" : "") + (g.og ? " (자책)" : ""));
      });
      host.insertAdjacentHTML("beforeend", `<p class="cap">위쪽 초록은 ${esc(m.home)}, 아래쪽 주황은 ${esc(m.away)}. 막대는 15분 구간별 슈팅 수.</p>`);
      return true;
    },
    shotmap(host) {
      const m = ISSUE.data && ISSUE.data.last;
      if (!m || !m.shots) return false;
      const W = 640, H = 330, s = svg(host, W, H, "양 팀 슈팅 위치");
      const panel = (ox, label, ha) => {
        const pw = 300, ph = 280, oy = 34, X = (v) => ox + ((v - 50) / 50) * pw, Y = (v) => oy + (v / 100) * ph;
        el("text", { x: ox, y: 20, "font-size": 15, "font-weight": 700, fill: col(ha) }, s, label);
        const g = { stroke: "var(--muted)", "stroke-opacity": 0.6, "stroke-width": 1.5, fill: "none" };
        el("rect", { x: ox, y: oy, width: pw, height: ph, fill: "var(--paper)", stroke: "var(--rule)" }, s);
        el("rect", { x: X(84.3), y: Y(20.4), width: X(100) - X(84.3), height: Y(79.6) - Y(20.4), ...g }, s);
        el("rect", { x: X(94.8), y: Y(36.8), width: X(100) - X(94.8), height: Y(63.2) - Y(36.8), ...g }, s);
        el("line", { x1: X(100), x2: X(100), y1: Y(44.6), y2: Y(55.4), stroke: "var(--ink)", "stroke-width": 4 }, s);
        el("circle", { cx: X(89.5), cy: Y(50), r: 2, fill: "var(--muted)" }, s);
        const mine = m.shots.filter((r) => r[0] === ha);
        mine.forEach((r) => {
          const cx = X(Math.max(50, r[4])), cy = Y(r[5]), t = r[3], c = col(ha);
          if (t === "GL") el("circle", { cx, cy, r: 11, fill: c, stroke: "var(--sheet)", "stroke-width": 2 }, s);
          else if (t === "AST") el("circle", { cx, cy, r: 6.5, fill: c }, s);
          else if (t === "MST") el("circle", { cx, cy, r: 6, fill: "var(--sheet)", stroke: c, "stroke-width": 2.2 }, s);
          else { const d = 5; el("path", { d: `M${cx - d} ${cy - d}L${cx + d} ${cy + d}M${cx + d} ${cy - d}L${cx - d} ${cy + d}`, stroke: c, "stroke-width": 2.5 }, s); }
        });
        el("text", { x: ox + pw, y: 20, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, s, `슈팅 ${mine.length} · 유효 ${mine.filter((r) => r[3] === "GL" || r[3] === "AST").length}`);
      };
      panel(10, m.home, "H");
      panel(330, m.away, "A");
      host.insertAdjacentHTML("beforeend", `<div class="legend"><span><i style="background:var(--green)"></i>${esc(m.home)}</span><span><i style="background:var(--away)"></i>${esc(m.away)}</span><span>큰 원 골 · 채운 원 유효 · 빈 원 빗나감 · × 막힘</span></div>`);
      return true;
    },
    compare(host) {
      const m = ISSUE.data && ISSUE.data.last;
      if (!m || !m.compare) return false;
      let h = `<div class="vs"><div class="row" style="font-weight:700;font-size:13px"><span>${esc(m.home)}</span><span></span><span style="text-align:right">${esc(m.away)}</span></div>`;
      m.compare.forEach(([l, a, b, fmt]) => {
        const t = a + b || 1, f = (v) => (fmt === "%" ? v.toFixed(1) + "%" : v);
        h += `<div class="lab">${esc(l)}</div><div class="row"><span class="v">${f(a)}</span><div class="bar"><i class="h" style="width:${(a / t) * 100}%"></i><i class="a" style="width:${(b / t) * 100}%"></i></div><span class="v r">${f(b)}</span></div>`;
      });
      host.insertAdjacentHTML("beforeend", h + `</div><p class="cap">${m.live ? "K리그 매치센터 기록." : "K리그 데이터포털 부가기록."}</p>`);
      return true;
    },
    form(host) {
      const f = ISSUE.data && ISSUE.data.form;
      if (!f || !f.length) return false;
      host.insertAdjacentHTML("beforeend", `<div class="form">${f.map((r) => `<span class="${esc(r.r)}" title="${esc(r.label)}">${{ W: "승", D: "무", L: "패" }[r.r] || ""}</span>`).join("")}</div><p class="cap">왼쪽이 오래된 경기. ${esc(ISSUE.data.form_note || "")}</p>`);
      return true;
    },
    scoreboard(host) {
      const m = ISSUE.data && ISSUE.data.last;
      if (!m) return false;
      const sc = (side) => (m.goals || []).filter((g) => g.side === side).map((g) => `${esc(g.player)} ${esc(g.label)}${g.pk ? " PK" : ""}${g.og ? " (자책)" : ""}`).join("<br>");
      host.insertAdjacentHTML("beforeend", `<div class="score"><div class="t">${esc(m.home)}<small>${sc("H")}</small></div><div class="n num">${m.score[0]}<i>:</i>${m.score[1]}</div><div class="t r">${esc(m.away)}<small>${sc("A")}</small></div></div>
        <div class="meta">${[m.comp, m.date_label, m.venue, m.attendance ? `관중 ${Number(m.attendance).toLocaleString("ko-KR")}명` : "", m.weather].filter(Boolean).map((x) => `<span>${esc(x)}</span>`).join("")}</div>`);
      return true;
    },
    next(host) {
      const n = ISSUE.data && ISSUE.data.next;
      if (!n) return false;
      host.insertAdjacentHTML("beforeend", `<div class="score" style="background:var(--ink)"><div class="t">${esc(n.home)}<small>${esc(n.home_note || "")}</small></div><div class="n" style="font-size:clamp(30px,5vw,44px)">VS</div><div class="t r">${esc(n.away)}<small>${esc(n.away_note || "")}</small></div></div>
        <div class="meta">${[n.comp, n.when_label, n.venue].filter(Boolean).map((x) => `<span>${esc(x)}</span>`).join("")}</div>`);
      return true;
    },
  };
  function bars(host, items, title) {
    const rows = (items || []).filter((i) => typeof i.value === "number");
    if (!rows.length) return;
    const max = Math.max(...rows.map((r) => r.value)) || 1, W = 520, L = 140, R = 96, H = 14 + rows.length * 44;
    const s = svg(host, W, H, title || "막대 그래프"), x = (v) => L + ((W - L - R) * v) / max;
    rows.forEach((r, i) => {
      const y = 10 + i * 44;
      el("text", { x: L - 10, y: y + 19, "text-anchor": "end", "font-size": 14, fill: "var(--ink)" }, s, r.label || "");
      el("rect", { x: L, y, width: Math.max(2, x(r.value) - L), height: 28, fill: r.state === "hot" ? "var(--warn)" : r.state === "green" ? "var(--green)" : "var(--muted)", opacity: r.state ? 1 : 0.6 }, s);
      el("text", { x: x(r.value) + 8, y: y + 19, "font-size": 14, "font-weight": 700, fill: "var(--ink)" }, s, r.text || r.value);
    });
  }

  /* ---------- 블록 ---------- */
  const TAGCLS = { 공식: "", 오피셜: "", 보도: "warn", 단독: "warn", 설: "away", 바람: "mute", 반박: "mute" };
  const paras = (b, cols) => {
    const ps = (b.paragraphs || []).map((p) => `<p>${esc(p)}</p>`).join("");
    return ps && cols ? `<div class="cols">${ps}</div>` : ps;
  };
  const headBits = (b, big) =>
    (b.kicker ? `<div class="kicker${b.variant === "green" ? " g" : ""}">${esc(b.kicker)}</div>` : "") +
    (b.title ? (big ? `<h2 class="head${b.variant === "lead" ? "" : " s"}">${esc(b.title)}</h2>` : `<h3>${esc(b.title)}</h3>`) : "") +
    (b.dek ? `<p class="dek">${esc(b.dek)}</p>` : "") +
    (b.byline ? `<div class="by"><b>${esc(b.byline)}</b></div>` : "");
  const srcLink = (i) => (i.source_name ? ` <span class="src">— ${safeUrl(i.source_url) ? `<a href="${esc(i.source_url)}" target="_blank" rel="noopener">${esc(i.source_name)}</a>` : esc(i.source_name)}</span>` : "");

  const BLOCKS = {
    hero(b) {
      const a = asset(b.image);
      if (!a) return BLOCKS.article(b);
      // 세로 사진(선수 경기 사진)이나 선수·감독 프로필이면 왼쪽 글, 오른쪽 사진으로 나눈 1면
      const cutout = /^player:/.test(b.image), portrait = cutout || a.shape === "세로" || /^coach:/.test(b.image);
      if (portrait)
        return `<figure class="hero split${cutout ? " cutout" : ""}${b.profile ? " card" : ""}">${b.profile && cutout && a.back_no != null ? `<span class="bigno" aria-hidden="true">${esc(a.back_no)}</span>` : ""}<div class="over">${b.kicker ? `<div class="kicker">${esc(b.kicker)}</div>` : ""}<h2>${esc(b.title)}</h2>${b.dek ? `<p>${esc(b.dek)}</p>` : ""}${b.profile ? `<ul class="prof">${b.profile.map((x) => `<li><small>${esc(x.label)}</small>${esc(x.value)}</li>`).join("")}</ul>` : ""}</div>${imgTag(a)}</figure>${credit(a, b.caption)}`;
      return `<figure class="hero">${imgTag(a)}<div class="over">${b.kicker ? `<div class="kicker">${esc(b.kicker)}</div>` : ""}<h2>${esc(b.title)}</h2>${b.dek ? `<p>${esc(b.dek)}</p>` : ""}</div></figure>${credit(a, b.caption)}`;
    },
    article(b) {
      const a = asset(b.image);
      const big = b.variant === "lead" || b.variant === "big" || (b.span || 12) >= 7;
      const pic = a ? `<figure class="photo">${imgTag(a)}</figure>${credit(a, b.caption)}` : "";
      return headBits(b, big) + pic + paras(b, (b.span || 12) >= 7 && (b.paragraphs || []).length >= 3) + (b.source_name ? `<p class="cap asrc">${srcLink(b).replace("— ", "출처 · ")}</p>` : "");
    },
    photo(b) {
      const a = asset(b.image);
      return a ? `<figure class="photo">${imgTag(a)}</figure>${credit(a, b.caption)}` : "";
    },
    cutout(b) {
      const a = asset(b.image);
      if (!a) return "";
      const lines = (b.paragraphs || []).map(esc).join("<br>");
      return `<div class="cut"><span class="no">${esc(a.back_no || "")}</span><div class="tx"><b>${esc(b.big || "")}</b><span>${lines}</span></div>${imgTag(a)}</div>${credit(a, b.caption)}`;
    },
    figs(b) {
      return headBits(b) + `<div class="figs">${(b.items || []).map((i) => `<div><b class="num">${esc(i.value)}</b><span>${esc(i.label || i.text)}</span></div>`).join("")}</div>`;
    },
    list(b) {
      return headBits(b, true) + `<ul class="list">${(b.items || []).map((i) => `<li>${i.tag ? `<span class="tag ${TAGCLS[i.tag] || ""}">${esc(i.tag)}</span>` : ""}<b>${esc(i.title)}</b>${esc(i.text)}${srcLink(i)}</li>`).join("")}</ul>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`;
    },
    timeline(b) {
      return headBits(b, true) + `<ol class="tl">${(b.items || []).map((i) => `<li class="${i.state === "hot" ? "hot" : ""}"><time>${esc(i.date)}</time><b>${i.tag ? `<span class="tag ${TAGCLS[i.tag] || ""}">${esc(i.tag)}</span>` : ""}${esc(i.title)}</b>${esc(i.text)}${srcLink(i)}</li>`).join("")}</ol>`;
    },
    signal(b) {
      const ic = { yes: ["y", "✓"], no: ["n", "✕"], maybe: ["m", "?"] };
      return headBits(b) + `<ul class="sig">${(b.items || []).map((i) => { const [c, s] = ic[i.state] || ic.maybe; return `<li><i class="${c}">${s}</i><span><b>${esc(i.title)}</b> · ${esc(i.text)}</span></li>`; }).join("")}</ul>${b.big ? `<p class="cap">조간 판정: <b>${esc(b.big)}</b></p>` : ""}`;
    },
    talk(b) {
      return headBits(b) + `<div class="talk">${(b.items || []).map((i, k) => `<div class="${i.state === "r" || k % 2 ? "r" : ""}">${esc(i.text)}<small>${esc(i.label || "")}</small></div>`).join("")}</div>`;
    },
    quiz(b) {
      return `<div class="quiz">${headBits(b)}${(b.items || []).map((i) => `<details><summary>${esc(i.title)}</summary><p>${esc(i.text)}</p></details>`).join("")}</div>`;
    },
    table(b) {
      return headBits(b) + `<table class="tbl table2"><tbody>${(b.items || []).map((i) => `<tr><td>${esc(i.label)}</td><td>${esc(i.value != null ? i.value : i.text)}</td></tr>`).join("")}</tbody></table>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`;
    },
    inout(b) {
      // 이적시장 인앤아웃: 선수, 감독·코치진을 나눠 IN / OUT 두 칸, 날짜순
      const row = (m, dir) => `<li class="${m.fresh ? "new" : ""}"><time>${esc(m.date)}${m.plan ? "<small>예정</small>" : ""}</time><div><b>${esc(m.name)}</b><span class="pos">${esc(m.pos)}</span><p>${m.club ? `${dir === "in" ? "←" : "→"} ${esc(m.club)} · ` : ""}${esc(m.how)}${m.note ? ` · ${esc(m.note)}` : ""}${srcLink({ source_name: m.outlet, source_url: m.url })}</p></div></li>`;
      const col = (g, dir) => `<div class="io-col ${dir}"><h4>${dir.toUpperCase()}<small>${g[dir].length}명</small></h4>${g[dir].length ? `<ol>${g[dir].map((m) => row(m, dir)).join("")}</ol>` : `<p class="io-none">아직 발표가 없다</p>`}</div>`;
      return headBits(b, true) + (b.groups || []).map((g) => `<section class="io"><h3>${esc(g.label)}</h3><div class="io-cols">${col(g, "in")}${col(g, "out")}</div></section>`).join("") + (b.caption ? `<p class="cap">${esc(b.caption)} 발표 전의 보도와 소문은 <a href="rumors/" target="_blank" rel="noopener">이적 소식 타임라인</a>에 모은다.</p>` : "");
    },
    quote(b) {
      return `<blockquote class="quote">${esc(b.title)}</blockquote>${b.byline ? `<div class="by">${esc(b.byline)}</div>` : ""}`;
    },
    box(b) {
      return `<div class="box ${b.variant === "dark" ? "dark" : b.variant === "lime" ? "lime" : ""}">${headBits(b)}${paras(b)}${(b.items || []).length ? `<ul class="list${b.items.length > 12 ? " many" : ""}">${b.items.map((i) => `<li><b>${esc(i.title)}</b>${esc(i.text)}${srcLink(i)}</li>`).join("")}</ul>` : ""}</div>`;
    },
    index() {
      return `<h4>${ISSUE.special ? "이번 편 차례" : "오늘의 지면"}</h4><ul class="idx">${ISSUE.pages.slice(1).map((p, k) => `<li><span>${k + 2}면</span><button data-go="${k + 1}">${esc(p.teaser || p.tab)}</button></li>`).join("")}</ul>`;
    },
    chart(b) { return headBits(b) + `<div data-chart="${esc(b.chart)}"></div>`; },
    bars(b) { return headBits(b) + `<div data-bars></div>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`; },
    pitch(b) { return headBits(b) + `<div data-pitch></div>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`; },
    scatter(b) { return headBits(b) + `<div data-scatter></div>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`; },
    odds(b) {
      return headBits(b, true) + `<div class="odds">${(b.items || []).map((i) => { const a = asset(i.image); return `<div class="od"><div class="ph">${a ? imgTag(a) : "<span>?</span>"}</div><div class="bd"><b>${esc(i.label)}</b>${i.text ? `<p>${esc(i.text)}</p>` : ""}<div class="tr"><i style="width:${+i.value}%"></i></div></div><strong>${esc(i.value)}<small>%</small></strong></div>`; }).join("")}</div>${b.caption ? `<p class="cap">${esc(b.caption)}</p>` : ""}`;
    },
  };

  // 세로 경기장: 아래가 우리 골문(골키퍼), 위가 상대 골문. 스쿼드 그림용(b.vertical)
  function drawPitchV(host, b) {
    const W = 680, H = 990, L = 20, T = 24, PW = 640, PH = 900;
    const s = svg(host, W, H, b.title || "스쿼드");
    s.style.maxWidth = "600px"; s.style.display = "block"; s.style.margin = "0 auto";
    const X = (y) => L + (y / 64) * PW, Y = (x) => T + ((100 - x) / 100) * PH;
    const id = "pv" + Math.random().toString(36).slice(2, 7), df = el("defs", {}, s);
    const g = el("linearGradient", { id: id + "g", x1: 0, y1: 0, x2: 0, y2: 1 }, df);
    el("stop", { offset: "0", "stop-color": "#1f5c3a" }, g); el("stop", { offset: "1", "stop-color": "#123a25" }, g);
    const rg = el("radialGradient", { id: id + "v", cx: 0.5, cy: 0.45, r: 0.75 }, df);
    el("stop", { offset: "0.55", "stop-color": "#000", "stop-opacity": 0 }, rg); el("stop", { offset: "1", "stop-color": "#000", "stop-opacity": 0.45 }, rg);
    const sh = el("filter", { id: id + "s", x: "-40%", y: "-40%", width: "180%", height: "200%" }, df);
    el("feDropShadow", { dx: 0, dy: 6, stdDeviation: 6, "flood-color": "#000", "flood-opacity": 0.55 }, sh);
    [["hot", "#f2d27c"], ["mv", "#cfe0d5"]].forEach(([n, c]) => { const m = el("marker", { id: id + n, viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto" }, df); el("path", { d: "M0 0L10 5L0 10z", fill: c }, m); });
    el("rect", { x: 0, y: 0, width: W, height: H, rx: 22, fill: "#0c2015" }, s);
    el("rect", { x: L, y: T, width: PW, height: PH, fill: `url(#${id}g)` }, s);
    for (let i = 0; i < 10; i += 2) el("rect", { x: L, y: T + i * PH / 10, width: PW, height: PH / 10, fill: "#fff", opacity: 0.035 }, s);
    const ln = { fill: "none", "stroke-width": 2.5, stroke: "#eaf3ec", "stroke-opacity": 0.6 };
    const cx = L + PW / 2;
    el("rect", { x: L, y: T, width: PW, height: PH, ...ln }, s);
    el("line", { x1: L, y1: T + PH / 2, x2: L + PW, y2: T + PH / 2, ...ln }, s);
    el("circle", { cx, cy: T + PH / 2, r: 80, ...ln }, s);
    el("circle", { cx, cy: T + PH / 2, r: 4, fill: "#eaf3ec", opacity: 0.7 }, s);
    [0, 1].forEach((bot) => {
      const e = bot ? T + PH : T, d = bot ? -1 : 1;
      el("rect", { x: cx - 190, y: bot ? e - 142 : e, width: 380, height: 142, ...ln }, s);
      el("rect", { x: cx - 86, y: bot ? e - 48 : e, width: 172, height: 48, ...ln }, s);
      el("rect", { x: cx - 34, y: bot ? e : e - 12, width: 68, height: 12, ...ln, "stroke-opacity": 0.4 }, s);
      el("circle", { cx, cy: e + d * 95, r: 3.5, fill: "#eaf3ec", opacity: 0.7 }, s);
      el("path", { d: `M${cx - 64} ${e + d * 142}A80 80 0 0 ${bot ? 1 : 0} ${cx + 64} ${e + d * 142}`, ...ln }, s);
      el("path", { d: `M${L + 12} ${e}A12 12 0 0 ${bot ? 1 : 0} ${L} ${e + d * 12}`, ...ln }, s);
      el("path", { d: `M${L + PW - 12} ${e}A12 12 0 0 ${bot ? 0 : 1} ${L + PW} ${e + d * 12}`, ...ln }, s);
    });
    el("rect", { x: L, y: T, width: PW, height: PH, fill: `url(#${id}v)` }, s);
    // lanes: 경기장을 세로 다섯 줄(윙·하프 스페이스·중앙·하프 스페이스·윙)로 나눠 칠한다. 경계는 페널티 박스 옆선과 골 에어리어 옆선.
    // 값 5개: "hot"(금색) "sub"(파란색) "dim"(어둡게) ""(그대로). lane_from: 칠을 시작하는 깊이(x, 기본 0)
    if (b.lanes) {
      const E = [0, 13.04, 23.38, 40.62, 50.96, 64], y1 = Y(b.lane_from || 0), y0 = T;
      b.lanes.forEach((v, k) => {
        const c = v === "hot" ? ["#e9c463", 0.3] : v === "sub" ? ["#7fb0e0", 0.26] : v === "dim" ? ["#000", 0.35] : null;
        if (c) el("rect", { x: X(E[k]), y: y0, width: X(E[k + 1]) - X(E[k]), height: y1 - y0, fill: c[0], opacity: c[1] }, s);
        if (k) el("line", { x1: X(E[k]), y1: T, x2: X(E[k]), y2: T + PH, stroke: "#f2d27c", "stroke-width": 2, "stroke-dasharray": "4 10", opacity: 0.75 }, s);
      });
    }
    // notes: 경기장 위에 적는 글자 {x, y, t, s("hot"|""), big}
    const notes = () => (b.notes || []).forEach((n) => {
      const fs = n.big ? 34 : 22, w = String(n.t).length * fs * (/^[0-9.%]+$/.test(n.t) ? 0.62 : 0.98) + 20, x = X(n.y), y = Y(n.x);
      el("rect", { x: x - w / 2, y: y - fs * 0.75, width: w, height: fs * 1.35, rx: 8, fill: "#08130c", opacity: n.big ? 0.75 : 0.85 }, s);
      el("text", { x, y: y + fs * 0.3, "text-anchor": "middle", "font-size": fs, "font-weight": 800, fill: n.s === "hot" ? "#f2d27c" : "#f3f6f3" }, s, n.t);
    });
    const P = (b.players || []);
    P.filter((p) => p.fx != null).forEach((p) => {
      const x0 = X(p.fy), y0 = Y(p.fx), x1 = X(p.y), y1 = Y(p.x), dx = x1 - x0, dy = y1 - y0, d = Math.hypot(dx, dy) || 1, e = p.image ? 56 : 40;
      el("circle", { cx: x0, cy: y0, r: 24, fill: "none", stroke: "#cfe0d5", "stroke-width": 2.5, "stroke-dasharray": "6 6", opacity: 0.8 }, s);
      if (d > e + 40) el("line", { x1: x0 + dx / d * 28, y1: y0 + dy / d * 28, x2: x1 - dx / d * e, y2: y1 - dy / d * e, stroke: "#cfe0d5", "stroke-width": 3.5, "stroke-dasharray": "10 8", "marker-end": `url(#${id}mv)`, opacity: 0.9 }, s);
    });
    const lines = (b.arrows || []).map((a) => el("line", { x1: X(a.y1), y1: Y(a.x1), x2: X(a.y2), y2: Y(a.x2), stroke: a.s === "hot" ? "#f2d27c" : "#cfe0d5", "stroke-width": a.s === "hot" ? 7 : 4, "stroke-linecap": "round", "marker-end": `url(#${id}${a.s === "hot" ? "hot" : "mv"})` }, s));
    const movers = [];
    P.forEach((p, k) => {
      const x = X(p.y), y = Y(p.x), G = el("g", {}, s);
      if (p.fx != null) movers.push({ G, dx: X(p.fy) - x, dy: Y(p.fx) - y, step: p.step });
      if (p.s === "opp") { el("circle", { cx: x, cy: y, r: 20, fill: "#2c3a32", stroke: "#8a9a90", "stroke-width": 2 }, G); return; }
      const ring = p.s === "hot" ? "#e9c463" : p.s === "sub" ? "#7fb0e0" : "#f3f6f3";
      const face = p.image && asset(p.image), r = face ? 44 : 30;
      const gp = el("g", { filter: `url(#${id}s)` }, G);
      el("circle", { cx: x, cy: y, r: r + (face ? 5 : 0), fill: ring }, gp);
      if (face) {
        const cid = id + "c" + k, cp = el("clipPath", { id: cid }, df);
        el("circle", { cx: x, cy: y, r }, cp);
        el("circle", { cx: x, cy: y, r, fill: "#173524" }, G);
        // square: 얼굴만 잘라 둔 정사각형 사진(img/faces). 아니면 상반신 프로필 사진의 윗부분을 쓴다
        const im = el("image", face.square ? { x: x - r, y: y - r, width: r * 2, height: r * 2, preserveAspectRatio: "xMidYMid slice", "clip-path": `url(#${cid})` } : { x: x - r * 1.5, y: y - r * 1.08, width: r * 3, height: r * 3, preserveAspectRatio: "xMidYMin slice", "clip-path": `url(#${cid})` }, G);
        im.setAttribute("href", face.src);
        if (p.t) { el("circle", { cx: x + 34, cy: y - 32, r: 19, fill: ring, stroke: "#0c2015", "stroke-width": 3 }, G); el("text", { x: x + 34, y: y - 25, "text-anchor": "middle", "font-size": 20, "font-weight": 800, fill: "#14140c" }, G, p.t); }
      } else el("text", { x, y: y + 9, "text-anchor": "middle", "font-size": 26, "font-weight": 800, fill: "#14140c" }, G, p.t || "");
      if (p.n) {
        const fs = 24, w = p.n.length * fs * 0.98 + 22, ty = y + r + (face ? 10 : 7), tx = Math.min(Math.max(x, w / 2 + 4), W - w / 2 - 4);
        el("rect", { x: tx - w / 2, y: ty, width: w, height: 34, rx: 17, fill: "#08130c", opacity: 0.9, stroke: p.s === "hot" ? "#e9c463" : "none", "stroke-width": 1.5 }, G);
        el("text", { x: tx, y: ty + 25, "text-anchor": "middle", "font-size": fs, "font-weight": 700, fill: p.s === "hot" ? "#f2d27c" : "#f3f6f3" }, G, p.n);
      }
    });
    notes();
    animatePitch(s, b, movers, lines, (x, y) => [X(y), Y(x)], 680);
  }

  // 경기장 그림을 움직인다: 점선으로 옮겨 온 선수(fx, fy)가 먼저 제자리로 가고, 화살표는 적힌 순서대로 공이 날아가며 그려진다.
  // 화면에 보일 때만 돌고, 끝 모습에서 잠깐 멈췄다가 되풀이한다. b.anim === false 이면 멈춘 그림.
  // step(선수·화살표에 적는 0부터의 차례)을 주면 그 차례에 움직인다. 같은 step은 함께 움직인다.
  function animatePitch(s, b, movers, lines, pt, W) {
    const arrows = b.arrows || [];
    if (b.anim === false || (!movers.length && !arrows.length)) return;
    const q = new URLSearchParams(location.search);
    if (q.has("still")) return;
        const calm = q.has("calm");  // 사용자 결정(2026-12-24): 기기의 움직임 줄이기 설정과 상관없이 항상 저절로 움직인다. ?calm 을 붙이면 눌러서 보기
    // 멈춰 있는 줄: still 을 적은 화살표와, 옆줄까지 곧게 그은 점선(오프사이드 선 같은 기준선)은 움직이지 않는다.
    const fixed = (a) => a.still || (a.s === "mv" && a.x1 === a.x2 && (a.y2 <= 1 || a.y2 >= 63));
    // b.sync: 그림 안의 모든 움직임이 같은 순간에 일어난다(패스와 침투처럼 함께 봐야 이해되는 장면).
    const items = [];
    movers.forEach((m) => items.push({ step: b.sync ? 0 : m.step != null ? m.step : 0, mv: m }));
    const base = movers.some((m) => m.step == null) ? 1 : 0;
    arrows.forEach((a, k) => {
      if (fixed(a)) return;
      // ball:false 는 공이 아니라 사람이 뛰는 길: 공 없이 줄만 그려진다.
      const ball = a.ball === false ? null : el("circle", { r: 11, fill: "#fff", stroke: "#0c2015", "stroke-width": 3, visibility: "hidden" }, s);
      const [x1, y1] = pt(a.x1, a.y1), [x2, y2] = pt(a.x2, a.y2);
      items.push({ step: b.sync ? 0 : a.step != null ? a.step : base + k, ar: { ln: lines[k], ball, x1, y1, x2, y2 } });
    });
    if (!items.length) return;
    const steps = [...new Set(items.map((i) => i.step))].sort((p, q) => p - q);
    const D = 1000, GAP = 250, HOLD0 = 0, HOLD1 = 0, total = Math.max(HOLD0 + steps.length * (D + GAP) - GAP + HOLD1, D);  // 쉬는 시간 없이 곧바로 다시 재생(사용자 요청 2026-12-27)
    const ease = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
    let frame = function (ms) {
      items.forEach((i) => {
        const t0 = HOLD0 + steps.indexOf(i.step) * (D + GAP), u = Math.min(Math.max((ms - t0) / D, 0), 1), e = ease(u);
        if (i.mv) i.mv.G.setAttribute("transform", `translate(${(i.mv.dx * (1 - e)).toFixed(1)} ${(i.mv.dy * (1 - e)).toFixed(1)})`);
        else {
          const a = i.ar, x = a.x1 + (a.x2 - a.x1) * e, y = a.y1 + (a.y2 - a.y1) * e;
          a.ln.setAttribute("visibility", u > 0.04 ? "visible" : "hidden");
          a.ln.setAttribute("x2", x.toFixed(1)); a.ln.setAttribute("y2", y.toFixed(1));
          if (a.ball) {
            a.ball.setAttribute("visibility", u > 0 && u < 1 ? "visible" : "hidden");
            a.ball.setAttribute("cx", x.toFixed(1)); a.ball.setAttribute("cy", y.toFixed(1));
          }
        }
      });
    }
    let on = false, start = 0, raf = 0;
    const tick = (now) => { if (!on) return; const ms = now - start; if (calm && ms >= total) { on = false; rest(); return; } frame(ms % total); raf = requestAnimationFrame(tick); };
    const rest = () => frame(total);  // 끝 모습(멈춘 그림과 같다)
    s.style.cursor = "pointer";
    if (calm) {
      el("text", { x: W - 16, y: W > 800 ? 40 : 58, "text-anchor": "end", "font-size": 24, "font-weight": 700, fill: "#f2d27c", opacity: 0.9 }, s, "▶ 누르면 움직입니다");
      s.addEventListener("click", () => { start = performance.now(); if (!on) { on = true; raf = requestAnimationFrame(tick); } });
      return;
    }
    if (!("IntersectionObserver" in window)) return;
    // 움직이는 그림 표시(사용자 요청 2026-12-26): 멈춘 그림과 눈으로 구분되게 그림 네모 바깥, 왼쪽 위 모서리에 바로 붙는 딱지를 달고(그림 안에 두지 않는다, 사용자 요청 2026-12-27), 아래에 한 바퀴 진행 막대를 둔다.
    if (!document.getElementById("mv-style")) {
      const st = document.createElement("style"); st.id = "mv-style";
      st.textContent = ".mv-host{position:relative;margin-top:30px;overflow:visible}.mv-badge{position:absolute;left:0;bottom:100%;z-index:2;display:flex;align-items:center;gap:6px;padding:4px 10px 4px 8px;border-radius:7px 7px 0 0;white-space:nowrap;background:#f2d27c;color:#0c2015;font-size:12.5px;font-weight:800;line-height:1.2;pointer-events:none}.mv-badge i{width:8px;height:8px;border-radius:50%;background:#c22;animation:mvdot 1.1s ease-in-out infinite}@keyframes mvdot{50%{opacity:.25;transform:scale(.7)}}.mv-bar{position:absolute;left:0;right:0;bottom:0;height:4px;background:rgba(242,210,124,.18);pointer-events:none}.mv-bar b{display:block;height:100%;width:0;background:#f2d27c}@media (max-width:560px){.mv-badge{font-size:11.5px;padding:3px 8px 3px 7px}}";
      document.head.appendChild(st);
    }
    const host = s.parentNode; host.classList.add("mv-host");
    const badge = document.createElement("div"); badge.className = "mv-badge"; badge.innerHTML = "<i></i>움직이는 그림"; host.appendChild(badge);
    const bar = document.createElement("div"); bar.className = "mv-bar"; const fill = document.createElement("b"); bar.appendChild(fill); host.appendChild(bar);
    const moveEnd = total - HOLD1;
    const frame0 = frame;
    frame = (ms) => { frame0(ms); fill.style.width = (Math.min(ms / moveEnd, 1) * 100).toFixed(1) + "%"; };
    new IntersectionObserver((es) => es.forEach((e) => {
      if (e.isIntersecting && !on) { on = true; start = performance.now(); raf = requestAnimationFrame(tick); }
      else if (!e.isIntersecting && on) { on = false; cancelAnimationFrame(raf); rest(); }
    }), { threshold: 0.35 }).observe(s);
    s.addEventListener("click", () => { start = performance.now(); });  // 누르면 처음부터 다시
  }

  function drawPitch(host, b) {
    if (b.vertical) return drawPitchV(host, b);
    const k = 10, s = svg(host, 1000, 640, b.title || "전술판");
    el("rect", { x: 0, y: 0, width: 1000, height: 640, fill: "#0f1e15" }, s);
    for (let i = 0; i < 10; i += 2) el("rect", { x: i * 100, y: 0, width: 100, height: 640, fill: "#132419" }, s);
    const ln = { fill: "none", "stroke-width": 2.5, stroke: "#3c5546" };
    el("rect", { x: 8, y: 8, width: 984, height: 624, ...ln }, s);
    el("line", { x1: 500, y1: 8, x2: 500, y2: 632, ...ln }, s);
    el("circle", { cx: 500, cy: 320, r: 88, ...ln }, s);
    [[8, 0], [992, 1]].forEach(([x, r]) => { el("rect", { x: r ? x - 157 : x, y: 130, width: 157, height: 380, ...ln }, s); el("rect", { x: r ? x - 53 : x, y: 234, width: 53, height: 172, ...ln }, s); });
    const id = "ah" + Math.random().toString(36).slice(2, 7), df = el("defs", {}, s);
    [["hot", "#f2d27c"], ["mv", "#8fa598"]].forEach(([n, c]) => { const m = el("marker", { id: id + n, viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto" }, df); el("path", { d: "M0 0L10 5L0 10z", fill: c }, m); });
    (b.players || []).filter((p) => p.fx != null).forEach((p) => {
      const dx = p.x - p.fx, dy = p.y - p.fy, d = Math.hypot(dx, dy) || 1, e = 3.6;
      el("circle", { cx: p.fx * k, cy: p.fy * k, r: 20, fill: "none", stroke: "#8fa598", "stroke-width": 2, "stroke-dasharray": "5 5" }, s);
      if (d > 6.5) el("line", { x1: (p.fx + dx / d * 2.3) * k, y1: (p.fy + dy / d * 2.3) * k, x2: (p.x - dx / d * e) * k, y2: (p.y - dy / d * e) * k, stroke: "#8fa598", "stroke-width": 3, "stroke-dasharray": "9 7", "marker-end": `url(#${id}mv)` }, s);
    });
    const lines = (b.arrows || []).map((a) => el("line", { x1: a.x1 * k, y1: a.y1 * k, x2: a.x2 * k, y2: a.y2 * k, stroke: a.s === "hot" ? "#f2d27c" : "#8fa598", "stroke-width": a.s === "hot" ? 7 : 4, "marker-end": `url(#${id}${a.s === "hot" ? "hot" : "mv"})` }, s));
    const movers = [];
    (b.players || []).forEach((p) => {
      const x = p.x * k, y = p.y * k, G = el("g", {}, s);
      if (p.fx != null) movers.push({ G, dx: (p.fx - p.x) * k, dy: (p.fy - p.y) * k, step: p.step });
      if (p.s === "opp") { el("circle", { cx: x, cy: y, r: 17, fill: "#39443d", stroke: "#6f7f75", "stroke-width": 2 }, G); return; }
      const fill = p.s === "hot" ? "#d9b45a" : p.s === "sub" ? "#7fb0e0" : "#e6ebe6";
      // 이름표(n)와 얼굴 사진(image): 스쿼드 그림용
      const tag = (yy) => { if (!p.n) return; const fs = 25, w = p.n.length * fs * 0.98 + 18; el("rect", { x: x - w / 2, y: yy, width: w, height: 34, rx: 6, fill: "#0b140e", opacity: 0.88 }, G); el("text", { x, y: yy + 25, "text-anchor": "middle", "font-size": fs, "font-weight": 700, fill: p.s === "hot" ? "#f2d27c" : "#e6ebe6" }, G, p.n); };
      const face = p.image && asset(p.image);
      if (face) {
        const r = 46, cid = id + "c" + Math.round(x) + "_" + Math.round(y), cp = el("clipPath", { id: cid }, df);
        el("circle", { cx: x, cy: y, r }, cp);
        el("circle", { cx: x, cy: y, r: r + 4, fill }, G);
        el("circle", { cx: x, cy: y, r, fill: "#1c2c22" }, G);
        const im = el("image", { x: x - r * 1.5, y: y - r * 1.08, width: r * 3, height: r * 3, preserveAspectRatio: "xMidYMin slice", "clip-path": `url(#${cid})` }, G);
        im.setAttribute("href", face.src);
        if (p.t) { el("circle", { cx: x + r * 0.78, cy: y - r * 0.72, r: 19, fill }, G); el("text", { x: x + r * 0.78, y: y - r * 0.72 + 7, "text-anchor": "middle", "font-size": 20, "font-weight": 700, fill: "#14140c" }, G, p.t); }
        tag(y + r + 8);
        return;
      }
      if (p.n) tag(y + 34);
      if (p.w) { el("rect", { x: x - 52, y: y - 24, width: 104, height: 48, rx: 24, fill }, G); el("text", { x, y: y + 9, "text-anchor": "middle", "font-size": 26, "font-weight": 700, fill: "#14140c" }, G, p.t); }
      else { el("circle", { cx: x, cy: y, r: 29, fill }, G); el("text", { x, y: y + 8, "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: "#14140c" }, G, p.t || ""); }
    });
    animatePitch(s, b, movers, lines, (x, y) => [x * k, y * k], 1000);
  }

  function drawScatter(host, b) {
    const m = window.innerWidth < 760, W = m ? 620 : 1000, H = m ? 640 : 600, l = m ? 50 : 70, r = m ? 16 : 30, t = 20, bt = 60;
    const ax = b.axes || {}, X0 = ax.x0 ?? 6, X1 = ax.x1 ?? 30, Y0 = ax.y0 ?? 40, Y1 = ax.y1 ?? 76, XS = ax.xstep || 5, YS = ax.ystep || 5, s = svg(host, W, H, b.title || "산점도");
    const x = (v) => l + (W - l - r) * (v - X0) / (X1 - X0), y = (v) => H - bt - (H - t - bt) * (v - Y0) / (Y1 - Y0);
    for (let v = Math.ceil(X0 / XS) * XS || XS; v <= X1; v += XS) { el("line", { x1: x(v), x2: x(v), y1: t, y2: H - bt, stroke: "var(--rule)" }, s); el("text", { x: x(v), y: H - bt + 22, "text-anchor": "middle", "font-size": 17, fill: "var(--muted)" }, s, v); }
    for (let v = Math.ceil(Y0 / YS) * YS; v <= Y1; v += YS) { el("line", { x1: l, x2: W - r, y1: y(v), y2: y(v), stroke: "var(--rule)" }, s); el("text", { x: l - 10, y: y(v) + 6, "text-anchor": "end", "font-size": 17, fill: "var(--muted)" }, s, v); }
    el("text", { x: W - r, y: H - 8, "text-anchor": "end", "font-size": 17, fill: "var(--muted)" }, s, b.xlabel + " →");
    el("text", { x: l + 8, y: t + 16, "font-size": 17, fill: "var(--muted)" }, s, "↑ " + b.ylabel);
    const pts = (b.items || []).map((p) => ({ ...p, cx: x(p.x), cy: y(p.y), big: !!p.state })).sort((a, c) => c.big - a.big || (c.state === "hot") - (a.state === "hot"));
    const boxes = pts.map((p) => [p.cx - 10, p.cy - 10, p.cx + 10, p.cy + 10, p]);
    pts.forEach((p) => el("circle", { cx: p.cx, cy: p.cy, r: p.big ? 10 : 6, fill: p.state === "hot" ? "var(--gold)" : p.state === "pick" ? "var(--away)" : "#6d7a71" }, s));
    pts.forEach((p) => {
      const fs = p.big ? 20 : 14, w = p.label.length * fs * 0.95;
      const far = p.big ? [[16, -16], [16, 30], [-16 - w, -16], [-16 - w, 30], [30, 52], [-30 - w, 52], [30, -40], [-30 - w, -40], [-w / 2, 70], [-w / 2, -58]] : [];
      const cand = [[14, 6], [-14 - w, 6], [-w / 2, -14], [-w / 2, 14 + fs], ...far].map(([dx, dy]) => [p.cx + dx, p.cy + dy - fs, p.cx + dx + w, p.cy + dy + 4]);
      const ok = cand.find((c) => c[2] < W - 4 && c[0] > l + 2 && c[1] > 2 && c[3] < H - bt && !boxes.some((q) => q[4] !== p && c[0] < q[2] && c[2] > q[0] && c[1] < q[3] && c[3] > q[1]));
      if (!p.big && (m || !ok)) return;
      const c = ok || cand[0]; boxes.push([...c, null]);
      if (cand.indexOf(c) >= 8) el("line", { x1: p.cx, y1: p.cy, x2: Math.max(c[0], Math.min(c[2], p.cx)), y2: c[1] > p.cy ? c[1] + 2 : c[3] - 2, stroke: "var(--muted)", "stroke-width": 1 }, s);
      el("text", { x: c[0], y: c[3] - 4, "font-size": fs, "font-weight": p.big ? 700 : 400, fill: p.state === "hot" ? "var(--gold)" : p.state === "pick" ? "var(--away)" : "var(--muted)" }, s, p.label);
    });
  }

  function renderBlock(b) {
    const span = [12, 8, 7, 6, 5, 4].includes(b.span) ? b.span : 12;
    const fn = BLOCKS[b.type] || BLOCKS.article;
    const div = document.createElement("div");
    div.className = `c${span}${b.rule_top ? " rule-top" : ""}`;
    div.innerHTML = fn(b);
    div.querySelectorAll("[data-chart]").forEach((h) => { const f = CHARTS[h.dataset.chart]; if (!f || !f(h)) h.remove(); });
    div.querySelectorAll("[data-pitch]").forEach((h) => drawPitch(h, b));
    div.querySelectorAll("[data-scatter]").forEach((h) => drawScatter(h, b));
    div.querySelectorAll("[data-bars]").forEach((h) => bars(h, b.items, b.title));
    if (b.type === "hero") div.style.marginTop = "-4px";
    return div;
  }

  /* ---------- 면 ---------- */
  function render() {
    const d = new Date(ISSUE.date + "T00:00:00+09:00");
    const dateLabel = `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일 ${WD[d.getDay()]}요일`;
    // 조간 기본 지면은 어두운 바탕 + 금색(사용자 결정 2026-12-08)
    document.documentElement.classList.add("gold");
    document.documentElement.dataset.theme = "dark";
    const NOLABEL = ISSUE.live ? (/-half$/.test(ISSUE.live) ? "전반 총정리" : "후반 총정리") : `제${ISSUE.no}호`;
    document.title = `전주성 조간 ${NOLABEL}`;
    $("#dl-no").textContent = NOLABEL;
    if (ISSUE.live) {
      // 경기 중 정리 글은 조간 제호 대신 JEONBUK MATCH HALF TIME / FULL TIME
      const m = (ISSUE.data && ISSUE.data.last) || {};
      const brand = /-half$/.test(ISSUE.live) ? "JEONBUK MATCH HALF TIME" : "JEONBUK MATCH FULL TIME";
      const vs = m.home ? `${m.home} vs ${m.away}` : "";
      document.title = `${brand}${vs ? " · " + vs : ""}`;
      const h1 = $(".mast h1");
      h1.textContent = brand;
      h1.classList.add("live");
      $(".ear.l").innerHTML = `${esc(m.comp ? m.comp.replace("K리그1", "하나은행 K리그1") : "")}<br>${esc(vs)}`;
      $("#ear-r").textContent = NOLABEL;
      $(".dateline span:last-child").textContent = m.comp ? m.comp.replace(/(\d+)R$/, "$1라운드") : "";
    }
    if (ISSUE.series && ISSUE.series.kind === "season") {
      // 2026 시즌결산 연재: 어두운 금색 지면 + 1/32 진행 띠
      const s = ISSUE.series, seq = s.seq || s.total - s.n + 1;
      document.title = `2026 시즌결산 ${seq}/${s.total} ${s.player || ""} · 전주성 조간 ${NOLABEL}`;
      $("#ear-r").innerHTML = `2026 SEASON REVIEW<br>${esc(seq)} / ${esc(s.total)}`;
      $(".dateline span:last-child").textContent = "2026 SEASON REVIEW";
      const dots = Array.from({ length: s.total }, (_, i) => `<i class="${i < seq ? "on" : ""}${i === seq - 1 ? " now" : ""}"></i>`).join("");
      let band = $("#season-band");
      if (!band) { band = document.createElement("div"); band.id = "season-band"; $("#strip").before(band); }
      band.innerHTML = `<div class="sb-l"><span class="sb-k">2026 SEASON REVIEW</span><span class="sb-t">올 시즌 1군 무대를 밟은 ${esc(s.total)}명, 출전 시간이 짧은 선수부터 하루 한 명</span></div>` +
        `<div class="sb-n">${esc(seq)}<span>/ ${esc(s.total)}</span></div>` +
        `<div class="sb-dots" style="grid-template-columns:repeat(${s.total},1fr)" aria-label="${s.total}명 중 ${seq}번째">${dots}</div>`;
    }
    $("#dl-date").textContent = dateLabel;
    if (ISSUE.special) {
      // 특집(예: 벤투의 전북)은 조간과 다른 제호를 쓴다
      const sp = ISSUE.special;
      document.title = sp.label ? `${sp.name} ${sp.label} · ${sp.part}` : `${sp.name} ${sp.seq}/${sp.total} · ${sp.part}`;
      $(".mast h1").textContent = sp.name;
      $(".mast .ear.l").innerHTML = esc(sp.ear || "전북현대 특집").replace(" / ", "<br>");
      $("#ear-r").innerHTML = sp.label ? `${esc(sp.label)}<br>${esc(sp.part)}` : `특집 ${esc(sp.seq)} / ${esc(sp.total)}<br>${esc(sp.part)}`; // label: 연재 밖의 특별호
      $("#dl-no").textContent = sp.label ? `${sp.label} · ${sp.part}` : `특집 ${sp.seq}편 · ${sp.part}`;
      $(".dateline span:last-child").textContent = sp.tagline || "SPECIAL";
    } else if (ISSUE.edition_note) $("#ear-r").innerHTML = `<span class="proto">${esc(ISSUE.edition_note)}</span><br>매일 07:00 발행`;
    $("#strip").innerHTML = (ISSUE.strip || []).map((s) => `<span>${esc(s)}</span>`).join("");
    const tabs = $("#tabs"), paper = $("#paper");
    tabs.innerHTML = ""; paper.innerHTML = "";
    const grid0 = document.createElement("div");
    grid0.className = "tabgrid";
    ISSUE.pages.forEach((p, i) => {
      const t = document.createElement("button");
      t.role = "tab"; t.id = "t" + (i + 1); t.setAttribute("aria-controls", "p" + (i + 1));
      t.textContent = i === 0 ? "1면" : `${i + 1}면 ${p.tab}`;
      t.title = t.textContent;
      grid0.appendChild(t);
      const sec = document.createElement("section");
      sec.className = "sheet"; sec.id = "p" + (i + 1); sec.setAttribute("role", "tabpanel"); sec.setAttribute("aria-labelledby", t.id);
      sec.innerHTML = `<div class="folio"><span><b>${i + 1}면</b> ${esc(p.tab)}</span><span>${esc(p.folio || `${ISSUE.live ? "" : "전주성 조간 "}${NOLABEL} · ${ISSUE.date.replace(/-/g, ".")}`)}</span></div>`;
      const grid = document.createElement("div");
      grid.className = "grid";
      (p.blocks || []).forEach((b) => { try { grid.appendChild(renderBlock(b)); } catch (e) { console.error(e, b); } });
      sec.appendChild(grid);
      paper.appendChild(sec);
    });
    const all = document.createElement("button");
    all.className = "all"; all.textContent = "한 번에 보기"; all.setAttribute("aria-pressed", "false");
    tabs.appendChild(all);
    tabs.appendChild(grid0);
    wireTabs(all);
  }

  function wireTabs(all) {
    const tabs = [...document.querySelectorAll("[role=tab]")], panels = [...document.querySelectorAll("[role=tabpanel]")];
    const mq = matchMedia("(max-width:760px)");
    let cur = 0;
    function show(i, focus) {
      cur = i;
      tabs.forEach((t, j) => { t.setAttribute("aria-selected", j === i); t.tabIndex = j === i ? 0 : -1; });
      if (mq.matches || EMBED || document.body.classList.contains("allview")) return;
      setAll(false);
      panels.forEach((p, j) => (p.hidden = j !== i));
      if (focus) tabs[i].focus();
      try { history.replaceState(null, "", location.search + "#p" + (i + 1)); } catch (e) {}
    }
    function go(i) { show(i); if (mq.matches || EMBED || document.body.classList.contains("allview")) panels[i].scrollIntoView({ behavior: "smooth" }); else window.scrollTo({ top: 0 }); }
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => go(i));
      t.addEventListener("keydown", (e) => { if (e.key === "ArrowRight") show((i + 1) % tabs.length, true); if (e.key === "ArrowLeft") show((i - 1 + tabs.length) % tabs.length, true); });
    });
    document.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => go(+b.dataset.go)));
    // 한 번에 보기: 켜져 있는 동안은 이 버튼만 강조하고 면 탭 강조는 끈다(.allon)
    function setAll(on) { all.setAttribute("aria-pressed", on); all.parentElement.classList.toggle("allon", on); }
    all.addEventListener("click", () => {
      const on = all.getAttribute("aria-pressed") !== "true";
      setAll(on); panels.forEach((p, j) => (p.hidden = !on && j !== cur));
      if (on) window.scrollTo({ top: 0 });
    });
    // ?all=1: 새 창에서 볼 때 면 나눔 없이 처음부터 끝까지 이어서 보여 준다
    const ALL = new URLSearchParams(location.search).has("all");
    if (ALL) document.body.classList.add("allview");
    function layout() { if (mq.matches || EMBED || ALL) panels.forEach((p) => (p.hidden = false)); else show(cur); }
    mq.addEventListener("change", layout);
    addEventListener("hashchange", () => { const h = /^#p(\d+)$/.exec(location.hash); if (h && +h[1] <= panels.length && +h[1] - 1 !== cur) go(+h[1] - 1); });
    const m = /^#p(\d+)$/.exec(location.hash);
    if (m && +m[1] <= panels.length) cur = +m[1] - 1;
    layout();
    if (m && mq.matches) panels[cur].scrollIntoView();
  }

  const MEASURE = new URLSearchParams(location.search).has("all");
  function markReady() {
    const imgs = [...document.images].filter((i) => !i.complete);
    Promise.all(imgs.map((i) => new Promise((r) => { i.onload = i.onerror = r; })))
      .then(() => (document.fonts ? document.fonts.ready : null))
      // data-h: 다 그린 뒤의 전체 높이. 게시 스크립트(post_special.py)가 창 없는 브라우저로 읽어 iframe 높이를 정한다
      .then(() => requestAnimationFrame(() => { document.documentElement.dataset.h = document.documentElement.scrollHeight; document.documentElement.dataset.ready = "1"; }));
  }

  /* 지난 호: 연도 → 월 → 호. 지금 보는 호가 있는 달만 펼친다. */
  function renderArchive(list, current) {
    const byYear = {};
    list.forEach((i) => {
      const [y, m] = i.date.split("-");
      ((byYear[y] = byYear[y] || {})[+m] = byYear[y][+m] || []).push(i);
    });
    const cy = current.date.slice(0, 4), cm = +current.date.slice(5, 7);
    const years = Object.keys(byYear).sort().reverse();
    $("#archive").innerHTML = `<h4>지난 호</h4>` + years.map((y) => {
      const months = Object.keys(byYear[y]).map(Number).sort((a, b) => b - a);
      const count = months.reduce((s, m) => s + byYear[y][m].length, 0);
      return `<details class="arc-y"${y === cy ? " open" : ""}><summary>${y}년 <small>${count}호</small></summary>` +
        months.map((m) => {
          const items = byYear[y][m].slice().reverse();
          return `<details class="arc-m"${y === cy && m === cm ? " open" : ""}><summary>${m}월 <small>${items.length}호</small></summary><ul>` +
            items.map((i) => {
              const d = i.date.slice(5).replace("-", "/");
              const here = String(i.no) === String(current.no) ? ' aria-current="page"' : "";
              return `<li><a href="?no=${encodeURIComponent(i.no)}"${here}><b>제${esc(i.no)}호</b> <span>${esc(d)}</span> ${esc(i.headline || "")}</a></li>`;
            }).join("") + `</ul></details>`;
        }).join("") + `</details>`;
    }).join("");
  }

  /* ---------- 불러오기 ---------- */
  async function getJSON(u) { const r = await fetch(u, { cache: "no-cache" }); if (!r.ok) throw new Error(u + " " + r.status); return r.json(); }
  async function boot() {
    try {
      const [idx, lib] = await Promise.all([getJSON("issues/index.json"), getJSON("img/library.json").catch(() => ({ images: {} }))]);
      LIB = lib.images || {};
      // 경기 중 정리 글(전반·후반 총정리): ?live=221-half
      const live = new URLSearchParams(location.search).get("live");
      if (live && /^[\w-]+$/.test(live)) {
        ISSUE = await getJSON(`live/${live}.json`);
        render();
        if (EMBED || MEASURE) markReady();
        return;
      }
      // 특집: ?sp=bento-1 (special/bento-1.json). 조간 목록에는 넣지 않는다
      const sp = new URLSearchParams(location.search).get("sp");
      if (sp && /^[\w-]+$/.test(sp)) {
        ISSUE = await getJSON(`special/${sp}.json`);
        render();
        if (EMBED || MEASURE) markReady();
        return;
      }
      const want = new URLSearchParams(location.search).get("no");
      const list = idx.issues || [];
      const pick = want != null ? list.find((i) => String(i.no) === want) : list.filter((i) => i.no > 0).slice(-1)[0] || list.slice(-1)[0];
      if (!pick) throw new Error("발행된 호가 없습니다");
      ISSUE = await getJSON(`issues/${pick.no}.json`);
      render();
      if (EMBED || MEASURE) markReady();
      renderArchive(list, pick);
    } catch (e) {
      $("#paper").innerHTML = `<p class="err">신문을 불러오지 못했습니다. (${esc(e.message)})</p>`;
    }
  }
  boot();
})();
