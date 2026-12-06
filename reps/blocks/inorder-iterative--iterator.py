"""Pause an in-order walk between calls

id: inorder-iterative--iterator
variant of: inorder-iterative
order: 230
patterns: bst
needs: tree-depth
minutes: 6
problem: binary-search-tree-iterator

shape: Same stack walk, cut into pieces: the stack lives on the object, and each `next` call does one pop of the
base loop. Push the left edge once at the start; each `next` pops the smallest waiting node and pushes the left edge
of its right child, so the next smallest is on top again.

key lines:
- `while cur: self.stack.append(cur); cur = cur.left` in `__init__` pushes the root's left edge, so the smallest
  value is on top before the first call.
- In `next`: `node = self.stack.pop()`, then the same push loop from `node.right`, then `return node.val`. This is
  the base's `curr = curr.right` followed by the next round's push, done now so the stack is ready.
- `has_next` is `len(self.stack) > 0`: every node not yet returned is either on the stack or under a node on it.

mistakes:
- Pasting the base with a saved `self.curr` and checking only the stack in `has_next` loses the nodes that `curr`
  still points to: before the first push the stack is empty, so `has_next` says False on a full tree. Either push
  eagerly as here, or check both, the way the base's `while curr or stack:` does.
- Pushing only `node.right`, not its whole left edge, puts a value on top that isn't the next smallest: in
  [2, 1, 4, None, None, 3], after 2 comes 4 instead of 3.
- `return self.stack` from `has_next` returns the list itself, which isn't True or False. Return the bool,
  `len(self.stack) > 0`.
"""


# --- given ---
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def build_tree(vals):
    """A tree from LeetCode's level order, None for a missing child: [3, 9, 20, None, None, 15, 7]."""
    if not vals or vals[0] is None:
        return None
    root = TreeNode(vals[0])
    level, i = [root], 1
    while level and i < len(vals):
        nxt = []
        for node in level:
            if i < len(vals) and vals[i] is not None:
                node.left = TreeNode(vals[i])
                nxt.append(node.left)
            i += 1
            if i < len(vals) and vals[i] is not None:
                node.right = TreeNode(vals[i])
                nxt.append(node.right)
            i += 1
        level = nxt
    return root


# --- task ---
class BSTIterator:
    """Walks a binary search tree in sorted order, one value per call, using O(height) memory."""

    def __init__(self, root: TreeNode | None):
        """Get ready to walk the tree rooted at root, which may be empty."""
        self.stack = []
        cur = root
        while cur:
            self.stack.append(cur)
            cur = cur.left

    def next(self) -> int:
        """Return the smallest value not returned yet. It's only called when has_next() is True."""
        node = self.stack.pop()
        cur = node.right
        while cur:
            self.stack.append(cur)
            cur = cur.left
        return node.val

    def has_next(self) -> bool:
        """Return True if some value hasn't been returned yet, False otherwise."""
        return len(self.stack) > 0


if __name__ == "__main__":
    it = BSTIterator(build_tree([7, 3, 15, None, None, 9, 20]))
    assert it.next() == 3
    assert it.next() == 7
    assert it.has_next() is True
    assert it.next() == 9
    assert it.next() == 15
    assert it.next() == 20
    assert it.has_next() is False
    gap = BSTIterator(build_tree([2, 1, 4, None, None, 3]))
    assert [gap.next(), gap.next(), gap.next(), gap.next()] == [1, 2, 3, 4]  # 3 waits on 4's left
    chain = BSTIterator(build_tree([-1, None, 0, None, 5]))
    assert [chain.has_next(), chain.next(), chain.next(), chain.next(), chain.has_next()] == [True, -1, 0, 5, False]
    assert BSTIterator(None).has_next() is False  # an empty tree
