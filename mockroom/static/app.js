// Mock Room client. The server holds the interviewer; this page runs the call around it: the mic and a streaming
// speech-to-text engine (audio.js), the interviewer's voice, the editor (editors.js), the preview and the board.
// How things look and respond (symbols, the level bars, controls, notices, the alert) lives in ui.js.
//
// The hard part is turn-taking. The speech engine decides when a spoken turn ends, from their words as well as the
// silence. On top of that, a pause while the user's typing never hands the floor over (the user's coding, not done), and
// Ctrl+Enter forces the hand-off after the engine has finalized their last words.

const PY_STARTER = "# Ctrl+Shift+Enter runs this file.\n";  // a Python editor's first line
const $ = (id) => document.getElementById(id);

const MODE_BLURBS = {
  coding: "An unseen LeetCode-style problem. You code in Python and run it as you go.",
  lld: "Classes, interfaces and working code, then a change request and concurrency.",
  frontend: "A React component against a slow, flaky fake API, with a live preview.",
  backend: "An Express server on SQLite that runs as you build. API only, or full stack with React.",
  design: "A new-grad system design on a whiteboard, with a notes pane.",
  behavioral: "A few questions with deep follow-ups, the way Meta and Amazon run them.",
  deepdive: "Your résumé, with three levels of follow-up on each claim.",
  fundamentals: "OS, networking, databases and concurrency, followed up until you can't answer.",
};
const SURFACES = {
  code: ["coding", "Editor and console"],
  react: ["frontend", "Editor and live preview"],
  backend: ["backend", "Editor, server and requests"],
  board: ["design", "Whiteboard and notes"],
  voice: ["behavioral", "Voice only, like a phone screen"],
};
const EDITOR_NOTES = {
  nvim: "Your own Neovim config and language servers. Copilot is off.",
  coderpad: "Monaco with Vim keys, like CoderPad. Use it the week before a CoderPad round.",
};
const PATIENCE_NOTES = {
  quick: "Hands over soon after you stop.",
  normal: "Waits through short pauses.",
  patient: "Waits through long thinking pauses. Ctrl+Enter still hands over at once.",
};
const VOICE_SERVICES = {
  // What stays true about each voice; anything that changes (credits, today's quota) comes from the server's
  // live status line, appended in voiceNote().
  elevenlabs: ["ElevenLabs v4 Turbo", "Natural, quick to start. 0.5 credit per character."],
  "elevenlabs-v4": ["ElevenLabs v4", "Most natural, about 2 s slower to start. 1 credit per character."],
  gemini: ["Gemini 3.8 Flash", "Natural, about 2 s to start."],
  deepgram: ["Deepgram", "Starts in about 0.6 s. Paid from your Deepgram credit."],
  chrome: ["Chrome (built-in)", "Robotic, but always works."],
};
// A pause this long after their last keystroke still counts as typing, so the floor stays theirs.
const TYPING_GRACE_MS = 2500;
// Thinking aloud while coding can go on for a while; pass it along so the interviewer isn't in the dark, and let it
// decide (it usually just listens).
const HOLD_MAX_MS = 45000;
// The user started speaking this soon after the interviewer's voice began (or before it): they started together, which is
// the call's latency at work (their next sentence was already on its way), not them cutting in. A person needs well
// over a second to hear a line, decide to interrupt and get two words out, and the transcriber adds about half a
// second before their first words show up at all.
const OVERLAP_MS = 1800;
// Sounds that aren't words: on their own they don't take the floor.
const FILLERS = new Set(["um", "uh", "uhm", "umm", "hmm", "hm", "mm", "mhm", "ah", "er", "erm", "eh", "oh"]);
const realWords = (s) => (String(s || "").toLowerCase().match(/[a-z0-9']+/g) || []).filter((w) => !FILLERS.has(w));
const MIN_SCORED_MINUTES = 8;

const st = {
  setup: null, mode: "coding", sid: null, meta: null, started: 0, minutes: 45,
  inflight: false, queued: null, ended: false, muted: false, retries: 0,
  heard: "", heardSince: 0, heardFrom: 0, utterFrom: 0, partial: "", forceSend: false, lastTyped: 0,
  lastActivity: 0, lastTurnAt: 0, nudged: false, marks: new Set(),
  turnId: 0, droppedTurn: -1, spokenThisTurn: "", audibleAt: 0, floor: null, lastInterviewerLine: "",
  editor: null, code: "", codeDirty: false, previewError: null, sentPreviewError: null,
  board: "", boardDirty: false, boardApi: null, endAfterSpeech: false,
  mic: null, listener: null, voice: null, headphones: false, bars: null, setupBars: null,
};

// ---------------- helpers ----------------
const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
// A span of time in a sentence ("1 min 13 s"); fmt is for clocks, where "1:13" can't be misread as hours.
const duration = (s) => { const m = Math.floor(s / 60), r = Math.floor(s % 60); return m ? `${m} min ${r} s` : `${r} s`; };
// Round names in title style, like every other title and button in the room (the server keeps its own names).
const MODE_TITLES = { coding: "Coding", lld: "Low-Level Design", frontend: "Front-End (React)", backend: "Back End & Full Stack", design: "System Design",
  behavioral: "Behavioral", deepdive: "Résumé Deep Dive", fundamentals: "CS Fundamentals" };
const modeTitle = (k) => MODE_TITLES[k] || (st.setup && st.setup.modes[k] && st.setup.modes[k].name) || capitalize(String(k));
const store = {
  get(k, d) { try { const v = localStorage.getItem("mockroom." + k); return v === null ? d : JSON.parse(v); } catch (_) { return d; } },
  set(k, v) { try { localStorage.setItem("mockroom." + k, JSON.stringify(v)); } catch (_) {} },
};
// Errors must be visible in every round, voice rounds included, or a failure just sounds like silence.
function showError(msg) { notify(msg); }
function consoleLog(line) {
  const c = $("console"); c.textContent = (c.textContent + "\n" + line).slice(-6000).trimStart(); c.scrollTop = c.scrollHeight;
}
function option(sel, value, label) { const o = document.createElement("option"); o.value = value; o.textContent = label; sel.appendChild(o); }
const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);
// What each speaker said last, in the dock and (in voice rounds) on the call screen.
// Text pushed past the top of the bottom-pinned box doesn't count toward scrollHeight, so the overflow check
// measures an inner span instead.
function setCap(el, text) {
  const span = document.createElement("span"); span.textContent = text;
  if (text) el.replaceChildren(span); else el.replaceChildren();  // truly empty, so :empty hides the row
  el.classList.toggle("overflow", span.offsetHeight > el.clientHeight + 1);
}
// Captions show whole sentences: the one being said now, and the one before it, dimmer. A caption that opens
// mid-sentence reads as clipped.
const sentencesOf = (text) => text.split(/(?<=(?<!\b(?:e\.g|i\.e|vs|etc|Dr|Mr|Mrs|Ms))[.!?]["')\]]*)\s+/).map((t) => t.trim()).filter(Boolean);
function setSentences(el, text) {
  const parts = sentencesOf(text), cur = parts.pop() || "", prev = parts.pop() || "";
  if (!cur) { el.replaceChildren(); el.classList.remove("overflow"); return; }
  const wrap = document.createElement("span");
  if (prev) { const p = document.createElement("span"); p.className = "prev"; p.textContent = prev + " "; wrap.appendChild(p); }
  wrap.append(cur);
  el.replaceChildren(wrap);
  // If the previous sentence doesn't fit whole, it goes: a caption never opens partway through a sentence.
  if (prev && wrap.offsetHeight > el.clientHeight + 1) wrap.firstChild.remove();
  el.classList.toggle("overflow", wrap.offsetHeight > el.clientHeight + 1);
}
function capInt(text) { setSentences($("cap-int"), text); setSentences($("stage-int"), text); }
function capYou(text) { setCap($("cap-you"), text); $("stage-you").textContent = text; }
// The conversation so far, in code rounds' side panel: what each of them said, to read a constraint again.
// A turn the server bounced (409) is sent again with the same extra object; it was logged the first time.
const loggedSends = new WeakSet();
function logLine(who, text) {
  const box = $("convo");
  if ($("convo-panel").hidden || !text.trim()) return;
  const m = document.createElement("div");
  m.className = "msg msg-" + who;
  m.innerHTML = `<span class="msg-who">${who === "you" ? "You" : "Interviewer"}</span>`;
  m.append(text.trim());
  const atEnd = box.scrollHeight - box.scrollTop - box.clientHeight < 40;
  box.appendChild(m);
  if (atEnd) box.scrollTop = box.scrollHeight;  // follow along, unless the user scrolled up to reread
}

// ---------------- views ----------------
// Home, history, a past round's scorecard and practicing its problem are routes (#/, #/history, #/round/<id>,
// #/practice/<id>). The room is a state of one interview, so it's never routed: a reload mid-round asks first
// (beforeunload). Once the round is scored, its report takes the round's own route.
let viewToken = 0;  // bumped on every view change, so a late async render can tell it's no longer wanted
function setView(name) {
  const changed = $(name).hidden;
  viewToken++;
  if (name !== "practice" && pr.id) closePractice();  // its clock stops and its draft is saved
  if (name !== "rep") closeRep();  // also stops a rep whose card is still loading
  if (name !== "results") talkFor(null);
  if (name !== "hunt") closeHunt();  // its clock stops and its draft is saved
  for (const v of ["home", "today", "reps", "rep", "set", "you", "protocol", "hunt", "problems", "history", "results", "room", "practice"]) $(v).hidden = v !== name;
  if (name === "room") { $("palette").hidden = true; $("sheet").hidden = true; }
  document.body.classList.toggle("in-room", name === "room");
  document.body.classList.toggle("in-results", name === "results");
  document.body.classList.toggle("in-practice", name === "practice" || name === "rep" || name === "hunt");
  for (const a of document.querySelectorAll("[data-route]")) {
    if (a.closest(".nav-links")) a.setAttribute("aria-current", a.dataset.route === name ? "page" : "false");
  }
  if (name !== "home") stopHomeOrb();
  else startHomeOrb();
  if (changed) window.scrollTo({ top: 0, behavior: "instant" });
}
// The view the user was on before this one, so a scorecard opened from History (or Today, or You) goes back there.
let routeNow = "";
const BACK_NAMES = { "": "Mock rounds", today: "Today", reps: "Reps", you: "You", protocol: "Protocol", problems: "Practice", history: "History" };
function setResultsBack(from) {
  const name = from.replace(/^#\/?/, "");
  const known = name in BACK_NAMES && from !== "";
  $("results-back").href = known ? (from || "#/") : "#/history";
  $("results-back").querySelector(".results-back-label").textContent = known ? `Back to ${BACK_NAMES[name]}` : "All rounds";
}
function route() {
  if (st.sid && !st.ended) return;  // mid-interview the room stays put
  // After a round, the page's state belongs to that round; anywhere else starts from a fresh page.
  if (st.sid) { location.reload(); return; }
  const from = routeNow;
  routeNow = location.hash || "#/";
  // An in-page anchor ("Choose a round"): the browser scrolls; just make sure home is up (it is, unless loaded so).
  if (location.hash && !location.hash.startsWith("#/")) { if (!st.homeOrb) setView("home"); return; }
  const h = location.hash.replace(/^#\/?/, "");
  if (h === "palette") { history.replaceState(null, "", "#/"); setView("home"); if (st.home) openPalette(); else st.paletteAfterHome = true; return; }
  if (h === "history") { setView("history"); document.title = "History – Mock Room"; renderHistory(); return; }
  if (h === "today") { setView("today"); document.title = "Today – Mock Room"; renderToday(); drawSetCards($("td-sets")); return; }
  if (h === "problems") { setView("problems"); document.title = "Practice – Mock Room"; renderProblems(); return; }
  if (h === "reps") { setView("reps"); document.title = "Reps – Mock Room"; renderReps(); return; }
  if (h === "you") { setView("you"); document.title = "You – Mock Room"; renderYou(); return; }
  if (h === "protocol") { setView("protocol"); document.title = "Protocol – Mock Room"; renderProtocol(); return; }
  const hm = h.match(/^hunt\/([\w-]+)$/);
  if (hm) { openHunt(hm[1]); return; }
  const sm = h.match(/^set\/([\w-]+)(?:\/read\/([\w-]+))?$/);
  if (sm) { openSet(sm[1], sm[2]); return; }
  const rm = h.match(/^rep\/([\w-]+)(\/learn)?$/);
  if (rm) { openRep(rm[1], rm[2] ? "learn" : "recall"); return; }
  const m = h.match(/^round\/([\w-]+)$/);
  if (m) { setResultsBack(from); openSession(m[1]); return; }
  const pm = h.match(/^practice\/([\w-]+)$/);
  if (pm) { openPractice(pm[1]); return; }
  setView("home"); document.title = "Mock Room";
}

// ---------------- home ----------------
// Each round's own light (its tile and its sheet), and a miniature of the surface it uses.
// Hue in the room means who has the floor, so the rounds themselves stay neutral.
const MODE_TINTS = Object.fromEntries(["coding", "lld", "frontend", "backend", "design", "behavioral", "deepdive", "fundamentals"].map((k) => [k, "#d6dcff"]));
// A hand-drawn box, as on the Excalidraw board: two slightly different passes of a wobbly rectangle.
function roughRect(x, y, w, h, seed) {
  const j = (k) => (Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453 % 1) * 1.6;
  const pass = (o) => `M${x + j(o)} ${y + j(o + 1)} L${x + w + j(o + 2)} ${y + j(o + 3)} L${x + w + j(o + 4)} ${y + h + j(o + 5)} L${x + j(o + 6)} ${y + h + j(o + 7)} Z`;
  return `<path class="rough" d="${pass(1)}"/><path class="rough faint" d="${pass(9)}"/>`;
}
const MODE_ART = {
  coding: () => `<div class="art art-code"><div class="code-body"><span class="ln">1\n2\n3\n4\n5</span><span><span class="k">def</span> <span class="f">first_missing</span>(nums):
    n = <span class="f">len</span>(nums)
    <span class="k">for</span> i <span class="k">in</span> <span class="f">range</span>(n):
        <span class="k">while</span> <span class="n">0</span> &lt; nums[i] &lt;= n:
            j = nums[i] - <span class="n">1</span><span class="cursor"></span></span></div>
    <div class="lualine"><b>NORMAL</b><span>main</span><span>solution.py</span><span class="push">python</span><span>5:31</span></div></div>`,
  frontend: () => `<div class="art art-browser"><div class="bar"><i></i><i></i><i></i><span>localhost:3000</span></div><div class="page">
    <div class="search">pri<span class="caret"></span></div>
    <div class="row"><i></i><b>Priya Patel</b><span>admin</span></div>
    <div class="row"><i></i><b>Prithvi Rao</b><span>agent</span></div>
    <div class="row dim"><i></i><b>Loading…</b></div></div></div>`,
  // A request, its response, and the server's log: what a back-end round looks like from the inside.
  backend: () => `<div class="art art-api"><div class="api-req"><b>POST</b><span>/applications/1004/approve</span><i class="ok">200</i><em>9 ms</em></div>
    <div class="api-req"><b>POST</b><span>/applications/1004/approve</span><i class="bad">409</i><em>4 ms</em></div>
    <pre class="api-body">{ <span class="k">"error"</span>: <span class="s">"already approved"</span> }</pre>
    <div class="api-log"><span>listening</span><span class="err">SqliteError: UNIQUE constraint failed</span><span class="cursor"></span></div></div>`,
  design: () => `<div class="art art-board"><svg viewBox="0 0 360 160" preserveAspectRatio="xMidYMid meet">
    ${roughRect(10, 58, 74, 38, 1)}${roughRect(132, 56, 84, 42, 2)}${roughRect(268, 14, 82, 34, 3)}${roughRect(268, 104, 82, 34, 4)}
    <path class="rough arrow" d="M86 77 C104 76 114 78 130 77 M122 71 L131 77 L122 83"/>
    <path class="rough arrow" d="M218 70 C238 58 248 38 266 32 M256 30 L267 31 L262 41"/>
    <path class="rough arrow" d="M218 86 C238 98 248 116 266 120 M258 126 L267 120 L257 114"/>
    <text x="24" y="82">client</text><text x="146" y="82">api + cache</text><text x="286" y="36">redis</text><text x="282" y="126">postgres</text>
    <text class="note" x="128" y="140">hold seats 10 min?</text></svg></div>`,
  lld: () => `<div class="art art-graph"><svg viewBox="0 0 360 160" preserveAspectRatio="xMidYMid meet">
    <path class="edge" d="M118 58 H160"/><path class="edge" d="M240 58 H272"/><path class="edge" d="M200 98 V116"/>
    <g class="node"><rect x="8" y="22" width="110" height="74" rx="10"/><text x="20" y="42">ParkingLot</text><text class="m" x="20" y="64">+ park(car)</text><text class="m" x="20" y="82">+ leave(id)</text></g>
    <g class="node hot"><rect x="160" y="22" width="80" height="74" rx="10"/><text x="172" y="42">Level</text><text class="m" x="172" y="64">spots</text><text class="m" x="172" y="82">+ find()</text></g>
    <g class="node"><rect x="272" y="30" width="80" height="54" rx="10"/><text x="284" y="50">Spot</text><text class="m" x="284" y="70">size</text></g>
    <g class="node"><rect x="150" y="116" width="100" height="34" rx="9"/><text x="166" y="137">Ticket</text></g></svg></div>`,
  behavioral: () => `<div class="art art-call"><span class="mini-orb"></span>
    <p>Tell me about a time you disagreed with a teammate. What did you do first?</p></div>`,
  // An example résumé claim and the follow-up a deep dive asks about it.
  deepdive: () => `<div class="art art-resume"><p class="r-head">Acme Corp, Software Engineering Intern</p>
    <p>Rebuilt the bulk export with batching, <mark>taking it from 5 minutes to 5 seconds</mark>.</p>
    <span class="comment">How did you measure that?</span></div>`,
  fundamentals: () => `<div class="art art-ladder"><p>What happens on a page fault?</p><p>Who walks the page table on a TLB miss?</p>
    <p>And if the page is on disk?</p><p class="deep">Why not just make the TLB bigger?<span class="caret"></span></p></div>`,
};

let refreshEditor = () => {}, refreshPatience = () => {}, refreshShape = () => {};
async function initSetup() {
  hydrateIcons(); hydrateKeys();
  st.setupBars = new LevelBars($("meter"), 5);
  st.sheetBars = new LevelBars($("sheet-meter"), 5);
  const r = await post("/api/setup");
  st.setup = await r.json();
  renderTiles();
  for (const c of st.setup.companies) option($("company"), c, capitalize(c));
  for (const u of st.setup.units || []) option($("unit"), u.id, `${u.id}: ${u.title}${u.status === "todo" ? "" : " (" + u.status + ")"}`);
  // Neovim runs in a pty on the server: not on Windows, and only where nvim is installed.
  if (!st.setup.nvim) $("editor-choice").querySelector('option[value="nvim"]')?.remove();
  refreshEditor = segmented($("editor-choice"), "Editor");
  refreshShape = segmented($("shape"), "Shape");
  $("shape").value = store.get("shape", "api");
  $("shape").addEventListener("change", syncSetup);
  refreshPatience = segmented($("patience"), "Wait for me to finish");
  initSpeechChoices();
  $("headphones").checked = store.get("headphones", false);
  $("captions").checked = store.get("captions", true);
  $("patience").value = store.get("patience", "normal");
  $("editor-choice").value = st.setup.nvim ? store.get("editor", "coderpad") : "coderpad";
  $("company").onchange = onCompany;
  $("problem").onchange = syncSetup;
  $("unit").onchange = syncSetup;
  $("editor-choice").addEventListener("change", syncSetup);
  $("patience").addEventListener("change", syncSetup);
  for (const id of ["stt", "voice-service", "voice"]) $(id).addEventListener("change", audioSummary);
  $("headphones").onchange = () => store.set("headphones", $("headphones").checked);
  for (const b of document.querySelectorAll(".stepper-btn")) {
    b.onclick = () => { const m = $("minutes"); m.value = Math.min(90, Math.max(5, (+m.value || 45) + +b.dataset.step)); };
  }
  $("mic-test").onclick = micTest;
  $("check-mic").onclick = micTest;
  $("voice-test").onclick = voiceTest;
  $("check-voice").onclick = voiceTest;
  $("hero-orb").onclick = voiceTest;
  $("start").onclick = start;
  $("sheet-close").onclick = closeSheet;
  $("sheet-scrim").onclick = closeSheet;
  initPalette();
  initPractice();
  initTalk();
  initProblems();
  initReps();
  initProtocol();
  initScoreWatch();
  // As the form scrolls, the sheet's title compacts, so the fields get the room.
  $("sheet").querySelector(".sheet-body").addEventListener("scroll", (e) => $("sheet").classList.toggle("scrolled", e.target.scrollTop > 8));
  document.addEventListener("keydown", (e) => {
    if ($("sheet").hidden || st.sid || st.starting) return;
    if (e.key === "Escape") { e.preventDefault(); closeSheet(); }
    if (e.ctrlKey && e.key === "Enter" && !$("start").disabled) { e.preventDefault(); start(); }
  });
  window.addEventListener("hashchange", route);
  route();
  checkSignIn();
  $("signin-copy").onclick = () => copyCommand($("signin-copy"), "claude auth login");
  await renderHomeData();
  if (st.paletteAfterHome) { st.paletteAfterHome = false; openPalette(); }
  // /prep hands out links like ?mode=frontend&company=acme&unit=fe-async: they open that round, ready to start.
  const q = new URLSearchParams(location.search);
  // A preset applies once: off the address it goes, so a reload (or the reload after a round) doesn't reopen it.
  if (location.search) history.replaceState(null, "", location.pathname + location.hash);
  if (q.get("mode") && st.setup.modes[q.get("mode")]) {
    let retake = null;
    if (q.get("retake")) {  // "Retake as a mock" on a report: that round's settings, and its problem
      const r = await post("/api/session", { id: q.get("retake") }).catch(() => null);
      const j = r && r.ok ? await r.json() : null;
      if (j && j.review && j.review.can_retake) retake = { id: j.id, at: j.at, verdict: j.verdict, company: j.company, minutes: j.planned };
    }
    openSheet(q.get("mode"), { drill: q.get("drill"), company: q.get("company") || retake?.company, unit: q.get("unit"), problem: q.get("problem"), topic: q.get("topic"),
      minutes: q.get("minutes") || retake?.minutes, editor: q.get("editor"), headphones: q.get("headphones"), shape: q.get("shape"), retake });
  }
}

function renderTiles() {
  const box = $("modes");
  box.replaceChildren();
  // The tiles rise in on the first visit of a session only; coming back to home shouldn't replay it.
  let first = false;
  try { first = !sessionStorage.getItem("mockroom.seen"); sessionStorage.setItem("mockroom.seen", "1"); } catch (_) {}
  Object.entries(st.setup.modes).forEach(([key, m], i) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "tile" + (first ? " reveal" : ""); b.setAttribute("role", "listitem"); b.dataset.mode = key;
    b.style.setProperty("--tint", MODE_TINTS[key]); b.style.setProperty("--d", i);
    b.innerHTML = `<div class="tile-core"><div class="tile-art">${(MODE_ART[key] || (() => ""))()}</div>
      <span class="tile-go">${icon("arrowRight")}</span>
      <div class="tile-meta"><p class="tile-title"><span></span><span class="tile-len">${m.minutes} min</span></p><p class="tile-blurb"></p></div></div>`;
    b.querySelector(".tile-title span").textContent = modeTitle(key);
    b.querySelector(".tile-blurb").textContent = MODE_BLURBS[key] || "";
    b.onclick = () => openSheet(key);
    // The tile's light follows the pointer (set on the card, read by its ::before).
    b.addEventListener("pointermove", (e) => {
      const r = b.getBoundingClientRect();
      b.style.setProperty("--mx", `${e.clientX - r.left}px`); b.style.setProperty("--my", `${e.clientY - r.top}px`);
    });
    box.appendChild(b);
  });
}

// The greeting, the round worth doing next, upcoming loops and recent rounds.
async function renderHomeData() {
  const now = new Date();
  const hr = now.getHours();
  const greeting = `Good ${hr < 5 ? "evening" : hr < 12 ? "morning" : hr < 18 ? "afternoon" : "evening"}`;
  $("home-date").textContent = now.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
  $("greeting").textContent = st.setup?.name ? `${greeting}, ${st.setup.name}.` : `${greeting}.`;
  let home = { loops: [], recent: [], map: {} };
  try {
    const r = await post("/api/home", {});
    const j = await r.json();
    if (r.ok) home = { loops: Array.isArray(j.loops) ? j.loops : [], recent: Array.isArray(j.recent) ? j.recent : [], map: j.map || {} };
  } catch (_) { /* the page still works without it */ }
  st.home = home;
  renderTodayStrip();
  const next = home.loops.find((l) => st.setup.modes[l.suggest?.mode]);
  if (next) {
    // The headline is the fact that matters today, not a greeting: how long until the next loop.
    const s = next.suggest, company = s.company && capitalize(s.company);
    const style = company ? `${company}-style ${modeTitle(s.mode).toLowerCase()}` : modeTitle(s.mode).toLowerCase();
    const name = next.name.replace(/^the /i, "");
    $("greeting").textContent = next.days === 0 ? `${capitalize(name)} is today.` : `${capitalize(dayCount(next.days))} to ${next.name.replace(/^the /i, "the ")}.`;
    if (s.unit) {
      // /prep taught a unit for this loop and it hasn't been proved: proving it is what moves the map.
      $("hero-sub").innerHTML = `Next: pass <b>${escHtml(s.unit_title)}</b> in a ${escHtml(style)} round.`;
    } else {
      $("hero-sub").innerHTML = `Next: a <b>${escHtml(style)} round</b>, ${st.setup.modes[s.mode].minutes} min.`;
    }
    $("hero-start-label").textContent = company ? `Start the ${company} round` : `Start a ${modeTitle(s.mode).toLowerCase()} round`;
    $("hero-start").onclick = () => openSheet(s.mode, { company: s.company, editor: s.editor, unit: s.unit });
  } else {
    $("hero-start").onclick = () => openSheet("coding");
  }
  // Coming up
  const loops = $("loops");
  loops.replaceChildren();
  // The next five; the rest are a Ctrl+K away ("Rehearse …"), so the list stays a glance, not a calendar.
  const more = home.loops.length - 5;
  $("loops-meta").replaceChildren();
  // The whole map's progress, so the page shows the work /prep has moved along, not just the calendar.
  const m = home.map || {};
  if (m.units) {
    const t = document.createElement("span");
    t.textContent = `Map: ${m.proved || 0} of ${m.units} units passed${m.learned ? ` · ${m.learned} learned` : ""}`;
    $("loops-meta").appendChild(t);
  }
  if (more > 0) {
    const b = document.createElement("button"); b.type = "button"; b.className = "list-link"; b.textContent = `+${more} more`;
    b.onclick = () => openPalette(); b.style.marginLeft = "12px"; $("loops-meta").appendChild(b);
  }
  if (!home.loops.length) loops.innerHTML = `<p class="empty"><b>Nothing on the calendar.</b>Loops you add with /prep show here.</p>`;
  for (const l of home.loops.slice(0, 5)) {
    const r = l.ready || {};
    // The loop's description often opens with its own name ("Acme round 1: …"), which the row title already says.
    const base = l.name.replace(/^the /i, "").replace(/\s*\(.*\)$/, "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const what = String(l.what || "").replace(new RegExp(`^(the )?${base}:\\s*`, "i"), "");
    const sub = (l.firm === "estimate" ? "Estimated date · " : "") + capitalize(what);
    const ready = r.total ? `<span class="tag" title="Map units for this loop that passed their check">${r.proved} of ${r.total} units passed</span>` : "";
    const row = rowItem({
      big: String(l.days), small: l.days === 1 ? "day" : "days", title: capitalize(l.name), sub,
      side: `${ready}<span class="row-go">${l.suggest.unit ? "Test a unit" : "Start a round"} ${icon("arrowRight")}</span>`,
    });
    row.onclick = () => openSheet(l.suggest.mode, { company: l.suggest.company, editor: l.suggest.editor, unit: l.suggest.unit });
    loops.appendChild(row);
  }
  // False starts (under a minute, unscored) stay in History; home shows rounds that happened.
  const real = home.recent.filter((r) => r.scored || r.live || r.scoring || r.interrupted || (secondsOf(r.actual) ?? 0) >= 60).slice(0, 5);
  renderSessions($("recent"), real, "Rounds you finish show here with their scorecards.");
}
const dayWords = (d) => (d === 0 ? "today" : d === 1 ? "tomorrow" : `in ${d} days`);
const NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
  "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"];
const dayCount = (d) => `${NUMBER_WORDS[d] || d} day${d === 1 ? "" : "s"}`;
function rowItem({ big, small, title, sub, side }) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "row-item";
  b.innerHTML = `<span class="row-when"><b></b><span></span></span><span class="row-main"><span class="row-title"></span>`
    + `<span class="row-sub" style="display:block"></span></span><span class="row-side">${side}</span>`;
  b.querySelector(".row-when b").textContent = big; b.querySelector(".row-when span").textContent = small;
  b.querySelector(".row-title").textContent = title; b.querySelector(".row-sub").textContent = sub || "";
  return b;
}
// A saved round as a row. Rows on one day share their date, so the left column shows the time when it would repeat.
const secondsOf = (clock) => { const m = String(clock || "").match(/^(\d+):(\d{2})$/); return m ? +m[1] * 60 + +m[2] : null; };
function sessionRow(s, timeFirst) {
  const at = new Date(s.at);
  const time = at.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  const secs = secondsOf(s.actual);
  const verdict = typeof s.verdict === "string" ? s.verdict : "";
  const ds = s.drill_score;
  const chip = s.real ? [s.solved ? "Real · solved" : "Real · not solved", s.solved ? "good" : "warn"]
    : s.live ? ["In progress", "mid"] : s.scoring ? ["Scoring", "mid"] : verdict ? [verdict, VERDICT_TONES[verdict.toLowerCase()] || "mid"]
    : ds && ds[1] ? [`${ds[0]} of ${ds[1]} moves`, ds[0] / ds[1] >= 0.8 ? "good" : ds[0] / ds[1] >= 0.5 ? "mid" : "warn"]
    : s.failed ? ["Scoring failed", "warn"] : s.interrupted ? ["Scoring stopped", "warn"] : ["Not scored", "none"];
  const length = secs === null ? "" : secs < 60 ? `${secs} s` : `${Math.round(secs / 60)} min`;
  // "Too short" only when it was: a failed score, a round being scored, or an abandoned long round is something else.
  const short = !s.real && !s.scored && !s.failed && !s.live && !s.scoring && !s.interrupted && !s.drill && secs !== null && secs < MIN_SCORED_MINUTES * 60;
  const sub = [s.topic, length && (short ? `${length}, too short to score` : length)].filter(Boolean).join(", ");
  const row = rowItem({
    big: timeFirst ? time.replace(/\s?[AP]M$/i, "") : String(at.getDate()),
    small: timeFirst ? (time.match(/[AP]M$/i) || [""])[0] : at.toLocaleDateString(undefined, { month: "short" }),
    title: s.drill ? s.drill_name : s.real ? (s.real_name || `Real interview${s.company ? `, ${capitalize(s.company)}` : ""}`)
      : modeTitle(s.mode) + (s.company ? `, ${capitalize(s.company)}` : ""), sub: sub || (s.live ? "Happening now" : s.scoring ? "Being scored now" : ""),
    side: `<span class="verdict-chip" data-tone="${chip[1]}">${escHtml(chip[0])}</span>`,
  });
  row.onclick = () => { location.hash = `#/round/${s.id}`; };
  return row;
}
function renderSessions(box, list, emptyText) {
  box.replaceChildren();
  if (!list.length) { box.innerHTML = `<p class="empty"><b>No rounds yet.</b>${escHtml(emptyText)}</p>`; return; }
  // Times instead of dates only when every row is today; otherwise the date is the information.
  const today = new Date().toDateString();
  const allToday = list.every((s) => new Date(s.at).toDateString() === today);
  for (const s of list) box.appendChild(sessionRow(s, allToday));
}
// History: what the record says first (rounds, time, the rubric's trend), then every round by day. Rounds under a
// minute are false starts, so each day folds them into one line.
async function renderHistory() {
  const token = viewToken, box = $("history-rows");
  let list;
  try {
    const r = await post("/api/home", {});
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "the server said no");
    list = Array.isArray(j.recent) ? j.recent : [];
  } catch (e) { box.innerHTML = `<p class="empty"><b>History didn't load.</b>${escHtml(e.message)}</p>`; return; }
  if (token !== viewToken) return;
  const scored = list.filter((s) => s.scored);
  const mocks = list.filter((s) => !s.real), real = list.length - mocks.length;
  const minutes = Math.round(mocks.reduce((a, s) => a + (secondsOf(s.actual) || 0), 0) / 60);
  $("history-summary").textContent = list.length
    ? `${mocks.length} round${mocks.length === 1 ? "" : "s"} · ${scored.length} scored · ${minutes >= 60 ? `${Math.floor(minutes / 60)} h ${minutes % 60} min` : `${minutes} min`} total`
      + (real ? ` · ${real} real interview${real === 1 ? "" : "s"}` : "")
    : "";
  $("history-trends").innerHTML = trendsHtml(scored.slice(0, 10).reverse());
  box.replaceChildren();
  if (!list.length) { box.innerHTML = `<p class="empty"><b>No rounds yet.</b>Your rounds and their scorecards show here.</p>`; return; }
  const today = new Date().toDateString(), yesterday = new Date(Date.now() - 864e5).toDateString();
  const byDay = new Map();
  for (const s of list) { const d = new Date(s.at).toDateString(); if (!byDay.has(d)) byDay.set(d, []); byDay.get(d).push(s); }
  for (const [day, rows] of byDay) {
    const h = document.createElement("p");
    h.className = "day-head";
    h.textContent = day === today ? "Today" : day === yesterday ? "Yesterday" : new Date(day).toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
    box.appendChild(h);
    const short = rows.filter((s) => !s.scored && !s.live && !s.scoring && !s.failed && !s.interrupted && (secondsOf(s.actual) ?? 0) < 60);
    for (const s of rows) if (!short.includes(s)) box.appendChild(sessionRow(s, true));
    if (short.length) {
      const p = document.createElement("p"); p.className = "short-rounds";
      p.textContent = short.length === 1 ? "1 false start (under 1 min)" : `${short.length} false starts (under 1 min)`;
      box.appendChild(p);
    }
  }
}
// One small line chart per rubric dimension over the last scored rounds, against the hire bar at 3.
function trendsHtml(rounds) {
  if (!rounds.length) return `<p class="trends-empty">Score trends show here after your first scored round.</p>`;
  // The newest round's rubric first (rounds of different types score different things), case folded.
  const lower = (r) => Object.fromEntries(Object.entries(r.scores || {}).map(([k, v]) => [k.toLowerCase(), v]));
  rounds = rounds.map((r) => ({ ...r, scores: lower(r) }));
  const dims = [...new Set([...rounds].reverse().flatMap((r) => Object.keys(r.scores)))].slice(0, 6);
  const W = 132, H = 36, x = (i) => (rounds.length === 1 ? W / 2 : 4 + (i * (W - 8)) / (rounds.length - 1)), y = (v) => H - 4 - ((v - 1) / 3) * (H - 8);
  return dims.map((d) => {
    const pts = rounds.map((r, i) => [i, r.scores?.[d]]).filter(([, v]) => typeof v === "number");
    if (!pts.length) return "";
    const last = pts[pts.length - 1][1];
    const path = pts.map(([i, v], k) => `${k ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
    return `<div class="trend" data-bar="${last >= 3 ? "met" : "below"}"><p><span>${escHtml(capitalize(d))}</span><b>${escHtml(String(last))}</b></p>
      <svg viewBox="0 0 ${W} ${H}" aria-hidden="true"><line class="bar" x1="0" x2="${W}" y1="${y(3)}" y2="${y(3)}"/><path d="${path}"/>
      <circle cx="${x(pts[pts.length - 1][0])}" cy="${y(last)}" r="2.5"/></svg></div>`;
  }).join("");
}

// The home orb: the interviewer at rest. It speaks when tapped (the voice preview) and listens during the mic test.
function startHomeOrb() {
  if (!st.homeOrb && $("home-orb")) st.homeOrb = new Orb($("home-orb"), { state: "listening", glow: 1.2 });
  st.homeOrbState = null;  // so the first frame sets home's own light, whatever the last view left
  if (st.homeLoop) return;
  const loop = () => {
    if (!st.homeOrb || $("home").hidden) { st.homeLoop = null; return; }
    let level = 0, state = "listening";
    if (testVoice && testVoice.speaking) { state = "speaking"; const v = testVoice.level; level = v === null ? 0.4 : Math.min(1, v * 5); }
    else if (st.testMic) { state = "hearing"; level = Math.min(1, st.testMic.level * 1.6); }
    if (state !== st.homeOrbState) { st.homeOrb.setState(state); st.homeOrbState = state; setAmbient(state); }
    st.homeOrb.setLevel(level);
    st.homeLoop = requestAnimationFrame(loop);
  };
  st.homeLoop = requestAnimationFrame(loop);
}
function stopHomeOrb() { if (st.homeLoop) cancelAnimationFrame(st.homeLoop); st.homeLoop = null; }
function setAmbient(state) {
  const c = (ORB_STATES[state] || ORB_STATES.listening).c[1];
  document.documentElement.style.setProperty("--amb", c);
}

// ---------------- today ----------------
// What to do today, straight from /prep's own scripts (the server calls today.py and map.py): the unit to learn
// next, the coding queue, units waiting for proof, what the last round said to revisit, and the dated roadmap.
// Logging a result here writes the same log.tsv row `/prep log` would, and the queue recomputes from it.
const AREA_NAMES = { dsa: "Coding patterns", behavioral: "Behavioral", frontend: "Front-end", data: "Databases",
  "system-design": "System design", lld: "Low-level design", fundamentals: "CS fundamentals", resume: "Résumé",
  practical: "Practical rounds" };
// The words `/prep log` uses, so the two never name a result differently.
const RESULTS = {
  recall: ["Recalled", "Passed the 2-minute check: pattern, invariant, complexity, code sketch"],
  cold: ["Cold", "Solved without help"],
  hint: ["Hint", "Needed a nudge or peeked"],
  fail: ["Fail", "Couldn't get it, or watched the solution"],
};
// Rough minutes per item, for the day's estimate: the 2-minute checks plus logging, and the timers today.py sets
// (25 for a Medium, 40 for a Hard) plus watching the solution.
const MINUTES = { check: 3, Easy: 20, Medium: 35, Hard: 50 };

// The area files wrap at 120 columns: rejoin the wrapped lines, then render paragraphs, "- " lists and links.
const linkMd = (s) => inlineMd(s).replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
function unitMd(md) {
  const blocks = [];
  for (const line of String(md || "").split("\n")) {
    const li = line.match(/^\s*[-*] (.*)/);
    if (li) blocks.push({ li: true, text: li[1] });
    else if (!line.trim()) blocks.push(null);
    else if (blocks.length && blocks[blocks.length - 1]) blocks[blocks.length - 1].text += " " + line.trim();
    else blocks.push({ li: false, text: line.trim() });
  }
  let html = "", open = false;
  const list = blocks.filter(Boolean);
  // The files write "**Why it matters:** big-tech rubrics…"; out of that sentence, it starts a paragraph.
  if (list[0]) list[0].text = list[0].text.charAt(0).toUpperCase() + list[0].text.slice(1);
  for (const b of list) {
    if (b.li && !open) { html += "<ul>"; open = true; }
    if (!b.li && open) { html += "</ul>"; open = false; }
    html += b.li ? `<li>${linkMd(b.text)}</li>` : `<p>${linkMd(b.text)}</p>`;
  }
  return html + (open ? "</ul>" : "");
}
const fmtHours = (h) => (h < 1 ? `${Math.round(h * 60)} min` : `${h} h`);
const nDays = (d) => `${d} day${d === 1 ? "" : "s"}`;  // digits: Today is scanned, not read
const plainMd = (md) => String(md || "").replace(/\s+/g, " ").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/[*`]/g, "").trim();

async function copyCommand(button, command) {
  const label = button.querySelector(".cta-label, .copy-label") || button;
  const before = label.textContent;
  try { await navigator.clipboard.writeText(command); label.textContent = "Copied"; }
  catch (_) { label.textContent = command; }  // no clipboard: show it, so it can be selected by hand
  clearTimeout(button.copyTimer);
  button.copyTimer = setTimeout(() => { label.textContent = before; }, 2600);
}
function copyPill(command, text = command) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "pill pill-small copy-pill"; b.title = `Copy ${command}`;
  b.innerHTML = `${icon("copy")}<span class="copy-label"></span>`;
  b.querySelector(".copy-label").textContent = text;
  b.onclick = (e) => { e.stopPropagation(); copyCommand(b, command); };
  return b;
}

async function renderToday() {
  const token = viewToken;
  loadNotes();
  let data;
  try {
    const r = await post("/api/today", {});
    data = await r.json();
    if (!r.ok) throw new Error(data.error || "the server said no");
  } catch (e) {
    if (token !== viewToken) return;
    $("td-title").textContent = "Today didn't load.";
    $("td-sub").textContent = `${e.message}. /prep shows the same plan.`;
    return;
  }
  if (token !== viewToken) return;
  st.today = data;
  drawToday(data);
}

function drawToday(d) {
  const q = d.queue, learn = d.learn[0], lp = d.loop || { again: [], next: [], minutes: 0 };
  const day = new Date(d.date + "T12:00");
  $("td-date").textContent = day.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  // The headline counts what's left; the line under it says what comes first and why.
  const problems = lp.again.length + lp.next.length + q.recalls.length + q.due.length + q.fresh.length + (q.mixed ? 1 : 0);
  const minutes = (lp.minutes || 0) + (q.recalls.length + q.due.length) * MINUTES.check
    + q.fresh.reduce((a, f) => a + (MINUTES[f.difficulty] || 35) + (f.pattern ? (f.pattern_hours || 1) * 60 : 0), 0)
    + (q.mixed ? MINUTES[q.mixed.difficulty] || 35 : 0) + (learn ? learn.hours * 60 : 0);
  const parts = [problems && `${problems} problem${problems === 1 ? "" : "s"}`, learn && "1 unit"].filter(Boolean);
  $("td-title").textContent = parts.length ? parts.join(", ") : "All done for today";
  const first = lp.again.length ? `redo ${lp.again[0].problem.title}` : lp.next.length ? lp.next[0].problem.title
    : q.recalls.length ? "recall checks" : q.due.length ? "reviews" : q.fresh.length ? q.fresh[0].name : "";
  $("td-sub").innerHTML = parts.length
    ? `About ${minutes >= 90 ? `${Math.round(minutes / 30) / 2} h` : `${Math.round(minutes / 5) * 5} min`}.`
      + (first ? ` First: ${escHtml(first)}.` : "") + (learn ? ` ${first ? "Then learn" : "Learn"} <b>${escHtml(learn.title)}</b>.` : "")
    : q.done.length ? `${q.done.length} logged today.` : "Nothing due. A mock round is a good use of the time.";
  drawDayStrip($("td-day"), d, st.repsToday || null);
  drawLearn(d);
  drawQueue(d);
  drawProve(d);
  drawAdvice(d);
  drawRoadmap(d);
}

function drawLearn(d) {
  const box = $("td-learn"), [u, ...after] = d.learn;
  if (!u) {
    box.innerHTML = `<p class="eyebrow">Learn next</p><p class="empty"><b>Nothing to learn right now.</b><code>/prep map</code> shows what's left.</p>`;
    return;
  }
  const loopName = capitalize(u.loop || "its loop");
  const due = u.days == null ? "No loop needs it yet."
    : u.days < 0 ? `For ${u.loop || "its loop"}, dated ${nDays(-u.days)} ago. Update the date in /prep if it moved.`
    : `${loopName}: ${u.days === 0 ? "today" : `in ${nDays(u.days)}`}${u.late ? ", so it's late" : ""}.`;
  box.innerHTML = `<p class="eyebrow">Learn next<span class="learn-hours">${fmtHours(u.hours)} + test</span></p>
    <h2 class="learn-title"></h2>
    <p class="learn-due"></p>
    <div class="learn-body prose">${unitMd(u.matters)}</div>
    <details class="learn-more"><summary>${icon("chevronDown")}Ideas, sources, where to stop</summary>
      <div class="prose">${u.ideas ? `<h4>The core ideas</h4>${unitMd(u.ideas)}` : ""}${u.learn ? `<h4>Learn from</h4>${unitMd(u.learn)}` : ""}${u.stop ? `<h4>Stop here</h4>${unitMd(u.stop)}` : ""}</div></details>
    <div class="learn-proof"><span class="learn-proof-label">The test</span><div class="prose">${unitMd(u.prove)}</div></div>
    <div class="learn-actions"><button class="cta" type="button" id="td-learn-copy"><span class="cta-label"></span><span class="cta-icon">${icon("copy")}</span></button></div>
    ${after.length ? `<div class="learn-after"><p class="learn-after-head">After that</p><div class="rows" id="td-after"></div></div>` : ""}`;
  box.querySelector(".learn-title").textContent = u.title;
  box.querySelector(".learn-due").textContent = due;
  const copy = $("td-learn-copy");
  copy.querySelector(".cta-label").textContent = `Copy ${u.command}`;
  copy.onclick = () => copyCommand(copy, u.command);
  for (const a of after) {
    const row = document.createElement("div");
    row.className = "after-row";
    row.innerHTML = `<span class="after-title"></span><span class="after-why"></span>`;
    row.querySelector(".after-title").textContent = a.title;
    row.querySelector(".after-why").textContent = `${fmtHours(a.hours)} · ${a.days == null ? "no loop yet" : a.days < 0 ? "loop date passed" : a.days === 0 ? "due today" : `due in ${nDays(a.days)}`}`;
    row.appendChild(copyPill(a.command, "Copy"));
    $("td-after").appendChild(row);
  }
}

function drawQueue(d) {
  const q = d.queue, box = $("td-queue");
  box.replaceChildren();
  $("td-queue-meta").textContent = `NeetCode 150 · ${q.stats.new_done}/${q.stats.new_total} new · ${q.stats.recalls_left} old solves to recall`;
  const group = (title, note) => {
    const h = document.createElement("div"); h.className = "q-group";
    h.innerHTML = `<p class="q-group-title"></p><p class="q-group-note"></p>`;
    h.children[0].textContent = title; h.children[1].textContent = note;
    box.appendChild(h);
  };
  if (q.done.length) {
    group("Done today", "");
    for (const p of q.done) box.appendChild(doneRow(p));
  }
  const lp = d.loop;
  if (lp && (lp.again.length || lp.next.length || lp.tomorrow.length || lp.done.length)) {
    const lbox = document.createElement("div");
    lbox.id = "td-loop"; lbox.className = "loop";
    box.appendChild(lbox);
    drawLoop(lbox, lp, (p, result, row) => logResult(p, result, row));
  }
  if (q.recalls.length) {
    group("Recall checks", "2 min each: pattern, invariant, complexity, code sketch. Re-solve any that don't come back.");
    for (const p of q.recalls) box.appendChild(problemRow(p, ["recall", "cold", "hint", "fail"]));
  }
  if (q.due.length) {
    group("Reviews due", "Same 2-min check.");
    for (const p of q.due) box.appendChild(problemRow(p, ["recall", "cold", "hint", "fail"], `due ${shortDate(p.when)} · streak ${p.streak}`));
    if (q.due_total > q.due.length) box.appendChild(emptyLine(`${q.due_total - q.due.length} more due, oldest first.`));
  }
  group("New problems", "Timer: 25 min for a Medium, 40 for a Hard. Then watch the solution.");
  for (const p of q.fresh) {
    if (p.pattern) {
      const gate = document.createElement("div");
      gate.className = "q-gate";
      gate.innerHTML = `${icon("sparkle")}<span><b>Learn the pattern first:</b> <span></span></span>`;
      gate.querySelector("span span").textContent = `${p.pattern_title || p.category}.`;
      gate.appendChild(copyPill(`/prep learn ${p.pattern}`));
      box.appendChild(gate);
    }
    box.appendChild(problemRow(p, ["cold", "hint", "fail"], [p.category, p.tier === "75" ? "Blind 75" : ""].filter(Boolean).join(", ")));
  }
  if (!q.fresh.length) box.appendChild(emptyLine(q.stats.new_done < q.stats.new_total ? "Today's new problems are done." : "Core list finished. Do 2 mixed problems instead."));
  group("Mixed, unlabeled", "Name the pattern before you code.");
  if (q.mixed) box.appendChild(problemRow(q.mixed, ["cold", "hint", "fail"], "pattern hidden"));
  else box.appendChild(emptyLine(q.mixed_done ? "Done for today." : "Unlocks when you finish a category."));
  // More than the queue: Practice picks one problem at a time from the wider bank, built on what's logged here.
  const more = document.createElement("a");
  more.className = "q-more"; more.href = "#/problems";
  more.innerHTML = `<span><b>Want more?</b> Practice picks one problem at a time, unlabeled.</span>${icon("arrowRight")}`;
  box.appendChild(more);
  drawTodayReps(box);
}
const shortDate = (iso) => new Date(iso + "T12:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });
function emptyLine(text) { const p = document.createElement("p"); p.className = "q-empty"; p.textContent = text; return p; }
// The name opens LeetCode, where the Pair extension can help; NeetCode's page keeps the solution video for after.
function problemLink(p) {
  const a = document.createElement("a");
  a.className = "q-name"; a.href = p.url; a.target = "_blank"; a.rel = "noopener"; a.title = "Solve it on LeetCode";
  a.innerHTML = `<span></span>${icon("external")}`;
  a.firstChild.textContent = p.name;
  return a;
}
function solutionLink(p) {
  const a = document.createElement("a");
  a.className = "q-sol"; a.href = p.solution_url; a.target = "_blank"; a.rel = "noopener";
  a.textContent = "Solution video";
  return a;
}
function problemRow(p, results, meta = "") {
  const row = document.createElement("div");
  row.className = "q-row";
  row.innerHTML = `<span class="q-diff" data-d="${escHtml(p.difficulty)}">${escHtml(p.difficulty)}</span><span class="q-main"></span><span class="q-log" role="group"></span>`;
  row.querySelector(".q-main").appendChild(problemLink(p));
  const m = document.createElement("span"); m.className = "q-meta";
  // Open in their practice set, where it's unlabeled: no category here either.
  if (p.practice) meta = "in your Practice set";
  if (meta) m.append(meta);
  if (p.solution_url) m.append(solutionLink(p));
  row.querySelector(".q-main").appendChild(m);
  const log = row.querySelector(".q-log");
  log.setAttribute("aria-label", `Log ${p.name}`);
  for (const r of results) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "q-result"; b.dataset.result = r; b.textContent = RESULTS[r][0]; b.title = RESULTS[r][1];
    b.onclick = () => logResult(p, r, row);
    log.appendChild(b);
  }
  return row;
}
function doneRow(p) {
  const row = document.createElement("div");
  row.className = "q-row q-done";
  row.innerHTML = `<span class="q-check">${icon("check")}</span><span class="q-main"></span><span class="q-log"></span>`;
  row.querySelector(".q-main").appendChild(problemLink(p));
  const chip = document.createElement("span");
  chip.className = "verdict-chip"; chip.dataset.tone = { cold: "good", recall: "good", hint: "mid", fail: "warn" }[p.result] || "none";
  chip.textContent = RESULTS[p.result]?.[0] || p.result;
  row.querySelector(".q-log").appendChild(chip);
  // Undo is offered for the row this page just wrote, and the server removes it only while it's still the last line.
  if (st.lastLogged && st.lastLogged.slug === p.slug && st.lastLogged.result === p.result) {
    const u = document.createElement("button");
    u.type = "button"; u.className = "pill pill-small"; u.innerHTML = `${icon("undo")}Undo`;
    u.onclick = () => undoLog(u);
    row.querySelector(".q-log").appendChild(u);
  }
  return row;
}
async function logResult(p, result, row) {
  for (const b of row.querySelectorAll("button")) b.disabled = true;
  try {
    const r = await post("/api/log", { slug: p.slug, result });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "the server said no");
    st.lastLogged = j.row;
    st.today = j.today;
    if (!$("today").hidden) drawToday(j.today);
  } catch (e) {
    for (const b of row.querySelectorAll("button")) b.disabled = false;
    notify(`Couldn't log ${p.name}: ${e.message}. Try /prep log ${p.slug} ${result}.`);
  }
}
async function undoLog(button) {
  button.disabled = true;
  try {
    const r = await post("/api/log", { undo: st.lastLogged });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "the server said no");
    st.lastLogged = null;
    st.today = j.today;
    if (!$("today").hidden) drawToday(j.today);
  } catch (e) { button.disabled = false; notify(`Couldn't undo: ${e.message}.`); }
}

function drawProve(d) {
  const box = $("td-prove");
  box.replaceChildren();
  $("td-prove-meta").textContent = d.prove.length ? `${d.prove.length} learned, not passed` : "";
  if (!d.prove.length) {
    box.innerHTML = `<p class="empty"><b>Nothing to test.</b>Units you learn wait here until you pass them.</p>`;
    return;
  }
  for (const u of d.prove) {
    const row = document.createElement("div");
    row.className = "prove-row";
    row.innerHTML = `<p class="prove-title"></p><p class="prove-why"></p><p class="prove-how"></p><div class="prove-actions"></div>`;
    row.querySelector(".prove-title").textContent = u.title;
    row.querySelector(".prove-why").textContent = capitalize(u.why) + ".";
    row.querySelector(".prove-how").textContent = capitalize(plainMd(u.prove));
    const actions = row.querySelector(".prove-actions");
    if (u.mode && st.setup.modes[u.mode]) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "pill pill-white pill-small"; b.innerHTML = `${icon(u.mode)}Start test round`;
      b.onclick = () => openSheet(u.mode, { unit: u.id });
      actions.appendChild(b);
    } else actions.appendChild(copyPill(u.command, `Test it in /prep`));
    box.appendChild(row);
  }
}

function drawAdvice(d) {
  const a = d.advice, card = $("td-advice-card");
  card.hidden = !a;
  if (!a) return;
  $("td-advice-link").href = `#/round/${a.id}`;
  const box = $("td-advice");
  const when = new Date(a.at).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
  box.innerHTML = `<div class="advice-head"><span class="verdict-chip" data-tone="${VERDICT_TONES[(a.verdict || "").toLowerCase()] || "mid"}"></span><span class="advice-when"></span></div>
    ${a.fix_first ? `<p class="advice-fix"></p>` : ""}<div class="rows" id="td-revisit"></div>`;
  box.querySelector(".verdict-chip").textContent = a.verdict;
  box.querySelector(".advice-when").textContent = `${modeTitle(a.mode)}, ${when}`;
  if (a.fix_first) box.querySelector(".advice-fix").textContent = a.fix_first;
  if (["coding", "lld", "frontend"].includes(a.mode)) {
    const go = document.createElement("a");
    go.className = "pill pill-small advice-practice"; go.href = `#/practice/${a.id}`;
    go.innerHTML = `${icon("play")}Practice that problem`;
    box.querySelector(".advice-head").appendChild(go);
  }
  for (const u of a.units) {
    const row = document.createElement("div");
    row.className = "after-row";
    row.innerHTML = `<span class="after-title"></span><span class="tag"></span>`;
    row.querySelector(".after-title").textContent = u.title;
    row.querySelector(".tag").textContent = u.status;
    row.appendChild(copyPill(`/prep learn ${u.id}`, "Revisit"));
    $("td-revisit").appendChild(row);
  }
}

function drawRoadmap(d) {
  const areas = $("td-areas");
  areas.replaceChildren();
  const total = d.areas.reduce((a, x) => a + x.proved + x.learned + x.todo, 0);
  const proved = d.areas.reduce((a, x) => a + x.proved, 0);
  $("td-road-meta").textContent = `${proved} of ${total} passed`;
  for (const a of d.areas) {
    const n = a.proved + a.learned + a.todo;
    const row = document.createElement("div");
    row.className = "area-row";
    row.title = `${a.proved} passed, ${a.learned} learned, ${a.todo} to learn · ${a.hours_left} h of must-haves left`;
    row.innerHTML = `<span class="area-name"></span><span class="area-bar"><i class="p" style="width:${(a.proved / n) * 100}%"></i><i class="l" style="width:${(a.learned / n) * 100}%"></i></span><span class="area-count">${a.proved + a.learned}/${n}</span>`;
    row.querySelector(".area-name").textContent = AREA_NAMES[a.area] || a.area;
    areas.appendChild(row);
  }
  // The dated plan, with each loop as a milestone where it falls, so it reads as the road to each deadline.
  const road = $("td-road");
  road.replaceChildren();
  const units = d.roadmap.units;
  const items = [...units.map((u) => ({ at: u.finish, u })), ...d.loops.map((l) => ({ at: l.date, loop: l }))]
    .sort((a, b) => a.at.localeCompare(b.at) || (a.loop ? 1 : -1));
  const show = (all) => {
    road.replaceChildren();
    const last = units[units.length - 1];
    // Folded, it runs through the next two loops (at most a dozen units), so the nearest deadlines are always on it.
    let shown = 0, loopsShown = 0;
    for (const it of items) {
      if (!all && (loopsShown >= 2 || (it.u && shown >= 12))) break;
      if (it.loop) loopsShown++;
      const row = document.createElement("div");
      if (it.loop) {
        row.className = "road-row road-loop";
        row.innerHTML = `<span class="road-date"></span><span class="road-title"></span>`;
        row.querySelector(".road-title").textContent = capitalize(it.loop.name) + (it.loop.firm === "estimate" ? " (estimated)" : "");
      } else {
        shown++;
        row.className = "road-row" + (it.u.late ? " late" : "");
        row.innerHTML = `<span class="road-date"></span><span class="road-title"></span><span class="road-side"></span>`;
        row.querySelector(".road-title").textContent = it.u.title;
        row.querySelector(".road-side").textContent = it.u.late ? `${daysBetween(it.u.due, it.u.finish) + 1} d late` : fmtHours(it.u.hours);
      }
      row.querySelector(".road-date").textContent = shortDate(it.at);
      road.appendChild(row);
    }
    if (all || units.length > shown) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "list-link road-more";
      b.textContent = all ? "Show less" : `All ${units.length} units, through ${shortDate(last.finish)}`;
      b.onclick = () => show(!all);
      road.appendChild(b);
    }
    const note = document.createElement("p");
    note.className = "road-note";
    // The window's text is map/capacity.tsv's own note, so it goes in as written, after a label.
    note.textContent = `Planned at 2 h a weekday, 4 h a weekend day.${d.roadmap.windows.length ? ` Less during ${d.roadmap.windows.join("; ")}.` : ""}`
      + (d.roadmap.late ? ` ${d.roadmap.late} unit${d.roadmap.late === 1 ? " finishes" : "s finish"} after their loop. /prep map has options.` : "");
    road.appendChild(note);
  };
  show(false);
}
const daysBetween = (a, b) => Math.round((new Date(b + "T12:00") - new Date(a + "T12:00")) / 864e5);

// Home's one-line version of the same plan.
async function renderTodayStrip() {
  let base = "";
  try {
    const r = await post("/api/today", {});
    const d = await r.json();
    if (!r.ok) return;
    st.today = d;
    const q = d.queue, u = d.learn[0];
    const bits = [q.recalls.length && `${q.recalls.length} recall check${q.recalls.length === 1 ? "" : "s"}`,
      q.due.length && `${q.due.length} review${q.due.length === 1 ? "" : "s"}`,
      q.fresh.length && `${q.fresh.length} new problem${q.fresh.length === 1 ? "" : "s"}`].filter(Boolean);
    base = (bits.length ? capitalize(bits.join(", ").replace(/, ([^,]*)$/, " and $1")) : "The coding queue is clear")
      + (u ? `, then learn ${u.title}.` : ".");
    $("today-strip-text").textContent = base;
    $("today-strip").hidden = false;
  } catch (_) { /* the strip is a shortcut; home works without it */ }

}

// What Pair taught them on LeetCode, one line each: the syntax the user had to ask about is the syntax worth reviewing.
async function loadNotes() {
  let notes = [];
  try {
    const r = await post("/api/pair/notes", { limit: 8 });
    if (r.ok) notes = (await r.json()).notes || [];
  } catch (_) { /* optional panel */ }
  const card = $("td-notes-card"), box = $("td-notes");
  card.hidden = !notes.length;
  if (!notes.length) return;
  $("td-notes-meta").textContent = "from Pair";
  box.replaceChildren();
  for (const n of notes) {
    const row = document.createElement("div");
    row.className = "lookup-row";
    row.innerHTML = `<p class="lookup-fact"></p><p class="lookup-src"></p>`;
    row.querySelector(".lookup-fact").innerHTML = inlineMd(n.takeaway);
    row.querySelector(".lookup-src").textContent = [n.title, n.at && shortDate(n.at.slice(0, 10))].filter(Boolean).join(", ");
    row.title = n.question;
    box.appendChild(row);
  }
}

async function checkSignIn() {
  try {
    const r = await post("/api/health", {});
    const j = await r.json();
    $("signin").hidden = j.signed_in !== false;
  } catch (_) { /* unknown: say nothing rather than cry wolf */ }
}

// ---------------- the configure sheet ----------------
let sheetCloseTimer = null;
function openSheet(mode, preset = {}) {
  if (st.sid || st.starting) return;  // a round is starting or has run in this page; it isn't reusable
  clearTimeout(sheetCloseTimer);
  selectMode(mode);
  // Every opening starts from defaults, so one round's unit or topic never leaks into the next one's scorecard.
  $("company").value = ""; $("unit").value = ""; $("topic").value = ""; $("problem").value = "covered";
  st.retake = preset.retake || null;
  st.drill = preset.drill && mode === "coding" ? preset.drill : null;
  $("retake-note").hidden = !st.retake;
  $("drill-note").hidden = !st.drill;
  if (st.drill) {
    const d = PT_DRILLS.find((x) => x.kind === st.drill);
    $("drill-note").querySelector("p").innerHTML = `<b>${escHtml(d.title)} drill · ${d.minutes} min.</b> ${escHtml(d.what)} ${escHtml(d.scores)}`;
    $("minutes").value = d.minutes;
  }
  if (st.retake) {
    const when = new Date(st.retake.at).toLocaleDateString(undefined, { month: "short", day: "numeric" });
    $("retake-note").querySelector("p").innerHTML = `<b>Retake of your ${escHtml(when)} round${st.retake.verdict ? ` (${escHtml(st.retake.verdict)})` : ""}.</b>
      Same problem, given part by part. The scorecard checks last time's mistakes.`;
  }
  if (preset.company) { $("company").value = preset.company; onCompany(); }
  if (preset.unit) $("unit").value = preset.unit;
  if (preset.problem) $("problem").value = preset.problem;
  if (preset.topic) { $("topic").value = preset.topic; if (!preset.problem && mode === "coding") $("problem").value = "custom"; }
  if (preset.minutes) $("minutes").value = preset.minutes;
  if (preset.headphones) $("headphones").checked = preset.headphones === "1";
  if (preset.editor && $("editor-choice").querySelector(`option[value="${preset.editor}"]`)) $("editor-choice").value = preset.editor;
  if (preset.shape === "api" || preset.shape === "fullstack") $("shape").value = preset.shape;
  syncSetup(); audioSummary();
  $("start-error").hidden = true;
  const sheet = $("sheet");
  sheet.classList.remove("closing", "scrolled"); sheet.hidden = false;
  $("sheet").querySelector(".sheet-body").scrollTop = 0;
  setTimeout(() => $("start").focus(), 50);
}
function closeSheet() {
  const sheet = $("sheet");
  if (sheet.hidden || sheet.classList.contains("closing") || st.starting) return;
  sheet.classList.add("closing");
  sheetCloseTimer = setTimeout(() => { sheet.hidden = true; sheet.classList.remove("closing"); }, 260);
}

function selectMode(key) {
  st.mode = key;
  const m = st.setup.modes[key];
  $("minutes").value = m.minutes;
  $("mode-title").textContent = modeTitle(key);
  $("mode-blurb").textContent = MODE_BLURBS[key] || "";
  $("mode-surface").textContent = SURFACES[m.surface][1];
  $("sheet").style.setProperty("--tint", MODE_TINTS[key]);
  syncSetup();
}

function initSpeechChoices() {
  const svc = st.setup.services;
  const stt = $("stt");
  for (const k of ["assemblyai", "deepgram", "chrome"]) if (k === "chrome" || svc[k]) option(stt, k, LISTENER_NAMES[k]);
  // The bake-off's winner on their own voice is the default; without one, AssemblyAI (it takes context, not just terms).
  const best = st.setup.bakeoff && Object.keys(st.setup.bakeoff.scored || {}).map((k) => k.split(" ")[0]).find((k) => LISTENERS[k]);
  stt.value = store.get("stt", best || (svc.assemblyai ? "assemblyai" : svc.deepgram ? "deepgram" : "chrome"));
  if (!stt.value) stt.value = "chrome";
  $("bakeoff-note").innerHTML = escHtml(bakeoffSummary()) + ` <a href="/bakeoff.html">${st.setup.bakeoff ? "Measure again" : "Measure it (2 min)"}</a>`;

  const vs = $("voice-service");
  for (const k of Object.keys(VOICE_SERVICES)) {
    const keyed = k === "chrome" || (k.startsWith("elevenlabs") ? svc.elevenlabs : svc[k]);
    if (keyed) option(vs, k, VOICE_SERVICES[k][0]);
  }
  vs.value = store.get("voiceService", svc.deepgram ? "deepgram" : svc.elevenlabs ? "elevenlabs" : "chrome");
  if (!vs.value) vs.value = "chrome";
  vs.onchange = () => { fillVoices(); audioSummary(); };
  $("voice").onchange = () => { voiceNote(); audioSummary(); };
  fillVoices();
}
// One line per engine from the last bake-off: each engine's best run, as word errors on their own voice.
function bakeoffSummary() {
  const b = st.setup.bakeoff;
  if (!b) return "Not measured on your voice yet.";
  const best = {};
  for (const [name, v] of Object.entries(b.scored)) {
    const k = name.split(" ")[0];
    if (!best[k] || v.wer < best[k].wer) best[k] = v;
  }
  const names = { assemblyai: "AssemblyAI", deepgram: "Deepgram", chrome: "Chrome" };
  const when = new Date(b.at.replace(" ", "T")).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const parts = Object.entries(best).map(([k, v]) => `${names[k] || k} ${(v.wer * 100).toFixed(1)}%`);
  return `Word errors on your voice (${when}): ${parts.join(", ")}.`;
}
// ElevenLabs ids are opaque and Deepgram's carry the model, so the menu shows a plain name and the note carries the
// description.
function voiceName(service, id, desc) {
  if (service.startsWith("elevenlabs")) return desc.split(":")[0];
  if (service === "deepgram") return capitalize(id.replace(/^(flux|aura-2)-/, "").replace(/-en$/, ""));
  return id;
}
function voiceDesc(service, desc) {
  if (service.startsWith("elevenlabs")) return capitalize(desc.split(": ").slice(1).join(": "));
  return capitalize(desc);
}
function fillVoices() {
  const service = $("voice-service").value, sel = $("voice");
  sel.innerHTML = "";
  const list = service === "chrome" ? [["default", "Google US English"]] : st.setup.voices[service] || [];
  for (const [id, desc] of list) option(sel, id, service === "chrome" ? desc : voiceName(service, id, desc));
  const saved = store.get("voice." + service, null);
  if (saved && list.some(([id]) => id === saved)) sel.value = saved;
  sel.disabled = service === "chrome";
  voiceNote();
}
function voiceNote() {
  const service = $("voice-service").value;
  const entry = (st.setup.voices[service] || []).find(([id]) => id === $("voice").value);
  const status = st.setup.voice_status || {};
  const usage = service === "gemini" ? status.gemini : service.startsWith("elevenlabs") ? status.elevenlabs : "";
  const parts = [entry ? voiceDesc(service, entry[1]) + "." : "", VOICE_SERVICES[service][1],
    usage ? capitalize(usage) + "." : "", service.startsWith("elevenlabs") ? "Falls back to Deepgram if credits run out." : ""];
  $("voice-note").textContent = parts.filter(Boolean).join(" ");
  const name = $("voice").selectedOptions[0] ? $("voice").selectedOptions[0].textContent : "Voice";
  $("check-voice-name").textContent = name;
  $("check-voice-sub").textContent = `${VOICE_SERVICES[service][0]}, tap to hear`;
}
// The closed "Voice and hearing" row says what's set, so it rarely needs opening.
function audioSummary() {
  const stt = { assemblyai: "AssemblyAI", deepgram: "Deepgram", chrome: "Chrome" }[$("stt").value] || $("stt").value;
  const voiceName = $("voice").selectedOptions[0] ? $("voice").selectedOptions[0].textContent : "";
  $("audio-summary").textContent = [stt, voiceName, $("patience").selectedOptions[0]?.textContent.toLowerCase() + " pauses"].filter(Boolean).join(", ");
}

// A company's coding round should be that company's style (an easy one, if that's what the company file says), not a random Hard.
function onCompany() { if ($("company").value && st.mode === "coding") $("problem").value = "company"; syncSetup(); }

function syncSetup() {
  const coding = st.mode === "coding";
  const surface = st.setup.modes[st.mode].surface;
  // A drill draws its own problem (scripts/protocol.py), so there's nothing to choose.
  $("problem-wrap").hidden = !coding || !!st.retake || !!st.drill;
  $("topic-wrap").hidden = !!st.retake || !!st.drill || (coding && $("problem").value !== "custom");
  $("unit-wrap") && ($("unit-wrap").hidden = !!st.drill);
  const editable = surface === "code" || surface === "react" || surface === "backend";
  $("shape-wrap").hidden = st.mode !== "backend" || !!st.retake;
  $("shape-note").textContent = st.mode !== "backend" ? "" : st.setup.backend ? st.setup.backend
    : $("shape").value === "fullstack" ? "server.ts and App.tsx. The preview's fetch() calls reach your server." : "server.ts, a SQLite database with sample data, and a Requests panel.";
  $("editor-wrap-choice").hidden = !editable;
  $("editor-note").textContent = EDITOR_NOTES[$("editor-choice").value] || "";
  $("patience-note").textContent = PATIENCE_NOTES[$("patience").value] || "";
  const c = $("company").value;
  $("company-note").textContent = c ? `Uses ${capitalize(c)}'s interview style.` : "";
  $("unit-note").textContent = $("unit").value ? "The scorecard says whether this unit passed." : "";
  refreshEditor(); refreshPatience(); refreshShape(); audioSummary();
}

let testVoice = null;
function setVoiceTestState(playing) {
  $("voice-test").innerHTML = `<span class="sym-wrap">${icon(playing ? "stop" : "play")}</span><span class="btn-label">${playing ? "Stop" : "Play"}</span>`;
  $("check-voice").classList.toggle("playing", playing);
  if (!playing) $("hero-orb-caption").textContent = "";
}
const VOICE_SAMPLE = ["Hi, thanks for making the time.",
  "Take a minute to read the problem, and talk me through your approach whenever you're ready."];
function voiceTest() {
  if (testVoice && testVoice.speaking) { testVoice.stop(); setVoiceTestState(false); return; }
  if (testVoice) testVoice.stop();
  let shown = "";
  testVoice = makeVoice({
    onIdle: () => setVoiceTestState(false),
    onSpoken: (t) => { shown = (shown + " " + t).trim(); $("hero-orb-caption").textContent = shown; },
    onError: (m) => { $("voice-note").textContent = "The voice failed: " + m; $("hero-orb-caption").textContent = "The voice failed: " + m; },
  });
  setVoiceTestState(true);
  $("hero-orb-caption").textContent = "";
  for (const line of VOICE_SAMPLE) testVoice.say(line);
  testVoice.endTurn();
}

async function micTest() {
  if (st.testMic) return;
  const outs = [$("mic-test-out"), $("mic-test-note")];
  const say = (t) => outs.forEach((o) => { o.textContent = t; });
  const btn = $("mic-test");
  const done = () => {
    btn.disabled = false; btn.textContent = "Test"; st.testMic = null;
    for (const id of ["meter", "sheet-meter"]) $(id).classList.remove("live");
    $("check-mic").classList.remove("listening");
  };
  btn.disabled = true; btn.textContent = "Listening…";
  say("Listening for 8 s. Try \"two threads share the heap\".");
  const mic = new Mic();
  try { await mic.start(); } catch (e) { say("The microphone didn't start: " + e.message); return done(); }
  st.testMic = mic;
  for (const id of ["meter", "sheet-meter"]) $(id).classList.add("live");
  $("check-mic").classList.add("listening");
  let heard = "";
  const L = LISTENERS[$("stt").value];
  const listener = new L({ keyterms: st.setup.general_keyterms || [], patience: $("patience").value,
    onPartial: (t) => say("Hearing: " + (heard + " " + t).trim()),
    onTurn: (t) => { heard = (heard + " " + t).trim(); say("Heard: " + heard); },
    onError: (m) => say("Speech recognition failed: " + m) });
  try { await listener.open(); } catch (e) { say("Speech recognition didn't connect: " + e.message); mic.stop(); return done(); }
  mic.sinks.add((pcm) => listener.feed(pcm));
  let live = true;
  const loop = () => {
    if (!live) return;
    st.setupBars.set(mic.level * 1.6); st.sheetBars.set(mic.level * 1.6);
    requestAnimationFrame(loop);
  };
  loop();
  setTimeout(() => {
    listener.endTurnNow();
    setTimeout(() => {
      listener.close(); mic.stop(); live = false;
      for (const b of [st.setupBars, st.sheetBars]) { b.value = 0; b.set(0); }
      done();
      if (!heard) say("Heard nothing. Check the input device in your sound settings.");
    }, 1200);
  }, 8000);
}

// ---------------- command palette ----------------
// Ctrl+K (or Cmd+K) jumps anywhere: start any round, rehearse a loop, open a page. Not in the room, where Ctrl+K
// belongs to Neovim.
let openPalette = () => {};
function initPalette() {
  const pal = $("palette"), q = $("palette-q"), list = $("palette-list");
  let items = [], sel = 0;
  const actions = () => [
    ...(st.home?.loops || []).filter((l) => st.setup.modes[l.suggest?.mode]).map((l) => ({ group: "Coming up", label: capitalize(l.name.replace(/^the /i, "")), hint: dayWords(l.days), icon: l.suggest.mode,
      run: () => openSheet(l.suggest.mode, { company: l.suggest.company, editor: l.suggest.editor, unit: l.suggest.unit }) })),
    ...Object.keys(st.setup.modes).map((k) => ({ group: "Rounds", label: `Start ${modeTitle(k)}`, hint: `${st.setup.modes[k].minutes} min`, icon: k,
      run: () => { location.hash = "#/"; openSheet(k); } })),
    { group: "Go to", label: "Today", hint: "the day's plan", icon: "book", run: () => { location.hash = "#/today"; } },
    { group: "Go to", label: "Practice", hint: "problems", icon: "coding", run: () => { location.hash = "#/problems"; } },
    { group: "Go to", label: "Reps", hint: "timed drills", icon: "run", run: () => { location.hash = "#/reps"; } },
    { group: "Go to", label: "You", hint: "your progress", icon: "chart", run: () => { location.hash = "#/you"; } },
    { group: "Go to", label: "Protocol", hint: "edge hunts, drills", icon: "run", run: () => { location.hash = "#/protocol"; } },
    { group: "Go to", label: "Mock rounds", icon: "sparkle", run: () => { location.hash = "#/"; } },
    { group: "Go to", label: "History", hint: "past rounds", icon: "history", run: () => { location.hash = "#/history"; } },
    { group: "Go to", label: "Voice Lab", hint: "speech bake-off", icon: "chart", run: () => { location.href = "/bakeoff.html"; } },
  ];
  const draw = () => {
    const term = q.value.trim().toLowerCase();
    items = actions().filter((a) => !term || a.label.toLowerCase().includes(term));
    sel = Math.min(sel, Math.max(0, items.length - 1));
    list.replaceChildren();
    if (!items.length) { list.innerHTML = `<p class="palette-empty">Nothing matches "${escHtml(q.value)}".</p>`; return; }
    let group = "";
    items.forEach((a, i) => {
      if (a.group !== group) { group = a.group; const g = document.createElement("p"); g.className = "palette-group"; g.textContent = group; list.appendChild(g); }
      const b = document.createElement("button");
      b.type = "button"; b.className = "palette-item"; b.setAttribute("role", "option"); b.setAttribute("aria-selected", String(i === sel));
      b.innerHTML = `<span class="sym-wrap">${icon(a.icon)}</span><span></span><span class="hint"></span>`;
      b.children[1].textContent = a.label; b.children[2].textContent = a.hint || "";
      b.onmouseenter = () => { sel = i; draw(); };
      b.onclick = () => { close(); a.run(); };
      list.appendChild(b);
    });
    list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  };
  const open = () => {
    if (st.sid || st.starting) return;  // never over a round, nor while one is starting
    closeSheet(); pal.hidden = false; q.value = ""; sel = 0; draw(); q.focus();
  };
  openPalette = open;
  const close = () => { pal.hidden = true; };
  $("open-palette").onclick = open;
  $("palette-scrim").onclick = close;
  q.addEventListener("input", () => { sel = 0; draw(); });
  q.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); sel = (sel + 1) % Math.max(1, items.length); draw(); }
    if (e.key === "ArrowUp") { e.preventDefault(); sel = (sel - 1 + items.length) % Math.max(1, items.length); draw(); }
    if (e.key === "Enter" && items[sel]) { e.preventDefault(); const a = items[sel]; close(); a.run(); }
    if (e.key === "Escape") { e.preventDefault(); close(); }
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && !st.sid && !st.starting) { e.preventDefault(); pal.hidden ? open() : close(); }
  });
}

function makeVoice(extra = {}) {
  const service = $("voice-service").value;
  // If the chosen service fails mid-round (Gemini's free quota, say), fall back to Deepgram's voice before Chrome's.
  const fallback = service !== "deepgram" && service !== "chrome" && st.setup.services.deepgram
    ? { service: "deepgram", voice: "flux-alexis-en" } : null;
  return new Voice({ service, voice: $("voice").value, rate: 1.05, fallback, ...extra });
}

// ---------------- start ----------------
async function start() {
  const coding = st.mode === "coding";
  for (const k of ["headphones", "captions"]) store.set(k, $(k).checked);
  store.set("patience", $("patience").value); store.set("stt", $("stt").value); store.set("editor", $("editor-choice").value);
  store.set("voiceService", $("voice-service").value); store.set("voice." + $("voice-service").value, $("voice").value);
  const body = {
    mode: st.mode, company: $("company").value, minutes: +$("minutes").value, unit: $("unit").value,
    problem: coding ? $("problem").value : null, editor: $("editor-choice").value,
    topic: !coding || $("problem").value === "custom" ? $("topic").value : "",
    shape: st.mode === "backend" ? $("shape").value : undefined,
  };
  if (st.mode === "backend") store.set("shape", $("shape").value);
  if (st.retake) { body.retake = st.retake.id; body.topic = ""; body.problem = null; }
  if (st.drill) { body.drill = st.drill; body.topic = ""; body.unit = ""; }
  if (testVoice) testVoice.stop();
  if (st.starting || st.sid) return;
  st.starting = true;
  const btn = $("start"), label = btn.querySelector(".cta-label");
  btn.disabled = true; btn.classList.add("loading"); label.textContent = "Starting…";
  $("start-error").hidden = true;
  const fail = (msg) => {
    st.starting = false;
    $("start-error").textContent = msg; $("start-error").hidden = false;
    btn.disabled = false; btn.classList.remove("loading"); label.textContent = "Start interview";
  };
  st.mic = new Mic();
  let micError = null;
  // Without a mic the interview still runs; the user types in the box at the bottom.
  try { await st.mic.start(); } catch (e) { micError = e.message; st.mic = null; }
  let r, j;
  try { r = await post("/api/start", body); j = await r.json(); }
  catch (e) { st.mic && st.mic.stop(); return fail("The server didn't answer (" + e.message + "). Is it running?"); }
  if (!r.ok) { st.mic && st.mic.stop(); return fail(j.error || "The interview couldn't start."); }
  st.sid = j.sid; st.meta = j.mode; st.minutes = j.minutes; st.started = Date.now(); st.lastActivity = Date.now(); st.starting = false;
  st.shape = j.shape; st.starters = j.starters;
  st.headphones = $("headphones").checked;
  $("sheet").hidden = true;
  history.replaceState(null, "", location.pathname + "#/room");  // not a route; a reload lands on home
  setView("room");
  st.company = body.company;
  document.title = `${modeTitle(st.mode)} – Mock Room`;
  $("round-name").textContent = st.mode === "backend" ? (st.shape === "fullstack" ? "Full Stack" : "Back End")
    : j.drill ? `${capitalize(j.drill)} drill` : modeTitle(st.mode);
  st.drillKind = j.drill || null;
  $("round-company").textContent = [body.company && capitalize(body.company), body.unit && "Unit: " + body.unit].filter(Boolean).join(" · ");
  $("timer-total").textContent = " / " + fmt(st.minutes * 60);
  if (!$("captions").checked) { $("room").classList.add("no-captions"); document.querySelector(".cap-empty").textContent = "Captions are off."; }
  st.presenceOrb = new Orb($("presence-orb"), { state: "listening", glow: 0.7 });
  st.voice = makeVoice({
    onSpoken: (t) => { if (!st.spokenThisTurn.trim()) st.audibleAt = Date.now(); st.spokenThisTurn += " " + t; },
    onIdle: onVoiceIdle,
    onError: (m, now) => showError(`The interviewer's voice failed (${m}). Switched to ${now} for the rest of this round.`),
  });
  if (micError) showError(`The microphone didn't start (${micError}). Allow it for localhost and reload, or type in the box below.`);
  // Controls work from the moment the room shows, not after the speech engine and the editor have loaded.
  // Anything the user types or hands over meanwhile waits until the interview has begun (see JOIN in sendTurn).
  bindRoom();
  await openListener(j.keyterms || []);
  if (st.ended) return;  // the user ended it while it was loading
  await buildSurface(j.mode.surface, j.editor);
  if (st.ended) return;
  setInterval(tick, 250);
  requestAnimationFrame(frame);
  // Closing the tab by accident (Ctrl+W is a Vim habit) shouldn't end the interview silently.
  window.addEventListener("beforeunload", (e) => { if (!st.ended) { e.preventDefault(); e.returnValue = ""; } });
  sendTurn("event", JOIN);
}
const JOIN = "The candidate has joined the call. Begin the interview.";

const NO_LISTENER = { feed() {}, setContext() {}, endTurnNow() {}, close() {} };
async function openListener(keyterms) {
  if (!st.mic) { st.listener = NO_LISTENER; return; }
  const service = $("stt").value;
  const opts = {
    keyterms, patience: $("patience").value,
    prompt: "A spoken software engineering job interview. The candidate talks about code, algorithms, systems and "
      + "their projects.",
    onPartial, onTurn, onError: (m) => showError("Speech recognition: " + m),
  };
  try {
    st.listener = new LISTENERS[service](opts);
    await st.listener.open();
  } catch (e) {
    showError(`${LISTENER_NAMES[service]} didn't connect (${e.message}). Using Chrome's recognizer instead.`);
    st.listener = new ChromeListener(opts);
    await st.listener.open().catch((err) => showError(err.message + " Type in the box below instead."));
  }
  // Always feed: while the user's muted or the interviewer is speaking, Mic sends silence, which keeps the socket alive
  // (Deepgram closes one that goes quiet) and keeps the engine's sense of pauses right.
  st.mic.sinks.add((pcm) => st.listener.feed(pcm));
}

// ---------------- what the user says ----------------
function onPartial(text) {
  const t = text.trim();
  if (t && !st.partial && !st.utterFrom) st.utterFrom = Date.now();  // when this stretch of speech began
  st.partial = t;
  if (st.partial) { st.lastActivity = Date.now(); st.nudged = false; }
  // Both talking at once, as on a real call: the interviewer stops. Two words, not a cough.
  if (st.headphones && st.voice.speaking && st.partial.split(/\s+/).length >= 2) interruptInterviewer();
  showYou();
}
function onTurn(text) {
  let t = text.trim();
  st.partial = "";
  const from = st.utterFrom || Date.now();
  st.utterFrom = 0;
  // A forced hand-off that timed out already sent these words as a partial; the engine's final for that turn can
  // arrive later and must not send them again.
  if (st.sentPartial) { t = stripSentPrefix(t, st.sentPartial); st.sentPartial = ""; }
  if (t) {
    if (!st.heard) { st.heardSince = Date.now(); st.heardFrom = from; }
    st.heard = (st.heard + " " + t).trim();
    st.lastActivity = Date.now(); st.nudged = false;
  }
  if (st.forceSend) sendHeard();
  showYou();
}
const normWords = (s) => s.toLowerCase().replace(/[^a-z0-9' ]+/g, " ").split(/\s+/).filter(Boolean);
function stripSentPrefix(text, sent) {
  const a = normWords(sent), words = text.split(/\s+/).filter(Boolean);
  const b = normWords(text);
  let i = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++;
  // Most of the sent words match the start: drop that many from the final (punctuation-insensitive).
  return i >= Math.max(1, a.length - 1) ? words.slice(i).join(" ") : text;
}
function showYou() { capYou((st.heard + " " + st.partial).trim().slice(-220)); }

function sendHeard(prefix = "") {
  clearTimeout(st.forceTimer);
  const forced = st.forceSend;
  st.forceSend = false;
  const text = (st.heard + " " + (forced ? st.partial : "")).trim();
  const from = st.heardFrom || (forced && st.utterFrom) || Date.now();
  if (forced && st.partial) { st.sentPartial = st.partial; st.utterFrom = 0; }
  st.heard = ""; st.heardSince = 0; st.heardFrom = 0;
  if (forced) st.partial = "";
  if (!text && !forced) return;
  // An empty Ctrl+Enter is a room event, not an answer (it mustn't count toward the minimum answers for scoring).
  if (text) sendTurn("speech", prefix + text, { from });
  else sendTurn("event", "The candidate pressed the hand-over key without saying anything more.");
}

// Ctrl+Enter: ask the engine to finish the turn now, then send what it returns. The words the user just said may still be
// in flight, so the hand-off waits for them (briefly) instead of sending an empty turn.
function handOff() {
  st.forceSend = true;
  st.listener && st.listener.endTurnNow();
  clearTimeout(st.forceTimer);
  st.forceTimer = setTimeout(() => { if (st.forceSend) sendHeard(); }, 1200);
}

// ---------------- surfaces ----------------
async function buildSurface(surface, editorKind) {
  const show = (id, on) => { $(id).hidden = !on; };
  const backendRound = surface === "backend", fullstack = backendRound && st.shape === "fullstack";
  const hasEditor = surface === "code" || surface === "react" || backendRound;
  $("room").dataset.surface = surface;
  $("room").classList.toggle("voice", surface === "voice");
  $("layout").classList.toggle("single", surface === "voice");
  show("editor-wrap", hasEditor);
  show("board-wrap", surface === "board");
  show("voice-stage", surface === "voice");
  if (surface === "voice") st.stageOrb = new Orb($("orb"), { state: "listening", glow: 1.3 });
  // A voice round has no problem to show until the interviewer writes something down.
  show("pad-card", surface !== "voice");
  show("output-panel", hasEditor && !backendRound);
  show("run-bar", surface === "code");
  show("convo-panel", surface === "code");
  show("preview-wrap", surface === "react" || fullstack);
  show("server-wrap", backendRound);
  show("server-log-wrap", backendRound);
  $("layout").classList.toggle("fullstack", fullstack);
  show("notes-wrap", surface === "board");
  $("output-panel").querySelector(".card-title").textContent = surface === "react" ? "Console" : "Output";
  if (surface === "react") $("console").dataset.empty = "console.log output and errors appear here.";
  $("fullscreen").hidden = !hasEditor;
  if (surface !== "voice") splitView($("layout"), $("splitter"), surface);
  if (backendRound) {
    // Their server.ts (and App.tsx in a full-stack round), the server running it, and its Requests panel.
    const hotkeys = (k) => (k === "run" ? st.server && st.server.restart() : handOff());
    $("editor-wrap").dataset.kind = editorKind;
    $("editor-label").textContent = fullstack ? "server.ts, App.tsx" : "server.ts";
    $("editor-kind").textContent = editorKind === "coderpad" ? "CoderPad-style, Vim mode" : "Neovim" + (fullstack ? ", :bn for App.tsx" : "");
    st.editor = editorKind === "coderpad" ? new CoderpadEditor($("editor"), "ts", st.starters["server.ts"], hotkeys, st.starters)
      : new NvimEditor($("editor"), st.sid, hotkeys);
    st.editor.onKey(() => { st.lastTyped = Date.now(); st.lastActivity = Date.now(); st.nudged = false; });
    st.editor.onChange(() => { st.codeDirty = true; if (fullstack) schedulePreview(); });
    st.server = new ServerPanel({ requestsEl: $("server-requests"), logEl: $("server-log"), statusEl: $("server-status"),
      restartEl: $("server-restart"), where: { sid: st.sid },
      files: () => (st.editor && !(st.editor instanceof NvimEditor) ? st.editor.files : null),
      onActivity: () => { st.lastActivity = Date.now(); st.nudged = false; } });
    st.server.mount();
    try { await st.editor.mount(); }
    catch (e) { showError("The editor failed to load: " + e.message); }
    if (fullstack) { window.addEventListener("message", onPreviewMessage); schedulePreview(); }
  } else if (hasEditor) {
    const jsx = surface === "react";
    const hotkeys = (k) => (k === "run" ? runCode() : handOff());
    const starter = jsx
      ? "// JSX or TSX. Imports aren't needed: React, its hooks and `api` are already in scope.\nfunction App() {\n  return (\n    <div className=\"p-4\">\n      Hello\n    </div>\n  );\n}\n"
      : PY_STARTER;
    $("editor-wrap").dataset.kind = editorKind;
    $("editor-label").textContent = jsx ? "App.tsx" : "solution.py";
    $("editor-kind").textContent = editorKind === "coderpad" ? "CoderPad-style, Vim mode" : "Neovim";
    st.editor = editorKind === "coderpad" ? new CoderpadEditor($("editor"), jsx ? "jsx" : "python", starter, hotkeys)
      : new NvimEditor($("editor"), st.sid, hotkeys);
    st.editor.onKey(() => { st.lastTyped = Date.now(); st.lastActivity = Date.now(); st.nudged = false; });
    st.editor.onChange((code) => { st.code = code; st.codeDirty = true; if (jsx) schedulePreview(); });
    try { await st.editor.mount(); }
    catch (e) { showError("The editor failed to load: " + e.message); }
    st.code = st.editor.value;
    if (jsx) { window.addEventListener("message", onPreviewMessage); schedulePreview(); }
  }
  if (surface === "board") loadBoard();
  $("notes").addEventListener("input", () => { st.lastActivity = Date.now(); st.lastTyped = Date.now(); st.nudged = false; st.boardDirty = true; });
}

// React preview: a sandboxed iframe (no same-origin) that compiles their code with Babel and renders <App />.
let previewTimer = null;
function schedulePreview() { clearTimeout(previewTimer); previewTimer = setTimeout(renderPreview, 700); }
function setPreviewStatus(tone, text) { const p = $("preview-status"); p.dataset.tone = tone; p.textContent = text; }
function renderPreview() {
  setPreviewStatus("idle", "Rendering");
  // In a full-stack round the preview is their App.tsx, and its requests go to their own server.
  if (st.meta && st.meta.surface === "backend") {
    const files = st.editor && (st.editor.files || {});
    $("preview").srcdoc = previewDoc(previewSource((files && files["App.tsx"]) || ""), "server");
    return;
  }
  $("preview").srcdoc = previewDoc(previewSource(st.code));
}
// The preview page for some code. net is the fake API's behavior: "normal", "slow" or "flaky" (see PREVIEW_HTML).
function previewDoc(code, net = "normal") {
  // Function replacements, because a string one would expand "$'" and "$&" inside their code.
  const json = JSON.stringify(code).replace(/</g, "\\u003c");
  return PREVIEW_HTML.replace("__NET__", () => JSON.stringify(net)).replace("__USER_CODE__", () => json);
}
// Imports and exports are habits from a real project; the preview has everything in scope already, so drop them.
function previewSource(code) {
  return code
    .replace(/^\s*import\s[^;\n]*;?\s*$/gm, "")
    .replace(/^\s*export\s+default\s+(?=function|class|async)/gm, "")
    .replace(/^\s*export\s+default\s+[A-Za-z_$][\w$]*\s*;?\s*$/gm, "")
    .replace(/^\s*export\s+(?=const|let|var|function|class|type|interface|enum)/gm, "");
}
function onPreviewMessage(e) {
  if (e.source !== $("preview").contentWindow || !e.data || !e.data.type) return;
  if (e.data.type === "server-request") { if (st.server) st.server.fromPreview(e.data, $("preview")); return; }
  // Errors show on top of the preview itself, where the user's looking, as well as in the console.
  if (e.data.type === "error") {
    st.previewError = e.data.message; consoleLog("⚠ " + e.data.message);
    $("preview-error").textContent = e.data.message; $("preview-error").hidden = false; setPreviewStatus("error", "Error");
  }
  if (e.data.type === "ok") { st.previewError = null; $("preview-error").hidden = true; setPreviewStatus("ok", "Rendered"); }
  if (e.data.type === "log") consoleLog(e.data.message);
  if (e.data.type === "input") { st.lastActivity = Date.now(); st.nudged = false; }
}

const PREVIEW_HTML = `<!doctype html><html><head><meta charset="utf-8">
<script src="https://cdnjs.cloudflare.com/ajax/libs/react/18.3.1/umd/react.production.min.js"><\/script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/react-dom/18.3.1/umd/react-dom.production.min.js"><\/script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/babel-standalone/7.26.4/babel.min.js"><\/script>
<script src="https://cdn.tailwindcss.com/3.4.16"><\/script>
<style>html { background: #0e0e13; color: #e8e8ee; color-scheme: dark; font-family: ui-sans-serif, system-ui, sans-serif; }</style>
</head><body><div id="root"></div><script>
const send = (type, message) => parent.postMessage({ type, message: String(message) }, "*");
const _log = console.log; console.log = (...a) => { send("log", a.map(x => typeof x === "object" ? JSON.stringify(x) : x).join(" ")); _log(...a); };
window.addEventListener("error", e => send("error", e.message));
window.addEventListener("unhandledrejection", e => send("error", "Unhandled promise rejection: " + (e.reason && e.reason.message || e.reason)));
document.addEventListener("input", () => send("input", ""), true);
document.addEventListener("click", () => send("input", ""), true);
// A fake backend so loading, error and race conditions are real. Answer keys are written against the text between
// the fake-api markers (mockroom/review.py), so keep its comments true.
// fake-api:start
// Every call waits 300 to 900 ms, and about 1 call in 10 fails with an Error.
const FIRST = ["Ava","Liam","Maya","Noah","Zara","Ethan","Priya","Lucas","Mei","Omar","Sofia","Arjun","Chloe","Diego","Hana","Ivan","Jade","Kofi","Lena","Mateo","Nina","Owen","Rhea","Sam","Tara","Uma","Victor","Wen","Yara","Zeke"];
const LAST = ["Chen","Patel","Garcia","Kim","Nguyen","Smith","Rossi","Haddad","Okafor","Silva"];
const users = FIRST.map((f, i) => ({ id: i + 1, name: f + " " + LAST[i % LAST.length], email: f.toLowerCase() + "@example.com", role: ["admin","agent","reviewer"][i % 3] }));
const products = Array.from({ length: 50 }, (_, i) => ({ id: i + 1, name: "Product " + (i + 1), price: ((i * 37) % 200) + 9.99, category: ["home","auto","life","travel"][i % 4] }));
const STATUS = ["draft","submitted","in_review","approved","rejected"];
const applications = Array.from({ length: 25 }, (_, i) => ({ id: 1000 + i, applicant: users[i % users.length].name, policyType: ["home","auto","life"][i % 3], status: STATUS[(i * 7) % 5], premium: 400 + ((i * 53) % 900), submittedAt: new Date(Date.UTC(2026, 9, 1 + i)).toISOString() }));
const route = (path) => {
  const [p, qs] = path.split("?"); const q = new URLSearchParams(qs || "");
  if (p === "/users") return q.get("q") ? users.filter(u => u.name.toLowerCase().includes(q.get("q").toLowerCase())) : users;
  const um = p.match(/^\\/users\\/(\\d+)$/); if (um) { const u = users.find(x => x.id === +um[1]); if (!u) throw new Error("404 user not found"); return u; }
  if (p === "/products") { if (q.get("page")) { const n = +q.get("page"); return { page: n, totalPages: 5, items: products.slice((n - 1) * 10, n * 10) }; } return products; }
  if (p === "/applications") return applications;
  throw new Error("404 " + p);
};
let delay = () => new Promise(r => setTimeout(r, 300 + Math.random() * 600));
let fails = () => Math.random() < 0.1;
window.api = {
  async get(path) { await delay(); if (fails()) throw new Error("Network error (simulated)"); return JSON.parse(JSON.stringify(route(path))); },
  async post(path, body) { await delay(); if (fails()) throw new Error("Network error (simulated)"); return { id: Math.floor(Math.random() * 1e6), ...body }; },
};
// fake-api:end
// Review and practice can stress it on purpose. "slow": 0.1 to 2.4 s and no failures, so responses keep landing out
// of order; "flaky": half the calls fail. The interview room always runs it as above.
const NET = __NET__;
if (NET === "slow") { delay = () => new Promise(r => setTimeout(r, 100 + Math.random() * 2300)); fails = () => false; }
if (NET === "flaky") fails = () => Math.random() < 0.5;
// "server": a full-stack round. fetch("/...") and api.get("/...") go to their own server, through the page and the room.
if (NET === "server") {
  const waiting = new Map(); let seq = 0;
  window.addEventListener("message", (e) => {
    const d = e.data;
    if (e.source === parent && d && d.type === "server-response" && waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); }
  });
  const call = (method, path, body, headers) => new Promise((done) => {
    const id = ++seq; waiting.set(id, done);
    parent.postMessage({ type: "server-request", id, method, path, body, headers }, "*");
  });
  const realFetch = window.fetch.bind(window);
  window.fetch = async (input, init = {}) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    if (!url.startsWith("/")) return realFetch(input, init);
    const headers = Object.fromEntries(new Headers(init.headers || {}).entries());
    const d = await call((init.method || "GET").toUpperCase(), url, typeof init.body === "string" ? init.body : init.body ? String(init.body) : "", headers);
    if (d.error) throw new TypeError("Failed to fetch (" + d.error + ")");
    const empty = d.status === 204 || d.status === 304 || d.status < 200;
    return new Response(empty ? null : d.body, { status: d.status < 200 ? 200 : d.status, headers: d.headers || {} });
  };
  const json = async (res) => {
    const text = await res.text();
    if (!res.ok) throw new Error(res.status + " " + (text || res.statusText));
    return text ? JSON.parse(text) : null;
  };
  const send = (method) => (path, body) => fetch(path, { method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body) }).then(json);
  window.api = { get: (path) => fetch(path).then(json), post: send("POST"), put: send("PUT"), patch: send("PATCH"), delete: send("DELETE") };
}
try {
  const src = __USER_CODE__;
  const out = Babel.transform(src + "\\n;ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(App));",
    { presets: [["typescript", { isTSX: true, allExtensions: true }], "react"], filename: "App.tsx" }).code;
  const { useState, useEffect, useRef, useMemo, useCallback, useReducer, useContext, createContext, Fragment } = React;
  eval(out);
  send("ok", "");
} catch (e) { send("error", e.message); }
<\/script></body></html>`;

// Whiteboard: Excalidraw, loaded only for design rounds. The interviewer can't see pixels, so the board is sent
// as text: every labeled box, and every arrow as "A -> B".
function loadBoard() {
  window.EXCALIDRAW_ASSET_PATH = "https://unpkg.com/@excalidraw/excalidraw@0.17.6/dist/";
  const srcs = ["https://cdnjs.cloudflare.com/ajax/libs/react/18.3.1/umd/react.production.min.js",
    "https://cdnjs.cloudflare.com/ajax/libs/react-dom/18.3.1/umd/react-dom.production.min.js",
    "https://unpkg.com/@excalidraw/excalidraw@0.17.6/dist/excalidraw.production.min.js"];
  // Each loads as a global even if Monaco's loader is on the page (see loadGlobalScript in editors.js).
  (async () => {
    try { for (const src of srcs) await loadGlobalScript(src); }
    catch (_) { $("board").innerHTML = '<p class="board-error">The whiteboard failed to load. Use the notes pane; the interviewer reads it.</p>'; return; }
    mountBoard();
  })();
}
let boardTimer = null;
function mountBoard() {
  const { Excalidraw } = window.ExcalidrawLib;
  const render = () => st.boardRoot.render(React.createElement(Excalidraw, {
    theme: "dark",  // the room is dark in every appearance
    excalidrawAPI: (api) => { st.boardApi = api; },
    onChange: (elements) => {
      // Excalidraw also calls this for selection, hover, scroll and zoom; only a changed element counts as working
      // (otherwise pointing at the board would hold their answers back as if the user were typing).
      const version = elements.reduce((a, e) => a + e.version, 0);
      if (version !== st.boardVersion) { st.boardVersion = version; st.lastTyped = Date.now(); }
      clearTimeout(boardTimer);
      boardTimer = setTimeout(() => {
        const d = describeBoard(elements);
        if (d !== st.board) { st.board = d; st.boardDirty = true; st.lastActivity = Date.now(); st.nudged = false; }
      }, 800);
    },
  }));
  st.boardRoot = ReactDOM.createRoot($("board"));
  render();

}
function describeBoard(elements) {
  const live = elements.filter((e) => !e.isDeleted);
  const byId = Object.fromEntries(live.map((e) => [e.id, e]));
  const boundText = (id) => live.find((t) => t.type === "text" && t.containerId === id);
  const clean = (s) => s.replace(/\s+/g, " ").trim();
  const label = (id) => {
    const e = byId[id]; if (!e) return "?";
    const t = boundText(id); if (t) return clean(t.text);
    return e.type === "text" ? clean(e.text) : `an unlabeled ${e.type}`;
  };
  const lines = [];
  for (const e of live) if (["rectangle", "ellipse", "diamond"].includes(e.type)) lines.push(`[box] ${label(e.id)}`);
  for (const e of live) {
    if (e.type !== "arrow" && e.type !== "line") continue;
    const a = e.startBinding ? label(e.startBinding.elementId) : null;
    const b = e.endBinding ? label(e.endBinding.elementId) : null;
    const t = boundText(e.id);
    const tag = t ? ` (${clean(t.text)})` : "";
    lines.push(a || b ? `[arrow] ${a || "(nothing)"} -> ${b || "(nothing)"}${tag}` : `[arrow not attached to boxes]${tag}`);
  }
  for (const e of live) if (e.type === "text" && !e.containerId) lines.push(`[text] ${clean(e.text)}`);
  const strokes = live.filter((e) => e.type === "freedraw").length;
  if (strokes) lines.push(`(${strokes} freehand strokes the interviewer can't read)`);
  return lines.join("\n");
}

// ---------------- room controls ----------------
function bindRoom() {
  $("handoff").onclick = handOff;
  $("run").onclick = runCode;
  $("end").onclick = async () => {
    const minutes = (Date.now() - st.started) / 60000;
    const short = minutes < Math.min(MIN_SCORED_MINUTES, st.minutes / 2);
    const ok = await confirmAlert(short
      ? { title: "End without a score?", confirm: "End round", cancel: "Keep going", tone: "danger",
        text: `${capitalize(duration(minutes * 60))} in, too short to score. The transcript is still saved.` }
      : { title: "End and score this round?", confirm: "End and score", cancel: "Keep going",
        text: "Scoring takes 2 to 4 minutes." });
    if (ok) endInterview();
  };
  $("mic").onclick = () => {
    st.muted = !st.muted;
    const b = $("mic");
    b.setAttribute("aria-pressed", String(st.muted));
    b.setAttribute("aria-label", st.muted ? "Unmute microphone" : "Mute microphone");
    b.title = st.muted ? "Unmute microphone" : "Mute microphone";
    b.innerHTML = `<span class="sym-wrap">${icon(st.muted ? "micOff" : "mic")}</span>`;
    // Unmuting mustn't open the mic while the interviewer is still talking through the speakers.
    if (st.listener && st.listener.setPaused) st.listener.setPaused(st.muted || st.gated);
    if (st.mic) st.mic.silenced = st.muted || st.gated;
    setState();
  };
  // Fullscreen lets the page keep Ctrl+W, Ctrl+N and Ctrl+T for Neovim instead of the browser.
  $("fullscreen").onclick = async () => {
    try {
      if (document.fullscreenElement) { await document.exitFullscreen(); return; }
      await document.documentElement.requestFullscreen();
      if (navigator.keyboard && navigator.keyboard.lock) await navigator.keyboard.lock();
      st.editor && st.editor.focus();
    } catch (e) { showError("Full screen didn't start: " + e.message); }
  };
  document.addEventListener("fullscreenchange", () => {
    const on = !!document.fullscreenElement, b = $("fullscreen");
    b.innerHTML = `<span class="sym-wrap">${icon(on ? "shrink" : "expand")}</span>`;
    b.setAttribute("aria-label", on ? "Exit full screen" : "Enter full screen");
  });
  dragHeight($("pad-grip"), $("pad"), "pad." + st.meta.surface);
  $("pad-toggle").onclick = () => {
    const card = $("pad-card"), open = card.dataset.open !== "true";
    card.dataset.open = String(open);
    $("pad-toggle").setAttribute("aria-expanded", String(open));
    if (open) $("pad-badge").hidden = true;
  };
  const typed = $("typed");
  typed.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.ctrlKey) {
      e.preventDefault();
      const t = typed.value.trim(); if (!t) return;
      typed.value = ""; st.lastActivity = Date.now(); st.nudged = false;
      sendTurn("typed", t);
    }
  });
  document.addEventListener("keydown", (e) => {
    // The editors handle these keys themselves; acting again would send or run twice. And nothing goes out while
    // the end-of-interview alert is asking a question.
    if (e.defaultPrevented || $("alert").open || st.ended) return;
    if (e.ctrlKey && e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handOff(); }
    if (e.ctrlKey && e.shiftKey && e.key === "Enter") { e.preventDefault(); runCode(); }
  });
}

async function runCode() {
  if (st.server) { st.server.restart(); return; }
  if (!st.editor || st.meta.surface !== "code") return;
  const btn = $("run");
  btn.disabled = true;
  consoleLog("$ python3 solution.py");
  try {
    const r = await post("/api/run", { sid: st.sid, code: st.editor.value });
    const j = await r.json();
    consoleLog(j.output || j.error || "");
    st.lastActivity = Date.now(); st.nudged = false;
    sendTurn("event", "The candidate ran their code.", { run: j.output || "" });
  } catch (e) { consoleLog("Run failed: " + e.message); }
  finally { btn.disabled = false; }
}

// The user's talking while the interviewer is: the interviewer stops, the rest of the reply is dropped, and the next turn
// says how far it got. Which of three things happened decides how that's put, to the interviewer and in the
// transcript the scorer reads:
//   held: nothing was audible yet (the voice was still loading), so the user heard none of it;
//   overlap: the user started before the voice did, or within OVERLAP_MS of it: they started together;
//   barge: the user started well after they could hear it: they cut in.
function interruptInterviewer() {
  st.voice.stop();
  if (st.inflight) st.droppedTurn = st.turnId;
  const heard = st.spokenThisTurn.trim();
  const kind = !heard ? "held" : (!st.utterFrom || st.utterFrom - st.audibleAt < OVERLAP_MS) ? "overlap" : "barge";
  st.floor = { kind, heard: heard.split(/\s+/).slice(-30).join(" ") };
  setState();
}

function onVoiceIdle() {
  updateMicGate();
  st.lastActivity = Date.now();
  if (st.endAfterSpeech && !st.inflight) { st.endAfterSpeech = false; endInterview(); return; }
  setState();
}
// Without headphones the mic would hear the interviewer, so it sends silence for the whole reply: while a line plays,
// and in the gaps while the next sentence is still being written, which would otherwise reopen it mid-reply.
function updateMicGate() {
  // speechDone: the reply has moved on to a private note, so nothing more will be said; don't wait for the note.
  const midReply = st.inflight && st.spokenThisTurn !== "" && !st.speechDone;
  const gate = !st.headphones && (st.voice.speaking || midReply) && !st.ended;
  if (st.mic) st.mic.silenced = gate || st.muted;
  if (st.listener.setPaused && st.gated !== gate) st.listener.setPaused(gate || st.muted);
  st.gated = gate;
}

// ---------------- turns ----------------
// What reaches the interviewer is one message per turn. Anything that happens while it's thinking or talking (the user
// typed, ran code, pressed Ctrl+Enter, the clock) waits in st.queued as separate parts, so each keeps its label,
// and goes out once the interviewer has finished speaking, as on a real call.
function queuePart(kind, text, extra) {
  const q = st.queued || { parts: [], extra: {} };
  const { parts, from, ...rest } = extra;
  if (kind === "mixed") q.parts.push(...(parts || []));
  else if (text) q.parts.push(from ? { kind, text, from } : { kind, text });
  q.extra = { ...q.extra, ...rest };
  st.queued = q;
}
function sendQueued() {
  const q = st.queued; st.queued = null;
  // Words they'd already finished saying come before whatever was queued after them.
  if (st.heard) { q.parts.unshift({ kind: "speech", text: st.heard, from: st.heardFrom || Date.now() }); st.heard = ""; st.heardSince = 0; st.heardFrom = 0; }
  if (!q.parts.length) return;
  if (q.parts.length === 1) sendTurn(q.parts[0].kind, q.parts[0].text, q.parts[0].from ? { ...q.extra, from: q.parts[0].from } : q.extra);
  else sendTurn("mixed", "", { ...q.extra, parts: q.parts });
}

async function sendTurn(kind, text, extra = {}) {
  if (st.ended) return;
  // The join event opens the interview; anything from before it (typing while the editor loads, an early Ctrl+Enter)
  // waits, so the interviewer never hears "the user joined" after a conversation has started.
  if (!st.joined) {
    if (!(kind === "event" && text === JOIN)) { queuePart(kind, text, extra); return; }
    st.joined = true;
  }
  if (st.inflight || st.voice.speaking || st.retryPending) { queuePart(kind, text, extra); return; }
  st.inflight = true; st.lastTurnAt = Date.now(); st.turnId++;
  const myTurn = st.turnId;
  st.spokenThisTurn = ""; st.speechDone = false;
  setState();
  if (st.floor) { extra = { ...extra, floor: st.floor }; st.floor = null; }
  const body = { sid: st.sid, kind, text, ...extra };
  // With Neovim the server reads the saved file itself; the browser only has a copy.
  if (st.editor && !(st.editor instanceof NvimEditor)) body.code = st.editor.value;
  if (st.editor && st.editor.files && !(st.editor instanceof NvimEditor)) body.files = st.editor.files;
  if (st.meta.surface === "board") { body.board = st.board; body.notes = $("notes").value; }
  if (st.previewError && st.previewError !== st.sentPreviewError) { body.preview_error = st.previewError; st.sentPreviewError = st.previewError; }
  st.codeDirty = false; st.boardDirty = false;
  if (kind !== "event") capYou("");
  try {  // display only; it must never be able to stall a turn
    if (loggedSends.has(extra)) throw 0;
    loggedSends.add(extra);
    // Strip the room's own notes ("[He interrupted you…]", "[Said while coding…]", either or both), not brackets
    // the user typed; a quoted fragment inside a note may itself hold a "]".
    const own = (t) => t.replace(/^(?:\[(?:He interrupted you|Said while coding)(?:"[^"]*"|[^\]"])*\]\s*)+/, "");
    if (kind === "speech" || kind === "typed") logLine("you", own(text));
    if (kind === "mixed") for (const p of extra.parts || []) if (p.kind === "speech" || p.kind === "typed") logLine("you", own(p.text));
  } catch (_) {}
  let said = "", reply = "", retrying = false, sentence = "";
  st.turnCtrl = new AbortController();
  const live = () => !st.ended && st.droppedTurn !== myTurn;
  try {
    const r = await post("/api/turn", body, { signal: st.turnCtrl.signal });
    if (r.status === 409) {
      // The server is still on the previous turn; back off, and give up loudly rather than retry forever.
      st.sentPreviewError = null;
      if (++st.retries > 12) { showError("The interviewer isn't responding. End the interview to save it, or reload."); st.retries = 0; return; }
      retrying = true;
      // Nothing else may start during the backoff, or it would overtake this turn.
      st.inflight = false; st.retryPending = true;
      setTimeout(() => { st.retryPending = false; sendTurn(kind, text, extra); }, 500 * Math.min(st.retries, 6));
      return;
    }
    st.retries = 0;
    if (!r.ok || !r.body) throw new Error((await r.json().catch(() => ({}))).error || `turn failed (${r.status})`);
    const reader = r.body.getReader(); const dec = new TextDecoder(); let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const line = buf.slice(0, i); buf = buf.slice(i + 2);
        if (!line.startsWith("data: ")) continue;
        const ev = JSON.parse(line.slice(6));
        if (ev.kind === "say") {
          if (!live()) continue;  // the user interrupted this reply, or ended the interview
          if (ev.text.trim()) st.speechDone = false;  // whitespace between tags isn't more speech
          reply += ev.text; said += ev.text; capInt(reply.trim());
          // Speak sentence by sentence as the text streams in, so the first words come out quickly.
          sentence += ev.text;
          let m;
          while (live() && (m = sentence.match(/^([\s\S]*?[.!?])(\s+)/))) { speakOrHold(m[1], myTurn); sentence = sentence.slice(m[0].length); }
        } else if (ev.kind === "quiet") {
          // The reply went on to a private note: say what's left now and stop holding the mic for it.
          if (live() && sentence.trim()) { speakOrHold(sentence, myTurn); sentence = ""; }
          if (live()) st.voice.endTurn();
          st.speechDone = true; updateMicGate();
        } else if (ev.kind === "pad") {
          appendPad(ev.text);
          if (ev.stub) fillStub(ev.stub);
        } else if (ev.kind === "request") {
          // The interviewer just sent their server a request: show it now, not at the next poll.
          if (st.server) { st.server.pollNow(); $("server-wrap").classList.remove("pinged"); void $("server-wrap").offsetWidth; $("server-wrap").classList.add("pinged"); }
        } else if (ev.kind === "end") {
          // A goodbye the user never heard (held back, or cut off) is said again next turn, with the end.
          if (live()) st.endAfterSpeech = true;
        } else if (ev.kind === "error") {
          showError(ev.text);
        }
      }
    }
  } catch (e) {
    if (!st.ended) showError("Connection problem: " + e.message);
    // The interviewer never saw this turn's screen; send it again next time.
    st.sentPreviewError = null; st.codeDirty = true; st.boardDirty = true;
  } finally {
    if (!retrying) {
      // Always close the voice's turn, even after an error, or Gemini's held text would keep it "speaking".
      if (live() && sentence.trim()) speakOrHold(sentence, myTurn);
      if (!st.ended) st.voice.endTurn();
      st.inflight = false; updateMicGate(); setState();
      const neverSaid = st.droppedTurn === myTurn && !st.spokenThisTurn.trim();  // held back: none of it was audible
      if (said.trim() && !neverSaid) { st.lastInterviewerLine = said.trim(); st.listener.setContext(st.lastInterviewerLine); logLine("int", said); }
      if (st.endAfterSpeech && !st.voice.speaking) { st.endAfterSpeech = false; endInterview(); }
      // Anything queued goes out from tick() once the interviewer has stopped talking.
    }
  }
}
function speakLine(text) { st.spokenThisTurn += " "; st.voice.say(text); updateMicGate(); setState(); }
// The reply's first line waits for nobody, except them: if the user has started talking again since their turn went out (the
// usual pause mid-thought, read by the transcriber as the end of their turn), the interviewer doesn't start over them,
// the way a person on a call wouldn't. The reply is dropped, and the next turn tells the interviewer it was never
// said, with what the user says now.
function speakOrHold(text, turn) {
  if (st.spokenThisTurn === "" && (realWords(st.partial).length || realWords(st.heard).length)) {
    st.droppedTurn = turn;
    st.floor = { kind: "held", heard: "" };
    capInt("");  // it was never said, so it isn't shown either
    setState();
    return;
  }
  speakLine(text);
}

// The pad's first signature becomes the editor's starting code, the way LeetCode starts a problem, if the user hasn't
// typed anything yet. (Neovim gets it from the server, which writes the file; its rules reload it.)
function fillStub(stub) {
  const ed = st.editor;
  if (!ed || !ed.ed || ed.lang !== "python" || ed.ed.getValue() !== PY_STARTER) return;
  ed.ed.setValue(PY_STARTER + stub);
  const last = ed.ed.getModel().getLineCount() - 1;  // the `pass` line; the file ends with a newline
  ed.ed.setPosition({ lineNumber: last, column: ed.ed.getModel().getLineFirstNonWhitespaceColumn(last) || 1 });
}
function appendPad(text) {
  const pad = $("pad");
  $("pad-card").hidden = false;
  const first = !pad.dataset.used;
  if (first) { pad.replaceChildren(); pad.dataset.used = "1"; }
  // Scroll to where the new block starts, not to the end: the first block is the problem, read from the top.
  const before = first ? 0 : pad.scrollHeight;
  // The card is already titled "Problem"; a first line that says it again goes.
  let html = renderPad(text);
  if (first) html = html.replace(/^<h4>(the )?problem<\/h4>/i, "");
  pad.insertAdjacentHTML("beforeend", (first ? "" : '<hr class="pad-sep">') + html);
  pad.scrollTop = before ? before - 24 : 0;
  // Collapsed, it stays collapsed (opening it would shift their editor mid-thought), but says there's something new.
  if ($("pad-card").dataset.open === "false") $("pad-badge").hidden = false;
}

// The interviewer writes the pad as plain text: prose, "Example 1:" labels, indented examples and code. Show that
// structure: indented code and examples (and any fenced block) in monospace, short "Label:" lines as subheads,
// "- " lines as a list. A 2-space prose line (a wrapped list item) stays prose; only code-like or deeply indented
// lines start a code block, which then runs while lines stay at least that indented.
const PAD_CODE = /[=(){}[\];]|^\s*(def|class|return|const|let|var|function|import|from|if|for|while)\b/;
function renderPad(text) {
  const lines = text.replace(/\t/g, "    ").replace(/\s+$/, "").split("\n");
  const indent = (l) => l.match(/^ */)[0].length;
  // Indented code or examples, or a definition at the left margin (the interviewer doesn't always indent the
  // signature, and it's the one line the user must copy exactly).
  const startsCode = (l) => !!l && !!l.trim() && ((indent(l) > 0 && (indent(l) >= 4 || PAD_CODE.test(l)))
    || /^(async\s+)?(def|class)\s+\w+.*:\s*$/.test(l));
  const isItem = (l) => /^\s{0,3}[-*•] /.test(l);
  // A subhead: "Constraints:", or a short title line with no ending punctuation that sits on top of more text
  // ("Problem", "Part 1: User search").
  const isLabel = (l, k) => {
    const t = l.trim();
    if (indent(l) !== 0 || !t || t.length > 48 || isItem(l) || startsCode(l)) return false;
    if (/^[^.!?]{1,40}:$/.test(t)) return true;
    // A title is a few words standing alone ("Problem", "Part 1: User search"), not the first line of a wrapped
    // paragraph ("Given an array of integers nums and").
    const prev = lines[k - 1], next = lines[k + 1] && lines[k + 1].trim() ? lines[k + 1] : lines[k + 2];
    if (/[=(){}[\];]/.test(t)) return false;  // "Example: add(2, 3) == 5" is an example, not a title
    // "Example 1" over an indented example or a drawing is a title, however short the drawing's first line is.
    if (t.split(/\s+/).length <= 4 && (!prev || !prev.trim()) && startsCode(lines[k + 1])) return true;
    return t.split(/\s+/).length <= 5 && t.length <= 32 && !/[.!?,;:)]$/.test(t) && !/\b(and|or|of|the|a|an|to|with|in)$/i.test(t)
      && (!prev || !prev.trim()) && !!next && next.trim().length > t.length;
  };
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (/^\s*```/.test(l)) {
      const code = []; i++;
      while (i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i++]);
      i++; out.push(`<pre>${escHtml(code.join("\n"))}</pre>`); continue;
    }
    if (!l.trim()) { i++; continue; }
    if (startsCode(l)) {
      // A block runs while lines stay at least as indented as its first, or deeply indented anyway (4 or more): an
      // ASCII tree is a pyramid whose lines each start one space further left, and it's one drawing, not five.
      const floor = Math.min(indent(l), 4), block = [];
      while (i < lines.length && ((lines[i].trim() && indent(lines[i]) >= floor)
        || (!lines[i].trim() && i + 1 < lines.length && lines[i + 1].trim() && indent(lines[i + 1]) >= floor))) block.push(lines[i++]);
      const cut = Math.min(...block.filter((b) => b.trim()).map(indent));
      out.push(`<pre>${escHtml(block.map((b) => b.slice(cut)).join("\n"))}</pre>`); continue;
    }
    if (isLabel(l, i)) { out.push(`<h4>${inlineMd(l.trim().replace(/:$/, ""))}</h4>`); i++; continue; }
    if (isItem(l)) {
      const items = [];
      // Inside a list, an indented line continues the item unless it's indented like code (4 or more).
      while (i < lines.length && (isItem(lines[i]) || (lines[i].trim() && indent(lines[i]) > 0 && indent(lines[i]) < 4 && items.length))) {
        if (isItem(lines[i])) items.push(lines[i].replace(/^\s*[-*•] /, "")); else items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      out.push(`<ul>${items.map((t) => `<li>${inlineMd(t)}</li>`).join("")}</ul>`); continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !startsCode(lines[i]) && !isLabel(lines[i], i) && !isItem(lines[i]) && !/^\s*```/.test(lines[i])) para.push(lines[i++].trim());
    out.push(`<p>${para.map(inlineMd).join("<br>")}</p>`);
  }
  return out.join("");
}

// In a coding round, where the protocol says the user should be by now (protocol.js PT_PHASES, scaled from 45 minutes to the
// round's length), with that part's moves on hover: pacing is half of making the 45 minutes automatic. A drill is one
// part already, and a click hides the guide for good (it's training wheels; a real round has none).
const PHASE_ENDS = [5, 12, 32, 40, 45];
function drawPhase(elapsed, total) {
  const el = $("round-phase");
  const on = st.mode === "coding" && !st.drillKind && store.get("phaseGuide", true);
  if (el.hidden === on) el.hidden = !on;
  if (!on) return;
  let i = PHASE_ENDS.findIndex((m) => elapsed < m / 45 * total);
  if (i < 0) i = PHASE_ENDS.length - 1;  // past the end: still wrapping up
  const p = PT_PHASES[i];
  const until = fmt(PHASE_ENDS[i] / 45 * total);
  const label = `${p.name} · until ${until}`;
  if (el.textContent !== label) {
    el.textContent = label;
    el.title = `${p.moves.join(". ")}. Click to hide the guide.`;
    el.dataset.phase = String(i);
  }
  if (!el.onclick) el.onclick = () => { store.set("phaseGuide", false); el.hidden = true; };
}

// Runs four times a second: decides when to hand the floor over, and plays the parts of a real interviewer the
// model can't see on its own (silence, the clock).
function tick() {
  if (st.ended) return;
  const now = Date.now();
  const elapsed = (now - st.started) / 1000;
  const total = st.minutes * 60;
  $("timer").textContent = fmt(elapsed);
  $("island").classList.toggle("late", elapsed > total - 300);
  drawPhase(elapsed, total);
  updateMicGate();

  const typing = now - st.lastTyped < TYPING_GRACE_MS;
  if (st.queued && !st.inflight && !st.voice.speaking && !st.retryPending && !st.partial) { sendQueued(); return; }
  if (st.heard && !st.forceSend && !st.inflight && !st.voice.speaking && !st.partial && !st.retryPending) {
    if (!typing) sendHeard();
    else if (now - st.heardSince > HOLD_MAX_MS) sendHeard("[Said while coding, without stopping to hand over:] ");
  }
  setState();
  if (st.inflight || st.voice.speaking || st.heard || st.partial || st.queued) return;

  for (const [mark, msg] of [[Math.floor(total / 2), "Halfway point."], [total - 300, "Five minutes left."], [total, "Time is up."]]) {
    if (mark > 0 && elapsed >= mark && !st.marks.has(mark)) { st.marks.add(mark); sendTurn("event", msg); return; }
  }
  const quietLimit = st.meta.surface === "voice" ? 40 : st.meta.surface === "board" ? 90 : 150;
  const quiet = (now - st.lastActivity) / 1000;
  if (quiet > quietLimit && !st.nudged) {
    st.nudged = true; sendTurn("event", `The candidate has been completely quiet for about ${Math.round(quiet)} seconds.`); return;
  }
  // Like an interviewer glancing at the pad or board: if the user's been working silently for a while, show the latest.
  if ((st.codeDirty || st.boardDirty) && now - st.lastTurnAt > 90000) sendTurn("event", "Update while the candidate works quietly.");
}

// Who has the floor, shown in the capsule (and on the call screen in voice rounds).
const STAGE_STATES = { listening: "Listening", hearing: "Hearing You", coding: "Hearing You While You Code",
  thinking: "Thinking", speaking: "Speaking", off: "Mic Off" };
function setState() {
  let k = "listening", label = "Listening", stage = "listening";
  if (st.partial || st.heard) {
    const coding = now() - st.lastTyped < TYPING_GRACE_MS && st.heard;
    k = "hearing"; label = coding ? "Coding" : "Hearing You"; stage = coding ? "coding" : "hearing";
  }
  if (st.inflight && !st.voice.speaking) { k = stage = "thinking"; label = "Thinking"; }
  if (st.voice.speaking) { k = stage = "speaking"; label = "Speaking"; }
  if (st.muted && !st.voice.speaking && !st.inflight) { k = stage = "off"; label = "Mic Off"; }
  const island = $("island");
  if (island.dataset.state !== k) {
    // The floor coming back to them is the room's most important moment: mark it where their eyes already are.
    // Speaking straight to listening, or speaking, then a note or pad being written (thinking), then listening:
    // either way, once per turn that said something, muted or not.
    if (k !== "speaking" && k !== "thinking" && st.spokenThisTurn.trim() && st.signaledTurn !== st.turnId) { st.signaledTurn = st.turnId; yourTurn(); }
    // The orbs and the room's light take the new state's color; they ease into it themselves.
    island.dataset.state = k;
    const orbState = k === "hearing" ? "hearing" : k;
    st.presenceOrb && st.presenceOrb.setState(orbState);
    st.stageOrb && st.stageOrb.setState(orbState);
    setAmbient(orbState);
  }
  if ($("state").textContent !== label) $("state").textContent = label;
  if ($("stage-state").textContent !== STAGE_STATES[stage]) $("stage-state").textContent = STAGE_STATES[stage];
}
const now = () => Date.now();
function yourTurn() {
  for (const el of [$("caption-box"), $("island"), $("voice-stage")]) {
    el.classList.remove("your-turn"); void el.offsetWidth; el.classList.add("your-turn");
  }
  clearTimeout(yourTurn.t);
  yourTurn.t = setTimeout(() => { for (const id of ["caption-box", "island", "voice-stage"]) $(id).classList.remove("your-turn"); }, 1400);
}

// Every frame, the orb follows whoever is talking: the interviewer's real output while it speaks, their mic while it
// listens (fainter until the engine actually hears words). Chrome's voice can't be measured, so it gets a stand-in.
function frame() {
  if (st.ended) return;
  const k = $("island").dataset.state;
  let level = 0;
  if (k === "speaking") {
    const v = st.voice.level;
    level = v === null ? 0.45 + 0.2 * Math.sin(performance.now() / 120) : Math.min(1, v * 5);
  } else if (k === "listening" || k === "hearing") {
    const mic = st.mic && !st.mic.silenced ? Math.min(1, st.mic.level * 1.6) : 0;
    level = k === "hearing" ? mic : mic * 0.45;
  }
  st.presenceOrb && st.presenceOrb.setLevel(level);
  st.stageOrb && st.stageOrb.setLevel(level);
  requestAnimationFrame(frame);
}

// ---------------- end ----------------
async function endInterview() {
  if (st.ended) return;
  st.ended = true;
  st.turnCtrl && st.turnCtrl.abort();  // stop reading the reply, so nothing more is spoken or sent for voicing
  st.voice && st.voice.stop();
  st.listener && st.listener.close();
  st.mic && st.mic.stop();
  st.editor && st.editor.destroy();
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  // The round can end on its own (time, or the interviewer wraps up) while the End alert is still asking.
  if ($("alert").open) $("alert").close();
  for (const o of [st.presenceOrb, st.stageOrb]) o && o.destroy();
  setView("results");
  // A report opened earlier in this page (from History, say) is still in the view; it must not show under this
  // round's "Reading the round back" as if it were this round's result.
  resetResults();
  document.title = `${modeTitle(st.mode)} Scorecard – Mock Room`;
  // Which interview this is, since the scorecard outlives the room: round, company, length, date.
  const took = Math.max(1, Math.ceil((Date.now() - st.started) / 60000));  // "1 of 45" in the first minute, never "0"
  setResultsMeta(st.mode, st.company, `${took} of ${st.minutes} min`, new Date(), st.drillKind && `${capitalize(st.drillKind)} drill`);
  showScoring(0);
  setResultsBack("");
  $("results-back").hidden = true;  // until /api/end has their final code: leaving sooner could lose it
  const body = { sid: st.sid };
  if (st.editor && !(st.editor instanceof NvimEditor)) body.code = st.editor.value;
  if (st.editor && st.editor.files && !(st.editor instanceof NvimEditor)) body.files = st.editor.files;
  if (st.server) st.server.destroy();
  if (st.meta.surface === "board") { body.board = st.board; body.notes = $("notes").value; }
  try {
    const r = await post("/api/end", body);
    const j = await r.json();
    $("results-back").hidden = false;
    if (!r.ok) throw new Error(j.error || `the room answered ${r.status}`);
    if (j.scoring && j.id) {
      // Now it's a saved round like any other: a reload, or a link to it, opens this wait and then its report.
      history.replaceState(null, "", location.pathname + "#/round/" + j.id);
      watchScore({ id: j.id, mode: st.mode, company: st.company });
      $("scoring-away").hidden = false;  // only now: leaving before /api/end landed would lose their final code
      awaitScore(j.id, viewToken);
      return;
    }
    showReport(null, j.scorecard, j.dir, false);  // too short to score
  } catch (e) {
    $("results-back").hidden = false;
    const scoring = $("scoring");
    scoring.classList.add("failed");
    scoring.querySelector("h1").textContent = "Scoring failed.";
    scoring.querySelector("p").textContent = `${e.message}. Your transcript is saved.`;
    clearInterval(st.scoringClock);
  }
  $("results-foot").hidden = false;
  $("again").onclick = () => location.assign("/");
}
// The results view, empty: no report, no review, no footer, and the scoring notice back to its first words.
function resetResults() {
  $("scorecard").replaceChildren();
  document.getElementById("review")?.remove();
  clearTimeout(reviewPoll); clearTimeout(lessonPoll);
  $("results-foot").hidden = true; $("results-meta").textContent = ""; $("saved").textContent = "";
  const scoring = $("scoring");
  scoring.hidden = true; scoring.classList.remove("failed"); $("scoring-away").hidden = true;
  clearInterval(st.scoringClock);
  scoring.querySelector("h1").textContent = "Scoring your round.";
  scoring.querySelector("p").textContent = "Usually 2 to 4 minutes.";
  talkFor(null);
}
function setResultsMeta(mode, company, length, when, name) {
  $("results-meta").textContent = [name || modeTitle(mode), company && capitalize(company), length,
    when.toLocaleDateString(undefined, { month: "short", day: "numeric" })].filter(Boolean).join("  /  ");
}
// The wait while a round is scored: the orb, a clock from when the scoring began (secs ago), and, once the round is
// saved (id), the way out to the rest of the app.
function showScoring(secs, id) {
  $("scoring").hidden = false;
  $("scoring-away").hidden = !id;
  if (!st.scoringOrb) st.scoringOrb = new Orb($("scoring-orb"), { state: "thinking", glow: 1.2 });
  setAmbient("thinking");
  const began = Date.now() - secs * 1000;
  const tick = () => { $("scoring-elapsed").textContent = fmt((Date.now() - began) / 1000); };
  clearInterval(st.scoringClock); tick();
  st.scoringClock = setInterval(tick, 500);
}
// Asks after a round being scored until its scorecard is in, then shows it here, unless the user went elsewhere meanwhile
// (the watcher in scoring.js tells them then).
async function awaitScore(id, token) {
  const began = Date.now();
  while (token === viewToken) {
    await new Promise((r) => setTimeout(r, SCORE_POLL_MS));
    if (token !== viewToken) return;
    const j = await post("/api/session", { id }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (token !== viewToken) return;
    if (j && !j.scoring) { unwatchScore(id); renderSession(id, j); return; }
    // Scoring gives up by itself well inside this (each scorer has seven minutes, the answer key seven more), so
    // past it the room isn't answering: say so instead of spinning on.
    if (Date.now() - began > SCORE_FORGET_MS) {
      const scoring = $("scoring");
      scoring.classList.add("failed");
      scoring.querySelector("h1").textContent = "The server isn't responding.";
      scoring.querySelector("p").textContent = "Your transcript is saved. Check History later for the scorecard.";
      clearInterval(st.scoringClock);
      $("results-foot").hidden = false;
      return;
    }
  }
}
// card: the scorecard markdown to render, or null for a round too short to score (raw holds the server's reason).
function showReport(card, raw, dir, scored, mapUpdate) {
  $("scoring").hidden = true;
  clearInterval(st.scoringClock);
  if (st.scoringOrb) { st.scoringOrb.destroy(); st.scoringOrb = null; }
  if (card === null) {
    const why = (raw || "").split("\n").filter((l) => l.trim() && !l.startsWith("#")).join(" ");
    $("scorecard").innerHTML = `<div class="unscored"><canvas id="unscored-orb"></canvas><h1 class="display small">Not scored.</h1><p>${inlineMd(why)}</p></div>`;
    st.scoringOrb = new Orb($("unscored-orb"), { state: "off", glow: 0.6 });
    setAmbient("off");
  } else {
    $("scorecard").innerHTML = renderReport(card);
    const tone = $("scorecard").querySelector(".verdict-word")?.dataset.tone;
    setAmbient(tone === "good" ? "hearing" : tone === "bad" ? "speaking" : tone === "warn" ? "speaking" : "listening");
    if (mapUpdate) {
      const el = mapUpdateLine(mapUpdate);
      const hero = $("scorecard").querySelector(".report-hero");
      hero ? hero.after(el) : $("scorecard").prepend(el);
    }
  }
  $("saved").textContent = dir ? (scored ? "Saved. Debrief it with /prep debrief mock." : "Saved.") : "";
}
// A proof round moves the map by itself (server.py sync_map); say what moved, and that the debrief can undo it.
function mapUpdateLine(u) {
  const el = document.createElement("div");
  el.className = "map-update";
  el.dataset.tone = u.passed ? "good" : "warn";
  const moved = u.from !== u.to;
  const text = u.passed
    ? (moved ? `<b>${escHtml(u.title)}</b> is now passed on your map.` : `<b>${escHtml(u.title)}</b> passed again.`)
    : (moved ? `<b>${escHtml(u.title)}</b> moved back to learned on your map.` : `<b>${escHtml(u.title)}</b> hasn't passed yet.`);
  el.innerHTML = `${icon(u.passed ? "check" : "warn")}<p>${text}${moved ? ` <span>Wrong? /prep debrief mock can undo it.</span>` : ""}</p>`;
  return el;
}
// A past round, from history: the same report, read back from its saved scorecard.
async function openSession(id) {
  setView("results");
  const token = viewToken;
  resetResults();
  try {
    const r = await post("/api/session", { id });
    const j = await r.json();
    if (token !== viewToken) return;  // the user went somewhere else (or opened another round) while it loaded
    if (!r.ok) throw new Error(j.error || "not found");
    renderSession(id, j);
  } catch (e) {
    $("scorecard").innerHTML = `<div class="unscored"><h1 class="display small">That round isn't here.</h1><p>${escHtml(e.message)}</p></div>`;
    $("results-foot").hidden = false;
    $("again").onclick = () => { location.hash = "#/"; };
  }
}
// A saved round's /api/session answer, in the results view: its report, or the wait while it's being scored.
function renderSession(id, j) {
  document.title = `${modeTitle(j.mode)} Scorecard – Mock Room`;
  setResultsMeta(j.mode, j.company, j.actual ? `${j.actual} of ${j.planned} min` : "", new Date(j.at), j.drill_name);
  if (j.scoring) { showScoring(j.scoring_for || 0, id); awaitScore(id, viewToken); return; }
  if (j.real) { renderRealRound(id, j); return; }
  const why = j.live ? "This round is still going in another tab."
    : j.failed ? `Scoring failed${j.error ? ` (${j.error})` : ""}. /prep can score it from the saved transcript.`
    : j.interrupted ? "Scoring stopped because the app restarted. /prep can score it from the saved transcript."
    : "It ended too early to score.";
  showReport(j.scored ? j.scorecard : null, j.scored ? j.scorecard : why, j.dir, j.scored, j.scored ? j.map_update : null);
  // A drill is graded move by move and has no answer key, practice or retake: its report is the whole of it.
  if (j.scored && !j.drill) { renderLesson(id, j.lesson); renderReview(id, j.mode, j.review); }
  if (j.drill) $("saved").textContent = $("saved").textContent.replace(/ Debrief it with \/prep debrief mock\./, "");
  if (!j.live) talkFor(id);  // a finished round, scored or not, can be talked over
  $("results-foot").hidden = false;
  $("again").onclick = () => { location.hash = "#/"; };
}

// A real interview, written in by /prep's debrief: their account, what their practice changes because of it, and the
// same review a mock round gets (the problem, an answer key, and a redo checked against it). Never a rubric score.
function renderRealRound(id, j) {
  document.title = "Real interview – Mock Room";
  setResultsMeta(j.mode, j.company, j.actual ? `${j.actual.replace(/:00$/, "")} min` : "", new Date(j.at), "Real interview");
  showReport(null, "", j.dir, false, null);
  const body = (j.scorecard || "").replace(/```json[\s\S]*?```/g, "").trim();
  $("scorecard").innerHTML = `<div class="report-hero real-hero"><h1 class="display">${escHtml(j.real_name || j.topic || "Real interview")}</h1>
    <p class="real-outcome" data-solved="${j.solved}">${j.solved ? "Solved" : "Not solved"}${j.topic && j.real_name ? ` · ${escHtml(j.topic)}` : ""}</p>
    <div class="real-debrief">${mdToHtml(body)}</div></div>`;
  setAmbient("listening");
  renderLesson(id, j.lesson);
  renderReview(id, j.mode, j.review);
  talkFor(id);
  $("saved").textContent = "Saved from your debrief.";
  $("results-foot").hidden = false;
  $("again").onclick = () => { location.hash = "#/"; };
}

// ---------------- scorecard ----------------
// The scorer writes markdown in a fixed order (prompts/scoring.md): a verdict line, then sections that each open with
// a bold label, then a fenced json summary with the verdict and the rubric scores as numbers. The page is built from
// that: the verdict as the headline, the scores as bars against the hire bar of 3, "Fix first" set apart, the
// evidence as a timeline, and the rest as cards. Anything that doesn't parse falls back to plain rendering, so a
// scorecard in an unexpected shape is still all there.
const VERDICT_TONES = { "strong hire": "good", hire: "good", "lean hire": "mid", "lean no hire": "warn", "no hire": "bad" };
const escHtml = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const inlineMd = (s) => escHtml(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`([^`]+)`/g, "<code>$1</code>");
function cardSummary(md) {
  const m = md.match(/```json\s*(\{[\s\S]*?\})\s*```/);
  try { return m ? JSON.parse(m[1]) : {}; } catch (_) { return {}; }
}
// {label: [lines]} in order, for every "**Label:** text" or "## Label" section.
function cardSections(md) {
  const out = []; let cur = { name: "", lines: [] }; let inCode = false;
  for (const line of md.replace(/```json[\s\S]*?```/g, "").split("\n")) {
    if (line.startsWith("```")) inCode = !inCode;
    const label = !inCode && (line.match(/^\s*\*\*([^*]{2,40}?):?\*\*:?\s*(.*)$/) || line.match(/^#{1,3}\s+(.+?)\s*$/));
    if (label) { out.push(cur); cur = { name: label[1].replace(/:\s*$/, "").trim(), lines: label[2] ? [label[2]] : [] }; continue; }
    cur.lines.push(line);
  }
  out.push(cur);
  return out.filter((sec) => sec.name || sec.lines.some((l) => l.trim()));
}
const sectionKey = (n) => n.toLowerCase().replace(/[^a-z ]/g, "").trim();
function renderReport(md) {
  const sum = cardSummary(md), secs = cardSections(md);
  if (Array.isArray(sum.moves) && sum.moves.length) return renderDrillReport(sum);
  const used = new Set();
  // Sections are taken by object, so two sections with the same label both survive.
  const take = (k) => { const x = secs.find((sec) => !used.has(sec) && sectionKey(sec.name).startsWith(k)); if (x) used.add(x); return x; };
  const verdictSec = take("verdict");
  const vText = (verdictSec ? verdictSec.lines.join(" ") : "").replace(/\*\*/g, "").trim();
  const vm = vText.match(/^(strong hire|lean no hire|lean hire|no hire|hire)\b[\s.,:;—–-]*(.*)$/i);
  // Only the rubric's five verdicts count ("Not scored" in the json is not one).
  const jsonVerdict = typeof sum.verdict === "string" && VERDICT_TONES[sum.verdict.trim().toLowerCase()] ? sum.verdict.trim() : "";
  const verdict = jsonVerdict || (vm ? vm[1] : "");
  if (!verdict) return `<div class="report-plain">${mdToHtml(md.replace(/```json[\s\S]*?```/g, ""))}</div>`;
  const tone = VERDICT_TONES[verdict.toLowerCase()] || "mid";
  const why = vm ? vm[2] : (vText.toLowerCase().startsWith(verdict.toLowerCase()) ? vText.slice(verdict.length) : vText).replace(/^[\s.,:;—–-]+/, "");
  // Scores: the json's numbers, each with the note from its "name: 3. note" line. Lines that aren't numbers
  // (fundamentals' "partial", deep dive's claims that didn't survive, behavioral signals) keep a card of their own.
  const scoresSec = take("scores");
  const sLines = scoresSec ? scoresSec.lines : [];
  const parsed = sLines.map((l) => { const m = l.match(/^\s*(?:[-*]|\d+\.) (.*)/); return m ? parseScore(m[1]) : null; });
  // What's indented under a score's bullet (its evidence, often a nested list) belongs to it, and is shown with it
  // rather than in a card of its own.
  const depth = (l) => l.match(/^\s*/)[0].length;
  const under = new Set();
  parsed.forEach((p, i) => {
    if (!p) return;
    p.more = [];
    for (let k = i + 1; k < sLines.length && !parsed[k]; k++) {
      const l = sLines[k];
      if (l.trim() && depth(l) <= depth(sLines[i]) && /^\s*(?:[-*]|\d+\.) /.test(l)) break;
      if (l.trim()) p.more.push(l.slice(Math.min(depth(l), depth(sLines[i]) + 2)));
      under.add(k);
    }
  });
  // json keys are often shorter than the markdown's names ("correctness" vs "Correctness (effects, async, …)").
  const bare = (n) => String(n).toLowerCase().replace(/\s*\(.*$/, "").trim();
  const scoreFor = (name) => parsed.find((p) => p && (bare(p.name) === bare(name) || bare(p.name).startsWith(bare(name)))) || {};
  const noteFor = (name) => scoreFor(name).note || "";
  const jsonScores = sum.scores && typeof sum.scores === "object" && !Array.isArray(sum.scores) ? sum.scores : {};
  let scores = Object.entries(jsonScores).filter(([, v]) => typeof v === "number" && isFinite(v));
  if (!scores.length) scores = parsed.filter(Boolean).map((p) => [p.name, p.n]);
  // The label line's own aside ("(1–4, 3 = hire bar)", "(system design):") isn't rubric content.
  const leftover = sLines.filter((l, i) => l.trim() && !parsed[i] && !under.has(i) && !/^\(.*\)\s*:?$/.test(l.trim()));
  const scoreHtml = scores.map(([name, n], i) => {
    const v = Math.max(0, Math.min(4, n)), note = noteFor(name), more = scoreFor(name).more || [];
    return `<div class="score-line" data-bar="${n >= 3 ? "met" : "below"}">
      <span class="score-name">${escHtml(name)}</span><span class="score-num">${escHtml(String(n))}<small>/4</small></span>
      <span class="score-track" role="img" aria-label="${v} of 4"><i style="--v:${v}"></i>${i === 0 ? '<b class="bar-label">Hire bar</b>' : ""}</span>
      ${note || more.length ? `<div class="score-note">${note ? `<p>${inlineMd(note)}</p>` : ""}${more.length ? blockHtml(more) : ""}</div>` : ""}</div>`;
  }).join("");
  const unit = take("unit proof");
  const unitText = unit ? unit.lines.join(" ").trim() : "";
  const unitPass = sum.unit_passed === true || /^passed/i.test(unitText);
  const fixSec = take("fix first");
  const since = take("since last time");
  const fix = typeof sum.fix_first === "string" && sum.fix_first ? sum.fix_first : fixSec ? fixSec.lines.join(" ").trim() : "";
  const card = (title, body) => `<div class="core report-card"><h3>${escHtml(title)}</h3>${body}</div>`;
  const evidence = take("evidence");
  const well = take("what went well"), then = take("then"), real = take("if this were real");
  const left = [evidence && card("Evidence", timelineHtml(evidence.lines)),
    leftover.length && card("On the rubric", blockHtml(leftover))].filter(Boolean);
  const right = [well && card("What went well", blockHtml(well.lines)), then && card("Next drills", blockHtml(then.lines))].filter(Boolean);
  // Whatever else the scorer wrote, including text before its first label, still shows.
  for (const sec of secs) if (!used.has(sec) && sec.lines.some((l) => l.trim())) (left.length <= right.length ? left : right).push(card(sec.name || "Notes", blockHtml(sec.lines)));
  const realText = real ? real.lines.join(" ").trim() : "";
  return `<section class="report-hero">
      <div><h1 class="verdict-word" data-tone="${tone}">${escHtml(capitalize(verdict.toLowerCase()))}</h1>
        ${why ? `<p class="verdict-why">${inlineMd(why)}</p>` : ""}
        ${unitText ? `<p class="unit-proof" data-pass="${unitPass}">${icon(unitPass ? "check" : "x")}<span>${inlineMd(unitText)}</span></p>` : ""}</div>
      ${scoreHtml ? `<div class="core scores-card"><h3>Rubric</h3>${scoreHtml}</div>` : ""}
    </section>
    ${fix ? `<div class="fix-first"><div class="fix-first-inner"><p class="eyebrow">Fix this first</p><p>${inlineMd(fix)}</p></div></div>` : ""}
    ${since && since.lines.some((l) => l.trim()) ? `<div class="core report-card since-last"><h3>Since last time</h3>${sinceHtml(since.lines)}</div>` : ""}
    <div class="report-grid"><div class="report-col">${left.join("")}</div><div class="report-col">${right.join("")}</div></div>
    ${realText ? `<p class="if-real"><span class="eyebrow">If this were real</span>${inlineMd(realText)}</p>` : ""}`;
}
// A protocol drill's scorecard (prompts/drill-scoring.md): graded move by move, so it gets its own report. The moves
// sit on the drill's minutes as well as in a list, because when each happened is half the lesson: the edge list
// belongs before the plan, the plan before the code.
const DRILL_STATUS = { done: ["Done", "met"], partial: ["Partly", "partly"], prompted: ["When asked", "partly"], missed: ["Missed", "missed"] };
function renderDrillReport(sum) {
  const moves = sum.moves.filter((m) => m && m.label);
  const n = Number(sum.score) || 0, of = Number(sum.of) || moves.length;
  const tone = n / of >= 0.8 ? "good" : n / of >= 0.5 ? "warn" : "bad";
  const kind = sum.drill === "testing" ? "Testing" : "Opening";
  const secs = (t) => { const m = String(t || "").match(/^(\d+):(\d{2})$/); return m ? +m[1] * 60 + +m[2] : null; };
  const end = Math.max(12 * 60, ...moves.map((m) => secs(m.at) || 0)) || 720;
  const marks = moves.filter((m) => secs(m.at) !== null).map((m) => `<span class="dm-mark" data-status="${escHtml(m.status)}" style="left:${(secs(m.at) / end * 100).toFixed(1)}%"
      title="${escHtml(`${m.at} · ${m.label} (${(DRILL_STATUS[m.status] || ["?"])[0].toLowerCase()})`)}"></span>`).join("");
  const missed = moves.filter((m) => m.status === "missed").map((m) => `<span class="dm-missed">${escHtml(m.label)}</span>`).join("");
  const list = moves.map((m) => {
    const [word, st] = DRILL_STATUS[m.status] || ["Noted", "not_reached"];
    return `<li data-status="${st}"><span class="req-chip">${word}</span><div><p class="req-title">${escHtml(m.label)}${m.at ? ` <time>${escHtml(m.at)}</time>` : ""}</p>
      ${m.note ? `<p class="req-note">${inlineMd(m.note)}</p>` : ""}</div></li>`;
  }).join("");
  const e = sum.edges;
  const edges = e && Array.isArray(e.called_for) && e.called_for.length ? `<div class="core report-card"><h3>Edge cases</h3>
      <p class="dm-edges-lede">You raised ${(e.raised || []).length} of ${e.called_for.length}.</p>
      <div class="dm-chips">${e.called_for.map((k) => `<span class="dm-chip" data-hit="${(e.raised || []).includes(k)}">${icon((e.raised || []).includes(k) ? "check" : "x")}${escHtml(k)}</span>`).join("")}</div></div>` : "";
  return `<section class="report-hero drill-hero">
      <div><p class="eyebrow">${kind} drill${sum.topic ? ` · ${escHtml(sum.topic)}` : ""}</p>
        <h1 class="verdict-word" data-tone="${tone}">${n} of ${of}</h1>
        <p class="verdict-why">moves made</p></div>
      <div class="core scores-card dm-map"><h3>When each move happened</h3>
        <div class="dm-track">${marks}<span class="dm-tick" style="left:${(5 * 60 / end * 100).toFixed(1)}%"></span></div>
        <div class="dm-axis"><span>0:00</span><span>${fmt(end)}</span></div>
        ${missed ? `<div class="dm-missed-row"><span class="eyebrow">Missed</span>${missed}</div>` : ""}</div>
    </section>
    ${sum.fix_first ? `<div class="fix-first"><div class="fix-first-inner"><p class="eyebrow">Fix this first</p><p>${inlineMd(sum.fix_first)}</p></div></div>` : ""}
    <div class="report-grid"><div class="report-col"><div class="core report-card"><h3>The moves</h3><ol class="req-list compact">${list}</ol></div></div>
      <div class="report-col">${edges}${sum.went_well ? `<div class="core report-card"><h3>What went well</h3><p>${inlineMd(sum.went_well)}</p></div>` : ""}
        <div class="core report-card"><h3>Another drill</h3><p>Each one draws a new problem. <a href="#/protocol">Open Protocol</a></p></div></div></div>`;
}
// A retake's "Since last time": each bullet starts with Fixed or Repeated, which becomes its chip.
function sinceHtml(lines) {
  const items = lines.map((l) => l.match(/^\s*(?:[-*]|\d+\.) (.*)/)).filter(Boolean).map((m) => m[1]);
  if (!items.length) return blockHtml(lines);
  return `<ol class="req-list compact">${items.map((t) => {
    const k = t.replace(/\*\*/g, "").match(/^(Fixed|Repeated|Partly|Not shown)\b[:.,\s—–-]*/i);
    const status = !k ? "not_reached" : /^fixed/i.test(k[1]) ? "met" : /^repeated/i.test(k[1]) ? "missed" : /^partly/i.test(k[1]) ? "partly" : "not_reached";
    const text = k ? t.replace(/\*\*/g, "").slice(k[0].length) : t;
    return `<li data-status="${status}"><span class="req-chip">${k ? escHtml(capitalize(k[1].toLowerCase())) : "Noted"}</span><div><p class="req-note">${inlineMd(text)}</p></div></li>`;
  }).join("")}</ol>`;
}
// Bullets become a list, anything else paragraphs.
function blockHtml(lines) {
  const items = lines.map((l) => l.match(/^\s*(?:[-*]|\d+\.) (.*)/)).filter(Boolean);
  if (items.length) return `<ul>${items.map((m) => `<li>${inlineMd(m[1])}</li>`).join("")}</ul>`;
  return lines.filter((l) => l.trim()).map((l) => `<p>${inlineMd(l.trim())}</p>`).join("");
}
// "- 04:12 the key insight" or "- [04:12] ..." or "- **04:12** ..." as a timeline; untimed bullets keep their text.
// A span ("[5:31–6:33]") shows its start; its end is dropped, or it would lead the text as "6:33] ...".
function timelineHtml(lines) {
  const items = lines.map((l) => l.match(/^\s*(?:[-*]|\d+\.) (.*)/)).filter(Boolean).map((m) => {
    const t = m[1].replace(/^\*\*([^*]+)\*\*/, "$1").match(/^\[?(\d{1,2}:\d{2}(?::\d{2})?)(?:\s*[—–-]\s*\d{1,2}:\d{2}(?::\d{2})?)?\]?\s*[—–:-]?\s*(.*)$/);
    return t ? { time: t[1], text: t[2] } : { time: "", text: m[1] };
  });
  if (!items.length) return blockHtml(lines);
  return `<ol class="timeline">${items.map((i) => `<li><time>${escHtml(i.time)}</time><span class="ev">${inlineMd(i.text)}</span></li>`).join("")}</ol>`;
}
// "Coding: 3. note" or "Coding (3/4): note". The colon form wins, splitting at the first colon (a rubric name like
// "correctness (effects, async, edge states)" has parentheses of its own). The parenthesized form's name can't hold
// a parenthesis, or the "(1)" in a note's "O(1)" would read as the score.
function parseScore(s) {
  const t = s.replace(/\*\*/g, "");
  const m = t.match(/^([^:]{2,64}?)\s*[:—–]\s*([1-4](?:\.[05])?)(?:\s*(?:\/|out of|of)\s*4(?:\.0)?)?(?![\d.]*\d)\s*[.,;:—–-]?\s*(.*)$/)
    || t.match(/^([^:()]{2,48}?)\s*\(\s*([1-4](?:\.[05])?)\s*(?:\/\s*4)?\s*\)\s*[:.,;—–-]?\s*(.*)$/);
  return m && +m[2] <= 4 ? { name: m[1].trim(), n: +m[2], note: capitalize(m[3]) } : null;
}
// Plain markdown, for a scorecard whose shape the report doesn't recognize (a scoring failure, say).
function mdToHtml(md) {
  const out = [];
  let list = false, inCode = false, code = [];
  for (const line of md.split("\n")) {
    if (line.startsWith("```")) { if (inCode) { out.push(`<pre>${escHtml(code.join("\n"))}</pre>`); code = []; } inCode = !inCode; continue; }
    if (inCode) { code.push(line); continue; }
    const li = line.match(/^\s*(?:[-*]|\d+\.) (.*)/);
    if (li) { if (!list) { out.push("<ul>"); list = true; } out.push(`<li>${inlineMd(li[1])}</li>`); continue; }
    if (list) { out.push("</ul>"); list = false; }
    const h = line.match(/^(#{1,3}) (.*)/) || line.match(/^\*\*([^*]+?):?\*\*:?\s*$/);
    if (h) out.push(`<h3>${inlineMd(h[2] || h[1])}</h3>`);
    else if (line.trim()) out.push(`<p>${inlineMd(line)}</p>`);
  }
  if (list) out.push("</ul>");
  return out.join("\n");
}

initSetup();
