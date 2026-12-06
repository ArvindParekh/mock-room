r"""Longest word with max and key

id: py-max-key
order: 240
minutes: 1
why here: `key=` works the same in max, min, sorted and sort; it's the tool that replaces most custom comparisons.
signals: \bmax\([^)]*key=|\bmin\([^)]*key=|key=len

shape: `max(words, key=len)` compares the words by their length and returns the word itself; on a tie it keeps the
first one it saw.

key lines:
- `max(words, key=len)`: pass `len` itself, not `len()`. max calls it on each word.

mistakes:
- `max(words)` compares the strings alphabetically, so `["hello", "yo"]` gives "yo". Add `key=len`.
- `max(len(w) for w in words)` returns the longest length, an int, not the word.
- `sorted(words, key=len)[-1]` returns the last of the tied words, not the first.
"""


# --- task ---
def longest_word(words: list[str]) -> str:
    """Return the longest word; on a tie, the one that comes first. words is non-empty.
    ["hi", "hello", "hey"] -> "hello"."""
    return max(words, key=len)


if __name__ == "__main__":
    assert longest_word(["hi", "hello", "hey"]) == "hello"
    assert longest_word(["a"]) == "a"
    assert longest_word(["hello", "yo"]) == "hello"  # longest, not last in A to Z
    assert longest_word(["abc", "xyz", "de"]) == "abc"  # a tie: the first one
    assert longest_word(["bb", "aa"]) == "bb"
    assert longest_word(["", "a"]) == "a"
    assert type(longest_word(["ab", "c"])) is str  # the word, not its length
