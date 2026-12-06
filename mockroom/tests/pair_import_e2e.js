// The import of their LeetCode history when LeetCode's list of all their submissions comes back empty (pair.js,
// syncLeetCode): it asks problem by problem instead. Its own server (stand-in Claude, its own solutions file), the real
// extension on the real LeetCode page, LeetCode's answers stubbed. The first import asks about every candidate the
// server names (their bank, their log, what's kept); a later one only about problems with recent accepted submissions.
// pair_e2e.js covers the import when the all-submissions list does answer.
//
//   PLAYWRIGHT=... CHROMIUM=... node mockroom/tests/pair_import_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const EXT = path.join(ROOT, "pair/extension");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "pair-import-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = 8777;
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "pair-import-data-"));
const SOL = path.join(scratch, "solutions.jsonl");
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"), PAIR_SOLUTIONS: SOL,
  FAKE_CLAUDE_DELAY: "0.01", XDG_RUNTIME_DIR: scratch } });
const stored = () => { try { return fs.readFileSync(SOL, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)); } catch (_) { return []; } };

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/`)).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "pair-import-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1400, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
  const sw = ctx.serviceWorkers()[0] || await ctx.waitForEvent("serviceworker", { timeout: 15000 });
  await sw.evaluate(async (port) => chrome.storage.sync.set({ port, proactive: "quiet", inline: true, testScale: 0.05 }), PORT);
  const page = await ctx.newPage();

  const T = Math.floor(Date.now() / 1000) - 7200;
  const sub = (id, slug, title, lang, status, ago) => ({ id: String(id), title, titleSlug: slug, lang, statusDisplay: status, timestamp: String(T - ago) });
  const bySlug = {
    "longest-palindromic-substring": [sub(31, "longest-palindromic-substring", "Longest Palindromic Substring", "python3", "Accepted", 100),
                                      sub(30, "longest-palindromic-substring", "Longest Palindromic Substring", "python3", "Wrong Answer", 200)],
    "two-sum": [sub(11, "two-sum", "Two Sum", "python3", "Accepted", 300)],
  };
  let recent = [];
  const asked = [];
  await page.route("**/graphql/", (r) => {
    const body = r.request().postData() || "";
    const v = (() => { try { return JSON.parse(body).variables || {}; } catch (_) { return {}; } })();
    if (/pairSubs/.test(body)) return r.fulfill({ json: { data: { submissionList: { hasNext: false, submissions: [] } } } });
    if (/pairProblemSubs/.test(body)) {
      asked.push(v.slug);
      return r.fulfill({ json: { data: { questionSubmissionList: { hasNext: false, submissions: bySlug[v.slug] || [] } } } });
    }
    if (/pairRecent/.test(body)) return r.fulfill({ json: { data: { recentAcSubmissionList: recent } } });
    if (/pairSub\(/.test(body)) return r.fulfill({ json: { data: { submissionDetails: { code: `# submission ${v.id}\n`, lang: { name: "python3" } } } } });
    if (/userStatus/.test(body)) return r.fulfill({ json: { data: { userStatus: { isSignedIn: true, username: "someone" } } } });
    return r.continue();
  });

  // The first import: every candidate, one by one.
  await page.goto("https://leetcode.com/problems/two-sum/", { waitUntil: "domcontentloaded" });
  for (let i = 0; i < 240 && stored().length < 2; i++) await sleep(500);
  const first = stored();
  check("an empty all-submissions list falls back to asking problem by problem", asked.length > 200 && asked.includes("longest-palindromic-substring") && asked.includes("two-sum"),
    `${asked.length} problems asked about`);
  check("what's kept is per problem: the newest accepted (an older failed attempt isn't)", first.map((r) => r.id).sort().join() === "11,31", first.map((r) => r.id).join());

  // A later import asks only about problems LeetCode lists among their recent accepted submissions (and the one on screen).
  bySlug["valid-anagram"] = [sub(41, "valid-anagram", "Valid Anagram", "python3", "Accepted", -60)];
  recent = [{ titleSlug: "valid-anagram", timestamp: String(T + 60) }, { titleSlug: "two-sum", timestamp: String(T - 300) }];
  asked.length = 0;
  await sw.evaluate(() => chrome.storage.local.set({ lcSyncAt: 0 }));
  await page.reload({ waitUntil: "domcontentloaded" });
  for (let i = 0; i < 60 && !stored().some((r) => r.id === "41"); i++) await sleep(500);
  check("a later import asks only about recent activity", asked.sort().join() === "two-sum,valid-anagram", asked.join());
  check("and keeps what's new", stored().some((r) => r.id === "41" && r.slug === "valid-anagram") && stored().length === 3, stored().map((r) => r.id).join());

  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
