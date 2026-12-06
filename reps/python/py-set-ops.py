r"""Compare two lists with set operators

id: py-set-ops
order: 50
minutes: 1.5
why here: Graph and grid problems (Course Schedule, Pacific Atlantic) often come down to intersecting two sets.
signals: intersect|set union|set difference|\ba & b\b|`&` or `\.intersection

shape: On sets, `&` is "in both", `|` is "in either" and `-` is "in the left one but not the right one"; turn the
lists into sets first.

key lines:
- `sa, sb = set(a), set(b)`: the operators work on sets, not lists, and the conversion also drops duplicates.
- `sorted(sa & sb), sorted(sa | sb), sorted(sa - sb)`: `sorted` takes a set and gives back a sorted list.

mistakes:
- `a & b` on the lists themselves raises a TypeError. Convert with `set(a)` and `set(b)` first.
- `sb - sa` is the other direction: `-` cares about order, while `&` and `|` don't. `sa - sb` keeps what is in a
  and not in b.
- Returning the sets themselves: a set never equals a list, so the answer fails even with the right values. Wrap each
  in `sorted(...)`.
"""


# --- task ---
def compare(a: list[int], b: list[int]) -> tuple[list[int], list[int], list[int]]:
    """Return a tuple of three sorted lists without duplicates: the values in both a and b, the values in either, and
    the values in a but not in b. ([1, 2, 2, 3], [2, 4]) -> ([2], [1, 2, 3, 4], [1, 3])."""
    sa, sb = set(a), set(b)
    return sorted(sa & sb), sorted(sa | sb), sorted(sa - sb)


if __name__ == "__main__":
    assert compare([1, 2, 2, 3], [2, 4]) == ([2], [1, 2, 3, 4], [1, 3])
    assert compare([], []) == ([], [], [])
    assert compare([1, 2], []) == ([], [1, 2], [1, 2])
    assert compare([], [5]) == ([], [5], [])  # only-in-a is empty: b's values don't count
    assert compare([3, 1], [1, 3]) == ([1, 3], [1, 3], [])
    assert compare([-2, 5, 5], [5, 9]) == ([5], [-2, 5, 9], [-2])
    assert type(compare([1], [1])[0]) is list
