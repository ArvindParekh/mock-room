// Pair on NeetCode (neetcode.io, where the user does LeetCode's paywalled problems), end to end on the real page with the
// extension loaded, against the same test server as pair_e2e.js (stand-in Claude, scratch data; PAIR_SESSIONS must be
// set for both, so the test can read the session's prompt). NeetCode's Run and Submit need a login, so this checks
// everything up to them: the editor reached through the MonacoEnvironment hook (bridge.js), the problem's details from
// NeetCode's own metadata without its written solution, the bank mapping the problem to its LeetCode slug, a question
// asked with their code, and a "# @pair" comment answered and taken out of NeetCode's editor.
//
//   PLAYWRIGHT=... CHROMIUM=... PAIR_SESSIONS=... node mockroom/tests/pair_neetcode_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const EXT = path.resolve(__dirname, "../../pair/extension");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "pair-neetcode-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = Number(process.env.PAIR_PORT || 8766);
const SESSIONS = process.env.PAIR_SESSIONS;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

(async () => {
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-nc-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker", { timeout: 15000 });
  await sw.evaluate(async (port) => chrome.storage.sync.set({ port, proactive: "quiet", inline: true, testScale: 0.05 }), PORT);
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const before = SESSIONS && fs.existsSync(SESSIONS) ? new Set(fs.readdirSync(SESSIONS)) : new Set();

  await page.goto("https://neetcode.io/problems/meeting-schedule/question", { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => document.querySelector("pair-helper")?.shadowRoot?.querySelector(".orb"), null, { timeout: 25000 }).catch(() => {});
  check("Pair mounts on a NeetCode problem", await page.evaluate(() => !!document.querySelector("pair-helper")));
  await page.waitForFunction(() => window.monaco && monaco.editor.getEditors().some((e) => /canAttendMeetings/.test(e.getValue())), null, { timeout: 25000 }).catch(() => {});
  check("NeetCode's editor is reachable (window.monaco, through the hook)", await page.evaluate(() => !!window.monaco && monaco.editor.getEditors().some((e) => /canAttendMeetings/.test(e.getValue()))));
  const text = (sel) => page.evaluate((s) => document.querySelector("pair-helper").shadowRoot.querySelector(s)?.textContent || "", sel);
  const stateOf = () => page.evaluate(() => document.querySelector("pair-helper").shadowRoot.querySelector(".pair").dataset.state);
  await page.waitForFunction(() => document.querySelector("pair-helper").shadowRoot.querySelector(".pair").dataset.state === "idle", null, { timeout: 20000 }).catch(() => {});
  check("Pair's session opened against the Mock Room", (await stateOf()) === "idle", await stateOf());

  // What Pair was told about the problem: NeetCode's own details, mapped to LeetCode's slug, never the article.
  let prompt = "";
  if (SESSIONS) {
    for (let i = 0; i < 20 && !prompt; i++) {
      const dir = fs.readdirSync(SESSIONS).find((d) => !before.has(d) && /meeting-rooms/.test(d));
      if (dir && fs.existsSync(path.join(SESSIONS, dir, "system-prompt.md"))) prompt = fs.readFileSync(path.join(SESSIONS, dir, "system-prompt.md"), "utf8");
      else await page.waitForTimeout(500);
    }
    check("the problem is mapped to its LeetCode slug (the bank's meeting-rooms)", !!prompt);
    check("Pair gets the title, difficulty and statement from NeetCode", /\*\*Meeting Rooms\*\* \(Easy\)/.test(prompt) && /determine if a person could add all meetings/.test(prompt) && /neetcode\.io/.test(prompt),
      prompt.split("## The problem")[1]?.slice(0, 160).replace(/\s+/g, " "));
    check("NeetCode's hints are kept apart, as LeetCode's are", /NeetCode's own hints/.test(prompt) && /sorted in ascending order by their start values/.test(prompt));
    check("never NeetCode's written solution, nor its company-tag upsell", !/Brute Force|Prerequisites|min\(A\.end, B\.end\)|NeetCode Pro/.test(prompt));
  }

  // A question asked with Alt+K goes with their NeetCode code.
  await page.evaluate(() => monaco.editor.getEditors().find((e) => /canAttendMeetings/.test(e.getValue())).focus());
  await page.keyboard.press("Alt+k");
  await page.waitForFunction(() => !document.querySelector("pair-helper").shadowRoot.querySelector(".card").hidden, null, { timeout: 5000 }).catch(() => {});
  await page.keyboard.type("how do I sort by the start time");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => /saw \d+ lines/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".answer")?.textContent || ""), null, { timeout: 20000 }).catch(() => {});
  const ans = await text(".answer");
  check("a question goes with their NeetCode code", /saw \d+ lines/.test(ans) && !/saw 0 lines/.test(ans), ans.match(/saw \d+ lines/)?.[0]);
  await page.screenshot({ path: path.join(OUT, "1-answer.png") });
  await page.keyboard.press("Escape");

  // A "# @pair" question in NeetCode's editor is answered, then taken out of the code.
  await page.evaluate(() => {
    const ed = monaco.editor.getEditors().find((e) => /canAttendMeetings/.test(e.getValue()));
    const m = ed.getModel(), last = m.getLineCount();
    ed.executeEdits("test", [{ range: new monaco.Range(last, m.getLineMaxColumn(last), last, m.getLineMaxColumn(last)), text: "\n        # @pair how do I get the start of an interval" }]);
    ed.focus();
  });
  await page.keyboard.press("Escape");  // finishing the line asks it at once
  await page.waitForFunction(() => /how do I get the start of an interval/.test(document.querySelector("pair-helper").shadowRoot.textContent), null, { timeout: 15000 }).catch(() => {});
  check("an @pair comment on NeetCode gets an answer", /how do I get the start of an interval/.test(await page.evaluate(() => document.querySelector("pair-helper").shadowRoot.textContent)));
  await page.waitForFunction(() => !monaco.editor.getEditors().some((e) => /@pair how do I get the start/.test(e.getValue())), null, { timeout: 15000 }).catch(() => {});
  check("once answered, the comment comes out of NeetCode's editor", await page.evaluate(() => !monaco.editor.getEditors().some((e) => /@pair how do I get the start/.test(e.getValue()))));
  await page.screenshot({ path: path.join(OUT, "2-inline.png") });

  // NeetCode's Run and Submit (Judge0 results per test case), stubbed with the shape a real Run answered with.
  const judge = (id, description, extra = {}) => ({ token: "t", language_id: 1, status: { id, description }, stdout: "", stderr: "",
    compile_output: null, test_case_count: 1, correct_test_case_count: id === 3 ? 1 : 0,
    last_executed_test_case: { input: "intervals=[(0,30),(5,10),(15,20)]", expected_output: "false", test_case_index: 0 }, user_logs: "", ...extra });
  await page.route("**/api/runCodeFunctionHttp", (r) => r.fulfill({ json: { data: [
    judge(11, "Runtime Error (NZEC)", { stderr: "  File \"/box/main.py\", line 13\n    def read_input():\nIndentationError: expected an indented block after function definition on line 10\n" }),
    judge(11, "Runtime Error (NZEC)", { stderr: "IndentationError: expected an indented block" })] } }));
  await page.route("**/api/submitCodeFunctionHttp", (r) => r.fulfill({ json: { data: [judge(3, "Accepted", { test_case_count: 12, correct_test_case_count: 12 })] } }));
  await page.evaluate(() => fetch("/api/runCodeFunctionHttp", { method: "POST", body: "{}" }));
  await page.waitForTimeout(800);
  await page.keyboard.press("Alt+k");
  await page.waitForTimeout(600);
  check("a NeetCode Run's error reaches Pair, which offers to explain it", /Explain the error/.test(await text(".chips")), await text(".chips"));
  await page.keyboard.press("Escape");
  await page.evaluate(() => fetch("/api/submitCodeFunctionHttp", { method: "POST", body: "{}" }));
  await page.waitForFunction(() => /Accepted in/.test(document.querySelector("pair-helper").shadowRoot.querySelector(".log h4")?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
  check("an accepted NeetCode Submit brings the log card", /Accepted in/.test(await text(".log h4")), await text(".log h4"));
  await page.screenshot({ path: path.join(OUT, "3-accepted.png") });
  const SOL = process.env.PAIR_SOLUTIONS;
  if (SOL) {
    const kept = () => { try { return fs.readFileSync(SOL, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)).find((r) => r.site === "neetcode"); } catch (_) { return null; } };
    for (let i = 0; i < 20 && !kept(); i++) await page.waitForTimeout(250);
    const k = kept();
    check("the accepted NeetCode code is kept under LeetCode's slug", k && k.slug === "meeting-rooms" && k.status === "Accepted" && /canAttendMeetings/.test(k.code),
      k ? `${k.slug} ${k.status}` : "not kept");
  }

  check("no page errors from Pair", !errors.some((m) => /pair|bridge/i.test(m)), errors.filter((m) => /pair|bridge/i.test(m)).slice(0, 3).join(" | "));
  fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 2));
  console.log(`\n${results.filter((r) => r.ok).length}/${results.length} passed; screenshots in ${OUT}`);
  await ctx.close();
  process.exit(results.every((r) => r.ok) ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
