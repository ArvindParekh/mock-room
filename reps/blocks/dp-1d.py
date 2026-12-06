"""Rob houses, never two in a row

id: dp-1d
order: 360
patterns: dp-1d
needs:
minutes: 3
problem: house-robber

shape: Ask where the best total at the last house came from: either you rob it and add it to the best total from two
houses back (its neighbor stays untouched), or you skip it and keep the best total from one house back. Carry those
two totals down the street, and the last one is the answer.

key lines:
- `temp = max(n + rob1, rob2)` is the whole recurrence: rob this house on top of the best from two back (`rob1`),
  or skip it and keep the best from one back (`rob2`).
- `rob1 = rob2` then `rob2 = temp` slides both totals one house forward. Climbing Stairs had this exact shape: two
  variables for the last two answers, and each new answer built from them. There the step was `+`, here it's `max`.
- `rob1, rob2 = 0, 0` stands for "no houses yet", so the first house needs no special case.

mistakes:
- Writing code before the recurrence: on Climbing Stairs the hard part was the recurrence, not the code. Ask where
  the last step came from first; here, the last house was robbed (on top of the total two back) or skipped.
- Updating in the wrong order: `rob1 = rob2` followed by `rob2 = max(n + rob1, rob2)` reads the `rob1` you already
  overwrote, so it robs neighbors and adds up every house. Save the new value in `temp` first, or update both at once
  with `rob1, rob2 = rob2, max(n + rob1, rob2)`.
- Taking every other house (the sum of the even indices or of the odd ones) misses gaps of two: on [2, 1, 1, 2] the
  best is 2 + 2 = 4, the first and last houses.
"""


# --- task ---
def rob(nums: list[int]) -> int:
    """Each house holds nums[i] money (all values >= 0, at least one house). Return the most you can take without
    robbing two neighboring houses. Example: [2, 7, 9, 3, 1] -> 12 (2 + 9 + 1)."""
    rob1, rob2 = 0, 0
    for n in nums:
        temp = max(n + rob1, rob2)
        rob1 = rob2
        rob2 = temp
    return rob2


if __name__ == "__main__":
    assert rob([1, 2, 3, 1]) == 4
    assert rob([2, 7, 9, 3, 1]) == 12
    assert rob([5]) == 5
    assert rob([1, 2]) == 2
    assert rob([2, 1, 1, 2]) == 4  # skip two houses in a row: every-other-house gets 3
    assert rob([4, 4, 4, 4, 4]) == 12
    assert rob([1, 3, 1, 3, 100]) == 103
    assert rob([0, 0, 0]) == 0
