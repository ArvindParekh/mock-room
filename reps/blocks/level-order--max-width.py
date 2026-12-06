"""Measure a tree's widest level, gaps included

id: level-order--max-width
variant of: level-order
order: 220
patterns: tree-bfs
needs: tree-depth
minutes: 6
problem: maximum-width-of-binary-tree

shape: Same level-by-level queue, but each node travels with its position in its level, as if the tree were full.
The children of position `p` sit at `2 * p` and `2 * p + 1` on the next level, so a level's width is its last
position minus its first, plus one, however many gaps lie between.

key lines:
- `q = deque([(root, 0)])` and `node, pos = q.popleft()`: the queue holds (node, position) pairs.
- `q.append((node.left, 2 * pos))` and `q.append((node.right, 2 * pos + 1))`: a missing node still takes up its
  positions, which is how the gaps get counted.
- `first = q[0][1]` before the `for` loop; after it, `pos` is the last node's position, so the width is
  `pos - first + 1`.
- Positions double on every level, which is safe in Python because its ints don't overflow. In Java you'd subtract
  the level's first position from each child's to keep them small.

mistakes:
- Pasting the base and taking the largest number of nodes in a level ignores the gaps: [1, 3, 2, 5, None, None, 9]
  has 2 nodes on its bottom level but a width of 4. Track positions.
- `pos - first` without the `+ 1` counts the spaces between the ends, not the positions: a level with one node has
  width 1, not 0.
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
def width_of_binary_tree(root: TreeNode | None) -> int:
    """Return the width of the widest level. A level's width counts every position from its leftmost node to its
    rightmost node, including the empty positions between them that a full tree would fill. The tree is non-empty.
    Example: [1, 3, 2, 5, None, None, 9] gives 4: the bottom level runs from 5 to 9 across four positions."""
    res = 0
    q = deque([(root, 0)])
    while q:
        first = q[0][1]
        for i in range(len(q)):
            node, pos = q.popleft()
            if node.left:
                q.append((node.left, 2 * pos))
            if node.right:
                q.append((node.right, 2 * pos + 1))
        res = max(res, pos - first + 1)
    return res


if __name__ == "__main__":
    assert width_of_binary_tree(build_tree([1, 3, 2, 5, 3, None, 9])) == 4
    assert width_of_binary_tree(build_tree([1, 3, 2, 5, None, None, 9])) == 4  # two nodes, two gaps between
    assert width_of_binary_tree(build_tree([1, 3, 2, 5, None, None, 9, 6, None, 7])) == 7
    assert width_of_binary_tree(build_tree([1, 3, 2, 5])) == 2
    assert width_of_binary_tree(build_tree([1])) == 1
    assert width_of_binary_tree(build_tree([1, 2])) == 1
    assert width_of_binary_tree(build_tree([1, 2, None, 3, None, 4])) == 1  # a chain leaning left
    assert width_of_binary_tree(build_tree([1, 2, 3, 4, None, None, 5])) == 4
    assert width_of_binary_tree(build_tree([1, 1, 1, 1, None, None, 1, 1, None, None, 1])) == 8
