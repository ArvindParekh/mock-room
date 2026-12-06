"""Minimum of a rotated sorted list

id: rotated-min
order: 110
patterns: binary-search
needs: first-true
minutes: 4
problem: find-minimum-in-rotated-sorted-array

shape: A rotated sorted list is two sorted runs, and the minimum starts the second run. Compare the middle with
the last value. Bigger means the drop is to the right of m; not bigger means m is in the low run and might be the
minimum itself. It's the first-true search, with "nums[i] <= nums[-1]" as the question. The code compares with `nums[r]`,
which gives the same answer: `r` always stays in the low run, which ends with the last value.

key lines:
- `if nums[m] > nums[r]: l = m + 1`: m is in the high run, so the minimum is somewhere after it.
- `else: r = m`: m is in the low run. It might be the minimum, so keep it in the window.
- `while l < r:` and then `return nums[l]`: when the window is one spot wide, that spot is the minimum.

mistakes:
- A version built on `nums[l] < nums[r]`, comparing the middle with `nums[l]`, returned 2 on `[2, 1]`: with two
  elements left, m equals l, and that comparison can't tell which side the drop is on. Compare `nums[m]` with
  `nums[r]` and the edge case is gone.
- `r = m - 1` in the else branch can step past the minimum, because m itself might be it: `[3, 1, 2]` returns 3.
- `while l <= r` with `r = m` never ends: once `l == r`, the else branch sets r to m, which is r again.
"""


# --- task ---
def find_min(nums: list[int]) -> int:
    """nums was sorted ascending with no repeated values, then rotated some number of times (possibly zero): [0, 1, 2,
    4, 5, 6, 7] might become [4, 5, 6, 7, 0, 1, 2]. nums is non-empty. Return its minimum in O(log n)."""
    l, r = 0, len(nums) - 1
    while l < r:
        m = (l + r) // 2
        if nums[m] > nums[r]:
            l = m + 1
        else:
            r = m
    return nums[l]


if __name__ == "__main__":
    assert find_min([3, 4, 5, 1, 2]) == 1
    assert find_min([4, 5, 6, 7, 0, 1, 2]) == 0
    assert find_min([11, 13, 15, 17]) == 11  # not rotated
    assert find_min([1]) == 1
    assert find_min([2, 1]) == 1  # two left: m equals l
    assert find_min([1, 2]) == 1
    assert find_min([3, 1, 2]) == 1  # the middle is the minimum
    assert find_min([2, 3, 4, 5, 1]) == 1
    assert find_min([5, 1, 2, 3, 4]) == 1
    assert find_min([-3, -2, -5, -4]) == -5
