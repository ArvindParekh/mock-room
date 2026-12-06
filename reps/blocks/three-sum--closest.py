"""Closest triplet sum

id: three-sum--closest
variant of: three-sum
order: 60
patterns: two-pointers
needs: two-pointers
minutes: 6
problem: 3sum-closest

shape: Same sort, fix one, two pointers, but there may be no exact hit. Every sum you meet is a candidate: keep the
one nearest the target, and steer the pointers toward the target instead of toward 0. Duplicates don't need
skipping, because the answer is a single number.

key lines:
- `res = nums[0] + nums[1] + nums[2]` starts from a real sum, so there is always something to beat.
- `if abs(threeSum - target) < abs(res - target): res = threeSum` checks each sum the moment you see it, before
  the pointers move.
- `if threeSum > target: r -= 1` compares with target, not 0, and an exact hit can `return threeSum` at once.

mistakes:
- Pasting three-sum's `if a > 0: break` keeps a rule that only holds for a target of 0: on `[1, 2, 3, 4]` with
  target 10 the loop stops at once, but 2 + 3 + 4 = 9 is the answer.
- Starting with `res = 0` may return a sum no three values make: on `[5, 5, 5]` with target 0, 0 looks closer than
  15 and is returned.
- Comparing `threeSum - target` without `abs` keeps the smallest sum, not the nearest: `[-1, 2, 1, -4]` with
  target 1 gives -4 instead of 2.
"""


# --- task ---
def three_sum_closest(nums: list[int], target: int) -> int:
    """Return the sum of three values of nums, from three different positions, that is closest to target. nums has
    at least 3 values, and exactly one sum is closest. Example: [-1, 2, 1, -4], target 1 -> 2 (-1 + 2 + 1)."""
    nums.sort()
    res = nums[0] + nums[1] + nums[2]

    for i in range(len(nums) - 2):
        l, r = i + 1, len(nums) - 1
        while l < r:
            threeSum = nums[i] + nums[l] + nums[r]
            if abs(threeSum - target) < abs(res - target):
                res = threeSum
            if threeSum > target:
                r -= 1
            elif threeSum < target:
                l += 1
            else:
                return threeSum
    return res


if __name__ == "__main__":
    assert three_sum_closest([-1, 2, 1, -4], 1) == 2
    assert three_sum_closest([0, 0, 0], 1) == 0
    assert three_sum_closest([1, 2, 3, 4], 10) == 9  # the target isn't 0, so no break at a > 0
    assert three_sum_closest([5, 5, 5], 0) == 15  # start from a real sum, not 0
    assert three_sum_closest([1, 1, 1, 0], -100) == 2
    assert three_sum_closest([1, 1, -1, -1, 3], -1) == -1
    assert three_sum_closest([-3, -2, -5, 3, -4], -1) == -2
    assert three_sum_closest([10, 20, 30, 40], 60) == 60  # an exact hit
    assert three_sum_closest([0, 2, 1, -3], 1) == 0
