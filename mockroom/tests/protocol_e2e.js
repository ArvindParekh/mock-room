// End-to-end check of the protocol, practiced (scripts/protocol.py, protocol.js, the room's drills): the Protocol
// page and its order, an edge hunt graded against the almost-right solutions (with a wrong expectation and a miss),
// the blind-spot list that follows, both drills through the room (an Opening, and a Testing drill whose editor starts
// from the almost-right solution), and their move-by-move report. Its own server on a test port, the stand-in
// Claude, scratch state: nothing touches their data.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/protocol_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "protocol-e2e-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.PROTOCOL_PORT || 8775);
const BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "protocol-data-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
// One hunt only, so which problem a drill draws is known.
fs.mkdirSync(path.join(scratch, "edges"));
fs.copyFileSync(path.join(ROOT, "protocol/edges/longest-run.py"), path.join(scratch, "edges/longest-run.py"));
const env = { ...process.env, MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"),
  MOCKROOM_SESSIONS: path.join(scratch, "mocks"), MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"),
  PREP_LOG: path.join(scratch, "log.tsv"), PAIR_JOURNAL: path.join(scratch, "pair.jsonl"),
  PAIR_SESSIONS: path.join(scratch, "pair"), PRACTICE_STATE: path.join(scratch, "practice.jsonl"),
  REPS_STATE: path.join(scratch, "reps.jsonl"), ACTIVITY_LOG: path.join(scratch, "activity.jsonl"),
  LESSONS_STATE: path.join(scratch, "lessons.jsonl"), PROTOCOL_STATE: path.join(scratch, "protocol.jsonl"),
  PROTOCOL_EDGES: path.join(scratch, "edges"), FAKE_CLAUDE_DELAY: "0.01", FAKE_CODING_PAD: "1" };
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: ["ignore", "ignore", "pipe"], env });
let serverLog = "";
server.stderr.on("data", (b) => { serverLog += b; });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "protocol-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => { if (!(e.message === "Canceled" && /monaco-editor/.test(e.stack || ""))) errors.push(e.message); });
  await page.addInitScript(() => { try { localStorage.setItem("mockroom.editor", JSON.stringify("coderpad")); } catch (_) {} });
  const text = (sel) => page.evaluate((s) => document.querySelector(s)?.textContent || "", sel);

  // ---- 1. the page ----
  await page.goto(`${BASE}/#/protocol`);
  await page.waitForSelector("#pt-focus .cta", { timeout: 15000 });
  check("the nav has Protocol, current", await page.evaluate(() => document.querySelector('.nav-links a[data-route="protocol"]').getAttribute("aria-current") === "page"));
  check("the order is laid out in five parts", (await page.locator("#pt-phases > li").count()) === 5 && /print\(out == expected\)/.test(await text("#pt-phases")));
  check("today's hunt is offered", /Longest run under a limit/.test(await text("#pt-focus")));
  check("both drills are offered", (await page.locator("#pt-drills .pt-drill").count()) === 2);
  await page.screenshot({ path: path.join(OUT, "1-protocol.png"), fullPage: true });

  // ---- 2. a hunt: one wrong expectation, some misses ----
  await page.click("#pt-focus .cta");
  await page.waitForFunction(() => ht.editor && ht.editor.ed, null, { timeout: 25000 });
  check("the hunt shows the problem and starts from the example", /longest run of consecutive amounts/.test(await text("#ht-prompt"))
    && await page.evaluate(() => /assert longest_run\(\[2, 1, 3, 1\], 4\) == 2/.test(ht.editor.ed.getValue())));
  await page.evaluate(() => ht.editor.ed.setValue(ht.editor.ed.getValue() + "assert longest_run([], 4) == 0\nassert longest_run([1, 2, 3], 10) == 3\nassert longest_run([5], 4) == 1\n"));
  await page.click("#ht-check");
  await page.waitForSelector(".ht-muts", { timeout: 30000 });
  const side = await text("#ht-side");
  check("it says what was caught and what wasn't", /2 of 5 caught/.test(await text("#ht-side-title")), await text("#ht-side-title"));
  check("a wrong expectation shows what the right answer is", /The correct answer is 0/.test(side));
  check("each miss is named by its kind, with why", /exactly at the limit/.test(side) && /never counts/.test(side));
  await page.screenshot({ path: path.join(OUT, "2-hunt.png") });
  await page.goto(`${BASE}/#/protocol`);
  await page.waitForSelector("#pt-kinds .pt-kind", { timeout: 10000 }).catch(() => {});
  const kinds = await page.evaluate(() => [...document.querySelectorAll("#pt-kinds .pt-kind")].map((r) => r.textContent));
  check("the edge list shows each kind they faced, worst first", kinds.length === 5 && /0 of 1/.test(kinds[0]) && /1 of 1/.test(kinds[kinds.length - 1]), JSON.stringify(kinds));
  check("a hunt done today isn't offered again today", !/Start/.test(await text("#pt-focus .cta")) || /Done today/.test(await text("#pt-focus")));

  // ---- 3. an Opening drill through the room ----
  await page.route("**/api/end", async (r) => r.continue({ postData: JSON.stringify({ ...JSON.parse(r.request().postData() || "{}"), score_anyway: true }) }));
  await page.locator("#pt-drills .pt-drill", { hasText: "Opening" }).locator("button").click();
  await page.waitForSelector("#sheet:not([hidden]) #drill-note:not([hidden])", { timeout: 10000 });
  check("the sheet says it's an Opening drill, 12 minutes, with no problem to choose",
    /Opening drill/.test(await text("#drill-note")) && (await page.inputValue("#minutes")) === "12" && await page.isHidden("#problem-wrap"));
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
  check("the room says it's a drill, with no pacing guide (it's one part already)", /Opening drill/.test(await text("#round-name")) && await page.isHidden("#round-phase"));
  const prompt = fs.readFileSync(path.join(scratch, "mocks", fs.readdirSync(path.join(scratch, "mocks")).find((d) => /opening/.test(d)), "system-prompt.md"), "utf8");
  check("the interviewer is told to leave the constraints off and stop before code", /Leave out\*\* the input sizes/.test(prompt) && /That's where this drill stops/.test(prompt)
    && /kinds of edge case this input calls for/.test(prompt));
  await page.waitForFunction(() => st.turnId >= 1 && !st.inflight, null, { timeout: 20000 }).catch(() => {});
  await page.evaluate(() => endInterview());
  await page.waitForSelector("#scorecard .dm-map", { timeout: 30000 }).catch(() => {});
  check("its report is move by move, on its minutes", /2 of 4/.test(await text(".verdict-word")) && (await page.locator(".dm-mark").count()) === 3
    && /Asked about input size/.test(await text(".dm-missed-row")));
  check("with the edge cases it raised and missed", /You raised 1 of 2/.test(await text("#scorecard")));
  check("a drill's report has no answer key, practice or retake", !(await page.locator("#review").count()) && /Opening drill/.test(await text("#results-meta")));

  await page.screenshot({ path: path.join(OUT, "3-opening-report.png"), fullPage: true });

  // ---- 4. a Testing drill: the editor starts from the almost-right solution ----
  await page.goto(`${BASE}/?fresh=1#/protocol`);
  await page.waitForSelector("#pt-drills .pt-drill");
  await page.locator("#pt-drills .pt-drill", { hasText: "Testing" }).locator("button").click();
  await page.waitForSelector("#sheet:not([hidden]) #drill-note:not([hidden])", { timeout: 10000 });
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
  await page.waitForFunction(() => st.editor && st.editor.ed && /def longest_run/.test(st.editor.ed.getValue()), null, { timeout: 20000 }).catch(() => {});
  const code = await page.evaluate(() => st.editor && st.editor.ed ? st.editor.ed.getValue() : "");
  check("the editor holds an almost-right solution, under the task's name, without its giveaway docstring",
    /def longest_run\(amounts: list\[int\], limit: int\) -> int:/.test(code) && !/"""/.test(code) && /for r in range/.test(code), code.slice(0, 200));
  await page.evaluate(() => endInterview());
  await page.waitForSelector("#scorecard .dm-map", { timeout: 30000 }).catch(() => {});
  const dir = path.join(scratch, "mocks", fs.readdirSync(path.join(scratch, "mocks")).find((d) => /testing/.test(d)));
  check("the scorer got the objective check of their final code", /Objective check|Testing drill/.test(await text(".drill-hero"))
    && fs.existsSync(path.join(dir, "debriefed")));
  // ---- 5. History and the page ----
  await page.goto(`${BASE}/?fresh=2#/history`);
  await page.waitForSelector("#history .row-item", { timeout: 10000 });
  const rows = await page.evaluate(() => [...document.querySelectorAll("#history .row-item")].map((r) => r.textContent));
  check("History lists drills by name, with their moves", rows.some((r) => /Opening drill/.test(r) && /2 of 4 moves/.test(r)) && rows.some((r) => /Testing drill/.test(r)), JSON.stringify(rows).slice(0, 300));
  await page.goto(`${BASE}/#/protocol`);
  await page.waitForSelector("#pt-rounds-card:not([hidden]) .pt-kind", { timeout: 10000 }).catch(() => {});
  check("Protocol shows the moves across drills", /Restated the problem/.test(await text("#pt-rounds")) && /Compared exactly/.test(await text("#pt-rounds")));
  await page.screenshot({ path: path.join(OUT, "4-protocol-after.png"), fullPage: true });

  // ---- 6. Today's strip, and the pacing guide in a real coding round ----
  await page.goto(`${BASE}/?fresh=3#/today`);
  await page.waitForSelector("#td-day li", { timeout: 15000 });
  check("Today's strip has the edge hunts, after the reps", /Reps.*Edges/s.test(await text("#td-day")), (await text("#td-day")).slice(0, 120));
  await page.goto(`${BASE}/?mode=coding`);
  await page.waitForSelector("#sheet:not([hidden])", { timeout: 10000 });
  check("a plain round's sheet has no drill note", await page.isHidden("#drill-note"));
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
  await page.waitForSelector("#round-phase:not([hidden])", { timeout: 5000 }).catch(() => {});
  check("a coding round shows where the protocol says to be", /Understand · until 5:00/.test(await text("#round-phase")), await text("#round-phase"));
  await page.evaluate(() => { st.started -= 13 * 60 * 1000; });
  await page.waitForFunction(() => /Code · until 32:00/.test(document.getElementById("round-phase").textContent), null, { timeout: 3000 }).catch(() => {});
  check("and moves on with the clock", /Code · until 32:00/.test(await text("#round-phase")), await text("#round-phase"));
  await page.click("#round-phase");
  check("a click hides it for good", await page.isHidden("#round-phase") && await page.evaluate(() => store.get("phaseGuide", true) === false));
  await page.evaluate(() => { store.set("phaseGuide", true); endInterview(); });
  await page.waitForSelector("#results:not([hidden])", { timeout: 20000 }).catch(() => {});

  // ---- 7. narrow ----
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(`${BASE}/#/protocol`);
  await page.waitForSelector("#pt-focus .pb-lede, #pt-focus .cta", { timeout: 10000 });
  check("no sideways scroll on a phone", await page.evaluate(() => document.documentElement.scrollWidth <= 375), String(await page.evaluate(() => document.documentElement.scrollWidth)));
  await page.screenshot({ path: path.join(OUT, "5-phone.png"), fullPage: true });

  fs.writeFileSync(path.join(OUT, "server.log"), serverLog);
  const real = serverLog.split(/(?=Traceback)/).filter((b) => b.startsWith("Traceback") && !/BrokenPipeError|ConnectionResetError/.test(b));
  check("no server errors", real.length === 0, real.join("").slice(0, 600));
  check("no page errors", errors.length === 0, errors.slice(0, 4).join(" | "));
  await ctx.close();
  server.kill();
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(1); });
