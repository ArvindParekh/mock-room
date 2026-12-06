"""Shortest window with a big enough sum

id: sliding-window--min-sum
variant of: sliding-window
order: 130
patterns: sliding-window
needs:
minutes: 4
problem: minimum-size-subarray-sum

shape: Same grow-r, shrink-l window, but the dual question: the shortest window that is good enough, not the
longest one that is still allowed. So you shrink while the window qualifies, and record its length inside the
shrink loop, before each step that might make it stop qualifying.

key lines:
- `while total >= target:` shrinks while the window still qualifies: each step tries a shorter window.
- `res = min(res, r - l + 1)` inside the loop, before `total -= nums[l]`: the window qualifies right now, and after
  the step it might not.
- `res = float("inf")` and `return 0 if res == float("inf") else res`: inf means no window ever qualified.

mistakes:
- Pasting the base's `res = max(res, r - l + 1)` after the shrink measures windows that no longer qualify, and
  keeps the longest: `[2, 3, 1, 2, 4, 3]` with target 7 gives 3 instead of 2.
- Starting with `res = 0` and taking `min`: every length loses to 0, so the answer is always 0.
- Shrinking with `if` instead of `while`: a big value lets several drop off the left at once, so with target 4,
  `[1, 1, 1, 4]` gives 4 instead of 1.
- Returning `res` as it is when nothing qualified gives `inf`. The answer is 0.
"""


# --- task ---
def min_sub_array_len(target: int, nums: list[int]) -> int:
    """nums is non-empty and holds positive integers; target >= 1. Return the length of the shortest contiguous
    subarray whose sum is at least target, or 0 if there is none.
    Example: target 7, [2, 3, 1, 2, 4, 3] -> 2 ([4, 3])."""
    l, total = 0, 0
    res = float("inf")

    for r in range(len(nums)):
        total += nums[r]
        while total >= target:
            res = min(res, r - l + 1)
            total -= nums[l]
            l += 1
    return 0 if res == float("inf") else res


if __name__ == "__main__":
    assert min_sub_array_len(7, [2, 3, 1, 2, 4, 3]) == 2
    assert min_sub_array_len(4, [1, 4, 4]) == 1
    assert min_sub_array_len(11, [1, 1, 1, 1, 1, 1, 1, 1]) == 0  # nothing reaches the target
    assert min_sub_array_len(4, [1, 1, 1, 4]) == 1  # three values drop off at once
    assert min_sub_array_len(1, [1]) == 1
    assert min_sub_array_len(15, [1, 2, 3, 4, 5]) == 5  # the whole list
    assert min_sub_array_len(11, [1, 2, 3, 4, 5]) == 3
    assert min_sub_array_len(6, [10, 2, 3]) == 1
    assert min_sub_array_len(100, [50]) == 0
