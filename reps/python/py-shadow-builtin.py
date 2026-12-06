r"""Keep sum and max free in a window sum

id: py-shadow-builtin
order: 510
minutes: 1.5
why here: Naming a running total `sum` shadows the builtin, and a half-finished rename raises an UnboundLocalError.
signals: UnboundLocalError.*\b(sum|max|min|list|len)\b|'(int|list|str|float)' object is not callable|\b(sum|max|min|list)\s*\+?=[^=]

shape: Name the running total `total` and the answer `best`, so `sum(...)` and `max(...)` still mean the builtins
everywhere in the function.

key lines:
- `total = sum(nums[:k])` adds up the first window with the builtin. That only works because no variable is named `sum`.
- `total += nums[i] - nums[i - k]` slides the window: add the number coming in and drop the one going out.
- `best = max(best, total)` keeps the largest one. `max` is still the builtin because nothing is named `max`.

mistakes:
- `sum = sum(nums[:k])`: assigning to `sum` anywhere in a function makes it a local name for the whole function, so the right side reads a local that has no value yet and raises UnboundLocalError. Name it `total`.
- `max = max(max, total)` for the best so far breaks the same way: UnboundLocalError on the first call. Name it `best`.
- Starting `best = 0` gives a wrong answer when every window is negative: [-3, -1, -2] with k=2 gives 0 instead of -3. Start at the first window's total.
"""


# --- task ---
def max_window_sum(nums: list[int], k: int) -> int:
    """Return the largest sum of any k consecutive numbers in nums. 1 <= k <= len(nums); numbers can be negative.
    Use sum() once for the first window, then slide it with a running total, and use max() to keep the best.
    Example: max_window_sum([1, 2, 3, 4, 5], 2) == 9."""
    total = sum(nums[:k])
    best = total
    for i in range(k, len(nums)):
        total += nums[i] - nums[i - k]
        best = max(best, total)
    return best


if __name__ == "__main__":
    assert max_window_sum([1, 2, 3, 4, 5], 2) == 9
    assert max_window_sum([5], 1) == 5
    assert max_window_sum([2, 1, 5, 1, 3, 2], 3) == 9
    assert max_window_sum([1, 2, 3], 3) == 6  # one window: the whole list
    assert max_window_sum([-3, -1, -2], 2) == -3  # every window is negative
    assert max_window_sum([-3, -1, -2], 1) == -1
    assert max_window_sum([4, -10, 4, 4], 2) == 8
