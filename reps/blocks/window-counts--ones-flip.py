"""Longest run of 1s with k flips

id: window-counts--ones-flip
variant of: window-counts
order: 140
patterns: sliding-window
needs: sliding-window
minutes: 4
problem: max-consecutive-ones-iii

shape: Same budget of k changes, but only one direction is allowed: a 0 can become a 1, never the other way. So the
most common value doesn't matter any more; the changes a window needs are exactly its 0s. Count them, and shrink
while there are more than k.

key lines:
- `if nums[r] == 0: zeros += 1` takes the place of the whole count dict and `maxf`: the only count that matters is
  the 0s.
- `while zeros > k:` is "this window needs more than k flips". Moving l past a value gives a flip back only if
  `nums[l]` was a 0.
- `res = max(res, r - l + 1)` after the shrink, as in the base.

mistakes:
- Pasting the base's `(r - l + 1) - maxf > k` lets the window turn into all 0s, which flips 1s: `[0, 0, 0, 1]` with
  k = 1 gives 4 instead of 2.
- `zeros -= 1` on every step of l, not only when `nums[l]` is 0: the window seems to have fewer 0s than it does and
  comes out too long.
- Updating `res` before the shrink counts a window with too many 0s: `[0, 0]` with k = 1 gives 2, not 1.
"""


# --- task ---
def longest_ones(nums: list[int], k: int) -> int:
    """nums is non-empty and holds only 0s and 1s, and 0 <= k <= len(nums). You may flip at most k of the 0s to 1s
    (a 1 can't be changed). Return the length of the longest run of consecutive 1s you can make.
    Example: [1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], k = 2 -> 6."""
    l, zeros, res = 0, 0, 0
    for r in range(len(nums)):
        if nums[r] == 0:
            zeros += 1
        while zeros > k:
            if nums[l] == 0:
                zeros -= 1
            l += 1
        res = max(res, r - l + 1)
    return res


if __name__ == "__main__":
    assert longest_ones([1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], 2) == 6
    assert longest_ones([0, 0, 1, 1, 0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1], 3) == 10
    assert longest_ones([0, 0, 0, 1], 1) == 2  # 1s can't become 0s
    assert longest_ones([1], 0) == 1
    assert longest_ones([0], 0) == 0
    assert longest_ones([0], 1) == 1
    assert longest_ones([0, 0], 1) == 1  # measure after the shrink
    assert longest_ones([1, 0, 1, 0, 1], 0) == 1
    assert longest_ones([1, 0, 1, 0, 1], 1) == 3
    assert longest_ones([1, 1, 0, 1, 1, 0, 0, 1], 2) == 6
