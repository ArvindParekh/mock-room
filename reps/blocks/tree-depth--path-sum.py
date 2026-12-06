"""Carry a running sum down to the leaves

id: tree-depth--path-sum
variant of: tree-depth
order: 190
patterns: tree-dfs
needs:
minutes: 4
problem: path-sum

shape: Same recursion down the tree, but information flows the other way: a running sum goes down as an argument,
and the answer is decided at the leaves, not built up from None. Add the node's value, and at a leaf compare the
sum with the target; anywhere else, ask either child.

key lines:
- `dfs(node, cur_sum)` carries the sum of the path so far; `cur_sum += node.val` adds this node.
- `if not node.left and not node.right: return cur_sum == target_sum`: the check happens at a real leaf.
- `if not node: return False`: a missing child isn't the end of a path, so it can't complete one.
- `return dfs(node.left, cur_sum) or dfs(node.right, cur_sum)`: one good path is enough.

mistakes:
- Pasting the base's base case and checking the sum at None, `if not node: return cur_sum == target_sum`, treats a
  missing child as a path end: [1, 2] with target 1 says True, though 1 alone isn't a root-to-leaf path. Check at a
  node with no children.
- Stopping early when `cur_sum > target_sum` assumes values only grow, but they can be negative: 1 -> -2 -> 1 -> -1
  reaches -1 after passing above it. Walk every path to its leaf.
- `and` instead of `or` between the two calls asks for both sides to work. One path is enough.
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
def has_path_sum(root: TreeNode | None, target_sum: int) -> bool:
    """Return True if some path from the root down to a leaf (a node with no children) has values adding up to
    target_sum, False otherwise. Values may be negative. An empty tree has no paths, so it gives False. Example:
    [5, 4, 8, 11, None, 13, 4, 7, 2, None, None, None, 1] with target_sum = 22 gives True (5 + 4 + 11 + 2)."""

    def dfs(node, cur_sum):
        if not node:
            return False
        cur_sum += node.val
        if not node.left and not node.right:
            return cur_sum == target_sum
        return dfs(node.left, cur_sum) or dfs(node.right, cur_sum)

    return dfs(root, 0)


if __name__ == "__main__":
    big = build_tree([5, 4, 8, 11, None, 13, 4, 7, 2, None, None, None, 1])
    assert has_path_sum(big, 22) is True
    assert has_path_sum(big, 26) is True  # 5 + 8 + 13, down the right side
    assert has_path_sum(build_tree([1, 2, 3]), 5) is False
    assert has_path_sum(None, 0) is False  # an empty tree has no paths, even for 0
    assert has_path_sum(build_tree([1, 2]), 1) is False  # 1 has a child, so it isn't a leaf
    assert has_path_sum(build_tree([1, 2]), 3) is True
    assert has_path_sum(build_tree([1]), 1) is True
    assert has_path_sum(build_tree([1, -2, -3, 1, 3, -2, None, -1]), -1) is True  # 1 - 2 + 1 - 1
    assert has_path_sum(build_tree([-2, None, -3]), -5) is True
