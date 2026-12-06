"""Check every node's balance while returning heights

id: tree-global--balanced
variant of: tree-global
order: 200
patterns: tree-dfs, tree-dp
needs: tree-depth
minutes: 4
problem: balanced-binary-tree

shape: Same dfs that returns heights and records something on the side, but what it records is a failure: compare
the two heights at each node, and if they differ by more than one, clear an outside flag. The answer is the flag.

key lines:
- `if abs(left - right) > 1: balanced = False` runs at every node, not only at the root.
- `return 1 + max(left, right)`: the parent still needs this node's height, exactly as in the base.
- `nonlocal balanced` lets the nested dfs change the outer flag.

mistakes:
- Comparing the heights of the root's two subtrees only misses an imbalance lower down:
  [1, 2, 2, 3, None, None, 3, 4, None, None, 4] has sides of equal height under the root, but each 2 has one side
  two deeper than the other. Check at every node.
- Without `nonlocal balanced`, `balanced = False` makes a new local name inside dfs, so the outer flag never changes
  and every tree comes back True, with no error to tell you.
- `>= 1` instead of `> 1` calls a difference of one unbalanced, so [1, 2] gives False. A difference of one is
  allowed.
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
def is_balanced(root: TreeNode | None) -> bool:
    """A tree is balanced if, at every node, the heights of its left and right subtrees differ by at most one.
    Return True if the tree is balanced, False otherwise. An empty tree is balanced. Example:
    [1, 2, 2, 3, 3, None, None, 4, 4] gives False: under the root, the left side has height 3 and the right 1."""
    balanced = True

    def dfs(node):
        nonlocal balanced
        if not node:
            return 0
        left = dfs(node.left)
        right = dfs(node.right)
        if abs(left - right) > 1:
            balanced = False
        return 1 + max(left, right)

    dfs(root)
    return balanced


if __name__ == "__main__":
    assert is_balanced(build_tree([3, 9, 20, None, None, 15, 7])) is True
    assert is_balanced(build_tree([1, 2, 2, 3, 3, None, None, 4, 4])) is False
    assert is_balanced(None) is True  # empty tree
    assert is_balanced(build_tree([1])) is True
    assert is_balanced(build_tree([1, 2])) is True  # heights 1 and 0 differ by one
    assert is_balanced(build_tree([1, 2, None, 3])) is False  # a chain of three
    # The root's two sides are equally tall, but under each 2 one side is two deeper than the other.
    assert is_balanced(build_tree([1, 2, 2, 3, None, None, 3, 4, None, None, 4])) is False
    assert is_balanced(build_tree([1, 2, 3, 4, 5, 6, None, 8])) is True
