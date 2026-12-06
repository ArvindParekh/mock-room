# Mock Room

Spoken mock interviews on your own computer, run by Claude. You talk; the interviewer listens, waits while you think
out loud, asks follow-ups, rations hints, keeps time, watches your code, whiteboard or server as you work, and
writes a scorecard against a real rubric at the end. Around it, a practice system: a learning map that says what to
learn next and why, a daily coding queue with spaced reviews, timed drills, and Pair, a hint-giving helper on
LeetCode.

Everything AI runs on your own Claude subscription through Claude Code. Nothing leaves your machine except the calls
to Claude and (if you add keys) the speech services.

**Rounds:** coding (Python, with Run), front-end React (live preview against a flaky fake API), back end and full
stack (a real Express + SQLite server you build and send requests to), system design (whiteboard), low-level design,
behavioral, résumé deep dive, CS fundamentals.

## Install

You need **Claude Code, signed in** with a Claude subscription (Pro or Max), and Google Chrome or Microsoft Edge.
Setup installs the rest (Python, Node.js, the back-end round's Express) if it's missing.

**Windows**
1. Download the code: the green **Code** button, then **Download ZIP**, and unzip it somewhere permanent (like
   `Documents\mock-room`). Or `git clone` it.
2. Double-click **`setup.cmd`** in that folder. It installs what's missing (it may ask for permission once), asks
   your first name and optional voice keys, and puts **Mock Room** on your Desktop and in the Start menu.

**macOS / Linux:** `./setup.sh` in the folder, then `python3 mockroom/launch.py` (on Linux it's also in your app
menu).

Run setup again any time; it only adds what's missing and never touches your data.

## First steps
1. Open **Mock Room**. Home shows the round types; Today shows the day's practice.
2. Fill in `profile/resume.md` (paste your résumé) and, when you get to behavioral prep, `profile/stories.md`. The
   voice rounds read them; coding rounds don't.
3. Pick a round, choose its settings in the side sheet, put headphones on, and start. **Ctrl+Enter** hands the floor
   to the interviewer right away.
4. **Pair** on LeetCode: in Chrome, open `chrome://extensions`, turn on **Developer mode**, **Load unpacked**, and
   choose the `pair/extension` folder. Then Alt+K on any LeetCode problem (`pair/README.md`).
5. In a terminal in this folder, run `claude` and type **`/prep`**: a study partner that reads your practice and
   says what to do next, teaches map units, plans for a company's loop, and debriefs your rounds.

## Voice
With no keys, the room uses Chrome's built-in speech recognition and voice. It works, but it mishears technical
words and sounds robotic. Free-tier keys make a big difference: **Deepgram** is the best single one to get (speech
recognition and a fast voice), **AssemblyAI** hears technical terms best, **ElevenLabs** has the most natural
voice. Setup asks for them; `.env.example` has the sign-up links; you can add them to `.env` later (no restart
needed). Then run the two-minute **Voice Lab** bake-off from the app's menu once: it picks the engine that hears
your voice best.

## Make it yours
It's built to be changed with Claude Code: run `claude` in this folder and ask. `CLAUDE.md` gives Claude the map of
the code, how to add a round type or a new area to the learning map (data science, say), the conventions that keep
it working on Windows, and how to test a change: `python -X utf8 mockroom/tests/run.py`.

- Interviewer behavior: `mockroom/prompts/` (plain Markdown).
- What to learn and how it's proved: `map/` (`map/README.md`).
- Drills: `reps/`. Problem bank: `data/problems.tsv`, `data/practice.json`.
- A company's interview style: copy `companies/_template.md` to `companies/<name>.md`.

How every part works in detail: [`mockroom/README.md`](mockroom/README.md).

## Your data
Rounds (`sessions/`), your practice log and progress (`data/`), your profile, company notes and keys (`.env`)
stay in this folder, and git ignores them, so pulling an update never touches them. To start over, delete
`sessions/` and everything in `data/` except `problems.tsv`, `blocks.tsv` and `practice.json`.

## Honest limits
- It's an AI interviewer. It gets the pacing, the probing and the clock right, but not the nerves of a stranger
  judging you. Do some mocks with people too.
- Each round uses your Claude subscription: the interviewer, three independent scorers and an answer key, mostly on
  Opus. On a Pro plan, a couple of rounds can use a good part of a session's limit.
- Never use it, or Pair, during a real assessment or interview.

## License
MIT (`LICENSE`). Use it, change it, share it.
