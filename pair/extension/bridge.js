// Runs inside the problem page itself (world: MAIN), on LeetCode and on NeetCode, because only there are its Monaco
// editor and its network calls visible. It reads, never writes, with two exceptions: taking out a "# @pair" question
// once it's answered (and putting it back if the user asks), and Start from blank, when the user asks for it.
// It talks to pair.js (the extension's side) with window messages tagged "pair-bridge" / "pair-content".
(() => {
  if (window.__pairBridge) return;
  window.__pairBridge = true;
  const post = (msg) => window.postMessage({ src: "pair-bridge", ...msg }, location.origin);
  const NEETCODE = location.hostname === "neetcode.io";

  // ---- NeetCode's editor ----
  // NeetCode bundles Monaco into its own code, so unlike LeetCode it never appears as window.monaco. Monaco has a
  // switch for this: with MonacoEnvironment.globalAPI set before it loads, it publishes its API as window.monaco.
  // NeetCode assigns its own MonacoEnvironment (its worker setup) as the app starts; catching that assignment adds
  // the switch and changes nothing else. This runs at document_start, before the app's own code.
  if (NEETCODE) {
    let env = window.MonacoEnvironment;
    if (env && typeof env === "object") env.globalAPI = true;
    try {
      Object.defineProperty(window, "MonacoEnvironment", {
        configurable: true, enumerable: true,
        get() { return env; },
        set(v) { env = v; try { if (v && typeof v === "object") v.globalAPI = true; } catch (_) {} },
      });
    } catch (_) { /* already locked down: Pair still runs, without their code */ }
  }
  // The problem's own details, as NeetCode's page loads them (getProblemMetadataFunctionHttp): name, difficulty,
  // statement, topics and hints. Kept by id, so the extension can ask for the problem on screen at any time.
  const neetMeta = new Map();
  // NeetCode's Run (runCodeFunctionHttp) and Submit answer with Judge0's results, one per test case: a status, their
  // stdout and stderr, the test's input and expected output, and passed counts. Read into the same result LeetCode's
  // runs give pair.js, so explaining an error, a wrong answer, and the accepted card all work the same on both.
  const NEET_RUN = /\/api\/(\w*(?:run|submit)\w*)Http\b/i;
  const JUDGE0 = { 3: "Accepted", 4: "Wrong Answer", 5: "Time Limit Exceeded", 6: "Compile Error", 13: "Internal Error", 14: "Runtime Error" };
  function onNeetRun(url, json) {
    const fn = (url.match(NEET_RUN) || [])[1] || "";
    let cases = json && json.data;
    if (cases && !Array.isArray(cases)) cases = Array.isArray(cases.results) ? cases.results : [cases];
    if (!Array.isArray(cases) || !cases.length || !cases.every((c) => c && c.status && c.status.id != null)) return;
    if (cases.some((c) => c.status.id === 1 || c.status.id === 2)) return;  // still queued or running: not a verdict yet
    const kind = /submit/i.test(fn) ? "submit" : "run";
    const bad = cases.find((c) => c.status.id !== 3);
    const c = bad || cases[cases.length - 1];
    const id = c.status.id;
    const status = JUDGE0[id] || (id >= 7 && id <= 12 ? "Runtime Error" : String(c.status.description || "Unknown"));
    const sum = (k) => cases.reduce((n, x) => n + (Number(x[k]) || 0), 0);
    const total = sum("test_case_count"), correct = sum("correct_test_case_count");
    const last = c.last_executed_test_case || {};
    post({ type: "result", result: {
      kind, id: null, status,
      error: String((id === 3 || id === 4 || id === 5) ? "" : (c.compile_output || c.stderr || "")).slice(0, 3000),
      passed: total ? `${correct}/${total}` : "",
      input: String(last.input || "").slice(0, 1500), output: String(c.stdout || "").slice(0, 1500),
      expected: String(last.expected_output || "").slice(0, 1500), stdout: String(c.user_logs || "").slice(0, 1500),
      accepted: kind === "submit" && !bad, at: Date.now(),
    } });
  }
  function onNeetMeta(json) {
    const d = json && json.data;
    if (d && typeof d.id === "string") { neetMeta.set(d.id, d); post({ type: "meta", id: d.id }); }
  }

  // ---- run and submit results ----
  // Run posts to /interpret_solution/ (answers with interpret_id), Submit to /submit/ (submission_id); both then
  // poll /submissions/detail/<id>/check/ until state is SUCCESS. Watching those responses is enough to know every
  // result without touching the page's DOM, whose class names change with every LeetCode release.
  const started = new Map();  // id -> { kind, input }
  const reported = new Set();  // ids already sent on: a result is reported once, however often it's polled again
  const RUN = /\/problems\/[^/]+\/interpret_solution\/?$/, SUBMIT = /\/problems\/[^/]+\/submit\/?$/;
  // Submit polls /submissions/detail/<id>/v2/check/ (LeetCode's submitV2, since late 2026); Run still polls the
  // first version. Both are matched; a v2 check is always a submission.
  const CHECK = /\/submissions\/detail\/([^/]+)\/(v2\/)?check\/?$/;
  // v2 adds an AI-judge stage (ai_state) after the judge itself; LeetCode keeps polling until it's done, and so do we.
  const AI_BUSY = new Set(["PENDING", "STARTED"]);

  function onResponse(url, body, json) {
    let path;
    try { path = new URL(url, location.href).pathname; } catch (_) { return; }
    if (RUN.test(path) && json && json.interpret_id) {
      let input = "";
      try { input = JSON.parse(body || "{}").data_input || ""; } catch (_) { /* not JSON: no input to show */ }
      const run = { kind: "run", input, id: String(json.interpret_id) };
      started.set(run.id, run);
      // Some Runs also get a second check that computes the expected answer with LeetCode's own solution. It is
      // not a run of their code, so it never counts as one; its output is the expected answer for this run.
      if (json.interpret_expected_id) {
        run.expectedId = String(json.interpret_expected_id);
        started.set(run.expectedId, { kind: "expected", run });
      }
    } else if (SUBMIT.test(path) && json && json.submission_id != null) {
      started.set(String(json.submission_id), { kind: "submit", input: "" });
    } else {
      const m = path.match(CHECK);
      if (!m || !json || json.state !== "SUCCESS" || AI_BUSY.has(json.ai_state) || reported.has(m[1])) return;
      const meta = started.get(m[1])
        || { kind: m[2] || json.submission_id || json.task_name?.includes("Judge") ? "submit" : "run", input: "" };
      if (meta.kind === "submit") meta.id = m[1];
      started.delete(m[1]); reported.add(m[1]);
      if (meta.kind === "expected") {
        const run = meta.run;
        run.expected = json.code_answer;
        if (run.pending) { clearTimeout(run.timer); finish(run.pending, run); }
        return;
      }
      // A run that can't tell right from wrong by itself waits (briefly) for its expected answer.
      if (meta.kind === "run" && meta.expectedId && json.correct_answer == null && json.expected_code_answer == null
          && meta.expected === undefined) {
        meta.pending = json;
        meta.timer = setTimeout(() => finish(json, meta), 4000);
        return;
      }
      finish(json, meta);
    }
  }

  function finish(json, meta) {
    meta.pending = null;
    if (meta.expected !== undefined && json.expected_code_answer == null) json = { ...json, expected_code_answer: meta.expected };
    post({ type: "result", result: normalize(json, meta) });
  }
  const lines = (v) => Array.isArray(v) ? v.join("\n") : v == null ? "" : String(v);
  // Outputs to compare, without the empty trailing entry some responses carry.
  const answers = (v) => lines(v).replace(/\n+$/, "");
  // LeetCode's judge codes, as open-source clients map them, for a response without a status_msg.
  const STATUS = { 10: "Accepted", 11: "Wrong Answer", 12: "Memory Limit Exceeded", 13: "Output Limit Exceeded",
                   14: "Time Limit Exceeded", 15: "Runtime Error", 16: "Internal Error", 20: "Compile Error" };
  function normalize(j, meta) {
    const error = j.full_compile_error || j.compile_error || j.full_runtime_error || j.runtime_error || "";
    let status = j.status_msg || STATUS[j.status_code] || "Unknown";
    // A Run that executes fine but disagrees with the expected output still has the "Accepted" code (10): it ran.
    // correct_answer says whether it was right; without it, compare the outputs when both are there.
    if (meta.kind === "run" && status === "Accepted") {
      const mismatch = j.correct_answer === false
        || (j.correct_answer == null && j.code_answer && j.expected_code_answer && answers(j.code_answer) !== answers(j.expected_code_answer));
      if (mismatch) status = "Wrong Answer";
    }
    return {
      kind: meta.kind, id: meta.id || null, status, error: String(error).slice(0, 3000),
      passed: j.total_testcases != null ? `${j.total_correct ?? 0}/${j.total_testcases}` : "",
      input: String(j.last_testcase || meta.input || "").slice(0, 1500),
      output: (meta.kind === "submit" ? lines(j.code_output) : lines(j.code_answer)).slice(0, 1500),
      expected: (meta.kind === "submit" ? lines(j.expected_output) : lines(j.expected_code_answer)).slice(0, 1500),
      stdout: (meta.kind === "submit" ? lines(j.std_output) : lines(j.std_output_list)).slice(0, 1500),
      accepted: meta.kind === "submit" && status === "Accepted",
      at: Date.now(),
    };
  }

  const origFetch = window.fetch;
  window.fetch = async function (input, init) {
    const res = await origFetch.apply(this, arguments);
    try {
      const url = typeof input === "string" ? input : input && input.url;
      if (url && /interpret_solution|\/submit\/?$|\/check\/?$/.test(url)) {
        res.clone().json().then((j) => onResponse(url, init && init.body, j)).catch(() => {});
      } else if (NEETCODE && url && /getProblemMetadataFunctionHttp/.test(url)) {
        res.clone().json().then(onNeetMeta).catch(() => {});
      } else if (NEETCODE && url && NEET_RUN.test(url)) {
        res.clone().json().then((j) => onNeetRun(url, j)).catch(() => {});
      }
    } catch (_) { /* never break the page's own request */ }
    return res;
  };
  const origOpen = XMLHttpRequest.prototype.open, origSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (method, url) { this.__pairUrl = url; return origOpen.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function (body) {
    const url = String(this.__pairUrl || "");
    if (/interpret_solution|\/submit\/?$|\/check\/?$/.test(url)) {
      this.addEventListener("load", () => {
        try { onResponse(url, body, JSON.parse(this.responseText)); } catch (_) {}
      });
    } else if (NEETCODE && /getProblemMetadataFunctionHttp/.test(url)) {
      this.addEventListener("load", () => { try { onNeetMeta(JSON.parse(this.responseText)); } catch (_) {} });
    } else if (NEETCODE && NEET_RUN.test(url)) {
      this.addEventListener("load", () => { try { onNeetRun(url, JSON.parse(this.responseText)); } catch (_) {} });
    }
    return origSend.apply(this, arguments);
  };

  // ---- the editor ----
  // LeetCode keeps several Monaco editors (the code, the test cases); the code one is the biggest one that isn't
  // plain text.
  function codeEditor() {
    const m = window.monaco;
    if (!m || !m.editor || !m.editor.getEditors) return null;
    let best = null, area = 0;
    for (const ed of m.editor.getEditors()) {
      const model = ed.getModel && ed.getModel();
      if (!model || model.getLanguageId() === "plaintext") continue;
      const node = ed.getDomNode && ed.getDomNode();
      const r = node ? node.getBoundingClientRect() : { width: 0, height: 0 };
      if (r.width * r.height >= area) { best = ed; area = r.width * r.height; }
    }
    return best;
  }
  // The code, its language, and the line the cursor is on (so a question still being typed isn't asked early).
  const snapshot = (ed) => {
    const model = ed && ed.getModel();
    const pos = ed && ed.getPosition && ed.getPosition();
    return model ? { code: model.getValue(), lang: model.getLanguageId(), line: pos ? pos.lineNumber : 0 } : { code: "", lang: "", line: 0 };
  };

  let watched = null, watchedModel = null, sub = null, timer = null;
  function watch() {
    const ed = codeEditor();
    const model = ed && ed.getModel();
    if (ed === watched && model === watchedModel) return;
    if (sub) sub.dispose();
    watched = ed; watchedModel = model; sub = null;
    if (!model) return;
    // Every edit, debounced, so pair.js knows when the user last typed and what the code looks like now. typed says whether
    // the user made any of it: a change in the focused editor that isn't the page replacing the whole text (LeetCode
    // restoring their saved draft after a reload, a language switch). Only typing starts a new attempt's clock.
    let typed = false;
    sub = model.onDidChangeContent((e) => {
      if (!e.isFlush && watched && watched.hasTextFocus()) typed = true;
      clearTimeout(timer);
      timer = setTimeout(() => { post({ type: "edit", typed, ...snapshot(watched) }); typed = false; }, 350);
    });
    post({ type: "editor", ...snapshot(ed) });
  }
  // The editor mounts late and is replaced when the user switches language or problem, so keep looking.
  setInterval(watch, 1500);

  // ---- a question the user wrote as a comment, once Pair has answered it ----
  // Taken out of their code (only the comment: code before it on the line stays), as one step of the editor's undo,
  // without moving the keyboard. Never while the user's writing on that line (writing: Vim's insert mode, or without Vim,
  // typing just now; pair.js knows which), and only if the line still says exactly what the user asked: at the same line
  // number, or else the one line in the file that does.
  function findLine(model, n, text) {
    if (n >= 1 && n <= model.getLineCount() && model.getLineContent(n) === text) return n;
    const hits = model.getLinesContent().reduce((a, l, i) => (l === text ? [...a, i + 1] : a), []);
    return hits.length === 1 ? hits[0] : 0;
  }
  function edit(ed, edits) {
    ed.pushUndoStop();
    ed.executeEdits("pair", edits);
    ed.pushUndoStop();
  }
  function removeQuestion(ed, { line, text, keep, writing }) {
    const model = ed && ed.getModel();
    if (!model) return { ok: false, why: "no editor" };
    const n = findLine(model, line, text);
    if (!n) return { ok: false, why: "changed" };
    const pos = ed.getPosition();
    if (writing && ed.hasTextFocus() && pos && pos.lineNumber === n) return { ok: false, why: "writing" };
    const R = window.monaco.Range, last = model.getLineCount();
    if (keep) edit(ed, [{ range: new R(n, 1, n, model.getLineMaxColumn(n)), text: keep }]);
    else if (n < last) edit(ed, [{ range: new R(n, 1, n + 1, 1), text: "" }]);
    else if (n > 1) edit(ed, [{ range: new R(n - 1, model.getLineMaxColumn(n - 1), n, model.getLineMaxColumn(n)), text: "" }]);
    else edit(ed, [{ range: new R(1, 1, 1, model.getLineMaxColumn(1)), text: "" }]);
    return { ok: true, line: n };
  }
  // "Put it back": the comment returns where it was, if the code around it still allows.
  function restoreQuestion(ed, { line, text, keep }) {
    const model = ed && ed.getModel();
    if (!model) return { ok: false };
    const R = window.monaco.Range, n = Math.min(Math.max(1, line), model.getLineCount() + 1);
    if (keep) {
      const k = findLine(model, line, keep);
      if (!k) return { ok: false };
      edit(ed, [{ range: new R(k, 1, k, model.getLineMaxColumn(k)), text }]);
    } else if (n <= model.getLineCount()) edit(ed, [{ range: new R(n, 1, n, 1), text: text + "\n" }]);
    else edit(ed, [{ range: new R(n - 1, model.getLineMaxColumn(n - 1), n - 1, model.getLineMaxColumn(n - 1)), text: "\n" + text }]);
    return { ok: true };
  }

  // ---- Start from blank: the problem's own starter code, for an again written from an empty editor ----
  // LeetCode's starter for the editor's language (its GraphQL codeSnippets), put in as one edit, so one Ctrl+Z in
  // the editor brings their old code back. NeetCode's starter isn't reachable from here: its own reset button is.
  const LANG_SLUGS = { python: ["python3", "python"], cpp: ["cpp"], java: ["java"], javascript: ["javascript"],
                       typescript: ["typescript"], go: ["golang"], golang: ["golang"], rust: ["rust"], csharp: ["csharp"],
                       c: ["c"], kotlin: ["kotlin"], swift: ["swift"], ruby: ["ruby"], scala: ["scala"], php: ["php"] };
  async function blank(ed) {
    const model = ed && ed.getModel();
    if (!model) return { ok: false, why: "no editor" };
    if (NEETCODE) return { ok: false, why: "neetcode" };
    const slug = (location.pathname.match(/^\/problems\/([a-z0-9-]+)/) || [])[1];
    if (!slug) return { ok: false, why: "no problem" };
    let snippets;
    try {
      const r = await fetch("/graphql/", { method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
        body: JSON.stringify({ query: "query pairBlank($s: String!) { question(titleSlug: $s) { codeSnippets { langSlug code } } }", variables: { s: slug } }) });
      snippets = (((await r.json()).data || {}).question || {}).codeSnippets || [];
    } catch (_) { return { ok: false, why: "offline" }; }
    const want = LANG_SLUGS[model.getLanguageId()] || [model.getLanguageId()];
    const snip = want.map((w) => snippets.find((s) => s.langSlug === w)).find(Boolean);
    if (!snip) return { ok: false, why: "no starter" };
    if (model.getValue().trim() === snip.code.trim()) return { ok: true, already: true };
    edit(ed, [{ range: model.getFullModelRange(), text: snip.code }]);
    return { ok: true };
  }

  window.addEventListener("message", (e) => {
    if (e.source !== window || !e.data || e.data.src !== "pair-content") return;
    const ed = watched || codeEditor();
    if (e.data.type === "blank") { blank(ed).then((r) => post({ type: "blanked", reply: e.data.id, ...r })); return; }
    if (e.data.type === "get") post({ type: "code", reply: e.data.id, ...snapshot(ed) });
    if (e.data.type === "removeQuestion") post({ type: "removed", reply: e.data.id, ...removeQuestion(ed, e.data) });
    if (e.data.type === "restoreQuestion") post({ type: "restored", reply: e.data.id, ...restoreQuestion(ed, e.data) });
    if (e.data.type === "focus" && ed) ed.focus();
    if (e.data.type === "meta") post({ type: "meta", reply: e.data.id, meta: neetMeta.get(e.data.slug) || null });
  });
})();
