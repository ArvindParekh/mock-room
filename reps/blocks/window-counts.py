"""A window with letter counts

id: window-counts
order: 140
patterns: sliding-window
needs: sliding-window
minutes: 5
problem: longest-repeating-character-replacement

shape: A window can be made all one letter if everything except its most common letter fits in k changes:
`(r - l + 1) - maxf <= k`. Grow r, count letters in a dict, and when the window needs more than k changes, move l
forward one step and uncount the letter it leaves.

key lines:
- `count[s[r]] = 1 + count.get(s[r], 0)` and `maxf = max(maxf, count[s[r]])` track the most common letter so far.
- `while (r - l + 1) - maxf > k:` is "this window needs more than k changes": its length minus its most common
  letter's count.
- `count[s[l]] -= 1` before `l += 1`. maxf is never lowered, and that's safe: with a stale maxf the window slides
  without growing, so `res` only grows when some letter's count really beats it.

mistakes:
- Making the count map a list (`count = []`) and then calling `count.get(...)` is an AttributeError: lists have no
  `.get`. A map from letter to count is a dict, `count = {}`.
- Naming the pointers `left` and `right` and then writing `l` and `r` is a NameError. Pick one pair of names and
  keep it everywhere.
- An extra `)` in `(r - l + 1) - maxf > k` is a SyntaxError. The only parentheses wrap the window's length.
- Forgetting `count[s[l]] -= 1` when l moves: the letter has left the window but still counts, so the window looks
  more uniform than it is and comes out too long.
"""


# --- task ---
def character_replacement(s: str, k: int) -> int:
    """s is a non-empty string of uppercase letters A-Z, and 0 <= k <= len(s). You may change at most k characters
    of s, each to any uppercase letter. Return the length of the longest substring that can be made all one letter.
    Example: "AABABBA", k = 1 -> 4 (change the "A" in "BABB")."""
    count = {}
    res = 0
    l = 0
    maxf = 0

    for r in range(len(s)):
        count[s[r]] = 1 + count.get(s[r], 0)
        maxf = max(maxf, count[s[r]])

        while (r - l + 1) - maxf > k:
            count[s[l]] -= 1
            l += 1
        res = max(res, r - l + 1)
    return res


if __name__ == "__main__":
    assert character_replacement("ABAB", 2) == 4
    assert character_replacement("AABABBA", 1) == 4
    assert character_replacement("A", 0) == 1
    assert character_replacement("AAAA", 0) == 4
    assert character_replacement("ABCD", 0) == 1
    assert character_replacement("ABCD", 4) == 4
    assert character_replacement("ABBB", 0) == 3
    assert character_replacement("BAAAB", 2) == 5
    assert character_replacement("ABAA", 0) == 2
    assert character_replacement("ABCDE", 1) == 2
