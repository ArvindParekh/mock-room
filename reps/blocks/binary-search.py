"""Binary search for a value

id: binary-search
order: 90
patterns: binary-search
needs:
minutes: 3
problem: binary-search

shape: Keep a window `[l, r]` where the target could still be. Look at the middle: if it's too big the target is to
its left, if it's too small it's to its right. Each step halves the window, until you find it or the window is
empty.

key lines:
- `l, r = 0, len(nums) - 1` and `while l <= r:` keep going while the window has at least one element, including the
  last one left.
- `m = (l + r) // 2` is the middle index. `//` divides and rounds down to an int.
- `r = m - 1` and `l = m + 1` drop m itself, which you've already checked, so the window always shrinks.

mistakes:
- `while l < r` stops when one element is left and never checks it: `search([5], 5)` returns -1.
- Writing `l = m` instead of `m + 1`: when l and r are next to each other m equals l, so the window stops shrinking
  and the loop runs forever. `r = m` instead of `m - 1` hangs the same way once `l == r`.
- `m = (l + r) / 2` is a float in Python 3, and `nums[m]` raises a TypeError. Use `//`. Python ints don't overflow,
  so `(l + r) // 2` is safe; NeetCode's `l + (r - l) // 2` is a habit from languages like Java.
"""


# --- task ---
def search(nums: list[int], target: int) -> int:
    """nums is sorted ascending with no repeated values, and may be empty. Return the index of target in nums, or -1
    if it isn't there. Run in O(log n). Example: [-1, 0, 3, 5, 9, 12], target 9 -> 4."""
    l, r = 0, len(nums) - 1
    while l <= r:
        m = (l + r) // 2
        if nums[m] > target:
            r = m - 1
        elif nums[m] < target:
            l = m + 1
        else:
            return m
    return -1


if __name__ == "__main__":
    assert search([-1, 0, 3, 5, 9, 12], 9) == 4
    assert search([-1, 0, 3, 5, 9, 12], 2) == -1
    assert search([5], 5) == 0  # the last element left must be checked
    assert search([5], -5) == -1
    assert search([], 1) == -1
    assert search([1, 3], 3) == 1
    assert search([1, 3], 0) == -1
    assert search([1, 3, 5, 7], 1) == 0
    assert search([1, 3, 5, 7], 8) == -1
    assert search([-10, -5, 0], -5) == 1
