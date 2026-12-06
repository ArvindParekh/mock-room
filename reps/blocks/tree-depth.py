"""Measure a tree's depth with recursion

id: tree-depth
order: 190
patterns: tree-dfs
needs:
minutes: 2
problem: maximum-depth-of-binary-tree

shape: An empty tree has depth 0. Any other tree is its root plus the deeper of its two subtrees, so ask each child
for its depth and add one.

key lines:
- `if not root: return 0` is the base case: every path down ends at a None child, and this line stops it there.
- `return 1 + max(max_depth(root.left), max_depth(root.right))`: the 1 is this node, the max picks the deeper side.

mistakes:
- An iterative BFS that starts with `q = deque([root])` puts None in the queue when the tree is empty, and popping
  it then crashes on `node.left`. Put `if not root: return 0` before building the queue.
- The base case `if not root: return 0` is what makes the recursion stop. A base case that only checks for a leaf
  (`not root.left and not root.right`) still calls into a missing child and crashes on a node with one child.
- `1 + max_depth(root.left) + max_depth(root.right)` counts every node instead of the longest path. Take the `max`
  of the two sides.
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
def max_depth(root: TreeNode | None) -> int:
    """Return the number of nodes on the longest path from the root down to a leaf. An empty tree (None) has
    depth 0. Example: [3, 9, 20, None, None, 15, 7] has depth 3."""
    if not root:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))


if __name__ == "__main__":
    assert max_depth(build_tree([3, 9, 20, None, None, 15, 7])) == 3
    assert max_depth(None) == 0  # empty tree
    assert max_depth(build_tree([1])) == 1
    assert max_depth(build_tree([1, None, 2])) == 2  # one child only
    assert max_depth(build_tree([1, 2, None, 3, None, 4])) == 4  # a chain leaning left
    assert max_depth(build_tree([1, 2, 3, 4, 5, 6, 7])) == 3  # a full tree: depth, not the count of 7 nodes
    assert max_depth(build_tree([0, -1, -1, None, -2])) == 3
    assert max_depth(build_tree([1, 2, 3, None, None, 4, None, None, 5])) == 4
