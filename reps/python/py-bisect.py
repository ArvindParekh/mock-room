r"""Find the first x with bisect_left

id: py-bisect
order: 460
minutes: 1.5
why here: bisect_left finds where x would go, which may not be x: you check `i < len(a) and a[i] == x`.
signals: \bbisect

shape: `bisect_left(a, x)` is the first index where x could be inserted and keep a sorted. If x is in a, that's its
first copy; if not, it's the spot after the smaller values, so check before you trust it.

key lines:
- `i = bisect_left(a, x)` takes O(log n), like a hand-written binary search for the leftmost x.
- `if i < len(a) and a[i] == x:` checks the bound first, because for an x bigger than everything, i is `len(a)`.

mistakes:
- Returning `bisect_left(a, x)` unchecked gives a real-looking index for a missing x: for [1, 3] and 2 it's 1.
- Checking `a[i] == x` without `i < len(a)` raises an IndexError when x is bigger than every item.
- `bisect_right` gives the index after the last x, not the first x.
"""
from bisect import bisect_left


# --- task ---
def first_index(a: list[int], x: int) -> int:
    """The index of the first x in the sorted list a, or -1 if x isn't in a. Use bisect_left.
    Example: first_index([1, 2, 2, 3], 2) == 1."""
    i = bisect_left(a, x)
    if i < len(a) and a[i] == x:
        return i
    return -1


if __name__ == "__main__":
    assert first_index([1, 2, 2, 3], 2) == 1  # the first of the copies
    assert first_index([1, 3], 2) == -1  # where 2 would go isn't a 2
    assert first_index([1, 3], 5) == -1  # past the end
    assert first_index([], 4) == -1
    assert first_index([4], 4) == 0
    assert first_index([-3, -3, 0], -3) == 0
