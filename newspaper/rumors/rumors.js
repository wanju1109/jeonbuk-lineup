/* 이적 루머 타임라인: rumors.json을 선수별·날짜별·팀별로 묶어 보여 준다.
   주소 파라미터: ?p=이름(그 선수 카드로), ?view=date|club, ?dir=in|out|stay|coach, ?q=검색어 */
(() => {
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const DIR = { in: "영입설", out: "이탈설", stay: "재계약", coach: "감독" };
  const RANK = { 설: 0, 보도: 1, 단독: 2, 반박: 3, 오피셜: 4 };
  const WD = "일월화수목금토";
  const md = (d) => `${+d.slice(5, 7)}.${+d.slice(8, 10)}`;
  const longDate = (d) => { const x = new Date(d + "T00:00:00+09:00"); return `${x.getFullYear()}년 ${x.getMonth() + 1}월 ${x.getDate()}일 ${WD[x.getDay()]}요일`; };

  const params = new URLSearchParams(location.search);
  const state = { view: params.get("view") || "player", dir: params.get("dir") || "", q: params.get("q") || "", p: params.get("p") || "" };
  let EV = [];

  function sync() {
    const u = new URLSearchParams();
    if (state.view !== "player") u.set("view", state.view);
    if (state.dir) u.set("dir", state.dir);
    if (state.q) u.set("q", state.q);
    if (state.p) u.set("p", state.p);
    try { history.replaceState(null, "", location.pathname + (u.toString() ? "?" + u : "")); } catch (e) {}
  }

  function filtered() {
    const q = state.q.replace(/\s/g, "");
    return EV.filter((e) => (!state.dir || e.direction === state.dir) &&
      (!q || (e.player + (e.club || "") + e.title + e.outlet).replace(/\s/g, "").includes(q)));
  }

  function row(e, withWho) {
    return `<li class="s-${esc(e.stage)}"><time datetime="${esc(e.date)}">${md(e.date)}</time><span class="st st-${esc(e.stage)}">${esc(e.stage)}</span>` +
      `<span class="t">${withWho ? `<a class="who" href="?p=${encodeURIComponent(e.player)}">${esc(e.player)}</a>` : ""}${esc(e.title)}</span>` +
      (e.note ? `<p class="n">${esc(e.note)}</p>` : "") +
      `<span class="o"><a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.outlet)}</a>${e.club && withWho ? ` · ${esc(e.club)}` : ""}</span></li>`;
  }

  // 지금 상태: 마지막 사건 기준. 오피셜이 하나라도 있으면 확정, 마지막이 반박이면 반박, 아니면 진행 중
  function status(list) {
    const last = list[list.length - 1];
    if (list.some((e) => e.stage === "오피셜")) return ["done", "확정", `오피셜 ${md(list.filter((e) => e.stage === "오피셜").pop().date)}`];
    if (last.stage === "반박") return ["denied", "반박됨", `마지막 소식 ${md(last.date)}`];
    if (last.stage === "설") return ["", "설", `마지막 소식 ${md(last.date)}`];
    return ["", "진행 중", `마지막 소식 ${md(last.date)}`];
  }

  function byPlayer(ev) {
    const g = new Map();
    ev.forEach((e) => { if (!g.has(e.player)) g.set(e.player, []); g.get(e.player).push(e); });
    const cards = [...g.entries()].map(([name, list]) => {
      list.sort((a, b) => a.date.localeCompare(b.date) || RANK[a.stage] - RANK[b.stage]);
      return { name, list, last: list[list.length - 1].date };
    }).sort((a, b) => b.last.localeCompare(a.last) || b.list.length - a.list.length);
    return `<div class="rt-grid">${cards.map(({ name, list }) => {
      const [cls, big, small] = status(list);
      const ph = list.find((e) => e.photo);
      const dirs = [...new Set(list.map((e) => DIR[e.direction]))].join(" · ");
      const clubs = [...new Set(list.map((e) => e.club).filter(Boolean))].join(", ");
      return `<article class="rt-card${state.p === name ? " hl" : ""}" id="pl-${encodeURIComponent(name)}">
        <div class="rt-head"><div class="rt-ph">${ph ? `<img src="${esc(ph.photo)}" alt="" loading="lazy" onerror="this.replaceWith(document.createTextNode('${esc(name[0])}'))">` : esc(name[0])}</div>
          <div><h2><a href="?p=${encodeURIComponent(name)}">${esc(name)}</a></h2><div class="rt-sub">${esc(dirs)}${clubs ? ` · ${esc(clubs)}` : ""} · 소식 ${list.length}건</div></div>
          <div class="rt-status ${cls}"><b>${big}</b>${small}</div></div>
        <ol class="rt-tl">${list.map((e) => row(e, false)).join("")}</ol></article>`;
    }).join("")}</div>`;
  }

  function grouped(ev, key, title) {
    const g = new Map();
    ev.forEach((e) => { const k = key(e); if (!g.has(k)) g.set(k, []); g.get(k).push(e); });
    return [...g.entries()].map(([k, list]) => `<section class="rt-day"><h2>${esc(title(k))}<small>${list.length}건</small></h2><ol class="rt-tl">${list.map((e) => row(e, true)).join("")}</ol></section>`).join("");
  }

  function render() {
    document.querySelectorAll(".rt-views button").forEach((b) => b.setAttribute("aria-selected", b.dataset.view === state.view));
    document.querySelectorAll(".rt-dirs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.dir === state.dir));
    $("#rt-q").value = state.q;
    const ev = filtered();
    const main = $("#rt-main");
    if (!ev.length) { main.innerHTML = `<p class="rt-empty">조건에 맞는 소식이 없습니다.</p>`; return; }
    if (state.view === "date") {
      const s = [...ev].sort((a, b) => b.date.localeCompare(a.date) || a.player.localeCompare(b.player));
      main.innerHTML = grouped(s, (e) => e.date, longDate);
    } else if (state.view === "club") {
      const cnt = {}; ev.forEach((e) => (cnt[e.club || "-"] = (cnt[e.club || "-"] || 0) + 1));
      const s = [...ev].sort((a, b) => (a.club ? 0 : 1) - (b.club ? 0 : 1) || cnt[b.club || "-"] - cnt[a.club || "-"] || (a.club || "").localeCompare(b.club || "") || a.date.localeCompare(b.date));
      main.innerHTML = grouped(s, (e) => e.club || "-", (k) => (k === "-" ? "상대 구단 없음 (재계약·결별·감독 등)" : k));
    } else {
      main.innerHTML = byPlayer(ev);
      if (state.p) { const el = document.getElementById("pl-" + encodeURIComponent(state.p)); if (el) el.scrollIntoView({ block: "start" }); }
    }
  }

  document.querySelectorAll(".rt-views button").forEach((b) => b.addEventListener("click", () => { state.view = b.dataset.view; state.p = ""; sync(); render(); }));
  document.querySelectorAll(".rt-dirs button").forEach((b) => b.addEventListener("click", () => { state.dir = b.dataset.dir; sync(); render(); }));
  let t; $("#rt-q").addEventListener("input", (e) => { clearTimeout(t); t = setTimeout(() => { state.q = e.target.value.trim(); state.p = ""; sync(); render(); }, 150); });
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href^='?p=']"); if (!a) return;
    e.preventDefault(); state.p = decodeURIComponent(a.getAttribute("href").slice(3)); state.view = "player"; state.q = ""; state.dir = ""; sync(); render();
  });

  fetch("rumors.json?t=" + Date.now()).then((r) => r.json()).then((d) => {
    EV = d.events || [];
    $("#dl-upd").textContent = d.updated ? `${d.updated} 갱신` : "";
    $("#dl-cnt").textContent = `소식 ${EV.length}건 · ${new Set(EV.map((e) => e.player)).size}명`;
    render();
  }).catch(() => { $("#rt-main").innerHTML = `<p class="rt-empty">자료를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>`; });
})();
