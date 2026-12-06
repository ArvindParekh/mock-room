"""Reverse the vowels with two pointers

id: two-pointers--reverse-vowels
variant of: two-pointers
order: 50
patterns: two-pointers
needs:
minutes: 4
problem: reverse-vowels-of-a-string

shape: Same two pointers walking in from both ends and skipping what doesn't count, but where they stop you swap
the two characters instead of comparing them. A str can't change, so swap inside a list of its characters and join
it back at the end.

key lines:
- `chars = list(s)` gives you something you can change: `s[l] = ...` on a str is a TypeError.
- `chars[l], chars[r] = chars[r], chars[l]` swaps in one line, then `l, r = l + 1, r - 1` moves past both.
- `while l < r and chars[l] not in vowels: l += 1` skips, with the same `l < r` guard as the base.

mistakes:
- Pasting the base's comparison and returning a bool answers a different question. And swapping on `s` itself,
  `s[l], s[r] = s[r], s[l]`, raises a TypeError: a str can't be changed in place.
- Listing only lowercase vowels leaves capitals where they are: "Aa" must give "aA".
- Dropping `l < r` from the skip loop runs off the end of a string with no vowels: on "xyz", `chars[l]` raises an
  IndexError.
"""


# --- task ---
def reverse_vowels(s: str) -> str:
    """Return s with its vowels (a, e, i, o, u, upper or lower case) in reverse order and every other character in its
    place. s may be empty. Example: "hello" -> "holle", "IceCreAm" -> "AceCreIm"."""
    vowels = set("aeiouAEIOU")
    chars = list(s)
    l, r = 0, len(chars) - 1
    while l < r:
        while l < r and chars[l] not in vowels:
            l += 1
        while l < r and chars[r] not in vowels:
            r -= 1
        chars[l], chars[r] = chars[r], chars[l]
        l, r = l + 1, r - 1
    return "".join(chars)


if __name__ == "__main__":
    assert reverse_vowels("hello") == "holle"
    assert reverse_vowels("IceCreAm") == "AceCreIm"
    assert reverse_vowels("") == ""
    assert reverse_vowels("xyz") == "xyz"  # no vowels: the skip must stop at r
    assert reverse_vowels("a") == "a"
    assert reverse_vowels("Aa") == "aA"  # capitals are vowels too
    assert reverse_vowels("a.b,e") == "e.b,a"
    assert reverse_vowels("leetcode") == "leotcede"
    assert reverse_vowels("aeiou") == "uoiea"
