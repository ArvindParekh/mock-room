r"""Largest sum of a run

id: max-subarray
order: 60
minutes: 3
problem: maximum-subarray
kinds: single, negatives, zeros, whole, at-ends
example: max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6

prompt:
You get a non-empty list of integers. Return the largest sum of a run of one or more consecutive numbers.

    max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4])  -> 6     ([4, -1, 2, 1])
"""


# --- reference ---
def max_subarray(nums: list[int]) -> int:
    best = cur = nums[0]
    for x in nums[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return best


# --- mutants ---
def starts_at_zero(nums):
    """negatives: it starts best and the running sum at 0, so when every number is negative it answers 0, a sum
    no run has."""
    best = cur = 0
    for x in nums:
        cur = max(0, cur + x)
        best = max(best, cur)
    return best


def zero_best_is_unset(nums):
    """zeros: it treats a best of 0 as not set yet (`if not best`), so a later, smaller sum replaces it: [0, -2]
    gives -2."""
    best = cur = None
    for x in nums:
        cur = x if cur is None else max(x, cur + x)
        if not best or cur > best:
            best = cur
    return best


def best_from_second(nums):
    """single: best starts at minus infinity and is only updated from the second number on, so [7] gives -inf and
    a run that is just the first number is never counted."""
    best, cur = float("-inf"), nums[0]
    for x in nums[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return best


def stops_before_last(nums):
    """at-ends: `range(1, len(nums) - 1)` never reaches the last number, so a best run that ends there is missed:
    [-3, -1, 10] gives -1."""
    best = cur = nums[0]
    for i in range(1, len(nums) - 1):
        cur = max(nums[i], cur + nums[i])
        best = max(best, cur)
    return best


def restarts_on_bigger(nums):
    """whole: it starts a new run whenever x beats the running sum, not when x beats running sum + x, so [1, 2, 3]
    restarts twice and gives 3 instead of 6."""
    best = cur = nums[0]
    for x in nums[1:]:
        cur = x if x > cur else cur + x
        best = max(best, cur)
    return best


if __name__ == "__main__":
    assert max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6  # negatives
    assert max_subarray([7]) == 7  # single
    assert max_subarray([-4]) == -4  # single
    assert max_subarray([-3, -1, -2]) == -1  # negatives
    assert max_subarray([0, -1, 0]) == 0  # zeros
    assert max_subarray([0, -2]) == 0  # zeros
    assert max_subarray([1, 2, 3]) == 6  # whole
    assert max_subarray([5, -10, 1]) == 5  # at-ends
    assert max_subarray([-3, -1, 10]) == 10  # at-ends
