// Protocol (#/protocol): the 45 minutes of a coding round, practiced (scripts/protocol.py). The order, today's edge
// hunts, the drills that run part of a round out loud in the room, and their edge list's blind spots across hunts.
// An edge hunt (#/hunt/<id>) is a problem the user doesn't solve: they write only the tests, and they're run against the
// correct solution and several almost-right ones. Loads before app.js and uses its helpers ($, post, escHtml, icon,
// fmt, notify, viewToken, setView, CoderpadEditor) only when it runs.

const PT_PHASES = [
  { min: "0–5", name: "Understand", moves: ["Restate it in your words, with a tiny example", "Ask the input size and value range",
    "Ask about edge cases, and write them on the pad"], for: "problem solving · verification" },
  { min: "5–12", name: "Plan", moves: ["Brute force and its Big-O", "Where it wastes work", "A better idea and its Big-O", "Ask “shall I code it?”"],
    for: "problem solving", note: "n ≤ 20: 2ⁿ is fine · n ≈ 3,000: n² is borderline · n ≥ 10⁵: n log n or n" },
  { min: "12–32", name: "Code", moves: ["Narrate decisions, not keystrokes", "Say what you expect before you run"], for: "coding · communication" },
  { min: "32–40", name: "Test", moves: ["Run the example with print(out == expected)", "Run every case on your edge list",
    "Wrong? Trace the code line by line"], for: "verification" },
  { min: "40–45", name: "Wrap up", moves: ["Final time and space, and why", "Your questions"], for: "problem solving" },
];
const PT_DRILLS = [
  { kind: "opening", title: "Opening", minutes: 12, what: "Minutes 0–12, no constraints given. Restate → ask → edge list → brute force → better idea → ask to code.",
    scores: "Graded on each Understand and Plan move, and on whether you asked about the input's edge cases." },
  { kind: "testing", title: "Testing", minutes: 12, what: "Minutes 32–40, an almost-right solution in the editor. Expected output → run the example with == → run your edge list → find the breaking input → trace it to the line → fix.",
    scores: "Graded on each Test move, and on whether you fixed the bug." },
];
const ht = { id: null, card: null, editor: null, seconds: 0, timer: null, token: 0, busy: false, result: null };

function initProtocol() {
  $("ht-check").onclick = checkHunt;
  splitView($("ht-layout"), $("ht-splitter"), "hunt");
}

async function renderProtocol() {
  const token = viewToken;
  drawPhases();
  drawDrills();
  let d;
  try {
    const r = await post("/api/protocol", {});
    d = await r.json();
    if (!r.ok) throw new Error(d.error || "the server said no");
  } catch (e) {
    if (token !== viewToken) return;
    $("pt-focus").innerHTML = `<p class="pb-lede">The hunts didn't load (${escHtml(e.message)}).</p>`;
    return;
  }
  if (token !== viewToken) return;
  const day = new Date(d.date + "T12:00");
  $("pt-eyebrow").textContent = "Protocol · " + day.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  drawHuntFocus(d);
  drawKinds(d);
  drawAllHunts(d);
  drawRoundsProtocol();
}

function drawPhases() {
  const ol = $("pt-phases");
  if (ol.children.length) return;
  for (const p of PT_PHASES) {
    const li = document.createElement("li");
    li.className = "pt-phase";
    li.innerHTML = `<p class="pt-min"></p><p class="pt-name"></p><ul class="pt-moves"></ul><p class="pt-for"></p>${p.note ? `<p class="pt-note"></p>` : ""}`;
    li.querySelector(".pt-min").textContent = p.min + " min";
    li.querySelector(".pt-name").textContent = p.name;
    for (const m of p.moves) { const x = document.createElement("li"); x.textContent = m; li.querySelector(".pt-moves").appendChild(x); }
    li.querySelector(".pt-for").textContent = p.for;
    if (p.note) li.querySelector(".pt-note").textContent = p.note;
    ol.appendChild(li);
  }
}

function drawDrills() {
  const box = $("pt-drills");
  box.replaceChildren();
  for (const d of PT_DRILLS) {
    const row = document.createElement("div");
    row.className = "pt-drill";
    row.innerHTML = `<div><p class="pt-drill-title"></p><p class="pt-drill-what"></p><p class="pt-drill-scores"></p></div>
      <button class="pill pill-white" type="button">${icon("mic")}Start</button>`;
    row.querySelector(".pt-drill-title").textContent = `${d.title} · ${d.minutes} min`;
    row.querySelector(".pt-drill-what").textContent = d.what;
    row.querySelector(".pt-drill-scores").textContent = d.scores;
    row.querySelector("button").onclick = () => startDrill(d.kind);
    box.appendChild(row);
  }
}

// Today's hunts: the next one big, the rest as a list, what's done with its score.
function drawHuntFocus(d) {
  const box = $("pt-focus");
  box.replaceChildren();
  const head = document.createElement("div");
  head.innerHTML = `<p class="eyebrow">Edge hunt${d.today.length > 1 ? "s" : ""} today</p>`;
  box.appendChild(head);
  const next = d.today[0];
  if (!next) {
    const p = document.createElement("p"); p.className = "pb-lede";
    p.textContent = d.done.length ? `Done today: ${doneList(d.done)}. Nothing else due.`
      : d.total ? "Nothing due today." : "No hunts yet.";
    box.appendChild(p);
    return;
  }
  const h = document.createElement("h2"); h.className = "pt-next-title"; h.textContent = next.title;
  const p = document.createElement("p"); p.className = "pb-lede";
  p.textContent = next.again
    ? `${next.last.caught < next.last.total ? `Your tests missed ${next.last.total - next.last.caught} of ${next.last.total} last time.`
      : `${next.last.wrong} wrong test${next.last.wrong === 1 ? "" : "s"} last time.`} Write the list from scratch.`
    : "Don't solve it. Write one assert per input that could break a solution.";
  const go = document.createElement("a");
  go.className = "cta"; go.href = `#/hunt/${next.id}`;
  go.innerHTML = `<span class="cta-label">Start</span><span class="cta-icon">${icon("arrowRight")}</span>`;
  const meta = document.createElement("span"); meta.className = "pt-next-meta";
  meta.textContent = `${d.today.length} to do · about ${d.minutes} min`;
  const row = document.createElement("div"); row.className = "pt-next-go"; row.append(go, meta);
  box.append(h, p, row);
  if (d.done.length) {
    const done = document.createElement("p"); done.className = "pt-done-line";
    done.textContent = `Done today: ${doneList(d.done)}.`;
    box.appendChild(done);
  }
}

const doneList = (done) => done.map((x) => `${x.title} (${x.today.caught} of ${x.today.total} caught)`).join("; ");

// Each kind of edge the user has faced, worst first: the list the user forgets, from evidence.
function drawKinds(d) {
  const box = $("pt-kinds");
  box.replaceChildren();
  const faced = d.kinds.filter((k) => k.faced);
  $("pt-blind-meta").textContent = faced.length ? `${faced.length} edge types · worst first` : "from your hunts";
  if (!faced.length) {
    const p = document.createElement("p"); p.className = "pt-empty";
    p.textContent = "Your hunt results show here, by type of edge case, worst first.";
    box.appendChild(p);
    return;
  }
  for (const k of faced) {
    const row = document.createElement("div");
    row.className = "pt-kind";
    row.dataset.tone = k.rate >= 0.8 ? "good" : k.rate >= 0.6 ? "mid" : "warn";
    row.innerHTML = `<span class="pt-kind-name"></span><span class="pt-kind-bar"><i></i></span><span class="pt-kind-n"></span>`;
    row.querySelector(".pt-kind-name").textContent = k.label;
    row.querySelector(".pt-kind-bar i").style.width = `${Math.round(k.rate * 100)}%`;
    row.querySelector(".pt-kind-n").textContent = `${k.caught} of ${k.faced}`;
    row.title = `Caught ${k.caught} of ${k.faced} almost-right solutions that break on ${k.label}.`;
    box.appendChild(row);
  }
}

function drawAllHunts(d) {
  const box = $("pt-all");
  box.replaceChildren();
  $("pt-all-meta").textContent = `${d.hunts.filter((h) => h.tries).length} of ${d.total} done`;
  for (const h of d.hunts) {
    const a = document.createElement("a");
    a.className = "pt-hunt-row"; a.href = `#/hunt/${h.id}`;
    a.innerHTML = `<span class="pt-hunt-dot" aria-hidden="true"></span><span class="pt-hunt-name"></span><span class="pt-hunt-meta"></span>`;
    a.dataset.state = !h.last ? "new" : h.last.caught === h.last.total && !h.last.wrong ? "clean" : "missed";
    a.querySelector(".pt-hunt-name").textContent = h.title;
    a.querySelector(".pt-hunt-meta").textContent = h.last ? `${h.last.caught} of ${h.last.total}${h.last.wrong ? ` · ${h.last.wrong} wrong` : ""}` : `${Math.round(h.minutes)} min`;
    box.appendChild(a);
  }
}

// A drill is a short coding round with its own brief: the room's setup sheet, preset (app.js openSheet).
function startDrill(kind) {
  location.hash = "#/";
  openSheet("coding", { drill: kind });
}

// ---------------- one hunt ----------------

async function openHunt(id) {
  setView("hunt");
  const token = ++ht.token;
  document.title = "Edge hunt – Mock Room";
  $("ht-title").textContent = "Edge hunt"; $("ht-prompt").textContent = ""; $("ht-sig").textContent = "";
  $("ht-side").replaceChildren(); $("ht-side-sub").textContent = "";
  let c;
  try {
    const r = await post("/api/protocol/card", { id });
    c = await r.json();
    if (!r.ok) throw new Error(c.error || "not found");
  } catch (e) {
    $("ht-prompt").textContent = `That hunt isn't here (${e.message}).`;
    return;
  }
  if (token !== ht.token) return;
  const draft = store.get("hunt." + id, null);
  Object.assign(ht, { id, card: c, seconds: draft ? draft.seconds || 0 : 0, result: null, busy: false });
  document.title = `${c.title} – Mock Room`;
  $("ht-title").textContent = c.title;
  $("ht-sig").textContent = c.signature.replace(/^def\s+/, "").replace(/:\s*$/, "");
  $("ht-prompt").innerHTML = huntPrompt(c.prompt);
  $("ht-clock-label").textContent = `Goal ${fmt(c.minutes * 60)}`;
  $("ht-check").disabled = false;
  drawHuntIntro(c);
  const wrap = document.createElement("div"); wrap.className = "rep-mount";
  const el = document.createElement("div"); el.className = "editor"; wrap.appendChild(el);
  $("ht-editor").replaceChildren(wrap);
  const editor = new CoderpadEditor(el, "python", draft && draft.code ? draft.code : c.starter, () => checkHunt());
  editor.wrap = wrap;
  ht.editor = editor;
  try { await editor.mount(); } catch (e) { notify("The editor failed to load: " + e.message); }
  if (token !== ht.token) { if (editor.ed) editor.ed.dispose(); return; }
  if (editor.ed) {
    const lines = editor.ed.getValue().split("\n");
    editor.ed.setPosition({ lineNumber: lines.length, column: 1 });
    editor.ed.focus();
  }
  editor.onChange(() => { clearTimeout(ht.saveTimer); ht.saveTimer = setTimeout(saveHunt, 600); });
  $("ht-timer").textContent = fmt(ht.seconds);
  // The clock counts time with this page in front of them, as on a rep.
  ht.timer = setInterval(() => {
    if (document.hidden || ht.id !== id || ht.result) return;
    ht.seconds += 1;
    $("ht-timer").textContent = fmt(ht.seconds);
    $("ht-timer").parentElement.classList.toggle("over", ht.seconds > c.minutes * 60);
  }, 1000);
}

function closeHunt() {
  if (!ht.id) return;
  saveHunt();
  clearInterval(ht.timer); ht.timer = null;
  ht.token++;
  if (ht.editor && ht.editor.ed) { try { ht.editor.ed.dispose(); } catch (_) {} }
  ht.editor = null; ht.id = null;
}

function saveHunt() {
  if (!ht.id || !ht.editor) return;
  store.set("hunt." + ht.id, { code: ht.editor.ed ? ht.editor.ed.getValue() : ht.editor.value, seconds: ht.seconds });
}

// The problem as written: paragraphs, and the indented example lines kept as code.
function huntPrompt(text) {
  return text.split(/\n{2,}/).map((block) => /^\s{2,}/.test(block)
    ? `<pre class="ht-example">${escHtml(block.replace(/^\s{4}/gm, ""))}</pre>` : `<p>${inlineMd(block.replace(/\n/g, " "))}</p>`).join("");
}

function drawHuntIntro(c) {
  const box = $("ht-side");
  box.innerHTML = `<div class="ht-intro">
    <p><b>${c.mutants} almost-right solutions</b> pass the example. Each breaks on one type of input.</p>
    <p class="ht-keys"><span class="keys" data-keys="ctrl enter"></span> checks your tests.</p></div>`;
  hydrateKeys && hydrateKeys(box);
  $("ht-side-title").textContent = "What your tests catch";
}

async function checkHunt() {
  if (!ht.editor || ht.busy) return;
  const code = ht.editor.ed ? ht.editor.ed.getValue() : ht.editor.value;
  const id = ht.id, btn = $("ht-check");
  ht.busy = true; btn.disabled = true; btn.classList.add("loading");
  $("ht-side-sub").textContent = "running…";
  let j;
  try {
    const r = await post("/api/protocol/check", { id, code, seconds: ht.seconds });
    j = await r.json();
    if (!r.ok) throw new Error(j.error || "the check didn't run");
  } catch (e) {
    j = { error: e.message };
  } finally {
    btn.classList.remove("loading");
  }
  if (ht.id !== id) return;
  ht.busy = false; btn.disabled = false;
  $("ht-side-sub").textContent = "";
  if (j.error) {
    $("ht-side").innerHTML = `<div class="ht-intro"><p class="ht-error">${escHtml(j.error)}</p></div>`;
    return;
  }
  ht.result = j;
  store.set("hunt." + id, null);
  drawHuntResult(j);
}

function drawHuntResult(j) {
  const box = $("ht-side");
  const clean = j.caught === j.total && !j.wrong.length;
  $("ht-side-title").textContent = clean ? `All ${j.total} caught` : `${j.caught} of ${j.total} caught`;
  $("ht-side-sub").textContent = `${j.tests} test${j.tests === 1 ? "" : "s"} · ${fmt(ht.seconds)}`;
  const wrong = j.wrong.map((w) => `<li class="ht-wrong"><code>${escHtml(w.src)}</code><span>${w.got !== undefined && w.got !== null
    ? `The correct answer is <code>${escHtml(w.got)}</code>.`
    : escHtml(w.detail || "Fails on the correct solution.")}</span></li>`).join("");
  const rows = j.mutants.map((m) => `<li class="ht-mut" data-caught="${m.caught}">
      <span class="ht-mut-mark">${icon(m.caught ? "check" : "x")}</span>
      <span class="ht-mut-body"><b>${escHtml(m.label)}</b><span>${m.caught ? `Caught by line ${m.by.join(", ")}.` : inlineMd(capitalize(m.why))}</span></span></li>`).join("");
  const model = j.model.map((t) => `<li><code>${escHtml(t.src.replace(/\s*#\s*[a-z-]+\s*$/, ""))}</code><span>${escHtml(t.label)}</span></li>`).join("");
  box.innerHTML = `
    <div class="ht-score" data-clean="${clean}"><p>${clean ? "Each one fails at least one of your tests." : j.caught === j.total
      ? `All caught, but ${j.wrong.length === 1 ? "1 test would" : `${j.wrong.length} tests would`} also fail a correct solution. Fix ${j.wrong.length === 1 ? "it" : "them"}.`
      : `${j.total - j.caught} passed your tests. Add their inputs to your edge list.`}</p></div>
    ${wrong ? `<h4 class="ht-h">Wrong expectations</h4><ul class="ht-wrongs">${wrong}</ul>` : ""}
    <h4 class="ht-h">The almost-right solutions</h4><ul class="ht-muts">${rows}</ul>
    <details class="ht-model"><summary>A complete test list, to compare</summary><ul>${model}</ul></details>
    <div class="ht-actions"><button class="ghost" type="button" id="ht-again">Try again</button>
      <a class="cta" href="#/protocol"><span class="cta-label">Back to Protocol</span><span class="cta-icon">${icon("arrowRight")}</span></a></div>`;
  $("ht-again").onclick = () => { const id = ht.id; ht.seconds = 0; ht.result = null; store.set("hunt." + id, null); openHunt(id); };
}

// What the room's scorers saw of the protocol in their coding rounds (the drills and full rounds), when there is any.
async function drawRoundsProtocol() {
  const card = $("pt-rounds-card");
  let d;
  try {
    const r = await post("/api/protocol/rounds", {});
    if (!r.ok) { card.hidden = true; return; }
    d = await r.json();
  } catch (_) { card.hidden = true; return; }
  if (!d.steps || !d.steps.length) { card.hidden = true; return; }
  card.hidden = false;
  $("pt-rounds-meta").textContent = `last ${d.rounds} rounds and drills`;
  const box = $("pt-rounds");
  box.replaceChildren();
  for (const s of d.steps) {
    const row = document.createElement("div");
    row.className = "pt-kind";
    const rate = s.done / s.seen;
    row.dataset.tone = rate >= 0.8 ? "good" : rate >= 0.5 ? "mid" : "warn";
    row.innerHTML = `<span class="pt-kind-name"></span><span class="pt-kind-bar"><i></i></span><span class="pt-kind-n"></span>`;
    row.querySelector(".pt-kind-name").textContent = s.label;
    row.querySelector(".pt-kind-bar i").style.width = `${Math.round(rate * 100)}%`;
    row.querySelector(".pt-kind-n").textContent = `${s.done} of ${s.seen}`;
    box.appendChild(row);
  }
}
