"""Backtrack through include or skip

id: subsets
order: 260
patterns: backtracking
needs: tree-depth
minutes: 4
problem: subsets

shape: Decide one number at a time: either it's in the subset or it isn't. `dfs(i)` makes the choice for `nums[i]`
both ways, and when every number has been decided (`i == len(nums)`), the current subset is one answer.

key lines:
- `res.append(subset.copy())` at `i == len(nums)`: `subset` keeps changing, so store a snapshot of it.
- `subset.append(nums[i])`, `dfs(i + 1)`, then `subset.pop()`, `dfs(i + 1)`: include it, explore, undo, and explore
  again without it.
- One shared `subset` list for the whole search, changed and undone in place, instead of a new list per call.

mistakes:
- `res.append(subset)` stores the same list object every time. It's empty after the last pop, so every answer
  comes back as `[]`. Append `subset.copy()`.
- Forgetting `subset.pop()` after the include branch leaves `nums[i]` in the list during the skip branch, so the
  "without it" subsets still contain it and the list keeps growing.
"""


# --- task ---
def subsets(nums: list[int]) -> list[list[int]]:
    """Return every subset of nums (the empty one and nums itself included), each once, in any order. The numbers
    are distinct and nums is non-empty. Example: [1, 2] gives [[], [1], [2], [1, 2]]."""
    res = []
    subset = []

    def dfs(i):
        if i == len(nums):
            res.append(subset.copy())
            return
        subset.append(nums[i])
        dfs(i + 1)
        subset.pop()
        dfs(i + 1)

    dfs(0)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, subsets([1, 2, 3]))) == [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]
    assert sorted(map(sorted, subsets([0]))) == [[], [0]]
    assert sorted(map(sorted, subsets([1, 2]))) == [[], [1], [1, 2], [2]]
    assert sorted(map(sorted, subsets([-1, 5]))) == [[], [-1], [-1, 5], [5]]
    assert sorted(map(sorted, subsets([3, 1]))) == [[], [1], [1, 3], [3]]
    assert len(subsets([1, 2, 3, 4, 5])) == 32  # 2 ** n subsets
    assert len(set(map(tuple, map(sorted, subsets([1, 2, 3, 4]))))) == 16  # no subset twice
    assert [] in subsets([4, 7])  # the empty subset counts
