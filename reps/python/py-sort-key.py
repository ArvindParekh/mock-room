r"""Sort lists by their first item

id: py-sort-key
order: 180
minutes: 1
why here: Sorting a list of lists by its first item (intervals, say) is one `key=` away.
signals: sort\(key=|sorted\([^)]*key=|sort (a )?list of lists|key=lambda

shape: `key=` takes a function that turns each item into the value to sort by; `lambda x: x[0]` sorts intervals by
their start.

key lines:
- `intervals.sort(key=lambda x: x[0])`: `.sort()` changes the list in place and returns None, so return the list on
  the next line.

mistakes:
- `return intervals.sort(key=...)` returns None: `.sort()` sorts in place and gives back nothing.
- `sorted(intervals, key=...)` builds a new list and leaves the caller's list unsorted. When the task says in place,
  call `.sort()`.
- `key=x[0]` raises a NameError, because there is no x yet: key needs a function, which `lambda x: x[0]` is.
"""


# --- task ---
def sort_by_start(intervals: list[list[int]]) -> list[list[int]]:
    """Sort the [start, end] intervals by start, in place, and return that same list; intervals with equal starts keep
    their input order. [[5, 6], [1, 3]] -> [[1, 3], [5, 6]]."""
    intervals.sort(key=lambda x: x[0])
    return intervals


if __name__ == "__main__":
    iv = [[5, 6], [1, 3]]
    out = sort_by_start(iv)
    assert out is iv  # the same list, not a copy
    assert iv == [[1, 3], [5, 6]]  # sorted in place
    assert sort_by_start([]) == []
    assert sort_by_start([[4, 4]]) == [[4, 4]]
    assert sort_by_start([[2, 9], [2, 1], [1, 4]]) == [[1, 4], [2, 9], [2, 1]]  # equal starts keep their order
    assert sort_by_start([[0, 1], [-3, 2], [8, 9], [5, 7]]) == [[-3, 2], [0, 1], [5, 7], [8, 9]]
