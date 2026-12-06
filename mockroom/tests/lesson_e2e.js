// End-to-end check of the room learning from a round (mockroom/coach.py, scripts/lessons.py): a scored round's
// report works out what changes in their practice, the reps it asked for come first on Reps, a rep written for the
// round lands in the deck only after reps/check.py passes it, the round's problem is back the next day on Today, its
// next problem opens once the redo holds, and every part can be taken out and put back.
//
// It runs on copies: a made-up round (tests/fixtures/round-coding, read only), a copy of the decks (REPS_DIR), and scratch state files,
// with the stand-in Claude, on its own port. Nothing it does touches their rounds, reps, log or subscription.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/lesson_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "lesson-e2e-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.LESSON_PORT || 8773);
const BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

// ---- fixtures: a round that beat them yesterday (tests/fixtures/round-coding, under yesterday's date) ----
// A copy of the files the coach reads, never its practice attempts (the test makes its own).
const SOURCE = path.join(__dirname, "fixtures/round-coding");
const FILES = ["round.json", "events.jsonl", "transcript.md", "scorecard.md", "solution.py", "answer.json", "check.json"];
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "lesson-data-"));
const pad = (n) => String(n).padStart(2, "0");
const y = new Date(Date.now() - 864e5);
const ID = `${y.getFullYear()}-${pad(y.getMonth() + 1)}-${pad(y.getDate())}-154124-coding-acme`;
fs.mkdirSync(path.join(scratch, "mocks", ID), { recursive: true });
for (const f of FILES) if (fs.existsSync(path.join(SOURCE, f))) fs.copyFileSync(path.join(SOURCE, f), path.join(scratch, "mocks", ID, f));
fs.cpSync(path.join(ROOT, "reps"), path.join(scratch, "reps"), { recursive: true });
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const REPS = path.join(scratch, "reps");
const env = { ...process.env, MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"),
  MOCKROOM_SESSIONS: path.join(scratch, "mocks"), MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"),
  PREP_LOG: path.join(scratch, "log.tsv"), PAIR_JOURNAL: path.join(scratch, "pair.jsonl"),
  PAIR_SESSIONS: path.join(scratch, "pair"), PRACTICE_STATE: path.join(scratch, "practice.jsonl"),
  REPS_STATE: path.join(scratch, "reps.jsonl"), ACTIVITY_LOG: path.join(scratch, "activity.jsonl"),
  LESSONS_STATE: path.join(scratch, "lessons.jsonl"), REPS_DIR: REPS, FAKE_COACH_DELAY: "1.5", FAKE_CLAUDE_DELAY: "0.01" };
const realDeck = new Set(fs.readdirSync(path.join(ROOT, "reps/python")));
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: ["ignore", "ignore", "pipe"], env });
let serverLog = "";
server.stderr.on("data", (b) => { serverLog += b; });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lesson-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const text = (sel) => page.evaluate((s) => document.querySelector(s)?.textContent || "", sel);

  // ---- 1. a round scored before the coach: worked out on request ----
  await page.goto(`${BASE}/#/round/${ID}`);
  await page.waitForSelector("#lesson .lesson-start", { timeout: 15000 });
  check("a round with no lesson offers to work it out", /No practice changes for this round yet/.test(await text("#lesson")));
  check("it sits under the verdict, before the evidence", await page.evaluate(() => {
    const l = document.getElementById("lesson"), h = document.querySelector(".report-hero");
    return !!(l && h && (h.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING));
  }));
  await page.click("#lesson .lesson-start");
  await page.waitForSelector('#lesson[data-state="writing"] .lesson-dots', { timeout: 5000 }).catch(() => {});
  check("while it's worked out, it says so", /Working out what to practice/.test(await text("#lesson")));
  await page.screenshot({ path: path.join(OUT, "1-writing.png") });
  await page.waitForSelector('#lesson[data-state="ready"] .lesson-grid', { timeout: 40000 }).catch(() => {});
  const cols = await page.evaluate(() => [...document.querySelectorAll("#lesson .lesson-col h3")].map((h) => h.textContent));
  check("the lesson has the redo, the reps and the next problem", JSON.stringify(cols) === JSON.stringify(["Redo from blank", "Reps added", "Spoken drills · 12 min", "Similar problems"]), JSON.stringify(cols));
  const items = await page.evaluate(() => [...document.querySelectorAll("#lesson .lesson-item-title")].map((a) => a.textContent.trim()));
  check("the reps it asked for, with the one written for the round first", items[1] === "Keep the built-ins: don't name a variable sum"
    && items.includes("Grow and shrink a window") && items.includes("Count down with range"), JSON.stringify(items));
  check("the lesson lays the protocol on the round's minutes", (await page.locator("#lesson .lesson-protocol .dm-mark").count()) === 3
    && /Asked the input size/.test(await text("#lesson .dm-missed-row")) && /2 of 4 on your own · 1 partly or when asked/.test(await text("#lesson .lesson-protocol-head")));
  check("and offers the drill for what slipped", /Opening drill/.test(await text("#lesson")) && /never asked the input size/.test(await text("#lesson")));
  check("each part says why, quoting the round", /You wrote <code>for i in range\(nums\)<\/code>/.test(await page.innerHTML("#lesson")));
  check("the next problem waits for the redo", /once you pass the redo/.test(await text("#lesson")) && items.includes("Minimum Size Subarray Sum"));
  check("the written rep passed the check and is in the deck copy", fs.existsSync(path.join(REPS, "python/py-no-shadow.py"))
    && /written for: /.test(fs.readFileSync(path.join(REPS, "python/py-no-shadow.py"), "utf8")));
  check("the real deck is untouched", fs.readdirSync(path.join(ROOT, "reps/python")).every((f) => realDeck.has(f)) && !fs.existsSync(path.join(ROOT, "reps/python/py-no-shadow.py")));
  await page.locator("#lesson").scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(OUT, "2-lesson.png") });

  // ---- 2. take a part out, put it back ----
  const rangeItem = page.locator(".lesson-item", { hasText: "Count down with range" });
  await rangeItem.hover();
  await rangeItem.locator(".lesson-toggle").click();
  await page.waitForSelector('.lesson-item[data-dropped="true"]', { timeout: 5000 }).catch(() => {});
  check("Remove takes a rep out", (await rangeItem.getAttribute("data-dropped")) === "true" && (await rangeItem.locator(".lesson-toggle").textContent()) === "Put back");
  let reps = await page.evaluate(async () => (await post("/api/reps", {})).json());
  check("and Reps no longer pulls it", !reps.queue.some((q) => q.id === "py-range" && q.routed && q.routed.source === "round"));
  await rangeItem.locator(".lesson-toggle").click();
  await page.waitForFunction(() => document.querySelector(".lesson-item[data-dropped='true']") === null, null, { timeout: 5000 }).catch(() => {});
  reps = await page.evaluate(async () => (await post("/api/reps", {})).json());
  check("Put back brings it back", reps.queue.some((q) => q.id === "py-range" && q.routed && q.routed.source === "round"));

  // ---- 3. Reps: what the round asked for comes first ----
  await page.goto(`${BASE}/#/reps`);
  await page.waitForSelector("#rp-focus .rp-row, #rp-focus h2", { timeout: 15000 });
  const first = reps.queue.slice(0, 4).map((q) => q.id);
  check("the round's reps lead the queue", ["sliding-window", "py-no-shadow"].every((id) => reps.queue.some((q) => q.id === id))
    && reps.queue.filter((q) => q.routed && q.routed.source === "round").length >= 3, JSON.stringify(first));
  const why = await text("#rp-why");
  check("Why these names the round and the moment", /from your Acme coding round .*You wrote `for i in range\(nums\)`/i.test(why), why.slice(0, 200));
  await page.screenshot({ path: path.join(OUT, "3-reps.png") });

  // ---- 4. Today: the round's problem again, from blank ----
  await page.goto(`${BASE}/#/today`);
  await page.waitForSelector("#td-loop .loop-round, #today .loop-round", { timeout: 15000 }).catch(() => {});
  const roundRow = page.locator(".loop-round").first();
  check("Today has the round's problem as an again", (await roundRow.count()) === 1 && /Longest run under a limit/.test(await roundRow.textContent()),
    (await roundRow.count()) ? (await roundRow.textContent()).trim().slice(0, 120) : "none");
  check("it goes to the room's practice page", (await roundRow.locator(".pill").getAttribute("href")) === `/#/practice/${ID}`);
  await roundRow.scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(OUT, "4-today.png") });

  // ---- 5. the redo holds: the next problem opens ----
  const pr = path.join(scratch, "mocks", ID, "practice");
  fs.mkdirSync(pr, { recursive: true });
  const now = new Date(); const local = new Date(now - now.getTimezoneOffset() * 6e4).toISOString().slice(0, 19);
  fs.writeFileSync(path.join(pr, "2099-01-01-000000.json"), JSON.stringify({ at: local, seconds: 600, start: "blank",
    result: { summary: "All of it.", requirements: [{ requirement: "Works", status: "met", note: "" }, { requirement: "O(n)", status: "met", note: "" }] } }));
  await page.reload();
  await page.waitForSelector("#today:not([hidden])");
  await page.waitForFunction(() => /Minimum Size Subarray Sum/.test(document.getElementById("today").textContent), null, { timeout: 10000 }).catch(() => {});
  const today = await text("#today");
  check("once the redo holds, it's done today", /Solved alone today:[^\n]*Longest run under a limit/.test(today), (today.match(/Solved alone today:[^\n]*/) || [""])[0]);
  check("and the next problem is on Today, saying why", /Minimum Size Subarray Sum/.test(today) && /The same window, shrinking on a sum/.test(today));
  await page.goto(`${BASE}/#/round/${ID}`);
  await page.waitForSelector('#lesson[data-state="ready"]', { timeout: 10000 });
  check("the report shows the redo held", /Passed/.test(await text("#lesson")) && /On Today now/.test(await text("#lesson")));

  // ---- 6. the written rep can go, and goes from the deck ----
  const written = page.locator(".lesson-item", { hasText: "Keep the built-ins" });
  await written.hover();
  await written.locator(".lesson-toggle").click();
  await page.waitForSelector("#alert[open]", { timeout: 3000 });
  check("removing a written rep asks first", /deleted from your deck/.test(await text("#alert")));
  await page.click('#alert [value="confirm"]');
  await page.waitForFunction(() => !/Keep the built-ins/.test(document.getElementById("lesson").textContent), null, { timeout: 5000 }).catch(() => {});
  check("and it leaves the deck", !fs.existsSync(path.join(REPS, "python/py-no-shadow.py")) && !/Keep the built-ins/.test(await text("#lesson")));

  // ---- 7. You lists it under what changed ----
  await page.goto(`${BASE}/#/you`);
  await page.waitForFunction(() => document.getElementById("yu-adapted").children.length > 0, null, { timeout: 15000 }).catch(() => {});
  check("You lists what the round changed", /After your Acme coding round .*lean no hire.*reps pulled in/i.test(await text("#yu-adapted")), (await text("#yu-adapted")).slice(0, 160));

  // ---- 8. a scorecard opened from History goes back there, from the top of the page ----
  await page.goto(`${BASE}/#/history`);
  await page.waitForSelector("#history .row-item", { timeout: 15000 }).catch(() => {});
  await page.locator("#history .row-item").first().click();
  await page.waitForSelector("#results:not([hidden]) #results-back", { timeout: 10000 });
  const back = await page.evaluate(() => { const a = document.getElementById("results-back"), r = a.getBoundingClientRect();
    return { text: a.textContent.trim(), href: a.getAttribute("href"), top: r.top, foot: document.getElementById("results-foot").getBoundingClientRect().top }; });
  check("a scorecard from History has Back to History at the top", back.text === "Back to History" && back.href === "#/history" && back.top < 80 && back.top < back.foot, JSON.stringify(back));
  await page.mouse.wheel(0, 2500);
  await page.waitForTimeout(300);
  check("and it stays in reach down the page", await page.evaluate(() => document.getElementById("results-back").getBoundingClientRect().top >= 0
    && document.getElementById("results-back").getBoundingClientRect().top < 80));
  await page.click("#results-back");
  await page.waitForSelector("#history:not([hidden])", { timeout: 5000 }).catch(() => {});
  check("clicking it goes back to History", await page.isVisible("#history"));
  await page.goto(`${BASE}/?fresh=1#/round/${ID}`);  // a new page, not a hash change from History
  await page.waitForSelector("#results:not([hidden]) #results-back");
  check("opened directly, it offers All rounds", (await page.textContent("#results-back")).trim() === "All rounds");

  // ---- 9. Voice Lab reaches every section ----
  await page.goto(`${BASE}/bakeoff.html`);
  const nav = await page.evaluate(() => [...document.querySelectorAll(".nav-links a")].map((a) => `${a.textContent}=${a.getAttribute("href")}`));
  check("Voice Lab's nav has every section", JSON.stringify(nav) === JSON.stringify(["Today=/#/today", "Reps=/#/reps", "You=/#/you", "Protocol=/#/protocol",
    "Practice=/#/problems", "Mock rounds=/#/", "History=/#/history", "Voice Lab=/bakeoff.html"]), JSON.stringify(nav));

  check("no page errors", errors.length === 0, errors.slice(0, 4).join(" | "));
  fs.writeFileSync(path.join(OUT, "server.log"), serverLog);
  // A request cut off by the test moving on (a broken pipe) isn't an error of the server's.
  const real = serverLog.split(/(?=Traceback)/).filter((b) => b.startsWith("Traceback") && !/BrokenPipeError|ConnectionResetError/.test(b));
  check("no server errors", real.length === 0, real.join("").slice(0, 600));
  await ctx.close();
  server.kill();
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(1); });
