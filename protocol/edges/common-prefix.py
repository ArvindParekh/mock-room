r"""Longest common prefix

id: common-prefix
order: 120
minutes: 3
problem: longest-common-prefix
kinds: empty, single, no-answer, whole
example: common_prefix(["flower", "flow", "flight"]) == "fl"

prompt:
You get a list of at least one string. Return the longest string that every one of them starts with.

    common_prefix(["flower", "flow", "flight"])  -> "fl"
"""


# --- reference ---
def common_prefix(words: list[str]) -> str:
    prefix = words[0]
    for w in words[1:]:
        while not w.startswith(prefix):
            prefix = prefix[:-1]
    return prefix


# --- mutants ---
def indexes_past_end(words):
    """empty: it reads w[i] without checking w is that long, so a shorter word after the first, like "" in
    ["abc", ""], raises IndexError."""
    first = words[0]
    for i, ch in enumerate(first):
        for w in words[1:]:
            if w[i] != ch:
                return first[:i]
    return first


def restarts_when_empty(words):
    """single: it builds the prefix from pairs of neighbors starting from "", so one word (no pairs) gives "";
    and since "" also means "not started", a prefix that has run out can come back: ["car", "dog", "door"]
    gives "do"."""
    prefix = ""
    for i in range(len(words) - 1):
        a, b = prefix or words[i], words[i + 1]
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        prefix = a[:k]
    return prefix


def substring_not_prefix(words):
    """no-answer: it shrinks the prefix until it's found *in* each word rather than at its start, so
    ["car", "racecar"] gives "car"."""
    prefix = words[0]
    for w in words[1:]:
        while prefix not in w:
            prefix = prefix[:-1]
    return prefix


def first_word_fallback(words):
    """whole: when zip runs out without a mismatch it returns the first word, but zip stops at the shortest one:
    ["interview", "inter", "internet"] gives "interview"."""
    for i, chars in enumerate(zip(*words)):
        if len(set(chars)) > 1:
            return words[0][:i]
    return words[0]


if __name__ == "__main__":
    assert common_prefix(["abc"]) == "abc"  # single
    assert common_prefix(["abc", ""]) == ""  # empty
    assert common_prefix(["", "abc"]) == ""  # empty
    assert common_prefix(["dog", "racecar", "car"]) == ""  # no-answer
    assert common_prefix(["car", "racecar"]) == ""  # no-answer
    assert common_prefix(["car", "dog", "door"]) == ""  # no-answer
    assert common_prefix(["interview", "inter", "internet"]) == "inter"  # whole
