"""Binary search over the answer

id: search-answer
order: 120
patterns: search-answer
needs: first-true
minutes: 5
problem: koko-eating-bananas

shape: Don't search the piles: search the speed. Any speed that's fast enough stays fast enough as it grows, so
"can she finish at speed k?" is false and then true, and the answer is the first true. That's the first-true
template over k from 1 to max(piles).

key lines:
- `l, r = 1, max(piles)`: at speed max(piles) every pile takes one hour, and since h >= len(piles) that always
  works, so the answer is never bigger.
- `hours += math.ceil(p / k)` counts the hours for one pile, rounding up: a pile of 3 at speed 2 takes 2 hours.
  `(p + k - 1) // k` gives the same in integers.
- `if hours <= h: r = k` (k works, and a smaller one might too) `else: l = k + 1`, then `return l`.

mistakes:
- Binary searching over the piles or their indices. The piles don't need sorting; the thing you search is the speed
  k.
- `p // k` rounds down, so a pile of 3 at speed 2 counts as 1 hour and the speed comes out too slow. Use
  `math.ceil(p / k)` or `(p + k - 1) // k`.
- The bounds: start `l` at 1, because speed 0 divides by zero, and end `r` at `max(piles)`. `r = min(piles)` is too
  small whenever h is tight.
- `hours < h` instead of `hours <= h` rejects a speed that finishes exactly on time: `[3, 6, 7, 11]` with h = 8
  takes 8 hours at speed 4, and 4 is the answer.
"""
import math


# --- task ---
def min_eating_speed(piles: list[int], h: int) -> int:
    """piles[i] is the number of bananas in pile i (each at least 1). Each hour you pick one pile and eat up to k
    bananas from it; if it has fewer than k you finish it and wait out the hour. Return the smallest integer k that
    finishes every pile within h hours, where len(piles) <= h. Example: [3, 6, 7, 11], h = 8 -> 4."""
    l, r = 1, max(piles)
    while l < r:
        k = (l + r) // 2
        hours = 0
        for p in piles:
            hours += math.ceil(p / k)
        if hours <= h:
            r = k
        else:
            l = k + 1
    return l


if __name__ == "__main__":
    assert min_eating_speed([3, 6, 7, 11], 8) == 4  # 8 hours exactly is on time
    assert min_eating_speed([30, 11, 23, 4, 20], 5) == 30  # one hour per pile: the biggest pile
    assert min_eating_speed([30, 11, 23, 4, 20], 6) == 23
    assert min_eating_speed([1], 1) == 1
    assert min_eating_speed([3], 1) == 3
    assert min_eating_speed([3], 2) == 2  # 3 at speed 2 is 2 hours: round up
    assert min_eating_speed([3], 3) == 1
    assert min_eating_speed([5, 5, 5, 5], 20) == 1
    assert min_eating_speed([1000000000], 2) == 500000000
    assert min_eating_speed([312884470], 312884469) == 2
