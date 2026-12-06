// A smoke pass over the whole Mock Room: home, the palette, Today (queue, learning card), History, the Voice
// Lab, and a round of every kind started, spoken to, typed in and ended. Its own server on a test port with the
// stand-in Claude and scratch copies of their data, so nothing it does reaches their rounds, log or subscription.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/room_smoke.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "room-smoke-"));
const PORT = 8774, BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "room-smoke-data-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"),
  PRACTICE_STATE: path.join(scratch, "practice.jsonl"), FAKE_CLAUDE_DELAY: "0.01", FAKE_CODING_PAD: "1" } });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "room-smoke-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => { if (!(e.message === "Canceled" && /monaco-editor/.test(e.stack || ""))) errors.push(`[${(results.length)}] ${e.message}`); });
  await page.addInitScript(() => { try { localStorage.setItem("mockroom.editor", JSON.stringify("coderpad")); } catch (_) {} });

  // ---- home, palette, Today, History, Voice Lab ----
  await page.goto(BASE + "/");
  await page.waitForSelector(".tile", { timeout: 10000 });
  check("home shows a tile for each of the eight rounds", (await page.locator(".tile").count()) === 8);
  await page.keyboard.press("Control+k");
  await page.waitForSelector("#palette:not([hidden])", { timeout: 10000 });
  await page.keyboard.type("today");
  await page.keyboard.press("Enter");
  await page.waitForSelector("#today:not([hidden])", { timeout: 5000 });
  check("Ctrl+K and a word reach Today", true);
  await page.waitForFunction(() => document.querySelector("#td-learn")?.textContent.trim().length > 20, null, { timeout: 15000 }).catch(() => {});
  check("Today has the next thing to learn", (await page.textContent("#td-learn")).trim().length > 20);
  check("Today has the coding queue", /\d/.test(await page.textContent("#td-queue-meta")) || (await page.locator("#td-queue .q-row, #td-queue *").count()) > 0);
  await page.screenshot({ path: path.join(OUT, "today.png") });
  await page.goto(BASE + "/#/history");
  await page.waitForSelector("#history:not([hidden])");
  check("History opens", true);
  await page.goto(BASE + "/bakeoff.html");
  await page.waitForLoadState("domcontentloaded");
  await sleep(800);
  check("the Voice Lab loads", (await page.title()).length > 0 && !(await page.locator("body").textContent()).includes("not found"));

  // ---- a round of every kind ----
  for (const mode of ["coding", "lld", "frontend", "backend", "design", "behavioral", "deepdive", "fundamentals"]) {
    await page.goto(`${BASE}/?mode=${mode}&minutes=5`);
    await page.waitForSelector("#sheet:not([hidden])", { timeout: 10000 });
    await page.click("#start");
    await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
    // The interviewer opens: something arrives on the call (the stand-in says "Okay.").
    await page.waitForFunction(() => /Okay|Hi/.test(document.body.innerText), null, { timeout: 15000 }).catch(() => {});
    const spoke = /Okay|Hi/.test(await page.evaluate(() => document.body.innerText));
    const surface = await page.evaluate(() => st.meta && st.meta.surface);
    let worked = true, detail = surface;
    if (surface === "code" || surface === "react" || surface === "backend") {
      await page.waitForFunction(() => st.editor && (st.editor.ed || st.editor.term), null, { timeout: 25000 }).catch(() => {});
      worked = await page.evaluate(() => !!(st.editor && (st.editor.ed || st.editor.term)));
      if (mode === "coding") {
        // The pad's signature becomes the editor's starting code, as on LeetCode.
        await page.waitForFunction(() => /def add\(a: int, b: int\) -> int:\n    pass/.test(st.editor.ed.getValue()), null, { timeout: 15000 }).catch(() => {});
        const code = await page.evaluate(() => st.editor.ed.getValue());
        detail += ", starts from the signature: " + /def add\(a: int, b: int\) -> int:\n    pass/.test(code);
        worked = worked && /def add\(a: int, b: int\) -> int:\n    pass/.test(code);
      }
      if (surface === "react") {
        await page.frameLocator("#preview").locator("body").waitFor({ timeout: 15000 }).catch(() => {});
        detail += ", preview " + ((await page.frameLocator("#preview").locator("body").textContent().catch(() => "")) || "").trim().slice(0, 20);
      }
      if (surface === "backend") {
        await page.waitForFunction(() => /Running/.test(document.getElementById("server-status").textContent), null, { timeout: 20000 }).catch(() => {});
        detail += ", server " + (await page.textContent("#server-status"));
        worked = worked && /Running/.test(await page.textContent("#server-status"));
      }
    }
    if (surface === "board") {
      await page.waitForFunction(() => document.querySelector("#board .excalidraw, #board canvas"), null, { timeout: 30000 }).catch(() => {});
      worked = await page.evaluate(() => !!document.querySelector("#board .excalidraw, #board canvas"));
    }
    // A typed turn goes through and comes back. Typed while the interviewer is still speaking, it waits in the queue
    // and goes out once the line finishes, as on a real call, so wait for that rather than a fixed time.
    await page.fill("#typed", "Can you repeat the question?");
    await page.press("#typed", "Enter");
    await page.waitForFunction(() => st.turnId >= 2 && !st.inflight, null, { timeout: 30000 }).catch(() => {});
    const turns = await page.evaluate(() => st.turnId);
    await page.screenshot({ path: path.join(OUT, `room-${mode}.png`) });
    await page.evaluate(() => endInterview());
    await page.waitForSelector("#results-foot:not([hidden])", { timeout: 20000 }).catch(() => {});
    const ended = await page.evaluate(() => /Not scored|scorecard/i.test(document.getElementById("results").textContent));
    check(`${mode} round: starts, ${surface === "voice" ? "talks" : "its surface works"}, takes a typed turn, ends`, spoke && worked && turns >= 2 && ended, `${detail}; turns ${turns}`);
  }

  check("no page errors", errors.length === 0, errors.slice(0, 4).join(" | "));
  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed; screenshots in ${OUT}`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
