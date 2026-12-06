"""Intersect two sorted lists of intervals

id: merge-intervals--intersections
variant of: merge-intervals
order: 430
patterns: intervals, two-pointers
needs:
minutes: 5
problem: interval-list-intersections

shape: Same overlap question, asked the other way round. Merging two overlapping intervals keeps everything either
covers: the smaller start and the larger end. Intersecting keeps only what both cover: the larger start and the
smaller end, and that piece is real only if its start <= its end. Both lists are already sorted with no overlaps
inside a list, so walk them with one pointer each, and after comparing two intervals, step past the one that ends
first: it can't reach anything further on in the other list.

key lines:
- `start = max(first_list[i][0], second_list[j][0])` and `end = min(first_list[i][1], second_list[j][1])`:
  the shared piece, the mirror image of the merge's `max` on the end.
- `if start <= end: res.append([start, end])`: `<=` because intervals that only touch share one point, like
  [5, 5].
- `if first_list[i][1] < second_list[j][1]: i += 1 else: j += 1` moves past the interval that ends first.

mistakes:
- Pasting Merge Intervals (join the lists, sort, merge) returns the union, what either list covers, instead of
  the intersection: [[1, 7]] and [[3, 10]] give [[1, 10]] instead of [[3, 7]].
- Moving the pointer of the interval that starts first, instead of the one that ends first, drops pieces: in
  [[0, 10]] against [[1, 2], [3, 4]], [0, 10] is passed by after the first match and [3, 4] is never found.
- `start < end` drops the single points where two intervals touch: [[1, 5]] and [[5, 7]] share [5, 5].
"""


# --- task ---
def interval_intersection(first_list: list[list[int]], second_list: list[list[int]]) -> list[list[int]]:
    """Each list holds closed intervals [start, end] (start <= end), sorted by start, with no two in the same list
    overlapping; either list may be empty. Return the intersection of the two lists: every interval of points
    that is covered by both, in order of start. Example: [[1, 3], [5, 9]] and [[2, 6]] give [[2, 3], [5, 6]]."""
    res = []
    i, j = 0, 0
    while i < len(first_list) and j < len(second_list):
        start = max(first_list[i][0], second_list[j][0])
        end = min(first_list[i][1], second_list[j][1])
        if start <= end:
            res.append([start, end])
        if first_list[i][1] < second_list[j][1]:
            i += 1
        else:
            j += 1
    return res


if __name__ == "__main__":
    assert interval_intersection([[1, 3], [5, 9]], [[2, 6]]) == [[2, 3], [5, 6]]
    assert interval_intersection([[0, 2], [5, 10], [13, 23], [24, 25]], [[1, 5], [8, 12], [15, 24], [25, 26]]) == [
        [1, 2], [5, 5], [8, 10], [15, 23], [24, 24], [25, 25]]
    assert interval_intersection([[1, 3], [5, 9]], []) == []
    assert interval_intersection([], [[4, 8]]) == []
    assert interval_intersection([[1, 7]], [[3, 10]]) == [[3, 7]]
    assert interval_intersection([[1, 5]], [[5, 7]]) == [[5, 5]]  # touching shares one point
    assert interval_intersection([[0, 10]], [[1, 2], [3, 4], [8, 12]]) == [[1, 2], [3, 4], [8, 10]]  # one long
    assert interval_intersection([[1, 2]], [[3, 4]]) == []  # no overlap at all
    assert interval_intersection([[-5, -1], [2, 3]], [[-3, 2]]) == [[-3, -1], [2, 2]]  # negatives
    assert interval_intersection([[1, 3], [4, 6]], [[1, 3], [4, 6]]) == [[1, 3], [4, 6]]  # the same list twice
