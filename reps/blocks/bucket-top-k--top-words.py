"""Top k words, ties in alphabetical order

id: bucket-top-k--top-words
variant of: bucket-top-k
order: 30
patterns: counting, top-k
needs: group-anagrams
minutes: 5
problem: top-k-frequent-words

shape: Same counts and buckets, but now the order of the answer matters: highest count first, and words with the
same count in alphabetical order. The buckets already give the first rule; sorting each bucket's words before you
read it gives the second.

key lines:
- `for w in sorted(freq[i]):` reads one bucket in alphabetical order. A dict keeps words in the order they first
  appeared, which isn't alphabetical.
- `if len(res) == k: return res` can now stop in the middle of a bucket, so the sort must come before it: the
  alphabetically first words of a tie are the ones kept.

mistakes:
- Pasting the top-k loop without the sort returns tied words in the order they first appeared: `["b", "a"]` with
  k = 1 gives `["b"]` instead of `["a"]`.
- Sorting the whole answer at the end with `sorted(res)` puts it in alphabetical order across counts too:
  `["b", "b", "a"]` with k = 2 must be `["b", "a"]`, not `["a", "b"]`.
- `heapq.nlargest(k, count, key=count.get)` looks right, but it breaks ties by first appearance, not alphabetically.
  A heap needs the tie rule in its key, like `(-count[w], w)`.
"""


# --- task ---
def top_k_frequent_words(words: list[str], k: int) -> list[str]:
    """Return the k words that appear most often in words, most frequent first; words with the same count go in
    alphabetical order. words is non-empty, all lowercase, and 1 <= k <= the number of distinct words.
    Example: ["i", "love", "code", "i", "love", "it"], k = 2 -> ["i", "love"]."""
    count = {}
    freq = [[] for i in range(len(words) + 1)]  # freq[c] = the words that appear exactly c times

    for w in words:
        count[w] = 1 + count.get(w, 0)
    for w, c in count.items():
        freq[c].append(w)

    res = []
    for i in range(len(freq) - 1, 0, -1):
        for w in sorted(freq[i]):
            res.append(w)
            if len(res) == k:
                return res


if __name__ == "__main__":
    assert top_k_frequent_words(["i", "love", "code", "i", "love", "it"], 2) == ["i", "love"]
    assert top_k_frequent_words(["b", "a"], 1) == ["a"]  # a tie goes alphabetical, not first seen
    assert top_k_frequent_words(["b", "b", "a"], 2) == ["b", "a"]  # count first, then letters
    assert top_k_frequent_words(["x"], 1) == ["x"]
    assert top_k_frequent_words(["c", "b", "a", "c", "b", "a"], 2) == ["a", "b"]  # a tie cut in the middle
    assert top_k_frequent_words(["dog", "cat", "dog", "ant", "cat", "dog"], 3) == ["dog", "cat", "ant"]
    assert top_k_frequent_words(["bb", "b", "bb", "b"], 2) == ["b", "bb"]  # "b" sorts before "bb"
    assert top_k_frequent_words(["z", "y", "z", "y", "x"], 3) == ["y", "z", "x"]
