"""Backtrack permutations when the numbers repeat

id: permutations--duplicates
variant of: permutations
order: 280
patterns: backtracking
needs: subsets
minutes: 6
problem: permutations-ii

shape: Same choose, recurse, unchoose, but a `used` set of values can't hold a value that appears twice, and
trying each copy at the same position builds the same ordering twice. Count each value instead, and at each
position try each distinct value once, if it has copies left.

key lines:
- `count[n] = count.get(n, 0) + 1` for every number: how many copies of each value are still free.
- `for n in count:` loops over distinct values, so a position never gets the same value twice; that is what keeps
  every ordering unique.
- `count[n] -= 1`, `perm.append(n)`, `dfs()`, then `perm.pop()`, `count[n] += 1`: the undo mirrors the choice, with
  a count where the base had a set.

mistakes:
- Pasting the base with `used` as a set of values lets each value be placed only once, so the second 1 in
  [1, 1, 2] is never placed and no ordering reaches full length: the answer is []. Count the copies.
- Marking positions as used instead (a set of indexes) places every value, but builds each ordering once per way
  of swapping equal copies: [1, 1, 2] returns 6 lists instead of 3.
- `for n in nums:` with the count check tries the same value twice at one position whenever it repeats in nums, so
  orderings come out twice. Loop over the distinct values in `count`.
- Forgetting `count[n] += 1` after the recursion leaves the copy spent, so only the first ordering is built.
"""


# --- task ---
def permute_unique(nums: list[int]) -> list[list[int]]:
    """nums may hold duplicates and is non-empty. Return every distinct ordering of nums, each once, in any order.
    Example: [1, 1, 2] gives [[1, 1, 2], [1, 2, 1], [2, 1, 1]]."""
    res = []
    perm = []
    count = {}
    for n in nums:
        count[n] = count.get(n, 0) + 1

    def dfs():
        if len(perm) == len(nums):
            res.append(perm.copy())
            return
        for n in count:
            if count[n] > 0:
                count[n] -= 1
                perm.append(n)
                dfs()
                perm.pop()
                count[n] += 1

    dfs()
    return res


if __name__ == "__main__":
    assert sorted(permute_unique([1, 1, 2])) == [[1, 1, 2], [1, 2, 1], [2, 1, 1]]
    assert sorted(permute_unique([1, 2, 3])) == [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]
    assert permute_unique([1]) == [[1]]
    assert permute_unique([2, 2]) == [[2, 2]]
    assert permute_unique([1, 1, 1]) == [[1, 1, 1]]
    assert len(permute_unique([1, 1, 2, 2])) == 6
    assert len(permute_unique([1, 1, 2, 2, 3])) == 30  # 5! / (2! * 2!)
    assert sorted(permute_unique([-1, 0, -1])) == [[-1, -1, 0], [-1, 0, -1], [0, -1, -1]]
