"""Binary search for the first true

id: first-true
order: 100
patterns: binary-search
needs: binary-search
minutes: 3
problem: search-insert-position

shape: Ask a yes/no question that is false for a while and then true for the rest: here, "is nums[i] >= target?".
The answer is the first index where it's true. Keep a window that always holds that index and shrink it until it is
one spot wide.

key lines:
- `l, r = 0, len(nums)` starts r one past the end, because the answer can be len(nums): a target bigger than every
  value goes at the end.
- `while l < r:` stops when l == r. That spot is the answer, so there is no separate "found it" check.
- `r = m` when `nums[m] >= target` (m might be the first true, so keep it), `l = m + 1` otherwise (m is false, so
  drop it). Then `return l`.

mistakes:
- Returning -1 when the target is missing, from the plain binary-search habit. Here a missing target still has an
  answer, the insert position, and it's `l`.
- `r = len(nums) - 1` leaves out the last spot: `[1, 3, 5, 6]` with target 7 returns 3 instead of 4.
- Mixing the two templates: `while l <= r` with `r = m` loops forever once `l == r` and that spot is true.
- `nums[m] > target` finds the first value bigger than the target, so a target that is present returns the index
  after it.
"""


# --- task ---
def search_insert(nums: list[int], target: int) -> int:
    """nums is sorted ascending with no repeated values, and may be empty. Return the index of target if it's in
    nums, otherwise the index where it would be inserted to keep nums sorted. Run in O(log n).
    Example: [1, 3, 5, 6], target 5 -> 2; target 2 -> 1."""
    # the first index whose value is >= target, or len(nums) if there is none
    l, r = 0, len(nums)
    while l < r:
        m = (l + r) // 2
        if nums[m] >= target:
            r = m
        else:
            l = m + 1
    return l


if __name__ == "__main__":
    assert search_insert([1, 3, 5, 6], 5) == 2  # present: its own index
    assert search_insert([1, 3, 5, 6], 2) == 1  # missing: where it goes
    assert search_insert([1, 3, 5, 6], 7) == 4  # after everything
    assert search_insert([1, 3, 5, 6], 0) == 0
    assert search_insert([], 4) == 0
    assert search_insert([1], 1) == 0
    assert search_insert([1], 2) == 1
    assert search_insert([1], 0) == 0
    assert search_insert([-5, -1, 4], -3) == 1
    assert search_insert([-5, -1, 4, 8, 10], 10) == 4
