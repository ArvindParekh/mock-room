"""Compare words by their counts, not their letters

id: group-anagrams--close-strings
variant of: group-anagrams
order: 20
patterns: counting
needs: two-sum-map
minutes: 4
problem: determine-if-two-strings-are-close

shape: Same 26-slot letter counts as group-anagrams, but the question about them changes. Swapping positions means
order doesn't matter, and swapping two letters everywhere means it doesn't matter which letter owns which count.
So two words are close when they use the same set of letters and their counts are the same numbers in some order.

key lines:
- `if (count1[i] == 0) != (count2[i] == 0): return False` checks that both words use exactly the same letters. The
  swaps only trade letters a word already has, so they can never bring in a new one.
- `return sorted(count1) == sorted(count2)` compares the counts as a collection of numbers, ignoring which letter
  owns which count.

mistakes:
- Pasting the anagram test, `count1 == count2`, demands the same count for each letter: "aab" and "bba" are close
  (swap "a" and "b" everywhere) but not anagrams.
- Comparing only the sorted counts lets in letters the other word doesn't have: "aab" and "ccd" both have counts 2
  and 1, but no swap turns an "a" into a "c".
- Comparing only which letters appear misses the counts: "aaab" and "aabb" use the same letters, but counts 3 and 1
  can't become 2 and 2.
"""


# --- task ---
def close_strings(word1: str, word2: str) -> bool:
    """Two moves are allowed on a word, as often as you like: swap the positions of any two of its characters, or pick
    two letters that both appear in it and swap them everywhere (every "a" becomes "b" and every "b" becomes "a").
    Return True if word1 can be turned into word2. Both are non-empty, lowercase a-z.
    Example: "abc", "bca" -> True; "aab", "bba" -> True; "a", "aa" -> False."""
    count1, count2 = [0] * 26, [0] * 26
    for c in word1:
        count1[ord(c) - ord("a")] += 1
    for c in word2:
        count2[ord(c) - ord("a")] += 1

    for i in range(26):
        if (count1[i] == 0) != (count2[i] == 0):
            return False
    return sorted(count1) == sorted(count2)


if __name__ == "__main__":
    assert close_strings("abc", "bca") is True
    assert close_strings("a", "aa") is False
    assert close_strings("aab", "bba") is True  # not anagrams, but close
    assert close_strings("aabccc", "bbcaaa") is True
    assert close_strings("aab", "ccd") is False  # same counts, different letters
    assert close_strings("aaab", "aabb") is False  # same letters, different counts
    assert close_strings("z", "z") is True
    assert close_strings("abbzzca", "babzzcz") is False
