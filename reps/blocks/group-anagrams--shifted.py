"""Group words that shift into each other

id: group-anagrams--shifted
variant of: group-anagrams
order: 20
patterns: counting
needs: two-sum-map
minutes: 4
problem: group-shifted-strings

shape: Same grouping under a key in a defaultdict, but the key is a different fingerprint: how far each letter sits
after the word's first letter, counting round the alphabet. A shift moves every letter by the same amount, so those
distances stay the same, and words that shift into each other share a key.

key lines:
- `key.append((ord(c) - ord(s[0])) % 26)` measures each letter from the first one. The `% 26` wraps round: in
  Python `-25 % 26` is 1, so the "a" in "za" is 1 step after the "z". Java's `%` would give -25 here, which is why
  Java code adds 26 first; Python's doesn't need it.
- `res[tuple(key)].append(s)` as in group-anagrams: a tuple, because a list can't be a dict key.

mistakes:
- Pasting group-anagrams' letter counts groups "abc" with "bca", which aren't shifts of each other, and keeps "abc"
  apart from "bcd", which are. Here the order and spacing of the letters matter, not how many of each.
- Leaving out `% 26`: "az" gives (0, 25) but "ba" gives (0, -1), so two words that are shifts of each other land
  in different groups.
- Measuring from "a" (`ord(c) - ord("a")`) instead of from the word's first letter gives each word its own letters
  back, so nothing groups but exact copies.
"""
from collections import defaultdict


# --- task ---
def group_strings(strings: list[str]) -> list[list[str]]:
    """Shifting a word moves every letter one place on in the alphabet, with "z" wrapping round to "a": "abc" becomes
    "bcd", and "az" becomes "ba". Group the words that can be shifted into one another, any number of times. Words
    are non-empty, lowercase a-z. Return a list of groups; the groups, and the words in each, may be in any order.
    Example: ["abc", "bcd", "az", "ba", "a", "z"] -> [["abc", "bcd"], ["az", "ba"], ["a", "z"]]."""
    res = defaultdict(list)  # each letter's distance after the first letter -> the words with those distances
    for s in strings:
        key = []
        for c in s:
            key.append((ord(c) - ord(s[0])) % 26)
        res[tuple(key)].append(s)
    return list(res.values())


if __name__ == "__main__":
    assert sorted(map(sorted, group_strings(["abc", "bcd", "acef", "xyz", "az", "ba", "a", "z"]))) == [
        ["a", "z"], ["abc", "bcd", "xyz"], ["acef"], ["az", "ba"]]
    assert group_strings(["a"]) == [["a"]]
    assert isinstance(group_strings(["ab", "bc"]), list)
    assert sorted(map(sorted, group_strings(["abc", "bca"]))) == [["abc"], ["bca"]]  # same letters, not a shift
    assert sorted(map(sorted, group_strings(["az", "ba"]))) == [["az", "ba"]]  # wraps round from z to a
    assert sorted(map(sorted, group_strings(["abc", "bcd", "abc"]))) == [["abc", "abc", "bcd"]]
    assert sorted(map(sorted, group_strings(["ab", "abc"]))) == [["ab"], ["abc"]]  # different lengths
    assert sorted(map(sorted, group_strings(["zab", "abc", "yza", "aaa"]))) == [["aaa"], ["abc", "yza", "zab"]]
