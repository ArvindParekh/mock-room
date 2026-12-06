r"""Merge overlapping intervals

id: merge-intervals
order: 40
minutes: 3
problem: merge-intervals
kinds: empty, single, touching, nested, unsorted
example: merge([[1, 3], [2, 6], [8, 10]]) == [[1, 6], [8, 10]]

prompt:
You get a list of intervals, each [start, end] with start <= end. Two intervals overlap if they share at
least one point. Merge every group of overlapping intervals into one interval, and return the merged
intervals sorted by start.

    merge([[1, 3], [2, 6], [8, 10]])  -> [[1, 6], [8, 10]]
"""


# --- reference ---
def merge(intervals: list[list[int]]) -> list[list[int]]:
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


# --- mutants ---
def starts_with_first(intervals):
    """empty: it starts the output with the first interval before checking there is one, so [] raises IndexError."""
    ordered = sorted(intervals)
    out = [list(ordered[0])]
    for start, end in ordered[1:]:
        if start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


def strict_overlap(intervals):
    """touching: it merges only when start < the last end, so [1, 2] and [2, 3], which share the point 2, stay
    apart."""
    out = []
    for start, end in sorted(intervals):
        if out and start < out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


def takes_new_end(intervals):
    """nested: on overlap it sets the end to the new interval's end instead of the larger one, so [1, 10] and
    [2, 3] merge into [1, 3]."""
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = end
        else:
            out.append([start, end])
    return out


def checks_previous(intervals):
    """nested: it compares each start with the previous interval's end, not the merged one's, so in
    [[1, 10], [2, 3], [4, 5]] the [4, 5] looks separate."""
    ordered = sorted(intervals)
    out = []
    for i, (start, end) in enumerate(ordered):
        if i > 0 and start <= ordered[i - 1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


def never_sorts(intervals):
    """unsorted: it never sorts, so it only compares each interval with the one before it in the order given: in
    [[8, 10], [1, 3], [2, 6]] every later start is <= 10, so both get swallowed into [8, 10]."""
    out = []
    for start, end in intervals:
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


if __name__ == "__main__":
    assert merge([]) == []  # empty
    assert merge([[4, 7]]) == [[4, 7]]  # single
    assert merge([[1, 2], [2, 3]]) == [[1, 3]]  # touching
    assert merge([[1, 10], [2, 3]]) == [[1, 10]]  # nested
    assert merge([[1, 10], [2, 3], [4, 5]]) == [[1, 10]]  # nested
    assert merge([[8, 10], [1, 3], [2, 6]]) == [[1, 6], [8, 10]]  # unsorted
