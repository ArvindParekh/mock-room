"""Largest sum of a subarray (Kadane)

id: kadane
order: 420
patterns: kadane
needs:
minutes: 2
problem: maximum-subarray

shape: Every subarray ends somewhere, so walk left to right keeping the best sum of a subarray that ends here, and
the answer is the biggest of those. A running sum that has gone negative can only make whatever comes next smaller,
so drop it and start again from the current number.

key lines:
- `if cur_sum < 0: cur_sum = 0` comes before `cur_sum += n`: a negative run in front of n makes any subarray that
  includes it smaller, so n starts a new run instead.
- `max_sub = nums[0]` starts the answer at a real subarray, the first number, so an all-negative array returns its
  biggest number.
- `max_sub = max(max_sub, cur_sum)` after every add, because the best subarray can end anywhere, not only at the
  last index.

mistakes:
- Trying every pair of ends, or tracking where the subarray starts: you never need either. The running sum and the
  best so far are the whole state.
- `max_sub = 0` instead of `nums[0]`: an all-negative array like [-3, -1, -2] returns 0, but the subarray can't be
  empty, so the answer is -1.
- Resetting on a negative number (`if n < 0`) instead of a negative running sum: on [5, -1, 5] the -1 is worth
  crossing, and the answer is 9, not 5.
- Resetting after the add and before the max (`cur_sum += n`, then the reset, then `max`) lets the reset 0 count as
  an answer, so [-1] returns 0. Reset first, then add, then take the max.
"""


# --- task ---
def max_sub_array(nums: list[int]) -> int:
    """Return the largest sum of any non-empty run of consecutive numbers in nums. nums is non-empty and may be all
    negative. Example: [-2, 1, -3, 4, -1, 2, 1, -5, 4] -> 6 (4, -1, 2, 1)."""
    max_sub = nums[0]
    cur_sum = 0
    for n in nums:
        if cur_sum < 0:
            cur_sum = 0
        cur_sum += n
        max_sub = max(max_sub, cur_sum)
    return max_sub


if __name__ == "__main__":
    assert max_sub_array([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert max_sub_array([1]) == 1
    assert max_sub_array([5, 4, -1, 7, 8]) == 23
    assert max_sub_array([-3, -1, -2]) == -1  # all negative: the answer is one number, not 0
    assert max_sub_array([-5]) == -5
    assert max_sub_array([5, -1, 5]) == 9  # crossing a negative number pays off
    assert max_sub_array([2, -5, 3]) == 3  # the best run starts after a dropped prefix
    assert max_sub_array([-1, 2, -1, 2, -1]) == 3
    assert max_sub_array([0, 0, 0]) == 0
