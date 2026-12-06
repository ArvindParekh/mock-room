"""Palindrome with one deletion allowed

id: two-pointers--one-delete
variant of: two-pointers
order: 50
patterns: two-pointers
needs:
minutes: 5
problem: valid-palindrome-ii

shape: Same two pointers walking in from both ends, but the first mismatch isn't the end: you may delete one
character. You can't tell which side the extra character is on, so try skipping the left one and try skipping the
right one, and check that what's left between the pointers is a plain palindrome.

key lines:
- `return is_pal(l + 1, r) or is_pal(l, r - 1)` at the first mismatch: one try per side.
- `is_pal` is the base's loop with no deletions left, so any mismatch inside it is final.
- Only the part between the pointers needs checking: everything outside it has already matched.

mistakes:
- Pasting the base returns False at the first mismatch: "abca" is True, by deleting the "c".
- Trying only one side misses the other: "cbbcc" needs the right one deleted and "ccbbc" the left one.
- Calling `valid_palindrome` itself on the rest, instead of a check with no deletions, lets a second deletion
  through: "abcda" needs two, so it must be False.
"""


# --- task ---
def valid_palindrome(s: str) -> bool:
    """s is non-empty and lowercase a-z. Return True if s reads the same forwards and backwards, or would after
    deleting at most one character. Example: "aba" -> True, "abca" -> True (delete the "c"), "abc" -> False."""

    def is_pal(l, r):
        while l < r:
            if s[l] != s[r]:
                return False
            l, r = l + 1, r - 1
        return True

    l, r = 0, len(s) - 1
    while l < r:
        if s[l] != s[r]:
            return is_pal(l + 1, r) or is_pal(l, r - 1)
        l, r = l + 1, r - 1
    return True


if __name__ == "__main__":
    assert valid_palindrome("aba") is True
    assert valid_palindrome("abca") is True  # the first mismatch isn't the end
    assert valid_palindrome("abc") is False
    assert valid_palindrome("a") is True
    assert valid_palindrome("ab") is True  # delete either one
    assert valid_palindrome("cbbcc") is True  # delete on the right
    assert valid_palindrome("ccbbc") is True  # delete on the left
    assert valid_palindrome("abcda") is False  # would need two deletions
    assert valid_palindrome("deeee") is True
