"""Count subarrays with prefix sums

id: prefix-sum-count
order: 40
patterns: prefix-sum
needs: two-sum-map
minutes: 4
problem: subarray-sum-equals-k

shape: The sum of a subarray is the running sum at its end minus the running sum just before its start. So at each
index, the subarrays ending here that sum to k are the earlier prefixes equal to `curSum - k`: count how many times
each prefix sum has appeared, the way two-sum remembers values.

key lines:
- `prefixSums = {0: 1}` records the empty prefix, so a subarray that starts at index 0 is counted.
- `res += prefixSums.get(curSum - k, 0)` adds every earlier prefix that would leave exactly k.
- `prefixSums[curSum] = 1 + prefixSums.get(curSum, 0)` comes after the lookup, so the current prefix is never paired
  with itself.

mistakes:
- Starting with `prefixSums = {}` misses every subarray that starts at index 0: `[3]` with k = 3 gives 0, not 1.
- Storing the current sum before the lookup pairs it with itself, which counts an empty subarray whenever k is 0:
  `[1, 2, 3]` with k = 0 gives 3, not 0.
- A sliding window doesn't work here. It assumes adding a value makes the sum bigger, and negatives break that:
  `[1, -1, 0]` with k = 0 has 3 subarrays.
- A set of prefix sums loses how many times each one appeared: `[0, 0, 0]` with k = 0 has 6 subarrays, not 3.
"""


# --- task ---
def subarray_sum(nums: list[int], k: int) -> int:
    """Count the contiguous, non-empty subarrays of nums whose values add up to k. nums is non-empty, and values may
    be negative or zero. Example: [1, 1, 1], k = 2 -> 2."""
    res = 0
    curSum = 0
    prefixSums = {0: 1}  # prefix sum -> how many prefixes have it

    for n in nums:
        curSum += n
        diff = curSum - k
        res += prefixSums.get(diff, 0)
        prefixSums[curSum] = 1 + prefixSums.get(curSum, 0)
    return res


if __name__ == "__main__":
    assert subarray_sum([1, 1, 1], 2) == 2
    assert subarray_sum([1, 2, 3], 3) == 2  # [1, 2] starts at index 0
    assert subarray_sum([3], 3) == 1
    assert subarray_sum([1], 0) == 0
    assert subarray_sum([1, 2, 3], 0) == 0  # no empty subarrays
    assert subarray_sum([0, 0, 0], 0) == 6  # the same prefix sum many times
    assert subarray_sum([1, -1, 0], 0) == 3  # negatives break a sliding window
    assert subarray_sum([-1, -1, 1], 0) == 1
    assert subarray_sum([3, 4, 7, 2, -3, 1, 4, 2], 7) == 4
