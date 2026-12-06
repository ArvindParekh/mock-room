r"""Check every count is zero with any

id: py-any-all
order: 320
minutes: 1
why here: Checking that every count is 0 (anagrams, sliding windows) is one call, not a loop with a flag.
signals: \bnot any\(|\ball\(|\bany\(|check (if )?all (are )?(0|zero)

shape: 0 counts as false and every other number as true, so "no count is non-zero" is `not any(counts)`.

key lines:
- `any(xs)` is True when at least one item is truthy. `not any(counts)` is True when every count is 0.
- `all(c == 0 for c in counts)` says the same in words. Both are True for an empty list.

mistakes:
- `all(counts)` is True when every count is non-zero, the opposite of what you want.
- `sum(counts) == 0` is fooled by counts that go below zero, as in Valid Anagram: [1, -1] sums to 0 but isn't all
  zero.
"""


# --- task ---
def all_zero(counts: list[int]) -> bool:
    """True if every number in counts is 0, else False. Counts may be negative. An empty list counts as all zero.
    Example: all_zero([0, 0, 0]) is True."""
    return not any(counts)


if __name__ == "__main__":
    assert all_zero([0, 0, 0]) is True
    assert all_zero([0, 1, 0]) is False
    assert all_zero([]) is True  # nothing is non-zero
    assert all_zero([1, -1]) is False  # sums to 0 but isn't all zero
    assert all_zero([0] * 26) is True
    assert all_zero([-2]) is False
