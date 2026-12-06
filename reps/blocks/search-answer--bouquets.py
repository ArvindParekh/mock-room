"""Earliest day for m bouquets

id: search-answer--bouquets
variant of: search-answer
order: 120
patterns: search-answer
needs: first-true
minutes: 7
problem: minimum-number-of-days-to-make-m-bouquets

shape: Same first-true search over the answer, here the day: once m bouquets can be made they still can on every
later day. Two things change. The answer may not exist at all, and the check counts runs of bloomed flowers that
sit next to each other, not a sum.

key lines:
- `if m * k > len(bloomDay): return -1` comes first: with too few flowers no day works, and the search would still
  return some day.
- `run += 1` for a bloomed flower and `run = 0` for one that hasn't bloomed: only neighbors share a bouquet.
- `if run == k: bouquets += 1` and `run = 0`: a finished bouquet uses its flowers up, so the next one starts from
  zero.

mistakes:
- Pasting Koko's search without the -1 check returns a day even when there aren't enough flowers:
  `[1, 10, 3, 10, 2]` with m = 3 and k = 2 needs 6 flowers, and there are 5.
- Counting all the bloomed flowers (`bloomed // k`) ignores that a bouquet's flowers must be neighbors:
  `[7, 7, 7, 7, 12, 7, 7]` with m = 2 and k = 3 is 12, not 7.
- Forgetting `run = 0` after a bouquet: the run keeps growing past k and the next bouquet is never counted, so
  `[1, 1, 1, 1, 9]` with m = 2 and k = 2 gives 9 instead of 1.
"""


# --- task ---
def min_days(bloomDay: list[int], m: int, k: int) -> int:
    """Flower i blooms on day bloomDay[i] and stays bloomed. A bouquet takes k flowers that are next to each other in
    the list, and a flower can be in only one bouquet. Return the earliest day on which m bouquets can be made, or -1
    if that never happens. bloomDay is non-empty and m, k >= 1. Example: [1, 10, 3, 10, 2], m = 3, k = 1 -> 3."""
    if m * k > len(bloomDay):
        return -1  # not enough flowers, whatever the day

    l, r = min(bloomDay), max(bloomDay)
    while l < r:
        day = (l + r) // 2
        bouquets, run = 0, 0
        for b in bloomDay:
            if b <= day:
                run += 1
                if run == k:
                    bouquets += 1
                    run = 0
            else:
                run = 0  # a flower not yet bloomed breaks the run
        if bouquets >= m:
            r = day
        else:
            l = day + 1
    return l


if __name__ == "__main__":
    assert min_days([1, 10, 3, 10, 2], 3, 1) == 3
    assert min_days([1, 10, 3, 10, 2], 3, 2) == -1  # 6 flowers needed, 5 exist
    assert min_days([7, 7, 7, 7, 12, 7, 7], 2, 3) == 12  # a bouquet's flowers must be neighbors
    assert min_days([5], 1, 1) == 5
    assert min_days([1, 1, 1, 1, 9], 2, 2) == 1  # a finished bouquet starts a new run
    assert min_days([1000000000, 1000000000], 1, 1) == 1000000000
    assert min_days([1, 10, 2, 9, 3, 8, 4, 7, 5, 6], 4, 2) == 9
    assert min_days([3, 1, 2], 1, 3) == 3
    assert min_days([2, 4, 1, 3], 2, 2) == 4
