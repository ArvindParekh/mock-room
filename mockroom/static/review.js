// Going back over a round, and practicing it again. The server side is mockroom/review.py.
//
// A scored editor round's report ends with the round itself: the problem as it went on the pad, their final code
// beside the answer key (each runnable: a live preview, or Run for Python), every requirement checked against their
// code, and what an interviewer would ask next. From there the user can practice the same problem alone
// (#/practice/<round>), each attempt checked against the requirements and against the mistakes the user made the first
// time, or retake it as a new spoken round.
//
// This file loads before app.js and only defines things; everything it uses from app.js ($, post, escHtml,
// renderPad, previewDoc, ...) is looked up when it runs, after both have loaded.

const REQ_LABELS = { met: "Met", partly: "Partly", missed: "Missed", not_reached: "Not reached" };
const REPEAT_LABELS = { fixed: "Fixed", repeated: "Repeated", not_reached: "Not reached" };
const NET_NOTES = {
  normal: "Each call takes 0.3 to 0.9 s and about 1 in 10 fails, as in the round.",
  slow: "Calls take 0.1 to 2.4 s and never fail, so responses keep landing out of order.",
  flaky: "Half the calls fail. Use it to see your error state.",
};

// ---------------- code, shown ----------------
// A small highlighter for reading code back. Comments, strings, JSX tags, numbers and keywords; anything else plain.
const TOKENS = {
  jsx: /(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|(`(?:\\[\s\S]|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(<\/?[A-Za-z][\w.]*)|\b(\d[\d_.]*)\b|\b(const|let|var|function|return|if|else|for|while|do|of|in|new|async|await|try|catch|finally|throw|import|export|default|class|extends|typeof|instanceof|null|undefined|true|false|this|switch|case|break|continue)\b/g,
  python: /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|[rbfu]?"(?:\\.|[^"\\\n])*"|[rbfu]?'(?:\\.|[^'\\\n])*')|(@[\w.]+)|\b(\d[\d_.]*)\b|\b(def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|import|from|as|with|try|except|finally|raise|lambda|yield|pass|break|continue|global|nonlocal|assert|del|async|await|self)\b/g,
};
const TOKEN_CLASS = ["c", "s", "t", "n", "k"];
// One string of highlighted HTML per line. A token can span lines (a block comment, a template string), so the
// whole text is tokenized first and then cut at each newline.
function codeLinesHtml(code, lang) {
  const re = TOKENS[lang] || TOKENS.jsx;
  const lines = [[]];
  const push = (text, cls) => text.split("\n").forEach((part, i) => {
    if (i) lines.push([]);
    if (part) lines[lines.length - 1].push(cls ? `<span class="tok-${cls}">${escHtml(part)}</span>` : escHtml(part));
  });
  let last = 0;
  re.lastIndex = 0;
  for (let m; (m = re.exec(code));) {
    if (m.index > last) push(code.slice(last, m.index));
    push(m[0], TOKEN_CLASS[m.slice(1).findIndex((x) => x !== undefined)]);
    last = re.lastIndex;
    if (!m[0]) re.lastIndex++;
  }
  push(code.slice(last));
  return lines.map((l) => l.join(""));
}
// The line a note points at. Its `match` is a line the model copied out of the code, so compare trimmed text first,
// then containment. 1-based, or 0 when it can't be placed (the note still shows, just without a line).
function findLine(code, match) {
  const want = String(match || "").split("\n").map((l) => l.trim()).find(Boolean) || "";
  if (!want) return 0;
  const lines = code.split("\n").map((l) => l.trim());
  let i = lines.indexOf(want);
  if (i < 0) i = lines.findIndex((l) => l && l.includes(want));
  if (i < 0) i = lines.findIndex((l) => l.length > 10 && want.includes(l));
  return i + 1;
}
// Code with line numbers, and numbered marks on the lines notes point at. marks: [{line, n, tone}].
function codeView(code, lang, marks = []) {
  const byLine = new Map();
  for (const m of marks) if (m.line) byLine.set(m.line, [...(byLine.get(m.line) || []), m]);
  const box = document.createElement("div");
  box.className = "code-view";
  box.innerHTML = `<ol class="code-lines">${codeLinesHtml(code.replace(/\s+$/, ""), lang).map((html, i) => {
    const ms = byLine.get(i + 1) || [];
    const tone = ms.length ? ` data-tone="${ms[0].tone}" data-marks="${ms.map((m) => m.n).join(" ")}"` : "";
    const badge = ms.length ? `<span class="mk" data-tone="${ms[0].tone}">${ms[0].n}</span>` : "";
    return `<li${tone} data-line="${i + 1}"><span class="mk-cell">${badge}</span><span class="ln">${i + 1}</span><code>${html || " "}</code></li>`;
  }).join("")}</ol>`;
  return box;
}
// Notes beside a code view: hovering one lights its line, clicking scrolls to it.
function noteCards(items, view, tone) {
  const list = document.createElement("ol");
  list.className = "note-list";
  for (const it of items) {
    const li = document.createElement("li");
    li.className = "note-card"; li.dataset.tone = tone; li.tabIndex = 0;
    li.innerHTML = `<span class="mk" data-tone="${tone}">${it.n}</span><div class="note-body">${it.html}</div>`;
    const line = () => it.line && view.querySelector(`li[data-line="${it.line}"]`);
    li.onmouseenter = li.onfocus = () => line() && line().classList.add("lit");
    li.onmouseleave = li.onblur = () => line() && line().classList.remove("lit");
    li.onclick = () => {
      const l = line();
      if (!l) return;
      view.scrollTo({ top: l.offsetTop - view.clientHeight / 3, behavior: "smooth" });
      l.classList.remove("flash"); void l.offsetWidth; l.classList.add("flash");
    };
    if (!it.line) li.classList.add("unplaced");
    list.appendChild(li);
  }
  // And the other way: a marked line lights its note.
  view.addEventListener("mouseover", (e) => {
    const l = e.target.closest("li[data-marks]");
    list.querySelectorAll(".note-card.lit").forEach((c) => c.classList.remove("lit"));
    if (l) for (const n of l.dataset.marks.split(" ")) list.children[+n - 1]?.classList.add("lit");
  });
  view.addEventListener("mouseleave", () => list.querySelectorAll(".note-card.lit").forEach((c) => c.classList.remove("lit")));
  return list;
}
// The report's inline markdown, plus *emphasis*, which answer keys use for the one word that matters.
const richMd = (s) => inlineMd(s).replace(/(^|[\s(])\*([^*\s][^*]*?)\*(?=[\s.,;:)!?]|$)/g, "$1<em>$2</em>");
const fixHtml = (f) => `<p class="note-problem">${richMd(f.problem)}</p>${f.fix ? `<p class="note-fix"><b>Fix</b>${richMd(f.fix)}</p>` : ""}`;

// ---------------- running code ----------------
// Disposing a Monaco editor (leaving practice) cancels its pending work with a "Canceled" rejection nobody awaits.
// It's Monaco's normal shutdown, not a failure, so it shouldn't surface as an error.
window.addEventListener("unhandledrejection", (e) => { if (e.reason && (e.reason.name === "Canceled" || e.reason.message === "Canceled")) e.preventDefault(); });
// Preview frames post their console and errors to the page; each frame registers what to do with its messages.
const frameSinks = new Map();
window.addEventListener("message", (e) => {
  for (const [frame, sink] of frameSinks) if (frame.isConnected && e.source === frame.contentWindow) return sink(e.data || {});
  for (const frame of frameSinks.keys()) if (!frame.isConnected) frameSinks.delete(frame);
});
// A live preview of some React code, with the fake API's network switch. Returns { el, load(code) }.
function previewBox(idPrefix) {
  const el = document.createElement("div");
  el.className = "run-box";
  el.innerHTML = `<div class="run-head"><select id="${idPrefix}-net" aria-label="Network">
      <option value="normal">Normal</option><option value="slow">Out of order</option><option value="flaky">Flaky</option></select>
      <span class="run-note"></span>
      <button class="icon-btn icon-btn-small run-reload" type="button" aria-label="Reload the preview" title="Reload">${icon("undo")}</button></div>
    <div class="preview-frame"><iframe class="preview" sandbox="allow-scripts" title="Preview"></iframe><pre class="preview-error" hidden></pre></div>
    <pre class="console run-console" data-empty="console.log output and errors appear here."></pre>`;
  const frame = el.querySelector("iframe"), con = el.querySelector(".console"), err = el.querySelector(".preview-error");
  const net = el.querySelector("select"), note = el.querySelector(".run-note");
  let code = "";
  const log = (line) => { con.textContent = (con.textContent + "\n" + line).slice(-4000).trimStart(); con.scrollTop = con.scrollHeight; };
  frameSinks.set(frame, (d) => {
    if (d.type === "error") { log("⚠ " + d.message); err.textContent = d.message; err.hidden = false; }
    if (d.type === "ok") err.hidden = true;
    if (d.type === "log") log(d.message);
  });
  const load = (c = code) => {
    code = c; con.textContent = ""; err.hidden = true;
    note.textContent = NET_NOTES[net.value];
    frame.srcdoc = previewDoc(previewSource(code), net.value);
  };
  segmented(net, "Network");
  net.nextElementSibling.classList.add("compact");
  net.addEventListener("change", () => load());
  el.querySelector(".run-reload").onclick = () => load();
  return { el, load, net };
}
// Python: a Run button and its output. source() is the code the button runs: whatever is showing right now.
function pythonRunBox(source) {
  const el = document.createElement("div");
  el.className = "run-box";
  el.innerHTML = `<div class="run-head"><button class="pill pill-small run-go" type="button">${icon("run")}Run</button>
    <span class="run-note">10-second limit.</span></div>
    <pre class="console run-console" data-empty="Output appears here."></pre>`;
  const con = el.querySelector(".console"), btn = el.querySelector(".run-go");
  const run = async () => {
    const code = source();
    btn.disabled = true; con.textContent = "Running…";
    try {
      const r = await post("/api/practice/run", { code });
      const j = await r.json();
      con.textContent = r.ok ? j.output : (j.error || "It didn't run.");
    } catch (e) { con.textContent = "The room's server didn't answer: " + e.message; }
    btn.disabled = false;
  };
  btn.onclick = () => run();
  return { el, load: run };
}

// A back-end round's code, running: its server with the Requests panel and log, and in a full-stack round the
// preview, whose fetch() reaches that server. load(code) restarts it with that code (files joined by markers).
// liveFiles, when given, is where the files come from between loads (practice's editor).
function serverRunBox(key, fullstack, liveFiles = null) {
  const el = document.createElement("div");
  el.className = "server-run";
  let files = {};
  const box = serverBox({ key }, () => (liveFiles ? liveFiles() : files));
  let frame = null;
  if (fullstack) {
    const pv = document.createElement("div");
    pv.className = "preview-frame server-preview";
    pv.innerHTML = `<iframe class="preview" sandbox="allow-scripts" title="Preview"></iframe>`;
    frame = pv.querySelector("iframe");
    frameSinks.set(frame, (d) => { if (d.type === "server-request") box.panel.fromPreview(d, frame); });
    el.appendChild(pv);
  }
  el.appendChild(box.el);
  let mounted = false;
  return {
    el,
    load(code) {
      files = splitFiles(code);
      if (!mounted) { mounted = true; box.panel.mount(); }
      box.panel.restart();
      if (frame) frame.srcdoc = previewDoc(previewSource(files["App.tsx"] || ""), "server");
    },
  };
}

// ---------------- the review section of a report ----------------
let reviewPoll = null;
function renderReview(id, mode, r) {
  clearTimeout(reviewPoll);
  document.getElementById("review")?.remove();
  if (!r || !r.lang || (!r.parts.length && !r.code)) return;
  const token = viewToken;
  const sec = document.createElement("section");
  sec.id = "review"; sec.className = "review";
  const a = r.answer || {};
  const title = a.status === "ready" && a.title ? a.title : "The round itself";
  sec.innerHTML = `
    <header class="review-head">
      <div><p class="eyebrow">Review</p><h2 class="review-title"></h2>
        ${r.retake_of ? `<p class="review-retake-of">${icon("history")}<span>A retake of your <a href="#/round/${escHtml(r.retake_of.id)}">${escHtml(roundDate(r.retake_of.at))} round</a>${r.retake_of.verdict ? ` (${escHtml(r.retake_of.verdict)})` : ""}.</span></p>` : ""}</div>
      <div class="review-actions">
        ${r.can_retake ? `<button class="ghost" type="button" id="review-retake">Retake as a mock</button>` : ""}
        <a class="cta" href="#/practice/${escHtml(id)}"><span class="cta-label">Practice it</span><span class="cta-icon">${icon("arrowRight")}</span></a>
      </div>
    </header>
    <div class="core report-card review-problem"><h3>The problem${r.problem ? `<span class="h3-links">
        <a href="${escHtml(r.problem.url)}" target="_blank" rel="noopener">LeetCode ${icon("external")}</a>
        <a href="${escHtml(r.problem.solution_url)}" target="_blank" rel="noopener">Solution video ${icon("external")}</a></span>` : ""}</h3>
      <div class="pad-parts"></div></div>
    <div class="review-answer"></div>
    <div class="review-history"></div>`;
  sec.querySelector(".review-title").textContent = title;
  const parts = sec.querySelector(".pad-parts");
  r.parts.forEach((p, i) => {
    const el = document.createElement("article");
    el.className = "pad-part";
    // The interviewer usually titles each part ("Part 2: ..."), so this only says when it went up.
    el.innerHTML = `<p class="pad-when">${p.t < 90 ? "At the start" : "Added at " + fmt(p.t)}</p><div class="pad pad-static">${renderPad(p.text)}</div>`;
    parts.appendChild(el);
  });
  const retake = sec.querySelector("#review-retake");
  if (retake) retake.onclick = () => location.assign(`/?mode=${encodeURIComponent(mode)}&retake=${encodeURIComponent(id)}`);
  $("scorecard").after(sec);
  drawAnswer(sec, id, r, token);
  drawHistory(sec.querySelector(".review-history"), r, id);
}
const roundDate = (iso) => iso ? new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "earlier";

// The answer key's part of the review, or where it stands while it's being written.
function drawAnswer(sec, id, r, token) {
  const box = sec.querySelector(".review-answer");
  const a = r.answer || {};
  if (a.status !== "ready") {
    box.replaceChildren(answerWaiting(a, id, (next) => {
      if (token !== viewToken || !sec.isConnected) return;
      r.answer = next;
      if (next.status === "ready") sec.querySelector(".review-title").textContent = next.title || "The round itself";
      drawAnswer(sec, id, r, token);
    }), compareBlock(r, null, id));
    return;
  }
  const reqs = a.requirements || [];
  const met = reqs.filter((q) => q.yours === "met").length;
  box.innerHTML = `
    <div class="review-two">
      <div class="core report-card"><h3>Say this before you code</h3><p class="approach">${richMd(a.approach || "")}</p>
        ${a.complexity ? `<p class="complexity">${richMd(a.complexity)}</p>` : ""}</div>
      <div class="core report-card"><h3>Build order</h3><ol class="plan">${(a.plan || []).map((s) => `<li><span>${richMd(s)}</span></li>`).join("")}</ol></div>
    </div>
    <div class="core report-card"><h3>Requirements<span class="h3-aside">${met} of ${reqs.length} met</span></h3>
      <ol class="req-list">${reqs.map((q) => `<li data-status="${escHtml(q.yours)}">
        <span class="req-chip">${REQ_LABELS[q.yours] || escHtml(q.yours)}</span>
        <div><p class="req-text">${richMd(q.requirement)}</p><p class="req-note">${richMd(q.note || "")}</p></div>
        <span class="req-part">${q.part ? "Part " + q.part : "Asked"}</span></li>`).join("")}</ol></div>`;
  box.appendChild(compareBlock(r, a, id));
  if ((a.followups || []).length) {
    const f = document.createElement("div");
    f.className = "core report-card followups";
    f.innerHTML = `<h3>Likely follow-ups</h3>${a.followups.map((q) => `<details><summary>${richMd(q.question)}</summary><p>${richMd(q.answer)}</p></details>`).join("")}`;
    box.appendChild(f);
  }
  if (a.verified === false) {
    const w = document.createElement("p");
    w.className = "answer-warn";
    w.innerHTML = `${icon("warn")}<span>This answer key failed its own tests. <button class="pill pill-small" type="button">Write it again</button></span>`;
    w.querySelector("button").onclick = () => rewriteAnswer(sec, id, r, token);
    box.appendChild(w);
  }
  const foot = document.createElement("p");
  foot.className = "answer-foot";
  foot.innerHTML = `Written by Claude (${escHtml(a.model || "opus")}). <button class="linkish" type="button">Write it again</button>`;
  foot.querySelector("button").onclick = () => rewriteAnswer(sec, id, r, token);
  box.appendChild(foot);
}
async function rewriteAnswer(sec, id, r, token) {
  if (!await confirmAlert({ title: "Write the answer key again?", text: "It replaces this one and takes about a minute.", confirm: "Write it again" })) return;
  const res = await post("/api/answer", { id, write: true, force: true });
  const j = await res.json();
  if (!res.ok) return notify(j.error || "It couldn't start.");
  r.answer = { status: "writing" };
  drawAnswer(sec, id, r, token);
}
// While there's no answer key: being written (poll), failed, or never written (an older round).
function answerWaiting(a, id, onChange) {
  const el = document.createElement("div");
  el.className = "core answer-wait";
  const began = Date.now();
  const poll = async () => {
    if (!el.isConnected) return;  // the user left the report
    try {
      const res = await post("/api/answer", { id });
      const j = await res.json();
      if (j.status === "writing") { reviewPoll = setTimeout(poll, 4000); el.querySelector(".wait-time").textContent = fmt((Date.now() - began) / 1000); return; }
      onChange(j);
    } catch (_) { reviewPoll = setTimeout(poll, 8000); }
  };
  const start = async (force) => {
    const res = await post("/api/answer", { id, write: true, force });
    const j = await res.json();
    if (!res.ok) return notify(j.error || "The answer key couldn't start.");
    onChange(j);
  };
  if (a.status === "writing") {
    el.innerHTML = `<span class="wait-dot" aria-hidden="true"></span><div><p><b>Writing the answer key.</b> A minute or two.</p></div><span class="wait-time">0:00</span>`;
    reviewPoll = setTimeout(poll, 3000);
  } else if (a.status === "failed") {
    el.innerHTML = `${icon("warn")}<div><p><b>Couldn't write the answer key.</b> ${richMd(a.error || "")}</p></div><button class="pill" type="button">Try again</button>`;
    el.querySelector("button").onclick = () => start(true);
  } else {
    el.innerHTML = `${icon("book")}<div><p><b>No answer key yet.</b> Writing one takes a minute or two.</p></div><button class="pill pill-white" type="button">Write it</button>`;
    el.querySelector("button").onclick = () => start(false);
  }
  return el;
}

// Their code beside the answer key: one window, switched between the two, with numbered notes beside it and a
// preview (or Run) under it.
function compareBlock(r, a, id) {
  const el = document.createElement("div");
  el.className = "compare";
  const lang = r.lang;
  const file = { jsx: "App.jsx", ts: r.shape === "fullstack" ? "server.ts + App.tsx" : "server.ts" }[lang] || "solution.py";
  const fixes = (a?.fixes || []).map((f, i) => ({ ...f, n: i + 1, line: findLine(r.code, f.match) }));
  const notes = (a?.notes || []).map((f, i) => ({ ...f, n: i + 1, line: a ? findLine(a.code, f.match) : 0 }));
  el.innerHTML = `<div class="compare-bar"><select aria-label="Show">
      <option value="mine">Your code${fixes.length ? ` (${fixes.length} to fix)` : ""}</option>
      ${a ? `<option value="answer">Answer key</option>` : ""}</select>
    <button class="pill run-toggle" type="button" aria-pressed="false">${icon("play")}Run it</button></div>
    <div class="compare-body"><div class="code-window"><div class="card-head window-head"><span class="window-lights" aria-hidden="true"><i></i><i></i><i></i></span>
      <span class="window-title"></span><span class="window-kind"></span></div><div class="code-slot"></div></div>
      <aside class="compare-notes"></aside></div>
    <div class="run-slot" hidden></div>`;
  const select = el.querySelector("select");
  if (a) segmented(select, "Show");
  else select.hidden = true;
  const slot = el.querySelector(".code-slot"), side = el.querySelector(".compare-notes");
  const runSlot = el.querySelector(".run-slot"), toggle = el.querySelector(".run-toggle");
  const code = () => (select.value === "answer" ? a.code : r.code);
  const runner = lang === "jsx" ? previewBox("cmp-" + Math.random().toString(36).slice(2, 7))
    : lang === "ts" ? serverRunBox("review-" + id, r.shape === "fullstack") : pythonRunBox(code);
  runSlot.appendChild(runner.el);
  const show = () => {
    const mine = select.value !== "answer";
    el.querySelector(".window-title").textContent = mine ? file : ({ jsx: "answer.jsx", ts: "answer.ts" }[lang] || "answer.py");
    el.querySelector(".window-kind").textContent = mine ? "Your final code" : "The answer key";
    const items = mine ? fixes : notes;
    const view = codeView(code() || (mine ? "// You didn't write any code in this round." : ""), lang,
      items.map((x) => ({ line: x.line, n: x.n, tone: mine ? "bad" : "good" })));
    slot.replaceChildren(view);
    side.replaceChildren();
    if (items.length) {
      const h = document.createElement("h3");
      h.textContent = mine ? "What goes wrong" : "Why these lines";
      side.append(h, noteCards(items.map((x) => ({ ...x, html: mine ? fixHtml(x) : `<p class="note-problem">${richMd(x.text)}</p>` })), view, mine ? "bad" : "good"));
    } else {
      side.innerHTML = `<p class="compare-empty">${a ? "Nothing to fix here." : "Line notes come with the answer key."}</p>`;
    }
    if (!runSlot.hidden) runner.load(code());
  };
  select.addEventListener("change", show);
  toggle.onclick = () => {
    runSlot.hidden = !runSlot.hidden;
    toggle.setAttribute("aria-pressed", String(!runSlot.hidden));
    if (!runSlot.hidden) runner.load(code());
  };
  show();
  return el;
}

// Practice attempts and retakes: whether the mistakes are going away.
function drawHistory(box, r, id) {
  const rows = [];
  for (const p of r.practice || []) {
    rows.push(`<a class="attempt-row" href="#/practice/${escHtml(id)}">
      <span class="attempt-when">${escHtml(roundDate(p.at))}</span><span class="attempt-time">${p.seconds ? fmt(p.seconds) : "–"}</span>
      <span class="attempt-score" data-all="${p.total && p.met === p.total}">${p.met} of ${p.total}</span>
      <span class="attempt-sum">${richMd(p.summary || "")}</span></a>`);
  }
  for (const t of r.retakes || []) {
    rows.push(`<a class="attempt-row" href="#/round/${escHtml(t.id)}"><span class="attempt-when">${escHtml(roundDate(t.at))}</span>
      <span class="attempt-time">Retake</span><span class="verdict-chip" data-tone="${VERDICT_TONES[(t.verdict || "").toLowerCase()] || "none"}">${escHtml(t.verdict || "Not scored")}</span>
      <span class="attempt-sum">Same problem, spoken.</span></a>`);
  }
  box.className = "core report-card review-history";
  box.innerHTML = `<h3>Practice attempts</h3>` + (rows.length ? `<div class="attempt-list">${rows.join("")}</div>`
    : `<p class="compare-empty">No attempts yet.</p>`);
}

// ---------------- practice ----------------
const pr = { id: null, editor: null, lang: null, review: null, draft: null, runner: null, timer: null, saveTimer: null,
  checking: false, decorations: [], tab: "run" };
const STARTERS = {
  jsx: "// JSX or TSX. Imports aren't needed: React, its hooks and `api` are already in scope.\nfunction App() {\n  return (\n    <div className=\"p-4\">\n      Hello\n    </div>\n  );\n}\n",
  python: "# Ctrl+Shift+Enter runs this file.\n",
};
let prTabs = null;
function initPractice() {
  prTabs = segmented($("pr-tab"), "Panel");
  prTabs && $("pr-tab").nextElementSibling.classList.add("compact");
  $("pr-tab").addEventListener("change", () => practiceTab($("pr-tab").value));
  $("pr-check").onclick = practiceCheck;
  $("pr-reset").onclick = async () => {
    if (await confirmAlert({ title: "Start over from the starter code?", text: "Clears the editor and restarts the clock. Checked attempts stay saved.", confirm: "Start over" })) practiceLoad(practiceStarter(), "blank");
  };
  $("pr-load-mine").onclick = async () => {
    if (await confirmAlert({ title: "Load your round code?", text: "The editor gets the code you ended the round with, and the clock restarts.", confirm: "Load it" })) practiceLoad(pr.review.code, "mine");
  };
  $("pr-pad-toggle").onclick = () => {
    const card = $("pr-pad-card"), open = card.dataset.open !== "true";
    card.dataset.open = String(open); $("pr-pad-toggle").setAttribute("aria-expanded", String(open));
  };
  splitView($("pr-layout"), $("pr-splitter"), "practice");
  document.addEventListener("visibilitychange", () => { if (document.hidden) savePractice(); });
}
function closePractice() {
  savePractice();
  clearInterval(pr.timer); clearTimeout(pr.saveTimer);
  if (pr.editor) {
    try { pr.editor.vim && pr.editor.vim.dispose(); pr.editor.ed && pr.editor.ed.dispose(); } catch (_) {}
    pr.editor = null;
  }
  document.querySelectorAll("#pr-editor-wrap .vim-status").forEach((s) => s.remove());
  $("pr-editor").replaceChildren();
  pr.id = null;
}
function savePractice() {
  if (!pr.id || !pr.draft) return;
  if (pr.editor) pr.draft.code = practiceCode();
  store.set("practice." + pr.id, pr.draft);
}
async function openPractice(id) {
  closePractice();
  setView("practice");
  const token = viewToken;
  document.title = "Practice – Mock Room";
  $("pr-back").href = `#/round/${id}`;
  $("pr-title").textContent = "Practice"; $("pr-sub").textContent = "";
  $("pr-pad").innerHTML = ""; $("pr-checkbox").replaceChildren(); $("pr-answer").replaceChildren(); $("pr-run").replaceChildren();
  let j;
  try {
    const r = await post("/api/session", { id });
    j = await r.json();
    if (!r.ok) throw new Error(j.error || "not found");
  } catch (e) {
    $("pr-pad").innerHTML = `<p>Round not found (${escHtml(e.message)}).</p>`;
    return;
  }
  if (token !== viewToken) return;
  const rv = j.review;
  if (!rv || !rv.lang || !rv.parts.length) {
    $("pr-pad").innerHTML = `<p>No coding problem in this round. Practice works for coding, low-level design and front-end rounds.</p>`;
    return;
  }
  pr.id = id; pr.review = rv; pr.lang = rv.lang; pr.mode = j.mode;
  const a = rv.answer || {};
  $("pr-title").textContent = a.status === "ready" && a.title ? a.title : modeTitle(j.mode);
  const fullstack = rv.shape === "fullstack";
  $("pr-file").textContent = { jsx: "App.tsx", ts: fullstack ? "server.ts, App.tsx" : "server.ts" }[pr.lang] || "solution.py";
  const runLabel = { jsx: "Preview", ts: "Server" }[pr.lang] || "Output";
  $("pr-tab").options[0].textContent = runLabel;
  // The segments were drawn from the options once; the first one's name depends on the language.
  $("pr-tab").nextElementSibling.querySelector("button").textContent = runLabel;
  pr.draft = store.get("practice." + id, null) || { code: practiceStarter(), start: "blank", elapsed: 0, revealed: 1, peeked: false, day: todayIso() };
  drawPracticeParts();
  pr.runner = pr.lang === "jsx" ? previewBox("pr")
    : pr.lang === "ts" ? serverRunBox("practice-" + id, fullstack, () => (pr.editor && pr.editor.files) || {})
    : pythonRunBox(() => (pr.editor ? pr.editor.value : ""));
  $("pr-run").replaceChildren(pr.runner.el);
  drawAttemptsLine();
  practiceTab("run");
  // A back-end round has its files (server.ts, and App.tsx in a full stack one) as tabs.
  const files = pr.lang === "ts" ? { ...splitFiles(practiceStarter()), ...splitFiles(pr.draft.code) } : null;
  pr.editor = new CoderpadEditor($("pr-editor"), pr.lang, files ? files["server.ts"] : pr.draft.code, (k) => { if (k === "run") practiceRun(); }, files);
  pr.editor.onChange(() => {
    clearTimeout(pr.saveTimer); pr.saveTimer = setTimeout(savePractice, 800);
    if (pr.lang !== "python") { clearTimeout(pr.previewTimer); pr.previewTimer = setTimeout(() => pr.runner.load(practiceCode()), pr.lang === "ts" ? 1200 : 700); }
  });
  try { await pr.editor.mount(); } catch (e) { notify("The editor failed to load: " + e.message); }
  if (token !== viewToken) return;
  if (pr.lang !== "python") pr.runner.load(practiceCode());
  // The clock counts time spent with this page in front of them, so a break (or a night) doesn't count.
  pr.timer = setInterval(() => {
    if (document.hidden || pr.id !== id) return;
    pr.draft.elapsed = (pr.draft.elapsed || 0) + 1;
    $("pr-timer").textContent = fmt(pr.draft.elapsed);
    if (pr.draft.elapsed % 10 === 0) savePractice();
  }, 1000);
  $("pr-timer").textContent = fmt(pr.draft.elapsed || 0);
}
const todayIso = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
// How this attempt started, as the check records it. A draft begun from blank on another day is carried over, not a
// redo from memory: the next-day redo is the point (scripts/lessons.py counts only "blank").
function practiceStart() {
  if (pr.draft.start === "mine") return "mine";
  // A draft saved before drafts knew their day: its day is unknown, so it can't count as today's.
  return pr.draft.day === todayIso() ? "blank" : "carried";
}
// The practice code as one text (a back-end round's files joined by their markers), and a blank start.
function practiceCode() { return pr.editor && pr.editor.files ? joinFiles(pr.editor.files) : pr.editor ? pr.editor.value : ""; }
// Python starts from the pad's signature with a `pass` body, the way LeetCode starts a problem.
function practiceStarter() {
  return pr.lang === "ts" ? joinFiles(pr.review.starters || {}) : STARTERS[pr.lang] + (pr.lang === "python" ? pr.review.stub || "" : "");
}
// A fresh attempt: the clock, the day it started and the answer key's seal all start over with it.
function practiceLoad(code, start) {
  pr.draft = { ...pr.draft, code, start, elapsed: 0, peeked: false, day: todayIso() };
  drawAttemptsLine();
  if (pr.editor.models) {
    const files = splitFiles(code);
    for (const [name, model] of Object.entries(pr.editor.models)) model.setValue(files[name] || "");
  } else pr.editor.ed.setValue(code);
  pr.editor.ed.focus();
  clearMarks();
  $("pr-timer").textContent = "0:00";
  drawAttemptsLine();
  savePractice();
}
function practiceRun() {
  if (pr.lang !== "jsx") practiceTab("run");
  pr.runner.load(practiceCode());
}
// The problem, part by part. Later parts stay folded until the user asks for them, the way the interviewer adds them.
function drawPracticeParts() {
  const parts = pr.review.parts, box = $("pr-pad");
  box.replaceChildren();
  parts.forEach((p, i) => {
    if (i >= (pr.draft.revealed || 1)) {
      if (i === (pr.draft.revealed || 1)) {
        const b = document.createElement("div");
        b.className = "part-locked";
        b.innerHTML = `<button class="pill pill-small" type="button">Show part ${i + 1}</button><span>Added at ${fmt(p.t)}, once part ${i} worked.</span>`;
        b.querySelector("button").onclick = () => { pr.draft.revealed = i + 1; savePractice(); drawPracticeParts(); };
        box.appendChild(b);
      }
      return;
    }
    if (i) box.insertAdjacentHTML("beforeend", '<hr class="pad-sep">');
    box.insertAdjacentHTML("beforeend", renderPad(p.text));
  });
  $("pr-parts-sub").textContent = parts.length > 1 ? `${Math.min(pr.draft.revealed || 1, parts.length)} of ${parts.length} parts` : "";
}
function drawAttemptsLine() {
  const n = (pr.review.practice || []).length;
  $("pr-sub").textContent = [{ mine: "From your round code", carried: "Draft from another day: start over to count as today's redo" }[practiceStart()] || "From the starter code",
    n ? `${n} checked attempt${n === 1 ? "" : "s"}` : ""].filter(Boolean).join(" · ");
}
async function practiceTab(name) {
  if (name === "answer" && !pr.draft.peeked) {
    const ok = await confirmAlert({ title: "Look at the answer key?",
      text: "This attempt won't count as a redo from memory. The key stays open until you start over.",
      confirm: "Show it" });
    if (!ok) { $("pr-tab").value = pr.tab; $("pr-tab").dispatchEvent(new Event("change")); return; }
    pr.draft.peeked = true; savePractice();
  }
  pr.tab = name;
  if ($("pr-tab").value !== name) { $("pr-tab").value = name; prTabs && prTabs(); }
  $("pr-run").hidden = name !== "run"; $("pr-checkbox").hidden = name !== "check"; $("pr-answer").hidden = name !== "answer";
  if (name === "answer") drawPracticeAnswer();
  if (name === "check" && !$("pr-checkbox").childElementCount) {
    $("pr-checkbox").innerHTML = `<p class="practice-empty"><b>Check my work</b> results show here: each requirement, and last time's mistakes.</p>`;
  }
}
async function ensureAnswer(status) {
  const id = pr.id;
  let a = pr.review.answer || {};
  if (a.status === "ready") return a;
  if (a.status !== "writing") {
    const r = await post("/api/answer", { id, write: true, force: a.status === "failed" });
    a = await r.json();
    if (!r.ok) throw new Error(a.error || "The answer key couldn't start.");
  }
  const began = Date.now();
  while (a.status === "writing") {
    status(`Writing the answer key first. ${fmt((Date.now() - began) / 1000)}`);
    await new Promise((res) => setTimeout(res, 3000));
    if (pr.id !== id) throw new Error("left");
    a = await (await post("/api/answer", { id })).json();
  }
  if (a.status !== "ready") throw new Error(a.error || "The answer key couldn't be written.");
  pr.review.answer = a;
  $("pr-title").textContent = a.title || $("pr-title").textContent;
  return a;
}
function drawPracticeAnswer() {
  const box = $("pr-answer"), a = pr.review.answer || {};
  if (a.status !== "ready") {
    box.innerHTML = `<p class="practice-empty">The answer key isn't written yet.</p>`;
    ensureAnswer((t) => { box.innerHTML = `<p class="practice-empty">${escHtml(t)}</p>`; }).then(drawPracticeAnswer)
      .catch((e) => { if (e.message !== "left") box.innerHTML = `<p class="practice-empty">${escHtml(e.message)}</p>`; });
    return;
  }
  const notes = (a.notes || []).map((n, i) => ({ ...n, n: i + 1, line: findLine(a.code, n.match) }));
  box.innerHTML = `<div class="practice-answer-head"><p class="approach">${richMd(a.approach || "")}</p></div>`;
  const view = codeView(a.code, pr.lang, notes.map((n) => ({ line: n.line, n: n.n, tone: "good" })));
  view.classList.add("practice-code");
  box.append(view, noteCards(notes.map((n) => ({ ...n, html: `<p class="note-problem">${richMd(n.text)}</p>` })), view, "good"));
}
async function practiceCheck() {
  if (pr.checking || !pr.editor) return;
  const code = practiceCode();
  if (!code.trim() || code.trim() === practiceStarter().trim()) return notify("Write some code first.", { tone: "info" });
  practiceTab("check");
  const box = $("pr-checkbox"), id = pr.id;
  const btn = $("pr-check");
  pr.checking = true; btn.disabled = true; btn.classList.add("loading");
  const began = Date.now();
  const status = (t) => { box.innerHTML = `<div class="check-wait"><span class="wait-dot" aria-hidden="true"></span><p>${escHtml(t)}</p></div>`; };
  try {
    const a = await ensureAnswer(status);
    const tick = setInterval(() => status(`Checking ${a.requirements.length} requirements and last time's mistakes. ${fmt((Date.now() - began) / 1000)}`), 1000);
    status(`Checking ${a.requirements.length} requirements and last time's mistakes. 0:00`);
    let r, j;
    try { r = await post("/api/practice/check", { id, code, seconds: pr.draft.elapsed, start: practiceStart(), peeked: !!pr.draft.peeked }); j = await r.json(); }
    finally { clearInterval(tick); }
    if (pr.id !== id) return;
    if (!r.ok) throw new Error(j.error || "The check didn't finish.");
    pr.review.practice = j.attempts;
    drawAttemptsLine();
    drawCheck(j.result, code);
  } catch (e) {
    if (e.message !== "left" && pr.id === id) box.innerHTML = `<p class="practice-empty">${escHtml(e.message)}</p>`;
  } finally {
    pr.checking = false; btn.disabled = false; btn.classList.remove("loading");
  }
}
function drawCheck(res, code) {
  const box = $("pr-checkbox");
  const reqs = res.requirements || [], rep = res.repeated || [];
  const met = reqs.filter((q) => q.status === "met").length, again = rep.filter((q) => q.status === "repeated").length;
  const fixes = (res.fixes || []).map((f, i) => ({ ...f, n: i + 1, ...whereIs(f.match, code) }));
  box.innerHTML = `<div class="check-result">
      <div class="check-tally"><p><b>${met}</b> of ${reqs.length} requirements met</p>${rep.length ? `<p data-bad="${again > 0}"><b>${again}</b> of ${rep.length} past mistake${rep.length === 1 ? "" : "s"} repeated</p>` : ""}</div>
      <p class="check-summary">${richMd(res.summary || "")}</p>
      ${res.next ? `<p class="check-next"><b>Next time</b>${richMd(res.next)}</p>` : ""}
      <h4>Requirements</h4>
      <ol class="req-list compact">${reqs.map((q) => `<li data-status="${escHtml(q.status)}"><span class="req-chip">${REQ_LABELS[q.status] || escHtml(q.status)}</span>
        <div><p class="req-text">${richMd(q.requirement)}</p>${q.note ? `<p class="req-note">${richMd(q.note)}</p>` : ""}</div></li>`).join("")}</ol>
      ${rep.length ? `<h4>Last time's mistakes</h4><ol class="req-list compact">${rep.map((q) => `<li data-status="${q.status === "fixed" ? "met" : q.status === "repeated" ? "missed" : "not_reached"}">
        <span class="req-chip">${REPEAT_LABELS[q.status] || escHtml(q.status)}</span><div><p class="req-text">${richMd(q.mistake)}</p>${q.note ? `<p class="req-note">${richMd(q.note)}</p>` : ""}</div></li>`).join("")}</ol>` : ""}
      ${fixes.length ? `<h4>Bugs in this attempt</h4><div class="check-fixes"></div>` : ""}
    </div>`;
  const list = box.querySelector(".check-fixes");
  if (list) {
    for (const f of fixes) {
      const c = document.createElement("button");
      c.type = "button"; c.className = "note-card"; c.dataset.tone = "bad";
      c.innerHTML = `<span class="mk" data-tone="bad">${f.n}</span><div class="note-body">${f.line ? `<p class="note-line">${f.file ? escHtml(f.file) + ", line " : "Line "}${f.line}</p>` : ""}${fixHtml(f)}</div>`;
      c.onclick = () => {
        if (!f.line || !pr.editor) return;
        // In a back-end round the bug may be in the other file: show that tab first.
        if (f.file && pr.editor.strip) [...pr.editor.strip.children].find((t) => t.textContent === f.file)?.click();
        pr.editor.ed.revealLineInCenter(f.line); pr.editor.ed.setPosition({ lineNumber: f.line, column: 1 }); pr.editor.ed.focus();
      };
      list.appendChild(c);
    }
  }
  // The same bugs, marked on their lines (in whichever file they're in) until the code changes there.
  clearMarks();
  if (pr.editor && window.monaco) {
    const models = pr.editor.models || { "": pr.editor.ed.getModel() };
    for (const [name, model] of Object.entries(models)) {
      const mine = fixes.filter((f) => f.line && (f.file || "") === name);
      const ids = model.deltaDecorations([], mine.map((f) => ({
        range: new monaco.Range(f.line, 1, f.line, 1),
        options: { isWholeLine: true, className: "pr-bad-line", hoverMessage: { value: f.problem },
          stickiness: monaco.editor.TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges },
      })));
      pr.decorations.push([model, ids]);
    }
  }
}
// Where a fix's line is: in a back-end round, which file and which line of it; otherwise just the line.
function whereIs(match, code) {
  if (pr.editor && pr.editor.models) {
    for (const [file, model] of Object.entries(pr.editor.models)) {
      const line = findLine(model.getValue(), match);
      if (line) return { file, line };
    }
    return { file: "", line: 0 };
  }
  return { file: "", line: findLine(code, match) };
}
function clearMarks() {
  for (const [model, ids] of pr.decorations) { try { model.deltaDecorations(ids, []); } catch (_) { /* disposed */ } }
  pr.decorations = [];
}
