"""Longest increasing subsequence

id: dp-lis
order: 390
patterns: dp-lis
needs: dp-1d
minutes: 4
problem: longest-increasing-subsequence

shape: Let LIS[i] be the longest increasing subsequence that starts at index i: from i it can step to any later,
bigger number j, so LIS[i] is 1 plus the best LIS[j] among those (or 1 if there are none). The best subsequence can
start anywhere, so the answer is the biggest LIS[i].

key lines:
- `LIS = [1] * len(nums)`: every number on its own is an increasing subsequence of length 1.
- `for i in range(len(nums) - 1, -1, -1)` walks from the end, so every `LIS[j]` with j > i is final before you read
  it.
- `if nums[i] < nums[j]: LIS[i] = max(LIS[i], 1 + LIS[j])` is the recurrence: start at i, then continue with the
  best run that starts at a later, bigger number.
- There is an O(n log n) version (patience sorting with `bisect`). Know that it exists, and write this O(n^2) one
  first.

mistakes:
- Giving up after five minutes is common here: the definition is the whole trick. LIS[i] means the best run
  that starts exactly at i (or, going forwards, ends exactly at i), so the answer is `max(LIS)`, not `LIS[0]` or
  `LIS[-1]`: on [3, 1, 2, 0] the best run, 1 then 2, neither starts at the first number nor ends at the last.
- `nums[i] <= nums[j]` counts equal numbers as increasing. The subsequence must be strictly increasing, so
  [7, 7, 7] is 1, not 3. Use `<`.
"""


# --- task ---
def length_of_lis(nums: list[int]) -> int:
    """Return the length of the longest strictly increasing subsequence of nums (numbers kept in their original
    order, others may be skipped). nums is non-empty. Example: [10, 9, 2, 5, 3, 7, 101, 18] -> 4 (2, 3, 7, 101)."""
    LIS = [1] * len(nums)
    for i in range(len(nums) - 1, -1, -1):
        for j in range(i + 1, len(nums)):
            if nums[i] < nums[j]:
                LIS[i] = max(LIS[i], 1 + LIS[j])
    return max(LIS)


if __name__ == "__main__":
    assert length_of_lis([10, 9, 2, 5, 3, 7, 101, 18]) == 4
    assert length_of_lis([0, 1, 0, 3, 2, 3]) == 4
    assert length_of_lis([7, 7, 7, 7, 7, 7, 7]) == 1  # equal numbers don't count as increasing
    assert length_of_lis([1, 2, 2, 3]) == 3
    assert length_of_lis([5]) == 1
    assert length_of_lis([1, 2, 3, 4]) == 4
    assert length_of_lis([4, 3, 2, 1]) == 1
    assert length_of_lis([3, 1, 2, 0]) == 2  # the best run starts after index 0 and ends before the last index
    assert length_of_lis([-2, -1, -5, 0]) == 3
    assert length_of_lis([1, 3, 6, 7, 9, 4, 10, 5, 6]) == 6
