"""Next bigger value in a circle

id: monotonic-stack--circular
variant of: monotonic-stack
order: 80
patterns: monotonic-stack
needs: stack-match
minutes: 5
problem: next-greater-element-ii

shape: Same stack of positions still waiting for something bigger, but the list wraps round, so the answer for a
value near the end may sit near the start. Walk the list twice, with `i % n` as the real index: the second lap only
answers the values still waiting. The answer is the bigger value itself, with -1 for none.

key lines:
- `for i in range(2 * n):` with `nums[i % n]`: the second lap lets the last values see the ones at the front.
- `if i < n: stack.append(i)` pushes each index on the first lap only; the second lap only pops.
- `res = [-1] * n` and `res[stack.pop()] = nums[i % n]`: the answer is the value, and a value never popped (the
  biggest) keeps -1.

mistakes:
- Pasting daily-temperatures with a single lap: the values at the end never see the front, so `[1, 2, 1]` gives
  `[2, -1, -1]` instead of `[2, -1, 2]`.
- Keeping `res = [0] * n` from the base gives 0 to a value with nothing bigger. Here that answer is -1.
- Storing the distance `i - stackInd`, as the base does, instead of the bigger value itself.
- `>=` instead of `>`: an equal value isn't bigger, so `[3, 3, 3]` is all -1.
"""


# --- task ---
def next_greater_elements(nums: list[int]) -> list[int]:
    """nums is a circle: after its last value comes its first again. For each position, return the first value met
    walking forward from it (wrapping round if needed) that is strictly bigger, or -1 if there is none. nums is
    non-empty. Example: [1, 2, 1] -> [2, -1, 2]."""
    n = len(nums)
    res = [-1] * n
    stack = []  # indices still waiting for a bigger value

    for i in range(2 * n):
        while stack and nums[i % n] > nums[stack[-1]]:
            res[stack.pop()] = nums[i % n]
        if i < n:
            stack.append(i)
    return res


if __name__ == "__main__":
    assert next_greater_elements([1, 2, 1]) == [2, -1, 2]  # the last 1 wraps round to the 2
    assert next_greater_elements([1, 2, 3, 4, 3]) == [2, 3, 4, -1, 4]
    assert next_greater_elements([5]) == [-1]
    assert next_greater_elements([3, 3, 3]) == [-1, -1, -1]  # equal isn't bigger
    assert next_greater_elements([5, 4, 3, 2, 1]) == [-1, 5, 5, 5, 5]
    assert next_greater_elements([1, 5, 3, 6, 8]) == [5, 6, 6, 8, -1]
    assert next_greater_elements([2, 1, 2, 4, 3, 1]) == [4, 2, 4, -1, 4, 2]
    assert next_greater_elements([-2, -1, -3]) == [-1, -1, -2]
