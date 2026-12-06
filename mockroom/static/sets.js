// One-off sets (#/set/<id>, #/set/<id>/read/<item>): practice Claude put in the room for one occasion (tonight's
// loops, the notes before a screen), done in order and gone the day after its date. scripts/sets.py has the format.
// A set's code items open in the rep page; its read items open here; its links go wherever they point.
const sx = { data: null, token: 0 };

async function loadSets() {
  sx.data = await rpCall("/api/sets");
  return sx.data;
}
const setById = (id) => (sx.data ? sx.data.sets.find((s) => s.id === id) : null);
async function setFor(id) {
  if (!setById(id)) { try { await loadSets(); } catch (_) {} }
  return setById(id);
}

const SET_KIND = { code: "Problem", read: "Read", link: "Link" };
const SET_CHIP = { passed: ["Passed", "good"], shown: ["Answer shown", "none"], done: ["Done", "good"], broken: ["Didn't load", "warn"] };
const setFinished = (it) => it.status === "passed" || it.status === "done";

function setItemHref(s, it) {
  if (it.kind === "code") return `#/rep/${it.id}`;
  if (it.kind === "read") return `#/set/${s.id}/read/${it.id}`;
  return it.target.startsWith("?") ? "/" + it.target : it.target;
}
// The next thing to do: the first unfinished item after this one, else the first unfinished anywhere.
function nextSetItem(s, after) {
  const i = s.items.findIndex((x) => x.id === after);
  return s.items.slice(i + 1).find((x) => !setFinished(x) && x.status !== "broken")
    || s.items.find((x) => !setFinished(x) && x.status !== "broken" && x.id !== after) || null;
}
function goSetItem(s, it) {
  const href = setItemHref(s, it);
  if (href.startsWith("https://")) window.open(href, "_blank", "noopener");
  else location.href = href;
}
const nextSetLabel = (it) => (!it ? "Back to the set" : it.kind === "code" ? "Next problem" : `Next: ${it.title}`);

// "ends today", "ends tomorrow", "ends Thu, Dec 3": the last day it shows.
function setUntil(iso, today) {
  const days = Math.round((new Date(iso + "T12:00") - new Date(today + "T12:00")) / 864e5);
  if (days <= 0) return "ends today";
  if (days === 1) return "ends tomorrow";
  return "ends " + new Date(iso + "T12:00").toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
}

// One item as a row: number, title, and what's known (time against the clock, or done).
function setRow(s, it, i, withToggle) {
  const row = document.createElement("div");
  row.className = "rp-row set-row"; row.dataset.level = setFinished(it) ? "fluent" : it.status === "shown" ? "learning" : "new";
  const a = document.createElement("a");
  a.className = "set-row-main"; a.href = setItemHref(s, it);
  if (a.href.startsWith("https://")) { a.target = "_blank"; a.rel = "noopener"; }
  a.innerHTML = `<span class="rp-dot" aria-hidden="true"></span><span class="rp-name"></span>`;
  a.querySelector(".rp-name").textContent = `${i + 1}. ${it.title}`;
  if (it.broken) a.title = it.broken;
  const meta = document.createElement("span"); meta.className = "rp-meta";
  const t = document.createElement("span"); t.className = "rp-time";
  t.textContent = it.kind === "code" ? (it.best != null ? `${rpTime(it.best)} · ` : "") + (it.target ? `goal ${rpTarget(it.target)}` : "")
    : SET_KIND[it.kind];
  meta.append(t);
  if (SET_CHIP[it.status] && it.status !== "done") meta.append(pbChip(...SET_CHIP[it.status]));
  if (withToggle && it.kind !== "code") {
    const b = document.createElement("button");
    b.type = "button"; b.className = "pill set-done"; b.dataset.on = it.status === "done" ? "1" : "";
    b.textContent = it.status === "done" ? "Done" : "Mark done";
    if (it.status === "done") b.title = "Click to undo";
    b.onclick = async () => {
      try { sx.data = await rpCall("/api/sets/mark", { set: s.id, item: it.id, done: it.status !== "done" }); }
      catch (e) { notify("That didn't save: " + e.message); return; }
      drawSetPage(setById(s.id));
    };
    meta.append(b);
  } else if (it.status === "done") meta.append(pbChip(...SET_CHIP.done));
  row.append(a, meta);
  if (it.note && withToggle) {
    const n = document.createElement("p"); n.className = "set-note"; n.textContent = it.note;
    row.append(n);
  }
  return row;
}

// ---------------- the cards on Today and Reps ----------------
async function drawSetCards(box) {
  if (!box) return;
  let d;
  try { d = await loadSets(); } catch (_) { box.replaceChildren(); return; }
  box.replaceChildren();
  for (const s of d.sets) {
    const card = document.createElement("section");
    card.className = "core panel-list set-card";
    card.innerHTML = `<header class="list-head"><h3><a class="set-card-title"></a></h3><span class="list-meta"></span></header>
      <p class="rp-core-lede"></p><div class="rp-deck"></div>`;
    const title = card.querySelector(".set-card-title");
    title.textContent = s.title; title.href = `#/set/${s.id}`;
    card.querySelector(".list-meta").textContent = `${s.finished} of ${s.total} done · ${setUntil(s.until, d.date)}`;
    card.querySelector(".rp-core-lede").textContent = s.why;
    // Compact: what's left (the next three), so a set never pushes the day's plan off the screen.
    const rows = card.querySelector(".rp-deck");
    const left = s.items.map((it, i) => [it, i]).filter(([it]) => !setFinished(it)).slice(0, 3);
    for (const [it, i] of left) rows.appendChild(setRow(s, it, i, false));
    const more = document.createElement("a");
    more.className = "list-link rp-more"; more.href = `#/set/${s.id}`;
    more.textContent = left.length ? `Show all ${s.total}` : `All ${s.total} done · Open the set`;
    rows.appendChild(more);
    box.appendChild(card);
  }
}

// ---------------- the set's own page ----------------
async function openSet(id, item) {
  setView("set");
  const token = ++sx.token;
  $("st-body").replaceChildren();
  $("st-title").textContent = "One-off set"; $("st-sub").textContent = ""; $("st-eyebrow").textContent = "One-off set";
  let s;
  try { await loadSets(); s = setById(id); } catch (e) { $("st-sub").textContent = `It didn't load (${e.message}).`; return; }
  if (token !== sx.token) return;
  if (!s) {
    $("st-title").textContent = "This set has ended.";
    $("st-sub").textContent = "Sets go away the day after their end date. Your results are kept.";
    return;
  }
  if (item) return drawSetRead(s, item, token);
  drawSetPage(s);
}

function drawSetPage(s) {
  if (!s) return;
  document.title = `${s.title} – Mock Room`;
  $("st-eyebrow").textContent = `One-off set · ${setUntil(s.until, sx.data.date)}`;
  $("st-title").textContent = s.title;
  $("st-sub").textContent = s.why;
  const body = $("st-body");
  body.replaceChildren();
  if (s.intro) {
    const intro = document.createElement("div"); intro.className = "prose set-intro";
    intro.innerHTML = setMd(s.intro);
    body.appendChild(intro);
  }
  const card = document.createElement("section");
  card.className = "core panel-list";
  card.innerHTML = `<header class="list-head"><h3>In order</h3><span class="list-meta">${s.finished} of ${s.total} done</span></header><div class="rp-deck"></div>`;
  const rows = card.querySelector(".rp-deck");
  s.items.forEach((it, i) => rows.appendChild(setRow(s, it, i, true)));
  const next = nextSetItem(s, null);
  const go = document.createElement("div"); go.className = "set-go";
  if (next) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "pill pill-white";
    b.innerHTML = `${icon("arrowRight")}${escHtml(s.finished ? `Continue: ${next.title}` : `Start: ${next.title}`)}`;
    b.onclick = () => goSetItem(s, next);
    go.appendChild(b);
  } else {
    go.innerHTML = `<p class="rep-result" data-tone="good">All ${s.total} done.</p>`;
  }
  body.append(card, go);
}

async function drawSetRead(s, itemId, token) {
  let r;
  try { r = await rpCall("/api/sets/read", { set: s.id, item: itemId }); }
  catch (e) { $("st-sub").textContent = `That didn't open (${e.message}).`; return; }
  if (token !== sx.token) return;
  const it = s.items.find((x) => x.id === itemId);
  document.title = `${r.title} – Mock Room`;
  $("st-eyebrow").innerHTML = `<a href="#/set/${encodeURIComponent(s.id)}">${escHtml(s.title)}</a> · ${s.items.indexOf(it) + 1} of ${s.total}`;
  $("st-title").textContent = r.title;
  $("st-sub").textContent = r.note || r.path;
  const body = $("st-body");
  body.replaceChildren();
  const doc = document.createElement("article");
  doc.className = "prose set-read";
  doc.innerHTML = r.markdown ? setMd(r.text) : `<pre class="rep-code">${escHtml(r.text)}</pre>`;
  const bar = document.createElement("div"); bar.className = "set-go";
  const done = document.createElement("button");
  done.type = "button"; done.className = "pill pill-white";
  const after = () => {
    const next = nextSetItem(setById(s.id) || s, itemId);
    done.innerHTML = `${icon("arrowRight")}${escHtml(next ? `Done · ${nextSetLabel(next)}` : "Done · back to the set")}`;
    done.onclick = async () => {
      try { if (it.status !== "done") sx.data = await rpCall("/api/sets/mark", { set: s.id, item: itemId, done: true }); }
      catch (e) { notify("That didn't save: " + e.message); return; }
      const fresh = setById(s.id) || s, n = nextSetItem(fresh, itemId);
      if (n) goSetItem(fresh, n); else location.hash = `#/set/${s.id}`;
    };
  };
  after();
  bar.appendChild(done);
  body.append(doc, bar);
}

// The room's markdown (mdToHtml), plus tables, which a card or a note often has and mdToHtml doesn't.
function setMd(text) {
  const out = [], buf = [];
  const flush = () => { if (buf.length) { out.push(mdToHtml(buf.join("\n"))); buf.length = 0; } };
  const lines = text.split("\n");
  for (let i = 0; i < lines.length; i++) {
    if (/^\s*\|/.test(lines[i])) {
      flush();
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      i--;
      const cells = (l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const body = rows.filter((l) => !/^\s*\|[\s:|-]+\|?\s*$/.test(l));
      const [head, ...rest] = body;
      out.push(`<table class="set-table"><thead><tr>${cells(head).map((c) => `<th>${inlineMd(c)}</th>`).join("")}</tr></thead><tbody>`
        + rest.map((l) => `<tr>${cells(l).map((c) => `<td>${inlineMd(c)}</td>`).join("")}</tr>`).join("") + "</tbody></table>");
    } else buf.push(lines[i]);
  }
  flush();
  return out.join("\n");
}
