"""Pass bounds down a tree to check a BST

id: tree-bounds
order: 210
patterns: tree-state, bst
needs: tree-depth
minutes: 4
problem: validate-binary-search-tree

shape: Every node must fit between bounds set by all its ancestors, not only its parent. Carry the bounds down: going
left, the current value becomes the new upper bound; going right, it becomes the new lower bound.

key lines:
- `dfs(root, float("-inf"), float("inf"))`: the root may hold any value.
- `if not (low < node.val < high): return False`, with strict `<` because duplicates aren't allowed.
- `dfs(node.left, low, node.val) and dfs(node.right, node.val, high)`: each child keeps one inherited bound and
  takes the current value as the other.

mistakes:
- Inside the nested dfs, recurse on `node.left` and `node.right`. Writing `root.left` checks the top node's
  children again at every level instead of walking down, so valid trees come back False.
- Comparing a node only with its parent misses [5, 4, 6, None, None, 3, 7]: 3 is a fine left child of 6, but it
  sits in 5's right subtree, so it must be greater than 5. Only bounds passed down from every ancestor catch it.
- `low <= node.val <= high` lets an equal value through, so [2, 2, 2] passes. Use strict `<` on both sides.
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
def is_valid_bst(root: TreeNode | None) -> bool:
    """Return True if the tree is a binary search tree: every value in a node's left subtree is less than the node's
    value, and every value in its right subtree is greater (no duplicates allowed). An empty tree is valid."""

    def dfs(node, low, high):
        if not node:
            return True
        if not (low < node.val < high):
            return False
        return dfs(node.left, low, node.val) and dfs(node.right, node.val, high)

    return dfs(root, float("-inf"), float("inf"))


if __name__ == "__main__":
    assert is_valid_bst(build_tree([2, 1, 3])) is True
    assert is_valid_bst(build_tree([5, 1, 4, None, None, 3, 6])) is False
    assert is_valid_bst(build_tree([5, 4, 6, None, None, 3, 7])) is False  # 3 is under 6 but less than 5
    assert is_valid_bst(build_tree([1])) is True
    assert is_valid_bst(None) is True  # an empty tree
    assert is_valid_bst(build_tree([2, 2, 2])) is False  # duplicates aren't allowed
    assert is_valid_bst(build_tree([1, 1])) is False
    assert is_valid_bst(build_tree([8, 4, 12, 2, 6, 10, 14, None, None, 5, 7])) is True
    assert is_valid_bst(build_tree([0, -5, 3, -8, -2])) is True  # negatives
