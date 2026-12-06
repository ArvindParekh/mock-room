// Reps (#/reps and #/rep/<id>): short, timed drills that make the Python and the building blocks automatic
// (scripts/reps.py). The overview shows today's queue and both decks; a rep opens in an editor with its tests on the
// side. The first time, the reference sits next to the editor and the user types it along; after that the user writes it from
// the blank signature, runs the tests, and the time is checked against the target. Loads before app.js and uses its
// helpers ($, post, icon, escHtml, fmt, notify, viewToken, shortDate) only when it runs.

// card: the rep on screen. mode: learn (type along) or recall (from memory). seconds: the time the user was working on it
// (the clock counts only while the page is in front of them and the user has typed or moved within IDLE_SECONDS, so a
// break with the tab open never makes a rep "slow"); wall: the time it was open. runs and errors: how many test
// runs it took and the kind of each failed one. done: the result once it's recorded, so a second Run can't record
// it twice. more: the user asked for the reps beyond today's budget too.
const rp = { data: null, card: null, mode: null, editor: null, timer: null, seconds: 0, wall: 0, runs: 0, errors: [],
             lastActive: 0, done: null, busy: false, last: null, token: 0, more: false };
const IDLE_SECONDS = 45;
const RP_LEVELS = { new: "Not started", learning: "Learning", fluent: "Known" };
const RP_DECKS = { python: "Python", blocks: "Building block", drill: "Drill" };

function initReps() {
  $("rep-run").onclick = () => (rp.done ? nextRep() : runRep());
  $("rep-show").onclick = () => showRep();
  splitView($("rep-layout"), $("rep-splitter"), "rep");
  document.addEventListener("keydown", (e) => {
    if ($("rep").hidden || !rp.card) return;
    // Ctrl+Enter outside the editor too (the editor has its own binding, below).
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); rp.done ? nextRep() : runRep(); }
  });
  document.addEventListener("visibilitychange", () => {
    if (!$("reps").hidden && document.visibilityState === "visible") loadReps();
  });
  // Anything the user does on a rep's page counts as working on it (reading the reference and moving the mouse included).
  for (const ev of ["keydown", "mousemove", "mousedown", "wheel"]) {
    document.addEventListener(ev, () => { if (!$("rep").hidden) rp.lastActive = Date.now(); }, { passive: true });
  }
}

async function rpCall(path, body = {}) {
  const r = await post(path, body);
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || "the server said no");
  return j;
}

// ---------------- the overview ----------------
async function renderReps() {
  closeRep();
  await loadReps();
}

async function loadReps() {
  const token = viewToken;
  try {
    const d = await rpCall("/api/reps");
    if (token !== viewToken) return;
    drawReps(d);
  } catch (e) {
    if (token !== viewToken) return;
    $("rp-title").textContent = "Reps didn't load.";
    $("rp-sub").textContent = `${e.message}.`;
  }
}

const rpTime = (s) => (s == null ? "" : fmt(s));
const rpTarget = (secs) => fmt(Math.round(secs));  // targets come from the server in seconds, their pace included
const rpMinutes = (m) => (m < 1 ? "under a minute" : `about ${Math.round(m)} minute${Math.round(m) === 1 ? "" : "s"}`);

function drawReps(d) {
  rp.data = d;
  const day = new Date(d.date + "T12:00");
  $("rp-eyebrow").textContent = "Reps · " + day.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  const q = d.queue;
  $("rp-title").textContent = q.length ? `${q.length} rep${q.length === 1 ? "" : "s"} today.` : d.done.length ? "Done for today." : "Nothing due today.";
  const sub = $("rp-sub");
  sub.textContent = [q.length ? capitalize(rpMinutes(d.minutes)) : "", d.streak > 1 ? `${d.streak}-day streak` : ""]
    .filter(Boolean).join(" · ");
  drawRepWhy(d);
  drawSetCards($("rp-sets"));
  drawRepFocus(d);
  drawCore(d);
  drawRepDone(d);
  drawDeck("blocks", d.decks.blocks);
  drawDeck("python", d.decks.python);
  $("rp-about").textContent = "On time: it comes back later. Over time: sooner. Answer shown: tomorrow."
    + (d.broken.length ? ` ${d.broken.length} rep file${d.broken.length === 1 ? "" : "s"} didn't load: ${d.broken.map((b) => b[0]).join(", ")}.` : "");
}

// The core: NeetCode's first target, each algorithm under five minutes from blank. One row each, in the order they
// come in, with every try plotted against the five-minute line.
const CORE_CHIP = { new: ["Not started", "none"], building: ["Learning", "mid"], under: ["Under 5:00", "good"], slipping: ["Slipped", "warn"] };
function drawCore(d) {
  const c = d.core, card = $("rp-core-card");
  card.hidden = !c || !c.total;
  if (card.hidden) return;
  $("rp-core-meta").textContent = `${c.under} of ${c.total} under ${rpTarget(c.bar)}`;
  $("rp-core-lede").textContent = `Goal: each under ${rpTarget(c.bar)} from a blank editor, ${c.meet} days in a row. Daily until then.`;
  const box = $("rp-core");
  box.replaceChildren();
  // Started first, each twin under the rep it twins (once that one is started, a new twin stays with it).
  const on = new Set(c.rows.filter((r) => r.status !== "new").map((r) => r.id));
  const started = c.rows.filter((r) => on.has(r.id) || (r.twin_of && on.has(r.twin_of)));
  const next = c.rows.filter((r) => !started.includes(r));
  const shown = rpOpen.core ? c.rows : [...started, ...next.slice(0, Math.max(2, 6 - started.length))];
  for (const r of shown) box.appendChild(coreRow(r, d, c.bar));
  if (shown.length < c.rows.length || rpOpen.core) {
    const more = document.createElement("button");
    more.type = "button"; more.className = "list-link rp-more";
    more.textContent = rpOpen.core ? "Show fewer" : `Show all ${c.rows.length}`;
    more.onclick = () => { rpOpen.core = !rpOpen.core; drawCore(d); };
    box.appendChild(more);
  }
}
function coreRow(r, d, bar) {
  const row = document.createElement("button");
  row.type = "button"; row.className = "rp-core-row" + (r.twin_of ? " rp-core-twin" : ""); row.dataset.status = r.status;
  row.innerHTML = `<span class="rp-name"></span><span class="rp-core-plot"></span><span class="rp-core-state"></span>`;
  row.querySelector(".rp-name").textContent = r.title;
  row.querySelector(".rp-core-plot").innerHTML = corePlot(r.times, bar);
  const [label, tone] = CORE_CHIP[r.status];
  const chip = document.createElement("span"); chip.className = "verdict-chip"; chip.dataset.tone = tone;
  chip.textContent = r.status === "building" && r.under_streak ? `${r.under_streak} of ${d.core.meet} days under ${rpTarget(bar)}` : label;
  row.querySelector(".rp-core-state").appendChild(chip);
  const recalls = r.times.filter((t) => t.mode === "recall" && !t.early);
  const twinOf = r.twin_of && d.core.rows.find((x) => x.id === r.twin_of);
  row.title = r.status === "new"
    ? `Not started. Comes in ${twinOf ? `right after ${twinOf.title}` : "on its own when its turn comes"}. Click to start now.`
    : `${recalls.length} from memory` + (r.best != null ? ` · best ${rpTime(r.best)}` : "")
      + (r.due ? ` · next ${r.due <= d.date ? "today" : shortDate(r.due)}` : "");
  row.onclick = () => openRepRoute({ id: r.id, mode: r.status === "new" ? "learn" : "recall" });
  return row;
}
// Every try, oldest first, on a 0 to 10 minute scale (longer ones sit at the top edge), with the five-minute line.
// Under it and right: mint. Right but over: blue. A miss: amber. Typed along: hollow. Extra practice the same day: faint.
function corePlot(times, bar) {
  const W = 132, H = 24, top = 3, bottom = H - 3, max = bar * 2;
  const pts = times.slice(-12);
  if (!pts.length) return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><line x1="0" x2="${W}" y1="${H / 2}" y2="${H / 2}" class="rp-core-bar"/></svg>`;
  const y = (s) => bottom - (Math.min(s ?? max, max) / max) * (bottom - top);
  // A fixed step, so the row fills in from the left as the tries add up: a timeline, not a spread.
  const step = pts.length > 1 ? Math.min(11, (W - 12) / (pts.length - 1)) : 0;
  const dots = pts.map((t, i) => {
    const cls = t.mode === "learn" ? "learn" : !t.ok ? "miss" : (t.seconds ?? max) <= bar ? "under" : "over";
    const label = `${shortDate(t.date)}: ${t.mode === "learn" ? "typed along" : t.ok ? "from memory" : "answer shown"}${t.seconds != null ? `, ${rpTime(t.seconds)}` : ""}${t.early ? " (extra, same day)" : ""}`;
    return `<circle cx="${6 + i * step}" cy="${y(t.seconds)}" r="4" class="${cls}${t.early ? " early" : ""}"><title>${escHtml(label)}</title></circle>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${pts.length} tries against the ${rpTarget(bar)} goal"><line x1="0" x2="${W}" y1="${y(bar)}" y2="${y(bar)}" class="rp-core-bar"/>${dots}</svg>`;
}

function repModeChip(mode) {
  const c = document.createElement("span");
  c.className = "verdict-chip"; c.dataset.tone = mode === "learn" ? "mid" : "none";
  c.textContent = mode === "learn" ? "Type along" : "From memory";
  return c;
}

function drawRepFocus(d) {
  const box = $("rp-focus");
  box.replaceChildren();
  const q = d.queue;
  const head = document.createElement("div");
  if (!q.length) {
    // The page title already says done or nothing due; this only says what's left to do.
    head.innerHTML = `<p class="eyebrow">Today</p><p class="pb-lede">${d.done.length ? "For extra practice, open any rep below that you're still learning."
        : "New reps come in a few a day. To do one now, open it below."}</p>`;
    box.appendChild(head);
    return;
  }
  const first = q[0];
  head.innerHTML = `<p class="eyebrow">Up next</p><h2 class="pb-name"></h2><p class="pb-lede"></p>`;
  head.querySelector(".pb-name").textContent = first.title;
  head.querySelector(".pb-lede").textContent = (first.mode === "learn"
    ? "New: type it along with the reference, then run the tests."
    : `From memory · goal ${rpTarget(first.target)}.`) + (first.routed ? " " + routedLine(first.routed) : "");
  box.appendChild(head);
  const row = document.createElement("div"); row.className = "pb-actions";
  const go = document.createElement("button");
  go.className = "cta"; go.type = "button";
  go.innerHTML = `<span class="cta-label">Start</span><span class="cta-icon">${icon("arrowRight")}</span>`;
  go.onclick = () => openRepRoute(first);
  row.appendChild(go);
  box.appendChild(row);
  const list = document.createElement("div"); list.className = "rp-queue";
  for (const it of q) list.appendChild(repRow(it, true));
  box.appendChild(list);
  drawLater(box, d);
}

// What didn't fit in today's budget: it stays due and comes first tomorrow, or now if the user asks.
function drawLater(box, d) {
  const later = d.later || [];
  if (!later.length) return;
  const p = document.createElement("div"); p.className = "rp-later";
  const t = document.createElement("span");
  t.textContent = `${later.length} more due, moved to tomorrow to keep today to about ${d.budget} minutes.`;
  const b = document.createElement("button"); b.type = "button"; b.className = "list-link";
  b.textContent = later.length === 1 ? "Do it now" : "Do them now";
  b.onclick = () => { rp.more = true; openRepRoute(d.queue.length ? d.queue[0] : later[0]); };
  p.append(t, b);
  box.appendChild(p);
}

// One line on why a rep is in today's queue, from the real work that pulled it in.
function routedLine(w) {
  if (w.source === "round" && w.quote) return `${capitalize(w.problem)} (${shortDate(w.date)}): ${w.quote}`;
  if (w.quote) return `On ${w.problem} (${shortDate(w.date)}), ${w.quote}`;
  return `You failed or needed hints on ${w.problem} (${shortDate(w.date)}).` + (w.toward ? ` A step toward ${w.toward}.` : "");
}

// "Why these": every way the reps adapted to them today, each with its reason.
function drawRepWhy(d) {
  const card = $("rp-why-card"), box = $("rp-why");
  if (!card) return;
  const a = d.adaptations || [];
  card.hidden = !a.length;
  box.replaceChildren();
  for (const x of a) {
    const row = document.createElement("div"); row.className = "rp-why-row";
    const w = document.createElement("b"); w.textContent = x.what;
    const y = document.createElement("span"); y.textContent = x.why;
    row.append(w, y);
    box.appendChild(row);
  }
}

function repRow(it, inQueue) {
  const row = document.createElement("button");
  row.type = "button"; row.className = "rp-row"; row.dataset.level = it.level;
  row.innerHTML = `<span class="rp-dot" aria-hidden="true"></span><span class="rp-name"></span><span class="rp-meta"></span>`;
  row.querySelector(".rp-name").textContent = it.title;
  const meta = row.querySelector(".rp-meta");
  if (inQueue) {
    meta.append(repModeChip(it.mode));
    const t = document.createElement("span"); t.className = "rp-time";
    t.textContent = it.routed ? (it.routed.source === "round" ? "from your round" : `after ${it.routed.problem}`) : (it.deck === "python" ? "Python" : "Block") + ` · goal ${rpTarget(it.target)}`;
    if (it.routed) t.title = routedLine(it.routed);
    meta.prepend(t);
  } else {
    const t = document.createElement("span"); t.className = "rp-time";
    // Kept short so the title isn't cut off; the tooltip spells it out.
    t.textContent = (it.best != null ? `${rpTime(it.best)} · ` : "") + `goal ${rpTarget(it.target)}`;
    t.title = (it.best != null ? `Best ${rpTime(it.best)}, goal ${rpTarget(it.target)}` : `Goal ${rpTarget(it.target)}`)
      + (it.variants ? `. ${it.variants} variant${it.variants === 1 ? "" : "s"}: from memory, it sometimes comes back changed.` : "");
    meta.append(t);
    if (it.due) {
      const due = document.createElement("span"); due.className = "rp-due";
      due.textContent = it.due <= rp.data.date ? "due" : shortDate(it.due);
      due.title = it.due <= rp.data.date ? "Due today" : `Next due ${shortDate(it.due)}`;
      meta.append(due);
    }
  }
  row.title = `${RP_LEVELS[it.level]}${it.tries ? ` · ${it.tries} tr${it.tries === 1 ? "y" : "ies"}` : ""}`;
  row.onclick = () => openRepRoute(it);
  return row;
}

// Done today: one row per rep (typing one along and then trying it from memory is one rep's day, not two), the
// latest try first, with each step it went through.
function drawRepDone(d) {
  $("rp-done-card").hidden = !d.done.length;
  const box = $("rp-done");
  box.replaceChildren();
  const byRep = new Map();
  for (const x of d.done) { if (!byRep.has(x.id)) byRep.set(x.id, []); byRep.get(x.id).push(x); }
  const reps = [...byRep.values()].sort((a, b) => (b[b.length - 1].at || "").localeCompare(a[a.length - 1].at || ""));
  const extra = d.done.filter((x) => x.early).length;
  $("rp-done-meta").textContent = `${reps.length} rep${reps.length === 1 ? "" : "s"}` + (extra ? ` · ${extra} extra` : "");
  for (const steps of reps) {
    const last = steps[steps.length - 1];
    const row = document.createElement("div"); row.className = "rp-row rp-row-static";
    row.innerHTML = `<span class="rp-name"></span><span class="rp-meta"><span class="rp-time"></span></span>`;
    row.querySelector(".rp-name").textContent = last.title;
    const t = row.querySelector(".rp-time");
    t.textContent = last.mode === "learn" ? rpTime(last.seconds) : `${rpTime(last.seconds)} · goal ${rpTarget(last.target)}`;
    const meta = row.querySelector(".rp-meta");
    for (const x of steps) meta.append(pbChip(...repVerdict(x)));
    if (steps.some((x) => x.early)) row.title = "Extra: done before it was due, so it doesn't change when the rep comes back.";
    box.appendChild(row);
  }
}
function repVerdict(x) {
  const core = !!(rp.data && rp.data.core && rp.data.core.rows.some((r) => r.id === x.id));
  if (x.mode === "learn") return x.ok ? ["Typed along", "mid"] : ["Typed, failing", "none"];
  if (!x.ok) return ["Answer shown", "none"];
  if (x.early) return [x.fast ? "Extra · on time" : "Extra · over time", "none"];
  // From the time itself: reps done before the core had its bar were scored against another target.
  if (core) return x.seconds != null && x.seconds <= 300 ? ["On time", "good"] : ["Over time", "mid"];
  return x.fast ? ["On time", "good"] : ["Over time", "mid"];
}
// "tomorrow", "Thursday" or "Dec 9", from the day it is.
function whenWords(iso, today) {
  const days = Math.round((new Date(iso + "T12:00") - new Date(today + "T12:00")) / 864e5);
  if (days <= 0) return "today";
  if (days === 1) return "tomorrow";
  if (days < 7) return new Date(iso + "T12:00").toLocaleDateString(undefined, { weekday: "long" });
  return shortDate(iso);
}

// A deck shows what the user has started and the next few new ones in roadmap order; the rest fold under "Show all".
const rpOpen = { python: false, blocks: false, core: false };
function drawDeck(deck, data) {
  const box = $("rp-" + deck);
  box.replaceChildren();
  const c = data.counts, total = data.reps.length;
  const meta = $(`rp-${deck}-meta`);
  meta.textContent = total ? `${c.fluent || 0} known · ${c.learning || 0} learning · ${c.new || 0} not started` : "none yet";
  meta.title = "Known: passed on time from memory, more than once.";
  const started = data.reps.filter((x) => x.level !== "new");
  const upcoming = data.reps.filter((x) => x.level === "new").slice(0, 5);
  const shown = rpOpen[deck] ? data.reps : [...started, ...upcoming];
  for (const it of shown) box.appendChild(repRow(it, false));
  if (shown.length < total || rpOpen[deck]) {
    const more = document.createElement("button");
    more.type = "button"; more.className = "list-link rp-more";
    more.textContent = rpOpen[deck] ? "Show fewer" : `Show all ${total}`;
    more.onclick = () => { rpOpen[deck] = !rpOpen[deck]; drawDeck(deck, data); };
    box.appendChild(more);
  }
}

// ---------------- one rep ----------------
// A rep in progress survives leaving the page or reloading it, the same day: their code, its clock, its runs.
const draftKey = (c, mode) => `mockroom.rep.${c.id}.${c.variant || "base"}.${mode}.${rp.data ? rp.data.date : ""}`;
function saveDraft() {
  if (!rp.card || rp.done || !rp.editor) return;
  try {
    sessionStorage.setItem(draftKey(rp.card, rp.mode), JSON.stringify({ code: rp.editor.value, seconds: rp.seconds,
      wall: rp.wall, runs: rp.runs, errors: rp.errors }));
  } catch (_) {}
}
function loadDraft(c, mode) {
  try { return JSON.parse(sessionStorage.getItem(draftKey(c, mode)) || "null"); } catch (_) { return null; }
}
function dropDraft(c, mode) {
  try { sessionStorage.removeItem(draftKey(c, mode)); } catch (_) {}
}
// The route says which rep, and "/learn" when it's typed along; a rep the user has never done is always typed along first.
function openRepRoute(it) {
  location.hash = `#/rep/${it.id}` + ((it.mode || (it.level === "new" ? "learn" : "recall")) === "learn" ? "/learn" : "");
}

async function openRep(id, mode) {
  closeRep();
  setView("rep");
  const token = ++rp.token;
  document.title = "Rep – Mock Room";
  $("rep-title").textContent = "Rep"; $("rep-sub").textContent = "";
  $("rep-task").innerHTML = ""; $("rep-side").replaceChildren();
  let c;
  try {
    c = await rpCall("/api/reps/card", { id, mode });
  } catch (e) {
    $("rep-task").innerHTML = `<p>Rep not found (${escHtml(e.message)}).</p>`;
    return;
  }
  if (token !== rp.token) return;
  if (!rp.data) { try { rp.data = await rpCall("/api/reps"); } catch (_) {} }
  if (token !== rp.token) return;
  const draft = loadDraft(c, mode);
  // Not due yet (the user opened it from a list): an extra rep, said as such when it's done.
  const row = rp.data ? [...rp.data.decks.python.reps, ...rp.data.decks.blocks.reps].find((x) => x.id === c.id) : null;
  rp.early = mode === "recall" && !!(row && row.due && row.due > rp.data.date);
  Object.assign(rp, { card: c, mode, seconds: draft ? draft.seconds || 0 : 0, wall: draft ? draft.wall || 0 : 0,
                     runs: draft ? draft.runs || 0 : 0, errors: draft ? draft.errors || [] : [], lastActive: Date.now(),
                     done: null, last: null, busy: false });
  $("rep-run").disabled = false;
  document.title = `${c.title} – Mock Room`;
  $("rep-title").textContent = c.title;
  const set = c.set ? await setFor(c.set) : null;
  if (token !== rp.token) return;
  rp.set = set;
  $("rep-back").href = set ? `#/set/${set.id}` : "#/reps";
  $("rep-back").title = set ? `Back to ${set.title}` : "Back to reps";
  $("rep-sub").textContent = set ? `${set.title} · ${set.items.findIndex((x) => x.id === c.id) + 1} of ${set.total}`
    : `${RP_DECKS[c.deck]}${c.core ? " · core" : ""} · ${mode === "learn" ? "type along" : c.variant ? "variant, from memory" : "from memory"}`;
  $("rep-clock-label").textContent = mode === "learn" ? "Typing along" : repClockLabel(c);
  $("rep-timer").textContent = fmt(rp.seconds);
  $("rep-clock").classList.remove("late");
  $("rep-show").hidden = mode === "learn";
  setRunButton("Run tests");
  drawRepTask(c, mode);
  if (mode === "learn") drawReference(c, "Reference");
  else drawTestsIntro(c);
  await mountRepEditor(draft && draft.code ? draft.code : c.starter, token);
  if (token !== rp.token) return;
  if (mode === "learn") colorizeReference();
  if (rp.editor) {
    rp.editor.onKey(() => { rp.lastActive = Date.now(); });
    rp.editor.onChange(() => { clearTimeout(rp.saveTimer); rp.saveTimer = setTimeout(saveDraft, 600); });
  }
  rp.timer = setInterval(() => {
    if (document.hidden || rp.done || token !== rp.token) return;
    rp.wall++;
    const idle = (Date.now() - rp.lastActive) / 1000 > IDLE_SECONDS;
    // Waiting on the room's test run isn't their time either.
    if (!idle && !rp.busy) rp.seconds++;
    $("rep-timer").textContent = fmt(rp.seconds);
    $("rep-clock").classList.toggle("paused", idle);
    $("rep-clock-label").textContent = idle ? "Paused"
      : mode === "learn" ? "Typing along" : repClockLabel(rp.card);
    $("rep-clock").classList.toggle("late", mode === "recall" && rp.seconds > rp.card.target);
    if (rp.wall % 10 === 0) saveDraft();
  }, 1000);
}

// A core rep's goal is NeetCode's bar (five minutes for everyone); any other's is its own target at their pace.
const repClockLabel = (c) => `Goal ${rpTarget(c.target)}`;

// Leaving a rep, or opening another: its clock and editor go, and the token changes, so anything still loading for
// it (the card, Monaco, a test run) sees it's stale when it lands. Called on every view change away from a rep.
function closeRep() {
  saveDraft();
  clearInterval(rp.timer); rp.timer = null;
  rp.token++;
  closeEditorOnly();
  rp.card = null; rp.busy = false;
}

// Each editor gets its own wrapper (the editor and its Vim status line), so one that finishes loading after the user has
// moved on can be removed whole without touching the editor that replaced it.
async function mountRepEditor(code, token) {
  closeEditorOnly();
  const wrap = document.createElement("div");
  wrap.className = "rep-mount";
  const el = document.createElement("div");
  el.className = "editor";
  wrap.appendChild(el);
  $("rep-editor").appendChild(wrap);
  const editor = new CoderpadEditor(el, "python", code, () => (rp.done ? nextRep() : runRep()));
  editor.wrap = wrap;
  rp.editor = editor;
  try { await editor.mount(); } catch (e) { notify("The editor failed to load: " + e.message); }
  if (token !== rp.token) { disposeEditor(editor); return; }
  // The cursor on the first body line (the indented one under the first docstring), ready to type.
  const ed = editor.ed;
  if (ed) {
    ed.updateOptions({ wordWrap: "on", wrappingIndent: "indent" });  // the task's docstring is long; keep it all in view
    const lines = code.split("\n");
    const at = code === rp.card.starter ? Math.min(rp.card.cursor || lines.length, lines.length) : lines.length;
    ed.setPosition({ lineNumber: at, column: (lines[at - 1] || "").length + 1 });
    ed.revealLineInCenterIfOutsideViewport(at);
    ed.focus();
  }
}
function closeEditorOnly() {
  if (rp.editor) disposeEditor(rp.editor);
  rp.editor = null;
}
function disposeEditor(editor) {
  if (editor.ed) { try { editor.ed.dispose(); } catch (_) {} }
  if (editor.wrap) editor.wrap.remove();
}

function setRunButton(label) {
  const b = $("rep-run");
  b.innerHTML = `${icon(label === "Run tests" ? "run" : "arrowRight")}${escHtml(label)}`;
  b.title = `${label} (Ctrl+Enter)`;
}

function drawRepTask(c, mode) {
  const box = $("rep-task");
  const fn = c.name || "it";
  const parts = [];
  box.classList.toggle("has-prompt", !!c.prompt);
  if (c.deck === "drill") {
    parts.push(`<p class="rep-from">Write <code>${escHtml(fn)}</code> from blank. Say the invariant before the loop, trace the smallest example, then run the tests. One change per run. ${c.tests} tests · goal ${rpTarget(c.target)}.</p>`);
    if (c.why) parts.push(`<p class="rep-why">${inlineMd(c.why)}</p>`);
    parts.push(`<div class="prose rep-prompt">${promptHtml(c.prompt)}</div>`);
    if (c.problem) parts.push(`<p class="rep-from">LeetCode: <a href="https://leetcode.com/problems/${encodeURIComponent(c.problem)}/" target="_blank" rel="noopener">${escHtml(titleFromSlug(c.problem))}</a>.</p>`);
    box.innerHTML = parts.join("");
    $("rep-kind").textContent = "Task";
    $("rep-task-sub").textContent = RP_DECKS[c.deck];
    return;
  }
  parts.push(`<p>${mode === "learn"
    ? `Type <code>${escHtml(fn)}</code> along with the reference on the right, then run the tests. Type it; don't paste it.`
    : c.twin_of && c.twin
      ? `Same problem as <b>${escHtml(c.twin.title)}</b>, done the other way. Write <code>${escHtml(fn)}</code> from memory. ${c.tests} tests · goal ${rpTarget(c.target)}.`
    : c.variant
      ? `A variant of <b>${escHtml(c.base_title)}</b>: the version you know won't pass as is. The task is in the editor. ${c.tests} tests · goal ${rpTarget(c.target)}.`
      : `Write <code>${escHtml(fn)}</code> from memory. ${c.tests} test${c.tests === 1 ? "" : "s"} · goal ${rpTarget(c.target)}.`}</p>`);
  if (mode === "recall" && c.pace > 1) parts.push(`<p class="rep-from">Goal adjusted to your pace (×${c.pace}).</p>`);
  if (c.why) parts.push(`<p class="rep-why">${inlineMd(c.why)}</p>`);
  if (c.problem) parts.push(`<p class="rep-from">LeetCode: <a href="https://leetcode.com/problems/${encodeURIComponent(c.problem)}/" target="_blank" rel="noopener">${escHtml(titleFromSlug(c.problem))}</a></p>`);
  box.innerHTML = parts.join("");
  $("rep-kind").textContent = mode === "learn" ? "Type along" : "From memory";
  $("rep-task-sub").textContent = RP_DECKS[c.deck];
}
// A drill's problem statement: paragraphs, "- " lists, and examples indented four spaces (shown as code, as written).
function promptHtml(text) {
  const lines = (text || "").split("\n"), out = [];
  const code = (l) => l.startsWith("    ");
  let i = 0;
  while (i < lines.length) {
    if (!lines[i].trim()) { i++; continue; }
    const buf = [];
    if (code(lines[i])) {
      // Examples one after another stay one block, blank lines and all.
      while (i < lines.length && (code(lines[i]) || (!lines[i].trim() && code(lines[i + 1] || "")))) buf.push(lines[i++].slice(4));
      out.push(`<pre class="rep-code rep-example">${escHtml(buf.join("\n"))}</pre>`);
    } else if (lines[i].startsWith("- ")) {
      while (i < lines.length && lines[i].startsWith("- ")) buf.push(`<li>${inlineMd(lines[i++].slice(2))}</li>`);
      out.push(`<ul>${buf.join("")}</ul>`);
    } else {
      while (i < lines.length && lines[i].trim() && !code(lines[i]) && !lines[i].startsWith("- ")) buf.push(lines[i++]);
      out.push(`<p>${inlineMd(buf.join(" "))}</p>`);
    }
  }
  return out.join("");
}
const titleFromSlug = (s) => s.split("-").map((w) => (w.length > 2 || w === "ii" ? w[0].toUpperCase() + w.slice(1) : w)).join(" ").replace(/\bIi\b/, "II");

function drawTestsIntro(c) {
  $("rep-side-title").textContent = "Tests";
  $("rep-side-sub").textContent = `${c.tests} to pass`;
  const box = $("rep-side");
  box.innerHTML = `<div class="rep-side-body"><p class="rep-hint"><span data-keys="ctrl enter"></span> runs the tests. When all ${c.tests} pass, your time is saved and the notes open here.</p>
    ${c.deck === "drill" ? `<p class="rep-hint">Stuck past ${rpTarget(c.target)}? <b>Show me</b> opens the answer. Then write it again from blank.</p>`
      : `<p class="rep-hint"><b>Show me</b> opens the reference. It counts as a miss: the rep comes back tomorrow.</p>`}</div>`;
  box.querySelectorAll("[data-keys]").forEach((el) => { el.innerHTML = keycaps(el.dataset.keys); el.classList.add("keys"); });
}

function notesHtml(c) {
  const li = (xs) => xs.map((x) => `<li>${inlineMd(x)}</li>`).join("");
  return (c.shape ? `<h4>The idea</h4><p>${inlineMd(c.shape)}</p>` : "")
    + (c.key_lines.length ? `<h4>Key lines</h4><ul>${li(c.key_lines)}</ul>` : "")
    + (c.mistakes.length ? `<h4>Mistakes to avoid</h4><ul>${li(c.mistakes)}</ul>` : "");
}

function drawReference(c, title, lead = "", after = "") {
  $("rep-side-title").textContent = title;
  $("rep-side-sub").textContent = "";
  const box = $("rep-side");
  box.innerHTML = `<div class="rep-side-body">${lead}<pre class="rep-code" id="rep-code"></pre>${twinHtml(c)}${after}<div class="prose rep-notes">${notesHtml(c)}</div></div>`;
  $("rep-code").textContent = c.reference;
  if (window.monaco) colorizeReference();
}
// The same problem done the other way (DFS or BFS), right under this one's code, with the lines that change marked.
// Only on the second of the pair (the server sends it there), and only where the reference already shows.
function twinHtml(c) {
  if (!c.twin) return "";
  const marked = new Set(c.twin.changed || []);
  const lines = c.twin.reference.replace(/\n+$/, "").split("\n")
    .map((l, i) => `<span class="rep-line${marked.has(i) ? " rep-diff" : ""}">${escHtml(l) || " "}</span>`).join("");
  return `<div class="rep-twin"><p class="rep-twin-head">Side by side: <b>${escHtml(c.twin.title)}</b></p>`
    + `<p class="rep-hint">Marked lines are the ones that differ.</p>`
    + `<pre class="rep-code rep-twin-code">${lines}</pre></div>`;
}
async function colorizeReference() {
  const el = $("rep-code");
  if (!el || !window.monaco || !rp.card) return;
  try { el.innerHTML = await monaco.editor.colorize(rp.card.reference, "python", { tabSize: 4 }); } catch (_) {}
}

async function runRep() {
  if (!rp.card || rp.busy || rp.done) return;
  const c = rp.card, token = rp.token;
  rp.busy = true;
  const btn = $("rep-run"); btn.disabled = true;
  if (rp.mode === "recall") { $("rep-side-title").textContent = "Tests"; $("rep-side-sub").textContent = "running…"; }
  let res;
  try {
    res = await rpCall("/api/reps/check", { id: c.variant || c.id, code: rp.editor ? rp.editor.value : "" });
  } catch (e) {
    if (token === rp.token) { notify("The tests didn't run: " + e.message); rp.busy = false; btn.disabled = false; }
    return;
  }
  if (token !== rp.token) return;  // the user moved on; the next rep reset busy and the button itself
  rp.busy = false; btn.disabled = false;
  if (rp.done) return;  // Show me landed while the tests ran: that's the result
  rp.last = res;
  rp.runs++;
  const ok = res.total > 0 && res.passed === res.total;
  if (ok) return finishRep(true);
  if (res.error_kind) rp.errors.push(res.error_kind);
  drawTestResults(res);
}

function drawTestResults(res) {
  const c = rp.card;
  const tests = res.tests || [];
  const failed = tests.filter((t) => t.status !== "passed");
  if (rp.mode === "learn") {
    // While typing along, the reference stays on top, where their eyes are; the results go under it.
    drawReference(c, "Reference", "", testSummaryHtml(res, failed));
    return;
  }
  $("rep-side-title").textContent = "Tests";
  $("rep-side-sub").textContent = `${res.passed} of ${res.total} passed`;
  $("rep-side").innerHTML = `<div class="rep-side-body">${testSummaryHtml(res, failed)}</div>`;
}

function testSummaryHtml(res, failed) {
  const where = (w) => (w ? `<span class="rep-test-line">line ${w.line}: <code>${escHtml(w.code)}</code></span>` : "");
  if (res.load_error) {
    // The file didn't load, so every test failing after it says nothing new: just the error, and where.
    return `<p class="rep-result" data-tone="warn">Your code failed before the tests ran.</p>
      <div class="rep-test" data-status="error"><span class="rep-test-why">${escHtml(res.load_error)}</span>${where(res.load_line)}</div>`;
  }
  const head = `<p class="rep-result" data-tone="${res.passed ? "mid" : "warn"}">${res.passed} of ${res.total} passed.</p>`;
  const missing = res.missing && res.missing.length ? `<p class="rep-hint">Not defined: <code>${res.missing.map(escHtml).join("</code>, <code>")}</code>.</p>` : "";
  // The same error on several tests is one problem: show it once, with how many tests it broke.
  const groups = [];
  for (const t of failed) {
    const key = t.status === "error" ? `${t.detail}|${t.line || ""}` : null;
    const g = key && groups.find((x) => x.key === key);
    if (g) g.n++;
    else groups.push({ key, t, n: 1 });
  }
  const rows = groups.slice(0, 5).map(({ t, n }) => `<div class="rep-test" data-status="${t.status}">`
    + (n > 1 ? `<span class="rep-test-count">${n} tests:</span>` : `<code class="rep-test-src">${escHtml(t.src)}</code>`)
    + (t.detail ? `<span class="rep-test-why">${escHtml(t.detail)}</span>` : "") + where(t.line ? t : null) + `</div>`).join("");
  const more = groups.length > 5 ? `<p class="rep-hint">${groups.slice(5).reduce((a, g) => a + g.n, 0)} more failing.</p>` : "";
  return head + missing + rows + more;
}

// Show me: the reference, as a miss. Then the user types it along once, which is the rep's learn step.
async function showRep() {
  if (!rp.card || rp.done || rp.busy || rp.mode !== "recall") return;
  await finishRep(false);
}

async function finishRep(ok) {
  const c = rp.card, token = rp.token, mode = rp.mode;
  rp.done = { ok };  // the clock skips while this is set, and runs again if saving fails
  let d;
  try {
    // queued: how much today's queue held (what's left plus what's done), so the reps can learn how many the user does.
    const queued = rp.data ? (rp.data.queue || []).length + new Set((rp.data.done || []).map((x) => x.id)).size : 0;
    // plan: the new reps the queue promised (the server keeps it from the day's first rep).
    const plan = rp.data ? (rp.data.queue || []).filter((x) => x.mode === "learn").map((x) => x.id) : [];
    d = await rpCall("/api/reps/done", { id: c.id, variant: c.variant, mode, ok, seconds: rp.seconds, wall: rp.wall,
                                         runs: rp.runs, errors: rp.errors, queued, plan });
  } catch (e) {
    notify("That rep wasn't saved: " + e.message);
    rp.done = null;
    return;
  }
  if (token !== rp.token) return;
  clearInterval(rp.timer);
  dropDraft(c, mode);
  rp.data = d;
  const after = [...d.decks.python.reps, ...d.decks.blocks.reps].find((x) => x.id === c.id);
  // The verdict is the one the server recorded (it allows a little grace and knows their pace), never a second guess.
  const mine = (d.done || []).filter((x) => x.id === c.id).pop();
  const fast = !!(mine && mine.fast);
  const when = after && after.due ? whenWords(after.due, d.date) : "later";
  let tone, line;
  if (c.deck === "drill") return finishDrill(c, d, ok);
  const passed = `All ${c.tests} passed in ${fmt(rp.seconds)}`, goal = rpTarget(c.target);
  if (mode === "learn") { tone = "mid"; line = "Passed. Tomorrow: from memory."; }
  else if (!ok) { tone = "warn"; line = "Back tomorrow. Type it along once now."; }
  else if (rp.early) { tone = "mid"; line = `${passed}. Extra practice: it wasn't due, so the schedule doesn't change. Next: ${when}.`; }
  else if (c.core) {
    const cr = d.core && d.core.rows.find((r) => r.id === c.id), meet = (d.core && d.core.meet) || 2;
    const streak = cr ? cr.under_streak : 0;
    if (fast && streak >= meet) { tone = "good"; line = `${passed}. Under ${goal} on ${streak} days in a row: goal met. Next: ${when}, sometimes as a variant.`; }
    else if (fast) { tone = "good"; line = `${passed}, under ${goal}. ${meet - streak} more day${meet - streak === 1 ? "" : "s"} like this meets the goal. Back ${when}.`; }
    else { tone = "mid"; line = `${passed}, over ${goal}. Goal: under ${goal} on ${meet} days in a row. Back ${when}.`; }
  }
  else if (fast) { tone = "good"; line = `${passed}: on time (goal ${goal}). Next: ${when}.`; }
  else { tone = "mid"; line = `${passed}, over the ${goal} goal. Back ${when}.`; }
  const lead = `<p class="rep-result" data-tone="${tone}">${escHtml(line)}</p>`
    + (mode === "recall" && !ok ? `<div class="rep-again"><button class="pill pill-white" id="rep-again" type="button">${icon("undo")}Type it along now</button></div>` : "");
  drawReference(c, "Reference", lead);
  const again = $("rep-again");
  // Type along the version that beat them: the variant, if it was one.
  if (again) again.onclick = () => { location.hash = `#/rep/${c.variant || c.id}/learn`; };
  $("rep-show").hidden = true;
  const next = nextQueued(d, c.id);
  setRunButton(next ? "Next rep" : "Back to reps");
  $("rep-clock-label").textContent = ok ? (mode === "learn" ? "Typed along" : fast ? "On time" : "Over time") : "Answer shown";
}

// A drill rep's result: passed or shown, the answer and its traps, then the next one in the drill (or write it again).
async function finishDrill(c, d, ok) {
  let next = null;
  if (c.set) { try { await loadSets(); } catch (_) {} }
  const set = c.set ? setById(c.set) : null;
  if (set) next = nextSetItem(set, c.id);
  const late = rp.seconds > c.target;
  const line = ok
    ? `All ${c.tests} passed in ${fmt(rp.seconds)}${rp.runs > 1 ? ` (${rp.runs} runs)` : ""}${late ? `, over the ${rpTarget(c.target)} goal` : ""}. Compare with the answer below.`
    : "Read the answer and its mistakes. Then write it again from blank.";
  const lead = `<p class="rep-result" data-tone="${ok ? (late ? "mid" : "good") : "warn"}">${escHtml(line)}</p>`
    + `<div class="rep-again"><button class="pill pill-white" id="rep-again" type="button">${icon("undo")}Write it again</button></div>`;
  drawReference(c, "Answer", lead);
  $("rep-again").onclick = () => openRep(c.id, "recall");
  $("rep-show").hidden = true;
  rp.drillNext = next;
  rp.set = set;
  setRunButton(set ? nextSetLabel(next) : "Back to reps");
  $("rep-clock-label").textContent = ok ? "Passed" : "Answer shown";
}

function nextQueued(d, current) {
  const list = (d.queue || []).concat(rp.more ? d.later || [] : []);
  return list.find((x) => x.id !== current) || null;
}
function nextRep() {
  const d = rp.data, cur = rp.card;
  if (cur && cur.deck === "drill") {
    if (rp.set && rp.drillNext) goSetItem(rp.set, rp.drillNext);
    else location.hash = rp.set ? `#/set/${rp.set.id}` : "#/reps";
    return;
  }
  const next = d && cur ? nextQueued(d, cur.id) : null;
  if (next) openRepRoute(next);
  else location.hash = "#/reps";
}

// ---------------- on Today ----------------
// A line at the top of the coding queue: today's reps, so the warm-up is one click from the day's plan.
async function drawTodayReps(box) {
  let d;
  try { d = await rpCall("/api/reps"); } catch (_) { return; }
  st.repsToday = d;
  if (st.today) drawDayStrip($("td-day"), st.today, d);
  const old = box.querySelector(".q-reps");
  if (old) old.remove();
  const a = document.createElement("a");
  a.className = "q-more q-reps"; a.href = "#/reps";
  const n = d.queue.length;
  a.innerHTML = `<span></span>${icon("arrowRight")}`;
  const b = document.createElement("b");
  b.textContent = n ? `${n} rep${n === 1 ? "" : "s"} first.` : d.done.length ? "Reps done." : "No reps due.";
  const core = d.core && d.core.total ? ` Core under 5:00: ${d.core.under} of ${d.core.total}.` : "";
  a.firstChild.append(b, n ? ` ${capitalize(rpMinutes(d.minutes))}.${core}` : core);
  box.prepend(a);
}
