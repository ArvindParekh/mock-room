r"""Count words with a dict

id: py-dict-count
order: 10
minutes: 1
why here: Python's hash map is a dict, and counting with `.get(x, 0)` is the first tool in most array problems.
signals: hashmap|hash map|\.get\(\w+, 0\)|KeyError

shape: A dict maps each word to its count, and `count.get(w, 0)` reads a count or 0 for a word you haven't seen
yet, so one line both starts a count and bumps it.

key lines:
- `count = {}` is an empty dict. There is no HashMap class to import: the dict is built in.
- `count[w] = count.get(w, 0) + 1`: `get` returns its second argument when the key is missing, where `count[w]`
  would raise a KeyError.

mistakes:
- `count[w] += 1` raises a KeyError on a word's first appearance, because there is no value to add to yet. Write
  `count[w] = count.get(w, 0) + 1`.
- `count.get(w) + 1` raises a TypeError on a new word: without a default, `get` returns None, and None + 1 fails.
"""


# --- task ---
def count_words(words: list[str]) -> dict[str, int]:
    """Return a plain dict (not a Counter or defaultdict) from each word to how many times it appears.
    ["a", "b", "a"] -> {"a": 2, "b": 1}."""
    count = {}
    for w in words:
        count[w] = count.get(w, 0) + 1
    return count


if __name__ == "__main__":
    assert count_words(["a", "b", "a"]) == {"a": 2, "b": 1}
    assert count_words([]) == {}
    assert count_words(["x"]) == {"x": 1}
    assert count_words(["go", "go", "go"]) == {"go": 3}
    assert count_words(["A", "a"]) == {"A": 1, "a": 1}  # case matters: two different keys
    assert count_words(["b", "a", "b", "c", "a", "b"]) == {"b": 3, "a": 2, "c": 1}
    assert type(count_words(["a"])) is dict  # the drill is the plain dict
