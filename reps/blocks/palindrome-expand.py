"""Count palindromes by expanding from centers

id: palindrome-expand
order: 450
patterns: palindrome
needs: two-pointers
minutes: 4
problem: palindromic-substrings

shape: Every palindrome has a center: one character for odd lengths, the gap between two characters for even
lengths. Start two pointers at each center and step them outward while the characters match; each step that
matches is one more palindrome.

key lines:
- `for i in range(len(s)):` because you need the index to place the pointers, not the character.
- `l, r = i, i` counts the odd palindromes centered on i, and `l, r = i, i + 1` the even ones.
- `while l >= 0 and r < len(s) and s[l] == s[r]:` checks the bounds before indexing, then `res += 1`,
  `l -= 1`, `r += 1`.

mistakes:
- Starting only from `l, r = i, i` finds odd lengths only: "aa" has 3 palindromes, and the "aa" itself needs the
  even center `l, r = i, i + 1`.
- `for c in s` gives you characters, but placing the pointers needs the index. Use `for i in range(len(s))`.
- When you need a palindrome's length, as in Longest Palindromic Substring, `s[l:r + 1]` has `r - l + 1`
  characters, with the letter l. Writing `r - 1 + 1` (the digit one) gives `r`, wrong whenever `l` isn't 0.
- Checking `s[l] == s[r]` before the bounds raises an IndexError once `r` steps past the end. Put
  `l >= 0 and r < len(s)` first.
"""


# --- task ---
def count_substrings(s: str) -> int:
    """Return how many substrings of s are palindromes (read the same backwards). Substrings at different positions
    count separately, even when their text is the same. s is non-empty. Example: "aaa" gives 6."""
    res = 0
    for i in range(len(s)):
        # odd lengths: centered on s[i]
        l, r = i, i
        while l >= 0 and r < len(s) and s[l] == s[r]:
            res += 1
            l -= 1
            r += 1
        # even lengths: centered between s[i] and s[i + 1]
        l, r = i, i + 1
        while l >= 0 and r < len(s) and s[l] == s[r]:
            res += 1
            l -= 1
            r += 1
    return res


if __name__ == "__main__":
    assert count_substrings("abc") == 3
    assert count_substrings("aaa") == 6
    assert count_substrings("a") == 1
    assert count_substrings("aa") == 3  # needs the even center
    assert count_substrings("abba") == 6  # a, b, b, a, bb, abba
    assert count_substrings("racecar") == 10
    assert count_substrings("ab") == 2
    assert count_substrings("aaaa") == 10
    assert count_substrings("abab") == 6  # a, b, a, b, aba, bab
