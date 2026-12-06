// Pictures of Pair, for judging its design: every state of the panel on the real LeetCode page, at 2x, after its
// animations settle. It starts its own Mock Room on a test port with the stand-in Claude answering a realistic
// reply (inline code, a code block, a list, a table, a takeaway), so nothing touches their data or subscription.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/pair_shots.js [outdir] [dark]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const EXT = path.join(ROOT, "pair/extension");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "pair-shots-"));
const PORT = 8769;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const REPLY = [
  "Keep a dictionary from each value to its index as you go. For every `num`, the partner you need is `target - num`; if it's already in `seen`, you're done, since you only ever look backwards.",
  "",
  "```python",
  "def twoSum(nums: list[int], target: int) -> list[int]:",
  "    seen = {}  # value -> index",
  "    for i, num in enumerate(nums):",
  "        if target - num in seen:",
  "            return [seen[target - num], i]",
  "        seen[num] = i",
  "```",
  "",
  "- `enumerate(nums)` yields `(index, value)` pairs, so you never index by hand",
  "- Check **before** you insert, or a number pairs with itself when `target == 2 * num`",
  "- One pass: **O(n)** time and **O(n)** space",
  "",
  "| Approach | Time | Space |",
  "|---|---|---|",
  "| Two loops | O(n²) | O(1) |",
  "| Sort + two pointers | O(n log n) | O(n) |",
  "| Hash map, one pass | O(n) | O(n) |",
  "<takeaway>`dict.get(key, default)` returns `default` instead of raising `KeyError`</takeaway>",
].join("\n");

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "pair-shots-data-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"), FAKE_CLAUDE_REPLY: REPLY, FAKE_CLAUDE_DELAY: "0.03" } });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/`)).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-shots-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2,
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker");
  await sw.evaluate(async (port) => chrome.storage.sync.set({ port, proactive: "quiet", inline: true }), PORT);
  await sw.evaluate(async () => chrome.storage.local.set({ pairTipShown: 9 }));
  const page = await ctx.newPage();
  let nextResult = null;
  await page.route("**/problems/*/interpret_solution/", (r) => r.fulfill({ json: { interpret_id: "run-1", test_case: "" } }));
  await page.route("**/problems/*/submit/", (r) => r.fulfill({ json: { submission_id: 4242 } }));
  await page.route("**/submissions/detail/*/check/", (r) => r.fulfill({ json: nextResult }));
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 20000 });
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().length, null, { timeout: 20000 });
  await sleep(2500);
  const card = async (name, pad = 24) => {
    await sleep(450);  // the panel's own transitions have settled
    const box = await page.evaluate(() => {
      const r = document.querySelector("pair-helper").shadowRoot.querySelector(".card").getBoundingClientRect();
      return { x: r.x, y: r.y, width: r.width, height: r.height };
    });
    await page.screenshot({ path: path.join(OUT, name + ".png"), clip: { x: box.x - pad, y: box.y - pad, width: box.width + pad * 2, height: box.height + pad * 2 + 56 } });
  };
  const inPair = (fn, arg) => page.evaluate(([f, a]) => new Function("root", "arg", f)(document.querySelector("pair-helper").shadowRoot, a), [fn.toString().replace(/^[^{]*{|}$/g, ""), arg]);

  await page.mouse.move(1440 - 18 - 19, 900 - 18 - 19);  // the launcher sits 18px in from the corner
  await sleep(900);
  await page.screenshot({ path: path.join(OUT, "0-launcher.png"), clip: { x: 1440 - 260, y: 900 - 90, width: 260, height: 90 } });

  await page.mouse.click(790, 200);  // the editor, left of where the panel sits
  await page.keyboard.press("Alt+k");
  await card("1-empty");
  await page.keyboard.type("/");
  await card("2-commands");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Backspace");
  await page.keyboard.type("how do I find two numbers that add up to target in one pass?");
  await page.keyboard.press("Enter");
  await sleep(250);
  await card("3-thinking");
  await page.waitForFunction(() => (document.querySelector("pair-helper").shadowRoot.querySelector(".answer")?.textContent || "").length > 200, null, { timeout: 20000 });
  await card("4-streaming");
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".takeaway"), null, { timeout: 30000 });
  await card("5-answer");
  await inPair(() => { const b = root.querySelector(".body"); b.scrollTop = b.scrollHeight; });
  await card("5b-answer-end");

  await page.mouse.click(790, 200);  // the editor, left of where the panel sits
  await page.keyboard.press("Alt+h");
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 30000 });
  await inPair(() => { root.querySelector(".body").scrollTop = 0; });
  await card("6-hint");

  nextResult = { state: "SUCCESS", status_msg: "Runtime Error", full_runtime_error: "KeyError: 7\n    seen[target - num]\nLine 5 in twoSum (Solution.py)", task_name: "judger.runcodetask.RunCode" };
  await page.evaluate(async () => { await fetch("/problems/two-sum/interpret_solution/", { method: "POST", body: "{}" }); await fetch("/submissions/detail/run-1/check/"); });
  await sleep(500);
  await page.keyboard.press("Escape");
  await page.mouse.click(790, 200);  // the editor, left of where the panel sits
  await page.keyboard.press("Alt+j");
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 30000 });
  await inPair(() => { root.querySelector(".body").scrollTop = 0; });
  await card("7-explain");

  nextResult = { state: "SUCCESS", status_msg: "Accepted", run_success: true, total_correct: 63, total_testcases: 63, submission_id: "4242" };
  await page.evaluate(async () => { await fetch("/problems/two-sum/submit/", { method: "POST", body: "{}" }); await fetch("/submissions/detail/4242/check/"); });
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".log h4"), null, { timeout: 8000 });
  await card("8-accepted");
  await page.keyboard.press("Alt+k");
  await card("8b-accepted-focused");

  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log("shots in " + OUT);
})().catch((e) => { console.error(e); server.kill(); process.exit(1); });
