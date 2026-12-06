# Pair

A coding helper for LeetCode and NeetCode problem pages (neetcode.io has the problems LeetCode keeps behind its
paywall). It sits in the corner as a small orb, answers syntax questions and gives graded hints. Answers run on your
Claude subscription through the Mock Room server, so the Mock Room has to be running.

## Install (once, about a minute)
Works the same on Windows, macOS and Linux, in Chrome (or another Chromium browser that loads unpacked extensions).
1. In Chrome, open `chrome://extensions` and turn on **Developer mode** (top right).
2. Click **Load unpacked** and choose the `pair/extension` folder inside the folder you cloned.
3. Start the Mock Room (`mockroom/README.md`). Pair needs its server, which keeps running in the background after
   you close the app's window.
4. Open any problem, say <https://leetcode.com/problems/two-sum/>. The orb appears bottom right. Press **Alt+K**.

The extension's ID is fixed (`ehhbbkcebhapgadlmlhjegfmofgjcedm`) by the public key in its manifest; the server
trusts requests from that ID only. Its settings page (click the extension's icon) has how eager it is, the `# @pair`
comments switch, the port (8765 unless you changed `MOCKROOM_PORT`), and a check that the Mock Room is reachable.

## Using it
Everything has a key; the panel shows the ones that work right now under its input. Its header shows the time on
the problem (amber once you're past the difficulty's target: 20, 35 or 50 minutes) and the hint ladder. The clock
times one attempt: it stops at an accepted submission and stays stopped (green, showing your solve time, a reload
included), so a tab left open doesn't keep counting; the moment you type again, the next attempt starts from zero,
with its own hints. A submission that isn't accepted is part of the attempt, so the clock runs on.

| Key | What it does |
|---|---|
| **Alt+K** | Open Pair, or go to its input; again from the input closes it. Works while the editor has the keyboard. |
| **Alt+H** | The next hint, straight from the editor (four steps; the header's ladder shows how many you've used, and clicking it asks for the next). |
| **Alt+J** | Explain your last run: the error, why it's wrong or slow; a review once it's accepted. |
| **/** | Commands: `/hint`, `/explain`, `/review`, `/log`, `/copy` (the last code block), `/clear`, `/wide`, `/settings`. |
| **Ctrl+J/K** (or **Ctrl+N/P**, arrows) | In the command menu: down and up. **Ctrl+Y** or Enter runs it, **Ctrl+E** closes it. |
| **Ctrl+P/N**, **↑ ↓** | Your earlier questions, like a shell. |
| **Ctrl+D/U**, **Ctrl+↑ ↓**, **Page Up/Down** | Scroll the answer without leaving the input. |
| **1 2 3** | After an accepted submission: log it as Cold, Hint or Fail (Enter takes Pair's suggestion, U undoes). |
| **Esc**, **Ctrl+[** | Close the command menu, then the panel; you're back in your code. From the editor, Esc closes Pair too (a nudge, say) and still reaches the editor; it's only Vim's when it has something to do there: leaving insert or visual mode, or closing the editor's find box. In the first second after Pair opens by itself (your `@pair` question, a nudge), an Esc from the editor leaves it open: that's the reflex Esc after Ctrl+C, not a reply. |

With the panel open, just start typing: unless the keyboard is in the editor or another field, the keys land in
Pair's input. Chrome keeps Ctrl+N (new window) for itself on most pages, so in the menu Ctrl+J is the sure one.

- **`# @pair question`** in a comment (`// @pair` in Java, C++, Go), on its own line or after code: asked the
  moment you finish the line (Enter, or Esc, Ctrl+C or Ctrl+[ back to Vim's normal mode), or once you stop typing
  (never mid-line in Vim's insert mode: a pause to think doesn't send half a question). Asked while Pair is still
  answering, it shows at once under that answer, marked as next. Pair answers that question only (a yes-or-no
  question gets a yes or a no first), never the rest of your code. Once answered, the comment comes out of your code
  (only the comment, if code shares its line; Vim's `u` or "Put the question back" restores it). (`??` still
  works in place of `@pair`.)
- **It can check before it answers.** When a claim about your code is worth testing (does it handle `[3,3]`?), Pair
  runs a few lines of Python (`mockroom/pair_tools.py`: isolated mode, in a temp folder, with a time limit and
  capped output; outside Windows also a 6 s CPU and 512 MB memory limit where the OS enforces it, and on Linux its
  own empty network when `unshare` is available) and the answer says what it found; the panel shows "Running code" meanwhile. It runs as you, so it
  isn't a filesystem sandbox. `PAIR_TOOLS=0` in the server's environment turns it off.
- **It draws when words would make you simulate.** Ask why your BFS queues a cell twice, why `abba` gives 3, why a
  subtree breaks the BST rule, or say "show me", and the answer carries a drawing: a grid, an array with pointers, a
  linked list, a tree, a graph, a queue, stack, set or map, in steps you click through (or `←` `→` from the empty
  input). Colors mean one thing everywhere: blue is current, dashed amber is waiting, grey is done, red is the
  problem, green is the answer. Syntax questions and early hints don't get one.
- **On its own**, Pair explains compile and runtime errors, and nudges when you've been stuck a while (the
  settings page sets how eagerly). Typing in your code sends a read answer away; the orb's dot says it's waiting.
- **Drag the orb** up or down the edge if it covers something.

What you asked lands in `data/pair.jsonl` (in the folder you cloned); the takeaways show on the Mock Room's Today
page.

## Your past code
Ask about code you wrote for another problem ("is this different from my longest palindromic substring code?") and
Pair looks it up before answering, then compares line by line; if it has nothing for that problem, it says so
rather than guessing. It keeps, in `data/solutions.jsonl`:
- **Your LeetCode history**, imported from a LeetCode problem tab while you're signed in: the same read-only requests
  LeetCode's own Submissions page makes, with your session (nothing is stored anywhere else). The first import reads
  all of it in the background (a minute or two); after that, only what's new, at most every 20 minutes. Kept per
  problem: your newest accepted solution in each language, and your newest attempt if it wasn't accepted.
- **Every Submit Pair sees**, on LeetCode or NeetCode, with its verdict. NeetCode has no history Pair can import, so
  NeetCode code is kept from now on, as you submit.
A NeetCode problem is filed under its LeetCode name (your bank maps them), so one problem is one problem wherever
you solved it.

## On NeetCode
Everything works the same: Alt+K, `# @pair` comments, hints, error explanations from Run, the log card on an
accepted Submit. The problem comes from NeetCode's own page (its statement and hints, never its written solution),
and logging a solve files it under the LeetCode problem the bank maps it to. The orb sits a little higher there,
above NeetCode's Run and Submit buttons.

## Not for
Contests and assessments. It runs only on `leetcode.com/problems/...` and `neetcode.io/problems/...`, and it's for
practice.

## Files
`manifest.json`, `bridge.js` (runs inside the problem page: reads the Monaco editor and watches Run and Submit
results; on NeetCode it also catches the problem's details as the page loads them, and asks Monaco to show itself as
`window.monaco`, which NeetCode's bundle otherwise hides), `pair.js` (the orb, the panel, the keys, noticing you're stuck), `draw.js` (the drawings: Pair writes
what's true in a ```` ```draw ```` block of JSON, and this file decides every position and color), `pair-style.js` (its look: one accent color that
follows Pair's state, a line of light on the panel's edge while it thinks), `background.js` (the only part that
talks to the server), `options.*`, `icons/`. Server side: `mockroom/pair.py`, `mockroom/prompts/pair.md`,
`mockroom/pair_tools.py` (its tools: running Python, and `my_solutions`) and `mockroom/solutions.py` (your past code).
Tests: `mockroom/tests/pair_e2e.js` (the behavior), `pair_neetcode_e2e.js` (on NeetCode's real page),
`pair_import_e2e.js` (the import when LeetCode answers problem by problem); `mockroom/tests/pair_shots.js` takes pictures of every state of
the panel at 2x, for judging its design.
