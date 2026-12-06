"""Find a target in a rotated sorted list

id: rotated-min--search
variant of: rotated-min
order: 110
patterns: binary-search
needs: first-true
minutes: 7
problem: search-in-rotated-sorted-array

shape: Same idea that a comparison at m tells you how the list is split, but now you look for a target, so it's
the `l <= r` search with an exact hit. Whatever m is, at least one of the halves on either side of it is sorted. If
target lies within that sorted half's range, search there; otherwise it's in the other half.

key lines:
- `if nums[l] <= nums[m]:` the left half is sorted. It's `<=` because when m == l the left half is the one value
  nums[m], which is sorted.
- `if nums[l] <= target < nums[m]: r = m - 1` goes left only when target fits between the ends of the sorted half;
  anything else is on the right, so `l = m + 1`.
- The else branch mirrors it for the sorted right half: `if nums[m] < target <= nums[r]: l = m + 1`.

mistakes:
- Pasting plain binary search, `if nums[m] > target: r = m - 1`, ignores the rotation: in `[4, 5, 6, 7, 0, 1, 2]`
  the 0 is to the right of the 7, not the left.
- `nums[l] < nums[m]` instead of `<=`: with two values left m equals l, and the one-value left half looks unsorted,
  so `[3, 1]` with target 1 returns -1.
- Checking only one end of the sorted half, `if target < nums[m]: r = m - 1`, sends a small target from the
  low run to the left: `[4, 5, 6, 7, 0, 1, 2]` with target 0 returns -1.
"""


# --- task ---
def search_rotated(nums: list[int], target: int) -> int:
    """nums was sorted ascending with no repeated values, then rotated some number of times (possibly zero): [0, 1, 2,
    4, 5, 6, 7] might become [4, 5, 6, 7, 0, 1, 2]. nums is non-empty. Return the index of target in nums, or -1 if
    it isn't there, in O(log n). Example: [4, 5, 6, 7, 0, 1, 2], target 0 -> 4."""
    l, r = 0, len(nums) - 1
    while l <= r:
        m = (l + r) // 2
        if nums[m] == target:
            return m

        if nums[l] <= nums[m]:  # nums[l..m] is sorted
            if nums[l] <= target < nums[m]:
                r = m - 1
            else:
                l = m + 1
        else:  # nums[m..r] is sorted
            if nums[m] < target <= nums[r]:
                l = m + 1
            else:
                r = m - 1
    return -1


if __name__ == "__main__":
    assert search_rotated([4, 5, 6, 7, 0, 1, 2], 0) == 4
    assert search_rotated([4, 5, 6, 7, 0, 1, 2], 3) == -1
    assert search_rotated([1], 0) == -1
    assert search_rotated([1], 1) == 0
    assert search_rotated([3, 1], 1) == 1  # m == l: the left half is one value
    assert search_rotated([1, 3], 3) == 1
    assert search_rotated([5, 1, 3], 5) == 0
    assert search_rotated([4, 5, 6, 7, 0, 1, 2], 5) == 1
    assert search_rotated([6, 7, 1, 2, 3, 4, 5], 7) == 1
    assert search_rotated([1, 2, 3, 4, 5], 4) == 3  # not rotated
