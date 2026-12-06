"""Find a nearby repeat with a dict

id: two-sum-map--within-k
variant of: two-sum-map
order: 10
patterns: hashmap
needs:
minutes: 3
problem: contains-duplicate-ii

shape: Same single pass with a dict of value -> index, but you look up the number itself, not a partner, and a
match only counts if the earlier copy is at most k positions back. Keep each value's latest index: the nearest
earlier copy is the only one that can be close enough.

key lines:
- `if n in prevMap and i - prevMap[n] <= k: return True` looks up the same value, not `target - n`, and checks how
  far back it was.
- `prevMap[n] = i` runs on every step, even when n is already a key, so the dict always holds the most recent index.
- `return False` after the loop: unlike two-sum, an answer isn't guaranteed.

mistakes:
- Pasting two-sum's lookup, `if n in prevMap: return True`, ignores the distance: in `[1, 2, 3, 1]` with k = 2 the
  two 1s are 3 apart, so the answer is False.
- Storing only the first index (`if n not in prevMap: prevMap[n] = i`) measures from the oldest copy: in
  `[1, 0, 1, 1]` with k = 1 the last two 1s are neighbors, but every check measures from index 0.
- `i - prevMap[n] < k` is one too strict: two copies exactly k apart count, so `[1, 2, 1]` with k = 2 is True.
- Leaving out `return False` returns None when there is no nearby repeat.
"""


# --- task ---
def contains_nearby_duplicate(nums: list[int], k: int) -> bool:
    """Return True if two different positions i and j of nums hold the same value and abs(i - j) <= k, otherwise
    False. nums is non-empty and k >= 0. Example: [1, 2, 3, 1], k = 3 -> True; with k = 2 -> False."""
    prevMap = {}  # value -> the latest index where it appeared
    for i, n in enumerate(nums):
        if n in prevMap and i - prevMap[n] <= k:
            return True
        prevMap[n] = i
    return False


if __name__ == "__main__":
    assert contains_nearby_duplicate([1, 2, 3, 1], 3) is True
    assert contains_nearby_duplicate([1, 2, 3, 1], 2) is False  # a repeat, but too far apart
    assert contains_nearby_duplicate([1, 0, 1, 1], 1) is True  # measure from the latest copy
    assert contains_nearby_duplicate([1, 2, 1], 2) is True  # exactly k apart counts
    assert contains_nearby_duplicate([1], 0) is False
    assert contains_nearby_duplicate([1, 1], 0) is False  # two positions are at least 1 apart
    assert contains_nearby_duplicate([1, 2, 3, 1, 2, 3], 2) is False
    assert contains_nearby_duplicate([-1, -1], 1) is True
    assert contains_nearby_duplicate([5, 6, 7], 5) is False  # no repeat at all
