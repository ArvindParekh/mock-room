r"""Fill an empty set

id: py-empty-set
order: 40
minutes: 1
why here: `{}` is an empty dict, not a set; an empty set is `set()`.
signals: empty set|set\(\)|`\{\}` (is|creates) an empty dict|\{\} creates

shape: An empty set is `set()`, because `{}` already means an empty dict; `.add(x)` puts one item in and ignores
repeats.

key lines:
- `seen = set()`: braces make a set only when there is something inside, like `{1, 2}`.
- `seen.add(n)` keeps one copy of each value, so `len(seen)` is the number of different values.

mistakes:
- `seen = {}` makes a dict, so `seen.add(n)` raises an AttributeError. It only looks fine on an empty input, where the
  loop never runs.
- `seen.append(n)` raises an AttributeError: lists append, sets add.
"""


# --- task ---
def distinct_count(nums: list[int]) -> int:
    """Return how many different values nums has, by adding each one to a set. nums may be empty. [3, 1, 3] -> 2."""
    seen = set()
    for n in nums:
        seen.add(n)
    return len(seen)


if __name__ == "__main__":
    assert distinct_count([3, 1, 3]) == 2
    assert distinct_count([]) == 0
    assert distinct_count([7]) == 1
    assert distinct_count([5, 5, 5, 5]) == 1
    assert distinct_count([-1, 1, -1, 0]) == 3
    assert distinct_count([1, 2, 3, 4]) == 4
    assert type(distinct_count([1, 1])) is int  # the count, not the set
