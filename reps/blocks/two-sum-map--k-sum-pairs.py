"""Count pairs that use each number once

id: two-sum-map--k-sum-pairs
variant of: two-sum-map
order: 10
patterns: hashmap
needs:
minutes: 4
problem: max-number-of-k-sum-pairs

shape: Same walk and the same partner lookup, `k - n`, but you count pairs, and each number can be in only one
pair. So the dict counts the numbers still waiting for a partner: a match uses one of them up, and a number that
finds no partner joins the wait.

key lines:
- `if count.get(diff, 0) > 0:` a partner is waiting only while its count is above 0. A key whose count fell to 0 is
  still in the dict, so `diff in count` isn't enough.
- `count[diff] -= 1` and `res += 1` use the partner up. The current number is used too, so it isn't stored.
- `else: count[n] = 1 + count.get(n, 0)` stores a count, not an index, because equal values can wait together.

mistakes:
- Pasting two-sum's dict of value -> index and adding 1 whenever `diff in prevMap` puts one number in many pairs:
  `[3, 3, 3]` with k = 6 gives 2, but after one pair only a single 3 is left.
- Checking `diff in count` instead of `count.get(diff, 0) > 0` matches a partner that was already used:
  `[2, 4, 4]` with k = 6 gives 2, not 1.
- Storing the number even after it found a partner lets it pair again: `[3, 3, 3, 3]` with k = 6 gives 3, not 2.
"""


# --- task ---
def max_operations(nums: list[int], k: int) -> int:
    """One operation removes two numbers from nums whose sum is k. Return the largest number of operations you can
    make. nums is non-empty and may hold negatives. Example: [1, 2, 3, 4], k = 5 -> 2; [3, 1, 3, 4, 3], k = 6 -> 1."""
    count = {}  # value -> how many copies are waiting for a partner
    res = 0
    for n in nums:
        diff = k - n
        if count.get(diff, 0) > 0:
            count[diff] -= 1
            res += 1
        else:
            count[n] = 1 + count.get(n, 0)
    return res


if __name__ == "__main__":
    assert max_operations([1, 2, 3, 4], 5) == 2
    assert max_operations([3, 1, 3, 4, 3], 6) == 1
    assert max_operations([3, 3, 3], 6) == 1  # each 3 can be in one pair only
    assert max_operations([3, 3, 3, 3], 6) == 2
    assert max_operations([2, 4, 4], 6) == 1  # the 2 is used up after the first 4
    assert max_operations([1], 2) == 0
    assert max_operations([5, 5], 10) == 1
    assert max_operations([-1, 1, 0, 0, 2, -2], 0) == 3
    assert max_operations([1, 1, 1, 1], 5) == 0
