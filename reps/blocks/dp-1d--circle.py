"""Rob houses in a circle

id: dp-1d--circle
variant of: dp-1d
order: 360
patterns: dp-1d
needs:
minutes: 4
problem: house-robber-ii

shape: Same street, but its two ends now touch, so the first and the last house can't both be robbed. Every plan
leaves out at least one of them, so run the House Robber loop on the street without the first house, then on the
street without the last, and keep the better total.

key lines:
- `helper` is the base loop word for word, nested so it can run on any list of houses. The circle never reaches it:
  each slice it gets is a straight street.
- `helper(nums[1:])` and `helper(nums[:-1])`: a plan that skips the first house lives in the first slice, a plan
  that skips the last lives in the second, and every legal plan skips one of them.
- `max(nums[0], ...)` is for a single house: both slices are then empty and return 0, but robbing that one house is
  allowed.

mistakes:
- Pasting the base loop over the whole list lets it rob the first and the last house together: on [2, 3, 2] it takes
  both 2s for 4, but they're neighbors across the circle, so the answer is 3.
- Leaving `nums[0]` out of the max: with one house both slices are empty, so [5] returns 0 instead of 5.
- Cutting both ends at once with `nums[1:-1]` loses every plan that uses one of them: on [1, 2, 3, 1] it finds 3,
  but 1 + 3 (the first and third houses) is 4. Drop one end at a time.
"""


# --- task ---
def rob_circle(nums: list[int]) -> int:
    """The houses stand in a circle, so the first and the last house are neighbors too. House i holds nums[i] money
    (all values >= 0, at least one house). Return the most you can take without robbing two neighboring houses.
    Example: [2, 3, 2] -> 3 (the two 2s are neighbors)."""

    def helper(houses):
        rob1, rob2 = 0, 0
        for n in houses:
            temp = max(n + rob1, rob2)
            rob1 = rob2
            rob2 = temp
        return rob2

    return max(nums[0], helper(nums[1:]), helper(nums[:-1]))


if __name__ == "__main__":
    assert rob_circle([2, 3, 2]) == 3  # the straight-street loop robs both 2s
    assert rob_circle([1, 2, 3, 1]) == 4
    assert rob_circle([1, 2, 3]) == 3
    assert rob_circle([5]) == 5  # one house: both slices are empty
    assert rob_circle([1, 2]) == 2
    assert rob_circle([2, 1, 1, 2]) == 3  # the two 2s touch across the circle
    assert rob_circle([200, 3, 140, 20, 10]) == 340
    assert rob_circle([0, 0, 0]) == 0
    assert rob_circle([4, 1, 2, 7, 5, 3, 1]) == 14
