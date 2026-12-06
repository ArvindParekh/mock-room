// Scoring a round takes two to four minutes, and it runs on the server (server.py score_later), so the user doesn't have to
// sit on the wait. The rounds being scored are remembered in this browser (a jump to another view reloads a used
// room page, and a reload must not forget them); each is asked after every few seconds, a pill in the nav shows the
// clock, and when the scorecard is in the user is told wherever they are in the app, and by the system if the tab is hidden.
const SCORE_POLL_MS = 4000;
const SCORE_FORGET_MS = 30 * 60 * 1000;  // past this a round isn't being scored any more, whatever happened to it
const scoreWatch = { timer: null, clock: null, began: 0, first: null };

const watchedScores = () => store.get("scoring", []).filter((r) => r && r.id && Date.now() - (r.since || 0) < SCORE_FORGET_MS);
function watchScore(r) {
  store.set("scoring", [...watchedScores().filter((x) => x.id !== r.id), { ...r, since: Date.now() }]);
  pollScores();
}
function unwatchScore(id) { store.set("scoring", watchedScores().filter((x) => x.id !== id)); }

function initScoreWatch() {
  $("scoring-browse").onclick = async () => {
    // Telling them from another tab takes the browser's permission, and asking for it takes a click: this one.
    if ("Notification" in window && Notification.permission === "default") await Notification.requestPermission().catch(() => {});
    location.hash = "#/today";
  };
  pollScores();
}

async function pollScores() {
  // One pass at a time: two at once could both see a scorecard come in and tell them twice.
  if (scoreWatch.busy) { scoreWatch.again = true; return; }
  scoreWatch.busy = true;
  try { await pollOnce(); } finally { scoreWatch.busy = false; }
  if (scoreWatch.again) { scoreWatch.again = false; pollScores(); }
}
async function pollOnce() {
  clearTimeout(scoreWatch.timer);
  const list = watchedScores();
  store.set("scoring", list);
  // Mid-round, nothing interrupts them; what came in waits for the round to end.
  const inRound = st.sid && !st.ended;
  let first = null;
  for (const r of list) {
    // Only "no such round" (a 400) means it's gone; a server error or a restart means ask again next time.
    const j = await post("/api/session", { id: r.id }).then((res) => (res.ok ? res.json() : res.status === 400 ? { gone: true } : null)).catch(() => null);
    if (!j) continue;  // the room is restarting; ask again next time
    if (j.gone) { unwatchScore(r.id); continue; }
    if (j.scoring) { first = first || { ...r, secs: j.scoring_for || 0 }; continue; }
    if (inRound) continue;
    unwatchScore(r.id);
    scoreArrived(r, j);
  }
  drawScoringPill(first);
  if (watchedScores().length) scoreWatch.timer = setTimeout(pollScores, SCORE_POLL_MS);
}

// "Scoring · 1:42" in the nav, back to the wait (and the report, once it's in).
function drawScoringPill(r) {
  const pill = $("nav-scoring");
  clearInterval(scoreWatch.clock);
  pill.hidden = !r;
  if (!r) return;
  pill.href = `#/round/${r.id}`;
  pill.title = `Scoring your ${modeTitle(r.mode)} round`;
  const began = Date.now() - r.secs * 1000;
  const tick = () => { pill.querySelector(".nav-scoring-time").textContent = fmt((Date.now() - began) / 1000); };
  tick();
  scoreWatch.clock = setInterval(tick, 1000);
}

function scoreArrived(r, j) {
  // On that round's own page the report shows itself (awaitScore); there's nothing to tell.
  if (location.hash === `#/round/${r.id}` && !$("results").hidden) return;
  const round = modeTitle(r.mode) + (r.company ? `, ${capitalize(r.company)}` : "");
  const text = j.scored && j.drill ? `${j.drill_name}: ${j.drill_score ? `${j.drill_score[0]} of ${j.drill_score[1]} moves` : "graded"}.`
    : j.scored ? `${round} round: ${j.verdict}.`
    : `Scoring failed for your ${round} round.`;
  announce(text, { tone: j.scored ? "done" : "error", action: { label: j.scored ? "Open scorecard" : "Open round", href: `#/round/${r.id}` } });
  if (document.hidden && "Notification" in window && Notification.permission === "granted") {
    const n = new Notification(j.scored ? "Scorecard ready" : "Scoring failed", { body: text, icon: "/icon.svg", tag: r.id });
    n.onclick = () => { window.focus(); location.hash = `#/round/${r.id}`; n.close(); };
  }
  // A list on screen that still says "Scoring" for this round gets the verdict.
  if (!$("history").hidden) renderHistory();
  if (!$("home").hidden) renderHomeData();
}

// A notice anywhere in the app (the room's own notices live in the room), with one action. It stays until the user acts
// on it or dismisses it: it's news the user was waiting for.
function announce(message, { tone = "done", action } = {}) {
  const host = $("app-notices");
  const n = document.createElement("div");
  n.className = "notice"; n.dataset.tone = tone; n.setAttribute("role", "status");
  n.innerHTML = `${icon(tone === "error" ? "warn" : "check", "notice-icon")}<div class="notice-body"><p></p>`
    + (action ? `<a class="pill pill-small pill-white notice-action"></a>` : "") + `</div>`
    + `<button class="notice-close" aria-label="Dismiss">${icon("x")}</button>`;
  n.querySelector("p").textContent = message;
  const close = () => { n.classList.add("leaving"); setTimeout(() => n.remove(), 180); };
  n.querySelector(".notice-close").onclick = close;
  if (action) {
    const a = n.querySelector(".notice-action");
    a.textContent = action.label; a.href = action.href;
    a.addEventListener("click", close);
  }
  host.prepend(n);
  while (host.children.length > 3) host.lastChild.remove();
}
