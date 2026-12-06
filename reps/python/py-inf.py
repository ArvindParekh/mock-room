r"""Start a running minimum at infinity

id: py-inf
order: 340
minutes: 1
why here: `float("inf")` is how a running minimum starts, so the first real value always wins.
signals: float\(['\"]-?inf|math\.inf|infinity

shape: Start the answer at `float("inf")`, which is bigger than any number, and lower it with `min` as you go. If
nothing ever lowers it, inf is the answer.

key lines:
- `res = float("inf")`: the first `min(res, gap)` always takes the real gap.
- `for i in range(1, len(nums))` pairs each number with the one before it. With fewer than two numbers the loop
  doesn't run and inf comes back.

mistakes:
- `res = 0` never moves: `min(0, gap)` is 0 for every gap that isn't negative. Start at `float("inf")`.
- `float(inf)` without quotes raises a NameError: Python has no name inf. Write `float("inf")` or `math.inf`.
- Starting at `nums[1] - nums[0]` raises an IndexError on a list of 0 or 1 numbers.
"""


# --- task ---
def smallest_gap(nums: list[int]) -> float | int:
    """The smallest difference between two neighbors once nums is sorted. With fewer than two numbers there is no
    gap, so return float("inf"). Example: smallest_gap([9, 1, 4]) == 3, from 1, 4 and 9."""
    nums = sorted(nums)
    res = float("inf")
    for i in range(1, len(nums)):
        res = min(res, nums[i] - nums[i - 1])
    return res


if __name__ == "__main__":
    assert smallest_gap([9, 1, 4]) == 3
    assert smallest_gap([5]) == float("inf")
    assert smallest_gap([]) == float("inf")
    assert smallest_gap([3, 3, 8]) == 0  # duplicates
    assert smallest_gap([-5, 10, -1]) == 4
    assert smallest_gap([1, 100]) == 99
