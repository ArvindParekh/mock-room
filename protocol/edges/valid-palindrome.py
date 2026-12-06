r"""Palindrome, ignoring punctuation

id: valid-palindrome
order: 30
minutes: 3
problem: valid-palindrome
kinds: empty, single-char, two, case, spaces
example: is_palindrome("step on no pets") == True

prompt:
A phrase is a palindrome if, once you lowercase its letters and drop every character that isn't a letter
or a digit, it reads the same forwards and backwards. Return whether s is one.

    is_palindrome("step on no pets")  -> True
"""


# --- reference ---
def is_palindrome(s: str) -> bool:
    chars = [c.lower() for c in s if c.isalnum()]
    return chars == chars[::-1]


# --- mutants ---
def keeps_case(s):
    """case: it drops punctuation but never lowercases, so "Racecar" isn't a palindrome to it."""
    chars = [c for c in s if c.isalnum()]
    return chars == chars[::-1]


def drops_only_spaces(s):
    """spaces: it removes spaces but keeps punctuation, so the comma in "A man, a plan..." breaks the mirror."""
    t = s.replace(" ", "").lower()
    return t == t[::-1]


def skips_one(s):
    """spaces: its two pointers skip one non-letter with `if` instead of `while`, so after two in a row, like ", " in
    "A man, a plan...", the second one (the space) gets compared with a letter."""
    l, r = 0, len(s) - 1
    while l < r:
        if not s[l].isalnum():
            l += 1
        if not s[r].isalnum():
            r -= 1
        if s[l].lower() != s[r].lower():
            return False
        l += 1
        r -= 1
    return True


def stops_before_middle(s):
    """two: it loops `while l < r - 1`, so the innermost pair is never compared: "ab" comes out True."""
    chars = [c.lower() for c in s if c.isalnum()]
    l, r = 0, len(chars) - 1
    while l < r - 1:
        if chars[l] != chars[r]:
            return False
        l += 1
        r -= 1
    return True


def compares_first(s):
    """empty: it compares chars[l] and chars[r] before checking there's anything left, so "" (or ".,") raises
    IndexError."""
    chars = [c.lower() for c in s if c.isalnum()]
    l, r = 0, len(chars) - 1
    while chars[l] == chars[r]:
        if l >= r:
            return True
        l += 1
        r -= 1
    return False


if __name__ == "__main__":
    assert is_palindrome("step on no pets") == True  # spaces
    assert is_palindrome("") == True  # empty
    assert is_palindrome(".,") == True  # empty
    assert is_palindrome("a") == True  # single-char
    assert is_palindrome("ab") == False  # two
    assert is_palindrome("Racecar") == True  # case
    assert is_palindrome("A man, a plan, a canal: Panama") == True  # spaces
    assert is_palindrome("race a car") == False  # spaces
