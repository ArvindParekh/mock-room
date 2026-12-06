r"""Change an outer variable with nonlocal

id: py-nonlocal
order: 350
minutes: 2
why here: In a problem like Kth Smallest, a `k -= 1` inside the nested recursion never reaches the outer `k`. That
takes `nonlocal`.
signals: \bnonlocal\b|outer function's variable|local variable .* referenced before assignment|UnboundLocalError|treats it as a local

shape: A nested function can read the outer function's variables freely, but assigning to one (`=`, `+=`) makes a
new local variable instead, unless you declare it `nonlocal` first.

key lines:
- `nonlocal total` as the first line of add says that `total` there is the outer function's variable.
- `total += x` is an assignment, so without that line Python treats total as add's own variable.

mistakes:
- Leaving out `nonlocal total` raises an UnboundLocalError: the `+=` makes total local to add, so it's read before
  it has a value.
- Passing total in, as in `def add(x, total)`, changes only add's copy, and the outer total stays 0. That's the
  Kth Smallest bug.
- `global total` looks for a total at the top of the file, not in the outer function, and raises a NameError.
"""


# --- task ---
def total_with_helper(nums: list[int]) -> int:
    """The sum of nums, added up by a nested function add(x) that increases a total kept in total_with_helper
    itself. Example: total_with_helper([1, 2, 3]) == 6."""
    total = 0

    def add(x):
        nonlocal total
        total += x

    for x in nums:
        add(x)
    return total


if __name__ == "__main__":
    assert total_with_helper([1, 2, 3]) == 6
    assert total_with_helper([]) == 0
    assert total_with_helper([5]) == 5
    assert total_with_helper([-4, 4, 10]) == 10
    assert total_with_helper([2, 2, 2, 2]) == 8
