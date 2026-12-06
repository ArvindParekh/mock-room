"""Count the sign choices that hit a target

id: dp-memo--target-sum
variant of: dp-memo
order: 380
patterns: dp-1d
needs: dp-1d
minutes: 5
problem: target-sum

shape: Same cached recursion, but an index alone no longer says where you are: two paths can reach index i with
different running totals, and they have different futures. So the state is the pair (i, total), dfs(i, total) counts
the sign choices for the rest that land on target, and the cache keys on both.

key lines:
- `def dfs(i, total)` under `@cache`: the cache stores one answer per (i, total) pair, so each pair is solved once.
  Negative totals are fine as keys.
- `if i == len(nums): return 1 if total == target else 0`: reaching the end only counts if the total landed on
  target. In word break the end was always a success; here it can be a miss.
- `return dfs(i + 1, total + nums[i]) + dfs(i + 1, total - nums[i])`: both signs, every time, added together.

mistakes:
- Pasting word break's base case, `if i == len(nums): return 1`, counts every way to place the signs (2 to the power
  n), hit or miss: [1], 2 returns 2 instead of 0. Check the total at the end.
- Caching on the index alone (a `memo[i]` dict, the way word break's state was one number) hands the first total's
  answer to every other total that reaches i: on [5, 1] with target 4 the answer for reaching index 1 with total 5
  is reused for total -5, so it returns 2 instead of 1. Put the total in the key.
- Keeping a set of reachable totals instead of a count per total: it says whether target is reachable, not in how
  many ways, so [0, 0, 1] with target 1 returns 1 instead of 4 (each 0 can take either sign).
"""
from functools import cache


# --- task ---
def find_target_sum_ways(nums: list[int], target: int) -> int:
    """Put a + or a - in front of every number in nums and add them all up. Return how many of these sign choices
    give exactly target. nums is non-empty, every value is >= 0, and target may be negative. Example:
    [1, 1, 1, 1, 1], 3 -> 5 (the - can go on any one of the five 1s)."""

    @cache
    def dfs(i, total):
        if i == len(nums):
            return 1 if total == target else 0
        return dfs(i + 1, total + nums[i]) + dfs(i + 1, total - nums[i])

    return dfs(0, 0)


if __name__ == "__main__":
    assert find_target_sum_ways([1, 1, 1, 1, 1], 3) == 5
    assert find_target_sum_ways([1], 1) == 1
    assert find_target_sum_ways([1], 2) == 0  # the end only counts when the total hits target
    assert find_target_sum_ways([0, 0, 1], 1) == 4  # +0 and -0 are different choices
    assert find_target_sum_ways([1, 2], -1) == 1
    assert find_target_sum_ways([1, 1], 0) == 2
    assert find_target_sum_ways([2, 3, 5], 0) == 2
    assert find_target_sum_ways([5, 1], 4) == 1  # the same index with different totals has different answers
    assert find_target_sum_ways([1] * 20, 0) == 184756
    assert find_target_sum_ways([1, 2, 3, 4, 5], 3) == 3
