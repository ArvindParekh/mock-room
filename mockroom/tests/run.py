#!/usr/bin/env python3
"""Every check in one command, for after a change:

    python -X utf8 mockroom/tests/run.py           # content checks and the Python tests (a minute or two)
    python -X utf8 mockroom/tests/run.py --e2e     # also the browser tests (needs Playwright, see below)
    python -X utf8 mockroom/tests/run.py loop sets # only tests whose file name contains one of these words

None of it touches your real data or your Claude subscription: the tests run their own server on another port with
a stand-in Claude (fake_claude.py) and scratch copies of everything they write.

Browser tests, once:  cd mockroom/tests && npm install && npx playwright install chromium
"""
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent.parent
PY = [sys.executable, "-X", "utf8"]

# The content checks: each script validates the files people edit by hand (map units, reps, protocol edges, sets),
# and exits non-zero or prints what's broken.
CHECKS = [
    ("map: units, needs and loops", [*PY, "scripts/map.py"]),
    ("reps: every rep and its variants", [*PY, "scripts/reps.py", "list"]),
    ("protocol: edge hunts", [*PY, "scripts/protocol.py", "check",
                              *sorted(str(p.relative_to(ROOT)) for p in (ROOT / "protocol" / "edges").glob("*.py"))]),
    ("sets: one-off sets", [*PY, "scripts/sets.py"]),
]


# These browser tests drive a server someone else started (as their headers describe); run.py starts a scratch one
# for each, on the port they expect, with the same scratch files passed to the test.
NEEDS_SERVER = {"pair_e2e.js", "pair_neetcode_e2e.js", "practice_e2e.js", "reps_e2e.js"}
SERVER_PORT = 8766


def scratch_server():
    """(env for the test, the server process, its folder): a server on SERVER_PORT with the stand-in Claude."""
    d = Path(tempfile.mkdtemp(prefix="room-test-"))
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    # One problem that beat the user yesterday, so Pair has an "again" to show (pair_e2e.js).
    (d / "log.tsv").write_text("date\tslug\tname\tresult\tminutes\tnote\n"
                               f"{yesterday}\tkth-smallest-integer-in-bst\tKth Smallest Element In a Bst\tfail\t40\t\n")
    files = {"PREP_LOG": d / "log.tsv", "PRACTICE_STATE": d / "practice.jsonl", "REPS_STATE": d / "reps.jsonl",
             "PAIR_SOLUTIONS": d / "solutions.jsonl", "PAIR_JOURNAL": d / "pair.jsonl", "PAIR_SESSIONS": d / "pair",
             "ACTIVITY_LOG": d / "activity.jsonl", "LESSONS_STATE": d / "lessons.jsonl",
             "MOCKROOM_SESSIONS": d / "mocks", "MOCKROOM_MOCKS_LOG": d / "mocks.md"}
    (d / "mocks").mkdir()
    (d / "pair").mkdir()
    env = {k: str(v) for k, v in files.items()}
    server_env = {**os.environ, **env, "PYTHONUTF8": "1", "MOCKROOM_PORT": str(SERVER_PORT),
                  "MOCKROOM_CLAUDE": str(TESTS / "fake_claude.py"), "XDG_RUNTIME_DIR": str(d)}
    proc = subprocess.Popen([*PY, str(TESTS.parent / "server.py")], cwd=ROOT, env=server_env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{SERVER_PORT}/", timeout=1).close()
            break
        except OSError:
            time.sleep(0.2)
    return env, proc, d


def run(name, cmd, env=None):
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONUTF8": "1", **(env or {})})
    out = (p.stdout + p.stderr).strip()
    # A check that "passes" but says something is broken still fails.
    broken = p.returncode == 0 and any(w in out.lower() for w in ("broken:", "traceback (most recent"))
    ok = p.returncode == 0 and not broken
    print(f"{'PASS' if ok else 'FAIL'}  {name}  ({time.time() - t:.0f} s)", flush=True)
    if not ok:
        print("      " + "\n      ".join(out.splitlines()[-25:]))
    return ok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    e2e = "--e2e" in sys.argv
    # --skip=a,b leaves out tests whose names contain a or b (CI skips the ones that need leetcode.com itself).
    skip = [w for a in sys.argv[1:] if a.startswith("--skip=") for w in a[7:].split(",") if w]
    picked = lambda f: (not args or any(a in f.name for a in args)) and not any(w in f.name for w in skip)
    results = []
    if not args:
        results += [run(n, c) for n, c in CHECKS]
    for f in sorted(TESTS.glob("*_test.py")):
        if picked(f):
            results.append(run(f.name, [*PY, str(f)]))
    if e2e:
        pw = TESTS / "node_modules" / "playwright"
        env = {"PLAYWRIGHT": str(pw)} if pw.exists() and not os.environ.get("PLAYWRIGHT") else {}
        if not pw.exists() and not os.environ.get("PLAYWRIGHT"):
            print("SKIP  browser tests: run `npm install && npx playwright install chromium` in mockroom/tests first")
        else:
            for f in sorted([*TESTS.glob("*_e2e.js"), TESTS / "room_smoke.js"]):
                if not picked(f):
                    continue
                if f.name not in NEEDS_SERVER:
                    results.append(run(f.name, ["node", str(f)], env))
                    continue
                extra, proc, d = scratch_server()
                try:
                    results.append(run(f.name, ["node", str(f)], {**env, **extra, "PAIR_PORT": str(SERVER_PORT)}))
                finally:
                    proc.terminate()
                    proc.wait(timeout=10)
                    shutil.rmtree(d, ignore_errors=True)
    print(f"\n{sum(results)} of {len(results)} passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
