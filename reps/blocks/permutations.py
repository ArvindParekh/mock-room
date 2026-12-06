"""Backtrack through choose, recurse, unchoose

id: permutations
order: 280
patterns: backtracking
needs: subsets
minutes: 4
problem: permutations

shape: Fill the positions one by one. For each position try every number not used yet: choose it, fill the rest,
then unchoose it so the next number can take this position. A full-length `perm` is one answer.

key lines:
- `if n in used: continue` skips numbers already placed. A set gives an O(1) check, and storing values works because
  the numbers are distinct.
- `used.add(n)`, `perm.append(n)`, `dfs()`, then `perm.pop()`, `used.remove(n)`: the undo mirrors the choice.
- `res.append(perm.copy())` when `len(perm) == len(nums)`.

mistakes:
- Forgetting to unchoose after `dfs()` leaves the number in `perm` and in `used`, so the loop can't try anything
  else at this position and you get one permutation instead of n!. Undo both: `perm.pop()` and `used.remove(n)`.
- `res.append(perm)` stores the same list object every time, and it's empty when the search ends. Append
  `perm.copy()`.
"""


# --- task ---
def permute(nums: list[int]) -> list[list[int]]:
    """Return every ordering of nums, each once, in any order. The numbers are distinct and nums is non-empty.
    Example: [1, 2] gives [[1, 2], [2, 1]]."""
    res = []
    perm = []
    used = set()

    def dfs():
        if len(perm) == len(nums):
            res.append(perm.copy())
            return
        for n in nums:
            if n in used:
                continue
            used.add(n)
            perm.append(n)
            dfs()
            perm.pop()
            used.remove(n)

    dfs()
    return res


if __name__ == "__main__":
    assert sorted(permute([1, 2, 3])) == [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]
    assert sorted(permute([0, 1])) == [[0, 1], [1, 0]]
    assert permute([1]) == [[1]]
    assert sorted(permute([-1, 5])) == [[-1, 5], [5, -1]]
    assert len(permute([1, 2, 3, 4])) == 24  # n! orderings
    assert len(set(map(tuple, permute([1, 2, 3, 4])))) == 24  # no ordering twice
    assert sorted(map(sorted, permute([4, 3, 2, 1]))) == [[1, 2, 3, 4]] * 24  # each uses every number once
