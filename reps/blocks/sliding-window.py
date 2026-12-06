"""Grow and shrink a window

id: sliding-window
order: 130
patterns: sliding-window
needs:
minutes: 4
problem: longest-substring-without-repeating-characters

shape: Move r forward one character at a time, keeping a window `s[l..r]` with no repeats and a set of what's in it.
When `s[r]` is already in the set, drop characters from the left until it isn't. Every window you end up with is a
candidate for the longest.

key lines:
- `while s[r] in charSet:` shrinks until the repeat is gone. The copy may be deep inside the window, so it can take
  several steps.
- `charSet.remove(s[l])` and `l += 1` drop the leftmost character, then `charSet.add(s[r])` takes the new one in.
- `res = max(res, r - l + 1)` after the shrink: `r - l + 1` is the window's length, counting both ends.

mistakes:
- Shrinking with `if` instead of `while` removes one character even when the repeat is further in: on `"abba"` it
  keeps `"bba"` and returns 3, not 2.
- The window's length is `r - l + 1`. `r - l` is one short, so `"a"` gives 0.
- Updating `res` before the shrink counts a window that still holds the repeat: `"bbbbb"` gives 2, not 1.
"""


# --- task ---
def length_of_longest_substring(s: str) -> int:
    """Return the length of the longest run of consecutive characters in s with no character repeated. s may be empty
    and may contain any characters, including spaces. Example: "abcabcbb" -> 3 ("abc")."""
    charSet = set()
    l = 0
    res = 0

    for r in range(len(s)):
        while s[r] in charSet:
            charSet.remove(s[l])
            l += 1
        charSet.add(s[r])
        res = max(res, r - l + 1)
    return res


if __name__ == "__main__":
    assert length_of_longest_substring("abcabcbb") == 3
    assert length_of_longest_substring("bbbbb") == 1
    assert length_of_longest_substring("pwwkew") == 3  # "wke": a substring, not a subsequence
    assert length_of_longest_substring("") == 0
    assert length_of_longest_substring("a") == 1
    assert length_of_longest_substring(" ") == 1
    assert length_of_longest_substring("abba") == 2  # the repeat is two steps in
    assert length_of_longest_substring("dvdf") == 3
    assert length_of_longest_substring("au") == 2
    assert length_of_longest_substring("tmmzuxt") == 5
