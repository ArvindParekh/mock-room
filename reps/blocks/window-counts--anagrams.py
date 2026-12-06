"""Every anagram in a string, with a fixed window

id: window-counts--anagrams
variant of: window-counts
order: 140
patterns: sliding-window, counting
needs: sliding-window
minutes: 5
problem: find-all-anagrams-in-a-string

shape: Same window with letter counts, but its size is fixed at len(p): each step counts s[r] in and, once the
window is one too long, counts s[l] out, so it slides without changing length. A window whose counts equal p's
counts is an anagram of p, and its start l goes in the answer.

key lines:
- `if r - l + 1 > len(p):` uncount `s[l]` and `l += 1`. An `if`, not a `while`: the window is only ever one too
  long.
- `if sCount == pCount: res.append(l)` compares two lists of 26 counts, a fixed cost per step.
- The counts live in `[0] * 26` lists, as in group-anagrams, so a letter that left the window is a 0 in its slot
  and the comparison stays exact.

mistakes:
- Counting in a dict, as the base does, leaves a letter that left the window as a key with count 0, and
  `{"b": 0, "a": 2} == {"a": 2}` is False: "baa" with p = "aa" gives [] instead of [1]. Delete the key at 0, or use
  the 26-slot lists.
- Appending `r`, where the window ends, instead of `l`, where it starts.
- Moving `l` before uncounting `s[l]` removes the wrong letter, the one that is staying in the window.
"""


# --- task ---
def find_anagrams(s: str, p: str) -> list[int]:
    """s and p are non-empty, lowercase a-z. Return, in increasing order, every index i where s[i:i + len(p)] is an
    anagram of p (the same letters, each the same number of times). Example: "cbaebabacd", p = "abc" -> [0, 6]."""
    res = []
    pCount, sCount = [0] * 26, [0] * 26
    for c in p:
        pCount[ord(c) - ord("a")] += 1

    l = 0
    for r in range(len(s)):
        sCount[ord(s[r]) - ord("a")] += 1
        if r - l + 1 > len(p):
            sCount[ord(s[l]) - ord("a")] -= 1
            l += 1
        if sCount == pCount:
            res.append(l)
    return res


if __name__ == "__main__":
    assert find_anagrams("cbaebabacd", "abc") == [0, 6]
    assert find_anagrams("abab", "ab") == [0, 1, 2]
    assert find_anagrams("a", "ab") == []  # p is longer than s
    assert find_anagrams("a", "a") == [0]
    assert find_anagrams("aaaa", "aa") == [0, 1, 2]
    assert find_anagrams("abc", "d") == []
    assert find_anagrams("baa", "aa") == [1]  # the "b" that left must count as 0
    assert find_anagrams("acdcaeccde", "c") == [1, 3, 6, 7]
    assert find_anagrams("eidbaooo", "ab") == [3]
