"""Fewest arrows to burst every balloon

id: non-overlap--arrows
variant of: non-overlap
order: 440
patterns: intervals, greedy
needs: merge-intervals
minutes: 4
problem: minimum-number-of-arrows-to-burst-balloons

shape: Same sort and walk, keeping the smallest end of the current group, but you count the groups instead of the
removals, and touching now counts as overlapping. Balloons that all overlap one point share one arrow, shot at the
smallest end in the group. The next balloon joins the group if it starts at or before that end; otherwise it
needs a new arrow.

key lines:
- `res = 1` before the loop: the first balloon always needs an arrow.
- `if start > prevEnd: res += 1; prevEnd = end`: strictly after the arrow's spot, so a new arrow and a new group.
- `else: prevEnd = min(end, prevEnd)`: the balloon joins, and the arrow moves to the smaller end so it still hits
  every balloon in the group.

mistakes:
- Pasting the base counts the balloons you would remove, not the arrows: [[1, 2], [3, 4], [5, 6], [7, 8]] has 0
  overlaps but needs 4 arrows. Count a group each time a balloon starts past the current arrow, starting at 1.
- Comparing with `>=`, as the base does, treats touching balloons as separate. An arrow at x = 2 bursts both
  [1, 2] and [2, 3], so [[1, 2], [2, 3], [3, 4], [4, 5]] needs 2 arrows, not 4. Use `>`.
- Keeping the larger end when a balloon joins moves the arrow past the balloons that end sooner: in [[1, 10],
  [2, 3], [4, 5]] the arrow must be at 3 for [2, 3], so [4, 5] needs a second arrow. Keep `min(end, prevEnd)`.
"""


# --- task ---
def find_min_arrow_shots(points: list[list[int]]) -> int:
    """Each [start, end] in points is a balloon covering every x from start to end (start <= end); the list is
    non-empty and in any order. An arrow shot at x bursts every balloon with start <= x <= end. Return the fewest
    arrows that burst all the balloons. Example: [[10, 16], [2, 8], [1, 6], [7, 12]] gives 2."""
    points.sort()
    res = 1
    prevEnd = points[0][1]
    for start, end in points[1:]:
        if start > prevEnd:
            res += 1
            prevEnd = end
        else:
            prevEnd = min(end, prevEnd)
    return res


if __name__ == "__main__":
    assert find_min_arrow_shots([[10, 16], [2, 8], [1, 6], [7, 12]]) == 2
    assert find_min_arrow_shots([[1, 2], [3, 4], [5, 6], [7, 8]]) == 4  # nothing overlaps
    assert find_min_arrow_shots([[1, 2], [2, 3], [3, 4], [4, 5]]) == 2  # touching balloons share an arrow
    assert find_min_arrow_shots([[1, 2]]) == 1
    assert find_min_arrow_shots([[1, 10], [2, 3], [4, 5]]) == 2  # the arrow must stay at 3
    assert find_min_arrow_shots([[1, 2], [1, 2], [1, 2]]) == 1  # duplicates
    assert find_min_arrow_shots([[-5, -1], [-3, 0], [1, 2]]) == 2  # negatives
    assert find_min_arrow_shots([[3, 9], [7, 12], [3, 8], [6, 8], [9, 10], [2, 9], [0, 9], [3, 9], [0, 6],
                                 [2, 8]]) == 2
    assert find_min_arrow_shots([[5, 5], [5, 5]]) == 1  # balloons one point wide
