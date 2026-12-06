r"""First letter that appears once

id: first-unique
order: 140
minutes: 3
problem: first-unique-character-in-a-string
kinds: empty, single-char, no-answer, all-same, at-ends, duplicates
example: first_unique("loveleetcode") == 2

prompt:
You get a string of lowercase letters. Return the index of the first letter that appears exactly once in
it, or -1 if there is none.

    first_unique("loveleetcode")  -> 2     ("v")
"""
from collections import Counter


# --- reference ---
def first_unique(s: str) -> int:
    counts = Counter(s)
    for i, ch in enumerate(s):
        if counts[ch] == 1:
            return i
    return -1


# --- mutants ---
def falls_off_the_end(s):
    """no-answer: when no letter is unique the loop just ends, so it returns None instead of -1."""
    counts = Counter(s)
    for i, ch in enumerate(s):
        if counts[ch] == 1:
            return i


def min_of_uniques(s):
    """no-answer: it takes min() of the unique letters' positions, and min() of nothing raises ValueError."""
    counts = Counter(s)
    return min(s.index(ch) for ch in counts if counts[ch] == 1)


def skips_last_letter(s):
    """at-ends: `range(len(s) - 1)` never looks at the last letter, so when it's the only unique one the answer is
    -1: "aabbc"."""
    counts = Counter(s)
    for i in range(len(s) - 1):
        if counts[s[i]] == 1:
            return i
    return -1


def looks_ahead_only(s):
    """all-same: it checks only that the letter doesn't appear again later, so the last copy of any letter looks
    unique: "aaaa" gives 3."""
    for i, ch in enumerate(s):
        if ch not in s[i + 1:]:
            return i
    return -1


def toggles_on_repeat(s):
    """duplicates: it adds a letter the first time and removes it the second, but a third copy adds it back, so a
    letter seen three times looks unique: "xxxy" gives 2."""
    first = {}
    for i, ch in enumerate(s):
        if ch in first:
            del first[ch]
        else:
            first[ch] = i
    return min(first.values()) if first else -1


if __name__ == "__main__":
    assert first_unique("") == -1  # empty
    assert first_unique("z") == 0  # single-char
    assert first_unique("aabb") == -1  # no-answer
    assert first_unique("aaaa") == -1  # all-same
    assert first_unique("abb") == 0  # at-ends
    assert first_unique("aabbc") == 4  # at-ends
    assert first_unique("xxxy") == 3  # duplicates
