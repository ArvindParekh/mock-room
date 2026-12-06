"""Count the longest increasing subsequences

id: dp-lis--count
variant of: dp-lis
order: 390
patterns: dp-lis
needs: dp-1d
minutes: 6
problem: number-of-longest-increasing-subsequence

shape: Same LIS[i] table, filled from the end, plus a second table: count[i] is how many longest runs start at i. When
a later j gives a longer run, i takes j's count; when it ties the best so far, j's count is added. The answer adds up
count[i] over every i whose LIS[i] is the overall longest.

key lines:
- `count = [1] * len(nums)`: a number on its own is one run of length 1.
- `if 1 + LIS[j] > LIS[i]: LIS[i] = 1 + LIS[j]; count[i] = count[j]`: a new best length, so the old count was for
  shorter runs and is thrown away. Every best run from i now goes through one of j's count[j] runs.
- `elif 1 + LIS[j] == LIS[i]: count[i] += count[j]`: another j that reaches the same best length adds its runs.
- The last loop sums count[i] where `LIS[i] == longest`: the longest runs can start at many different places.

mistakes:
- Pasting the base and returning `max(LIS)` gives the length, not how many runs have it: on [1, 3, 5, 4, 7] that's 4,
  but the answer is 2 (1 3 5 7 and 1 3 4 7).
- `count[i] += count[j]` on a longer run keeps the counts of the shorter ones too. A new best length resets the count
  to `count[j]`.
- `count[i] += 1` on a tie counts j once, but j may start several best runs: add `count[j]`.
- Returning the count at only one i (`count[LIS.index(longest)]`): on [2, 2, 2] every number is a longest run, so the
  answer is 3, not 1.
"""


# --- task ---
def find_number_of_lis(nums: list[int]) -> int:
    """Return how many strictly increasing subsequences of nums have the longest possible length (subsequences are
    told apart by the positions they use, so equal values at different positions are different subsequences). nums
    is non-empty. Example: [1, 3, 5, 4, 7] -> 2 (1 3 5 7 and 1 3 4 7)."""
    LIS = [1] * len(nums)
    count = [1] * len(nums)
    for i in range(len(nums) - 1, -1, -1):
        for j in range(i + 1, len(nums)):
            if nums[i] < nums[j]:
                if 1 + LIS[j] > LIS[i]:
                    LIS[i] = 1 + LIS[j]
                    count[i] = count[j]
                elif 1 + LIS[j] == LIS[i]:
                    count[i] += count[j]
    longest = max(LIS)
    res = 0
    for i in range(len(nums)):
        if LIS[i] == longest:
            res += count[i]
    return res


if __name__ == "__main__":
    assert find_number_of_lis([1, 3, 5, 4, 7]) == 2  # the length is 4: the count is 2
    assert find_number_of_lis([2, 2, 2, 2, 2]) == 5  # each number alone is a longest run
    assert find_number_of_lis([5]) == 1
    assert find_number_of_lis([1, 2, 3]) == 1
    assert find_number_of_lis([3, 2, 1]) == 3
    assert find_number_of_lis([1, 1, 2, 2]) == 4  # either 1 with either 2
    assert find_number_of_lis([1, 2, 4, 3, 5, 4, 7, 2]) == 3
    assert find_number_of_lis([1, 2, 1, 2, 1, 2]) == 6
    assert find_number_of_lis([1, 5, 2, 6, 3, 7]) == 3
