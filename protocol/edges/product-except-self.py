r"""Product of all the others

id: product-except-self
order: 70
minutes: 3
problem: product-of-array-except-self
kinds: zeros, two, negatives, large
example: product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6]

prompt:
You get a list of 2 to 100,000 integers, each between -30 and 30. Return a list of the same length where
position i holds the product of every number except the one at position i. The product of any run of the
numbers fits in a 32-bit integer.

    product_except_self([1, 2, 3, 4])  -> [24, 12, 8, 6]
"""
import math


# --- reference ---
def product_except_self(nums: list[int]) -> list[int]:
    out = [1] * len(nums)
    left = 1
    for i in range(len(nums)):
        out[i] = left
        left *= nums[i]
    right = 1
    for i in range(len(nums) - 1, -1, -1):
        out[i] *= right
        right *= nums[i]
    return out


# --- mutants ---
def divides_total(nums):
    """zeros: it divides the product of everything by each number, so a single 0 raises ZeroDivisionError."""
    total = math.prod(nums)
    return [total // x for x in nums]


def zero_means_all_zero(nums):
    """zeros: it treats any 0 as making every answer 0, but the 0's own position gets the product of the others:
    [2, 0, 3] should give [0, 6, 0]."""
    if 0 in nums:
        return [0] * len(nums)
    total = math.prod(nums)
    return [total // x for x in nums]


def zeros_get_the_rest(nums):
    """zeros: it gives every 0 the product of the non-zero numbers, but with two 0s every product includes a 0:
    [0, 0, 3] should give [0, 0, 0], not [3, 3, 0]."""
    rest = math.prod(x for x in nums if x != 0)
    if 0 in nums:
        return [rest if x == 0 else 0 for x in nums]
    return [rest // x for x in nums]


def one_zero_case(nums):
    """zeros: it handles exactly one 0 and divides otherwise, so two 0s fall through to the division and raise
    ZeroDivisionError."""
    if nums.count(0) == 1:
        rest = math.prod(x for x in nums if x != 0)
        return [rest if x == 0 else 0 for x in nums]
    total = math.prod(nums)
    return [total // x for x in nums]


def multiplies_the_rest(nums):
    """large: for each position it multiplies all the other numbers again, O(n^2): 100,000 numbers take minutes."""
    return [math.prod(nums[:i] + nums[i + 1:]) for i in range(len(nums))]


if __name__ == "__main__":
    assert product_except_self([2, 0, 3]) == [0, 6, 0]  # zeros
    assert product_except_self([0, 0, 3]) == [0, 0, 0]  # zeros
    assert product_except_self([5, 7]) == [7, 5]  # two
    assert product_except_self([-1, 2, -3]) == [-6, 3, -2]  # negatives
    assert product_except_self([1] * 100_000) == [1] * 100_000  # large
