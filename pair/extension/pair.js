// Pair on LeetCode and NeetCode: watches the user practice and helps only when asked, or when they're plainly stuck, then
// gets out of the way. bridge.js (inside the page) reports their code, edits and run results; background.js carries
// requests to the Mock Room server, which answers on their Claude subscription (mockroom/pair.py).
(() => {
  if (window.__pairContent) return;
  window.__pairContent = true;
  // NeetCode is where the user does the problems LeetCode keeps behind its paywall. Same editor (Monaco), its own page.
  const SITE = location.hostname === "neetcode.io" ? "neetcode" : "leetcode";

  // How eager Pair is to speak up uninvited. Times in seconds; "overtime" is minutes past the difficulty's target.
  const LEVELS = {
    quiet: null,
    gentle: { idle: 240, fails: 3, overtime: 10, cooldown: 300, max: 3, errors: true },
    eager: { idle: 120, fails: 2, overtime: 0, cooldown: 150, max: 6, errors: true },
  };
  const TARGET = { Easy: 20, Medium: 35, Hard: 50 };  // the same timers /prep sets
  // A question written into the code as a comment, addressed to Pair: "# @pair how do I sort by the second item".
  // Anywhere a comment can start (after code too), in #, //, -- or /* */ comments. "??" is the older spelling.
  const TRIGGER = /(?:^|\s)(?:#|\/\/|--|\/\*)\s*(?:@pair\b[:,]?|\?\?)\s*(\S.{2,}?)\s*(?:\*\/)?\s*$/i;
  const ERRORS = /error/i;
  // testScale (set only by the end-to-end test) shrinks every wait, so a test needn't sit through four idle minutes.
  const settings = { port: 8765, proactive: "gentle", inline: true, testScale: 1 };
  const secs = (n) => n * (settings.testScale || 1);

  // One problem's state. gen changes on every reset, so work started for one problem (an answer still streaming, a
  // session still opening) can tell it's stale when it finishes after the user has moved to the next.
  const S = { gen: 0 };
  function reset(slug) {
    clearTimeout(S.inlineTimer); clearTimeout(S.hideTimer);
    Object.assign(S, {
      gen: S.gen + 1, opening: null,
      slug, lcSlug: null, info: null, sid: null, context: null, online: null, signedIn: null,
      code: "", lang: "", cursorLine: 0, baseline: null, lastEditAt: 0, lastActivityAt: Date.now(), idle: 0,
      runs: 0, fails: 0, lastRun: null, lastRunAt: 0, failNudgeAt: 0, overtimeNudged: false,
      started: Date.now(), stoppedAt: 0, hints: 0, level: 0, proactive: 0, lastProactiveAt: 0, explained: "",
      // active: seconds the user was actually at it (the clock above counts every second the attempt is open, a night
      // with the tab left open included; this stops 5 minutes after their last key, click or scroll on the page).
      active: 0, lastTouchAt: Date.now(),
      answering: false, answerDoneAt: 0, lastAnswer: null, accepted: null, logged: null,
      inlineAsked: new Set(), inlineTimer: null, hideTimer: null, queue: [],
    });
  }

  // ---------- the server, through background.js ----------
  let port = null, nextId = 1;
  const pending = new Map();
  function connect() {
    port = chrome.runtime.connect({ name: "pair" });
    port.onMessage.addListener((m) => {
      const p = pending.get(m.id);
      if (!p) return;
      if (p.stream) {
        p.onEvent(m.event);
        if (m.event.kind === "done") { pending.delete(m.id); p.resolve(); }
      } else { pending.delete(m.id); p.resolve(m); }
    });
    port.onDisconnect.addListener(() => {
      port = null;  // the service worker slept; pending calls end as offline, the next call reconnects
      for (const [id, p] of pending) {
        pending.delete(id);
        if (p.stream) { p.onEvent({ kind: "error", text: "Lost the connection. Ask again." }); p.resolve(); }
        else p.resolve({ ok: false, status: 0, offline: true });
      }
    });
  }
  function send(msg) {
    if (!port) connect();
    try { port.postMessage(msg); } catch (_) { connect(); port.postMessage(msg); }
  }
  const call = (path, body) => new Promise((resolve) => { const id = nextId++; pending.set(id, { resolve }); send({ id, type: "json", path, body }); });
  const streamCall = (path, body, onEvent) => new Promise((resolve) => {
    const id = nextId++; pending.set(id, { resolve, onEvent, stream: true }); send({ id, type: "stream", path, body });
  });

  // ---------- the page ----------
  const toBridge = (msg) => window.postMessage({ src: "pair-content", ...msg }, location.origin);
  const codeWaiters = new Map();
  function getCode() {
    return new Promise((resolve) => {
      const id = nextId++;
      codeWaiters.set(id, resolve);
      toBridge({ type: "get", id });
      setTimeout(() => { if (codeWaiters.delete(id)) resolve({ code: S.code, lang: S.lang }); }, 400);
    });
  }
  // A request to the page side that answers back (taking a question out of their code, putting it back).
  function bridgeCall(msg, wait = 800) {
    return new Promise((resolve) => {
      const id = nextId++;
      codeWaiters.set(id, resolve);
      toBridge({ ...msg, id });
      setTimeout(() => { if (codeWaiters.delete(id)) resolve({ ok: false, why: "no answer" }); }, wait);
    });
  }
  window.addEventListener("message", (e) => {
    if (e.source !== window || !e.data || e.data.src !== "pair-bridge") return;
    const d = e.data;
    if (d.reply != null && codeWaiters.has(d.reply)) { const r = codeWaiters.get(d.reply); codeWaiters.delete(d.reply); r(d); }
    if (d.type === "editor" || d.type === "code") take(d, false);
    if (d.type === "edit") take(d, true);
    if (d.type === "result") onResult(d.result);
  });

  // NeetCode's own details of the problem on screen, which bridge.js keeps as the page loads them. The page may
  // still be loading them when Pair asks, so it waits (briefly) for them to arrive.
  async function neetMeta(slug) {
    for (let i = 0; i < 16; i++) {
      const r = await bridgeCall({ type: "meta", slug });
      if (r && r.meta) return r.meta;
      await new Promise((res) => setTimeout(res, 500));
    }
    return null;
  }
  // Its statement is Markdown with NeetCode's extras folded in as <details> blocks: the hints (Pair's ladder, kept
  // apart as LeetCode's are), the complexity to aim for (a hint too), topics and company tags (dropped).
  function neetStatement(md) {
    const hints = [];
    const statement = String(md || "").replace(/<details[^>]*>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/g, (_, title, body) => {
      const text = body.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
      if (/^\s*(hint|recommended)/i.test(title) && text) hints.push(/^\s*recommended/i.test(title) ? "Aim for: " + text : text);
      return "";
    }).replace(/(\s*<br>\s*)+$/g, "").replace(/(<br>\s*){2,}/g, "<br>").trim();
    return { statement, hints };
  }

  function take(d, edited) {
    if (typeof d.code !== "string") return;
    if (S.baseline == null || d.lang !== S.lang) S.baseline = edited ? S.baseline ?? "" : d.code;  // the starter template
    S.code = d.code; S.lang = d.lang || S.lang;
    if (d.line) S.cursorLine = d.line;
    if (!edited) return;
    if (S.stoppedAt && d.typed) newAttempt();  // their own typing, not the page restoring their draft
    S.lastEditAt = S.lastActivityAt = Date.now(); S.idle = 0;
    scanInline();
    // The user's back to typing: an answer the user has read gets out of the way. Questions the user's still writing don't.
    if (ui.isOpen() && !S.answering && !ui.composerBusy() && !ui.sticky() && Date.now() - S.answerDoneAt > 2500) {
      clearTimeout(S.hideTimer);
      S.hideTimer = setTimeout(() => { if (Date.now() - S.lastEditAt < 4000 && !ui.composerBusy()) ui.close(true); }, 1500);
    }
  }
  const started = () => S.baseline != null && Math.abs(S.code.length - S.baseline.length) + (S.code !== S.baseline ? 1 : 0) > 24;
  const minutes = () => Math.max(0, Math.round(((S.stoppedAt || Date.now()) - S.started) / 60000));

  async function problemInfo(slug) {
    if (SITE === "neetcode") {
      const m = await neetMeta(slug);
      const page = document.querySelector(".question-tab, app-article")?.innerHTML || "";
      if (!m) {
        return { slug, site: SITE, title: (document.querySelector("h1")?.textContent || document.title.replace(/ - NeetCode$/, "")).trim(),
                 difficulty: (document.body.innerText.match(/\b(Easy|Medium|Hard)\b/) || [])[1] || "", statement: page, tags: [], hints: [] };
      }
      // Never the article: it's NeetCode's written solution, and Pair's hints are rationed.
      const { statement, hints } = neetStatement(m.description);
      return { slug, site: SITE, title: m.name || slug, difficulty: m.difficulty || "", statement: statement || page,
               tags: (m.topics || []).map(String), hints };
    }
    const query = `query pair($titleSlug: String!) { question(titleSlug: $titleSlug) {
      questionFrontendId title titleSlug difficulty content isPaidOnly topicTags { name } hints } }`;
    try {
      const r = await fetch("/graphql/", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, variables: { titleSlug: slug } }), credentials: "include" });
      const q = (await r.json()).data.question;
      // Premium problems come back without content unless the user has premium; the page's own text is the fallback.
      const statement = q.content || document.querySelector('[data-track-load="description_content"]')?.innerHTML || "";
      return { slug, title: `${q.questionFrontendId}. ${q.title}`, difficulty: q.difficulty, statement,
               tags: (q.topicTags || []).map((t) => t.name), hints: q.hints || [] };
    } catch (_) {
      return { slug, title: document.title.replace(/ - LeetCode$/, ""), difficulty: "",
               statement: document.querySelector('[data-track-load="description_content"]')?.innerHTML || "", tags: [], hints: [] };
    }
  }

  // At most one open in flight per problem: the page opening and an early Alt+K share it.
  function ensureSession() {
    if (S.sid) return Promise.resolve(true);
    if (!S.opening) {
      const gen = S.gen;
      S.opening = (async () => {
        const info = S.info || await problemInfo(S.slug);
        if (gen !== S.gen) return false;
        S.info = info;
        const r = await call("/api/pair/open", { ...info, site: SITE, started: S.started });
        if (gen !== S.gen) return false;  // the user moved on while it opened; this session belongs to the old problem
        S.opening = null;
        S.online = !r.offline;
        if (!r.ok) { ui.state(r.offline ? "off" : "idle"); return false; }
        S.sid = r.data.sid; S.context = r.data; S.signedIn = r.data.signed_in;
        S.lcSlug = r.data.slug || S.slug;  // on NeetCode, the LeetCode slug the bank maps it to
        S.hints = r.data.hints || 0; S.level = r.data.level || 0;
        ui.state(S.signedIn === false ? "off" : "idle");
        ui.meta();
        return true;
      })();
    }
    return S.opening;
  }

  // ---------- asking ----------
  let queueSeq = 0;
  async function ask(kind, question = "", how = {}) {
    // Questions asked while an answer is still coming aren't lost: they wait in order, shown at once under the
    // answer the user's reading (so asking never looks like nothing happened), and each is answered in its place.
    if (S.answering) {
      if (!how.auto) { const q = [kind, question, { ...how, queued: true, qid: ++queueSeq }]; S.queue.push(q); ui.queued(...q); }
      return;
    }
    // Claimed before the first await, so an error explanation, a ?? scan and a nudge can't start a second one.
    S.answering = true;
    const gen = S.gen;
    try {
      await answer(kind, question, how, gen);
    } catch (e) {
      // Whatever threw, Pair must not stay "busy": every later question would wait behind this one forever, unseen.
      // The usual cause is the extension being reloaded or updated under an open tab, which cuts this page off.
      if (gen !== S.gen) return;
      S.answering = false; S.opening = null; S.queue = []; ui.dropQueued();
      ui.state("idle");
      ui.error(chrome.runtime?.id ? `Pair hit an error: ${e && e.message || e}` : "Pair was updated. Reload this tab to use it again.");
    }
  }
  async function answer(kind, question, how, gen) {
    const current = () => gen === S.gen;
    ui.open({ kind, question, how });
    if (!(await ensureSession())) { if (current()) { S.answering = false; S.queue = []; ui.offline(); } return; }
    if (!current()) return;
    if (S.signedIn === false) { S.answering = false; S.queue = []; ui.signedOut(); return; }
    const snap = await getCode();
    if (!current()) return;
    S.lastActivityAt = Date.now(); S.idle = 0;
    ui.state("thinking"); ui.answer("", true);
    let text = "", meta = null, error = null;
    const body = () => ({ sid: S.sid, kind, question, line: how.line || 0, code: snap.code, lang: snap.lang, minutes: minutes(), runs: S.runs, run: S.lastRun });
    const onEvent = (ev) => {
      if (!current()) return;  // an answer for the problem the user just left
      if (ev.kind === "text") { text += ev.text; ui.state("speaking"); ui.tool(false); ui.answer(text, true); }
      else if (ev.kind === "status") { ui.state("thinking"); ui.tool(true); ui.answer(text, true); }
      else if (ev.kind === "meta") meta = ev;
      else if (ev.kind === "error") error = ev;
    };
    await streamCall("/api/pair/ask", body(), onEvent);
    if (current() && error && error.status === 404) {  // the server restarted, or reaped this problem: reopen once
      error = null; S.sid = null;
      if (await ensureSession() && current()) await streamCall("/api/pair/ask", body(), onEvent);
    }
    if (!current()) return;
    S.answering = false; S.answerDoneAt = Date.now();
    if (error) {
      S.queue = []; ui.dropQueued();  // whatever broke this one would break the next too
      ui.state(error.offline ? "off" : "idle");
      if (error.offline) { S.sid = null; ui.offline(); } else ui.error(error.text);
      return;
    }
    if (meta) { S.hints = meta.hints; S.level = meta.level; }
    S.lastAnswer = { kind, question, text, takeaway: meta && meta.takeaway, how };
    ui.answer(text, false);
    if (meta && meta.takeaway) ui.takeaway(meta.takeaway);
    if (how.line) inlineAnswered(question, how);
    ui.chips(); ui.meta();
    ui.state(S.accepted ? "success" : "idle");
    if (!ui.isOpen()) ui.unread(true);
    if (S.queue.length) ask(...S.queue.shift());
  }

  // Answered: the question comes out of their code by itself (a "# @pair" line left in is noise in every later
  // snapshot, and in Python a stray "//" one is a syntax error). The panel offers to put it back; Vim's u undoes it
  // too. If it can't come out now (the user's writing on that line, or has changed it), the panel offers to take it out.
  async function inlineAnswered(question, how) {
    const gen = S.gen;
    const mode = vimMode();
    const writing = mode ? /INSERT|REPLACE/.test(mode) : Date.now() - S.lastEditAt < 3000;
    const r = await bridgeCall({ type: "removeQuestion", line: how.line, text: how.text, keep: how.keep, writing });
    if (gen !== S.gen) return;
    if (r.ok) ui.inlineRemoved(how, r.line, async () => {
      S.inlineAsked.add(question);  // back in the code, but already answered: not asked again
      return (await bridgeCall({ type: "restoreQuestion", line: r.line, text: how.text, keep: how.keep })).ok;
    });
    else ui.inlineKept(how, async () => {
      const again = await bridgeCall({ type: "removeQuestion", line: how.line, text: how.text, keep: how.keep });
      if (again.ok) toBridge({ type: "focus" });
      return again.ok;
    });
  }

  // Proactive help: only when the user's on the page, never twice in a row, never more than a few times a problem.
  function nudge(reason, question) {
    const cfg = LEVELS[settings.proactive];
    if (!cfg || S.answering || ui.isOpen() || S.accepted) return;
    if (S.proactive >= cfg.max || Date.now() - S.lastProactiveAt < secs(cfg.cooldown) * 1000) return;
    S.proactive++; S.lastProactiveAt = Date.now();
    ask("stuck", question, { auto: reason });
  }

  function onResult(r) {
    S.runs++; S.lastRun = r; S.lastRunAt = S.lastActivityAt = Date.now(); S.idle = 0;
    if (r.kind === "submit") keepSubmission(r);
    if (r.accepted) {
      S.accepted = r; S.fails = 0; S.failNudgeAt = 0;
      stopClock();
      ui.state("success");
      ui.logCard();
      return;
    }
    if (r.status === "Accepted") { S.fails = 0; S.failNudgeAt = 0; ui.chips(); return; }  // a Run whose samples all pass
    S.fails++;
    ui.chips();
    const cfg = LEVELS[settings.proactive];
    // A compile or runtime error is usually syntax or an API, exactly what the user doesn't want to Google: explain it,
    // once per distinct error.
    if (cfg && cfg.errors && r.error && ERRORS.test(r.status) && r.error !== S.explained && !S.answering && !ui.isOpen()) {
      S.explained = r.error;
      ask("error", "", { auto: "error" });
    }
  }

  // ---------- the attempt's clock ----------
  // One attempt runs from opening the problem (or their first keystroke after the last accepted submission) to an
  // accepted submission. Accepted, the clock stops there and stays stopped, a reload included, so a tab left open
  // doesn't keep counting. Typing again starts the next attempt: a new clock from zero, and with it a fresh Pair
  // session (the server treats a new start time as a new attempt: its own hints and conversation). A submission that
  // isn't accepted is part of the attempt, and the clock runs on.
  const clockKey = () => "pairStart:" + S.slug;
  function stopClock() {
    if (S.stoppedAt) return;
    S.stoppedAt = Date.now();
    chrome.storage.local.set({ [clockKey()]: { started: S.started, stopped: S.stoppedAt, active: S.active } });
    ui.meta();
  }
  function newAttempt() {
    S.started = Date.now(); S.stoppedAt = 0;
    chrome.storage.local.set({ [clockKey()]: { started: S.started } });
    // The finished attempt's verdict, counters and session go; a card for it still on screen keeps what it needs.
    Object.assign(S, { active: 0, accepted: null, runs: 0, fails: 0, lastRun: null, failNudgeAt: 0, overtimeNudged: false,
                       proactive: 0, explained: "", hints: 0, level: 0, sid: null, opening: null });
    ui.state("idle"); ui.meta();
  }
  // Saved clocks: a start time (older versions saved just the number), and the stop once accepted.
  function readClock(saved) {
    const c = typeof saved === "number" ? { started: saved } : saved && typeof saved === "object" ? saved : null;
    if (!c || !c.started) return null;
    // An attempt left unfinished for more than 12 hours starts over; a finished one stays as it ended until the user types.
    if (!c.stopped && Date.now() - c.started > 12 * 3600 * 1000) return null;
    return c;
  }

  // ---------- their past code (mockroom/solutions.py; Pair's my_solutions tool reads it) ----------
  // Each Submit, with the code as it was when the verdict came: one record per submission (LeetCode's id when there
  // is one, so the same submission imported later isn't kept twice).
  async function keepSubmission(r) {
    const gen = S.gen;
    const snap = await getCode();
    if (gen !== S.gen || !snap.code || !snap.code.trim()) return;
    const lang = SITE === "leetcode" && snap.lang === "python" ? "python3" : snap.lang;  // as LeetCode names it
    call("/api/pair/solutions", { records: [{ site: SITE, id: r.id || null, slug: S.lcSlug || S.slug,
      title: (S.info && S.info.title) || S.slug, lang, status: r.status, at: Math.floor(Date.now() / 1000), code: snap.code, source: "submit" }] });
  }

  // Their LeetCode history, imported from this tab: the same requests LeetCode's own Submissions page makes, with their
  // own session, read-only. The first time it reads all of it; after that only what's newer than the last import, at
  // most every 20 minutes. LeetCode's list of all their submissions (submissionList) can come back empty, so when it
  // does, the import asks problem by problem (questionSubmissionList, what a problem's Submissions tab uses): the
  // first time every problem in their bank, their log and what's already kept; after that the ones LeetCode lists among
  // their recent accepted submissions, and the one on screen. Code is fetched for what Pair would show: per problem, the
  // newest accepted submission in each language, and the newest attempt if it wasn't accepted. Oldest first, so an
  // import cut short (the tab closed) picks up where it stopped. Paced, and backing off if LeetCode says too many.
  const LC_SYNC_EVERY = 20 * 60 * 1000;
  const LC_SUBMISSIONS = `query pairSubs($offset: Int!, $limit: Int!) { submissionList(offset: $offset, limit: $limit) {
    hasNext submissions { id title titleSlug lang statusDisplay timestamp } } }`;
  const LC_DETAIL = `query pairSub($id: Int!) { submissionDetails(submissionId: $id) { code lang { name } } }`;
  const LC_PROBLEM = `query pairProblemSubs($offset: Int!, $limit: Int!, $slug: String!) { questionSubmissionList(offset: $offset,
    limit: $limit, questionSlug: $slug) { hasNext submissions { id title titleSlug lang statusDisplay timestamp } } }`;
  const LC_RECENT = `query pairRecent($username: String!) { recentAcSubmissionList(username: $username, limit: 20) { titleSlug timestamp } }`;
  // Pages of one list, newest first, up to the last import (since): [submissions newer than it].
  async function lcPages(query, vars, key, since, maxPages = 500) {
    const out = [];
    for (let offset = 0, pages = 0; pages < maxPages; pages++) {
      const page = (await lcQuery(query, { ...vars, offset, limit: 20 }))[key];
      const list = (page && page.submissions) || [];
      offset += list.length;  // by what came back, not the page size: a short page mustn't skip any
      let reached = false;
      for (const x of list) {
        const at = parseInt(x.timestamp, 10);
        if (at <= since) { reached = true; break; }
        out.push({ ...x, at });
      }
      if (reached || !page.hasNext || !list.length) break;
      await pause(300);
    }
    return out;
  }
  const pause = (ms) => new Promise((r) => setTimeout(r, ms));
  let syncing = false;
  async function lcQuery(query, variables = {}) {
    const csrf = (document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/) || [])[1] || "";
    for (let tries = 0; ; tries++) {
      const r = await fetch("/graphql/", { method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", "x-csrftoken": csrf }, body: JSON.stringify({ query, variables }) });
      if ((r.status === 429 || r.status >= 500) && tries < 3) { await pause(10000 * (tries + 1)); continue; }
      if (!r.ok) throw new Error(`LeetCode answered ${r.status}`);
      const j = await r.json();
      if (j.errors && j.errors.length) throw new Error(j.errors[0].message || "LeetCode refused the request");
      return j.data;
    }
  }
  async function syncLeetCode(force = false) {
    if (SITE !== "leetcode" || syncing) return;
    const { lcSyncAt = 0 } = await chrome.storage.local.get("lcSyncAt");
    if (!force && Date.now() - lcSyncAt < LC_SYNC_EVERY) return;
    syncing = true;
    try {
      const me = await lcQuery("query { userStatus { isSignedIn username } }");
      if (!me.userStatus || !me.userStatus.isSignedIn) return;
      const st = await call("/api/pair/solutions/state", { candidates: true });
      if (!st.ok) return;  // the Mock Room isn't running: try again next time
      const since = st.data.leetcode_latest || 0, first = !st.data.count;
      let subs = await lcPages(LC_SUBMISSIONS, {}, "submissionList", since);
      if (!subs.length) {
        let slugs;
        if (!since) slugs = st.data.candidates || [];
        else {
          const recent = (await lcQuery(LC_RECENT, { username: me.userStatus.username })).recentAcSubmissionList || [];
          slugs = recent.filter((r) => parseInt(r.timestamp, 10) > since).map((r) => r.titleSlug);
        }
        if (S.lcSlug || S.slug) slugs.push(S.lcSlug || S.slug);
        for (const slug of [...new Set(slugs)]) {
          subs.push(...await lcPages(LC_PROBLEM, { slug }, "questionSubmissionList", since, 10));
          await pause(250);
        }
        subs.sort((a, b) => b.at - a.at);
      }
      const want = [], seen = new Map();
      for (const x of subs) {  // newest first
        if (!seen.has(x.titleSlug)) {
          seen.set(x.titleSlug, new Set());
          if (x.statusDisplay !== "Accepted") want.push(x);  // the newest attempt, if it wasn't accepted
        }
        const langs = seen.get(x.titleSlug);
        if (x.statusDisplay === "Accepted" && !langs.has(x.lang)) { langs.add(x.lang); want.push(x); }
      }
      want.sort((a, b) => a.at - b.at);
      let batch = [], added = 0;
      const flush = async () => {
        if (!batch.length) return;
        const r = await call("/api/pair/solutions", { records: batch });
        if (!r.ok) throw new Error("the Mock Room didn't take them");
        added += r.data.added || 0; batch = [];
      };
      for (const x of want) {
        const d = (await lcQuery(LC_DETAIL, { id: parseInt(x.id, 10) })).submissionDetails;
        if (d && d.code) batch.push({ site: "leetcode", id: String(x.id), slug: x.titleSlug, title: x.title,
          lang: x.lang || (d.lang && d.lang.name) || "", status: x.statusDisplay, at: x.at, code: d.code, source: "import" });
        if (batch.length >= 10) await flush();
        await pause(350);
      }
      await flush();
      chrome.storage.local.set({ lcSyncAt: Date.now() });
      if (first && added) ui.toast(`Imported ${added} of your LeetCode solutions. Pair can look up your old code now.`);
    } catch (_) {
      // LeetCode changed something or the user signed out mid-way: nothing is lost, the next sync tries again.
    } finally {
      syncing = false;
    }
  }

  // ---------- active time ----------
  // Any key, click or scroll on the page (captured before LeetCode's editor can swallow it) means the user's at it. Away
  // for more than 5 minutes (a break, another tab, the night) stops the count until the user's back.
  const ACTIVE_GAP = 5 * 60 * 1000;
  for (const ev of ["keydown", "mousedown", "wheel", "mousemove"]) {
    window.addEventListener(ev, () => { S.lastTouchAt = Date.now(); }, { capture: true, passive: true });
  }
  setInterval(() => {
    if (!S.slug || S.stoppedAt || Date.now() - S.lastTouchAt > ACTIVE_GAP) return;
    S.active += 5;
    if (S.active % 30 === 0) chrome.storage.local.set({ [clockKey()]: { started: S.started, active: S.active } });
  }, 5000);
  const activeMinutes = () => Math.round(S.active / 60);

  // ---------- noticing the user's stuck ----------
  setInterval(() => {
    if (!S.slug || document.visibilityState !== "visible" || !document.hasFocus()) return;
    if (ui.isOpen() || S.answering || S.accepted) return;
    S.idle += 5;  // idle counts only while the user's on this tab: reading something else isn't being stuck
    const cfg = LEVELS[settings.proactive];
    if (!cfg || !S.sid) return;
    if (started() && S.idle >= secs(cfg.idle) && Date.now() - S.lastActivityAt >= secs(cfg.idle) * 1000) {
      return nudge("idle", `They haven't typed or run anything for ${Math.round(S.idle / 60)} minutes on this tab.`);
    }
    if (S.fails >= cfg.fails && S.failNudgeAt < S.fails && Date.now() - S.lastRunAt > secs(15) * 1000 && S.lastEditAt < S.lastRunAt) {
      S.failNudgeAt = S.fails;
      return nudge("failing", `Their last ${S.fails} runs failed (most recently: ${S.lastRun.status}${S.lastRun.passed ? `, ${S.lastRun.passed} passed` : ""}) and they haven't changed the code since.`);
    }
    const target = TARGET[S.info && S.info.difficulty];
    if (target && !S.overtimeNudged && started() && minutes() >= target + cfg.overtime) {
      S.overtimeNudged = true;
      return nudge("time", `They've been on this ${S.info.difficulty} for ${minutes()} minutes, past the ${target}-minute target.`);
    }
  }, 5000);

  // "# @pair how do I ...": asked the moment the user finishes the line (Enter, or Esc, Ctrl+C or Ctrl+[ back to Vim's
  // normal mode; see the keys below), else once the user has stopped typing: soon if the cursor has left that line, later
  // if it's still on it (the user may be thinking mid-sentence). In Vim's insert mode the line the user's on is never asked on a
  // pause: leaving insert mode is how the user says it's finished, and a pause to think would send half a question, with
  // the whole one stuck behind its answer. A question Pair is too busy for waits in its queue.
  const ASK_AWAY = 2500, ASK_ON_LINE = 6000;
  function scanInline(now = false, wait = now ? 60 : ASK_AWAY) {
    clearTimeout(S.inlineTimer);
    if (!settings.inline) return;
    const gen = S.gen;
    S.inlineTimer = setTimeout(async () => {
      if (now) await getCode();  // the latest text, not the last debounced edit
      if (gen !== S.gen) return;
      const idleFor = Date.now() - S.lastEditAt, lines = S.code.split("\n"), present = new Set(), due = [];
      const writing = !now && /INSERT|REPLACE/.test(vimMode());
      let next = Infinity;  // ms until the next question would be due
      lines.forEach((l, i) => {
        const m = l.match(TRIGGER);
        if (!m) return;
        const q = m[1].trim();
        present.add(q);
        if (S.inlineAsked.has(q)) return;
        const onLine = S.cursorLine === i + 1;
        // What stays on the line once the question is answered and taken out: any code before the comment.
        const d = { q, line: i + 1, text: l, keep: l.slice(0, m.index).replace(/\s+$/, "") };
        if (now) return void due.push(d);
        if (onLine && writing) return;  // still being written; Esc, Ctrl+C or Enter asks it
        const after = onLine ? ASK_ON_LINE : ASK_AWAY;
        if (idleFor >= after) due.push(d); else next = Math.min(next, after - idleFor);
      });
      // A question whose line is gone can be asked again if the user writes it again later.
      for (const q of S.inlineAsked) if (!present.has(q)) S.inlineAsked.delete(q);
      for (const d of due) { S.inlineAsked.add(d.q); ask("ask", d.q, { line: d.line, text: d.text, keep: d.keep }); }
      // A question not due yet: look again exactly when it will be.
      if (next < Infinity) scanInline(false, next + 50);
    }, wait);
  }

  // ---------- the view ----------
  const ICON = {
    x: '<svg viewBox="0 0 24 24"><path d="M18 6L6 18M6 6L18 18"/></svg>',
    send: '<svg viewBox="0 0 24 24"><path d="M19 12L12 5L5 12M12 5V19"/></svg>',
    clock: '<svg viewBox="0 0 24 24"><path d="M12 6V12L16 14M22 12C22 17.52 17.52 22 12 22C6.48 22 2 17.52 2 12C2 6.48 6.48 2 12 2C17.52 2 22 6.48 22 12Z"/></svg>',
    wide: '<svg viewBox="0 0 24 24"><path d="M16 12H22M19 9L22 12L19 15M8 12H2M5 15L2 12L5 9M12 2V4M12 8V10M12 14V16M12 20V22"/></svg>',
    narrow: '<svg viewBox="0 0 24 24"><path d="M2 12h6M5 9l3 3-3 3M22 12h-6M19 9l-3 3 3 3M12 2v2M12 8v2M12 14v2M12 20v2"/></svg>',
    copy: '<svg viewBox="0 0 24 24"><path d="M4 16C2.9 16 2 15.1 2 14V4C2 2.9 2.9 2 4 2H14C15.1 2 16 2.9 16 4M10 8H20C21.1 8 22 8.9 22 10V20C22 21.1 21.1 22 20 22H10C8.9 22 8 21.1 8 20V10C8 8.9 8.9 8 10 8Z"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="M20 6L9 17L4 12"/></svg>',
    saved: '<svg viewBox="0 0 24 24"><path d="M17 3C17.53 3 18.04 3.21 18.41 3.59C18.79 3.96 19 4.47 19 5V20C19 20.18 18.95 20.35 18.87 20.5C18.78 20.65 18.65 20.78 18.5 20.86C18.35 20.95 18.18 21 18 21C17.83 21 17.66 20.95 17.5 20.87L12.99 18.29C12.69 18.12 12.35 18.03 12 18.03C11.65 18.03 11.31 18.12 11.01 18.29L6.5 20.87C6.34 20.95 6.17 21 6 21C5.82 21 5.65 20.95 5.5 20.86C5.35 20.78 5.22 20.65 5.13 20.5C5.05 20.35 5 20.18 5 20V5C5 4.47 5.21 3.96 5.59 3.59C5.96 3.21 6.47 3 7 3H17Z"/></svg>',
  };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // Alt on Linux and Windows, Option on a Mac: what the keycaps say.
  const ALT = /Mac/.test(navigator.platform) ? "⌥" : "Alt";
  const keys = (...ks) => ks.map((k) => `<kbd>${esc(k)}</kbd>`).join("");

  // Syntax colors for the languages the user practices in. Keywords, then names that are called (functions), then
  // capitalized names (types and classes).
  const KEYWORDS = new Set(("False None True and as assert async await break class continue def del elif else except finally for from global if " +
    "import in is lambda nonlocal not or pass raise return try while with yield match case func var const let package type struct interface map chan go defer " +
    "select range switch default fallthrough new delete this public private protected static void int long double float bool boolean char string auto " +
    "function null undefined of typeof instanceof extends implements throw throws catch final unsigned size_t using namespace template typename nil true false").split(" "));
  function highlight(code) {
    const re = /(#[^\n]*|\/\/[^\n]*|\/\*[\s\S]*?\*\/)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`[^`]*`)|\b(\d+(?:\.\d+)?)\b|\b([A-Za-z_]\w*)\b(\s*\()?/g;
    let out = "", last = 0, m;
    while ((m = re.exec(code))) {
      out += esc(code.slice(last, m.index));
      const t = esc(m[1] || m[2] || m[3] || m[4]);
      if (m[1]) out += `<span class="tok-c">${t}</span>`;
      else if (m[2]) out += `<span class="tok-s">${t}</span>`;
      else if (m[3]) out += `<span class="tok-n">${t}</span>`;
      else if (KEYWORDS.has(m[4])) out += `<span class="tok-k">${t}</span>${esc(m[5] || "")}`;
      else if (m[5]) out += `<span class="tok-b">${t}</span>${esc(m[5])}`;
      else if (/^[A-Z][a-z]/.test(m[4])) out += `<span class="tok-t">${t}</span>`;
      else out += t;
      last = re.lastIndex;
    }
    return out + esc(code.slice(last));
  }
  function inline(s) {
    return esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?=[^*\w]|$)/g, "$1<em>$2</em>")
      .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  }
  // The markdown an answer uses: paragraphs, lists, headings, quotes, tables, rules, and fenced code (an unclosed
  // fence while it streams is still code, so a half-written block never flashes as prose).
  // A line that starts something other than a paragraph: a table row, a heading, a rule, a quote, a list item.
  const special = (l) => /^\s*\|.*\|\s*$/.test(l) || /^\s*#{1,4}\s+/.test(l) || /^\s*([-*_])\1{2,}\s*$/.test(l) || /^\s*>\s?/.test(l)
    || /^\s*([-*]|\d+\.)\s+/.test(l);
  function md(text) {
    const parts = text.split("```");
    let html = "";
    parts.forEach((part, i) => {
      if (i % 2) {
        const nl = part.indexOf("\n");
        const lang = (nl >= 0 ? part.slice(0, nl) : part).trim().split(/\s/)[0];
        const code = nl >= 0 ? part.slice(nl + 1).replace(/\n$/, "") : "";
        // A drawing (draw.js): a slot filled after the HTML is in place, so a stepper keeps its step while the
        // answer goes on streaming around it. Until its fence closes it's only "Drawing".
        if (lang === "draw") {
          html += i === parts.length - 1 ? `<div class="draw drawing"><span class="shimmer">Drawing</span></div>`
            : `<div class="draw-slot" data-src="${esc(code)}"></div>`;
          return;
        }
        html += `<div class="block"><div class="block-head"><span class="lang">${esc(lang || "code")}</span>
          <button class="copy" type="button" aria-label="Copy the code" title="Copy (/copy)">${ICON.copy}<span>Copy</span></button></div>
          <pre><code>${highlight(code)}</code></pre></div>`;
        return;
      }
      for (const para of part.split(/\n{2,}/)) {
        const lines = para.split("\n").filter((l) => l.trim());
        let k = 0;
        while (k < lines.length) {
          const l = lines[k];
          if (/^\s*\|.*\|\s*$/.test(l)) {
            const rows = [];
            while (k < lines.length && /^\s*\|.*\|\s*$/.test(lines[k])) rows.push(lines[k++]);
            const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
            const rule = (r) => cells(r).every((c) => /^:?-{2,}:?$/.test(c));
            const head = rows.length > 1 && rule(rows[1]) ? cells(rows[0]) : null;
            const body = rows.filter((r, j) => !rule(r) && !(head && j === 0)).map(cells);
            html += `<div class="table-wrap"><table>${head ? `<thead><tr>${head.map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead>` : ""}`
              + `<tbody>${body.map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
            continue;
          }
          const h = l.match(/^\s*#{1,4}\s+(.*)$/);
          if (h) { html += `<h4>${inline(h[1])}</h4>`; k++; continue; }
          if (/^\s*([-*_])\1{2,}\s*$/.test(l)) { html += "<hr>"; k++; continue; }
          if (/^\s*>\s?/.test(l)) {
            const q = [];
            while (k < lines.length && /^\s*>\s?/.test(lines[k])) q.push(lines[k++].replace(/^\s*>\s?/, ""));
            html += `<blockquote>${q.map(inline).join("<br>")}</blockquote>`;
            continue;
          }
          if (/^\s*([-*]|\d+\.)\s+/.test(l)) {
            const tag = /^\s*\d+\./.test(l) ? "ol" : "ul", items = [];
            while (k < lines.length && (/^\s*([-*]|\d+\.)\s+/.test(lines[k]) || (items.length && /^\s{2,}\S/.test(lines[k])))) {
              if (/^\s*([-*]|\d+\.)\s+/.test(lines[k])) items.push(lines[k].replace(/^\s*([-*]|\d+\.)\s+/, ""));
              else items[items.length - 1] += " " + lines[k].trim();
              k++;
            }
            html += `<${tag}>${items.map((t) => `<li>${inline(t)}</li>`).join("")}</${tag}>`;
            continue;
          }
          const p = [lines[k++]];
          while (k < lines.length && !special(lines[k])) p.push(lines[k++]);
          html += `<p>${p.map(inline).join("<br>")}</p>`;
        }
      }
    });
    return html;
  }

  const ui = (() => {
    let host, root, wrap, card, body, dock, menu, chipsEl, composer, input, sendBtn, foot, hints, titleEl, timeEl, minsEl, hintsBtn, ladder, orb, tip, wideBtn;
    let open = false, mode = null, stickyCard = false, wide = false, openedAt = 0;
    let frame = 0, pendingText = null, thinkTimer = null, toolRunning = false;
    let history = [], hIndex = -1, draft = "";
    let menuItems = [], menuSel = 0;

    function mount() {
      if (host) return;
      host = document.createElement("pair-helper");
      root = host.attachShadow({ mode: "open" });
      root.innerHTML = `<style>${PAIR_CSS}</style>
        <div class="pair" data-state="idle" data-site="${SITE}">
          <section class="card" hidden role="dialog" aria-label="Pair">
            <header class="head">
              <span class="state-dot" aria-hidden="true"></span><span class="name">Pair</span><span class="title"></span>
              <span class="stat time">${ICON.clock}<span class="mins">0m</span></span>
              <button class="stat hints" type="button"><span class="ladder" aria-hidden="true"><i></i><i></i><i></i><i></i></span></button>
              <button class="icon wide" type="button" aria-label="Wider" title="Wider (/wide)">${ICON.wide}</button>
              <button class="icon close" type="button" aria-label="Close Pair" title="Close (Esc)">${ICON.x}</button>
            </header>
            <div class="body"></div>
            <div class="dock">
              <div class="menu" role="listbox" aria-label="Commands" hidden></div>
              <div class="chips"></div>
              <form class="composer"><textarea rows="1" placeholder="Ask anything, or / for commands" aria-label="Ask Pair" spellcheck="false"></textarea>
                <button class="send" type="submit" aria-label="Ask" disabled>${ICON.send}</button></form>
              <div class="keyhints"></div>
              <div class="foot"></div>
            </div>
          </section>
          <div class="tip" role="status"></div>
          <button class="orb" type="button" aria-label="Pair (${ALT}+K)"><span class="light"></span><span class="dot"></span></button>
          <span class="orb-tip">Pair ${keys(ALT, "K")}</span>
        </div>`;
      const $ = (s) => root.querySelector(s);
      wrap = $(".pair"); card = $(".card"); body = $(".body"); dock = $(".dock"); menu = $(".menu"); chipsEl = $(".chips");
      composer = $(".composer"); input = composer.querySelector("textarea"); sendBtn = $(".send"); foot = $(".foot"); hints = $(".keyhints");
      titleEl = $(".title"); timeEl = $(".time"); minsEl = $(".mins"); hintsBtn = $(".hints"); ladder = $(".ladder");
      orb = $(".orb"); tip = $(".tip"); wideBtn = $(".wide");
      document.documentElement.appendChild(host);

      $(".close").onclick = () => close(false);
      wideBtn.onclick = () => setWide(!wide);
      // The ladder is also the way up it. Not mid-answer, like the hint chip: a double click would spend two.
      hintsBtn.onclick = () => { if (!S.answering) hint(); };
      orb.addEventListener("click", () => { if (!dragged) toggle(); });
      composer.onsubmit = (e) => { e.preventDefault(); submit(); };
      input.addEventListener("input", onInput);
      input.addEventListener("keydown", onKey);
      input.addEventListener("focus", keyhints);
      input.addEventListener("blur", keyhints);
      body.addEventListener("click", (e) => {
        const b = e.target.closest(".copy");
        if (b) copyBlock(b.closest(".block"), b);
      });
      chrome.storage.local.get({ pairWide: false, pairHistory: [] }, (v) => { setWide(v.pairWide, true); history = v.pairHistory || []; });
      draggable();
      keyhints();
    }
    // The launcher can be dragged up the edge if it covers something; its spot is remembered.
    let dragged = false;
    function draggable() {
      chrome.storage.local.get({ pairOffset: 18 }, ({ pairOffset }) => { wrap.style.bottom = pairOffset + "px"; });
      orb.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        const y0 = e.clientY, b0 = parseFloat(wrap.style.bottom) || 18;
        dragged = false;
        const move = (ev) => {
          const dy = y0 - ev.clientY;
          if (Math.abs(dy) > 4) dragged = true;
          if (dragged) wrap.style.bottom = Math.max(8, Math.min(innerHeight - 60, b0 + dy)) + "px";
        };
        const up = () => {
          removeEventListener("pointermove", move); removeEventListener("pointerup", up);
          if (dragged) chrome.storage.local.set({ pairOffset: parseFloat(wrap.style.bottom) });
          setTimeout(() => { dragged = false; }, 0);
        };
        addEventListener("pointermove", move); addEventListener("pointerup", up);
      });
    }
    function setWide(on, quiet) {
      wide = !!on;
      card.classList.toggle("wide", wide);
      wideBtn.innerHTML = wide ? ICON.narrow : ICON.wide;
      wideBtn.title = wide ? "Narrower (/wide)" : "Wider (/wide)";
      wideBtn.setAttribute("aria-label", wide ? "Narrower" : "Wider");
      if (!quiet) chrome.storage.local.set({ pairWide: wide });
    }
    function grow() { input.style.height = "auto"; input.style.height = Math.min(140, input.scrollHeight) + "px"; }

    // ---- the input: asking, history, commands ----
    function onInput() {
      sendBtn.disabled = !input.value.trim();
      grow();
      hIndex = -1;
      const v = input.value;
      if (/^\/\S*$/.test(v)) showMenu(v.slice(1)); else hideMenu();
      keyhints();
    }
    function onKey(e) {
      e.stopPropagation();  // LeetCode's own shortcuts shouldn't fire while the user types here
      if (e.isComposing) return;
      const empty = !input.value.trim();
      // Vim and readline keys, as in their editor's completion menu and command line: Ctrl+J/K or Ctrl+N/P move,
      // Ctrl+Y accepts, Ctrl+E closes the menu, Ctrl+[ is Esc, Ctrl+D/U scroll the answer half a page.
      const ctrl = e.ctrlKey && !e.altKey && !e.metaKey && !e.shiftKey, k = e.key.toLowerCase();
      if (!menu.hidden) {
        if (e.key === "ArrowDown" || (e.key === "Tab" && !e.shiftKey) || (ctrl && (k === "j" || k === "n"))) { e.preventDefault(); moveMenu(1); return; }
        if (e.key === "ArrowUp" || (e.key === "Tab" && e.shiftKey) || (ctrl && (k === "k" || k === "p"))) { e.preventDefault(); moveMenu(-1); return; }
        if (e.key === "Enter" || (ctrl && k === "y")) { e.preventDefault(); runMenu(menuSel); return; }
        if (ctrl && k === "e") { e.preventDefault(); hideMenu(); return; }
      }
      if (ctrl && e.key === "[") { e.preventDefault(); if (menuOpen()) hideMenu(); else close(false); return; }
      if (ctrl && (k === "d" || k === "u")) {
        e.preventDefault();
        body.scrollBy({ top: (k === "d" ? 1 : -1) * body.clientHeight / 2, behavior: "smooth" });
        return;
      }
      // Ctrl+P and Ctrl+N walk their earlier questions too, like a shell.
      if (ctrl && (k === "p" || k === "n")) {
        e.preventDefault();  // in the input, Ctrl+P is never the print dialog
        if (!history.length) return;
        if (k === "p") { if (hIndex < 0) draft = input.value; hIndex = Math.min(history.length - 1, hIndex + 1); setInput(history[history.length - 1 - hIndex]); }
        else if (hIndex >= 0) { hIndex--; setInput(hIndex < 0 ? draft : history[history.length - 1 - hIndex]); }
        return;
      }
      // After an accepted submission, 1, 2 and 3 log it (Enter takes Pair's suggestion), from an empty input.
      if (mode === "log" && empty && !e.altKey && !e.ctrlKey && !e.metaKey) {
        const pick = { 1: "cold", 2: "hint", 3: "fail" }[e.key];
        const btn = pick ? body.querySelector(`.log [data-action="${pick}"]`) : e.key === "Enter" ? body.querySelector(".log .chip.primary") : null;
        if (btn && !btn.disabled) { e.preventDefault(); btn.click(); return; }
        if (e.key.toLowerCase() === "u") { const u = body.querySelector('.log [data-action="undo"]'); if (u) { e.preventDefault(); u.click(); return; } }
      }
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); return; }
      if (empty && (e.key === "ArrowLeft" || e.key === "ArrowRight") && !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey
          && stepDrawing(e.key === "ArrowLeft" ? -1 : 1)) { e.preventDefault(); return; }
      // Ctrl+Up/Down and Page Up/Down read the answer without leaving the input.
      if ((e.ctrlKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) || e.key === "PageUp" || e.key === "PageDown") {
        e.preventDefault();
        const page = e.key.startsWith("Page") ? body.clientHeight * 0.85 : 64;
        body.scrollBy({ top: (e.key === "ArrowUp" || e.key === "PageUp" ? -1 : 1) * page, behavior: "smooth" });
        return;
      }
      // Up and Down walk through questions asked before, like a shell, when the caret is at the edge of the text.
      if (e.key === "ArrowUp" && !e.shiftKey && history.length && (empty || hIndex >= 0) && input.selectionStart === 0) {
        e.preventDefault();
        if (hIndex < 0) draft = input.value;
        hIndex = Math.min(history.length - 1, hIndex + 1);
        setInput(history[history.length - 1 - hIndex]);
        return;
      }
      if (e.key === "ArrowDown" && hIndex >= 0 && input.selectionEnd === input.value.length) {
        e.preventDefault();
        hIndex--;
        setInput(hIndex < 0 ? draft : history[history.length - 1 - hIndex]);
      }
    }
    function setInput(v) {
      input.value = v; grow(); sendBtn.disabled = !v.trim();
      input.setSelectionRange(v.length, v.length);
      keyhints();
    }
    function submit() {
      const q = input.value.trim();
      if (!q) return;  // mid-answer too: ask() queues it for right after
      if (q.startsWith("/")) {  // a command typed out in full ("/hint")
        const c = commands().find((x) => !x.hidden && "/" + x.id === q.split(/\s/)[0].toLowerCase());
        if (c) { setInput(""); hideMenu(); if (!c.disabled) c.run(); return; }
      }
      history = [...history.filter((h) => h !== q), q].slice(-40);
      chrome.storage.local.set({ pairHistory: history });
      hIndex = -1; setInput(""); hideMenu();
      ask(/^(hint|next hint|a hint)\??$/i.test(q) ? "hint" : "ask", q);
    }

    // ---- commands ----
    function commands() {
      const r = S.lastRun, last = lastBlock();
      const explainDesc = S.accepted ? "Review your accepted solution" : !r ? "Run your code first" : r.error ? `Explain the ${r.status.toLowerCase()}`
        : r.status === "Accepted" ? "Samples pass: what to test before submitting" : `Why it fails: ${r.status}`;
      return [
        { id: "hint", desc: S.level >= 4 ? "All 4 hints used" : `Hint ${S.level + 1} of 4`,
          keys: [ALT, "H"], disabled: S.level >= 4, run: () => hint() },
        { id: "explain", desc: explainDesc, keys: [ALT, "J"], disabled: !r && !S.accepted, run: () => explain() },
        { id: "review", desc: S.accepted ? "Review your accepted solution" : "Review your code so far", run: () => ask("review", S.accepted ? "Review my accepted solution." : "Review my code so far: what's wrong or missing?") },
        { id: "log", desc: S.accepted ? "Log this solve" : "Needs an accepted submission", disabled: !S.accepted, run: () => logCard() },
        { id: "copy", desc: last ? "Copy the last code block" : "No code in this answer yet", disabled: !last, run: () => copyBlock(last) },
        { id: "clear", desc: "Clear the conversation", disabled: !S.lastAnswer || S.answering, run: () => clear() },
        { id: "wide", desc: wide ? "Narrower panel" : "Wider panel", run: () => setWide(!wide) },
        { id: "settings", desc: "Settings: nudges, comments, port", run: () => chrome.runtime.sendMessage({ type: "options" }) },
      ];
    }
    function showMenu(filter) {
      menuItems = commands().filter((c) => !c.hidden && c.id.startsWith(filter.toLowerCase()));
      menuSel = Math.max(0, menuItems.findIndex((c) => !c.disabled));
      menu.innerHTML = menuItems.length ? menuItems.map((c, i) => `<button class="cmd" type="button" role="option" data-i="${i}" aria-selected="${i === menuSel}"${c.disabled ? " disabled" : ""}>
          <span class="slash">/${c.id}</span><span class="desc">${esc(c.desc)}</span>${c.keys ? `<span>${keys(...c.keys)}</span>` : ""}</button>`).join("")
        : `<div class="none">No /${esc(filter)} command. Enter sends it as a question.</div>`;
      menu.insertAdjacentHTML("beforeend", `<p class="menu-foot">Or ask from your code: <code># @pair how do I…</code></p>`);
      menu.hidden = false;
      // A short (or empty) thread grows to hold the menu, so it never covers the header or gets cut off.
      card.classList.add("menu-open");
      body.style.minHeight = menu.offsetHeight + 8 + "px";
      keyhints();
      for (const b of menu.querySelectorAll(".cmd")) {
        b.onmousedown = (e) => e.preventDefault();  // keep the input focused
        b.onclick = () => runMenu(+b.dataset.i);
        b.onmousemove = () => { if (menuSel !== +b.dataset.i) { menuSel = +b.dataset.i; markMenu(); } };
      }
    }
    function hideMenu() {
      if (!menu || menu.hidden) return;
      menu.hidden = true; menu.replaceChildren(); body.style.minHeight = ""; card.classList.remove("menu-open");
      keyhints();
    }
    function moveMenu(d) {
      if (!menuItems.length) return;
      for (let n = 0; n < menuItems.length; n++) {
        menuSel = (menuSel + d + menuItems.length) % menuItems.length;
        if (!menuItems[menuSel].disabled) break;
      }
      markMenu();
    }
    function markMenu() {
      menu.querySelectorAll(".cmd").forEach((b) => b.setAttribute("aria-selected", String(+b.dataset.i === menuSel)));
      menu.querySelector(`.cmd[data-i="${menuSel}"]`)?.scrollIntoView({ block: "nearest" });
    }
    function runMenu(i) {
      const c = menuItems[i];
      if (!c) { const q = input.value.slice(1).trim(); hideMenu(); if (q) { setInput(q); submit(); } return; }
      if (c.disabled) return;
      setInput(""); hideMenu();
      c.run();
    }
    function menuOpen() { return menu && !menu.hidden; }
    function isInput(el) { return el === input; }
    // A key typed while the panel is open but no text field has the keyboard: it goes into the input, the way a
    // chat app's composer catches typing anywhere on its page.
    function typeInto(ch) {
      input.focus();
      const at = input.selectionStart ?? input.value.length;
      input.value = input.value.slice(0, at) + ch + input.value.slice(input.selectionEnd ?? at);
      input.setSelectionRange(at + ch.length, at + ch.length);
      onInput();
    }
    // Whether a key event happened inside Pair (its input, its buttons) rather than in the page.
    function owns(e) { return !!host && e.composedPath().includes(host); }

    // The keys that work right now, under the input. On an empty panel, the two the user reaches for most.
    function keyhints() {
      if (!hints) return;
      const typing = root && root.activeElement === input, emptyInput = !input.value.trim();
      let bits, last = `${keys("esc")} close`;
      if (menuOpen()) { bits = [`${keys("↑")}${keys("↓")} choose`, `${keys("↵")} run`]; last = `${keys("esc")} back`; }
      else if (mode === "log" && emptyInput) {
        bits = body.querySelector('.log [data-action="undo"]') ? [`${keys("U")} undo`, ...(body.querySelector('.log [data-action="next"]') ? [`${keys("↵")} next problem`] : [])]
          : typing ? [`${keys("1")}${keys("2")}${keys("3")} log it`, `${keys("↵")} Pair's pick`]
          : [`${keys(ALT, "K")} then ${keys("1")}${keys("2")}${keys("3")} to log it`];
      } else if (!emptyInput) bits = [`${keys("↵")} ask`, `${keys("⇧", "↵")} new line`];
      else if (!body.childElementCount) bits = [`${keys(ALT, "H")} hint`, `${keys(ALT, "J")} explain`, `${keys("/")} commands`];
      else if (typing && body.querySelector(".draw[data-steps]")) bits = [`${keys("←")}${keys("→")} steps`, `${keys("↵")} ask`, `${keys("↑")} last question`];
      else bits = [`${keys("↵")} ask`, `${keys("/")} commands`, `${keys("↑")} last question`];
      hints.innerHTML = bits.map((b) => `<span>${b}</span>`).join("") + `<span class="grow"></span><span>${last}</span>`;
      hints.hidden = false;
    }

    // ---- state ----
    function state(s) { wrap.dataset.state = s; }
    function unread(on) { if (on) wrap.dataset.unread = ""; else delete wrap.dataset.unread; }
    function isOpen() { return open; }
    function composerBusy() { return root && (root.activeElement === input || !!input.value.trim()); }
    function sticky() { return stickyCard; }
    // An Esc this soon after Pair opened by itself wasn't aimed at it: the user hadn't seen it yet. It's the Vim habit of
    // pressing Esc twice, or Ctrl+C then Esc, right after the very keystroke that asked the question.
    function justOpened() { return open && Date.now() - openedAt < 1000; }
    // byItself: Pair opened without them asking for the panel (a question from their code, a nudge, a result), so the user
    // hasn't seen it yet; see justOpened.
    function show(byItself = false) {
      card.hidden = false; open = true; unread(false);
      openedAt = byItself ? Date.now() : 0;
      wrap.dataset.open = "";
      tip.classList.remove("show");
      clearTimeout(S.hideTimer);
      metaLine();
    }

    // ---- the thread ----
    // Opening for a question: a new turn with the question (or why Pair spoke up), then its answer streaming in.
    function openFor({ kind, question, how }) {
      // A question that waited its turn is already on screen: answer it there.
      const waiting = how.qid && body.querySelector(`.turn.queued[data-qid="${how.qid}"]`);
      // Otherwise a queued question continues the conversation on screen; anything else starts the panel fresh.
      const append = !waiting && how.queued && open && mode === "answer" && body.querySelector(".answer");
      mode = "answer"; stickyCard = false;
      show(true);
      let turn = waiting;
      if (turn) { turn.classList.remove("queued"); turn.querySelector(".answer").replaceChildren(); }
      else {
        turn = turnFor(kind, question, how);
        if (append) body.appendChild(turn); else body.replaceChildren(turn);
      }
      chipsEl.replaceChildren();
      foot.innerHTML = how.auto ? `${keys("esc")} or typing closes this · ${keys(ALT, "K")} reopens` : "";
      keyhints();
      if (append || waiting) turn.scrollIntoView({ block: "start", behavior: "smooth" });
    }
    function turnFor(kind, question, how) {
      let badge = "", text = "";
      if (how.auto === "error") { badge = `<span class="badge fail">Run failed</span>`; text = "What the error means:"; }
      else if (how.auto) {
        badge = `<span class="badge nudge">Nudge</span>`;
        text = { idle: "No edits or runs for a few minutes.", failing: "Failing runs, no changes since.",
                 time: "Past the target time." }[how.auto] || "";
      }
      else if (how.line) { badge = `<span class="badge">From line ${how.line}</span>`; text = `<b>${esc(question)}</b>`; }
      else if (kind === "hint") { badge = `<span class="badge hint">Hint ${Math.min(4, S.level + 1)} of 4</span>`; }
      else if (kind === "error") { badge = `<span class="badge fail">${esc((S.lastRun && S.lastRun.status) || "Error")}</span>`; text = "What the error means"; }
      else if (kind === "wrong") { badge = `<span class="badge fail">${esc(S.lastRun ? S.lastRun.status : "Wrong")}</span>`; text = "Why it fails"; }
      else if (kind === "review") { badge = `<span class="badge pass">Review</span>`; text = esc(question); }
      else text = `<b>${esc(question)}</b>`;
      const turn = document.createElement("div");
      turn.className = "turn";
      turn.innerHTML = `<p class="ask-line${badge ? "" : " mine"}">${badge}<span class="q">${text}</span></p><div class="answer"></div>`;
      return turn;
    }
    // Asked while Pair is still answering: on screen at once (opening the panel if the user had closed it), waiting under
    // the answer in progress. A log card on screen stays; the question shows when its turn comes.
    function queued(kind, question, how) {
      if (mode === "log") return;
      if (!open) { mode = "answer"; keyhints(); }
      show(true);
      const follow = body.scrollHeight - body.scrollTop - body.clientHeight < 48;
      const turn = turnFor(kind, question, how);
      turn.classList.add("queued"); turn.dataset.qid = how.qid;
      turn.querySelector(".answer").innerHTML = `<p class="waiting">Next up.</p>`;
      body.appendChild(turn);
      if (follow) body.scrollTop = body.scrollHeight;
    }
    function dropQueued() { if (body) body.querySelectorAll(".turn.queued").forEach((t) => t.remove()); }
    // The answer being written: the last one that isn't a question still waiting its turn.
    function lastAnswerEl() { const all = body.querySelectorAll(".turn:not(.queued) .answer"); return all[all.length - 1]; }
    // Streaming: at most one render a frame, however fast the words come; the last render is immediate.
    function answer(text, streaming) {
      pendingText = { text, streaming };
      // The first paint ("Thinking") and the last one are immediate; only the words in between wait for a frame.
      if (!streaming || !text) { cancelAnimationFrame(frame); frame = 0; render(); return; }
      if (!frame) frame = requestAnimationFrame(() => { frame = 0; render(); });
    }
    function render() {
      if (!pendingText) return;
      const { text, streaming } = pendingText;
      pendingText = null;
      const a = lastAnswerEl();
      if (!a) return;
      // Follow the answer down as it grows, unless the user scrolled up to read something.
      const follow = body.scrollHeight - body.scrollTop - body.clientHeight < 48;
      clearInterval(thinkTimer);
      // While Pair runs a check (its code runner), say so: "Running code", where "Thinking" or the caret would be.
      const label = toolRunning ? "Running code" : "Thinking";
      if (streaming && (!text || toolRunning)) {
        const began = Date.now();
        a.innerHTML = (text ? md(text) : "") + `<span class="pending thinking"><span class="shimmer">${label}</span><span class="secs"></span></span>`;
        drawings(a);
        const secs = a.querySelector(".secs");
        thinkTimer = setInterval(() => { const s = Math.round((Date.now() - began) / 1000); secs.textContent = s >= 3 ? `${s}s` : ""; }, 500);
      } else {
        a.innerHTML = md(text) + (streaming ? '<span class="pending"></span>' : "");
        drawings(a);
        // The caret sits at the end of the last line of text, not on a line of its own.
        const caret = a.querySelector(".pending"), lastEl = caret && caret.previousElementSibling;
        if (caret && lastEl && /^(P|LI)$/.test(lastEl.tagName)) lastEl.appendChild(caret);
        else if (caret && lastEl && /^(UL|OL)$/.test(lastEl.tagName)) lastEl.lastElementChild.appendChild(caret);
      }
      if (follow) body.scrollTop = body.scrollHeight;
    }
    // Fill each drawing's slot: the same drawing as the last render if this answer had it (its step intact), else a
    // new one. A block that isn't a drawing Pair can read says so in a line, instead of showing its JSON.
    const drawn = new WeakMap();  // answer element -> (source -> drawing)
    function drawings(a) {
      const slots = a.querySelectorAll(".draw-slot");
      if (!slots.length) return;
      let mine = drawn.get(a);
      if (!mine) drawn.set(a, (mine = new Map()));
      for (const slot of slots) {
        const src = slot.dataset.src;
        let d = mine.get(src);
        if (!d) {
          const spec = PAIR_DRAW.parse(src);
          if (spec) d = PAIR_DRAW.render(spec, { inline });
          else { d = document.createElement("div"); d.className = "draw broken"; d.textContent = "Couldn't draw this."; console.warn("Pair: unreadable drawing", src); }
          mine.set(src, d);
        }
        slot.replaceWith(d);
      }
      if (open) keyhints();
    }
    // ← and → step through the last drawing with steps, from Pair's empty input.
    function stepDrawing(d) {
      const all = body.querySelectorAll(".draw[data-steps]");
      const last = all[all.length - 1];
      if (!last) return false;
      last.step(d);
      return true;
    }
    function tool(on) { toolRunning = on; }
    function takeaway(t) {
      const d = document.createElement("div");
      d.className = "takeaway";
      d.title = "Added to the cheat sheet on your Today page";
      d.innerHTML = `${ICON.saved}<div><b>Saved to your cheat sheet</b><span>${inline(t)}</span></div>`;
      // No answer on screen (the log card replaced it mid-answer): it's still on the cheat sheet, just not shown.
      const a = lastAnswerEl();
      if (a) a.after(d);
    }
    function lastBlock() { const all = body ? body.querySelectorAll(".block") : []; return all[all.length - 1] || null; }
    function copyBlock(block, btn) {
      if (!block) return;
      navigator.clipboard.writeText(block.querySelector("pre").textContent).then(() => {
        const b = btn || block.querySelector(".copy");
        b.classList.add("done"); b.innerHTML = `${ICON.check}<span>Copied</span>`;
        setTimeout(() => { b.classList.remove("done"); b.innerHTML = `${ICON.copy}<span>Copy</span>`; }, 1400);
      });
    }
    function clear() {
      body.replaceChildren(); chipsEl.replaceChildren(); foot.replaceChildren();
      S.lastAnswer = null; mode = "ask";
      empty();
    }
    // The question came out of their code: a way to put it back.
    function inlineRemoved(how, line, restore) {
      chipsEl.querySelector('[data-action="question-line"]')?.remove();
      const b = chip("Put the question back", async () => {
        b.disabled = true;
        if (await restore()) b.remove(); else { b.firstChild.textContent = "Can't put it back here"; }
      }, { action: "question-line", small: how.keep ? `in line ${line}` : `line ${line}` });
      chipsEl.prepend(b);
    }
    // It couldn't come out by itself (the user was writing on that line, or had changed it): offer it.
    function inlineKept(how, remove) {
      chipsEl.querySelector('[data-action="question-line"]')?.remove();
      const b = chip(how.keep ? `Remove the comment on line ${how.line}` : `Delete line ${how.line}`, async () => {
        b.disabled = true;
        if (await remove()) { b.remove(); close(true); } else b.firstChild.textContent = "Line changed; left as is";
      }, { action: "question-line" });
      chipsEl.prepend(b);
    }
    function chip(label, fn, opts = {}) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "chip" + (opts.primary ? " primary" : "");
      if (opts.action) b.dataset.action = opts.action;
      b.innerHTML = `<span>${esc(label)}</span>` + (opts.small ? `<small>${esc(opts.small)}</small>` : "") + (opts.keys ? keys(...opts.keys) : "");
      b.disabled = !!opts.disabled;
      b.onclick = fn;
      return b;
    }
    // What the user can do next depends on where they are: a failed run gets an explanation, a pass gets a review.
    function chips() {
      if (!chipsEl || mode === "log") return;
      const keepInline = chipsEl.querySelector('[data-action="question-line"]');
      chipsEl.replaceChildren();
      if (keepInline) chipsEl.appendChild(keepInline);
      chipsEl.appendChild(chip(S.level >= 4 ? "No more hints" : S.level ? "Next hint" : "A hint", () => hint(),
        { small: S.level ? `${S.level} of 4 used` : "", disabled: S.level >= 4 || S.answering, keys: [ALT, "H"], action: "hint" }));
      const r = S.lastRun;
      if (r && r.error && !S.accepted) chipsEl.appendChild(chip("Explain the error", () => ask("error"), { keys: [ALT, "J"] }));
      else if (r && !S.accepted && /Wrong Answer|Time Limit|Memory Limit/.test(r.status)) chipsEl.appendChild(chip(`Why ${/Wrong/.test(r.status) ? "wrong" : "so slow"}?`, () => explain(), { keys: [ALT, "J"] }));
      if (S.accepted) chipsEl.appendChild(chip("Review my solution", () => ask("review", "Review my accepted solution."), { keys: [ALT, "J"] }));
      blankChip();
    }
    // An again is written from an empty editor; LeetCode keeps their last code in it, so one click clears it. Offered
    // on the empty panel too: the start, before the user has written anything, is when they want it.
    function blankChip() {
      if (S.context && S.context.queue === "again" && !S.accepted && !chipsEl.querySelector('[data-action="blank"]'))
        chipsEl.appendChild(chip("Start from blank", () => startBlank(), { action: "blank" }));
    }
    // The header: the problem, the time on it, and the hint ladder.
    function metaLine() {
      if (!titleEl) return;
      const pr = S.context && S.context.practice;
      const queue = S.context && S.context.queue && (S.context.queue === "practice" && pr ? (pr.index ? `Practice, problem ${pr.index} today` : "Practice")
        : { recall: "Recall check today", review: "Review due today", new: "New today", mixed: "Today's mixed problem", done: "Logged today",
            again: S.context.loop && S.context.loop.today === false ? "Again: redo from blank (not due today)" : "Again today: redo from blank",
            next: "Next today: a variation" }[S.context.queue]);
      titleEl.textContent = (S.info && S.info.title) || "";
      titleEl.title = [S.info && S.info.title, queue].filter(Boolean).join(". ");
      // The clock turns amber past the difficulty's target, the same line the overtime nudge watches.
      const m = minutes(), diff = S.info && S.info.difficulty, target = TARGET[diff];
      const shown = m >= 60 ? `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m` : `${m}m`;
      if (minsEl.textContent !== shown) minsEl.textContent = shown;
      timeEl.classList.toggle("over", !!target && m > target);
      timeEl.classList.toggle("stopped", !!S.stoppedAt);
      timeEl.title = (target ? `${m} min · target ${target}${m > target ? ` (${m - target} over)` : ""}` : `${m} min`)
        + (S.stoppedAt ? " · stopped at Accepted; restarts from 0 when you type" : "");
      ladder.querySelectorAll("i").forEach((el, i) => el.classList.toggle("on", i < S.level));
      ladder.dataset.level = S.level;
      hintsBtn.title = S.level >= 4 ? "All 4 hints used" : `${S.level} of 4 hints used. Next hint: ${ALT}+H`;
      hintsBtn.setAttribute("aria-label", hintsBtn.title);
    }
    // refocus=false when the keyboard is already in the editor (an Esc there closed it).
    function close(soft, refocus = true) {
      if (!card) return;
      card.hidden = true; open = false; mode = soft ? mode : null;
      delete wrap.dataset.open;
      hideMenu();
      if (soft && S.lastAnswer) unread(true);  // it stepped aside; the dot says there's an answer to come back to
      if (refocus) toBridge({ type: "focus" });
    }
    // Alt+K: open Pair, or move to its input if it's open; a second press from the input closes it again. The
    // command path passes canClose=false, since it may arrive a beat after the key itself.
    function summon(canClose = true) {
      if (open && root.activeElement === input) { if (canClose) close(false); return; }
      if (open) { input.focus(); return; }
      toggle();
    }
    function toggle() {
      if (open) { close(false); return; }
      show();
      if (!S.lastAnswer && mode !== "log") empty();
      else chips();
      keyhints();
      // At once, not after a frame: the user starts typing the moment they press Alt+K, and those keys must not land in
      // the editor.
      input.focus();
    }
    // Nothing asked yet: just the input, and under it the few keys worth knowing. (Everything else is in "/".)
    function empty() {
      mode = "ask";
      chipsEl.replaceChildren(); foot.replaceChildren();
      if (S.online === false) { body.innerHTML = offlineHtml(); wireCopy(); }
      else if (S.signedIn === false) { body.innerHTML = signedOutHtml(); wireCopy(); }
      else { body.replaceChildren(); blankChip(); }
      keyhints();
    }
    const offlineHtml = () => `<div class="note-box"><p class="note">Pair can't reach the Mock Room. If it doesn't start by itself, run once:</p>
      <div class="cmd"><code>systemctl --user enable --now mockroom.socket</code><button class="chip" type="button" data-copy="systemctl --user enable --now mockroom.socket"><span>Copy</span></button></div></div>`;
    const signedOutHtml = () => `<div class="note-box"><p class="note error">Claude Code is signed out. Sign in from a terminal:</p>
      <div class="cmd"><code>claude auth login</code><button class="chip" type="button" data-copy="claude auth login"><span>Copy</span></button></div></div>`;
    function wireCopy() {
      body.querySelectorAll("[data-copy]").forEach((b) => {
        b.onclick = () => navigator.clipboard.writeText(b.dataset.copy).then(() => { b.firstChild.textContent = "Copied"; setTimeout(() => { b.firstChild.textContent = "Copy"; }, 1400); });
      });
    }
    function offline() { state("off"); body.innerHTML = offlineHtml(); wireCopy(); chipsEl.replaceChildren(); }
    function signedOut() { state("off"); body.innerHTML = signedOutHtml(); wireCopy(); chipsEl.replaceChildren(); }
    function error(text) {
      clearInterval(thinkTimer);
      const a = lastAnswerEl() || body;
      a.innerHTML = `<p class="note error">${esc(text || "Something went wrong.")}</p>`;
      chips();
    }
    // A short line in the panel's foot (opening it if it's closed), for things that aren't an answer.
    function notice(text) {
      if (!open) { show(); if (!S.lastAnswer && mode !== "log") empty(); else chips(); }
      foot.textContent = text;
      keyhints();
      clearTimeout(notice.t);
      notice.t = setTimeout(() => { if (foot.textContent === text) foot.textContent = ""; }, 5000);
    }

    // ---- an accepted submission: offer to log it the way /prep log would, with an honest default ----
    function logCard() {
      mode = "log"; stickyCard = true;
      show(true);
      const m = minutes(), bank = S.context && S.context.bank, sid = S.sid;
      const suggest = S.level >= 3 ? "fail" : S.hints ? "hint" : "cold";
      const why = { cold: "no hints", hint: `${S.hints} hint${S.hints === 1 ? "" : "s"}`, fail: `${S.level} of 4 hints` }[suggest];
      body.innerHTML = `<div class="turn log"><div class="verdict"><span class="tick">${ICON.check}</span><h4>Accepted in ${m} minute${m === 1 ? "" : "s"}.</h4></div><p></p><div class="row"></div></div>`;
      keyhints();
      const p = body.querySelector(".log p"), row = body.querySelector(".log .row");
      chipsEl.replaceChildren(); foot.innerHTML = "";
      if (!bank) {
        p.textContent = "Not in your NeetCode bank, so there's nothing to log.";
        row.remove();
        chipsEl.appendChild(chip("Review my solution", () => { stickyCard = false; mode = null; ask("review", "Review my accepted solution."); }, { keys: [ALT, "J"] }));
        keyhints();
        return;
      }
      p.textContent = `Log it? Suggested: ${capital(suggest)} (${why}). Syntax questions don't count as hints.`;
      const LABELS = { cold: ["Cold", "no hints"], hint: ["Hint", "used hints"], fail: ["Fail", "needed the answer"] };
      ["cold", "hint", "fail"].forEach((r, i) => {
        row.appendChild(chip(LABELS[r][0], () => logSolve(r, m, sid), { primary: r === suggest, small: LABELS[r][1], keys: [String(i + 1)], action: r }));
      });
      chipsEl.appendChild(chip("Review my solution", () => { stickyCard = false; mode = null; ask("review", "Review my accepted solution."); }, { keys: [ALT, "J"] }));
      chipsEl.appendChild(chip("Not now", () => { stickyCard = false; close(false); }, { keys: ["esc"], action: "later" }));
      keyhints();
    }
    async function logSolve(result, m, sid = S.sid) {
      for (const b of body.querySelectorAll(".log .chip")) b.disabled = true;
      const r = await call("/api/pair/log", { sid, slug: S.lcSlug || S.slug, result, minutes: m,
        active_minutes: activeMinutes(), runs: S.runs, fails: S.fails, level: S.level });
      const p = body.querySelector(".log p"), row = body.querySelector(".log .row");
      if (!r.ok) {
        p.textContent = r.offline ? "Not logged: the Mock Room isn't running." : (r.data && r.data.error) || "Not logged.";
        for (const b of body.querySelectorAll(".log .chip")) b.disabled = false;
        return;
      }
      const wasLoop = S.context && S.context.loop;
      S.logged = r.data.row; S.context = r.data.context || S.context;
      // From a practice set, the log names the pattern it was (the reveal) and offers the set's next problem.
      const pr = S.context && S.context.practice;
      // From the loop: an again that stuck unlocks its sibling; one that didn't comes back tomorrow.
      const la = S.context && S.context.loop_after;
      p.textContent = pr && pr.reveal
        ? `Logged as ${capital(result)}. It was ${pr.reveal.pattern}: ${pr.reveal.twist}`
        : la && la.next ? `Logged as ${capital(result)}. ${wasLoop && wasLoop.kind === "again" ? "Solved alone on the redo. " : ""}Next, a variation: ${la.next.title}.`
        : la && la.tomorrow ? `Logged as ${capital(result)}. Redo it from blank tomorrow.`
        : `Logged as ${capital(result)}.`;
      row.classList.add("done");
      const chips = [chip("Undo", async () => {
        const u = await call("/api/pair/log", { undo: S.logged });
        p.textContent = u.ok ? "Undone." : "Couldn't undo: it's no longer the last entry in your log.";
        row.replaceChildren();
      }, { keys: ["U"], action: "undo" })];
      if (pr && pr.next) chips.push(chip(`Next: ${pr.next.title}`, () => { location.href = pr.next.url; }, { primary: true, keys: ["↵"], action: "next" }));
      else if (la && la.next) chips.push(chip(`Next: ${la.next.title}`, () => { location.href = la.next.url; }, { primary: true, keys: ["↵"], action: "next" }));
      chips.push(chip("Done", () => { stickyCard = false; close(false); }, { keys: ["esc"], action: "done" }));
      row.replaceChildren(...chips);
      foot.innerHTML = "";
      keyhints();
    }
    const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);
    function firstRunTip() {
      chrome.storage.local.get({ pairTipShown: 0 }, ({ pairTipShown }) => {
        if (pairTipShown >= 3) return;  // each version of this tip is shown once; this one names the new trigger
        tip.innerHTML = `${keys(ALT, "K")} to ask Pair, or write <code># @pair</code> and a question in your code.`;
        tip.classList.add("show");
        setTimeout(() => tip.classList.remove("show"), 8000);
        chrome.storage.local.set({ pairTipShown: 3 });
      });
    }
    // A passing line in the corner (the first-run tip's place) that doesn't open the panel: for news that can wait.
    function toast(text) {
      if (!tip) return;
      tip.textContent = text;
      tip.classList.add("show");
      clearTimeout(toast.t);
      toast.t = setTimeout(() => tip.classList.remove("show"), 8000);
    }
    function unmount() { if (host) host.remove(); host = null; open = false; }
    // A new problem starts with a closed, empty panel: nothing from the last one carries over.
    function fresh() {
      if (!card) return;
      card.hidden = true; open = false; mode = null; stickyCard = false;
      delete wrap.dataset.open;
      clearInterval(thinkTimer);
      body.replaceChildren(); chipsEl.replaceChildren(); foot.replaceChildren(); hideMenu();
      setInput("");
      unread(false); state("idle");
    }
    return { mount, unmount, state, unread, isOpen, composerBusy, sticky, justOpened, queued, dropQueued, open: openFor, answer, takeaway, inlineRemoved, inlineKept,
             chips, meta: metaLine, close, toggle, summon, fresh, offline, signedOut, error, logCard, firstRunTip, notice, toast, menuOpen, hideMenu, owns, tool, typeInto, isInput };
  })();

  // Start from blank: the starter code in place of what's in the editor (their last attempt, which LeetCode keeps), as
  // one edit, so Ctrl+Z in the editor brings it back.
  async function startBlank() {
    const r = await bridgeCall({ type: "blank" }, 6000);
    if (r.ok && r.already) { ui.toast("The editor already has only the starter code."); return; }
    if (r.ok) {
      ui.toast("Cleared. Ctrl+Z in the editor restores your old code.");
      toBridge({ type: "focus" });
      return;
    }
    ui.toast(r.why === "neetcode" ? "On NeetCode, use the reset button above the editor." : "Couldn't clear the editor. Use LeetCode's reset button above the code.");
  }

  // The two things the user asks for most, as keys that work from the editor too.
  function hint() {
    if (S.level >= 4) { ui.notice("All 4 hints used. Ask a specific question instead."); return; }
    ask("hint");
  }
  // Explain what just happened: an error, a wrong answer or a slow one; a review once it's accepted.
  function explain() {
    const r = S.lastRun;
    if (S.accepted) return ask("review", "Review my accepted solution.");
    if (!r) { ui.notice("Run your code first."); return; }
    if (r.error) return ask("error");
    if (r.status === "Accepted") return ask("ask", "My run passes the samples. What edge cases should I test before I submit?");
    return ask("wrong", `Why does it fail: ${r.status}?`);
  }

  // ---------- keys ----------
  // Alt+K arrives one of two ways: as the extension command (Chrome then keeps the key from the page), or as a
  // plain keydown when the command is unset or rebound. If both come for one press, the command defers to the key;
  // and the command never closes the panel, so a late one can't shut it mid-question. Alt+H and Alt+J are caught
  // here, before Monaco sees them, so they work from the editor.
  let lastKey = 0;
  // Where the keyboard is: the editor (Monaco types into a hidden textarea), a field on the page, or Pair's input.
  const inTextField = (e) => {
    const t = e.composedPath()[0];
    return !!t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
  };
  // Space on a button (one of Pair's chips, Copy, the log card) presses it; it isn't text for the input.
  const onButton = (e) => { const t = e.composedPath()[0]; return !!t?.closest?.("button, a[href], [role=button], [role=option], summary"); };
  // Whose an Esc in the editor is. In Vim's insert, visual or replace mode it leaves that mode, and with one of the
  // editor's popups open (find, suggestions) it closes the popup: those are the editor's alone. Anywhere else (Vim's
  // normal mode, or no Vim) an Esc does nothing in the editor, so it's Pair's: it closes the panel, and still
  // reaches the editor untouched. The mode is read before the editor sees the key, from the status line LeetCode's
  // Vim mode keeps under the editor ("--NORMAL--"); without Vim there is none.
  let vimLine = null;
  function vimMode() {
    if (!vimLine || !vimLine.isConnected) {
      vimLine = null;
      const found = document.evaluate("//span[starts-with(text(), '--')]", document.body, null, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
      for (let i = 0; i < found.snapshotLength && !vimLine; i++) if (/^--[A-Z ]+--$/.test(found.snapshotItem(i).textContent)) vimLine = found.snapshotItem(i);
    }
    return vimLine ? (vimLine.textContent.match(/^--([A-Z ]+)--$/) || [])[1] || "" : "";
  }
  const EDITOR_POPUP = ".find-widget.visible, .suggest-widget.visible, .parameter-hints-widget.visible";
  function escIsTheEditors(e) {
    const editor = e.composedPath()[0]?.closest?.(".monaco-editor");
    if (!editor) return true;  // another field on the page (Vim's : line, a search box): its Esc is its own
    return /INSERT|VISUAL|REPLACE/.test(vimMode()) || !!editor.querySelector(EDITOR_POPUP) || !!document.querySelector(".suggest-widget.visible");
  }
  window.addEventListener("keydown", (e) => {
    const plainAlt = e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey;
    const letter = (e.code || "").replace(/^Key/, "").toLowerCase();
    if (plainAlt && letter === "k") {
      e.preventDefault(); e.stopPropagation();
      lastKey = Date.now();
      if (S.slug) ui.summon(true);
    } else if (plainAlt && (letter === "h" || letter === "j") && S.slug) {
      e.preventDefault(); e.stopPropagation();
      if (letter === "h") hint(); else explain();
    } else if (e.key === "Escape" && ui.isOpen() && (ui.owns(e) || !inTextField(e))) {
      // The command menu first, then the panel.
      e.preventDefault(); e.stopPropagation();
      if (ui.menuOpen()) ui.hideMenu(); else ui.close(false);
    } else if (e.key === "Escape" && ui.isOpen() && !escIsTheEditors(e) && !ui.justOpened()) {
      // From the editor, with nothing there for Esc to do: close Pair (say, a nudge the user didn't ask for) without
      // taking the key, so the editor still sees it. The keyboard is already in the editor.
      ui.close(false, false);
    }
    else if (ui.isOpen() && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing
             && !inTextField(e) && !(e.key === " " && onButton(e))) {
      e.preventDefault(); e.stopPropagation();
      ui.typeInto(e.key);
      return;
    }
    // Finishing a line in the editor (Enter, or leaving Vim's insert mode) asks a "# @pair" question on it at once.
    if (S.slug && !ui.owns(e) && (e.key === "Enter" || e.key === "Escape" || (e.ctrlKey && (letter === "c" || e.key === "[")))) {
      scanInline(true);  // cheap: one local round-trip for the latest text, then a regex per line
    }
  }, true);
  chrome.runtime.onMessage.addListener((m) => {
    if (m && m.type === "command" && S.slug && Date.now() - lastKey > 1000) ui.summon(false);
  });

  // ---------- following the site's navigation ----------
  // LeetCode and NeetCode are single-page apps: moving to another problem changes the URL without a reload.
  const slugOf = () => (location.pathname.match(/^\/problems\/([a-z0-9-]+)/) || [])[1] || null;
  async function begin(slug) {
    reset(slug);
    const gen = S.gen;
    ui.mount();
    ui.fresh();
    const key = "pairStart:" + slug;
    const saved = readClock((await chrome.storage.local.get(key))[key]);
    if (gen !== S.gen) return;
    // A reload keeps the clock, stopped or running (see readClock).
    if (saved) { S.started = saved.started; S.stoppedAt = saved.stopped || 0; S.active = saved.active || 0; }
    else chrome.storage.local.set({ [key]: { started: S.started } });
    await ensureSession();
    if (gen !== S.gen) return;
    toBridge({ type: "get", id: 0 });
    ui.firstRunTip();
    // An again: say so once, in the corner, with the way to clear the editor.
    const lp = S.context && S.context.loop;
    if (lp && lp.kind === "again") ui.toast(`Again: redo from blank${lp.tripped_on ? ` (missed on ${lp.tripped_on})` : ""}. Alt+K, then Start from blank.`);
    else if (lp && lp.kind === "next") ui.toast(`Next: a variation on ${lp.after || "yesterday's problem"}.`);
    setTimeout(() => syncLeetCode(), 4000);  // after the page has settled; it runs in the background
  }
  async function check() {
    const slug = slugOf();
    if (slug === S.slug) return;
    if (S.sid) call("/api/pair/close", { sid: S.sid, slug: S.lcSlug || S.slug, logged: !!S.logged, accepted: !!S.accepted,
      active_minutes: activeMinutes(), runs: S.runs, fails: S.fails, level: S.level });
    if (!slug) { ui.unmount(); reset(null); return; }
    await begin(slug);
  }
  chrome.storage.sync.get(settings, (v) => {
    Object.assign(settings, v);
    reset(null);
    check();
    setInterval(check, 1000);
  });
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "sync") for (const k in changes) settings[k] = changes[k].newValue;
  });
  setInterval(() => { if (ui.isOpen()) ui.meta(); }, 10000);  // the header's clock
})();
