"""Find a peak by binary search

id: rotated-min--peak
variant of: rotated-min
order: 110
patterns: binary-search
needs: first-true
minutes: 4
problem: find-peak-element

shape: Same shrinking window with the same `r = m` and `l = m + 1` moves, but the list isn't sorted at all, and m is
compared with its right neighbor instead of the last value. If the values go down at m, a peak is at m or before
it. If they go up, there's a peak after m, because the climb has to stop somewhere, at the end of the list if
nowhere sooner.

key lines:
- `if nums[m] > nums[m + 1]: r = m`: going down, so m itself may be the peak. Keep it.
- `else: l = m + 1`: going up, so m isn't a peak, and something bigger is to its right.
- `while l < r:` keeps `m + 1` inside the list, because m is always less than r. Then `return l`, an index.

mistakes:
- Pasting rotated-min's `nums[m] > nums[r]` compares with the far end, which says nothing about a peak:
  `[1, 3, 2, 0]` returns 3, and the 0 there is no peak.
- `r = m - 1` when going down steps past m, which may be the peak: `[1, 3, 2]` returns 0.
- Returning `nums[l]`, the peak's value, instead of its index l.
"""


# --- task ---
def find_peak_element(nums: list[int]) -> int:
    """nums is non-empty and no two neighbors are equal. A peak is a value bigger than both its neighbors, where a
    missing neighbor (past either end) counts as smaller than everything. Return the index of any peak, in O(log n).
    Example: [1, 2, 3, 1] -> 2; [1, 2, 1, 3, 5, 6, 4] -> 1 or 5."""
    l, r = 0, len(nums) - 1
    while l < r:
        m = (l + r) // 2
        if nums[m] > nums[m + 1]:
            r = m  # going down at m: a peak is at m or to its left
        else:
            l = m + 1  # going up at m: a peak is to its right
    return l


if __name__ == "__main__":
    assert find_peak_element([1, 2, 3, 1]) == 2
    assert find_peak_element([1, 2, 1, 3, 5, 6, 4]) in (1, 5)
    assert find_peak_element([1]) == 0
    assert find_peak_element([2, 1]) == 0  # past the end counts as smaller
    assert find_peak_element([1, 2]) == 1
    assert find_peak_element([1, 3, 2, 0]) == 1  # the far end says nothing about the peak
    assert find_peak_element([1, 3, 2]) == 1  # m itself is the peak
    assert find_peak_element([5, 4, 3, 2, 1]) == 0
    assert find_peak_element([1, 2, 3, 4, 5]) == 4
    assert find_peak_element([-3, -1, -2, -5, -4]) in (1, 4)
