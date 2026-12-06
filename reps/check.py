"""Check a rep file: python3 reps/check.py reps/blocks/x.py [mutant1.py mutant2.py ...]

- parses its notes and derives the starter (prints it)
- runs the tests on the reference: all must pass
- runs the tests on the empty starter: almost none may pass (a test that passes on None proves nothing)
- runs the tests on each mutant (a copy of the file with one planted mistake): each must fail at least one test
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import reps_files  # noqa: E402

HARNESS = ROOT / "mockroom" / "judge_harness.py"


def run(his_src, ref_src, api):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "candidate.py").write_text(his_src)
        (t / "ref.py").write_text(ref_src)
        (t / "api.json").write_text(json.dumps(api))
        subprocess.run([sys.executable, "-I", "-c",
                        "import runpy, sys; sys.setrecursionlimit(100000); sys.argv = sys.argv[1:]; "
                        "runpy.run_path(sys.argv[0], run_name='__main__')",
                        str(HARNESS), "candidate.py", "ref.py", "api.json", "out.json", "--per-test", "2", "--stop-on-hang"], cwd=t, timeout=120)
        return json.loads((t / "out.json").read_text())


def summary(r):
    c = {}
    for x in r["tests"]:
        c[x["status"]] = c.get(x["status"], 0) + 1
    return c


def main():
    path = Path(sys.argv[1]).resolve()
    rep = reps_files.load(path)
    src = rep["src"]
    print(f"== {rep['id']}: {rep['title']} ({rep['minutes']} min, order {rep['order']}, {rep['tests']} tests)")
    print("patterns:", rep["patterns"], "needs:", rep["needs"], "api:", rep["api"])
    for k in ("shape", "why"):
        if rep[k]:
            print(f"{k}: {rep[k]}")
    print("key lines:", *("  - " + x for x in rep["key_lines"]), sep="\n")
    print("mistakes:", *("  - " + x for x in rep["mistakes"]), sep="\n")
    print("---- starter ----")
    print(rep["starter"])
    print("-----------------")
    ok = True
    r = run(src, src, rep["api"])
    s = summary(r)
    print("reference:", s, r["load_error"] or "", r["missing"] or "")
    if s.get("passed", 0) != rep["tests"] or len(r["tests"]) != rep["tests"]:
        ok = False
        for x in r["tests"]:
            if x["status"] != "passed":
                print("   FAIL", x["src"][:120], "->", x["detail"])
    # The reference as they'd type it into their starter (imports and given code, then the task): it must pass too.
    given, task = reps_files.split(src)
    typed = reps_files._head(src, given) + task.split('if __name__ == "__main__":')[0].strip("\n") + "\n"
    r = run(typed, src, rep["api"])
    s = summary(r)
    print("reference typed into the starter:", s, r["load_error"] or "")
    if s.get("passed", 0) != rep["tests"]:
        ok = False
    r = run(rep["starter"], src, rep["api"])
    s = summary(r)
    print("empty starter:", s, r["load_error"] or "")
    passed_empty = [x["src"] for x in r["tests"] if x["status"] == "passed"]
    if len(passed_empty) > max(1, rep["tests"] // 5):
        ok = False
        print("   too many tests pass on the empty starter:", *passed_empty, sep="\n      ")
    elif passed_empty:
        print("   (passes on the empty starter:", passed_empty, ")")
    for m in sys.argv[2:]:
        r = run(Path(m).read_text(), src, rep["api"])
        s = summary(r)
        caught = s.get("failed", 0) + s.get("error", 0)
        print(f"mutant {Path(m).name}:", s, "CAUGHT" if caught else "NOT CAUGHT")
        ok = ok and bool(caught)
    print("RESULT:", "OK" if ok else "PROBLEMS")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
