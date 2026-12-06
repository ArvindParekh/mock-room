// The Practice view (#/problems): one problem after another, picked for them from the practice bank
// (scripts/practice.py), until the user stops. There are no sets: each next problem is picked when the user asks for it, from their
// history as it is then, so a fail on one shapes the next.
//
// In front: the current problem (open), or the one the user just finished with what it was and a Next button. Below: what
// the user did recently, each one reopenable. On the side: what the next problems draw from (mixed, one pattern, a
// company) and where each pattern stands. The user solves on LeetCode, where Pair logs the solve and can hand them the next
// one; when the user comes back to this window the page reloads its state. Pattern names stay folded until a problem is
// done or skipped: spotting the pattern is the skill the mixed stream trains. Loads before app.js and uses its
// helpers ($, post, icon, escHtml, segmented, RESULTS, notify, confirmAlert, shortDate) only when it runs.

// view: the id of a recent problem the user opened from the list (null shows the current one).
// seq: bumped by every change the user makes, so a reload that started before it can't draw over it with older state.
const pb = { data: null, view: null, busy: false, lastRow: null, seq: 0, refreshMode: () => {}, touched: false };

// [the one-line note, the detail in its tooltip]
const PB_MODE_NOTES = {
  mixed: ["Patterns hidden, weighted toward your shaky ones.",
    "From patterns you've started, at your level (How hard). Shaky patterns, ones you haven't done lately and what companies ask most come up more. In any 10 in a row: no pattern twice, at most 1 new pattern, and a warm-up first each day."],
  track: ["One pattern, named, starting with the problem that teaches it.",
    "For a pattern that's new to you. After a few, switch back to Mixed."],
  company: ["This company's most-tagged problems, patterns hidden.", "Never the same pattern twice in a row."],
};
const PB_LEVELS = { new: "not started", untested: "old solves only, not redone", shaky: "shaky", okay: "okay", strong: "strong" };
const PB_TONES = { cold: "good", recall: "good", hint: "mid", fail: "warn" };

function initProblems() {
  pb.refreshMode = segmented($("pb-mode"), "Kind");
  for (const id of ["pb-mode", "pb-track", "pb-company", "pb-premium"]) {
    $(id).addEventListener("change", () => { pb.touched = true; syncProblemStart(); });
  }
  $("pb-go").onclick = () => nextProblem(focusFromControls());
  // Back from LeetCode (Pair logged the solve there, and maybe picked the next one): show what changed.
  const back = () => { if (!$("problems").hidden && document.visibilityState === "visible") loadProblems(); };
  window.addEventListener("focus", back);
  document.addEventListener("visibilitychange", back);
  document.addEventListener("keydown", (e) => {
    if ($("problems").hidden || e.ctrlKey || e.metaKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)
        || document.querySelector("dialog[open]") || !$("palette").hidden || !pb.data) return;
    const it = shownItem();
    if (e.key === "o" && it) { e.preventDefault(); window.open(it.url, "_blank", "noopener"); }
    if (e.key === "n" && pb.data.current && pb.data.current.state !== "todo" && !pb.view) { e.preventDefault(); nextProblem(sideFocus()); }
  });
}

async function pbCall(path, body = {}) {
  if (path !== "/api/problems") pb.seq++;
  const r = await post(path, body);
  const j = await r.json();
  // Again on the way back: a reload that set off while this change was in flight could carry the state before it.
  if (path !== "/api/problems") pb.seq++;
  if (!r.ok) throw new Error(j.error || "the server said no");
  return j;
}

async function renderProblems() {
  pb.view = null;
  await loadProblems();
}

async function loadProblems() {
  const token = viewToken, seq = pb.seq;
  try {
    const d = await pbCall("/api/problems");
    if (token !== viewToken || seq !== pb.seq) return;
    drawProblems(d);
  } catch (e) {
    if (token !== viewToken) return;
    $("pb-title").textContent = "Practice didn't load.";
    $("pb-sub").textContent = `${e.message}.`;
  }
}

const allItems = (d) => (d.current ? [d.current] : []).concat(d.recent);
function shownItem() {
  const d = pb.data;
  if (!d) return null;
  return (pb.view && allItems(d).find((i) => i.id === pb.view)) || d.current;
}

function drawProblems(d) {
  const prev = pb.data && pb.data.current;
  pb.data = d;
  // A new current problem (Pair picked it, or Next did) brings them back from whatever the user was rereading.
  if (pb.view && (!allItems(d).some((i) => i.id === pb.view) || (prev && d.current && prev.id !== d.current.id))) pb.view = null;
  drawProblemHead(d);
  drawPbLoop(d);
  drawFocus(d);
  drawRecent(d);
  drawProblemStart(d);
  drawLevel(d);
  drawGaps(d);
  drawPatterns(d);
  drawSpotting(d);
  const b = d.bank;
  $("pb-sources").textContent = `${b.total} problems from the NeetCode 250, Grind 169, LeetCode Top Interview 150, LeetCode 75, `
    + `Sean Prashad's patterns and company tags. A hint or a fail comes back as a review on Today.`;
}

// The loop first: yesterday's problems again, from blank, then their siblings (loop.js draws the rows).
function drawPbLoop(d) {
  const lp = d.loop, card = $("pb-loop-card"), box = $("pb-loop");
  const has = lp && (lp.again.length || lp.next.length);
  card.hidden = !has;
  box.replaceChildren();
  if (!has) return;
  $("pb-loop-meta").textContent = `about ${Math.round(lp.minutes / 5) * 5} min`;
  drawLoop(box, { ...lp, done: [], tomorrow: [] }, async (p, result, row) => {
    for (const b of row.querySelectorAll("button")) b.disabled = true;
    try {
      const r = await post("/api/log", { slug: p.slug, result });
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || "the server said no");
      await loadProblems();
    } catch (e) {
      for (const b of row.querySelectorAll("button")) b.disabled = false;
      notify(`Couldn't log ${p.name}: ${e.message}.`);
    }
  });
}

function sessionLine(se) {
  if (!se.done && !se.skipped) return "";
  const r = se.results || {};
  const res = [r.cold && `${r.cold} cold`, r.hint && `${r.hint} hint`, r.fail && `${r.fail} fail`].filter(Boolean);
  const parts = [se.done && `${se.done} done` + (res.length ? ` (${res.join(", ")})` : ""), se.skipped && `${se.skipped} skipped`].filter(Boolean);
  return `today ${parts.join(", ")}` + (se.named ? ` · pattern named ${se.named_right} of ${se.named}` : "");
}

function drawProblemHead(d) {
  const g = d.goal, cur = d.current;
  const day = new Date(d.date + "T12:00");
  $("pb-eyebrow").textContent = "Practice · " + day.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  $("pb-title").textContent = !cur ? "Problems picked for you."
    : pb.view ? "An earlier problem." : cur.state === "todo" ? "Your next problem." : "Done. Another?";
  const sub = $("pb-sub");
  sub.innerHTML = "";
  const b = document.createElement("b"); b.textContent = `${g.solved} of ${g.target}`;
  sub.append(b, [" solved", `${g.week} in the last 7 days`, g.eta && `on pace for ${shortDate(g.eta)}`, sessionLine(d.session)]
    .filter(Boolean).join(" · "));
  if (d.due_reviews) {
    const a = document.createElement("a"); a.href = "#/today"; a.className = "pb-inline-link";
    a.textContent = `${d.due_reviews} review${d.due_reviews === 1 ? "" : "s"} due on Today`;
    sub.append(" · ", a);
  }
  let bar = sub.nextElementSibling;
  if (!bar || !bar.classList.contains("pb-goal")) { bar = document.createElement("div"); bar.className = "pb-goal"; bar.innerHTML = "<i></i>"; sub.after(bar); }
  bar.firstChild.style.width = Math.min(100, 100 * g.solved / g.target) + "%";
  bar.title = `${g.solved} of your ${g.target}-problem goal`;
}

function pbChip(text, tone) {
  const c = document.createElement("span");
  c.className = "verdict-chip"; c.dataset.tone = tone; c.textContent = text;
  return c;
}
const resultChip = (it) => it.state === "done" ? pbChip(RESULTS[it.result]?.[0] || it.result, PB_TONES[it.result] || "none") : pbChip("Skipped", "none");

function drawFocus(d) {
  const box = $("pb-focus");
  box.replaceChildren();
  if (!d.current) {
    box.innerHTML = `<h2 class="pb-name">One problem at a time.</h2>
      <p class="pb-lede">Picked from the ${d.bank.ready} you're ready for, pattern hidden. Solve it on LeetCode; Pair logs it and hands you the next.</p>`;
    const row = document.createElement("div"); row.className = "pb-actions";
    row.appendChild(ctaButton("Get a problem", () => nextProblem(focusFromControls())));
    box.appendChild(row);
    return;
  }
  const it = shownItem(), cur = d.current;
  if (pb.view && it.id !== cur.id) {
    const back = document.createElement("button");
    back.type = "button"; back.className = "pb-back";
    back.innerHTML = `${icon("back")}<span>Back to ${cur.state === "todo" ? "your current problem" : "the latest one"}</span>`;
    back.onclick = () => { pb.view = null; drawFocus(d); drawRecent(d); drawProblemHead(d); };
    box.appendChild(back);
  } else if (cur.state === "todo" && d.recent[0] && d.recent[0].state !== "todo" && d.recent[0].finished === d.date) {
    box.appendChild(justNow(d.recent[0]));
  }
  const head = document.createElement("p");
  head.className = "eyebrow pb-eyebrow";
  head.textContent = [itemWhen(it, d), it.difficulty, it.label, it.premium && "Premium"].filter(Boolean).join(" · ");
  const name = document.createElement("h2"); name.className = "pb-name";
  const a = document.createElement("a"); a.href = it.url; a.target = "_blank"; a.rel = "noopener"; a.textContent = it.title;
  a.title = `Open it on ${it.site} (O)`;
  name.appendChild(a);
  box.append(head, name);
  if (it.state === "todo" && it.current) drawOpen(box, it);
  else if (it.state === "todo") {
    // An old pick the user never finished (a log the user undid, say): it's no longer the one in play, so nothing here acts on it.
    const p = document.createElement("p"); p.className = "pb-lede";
    p.textContent = "Never finished, and no longer your current problem. Open it on LeetCode to go back to it.";
    box.appendChild(p);
  } else drawReveal(box, it, it.id === cur.id);
}

const isToday = (it, d) => it.at.slice(0, 10) === d.date || new Date(it.at).toDateString() === new Date(d.date + "T12:00").toDateString();
function itemWhen(it, d) {
  const today = allItems(d).filter((x) => isToday(x, d)).reverse();
  const n = today.findIndex((x) => x.id === it.id);
  return n >= 0 ? `Problem ${n + 1} today` : `From ${shortDate(new Date(it.at).toLocaleDateString("en-CA"))}`;
}

// The one the user just finished, in a line, when Pair has already handed them the next: what it was, without leaving.
function justNow(it) {
  const s = document.createElement("button");
  s.type = "button"; s.className = "pb-justnow";
  s.innerHTML = `<span class="pb-justnow-label">Just now</span><span class="pb-justnow-main"><b></b><span></span></span>`;
  s.querySelector("b").textContent = it.title;
  s.querySelector(".pb-justnow-main span").textContent = it.state === "done"
    ? `${RESULTS[it.result]?.[0] || it.result}. It was ${it.reveal.pattern}` + (it.guess ? (it.reveal.right ? "; you named it." : `; you said ${it.guess}.`) : ".")
    : `Skipped. It was ${it.reveal.pattern}.`;
  s.appendChild(resultChip(it));
  s.title = "Read what it was";
  s.onclick = () => openRecent(it.id);
  return s;
}

function ctaButton(label, onclick, iconName = "arrowRight") {
  const b = document.createElement("button");
  b.type = "button"; b.className = "cta";
  b.innerHTML = `<span class="cta-label"></span><span class="cta-icon">${icon(iconName)}</span>`;
  b.firstChild.textContent = label;
  b.onclick = onclick;
  return b;
}

function drawOpen(box, it) {
  if (it.accepted) {
    const lede = document.createElement("p"); lede.className = "pb-lede";
    lede.textContent = `Accepted on ${it.site}, but not logged yet.`;
    box.appendChild(lede);
  }
  if (it.mode !== "track") {
    const g = document.createElement("div"); g.className = "pb-guess";
    if (it.seen && !it.guess) {
      g.innerHTML = `<p class="pb-guessed"><span>You saw its pattern when you skipped it.</span></p>`;
    } else if (it.guess) {
      g.innerHTML = `<p class="pb-guessed">${icon("check")}<span>You said <b></b>. The answer shows when it's done.</span></p>`;
      g.querySelector("b").textContent = it.guess;
    } else {
      g.innerHTML = `<p class="pb-guess-q">What kind of problem is it? Answer before you code.</p><div class="pb-chips" role="group" aria-label="Your guess"></div>`;
      for (const c of pb.data.categories) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "pb-chip"; b.textContent = c;
        b.onclick = () => guessProblem(it, c, g);
        g.lastChild.appendChild(b);
      }
    }
    box.appendChild(g);
  }
  const row = document.createElement("div"); row.className = "pb-actions";
  const go = document.createElement("a");
  go.className = "cta"; go.href = it.url; go.target = "_blank"; go.rel = "noopener";
  go.innerHTML = `<span class="cta-label">Solve on ${it.site}</span><span class="cta-icon">${icon("external")}</span>`;
  const skip = document.createElement("button");
  skip.type = "button"; skip.className = "ghost"; skip.textContent = "Skip it";
  skip.title = "Shows its pattern, so it won't come back hidden";
  skip.onclick = () => skipProblem(it, skip);
  row.append(go, skip);
  box.appendChild(row);
  // Pair logs a LeetCode solve itself; these are for a solve it didn't see (NeetCode, the extension off).
  const man = document.createElement("div"); man.className = "pb-manual";
  if (it.accepted) man.classList.add("pb-manual-ask");
  man.innerHTML = `<span>${it.accepted ? "How did it go?" : "Solved it elsewhere?"}</span><span class="q-log" role="group"></span>`;
  for (const r of ["cold", "hint", "fail"]) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "q-result"; b.dataset.result = r;
    b.textContent = RESULTS[r][0]; b.title = RESULTS[r][1];
    b.onclick = () => logProblem(it, r, man);
    man.lastChild.appendChild(b);
  }
  box.appendChild(man);
}

function drawReveal(box, it, isCurrent) {
  const r = it.reveal;
  const verdict = document.createElement("div"); verdict.className = "pb-verdict";
  verdict.appendChild(resultChip(it));
  if (it.state === "skipped" && isCurrent) {
    const u = document.createElement("button");
    u.type = "button"; u.className = "pill pill-small"; u.innerHTML = `${icon("undo")}Undo skip`;
    u.onclick = async () => {
      u.disabled = true;
      try { drawProblems(await pbCall("/api/problems/skip", { slug: it.slug, undo: true })); }
      catch (e) { notify(e.message); loadProblems(); }
    };
    verdict.appendChild(u);
  }
  if (it.minutes) { const m = document.createElement("span"); m.className = "pb-mins"; m.textContent = `${it.minutes} min`; verdict.appendChild(m); }
  if (isCurrent && pb.lastRow && pb.lastRow.id === it.id && it.state === "done") {
    const u = document.createElement("button");
    u.type = "button"; u.className = "pill pill-small"; u.innerHTML = `${icon("undo")}Undo`;
    u.onclick = () => undoProblemLog(u);
    verdict.appendChild(u);
  }
  box.appendChild(verdict);

  const was = document.createElement("div"); was.className = "pb-was";
  was.innerHTML = `<p class="pb-was-label">It was</p><p class="pb-pattern"><b></b><span></span></p><p class="pb-guess-result" hidden></p>`;
  was.querySelector("b").textContent = r.pattern;
  was.querySelector(".pb-pattern span").textContent = r.category;
  if (it.guess) {
    const g = was.querySelector(".pb-guess-result");
    g.hidden = false; g.dataset.right = r.right;
    g.textContent = r.right ? `You said ${it.guess}: right.` : `You said ${it.guess}: wrong.`;
  }
  box.appendChild(was);

  const facts = document.createElement("dl"); facts.className = "pb-facts";
  const fact = (k, v) => { if (v == null || v === "") return; const dt = document.createElement("dt"); dt.textContent = k; const dd = document.createElement("dd"); dd.append(v); facts.append(dt, dd); };
  fact("How to spot it", r.signal);
  fact("The idea", r.twist);
  if (r.builds_on.length) {
    const span = document.createElement("span");
    r.builds_on.forEach((b, i) => {
      if (i) span.append(", ");
      const a = document.createElement("a"); a.href = b.url; a.target = "_blank"; a.rel = "noopener"; a.textContent = b.title;
      span.append(a);
      if (b.result) span.append(` (${(RESULTS[b.result]?.[0] || { seen: "solved before", accepted: "solved" }[b.result] || b.result).toLowerCase()})`);
    });
    fact("Builds on", span);
  }
  fact("Why you got it", r.why);
  if (r.companies) {
    const top = r.at.map(([c]) => c).slice(0, 4);
    fact("Asked at", `${r.companies} compan${r.companies === 1 ? "y" : "ies"}` + (top.length ? `, most often ${top.join(", ").replace(/, ([^,]*)$/, " and $1")}` : "") + ".");
  }
  if (r.lists.length) fact("On", r.lists.join(", ") + ".");
  box.appendChild(facts);

  const links = document.createElement("div"); links.className = "pb-links";
  for (const [label, href] of [["Solutions on LeetCode", r.solutions], ["Solution video", r.video]]) {
    const a = document.createElement("a"); a.className = "q-sol"; a.href = href; a.target = "_blank"; a.rel = "noopener"; a.textContent = label;
    links.appendChild(a);
  }
  box.appendChild(links);

  if (isCurrent) {
    const row = document.createElement("div"); row.className = "pb-actions";
    const next = ctaButton("Next problem", () => nextProblem(sideFocus()));
    next.title = "N";
    row.append(next);
    box.appendChild(row);
  }
}

function openRecent(id) {
  pb.view = id;
  drawFocus(pb.data); drawRecent(pb.data); drawProblemHead(pb.data);
  $("pb-focus").scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function drawRecent(d) {
  const card = $("pb-set-card"), box = $("pb-set");
  card.hidden = !d.recent.length;
  if (!d.recent.length) return;
  $("pb-set-title").textContent = "Recent";
  $("pb-set-meta").textContent = d.session.done ? `${d.session.done} done today` : "";
  box.replaceChildren();
  let day = null;
  for (const it of d.recent) {
    const label = isToday(it, d) ? "Today" : new Date(it.at).toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
    if (label !== day) {
      day = label;
      const h = document.createElement("p"); h.className = "pb-day"; h.textContent = label;
      box.appendChild(h);
    }
    const row = document.createElement("div");
    row.className = "q-row pb-row" + (it.id === pb.view ? " current" : "") + (it.state !== "todo" ? " finished" : "");
    row.innerHTML = `<span class="q-diff" data-d="${escHtml(it.difficulty)}">${escHtml(it.difficulty)}</span><span class="q-main"><span class="pb-row-name"></span><span class="q-meta"></span></span><span class="q-log"></span>`;
    row.querySelector(".pb-row-name").textContent = it.title;
    const meta = row.querySelector(".q-meta");
    // A finished problem can name its pattern; an open one (an old pick the user never finished) can't.
    if (it.state !== "todo") meta.append(it.reveal.pattern + (it.guess ? (it.reveal.right ? " · named right" : " · named wrong") : ""));
    else meta.append("never finished");
    const side = row.querySelector(".q-log");
    if (it.state !== "todo") side.appendChild(resultChip(it));
    row.tabIndex = 0; row.setAttribute("role", "button");
    row.setAttribute("aria-label", `${it.title}, ${it.state}`);
    const pick = () => openRecent(it.id);
    row.onclick = pick;
    row.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } };
    box.appendChild(row);
  }
}

// The side card: what the next problems draw from. It shows the saved focus until the user changes something.
function drawProblemStart(d) {
  const tr = $("pb-track"), keep = tr.value;
  tr.replaceChildren();
  let group = null;
  for (const p of d.patterns) {
    if (!group || group.label !== p.category) { group = document.createElement("optgroup"); group.label = p.category; tr.appendChild(group); }
    const o = document.createElement("option");
    o.value = p.id; o.disabled = !p.left;
    o.textContent = `${p.name} (${PB_LEVELS[p.level]}, ${p.left} left)`;
    group.appendChild(o);
  }
  const co = $("pb-company");
  if (!co.options.length) for (const c of d.companies) option(co, c, c.replace(" Technologies", ""));
  if (!pb.touched) {
    const f = d.focus;
    $("pb-mode").value = f.mode; pb.refreshMode();
    if (f.mode === "track" && f.key) tr.value = f.key;
    if (f.mode === "company" && f.key) co.value = f.key;
    $("pb-premium").checked = !!f.premium;
  } else if (keep) tr.value = keep;
  $("pb-bank-meta").textContent = `${d.bank.ready} ready · ${d.bank.done} of ${d.bank.total} tried`;
  syncProblemStart();
}

// What Next should use: the side card's choice if the user changed it, otherwise the saved focus.
const sideFocus = () => (pb.touched ? focusFromControls() : {});
function focusFromControls() {
  const mode = $("pb-mode").value;
  return { mode, key: mode === "track" ? $("pb-track").value : mode === "company" ? $("pb-company").value : null,
           premium: $("pb-premium").checked };
}

function syncProblemStart() {
  const mode = $("pb-mode").value, d = pb.data;
  [$("pb-mode-note").textContent, $("pb-mode-note").title] = PB_MODE_NOTES[mode];
  $("pb-track-wrap").hidden = mode !== "track";
  $("pb-company-wrap").hidden = mode !== "company";
  if (!d) return;
  const want = focusFromControls(), f = d.focus;
  const same = want.mode === f.mode && (want.mode === "mixed" || want.key === f.key) && want.premium === !!f.premium;
  const open = d.current && d.current.state === "todo";
  $("pb-go").querySelector(".cta-label").textContent = !d.current ? "Get a problem"
    : open ? (same ? "Pick another" : "Switch now") : "Next problem";
  $("pb-go-note").textContent = !open ? (same ? "" : "The next problem comes from this.")
    : "Your current problem goes back, its pattern unseen.";
}

async function nextProblem(focus) {
  if (pb.busy) return;
  const d = pb.data, open = d && d.current && d.current.state === "todo";
  const body = { ...focus };
  if (focus.mode && open) body.replace = true;  // the side card's button, or "Learn it": switch now
  pb.busy = true; $("pb-go").disabled = true;
  try {
    const nd = await pbCall("/api/problems/next", body);
    pb.view = null; pb.lastRow = null; pb.touched = false;
    drawProblems(nd);
    window.scrollTo({ top: 0, behavior: "smooth" });
  } catch (e) {
    notify(`Couldn't pick a problem: ${e.message}`);
    loadProblems();
  } finally {
    pb.busy = false; $("pb-go").disabled = false;
  }
}

async function guessProblem(it, category, box) {
  for (const b of box.querySelectorAll("button")) b.disabled = true;
  try { drawProblems(await pbCall("/api/problems/guess", { slug: it.slug, guess: category })); }
  catch (e) { notify(`Couldn't save the guess: ${e.message}`); loadProblems(); }
}

async function skipProblem(it, btn) {
  const ok = await confirmAlert({ title: "Skip this one?", text: "Its pattern will show, so it won't come back hidden. You can undo the skip, not the reveal.", confirm: "Skip it" });
  if (!ok) return;
  btn.disabled = true;
  try { drawProblems(await pbCall("/api/problems/skip", { slug: it.slug })); }
  catch (e) { notify(`Couldn't skip it: ${e.message}`); loadProblems(); }
}

async function logProblem(it, result, box) {
  for (const b of box.querySelectorAll("button")) b.disabled = true;
  try {
    const d = await pbCall("/api/problems/log", { slug: it.slug, result });
    pb.lastRow = { id: it.id, row: d.row };  // Undo is offered while this row is the log's last line
    drawProblems(d);
  } catch (e) {
    notify(`Couldn't log it: ${e.message}`);
    loadProblems();  // whatever changed meanwhile (Pair logged it, say) shows instead of the stale buttons
  }
}

async function undoProblemLog(btn) {
  btn.disabled = true;
  try { const d = await pbCall("/api/problems/log", { undo: pb.lastRow.row }); pb.lastRow = null; drawProblems(d); }
  catch (e) { notify(e.message); loadProblems(); }
}

function drawGaps(d) {
  const box = $("pb-gaps"), byId = Object.fromEntries(d.patterns.map((p) => [p.id, p]));
  $("pb-gaps-card").hidden = !d.gaps.length;
  box.replaceChildren();
  for (const id of d.gaps) {
    const p = byId[id];
    const row = document.createElement("div"); row.className = "row-item pb-gap";
    row.innerHTML = `<span class="pb-level" data-level="${p.level}"></span><div class="row-main"><p class="row-title"></p><p class="row-sub"></p></div><div class="row-side"></div>`;
    row.querySelector(".row-title").textContent = `${p.name}`;
    row.querySelector(".row-sub").textContent = `${p.category}. ${p.signal}`;
    const b = document.createElement("button"); b.type = "button"; b.className = "pill pill-small"; b.textContent = "Learn it";
    b.title = `Start ${p.name} with the problem that teaches it`;
    b.onclick = () => nextProblem({ mode: "track", key: p.id, premium: $("pb-premium").checked });
    row.querySelector(".row-side").appendChild(b);
    box.appendChild(row);
  }
}

function drawPatterns(d) {
  const box = $("pb-patterns");
  box.replaceChildren();
  const levels = { new: 0, shaky: 0, okay: 0, strong: 0 };
  let cat = null, wrap = null;
  for (const p of d.patterns) {
    levels[p.level]++;
    if (p.category !== cat) {
      cat = p.category;
      const g = document.createElement("div"); g.className = "pb-pat-group";
      g.innerHTML = `<p class="pb-pat-cat"></p><div class="pb-pat-list"></div>`;
      g.firstChild.textContent = cat;
      box.appendChild(g); wrap = g.lastChild;
    }
    const b = document.createElement("button");
    b.type = "button"; b.className = "pb-pat"; b.dataset.level = p.level;
    b.innerHTML = `<i></i><span></span>`;
    b.lastChild.textContent = p.name;
    b.title = (p.tried ? `${p.clean} of ${p.tried} without hints · ` : "Not started · ") + `${p.left} of ${p.total} left · click to practice only this`;
    b.onclick = () => {
      $("pb-mode").value = "track"; pb.refreshMode(); $("pb-track").value = p.id; pb.touched = true; syncProblemStart();
      $("pb-start").scrollIntoView({ block: "center", behavior: "smooth" });
    };
    wrap.appendChild(b);
  }
  $("pb-pat-meta").textContent = `${levels.strong + levels.okay} of ${d.patterns.length} solid, ${levels.new} not started`;
}

function drawSpotting(d) {
  const r = d.recognition, card = $("pb-spot-card"), box = $("pb-spot");
  card.hidden = !r.guesses;
  if (!r.guesses) return;
  $("pb-spot-meta").textContent = `${r.right} of ${r.guesses} right`;
  box.replaceChildren();
  const rows = Object.entries(r.by_category).sort((a, b) => b[1].total - a[1].total);
  for (const [c, v] of rows) {
    const row = document.createElement("div"); row.className = "area-row";
    row.innerHTML = `<span class="area-name"></span><span class="area-bar"><i class="p"></i></span><span class="area-count"></span>`;
    row.firstChild.textContent = c;
    row.querySelector("i").style.width = (100 * v.right / v.total) + "%";
    row.lastChild.textContent = `${v.right}/${v.total}`;
    box.appendChild(row);
  }
}

// How hard the mixed stream picks, from their first tries (scripts/practice.py level_for), and NeetCode's bar for
// being ready: a Medium the user has never seen, solved alone in 20 to 25 minutes. The count ("1 of 2") shows how little
// data there is, so it isn't spelled out.
function drawLevel(d) {
  const lv = d.level, bm = d.benchmark;
  $("pb-level-card").hidden = !lv;
  if (!lv) return;
  $("pb-level-meta").textContent = `level ${lv.id} of 4`;
  const pct = (x) => `${Math.round(x * 100)}%`;
  const mix = lv.id === 4 ? "Mostly Mediums · about 1 Hard in 7"
    : [`${pct(lv.easy)} Easies`, lv.hard ? "a rare Hard" : "no Hards", lv.gentle && `Mediums with ${lv.gentle}%+ acceptance`].filter(Boolean).join(" · ");
  const m = bm.medium, e = bm.easy;
  // Lead with their count; the bar itself (NeetCode's rule of thumb) is in the label's tooltip.
  const bar = !m.tried ? "No new Mediums yet."
    : `<b>${m.made} of ${m.tried}</b> new Medium${m.tried === 1 ? "" : "s"} solved in ${m.limit} min without an algorithm hint`
      + (m.made && m.made_alone < m.made ? ` (${m.made - m.made_alone} with Python questions only)` : "") + "."
      + (m.untimed ? ` ${m.untimed} more solved, untimed.` : "");
  const easyBar = e.tried ? ` New Easies in ${e.limit} min: ${e.made} of ${e.tried}.` : "";
  const el = $("pb-level");
  el.innerHTML = `<p class="pb-level-name"></p><p class="pb-level-mix"></p><p class="pb-level-why"></p><p class="pb-level-stale" hidden></p>
    <div class="pb-bench"><p class="pb-bench-label" title="NeetCode's rule of thumb: a Medium you've never seen, solved in 20 to 25 minutes, is about an 80% chance at most big-tech loops.">NeetCode's bar</p><p>${bar}${easyBar}</p></div>`;
  el.querySelector(".pb-level-name").textContent = lv.name + ".";
  el.querySelector(".pb-level-mix").textContent = mix;
  const why = el.querySelector(".pb-level-why");
  why.textContent = `${lv.up} So far: ${lv.easy_new} new Eas${lv.easy_new === 1 ? "y" : "ies"}, ${lv.medium_new} new Medium${lv.medium_new === 1 ? "" : "s"}.`;
  why.title = `Scores: Easies ${pct(lv.easy_score)}, Mediums ${pct(lv.medium_score)}. A first try alone counts 1, with Python questions only 0.8, with real hints 0.4. Redos of old solves count 1/4 each, 1 problem at most in total. Recall checks and same-day retries don't count. Moves at most 1 level a day.`;
  // The open problem was picked before this level, and it's harder than the level hands out.
  const cur = d.current;
  if (cur && cur.state === "todo" && lv.gentle && cur.difficulty === "Medium" && cur.acceptance != null && cur.acceptance < lv.gentle) {
    const st = el.querySelector(".pb-level-stale");
    st.hidden = false;
    st.textContent = `Your open problem is harder than this level (${Math.round(cur.acceptance)}% acceptance). "Pick another" swaps it.`;
  }
}
