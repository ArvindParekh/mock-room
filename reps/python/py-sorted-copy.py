r"""A sorted copy

id: py-sorted-copy
order: 200
minutes: 1
why here: `nums.sort()` returns None, so `return nums.sort()` returns nothing.
signals: sort\(\) returns None|return \w+\.sort\(\)|sorted\(\) returns a new list

shape: `sorted(nums)` returns a new sorted list and leaves nums alone; `nums.sort()` sorts nums itself and returns
None.

key lines:
- `return sorted(nums)`: the copy and the sort in one call.

mistakes:
- `return nums.sort()` returns None, because `.sort()` works in place and gives back nothing.
- `nums.sort()` then `return nums` gives the right values but reorders the caller's list. When the input must stay
  as it was, use `sorted`.
"""


# --- task ---
def sorted_copy(nums: list[int]) -> list[int]:
    """Return a new list of nums sorted smallest first, leaving nums itself unchanged. [3, 1, 2] -> [1, 2, 3]."""
    return sorted(nums)


if __name__ == "__main__":
    nums = [3, 1, 2]
    out = sorted_copy(nums)
    assert out == [1, 2, 3]
    assert [out, nums] == [[1, 2, 3], [3, 1, 2]]  # the input is unchanged
    assert type(sorted_copy([2, 1])) is list  # not None
    assert sorted_copy([]) == []
    assert sorted_copy([5]) == [5]
    assert sorted_copy([2, -1, 2, 0]) == [-1, 0, 2, 2]
