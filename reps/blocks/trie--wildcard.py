"""Search a trie with a wildcard letter

id: trie--wildcard
variant of: trie
order: 240
patterns: trie, backtracking
needs:
minutes: 7
problem: design-add-and-search-words-data-structure

shape: Same trie and the same insert, but search must handle ".", which matches any letter. A plain letter still
follows one branch; a "." has to try every child, so search becomes a dfs that branches at each dot and succeeds
if any branch reaches the end of a word.

key lines:
- `def dfs(j, root):` searches `word[j:]` starting from the node `root`, so a branch can resume the walk from any
  child at any position.
- On a ".", `for child in cur.children.values(): if dfs(i + 1, child): return True`, then `return False` after the
  loop: every branch failed.
- A plain letter walks exactly as in the base, and the end is still `return cur.end_of_word`, so a prefix of a word
  doesn't match.

mistakes:
- Pasting the base search treats "." as a letter of its own: no word contains it, so "b.d" is False after adding
  "bad". Branch over every child on a dot.
- `return dfs(i + 1, child)` inside the loop returns the first child's answer and never tries the others: after
  "bat" and "bed", "b.d" tries "a" first, fails, and says False. Return True only on a success, and False after the
  loop.
- Leaving out the `return False` after the loop lets the walk carry on from the same node as if the dot matched
  nothing: after adding "ab", "a.b" wrongly matches. The dot's loop decides the whole answer.
"""


# --- task ---
class TrieNode:
    """One node: `children` maps a letter to the next TrieNode, and `end_of_word` says whether an added word ends
    here."""

    def __init__(self):
        """A node with no children, where no word ends yet."""
        self.children = {}
        self.end_of_word = False


class WordDictionary:
    """A set of lowercase words that can be searched with "." standing for any one letter."""

    def __init__(self):
        """An empty dictionary: a root node that holds no letter."""
        self.root = TrieNode()

    def add_word(self, word: str) -> None:
        """Add word (non-empty, lowercase)."""
        cur = self.root
        for c in word:
            if c not in cur.children:
                cur.children[c] = TrieNode()
            cur = cur.children[c]
        cur.end_of_word = True

    def search(self, word: str) -> bool:
        """Return True if some added word matches word, False otherwise. word is non-empty; each "." matches any one
        letter and every other letter matches itself, and the whole word must match, not a prefix. Example: after
        adding "bad", both "b.d" and "..." match, but "b." doesn't."""

        def dfs(j, root):
            cur = root
            for i in range(j, len(word)):
                c = word[i]
                if c == ".":
                    for child in cur.children.values():
                        if dfs(i + 1, child):
                            return True
                    return False
                else:
                    if c not in cur.children:
                        return False
                    cur = cur.children[c]
            return cur.end_of_word

        return dfs(0, self.root)


if __name__ == "__main__":
    d = WordDictionary()
    d.add_word("bad")
    d.add_word("dad")
    d.add_word("mad")
    assert d.search("pad") is False
    assert d.search("bad") is True
    assert d.search(".ad") is True
    assert d.search("b..") is True
    assert d.search("b.") is False  # a prefix of "bad", not a whole word
    assert d.search("....") is False  # longer than every word
    w = WordDictionary()
    w.add_word("bat")
    w.add_word("bed")
    assert w.search("b.d") is True  # the first child, "a", is a dead end
    assert w.search("...") is True
    w.add_word("ab")
    assert w.search("a.b") is False
    assert w.search(".") is False  # no one-letter word
