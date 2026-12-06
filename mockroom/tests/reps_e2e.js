// Reps end to end: the overview (#/reps), a new rep typed along with the reference, a failing run and then a passing
// one, Next, the same rep from memory under its target (it moves out), Show me on another (a miss, and the offer to
// type it along), an endless loop, the record in the state file, and the line on Today.
//
// Against a test server with the stand-in Claude and scratch data, plus a scratch REPS_STATE (as practice_e2e.js):
//   REPS_STATE=/tmp/t/reps.jsonl ... python3 mockroom/server.py
//   REPS_STATE=/tmp/t/reps.jsonl PLAYWRIGHT=... CHROMIUM=... node mockroom/tests/reps_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "reps-e2e-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.PAIR_PORT || 8766);
const STATE = process.env.REPS_STATE;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };
// What they'd type: the starter up to the task (its imports and given code), then the reference solution.
const typed = (c) => c.starter.split(new RegExp(`^(?:def|class) ${c.name}\\b`, "m"))[0] + c.reference;
// Recalls at pace that the insights should count: fast ones on reps not typed along earlier the same day.
// Only a rep's first try of the day from memory counts: not after learning it, and not a second go after a miss.
const expectAtPace = () => { const ev = events(), seen = new Set(); let n = 0;
  for (const e of ev) { if (e.mode !== "learn" && e.fast && !seen.has(e.id)) n++; seen.add(e.id); } return n; };
const events = () => (fs.existsSync(STATE) ? fs.readFileSync(STATE, "utf8") : "").split("\n").filter(Boolean).map((l) => JSON.parse(l));

(async () => {
  if (!STATE || path.resolve(STATE).startsWith(path.resolve(__dirname, "../../data") + path.sep)) throw new Error("REPS_STATE must point at a scratch file");
  fs.writeFileSync(STATE, "");
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  // Disposing a Monaco editor (Next) cancels its pending work with "Canceled", which the page ignores (review.js).
  page.on("pageerror", (e) => { if (e.message !== "Canceled") errors.push(e.message); });
  await page.goto(`http://localhost:${PORT}/#/reps`);
  await page.waitForFunction(() => /reps? today\./.test(document.getElementById("rp-title")?.textContent || ""), null, { timeout: 10000 });
  const api = (p, body = {}) => page.evaluate(async ([p, body]) => { const r = await post(p, body); return { status: r.status, body: await r.json() }; }, [p, body]);
  const d0 = (await api("/api/reps")).body;
  const first = d0.queue[0];
  check("the overview shows today's queue", d0.queue.length > 0 && (await page.textContent("#rp-focus")).includes(first.title), `${d0.queue.length} reps`);
  check("a new rep is typed along first", first.mode === "learn");
  const folded = (await page.$$("#rp-blocks .rp-row")).length;
  await page.click("#rp-blocks .rp-more");
  const all = (await page.$$("#rp-blocks .rp-row")).length;
  check("a deck shows the next few, and all of them on request", folded === 5 && all === d0.decks.blocks.reps.length, `${folded} then ${all}`);
  await page.screenshot({ path: path.join(OUT, "1-overview.png"), fullPage: true });

  // Start: the rep opens in the editor, the reference beside it.
  await page.click("#rp-focus .cta");
  await page.waitForFunction(() => rp.card && rp.editor && rp.editor.ed, null, { timeout: 30000 });
  check("Start opens the first rep, typed along", page.url().endsWith(`#/rep/${first.id}/learn`), page.url());
  const card = await page.evaluate(() => rp.card);
  check("the editor holds the starter", (await page.evaluate(() => rp.editor.value)) === card.starter);
  check("the reference and its notes are beside it", /Reference/.test(await page.textContent("#rep-side-title")) && /The idea/.test(await page.textContent("#rep-side")));
  const pos = await page.evaluate(() => rp.editor.ed.getPosition().lineNumber);
  check("the cursor starts in the function's body", pos === card.cursor, `line ${pos}`);
  await page.screenshot({ path: path.join(OUT, "2-learn.png") });

  // A wrong attempt: the failing tests show, nothing is recorded.
  await page.evaluate((c) => rp.editor.ed.setValue(c.starter + "    return None\n"), card);
  await page.click("#rep-run");
  await page.waitForFunction(() => /passed\./.test(document.getElementById("rep-side").textContent), null, { timeout: 30000 });
  check("a failing run shows what failed", (await page.$$("#rep-side .rep-test")).length > 0 && /0 of \d+ passed/.test(await page.textContent("#rep-side")));
  check("a failing run records nothing", events().length === 0);

  // The reference itself: it passes, and that's recorded as learned.
  await page.evaluate((t) => rp.editor.ed.setValue(t), typed(card));
  await page.click("#rep-run");
  await page.waitForFunction(() => rp.done, null, { timeout: 30000 });
  await page.waitForFunction(() => /Passed\. Tomorrow: from memory/.test(document.getElementById("rep-side").textContent), null, { timeout: 10000 });
  let ev = events();
  check("passing records a learn rep", ev.length === 1 && ev[0].id === first.id && ev[0].mode === "learn" && ev[0].ok === true, JSON.stringify(ev[0]));
  check("the button becomes Next rep", /Next rep/.test(await page.textContent("#rep-run")));
  await page.screenshot({ path: path.join(OUT, "3-learned.png") });

  // The core: the first new rep is the first core algorithm, and the overview plots it against the five-minute line.
  check("the first core algorithm comes in by itself", first.core === true && d0.core && d0.core.algorithms === 16 && d0.core.total === 18, first.id);
  check("the core card lists the core", !(await page.$eval("#rp-core-card", (e) => e.hidden)) && (await page.$$("#rp-core .rp-core-row")).length >= 2);

  // Next: the next rep in today's queue.
  const d1 = (await api("/api/reps")).body;
  check("a learned rep leaves today's queue", !d1.queue.some((x) => x.id === first.id));
  await page.click("#rep-run");
  await page.waitForFunction((id) => rp.card && rp.card.id !== id && rp.editor && rp.editor.ed, first.id, { timeout: 30000 });
  check("Next opens the next one", page.url().includes(`#/rep/${d1.queue[0].id}`), page.url());

  // The first rep again, from memory: fast and right moves it out.
  await page.goto(`http://localhost:${PORT}/#/rep/${first.id}`);
  await page.waitForFunction((id) => rp.card && rp.card.id === id && rp.mode === "recall" && rp.editor && rp.editor.ed, first.id, { timeout: 30000 });
  check("from memory, the tests are on the side, not the answer", /Tests/.test(await page.textContent("#rep-side-title")) && !/def /.test(await page.textContent("#rep-side")));
  // A core rep runs against NeetCode's five-minute bar; any other against its own pace.
  const clock = await page.textContent("#rep-clock-label");
  check("the clock shows the target", (await page.evaluate(() => rp.card.core)) ? /Goal 5:00/.test(clock) : /Goal/.test(clock), clock);
  await page.evaluate((t) => rp.editor.ed.setValue(t), typed(card));
  await page.keyboard.press("Control+Enter");
  await page.waitForFunction(() => rp.done, null, { timeout: 30000 });
  // The same day it was learned, a recall is extra practice, and the page says so instead of calling it progress.
  await page.waitForFunction(() => /Extra practice/.test(document.getElementById("rep-side").textContent), null, { timeout: 10000 });
  ev = events();
  const last = ev[ev.length - 1];
  check("a fast recall is recorded as fast", last.mode === "recall" && last.ok && last.fast, JSON.stringify(last));
  const d2 = (await api("/api/reps")).body;
  const row = [...d2.decks.python.reps, ...d2.decks.blocks.reps].find((x) => x.id === first.id);
  // The same day it was learned, a recall is short-term memory: it moves nothing (a due one would go out 3 days).
  const tomorrow = new Date(Date.now() + 864e5 - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  check("but a recall the day it was learned moves nothing", row.box === 0 && row.due === tomorrow, `${row.box} ${row.due}`);

  // Show me on another: a miss, the reference, and the offer to type it along.
  const other = d2.queue.find((x) => x.id !== first.id);
  await page.goto(`http://localhost:${PORT}/#/rep/${other.id}`);
  await page.waitForFunction((id) => rp.card && rp.card.id === id && rp.editor && rp.editor.ed, other.id, { timeout: 30000 });
  await page.click("#rep-show");
  await page.waitForFunction(() => rp.done && document.getElementById("rep-again"), null, { timeout: 10000 });
  ev = events();
  check("Show me records a miss", ev[ev.length - 1].id === other.id && ev[ev.length - 1].ok === false);
  check("and shows the reference", /def\s|class\s/.test(await page.textContent("#rep-code")));
  await page.click("#rep-again");
  await page.waitForFunction((id) => rp.card && rp.card.id === id && rp.mode === "learn", other.id, { timeout: 30000 });
  check("Type it along now reopens it with the reference", page.url().endsWith(`#/rep/${other.id}/learn`));
  await page.screenshot({ path: path.join(OUT, "4-shown.png") });

  // Show me while the tests are still running is ignored: one rep, one record.
  await page.goto(`http://localhost:${PORT}/#/rep/reverse-list`);
  await page.waitForFunction(() => rp.card && rp.card.id === "reverse-list" && rp.editor && rp.editor.ed, null, { timeout: 30000 });
  check("a block names its own function, not the given ListNode", /reverse_list/.test(await page.textContent("#rep-task")) && !/Write\s+ListNode/.test(await page.textContent("#rep-task")));
  const before = events().length;
  const rl = await page.evaluate(() => rp.card);
  await page.evaluate((t) => { rp.editor.ed.setValue(t); runRep(); showRep(); }, typed(rl));
  await page.waitForFunction(() => rp.done, null, { timeout: 30000 });
  await page.waitForTimeout(800);
  check("Show me during a run doesn't record twice", events().length === before + 1 && events()[before].ok === true, `${events().length - before} records`);

  // An endless loop doesn't hang the page: the run comes back with a reason.
  const loop = await api("/api/reps/check", { id: first.id, code: "while True:\n    pass\n" });
  check("an endless loop comes back with a reason", loop.status === 200 && /didn't finish|too slow/.test(JSON.stringify(loop.body)), (loop.body.load_error || "").slice(0, 100));
  check("an unknown rep is refused", (await api("/api/reps/card", { id: "no-such-rep" })).status === 400);
  check("a bad mode is refused", (await api("/api/reps/done", { id: first.id, mode: "cheat", ok: true, seconds: 1 })).status === 400);

  // The overview: what was done today, and the line on Today.
  await page.goto(`http://localhost:${PORT}/#/reps`);
  await page.waitForFunction(() => !document.getElementById("rp-done-card").hidden, null, { timeout: 10000 });
  const done = await page.textContent("#rp-done");
  check("Done today lists each rep once, with its steps", /Typed along/.test(done) && /Extra · on time/.test(done) && /Answer shown/.test(done)
    && (await page.$$("#rp-done .rp-row")).length === new Set(events().map((e) => e.id)).size, done.slice(0, 160));
  await page.screenshot({ path: path.join(OUT, "5-overview-after.png"), fullPage: true });
  await page.goto(`http://localhost:${PORT}/#/today`);
  await page.waitForSelector(".q-reps", { timeout: 15000 });
  check("Today links to the reps", /rep/.test(await page.textContent(".q-reps")));

  // You: what the room knows, from the same data.
  await page.goto(`http://localhost:${PORT}/#/you`);
  await page.waitForFunction(() => document.querySelectorAll("#yu-next .yu-step").length > 0 || /Nothing urgent/.test(document.getElementById("yu-next").textContent), null, { timeout: 20000 });
  check("You shows what to do next, with reasons", (await page.$$("#yu-next .yu-step")).length >= 1);
  check("You draws the five trends, one measure each", (await page.$$("#yu-trends .yu-trend")).length === 5);
  const prof = (await api("/api/insights")).body;
  check("the insights count real recalls at pace, not same-day extras (only the cold first try counts)", prof.weeks[prof.weeks.length - 1].at_pace === expectAtPace(), JSON.stringify(prof.weeks.map((w) => w.at_pace)) + " vs " + expectAtPace());
  check("You lists what changed itself", (await page.$$("#yu-adapted .rp-why-row")).length >= 1);
  await page.screenshot({ path: path.join(OUT, "6-you.png"), fullPage: true });

  check("no page errors", !errors.length, errors.join(" | ").slice(0, 300));
  fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 1));
  await browser.close();
  const failed = results.filter((r) => !r.ok).length;
  console.log(`\n${results.length - failed}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
