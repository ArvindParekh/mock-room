"""Edit distance between two words

id: dp-two-strings--edit
variant of: dp-two-strings
order: 410
patterns: dp-strings
needs: dp-grid
minutes: 6
problem: edit-distance

shape: Same table over the two endings word1[i:] and word2[j:], with three changes. It's the fewest edits, a min, not
the most matches. A match costs nothing and steps past both characters. A mismatch pays 1 for the cheapest of three
edits: delete word1[i] (down), insert word2[j] (right), or replace one with the other (diagonal). And the extra row and
column aren't 0 any more: when one word is used up, the rest of the other is that many inserts or deletes.

key lines:
- `dp[len(word1)][j] = len(word2) - j`: word1 is used up, so the rest of word2 is inserted, one edit per character.
  `dp[i][len(word2)] = len(word1) - i` is the same for deleting what's left of word1.
- `dp[i][j] = dp[i + 1][j + 1]` on a match: keep the character for free. The base had `1 +` here because it counted
  matches; here it counts edits, and a match isn't one.
- `dp[i][j] = 1 + min(dp[i + 1][j], dp[i][j + 1], dp[i + 1][j + 1])` on a mismatch: one edit, then the cheapest of
  what's left after a delete, an insert or a replace.

mistakes:
- Pasting the base with `max` changed to `min` keeps its zero borders: "abc" against "" then costs 0, but it takes 3
  deletes. Fill the last row and column with the counts of what's left.
- Keeping the base's `1 + dp[i + 1][j + 1]` on a match charges for every kept character: "abc" against "abc" costs 3
  instead of 0.
- Leaving the diagonal out of the mismatch's min allows only inserts and deletes, so a replace costs 2: "a" to "b" is
  1 edit, not 2.
"""


# --- task ---
def min_distance(word1: str, word2: str) -> int:
    """Return the fewest single-character edits that turn word1 into word2, where an edit inserts a character,
    deletes a character, or replaces one character with another. Either word may be empty. Example: "horse", "ros"
    -> 3 (replace h with r, delete r, delete e)."""
    dp = [[0] * (len(word2) + 1) for i in range(len(word1) + 1)]
    for j in range(len(word2) + 1):
        dp[len(word1)][j] = len(word2) - j
    for i in range(len(word1) + 1):
        dp[i][len(word2)] = len(word1) - i
    for i in range(len(word1) - 1, -1, -1):
        for j in range(len(word2) - 1, -1, -1):
            if word1[i] == word2[j]:
                dp[i][j] = dp[i + 1][j + 1]
            else:
                dp[i][j] = 1 + min(dp[i + 1][j], dp[i][j + 1], dp[i + 1][j + 1])
    return dp[0][0]


if __name__ == "__main__":
    assert min_distance("horse", "ros") == 3
    assert min_distance("intention", "execution") == 5
    assert min_distance("", "") == 0
    assert min_distance("abc", "") == 3  # three deletes: the border isn't 0
    assert min_distance("", "ab") == 2
    assert min_distance("abc", "abc") == 0  # matches are free
    assert min_distance("a", "b") == 1  # one replace, not a delete and an insert
    assert min_distance("kitten", "sitting") == 3
    assert min_distance("ab", "ba") == 2
