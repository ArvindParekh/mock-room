"""The k-th missing number, by binary search

id: first-true--kth-missing
variant of: first-true
order: 100
patterns: binary-search
needs: binary-search
minutes: 4
problem: kth-missing-positive-number

shape: Same first-true search, but the question is computed from the index: with no gaps, arr[m] would be m + 1,
so `arr[m] - (m + 1)` numbers are missing before it. Find the first index where at least k are missing. The k-th
missing number comes before that index, after the l values of arr below it, so it is `l + k`.

key lines:
- `arr[m] - (m + 1)` counts the missing numbers below arr[m]: in [2, 3, 4, 7], the 7 sits at index 3, and
  7 - 4 = 3 numbers (1, 5 and 6) are missing before it.
- `if arr[m] - (m + 1) >= k: r = m`, otherwise `l = m + 1`: the base's moves with the new question.
- `return l + k`: k missing numbers and l values of arr come up to the answer, counting from 1.

mistakes:
- Pasting search-insert with `arr[m] >= k` searches for the value k, not for the k-th gap: `[2, 3, 4, 7, 11]` with
  k = 5 gives 3 instead of 9.
- `arr[m] - m` is one too many, because indices start at 0: in `[1, 3]` it says one number is missing before the 1,
  so k = 1 gives 1, which isn't missing.
- `r = len(arr) - 1` leaves out answers after the last value: `[1, 2, 3, 4]` with k = 2 gives 5 instead of 6.
- Returning `arr[l]` or `l`: the answer is usually not in arr at all. It's `l + k`.
"""


# --- task ---
def find_kth_positive(arr: list[int], k: int) -> int:
    """arr is a non-empty list of positive integers in strictly ascending order. Counting 1, 2, 3 and so on, return
    the k-th positive integer that is not in arr (k >= 1). Run in O(log n).
    Example: [2, 3, 4, 7, 11], k = 5 -> 9 (the missing ones are 1, 5, 6, 8, 9, 10, ...)."""
    l, r = 0, len(arr)
    while l < r:
        m = (l + r) // 2
        if arr[m] - (m + 1) >= k:  # how many numbers are missing before arr[m]
            r = m
        else:
            l = m + 1
    return l + k


if __name__ == "__main__":
    assert find_kth_positive([2, 3, 4, 7, 11], 5) == 9
    assert find_kth_positive([1, 2, 3, 4], 2) == 6  # every missing number is after the end
    assert find_kth_positive([2], 1) == 1  # missing before the first value
    assert find_kth_positive([5, 6, 7], 3) == 3
    assert find_kth_positive([1, 3], 1) == 2  # nothing is missing before the 1 at index 0
    assert find_kth_positive([1], 1) == 2
    assert find_kth_positive([3, 10], 2) == 2
    assert find_kth_positive([3, 10], 3) == 4
    assert find_kth_positive([1, 10, 21, 22, 25], 12) == 14
