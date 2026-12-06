r"""First index in a sorted list

id: first-index
order: 50
minutes: 3
problem: find-first-and-last-position-of-element-in-sorted-array
kinds: empty, single, duplicates, no-answer, at-ends
example: first_index([1, 3, 5, 7, 9], 7) == 3

prompt:
You get a list of integers sorted in non-decreasing order and a target. Return the index of the first
occurrence of target in the list, or -1 if it isn't there. Aim for O(log n).

    first_index([1, 3, 5, 7, 9], 7)  -> 3
"""


# --- reference ---
def first_index(xs: list[int], target: int) -> int:
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(xs) and xs[lo] == target else -1


# --- mutants ---
def returns_any_match(xs, target):
    """duplicates: it returns the first mid that equals the target, which in a run of equal values is often not
    the first one: [4, 4, 4, 4] with 4 gives 1."""
    lo, hi = 0, len(xs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def finds_last(xs, target):
    """duplicates: it moves right past equal values (`<=`), which finds the last occurrence, not the first:
    [1, 2, 2, 2, 3] with 2 gives 3."""
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo - 1 if lo > 0 and xs[lo - 1] == target else -1


def insertion_point(xs, target):
    """no-answer: it checks lo is in range but never that xs[lo] is the target, so a missing value gives the index
    where it would go: [1, 3, 5] with 4 gives 2."""
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(xs) else -1


def reads_xs_lo(xs, target):
    """empty: it searches between 0 and len(xs) - 1 and then reads xs[lo], which doesn't exist for an empty list
    (IndexError)."""
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if xs[lo] == target else -1


def last_cell_unchecked(xs, target):
    """at-ends: it loops `while lo < hi` on a closed range, so the last candidate is never looked at: the target
    at index 0 or at the very end comes back -1."""
    lo, hi, found = 0, len(xs) - 1, -1
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] == target:
            found = mid
            hi = mid - 1
        elif xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return found


if __name__ == "__main__":
    assert first_index([], 3) == -1  # empty
    assert first_index([5], 5) == 0  # single
    assert first_index([5], 3) == -1  # single
    assert first_index([1, 2, 2, 2, 3], 2) == 1  # duplicates
    assert first_index([4, 4, 4, 4], 4) == 0  # duplicates
    assert first_index([1, 3, 5], 4) == -1  # no-answer
    assert first_index([1, 3, 5], 0) == -1  # no-answer
    assert first_index([1, 3, 5], 9) == -1  # no-answer
    assert first_index([1, 3, 5], 1) == 0  # at-ends
    assert first_index([1, 3, 5], 5) == 2  # at-ends
