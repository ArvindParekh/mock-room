"""Remove the fewest intervals to stop overlaps

id: non-overlap
order: 440
patterns: intervals, greedy
needs: merge-intervals
minutes: 4
problem: non-overlapping-intervals

shape: Sort by start and walk left to right, remembering the end of the last interval you kept. When the next one
overlaps it, one of the two has to go: count a removal and keep whichever ends first, because it leaves the most
room for what comes after.

key lines:
- `prevEnd = intervals[0][1]` and then `for start, end in intervals[1:]`: the first interval is kept to begin with,
  and the loop compares every later one against it.
- `if start >= prevEnd: prevEnd = end`: no overlap (touching is fine), so keep it.
- `res += 1` and `prevEnd = min(end, prevEnd)` on an overlap: remove one, keep the smaller end.

mistakes:
- Starting with `prevEnd = intervals[0][1]` and then looping from index 0 compares the first interval with itself
  and counts a removal that never happened. Loop over `intervals[1:]`.
- Keeping the larger end on an overlap keeps the interval that blocks more of what follows: [[1, 10], [2, 3],
  [4, 5]] needs one removal, not two. Keep `min(end, prevEnd)`.
- Intervals that only touch, like [1, 2] and [2, 3], don't overlap here. Compare with `start >= prevEnd`, not `>`.
"""


# --- task ---
def erase_overlap_intervals(intervals: list[list[int]]) -> int:
    """Each interval is [start, end] with start < end; the list is non-empty and in any order. Return the fewest
    intervals to remove so that no two of the rest overlap. Intervals that only touch, like [1, 2] and [2, 3], do
    not overlap. Example: [[1, 2], [2, 3], [3, 4], [1, 3]] gives 1."""
    intervals.sort()
    res = 0
    prevEnd = intervals[0][1]
    for start, end in intervals[1:]:
        if start >= prevEnd:
            prevEnd = end
        else:
            res += 1
            prevEnd = min(end, prevEnd)
    return res


if __name__ == "__main__":
    assert erase_overlap_intervals([[1, 2], [2, 3], [3, 4], [1, 3]]) == 1
    assert erase_overlap_intervals([[1, 2], [1, 2], [1, 2]]) == 2  # duplicates
    assert erase_overlap_intervals([[1, 2], [2, 3]]) == 0  # touching is fine
    assert erase_overlap_intervals([[5, 9]]) == 0
    assert erase_overlap_intervals([[1, 10], [2, 3], [4, 5]]) == 1  # drop the long one, keep both short ones
    assert erase_overlap_intervals([[3, 4], [1, 2], [2, 3]]) == 0  # unsorted input
    assert erase_overlap_intervals([[1, 100], [11, 22], [1, 11], [2, 12]]) == 2
    assert erase_overlap_intervals([[-3, 0], [-1, 1], [0, 2]]) == 1  # negatives
    assert erase_overlap_intervals([[0, 2], [1, 3], [2, 4], [3, 5], [4, 6]]) == 2
