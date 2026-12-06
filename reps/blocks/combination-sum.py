"""Backtrack with reuse and a running total

id: combination-sum
order: 270
patterns: backtracking
needs: subsets
minutes: 5
problem: combination-sum

shape: Like subsets, but a number may be picked again. At index `i`, either take `candidates[i]` and stay at `i`
(so it can be taken again), or move past it for good with `i + 1`. Stop when the total hits the target or goes over.

key lines:
- `if total == target:` record `cur.copy()`; `if i >= len(candidates) or total > target: return`.
- `dfs(i, cur, total + candidates[i])` stays at `i` to allow reuse; `dfs(i + 1, cur, total)` after `cur.pop()`
  skips this candidate from now on.
- Never going back to an earlier index is what makes each combination come out in one order only.

mistakes:
- Trying every candidate from index 0 at each step builds the same combination in different orders, like [2, 3]
  and [3, 2]. Keep the index: take `candidates[i]` again or move to `i + 1`, never back.
- Without `total > target` as a stop, the take branch adds `candidates[i]` forever and the recursion never ends.
  With positive candidates, once the total is over the target no path can come back down.
- `res.append(cur)` stores the one shared list, which is empty when the search ends. Append `cur.copy()`.
"""


# --- task ---
def combination_sum(candidates: list[int], target: int) -> list[list[int]]:
    """Return every combination of candidates that adds up to target, where a number may be used any number of
    times. Two combinations are the same if they use the same numbers the same number of times, so list each once,
    in any order. The candidates are distinct and positive. Example: [2, 3, 6, 7], 7 gives [[2, 2, 3], [7]]."""
    res = []

    def dfs(i, cur, total):
        if total == target:
            res.append(cur.copy())
            return
        if i >= len(candidates) or total > target:
            return
        cur.append(candidates[i])
        dfs(i, cur, total + candidates[i])
        cur.pop()
        dfs(i + 1, cur, total)

    dfs(0, [], 0)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, combination_sum([2, 3, 6, 7], 7))) == [[2, 2, 3], [7]]
    assert sorted(map(sorted, combination_sum([2, 3, 5], 8))) == [[2, 2, 2, 2], [2, 3, 3], [3, 5]]
    assert combination_sum([2], 1) == []  # nothing adds up
    assert combination_sum([1], 1) == [[1]]
    assert combination_sum([1], 3) == [[1, 1, 1]]  # one number used three times
    assert sorted(map(sorted, combination_sum([3, 2], 5))) == [[2, 3]]  # [2, 3] and [3, 2] are one combination
    assert sorted(map(sorted, combination_sum([7, 3, 2], 18))) == [
        [2, 2, 2, 2, 2, 2, 2, 2, 2], [2, 2, 2, 2, 2, 2, 3, 3], [2, 2, 2, 2, 3, 7], [2, 2, 2, 3, 3, 3, 3],
        [2, 2, 7, 7], [2, 3, 3, 3, 7], [3, 3, 3, 3, 3, 3]]
    assert len(combination_sum([2, 3, 5, 7], 15)) == 10
