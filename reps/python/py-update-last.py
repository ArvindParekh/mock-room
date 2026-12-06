r"""Merge into the last interval in place

id: py-update-last
order: 390
minutes: 1.5
why here: Merge Intervals bugs are almost all about updating the last group: `res[-1][1] = max(...)` edits it in
place.
signals: res\[-1\]|last (merged )?interval|prev(Interval)?\[1\]

shape: Intervals arrive sorted by start, so only the last merged group can overlap the new one. Either stretch that
group's end, or start a new group.

key lines:
- `res[-1][1] = max(res[-1][1], interval[1])` edits the last group's end in place. The max keeps it from shrinking.
- `if res and ...`: an empty list is falsy and `and` stops there, so `res[-1]` is never read on an empty list.

mistakes:
- `res[-1][1] = interval[1]` without max can shrink the group: [1, 10] then [2, 5] must stay [1, 10].
- `interval[0] < res[-1][1]` misses intervals that touch: [1, 3] and [3, 4] share 3 and merge into [1, 4].
- Leaving out `res and` raises an IndexError on the very first interval, when res is still empty.
"""


# --- task ---
def add_interval(res: list[list[int]], interval: list[int]) -> list[list[int]]:
    """res holds merged intervals [start, end] sorted by start, and interval starts no earlier than res[-1] does. If
    res is non-empty and interval starts at or before res[-1]'s end, set res[-1]'s end, in place, to the larger of
    the two ends. Otherwise append interval. Return res. Example: add_interval([[1, 3]], [2, 5]) == [[1, 5]]."""
    if res and interval[0] <= res[-1][1]:
        res[-1][1] = max(res[-1][1], interval[1])
    else:
        res.append(interval)
    return res


if __name__ == "__main__":
    assert add_interval([], [1, 3]) == [[1, 3]]
    assert add_interval([[1, 3]], [2, 5]) == [[1, 5]]
    assert add_interval([[1, 3]], [3, 4]) == [[1, 4]]  # touching counts as overlapping
    assert add_interval([[1, 10]], [2, 5]) == [[1, 10]]  # inside: the end must not shrink
    assert add_interval([[1, 3]], [5, 6]) == [[1, 3], [5, 6]]
    res = [[0, 1], [2, 4]]
    assert add_interval(res, [4, 7]) is res and res == [[0, 1], [2, 7]]  # the same list, only its last group changed
