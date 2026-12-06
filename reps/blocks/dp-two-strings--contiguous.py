"""Longest run two lists share

id: dp-two-strings--contiguous
variant of: dp-two-strings
order: 410
patterns: dp-strings
needs: dp-grid
minutes: 4
problem: maximum-length-of-repeated-subarray

shape: Same table and the same match rule, `1 +` the diagonal, but the common part must be contiguous, so nothing can
be skipped. dp[i][j] is now the length of the common run that starts exactly at nums1[i] and nums2[j]: a mismatch
means no run starts there, 0. The best run can start at any pair, so the answer is the biggest cell, not dp[0][0].

key lines:
- `dp[i][j] = 1 + dp[i + 1][j + 1]` on a match: this pair, then the run that starts right after both. Same line as
  the base.
- No `else`: a mismatch leaves the cell at 0, where the base took `max(dp[i][j + 1], dp[i + 1][j])`. Taking the max
  of the neighbors is what lets a subsequence skip, and a run can't.
- `res = max(res, dp[i][j])` on every match: like LIS, the table holds "starts exactly here", so the answer is the
  best cell anywhere.

mistakes:
- Pasting the base's mismatch line lets a run skip over a mismatch, which computes the longest common subsequence:
  on [1, 2, 3] and [1, 5, 3] it returns 2 (1 then 3), but the longest shared run is 1.
- Returning `dp[0][0]` only counts runs that start at the front of both lists: on [1, 2, 3, 2, 1] and
  [3, 2, 1, 4, 7] it returns 0, but [3, 2, 1] is shared. Track the best cell.
- `dp[i][j] = dp[i + 1][j + 1]` on a mismatch (copying the diagonal through) carries a run across a different number:
  [1, 2, 3] and [1, 5, 3] then gives 2. A mismatch is a hard 0.
"""


# --- task ---
def find_length(nums1: list[int], nums2: list[int]) -> int:
    """Return the length of the longest run of consecutive numbers that appears in both nums1 and nums2 (the same
    values, in the same order, with nothing skipped), or 0 if they share none. Both lists are non-empty. Example:
    [1, 2, 3, 2, 1], [3, 2, 1, 4, 7] -> 3 (the run 3, 2, 1)."""
    dp = [[0] * (len(nums2) + 1) for i in range(len(nums1) + 1)]
    res = 0
    for i in range(len(nums1) - 1, -1, -1):
        for j in range(len(nums2) - 1, -1, -1):
            if nums1[i] == nums2[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
                res = max(res, dp[i][j])
    return res


if __name__ == "__main__":
    assert find_length([1, 2, 3, 2, 1], [3, 2, 1, 4, 7]) == 3  # the run doesn't start at the front of either list
    assert find_length([0, 0, 0, 0, 0], [0, 0, 0, 0, 0]) == 5
    assert find_length([1], [1]) == 1
    assert find_length([1], [2]) == 0
    assert find_length([1, 2, 3], [1, 5, 3]) == 1  # skipping the mismatch gives 2
    assert find_length([5, 1, 2, 3, 9], [7, 1, 2, 3, 8]) == 3
    assert find_length([1, 2, 1, 2, 1], [2, 1, 2, 1, 2]) == 4
    assert find_length([-1, -2, 3], [-2, 3, -1]) == 2
    assert find_length([1, 2, 3, 4], [9, 1, 2, 7, 3, 4]) == 2
