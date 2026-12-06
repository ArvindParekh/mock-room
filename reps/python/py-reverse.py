r"""Reverse with a slice

id: py-reverse
order: 220
minutes: 1
why here: Slicing with step -1 reverses any string or list; it's the one-line check.
signals: \[::-1\]|reverse(d)? (a |the )?(string|list)|\.reverse\(

shape: `s[::-1]` is a new reversed copy of s (start and stop left empty, step -1), so a palindrome is a string equal
to its own reverse.

key lines:
- `return s == s[::-1]`: the comparison is already True or False, so return it directly.

mistakes:
- `s.reverse()` raises an AttributeError: strings have no reverse method. (On a list, `.reverse()` works in place
  and returns None.)
- `s == reversed(s)` is always False: `reversed` returns an iterator, not a string. Use the slice.
"""


# --- task ---
def is_palindrome_word(s: str) -> bool:
    """Return True if s reads the same backward as forward (exact characters, case matters), otherwise False.
    "level" -> True."""
    return s == s[::-1]


if __name__ == "__main__":
    assert is_palindrome_word("level") is True
    assert is_palindrome_word("ab") is False
    assert is_palindrome_word("a") is True
    assert is_palindrome_word("") is True
    assert is_palindrome_word("abca") is False
    assert is_palindrome_word("Aa") is False  # case matters
    assert is_palindrome_word("abba") is True
