"""Sort, fix one, two-pointer the rest

id: three-sum
order: 60
patterns: two-pointers
needs: two-pointers
minutes: 6
problem: 3sum

shape: Sort the list. Fix each number in turn as the first of the triplet, then find pairs after it that bring the
sum to 0 with two pointers: too big moves r left, too small moves l right. Skip equal values so each triplet is found
once.

key lines:
- `nums.sort()` first: the pointers only know which way to move because the values are in order.
- `if i > 0 and a == nums[i - 1]: continue` skips a fixed number you already tried, comparing with the one before it.
- After a hit, `l += 1` and then `while l < r and nums[l] == nums[l - 1]: l += 1` moves past equal values, so the
  same pair isn't recorded again.

mistakes:
- Not skipping a repeated fixed number: on `[-1, -1, 0, 1]` both -1s find `[-1, 0, 1]`, so it appears twice.
- Skipping with `a == nums[i + 1]` instead of `a == nums[i - 1]` skips the first copy, and with it triplets that need
  both copies: `[-1, -1, 2]` returns `[]`.
- Moving `l` only once after a hit: on `[-2, 0, 0, 2, 2]` the next pair is `0, 2` again, so `[-2, 0, 2]` appears
  twice.
- Forgetting to sort: the two pointers then move the wrong way and miss triplets.
"""


# --- task ---
def three_sum(nums: list[int]) -> list[list[int]]:
    """Return every distinct triplet of values from nums, taken from three different positions, that adds up to 0.
    Each triplet is sorted ascending, no triplet appears twice, and the triplets may be in any order. nums has at least
    3 values. Example: [-1, 0, 1, 2, -1, -4] -> [[-1, -1, 2], [-1, 0, 1]]."""
    res = []
    nums.sort()

    for i, a in enumerate(nums):
        if a > 0:
            break  # everything after a is bigger too, so no sum can reach 0
        if i > 0 and a == nums[i - 1]:
            continue

        l, r = i + 1, len(nums) - 1
        while l < r:
            threeSum = a + nums[l] + nums[r]
            if threeSum > 0:
                r -= 1
            elif threeSum < 0:
                l += 1
            else:
                res.append([a, nums[l], nums[r]])
                l += 1
                while l < r and nums[l] == nums[l - 1]:
                    l += 1
    return res


if __name__ == "__main__":
    assert sorted(three_sum([-1, 0, 1, 2, -1, -4])) == [[-1, -1, 2], [-1, 0, 1]]
    assert three_sum([0, 1, 1]) == []
    assert three_sum([0, 0, 0]) == [[0, 0, 0]]
    assert three_sum([0, 0, 0, 0]) == [[0, 0, 0]]
    assert three_sum([-1, -1, 0, 1]) == [[-1, 0, 1]]  # the fixed -1 repeats
    assert three_sum([-1, -1, 2]) == [[-1, -1, 2]]  # needs both copies of -1
    assert three_sum([-2, 0, 0, 2, 2]) == [[-2, 0, 2]]  # l must step past the second 0
    assert three_sum([2, -3, 1]) == [[-3, 1, 2]]  # unsorted input
    assert three_sum([3, -2, 1, 0]) == []
    assert sorted(three_sum([-4, -2, -2, -2, 0, 1, 2, 2, 2, 3, 3, 4, 4, 6, 6])) == [
        [-4, -2, 6], [-4, 0, 4], [-4, 1, 3], [-4, 2, 2], [-2, -2, 4], [-2, 0, 2]]
