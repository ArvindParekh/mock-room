// End-to-end check of the back-end and full-stack round and of talking a round over afterwards. It starts its own
// Mock Room on a test port, with the stand-in Claude and a scratch sessions folder, so nothing it does touches their
// real rounds or subscription. Their server code really runs (Node, Express, SQLite).
//
//   PLAYWRIGHT=/path/to/node_modules/playwright CHROMIUM=/path/to/chrome node mockroom/tests/backend_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "backend-e2e-"));
const PORT = Number(process.env.BACKEND_PORT || 8768);
const BASE = `http://127.0.0.1:${PORT}`;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const SCRATCH = fs.mkdtempSync(path.join(os.tmpdir(), "backend-data-"));
const MOCKS = path.join(SCRATCH, "mocks");
fs.mkdirSync(MOCKS);
fs.writeFileSync(path.join(SCRATCH, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
// A finished round to talk over: transcript, final code and a scorecard, as the room writes them.
const TALK = "2026-11-12-100000-frontend";
fs.mkdirSync(path.join(MOCKS, TALK));
fs.writeFileSync(path.join(MOCKS, TALK, "events.jsonl"), JSON.stringify({ t: 8, who: "interviewer", text: "Hi, I'm Dana, thanks for joining." }) + "\n");
fs.writeFileSync(path.join(MOCKS, TALK, "transcript.md"), "# Front-end (React) mock\n\n- Round: Front-end (React), 30 min planned, 29:00 actual\n- Company: none\n\n## Transcript\n- [0:08] **Interviewer:** Hi, I'm Dana.\n");
fs.writeFileSync(path.join(MOCKS, TALK, "scorecard.md"), '**Verdict:** Lean no hire. Missed the race.\n\n```json\n{"verdict": "Lean no hire", "scores": {"correctness": 1}, "topic": "search", "fix_first": "Guard stale responses.", "units": [], "unit_passed": null}\n```\n');

const env = { ...process.env, MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"),
  MOCKROOM_SESSIONS: MOCKS, MOCKROOM_MOCKS_LOG: path.join(SCRATCH, "mocks.md"),
  PREP_LOG: path.join(SCRATCH, "log.tsv"), PAIR_JOURNAL: path.join(SCRATCH, "pair.jsonl"), FAKE_CLAUDE_DELAY: "0.01" };
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { env, stdio: ["ignore", "pipe", "pipe"] });
let serverLog = "";
server.stdout.on("data", (b) => { serverLog += b; });
server.stderr.on("data", (b) => { serverLog += b; });

const SERVER_TS = `import express from "express";
import { db } from "./db.ts";

const app = express();
app.use(express.json());
app.get("/health", (req, res) => res.json({ ok: true }));
app.get("/users/:id", (req, res) => {
  const user = db.prepare("SELECT * FROM users WHERE id = ?").get(Number(req.params.id));
  if (!user) return res.status(404).json({ error: "not found" });
  res.json(user);
});
app.post("/notes", (req, res) => {
  if (!req.body.text) return res.status(400).json({ error: "text is required" });
  res.status(201).json({ id: 1, text: req.body.text });
});
app.listen(3000, () => console.log("ready on 3000"));
`;
const APP_TSX = `function App() {
  const [user, setUser] = useState(null);
  useEffect(() => { fetch("/users/1").then((r) => r.json()).then(setUser); }, []);
  return <div className="p-4">{user ? <b id="who">{user.name}</b> : "Loading"}</div>;
}
`;

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "backend-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1440, height: 900 },
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  const page = await ctx.newPage();
  const errors = [];
  // Disposing a Monaco editor cancels its own pending work with a "Canceled" rejection (Monaco's, not ours; the
  // page keeps it out of the console, but the devtools protocol still reports it). Anything else is a real error.
  page.on("pageerror", (e) => {
    if (e.message === "Canceled" && /monaco-editor/.test(e.stack || "")) return;
    errors.push(`[after "${(results[results.length - 1] || {}).name}"] ` + e.message + " @ " + (e.stack || "").split("\n").slice(1, 4).join(" < "));
  });
  await page.addInitScript(() => { try { localStorage.setItem("mockroom.editor", JSON.stringify("coderpad")); } catch (_) {} });

  // ---- the tile and the sheet ----
  await page.goto(BASE + "/");
  await page.waitForSelector('.tile[data-mode="backend"]', { timeout: 10000 });
  check("home has a back-end and full-stack tile", /Back End & Full Stack/.test(await page.textContent('.tile[data-mode="backend"]')));
  await page.screenshot({ path: path.join(OUT, "1-home.png") });
  await page.click('.tile[data-mode="backend"]');
  await page.waitForSelector("#sheet:not([hidden]) #shape-wrap:not([hidden])");
  check("the sheet offers API or full stack", /API/.test(await page.textContent("#shape-wrap")) && /Full stack/.test(await page.textContent("#shape-wrap")));
  await page.screenshot({ path: path.join(OUT, "2-sheet.png") });

  // ---- an API round ----
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden]) #server-wrap:not([hidden])", { timeout: 20000 });
  await page.waitForFunction(() => window.monaco && st.editor && st.editor.ed, null, { timeout: 25000 });
  await page.waitForFunction(() => /Users API/.test(document.getElementById("pad").textContent), null, { timeout: 15000 });
  check("the interviewer puts the problem on the pad", true);
  await page.waitForSelector("#server-requests .exchange.from-interviewer", { timeout: 15000 });
  check("the interviewer's own request shows, from the interviewer", /GET/.test(await page.textContent("#server-requests .from-interviewer")) && /200/.test(await page.textContent("#server-requests .from-interviewer")),
    (await page.textContent("#server-requests .from-interviewer .ex-line")).replace(/\s+/g, " ").replace(/(\d{3})(\d+ ms)/, "$1, $2"));
  if (process.env.DEBUG_TIMING) {
    const sx = await page.evaluate(async () => (await (await post("/api/backend/state", { sid: st.sid })).json()));
    for (const l of sx.log) console.log("LOG", l.t.toFixed(2), l.stream, l.text);
    for (const e of sx.exchanges) console.log("EX", e.at.toFixed(2), e.who, e.status, e.ms);
  }
  check("the server says it's running", /Running/.test(await page.textContent("#server-status")), await page.textContent("#server-status"));
  await page.evaluate((code) => st.editor.ed.setValue(code), SERVER_TS);
  await page.fill("#server-requests .req-path", "/users/3");
  await page.click("#server-requests .req-send");
  await page.waitForFunction(() => /users\/3/.test(document.querySelector("#server-requests .exchange .ex-path")?.textContent || ""), null, { timeout: 10000 });
  await page.click("#server-requests .exchange:first-child .ex-line");
  check("a request reaches their new code and the database", /Maya Garcia/.test(await page.textContent("#server-requests .exchange:first-child .ex-response")));
  await page.selectOption("#server-requests .req-method", "POST");
  await page.fill("#server-requests .req-path", "/notes");
  await page.fill("#server-requests .req-body", "{}");
  await page.click("#server-requests .req-send");
  await page.waitForFunction(() => /400/.test(document.querySelector("#server-requests .exchange .ex-status")?.textContent || ""), null, { timeout: 10000 });
  check("a POST with a bad body gets their 400", true);
  await page.waitForFunction(() => /ready on 3000/.test(document.getElementById("server-log").textContent), null, { timeout: 5000 }).catch(() => {});
  check("the log shows what their server printed", /ready on 3000/.test(await page.textContent("#server-log")));
  await page.screenshot({ path: path.join(OUT, "3-api-round.png") });
  await page.evaluate(() => st.editor.ed.setValue("import express from 'express';\nconst app = express(;\n"));
  await page.waitForFunction(() => /Crashed/.test(document.getElementById("server-status").textContent), null, { timeout: 15000 }).catch(() => {});
  check("broken code crashes the server, and says so", /Crashed/.test(await page.textContent("#server-status")), await page.textContent("#server-status"));
  check("the crash is in the log", /SyntaxError/.test(await page.textContent("#server-log")));
  await page.evaluate((code) => st.editor.ed.setValue(code), SERVER_TS);
  await page.waitForFunction(() => /Running/.test(document.getElementById("server-status").textContent), null, { timeout: 15000 }).catch(() => {});
  check("fixing it brings the server back", /Running/.test(await page.textContent("#server-status")));
  const sid = await page.evaluate(() => st.sid);
  const dir = await page.evaluate(async (sid) => (await (await post("/api/end", { sid, score_anyway: true })).json()).dir, sid);
  await page.evaluate(() => { st.ended = true; });
  const transcript = fs.readFileSync(path.join(dir, "transcript.md"), "utf8");
  check("the transcript records their requests and the interviewer's", /\(request\).*The candidate sent POST \/notes/.test(transcript) && /\(request\).*You \(the interviewer\) sent GET \/health/.test(transcript));
  check("the final server.ts is saved", fs.existsSync(path.join(dir, "server.ts")) && /\/notes/.test(fs.readFileSync(path.join(dir, "server.ts"), "utf8")));
  check("the round's server stopped with it", (await page.evaluate(async (sid) => (await post("/api/backend/state", { sid })).status, sid)) !== 200);

  // ---- a full-stack round ----
  await page.addInitScript(() => { try { localStorage.setItem("mockroom.shape", JSON.stringify("fullstack")); } catch (_) {} });
  await page.goto(BASE + "/?mode=backend");
  await page.waitForSelector("#sheet:not([hidden])");
  await page.click("#start");
  await page.waitForFunction(() => window.monaco && st.editor && st.editor.models, null, { timeout: 25000 });
  check("full stack has server.ts and App.tsx as tabs", (await page.locator(".file-tabs .file-tab").count()) === 2);
  check("full stack shows the preview and the requests together", await page.isVisible("#preview-wrap") && await page.isVisible("#server-wrap"));
  await page.evaluate(([s, a]) => { st.editor.models["server.ts"].setValue(s); st.editor.models["App.tsx"].setValue(a); }, [SERVER_TS, APP_TSX]);
  const who = page.frameLocator("#preview").locator("#who");
  await who.waitFor({ timeout: 20000 }).catch(() => {});
  check("the preview's fetch reaches their server", (await who.count()) && (await who.textContent()) === "Ava Chen");
  await page.waitForSelector('#server-requests .ex-who[data-who="preview"]', { timeout: 8000 }).catch(() => {});
  check("the preview's requests show in the panel", (await page.locator('#server-requests .ex-who[data-who="preview"]').count()) >= 1);
  await page.screenshot({ path: path.join(OUT, "4-fullstack.png") });
  const sid2 = await page.evaluate(() => st.sid);
  const dir2 = await page.evaluate(async (sid) => (await (await post("/api/end", { sid, score_anyway: true, files: st.editor.files })).json()).dir, sid2);
  await page.evaluate(() => { st.ended = true; });
  check("both files are saved", fs.existsSync(path.join(dir2, "App.tsx")) && /Ava|users\/1/.test(fs.readFileSync(path.join(dir2, "App.tsx"), "utf8")));
  check("the round remembers its shape", JSON.parse(fs.readFileSync(path.join(dir2, "round.json"), "utf8")).shape === "fullstack");

  // ---- its answer key and practice ----
  const name2 = path.basename(dir2);
  // The stand-in round has no pad of its own beyond the opening; that's enough for a key.
  let a = await page.evaluate(async (id) => (await (await post("/api/answer", { id, write: true })).json()), name2);
  for (let i = 0; i < 40 && a.status === "writing"; i++) { await sleep(500); a = await page.evaluate(async (id) => (await (await post("/api/answer", { id })).json()), name2); }
  check("a back-end key is started and kept only if its server comes up", a.status === "ready" && a.verified === true, `${a.status} ${a.verified} ${a.error || ""}`);
  await page.goto(`${BASE}/#/practice/${name2}`);
  await page.waitForFunction(() => pr.editor && pr.editor.models, null, { timeout: 25000 });
  check("practice gives both files as tabs", (await page.locator("#pr-editor-wrap .file-tab").count()) === 2);
  await page.evaluate(([s, ap]) => { pr.editor.models["server.ts"].setValue(s); pr.editor.models["App.tsx"].setValue(ap); }, [SERVER_TS, APP_TSX]);
  await page.fill("#pr-run .req-path", "/users/2");
  await page.click("#pr-run .req-send");
  await page.waitForFunction(() => /users\/2/.test(document.querySelector("#pr-run .exchange .ex-path")?.textContent || ""), null, { timeout: 15000 });
  await page.click("#pr-run .exchange:first-child .ex-line");
  // The response fills in as the row opens; wait for it rather than read it the moment after the click.
  await page.waitForFunction(() => /Liam/.test(document.querySelector("#pr-run .exchange:first-child .ex-response")?.textContent || ""), null, { timeout: 10000 }).catch(() => {});
  check("practice runs their server too", /Liam/.test(await page.textContent("#pr-run .exchange:first-child .ex-response")));
  await page.screenshot({ path: path.join(OUT, "5-practice.png") });

  // ---- talking a round over ----
  await page.goto(`${BASE}/#/round/${TALK}`);
  await page.waitForSelector("#talk-open:not([hidden])", { timeout: 10000 });
  check("a finished round offers to talk it over", true);
  await page.click("#talk-open");
  await page.waitForSelector("#talk:not([hidden]) .talk-starter");
  check("the drawer names the interviewer from the round", /Dana/.test(await page.textContent("#talk-title")), await page.textContent("#talk-title"));
  await page.click(".talk-starter");
  await page.press("#talk-input", "Enter");
  await page.waitForSelector(".talk-them:not(.writing) li", { timeout: 15000 });
  check("the reply streams in, with lists and code", (await page.locator(".talk-them li").count()) === 2 && (await page.locator(".talk-them .talk-code").count()) === 1);
  check("it heard what they wrote", /another approach/.test(await page.textContent(".talk-them")));
  await page.screenshot({ path: path.join(OUT, "6-talk.png") });
  await page.reload();
  await page.waitForSelector("#talk-open:not([hidden])", { timeout: 10000 });
  await page.click("#talk-open");
  await page.waitForSelector("#talk .talk-you", { timeout: 8000 });
  check("the conversation is kept with the round", (await page.locator("#talk .talk-msg").count()) === 2 && fs.existsSync(path.join(MOCKS, TALK, "talk.jsonl")));
  check("leaving the report hides the drawer", await (async () => { await page.goto(`${BASE}/#/history`); await sleep(400); return page.isHidden("#talk-open"); })());

  check("no page errors", errors.length === 0, errors.join(" | "));
  await ctx.close();
  server.kill();
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} passed; screenshots in ${OUT}`);
  if (failed.length) console.log("server log tail:\n" + serverLog.slice(-2500));
  fs.rmSync(SCRATCH, { recursive: true, force: true });
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error(e); console.log("server log tail:\n" + serverLog.slice(-2500)); server.kill(); process.exit(2); });
