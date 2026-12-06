"""Split a string into words, with a cache

id: dp-memo
order: 380
patterns: dp-1d
needs: dp-1d
minutes: 5
problem: word-break

shape: dfs(i) asks whether the rest of s, from index i on, can be split into words, and answers it by trying every
word that fits at i and asking the same question from where that word ends. The same i comes up again and again, so
cache each answer the first time you work it out.

key lines:
- `@cache` on the nested `dfs` is the memoization: the first call with a given `i` runs, and every later call with
  that `i` returns the stored answer. It needs `from functools import cache` at the top of the file.
- `if i == len(s): return True`: reaching the end means every character was used by some word.
- `if s[i:i + len(w)] == w and dfs(i + len(w)): return True`: this word fits here and the rest splits too. A slice
  that runs past the end comes back short, so it fails the `==` without an index error.
- NeetCode writes it bottom-up instead: `dp[i]` means "s[i:] can be split", filled backwards from
  `dp[len(s)] = True`. It's the same recurrence with a loop in place of the recursion.

mistakes:
- Without the cache it's exponential: on "aaa...ab" with ["a", "aa", "aaa"], every way of splitting the a's is tried
  and each fails at the "b", so the same indexes are solved millions of times. With `@cache` each index is solved
  once: memoization is recursion plus a cache.
- `return dfs(i + len(w))` inside the loop gives up after the first word that fits, even when that answer is False:
  on "abcd" with ["a", "abc", "d"], "a" leads nowhere but "abc" then "d" works. Return only when it's True.
- If you try prefixes instead (`s[i:j]` for every j), check them against `set(word_dict)`, not the list: `in` on a
  list compares against every word, one by one.
"""
from functools import cache


# --- task ---
def word_break(s: str, word_dict: list[str]) -> bool:
    """Return True if s can be cut into pieces that are all words from word_dict (a word may be used any number of
    times), else False. s and every word are non-empty. Example: "applepenapple", ["apple", "pen"] -> True."""

    @cache
    def dfs(i):
        if i == len(s):
            return True
        for w in word_dict:
            if s[i:i + len(w)] == w and dfs(i + len(w)):
                return True
        return False

    return dfs(0)


if __name__ == "__main__":
    assert word_break("leetcode", ["leet", "code"]) is True
    assert word_break("applepenapple", ["apple", "pen"]) is True  # a word can be reused
    assert word_break("catsandog", ["cats", "dog", "sand", "and", "cat"]) is False
    assert word_break("a", ["a"]) is True
    assert word_break("a", ["b"]) is False
    assert word_break("abcd", ["a", "abc", "d"]) is True  # the first word that fits leads nowhere: keep trying
    assert word_break("aaaaaaa", ["aaaa", "aaa"]) is True
    assert word_break("a" * 35 + "b", ["a", "aa", "aaa"]) is False  # takes minutes without the cache
