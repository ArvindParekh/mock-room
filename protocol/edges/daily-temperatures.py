r"""Days until warmer

id: daily-temperatures
order: 150
minutes: 3
problem: daily-temperatures
kinds: single, all-same, sorted, reversed, at-ends, large
example: days_until_warmer([73, 74, 75, 71, 72, 70]) == [1, 1, 0, 1, 0, 0]

prompt:
You get the daily temperatures for 1 to 100,000 days, each between 30 and 100. For each day, return how
many days you'd wait for a warmer one, or 0 if no later day is warmer.

    days_until_warmer([73, 74, 75, 71, 72, 70])  -> [1, 1, 0, 1, 0, 0]
"""


# --- reference ---
def days_until_warmer(temps: list[int]) -> list[int]:
    out = [0] * len(temps)
    stack = []
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] < t:
            j = stack.pop()
            out[j] = i - j
        stack.append(i)
    return out


# --- mutants ---
def ties_count_as_warmer(temps):
    """all-same: it pops while the earlier day is <= today, so an equal temperature counts as warmer: [70, 70, 70]
    gives [1, 1, 0]."""
    out = [0] * len(temps)
    stack = []
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] <= t:
            j = stack.pop()
            out[j] = i - j
        stack.append(i)
    return out


def scan_stops_short(temps):
    """sorted: its inner scan runs `range(i + 1, len(temps) - 1)`, so the last day is never anyone's warmer day:
    [30, 40, 50] gives [1, 0, 0]."""
    n = len(temps)
    out = [0] * n
    for i in range(n):
        for j in range(i + 1, n - 1):
            if temps[j] > temps[i]:
                out[i] = j - i
                break
    return out


def skips_last_day(temps):
    """at-ends: it loops over all but the last day (its answer is always 0), forgetting the last day can still be
    the warmer day for the ones before it: [60, 50, 70] gives [0, 0, 0]."""
    out = [0] * len(temps)
    stack = []
    for i in range(len(temps) - 1):
        while stack and temps[stack[-1]] < temps[i]:
            j = stack.pop()
            out[j] = i - j
        stack.append(i)
    return out


def pops_once(temps):
    """reversed: it pops the stack with `if` instead of `while`, so a warm day after a run of falling ones only
    answers the most recent: [60, 50, 40, 70] gives [0, 0, 1, 0]."""
    out = [0] * len(temps)
    stack = []
    for i, t in enumerate(temps):
        if stack and temps[stack[-1]] < t:
            j = stack.pop()
            out[j] = i - j
        stack.append(i)
    return out


def scans_forward(temps):
    """large: for each day it scans forward for a warmer one, O(n^2) when none comes: 100,000 days of the same
    temperature take minutes."""
    n = len(temps)
    out = [0] * n
    for i in range(n):
        for j in range(i + 1, n):
            if temps[j] > temps[i]:
                out[i] = j - i
                break
    return out


if __name__ == "__main__":
    assert days_until_warmer([50]) == [0]  # single
    assert days_until_warmer([70, 70, 70]) == [0, 0, 0]  # all-same
    assert days_until_warmer([30, 40, 50]) == [1, 1, 0]  # sorted
    assert days_until_warmer([90, 80, 70]) == [0, 0, 0]  # reversed
    assert days_until_warmer([60, 50, 40, 70]) == [3, 2, 1, 0]  # reversed
    assert days_until_warmer([60, 50, 70]) == [2, 1, 0]  # at-ends
    assert days_until_warmer([50] * 100_000) == [0] * 100_000  # large
