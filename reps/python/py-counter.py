r"""Top two with Counter

id: py-counter
order: 30
minutes: 1
why here: Counting is the first tool in half of all array problems; Counter does it in one call.
signals: \bCounter\b|most_common

shape: `Counter(s)` counts every item in one call, and `.most_common(k)` returns the k biggest counts as
`(item, count)` tuples, biggest first.

key lines:
- `Counter(s).most_common(2)`: a list of two `(char, count)` tuples. On equal counts it keeps the order the items
  were first seen.

mistakes:
- `list(Counter(s).items())[:2]` gives the first two characters seen, not the two most common: a Counter's items come
  in insertion order. `most_common` is what sorts by count.
- `Counter(s).most_common()` with no argument returns every character. Pass the 2.
"""
from collections import Counter


# --- task ---
def top_two(s: str) -> list[tuple[str, int]]:
    """Return the two most common characters of s with their counts, most common first; on a tie, the one seen first
    in s comes first. s has at least two different characters. "banana" -> [("a", 3), ("n", 2)]."""
    return Counter(s).most_common(2)


if __name__ == "__main__":
    assert top_two("banana") == [("a", 3), ("n", 2)]
    assert top_two("ab") == [("a", 1), ("b", 1)]
    assert top_two("abb") == [("b", 2), ("a", 1)]  # most common first, not first seen
    assert top_two("aabbcc") == [("a", 2), ("b", 2)]  # a three-way tie: the first two seen
    assert top_two("zzzyx") == [("z", 3), ("y", 1)]
    assert top_two("mississippi") == [("i", 4), ("s", 4)]
    assert type(top_two("ab")[0]) is tuple
