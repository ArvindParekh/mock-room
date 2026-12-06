"""Track a global best while returning heights

id: tree-global
order: 200
patterns: tree-dfs, tree-dp
needs: tree-depth
minutes: 4
problem: diameter-of-binary-tree

shape: The longest path bends at some node, going down its left side and down its right side. So a dfs returns each
node's height to its parent, and on the way records the path that bends at that node in an outside variable.

key lines:
- `res = max(res, left + right)` records the path that bends here. With heights counted in nodes (None is 0),
  `left + right` is exactly its number of edges.
- `return 1 + max(left, right)` hands the parent one branch only, the taller one: a path through the parent can't
  use both of this node's sides.
- `nonlocal res` lets the nested dfs assign to the outer `res`; without it `res = ...` makes a new local and raises
  UnboundLocalError. NeetCode writes `res = [0]` and `res[0] = ...` instead, which works because changing a list's
  item doesn't assign the name.

mistakes:
- The dfs returns a number, not a node: `left = dfs(node.left)` is a height, so `left.val` raises AttributeError.
  Use `left` itself.
- Keep two things apart: what the dfs returns to its parent (one branch, `1 + max(left, right)`) and what it records
  as the answer (the path through this node, `left + right`). Returning `1 + left + right` lets a path bend twice.
- Returning only the path through the root misses longer paths that bend lower down. Check every node with the
  `res = max(...)` line and return `res`.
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
def diameter_of_binary_tree(root: TreeNode | None) -> int:
    """Return the number of edges on the longest path between any two nodes. The path need not pass through the
    root. An empty tree or a single node gives 0. Example: [1, 2, 3, 4, 5] gives 3 (4 -> 2 -> 1 -> 3)."""
    res = 0

    def dfs(node):
        nonlocal res
        if not node:
            return 0
        left = dfs(node.left)
        right = dfs(node.right)
        res = max(res, left + right)
        return 1 + max(left, right)

    dfs(root)
    return res


if __name__ == "__main__":
    assert diameter_of_binary_tree(build_tree([1, 2, 3, 4, 5])) == 3
    assert diameter_of_binary_tree(build_tree([1, 2])) == 1
    assert diameter_of_binary_tree(build_tree([1])) == 0  # one node, no edges
    assert diameter_of_binary_tree(None) == 0
    assert diameter_of_binary_tree(build_tree([1, 2, None, 3, None, 4])) == 3  # a chain: edges, not nodes
    # The longest path, 7 -> 5 -> 3 -> 2 -> 4 -> 6 -> 8, bends at 2 and never reaches the root.
    low = build_tree([1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8])
    assert diameter_of_binary_tree(low) == 6
    assert diameter_of_binary_tree(build_tree([1, 2, 3, 4, None, None, 5])) == 4
    assert diameter_of_binary_tree(build_tree([0, -1, -2])) == 2
