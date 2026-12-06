// What a round changed in their practice (mockroom/coach.py, scripts/lessons.py), on its report under the verdict:
// the round's problem back tomorrow from blank, the reps it pulled in (and any the room wrote for it), and the
// problems that bend the same idea once the redo holds. Each part can be taken out, and put back. Loads before
// app.js and uses its helpers ($, post, escHtml, inlineMd, icon, shortDate, viewToken) only when it runs.

let lessonPoll = null;

function renderLesson(id, state) {
  clearTimeout(lessonPoll);
  document.getElementById("lesson")?.remove();
  if (!state || (state.status === "none" && !state.eligible)) return;
  const token = viewToken;
  const sec = document.createElement("section");
  sec.id = "lesson"; sec.className = "lesson"; sec.setAttribute("aria-live", "polite");
  const anchor = $("scorecard").querySelector(".map-update") || $("scorecard").querySelector(".report-hero");
  anchor ? anchor.after(sec) : $("scorecard").prepend(sec);
  drawLesson(sec, id, state, token);
}

function drawLesson(sec, id, state, token) {
  const head = (lede) => `<header class="lesson-head"><p class="eyebrow">${icon("sparkle")}Changes to your practice</p>${lede}</header>`;
  if (state.status === "writing") {
    sec.dataset.state = "writing";
    sec.innerHTML = head(`<p class="lesson-lede lesson-working"><span class="lesson-dots" aria-hidden="true"><i></i><i></i><i></i></span>
      Working out what to practice. About a minute.</p>`);
    lessonPoll = setTimeout(async () => {
      if (token !== viewToken) return;
      const s = await post("/api/lesson", { id }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
      if (token !== viewToken || !document.body.contains(sec)) return;
      drawLesson(sec, id, s || state, token);
    }, 4000);
    return;
  }
  if (state.status !== "ready") {
    sec.dataset.state = state.status;
    const failed = state.status === "failed";
    sec.innerHTML = head(`<p class="lesson-lede">${failed
      ? `Couldn't work it out (${escHtml(state.error || "an error")}).`
      : "No practice changes for this round yet."}</p>
      <button class="pill pill-white lesson-start" type="button">${icon(failed ? "undo" : "sparkle")}${failed ? "Try again" : "Work them out"}</button>`);
    sec.querySelector(".lesson-start").onclick = async (e) => {
      e.currentTarget.disabled = true;
      let next;
      try {
        const r = await post("/api/lesson", { id, write: true });
        const s = await r.json().catch(() => ({}));
        next = r.ok ? s : { status: "failed", error: s.error || `the room answered ${r.status}`, eligible: true };
      } catch (err) {  // the room restarting: say so, and leave the button usable
        next = { status: "failed", error: "the room didn't answer; it may be restarting", eligible: true };
      }
      if (token !== viewToken) return;
      drawLesson(sec, id, next, token);
    };
    return;
  }
  sec.dataset.state = "ready";
  const l = state.lesson;
  const reps = [...l.new_reps, ...l.reps];
  const drills = l.drills || [];
  const nothing = !l.again && !reps.length && !l.next.length && !drills.length;
  sec.innerHTML = head(`<p class="lesson-lede">${inlineMd(l.summary || "")}</p>`) + protocolStrip(l.protocol || [])
    + (nothing ? "" : `<div class="lesson-grid"></div>`);
  if (nothing) return;
  const grid = sec.querySelector(".lesson-grid");

  const col = (title, note) => {
    const c = document.createElement("article");
    c.className = "lesson-col";
    c.innerHTML = `<h3></h3>${note ? `<p class="lesson-note"></p>` : ""}<div class="lesson-items"></div>`;
    c.querySelector("h3").textContent = title;
    if (note) c.querySelector(".lesson-note").textContent = note;
    grid.appendChild(c);
    return c.querySelector(".lesson-items");
  };
  // One part of the lesson: what it is, why, a way to it, and Remove (or Put back, once removed).
  const row = (box, { item, title, href, external, tags = [], why, dropped, written, status }) => {
    const el = document.createElement("div");
    el.className = "lesson-item"; el.dataset.dropped = dropped ? "true" : "false";
    el.innerHTML = `<div class="lesson-item-top"><span class="lesson-tags"></span><a class="lesson-item-title"></a></div>
      ${why ? `<p class="lesson-why">${inlineMd(why)}</p>` : ""}${status ? `<p class="lesson-status"></p>` : ""}
      <button class="lesson-toggle" type="button"></button>`;
    const a = el.querySelector(".lesson-item-title");
    a.textContent = title; a.href = href;
    if (external) { a.target = "_blank"; a.rel = "noopener"; a.insertAdjacentHTML("beforeend", icon("external")); }
    for (const t of tags) {
      const s = document.createElement("span"); s.className = "lesson-tag"; s.dataset.kind = t.kind; s.textContent = t.text;
      el.querySelector(".lesson-tags").appendChild(s);
    }
    if (status) { const p = el.querySelector(".lesson-status"); p.innerHTML = status.html; p.dataset.tone = status.tone; }
    const b = el.querySelector(".lesson-toggle");
    b.textContent = dropped ? "Put back" : "Remove";
    b.onclick = async () => {
      if (!dropped && written && !await confirmAlert({ title: "Remove this rep?", confirm: "Remove it",
        text: "It was written for this round and you haven't done it, so it's deleted from your deck. This can't be undone.", tone: "danger" })) return;
      b.disabled = true;
      let s = null;
      try {
        const r = await post("/api/lesson/change", { id, item, keep: !!dropped });
        s = r.ok ? await r.json() : null;
      } catch (_) { s = null; }
      if (token !== viewToken) return;
      if (s) drawLesson(sec, id, s, token); else b.disabled = false;
    };
    box.appendChild(el);
  };

  if (l.again) {
    const held = l.again.held, when = dueWord(l.again.due);
    const box = col(held ? "Redone from blank" : "Redo from blank");
    row(box, { item: "again", title: l.topic || "This round's problem", href: l.again.href, dropped: l.again.dropped,
      tags: [{ kind: "again", text: "Again" }],
      status: held ? { tone: "good", html: `${icon("check")}Passed ${escHtml(shortDate(held.slice(0, 10)))}` }
        : { tone: "due", html: `Due ${escHtml(when)}` } });
  }
  if (reps.length) {
    const box = col("Reps added", "First in Reps until you do each one.");
    for (const x of reps) {
      row(box, { item: `rep:${x.id}`, title: x.title, href: x.href, why: x.why, dropped: x.dropped, written: x.written && !x.done,
        tags: [x.written ? { kind: "new", text: "New" } : x.core ? { kind: "core", text: "Core" }
          : { kind: x.deck, text: x.deck === "python" ? "Python" : "Block" }] });
    }
  }
  if (drills.length) {
    const box = col("Spoken drills · 12 min");
    for (const x of drills) {
      row(box, { item: `drill:${x.kind}`, title: `${capitalize(x.kind)} drill`, href: `/?mode=coding&drill=${x.kind}`, why: x.why,
        dropped: x.dropped, tags: [{ kind: "drill", text: "Drill" }] });
    }
  }
  if (l.next.length) {
    const box = col("Similar problems", l.again && !l.again.held && !l.again.dropped
      ? "On Today once you pass the redo." : "On Today now.");
    for (const x of l.next) {
      row(box, { item: `next:${x.slug}`, title: x.title, href: x.url, external: true, why: x.why, dropped: x.dropped,
        tags: [{ kind: x.difficulty.toLowerCase(), text: x.difficulty }] });
    }
  }
}

// The protocol in a full round, move by move (coach.py MOVES): when each one happened on the round's minutes, and the
// ones the user never made. Each dot's title says what it was.
function protocolStrip(moves) {
  if (!moves.length) return "";
  const secs = (t) => { const m = String(t || "").match(/^(\d+):(\d{2})$/); return m ? +m[1] * 60 + +m[2] : null; };
  const end = Math.max(45 * 60, ...moves.map((m) => secs(m.at) || 0));
  const done = moves.filter((m) => m.status === "done").length, partly = moves.filter((m) => m.status === "partial" || m.status === "prompted").length;
  const marks = moves.filter((m) => secs(m.at) !== null).map((m) => `<span class="dm-mark" data-status="${escHtml(m.status)}"
      style="left:${(secs(m.at) / end * 100).toFixed(1)}%" title="${escHtml(`${m.at} · ${m.label}${m.status === "done" ? "" : ` (${m.status === "prompted" ? "when asked" : m.status === "partial" ? "partly" : m.status})`}: ${m.note || ""}`)}"></span>`).join("");
  const ticks = [5, 12, 32, 40].map((t) => `<span class="dm-tick" style="left:${(t * 60 / end * 100).toFixed(1)}%"></span>`).join("");
  const missed = moves.filter((m) => m.status === "missed").map((m) => `<span class="dm-missed" title="${escHtml(m.note || "")}">${escHtml(m.label)}</span>`).join("");
  return `<div class="lesson-protocol"><p class="lesson-protocol-head"><span>Protocol moves</span><span>${done} of ${moves.length} on your own${partly ? ` · ${partly} partly or when asked` : ""} · <a href="#/protocol">See the order</a></span></p>
    <div class="dm-track">${ticks}${marks}</div><div class="dm-axis"><span>0:00</span><span>${fmt(end)}</span></div>
    ${missed ? `<div class="dm-missed-row"><span class="eyebrow">Missed</span>${missed}</div>` : ""}</div>`;
}

// "tomorrow", "today", or the date: when a redo is due, said the way they'd say it.
function dueWord(iso) {
  const days = Math.round((new Date(iso + "T00:00") - new Date(new Date().toDateString())) / 864e5);
  return days === 1 ? "tomorrow" : days === 0 ? "today" : days < 0 ? "now" : shortDate(iso);
}
