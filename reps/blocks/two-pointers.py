"""Two pointers from both ends

id: two-pointers
order: 50
patterns: two-pointers
needs:
minutes: 4
problem: valid-palindrome

shape: Start one pointer at each end and walk them toward each other. Skip anything that isn't a letter or digit,
compare the two characters ignoring case, and stop at the first mismatch. No cleaned copy of the string is built.

key lines:
- `l, r = 0, len(s) - 1` and `while l < r:` stop when the pointers meet: the middle character has nothing to match.
- `while l < r and not s[l].isalnum(): l += 1` skips punctuation and spaces. The `l < r` keeps it from running off
  the end.
- `if s[l].lower() != s[r].lower(): return False` compares without case, then `l, r = l + 1, r - 1` moves both.

mistakes:
- A str has no `.append`, because strings can't change. To build one, append to a list and `"".join` it at the end;
  here the two pointers avoid building anything.
- A str has no `.reverse()` either. `s[::-1]` makes a reversed copy, which costs O(n) extra space.
- The inner `while not s[l].isalnum():` loops must also check `l < r`. On `".,"` nothing is alphanumeric, so `l`
  walks past the end and `s[l]` raises an IndexError.
- Compare `s[l].lower()` with `s[r].lower()`: "A" and "a" are different characters, so "Aa" would come out False.
"""


# --- task ---
def is_palindrome(s: str) -> bool:
    """Return True if s reads the same forwards and backwards after keeping only its letters and digits and ignoring
    case. s may be empty or have no letters or digits at all; both count as palindromes. Use O(1) extra space.
    Example: "A man, a plan, a canal: Panama" -> True."""
    l, r = 0, len(s) - 1
    while l < r:
        while l < r and not s[l].isalnum():
            l += 1
        while r > l and not s[r].isalnum():
            r -= 1
        if s[l].lower() != s[r].lower():
            return False
        l, r = l + 1, r - 1
    return True


if __name__ == "__main__":
    assert is_palindrome("A man, a plan, a canal: Panama") is True
    assert is_palindrome("race a car") is False
    assert is_palindrome("") is True
    assert is_palindrome(" ") is True
    assert is_palindrome(".,") is True  # nothing to compare: the skip loops must stop at r
    assert is_palindrome("Aa") is True  # case doesn't count
    assert is_palindrome("0P") is False  # a digit is kept, and "0" isn't "p"
    assert is_palindrome("ab_a") is True  # "_" isn't a letter or digit
    assert is_palindrome("a.") is True
    assert is_palindrome("No 'x' in Nixon") is True
