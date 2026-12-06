// Who has the floor on the call (app.js: speakOrHold, interruptInterviewer), end to end: the real page and server,
// the stand-in Claude, a stand-in voice (each line "plays" for 1.5 s) and speech fed straight to the page's own
// onPartial/onTurn, so the timing is exact. Its own server on a test port, with scratch data.
//
//   held:    the user starts talking again after their turn went out, before the reply is ready: the interviewer holds it
//            back, says nothing, and the next turn tells it so.
//   overlap: the user starts within moments of the voice: they started together, and it's put that way.
//   barge:   the user starts well into a line: the user spoke up while it talked.
// Then the transcript the scorer reads: the (room) lines, and their long sentence stamped from when the user began it.
//
//   PLAYWRIGHT=... CHROMIUM=... node mockroom/tests/floor_e2e.js [outdir]
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "../..");
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "floor-"));
fs.mkdirSync(OUT, { recursive: true });
const PORT = 8778, BASE = `http://127.0.0.1:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => { results.push(!!ok); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ": " + detail : ""}`); };

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "floor-data-"));
fs.mkdirSync(path.join(scratch, "mocks"));
fs.writeFileSync(path.join(scratch, "log.tsv"), "date\tslug\tname\tresult\tminutes\tnote\n");  // a fresh practice log: just the header (scripts/log.py FIELDS)
// Three sentences, streamed slowly enough that the first is complete only about a second after the turn goes out.
const REPLY = "Sure, that makes sense to me. Walk me through how you would handle duplicates. Then tell me the complexity.";
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(ROOT, "mockroom/server.py")], { stdio: "ignore", env: { ...process.env,
  MOCKROOM_PORT: String(PORT), MOCKROOM_CLAUDE: path.join(ROOT, "mockroom/tests/fake_claude.py"), MOCKROOM_SESSIONS: path.join(scratch, "mocks"),
  MOCKROOM_MOCKS_LOG: path.join(scratch, "mocks.md"), PREP_LOG: path.join(scratch, "log.tsv"),
  PAIR_JOURNAL: path.join(scratch, "pair.jsonl"), PAIR_SESSIONS: path.join(scratch, "pair"), PRACTICE_STATE: path.join(scratch, "practice.jsonl"),
  FAKE_CLAUDE_DELAY: "0.04", FAKE_CLAUDE_REPLY: REPLY, XDG_RUNTIME_DIR: scratch } });

(async () => {
  for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE + "/")).ok) break; } catch (_) {} await sleep(200); }
  const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "floor-profile-")), {
    headless: false, executablePath: process.env.CHROMIUM, viewport: { width: 1400, height: 900 },
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${BASE}/?mode=behavioral&minutes=10`);
  await page.waitForSelector("#sheet:not([hidden])", { timeout: 10000 });
  // No speech services (Chrome's recognizer hears nothing from the fake mic; speech is fed in below), and a voice
  // whose lines "play" for 1.5 s each, starting 0.4 s after they're queued.
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (![...el.options].some((o) => o.value === v)) el.add(new Option(v, v)); el.value = v; };
    set("stt", "chrome"); set("voice-service", "chrome");
    document.getElementById("headphones").checked = true;
    Voice.prototype.enqueue = function (text) {
      const epoch = this.epoch, now = Date.now();
      if (this.fakeEpoch !== epoch) { this.fakeEpoch = epoch; this.fakeFree = 0; }  // stop() empties the line
      const begin = Math.max(now + 400, this.fakeFree || 0);
      this.fakeFree = begin + 1500;
      this.chromeCount++;
      setTimeout(() => { if (epoch === this.epoch) this.opts.onSpoken(text); }, begin - now);
      setTimeout(() => { if (epoch !== this.epoch) return; this.chromeCount = Math.max(0, this.chromeCount - 1); this.checkIdle(); }, this.fakeFree - now);
    };
  });
  await page.click("#start");
  await page.waitForSelector("#room:not([hidden])", { timeout: 20000 });
  const idle = () => page.waitForFunction(() => st.joined && !st.inflight && !st.voice.speaking && !st.queued && !st.heard, null, { timeout: 30000 });
  await idle();
  const sid = await page.evaluate(() => st.sid);

  // ---- held: the user goes on talking after the pause that ended their turn ----
  await page.evaluate(() => { onPartial("so I would sort them first"); onTurn("So I would sort them first."); });
  await page.waitForFunction(() => st.inflight, null, { timeout: 5000 });
  await page.evaluate(() => onPartial("and then"));  // they've started again before the reply is ready
  await page.waitForFunction(() => !st.inflight, null, { timeout: 20000 });
  const held = await page.evaluate(() => ({ floor: st.floor, spoken: st.spokenThisTurn, speaking: st.voice.speaking, dropped: st.droppedTurn === st.turnId }));
  check("held: the reply isn't said over them", held.dropped && !held.spoken.trim() && !held.speaking, JSON.stringify(held));
  check("held: the next turn will say it was held back", held.floor && held.floor.kind === "held", JSON.stringify(held.floor));
  await sleep(2600);  // their sentence runs on; the transcriber finishes it later
  await page.evaluate(() => onTurn("and then I would merge any two neighbours that overlap, one pass left to right."));
  await page.waitForFunction(() => st.floor === null && st.turnId >= 3, null, { timeout: 15000 });
  await idle();

  // ---- overlap: the user starts just as the voice does ----
  // A new turn's reply starting to play (spokenThisTurn starts empty with each turn).
  const replyAudible = async (say, said) => {
    const before = await page.evaluate(() => st.turnId);
    await page.evaluate(([a, b]) => { onPartial(a); onTurn(b); }, [say, said]);
    await page.waitForFunction((n) => st.turnId > n && st.spokenThisTurn.trim().length > 0, before, { timeout: 20000 });
  };
  await replyAudible("okay", "Okay.");
  await page.evaluate(() => onPartial("wait so the"));
  const overlap = await page.evaluate(() => ({ floor: st.floor, speaking: st.voice.speaking }));
  check("overlap: the voice stops", !overlap.speaking);
  check("overlap: put as starting together, with how far it got", overlap.floor && overlap.floor.kind === "overlap" && /makes sense/.test(overlap.floor.heard), JSON.stringify(overlap.floor));
  await page.evaluate(() => onTurn("Wait, so the input can have duplicates?"));
  await idle();

  // ---- barge: the user speaks up well into the reply ----
  await replyAudible("right", "Right.");
  await sleep(2400);
  const stillTalking = await page.evaluate(() => st.voice.speaking);
  await page.evaluate(() => onPartial("sorry one question"));
  const barge = await page.evaluate(() => ({ floor: st.floor, speaking: st.voice.speaking }));
  check("barge: they spoke up while it talked, and it stopped", stillTalking && !barge.speaking && barge.floor && barge.floor.kind === "barge", JSON.stringify(barge.floor));
  await page.evaluate(() => onTurn("Sorry, one question: is the input sorted?"));
  await idle();

  // ---- what the scorer will read ----
  await page.evaluate(() => endInterview());
  await page.waitForSelector("#results-foot:not([hidden])", { timeout: 60000 }).catch(() => {});
  const dir = fs.readdirSync(path.join(scratch, "mocks")).map((d) => path.join(scratch, "mocks", d)).find((d) => fs.existsSync(path.join(d, "transcript.md")));
  const tr = dir ? fs.readFileSync(path.join(dir, "transcript.md"), "utf8") : "";
  const rooms = tr.split("\n").filter((l) => l.includes("**(room):**"));
  check("the transcript says the held reply was never said aloud", rooms.some((l) => /never said aloud/.test(l)), rooms[0]);
  check("…and that the overlap was timing, not an interruption", rooms.some((l) => /same moment/.test(l) && /not an interruption/.test(l)), rooms[1]);
  check("…and that they spoke up, neutrally", rooms.some((l) => /spoke up while the interviewer was talking/.test(l)), rooms[2]);
  check("no 'interrupted you' notes in their words any more", !/interrupted you/i.test(tr));
  const merge = tr.split("\n").find((l) => /merge any two neighbours/.test(l)) || "";
  check("their long sentence is stamped from when they began it", /^- \[\d+:\d{2}–\d+:\d{2}\] \*\*Candidate:\*\*/.test(merge), merge.slice(0, 60));
  check("no page errors", errors.length === 0, errors.slice(0, 3).join(" | "));
  await page.screenshot({ path: path.join(OUT, "floor-results.png") });
  await ctx.close();
  server.kill();
  fs.rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error(e); server.kill(); process.exit(2); });
