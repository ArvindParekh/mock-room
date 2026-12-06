"""Find the longest palindrome by expanding from centers

id: palindrome-expand--longest
variant of: palindrome-expand
order: 450
patterns: palindrome
needs: two-pointers
minutes: 5
problem: longest-palindromic-substring

shape: Same two expansions from every center, but each step that matches is a candidate to keep, not one more to
count. While the pointers sit on a palindrome `s[l:r + 1]`, compare its length with the longest so far and keep
it if it's longer.

key lines:
- `res = ""` and `resLen = 0` replace the counter: the best substring and its length.
- `if r - l + 1 > resLen:` inside the while loop, before the pointers move: `s[l:r + 1]` is a palindrome right now.
- `res = s[l:r + 1]`: the slice's end is exclusive, so `r + 1` takes in `s[r]`.
- Both centers still run: `l, r = i, i` and then `l, r = i, i + 1`.

mistakes:
- Pasting the base's `res += 1` returns how many palindromes there are, not the longest one. Each match has to be
  compared with the best so far.
- `s[l:r]` leaves out `s[r]`, so "bb" comes back as "b". Slice `s[l:r + 1]`.
- Expanding only from `l, r = i, i` misses every even-length palindrome: "abba" gives "a" instead of "abba".
- The length is `r - l + 1`, with the letter l. Writing `r - 1 + 1` compares `r` instead, so a short palindrome
  far to the right looks longer than a long one at the start.
"""


# --- task ---
def longest_palindrome(s: str) -> str:
    """Return the longest substring of s that is a palindrome (reads the same backwards). If several are equally
    long, return the one that starts first. s is non-empty. Example: "babad" gives "bab"."""
    res = ""
    resLen = 0
    for i in range(len(s)):
        # odd lengths: centered on s[i]
        l, r = i, i
        while l >= 0 and r < len(s) and s[l] == s[r]:
            if r - l + 1 > resLen:
                res = s[l:r + 1]
                resLen = r - l + 1
            l -= 1
            r += 1
        # even lengths: centered between s[i] and s[i + 1]
        l, r = i, i + 1
        while l >= 0 and r < len(s) and s[l] == s[r]:
            if r - l + 1 > resLen:
                res = s[l:r + 1]
                resLen = r - l + 1
            l -= 1
            r += 1
    return res


if __name__ == "__main__":
    assert longest_palindrome("babad") == "bab"  # "aba" is as long but starts later
    assert longest_palindrome("cbbd") == "bb"  # an even center
    assert longest_palindrome("a") == "a"
    assert longest_palindrome("ac") == "a"
    assert longest_palindrome("abba") == "abba"
    assert longest_palindrome("racecar") == "racecar"
    assert longest_palindrome("forgeeksskeegfor") == "geeksskeeg"
    assert longest_palindrome("aaaa") == "aaaa"
    assert longest_palindrome("abacdfgdcaba") == "aba"  # two copies of "aba", far apart: keep the first
    assert longest_palindrome("abacdcxyzyx") == "xyzyx"  # a short one early, a longer one at the end
