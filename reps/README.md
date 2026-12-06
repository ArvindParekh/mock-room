# Reps: the files

`python/` drills one Python tool per file (1 to 2 minutes); `blocks/` one interview pattern's core template per file
(2 to 7 minutes). `scripts/reps.py` schedules them and the Mock Room's `#/reps` runs them; why they exist is in
`research/reps/README.md`.

## A rep file
```
"""Flood fill a grid                       <- the title

id: grid-dfs                               <- the file name, without .py
order: 290                                 <- roadmap position within its deck
patterns: grid-dfs, matrix                 <- blocks: pattern ids from research/practice/patterns.tsv
needs: tree-depth                          <- reps to learn first (may be empty)
minutes: 5                                 <- target time from a blank signature, once fluent
problem: number-of-islands                 <- blocks: the LeetCode problem it comes from
why here: ...                              <- Python reps: one sentence on why this tool matters, often a common slip
twin of: grid-dfs                          <- optional: the same problem done the other way (BFS for a DFS rep);
                                              its own rep and clock, served right after the one it twins
written for: <round folder name>           <- optional, set by the Mock Room's coach on a rep it wrote for one
                                              round's mistake (mockroom/coach.py), after this file passed reps/check.py

shape: the idea in a sentence or two

key lines:
- `the line` and why it's there

mistakes:
- the mistake, what happens, the fix
"""
from collections import deque              <- imports (they go in your starter too)


# --- given ---                            <- optional: code you get as is (ListNode, build_tree)
...


# --- task ---                             <- the reference: each def/class with a docstring, which is the task
def num_islands(grid: list[list[str]]) -> int:
    """What to return, the input's shape, its guarantees."""
    ...


if __name__ == "__main__":
    assert num_islands([["1"]]) == 1       <- each assert is one test, run on your code by mockroom/judge_harness.py
```
A rep in a one-off set (`reps/sets/<id>/`, see `scripts/sets.py`) also has:
```
mutants:                                   <- each one a mistake planted in the reference: `old` => `new` (\n for a
- `start <= out[-1][1]` => `start < out[-1][1]`    newline); `sets.py check` fails unless a test catches it
prompt:                                    <- last: the problem statement as you read it beside the editor. Kept as
You get a list of intervals...                written: paragraphs, "- " lists, examples indented four spaces
    merge([[1, 4], [4, 5]])  -> [[1, 5]]
```
Its task docstring can then be one line ("... The task is on the left."), so the editor stays clean.

Only the field names above start a field. Your starter is the imports, the given code, and every task signature with
its docstring and an empty body. Tests may use only builtins and the names the starter defines, and none may pass on
the empty starter (`assert f(x) is False`, not `assert not f(x)`).

## Checking one
```bash
python3 reps/check.py reps/blocks/grid-dfs.py [mutant.py ...]
```
It prints the starter and runs the tests on the reference (all must pass), on the empty starter (almost none may),
and on each mutant: a copy of the file with one listed mistake planted in the reference, which must fail a test.
Every file here was written that way, with a mutant for each logic mistake in its notes.
