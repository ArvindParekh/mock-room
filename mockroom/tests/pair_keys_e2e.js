// Pair's input, from the keyboard: typing anywhere on the open panel lands in the input (never typing in the
// editor), the command menu moves with Ctrl+J/K (or the arrows) and accepts with Ctrl+Y, Ctrl+P brings back the last
// question, Ctrl+[ closes, and a check Pair runs shows as "Running code". Then the header (the time, amber past the
// target; the hint ladder, which asks for the next hint when clicked) and Esc from the editor, which closes Pair
// unless the editor has a use for it (its find box). Its own Mock Room, stand-in Claude.
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/pair_keys_e2e.js
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const EXT = path.join(ROOT, "pair/extension");
const PORT = 8772;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "pair-keys-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"), FAKE_CLAUDE_DELAY: "0.02" } });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/`)).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-keys-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker");
  // The attempt started 25 minutes ago: past Two Sum's 20-minute target (Easy), so the header's clock is amber.
  await sw.evaluate(async (port) => { await chrome.storage.sync.set({ port, proactive: "quiet", inline: true });
    await chrome.storage.local.set({ pairTipShown: 9, "pairStart:two-sum": Date.now() - 25 * 60000 }); }, PORT);
  const page = await ctx.newPage();
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().length, null, { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 20000 });
  await sleep(2500);
  const r = (fn, arg) => page.evaluate(([f, a]) => new Function("root", "a", f)(document.querySelector("pair-helper").shadowRoot, a), [fn, arg]);
  const inputValue = () => r("return root.querySelector('textarea').value");
  const focusedInInput = () => r("return root.activeElement === root.querySelector('textarea')");
  const editorCode = () => page.evaluate(() => monaco.editor.getEditors().find((e) => e.getModel().getLanguageId() !== "plaintext").getModel().getValue());

  // Ask once, so there's an answer on the panel and a question in the history.
  await page.mouse.click(790, 200);
  await page.keyboard.press("Alt+k");
  await page.keyboard.type("what does enumerate return");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending") && document.querySelector("pair-helper").shadowRoot.querySelector(".answer")?.textContent, null, { timeout: 15000 });

  // 1. Type-to-focus: the keyboard on one of Pair's buttons, then typing, lands in the input.
  await r("root.querySelector('.chip').focus()");
  check("a button of Pair's has the keyboard", !(await focusedInInput()));
  await page.keyboard.type("zip");
  check("typing goes to the input", (await inputValue()) === "zip" && await focusedInInput(), JSON.stringify(await inputValue()));
  await r("const t = root.querySelector('textarea'); t.value = ''; t.dispatchEvent(new Event('input'))");
  // Space on a button presses it rather than typing (a stand-in button inside the panel, so no real action runs).
  await r("window.__spacePressed = 0; const b = document.createElement('button'); b.id = 'probe'; b.onclick = () => window.__spacePressed++; root.querySelector('.card').append(b); b.focus()");
  await page.keyboard.press("Space");
  check("Space on one of Pair's buttons presses it", (await inputValue()) === "" && await r("return window.__spacePressed === 1"), JSON.stringify(await inputValue()));
  await r("root.getElementById('probe').remove()");
  await r("const t = root.querySelector('textarea'); t.value = ''; t.dispatchEvent(new Event('input'))");

  // 2. ...but never typing in the editor.
  const codeBefore = await editorCode();
  await page.mouse.click(790, 200);
  await page.keyboard.type("x");
  check("typing in the editor stays in the editor", (await editorCode()) !== codeBefore && (await inputValue()) === "");

  // 3. Ctrl+P brings back the last question; Ctrl+N returns to an empty input.
  await page.keyboard.press("Alt+k");
  await sleep(150);
  await page.keyboard.press("Control+p");
  check("Ctrl+P brings back the last question", (await inputValue()) === "what does enumerate return", await inputValue());
  await page.keyboard.press("Control+n");
  check("Ctrl+N goes forward again", (await inputValue()) === "", JSON.stringify(await inputValue()));

  // 4. The command menu: Ctrl+J and Ctrl+K move, Ctrl+Y runs, Ctrl+E closes.
  await page.keyboard.type("/");
  const selected = () => r("return root.querySelector('.menu .cmd[aria-selected=true] .slash')?.textContent");
  const first = await selected();
  await page.keyboard.press("Control+j");
  const second = await selected();
  await page.keyboard.press("Control+k");
  check("Ctrl+J and Ctrl+K move through the menu", first === "/hint" && second && second !== first && (await selected()) === first, `${first} ${second}`);
  await page.keyboard.press("Control+e");
  check("Ctrl+E closes the menu", await r("return root.querySelector('.menu').hidden"));
  await r("const t = root.querySelector('textarea'); t.value = ''; t.dispatchEvent(new Event('input'))");
  await page.keyboard.type("/wi");
  await page.keyboard.press("Control+y");
  check("Ctrl+Y runs the chosen command", await r("return root.querySelector('.card').classList.contains('wide')"));
  await page.keyboard.type("/wide");
  await page.keyboard.press("Enter");

  // 5. Ctrl+[ closes, like Esc; Esc with the page (not the editor) focused closes too.
  await page.keyboard.press("Control+BracketLeft");
  check("Ctrl+[ closes the panel", await r("return root.querySelector('.card').hidden"));
  await page.keyboard.press("Alt+k");
  await page.evaluate(() => { document.activeElement && document.activeElement.blur(); document.body.focus(); });
  await page.keyboard.press("Escape");
  check("Esc from the page closes it", await r("return root.querySelector('.card').hidden"));

  // 6. A check Pair runs shows as "Running code" until the answer resumes.
  await page.mouse.click(790, 200);
  await page.keyboard.press("Alt+k");
  await page.keyboard.type("does sorted keep ties in order? check it");
  await page.keyboard.press("Enter");
  let sawRunning = false;
  for (let i = 0; i < 40 && !sawRunning; i++) { sawRunning = await r("return /Running code/.test(root.querySelector('.answer:last-of-type, .turn:last-child .answer')?.textContent || '')"); if (!sawRunning) await sleep(60); }
  check("a check shows as Running code", sawRunning);
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 15000 });
  check("then the answer replaces it", !/Running code/.test(await r("return root.querySelector('.turn:last-child .answer').textContent")));

  // 7. The header: the time on the problem, and the hint ladder, which is also the button for the next hint.
  const head = () => r(`const t = root.querySelector('.time'), l = root.querySelector('.ladder');
    return { mins: t.textContent.trim(), over: t.classList.contains('over'), steps: l.children.length, lit: l.querySelectorAll('.on').length, shown: l.getBoundingClientRect().width > 0 }`);
  const h0 = await head();
  check("the header shows the time on the problem, amber past the target", /^2[56]m$/.test(h0.mins) && h0.over, JSON.stringify(h0));
  check("the hint ladder is there before any hint is used", h0.shown && h0.steps === 4 && h0.lit === 0, JSON.stringify(h0));
  await r("root.querySelector('.hints').click()");
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".ladder").dataset.level === "1", null, { timeout: 15000 });
  check("clicking the ladder asks for the next hint", /Hint 1 of 4/.test(await r("return root.querySelector('.turn:last-child .ask-line').textContent")) && (await head()).lit === 1);
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".pending"), null, { timeout: 15000 });

  // 8. Esc from the editor closes Pair when the editor has nothing to use it for, and leaves the keyboard there.
  const open = () => r("return !root.querySelector('.card').hidden");
  const inEditor = () => page.evaluate(() => !!document.activeElement?.closest(".monaco-editor"));
  await page.mouse.click(790, 200);
  const before8 = await editorCode();
  check("the panel stays open with the keyboard back in the editor", await open() && await inEditor());
  await sleep(1000);  // past the first second after the hint opened Pair, when an Esc is taken as a reflex
  await page.keyboard.press("Escape");
  check("Esc in the editor closes Pair", !(await open()));
  check("and the keyboard and the code stay as they were", await inEditor() && (await editorCode()) === before8);

  // 9. With the editor's find box open, that Esc closes the find box; the next one closes Pair.
  await page.keyboard.press("Alt+k");
  await page.mouse.click(790, 200);
  await page.keyboard.press("Control+f");
  await page.waitForFunction(() => document.querySelector(".monaco-editor .find-widget.visible"), null, { timeout: 5000 });
  await page.keyboard.press("Escape");
  await sleep(200);
  check("Esc with the find box open is the editor's", await open() && !(await page.evaluate(() => !!document.querySelector(".monaco-editor .find-widget.visible"))));
  await page.keyboard.press("Escape");
  check("the next Esc closes Pair", !(await open()));

  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
