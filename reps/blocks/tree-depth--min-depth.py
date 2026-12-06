"""Measure a tree's shortest root-to-leaf path

id: tree-depth--min-depth
variant of: tree-depth
order: 190
patterns: tree-dfs
needs:
minutes: 3
problem: minimum-depth-of-binary-tree

shape: The dual of max depth, but `max` can't become `min` one for one: a missing child isn't a path to a leaf, so
it must not count as depth 0. When a node has only one child, its depth comes from that child alone; only a node
with two children takes the smaller side.

key lines:
- `if not root.left: return 1 + min_depth(root.right)` (and the mirror for a missing right child): a one-child node
  isn't a leaf, so the path has to go on down the side that exists.
- `return 1 + min(min_depth(root.left), min_depth(root.right))` only when both children exist.
- A BFS works too and can stop sooner: the first leaf it pops is on the shortest path.

mistakes:
- Pasting the base with `min` for `max` counts a missing child as a path of depth 0: [1, 2] gives 1, but the root
  isn't a leaf, so the answer is 2. Handle a missing child before taking the min.
- Handling only a missing left child still lets a missing right child win the min: [1, 2] fails the same way.
  Check both sides.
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
def min_depth(root: TreeNode | None) -> int:
    """Return the number of nodes on the shortest path from the root down to a leaf (a node with no children). An
    empty tree (None) has depth 0. Example: [2, None, 3, None, 4] has depth 3: the root has only one child, so it
    isn't a leaf."""
    if not root:
        return 0
    if not root.left:
        return 1 + min_depth(root.right)
    if not root.right:
        return 1 + min_depth(root.left)
    return 1 + min(min_depth(root.left), min_depth(root.right))


if __name__ == "__main__":
    assert min_depth(build_tree([3, 9, 20, None, None, 15, 7])) == 2
    assert min_depth(build_tree([2, None, 3, None, 4, None, 5, None, 6])) == 5  # a chain: the only leaf is at the end
    assert min_depth(None) == 0  # empty tree
    assert min_depth(build_tree([1])) == 1
    assert min_depth(build_tree([1, 2])) == 2  # only a left child: the root isn't a leaf
    assert min_depth(build_tree([1, None, 2])) == 2  # only a right child
    assert min_depth(build_tree([1, 2, 3, 4, None, None, None, 5])) == 2
    assert min_depth(build_tree([0, -1, -2, -3, None, None, -4])) == 3
