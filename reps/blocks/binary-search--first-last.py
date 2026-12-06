"""First and last copy with binary search

id: binary-search--first-last
variant of: binary-search
order: 90
patterns: binary-search
needs:
minutes: 6
problem: find-first-and-last-position-of-element-in-sorted-array

shape: Same `while l <= r` search, but the list has repeats and finding target doesn't end the search. Remember
the index and keep looking to its left for the first copy, or to its right for the last one. Run the search twice,
once each way.

key lines:
- `i = m` on a hit records the best index so far instead of returning it.
- `if leftBias: r = m - 1` else `l = m + 1` keeps searching past the hit, toward the end you want.
- `i = -1` before the loop is the answer when target never shows up.

mistakes:
- Pasting the base's `return m` on a hit returns whichever copy the middle lands on: `[5, 7, 7, 8, 8, 10]` with
  target 8 gives `[4, 4]` instead of `[3, 4]`.
- Searching toward the same side both times finds one end twice: `[2, 2]` gives `[0, 0]`, not `[0, 1]`.
- Writing `l = m` instead of `l = m + 1` after a hit stops the window shrinking once l and r are neighbors, and the
  loop never ends. Every move drops m, as in the base.
"""


# --- task ---
def search_range(nums: list[int], target: int) -> list[int]:
    """nums is sorted ascending, may hold repeats, and may be empty. Return [the first index of target, the last
    index of target], or [-1, -1] if it isn't there. Run in O(log n). Example: [5, 7, 7, 8, 8, 10], target 8 ->
    [3, 4]."""

    def bin_search(leftBias):
        l, r = 0, len(nums) - 1
        i = -1
        while l <= r:
            m = (l + r) // 2
            if nums[m] > target:
                r = m - 1
            elif nums[m] < target:
                l = m + 1
            else:
                i = m
                if leftBias:
                    r = m - 1
                else:
                    l = m + 1
        return i

    return [bin_search(True), bin_search(False)]


if __name__ == "__main__":
    assert search_range([5, 7, 7, 8, 8, 10], 8) == [3, 4]
    assert search_range([5, 7, 7, 8, 8, 10], 6) == [-1, -1]
    assert search_range([], 0) == [-1, -1]
    assert search_range([1], 1) == [0, 0]
    assert search_range([2, 2], 2) == [0, 1]
    assert search_range([1, 2, 2, 2, 2, 2, 3], 2) == [1, 5]  # the first hit is in the middle of the run
    assert search_range([1, 1, 1, 1, 1, 1, 1, 1, 1], 1) == [0, 8]
    assert search_range([1, 3], 3) == [1, 1]
    assert search_range([-3, -3, -1], -3) == [0, 1]
