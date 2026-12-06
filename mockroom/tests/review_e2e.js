// End-to-end check of going back over a round: the review on a report, the answer key being written, practice with
// its check, and starting a retake. It builds its own rounds in a scratch folder and starts its own Mock Room on a
// test port with the stand-in Claude, so nothing it does touches their real rounds, log or subscription:
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/review_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "review-e2e-"));
const PORT = Number(process.env.REVIEW_PORT || 8767);
const BASE = `http://127.0.0.1:${PORT}`;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

// ---- fixtures: three saved rounds, as the room writes them ----
const SCRATCH = fs.mkdtempSync(path.join(os.tmpdir(), "review-data-"));
const MOCKS = path.join(SCRATCH, "mocks");
const FE = "2026-11-10-100000-frontend", FE_OLD = "2026-11-09-100000-frontend", PY = "2026-11-08-100000-coding";
const PART1 = 'Part 1: User search\n\nBuild a search box that shows matching users as you type.\n\n- A text input labeled "Search users".\n- Show each user\'s name and email.';
const PART2 = "Part 2: Make it hold up\n\n- While a search is in flight, show that it's loading.\n- The list must match the box, even with slow responses.";
const MY_JSX = 'function App() {\n  const [query, setQuery] = useState();\n  const [result, setResult] = useState(null);\n  async function handleSearch(e) {\n    setQuery(e.target.value);\n    const res = await api.get(`/users?q=${e.target.value}`);\n    setResult(res);\n  }\n  return (\n    <div className="p-4">\n      <input placeholder="Search users" value={query} onChange={handleSearch} />\n      {result && result.map((r) => <div>{r.name}</div>)}\n    </div>\n  );\n}\n';
const CARD = (verdict, topic) => `**Verdict:** ${verdict}. Something was missing.\n\n**Scores**\n- Correctness: **1**. The guard never fires.\n\n**Fix first:** Name the states before coding.\n\n\`\`\`json\n{"verdict": "${verdict}", "scores": {"correctness": 1}, "topic": "${topic}", "fix_first": "Name the states before coding.", "units": [], "unit_passed": null}\n\`\`\`\n`;
function round(name, { mode, parts, code, codeFile, meta }) {
  const d = path.join(MOCKS, name);
  fs.mkdirSync(d, { recursive: true });
  const title = mode === "frontend" ? "Front-end (React)" : "Coding";
  fs.writeFileSync(path.join(d, "events.jsonl"), parts.map((p) => JSON.stringify({ t: p.t, who: "pad", text: p.text })).join("\n") + "\n");
  fs.writeFileSync(path.join(d, "transcript.md"), `# ${title} mock, ${name}\n\n- Round: ${title}, 30 min planned, 28:00 actual\n- Company: none\n\n## Pad\n${parts.map((p) => p.text).join("\n\n")}\n\n## Transcript\n${parts.map((p) => `- [${Math.floor(p.t / 60)}:${String(p.t % 60).padStart(2, "0")}] **(pad):** ${p.text}`).join("\n")}\n- [1:00] **Candidate:** I'll start with the input.\n`);
  fs.writeFileSync(path.join(d, codeFile), code);
  fs.writeFileSync(path.join(d, "scorecard.md"), CARD("Lean no hire", mode === "frontend" ? "user search" : "sorting"));
  if (meta) fs.writeFileSync(path.join(d, "round.json"), JSON.stringify(meta));
}
round(FE, { mode: "frontend", parts: [{ t: 6, text: PART1 }, { t: 600, text: PART2 }], code: MY_JSX, codeFile: "App.jsx" });
round(FE_OLD, { mode: "frontend", parts: [{ t: 6, text: PART1 }], code: MY_JSX, codeFile: "App.jsx" });
round(PY, { mode: "coding", parts: [{ t: 8, text: "Sort a list of integers.\n\nExample: [2, 1] -> [1, 2]\n\n  def solve(xs: list[int]) -> list[int]:" }], code: "def solve(xs):\n    return xs\n", codeFile: "solution.py",
  meta: { mode: "coding", problem: { name: "Two Sum", leetcode_slug: "two-sum", neetcode_slug: "two-integer-sum", difficulty: "Easy", tier: "75", category: "Arrays & Hashing" } } });
fs.writeFileSync(path.join(SCRATCH, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)

const env = { ...process.env, MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"),
  MOCKROOM_SESSIONS: MOCKS, MOCKROOM_MOCKS_LOG: path.join(SCRATCH, "mocks.md"),
  PREP_LOG: path.join(SCRATCH, "log.tsv"), PAIR_JOURNAL: path.join(SCRATCH, "pair.jsonl"),
  PRACTICE_STATE: path.join(SCRATCH, "practice.jsonl"), FAKE_CLAUDE_DELAY: "1.5" };
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { env, stdio: ["ignore", "pipe", "pipe"] });
let serverLog = "";
server.stdout.on("data", (b) => { serverLog += b; });
server.stderr.on("data", (b) => { serverLog += b; });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "review-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1360, height: 900 },
    // Starting a retake asks for the mic first; a fake one answers instead of a permission prompt.
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  const page = await ctx.newPage();
  const errors = [];
  // Disposing a Monaco editor cancels its own pending work with a "Canceled" rejection (Monaco's, not ours; the
  // page keeps it out of the console, but the devtools protocol still reports it). Anything else is a real error.
  page.on("pageerror", (e) => {
    if (e.message === "Canceled" && /monaco-editor/.test(e.stack || "")) return;
    errors.push(`[after "${(results[results.length - 1] || {}).name}"] ` + e.message + " @ " + (e.stack || "").split("\n").slice(1, 4).join(" < "));
  });
  const api = (route, body) => page.evaluate(async ([r, b]) => { const res = await post(r, b); return { status: res.status, ...(await res.json()) }; }, [route, body]);
  await page.goto(BASE + "/");
  await page.waitForFunction(() => typeof post === "function" && document.getElementById("home") && !document.getElementById("home").hidden);

  // ---- the answer key, written through the API ----
  let a = await api("/api/answer", { id: FE, write: true });
  check("asking for an answer key starts writing it", a.status === "writing", a.status);
  for (let i = 0; i < 40 && a.status === "writing"; i++) { await sleep(500); a = await api("/api/answer", { id: FE }); }
  check("the answer key arrives", a.status === "ready" && a.code && a.requirements.length === 3, a.status);
  check("a front-end key isn't run on the server", a.verified === null);
  let p = await api("/api/answer", { id: PY, write: true });
  for (let i = 0; i < 40 && p.status === "writing"; i++) { await sleep(500); p = await api("/api/answer", { id: PY }); }
  check("a Python key is run and passes its own tests", p.status === "ready" && p.verified === true, `${p.status} ${p.verified} ${p.check_output}`);
  check("a bad round id is refused", (await api("/api/answer", { id: "../../etc" })).status === 400);

  // ---- the review on a report ----
  await page.goto(`${BASE}/#/round/${FE}`);
  await page.waitForSelector("#review .req-list li", { timeout: 10000 });
  check("the report has the review, titled by the answer key", (await page.textContent("#review .review-title")) === "Fake user search");
  check("both parts of the pad are there", (await page.locator("#review .pad-part").count()) === 2);
  check("every requirement is listed with where their code stands", (await page.locator("#review .req-list li").count()) === 3
    && (await page.getAttribute("#review .req-list li:nth-child(3)", "data-status")) === "missed");
  const marked = await page.locator('#review .code-lines li[data-tone="bad"]').count();
  check("their code has the fix's line marked", marked === 1, String(marked));
  await page.click("#review .note-card");
  await page.waitForTimeout(150);
  check("clicking a fix flashes its line", (await page.locator("#review .code-lines li.flash").count()) === 1);
  await page.screenshot({ path: path.join(OUT, "1-review.png"), fullPage: true });
  await page.click('#review .compare-bar [role="radio"]:nth-child(3)');
  check("the answer key shows in the same window", (await page.textContent("#review .window-title")) === "answer.jsx"
    && (await page.locator('#review .code-lines li[data-tone="good"]').count()) === 1);
  await page.click("#review .run-toggle");
  await page.click('#review .run-box [role="radio"]:nth-child(3)');  // Out of order: slow, and never fails
  const frame = page.frameLocator("#review .run-box iframe");
  await frame.locator("input").waitFor({ timeout: 15000 });
  await frame.locator("input").fill("ava");
  await frame.locator("li").first().waitFor({ timeout: 8000 });
  check("the answer key runs live against the fake API", (await frame.locator("li").count()) >= 1, await frame.locator("li").first().textContent());
  check("the network switch says what it's doing", /out of order/.test(await page.textContent("#review .run-note")));
  check("the history says there's no practice yet", /No attempts yet/.test(await page.textContent("#review .review-history")));

  // ---- an older round without a key ----
  await page.goto(`${BASE}/#/round/${FE_OLD}`);
  await page.waitForSelector("#review .answer-wait button", { timeout: 10000 });
  check("an older round offers to write its key", /No answer key yet/.test(await page.textContent("#review .answer-wait")));
  await page.click("#review .answer-wait button");
  await page.waitForSelector("#review .wait-dot", { timeout: 3000 }).catch(() => {});
  check("writing shows while it's being written", (await page.locator("#review .wait-dot").count()) === 1);
  await page.waitForSelector("#review .req-list li", { timeout: 15000 });
  check("the key replaces the wait by itself", (await page.locator("#review .req-list li").count()) === 3);

  // ---- practice ----
  await page.goto(`${BASE}/#/practice/${FE}`);
  await page.waitForFunction(() => pr.editor && pr.editor.ed, null, { timeout: 20000 });
  check("practice opens with the editor and the problem", /User search/.test(await page.textContent("#pr-pad")));
  check("part 2 waits until they ask", (await page.locator("#pr-pad .part-locked").count()) === 1 && !/Make it hold up/.test(await page.textContent("#pr-pad")));
  await page.click("#pr-pad .part-locked button");
  check("showing part 2 adds it", /Make it hold up/.test(await page.textContent("#pr-pad")));
  await page.waitForTimeout(2200);
  check("the clock runs", (await page.textContent("#pr-timer")) !== "0:00", await page.textContent("#pr-timer"));
  await page.evaluate(() => pr.editor.ed.setValue("function App() {\n  return <p>draft kept</p>;\n}\n"));
  await page.waitForTimeout(1000);
  await page.reload();
  await page.waitForFunction(() => pr.editor && pr.editor.ed, null, { timeout: 20000 });
  check("the draft survives a reload", /draft kept/.test(await page.evaluate(() => pr.editor.value)));
  await page.click("#pr-load-mine");
  await page.waitForSelector("#alert[open]");
  await page.waitForTimeout(300);  // the alert animates in
  await page.click('#alert [value="confirm"]');
  // The dialog reports its answer a moment after the click (its close event is a task of its own).
  await page.waitForFunction(() => pr.editor.value === pr.review.code, null, { timeout: 2000 }).catch(() => {});
  const loaded = await page.evaluate(() => ({ value: pr.editor.value, model: pr.editor.ed.getValue(), code: pr.review.code }));
  check("loading the interview code puts it in the editor", loaded.value === loaded.code,
    loaded.value === loaded.code ? "" : JSON.stringify({ value: loaded.value.slice(0, 60), model: loaded.model.slice(0, 60), code: loaded.code.slice(0, 60) }));
  await page.click("#pr-check");
  await page.waitForSelector("#pr-checkbox .check-wait", { timeout: 3000 }).catch(() => {});
  check("checking shows progress", (await page.locator("#pr-checkbox .check-wait").count()) === 1);
  await page.waitForSelector("#pr-checkbox .check-result", { timeout: 15000 });
  check("the check lists every requirement", (await page.locator("#pr-checkbox .req-list li").count()) >= 3, await page.textContent("#pr-checkbox .check-tally"));
  check("last time's mistakes are checked", /mistake/.test(await page.textContent("#pr-checkbox .check-tally")));
  check("the attempt's bug is marked in the editor", (await page.evaluate(() => pr.decorations.reduce((n, [, ids]) => n + ids.length, 0))) === 1);
  await page.screenshot({ path: path.join(OUT, "2-practice-check.png") });
  await page.click('.practice-tabs [role="radio"]:nth-child(4)');
  await page.waitForSelector("#alert[open]");
  await page.waitForTimeout(300);
  await page.click('#alert [value="confirm"]');
  await page.waitForSelector("#pr-answer .code-view", { timeout: 3000 });
  check("the answer key opens after asking", (await page.locator("#pr-answer .code-lines li").count()) > 5);
  await page.goto(`${BASE}/#/round/${FE}`);
  await page.waitForSelector("#review .attempt-row", { timeout: 10000 });
  check("the report lists the attempt", /of \d/.test(await page.textContent("#review .attempt-row")));

  // ---- Python ----
  await page.goto(`${BASE}/#/round/${PY}`);
  await page.waitForSelector("#review .h3-links a", { timeout: 10000 });
  check("a bank problem links to LeetCode", /leetcode\.com\/problems\/two-sum/.test(await page.getAttribute("#review .h3-links a", "href")));
  await page.goto(`${BASE}/#/practice/${PY}`);
  await page.waitForFunction(() => pr.editor && pr.editor.ed, null, { timeout: 20000 });
  // Practice starts as LeetCode does, from the pad's signature; the answer key shows the solution, not its self-check.
  check("practice starts from the pad's signature", await page.evaluate(() => pr.editor.ed.getValue())
    === "# Ctrl+Shift+Enter runs this file.\ndef solve(xs: list[int]) -> list[int]:\n    pass\n", JSON.stringify(await page.evaluate(() => pr.editor.ed.getValue())));
  const key = await page.evaluate(async () => {
    await post("/api/answer", { id: pr.id, write: true });
    for (let i = 0; i < 60; i++) {
      const a = await (await post("/api/answer", { id: pr.id })).json();
      if (a.status === "ready" || a.status === "failed") return a;
      await new Promise((r) => setTimeout(r, 250));
    }
    return null;
  });
  check("the answer key shows the solution without its self-check", key && key.status === "ready" && !/__main__|all tests passed/.test(key.code)
    && /def solve/.test(key.code), JSON.stringify(key && (key.code || key.status)));
  await page.evaluate(() => pr.editor.ed.setValue("print(sum([2, 3]))\n"));
  await page.click("#pr-run .run-go");
  await page.waitForFunction(() => /5/.test(document.querySelector("#pr-run .console").textContent), null, { timeout: 10000 }).catch(() => {});
  check("practice runs Python", (await page.textContent("#pr-run .console")).trim() === "5", await page.textContent("#pr-run .console"));

  // ---- a saved report, then "New interview" and a round in the same page: the old report must not linger ----
  await page.goto(`${BASE}/#/round/${FE}`);
  await page.waitForSelector("#review .req-list li", { timeout: 10000 });
  await page.click("#again");
  await page.waitForSelector("#home:not([hidden])");
  await page.evaluate(() => openSheet("coding"));
  await page.route("**/api/end", async (r) => { await sleep(2500); await r.continue(); });  // hold the scoring
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
  await page.waitForTimeout(1500);
  // Whichever editor it is must load: Neovim's xterm.js has to be a global although practice put Monaco's loader on
  // this page.
  await page.waitForFunction(() => st.editor && (st.editor.term || st.editor.ed), null, { timeout: 15000 }).catch(() => {});
  check("after practice, the next round's editor still loads", await page.evaluate(() => !!(st.editor && (st.editor.term || st.editor.ed)) && (!st.editor.term || typeof Terminal === "function")));
  await page.evaluate(() => { endInterview(); });
  await page.waitForSelector("#results:not([hidden]) #scoring:not([hidden])", { timeout: 5000 });
  const stale = await page.evaluate(() => ({ card: document.getElementById("scorecard").textContent.trim(),
    review: !!document.getElementById("review"), talk: !document.getElementById("talk-open").hidden }));
  check("while a new round is scored, the last report's verdict, review and Talk aren't showing",
    !stale.card && !stale.review && !stale.talk, JSON.stringify(stale).slice(0, 160));
  await page.waitForSelector("#results-foot:not([hidden])", { timeout: 15000 });
  check("its own result replaces the wait", !/Lean no hire/.test(await page.textContent("#scorecard")), (await page.textContent("#scorecard")).trim().slice(0, 80));
  await page.unroute("**/api/end");
  await page.goto(BASE + "/?fresh=1");  // a used room page reloads anyway; start the retake from a clean one

  // ---- a retake ----
  let startBody = null;
  await page.route("**/api/start", async (r) => { startBody = JSON.parse(r.request().postData() || "{}"); await r.fulfill({ status: 400, json: { error: "stopped by the test" } }); });
  await page.goto(`${BASE}/?mode=frontend&retake=${FE}`);
  await page.waitForSelector("#sheet:not([hidden]) #retake-note:not([hidden])", { timeout: 10000 });
  check("a retake opens the sheet with its note", /retake of your/i.test(await page.textContent("#retake-note")));
  check("the problem can't be changed on a retake", await page.locator("#topic-wrap").isHidden());
  await page.click("#start");
  await page.waitForSelector("#start-error:not([hidden])", { timeout: 15000 });
  check("starting sends the round to retake", startBody && startBody.retake === FE, JSON.stringify(startBody));

  check("no page errors", errors.length === 0, errors.join(" | "));
  await ctx.close();
  server.kill();
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} passed; screenshots in ${OUT}`);
  if (failed.length) console.log("server log tail:\n" + serverLog.slice(-1500));
  fs.rmSync(SCRATCH, { recursive: true, force: true });
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
