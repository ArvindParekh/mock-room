"""Replace words by their shortest root with a trie

id: trie--replace-words
variant of: trie
order: 240
patterns: trie
needs:
minutes: 7
problem: replace-words

shape: Same insert to build the trie from the roots, but the lookup asks a different question: walking a word letter
by letter, stop at the first node where a root ends. That prefix is the shortest root of the word; if the walk
falls off the trie first, the word has no root and stays as it is.

key lines:
- The build loop is the base's `insert`, run once per root, with `cur.end_of_word = True` at each root's end.
- `if c not in cur.children: break` ends the walk with no root found, so `replacement` stays the whole word.
- `if cur.end_of_word: replacement = word[:i + 1]` and `break`, checked after each step, so the first root found
  is the shortest.
- `" ".join(res)` puts the sentence back together.

mistakes:
- Pasting the base `search` checks `end_of_word` only after walking the whole word, so "cattle" is never replaced
  by "cat": the walk falls off the trie at the second "t", and "cattle" itself isn't a root. Check at every step.
- Forgetting the `break` after finding a root keeps walking and keeps overwriting, so the longest root wins: with
  "a" and "aa", "aaaa" becomes "aa" instead of "a". Stop at the first root.
- `word[:i]` stops before index `i`, so it drops the letter that completed the root: "cattle" becomes "ca". The
  root is `word[:i + 1]`.
"""


# --- task ---
class TrieNode:
    """One node: `children` maps a letter to the next TrieNode, and `end_of_word` says whether a root ends here."""

    def __init__(self):
        """A node with no children, where no root ends yet."""
        self.children = {}
        self.end_of_word = False


def replace_words(dictionary: list[str], sentence: str) -> str:
    """dictionary holds roots, which are lowercase words. sentence is lowercase words separated by single spaces.
    Replace every word that starts with some root by the shortest such root, and return the new sentence. Example:
    ["cat", "bat", "rat"] and "the cattle was rattled by the battery" give "the cat was rat by the bat"."""
    root = TrieNode()
    for w in dictionary:
        cur = root
        for c in w:
            if c not in cur.children:
                cur.children[c] = TrieNode()
            cur = cur.children[c]
        cur.end_of_word = True

    res = []
    for word in sentence.split(" "):
        replacement = word
        cur = root
        for i in range(len(word)):
            c = word[i]
            if c not in cur.children:
                break
            cur = cur.children[c]
            if cur.end_of_word:
                replacement = word[:i + 1]
                break
        res.append(replacement)
    return " ".join(res)


if __name__ == "__main__":
    assert replace_words(["cat", "bat", "rat"], "the cattle was rattled by the battery") == "the cat was rat by the bat"
    assert replace_words(["a", "b", "c"], "aadsfasf absbs bbab cadsfafs") == "a a b c"
    assert replace_words(["a", "aa", "aaa"], "aaaa aa a") == "a a a"  # the shortest root wins
    assert replace_words(["catt", "cat", "bat", "rat"], "the cattle was rattled") == "the cat was rat"
    assert replace_words(["cat"], "ca cat") == "ca cat"  # a word shorter than the root stays
    assert replace_words(["xyz"], "hello") == "hello"
    assert replace_words(["the"], "the") == "the"  # a word that is itself a root
    assert replace_words(["ab", "b"], "abc bc cab") == "ab b cab"  # a root must start the word
