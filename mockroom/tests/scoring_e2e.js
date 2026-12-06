// End-to-end check of scoring in the background: a round ends, the wait offers the rest of the app, the nav shows
// the clock, and a notice says when the scorecard is in, wherever the user is. It also checks the round's own page shows
// the report by itself, a hidden tab gets a system notification, and a room restarted mid-scoring says so instead
// of waiting forever. It starts its own Mock Room on a test port with the stand-in Claude and a scratch folder, so
// nothing touches their real rounds, log or subscription:
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/scoring_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "scoring-e2e-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.SCORING_PORT || 8771);
const BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "scoring-data-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const env = { ...process.env, MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"),
  MOCKROOM_SESSIONS: path.join(scratch, "mocks"), MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"),
  PREP_LOG: path.join(scratch, "log.tsv"), PAIR_JOURNAL: path.join(scratch, "pair.jsonl"),
  PAIR_SESSIONS: path.join(scratch, "pair"), PRACTICE_STATE: path.join(scratch, "practice.jsonl"),
  REPS_STATE: path.join(scratch, "reps.jsonl"), ACTIVITY_LOG: path.join(scratch, "activity.jsonl"),
  FAKE_CLAUDE_DELAY: "0.01", FAKE_CODING_PAD: "1", FAKE_SCORECARD: "1", FAKE_SCORE_DELAY: "7" };
let server;
async function startServer() {
  server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env });
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) return; } catch (_) {} await sleep(200); }
}

(async () => {
  await startServer();
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "scoring-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  // "Browse the app meanwhile" asks to notify once; answered, as the user would the first time.
  await ctx.grantPermissions(["notifications"], { origin: BASE });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => { if (!(e.message === "Canceled" && /monaco-editor/.test(e.stack || ""))) errors.push(e.message); });
  await page.addInitScript(() => { try { localStorage.setItem("mockroom.editor", JSON.stringify("coderpad")); } catch (_) {} });
  // A real round is too short to score in a test's few seconds; ask the server to score it anyway.
  await page.route("**/api/end", async (r) => r.continue({ postData: JSON.stringify({ ...JSON.parse(r.request().postData() || "{}"), score_anyway: true }) }));

  async function playRound() {
    await page.goto(BASE + "/?mode=coding&fresh=" + Date.now());
    await page.waitForSelector("#sheet:not([hidden])", { timeout: 10000 });
    await page.click("#start");
    await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
    await page.waitForFunction(() => st.turnId >= 1 && !st.inflight, null, { timeout: 20000 }).catch(() => {});
    const t0 = Date.now();
    await page.evaluate(() => { endInterview(); });
    await page.waitForSelector("#scoring-away:not([hidden])", { timeout: 10000 });
    return { took: Date.now() - t0, id: await page.evaluate(() => location.hash.replace("#/round/", "")) };
  }

  // ---- 1. leave the wait, and hear about it elsewhere ----
  const one = await playRound();
  check("the round ends at once, without waiting on the scorers", one.took < 4000, `${one.took} ms`);
  check("the wait takes the round's own address", /^\d{4}-\d{2}-\d{2}-\d{6}-coding/.test(one.id), one.id);
  check("the wait offers the rest of the app", await page.isVisible("#scoring-browse"));
  await page.screenshot({ path: path.join(OUT, "1-wait.png") });
  await page.click("#scoring-browse");
  await page.waitForSelector("#today:not([hidden])", { timeout: 10000 });
  await page.waitForSelector("#nav-scoring:not([hidden])", { timeout: 6000 }).catch(() => {});
  const pill = await page.evaluate(() => ({ shown: !document.getElementById("nav-scoring").hidden,
    text: document.getElementById("nav-scoring").textContent, href: document.getElementById("nav-scoring").getAttribute("href") }));
  check("elsewhere, the nav shows the round being scored, with its clock", pill.shown && /Scoring\s*\d+:\d\d/.test(pill.text) && pill.href === `#/round/${one.id}`, JSON.stringify(pill));
  await page.screenshot({ path: path.join(OUT, "2-today-pill.png") });
  await page.click('a[data-route="reps"]');  // the user keeps browsing; the watch goes with them
  await page.waitForSelector("#app-notices .notice", { timeout: 30000 }).catch(() => {});
  const note = await page.evaluate(() => document.querySelector("#app-notices .notice")?.textContent || "");
  check("when it's in, a notice says so, with the verdict", /Coding round: Hire/.test(note), note.trim());
  check("and the nav pill is gone", await page.evaluate(() => document.getElementById("nav-scoring").hidden));
  await page.screenshot({ path: path.join(OUT, "3-notice.png") });
  await page.click("#app-notices .notice-action");
  await page.waitForSelector("#results:not([hidden]) .verdict-word", { timeout: 10000 }).catch(() => {});
  await page.waitForSelector("#app-notices .notice", { state: "detached", timeout: 3000 }).catch(() => {});
  check("its button opens the scorecard", /Hire/.test(await page.textContent("#scorecard")) && (await page.locator("#app-notices .notice").count()) === 0,
    (await page.textContent("#scorecard")).trim().slice(0, 60));

  // ---- 2. staying on the wait: the report shows by itself, with no notice ----
  await playRound();
  await page.waitForSelector("#results-foot:not([hidden])", { timeout: 30000 }).catch(() => {});
  check("waiting on the page, the report replaces the wait", /Hire/.test(await page.textContent("#scorecard")) && await page.isHidden("#scoring"));
  check("and no notice tells them what's already on screen", (await page.locator("#app-notices .notice").count()) === 0);
  // Once scored, the coach works out what the round changes (coach.py), and the report fills that in by itself.
  await page.waitForSelector('#lesson[data-state="ready"]', { timeout: 30000 }).catch(() => {});
  const lesson = await page.evaluate(() => document.getElementById("lesson")?.textContent || "");
  check("then the report shows what changes in their practice, by itself", /Changes to your practice/.test(lesson) && /Grow and shrink a window/.test(lesson), lesson.slice(0, 160));
  check("a Hire round's problem doesn't come back", !/from blank/.test(lesson));
  check("the tests never write the real deck", !fs.existsSync(path.join(ROOT, "reps/python/py-no-shadow.py")));

  // ---- 3. a hidden tab gets a system notification ----
  await playRound();
  await page.click("#scoring-browse");
  await page.waitForSelector("#today:not([hidden])", { timeout: 10000 });
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", { get: () => true, configurable: true });
    window.__shown = [];
    window.Notification = class { constructor(t, o) { window.__shown.push(t + ": " + o.body); } static get permission() { return "granted"; } close() {} };
  });
  await page.waitForFunction(() => window.__shown.length > 0, null, { timeout: 30000 }).catch(() => {});
  const sys = await page.evaluate(() => window.__shown);
  check("a hidden tab gets a system notification too", sys.length === 1 && /Scorecard ready: .*Hire/.test(sys[0]), JSON.stringify(sys));

  // ---- 4. the room restarted mid-scoring: said, not waited on forever ----
  const four = await playRound();
  await page.click("#scoring-browse");
  await page.waitForSelector("#today:not([hidden])", { timeout: 10000 });
  await page.waitForSelector("#nav-scoring:not([hidden])", { timeout: 6000 }).catch(() => {});  // the watch is running
  server.kill("SIGKILL");
  await sleep(500);
  await startServer();
  await page.waitForSelector("#app-notices .notice", { timeout: 20000 }).catch(() => {});
  const lost = await page.evaluate(() => document.querySelector("#app-notices .notice")?.textContent || "");
  if (!/Scoring failed/.test(lost)) console.log("debug:", JSON.stringify(await page.evaluate(async (id) => ({ watched: store.get("scoring", []),
    session: await post("/api/session", { id }).then((r) => r.json()).catch((e) => String(e)), hash: location.hash }), four.id)).slice(0, 900));
  check("a scoring cut off by a restart is reported", /Scoring failed/.test(lost), lost.trim());
  await page.goto(`${BASE}/#/round/${four.id}`);
  await page.waitForSelector("#results-foot:not([hidden])", { timeout: 10000 }).catch(() => {});
  check("and the round says why it has no scorecard", /app restarted/.test(await page.textContent("#scorecard")), (await page.textContent("#scorecard")).trim().slice(0, 100));
  await page.goto(`${BASE}/#/history`);
  await page.waitForSelector("#history:not([hidden]) .verdict-chip", { timeout: 10000 }).catch(() => {});
  const chips = await page.evaluate(() => [...document.querySelectorAll("#history .verdict-chip")].map((c) => c.textContent));
  check("history marks it as stopped, not too short", chips.includes("Scoring stopped"), JSON.stringify(chips));

  check("no page errors", errors.length === 0, errors.slice(0, 4).join(" | "));
  await ctx.close();
  server.kill();
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server && server.kill(); process.exit(1); });
