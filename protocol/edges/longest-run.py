r"""Longest run under a limit

id: longest-run
order: 10
minutes: 3
problem:
kinds: empty, single, zero-target, whole, boundary, no-answer
example: longest_run([2, 1, 3, 1], 4) == 2

prompt:
You get a list of non-negative amounts and a non-negative limit. Return the length of the longest run of consecutive
amounts whose sum is at most the limit (0 if there is none).

    longest_run([2, 1, 3, 1], 4)  -> 2     ([2, 1] or [3, 1])
"""


# --- reference ---
def longest_run(amounts: list[int], limit: int) -> int:
    best = s = l = 0
    for r in range(len(amounts)):
        s += amounts[r]
        while s > limit:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best


# --- mutants ---
def starts_with_first(amounts, limit):
    """empty: it starts the window with amounts[0] before checking there is one, so an empty list raises IndexError."""
    best, s, l = 1, amounts[0], 0
    for r in range(1, len(amounts)):
        s += amounts[r]
        while s > limit:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best


def best_starts_at_one(amounts, limit):
    """single: it starts best at 1, assuming at least one amount fits, so [5] with a limit of 4 gives 1 instead of 0."""
    best, s, l = 1, 0, 0
    for r in range(len(amounts)):
        s += amounts[r]
        while s > limit:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best if amounts else 0


def strict_limit(amounts, limit):
    """boundary: it shrinks while the sum is >= the limit, so a run that sums to exactly the limit never counts."""
    best = s = l = 0
    for r in range(len(amounts)):
        s += amounts[r]
        while s >= limit and l <= r:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best


def skips_last(amounts, limit):
    """whole: `range(len(amounts) - 1)` never reaches the last amount, so when everything fits it's one short."""
    best = s = l = 0
    for r in range(len(amounts) - 1):
        s += amounts[r]
        while s > limit:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best


def never_empties(amounts, limit):
    """zero-target: it shrinks only while `l < r`, so the window always keeps one amount; a limit of 0 gives 1."""
    best = s = l = 0
    for r in range(len(amounts)):
        s += amounts[r]
        while s > limit and l < r:
            s -= amounts[l]
            l += 1
        best = max(best, r - l + 1)
    return best


if __name__ == "__main__":
    assert longest_run([2, 1, 3, 1], 4) == 2  # boundary
    assert longest_run([], 4) == 0  # empty
    assert longest_run([5], 4) == 0  # single
    assert longest_run([3], 4) == 1  # single
    assert longest_run([1, 1, 1], 0) == 0  # zero-target
    assert longest_run([0, 0, 1], 0) == 2  # zero-target
    assert longest_run([1, 2, 3], 10) == 3  # whole
    assert longest_run([2, 2], 4) == 2  # boundary
    assert longest_run([5, 6, 7], 4) == 0  # no-answer
