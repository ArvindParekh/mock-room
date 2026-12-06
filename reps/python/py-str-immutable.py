r"""Replace one character of a string

id: py-str-immutable
order: 230
minutes: 1.5
why here: Strings are immutable: `s[i] = "x"` is a TypeError.
signals: immutable|does not support item assignment|strings have no append|has no attribute 'append'

shape: A string can't be changed in place, so build a new one: everything before i, then the new character, then
everything after i.

key lines:
- `s[:i] + ch + s[i + 1:]`: `s[:i]` stops before i, and `s[i + 1:]` starts after it, so position i is the only one
  replaced.

mistakes:
- `s[i] = ch` raises `TypeError: 'str' object does not support item assignment`. Slice and concatenate, or use
  `chars = list(s)`, set `chars[i]`, then `"".join(chars)`.
- `s[:i] + ch + s[i:]` inserts ch and keeps the old character: the second slice must start at `i + 1`.
- `s.replace(s[i], ch)` replaces every copy of that character, not only the one at i.
"""


# --- task ---
def replace_at(s: str, i: int, ch: str) -> str:
    """Return s with the character at index i replaced by the single character ch. 0 <= i < len(s).
    replace_at("cat", 1, "o") -> "cot"."""
    return s[:i] + ch + s[i + 1:]


if __name__ == "__main__":
    assert replace_at("cat", 1, "o") == "cot"
    assert replace_at("cat", 0, "b") == "bat"
    assert replace_at("cat", 2, "r") == "car"  # the last index
    assert replace_at("a", 0, "z") == "z"
    assert replace_at("banana", 1, "o") == "bonana"  # only position 1 changes
    assert replace_at("aaa", 2, "b") == "aab"
