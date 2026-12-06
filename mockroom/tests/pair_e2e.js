// End-to-end check of the Pair extension on the real LeetCode page, against a Mock Room started with the stand-in
// Claude and scratch copies of their data, so nothing a test does reaches the real files:
//   MOCKROOM_PORT=8766 MOCKROOM_CLAUDE=mockroom/tests/fake_claude.py \
//   PREP_LOG=/tmp/t/log.tsv PAIR_JOURNAL=/tmp/t/pair.jsonl python3 mockroom/server.py
// (tests/run.py --e2e does this for you, with a scratch log where Kth Smallest Element in a BST failed yesterday).
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/pair_e2e.js [outdir]
//
// LeetCode's Run and Submit need a login, so their responses are stubbed with page.route; everything after the
// network (the bridge's interception, pair.js, the server, the log) is the real thing. So is the import of their
// LeetCode history (pair.js, syncLeetCode): the signed-in check, the submission list and the code are stubbed, and
// what the server stored is read from PAIR_SOLUTIONS, which the server must be started with too.
const path = require("path");
const fs = require("fs");
const os = require("os");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const EXT = path.resolve(__dirname, "../../pair/extension");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "pair-e2e-"));
const PORT = Number(process.env.PAIR_PORT || 8766);
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

(async () => {
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  let sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker", { timeout: 15000 });
  check("extension loaded with its fixed ID", sw.url().startsWith("chrome-extension://ehhbbkcebhapgadlmlhjegfmofgjcedm/"), sw.url());
  await sw.evaluate(async (port) => chrome.storage.sync.set({ port, proactive: "gentle", inline: true, testScale: 0.05 }), PORT);

  // The options page talks to the server from the extension's origin.
  const opt = await ctx.newPage();
  await opt.goto("chrome-extension://ehhbbkcebhapgadlmlhjegfmofgjcedm/options.html");
  await opt.waitForFunction(() => !/Checking/.test(document.getElementById("status-text").textContent), null, { timeout: 8000 });
  check("options page reaches the Mock Room", /Connected/.test(await opt.textContent("#status-text")), await opt.textContent("#status-text"));
  await opt.screenshot({ path: path.join(OUT, "options.png") });
  await opt.close();

  const page = await ctx.newPage();
  // Stub LeetCode's run pipeline: interpret_solution answers with an id, check answers with a result.
  let nextResult = null, interpret = { interpret_id: "run-1", test_case: "" };
  const byId = {};  // check responses for particular ids; anything else gets nextResult
  await page.route("**/problems/*/interpret_solution/", (r) => r.fulfill({ json: interpret }));
  await page.route("**/problems/*/submit/", (r) => r.fulfill({ json: { submission_id: 4242 } }));
  await page.route("**/submissions/detail/*/check/", (r) => {
    const id = r.request().url().match(/detail\/([^/]+)\/check/)[1];
    r.fulfill({ json: byId[id] || nextResult });
  });
  // Submit's results come from /v2/check/ (LeetCode's submitV2): judging, then the verdict while its AI-judge stage
  // still runs, then the final verdict, which it may poll more than once. Each fetch takes the next response.
  const v2 = [];
  await page.route("**/submissions/detail/*/v2/check/", (r) => r.fulfill({ json: v2.length > 1 ? v2.shift() : v2[0] }));
  // Their LeetCode history, two pages of it, newest first. What should be kept: per problem, the newest accepted in
  // each language, plus the newest attempt if it wasn't accepted (so 800, 799, 798 and 900; not 797, 899 or 796).
  const T = Math.floor(Date.now() / 1000) - 3600;
  const sub = (id, slug, title, lang, status, ago) => ({ id: String(id), title, titleSlug: slug, lang, statusDisplay: status, timestamp: String(T - ago) });
  const history = [
    sub(800, "longest-palindromic-substring", "Longest Palindromic Substring", "python3", "Wrong Answer", 50),
    sub(900, "two-sum", "Two Sum", "python3", "Accepted", 100),
    sub(899, "two-sum", "Two Sum", "python3", "Wrong Answer", 200),
    sub(799, "longest-palindromic-substring", "Longest Palindromic Substring", "python3", "Accepted", 300),
    sub(798, "longest-palindromic-substring", "Longest Palindromic Substring", "java", "Accepted", 400),
    sub(797, "longest-palindromic-substring", "Longest Palindromic Substring", "python3", "Accepted", 500),
    sub(796, "two-sum", "Two Sum", "python3", "Accepted", 600),
  ];
  const gql = { pages: 0, details: [], csrf: [] };
  await page.route("**/graphql/", (r) => {
    const body = r.request().postData() || "";
    if (/pairSubs/.test(body)) {
      gql.pages++; gql.csrf.push(r.request().headers()["x-csrftoken"] !== undefined);
      const { offset } = JSON.parse(body).variables;
      const list = history.slice(offset, offset + 4);  // 4 a page, so the import has to page
      return r.fulfill({ json: { data: { submissionList: { hasNext: offset + 4 < history.length, submissions: list } } } });
    }
    if (/pairSub\(/.test(body)) {
      const { id } = JSON.parse(body).variables;
      gql.details.push(id);
      return r.fulfill({ json: { data: { submissionDetails: { code: `# submission ${id}\nclass Solution: pass\n`, lang: { name: "python3" } } } } });
    }
    if (/userStatus/.test(body)) return r.fulfill({ json: { data: { userStatus: { isSignedIn: true } } } });
    return r.continue();
  });
  const SOL = process.env.PAIR_SOLUTIONS;
  const stored = () => { try { return fs.readFileSync(SOL, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)); } catch (_) { return []; } };
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 20000 });
  check("Pair mounts on a problem page", true);
  const shadow = (sel) => page.evaluateHandle((s) => document.querySelector("pair-helper").shadowRoot.querySelector(s), sel);
  const text = (sel) => page.evaluate((s) => document.querySelector("pair-helper").shadowRoot.querySelector(s)?.textContent || "", sel);
  const stateOf = () => page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".pair").dataset.state);
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().some((e) => e.getModel()?.getLanguageId() !== "plaintext"), null, { timeout: 20000 });
  await page.waitForTimeout(2500);  // the session opens and the first-run tip shows
  await page.screenshot({ path: path.join(OUT, "1-orb.png") });
  check("orb is idle and connected", (await stateOf()) === "idle", await stateOf());
  // The import runs a few seconds after the page settles, in the background.
  if (SOL) {
    for (let i = 0; i < 60 && stored().filter((r) => r.source === "import").length < 4; i++) await page.waitForTimeout(500);
    const imp = stored().filter((r) => r.source === "import");
    check("their LeetCode history is imported, paging through it", gql.pages === 2 && gql.csrf.every(Boolean), `${gql.pages} pages`);
    check("only what Pair would show is fetched: newest accepted per language, and a newer failed attempt",
      imp.map((r) => r.id).sort().join() === "798,799,800,900" && gql.details.slice().sort().join() === "798,799,800,900",
      `stored ${imp.map((r) => r.id).join()}, fetched ${gql.details.join()}`);
    check("oldest first, so an import cut short resumes where it stopped", imp.map((r) => r.id).join() === "798,799,900,800", imp.map((r) => r.id).join());
    check("each kept with its problem, language, verdict and code",
      imp.some((r) => r.id === "798" && r.slug === "longest-palindromic-substring" && r.lang === "java" && r.status === "Accepted" && /submission 798/.test(r.code)));
  }

  // Alt+K opens the composer; a syntax question streams an answer and saves a takeaway.
  await page.click(".monaco-editor .view-lines");
  await page.keyboard.press("Alt+k");
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".card").hidden, null, { timeout: 3000 });
  check("Alt+K opens the card", true);
  await page.keyboard.type("how do I split a string on commas in python");
  await page.screenshot({ path: path.join(OUT, "2-composer.png") });
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".takeaway"), null, { timeout: 15000 });
  const ans = await text(".answer");
  check("syntax answer streams in", /split/.test(ans), ans.slice(0, 80));
  check("takeaway saved", /splits on commas/.test(await text(".takeaway")));
  check("the code went with the question", /saw \d+ lines/.test(ans) && !/saw 0 lines/.test(ans), ans.match(/saw \d+ lines/)?.[0]);
  check("the whole question reached Pair", /how do I split a string on commas in python/.test(await text(".ask-line")), await text(".ask-line"));
  const editorText = await page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue());
  check("no keystrokes leaked into the editor", !/how|split/.test(editorText), editorText.slice(-60));
  await page.screenshot({ path: path.join(OUT, "3-answer.png") });

  // Typing again sends a read answer away.
  await page.click(".monaco-editor .view-lines");
  await page.waitForTimeout(2700);
  await page.keyboard.press("Control+End");
  await page.keyboard.type("\n        seen = {}", { delay: 30 });
  await page.waitForTimeout(400);
  await page.keyboard.type("\n        x = 1", { delay: 60 });
  await page.waitForTimeout(2200);
  const hidden = await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".card").hidden);
  check("typing again closes a read answer", hidden);
  check("the orb keeps a dot for it", await page.evaluate(() => "unread" in document.querySelector("pair-helper").shadowRoot.querySelector(".pair").dataset));

  // A "// @pair question" comment is asked the moment the user finishes the line, comes out of the code once answered,
  // and can be put back.
  await page.keyboard.type("\n        // @pair how do I get a value from a map with a default", { delay: 15 });
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => /line \d+/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".ask-line")?.textContent || ""), null, { timeout: 12000 });
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector('.chip[data-action="question-line"]'), null, { timeout: 12000 });
  check("an @pair comment gets an answer", true, await text(".ask-line"));
  await page.screenshot({ path: path.join(OUT, "4-inline.png") });
  const codeOf = () => page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue());
  check("once answered, the question comes out of the code", !(await codeOf()).includes("@pair how do I get") && /Put the question back/.test(await text(".chips")), await text(".chips"));
  const asksBefore = await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelectorAll(".ask-line").length);
  await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector('.chip[data-action="question-line"]').click());
  await page.waitForTimeout(500);
  check("Put the question back puts it back", (await codeOf()).includes("// @pair how do I get a value from a map with a default"));
  await page.waitForTimeout(3500);
  check("and it isn't asked again", (await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelectorAll(".ask-line").length)) === asksBefore
    && !(await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".pending"))));
  await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".close").click());

  // A runtime error from Run is explained on its own (gentle mode).
  nextResult = { state: "SUCCESS", status_msg: "Runtime Error", run_success: false, full_runtime_error: "NameError: name 'nums_len' is not defined\n    Line 4 in twoSum (Solution.py)", task_name: "judger.runcodetask.RunCode" };
  await page.evaluate(async () => {
    await fetch("/problems/two-sum/interpret_solution/", { method: "POST", body: JSON.stringify({ data_input: "[2,7,11,15]\n9", lang: "python3" }) });
    await fetch("/submissions/detail/run-1/check/");
  });
  await page.waitForFunction(() => /run failed/i.test(document.querySelector("pair-helper").shadowRoot.querySelector(".ask-line")?.textContent || ""), null, { timeout: 12000 });
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 12000 });
  check("a runtime error is explained unasked", /len\(nums\)/.test(await text(".answer")), (await text(".answer")).slice(0, 80));
  check("the chips offer the next step", /Explain the error/.test(await text(".chips")), await text(".chips"));
  await page.screenshot({ path: path.join(OUT, "5-error.png") });
  await page.keyboard.press("Escape");

  // The hint ladder counts up.
  await page.keyboard.press("Alt+k");
  await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".chip")].find((c) => /hint/i.test(c.textContent)).click());
  await page.waitForFunction(() => /Hint 1 of 4/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".ask-line")?.textContent || ""), null, { timeout: 5000 });
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".ladder")?.dataset.level === "1", null, { timeout: 12000 });
  check("hint 1 of 4, and the ladder shows it", true);
  await page.screenshot({ path: path.join(OUT, "6-hint.png") });
  await page.keyboard.press("Escape");

  // Idle on the tab long enough (scaled down) brings a nudge.
  await page.waitForFunction(() => /No edits or runs/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".ask-line")?.textContent || ""), null, { timeout: 40000 });
  check("idle on the tab brings a stuck nudge", true);
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 12000 });
  await page.screenshot({ path: path.join(OUT, "7-nudge.png") });
  // A nudge doesn't take the keyboard from the editor, and one Esc there sends it away.
  check("the nudge leaves the keyboard in the editor", await page.evaluate(() => !!document.activeElement?.closest(".monaco-editor")));
  await page.waitForTimeout(1000);  // an Esc in the first second after Pair opens by itself is taken as a reflex
  await page.keyboard.press("Escape");
  check("Esc from the editor closes the nudge", await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".card").hidden));

  // A wrong Run whose expected answer comes from a second check: one wrong run, not a wrong one and a passing one.
  interpret = { interpret_id: "run-2", interpret_expected_id: "exp-2", test_case: "" };
  byId["run-2"] = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", correct_answer: false, code_answer: ["[0,0]"], expected_code_answer: ["[0,1]"] };
  byId["exp-2"] = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", code_answer: ["[0,1]"] };
  await page.evaluate(async () => {
    await fetch("/problems/two-sum/interpret_solution/", { method: "POST", body: JSON.stringify({ data_input: "[2,7]\n9" }) });
    await fetch("/submissions/detail/run-2/check/"); await fetch("/submissions/detail/exp-2/check/");
  });
  await page.waitForTimeout(800);
  await page.keyboard.press("Alt+k");
  await page.waitForTimeout(400);
  check("a wrong Run reads as wrong, and the expected-answer check is ignored", /Why wrong\?/.test(await text(".chips")), await text(".chips"));
  await page.keyboard.press("Escape");

  // A passing Run resets things; then a wrong one that only its expected-answer check can expose, which lands first.
  interpret = { interpret_id: "run-p", test_case: "" };
  byId["run-p"] = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", correct_answer: true };
  await page.evaluate(async () => { await fetch("/problems/two-sum/interpret_solution/", { method: "POST", body: "{}" }); await fetch("/submissions/detail/run-p/check/"); });
  interpret = { interpret_id: "run-3", interpret_expected_id: "exp-3", test_case: "" };
  byId["run-3"] = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", code_answer: ["[0,0]", ""] };
  byId["exp-3"] = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", code_answer: ["[0,1]", ""] };
  await page.evaluate(async () => {
    await fetch("/problems/two-sum/interpret_solution/", { method: "POST", body: "{}" });
    await fetch("/submissions/detail/exp-3/check/"); await fetch("/submissions/detail/run-3/check/");
  });
  await page.waitForTimeout(800);
  await page.keyboard.press("Alt+k");
  await page.waitForTimeout(400);
  check("a Run judged only by its expected-answer check reads as wrong", /Why wrong\?/.test(await text(".chips")), await text(".chips"));
  await page.keyboard.press("Escape");

  // A second question sent while the first answer is still streaming waits its turn instead of vanishing.
  await page.keyboard.press("Alt+k");
  const box = page.locator("pair-helper textarea");
  await box.fill("what does enumerate return");
  await box.press("Enter");
  await box.fill("and zip?");
  await box.press("Enter");
  await box.fill("and sorted?");
  await box.press("Enter");
  await page.waitForFunction(() => /and sorted\?/.test([...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".ask-line")].map((e) => e.textContent).join("|")), null, { timeout: 20000 });
  // The later two show at once, waiting their turn; done means none is still waiting or being written.
  await page.waitForFunction(() => { const r = document.querySelector("pair-helper").shadowRoot;
    return !r.querySelector(".pending") && !r.querySelector(".turn.queued"); }, null, { timeout: 20000 });
  const turns = await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".ask-line")].map((e) => e.textContent.trim()));
  const answers = await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".answer")].filter((a) => a.textContent.trim() && !a.querySelector(".waiting")).length);
  check("questions sent mid-answer run in order, each answer kept", turns.join("|") === "what does enumerate return|and zip?|and sorted?" && answers === 3, `${turns.join(" | ")}; ${answers} answers`);
  await page.screenshot({ path: path.join(OUT, "7b-queued.png") });
  await page.keyboard.press("Escape");

  // A drawing: "Drawing" while its block streams, then a picture with a stepper. A step taken while the words after
  // it still stream is kept; Left and Right step it from Pair's empty input. A block Pair can't read says so.
  await page.keyboard.press("Alt+k");
  const sr = (f) => page.evaluate(f);
  await box.fill("draw it for me");
  await box.press("Enter");
  let sawDrawing = false;
  for (let i = 0; i < 100 && !(await sr(() => !!document.querySelector("pair-helper").shadowRoot.querySelector(".draw[data-steps]"))); i++) {
    sawDrawing = sawDrawing || await sr(() => !!document.querySelector("pair-helper").shadowRoot.querySelector(".draw.drawing"));
    await page.waitForTimeout(30);
  }
  check("an unfinished drawing shows as Drawing while it streams", sawDrawing);
  await sr(() => document.querySelector("pair-helper").shadowRoot.querySelector(".draw[data-steps] .next").click());
  const midStream = await sr(() => !!document.querySelector("pair-helper").shadowRoot.querySelector(".pending"));
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 15000 });
  const count = () => text(".draw .count");
  check("a step taken mid-answer survives the rest of the answer streaming in", midStream && (await count()) === "2 / 3", `${midStream} ${await count()}`);
  check("the drawing has a grid, a queue and a legend", await sr(() => { const d = document.querySelector("pair-helper").shadowRoot.querySelector(".draw");
    return !!d.querySelector(".thing.grid svg") && !!d.querySelector(".thing.queue svg") && /queued twice/.test(d.querySelector(".legend").textContent); }));
  await box.focus();
  check("the key row offers the arrow keys", /steps/.test(await text(".keyhints")), await text(".keyhints"));
  await box.press("ArrowRight");
  check("Right steps forward from the empty input", (await count()) === "3 / 3" && /x2/.test(await sr(() => document.querySelector("pair-helper").shadowRoot.querySelector(".frame.on").textContent)));
  await box.press("ArrowLeft"); await box.press("ArrowLeft");
  check("Left steps back", (await count()) === "1 / 3");
  await page.waitForTimeout(300);  // past the step's fade-in
  check("the step on screen is drawn", await sr(() => { const f = document.querySelector("pair-helper").shadowRoot.querySelector(".draw .frame.on");
    const r = f.querySelector("svg").getBoundingClientRect(); return getComputedStyle(f).opacity === "1" && r.width > 40 && r.height > 40; }));
  await page.screenshot({ path: path.join(OUT, "7c-drawing.png") });
  await box.fill("draw broken");
  await box.press("Enter");
  await page.waitForFunction(() => /all\./.test(document.querySelector("pair-helper").shadowRoot.querySelector(".turn:last-child .answer")?.textContent || ""), null, { timeout: 15000 });
  check("a drawing Pair can't read says so in a line, without its JSON", /Couldn't draw this/.test(await text(".turn:last-child .answer")) && !/not json/.test(await text(".turn:last-child .answer")));
  await page.keyboard.press("Escape");

  // An accepted submission offers to log it; Pair suggests Hint because of the two hints.
  const verdict = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", run_success: true, total_correct: 63, total_testcases: 63, submission_id: "4242" };
  v2.push({ state: "STARTED" }, { ...verdict, ai_state: "STARTED" }, { ...verdict, ai_state: "SUCCESS" });
  await page.evaluate(async () => {
    await fetch("/problems/two-sum/submit/", { method: "POST", body: "{}" });
    for (let i = 0; i < 2; i++) await fetch("/submissions/detail/4242/v2/check/");
  });
  await page.waitForTimeout(700);
  check("a v2 submission isn't reported while it's still being judged", await page.evaluate(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".log h4")));
  await page.evaluate(() => fetch("/submissions/detail/4242/v2/check/"));
  await page.waitForFunction(() => /Accepted in/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log h4")?.textContent || ""), null, { timeout: 8000 });
  const logText = await text(".log");
  check("accepted shows the log card", /Suggested: Hint/.test(logText), logText.slice(0, 120));
  check("orb turns mint", (await stateOf()) === "success");
  if (SOL) {
    for (let i = 0; i < 20 && !stored().some((r) => r.id === "4242"); i++) await page.waitForTimeout(250);
    const kept = stored().find((r) => r.id === "4242");
    check("the accepted submission is kept with its code", kept && kept.source === "submit" && kept.slug === "two-sum" && kept.status === "Accepted" && kept.code.length > 20,
      kept ? `${kept.lang} ${kept.code.length} chars` : "not kept");
  }
  await page.screenshot({ path: path.join(OUT, "8-accepted.png") });
  await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".log .chip")].find((c) => c.dataset.action === "hint").click());
  await page.waitForFunction(() => /Logged as Hint/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log p")?.textContent || ""), null, { timeout: 8000 });
  check("logging writes the row", true);
  await page.screenshot({ path: path.join(OUT, "9-logged.png") });
  await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".log .chip")].find((c) => c.dataset.action === "undo").click());
  await page.waitForFunction(() => /Undone/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log p")?.textContent || ""), null, { timeout: 8000 });
  check("undo removes it again", true);
  await page.evaluate(() => fetch("/submissions/detail/4242/v2/check/"));  // LeetCode polling the same verdict again
  await page.waitForTimeout(700);
  check("the same submission polled again isn't reported twice", /Undone/.test(await text(".log p")), await text(".log p"));

  // The clock stops at the accepted submission and stays stopped (a reload included) until the user types again; then the
  // next attempt starts from zero.
  const clock = async () => (await sw.evaluate(() => chrome.storage.local.get("pairStart:two-sum")))["pairStart:two-sum"];
  const timeInfo = () => page.evaluate(() => { const t = document.querySelector("pair-helper").shadowRoot.querySelector(".time");
    return { stopped: t.classList.contains("stopped"), mins: t.querySelector(".mins").textContent, title: t.title }; });
  const c1 = await clock();
  check("an accepted submission stops the clock", c1 && c1.stopped >= c1.started && (await timeInfo()).stopped && /stopped at Accepted/.test((await timeInfo()).title),
    JSON.stringify(c1));
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".time"), null, { timeout: 20000 });
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().some((e) => e.getModel()?.getLanguageId() !== "plaintext"), null, { timeout: 20000 });
  await page.waitForTimeout(2000);
  const c2 = await clock();
  check("it stays stopped across a reload", (await timeInfo()).stopped && c2 && c2.stopped === c1.stopped && c2.started === c1.started, JSON.stringify(c2));
  // The page itself changing the code (a draft restored, the whole text replaced) is not them typing.
  await page.evaluate(() => {
    const ed = monaco.editor.getEditors().find((e) => e.getModel()?.getLanguageId() !== "plaintext");
    ed.getModel().setValue(ed.getModel().getValue() + "\n");
  });
  await page.waitForTimeout(1200);
  check("the page restoring their code doesn't restart a stopped clock", (await timeInfo()).stopped && (await clock()).stopped === c1.stopped);
  // The user types (into the focused editor, as the user does): the next attempt starts.
  await page.evaluate(() => {
    const ed = monaco.editor.getEditors().find((e) => e.getModel()?.getLanguageId() !== "plaintext");
    const m = ed.getModel(), last = m.getLineCount();
    ed.focus(); ed.setPosition({ lineNumber: last, column: m.getLineMaxColumn(last) });
  });
  await page.keyboard.type("# trying another way");
  await page.waitForTimeout(1200);
  const c3 = await clock(), t3 = await timeInfo();
  check("typing again starts the next attempt from zero", c3 && !c3.stopped && c3.started > c1.stopped && !t3.stopped && t3.mins === "0m", `${JSON.stringify(c3)} ${t3.mins}`);
  check("and the solved state goes with the finished attempt", (await stateOf()) !== "success", await stateOf());
  // The next accepted submission stops the new clock in its turn.
  v2.push({ ...verdict, ai_state: "SUCCESS", submission_id: "4343" });
  await page.evaluate(async () => { await fetch("/problems/two-sum/submit/", { method: "POST", body: "{}" }); await fetch("/submissions/detail/4343/v2/check/"); });
  await page.waitForTimeout(1000);
  const c4 = await clock();
  check("the next accepted submission stops the new attempt's clock", c4 && c4.started === c3.started && c4.stopped >= c4.started && (await timeInfo()).stopped, JSON.stringify(c4));
  // What it shows: a stopped attempt the time it took (here started 30 minutes ago, accepted 20 minutes ago: 10m, not
  // 30m), however long the tab stays open; a running one the time since it started.
  const showsAfterReload = async (value) => {
    await sw.evaluate((v) => chrome.storage.local.set({ "pairStart:two-sum": v }), value);
    await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".time .mins")?.textContent, null, { timeout: 20000 });
    await page.waitForTimeout(1500);
    await page.keyboard.press("Alt+k");  // the header's clock shows with the panel
    await page.waitForTimeout(500);
    const t = await timeInfo();
    await page.keyboard.press("Escape");
    return t;
  };
  const now = Date.now();
  const frozen = await showsAfterReload({ started: now - 30 * 60000, stopped: now - 20 * 60000 });
  check("a stopped clock shows the attempt's own time, not the time since", frozen.mins === "10m" && frozen.stopped, `${frozen.mins} ${frozen.stopped}`);
  const ticking = await showsAfterReload({ started: now - 7 * 60000 });
  check("a running clock shows the time since it started", ticking.mins === "7m" && !ticking.stopped, `${ticking.mins} ${ticking.stopped}`);

  // Moving to another problem without a reload starts a new session.
  await page.evaluate(() => { history.pushState({}, "", "/problems/valid-anagram/"); });
  await page.waitForTimeout(2500);
  check("an in-app navigation re-mounts for the new problem", await page.evaluate(() => !!document.querySelector("pair-helper")));

  // Leaving a problem mid-answer closes its process without starting an orphan in its place.
  const ping = () => sw.evaluate(async (port) => (await (await fetch(`http://127.0.0.1:${port}/api/pair/ping`, { method: "POST", body: "{}" })).json()), PORT);
  // ps, not pgrep -f: pgrep would also count the shell running it, whose command line holds the pattern.
  const procs = () => require("child_process").execSync("ps -eo args").toString().split("\n").filter((l) => /^python3 .*fake_claude\.py -p --input-format/.test(l)).length;
  await page.waitForTimeout(1500);
  await page.keyboard.press("Alt+k");
  await page.keyboard.type("how do I count letters in a string");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => (document.querySelector("pair-helper").shadowRoot.querySelector(".answer")?.textContent || "").length > 8, null, { timeout: 10000 });
  await page.evaluate(() => { history.pushState({}, "", "/problems/two-sum/"); });
  await page.waitForTimeout(5000);
  check("a new problem starts with the card closed", await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".card").hidden));
  const live = (await ping()).live, running = procs();
  check("leaving mid-answer leaves no orphan process", running === live, `${running} processes for ${live} live sessions`);

  // Hints taken on an attempt still count after leaving the problem and coming back.
  await page.evaluate(() => { history.pushState({}, "", "/problems/valid-anagram/"); });
  await page.waitForTimeout(2500);
  await page.keyboard.press("Alt+h");  // a hint straight from the editor
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".ladder")?.dataset.level === "1", null, { timeout: 15000 });
  check("Alt+H asks for a hint from the editor", /Hint 1 of 4/.test(await text(".ask-line")), await text(".ask-line"));
  await page.evaluate(() => { history.pushState({}, "", "/problems/two-sum/"); });
  await page.waitForTimeout(2500);
  await page.evaluate(() => { history.pushState({}, "", "/problems/valid-anagram/"); });
  await page.waitForTimeout(3000);
  await page.keyboard.press("Alt+k");
  await page.waitForTimeout(500);
  check("hints survive leaving and coming back", await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".ladder")?.dataset.level === "1"));

  // An again (the loop): a problem that beat them, back to be written from a blank editor. Pair says so in the corner
  // and its header, offers Start from blank, and that puts LeetCode's own starter in place of what's in the editor,
  // as one edit that Ctrl+Z takes back. (run.py's scratch log has Kth Smallest failed yesterday.)
  await page.evaluate(() => { history.pushState({}, "", "/problems/kth-smallest-element-in-a-bst/"); });
  await page.waitForFunction(() => /Again( today)?:/.test(document.querySelector("pair-helper")?.shadowRoot?.querySelector(".title")?.title || ""), null, { timeout: 15000 }).catch(() => {});
  const ttl = await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".title").title);
  check("an again is named as one in Pair's header", /Again( today)?: redo from blank/.test(ttl), ttl);
  check("and in the corner, with how to clear the editor", /Start from blank/.test(await text(".tip")), await text(".tip"));
  const code = () => page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue());
  const before = await code();
  await page.keyboard.press("Alt+k");
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector('[data-action="blank"]'), null, { timeout: 5000 }).catch(() => {});
  const blankChip = await shadow('[data-action="blank"]');
  check("Start from blank is offered on an again", !!(await blankChip.evaluate((b) => !!b)));
  if (await blankChip.evaluate((b) => !!b)) {
    await blankChip.evaluate((b) => b.click());
    await page.waitForFunction((b) => {
      const v = monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue();
      return v !== b;
    }, before, { timeout: 10000 }).catch(() => {});
    const after = await code();
    // In whatever language the editor is in (a signed-out test browser gets C++): this problem's own starter.
    check("it puts LeetCode's starter for this problem in the editor", /kthSmallest/.test(after) && after !== before && !/seen = \{\}/.test(after), after.slice(0, 160));
    check("and says how to get the old code back", /Ctrl\+Z/.test(await text(".tip")), await text(".tip"));
    await page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").trigger("test", "undo"));
    check("one undo brings the old code back", (await code()) === before);
  }
  await page.screenshot({ path: path.join(OUT, "9-again.png") });

  fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 2));
  console.log(`\n${results.filter((r) => r.ok).length}/${results.length} passed; screenshots in ${OUT}`);
  await ctx.close();
  process.exit(results.every((r) => r.ok) ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
