r"""Two numbers that add up

id: two-sum
order: 130
minutes: 3
problem: two-sum
kinds: duplicates, negatives, zeros, at-ends, reuse
example: two_sum([5, 1, 8, 4, 9], 12) == [2, 3]

prompt:
You get a list of integers and a target. Exactly one pair of positions i < j has
nums[i] + nums[j] == target. Return [i, j].

    two_sum([5, 1, 8, 4, 9], 12)  -> [2, 3]     (8 + 4)
"""


# --- reference ---
def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for j, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], j]
        seen[x] = j
    return []


# --- mutants ---
def excludes_equal_values(nums, target):
    """duplicates: to avoid using one number twice it skips a partner with the same *value*, so [3, 3] with
    target 6 finds nothing."""
    index = {x: i for i, x in enumerate(nums)}
    for i, x in enumerate(nums):
        y = target - x
        if y in index and y != x:
            return sorted([i, index[y]])
    return []


def pairs_with_itself(nums, target):
    """reuse: it looks partners up in a map of every number without checking the partner is a different
    position, so in [3, 2, 4] with target 6 it pairs the 3 with itself: [0, 0]."""
    index = {x: i for i, x in enumerate(nums)}
    for i, x in enumerate(nums):
        if target - x in index:
            return [i, index[target - x]]
    return []


def skips_too_big(nums, target):
    """negatives: it skips any number bigger than the target as too big to be in the pair, which is only true
    without negatives: [-3, 4, 1] with target -2 skips the 1."""
    seen = {}
    for j, x in enumerate(nums):
        if x > target:
            continue
        if target - x in seen:
            return [seen[target - x], j]
        seen[x] = j
    return []


def index_truthiness(nums, target):
    """at-ends: it tests the partner's index with `if i:`, and index 0 is falsy, so a pair that starts at the
    very first number is never found."""
    seen = {}
    for j, x in enumerate(nums):
        i = seen.get(target - x)
        if i:
            return [i, j]
        seen[x] = j
    return []


def inner_loop_short(nums, target):
    """at-ends: its inner loop runs `range(i + 1, len(nums) - 1)`, so the last number is never a partner."""
    for i in range(len(nums)):
        for j in range(i + 1, len(nums) - 1):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []


if __name__ == "__main__":
    assert two_sum([3, 3], 6) == [0, 1]  # duplicates
    assert two_sum([3, 2, 4], 6) == [1, 2]  # reuse
    assert two_sum([-3, 4, 1], -2) == [0, 2]  # negatives
    assert two_sum([0, 4, 3, 0], 0) == [0, 3]  # zeros
    assert two_sum([2, 7, 11, 15], 9) == [0, 1]  # at-ends
    assert two_sum([1, 6, 3, 9], 12) == [2, 3]  # at-ends
