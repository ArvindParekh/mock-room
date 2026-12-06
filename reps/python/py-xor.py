r"""Find the lonely number with XOR

id: py-xor
order: 300
minutes: 1
why here: XOR is `^` in Python, and `x ^ x == 0` is the property behind the single-number problems.
signals: \bxor\b|`\^`|\^=

shape: XOR every number into one running value. Each pair cancels itself out, so only the single number is left.

key lines:
- `res ^= x`: `x ^ x == 0` and `0 ^ x == x`, and the order doesn't matter, so the pairs vanish wherever they are.
- `res = 0` to start, because 0 changes nothing under XOR.

mistakes:
- `res ^ x` without the `=` computes a value and throws it away, so res stays 0. Write `res ^= x`.
- Starting at `res = nums[0]` and then XORing all of nums uses the first number twice, which cancels it. Start at 0.
"""


# --- task ---
def lonely(nums: list[int]) -> int:
    """Every value in nums appears exactly twice, except one value that appears once. Return that value.
    Example: lonely([4, 1, 2, 1, 2]) == 4."""
    res = 0
    for x in nums:
        res ^= x
    return res


if __name__ == "__main__":
    assert lonely([4, 1, 2, 1, 2]) == 4
    assert lonely([7]) == 7
    assert lonely([2, 2, 1]) == 1
    assert lonely([-1, 5, 5]) == -1  # negatives work too
    assert lonely([0, 3, 3]) == 0
    assert lonely([9, 1, 9, 1, 6]) == 6
