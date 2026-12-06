#!/usr/bin/env python3
"""Pair's tools: run a short piece of Python, so an answer can be checked instead of guessed; and look up code the user
wrote for another problem (my_solutions, from solutions.py), so "my old solution to X" is answered from their code,
not a guess at it.

A minimal MCP server over stdio (JSON-RPC, one message per line), started by Pair's `claude -p` through
--mcp-config. It offers `run_python`: the code runs with `python3 -I` in a fresh temporary folder, with CPU, memory,
file-size and process limits and a hard timeout, and only the tail of its output comes back. Pair uses it to check
how an API behaves, or to reproduce their failing test case on their own code, before telling them why.

The folder is created for the run and deleted after it. Where the kernel allows unprivileged namespaces, the run
also gets its own empty network (unshare -rn), so the code can't reach anything. It is not a filesystem sandbox: the
code runs as them and could read their files; what it runs is code Pair writes about their practice problem.
"""
import json
import os
import subprocess
import sys
import tempfile

import csv
import datetime as dt
from pathlib import Path

import compat
import pyrun
import solutions

TIMEOUT = 8          # seconds of wall time for one run
CPU = 6              # seconds of CPU
MEMORY = 512 << 20   # bytes of address space
OUTPUT = 6000        # characters of output sent back


def _no_network_prefix():
    """`unshare -rn` puts the run in a new user and network namespace: only a loopback that's down, so no network.
    Some kernels forbid unprivileged namespaces (an AppArmor setting); there the run just goes without."""
    try:
        ok = subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    return ["unshare", "-rn"] if ok else []


NO_NETWORK = _no_network_prefix()

TOOLS = [{
    "name": "run_python",
    "description": ("Run a short, self-contained Python 3 program and see what it prints. Use it to check a claim "
                    "about Python's behavior before you state it, or to reproduce the user's failing test case by calling "
                    "their own code with that input. Standard library only, no network, about 8 seconds. Print what "
                    "you need to see."),
    "inputSchema": {"type": "object", "required": ["code"], "properties": {
        "code": {"type": "string", "description": "The whole program."},
        "stdin": {"type": "string", "description": "Optional input for the program."}}},
}, {
    "name": "my_solutions",
    "description": ("Look up code the user wrote before for a problem: their accepted submissions on LeetCode or NeetCode "
                    "(newest per language) and their latest attempt if it wasn't accepted. Use it whenever they refer to "
                    "code they wrote earlier ('my longest palindromic substring code', 'how I did two sum', 'my last "
                    "attempt at this'), before you answer: never guess what their code was. Give the problem's name "
                    "or its LeetCode slug."),
    "inputSchema": {"type": "object", "required": ["problem"], "properties": {
        "problem": {"type": "string", "description": "The problem's name or LeetCode slug, e.g. 'Longest Palindromic Substring'."},
        "language": {"type": "string", "description": "Optional: their current language, to list that first (python3, java...)."}}},
}]

BANK = Path(os.environ.get("PAIR_BANK") or solutions.PREP / "data" / "problems.tsv")


def bank_aliases():
    """LeetCode slug -> the bank's other names for it (NeetCode's slug and name), so either finds their code."""
    try:
        with BANK.open() as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
    except OSError:
        return {}
    return {r["leetcode_slug"]: (r.get("name") or "", (r.get("neetcode_slug") or "").replace("-", " ")) for r in rows
            if r.get("leetcode_slug")}


def when(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "at an unknown time"


def my_solutions(problem, language=""):
    found = solutions.find(problem, language or None, aliases=bank_aliases())
    st = solutions.state()
    if not found:
        imported = (f"their LeetCode history is imported up to {when(st['leetcode_latest'])}" if st["leetcode_latest"]
                    else "their LeetCode history hasn't been imported yet (it is, the next time they open a LeetCode "
                         "problem page while signed in)")
        return (f"Nothing on file for \"{problem}\". On file: {st['count']} submissions across {st['problems']} "
                f"problems; {imported}; NeetCode code is kept from when they submit there with Pair installed. Say "
                "you don't have that code rather than guessing it; they can paste it, or open that problem.")
    out = []
    for m in found:
        out.append(f"### {m['title']} (`{m['slug']}`), {m['submissions']} submission{'s' if m['submissions'] != 1 else ''} on file")
        for r in m["picks"]:
            site = "NeetCode" if r.get("site") == "neetcode" else "LeetCode"
            out.append(f"{r.get('status') or 'Unknown'}, {r.get('lang') or 'unknown language'}, on {site}, "
                       f"{when(r.get('at'))}:\n```{(r.get('lang') or '').replace('python3', 'python')}\n{r['code'].rstrip()}\n```")
    return "\n\n".join(out)


def limits():
    import resource  # POSIX only; compat.sandbox() doesn't call this on Windows
    # Each cap is best-effort: macOS refuses some (RLIMIT_AS among them), and a refused cap must not stop the run.
    for which, value in ((resource.RLIMIT_CPU, CPU), (resource.RLIMIT_AS, MEMORY),
                         (resource.RLIMIT_FSIZE, 8 << 20), (resource.RLIMIT_NPROC, 64)):
        try:
            resource.setrlimit(which, (value, value))
        except (ValueError, OSError):
            pass


def run_python(code, stdin=""):
    with tempfile.TemporaryDirectory(prefix="pair-run-") as tmp:
        path = os.path.join(tmp, "main.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        env = compat.child_env({"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": tmp, "PYTHONIOENCODING": "utf-8"})
        p = subprocess.Popen([*NO_NETWORK, *pyrun.command(path)], cwd=tmp, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, **compat.sandbox(limits))
        try:
            out, _ = p.communicate(stdin.encode(), timeout=TIMEOUT)
            status = (f"exit code {p.returncode}" if p.returncode >= 0
                      else f"killed: it ran past {CPU} seconds of CPU or {MEMORY >> 20} MB of memory")
        except subprocess.TimeoutExpired:
            compat.kill_tree(p)
            out, _ = p.communicate()
            status = f"stopped after {TIMEOUT} seconds (an infinite loop, or waiting for input?)"
        finally:
            compat.kill_tree(p)
    text = pyrun.clean(out.decode("utf-8", errors="replace"))
    if len(text) > OUTPUT:
        text = "…" + text[-OUTPUT:]
    return f"{text}\n[{status}]" if text.strip() else f"(no output)\n[{status}]"


def reply(msg_id, result=None, error=None):
    out = {"jsonrpc": "2.0", "id": msg_id}
    out.update({"error": error} if error else {"result": result})
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method, msg_id = msg.get("method"), msg.get("id")
        if msg_id is None:
            continue  # a notification (initialized, cancelled): nothing to answer
        if method == "initialize":
            reply(msg_id, {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"),
                           "capabilities": {"tools": {}}, "serverInfo": {"name": "pair", "version": "1.0"}})
        elif method == "tools/list":
            reply(msg_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = msg.get("params") or {}
            args = params.get("arguments") or {}
            if params.get("name") == "my_solutions" and isinstance(args.get("problem"), str):
                try:
                    text = my_solutions(args["problem"], str(args.get("language") or ""))
                    reply(msg_id, {"content": [{"type": "text", "text": text[:30000]}]})
                except Exception as e:
                    reply(msg_id, {"content": [{"type": "text", "text": f"Couldn't read their solutions: {e}"}], "isError": True})
                continue
            if params.get("name") != "run_python" or not isinstance(args.get("code"), str):
                reply(msg_id, {"content": [{"type": "text", "text": "Unknown tool or missing code."}], "isError": True})
                continue
            try:
                text = run_python(args["code"], str(args.get("stdin") or ""))
                reply(msg_id, {"content": [{"type": "text", "text": text}]})
            except Exception as e:  # a run that couldn't start is the tool's error, not the server's
                reply(msg_id, {"content": [{"type": "text", "text": f"Couldn't run it: {e}"}], "isError": True})
        elif method == "ping":
            reply(msg_id, {})
        else:
            reply(msg_id, error={"code": -32601, "message": f"no method {method}"})


if __name__ == "__main__":
    main()
