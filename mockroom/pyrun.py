"""How the room runs their Python: the way LeetCode's judge does, as far as it shows.

The one difference from a plain `python3 -I solution.py` that matters is recursion. CPython stops at a depth of
1000, but LeetCode's judge lets recursive solutions go far deeper: Reverse Linked List allows 5000 nodes and Maximum
Depth of Binary Tree 10^4, and recursive Python solutions to both are accepted, its own editorials' included. A
recursive DFS that passes there must not crash here, or the room grades the sandbox instead of their algorithm.

So the file runs through a one-line launcher that raises the limit and then runs it as `__main__`, and the launcher's
own frames are taken out of tracebacks, so errors read exactly as they would without it.
"""
import re
import sys

RECURSION_LIMIT = 100_000
LAUNCH = (f"import runpy, sys; sys.setrecursionlimit({RECURSION_LIMIT}); sys.argv = sys.argv[1:]; "
          "runpy.run_path(sys.argv[0], run_name='__main__')")


def command(path, python=None):
    """The argv that runs `path` like LeetCode would (isolated mode, standard library only)."""
    # -X utf8: -I ignores PYTHONIOENCODING, and Windows would otherwise print in its ANSI code page, so a "✓" in
    # their output would crash the run. LeetCode's judge is UTF-8.
    return [python or sys.executable, "-I", "-X", "utf8", "-c", LAUNCH, str(path)]


# The launcher's frames: `File "<string>", line 1, in <module>` and runpy's, each with the indented source and caret
# lines newer Pythons print under it.
_FRAME = re.compile(r'^  File "(?:<string>|<frozen runpy>|[^"]*runpy\.py)", line \d+, in ')


def clean(stderr):
    out, skipping = [], False
    for line in (stderr or "").splitlines(keepends=True):
        if _FRAME.match(line):
            skipping = True
            continue
        if skipping and line.startswith("    "):
            continue
        skipping = False
        # A file that doesn't parse: a plain run prints no "Traceback" header above the SyntaxError's location.
        if out and out[-1].startswith("Traceback (most recent call last)") and line.startswith("  File ") and ", in " not in line:
            out.pop()
        out.append(line)
    return "".join(out)
