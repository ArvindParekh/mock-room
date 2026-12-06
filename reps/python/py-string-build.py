r"""Build a string with join

id: py-string-build
order: 210
minutes: 1.5
why here: Strings have no append and no .reverse(); join is how Python builds strings.
signals: ['\"]['\"]\.join|append to a string|build (a|the) string|\+= in a loop

shape: Python's StringBuilder is a list: collect the pieces in it, then glue them with `"".join(pieces)` once at the
end.

key lines:
- `res = [c.lower() for c in s if c.isalnum()]`: `isalnum` is true for letters and digits.
- `return "".join(res)`: join is a method of the separator string, here the empty string, and it takes the list.

mistakes:
- `res = ""` then `res.append(c)` raises an AttributeError: strings have no append. Collect in a list and join it.
- `res.join("")` raises an AttributeError: lists have no join. The separator comes first: `"".join(res)`.
- `c.isalpha()` drops the digits. `isalnum` keeps letters and digits.
"""


# --- task ---
def clean(s: str) -> str:
    """Return only the letters and digits of s, lowercased, built with "".join(...). "A man, 3!" -> "aman3"."""
    res = [c.lower() for c in s if c.isalnum()]
    return "".join(res)


if __name__ == "__main__":
    assert clean("A man, 3!") == "aman3"
    assert clean("") == ""
    assert clean("!!!") == ""
    assert clean("Race Car") == "racecar"
    assert clean("R2-D2") == "r2d2"  # digits stay
    assert clean("abc") == "abc"
    assert type(clean("ab")) is str  # a string, not the list of pieces
