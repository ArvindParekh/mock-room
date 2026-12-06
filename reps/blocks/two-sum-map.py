"""Find a pair with a dict

id: two-sum-map
order: 10
patterns: hashmap
needs:
minutes: 2
problem: two-sum

shape: Walk the list once. For each number, the partner it needs is `target - n`: if you have already seen that
partner, return both indices; if not, remember this number's index and move on.

key lines:
- `prevMap = {}` maps a value to the index where you saw it, so "have I seen this value?" is one O(1) lookup.
- `if diff in prevMap: return [prevMap[diff], i]` looks only at earlier numbers. The earlier index is the one in the
  dict, so it goes first.
- `prevMap[n] = i` comes after the check, at the bottom of the loop, so a number is never paired with itself.

mistakes:
- Looking for a "hashmap" type: Python's hash map is the built-in dict. `{}` makes one, `d[key] = value` stores,
  `key in d` checks, and `d.get(key, 0)` reads with a default.
- Storing `prevMap[n] = i` before the check pairs a number with itself: `[3, 2, 4]` with target 6 returns `[0, 0]`.
- Returning `[i, prevMap[diff]]` puts the later index first. The index from the dict is always the earlier one.
"""


# --- task ---
def two_sum(nums: list[int], target: int) -> list[int]:
    """Return the indices of the two numbers in nums that add up to target, smaller index first. There is exactly one
    such pair, and the same position can't be used twice. Example: [2, 7, 11, 15], target 9 -> [0, 1]."""
    prevMap = {}  # value -> index
    for i, n in enumerate(nums):
        diff = target - n
        if diff in prevMap:
            return [prevMap[diff], i]
        prevMap[n] = i


if __name__ == "__main__":
    assert two_sum([2, 7, 11, 15], 9) == [0, 1]
    assert two_sum([1, 2], 3) == [0, 1]  # the smallest input
    assert two_sum([3, 2, 4], 6) == [1, 2]  # 3 + 3 would use index 0 twice
    assert two_sum([3, 3], 6) == [0, 1]  # equal values at two positions
    assert two_sum([-1, -2, -3, -4, -5], -8) == [2, 4]
    assert two_sum([0, 4, 3, 0], 0) == [0, 3]
    assert two_sum([1, 5, 9, 3], 12) == [2, 3]  # the pair is at the end
    assert two_sum([5, 1, 7, 2], 7) == [0, 3]
