"""Largest sum of a subarray in a circle

id: kadane--circular
variant of: kadane
order: 420
patterns: kadane
needs:
minutes: 5
problem: maximum-sum-circular-subarray

shape: Same walk, but the array is a circle, so the best run may wrap from the end back to the start. A wrapping run
is everything except one ordinary run in the middle, and it's biggest when that left-out run has the smallest sum.
So run Kadane twice in one pass, for the biggest and for the smallest run, and the answer is the better of
`max_sub` and `total - min_sub`.

key lines:
- `cur_max = max(cur_max + n, n)` is the base's reset and add in one line: extend the run, or start over at n.
  `cur_min = min(cur_min + n, n)` is the same walk for the smallest sum.
- `total - min_sub` is the best wrapping run: the whole circle minus the worst stretch.
- `if max_sub < 0: return max_sub`: when every number is negative the smallest run is the whole array, and
  `total - min_sub` is 0, the sum of no numbers at all, which isn't allowed.

mistakes:
- Pasting Kadane unchanged never wraps: on [5, -3, 5] it returns 7, but the run 5, 5 across the end is 10.
- Forgetting the all-negative case returns 0 for [-3, -2, -3]: that's the empty run left after removing everything.
  The answer is -2.
- Running Kadane on `nums + nums` lets a run use a number twice: on [5, -3, 5] it finds 5 - 3 + 5 + 5 - 3 + 5 = 14,
  longer than the circle itself.
"""


# --- task ---
def max_subarray_sum_circular(nums: list[int]) -> int:
    """nums is a circle: after its last number comes its first again. Return the largest sum of any non-empty run of
    consecutive numbers around the circle, using each position at most once. nums is non-empty and may be all
    negative. Example: [5, -3, 5] -> 10 (the 5 at the end, then the 5 at the start)."""
    max_sub, min_sub = nums[0], nums[0]
    cur_max, cur_min = 0, 0
    total = 0
    for n in nums:
        cur_max = max(cur_max + n, n)
        cur_min = min(cur_min + n, n)
        total += n
        max_sub = max(max_sub, cur_max)
        min_sub = min(min_sub, cur_min)
    if max_sub < 0:
        return max_sub
    return max(max_sub, total - min_sub)


if __name__ == "__main__":
    assert max_subarray_sum_circular([1, -2, 3, -2]) == 3
    assert max_subarray_sum_circular([5, -3, 5]) == 10  # wraps around the end
    assert max_subarray_sum_circular([-3, -2, -3]) == -2  # all negative: total - min_sub would say 0
    assert max_subarray_sum_circular([3]) == 3
    assert max_subarray_sum_circular([-5]) == -5
    assert max_subarray_sum_circular([2, -1, -1, 2]) == 4
    assert max_subarray_sum_circular([1, 2, 3]) == 6
    assert max_subarray_sum_circular([-2, 4, -5, 4, -5, 9, 4]) == 15
    assert max_subarray_sum_circular([0, -1, 0]) == 0
