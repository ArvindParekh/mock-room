// The practice stream end to end: the current problem on the Practice page (#/problems), opened on the real
// LeetCode page with Pair, an accepted submission logged from Pair's card with its reveal and the next problem (picked
// right then), the Practice page showing what it was when the user comes back, skipping, logging on the page, the next
// pick, and switching the focus to one pattern.
//
// Against a test server with the stand-in Claude and scratch data (as pair_e2e.js), plus a scratch PRACTICE_STATE:
//   MOCKROOM_PORT=8766 MOCKROOM_CLAUDE=mockroom/tests/fake_claude.py PREP_LOG=/tmp/t/log.tsv PRACTICE_STATE=/tmp/t/practice.jsonl \
//   PAIR_SOLUTIONS=/tmp/t/solutions.jsonl PAIR_JOURNAL=/tmp/t/pair.jsonl PAIR_SESSIONS=/tmp/t/pair \
//   XDG_RUNTIME_DIR=/tmp/t/run python3 mockroom/server.py
//
//   PREP_LOG=/tmp/t/log.tsv PRACTICE_STATE=/tmp/t/practice.jsonl PLAYWRIGHT=... CHROMIUM=... xvfb-run -a node mockroom/tests/practice_e2e.js [outdir]
//
// The test writes the first pick itself (Two Sum), so what's on screen is known; the picks after it are the engine's.
// LeetCode's Submit needs a login, so it's stubbed with page.route, as in pair_e2e.js.
const path = require("path");
const fs = require("fs");
const os = require("os");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const EXT = path.resolve(__dirname, "../../pair/extension");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "practice-e2e-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.PAIR_PORT || 8766);
const STATE = process.env.PRACTICE_STATE;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

(async () => {
  if (!STATE || path.resolve(STATE).startsWith(path.resolve(__dirname, "../../data") + path.sep)) throw new Error("PRACTICE_STATE must point at a scratch file");
  const at = new Date().toISOString().replace(/\.\d+Z$/, "+00:00");
  fs.appendFileSync(STATE, JSON.stringify({ at, kind: "pick", id: "e2e00001", slug: "two-sum", mode: "mixed", key: null, slot: "core", why: "test", new: false }) + "\n");

  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "practice-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker", { timeout: 15000 });
  await sw.evaluate(async (port) => chrome.storage.sync.set({ port, proactive: "quiet", inline: true, testScale: 0.05 }), PORT);

  const room = await ctx.newPage();
  const errors = [];
  room.on("pageerror", (e) => errors.push(e.message));
  await room.goto(`http://localhost:${PORT}/#/problems`);
  await room.waitForFunction(() => /Two Sum/.test(document.getElementById("pb-focus")?.textContent || ""), null, { timeout: 10000 });
  const focus = () => room.textContent("#pb-focus");
  const revealed = () => room.evaluate(() => !!document.querySelector("#pb-focus .pb-was"));
  const status = () => room.evaluate(async () => (await post("/api/problems", {})).json());
  check("the Practice page shows the current problem", /Problem 1 today/.test(await focus()) && /Your next problem/.test(await room.textContent("#pb-title")));
  check("an open problem doesn't name its pattern", !/Hash map/.test(await focus()));
  check("there's no set and no count of how many are left", !/ of 10|This set/.test(await room.textContent("#problems")));
  await room.click('#pb-focus .pb-chip:has-text("Arrays & Hashing")');
  await room.waitForFunction(() => /You said/.test(document.getElementById("pb-focus").textContent), null, { timeout: 5000 });
  check("a guess is kept", /You said Arrays & Hashing/.test(await focus()));
  await room.screenshot({ path: path.join(OUT, "1-practice-open.png"), fullPage: true });

  // Pair on LeetCode: the header says it's a practice problem; the log reveals it and offers the next one.
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push("leetcode: " + e.message));
  await page.route("**/problems/*/submit/", (r) => r.fulfill({ json: { submission_id: 5151 } }));
  const verdict = { state: "SUCCESS", status_code: 10, status_msg: "Accepted", run_success: true, total_correct: 63, total_testcases: 63, submission_id: "5151" };
  await page.route("**/submissions/detail/*/v2/check/", (r) => r.fulfill({ json: verdict }));
  await page.route("**/submissions/detail/*/check/", (r) => r.fulfill({ json: verdict }));
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 30000 });
  const sr = (fn, arg) => page.evaluate(fn, arg);
  await page.waitForTimeout(2500);
  await page.keyboard.press("Alt+K");
  await page.waitForTimeout(800);
  const title = await sr(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll("[title]")].map((e) => e.title).join(" | "));
  check("Pair's header says it's practice", /Practice, problem 1 today/.test(title), title.slice(0, 120));
  await page.keyboard.press("Escape");
  await page.evaluate(async () => {
    await fetch("/problems/two-sum/submit/", { method: "POST", body: "{}" });
    await fetch("/submissions/detail/5151/v2/check/");
  });
  await page.waitForFunction(() => /Accepted in/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log h4")?.textContent || ""), null, { timeout: 10000 });
  await sr(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".log .chip")].find((c) => c.dataset.action === "cold").click());
  await page.waitForFunction(() => /Logged as Cold/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log p")?.textContent || ""), null, { timeout: 8000 });
  const logText = await sr(() => document.querySelector("pair-helper").shadowRoot.querySelector(".log").textContent);
  check("the log names the pattern it was", /It was Hash map lookup/.test(logText), logText.slice(0, 140));
  const st1 = await status();
  check("logging picked the next problem right away", st1.current && st1.current.slug !== "two-sum" && st1.current.state === "todo", st1.current && st1.current.title);
  check("Pair offers that next problem", st1.current && logText.includes(`Next: ${st1.current.title}`));
  if (process.env.PREP_LOG) {
    const last = fs.readFileSync(process.env.PREP_LOG, "utf8").trim().split("\n").pop();
    check("Pair marks the row as a practice solve, so Today's caps leave it out", /\tTwo Sum\tcold\t.*\(practice set\)/.test(last), last);
  }
  await page.screenshot({ path: path.join(OUT, "2-pair-logged.png") });

  // Back on the Practice page: the next problem is up, and what the user just did shows in a line above it.
  await room.bringToFront();
  await room.evaluate(() => window.dispatchEvent(new Event("focus")));
  await room.waitForFunction(() => !!document.querySelector("#pb-focus .pb-justnow"), null, { timeout: 8000 });
  const jn = await room.textContent("#pb-focus .pb-justnow");
  check("the page shows the new problem, with the last one in a line above", /Two Sum/.test(jn) && /Cold/.test(jn) && /Hash map lookup/.test(jn) && /you named it/.test(jn), jn.slice(0, 120));
  check("the new one is problem 2 today, and open", /Problem 2 today/.test(await focus()) && !!(await room.$("#pb-focus .pb-chip")));
  await room.screenshot({ path: path.join(OUT, "3-practice-next.png"), fullPage: true });
  await room.click("#pb-focus .pb-justnow");
  await room.waitForFunction(() => !!document.querySelector("#pb-focus .pb-was"), null, { timeout: 5000 });
  const re = await focus();
  check("the last one reopens with its reveal", /You said Arrays & Hashing: right/.test(re) && /How to spot it/.test(re) && /The idea/.test(re));
  check("a reread doesn't offer Next", !/Next problem/.test(re));
  await room.screenshot({ path: path.join(OUT, "4-practice-reread.png"), fullPage: true });
  await room.click("#pb-focus .pb-back");
  await room.waitForFunction(() => /Problem 2 today/.test(document.getElementById("pb-focus").textContent), null, { timeout: 5000 });
  check("Back returns to the current problem", true);

  // Pair's Next chip opens that problem.
  await page.bringToFront();
  await page.keyboard.press("Alt+K");
  await page.waitForTimeout(300);
  if (await sr(() => !!document.querySelector("pair-helper").shadowRoot.querySelector('.log [data-action="next"]'))) {
    await sr(() => document.querySelector("pair-helper").shadowRoot.querySelector('.log [data-action="next"]').click());
    await page.waitForURL((u) => u.toString().includes(st1.current.slug) || /neetcode/.test(u.toString()), { timeout: 15000 }).catch(() => {});
  }
  check("Pair's Next chip opens the next problem", page.url().includes(st1.current.slug) || /neetcode\.io/.test(page.url()), page.url());

  // Skipping asks first, shows the pattern, and can be undone; then there's nothing to guess.
  await room.bringToFront();
  await room.click('#pb-focus button:has-text("Skip it")');
  await room.waitForSelector("#alert[open]", { timeout: 5000 });
  check("skipping asks first", /won't come back hidden/.test(await room.textContent("#alert")));
  await room.click('#alert [value="confirm"]');
  await room.waitForFunction(() => !!document.querySelector("#pb-focus .pb-was"), null, { timeout: 5000 });
  check("a skipped problem shows what it was, and Next", /Skipped/.test(await focus()) && /Next problem/.test(await focus()));
  await room.click('#pb-focus button:has-text("Undo skip")');
  await room.waitForFunction(() => !!document.querySelector("#pb-focus .q-result"), null, { timeout: 5000 });
  check("undoing the skip opens it again, with nothing to guess", !(await revealed()) && !(await room.$("#pb-focus .pb-chip")) && /You saw its pattern/.test(await focus()));

  // Logging on the page, then Next: a new pick, and the stream grows.
  await room.click('#pb-focus .q-result[data-result="hint"]');
  await room.waitForFunction(() => !!document.querySelector("#pb-focus .pb-was"), null, { timeout: 5000 });
  check("a page log shows the reveal and Next", /Hint/.test(await focus()) && /Next problem/.test(await focus()) && /Done\. Another\?/.test(await room.textContent("#pb-title")));
  const before = (await status()).current.id;
  await room.click('#pb-focus .cta:has-text("Next problem")');
  await room.waitForFunction(() => !document.querySelector("#pb-focus .pb-was"), null, { timeout: 8000 });
  const st2 = await status();
  check("Next picks a new problem", st2.current.id !== before && st2.current.state === "todo" && /Problem 3 today/.test(await focus()));
  check("Recent lists the two before it", st2.recent.length === 2 && (await room.$$("#pb-set .pb-row")).length === 2);
  const dup = await room.evaluate(async () => { const r = await post("/api/problems/log", { slug: "two-sum", result: "hint" }); return [r.status, (await r.json()).error]; });
  check("logging an earlier problem again is refused", dup[0] === 400, dup.join(" "));

  // Switching to one pattern replaces the open problem with that pattern's, labeled.
  await room.click('#pb-start .segmented button:has-text("One pattern")');
  const pat = await room.evaluate(() => [...document.querySelectorAll("#pb-track option")].find((o) => !o.disabled).value);
  await room.selectOption("#pb-track", pat);
  check("the side card offers to switch now", /Switch now/.test(await room.textContent("#pb-go")));
  await room.click("#pb-go");
  await room.waitForFunction((t) => !document.querySelector("#pb-focus .pb-name").textContent.includes(t), st2.current.title, { timeout: 8000 });
  const st3 = await status();
  check("the open problem is swapped for one from that pattern, labeled", st3.focus.mode === "track" && st3.current.mode === "track" && !!st3.current.label && (await focus()).includes(st3.current.label), st3.current.title);
  check("the swapped-out problem isn't in Recent (its pattern was never shown)", !st3.recent.some((i) => i.id === st2.current.id));

  check("no page errors", !errors.length, errors.join(" | ").slice(0, 300));
  fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 1));
  await ctx.close();
  const failed = results.filter((r) => !r.ok).length;
  console.log(`\n${results.length - failed}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
