"""Carry the path's maximum down to count good nodes

id: tree-bounds--good-nodes
variant of: tree-bounds
order: 210
patterns: tree-state
needs: tree-depth
minutes: 4
problem: count-good-nodes-in-binary-tree

shape: Same idea of passing down what all the ancestors imply, but there is one value to carry, the largest seen on
the path so far, and the answer is a count instead of a yes or no. A node is good when it's at least that maximum;
then the maximum is updated for its children.

key lines:
- `dfs(root, root.val)`: the root is compared with itself, so it's always good.
- `res = 1 if node.val >= max_val else 0`, with `>=` because an equal value is still good.
- `max_val = max(max_val, node.val)`, then `res += dfs(node.left, max_val)` and the same for the right: each child
  gets the maximum of every ancestor, not only its parent's value.

mistakes:
- Passing `node.val` down instead of the running maximum compares a node with its parent only: in
  [5, 1, None, 3], 3 beats its parent 1, but 5 above it is bigger, so 3 isn't good.
- Starting the maximum at 0, `dfs(root, 0)`, makes a negative root bad, and every node below it is then measured
  against a 0 that isn't on the path: [-1, -2, -1] gives 0 instead of 2. Start at `root.val`.
- Pasting the base's strict `<` habit as `node.val > max_val` makes equal values bad, starting with the root
  itself. Ties are good: use `>=`.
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
def good_nodes(root: TreeNode | None) -> int:
    """A node is good if no node on the path from the root down to it has a greater value. Return how many nodes
    are good. The tree is non-empty, and the root is always good. Example: [3, 1, 4, 3, None, 1, 5] gives 4: the
    root 3, the 3 under 1, the 4 and the 5."""

    def dfs(node, max_val):
        if not node:
            return 0
        res = 1 if node.val >= max_val else 0
        max_val = max(max_val, node.val)
        res += dfs(node.left, max_val)
        res += dfs(node.right, max_val)
        return res

    return dfs(root, root.val)


if __name__ == "__main__":
    assert good_nodes(build_tree([3, 1, 4, 3, None, 1, 5])) == 4
    assert good_nodes(build_tree([3, 3, None, 4, 2])) == 3  # equal to the max still counts
    assert good_nodes(build_tree([1])) == 1
    assert good_nodes(build_tree([5, 1, None, 3])) == 1  # 3 beats its parent but not the root
    assert good_nodes(build_tree([2, None, 4, 10, 8, None, None, 4])) == 4
    assert good_nodes(build_tree([-1, -2, -1])) == 2
    assert good_nodes(build_tree([9, 8, 7, 6, 5])) == 1
    assert good_nodes(build_tree([1, 2, 3, 4, 5, 6, 7])) == 7  # values only grow going down
