// The loop (scripts/loop.py), on Today and on Practice: a problem that beat them comes back the next day to be
// written from a blank editor, and once the user solves it alone, a slightly different problem follows. And the day's
// order, NeetCode's: the core and Python reps, then yesterday's problems again, then their siblings, then new ones.

// A loop problem in the shape the queue's rows use (app.js problemRow): the log's slug, LeetCode to solve on.
const loopRow = (p) => ({ slug: p.log_slug, name: p.title, difficulty: p.difficulty, url: p.url, solution_url: p.solution_url });

function loopDay(iso) {
  const days = Math.round((new Date(new Date().toDateString()) - new Date(iso + "T00:00")) / 864e5);
  return days === 1 ? "yesterday" : days === 2 ? "two days ago" : shortDate(iso);
}

// The loop's groups, into a queue box (Today's coding queue, or Practice's own card). onLog(p, result, row) logs one.
function drawLoop(box, lp, onLog) {
  if (!lp) return;
  const group = (title, note) => {
    const h = document.createElement("div"); h.className = "q-group loop-group";
    h.innerHTML = `<p class="q-group-title"></p><p class="q-group-note"></p>`;
    h.children[0].textContent = title; h.children[1].textContent = note;
    box.appendChild(h);
  };
  const row = (p, meta, withSolution) => {
    const r = problemRow(loopRow(p), ["cold", "hint", "fail"], "");
    r.classList.add("loop-row");
    const m = r.querySelector(".q-meta");
    m.replaceChildren(meta);
    // The solution link only where reading it is the step (an older one); for a fresh one, no peeking.
    if (withSolution && p.solution_url) m.append(solutionLink(loopRow(p)));
    for (const b of r.querySelectorAll(".q-result")) b.onclick = () => onLog(loopRow(p), b.dataset.result, r);
    return r;
  };
  // A mock round's problem (scripts/lessons.py) isn't on LeetCode: it's redone in the room's practice page, whose
  // check against the answer key logs it, so it gets a way there instead of result buttons.
  const roundRow = (a) => {
    const r = problemRow({ name: a.problem.title, difficulty: "Round", url: a.problem.url }, [], "");
    r.classList.add("loop-row", "loop-round");
    const link = r.querySelector(".q-name");
    link.removeAttribute("target"); link.removeAttribute("rel"); link.title = "Redo it in the room";
    link.querySelector(".sym-wrap, svg")?.remove();
    r.querySelector(".q-meta").textContent = `${capitalize(a.how.replace(/\s*in the round$/, "") || "round")} ${loopDay(a.tripped_on)}`
      + (a.fresh ? "" : " · read the answer key on its report first");
    const go = document.createElement("a");
    go.className = "pill pill-small"; go.href = a.problem.url; go.textContent = "Redo it";
    r.querySelector(".q-log").appendChild(go);
    return r;
  };
  const again = lp.again || [], fresh = again.filter((a) => a.fresh), old = again.filter((a) => !a.fresh);
  if (again.length) {
    group("Again: redo from blank",
      fresh.length ? "Before anything new. About 15 min each."
        : "Re-read each solution, close it, then write it from an empty editor.");
    for (const a of fresh) box.appendChild(a.round ? roundRow(a) : row(a.problem, `Last try ${loopDay(a.tripped_on)}: ${a.how}`, false));
    for (const a of old) box.appendChild(a.round ? roundRow(a) : row(a.problem, `Last try ${loopDay(a.tripped_on)}: ${a.how} · re-read the solution first`, true));
    if (lp.again_more) box.appendChild(emptyLine(`${lp.again_more} more waiting, 2 a day.`));
  }
  if ((lp.next || []).length) {
    group("Next: a variation", "Each follows a problem you solved alone on the retry.");
    for (const n of lp.next) box.appendChild(row(n.problem, n.after.round ? `After ${n.after.title}: ${n.why || "same idea, small change"}`
      : n.builds_on ? `Variation of ${n.after.title}` : `Same pattern as ${n.after.title}`, false));
  }
  // What the loop saw today, then what comes back tomorrow: one labelled line each, titles only.
  const line = (cls, label, titles) => {
    if (!titles.length) return;
    const p = document.createElement("p"); p.className = `q-empty ${cls}`;
    const b = document.createElement("b"); b.textContent = label;
    p.append(b, ` ${titles.join(" · ")}`);
    box.appendChild(p);
  };
  const done = lp.done || [];
  line("loop-done", "Solved alone today:", done.filter((x) => x.ok).map((x) => x.problem.title));
  line("loop-done", "Needed help today:", done.filter((x) => !x.ok).map((x) => x.problem.title));
  line("loop-tomorrow", "Tomorrow, from blank:", (lp.tomorrow || []).map((x) => x.title));
}

// The day, in NeetCode's order: core and Python reps, again, next, new. Each step says what's left; the first one
// with work left is "now". reps is /api/reps (null until it arrives), d is /api/today.
function drawDayStrip(el, d, reps) {
  if (!el || !d) return;
  const lp = d.loop || { again: [], next: [], done: [] };
  const q = d.queue;
  const doneKind = (k) => (lp.done || []).filter((x) => x.kind === k).length;
  const steps = [
    { what: "Reps", href: "#/reps",
      how: !reps ? "…" : reps.queue.length ? `${reps.queue.length} · ${Math.max(1, Math.round(reps.minutes))} min` : reps.done.length ? "done" : "none due",
      left: reps ? reps.queue.length : 1, did: reps ? reps.done.length : 0, tip: "Core algorithms and Python, timed" },
    ...(d.protocol ? [{ what: "Edges", href: "#/protocol",
      how: d.protocol.left ? `${d.protocol.left} hunt${d.protocol.left === 1 ? "" : "s"} · ${d.protocol.minutes} min` : d.protocol.done ? "done" : "none due",
      left: d.protocol.left, did: d.protocol.done, tip: "Edge hunts: write tests that catch almost-right solutions" }] : []),
    { what: "Again", href: "#td-loop",
      how: lp.again.length ? `${lp.again.length} from blank` : doneKind("again") ? "done" : "none",
      left: lp.again.length, did: doneKind("again"), tip: "Problems you needed help on, redone from blank" },
    { what: "Next", href: "#td-loop",
      how: lp.next.length ? `${lp.next.length} variation${lp.next.length === 1 ? "" : "s"}` : doneKind("next") ? "done" : "none yet",
      left: lp.next.length, did: doneKind("next"), tip: "Variations of problems you redid alone" },
    { what: "New", href: q.fresh.length ? "#td-queue" : "#/problems",
      how: q.fresh.length ? `${q.fresh.length} from the roadmap` : "in Practice",
      left: 1, did: 0, tip: q.fresh.length ? "New problems from the roadmap" : "Practice picks new problems one at a time" },
  ];
  const now = steps.findIndex((s) => s.left > 0);
  el.replaceChildren();
  steps.forEach((s, i) => {
    const li = document.createElement("li");
    li.dataset.state = i === now ? "now" : s.left === 0 && s.did ? "done" : s.left === 0 ? "none" : "todo";
    const a = document.createElement("a");
    a.href = s.href; a.title = s.tip;
    a.innerHTML = `<span class="ds-n">${li.dataset.state === "done" ? icon("check") : i + 1}</span><span class="ds-text"><span class="ds-what"></span><span class="ds-how"></span></span>`;
    a.querySelector(".ds-what").textContent = s.what;
    a.querySelector(".ds-how").textContent = s.how;
    if (s.href.startsWith("#td-")) a.onclick = (e) => { e.preventDefault(); const t = $(s.href.slice(1)); if (t) t.scrollIntoView({ block: "start", behavior: "smooth" }); };
    li.appendChild(a);
    el.appendChild(li);
  });
  el.hidden = false;
}
