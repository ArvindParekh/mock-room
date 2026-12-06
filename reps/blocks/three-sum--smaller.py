"""Count triplets below a target

id: three-sum--smaller
variant of: three-sum
order: 60
patterns: two-pointers
needs: two-pointers
minutes: 6
problem: 3sum-smaller

shape: Same sort, fix one, two pointers, but you count every triplet whose sum is below the target, and positions
count, not values, so nothing is skipped. When the sum with nums[r] is small enough, it's small enough with every
value between l and r too, so count all `r - l` of them at once and move l.

key lines:
- `res += r - l`: with l fixed, pairing it with r or with any index between l and r gives a sum below target,
  because those values are no bigger than nums[r].
- Then `l += 1`. If the sum is too big, `r -= 1`. There's no exact-hit case.
- No duplicate skipping: equal values at different positions make different triplets.

mistakes:
- Pasting three-sum's skip, `if i > 0 and a == nums[i - 1]: continue`, drops triplets that differ only in position:
  `[0, 0, 0, 0]` with target 1 has 4 triplets, and the skip finds 3.
- `res += 1` per hit counts one triplet where there are `r - l`: `[-2, 0, 1, 3]` with target 2 gives 1, not 2.
- Keeping `if a > 0: break` from three-sum: with target 10, `[1, 2, 3]` has one triplet below it, but the loop
  stops before looking.
- Forgetting `nums.sort()`: the `r - l` count only holds because every value between l and r is at most nums[r].
"""


# --- task ---
def three_sum_smaller(nums: list[int], target: int) -> int:
    """Count the triplets of positions i < j < k with nums[i] + nums[j] + nums[k] < target. Equal values at different
    positions make different triplets. nums may be empty. Example: [-2, 0, 1, 3], target 2 -> 2 (-2 + 0 + 1 and
    -2 + 0 + 3)."""
    nums.sort()
    res = 0

    for i in range(len(nums)):
        l, r = i + 1, len(nums) - 1
        while l < r:
            if nums[i] + nums[l] + nums[r] < target:
                res += r - l
                l += 1
            else:
                r -= 1
    return res


if __name__ == "__main__":
    assert three_sum_smaller([-2, 0, 1, 3], 2) == 2  # one hit at r counts every index from l + 1 to r
    assert three_sum_smaller([], 0) == 0
    assert three_sum_smaller([0], 0) == 0
    assert three_sum_smaller([1, 2, 3], 10) == 1  # all positive, and still below the target
    assert three_sum_smaller([0, 0, 0, 0], 1) == 4  # equal values at different positions all count
    assert three_sum_smaller([3, 1, 0, -2], 4) == 3  # unsorted input
    assert three_sum_smaller([1, 1, 1], 3) == 0  # strictly below
    assert three_sum_smaller([-1, 1, -1, -1], -1) == 1
    assert three_sum_smaller([5, 1, 3, 4, 7], 12) == 4
