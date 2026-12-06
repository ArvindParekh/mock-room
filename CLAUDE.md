# The Mock Room: notes for Claude Code

A local interview-practice app: spoken mock interviews (voice in, voice out) with a shared editor, whiteboard or
running server, scored on a rubric, plus a daily practice system (a learning map, a spaced-repetition coding queue,
timed drills, a LeetCode helper). Every AI call runs through the user's own `claude` CLI on their subscription; there
is no API key for the model and no cloud backend. Everything the user does stays in this folder.

The user owns this copy and will extend it for their own needs. Help them change anything. Keep the conventions
below so the app keeps working on Windows, macOS and Linux.

## Run it
- Python 3.12+, **standard library only** (no pip packages; keep it that way unless the user agrees otherwise:
  setup installs nothing for Python). Node 22.13+ only for back-end rounds and the browser tests.
- Python is `python` on Windows (or `py -3`) and `python3` elsewhere. Always pass `-X utf8`.
- `python -X utf8 mockroom/launch.py [route]` opens the app (starting the server if needed). `python -X utf8
  mockroom/server.py` runs the server in the foreground on http://127.0.0.1:8765 (Ctrl+C stops it). If a server is
  already running from a shortcut, stop it first or set `MOCKROOM_PORT=8766` for a second one.
- Server-side Python changes need a server restart. Static files (`mockroom/static/`) are read per request: reload
  the page. `scripts/*.py` are reloaded by the server when their file changes. Prompts are read per round.
- Setup: `setup.cmd` / `setup.ps1` (Windows), `setup.sh` (macOS/Linux). Re-running is safe.

## Test it
`python -X utf8 mockroom/tests/run.py` runs the content checks (map, reps, protocol edges, sets) and the Python
tests; add `--e2e` for the Playwright browser tests (`npm install && npx playwright install chromium` in
`mockroom/tests` once). Tests never touch real data or the subscription: they start their own server on another
port with `MOCKROOM_CLAUDE=mockroom/tests/fake_claude.py`, a stand-in that speaks claude's stream-json, and point
every data path at a scratch folder through env vars (`MOCKROOM_SESSIONS`, `PREP_LOG`, `PAIR_JOURNAL`,
`PRACTICE_STATE`, `REPS_STATE`...). Copy that pattern for new tests. Run the checks after any change.

## Map of the code
**Server (`mockroom/`)**, one `ThreadingHTTPServer`, no framework:
- `server.py`: everything HTTP. `MODES` (the round types), `CONTEXT_FILES` (which files each round's interviewer
  reads), `Session` (one live round: its interviewer process, events, code, pad), `Interviewer` (a long-lived
  `claude -p --input-format stream-json` process per round), scoring (`score_round`: three independent scorers,
  consensus, a verdict by fixed rule), and every `/api/*` route (`do_POST`'s `routes` dict). Every POST needs the
  page's `X-Room-Token`.
- `review.py` (answer keys, practice attempts, retakes), `coach.py` (after a scored round: what changes in practice),
  `talk.py` (talking a round over), `pair.py` + `pair_tools.py` (the LeetCode helper and its MCP tool server),
  `backend.py` (the user's Express server in back-end rounds), `voice.py` (speech-to-text tokens, text-to-speech
  relay, usage limits), `bakeoff.py` (the Voice Lab), `pyrun.py` + `judge_harness.py` (running Python like
  LeetCode does), `terminal.py` (Neovim in a pty, POSIX only), `compat.py` (all OS differences), `launch.py`.
- `prompts/`: every instruction Claude gets. `common.md` + `<mode>.md` make an interviewer; `scoring.md` +
  `rubric.md` make a scorer; `answer.md`, `coach.md`, `pair.md`, `talk.md`, `drill-*.md`, `practice-check.md`,
  `rep-author.md` for the rest. Changing interviewer behavior is usually a prompt edit, not code.
- `static/`: the single-page app, plain ES modules and no build step. `index.html` holds every view; `app.js` runs
  home, setup and the live round; one file per page (`problems.js` Practice, `reps.js`, `protocol.js`, `you.js`,
  `review.js`, `talk.js`, `sets.js`, `loop.js`, `lesson.js`, `scoring.js`); `audio.js` mic, speech engines and
  voices; `editors.js` Monaco and Neovim; `ui.js` shared widgets; `style.css`. Routes are hashes (`#/reps`).
  Third-party code (Monaco, Excalidraw, React and Babel for previews, xterm) loads from pinned CDN URLs, so the app
  needs internet (it needs it for Claude anyway).

**The practice system (`scripts/`)**: plain scripts that both the server and the `/prep` skill call, so the app and
the CLI never disagree. `map.py` (learning map), `today.py` (the day's coding queue), `log.py` (record an attempt),
`loop.py` (problems that beat you come back), `practice.py` (picks the next problem from the bank), `reps.py` +
`reps_files.py` (timed drills), `protocol.py` (edge hunts and drills), `sets.py` (one-off practice sets),
`insights.py` (the You page), `lessons.py` (the coach's output), `real_round.py` (a real interview into the loop),
`practice_build.py` (rebuilds `data/practice.json` from `research/practice/`).

**Content (edit freely; these are the easiest places to make it yours):**
- `map/units.tsv` + `map/<area>.md`: the learning map. Each unit is a row (id, area, title, hours, priority, loops,
  needs, status, updated, note, category) plus a `## \`<id>\` <title>` section in its area file with **Why**,
  **Learn from**, **Core ideas**, **Stop here** and **Prove it** (the server parses those headings and labels).
  `map.py` validates it. `map/loops.tsv` holds interview dates that units are scheduled against.
- `reps/python/` and `reps/blocks/`: one drill per file (format in `reps/README.md`; check one with
  `python -X utf8 reps/check.py <file>`).
- `protocol/edges/`: edge-hunt problems. `data/problems.tsv` + `data/practice.json`: the problem bank.
- `mockroom/vocab.json`: words the speech engine should expect, per round.
- `profile/` and `companies/`: what voice rounds know about the user and their target companies (git-ignored).

**User data (never commit, never delete without asking):** `data/` (except the bank files), `sessions/`,
`profile/*.md`, `companies/*.md`, `.env`. The `.gitignore` already keeps them out.

## Common changes
**A new round type** (say a data-science round: SQL, pandas, statistics, ML system design, experiment design):
1. `server.py`: add it to `MODES` (`surface` is one of `code` (Python editor + Run), `react`, `backend`, `board`
   (whiteboard), `voice`), and to `CONTEXT_FILES`. For a Python-editor round that should get an answer key and a
   coach lesson, also add it to `review.EDITOR_MODES`.
2. `prompts/<mode>.md`: the interviewer's brief for this round (read `coding.md` and `fundamentals.md` as models).
3. `prompts/rubric.md`: a `### <Round>` section with the dimensions and their 1 to 4 anchors; `scoring.md` reads it.
4. `static/app.js`: `MODE_BLURBS`, `MODE_TITLES`, `MODE_TINTS` and optionally a `MODE_ART` tile picture.
5. `vocab.json`: a list for the mode. Then `grep -rn fundamentals mockroom/` to see any other per-mode table.

**A new area of the learning map** (e.g. `ds` for data science): a `map/ds.md` with unit sections, rows in
`units.tsv` with `area` = `ds`, and the area in `AREA_FILES` in both `scripts/map.py` and `server.py`, `AREA_MODE`
(server.py: which round proves it) and `AREA_NAMES` (app.js). Run the checks.

**Another language in coding rounds:** Python is wired through `pyrun.py`, `judge_harness.py` and the answer key's
test runner (`review.py`); the editor itself is Monaco and takes any language.

**Different models:** `MOCKROOM_MODEL` / `MOCKROOM_SCORER_MODEL` env vars (default `opus`); Pair uses `PAIR_MODEL`
and `PAIR_EFFORT`. Three scorers per round (`MOCKROOM_SCORER_SAMPLES`) is what it costs in usage.

## Conventions that keep it working
- **Cross-platform.** Anything that differs by OS goes through `compat.py`: start children with
  `**compat.sandbox(limits)`, stop them with `compat.kill_tree(p)`, give a minimal env through `compat.child_env()`,
  run `claude` through `compat.command(CLAUDE)`. No `fcntl`, `pty`, `resource`, `os.killpg`, `preexec_fn`,
  `signal.SIGKILL` or symlinks outside it. Long prompts go in a file (`--system-prompt-file`, `compat.text_file`):
  Windows caps a command line at 32,767 characters. Paths with `pathlib`, never hard-coded `/`.
- **Text is UTF-8.** The server switches itself into UTF-8 mode on Windows; scripts run directly need `-X utf8`.
  Files keep LF line endings (`.gitattributes`).
- **Never run the user's code in the server process.** Use `run_capped` (server.py), which caps time and output.
- **Comments say why, not what.** The code is written in plain, complete sentences; match it. UI text leads with the
  fact, no jargon.
- **Safety:** only localhost is served; POSTs need the page token (other sites can't drive the room). Pair is the
  only exception, identified by its fixed extension origin (`pair.EXTENSION_ORIGIN`, from the key in
  `pair/extension/manifest.json`).
