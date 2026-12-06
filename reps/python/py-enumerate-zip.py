r"""Walk two lists with enumerate and zip

id: py-enumerate-zip
order: 100
minutes: 1.5
why here: enumerate and zip replace most index bookkeeping, which is where most NameErrors come from.
signals: \benumerate\(|\bzip\(

shape: `zip(a, b)` walks two lists side by side and stops at the shorter one; `enumerate` adds the index, giving
`(i, (x, y))`.

key lines:
- `for i, (x, y) in enumerate(zip(a, b)):` enumerate yields `(index, pair)`, so the pair gets its own parentheses
  to unpack it.

mistakes:
- `for i, x, y in enumerate(zip(a, b))` raises `ValueError: not enough values to unpack`: each item is two things,
  an index and a pair. Write `i, (x, y)`.
- `for i in range(len(a))` then `b[i]` raises an IndexError when a is longer than b. zip stops at the shorter list
  for you.
"""


# --- task ---
def same_positions(a: list, b: list) -> list[int]:
    """Return the indices i where a[i] == b[i], stopping at the end of the shorter list.
    ([1, 2, 3], [1, 5, 3, 4]) -> [0, 2]."""
    res = []
    for i, (x, y) in enumerate(zip(a, b)):
        if x == y:
            res.append(i)
    return res


if __name__ == "__main__":
    assert same_positions([1, 2, 3], [1, 5, 3, 4]) == [0, 2]
    assert same_positions([], [1]) == []
    assert same_positions([7], [7]) == [0]
    assert same_positions([1, 2, 3, 4], [1, 2]) == [0, 1]  # a is longer: stop at b's end
    assert same_positions([1, 2], [2, 1]) == []
    assert same_positions(["a", "b", "c"], ["x", "b", "c"]) == [1, 2]
    assert same_positions([5, 5, 5], [5, 5, 5]) == [0, 1, 2]  # indices, not the values
