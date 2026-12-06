"""Merge overlapping intervals

id: merge-intervals
order: 430
patterns: intervals
needs:
minutes: 4
problem: merge-intervals

shape: Sort by start, so any interval that overlaps the group you're building comes right after it. Keep the group
being built as the last item of the result: an interval that starts inside it stretches its end, any other starts
a new group.

key lines:
- `intervals.sort(key=lambda i: i[0])` puts the intervals in order of start.
- `res = [intervals[0]]` makes the first interval the current group, so `res[-1]` always exists.
- `res[-1][1] = max(res[-1][1], end)`: the `max` matters, because an interval can sit wholly inside the group.

mistakes:
- Intervals that only touch, like [1, 4] and [4, 5], overlap and merge into [1, 5]. Compare with
  `start <= res[-1][1]`, not `<`.
- With a separate `prev` variable, each finished group must be appended exactly once, and the last group needs
  one more append after the loop. Keeping the current group as `res[-1]` avoids both bugs.
- `range(1:n)` is slice syntax and a syntax error here. `range(1, n)` takes a comma.
- Setting the end to the new interval's end instead of the larger of the two shrinks the group when the new
  interval is inside it: [1, 10] and [2, 3] must stay [1, 10].
"""


# --- task ---
def merge(intervals: list[list[int]]) -> list[list[int]]:
    """Each interval is [start, end] with start <= end. Merge every set of overlapping intervals (touching ones like
    [1, 2] and [2, 3] count as overlapping) and return the merged intervals in order of start. The list is non-empty
    and may be in any order. Example: [[1, 3], [8, 10], [2, 6]] gives [[1, 6], [8, 10]]."""
    intervals.sort(key=lambda i: i[0])
    res = [intervals[0]]

    for start, end in intervals[1:]:
        lastEnd = res[-1][1]
        if start <= lastEnd:
            res[-1][1] = max(lastEnd, end)
        else:
            res.append([start, end])
    return res


if __name__ == "__main__":
    assert merge([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
    assert merge([[1, 4], [4, 5]]) == [[1, 5]]  # touching intervals merge
    assert merge([[1, 4]]) == [[1, 4]]
    assert merge([[1, 10], [2, 3]]) == [[1, 10]]  # the second sits inside the first
    assert merge([[8, 10], [1, 3], [2, 6]]) == [[1, 6], [8, 10]]  # unsorted input
    assert merge([[1, 2], [3, 4], [5, 6]]) == [[1, 2], [3, 4], [5, 6]]  # nothing overlaps: the last one is kept
    assert merge([[2, 3], [2, 2], [3, 3], [1, 3], [5, 7], [2, 2], [4, 6]]) == [[1, 3], [4, 7]]
    assert merge([[1, 4], [0, 0]]) == [[0, 0], [1, 4]]
    assert merge([[-5, -1], [-3, 2], [4, 4]]) == [[-5, 2], [4, 4]]  # negatives
