"""Largest subset where every pair divides

id: dp-lis--divisible
variant of: dp-lis
order: 390
patterns: dp-lis
needs: dp-1d
minutes: 6
problem: largest-divisible-subset

shape: Same LIS table read from the end, bent two ways: "divides" takes the place of "<", and each slot keeps the
chain itself, not its length, because the answer is the numbers. Sort first: then a chain where each number divides
the next has every pair dividing (if a divides b and b divides c, a divides c), so it's an LIS with a new rule.

key lines:
- `nums = sorted(nums)`: the smaller of any pair comes first, so "nums[i] divides a later nums[j]" is the only check
  needed, the way the base only checked `nums[i] < nums[j]`.
- `dp = [[n] for n in nums]`: every number alone is a chain, as `LIS = [1] * len(nums)` said in the base.
- `if nums[j] % nums[i] == 0 and 1 + len(dp[j]) > len(dp[i]): dp[i] = [nums[i]] + dp[j]`: the base's
  `max(LIS[i], 1 + LIS[j])`, written out so it keeps the chain. `[nums[i]] + dp[j]` builds a new list.
- `return max(dp, key=len)`: the best chain can start anywhere, like `max(LIS)`.

mistakes:
- Pasting the base's `nums[i] < nums[j]` builds increasing chains, not dividing ones: on [1, 2, 3] it returns
  [1, 2, 3], but 2 and 3 don't divide. Test `nums[j] % nums[i] == 0`.
- Skipping the sort: a smaller divisor that comes later in the list is never chained. On [3, 4, 16, 8] it finds
  [4, 16] instead of [4, 8, 16].
- `dp[i] = dp[j]` followed by `dp[i].insert(0, nums[i])` puts nums[i] into dp[j] as well, because both names now
  point at one list, and the chains corrupt each other. Build a new list with `[nums[i]] + dp[j]`.
"""


# --- task ---
def largest_divisible_subset(nums: list[int]) -> list[int]:
    """nums holds distinct positive integers. Return the largest subset in which, for every pair, the bigger number
    is a multiple of the smaller one, in any order. If several subsets tie, return any of them. Example:
    [1, 2, 4, 8] -> [1, 2, 4, 8]; [1, 2, 3] -> [1, 2] or [1, 3]."""
    nums = sorted(nums)
    dp = [[n] for n in nums]
    for i in range(len(nums) - 1, -1, -1):
        for j in range(i + 1, len(nums)):
            if nums[j] % nums[i] == 0 and 1 + len(dp[j]) > len(dp[i]):
                dp[i] = [nums[i]] + dp[j]
    return max(dp, key=len)


if __name__ == "__main__":
    assert sorted(largest_divisible_subset([1, 2, 3])) in ([1, 2], [1, 3])  # 2 and 3 don't divide
    assert sorted(largest_divisible_subset([1, 2, 4, 8])) == [1, 2, 4, 8]
    assert largest_divisible_subset([7]) == [7]
    assert sorted(largest_divisible_subset([4, 8, 10, 240])) == [4, 8, 240]
    assert sorted(largest_divisible_subset([3, 4, 16, 8])) == [4, 8, 16]  # the input isn't sorted
    assert len(largest_divisible_subset([2, 3, 5, 7])) == 1
    assert sorted(largest_divisible_subset([1, 2, 4, 3, 9, 27, 81])) == [1, 3, 9, 27, 81]
    assert sorted(largest_divisible_subset([5, 9, 18, 54, 108, 540, 90, 180, 360, 720])) == [9, 18, 90, 180, 360, 720]
