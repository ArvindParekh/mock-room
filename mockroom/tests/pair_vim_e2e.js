// Pair with LeetCode's Vim key binding: a "// @pair question" comment is asked the moment the user leaves insert mode
// (Ctrl+C or Esc), wherever the comment sits on the line, even when Pair is still busy with something else (it shows at
// once, waiting); never half-written on a pause in insert mode; an extra Esc right after it keeps the panel; an Esc
// that leaves insert or visual mode is Vim's alone, while one in normal mode (where it does nothing) closes Pair.
// Starts its own Mock Room on a test port with the stand-in Claude, so nothing touches their data or subscription.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/pair_vim_e2e.js
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const EXT = path.join(ROOT, "pair/extension");
const PORT = 8770;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "pair-vim-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"), FAKE_CLAUDE_DELAY: "0.05" } });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/`)).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-vim-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker");
  await sw.evaluate(async (port) => { await chrome.storage.sync.set({ port, proactive: "quiet", inline: true }); await chrome.storage.local.set({ pairTipShown: 9 }); }, PORT);
  const page = await ctx.newPage();
  await page.addInitScript(() => {  // LeetCode's own setting: Settings, Key binding, Vim
    const s = JSON.parse(localStorage.getItem("EDITOR_SETTING") || '{"state":{"config":{}},"version":0}');
    s.state.config = { ...s.state.config, keyBinding: "vim" };
    localStorage.setItem("EDITOR_SETTING", JSON.stringify(s));
  });
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().length, null, { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 20000 });
  await sleep(3000);
  const vimMode = () => page.evaluate(() => (document.body.innerText.match(/--\s?(INSERT|NORMAL|VISUAL)/) || [])[1] || "?");
  const pair = () => page.evaluate(() => { const r = document.querySelector("pair-helper").shadowRoot;
    return { open: !r.querySelector(".card").hidden, asks: [...r.querySelectorAll(".ask-line")].map((e) => e.textContent.trim()), pending: !!r.querySelector(".pending") }; });
  const waitAsk = async (re, ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const p = await pair(); if (p.asks.some((a) => re.test(a))) return Date.now() - t0; await sleep(100); } return -1; };
  check("LeetCode is in Vim mode", (await vimMode()) === "NORMAL", await vimMode());

  // 1. Insert mode, the question, Ctrl+C: asked at once, without waiting for them to idle.
  await page.mouse.click(800, 168);
  await page.keyboard.press("Escape");
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair how do I sort a vector in descending order", { delay: 25 });
  await page.keyboard.press("Control+c");
  const t1 = await waitAsk(/sort a vector in descending order/, 4000);
  check("Ctrl+C back to normal mode asks it at once", t1 >= 0 && t1 < 1500, `${t1} ms`);
  check("the answer says which line it came from", (await pair()).asks.some((a) => /From line \d+/.test(a)));
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 20000 });
  const code = () => page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue());
  await sleep(600);
  check("answered, the question comes out of the code, though the cursor is still on it in normal mode",
    !(await code()).includes("sort a vector in descending order") && (await vimMode()) === "NORMAL");

  // 2. With the panel open, Esc in the editor is Vim's: it leaves insert mode, and Pair doesn't take it.
  await sleep(1000);  // past the moment it opened, when an Esc is taken as a reflex, not as closing it
  await page.mouse.click(800, 150);
  await page.keyboard.press("i");
  check("i enters insert mode with Pair open", (await vimMode()) === "INSERT", await vimMode());
  await page.keyboard.press("Escape");
  check("Esc in the editor reaches Vim", (await vimMode()) === "NORMAL", await vimMode());
  check("and Pair stays open: that Esc was Vim's", (await pair()).open);
  // In normal mode an Esc has nothing to do in the editor, so it closes Pair (and still reaches Vim).
  await page.keyboard.press("Escape");
  check("a second Esc, in normal mode, closes Pair", !(await pair()).open && (await vimMode()) === "NORMAL", await vimMode());
  // Leaving visual mode is Vim's too.
  await page.keyboard.press("Alt+k");
  await page.mouse.click(800, 150);
  await page.keyboard.press("v");
  const visual = await vimMode();
  await page.keyboard.press("Escape");
  check("Esc out of visual mode is Vim's; Pair stays open", visual === "VISUAL" && (await pair()).open && (await vimMode()) === "NORMAL", `${visual} → ${await vimMode()}`);
  await page.keyboard.press("Escape");
  check("then Esc closes Pair", !(await pair()).open);

  // 3. A comment after code on the same line, committed with Esc.
  await page.keyboard.press("o");
  await page.keyboard.type("int best = 0; // @pair is INT_MIN safer here", { delay: 20 });
  await page.keyboard.press("Escape");
  check("a comment after code is asked too", (await waitAsk(/INT_MIN safer/, 4000)) >= 0);
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 20000 });
  await sleep(600);
  check("answered, only the comment comes out; the code on that line stays",
    /int best = 0;\n/.test((await code()) + "\n") && !(await code()).includes("INT_MIN safer"), (await code()).split("\n").find((l) => /best/.test(l)));

  // 4. One asked while Pair is still answering: it waits its turn instead of being dropped.
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair what does reserve do", { delay: 20 });
  await page.keyboard.press("Control+c");
  await sleep(150);
  check("Pair was still answering the last one", (await pair()).pending);
  check("the next one waits its turn and is asked", (await waitAsk(/what does reserve do/, 20000)) >= 0, (await pair()).asks.join(" | "));

  // 5. Asked questions aren't asked again on the next Ctrl+C.
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 20000 });
  const before = (await pair()).asks.length;
  await page.keyboard.press("i"); await page.keyboard.press("Control+c");
  await sleep(1500);
  check("nothing is asked twice", (await pair()).asks.length === before);

  // 6. The Vim habit of an extra Esc right after Ctrl+C (or Esc Esc): it lands in normal mode a beat after the
  // question opened Pair. It wasn't aimed at Pair, which hadn't appeared yet, so Pair stays open.
  for (const gap of [40, 250]) {
    await page.keyboard.press("o");
    await page.keyboard.type(`// @pair what does emplace_back do ${gap}`, { delay: 0 });
    await page.keyboard.press("Control+c");
    await sleep(gap);
    await page.keyboard.press("Escape");
    await sleep(1200);
    check(`an Esc ${gap} ms after Ctrl+C doesn't close the question it just asked`, (await pair()).open && (await waitAsk(new RegExp(`emplace_back do ${gap}`), 100)) >= 0);
    await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 20000 });
  }
  await page.keyboard.press("Escape");
  check("a later Esc in normal mode still closes it", !(await pair()).open);

  // 7. Asked while Pair is busy: on screen at once, waiting, then answered in that same place.
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair first of two, take your time", { delay: 0 });
  await page.keyboard.press("Control+c");
  await sleep(150);
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair second of two", { delay: 0 });
  await page.keyboard.press("Control+c");
  const seen = await waitAsk(/second of two/, 3000);
  const waitingNote = await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".turn.queued .waiting")?.textContent || "");
  check("a question asked while Pair is busy shows at once, marked as waiting", seen >= 0 && seen < 800 && /Next/.test(waitingNote), `${seen} ms, "${waitingNote}"`);
  await page.waitForFunction(() => { const r = document.querySelector("pair-helper").shadowRoot;
    return !r.querySelector(".turn.queued") && !r.querySelector(".pending"); }, null, { timeout: 30000 }).catch(() => {});
  const turns = await page.evaluate(() => [...document.querySelector("pair-helper").shadowRoot.querySelectorAll(".turn")]
    .map((t) => ({ q: t.querySelector(".ask-line")?.textContent || "", a: (t.querySelector(".answer")?.textContent || "").trim() })));
  const second = turns.filter((t) => /second of two/.test(t.q));
  check("then it's answered in that same place, once", second.length === 1 && second[0].a.length > 0 && !/Next, after/.test(second[0].a),
    JSON.stringify(second).slice(0, 160));
  check("and the first answer went to the first question", turns.some((t) => /first of two/.test(t.q) && t.a.length > 0));
  await page.keyboard.press("Escape"); await sleep(1100); await page.keyboard.press("Escape");

  // 8. A long pause mid-question in insert mode (thinking) doesn't send half of it; Ctrl+C sends all of it.
  const asksBefore = (await pair()).asks.length;
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair is there a way to", { delay: 15 });
  await sleep(9500);
  check("a pause in insert mode doesn't ask the half-written question", (await pair()).asks.length === asksBefore, (await pair()).asks.slice(-1)[0]);
  await page.keyboard.type(" sort pairs by second", { delay: 15 });
  await page.keyboard.press("Control+c");
  check("Ctrl+C asks the whole question", (await waitAsk(/is there a way to sort pairs by second/, 3000)) >= 0);
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 20000 });

  // 9. The extension reloaded under an open tab (as an update does): this tab's Pair is cut off. Asking says so,
  // instead of looking busy forever.
  await page.keyboard.press("Escape"); await sleep(1100); await page.keyboard.press("Escape");
  await sw.evaluate(() => chrome.runtime.reload()).catch(() => {});
  await sleep(1500);
  await page.keyboard.press("o");
  await page.keyboard.type("// @pair are you still there", { delay: 0 });
  await page.keyboard.press("Control+c");
  await sleep(1500);
  const cutOff = await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".card")?.textContent || "");
  check("after an extension reload, asking says to reload the tab", /Reload this tab/.test(cutOff), cutOff.slice(-120));

  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
