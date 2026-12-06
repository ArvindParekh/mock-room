"""Find the longest path of equal values

id: tree-global--univalue
variant of: tree-global
order: 200
patterns: tree-dfs, tree-dp
needs: tree-depth
minutes: 6
problem: longest-univalue-path

shape: Same split between what the dfs returns and what it records, with one added rule: a child's branch only
extends through this node when the child has the same value. So the dfs returns the length of the longest
same-value branch going down from a node (in edges), and a child with a different value contributes 0.

key lines:
- `left = dfs(node.left)` and `right = dfs(node.right)` run for every child, whatever its value, because a
  different-valued child can still hold a long path of its own further down.
- `if node.left and node.left.val == node.val: left_arm = left + 1`: the edge to the child counts only when the
  values match; otherwise this side gives 0.
- `res = max(res, left_arm + right_arm)` records the path that bends here, and `return max(left_arm, right_arm)`
  hands the parent one arm, as in the base.

mistakes:
- Pasting the base diameter ignores the values: [5, 4, 5, 1, 1, None, 5] gives 4, but the longest path of equal
  values is 5 -> 5 -> 5, which is 2. Count a child's arm only when its value matches.
- Recursing only into children with the same value misses paths lower down: in [1, 2, None, 2, 2] the 2s form a
  path of length 2 under a root of 1. Call dfs on both children every time, then decide whether their arm counts.
- `node.left.val` on a missing child raises AttributeError. Check `node.left and ...` before reading its value.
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
def longest_univalue_path(root: TreeNode | None) -> int:
    """Return the number of edges on the longest path between two nodes where every node on the path has the same
    value. The path need not pass through the root. An empty tree or a single node gives 0. Example:
    [5, 4, 5, 1, 1, None, 5] gives 2 (5 -> 5 -> 5 down the right side)."""
    res = 0

    def dfs(node):
        nonlocal res
        if not node:
            return 0
        left = dfs(node.left)
        right = dfs(node.right)
        left_arm, right_arm = 0, 0
        if node.left and node.left.val == node.val:
            left_arm = left + 1
        if node.right and node.right.val == node.val:
            right_arm = right + 1
        res = max(res, left_arm + right_arm)
        return max(left_arm, right_arm)

    dfs(root)
    return res


if __name__ == "__main__":
    assert longest_univalue_path(build_tree([5, 4, 5, 1, 1, None, 5])) == 2
    assert longest_univalue_path(build_tree([1, 4, 5, 4, 4, None, 5])) == 2  # 4 -> 4 -> 4 bends at the left 4
    assert longest_univalue_path(None) == 0
    assert longest_univalue_path(build_tree([1])) == 0
    assert longest_univalue_path(build_tree([1, 1])) == 1
    assert longest_univalue_path(build_tree([1, 2, None, 2, 2])) == 2  # under a root with a different value
    assert longest_univalue_path(build_tree([7, 7, 7, 7, 7, 7, 7])) == 4
    assert longest_univalue_path(build_tree([-1, -1, None, -1])) == 2  # a chain
    assert longest_univalue_path(build_tree([2, 2, 2, None, None, 2])) == 3
