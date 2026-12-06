"""Longest common subsequence of two strings

id: dp-two-strings
order: 410
patterns: dp-strings
needs: dp-grid
minutes: 5
problem: longest-common-subsequence

shape: dp[i][j] is the answer for the two endings text1[i:] and text2[j:], and it depends on their first characters.
If they match, use both and add 1 to the answer for what's left of each (the diagonal cell); if not, at least one of
them isn't in the answer, so drop one or the other and keep the better: the max of the cell to the right and below.

key lines:
- `dp = [[0] * (len(text2) + 1) for i in range(len(text1) + 1)]`: one extra row and column for the empty endings,
  all 0, so `i + 1` and `j + 1` never run off the table.
- `dp[i][j] = 1 + dp[i + 1][j + 1]` on a match: both characters are used, so step past both.
- `dp[i][j] = max(dp[i][j + 1], dp[i + 1][j])` on a mismatch: skip a character of text2 or a character of text1,
  whichever leaves more.
- Both loops run from the end so the three cells you read are already filled. The answer is `dp[0][0]`, the two
  whole strings.

mistakes:
- On Maximum Length of Repeated Subarray, the sibling problem, `1 + diagonal` on a match was right, and it's the same
  here. The difference is the mismatch: a subarray must be contiguous so a mismatch resets to 0, but a subsequence
  can skip characters, so it takes the max of the two neighbors.
- `[[0] * (n + 1)] * (m + 1)` doesn't make m + 1 rows: it makes m + 1 references to one row, so writing `dp[i][j]`
  changes that cell in every row at once. Build each row in a comprehension.
"""


# --- task ---
def longest_common_subsequence(text1: str, text2: str) -> int:
    """Return the length of the longest string that is a subsequence of both text1 and text2 (characters kept in
    order, others may be skipped), or 0 if they share none. Both are non-empty. Example: "abcde", "ace" -> 3."""
    dp = [[0] * (len(text2) + 1) for i in range(len(text1) + 1)]
    for i in range(len(text1) - 1, -1, -1):
        for j in range(len(text2) - 1, -1, -1):
            if text1[i] == text2[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = max(dp[i][j + 1], dp[i + 1][j])
    return dp[0][0]


if __name__ == "__main__":
    assert longest_common_subsequence("abcde", "ace") == 3
    assert longest_common_subsequence("abc", "abc") == 3
    assert longest_common_subsequence("abc", "def") == 0
    assert longest_common_subsequence("a", "a") == 1
    assert longest_common_subsequence("xaxbx", "ab") == 2  # skips characters: a contiguous match gets 1
    assert longest_common_subsequence("aaa", "aa") == 2
    assert longest_common_subsequence("a", "aa") == 1  # one row shared by every row of the table gives 2
    assert longest_common_subsequence("abcba", "abcbcba") == 5
    assert longest_common_subsequence("ezupkr", "ubmrapg") == 2
    assert longest_common_subsequence("bsbininm", "jmjkbkjkv") == 1
