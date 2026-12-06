"""One-off sets (scripts/sets.py), end to end on scratch folders: make one, check it (a planted mistake that slips
through fails the check), see its code item in the reps catalog but not the schedule, mark items, let it expire and
be swept, and remove one by hand. Never touches their real reps, sets or logs. Usage: python3 mockroom/tests/sets_test.py
"""
import datetime as dt
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="sets-test-"))
# A copy of the decks (the reps' catalog reads them), and empty states.
shutil.copytree(ROOT / "reps", TMP / "reps", ignore=shutil.ignore_patterns("sets"))
os.environ.update(REPS_DIR=str(TMP / "reps"), REPS_STATE=str(TMP / "reps.jsonl"), SETS_STATE=str(TMP / "sets.jsonl"))
os.environ.pop("SETS_DIR", None)


def load(name):
    spec = importlib.util.spec_from_file_location(f"t_{name}", ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sets, reps = load("sets"), load("reps")
TODAY = dt.date.today()
fails = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        fails.append(what)


def cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = sets.main(list(args))
    return code, buf.getvalue()


CODE = '''r"""Double it

id: t-double
minutes: 2

mistakes:
- Adding 1 instead of doubling.

mutants:
- `return n * 2` => `return n + 1`

prompt:
Return `n` doubled.

    double(3)  -> 6
"""


# --- task ---
def double(n: int) -> int:
    """n doubled. The task is on the left."""
    return n * 2


if __name__ == "__main__":
    assert double(3) == 6
    assert double(0) == 0
'''

# make one
code, out = cli("new", "t-set", "A test set", "--until", (TODAY + dt.timedelta(days=1)).isoformat(), "--why", "testing")
check(code == 0 and (sets.SETS_DIR / "t-set" / "set.md").is_file(), "new makes the folder and set.md")
check(sets.SETS_DIR == TMP / "reps" / "sets", "REPS_DIR moves the sets with the decks")
d = sets.SETS_DIR / "t-set"
(d / "t-double.py").write_text(CODE)
(d / "note.md").write_text("# A note\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
with (d / "set.md").open("a") as f:
    f.write("- code: t-double\n- read: The note | note.md\n- link: A round | ?mode=coding&company=acme | out loud\n")

code, out = cli("check", "t-set")
check(code == 0 and "Ready" in out, "check passes a good set (its mutant is caught)")

# a mutant the tests miss fails the check
(d / "t-double.py").write_text(CODE.replace("`return n * 2` => `return n + 1`", "`return n * 2` => `return n * 2 + 0`"))
code, out = cli("check", "t-set")
check(code == 1 and "passed every test" in out, "check fails when a planted mistake isn't caught")
(d / "t-double.py").write_text(CODE)

# a bad link and a missing file are caught before the user sees them
md = (d / "set.md").read_text()
(d / "set.md").write_text(md + "- link: Bad | ftp://x\n")
check(sets.check("t-set") and "a link goes" in sets.check("t-set")[0], "a link outside the room or https is refused")
(d / "set.md").write_text(md + "- read: Escape | ../../../../etc/hostname\n")
probs = sets.check("t-set")
check(bool(probs), "a read item outside the repo is refused")
(d / "set.md").write_text(md)

# in the catalog, not the schedule
cat = reps.catalog()
check("t-double" in cat["by_id"] and cat["by_id"]["t-double"]["set"] == "t-set", "its code item is a rep, tagged with its set")
check(all(r["id"] != "t-double" for r in cat["reps"]), "and never scheduled")
check(reps.card("t-double", "recall")["prompt"].startswith("Return `n` doubled."), "the card carries the problem statement")
check(reps.card("t-double", "recall")["set"] == "t-set", "and its set")

# progress
st = sets.state(reps)
s = st["sets"][0]
check([x["status"] for x in s["items"]] == ["todo", "todo", "todo"] and s["total"] == 3, "everything starts to do")
reps.record("t-double", "recall", True, 40, runs=1)
sets.mark("t-set", "the-note", True)
s = sets.state(reps)["sets"][0]
check(s["items"][0]["status"] == "passed" and s["items"][0]["best"] == 40, "a passed code item, with its time")
check(s["items"][1]["status"] == "done" and s["finished"] == 2, "marking a read item done")
check(reps.build()["queue"] == [] or all(q["id"] != "t-double" for q in reps.build()["queue"]),
      "its try doesn't put it in the reps queue")
try:
    sets.mark("t-set", "t-double", True)
    check(False, "a code item can't be marked by hand")
except sets.SetError:
    check(True, "a code item can't be marked by hand")
r = sets.read("t-set", "the-note")
check(r["markdown"] and "| 1 | 2 |" in r["text"], "a read item's text")

# expiry: hidden the day after, then swept with a record of what the user did
later = TODAY + dt.timedelta(days=2)
check(not sets.state(reps, day=later)["sets"], "the day after its date, it's gone from the page")
check(sets.sweep(day=TODAY) == [], "sweep leaves a live set alone")
check(sets.sweep(day=later) == ["t-set"] and not d.exists(), "sweep removes it once it's past its date")
rec = [json.loads(x) for x in Path(os.environ["SETS_STATE"]).read_text().splitlines()]
gone = [e for e in rec if e.get("kind") == "removed"]
check(gone and gone[-1]["set"] == "t-set" and len(gone[-1]["items"]) == 3, "a record of the set is kept")
check("t-double" not in reps.catalog()["by_id"], "and its rep is gone from the catalog")

# removed by hand
cli("new", "t-two", "Second", "--until", TODAY.isoformat())
(sets.SETS_DIR / "t-two" / "set.md").write_text((sets.SETS_DIR / "t-two" / "set.md").read_text() + "- link: X | #/today\n")
code, out = cli("remove", "t-two")
check(code == 0 and not (sets.SETS_DIR / "t-two").exists(), "remove takes one away now")

# a broken set shows as broken instead of breaking the page
(sets.SETS_DIR / "t-bad").mkdir()
(sets.SETS_DIR / "t-bad" / "set.md").write_text("no title\n")
st = sets.state(reps)
check(st["broken"] and st["broken"][0][0] == "t-bad", "a broken set is listed as broken")

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'All passed' if not fails else f'{len(fails)} failed'}")
sys.exit(1 if fails else 0)
