# Protocol: the 45 minutes, practiced

`map/notes/dsa-protocol.md` is the protocol; this folder makes its hardest habit a drill. `scripts/protocol.py`
schedules and grades it, the Mock Room's `#/protocol` page runs it, and the room's Opening and Testing drills use the
same files.

## An edge hunt: `edges/<id>.py`
You read a problem and write only tests: the asserts you'd run on any solution, before any code exists. They run
against the correct solution (each must pass: a wrong expectation is a wrong test) and against several almost-right
solutions, each of which passes the given example and breaks on one kind of edge. Whatever your tests don't catch is
named by its kind, and the kinds add up across hunts into your blind spots.

```
r"""Longest run under a limit                <- the title

id: longest-run                              <- the file name, without .py
order: 10                                    <- position in the set
minutes: 3                                   <- the target
problem: minimum-size-subarray-sum           <- optional: the bank problem it comes from
kinds: empty, single, zero-target, boundary  <- the kinds of edge this input calls for (scripts/protocol.py KINDS)
example: longest_run([2, 1, 3, 1], 4) == 2   <- the given example: your first test, and every mutant passes it

prompt:                                      <- the problem as you read it (laid out as written; keep it last)
You get a list of ...
"""


# --- reference ---                           <- the correct solution (its first def is the name your tests call)
def longest_run(amounts: list[int], limit: int) -> int:
    ...


# --- mutants ---                             <- the almost-right solutions, one def each
def starts_with_first(amounts, limit):
    """empty: it reads amounts[0] before checking there is one, so an empty list raises IndexError."""
    ...

def _ok(amounts, limit):                      <- a name starting with _ is a helper the mutants share
    ...


if __name__ == "__main__":                    <- the model test list, shown to you after a hunt
    assert longest_run([], 4) == 0  # empty   <- every test ends with its kind
```

The rules, all checked by `python3 scripts/protocol.py check protocol/edges/<id>.py`:
- the reference passes every test in the suite, and the example;
- every mutant passes the example (so the example alone never catches it) and fails at least one suite test of its
  own kind (its docstring starts `<kind>: `);
- every kind in `kinds:` has a test, every test has a kind, and there are at least 4 mutants.

Mutants should be the mistakes people make: an off-by-one, a wrong starting value, `<` for `<=`, reading `xs[0]`
before checking there is one, a loop that never measures its last window. A special case like `if len(xs) == 1:
return 1` is the last resort, for a kind no natural bug isolates.
