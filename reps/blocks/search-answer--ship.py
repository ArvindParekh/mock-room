"""Smallest ship that makes the deadline

id: search-answer--ship
variant of: search-answer
order: 120
patterns: search-answer
needs: first-true
minutes: 6
problem: capacity-to-ship-packages-within-d-days

shape: Same first-true search over the answer, here the ship's capacity, but the bounds and the check change. The
ship must hold the heaviest package, so l starts at max(weights), and r = sum(weights) ships everything in one day.
The check loads packages greedily in order: fill today's ship until the next package doesn't fit, then start a new
day.

key lines:
- `l, r = max(weights), sum(weights)`: below the heaviest package nothing ships, and the total always ships in one
  day.
- `if curCap + w > cap: ships += 1` and `curCap = 0`, then `curCap += w`: a package that doesn't fit starts the
  next day's load.
- `ships, curCap = 1, 0` counts the first day before any package is loaded.

mistakes:
- Pasting Koko, with `hours += math.ceil(p / k)` and `r = max(piles)`, treats each package as its own job and never
  tries a ship bigger than the heaviest package: `[1, 2, ..., 10]` in 5 days gives 10 instead of 15. Here one day
  carries several packages in a row.
- Starting at `l = 1` as Koko does: below the heaviest package the greedy count doesn't notice that a package can't
  fit, so `[1, 10]` in 2 days gives 1 instead of 10.
- `ships, curCap = 0, 0` forgets the first day, so every count is one short and the capacity comes out too small.
"""


# --- task ---
def ship_within_days(weights: list[int], days: int) -> int:
    """weights[i] is the weight of package i (each at least 1), and the packages ship in this order. Each day the
    ship takes the next packages in line, as many as fit within its capacity. Return the smallest capacity that ships
    every package within days days, where 1 <= days <= len(weights).
    Example: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], days 5 -> 15."""
    l, r = max(weights), sum(weights)
    while l < r:
        cap = (l + r) // 2
        ships, curCap = 1, 0
        for w in weights:
            if curCap + w > cap:
                ships += 1  # this package starts a new day
                curCap = 0
            curCap += w
        if ships <= days:
            r = cap
        else:
            l = cap + 1
    return l


if __name__ == "__main__":
    assert ship_within_days([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15
    assert ship_within_days([3, 2, 2, 4, 1, 4], 3) == 6
    assert ship_within_days([1, 2, 3, 1, 1], 4) == 3  # one day can carry two packages
    assert ship_within_days([5], 1) == 5
    assert ship_within_days([1, 10], 2) == 10  # nothing smaller than the heaviest package works
    assert ship_within_days([4, 4, 4], 1) == 12  # one day: everything at once
    assert ship_within_days([4, 4, 4], 3) == 4
    assert ship_within_days([1, 1, 1, 1], 2) == 2
    assert ship_within_days([7, 2, 5, 10, 8], 2) == 18
