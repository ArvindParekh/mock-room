"""Check a tree is complete by queueing the gaps too

id: level-order--complete
variant of: level-order
order: 220
patterns: tree-bfs
needs: tree-depth
minutes: 5
problem: check-completeness-of-a-binary-tree

shape: Same queue, but missing children go in as None instead of being skipped, and there's no need to split into
levels. Walking a complete tree in level order, every real node comes before every gap. So once a None comes off
the queue, everything after it must be None too.

key lines:
- `q.append(node.left)` and `q.append(node.right)` with no `if`: the gaps are the information here.
- `if node:` keeps going; `else:` means the first gap, and then `while q: if q.popleft(): return False`, since any
  real node after a gap breaks completeness.
- No `for i in range(len(q))`: one continuous level order is enough, because a gap matters whichever level it's on.

mistakes:
- Pasting the base's `if node.left: q.append(node.left)` throws away the gaps, and without them no check can tell
  [1, 2, 3, 4, 5, None, 7] (a gap before 7) from a complete tree. Queue None children too.
- Stopping at the first gap and returning True skips the check on what comes after it: [1, 2, 3, None, 4] has a gap
  and then 4, so it isn't complete. Drain the queue and look for a real node.
- Checking each node on its own (no right child without a left one) misses a gap between two parents:
  [1, 2, 3, 4, None, 5] passes that test at every node, but 2's missing right child comes before 5.
"""
from collections import deque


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
def is_complete_tree(root: TreeNode | None) -> bool:
    """A binary tree is complete if every level is full except maybe the last, and the last level's nodes are as far
    left as possible. Return True if the tree is complete, False otherwise. The tree is non-empty. Example:
    [1, 2, 3, 4, 5, 6] gives True; [1, 2, 3, 4, 5, None, 7] gives False, because of the gap before 7."""
    q = deque([root])
    while q:
        node = q.popleft()
        if node:
            q.append(node.left)
            q.append(node.right)
        else:
            while q:
                if q.popleft():
                    return False
    return True


if __name__ == "__main__":
    assert is_complete_tree(build_tree([1, 2, 3, 4, 5, 6])) is True
    assert is_complete_tree(build_tree([1, 2, 3, 4, 5, None, 7])) is False
    assert is_complete_tree(build_tree([1])) is True
    assert is_complete_tree(build_tree([1, 2])) is True
    assert is_complete_tree(build_tree([1, None, 2])) is False
    assert is_complete_tree(build_tree([1, 2, 3, None, 4])) is False
    assert is_complete_tree(build_tree([1, 2, 3, 4, None, 5])) is False  # the gap is under 2, before 3's child
    assert is_complete_tree(build_tree([1, 2, 3, None, None, 6, 7])) is False
    assert is_complete_tree(build_tree([1, 2, 3, 4, 5, 6, 7])) is True  # full
    assert is_complete_tree(build_tree([1, 2, 3, 4])) is True
