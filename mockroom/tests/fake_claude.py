#!/usr/bin/env python3
"""A stand-in for `claude` that speaks the same JSON the room reads, for testing without spending the subscription.

Point the room at it with MOCKROOM_CLAUDE=mockroom/tests/fake_claude.py, its log at PREP_LOG and Pair's journal at
PAIR_JOURNAL, or the stand-in's made-up solves and answers land in the real data/. FAKE_CLAUDE=signed_out makes every call
fail the way an expired login does. Covers `auth status`, one-shot `-p --output-format json` (with or without
--json-schema), and the long-lived `--input-format stream-json` mode the interviewer and Pair use.
"""
import json
import os
import re
import sys
import time

MODE = os.environ.get("FAKE_CLAUDE", "ok")
SIGNED_OUT = "Failed to authenticate: OAuth session expired and could not be refreshed"


def arg(name):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else None


def result(text, is_error=False, **extra):
    print(json.dumps({"type": "result", "is_error": is_error, "result": text, **extra}), flush=True)


FAKE_JSX = """function App() {
  const [query, setQuery] = useState("");
  const [users, setUsers] = useState([]);
  useEffect(() => {
    let stale = false;
    api.get(`/users?q=${query}`).then((u) => { if (!stale) setUsers(u); }).catch(() => {});
    return () => { stale = true; };
  }, [query]);
  return (
    <div className="p-4">
      <label htmlFor="q">Search users</label>
      <input id="q" value={query} onChange={(e) => setQuery(e.target.value)} />
      <ul>{users.map((u) => <li key={u.id}>{u.name}</li>)}</ul>
    </div>
  );
}
"""
FAKE_PY = "def solve(xs):\n    return sorted(xs)\n\n\nif __name__ == \"__main__\":\n    assert solve([2, 1]) == [1, 2]\n    print(\"all tests passed\")\n"


def first_code_line(prompt, heading):
    """The first non-blank line of the code block under a heading, so fixes point at a real line."""
    m = re.search(re.escape(heading) + r"[^\n]*\n```\w*\n(.*?)\n```", prompt, re.S)
    lines = [l.strip() for l in (m.group(1) if m else "").splitlines() if l.strip() and not l.strip().startswith(("//", "#"))]
    return lines[0] if lines else ""


FAKE_TS = """import express from "express";
import { db } from "./db.ts";

const app = express();
app.use(express.json());
app.get("/users/:id", (req, res) => {
  const user = db.prepare("SELECT * FROM users WHERE id = ?").get(Number(req.params.id));
  if (!user) return res.status(404).json({ error: "not found" });
  res.json(user);
});
app.listen(3000);
"""


def fake_answer(prompt):
    jsx = "```jsx" in prompt
    code = FAKE_JSX if jsx else FAKE_TS if "```ts" in prompt else FAKE_PY
    mine = first_code_line(prompt, "## Their final code")
    return {"title": "Fake user search" if jsx else "Fake users API" if code is FAKE_TS else "Fake sort", "approach": "Say the states first, then guard stale responses.",
            "plan": ["Write the input.", "Fetch on change.", "Guard stale responses."], "code": code,
            "notes": [{"match": code.splitlines()[1].strip(), "text": "Start controlled."}],
            "requirements": [{"requirement": "A text input labeled \"Search users\"", "part": 1, "how": "A label.", "yours": "partly", "note": "Placeholder only."},
                             {"requirement": "Show matching users", "part": 1, "how": "A list.", "yours": "met", "note": "Works."},
                             {"requirement": "Ignore stale responses", "part": 2, "how": "A flag.", "yours": "missed", "note": "Never fires."}],
            "fixes": [{"match": mine, "problem": "The stale guard never fires.", "fix": "Capture an id before the await."}],
            "complexity": "One request per change.",
            "followups": [{"question": "What about AbortController?", "answer": "Abort in the cleanup."}]}


def fake_check(prompt):
    reqs = re.findall(r"^\d+\. (.+)$", prompt.split("## The reference solution")[0], re.M)
    mine = first_code_line(prompt, "## Their code now")
    return {"summary": "Most of it works now; the stale guard is still missing.",
            "requirements": [{"requirement": r, "status": "met" if i % 2 == 0 else "missed", "note": "Checked."} for i, r in enumerate(reqs)],
            "repeated": [{"mistake": "The stale guard never fires.", "status": "repeated", "note": "Still no id check."}],
            "fixes": [{"match": mine, "problem": "No stale guard.", "fix": "Add one."}],
            "next": "Write the id guard first next time."}


# A rep as the coach's author would write one: it passes reps/check.py, and so do its two mutants' failures.
FAKE_REP = '''r"""Keep the built-ins: don't name a variable sum

id: py-whatever
order: 1
minutes: 1.5
why here: In the Acme coding round you named a variable `sum`, and the next sum() call raised a TypeError.
signals: shadow|'int' object is not callable

shape: Name a running total `total`, so `sum` still means the built-in.

key lines:
- `total = 0` keeps the built-in sum usable on the next line.

mistakes:
- `total = x` instead of `total += x` keeps only the last row's sum.
- Returning `out` without the grand total drops the last element.
"""


# --- task ---
def totals(rows: list[list[int]]) -> list[int]:
    """Each row's sum, in order, then the grand total last. totals([[1, 2], [3]]) == [3, 3, 6]."""
    out = [sum(r) for r in rows]
    total = 0
    for x in out:
        total += x
    return out + [total]


if __name__ == "__main__":
    assert totals([[1, 2], [3]]) == [3, 3, 6]
    assert totals([]) == [0]
    assert totals([[5]]) == [5, 5]
    assert totals([[1, 1], [2, 2], [3]]) == [2, 4, 3, 9]
'''


def one_shot():
    prompt = sys.stdin.read()
    if MODE == "signed_out":
        result(SIGNED_OUT, True)
        sys.exit(1)
    schema = json.loads(arg("--json-schema") or "{}").get("properties", {})
    if "approach" in schema:  # review.py's answer key
        time.sleep(float(os.environ.get("FAKE_CLAUDE_DELAY", "0")))
        result("done", structured_output=fake_answer(prompt))
        return
    if "repeated" in schema:  # review.py's practice check
        time.sleep(float(os.environ.get("FAKE_CLAUDE_DELAY", "0")))
        result("done", structured_output=fake_check(prompt))
        return
    if "gaps" in schema:  # coach.py's plan: the reps and problems a round asks for, by what the lists offer
        time.sleep(float(os.environ.get("FAKE_COACH_DELAY", "0")))
        reps = schema["reps"]["items"]["properties"]["id"]["enum"]
        slugs = schema["next"]["items"]["properties"]["slug"]["enum"]
        result("done", structured_output={
            "summary": "Your loop setup slipped under pressure, so the window template and range come first.",
            "reps": [{"id": r, "why": f"You wrote `for i in range(nums)` ({r})."} for r in ("sliding-window", "py-range") if r in reps],
            "gaps": [] if os.environ.get("FAKE_COACH_NO_GAP") else [{"title": "Don't shadow a built-in", "drill": "never name a variable sum",
                                                                    "evidence": "You named a variable `sum`, then called sum()."}],
            "next": [{"slug": x, "why": "The same window, shrinking on a sum."} for x in ("minimum-size-subarray-sum",) if x in slugs],
            "protocol": [{"id": "restate", "status": "done", "at": "1:20", "note": "They restated it."},
                         {"id": "size", "status": "missed", "at": None, "note": "Never asked."},
                         {"id": "edges", "status": "partial", "at": "3:43", "note": "Named two."},
                         {"id": "exact", "status": "done", "at": "17:38", "note": "Compared with ==."}],
            "drills": [{"kind": "opening", "why": "You never asked the input size."}]})
        return
    if "mutants" in schema:  # coach.py writing a rep for a gap
        time.sleep(float(os.environ.get("FAKE_COACH_DELAY", "0")))
        result("done", structured_output={"id": "py-no-shadow", "file": FAKE_REP,
                                          "mutants": [FAKE_REP.replace("total += x", "total = x"),
                                                      FAKE_REP.replace("return out + [total]", "return out")]})
        return
    if "protocol drill" in (arg("--system-prompt") or system_prompt()):  # server.py score_drill: graded move by move
        time.sleep(float(os.environ.get("FAKE_SCORE_DELAY", "0")))
        testing = "Objective check of their final code" in prompt
        moves = ([("expect", "Said what the example should return", "done", "1:10"), ("exact", "Compared exactly", "done", "1:40"),
                  ("edge-list", "Named an edge list", "partial", "2:30"), ("found", "Found the breaking input", "missed", None)]
                 if testing else
                 [("restate", "Restated the problem", "done", "0:40"), ("size", "Asked about input size", "missed", None),
                  ("edges", "Asked about edge cases", "partial", "2:05"), ("better", "Gave a better approach with time and space", "done", "6:30")])
        card = {"drill": "testing" if testing else "opening",
                "moves": [{"id": i, "label": l, "status": st, "at": at, "note": "They did it."} for i, l, st, at in moves],
                "edges": None if testing else {"called_for": ["empty input", "one element"], "raised": ["empty input"], "missed": ["one element"]},
                "score": 2, "of": 4, "fix_first": "Next time, ask the input size first.", "went_well": "A clear restatement.",
                "topic": "longest run"}
        result("**Drill:** 2 of 4 moves.\n\n```json\n" + json.dumps(card) + "\n```\n")
        return
    if os.environ.get("FAKE_SCORECARD"):  # a scorecard with a verdict, taking its time as the real scorers do
        time.sleep(float(os.environ.get("FAKE_SCORE_DELAY", "0")))
        result("**Verdict:** Hire. Clear and tested.\n\n**Fix first:** Say the complexity sooner.\n\n```json\n"
               '{"verdict": "Hire", "scores": {"correctness": 3, "communication": 3}, "topic": "two sum", '
               '"fix_first": "Say the complexity sooner.", "units": [], "unit_passed": null}\n```\n')
        return
    result("A short scorecard.")


def stream():
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if MODE == "signed_out":
            result(SIGNED_OUT, True)
            continue
        text = msg.get("message", {}).get("content", "")
        text = text if isinstance(text, str) else json.dumps(text)
        reply = os.environ.get("FAKE_CLAUDE_REPLY") or default_reply(text)
        # "check it" in a question: the real CLI would call Pair's code runner first, which the page shows.
        if "check it" in text:
            ev = {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "name": "mcp__pair__run_python"}}
            print(json.dumps({"type": "stream_event", "event": ev}), flush=True)
            time.sleep(1.2)
            ev = {"type": "content_block_start", "index": 1, "content_block": {"type": "text"}}
            print(json.dumps({"type": "stream_event", "event": ev}), flush=True)
        if "take your time" in text:  # a slow answer, for a test that needs Pair busy for a while
            time.sleep(3)
        for i in range(0, len(reply), 12):
            ev = {"type": "content_block_delta", "delta": {"type": "text_delta", "text": reply[i:i + 12]}}
            print(json.dumps({"type": "stream_event", "event": ev}), flush=True)
            time.sleep(float(os.environ.get("FAKE_CLAUDE_DELAY", "0.01")))
        result(reply)


def system_prompt():
    path = arg("--system-prompt-file")
    try:
        return open(path, encoding="utf-8").read() if path else ""
    except OSError:
        return ""


def default_reply(text):
    prompt = system_prompt()
    if "talking it over with the interviewer" in prompt:  # talk.py: echo enough to check the round and the history
        earlier = "with history" if "This conversation so far" in prompt else "fresh"
        return f"About your round ({earlier}): you said \"{text[:40]}\".\n\n- First point\n- Second point\n\n```ts\nconst x = 1;\n```"
    # A coding round opening with the problem and its signature on the pad (room_smoke checks the editor starts from it).
    # Opt-in: other tests end coding rounds right away, and ending waits for this turn to finish.
    if "# Round: coding" in prompt and "has joined the call" in text and os.environ.get("FAKE_CODING_PAD") == "1":
        return ("Hi, I'm Dana. <pad>Add two numbers.\n\nExample: add(2, 3) == 5\n\n  def add(a: int, b: int) -> int:</pad>"
                "I've put the problem on the pad. <listen/>")
    if "## This round's setup" in prompt and "has joined the call" in text:  # a back-end round opening
        return ("Hi, I'm Dana. <pad>Part 1: Users API\n\n- GET /users/:id returns one user, 404 if missing.</pad>"
                "Let me try your health check first. <request>GET /health</request><listen/>")
    kind = re.search(r'<request kind="(\w+)"', text)
    code = re.search(r"<code[^>]*>\n?(.*?)</code>", text, re.S)
    lines = len(code.group(1).strip().splitlines()) if code else 0
    k = kind.group(1) if kind else "turn"
    if k == "ask" and "draw it" in text:  # a drawing, with words still coming after it
        steps = [{"note": f"Step {i + 1}: pop `({i},0)`.", "show": [{"grid": [[1, 1], [1, 1]], "mark": {f"{i},0": "cur"}}, {"queue": [[i, 1]]}]}
                 for i in range(2)] + [{"note": "Step 3: `(1,1)` again.", "show": [{"grid": [[1, 1], [1, 1]], "mark": {"1,1": "bad"}, "tag": {"1,1": "x2"}}]}]
        drawing = json.dumps({"title": "A 2x2 grid", "legend": {"bad": "queued twice"}, "steps": steps})
        return ("Here it is, step by step.\n\n```draw\n" + drawing + "\n```\n\n"
                + "Mark a cell when you queue it. " * 12 + f"(saw {lines} lines)")
    if k == "ask" and "draw broken" in text:
        return "Here.\n\n```draw\n{\"steps\": [ not json\n```\n\nThat's all."
    if k == "ask":
        return ("Use `s.split(\",\")` to split on commas; with no argument it splits on any whitespace."
                f" (saw {lines} lines)\n<takeaway>str.split(',') splits on commas; no argument splits on whitespace</takeaway>")
    if k in ("hint", "stuck"):
        return f"What do you need to remember about each number you've already passed? (saw {lines} lines)<hint/>"
    if k == "error":
        return f"`nums.length` is JavaScript; in Python it's `len(nums)`. (saw {lines} lines)"
    return f"Okay. (saw {lines} lines)"


def main():
    if sys.argv[1:3] == ["auth", "status"]:
        print(json.dumps({"loggedIn": MODE != "signed_out", "authMethod": "fake"}))
        return
    if "--input-format" in sys.argv:
        stream()
    else:
        one_shot()


if __name__ == "__main__":
    main()
