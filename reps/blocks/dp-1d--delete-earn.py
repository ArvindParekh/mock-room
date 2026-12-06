"""Delete and earn: House Robber in disguise

id: dp-1d--delete-earn
variant of: dp-1d
order: 360
patterns: dp-1d
needs:
minutes: 6
problem: delete-and-earn

shape: Same rob-or-skip choice, but the houses are hidden: the "neighbors" are values that differ by 1, not numbers
that sit next to each other in the list. So build the street first: house v holds v times the number of copies of v,
for every v from 0 to the biggest value, and run the House Robber loop down it.

key lines:
- `points = [0] * (max(nums) + 1)` makes one house per value, 0 up to the biggest. Values that never appear stay 0,
  and a 0 house is free to skip, so a gap in the values breaks the conflict on its own.
- `points[n] += n` adds every copy: taking a value earns all of its copies at once, since nothing else removes them.
- The loop below is the base loop unchanged. The whole bend is in what the houses are.
- NeetCode's version sorts the distinct values instead and, when the next value isn't the previous one plus 1, takes
  it on top of the best so far with no choice to make. Same idea, without the long array.

mistakes:
- Pasting the base loop over `nums` treats list positions as neighbors: on [3, 4, 2] it can't take 4 and 2 together
  because they sit side by side, so it returns 5, but taking the 4 only removes 3s and 5s, and 4 + 2 is 6.
- Sorting `nums` and then running the base loop still counts positions: on [1, 1, 1] the copies of 1 become
  neighbors and it returns 2, but taking 1 earns all three copies, so the answer is 3.
- `points[n] = n` instead of `+= n` keeps one copy of each value: on [2, 2, 3, 3, 3, 4] it gets 6 instead of 9.
"""


# --- task ---
def delete_and_earn(nums: list[int]) -> int:
    """Taking a value x earns x for every copy of x in nums, but then you can never take any x - 1 or x + 1. Return
    the most you can earn. nums is non-empty and every value is >= 1. Example: [2, 2, 3, 3, 3, 4] -> 9 (take the 3s,
    which rules out the 2s and the 4)."""
    points = [0] * (max(nums) + 1)
    for n in nums:
        points[n] += n
    rob1, rob2 = 0, 0
    for p in points:
        temp = max(p + rob1, rob2)
        rob1 = rob2
        rob2 = temp
    return rob2


if __name__ == "__main__":
    assert delete_and_earn([3, 4, 2]) == 6  # 4 and 2 sit side by side in the list but aren't neighbor values
    assert delete_and_earn([2, 2, 3, 3, 3, 4]) == 9
    assert delete_and_earn([1]) == 1
    assert delete_and_earn([1, 1, 1]) == 3  # one value earns all its copies
    assert delete_and_earn([1, 2]) == 2
    assert delete_and_earn([1, 3]) == 4  # 1 and 3 don't conflict
    assert delete_and_earn([5, 5, 5, 4, 1]) == 16
    assert delete_and_earn([8, 10, 4, 9, 1, 3, 5, 9, 4, 10]) == 37
    assert delete_and_earn([10000]) == 10000
