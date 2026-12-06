r"""Filter and map in one list comprehension

id: py-comprehension
order: 410
minutes: 1
why here: A comprehension replaces most "make a list, loop, append" blocks in one line.
signals: list comprehension|comprehension

shape: `[value for x in xs if condition]`: the value comes first, then the loop, then the filter.

key lines:
- `[x * x for x in nums if x % 2 == 0]` reads left to right as "x squared, for each x in nums, when x is even".

mistakes:
- `[x * x if x % 2 == 0 for x in nums]` is a SyntaxError. A filter goes at the end; an `if` at the front needs an
  `else`, and then it picks a value instead of skipping one.
- Round brackets, `(x * x for x in nums ...)`, make a generator, not a list, so it never equals a list. Use `[...]`.
- `x ^ 2` is XOR, not a square. Write `x * x` or `x ** 2`.
"""


# --- task ---
def squares_of_evens(nums: list[int]) -> list[int]:
    """The squares of the even numbers in nums, in their order, built with one list comprehension.
    Example: squares_of_evens([1, 2, 3, 4]) == [4, 16]."""
    return [x * x for x in nums if x % 2 == 0]


if __name__ == "__main__":
    assert squares_of_evens([1, 2, 3, 4]) == [4, 16]
    assert squares_of_evens([]) == []
    assert squares_of_evens([1, 3]) == []
    assert squares_of_evens([-2, 0, 5]) == [4, 0]  # negatives and 0 can be even
    assert squares_of_evens([6, 6]) == [36, 36]
