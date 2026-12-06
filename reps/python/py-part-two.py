r"""Add Part 2 as its own def and leave Part 1 alone

id: py-part-two
order: 510
minutes: 2
why here: Deleting the code and starting over in a multi-part round leaves Part 1's function undefined, and every Part 1 test
fails with a NameError.
signals: NameError: name '\w+' is not defined.{0,80}part|let me delete (all|everything)|delet(e|ing) (part ?(1|one)|the first (function|part))|rewr(ite|ote) (part ?(1|one)|the first (function|part))|(part ?(1|one)|first function).{0,30}(gone|missing|broke|overwr)

shape: Part 1 is solved and checked, so it stays exactly as it is. The follow-up gets a new def under the exact name
the pad asks for, below Part 1, and you run both parts' examples before you say you're done.

key lines:
- `def double_covered_minutes(meetings):` is a new def under Part 1, spelled the way the pad spells it.
- `counts[m] = counts.get(m, 0) + 1` counts how many meetings cover each minute. A set can only tell you whether a minute was seen, not how many times.
- `sum(1 for c in counts.values() if c >= 2)` counts each minute once, however many meetings cover it.

mistakes:
- Deleting Part 1 and rewriting it as Part 2 means `covered_minutes` no longer exists and every Part 1 test raises NameError. Add the new def below and don't touch the first one.
- A name that's close but not exact, like `double_covered`, means the checker can't find the function and raises NameError. Copy the name from the pad.
- Reusing Part 1's set and adding 1 every time a minute shows up again counts a minute twice when three meetings cover it. Count per minute, then count the minutes where the count is >= 2.
"""


# --- given ---
def covered_minutes(meetings: list[tuple[int, int]]) -> int:
    """Part 1 (solved and checked): how many minutes at least one meeting covers. A meeting (start, end) covers the
    minutes start, start + 1, ..., end - 1."""
    minutes = set()
    for start, end in meetings:
        for m in range(start, end):
            minutes.add(m)
    return len(minutes)


# --- task ---
def double_covered_minutes(meetings: list[tuple[int, int]]) -> int:
    """Part 2: return how many minutes at least two meetings cover. Write it as a new function and leave
    covered_minutes exactly as it is, because both get tested. meetings is a list of (start, end) int pairs with
    0 <= start < end, and a meeting covers start up to end - 1. It may be empty, and meetings can repeat or overlap.
    Example: double_covered_minutes([(0, 5), (3, 8)]) == 2 (minutes 3 and 4), while covered_minutes gives 8."""
    counts = {}
    for start, end in meetings:
        for m in range(start, end):
            counts[m] = counts.get(m, 0) + 1
    return sum(1 for c in counts.values() if c >= 2)


if __name__ == "__main__":
    assert (covered_minutes([(0, 5), (3, 8)]), double_covered_minutes([(0, 5), (3, 8)])) == (8, 2)
    assert (covered_minutes([(0, 5)]), double_covered_minutes([(0, 5)])) == (5, 0)
    assert (covered_minutes([]), double_covered_minutes([])) == (0, 0)
    assert (covered_minutes([(0, 2), (5, 7)]), double_covered_minutes([(0, 2), (5, 7)])) == (4, 0)
    assert (covered_minutes([(1, 4), (2, 3)]), double_covered_minutes([(1, 4), (2, 3)])) == (3, 1)
    assert (covered_minutes([(0, 3), (0, 3), (0, 3)]), double_covered_minutes([(0, 3), (0, 3), (0, 3)])) == (3, 3)  # triple coverage counts once
    assert (covered_minutes([(0, 10), (2, 4), (3, 6)]), double_covered_minutes([(0, 10), (2, 4), (3, 6)])) == (10, 4)
