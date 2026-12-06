"""Use a BST's order to skip subtrees outside a range

id: tree-bounds--range-sum
variant of: tree-bounds
order: 210
patterns: tree-state, bst
needs: tree-depth
minutes: 4
problem: range-sum-of-bst

shape: The bounds are now given and fixed, and the BST order tells you which side can still hold values inside
them. A node below `low` has only smaller values on its left, so only its right side can contribute; a node above
`high` only its left. A node inside the range counts and both sides are searched.

key lines:
- `if root.val < low: return range_sum_bst(root.right, low, high)`: skip the node and its whole left subtree, but
  keep searching to the right.
- `if root.val > high: return range_sum_bst(root.left, low, high)`: the mirror case.
- `return root.val + range_sum_bst(root.left, ...) + range_sum_bst(root.right, ...)` for a node inside
  `[low, high]`.

mistakes:
- Returning 0 for a node below `low` throws away its right subtree, which can still hold values in range: in
  [8, 3, 10, 1, 6], 3 is below a low of 4, but 6 under it counts. Go right instead.
- Going the wrong way, left for a node below `low`, searches the side that's even smaller and skips the side that
  matters.
- Pasting the base's strict `low < node.val < high` leaves out the ends, but here both ends are included: with
  low = 7, 7 itself counts. Use `<` and `>` only for the outside tests.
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
def range_sum_bst(root: TreeNode | None, low: int, high: int) -> int:
    """The tree is a binary search tree (possibly empty) with distinct values, and low <= high. Return the sum of
    the values from low to high, both ends included. Skip the subtrees that can't hold such values. Example:
    [10, 5, 15, 3, 7, None, 18] with low = 7, high = 15 gives 32 (7 + 10 + 15)."""
    if not root:
        return 0
    if root.val < low:
        return range_sum_bst(root.right, low, high)
    if root.val > high:
        return range_sum_bst(root.left, low, high)
    return root.val + range_sum_bst(root.left, low, high) + range_sum_bst(root.right, low, high)


if __name__ == "__main__":
    assert range_sum_bst(build_tree([10, 5, 15, 3, 7, None, 18]), 7, 15) == 32  # both ends count
    assert range_sum_bst(build_tree([10, 5, 15, 3, 7, 13, 18, 1, None, 6]), 6, 10) == 23
    assert range_sum_bst(None, 1, 5) == 0  # empty tree
    assert range_sum_bst(build_tree([5]), 5, 5) == 5
    assert range_sum_bst(build_tree([5]), 6, 9) == 0
    # 3 is below low, but 4, 6 and 7 under it are in range.
    assert range_sum_bst(build_tree([8, 3, 10, 1, 6, None, 14, None, None, 4, 7, 13]), 4, 13) == 48
    assert range_sum_bst(build_tree([0, -5, 5, -8, -2, 2, 8]), -5, 2) == -5  # negatives
    assert range_sum_bst(build_tree([10, 5, 15, 3, 7, None, 18]), 1, 100) == 58  # everything
