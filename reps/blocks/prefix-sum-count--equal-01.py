"""Longest balanced subarray with prefix sums

id: prefix-sum-count--equal-01
variant of: prefix-sum-count
order: 40
patterns: prefix-sum
needs: two-sum-map
minutes: 5
problem: contiguous-array

shape: Same running sum in a dict, with two changes. Count each 0 as -1, so a stretch with as many 0s as 1s is a
stretch that sums to 0. And you want the longest such stretch, not how many, so the dict remembers where each
prefix sum first appeared: two equal prefix sums enclose a balanced stretch, and the earliest one encloses the
longest.

key lines:
- `curSum -= 1` for a 0 turns "as many 0s as 1s" into "sums to 0".
- `firstIndex = {0: -1}` places the empty prefix one step before index 0, so a balanced stretch that starts at index 0
  has length `i - (-1)`.
- `res = max(res, i - firstIndex[curSum])` when the sum was seen before; otherwise `firstIndex[curSum] = i`. A sum
  is stored only the first time: a later copy would give a shorter stretch.

mistakes:
- Pasting the counting template returns how many balanced stretches there are, not the longest one: `[0, 1]` has
  one, and its length is 2.
- Adding each value as it is (`curSum += n`) makes a run of 0s look balanced: `[0, 0]` gives 2 instead of 0.
- Overwriting the index every time keeps the latest one, so stretches come out short: `[0, 1, 1, 0]` gives 2, not 4.
- Starting with `{}` instead of `{0: -1}` misses stretches that start at index 0: `[0, 1]` gives 0.
"""


# --- task ---
def find_max_length(nums: list[int]) -> int:
    """nums is non-empty and holds only 0s and 1s. Return the length of the longest contiguous subarray with as many
    0s as 1s, or 0 if there is none. Example: [0, 1, 0] -> 2."""
    res = 0
    curSum = 0  # 1s minus 0s so far
    firstIndex = {0: -1}  # prefix sum -> the first index where it appeared

    for i, n in enumerate(nums):
        if n == 1:
            curSum += 1
        else:
            curSum -= 1
        if curSum in firstIndex:
            res = max(res, i - firstIndex[curSum])
        else:
            firstIndex[curSum] = i
    return res


if __name__ == "__main__":
    assert find_max_length([0, 1]) == 2  # starts at index 0
    assert find_max_length([0, 1, 0]) == 2
    assert find_max_length([0]) == 0
    assert find_max_length([1, 1, 1]) == 0
    assert find_max_length([0, 0]) == 0  # a 0 counts as -1, not nothing
    assert find_max_length([0, 1, 1, 0]) == 4  # keep the first index of each sum
    assert find_max_length([0, 0, 1, 0, 0, 0, 1, 1]) == 6
    assert find_max_length([1, 0, 1, 1, 1, 0, 0]) == 6
