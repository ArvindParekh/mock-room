"""Group words by their letter counts

id: group-anagrams
order: 20
patterns: counting
needs: two-sum-map
minutes: 3
problem: group-anagrams

shape: Two words are anagrams when they have the same count of every letter. So count each word's letters into 26
slots, use those counts as a dict key, and every word with the same key lands in the same group.

key lines:
- `res = defaultdict(list)` gives an empty list for a key it hasn't seen, so `res[key].append(s)` works the first
  time too.
- `count[ord(c) - ord("a")] += 1` turns a letter into its slot: "a" is 0, "z" is 25.
- `res[tuple(count)].append(s)` uses the counts as the key. A tuple can be a key because it can't change.

mistakes:
- `[0 * 26]` is `[0]`: the multiplication happens inside, giving a list with one zero. Write `[0] * 26` for 26 zeros.
- A list can't be a dict key (`TypeError: unhashable type: 'list'`) because it can change after it's stored.
  Convert it with `tuple(count)`.
- `return res.values()` returns a dict view, not a list, and LeetCode rejected it twice. Return
  `list(res.values())`.
- Keying on which letters appear, like `tuple(sorted(set(s)))`, puts "aab" and "abb" together. The counts matter, not
  only the letters.
"""
from collections import defaultdict


# --- task ---
def group_anagrams(strs: list[str]) -> list[list[str]]:
    """Group the words that are anagrams of each other (the same letters, each used the same number of times). Words
    are lowercase a-z and may be empty. Return a list of groups; the groups, and the words inside each group, may be in
    any order. Example: ["eat", "tea", "tan"] -> [["eat", "tea"], ["tan"]]."""
    res = defaultdict(list)  # letter counts -> the words with those counts
    for s in strs:
        count = [0] * 26
        for c in s:
            count[ord(c) - ord("a")] += 1
        res[tuple(count)].append(s)
    return list(res.values())


if __name__ == "__main__":
    assert sorted(map(sorted, group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))) == [
        ["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
    assert group_anagrams(["a"]) == [["a"]]
    assert group_anagrams([""]) == [[""]]  # a list, not a dict view
    assert isinstance(group_anagrams(["ab", "ba"]), list)
    assert sorted(map(sorted, group_anagrams(["aab", "abb"]))) == [["aab"], ["abb"]]  # same letters, other counts
    assert sorted(map(sorted, group_anagrams(["abc", "cba", "abc"]))) == [["abc", "abc", "cba"]]  # repeats stay
    assert sorted(map(sorted, group_anagrams(["", "b", ""]))) == [["", ""], ["b"]]
    assert sorted(map(sorted, group_anagrams(["az", "za", "zz"]))) == [["az", "za"], ["zz"]]
