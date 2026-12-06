"""Walk a tree level by level with a queue

id: level-order
order: 220
patterns: tree-bfs
needs: tree-depth
minutes: 4
problem: binary-tree-level-order-traversal

shape: A queue holds the nodes waiting to be visited, in order. At the start of each round the queue holds exactly
one level, so take that many nodes off the front, record their values, and put their children on the back.

key lines:
- `for i in range(len(q)):` reads `len(q)` once, when the level starts, so the loop pops only this level's nodes
  even as their children join the back of the queue.
- `level.append(node.val)`, then `q.append(node.left)` and `q.append(node.right)` only for children that exist.
- `res.append(level)` after the `for` loop: one list per level.

mistakes:
- `deque([root])` with root None puts None in the queue, and popping it gives a crash on `node.val` (or `[[]]` if
  you skip None nodes). Return `[]` for an empty tree before building the queue.
- `level.append(node)` puts the node objects in the answer. Append `node.val`.
- An inner `while q:` instead of `for i in range(len(q))` also pops the children you added, so the whole tree
  lands in one level. Fix the count before the loop starts.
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
def level_order(root: TreeNode | None) -> list[list[int]]:
    """Return the tree's values level by level, top to bottom, each level left to right. An empty tree gives [].
    Example: [3, 9, 20, None, None, 15, 7] gives [[3], [9, 20], [15, 7]]."""
    if not root:
        return []
    res = []
    q = deque([root])
    while q:
        level = []
        for i in range(len(q)):
            node = q.popleft()
            level.append(node.val)
            if node.left:
                q.append(node.left)
            if node.right:
                q.append(node.right)
        res.append(level)
    return res


if __name__ == "__main__":
    assert level_order(build_tree([3, 9, 20, None, None, 15, 7])) == [[3], [9, 20], [15, 7]]
    assert level_order(None) == []  # empty tree
    assert level_order(build_tree([1])) == [[1]]
    assert level_order(build_tree([1, 2, 3, 4, 5, 6, 7])) == [[1], [2, 3], [4, 5, 6, 7]]
    assert level_order(build_tree([1, None, 2, None, 3])) == [[1], [2], [3]]  # a chain leaning right
    assert level_order(build_tree([1, 2, 3, 4, None, None, 5])) == [[1], [2, 3], [4, 5]]  # gaps inside a level
    assert level_order(build_tree([0, -1, 1, -1])) == [[0], [-1, 1], [-1]]  # repeated values
