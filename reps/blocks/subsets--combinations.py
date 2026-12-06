"""Backtrack subsets of exactly k numbers

id: subsets--combinations
variant of: subsets
order: 260
patterns: backtracking
needs: tree-depth
minutes: 4
problem: combinations

shape: Same include-or-skip over the numbers 1 to n, but only subsets of size k count. So the record happens as
soon as the subset is full, not when every number has been decided, and a branch that runs out of numbers before
it's full records nothing.

key lines:
- `if len(comb) == k: res.append(comb.copy()); return` comes first: a full subset is an answer even if numbers are
  left undecided, and nothing more may be added to it.
- `if i > n: return` comes second: out of numbers and not full, so this branch is a dead end.
- `comb.append(i)`, `dfs(i + 1)`, `comb.pop()`, `dfs(i + 1)`: the base's two choices, over the numbers 1 to n.

mistakes:
- Pasting the base records at the end of the numbers, `if i > n:`, so every subset comes back, of every size: n = 3,
  k = 1 gives 8 lists instead of 3. Record when `len(comb) == k`.
- Checking `i > n` before the size test loses the combinations completed by the last number: with n = 1, k = 1,
  [1] is full only after `i` has moved past 1, and the out-of-numbers check returns first. Test the size first.
- Recording a full `comb` without returning keeps the search going: its skip branches reach the same full list
  again and record it twice. Return right after recording.
"""


# --- task ---
def combine(n: int, k: int) -> list[list[int]]:
    """Return every way to choose k different numbers from 1 to n, each choice once, in any order (1 <= k <= n).
    Example: n = 4, k = 2 gives [[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]."""
    res = []
    comb = []

    def dfs(i):
        if len(comb) == k:
            res.append(comb.copy())
            return
        if i > n:
            return
        comb.append(i)
        dfs(i + 1)
        comb.pop()
        dfs(i + 1)

    dfs(1)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, combine(4, 2))) == [[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]
    assert combine(1, 1) == [[1]]  # completed by the last number
    assert sorted(map(sorted, combine(3, 3))) == [[1, 2, 3]]
    assert sorted(map(sorted, combine(3, 1))) == [[1], [2], [3]]
    assert len(combine(5, 3)) == 10
    assert len(combine(6, 3)) == 20
    assert sorted(map(len, combine(5, 2))) == [2] * 10  # every choice has exactly k numbers
    assert len(set(map(tuple, map(sorted, combine(6, 2))))) == 15  # and none comes twice
