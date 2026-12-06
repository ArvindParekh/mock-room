# The Mock Room

A spoken interview in your browser. You talk; the interviewer listens, waits while you think out loud, asks
follow-ups, rations hints, keeps time, and writes a scorecard at the end. The interviewer runs on your own Claude Code
subscription. Speech recognition and the interviewer's voice use the keys in `.env` in the app's folder (see
`.env.example`; free credits and tiers cover practice, and `research/voice.md` compares the services). With no keys,
Chrome's built-in speech recognition and voice are used. Paths below are relative to the app's folder.

## Start it
Commands here say `python`; on macOS and Linux use `python3`.

Run setup once: `setup.cmd` on Windows (double-click it), `./setup.sh` on macOS and Linux. It installs what's
missing (Python 3.12+, Node 22.13+ for back-end rounds, Claude Code and its sign-in, Express), copies the profile
templates and `.env.example` to `.env`, asks your name and any voice keys, adds shortcuts (Desktop and Start menu on
Windows, the app menu on Linux), and starts the server. Run it again any time: it only adds what's missing and never
overwrites your files.

Then open **Mock Room** from a shortcut, or from a terminal in the app's folder:
```bash
python mockroom/launch.py                     # home
python mockroom/launch.py reps                # a page: today, problems, reps, protocol, you, history
python mockroom/launch.py set/<id>            # a one-off set; practice/<round folder> practices a round
python mockroom/launch.py "?mode=coding&company=x"   # a round, preset
```
It starts the server in the background if it isn't running, then opens Chrome (or Edge) in app mode: the room's own
window, served from 127.0.0.1, not a browser tab. Without either, it opens your default browser. Only route
characters get through; anything else opens home. `python mockroom/launch.py --server` only makes sure the server is
up.

The server keeps running after the window closes, so Pair on LeetCode can reach it; its log is `data/server.log`.
On Windows, setup also puts a `launch.py --server` item in the Startup folder, so Pair works after a reboot
(`setup.ps1 -NoStartup` skips it; delete "Mock Room server" in `shell:startup` to undo it). To pick up changes to
the server, stop its process and open the app again. The page token is new each time the server starts, so reload
tabs that were open across a restart (on Linux desktops with a per-login runtime directory it lasts the login
session). `MOCKROOM_PORT` changes the port (8765).

A new copy starts empty: no log, no rounds, every learning-map unit `todo`, no loops in `map/loops.tsv`. The
Claude Code skill `/prep` ships in `.claude/skills/prep/`: run `claude` in the app's folder and type `/prep` for a
study partner that plans what to learn, adds your loops, and drives the room.

Home greets you (by `YOUR_NAME` in `.env`) with what's coming up (the loops in `map/loops.tsv`, empty until you or
`/prep` add one) and the round that rehearses it best; pick any of the eight rounds below, set it up in the side
sheet, and start. History lists every round with its scorecard, and Ctrl+K jumps anywhere. A preset round:
`python mockroom/launch.py "?mode=frontend&company=<name>&unit=fe-async"`; other parameters are
`problem=covered|any|company|custom` (with `topic=` for custom), `minutes=`, `headphones=1`, `editor=nvim|coderpad`. `/prep` hands you these commands. Wear
headphones if you can; then you can interrupt the interviewer the way you would on a real call.

## Today
`#/today` (the first item in the nav; home has a one-line version under the greeting) is the day's plan, computed by
the same scripts `/prep` runs, so the two never disagree. Under the headline, **the day in NeetCode's order**: reps
(the core first), again, next, new, each with what's left; the step with work left is lit
(`research/neetcode-learning/README.md` has why).
- **Learn next:** the first unit `map.py` lists, with why it matters, its core ideas, sources, where to stop and how
  it's proved, plus a button that copies `/prep learn <id>`. The units after it are listed below.
- **Again and next** (`scripts/loop.py`), first in the coding queue: every problem that beat you (a fail, or real
  algorithm hints) and that you haven't solved alone since comes back the next day, to be **written from a blank
  editor**, not checked in two minutes. Fresh ones (the last two days) all come; older ones two a day, with the
  solution to re-read first. Once you solve one alone, its **next** follows: a slightly different problem (one that
  builds on it in the bank, or the same pattern), so it doesn't only work on that one problem. Problems in the loop
  aren't also listed as reviews.
- **Coding queue:** `today.py`'s recall checks, due reviews, new problems (with the pattern session that comes first)
  and the mixed problem. Each name opens the problem on LeetCode, where Pair can help; "Solution video" opens NeetCode. Each has buttons for `recall`, `cold`, `hint` and `fail`; a click writes the same row to
  `data/log.tsv` that `/prep log` would, and the queue recomputes. Today's logged work counts against today's caps,
  so the queue shrinks instead of refilling. Undo removes the row again, but only while it's still the last one.
- **Ready to prove:** units marked learned, each with its proof. A spoken proof opens the round with the unit set.
- **From your last round:** the newest scored round's verdict, its fix first and the units it said to revisit.
- **Roadmap:** progress per area and `map.py plan`'s dated schedule, with each loop as a milestone.
- **Looked up while coding:** the takeaways Pair saved while you practiced: the syntax you had to ask about.

**Proof rounds update the map.** When a round with a map unit set is scored, a pass marks the unit `proved` and a
fail on a unit already `proved` sets it back to `learned`, with a dated note in `map/units.tsv`; the scorecard says
what changed. `/prep debrief mock` reverses it if your own account of the round disagrees.

## Practice (problems picked for you)
`#/problems` (Practice in the nav; the round picker is "Mock rounds") is for doing problems on your own, beyond the
day's queue, without picking them blind: one problem after another, until you stop. Each one is picked the moment you
ask for it, from your history as it is then (so a fail on one shapes the next), from a bank of 525: the NeetCode 250,
Grind 169, LeetCode's Top Interview 150 and LeetCode 75, Sean Prashad's patterns list, and what about 470 companies
tag on LeetCode. Each problem is tagged with its exact pattern, the problem it builds on, and its twist
(`research/practice/README.md` has the sources and the evidence). There is no set and no end; come back tomorrow and
it picks up where you left off.
- **Mixed (the default)** is unlabeled and interleaved: only patterns you've started, more of the shaky ones and the
  ones you haven't done lately, more of what companies ask. Over any ten in a row: no pattern twice, never the same
  category twice running, at most one new pattern (starting at its anchor problem; while a core pattern is still
  untried, one in six, and it's one of those), never two Hards in a row, and an
  easier warm-up as the day's first. How hard it picks moves with your first tries (**How hard** on the side): level 1
  is mostly Easies and the gentlest Mediums, no Hards; the full interview mix (a Hard about one time in seven) is
  level 4. The same card shows NeetCode's bar: of your last ten new Mediums, how many you solved alone in 25 minutes. **One pattern** is a labeled ladder for learning
  a new pattern, the problem that teaches it first. **Company** is that company's most asked, unlabeled. "What comes
  next" on the side switches between them; with a problem open, it can swap that problem for one from the new choice
  (its pattern was never shown, so nothing is lost).
- **The loop:** read it on LeetCode, pick which kind of problem it is on the page before coding (optional, but
  that's the skill being trained), solve it with Pair. When it's accepted, Pair's log card says what pattern it was
  and offers the next problem (Enter). Back on the page (it refreshes when you return), the next problem is up, with
  the one you just did in a line above it; click that line, or anything under **Recent**, to read what it was, how
  to spot it, the idea, what it builds on, why you got it, and who asks it.
- Results go to `data/log.tsv` like any other solve (Pair logs them, or the Cold, Hint and Fail buttons on the page
  do), so a hint or a fail comes back as a spaced review on Today, and practice solves don't use up Today's
  new-problem cap (those rows carry "(practice set)" in their note). An accepted submission you didn't log keeps the
  problem open and asks how it went. Your first guess is the one that counts. **Skip** shows the pattern, so a
  skipped problem never comes back unlabeled (Undo skip reopens it, with nothing to guess). Only the picks, guesses,
  skips and the focus are kept apart, in `data/practice.jsonl`.
- **Your patterns** shows all 54 as not started, shaky, okay or strong; **Learn next** picks the frequent ones that are
  new or shaky for you; **Spotting the pattern** counts how often your guess was right. The header counts toward 300
  and says how today has gone.
- From a terminal: `python scripts/practice.py` (now and today), `practice.py next` (`--track <pattern>`,
  `--company <name>`, `--mixed`, `--replace`), `practice.py patterns`.

## Reps (timed drills)
`#/reps` (Reps in the nav) keeps the Python and the building blocks under your problems automatic, so a new problem's
thinking isn't spent on syntax (`research/reps/README.md` and `research/neetcode-learning/README.md` have why). A rep
is one small function in the editor, checked by its tests: 56 Python reps (one tool each, a minute or two) and 48
building blocks (grid DFS, Kahn's algorithm, union-find, the interval sweep...), most with two variants.
- **A warm-up, not the day:** about 25 minutes of reps, before problems. What doesn't fit stays due for tomorrow
  ("Do them now too" if you want).
- **The core first:** 16 core algorithms (binary search, two pointers, sliding window, DFS, BFS, topological sort,
  union-find, Dijkstra...) come in by themselves, one a day, at most three on the go. NeetCode's bar: from the blank
  signature, every test passing, in under five minutes, on two recall days in a row. Until then it's daily; after, it
  spaces out and its variants start; slow again, daily again. **The core** card plots every try against the
  five-minute line. Where both traversals are right (Number of Islands, connected components), the BFS version is a
  twin of the DFS one: its own rep and clock, in once the DFS one is learned (after the day's due reps, while it's
  new), then right after the DFS one every day both are due. After the BFS one, the DFS version shows under the
  reference with the lines that change marked (not after the DFS one: it would be the answer to the next rep).
- **What your work pulls in:** any other block comes in only when a real problem trips on its pattern (the one that
  beat you most often first), and a Python rep comes due when Pair's journal shows you reaching for that tool. "Why
  these" on the side says why each one is there.
- The first time, you **type it along** with the reference beside the editor. After that it's **from memory**, and a
  block rotates through its variants: the same idea, bent the way interviews bend it, so pasting the version you
  know won't pass. **Run tests** (Ctrl+Enter) shows what passed, and for an error the line of your code it came from.
  **Show me** opens the reference, then offers a type-along.
- **The clock is fair:** it counts only while you're at it (it pauses after 45 seconds without a key or the mouse,
  and while the tests run). The pace target includes time to read the task, allows a little over, and stretches to
  your own pace once there's data. At pace sends a rep further out; not yet at pace brings it back in a couple of
  days; a miss, tomorrow. A rep done again the same day you learned it is "extra": good practice, but it counts
  from tomorrow.
- A rep in progress survives leaving the page or reloading it. Kept in `data/reps.jsonl` (`REPS_STATE` for tests);
  the reps are `reps/python/` and `reps/blocks/`. From a terminal: `python scripts/reps.py`, `reps.py list`.

## One-off sets (practice for one occasion)
A set is practice Claude puts in the room for one occasion: six problems for tonight, the three notes and one API
task before a screen, a retake. It's done in order, and it's gone the day after its date. Its card is at the top of
**Today** and **Reps** (the next three items, then a link to the rest); its page is `#/set/<id>`.
- **Three kinds of item.** A *problem* opens in the rep page with the whole problem statement beside the editor and
  its tests behind Ctrl+Enter; when it passes (or Show me), the answer and its common mistakes open, then **Next**
  goes to the set's next item. A *read* (a card, a note, any text file in the repo) opens in the room, with "Done"
  to tick it off. A *link* goes to a round (`?mode=...`), a Practice retake, a room page, or an https page; you tick
  it off on the set's page.
- **Outside everything else.** Its problems are reps in an unscheduled deck: no box, no pace, no cap, nothing due
  tomorrow. Your tries still land in `data/reps.jsonl`, and ticks in `data/sets.jsonl`.
- **Gone after.** The page hides a set the day after its `until` date; the server removes its folder within the hour
  and writes a line of what you did (each item and its best time) to `data/sets.jsonl`.
- **How Claude makes one:** `scripts/sets.py new <id> "Title" --until DATE`, write the items into
  `reps/sets/<id>/`, then `sets.py check <id>`. That runs every problem's tests on its answer and on the blank
  starter, plants each listed mistake (`mutants:`) and fails if a test misses one, and checks every read path and
  link. `sets.py` lists the live sets and your progress, `sets.py remove <id>` takes one away now. The format is at
  the top of `scripts/sets.py`; the test is `mockroom/tests/sets_test.py`.

## You (what the room knows)
`#/you` (You in the nav) reads everything the room keeps about your practice (the log, Pair's journal, your reps,
the activity journal, the practice stream, your mock rounds) into one picture: what to do next and why, how you're
improving by week (new problems solved without an algorithm hint, Pair's error explanations per problem, reps at
pace), where it hurts (the Python you keep reaching for, the kinds of error, the patterns that beat you) and what's
being done about each, how you practice, your mock verdicts, and every way the room changed itself for you, with its
reason, plus **Repetition**: of the times a problem beat you in 30 days, how many you wrote again while fresh, and
whether they stuck, and the core against its bar. Today's queue carries its first suggestion. `/prep` reads the same at the start of a session
(`python scripts/insights.py`). Pair now logs the minutes you were active (not how long the tab was open) and keeps
the rest of each attempt (runs, wrong runs, problems left without logging) in `data/activity.jsonl`
(`ACTIVITY_LOG` for tests). Nothing leaves this machine.

## Pair (LeetCode)
A browser extension in `pair/extension` that sits in the corner of a LeetCode (or NeetCode) problem as a small orb
and helps only when you want it. Install it once in Chrome: `pair/README.md` has the steps. Then, with the Mock Room running:
- **Alt+K** and ask anything: "how do I sort a dict by value", "why is this a KeyError". Syntax answers come straight
  back, using your variable names. Or write `# @pair your question` as a comment in the code and finish the line.
- **Hints** come in four steps (a question, the key observation, the approach, pseudocode). Never the full solution
  unless you ask for exactly that.
- **When you're stuck** it speaks up on its own: 4 minutes idle on the tab, three failed runs, or 10 minutes past the
  difficulty's target. Compile and runtime errors get explained. Its settings page has quiet, gentle and eager.
- **It goes away:** start typing again and a read answer folds back into the orb (a dot says it's there).
- **When you're accepted** it offers to log the solve to `data/log.tsv`, suggesting Cold, Hint or Fail by the
  algorithm hints you took. Syntax questions don't count against you.
- **On an again** (a problem that beat you, back from Today's loop) it says so, and **Start from blank** puts
  LeetCode's starter in place of your last attempt (Ctrl+Z brings it back). Its hints start over and climb slower.
  After the log it offers the next, slightly different problem, or says it comes back tomorrow.
- **Examples over answers:** a `<` or `<=` question gets its answer plus the smallest input where the two differ; a
  first hint is often a tiny input to trace by hand; and going blank on a nearly empty editor gets "write the plan
  as comments, or work the first example by hand".

Each problem gets one warm Claude process (Sonnet at low effort; `PAIR_MODEL`, `PAIR_EFFORT`), so an answer starts in
a second or two and remembers the hints already given. Works in any LeetCode language, Go included. It runs only on
LeetCode and NeetCode problem pages, never in contests, and it's for practice: no help in a live assessment.

## Before your first round
If Claude Code's login has expired, the app shows a banner: run `claude auth login`.

**First time:** run the bake-off in the Voice Lab (`http://127.0.0.1:8765/bakeoff.html`). You read a two-minute script once; every
speech engine transcribes the same audio, and each is scored against the script (errors overall, and how many of the
technical terms it got). The winner becomes the default. Results go to `data/stt-bakeoff.md`.

## The rounds
| Round | Surface | Use it for |
|---|---|---|
| Coding | A CoderPad-style editor (or your Neovim), with Run | LeetCode-style rounds; unseen problems from patterns you've studied |
| Front-end (React) | Same editors (TSX), live preview with Tailwind, a fake API with latency and failures | Practical React rounds: a component against an API |
| Back end & full stack | Same editors (TypeScript), your server running for real, a Requests panel and its log; full stack adds React on it | Practical API rounds; full-stack loops |
| System design | Excalidraw whiteboard plus a notes box | Design rounds; database and data-model follow-ups |
| Low-level design | Same editors | CodeSignal-style builds, LRU, rate limiter |
| Behavioral | Voice only | Few questions, deep follow-ups |
| Résumé deep dive | Voice only | Finding the claims you can't back |
| CS fundamentals | Voice only | Where your understanding ends |

Set a **company** for that company's style: copy `companies/_template.md` to `companies/<name>.md` (lowercase) and
fill it in, and the name shows in the Company menu; a coding round then defaults to that company's kind of problem.
Set a **map unit** to make the round that unit's "Prove it" check (a coding-pattern unit picks an unseen problem
from its category); the scorecard then says whether the unit passed.

The voice rounds know who they're talking to from `profile/`: behavioral reads `stories.md`, `pitch.md` and
`resume.md`; the résumé deep dive reads `resume.md`, `stories.md` and `projects.md`; CS fundamentals reads
`resume.md`. Setup copies blank templates there; HTML comments in them are ignored, so until you write below the
comment a round knows nothing about you (`profile/README.md`). Coding rounds read none of it, as a real coding
interviewer hasn't read your résumé closely either.

## The editors
- **CoderPad-style** (the default): Monaco with Vim keybindings, autocomplete and auto-closing brackets, which is what
  CoderPad gives you. No config, plugins or language-server diagnostics, just as on a real CoderPad round.
- **My Neovim** (macOS and Linux, offered only when `nvim` is installed; it needs a pty, so not on Windows): your real
  `nvim` with your own config, keymaps and language servers, running in a terminal inside the page. Copilot and
  Sidekick's suggestions are switched off for the round (`nvim/mock.lua`, loaded before your config; your config
  files are untouched). The file saves itself as you type, so the interviewer and the preview see it without `:w`.
  Press **Fullscreen** so Ctrl+W, Ctrl+N and Ctrl+T reach Neovim instead of the browser; outside fullscreen, closing
  the tab asks first.

## How it behaves like a real interview
- **The interviewer is an orb**, and its color says who has the floor: blue listening, mint hearing you (or
  "Coding": it heard you while you type and is holding your words), violet thinking, amber speaking, gray with the
  mic off. It moves with the real audio, your mic or the interviewer's voice as it plays, and the room's light takes
  its color. The pill at the top carries it with the state and the clock, which turns amber in the last five
  minutes. On the home screen, tap the orb to hear the voice you've picked.
- **Speech recognition** (AssemblyAI Universal-3.6 Pro or Deepgram Flux) streams while you talk and decides when
  you've finished from your words as well as the pause. Each round sends it that round's technical vocabulary
  (`vocab.json`, plus terms from the map unit and company), and AssemblyAI also gets the interviewer's last question,
  so "threads" stops coming out as "threats". "Wait for me to finish" sets how patient it is. Chrome's built-in
  recognizer is the fallback.
- **A pause while you're typing never hands the floor over.** If you narrate while coding for a long stretch, the
  interviewer gets it marked as said while coding, and usually just listens.
- **Ctrl+Enter** hands the floor over right away, after the engine has finalized your last words.
- **The interviewer's voice:** ElevenLabs v4 Turbo (about 0.4 to 0.7 s to the first word) or v4 (the most natural;
  about 2.2 s), Deepgram Flux or Aura-2 (about 0.6 s), Gemini 3.8 Flash TTS (about 2 s), or Chrome's built-in voice.
  The free tiers differ a lot: ElevenLabs gives 10,000 credits a month (v4 Turbo costs half a credit a character,
  so about two rounds), Gemini allows 10 requests a day and 3 a minute (not enough for a round without billing),
  and Deepgram's $200 credit lasts a long time. The room counts what it spends
  (`data/voice-usage.json`), stops calling a service whose limit is used up, and falls back to Deepgram, then
  Chrome, saying so. Kokoro (in-browser) was tried and dropped: about 3x slower than real time.
- Most of the time while you think out loud, it stays silent on purpose, as a real interviewer does. If you go
  quiet for a couple of minutes, or time is running out, it notices.
- It sees your code, whiteboard and run output as they change. Preview errors show on top of the preview.
- Drag the line between the panes to resize them (double-click resets; the room remembers it per round type), and
  collapse or resize the problem pad to give the editor the height. In coding rounds, the Conversation panel keeps
  what each of you said, so you can reread a constraint. The room is dark by design; Neovim keeps its own colors.
- Its private notes, with timestamps, record what happened (hints and their level, bugs, what you tested) for the
  scorer. They hold no grades: the scorer reads the whole round itself.
- **Talking at the same time.** The engine decides you've finished at a pause, so the interviewer's reply can land
  just as your next sentence starts. If you're talking again before its first word plays, it holds the reply back
  and answers what you say now, as a person on a call would. If you speak while it's talking (with headphones), it
  stops. Either way the transcript records what happened in a `(room)` line: the reply was held back, you both
  started at once (call timing, never counted against you), or you spoke up a few seconds into its line. Your lines
  are stamped from when you started saying them, not when the transcriber finished.

## What you get
Everything is saved in `sessions/mocks/<date>-<round>/`: `round.json` (what the round was), `transcript.md` (each
line stamped and labeled Candidate or Interviewer), your final code, `answer.json` (the answer key), `check.json` (your final code against it), `scoring.json` (every scorer's scores), `practice/` (checked attempts), and
`scorecard.md` (a verdict, scores on the real rubric, the help you got by hint level, evidence with timestamps, the
one fix that matters most, and which map units to revisit).

**Scoring runs in the background.** Ending a round saves its transcript and code at once, and the scorers run on
the server; the wait page has **Browse the app meanwhile**. Elsewhere, the nav shows the round being scored with its
clock, and when the scorecard is in a notice says so with its verdict (and a system notification, if the tab is
hidden and you allowed it; the first click on Browse asks). A round whose scoring a restart cut off says so, on its
page and in History, instead of looking too short to score.

**Every round changes your practice.** Once a round with an editor is scored, the coach (`coach.py`,
`prompts/coach.md`) turns the scorecard into a lesson (`scripts/lessons.py`, `data/lessons.jsonl`), shown on the report
under the verdict as "What changes in your practice":
- **The round's problem comes back the next day**, to redo from a blank editor on its Practice page, unless the round
  was a Hire or better. It's an again on Today like any problem that beat you, and it holds once a blank redo meets
  every requirement of the answer key.
- **Reps that train exactly what went wrong** (`for i in range(nums)`: the range rep; a tangled window: the
  sliding-window block) come first on Reps until you've done each one after the round; "Why these" quotes the moment.
- **A rep for a gap no rep covers**: the coach writes a new Python rep (`prompts/rep-author.md`) and keeps it only if
  `reps/check.py` passes it with its planted mistakes; it lands in `reps/python/` with `written for:` the round.
- **Then, slightly different**: up to two bank problems that bend the same idea open on Today once the redo holds.

Any part can be removed from the report and put back; removing a rep the coach wrote deletes it, unless you've
already done it. Rounds scored before the coach existed have a "Work it out now" button.

**The protocol, practiced** (`#/protocol`, `scripts/protocol.py`, `protocol/`). The order of a coding round
(`map/notes/dsa-protocol.md`) until it's automatic:
- **Edge hunts** (three minutes, two a day, on Today's strip): a problem you don't solve. You write only the tests;
  they run against the correct solution (a wrong expectation is shown with the right answer) and against several
  almost-right solutions, each of which passes the example and breaks on one kind of edge. What your tests miss is
  named by kind, and the kinds add up into "Your edge list": the ones you forget, from evidence.
- **Drills**, 12 minutes, spoken, from the Protocol page (or `?mode=coding&drill=opening|testing`):
  - **Opening** (minutes 0 to 12): the problem arrives without its constraints; restate, ask, write the edge list,
    brute force and a better idea, ask to code, and it stops.
  - **Testing** (minutes 32 to 40): your editor starts from an almost-right solution; test it out loud until you find
    and fix the bug (its final code is checked against the full test list).

  Each is graded move by move (`prompts/drill-scoring.md`) with the moves on its minutes, and never counts toward
  your rounds' verdicts.
- **In every coding round**, a phase guide beside the round's name says where the protocol puts you now (click to
  hide it), and the coach grades the protocol move by move from the transcript; the report shows it on the round's
  minutes, and suggests the drill for whatever slipped.

**How a round is scored** (two to four minutes):
1. **Your code is checked first.** An editor round's answer key is written before scoring: a reference solution,
   verified by running its own tests, and each requirement checked against your final code. For Python, the key's
   tests are then run on your code, one at a time (`judge_harness.py`); tests of the key's own helpers are skipped.
   The scorer takes that as fact about what your code does.
2. **The rubric has anchors** (`prompts/rubric.md`): what a 1, 2, 3 and 4 mean on each dimension, what a level-1,
   2 or 3 hint costs (syntax help costs next to nothing), one mistake charged to one dimension, and transcription
   and call-timing artifacts never counted against you. The interviewer's live notes are checked against the
   record, never taken on trust.
3. **Three scorers read the round independently**, in parallel; the scorecard kept is the one nearest their
   per-dimension median, and **How it was scored** says where they split.
4. **The verdict follows from the scores** by a fixed rule, so the same scores always get the same verdict: all 3+
   is Hire (Strong hire with half 4s); a 1 is No hire unless the average is 2.5+ (then Lean no hire); otherwise
   average 2.75+ is Lean hire, 2.25+ Lean no hire, lower No hire.

To score a saved round again with the current scorer: `python mockroom/rescore.py <round folder>` scores a copy
and prints it; `--apply` replaces the round's scorecard (the old one is kept as `scorecard-<time>.md`) and adds a
"Re-scored" line under its entry in `data/mocks.md`. `--out DIR` keeps the scored copy, and a later `--use DIR`
applies exactly that copy, without scoring again. A one-line summary goes into `data/mocks.md`, which `/prep` reads, including any
change the round made to the map. A round shorter than
8 minutes (or half its planned length) or with fewer than 4 answers isn't scored and stays out of `data/mocks.md`;
its transcript is still saved.

## Back end and full stack
A real Express server in TypeScript (`server.ts`): it runs on Node 22 (type stripping) with Express 5, and
restarts when you save, like nodemon. The database is SQLite in memory (`import { db } from "./db.ts"`, Node's
built-in `node:sqlite`, `db.prepare(sql).get/all/run`), reset on every start to sample users, products and
applications (`backend/seed.sql`, the same people as the front-end round's fake API). Whatever port your code
listens on, the room routes requests to it, on localhost only.

**Shape** in the sheet: **API only**, or **Full stack**, which adds `App.tsx` (a second tab, or `:bn` in Neovim)
rendered in the preview, where `fetch("/...")` and `api.get("/...")` reach your server. The **Requests** panel is
your curl: method, path, headers, a JSON body, each response with its status and timing, and **Send again**. The
**Server log** shows what your server prints, and its crashes. Ctrl+Shift+Enter restarts the server.

The interviewer sees your code, every request and response, and your server's log, and can send requests of its
own (they show in your panel, marked Interviewer): "let me try an empty title". It asks what you expected rather
than naming the bug. The rubric is API design, data and SQL, correctness under edge cases and concurrency,
verification (did you test your own endpoints) and communication; full stack adds the UI's integration.

Express comes from `backend/node_modules` (git-ignored), which setup installs. If it's missing, run setup again or
`npm install` in `mockroom/backend`.

## Going back over a round
A scored coding, low-level design or front-end round ends with the round itself, under its scorecard (and at
`#/round/<id>` for good):
- **The problem** as it went on the pad, part by part, with when each part went up. A problem from the bank links to
  LeetCode and its NeetCode solution video.
- **The answer key**, written by Claude (Opus) before the scorecard: what to say before you code, the build order,
  a reference solution for that exact problem, and every requirement checked against your final code (met, partly,
  missed). A Python key is run with its own tests before it's kept; one that fails gets one rewrite.
- **Your code beside it**, in one window: your bugs marked on their lines with what goes wrong and the fix, and the
  answer key's key lines explained. **Run it** runs either one: a live preview with a network switch (normal, out of
  order, flaky) so you can watch a race or an error state happen, or Python's output.
- **What they'd ask next**, with short model answers.

From there, **Practice it** (`#/practice/<id>`) gives you the same problem alone: a blank file (or your interview
code), Monaco with Vim keys, the preview with the same network switch, later parts folded until you ask for them, and
a clock that only runs while the page is in front of you. **Check my work** checks the attempt against every
requirement and against each of last time's mistakes (fixed, repeated) and marks the bugs in the editor; attempts
are saved in the round's `practice/` folder and listed on the report. **Retake as a mock** starts a new spoken round
with the same problem, given part by part as before; its scorecard adds **Since last time**, saying which mistakes
you fixed and which came back. The Today page's last-round card links to practicing it.

A back-end round's answer key is started like your server before it's kept, and its **Run it** and Practice run
a server with the same Requests panel.

## Real interviews

A real coding or low-level design round goes through the same loop as a mock. `/prep debrief <company>` writes it in
with `python scripts/real_round.py add <spec.json>`: a round folder ending in `-real` with the problem exactly as
given, your final code and your account. The room writes its answer key, and the coach (`coach.py`) works out the
lesson from the debrief instead of a scorecard: reps for each gap, a new Python rep for a gap no rep covers, the
problem back the next day to redo from blank (`#/practice/<folder>`), then variations once the redo holds. History
lists it as "Real · solved" or "Real · not solved"; it's never scored against the rubric, never counted in the mock
totals, and gives no protocol grades (your account has no clock). Tests: `tests/real_test.py`.

## Talking it over
Every finished round's report has **Talk it over** (bottom right): a conversation with the interviewer who ran it.
It has the whole round (the transcript with its own private notes, your final code, the scorecard, the answer key,
your practice since) and answers as that interviewer, now off the clock: an approach you thought of afterwards gets
a real verdict (traced, with the input that breaks it if it's wrong), "what would have made it a strong hire",
what to drill next (map units), or a follow-up question to answer. The conversation is kept in the round's
folder (`talk.jsonl`), so it's there when you come back; the arrow at the top starts a new one.

Older rounds get a **Write the answer key** button. From a shell: `python mockroom/review.py answer <round folder>`.

## Honest limits
- It's an AI. It creates the pacing, the probing and the clock, but not the feeling of a stranger judging you.
  Pair it with a human mock now and then.
- Your audio goes to the speech-recognition vendor you pick (AssemblyAI or Deepgram; Chrome's goes to Google). The
  interviewer's lines (not your voice) go to the voice vendor. Gemini's free tier may use what it's sent to improve
  Google's products.
- Deepgram's short-lived tokens need a key with the Member role. Without one, `voice.py` falls back to handing the
  page the key itself (localhost only); with one, the key never reaches the page.
- From when you stop talking to the interviewer's first word: about 1.5 s for the engine to decide you're done, 2 s
  for Claude's first sentence, then 0.6 s (Deepgram) to 2 s (Gemini) for the voice.
- If the interviewer process gets stuck or crashes, the room restarts it with the interview so far, and a red banner
  tells you. Closing the tab keeps the transcript (unscored); starting a new interview closes the old one.

## Writing the page text

You read these pages several times a day and know the method, so the text says what to do and how you're doing,
at a glance:
- Lead with the fact or the action: the number, the item, the verb. Context, if any, follows in one short muted line.
- No paragraphs on why the method works, no citations ("NeetCode says"), no file paths or terminal commands in body
  text. A rule is said once, where it's acted on.
- Plain words in sentences: "problems to redo from blank", not "agains"; "a variation", not "the same idea, bent".
  Section names (Reps, Again, Next, Edge hunts) stay as names.
- Literal headings ("Recurring mistakes", "What the app changed for you"), digits for numbers, labels over sentences
  for data ("due Nov 24 · streak 0"), buttons as a verb and an object.
- Shared words: a map unit is learned, then passed; a rep shows "time · goal m:ss" and ends On time, Over time,
  Typed along or Answer shown.
Prompts whose output lands on a page (scoring, coach, drill scoring) carry the same rules.

## Files
`launch.py` (opens the app window, starting the server if needed), `server.py` (the server and turn-taking; the Today page calls `scripts/today.py`, `map.py` and `log.py` directly,
reloading each when it changes), `compat.py` (where Windows and macOS/Linux differ), `voice.py` (speech tokens and the voice
relay), `terminal.py` (Neovim in a pseudo-terminal, macOS and Linux), `bakeoff.py`, `vocab.json`, `nvim/` (the round's Neovim rules and React type stubs), `static/`
(the page: `app.js` runs home, the sheet, the room and the scorecard, `orb.js` the interviewer's WebGL orb, `ui.js`
the shared controls and symbols, `style.css` the design system and every surface, `audio.js`, `editors.js`,
`bakeoff.*` the Voice Lab), `prompts/` (how the interviewer behaves per round, the scoring rubric, and
`pair.md`, how Pair answers, `answer.md` and `practice-check.md`, how answer keys and practice checks are written, `backend.md` for the
new round and `talk.md` for talking it over), `pair.py` (Pair's sessions and routes), `review.py` (answer keys, practice checks and retakes; `static/review.js` is its page side), `backend.py` and
`backend/` (a back-end round's server: the sandbox, Express, `db.ts`, `seed.sql`; `static/backend.js` is the
Requests panel), `talk.py` (talking a round over; `static/talk.js`), `tests/` (a
stand-in `claude`, and the end-to-end tests: `pair_e2e.js`, `review_e2e.js`, `backend_e2e.js`, `practice_e2e.js`, `floor_e2e.js` for who has the floor on the call, `reps_e2e.js`), `judge_harness.py` (the answer key's tests run on your code), `rescore.py` (scoring a saved round again). `static/problems.js` is the Practice page (its engine is `scripts/practice.py`), `static/reps.js` the Reps page
(`scripts/reps.py`), `static/you.js` the You page (`scripts/insights.py`). To make the interviewer behave differently, edit `prompts/`; `/prep` does this when you tell
it the interviewer behaved unrealistically.
