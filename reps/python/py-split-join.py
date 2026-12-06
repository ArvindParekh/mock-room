r"""Reverse the words with split and join

id: py-split-join
order: 470
minutes: 1
why here: `split()` with no argument also drops extra spaces, which saves most string-cleaning code.
signals: \.split\(\)|\" \"\.join|' '\.join

shape: `s.split()` breaks s into words on any run of spaces and ignores spaces at the ends. Reverse the list and
glue it back with `" ".join`.

key lines:
- `words = s.split()` with no argument: no empty strings, however many spaces there are.
- `" ".join(words[::-1])`: the separator is the string you call join on, and the list goes inside.

mistakes:
- `s.split(" ")` splits at every single space, so runs of spaces give empty strings and the result keeps extra
  spaces. Call `split()` with no argument.
- `" ".join(words.reverse())` raises a TypeError: `reverse()` reverses in place and returns None. Use
  `words[::-1]`.
- `words.join(" ")` is the JavaScript order, and raises an AttributeError: lists have no join. Write
  `" ".join(words)`, which is the same order as Java's `String.join(" ", words)`.
"""


# --- task ---
def reverse_words(s: str) -> str:
    """The words of s in reverse order, separated by single spaces, with no spaces at the start or end. In s, words
    are separated by one or more spaces. Example: reverse_words("  hello   world ") == "world hello"."""
    words = s.split()
    return " ".join(words[::-1])


if __name__ == "__main__":
    assert reverse_words("the sky is blue") == "blue is sky the"
    assert reverse_words("  hello   world ") == "world hello"
    assert reverse_words("one") == "one"
    assert reverse_words("   a   ") == "a"
    assert reverse_words("a b  c") == "c b a"
