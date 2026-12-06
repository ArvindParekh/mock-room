#!/usr/bin/env python3
"""A real interview written into the room (scripts/real_round.py), end to end on scratch files and the stand-in
Claude: the round folder, its answer key, its lesson (a redo owed from the next day, no rubric verdict, no protocol
grades from an account without a clock), and how the server lists and shows it.

Usage: python3 mockroom/tests/real_test.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="real-test-"))
PORT = int(os.environ.get("REAL_PORT", 8779))
env = {**os.environ, "MOCKROOM_CLAUDE": str(ROOT / "mockroom/tests/fake_claude.py"), "FAKE_CLAUDE_DELAY": "0.01",
       "MOCKROOM_SESSIONS": str(TMP / "mocks"), "LESSONS_STATE": str(TMP / "lessons.jsonl"),
       "REPS_DIR": str(TMP / "reps"), "REPS_STATE": str(TMP / "reps.jsonl"), "PREP_LOG": str(TMP / "log.tsv"),
       "PRACTICE_STATE": str(TMP / "practice.jsonl"), "PAIR_JOURNAL": str(TMP / "pair.jsonl"),
       "PAIR_SOLUTIONS": str(TMP / "solutions.jsonl"), "ACTIVITY_LOG": str(TMP / "activity.jsonl"),
       "PROTOCOL_STATE": str(TMP / "protocol.jsonl"), "MOCKROOM_MOCKS_LOG": str(TMP / "mocks.md"),
       "SETS_STATE": str(TMP / "sets.jsonl"), "MOCKROOM_PORT": str(PORT)}
(TMP / "mocks").mkdir()
shutil.copytree(ROOT / "reps", TMP / "reps", ignore=shutil.ignore_patterns("__pycache__"))
(TMP / "log.tsv").write_text("date\tslug\tname\tresult\tminutes\tnote\n")  # a fresh practice log (scripts/log.py FIELDS)
for f in ("lessons.jsonl", "reps.jsonl", "practice.jsonl", "pair.jsonl", "solutions.jsonl", "activity.jsonl"):
    (TMP / f).write_text("")
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not ok else ''}")


today = time.strftime("%Y-%m-%d")
spec = {"date": today, "time": "10:00", "company": "acme", "round_name": "Acme phone screen", "mode": "coding",
        "minutes": 45, "editor": "coderpad", "topic": "Print a multiplication table",
        "prompt": "Print the n by n multiplication table, each column right-aligned.",
        "redo": "For the redo, return the table as one string.\n\ndef times_table(n: int) -> str:",
        "final_code": "def table(n):\n    for r in range(1, n + 1):\n        pass", "solved": False,
        "account": "They had the loops but got stuck on the alignment.", "went_well": "The nested loops, in words.",
        "fix_first": "Work out the widest cell first, then pad every cell to it."}
(TMP / "spec.json").write_text(json.dumps(spec))
cli = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts/real_round.py"), *a], env=env, capture_output=True,  # noqa: E731
                                text=True, timeout=300)

# A real round goes in once, with its answer key and lesson.
first = cli("add", str(TMP / "spec.json"))
check("a real round is written in, with its answer key and lesson", first.returncode == 0, first.stdout + first.stderr)
d = TMP / "mocks" / f"{today}-100000-coding-acme-real"
check("as a round folder with every file the room reads",
      all((d / f).exists() for f in ("round.json", "events.jsonl", "transcript.md", "solution.py", "scorecard.md",
                                     "debriefed", "answer.json")), sorted(p.name for p in d.iterdir()) if d.exists() else "no folder")
meta = json.loads((d / "round.json").read_text())
check("round.json marks it real and names it", meta.get("real") is True and meta.get("round_name") == "Acme phone screen")
pads = [json.loads(x) for x in (d / "events.jsonl").read_text().splitlines()]
check("the problem as given, then the function a redo writes, as one part shown from the start",
      len(pads) == 1 and pads[0]["text"].startswith("Print the n by n") and "def times_table" in pads[0]["text"])
card = (d / "scorecard.md").read_text()
summary = json.loads(re.search(r"```json\n(.*?)\n```", card, re.S).group(1))
check("the debrief carries no rubric verdict or scores", "verdict" not in summary and "scores" not in summary
      and summary.get("solved") is False)

lessons = [json.loads(x) for x in (TMP / "lessons.jsonl").read_text().splitlines() if x.strip()]
l = next((x for x in lessons if x.get("round") == d.name), None)
check("the coach wrote its lesson", l is not None, lessons)
if l:
    check("an unsolved real round owes a redo from blank", (l.get("again") or {}).get("how") == "not solved in the interview", l.get("again"))
    check("with no rubric verdict, and marked real", l.get("verdict") is None and l.get("real") is True)
    check("and no protocol grades from an account without a clock", l.get("protocol") == [], l.get("protocol"))
    check("it's named as the real round", l.get("label") == "your real Acme phone screen", l.get("label"))

again = cli("add", str(TMP / "spec.json"))
check("the same round can't be written in twice", again.returncode != 0 and "already exists" in (again.stdout + again.stderr))
spec2 = {**spec, "time": "15:00", "redo": "", "prompt": "Print a table."}
(TMP / "spec2.json").write_text(json.dumps(spec2))
nodef = cli("add", str(TMP / "spec2.json"), "--no-lesson")
check("a problem with no function to check is refused", nodef.returncode != 0 and "def or class" in (nodef.stdout + nodef.stderr))
check("and leaves no folder behind", not (TMP / "mocks" / f"{today}-150000-coding-acme-real").exists())

# The server lists it as a real interview, never as a scored or too-short round, and its page has everything.
srv = subprocess.Popen([sys.executable, str(ROOT / "mockroom/server.py")], env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
try:
    token = None
    for _ in range(50):
        try:
            html = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=2).read().decode()
            token = re.search(r'ROOM_TOKEN = "([^"]+)"', html).group(1)
            break
        except OSError:
            time.sleep(0.2)

    def post(path, body):
        r = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(),
                                   {"Content-Type": "application/json", "X-Room-Token": token})
        return json.loads(urllib.request.urlopen(r, timeout=20).read())

    home = post("/api/home", {})
    row = next((r for r in home["recent"] if r["id"] == d.name), None)
    check("History lists it as a real interview", row and row.get("real") and not row["scored"] and not row["failed"]
          and row["verdict"] is None and row.get("real_name") == "Acme phone screen", row)
    s = post("/api/session", {"id": d.name})
    check("its page has the debrief, the lesson and the review", s.get("real") and "What happened" in s["scorecard"]
          and s["lesson"]["status"] == "ready" and s["lesson"]["lesson"]["again"]["href"] == f"#/practice/{d.name}"
          and s["review"], {k: s.get(k) for k in ("real", "lesson")})
    ans = post("/api/answer", {"id": d.name})
    check("its answer key is ready for the redo", ans.get("status") == "ready", ans.get("status"))
finally:
    srv.terminate()
    srv.wait(timeout=10)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
