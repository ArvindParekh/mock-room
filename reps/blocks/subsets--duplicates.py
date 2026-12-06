"""Backtrack subsets when the numbers repeat

id: subsets--duplicates
variant of: subsets
order: 260
patterns: backtracking
needs: tree-depth
minutes: 5
problem: subsets-ii

shape: Same include-or-skip choice, but equal numbers would build the same subset more than once. Sort so equal
numbers sit together; then, when you skip a number, skip every copy of it too, because "skip the first 2, take the
second" builds the same subset as "take the first 2, skip the second".

key lines:
- `nums.sort()` before the search puts the copies next to each other, so one loop can step over all of them.
- The include branch is the base's: `subset.append(nums[i])`, `dfs(i + 1)`, `subset.pop()`.
- `while i + 1 < len(nums) and nums[i] == nums[i + 1]: i += 1`, then `dfs(i + 1)`: the skip branch jumps past
  every copy, so the subsets without this number are built once.

mistakes:
- Pasting the base gives every subset once per way of picking the copies: [1, 2, 2] returns [1, 2] twice and [2]
  twice. Skip all the copies on the skip branch.
- Skipping copies without sorting first only works when the copies happen to be adjacent: [2, 1, 2] still repeats
  subsets. Sort before the search.
- Putting the skip loop before the include branch means a number's copies can never be taken together, so [2, 2]
  and [1, 2, 2] go missing. Include first, skip the copies only for the "without it" branch.
"""


# --- task ---
def subsets_with_dup(nums: list[int]) -> list[list[int]]:
    """nums may hold duplicates and is non-empty. Return every distinct subset (the empty one and nums itself
    included), each once, in any order; two subsets are the same if they hold the same numbers the same number of
    times. Example: [1, 2, 2] gives [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]."""
    res = []
    subset = []
    nums.sort()

    def dfs(i):
        if i == len(nums):
            res.append(subset.copy())
            return
        subset.append(nums[i])
        dfs(i + 1)
        subset.pop()
        while i + 1 < len(nums) and nums[i] == nums[i + 1]:
            i += 1
        dfs(i + 1)

    dfs(0)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, subsets_with_dup([1, 2, 2]))) == [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]
    assert sorted(map(sorted, subsets_with_dup([0]))) == [[], [0]]
    assert sorted(map(sorted, subsets_with_dup([2, 2]))) == [[], [2], [2, 2]]
    assert sorted(map(sorted, subsets_with_dup([2, 1, 2]))) == [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]  # unsorted
    assert sorted(map(sorted, subsets_with_dup([1, 1, 1]))) == [[], [1], [1, 1], [1, 1, 1]]
    assert len(subsets_with_dup([1, 2, 3])) == 8  # no duplicates: same as subsets
    assert len(subsets_with_dup([4, 4, 4, 1, 4])) == 10  # 0 to 4 fours, with or without the 1
    assert sorted(map(sorted, subsets_with_dup([-1, -1, 0]))) == [[], [-1], [-1, -1], [-1, -1, 0], [-1, 0], [0]]
