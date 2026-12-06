#!/usr/bin/env python3
"""The parts of the room that differ by operating system, run for real through the HTTP API: the server starts,
a coding round talks to its interviewer (a `claude` found through compat.command), runs the user's Python in the
sandbox (compat.sandbox, kill_tree, child_env), ends and gets scored (the scorer's long system prompt goes through a
file), a back-end round starts a Node server (the node_modules link), and Pair's run_python tool runs code.

It's the test that matters on Windows, where the rest of the suite can only fake these. Its own server on a test
port, with the stand-in Claude and scratch data, so nothing reaches real rounds or the subscription.

    python -X utf8 mockroom/tests/platform_test.py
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

TESTS = Path(__file__).resolve().parent
ROOM = TESTS.parent
ROOT = ROOM.parent
PORT = 8779
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not ok else ''}", flush=True)


def post(token, route, body=None, raw=False, timeout=60):
    req = urllib.request.Request(BASE + route, data=json.dumps(body or {}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-Room-Token": token})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read().decode("utf-8")
    return data if raw else json.loads(data)


def main():
    scratch = Path(tempfile.mkdtemp(prefix="room-platform-"))
    (scratch / "mocks").mkdir()
    env = {**os.environ, "PYTHONUTF8": "1", "MOCKROOM_PORT": str(PORT),
           "MOCKROOM_CLAUDE": str(TESTS / "fake_claude.py"), "MOCKROOM_SESSIONS": str(scratch / "mocks"),
           "MOCKROOM_MOCKS_LOG": str(scratch / "mocks.md"), "PREP_LOG": str(scratch / "log.tsv"),
           "PAIR_JOURNAL": str(scratch / "pair.jsonl"), "PAIR_SESSIONS": str(scratch / "pair"),
           "PRACTICE_STATE": str(scratch / "practice.jsonl"), "REPS_STATE": str(scratch / "reps.jsonl"),
           "FAKE_CLAUDE_DELAY": "0.01", "FAKE_CODING_PAD": "1", "MOCKROOM_SCORER_SAMPLES": "1"}
    log = open(scratch / "server.log", "w", encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOM / "server.py")], cwd=ROOT, env=env,
                              stdout=log, stderr=subprocess.STDOUT)
    try:
        token = None
        for _ in range(100):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    token = re.search(r'TOKEN = "([^"]+)"', r.read().decode()).group(1)
                break
            except OSError:
                time.sleep(0.2)
        check("server starts and serves the page with a token", token)
        if not token:
            return

        setup = post(token, "/api/setup")
        check("setup lists the rounds", "coding" in setup.get("modes", {}))
        check("Neovim is offered only where it can run", setup.get("nvim") == (os.name != "nt" and bool(shutil.which("nvim"))))
        check("Claude Code looks signed in (stand-in)", post(token, "/api/health").get("signed_in") is True)
        for route in ("/api/today", "/api/home", "/api/problems", "/api/reps", "/api/protocol", "/api/insights"):
            try:
                out = post(token, route)
                check(f"{route} answers for a new user", "error" not in out, out.get("error"))
            except Exception as e:
                check(f"{route} answers for a new user", False, e)

        # A coding round, start to scorecard.
        s = post(token, "/api/start", {"mode": "coding", "minutes": 20, "editor": "nvim"})
        sid = s.get("sid")
        check("a coding round starts", sid, s)
        check("the editor falls back where Neovim can't run", s.get("editor") == ("nvim" if setup.get("nvim") else "coderpad"), s.get("editor"))
        reply = post(token, "/api/turn", {"sid": sid, "kind": "speech", "text": "Hi, I'm ready. Can I assume the input fits in memory?"}, raw=True, timeout=120)
        check("the interviewer answers a turn (claude started through compat.command)", "data:" in reply, reply[:200])
        code = 'import sys\nprint("héllo, wörld")\nprint(sum(range(10)))\nsys.exit(3)\n'
        out = post(token, "/api/run", {"sid": sid, "code": code}).get("output", "")
        check("the user's Python runs in the sandbox, UTF-8 intact", "héllo, wörld" in out and "45" in out, out)
        out = post(token, "/api/run", {"sid": sid, "code": "while True:\n    pass\n"}, timeout=60).get("output", "")
        check("a runaway loop is stopped by the timeout", out, out)
        for i in range(4):
            post(token, "/api/turn", {"sid": sid, "kind": "speech", "text": f"Point {i}: I'd sort first, then sweep once."}, raw=True, timeout=120)
        end = post(token, "/api/end", {"sid": sid, "code": "def solve(xs):\n    return sorted(xs)\n", "score_anyway": True}, timeout=120)
        check("the round ends and goes to scoring", end.get("scoring") or end.get("scorecard"), end)
        card = ""
        for _ in range(240):
            got = post(token, "/api/session", {"id": end.get("id")})
            card = got.get("scorecard") or ""
            if card and not got.get("scoring_for"):
                break
            time.sleep(0.5)
        check("the scorer writes a scorecard (system prompt passed as a file)", card and "Scoring failed" not in card, card[:300])
        transcript = (Path(end.get("dir", "")) / "transcript.md")
        text = transcript.read_text(encoding="utf-8") if transcript.exists() else ""
        check("the transcript labels the user Candidate", "**Candidate:**" in text, text[:300])

        # A back-end round's server (Node), if Node and Express are here.
        if setup.get("backend"):
            print(f"SKIP back-end server: {setup['backend']}")
        else:
            ts = ('import express from "express";\nimport { db } from "./db.ts";\nconst app = express();\n'
                  'app.get("/count", (req, res) => res.json(db.prepare("select count(*) as n from users").get()));\n'
                  'app.listen(3000);\n')
            ex = post(token, "/api/backend/request", {"key": "platform-test", "files": {"server.ts": ts},
                                                      "method": "GET", "path": "/count"}, timeout=60)
            check("a back-end round's Node server answers a request", ex.get("status") == 200, ex)

        # Pair's code runner, as Claude would call it.
        sys.path.insert(0, str(ROOM))
        import pair_tools  # noqa: E402
        out = pair_tools.run_python('print("pair ✓", 6 * 7)')
        check("Pair's run_python runs code", "pair ✓ 42" in out, out)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()
        if not all(results):
            print("---- server log ----\n" + (scratch / "server.log").read_text(encoding="utf-8", errors="replace")[-4000:])
        shutil.rmtree(scratch, ignore_errors=True)
    print(f"\n{sum(results)} of {len(results)} passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
