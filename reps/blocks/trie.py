"""Build a trie: a tree of letters

id: trie
order: 240
patterns: trie
needs:
minutes: 6
problem: implement-trie-prefix-tree

shape: Each node maps a letter to the next node, starting from an empty root. A word is a path of letters from the
root; a flag on the node where it ends tells a whole word apart from a prefix of a longer one.

key lines:
- `self.children = {}` and `self.end_of_word = False` in `TrieNode.__init__`, so every node gets its own dict.
- `if c not in cur.children: cur.children[c] = TrieNode()`, then `cur = cur.children[c]`: reuse the branch if it's
  there, grow it if not.
- All three methods walk the same way from `self.root`. `search` ends with `return cur.end_of_word`, `starts_with`
  with `return True`.

mistakes:
- Keep the names you were given: in `starts_with` the parameter is `prefix`, so a loop over `word` raises a
  NameError.
- `search` that ends with `return True` says "app" is a word after inserting only "apple". Return
  `cur.end_of_word`.
- `children = {}` written in the class body, outside `__init__`, is one dict shared by every node, so all letters
  hang off every node and "pp" looks like a prefix of "apple". Assign `self.children` inside `__init__`.
- `cur.children[c] = TrieNode()` without the `if c not in cur.children` check replaces an existing branch, so
  inserting "app" wipes out "apple".
"""


# --- task ---
class TrieNode:
    """One node: `children` maps a letter to the next TrieNode, and `end_of_word` says whether an inserted word ends
    here."""

    def __init__(self):
        """A node with no children, where no word ends yet."""
        self.children = {}
        self.end_of_word = False


class Trie:
    """A prefix tree of lowercase words."""

    def __init__(self):
        """An empty trie: a root node that holds no letter."""
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        """Add word (non-empty, lowercase) to the trie."""
        cur = self.root
        for c in word:
            if c not in cur.children:
                cur.children[c] = TrieNode()
            cur = cur.children[c]
        cur.end_of_word = True

    def search(self, word: str) -> bool:
        """Return True if word was inserted as a whole word, False otherwise."""
        cur = self.root
        for c in word:
            if c not in cur.children:
                return False
            cur = cur.children[c]
        return cur.end_of_word

    def starts_with(self, prefix: str) -> bool:
        """Return True if some inserted word begins with prefix (a whole word counts), False otherwise."""
        cur = self.root
        for c in prefix:
            if c not in cur.children:
                return False
            cur = cur.children[c]
        return True


if __name__ == "__main__":
    t = Trie()
    t.insert("apple")
    assert t.search("apple") is True
    assert t.search("app") is False  # a prefix, not an inserted word
    assert t.starts_with("app") is True
    assert t.starts_with("apple") is True  # a whole word is a prefix of itself
    assert t.starts_with("b") is False
    assert t.starts_with("pp") is False  # a prefix starts at the first letter
    t.insert("app")
    assert t.search("app") is True
    assert t.search("apple") is True  # inserting "app" kept the longer word
    assert t.search("apples") is False  # longer than any inserted word
    empty = Trie()
    assert empty.search("a") is False
