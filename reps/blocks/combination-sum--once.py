"""Backtrack to a target using each number once

id: combination-sum--once
variant of: combination-sum
order: 270
patterns: backtracking
needs: subsets
minutes: 6
problem: combination-sum-ii

shape: Same take-or-move-on search with a running total, with two changes: a taken number can't be taken again, so
the take branch moves to `i + 1`, and the candidates may repeat, so (as in subsets with duplicates) sort them and
let the skip branch jump past every copy of the number it skips.

key lines:
- `candidates.sort()` first, so the copies of a number sit together.
- `dfs(i + 1, cur, total + candidates[i])`: the take branch moves on, where the base stayed at `i`.
- `while i + 1 < len(candidates) and candidates[i] == candidates[i + 1]: i += 1`, then `dfs(i + 1, cur, total)`:
  skipping a number means skipping all its copies, or the same combination is built from different copies.

mistakes:
- Pasting the base keeps the take branch at `i`, so one number is used again and again: [2] with target 4 gives
  [[2, 2]] instead of []. Take it and move to `i + 1`.
- Moving to `i + 1` without skipping the copies builds a combination once per choice of copy: [1, 1, 2] with target
  3 returns [1, 2] twice. Skip every copy on the skip branch.
- Skipping copies without sorting first misses copies that aren't adjacent, so [10, 1, 2, 7, 6, 1, 5] still repeats
  [1, 7]. Sort first.
"""


# --- task ---
def combination_sum2(candidates: list[int], target: int) -> list[list[int]]:
    """Return every combination of candidates that adds up to target, where each position in candidates is used at
    most once. candidates may hold duplicates, but list each combination once, in any order: two are the same if
    they use the same numbers the same number of times. The candidates and target are positive. Example:
    [10, 1, 2, 7, 6, 1, 5], 8 gives [[1, 1, 6], [1, 2, 5], [1, 7], [2, 6]]."""
    candidates.sort()
    res = []

    def dfs(i, cur, total):
        if total == target:
            res.append(cur.copy())
            return
        if i >= len(candidates) or total > target:
            return
        cur.append(candidates[i])
        dfs(i + 1, cur, total + candidates[i])
        cur.pop()
        while i + 1 < len(candidates) and candidates[i] == candidates[i + 1]:
            i += 1
        dfs(i + 1, cur, total)

    dfs(0, [], 0)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, combination_sum2([10, 1, 2, 7, 6, 1, 5], 8))) == [[1, 1, 6], [1, 2, 5], [1, 7], [2, 6]]
    assert sorted(map(sorted, combination_sum2([2, 5, 2, 1, 2], 5))) == [[1, 2, 2], [5]]
    assert combination_sum2([2], 4) == []  # 2 can't be used twice
    assert combination_sum2([1], 1) == [[1]]
    assert combination_sum2([1, 1, 1, 1], 2) == [[1, 1]]
    assert sorted(map(sorted, combination_sum2([3, 1, 3, 5, 1, 1], 8))) == [[1, 1, 1, 5], [1, 1, 3, 3], [3, 5]]
    assert sorted(map(sorted, combination_sum2([2, 3, 6, 7], 7))) == [[7]]  # [2, 2, 3] would reuse 2
    assert combination_sum2([1] * 20, 3) == [[1, 1, 1]]  # twenty copies, one combination
