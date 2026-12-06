"""Insert an interval into a sorted list

id: merge-intervals--insert
variant of: merge-intervals
order: 430
patterns: intervals
needs:
minutes: 5
problem: insert-interval

shape: Same overlap rule as Merge Intervals, but the list is already sorted and already merged, and only the one
new interval can overlap anything. So there is no sort and no `res[-1]` group: walk the list once, and each
interval is in one of three places compared with the new one. Wholly before it: copy it. Wholly after it: the new
one goes in now, followed by everything that's left. Overlapping it: swallow it into the new one (smaller start,
larger end) and keep going, because the next interval may overlap the grown one too.

key lines:
- `if new_interval[1] < intervals[i][0]:` the new one ends before this one starts, so nothing later can touch it:
  `res.append(new_interval)` then `return res + intervals[i:]`.
- `elif new_interval[0] > intervals[i][1]:` the new one starts after this one ends: `res.append(intervals[i])`.
- `else: new_interval = [min(...), max(...)]`: an overlap grows the new interval and appends nothing yet.
- `res.append(new_interval)` after the loop: when no interval came after it, the new one goes last.

mistakes:
- Pasting Merge Intervals without its sort, reasoning that the list is sorted already: once you append
  `new_interval` at the end, it isn't. The sweep only compares with the last group, so [4, 8] at the end of
  [[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]] is swallowed by [12, 16]. Appending and sorting again does work,
  but it's O(n log n) where one O(n) pass is what's being asked.
- Appending the grown interval as soon as it overlaps one interval splits it: [2, 8] into [[1, 3], [4, 6],
  [7, 9]] must give one interval [1, 9]. Keep growing `new_interval` and append it only when something comes after
  it, or after the loop.
- Forgetting `res.append(new_interval)` after the loop loses the new interval whenever it goes last or overlaps the
  last one, and always when the list is empty.
- Touching intervals overlap here too, so both "no overlap" tests are strict: `<` and `>`. With `<=`, [5, 7] next
  to [1, 5] stays separate instead of giving [1, 7].
"""


# --- task ---
def insert_interval(intervals: list[list[int]], new_interval: list[int]) -> list[list[int]]:
    """intervals is a list of [start, end] (start <= end), sorted by start, and no two of them overlap or touch; it
    may be empty. Insert new_interval, merging it with every interval it overlaps (touching ones like [1, 2] and
    [2, 3] count as overlapping), and return the result, still sorted. Example: [[1, 3], [6, 9]] with [2, 5]
    gives [[1, 5], [6, 9]]."""
    res = []
    for i in range(len(intervals)):
        if new_interval[1] < intervals[i][0]:
            res.append(new_interval)
            return res + intervals[i:]
        elif new_interval[0] > intervals[i][1]:
            res.append(intervals[i])
        else:
            new_interval = [min(new_interval[0], intervals[i][0]), max(new_interval[1], intervals[i][1])]
    res.append(new_interval)
    return res


if __name__ == "__main__":
    assert insert_interval([[1, 3], [6, 9]], [2, 5]) == [[1, 5], [6, 9]]
    assert insert_interval([[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], [4, 8]) == [[1, 2], [3, 10], [12, 16]]
    assert insert_interval([], [5, 7]) == [[5, 7]]  # empty list
    assert insert_interval([[1, 5]], [6, 8]) == [[1, 5], [6, 8]]  # goes last
    assert insert_interval([[3, 5]], [1, 2]) == [[1, 2], [3, 5]]  # goes first
    assert insert_interval([[1, 5]], [5, 7]) == [[1, 7]]  # touching on the right
    assert insert_interval([[3, 5]], [1, 3]) == [[1, 5]]  # touching on the left
    assert insert_interval([[1, 3], [4, 6], [7, 9]], [2, 8]) == [[1, 9]]  # swallows three
    assert insert_interval([[1, 5]], [2, 3]) == [[1, 5]]  # sits inside
    assert insert_interval([[-5, -3], [0, 2], [6, 8]], [-4, 1]) == [[-5, 2], [6, 8]]  # negatives
