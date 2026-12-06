"""Palindrome after deleting at most one character

id: palindrome-expand--delete-one
variant of: palindrome-expand
order: 450
patterns: palindrome, two-pointers
needs: two-pointers
minutes: 4
problem: valid-palindrome-ii

shape: Same matching pointers, run the other way: they start at the two ends of the whole string and walk inward,
because the question is about all of s, not its substrings. At the first mismatch you have one deletion to spend,
and it must be one of the two characters that don't match. So try both: without the left one, or without the
right one, is what's left between them a palindrome?

key lines:
- `l, r = 0, len(s) - 1` and `while l < r:` walk in from the ends, where the base walked out from a center.
- `skipL, skipR = s[l + 1:r + 1], s[l:r]`: the middle without `s[l]`, and the middle without `s[r]`.
- `return skipL == skipL[::-1] or skipR == skipR[::-1]`: one of them has to be a palindrome, and the deletion is
  used up either way.
- `return True` after the loop: no mismatch, no deletion needed.

mistakes:
- Pasting the base's expansions only finds palindromes that are already in s as substrings. Deleting a character
  from the middle joins its two sides: "abca" has no palindromic substring longer than 1, but without the "b" it
  is "aca". Walk inward from the ends instead.
- Trying only one of the two deletions fails half the cases: "eeeed" works only without the "d" on the right, and
  "deeee" only without the "d" on the left. Try both.
- Guessing which side to skip by peeking at the next character (`if s[l + 1] == s[r]: l += 1`) can pick the wrong
  side when both sides match next: in "abbab" it drops the "a" and fails, but dropping the last "b" leaves "abba".
  Check both options in full.
- `s[l + 1:r]` drops both characters instead of one, so "abc" wrongly passes. The slice end is exclusive: keep
  `s[r]` with `r + 1`.
"""


# --- task ---
def valid_palindrome(s: str) -> bool:
    """Return True if s reads the same backwards after deleting at most one of its characters. s is non-empty and
    all lowercase letters. Example: "abca" gives True (delete "b" or "c")."""
    l, r = 0, len(s) - 1
    while l < r:
        if s[l] != s[r]:
            skipL, skipR = s[l + 1:r + 1], s[l:r]
            return skipL == skipL[::-1] or skipR == skipR[::-1]
        l, r = l + 1, r - 1
    return True


if __name__ == "__main__":
    assert valid_palindrome("aba") is True
    assert valid_palindrome("abca") is True  # the deletion joins "a" and "ca"
    assert valid_palindrome("abc") is False
    assert valid_palindrome("a") is True
    assert valid_palindrome("ab") is True
    assert valid_palindrome("eeeed") is True  # only deleting the right side works
    assert valid_palindrome("deeee") is True  # only deleting the left side works
    assert valid_palindrome("abcda") is False  # two deletions needed
    assert valid_palindrome("abbab") is True  # skipping the left "a" looks right but only "abba" works
    assert valid_palindrome("cupuufxoohdfpgjdmysgvhmvffcnqxjjxqncffvmhvgsymdjgpfdhooxfuupucu") is True  # a long one
