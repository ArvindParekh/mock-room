r"""Clamp overlap length at zero

id: py-overlap-clamp
order: 520
needs:
minutes: 1.5
why here: `min(4, 10) - max(3, 5)` gives -1 for [3,4] and [5,10], and an unclamped -1 makes a sum of overlaps come out
too small.
signals: negative overlap|overlap.*(negative|below zero|-1\b)|min\([^)]*\[1\][^)]*\)\s*-\s*max\(|clamp.*\b(zero|0)\b

shape: Two intervals share the stretch from the later start to the earlier end. If the later start comes after the
earlier end, that difference is negative, so clamp it with max(0, ...).

key lines:
- `min(a[1], b[1]) - max(a[0], b[0])`: the earlier end minus the later start. This works for nested pairs, partial
  pairs and either order.
- `max(0, ...)`: separate pairs give a negative number. Clamping makes it 0, so a sum of overlaps can't go down.

mistakes:
- Leaving out `max(0, ...)` makes separate pairs negative: overlap([3, 4], [5, 10]) is -1, and that pulls a total down. Wrap the difference in max(0, ...).
- Swapping min and max, `max(a[1], b[1]) - min(a[0], b[0])`, measures the span that covers both intervals, not the shared part: overlap([1, 10], [3, 4]) gives 9 instead of 1. Use the earlier end and the later start.
- `a[1] - b[0]` assumes a starts first and ends last: overlap([3, 4], [1, 10]) gives 3 instead of 1. Compare both ends with min and both starts with max.
"""


# --- task ---
def overlap(a: list[int], b: list[int]) -> int:
    """Return how long the intervals a and b overlap, or 0 if they don't. Each interval is [start, end] with
    start <= end, and they can come in either order. Intervals that only touch, like [1, 3] and [3, 6], overlap
    by 0. Example: overlap([1, 5], [3, 8]) == 2."""
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


if __name__ == "__main__":
    assert overlap([1, 5], [3, 8]) == 2
    assert overlap([1, 10], [3, 4]) == 1  # nested
    assert overlap([3, 4], [1, 10]) == 1  # nested, other order
    assert overlap([3, 4], [5, 10]) == 0  # separate: -1 without the clamp
    assert overlap([5, 10], [3, 4]) == 0
    assert overlap([1, 3], [3, 6]) == 0  # touching
    assert overlap([2, 7], [2, 7]) == 5  # duplicate
