r"""Letter counts as a tuple key

id: py-tuple-key
order: 60
minutes: 1.5
why here: Group Anagrams has two classic crashes: `[0 * 26]` is `[0]`, and a list can't be a dict key.
signals: unhashable|can't be dict keys|as a dict key|tuple\(count|\[0 \* 26\]|`0 \* 26`

shape: Count letters in a list of 26 zeros, then freeze it with `tuple(...)`: a tuple can be a dict key and a list
can't, because a list can change after it's stored.

key lines:
- `count = [0] * 26`: the `* 26` goes outside the brackets, repeating the list's one item 26 times.
- `count[ord(c) - ord("a")] += 1`: subtracting `ord("a")` turns "a" to "z" into 0 to 25.
- `return tuple(count)`: equal counts make equal tuples, so all anagrams land on one key.

mistakes:
- `[0 * 26]` is `[0]`: the multiply happens inside the list, giving one zero. Any letter past "a" then raises an
  IndexError. Write `[0] * 26`.
- `return count` hands back a list, and using it as a dict key raises a TypeError (unhashable type: 'list').
- `count[ord(c)]` without `- ord("a")` raises an IndexError: `ord("a")` is 97.
"""


# --- task ---
def anagram_key(word: str) -> tuple[int, ...]:
    """Return the 26 letter counts of word (index 0 for "a", 25 for "z") as a tuple, so it can be a dict key. word has
    only the letters a to z and may be empty. "cab" -> (1, 1, 1, 0, 0, ..., 0)."""
    count = [0] * 26
    for c in word:
        count[ord(c) - ord("a")] += 1
    return tuple(count)


if __name__ == "__main__":
    assert anagram_key("cab") == tuple([1, 1, 1] + [0] * 23)
    assert anagram_key("") == tuple([0] * 26)  # an empty word still has 26 counts
    assert anagram_key("zz") == tuple([0] * 25 + [2])
    assert type(anagram_key("ab")) is tuple  # a list can't be a dict key
    assert anagram_key("aab") == anagram_key("aba") == tuple([2, 1] + [0] * 24)
    assert anagram_key("aab") != anagram_key("abb")
    assert len({anagram_key("ab"): 1, anagram_key("ba"): 2, anagram_key("bb"): 3}) == 2  # anagrams share a key
