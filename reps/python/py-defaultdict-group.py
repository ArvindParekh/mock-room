r"""Group words with defaultdict

id: py-defaultdict-group
order: 20
minutes: 1.5
why here: `return res.values()` is a common Group Anagrams slip: it's a view, not a list.
signals: defaultdict|dict_values|\.values\(\)

shape: `defaultdict(list)` hands every new key an empty list the first time you touch it, so grouping is one append
per item.

key lines:
- `groups = defaultdict(list)`: pass `list` itself, the function that makes a fresh empty list for each new key.
- `return list(groups.values())`: `.values()` is a live view into the dict, not a list, and `list(...)` copies it
  into one. Dicts keep insertion order, so the groups come out in first-appearance order.

mistakes:
- `return groups.values()` returns a `dict_values` view. It holds the right groups but isn't a list, so it isn't
  equal to one and the checker rejects it. Wrap it in `list(...)`.
- `groups = {}` raises a KeyError on the first `groups[w[0]].append(w)`: a plain dict has no default value for a
  missing key.
- `defaultdict([])` raises a TypeError: it wants a function that makes the default (`list`), not a default value.
"""
from collections import defaultdict


# --- task ---
def group_by_first_letter(words: list[str]) -> list[list[str]]:
    """Group non-empty words by first letter. Return a list of groups, each a list in input order, with the groups in
    the order their letter first appears. ["ant", "bee", "ape"] -> [["ant", "ape"], ["bee"]]."""
    groups = defaultdict(list)
    for w in words:
        groups[w[0]].append(w)
    return list(groups.values())


if __name__ == "__main__":
    assert group_by_first_letter(["ant", "bee", "ape"]) == [["ant", "ape"], ["bee"]]
    assert type(group_by_first_letter(["ant"])) is list  # .values() alone is a view, not a list
    assert group_by_first_letter([]) == []
    assert group_by_first_letter(["cat"]) == [["cat"]]
    assert group_by_first_letter(["bee", "ant", "bat", "ant"]) == [["bee", "bat"], ["ant", "ant"]]  # duplicates stay
    assert group_by_first_letter(["a", "b", "c"]) == [["a"], ["b"], ["c"]]
    assert type(group_by_first_letter(["ant", "ape"])[0]) is list
