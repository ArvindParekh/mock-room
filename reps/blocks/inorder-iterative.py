"""Walk a BST in order with a stack

id: inorder-iterative
order: 230
patterns: bst
needs: tree-depth
minutes: 5
problem: kth-smallest-element-in-a-bst

shape: In-order (left, node, right) visits a BST's values in sorted order. With a stack: go left as far as you can,
pushing every node; pop one, that's the next value in order; then do the same from its right child.

key lines:
- `while curr or stack:` keeps going while there's a subtree still to walk down (`curr`) or a node waiting on the
  stack.
- `while curr: stack.append(curr); curr = curr.left` pushes the whole left edge, so the smallest unvisited node ends
  up on top.
- `curr = stack.pop()`, count it, then `curr = curr.right`: this node is done, and its right subtree comes next.

mistakes:
- `while curr and stack:` never runs, because the stack starts empty. Use `or`: the walk continues while either
  one still has something.
- In a recursive version, `k -= 1` on a plain int changes only that call's own copy, so the count is lost when the
  call returns and the answer comes back wrong or None. Count with `nonlocal` in a nested dfs, or use the stack.
- Counting a node when you push it instead of when you pop it counts top-down, not in sorted order: the root comes
  first. Count right after `stack.pop()`.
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
def kth_smallest(root: TreeNode | None, k: int) -> int:
    """The tree is a valid binary search tree with at least k nodes. Return its kth smallest value, counting from 1.
    Walk it with a stack, not recursion. Example: [3, 1, 4, None, 2] with k = 1 gives 1."""
    n = 0
    stack = []
    curr = root
    while curr or stack:
        while curr:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        n += 1
        if n == k:
            return curr.val
        curr = curr.right


if __name__ == "__main__":
    assert kth_smallest(build_tree([3, 1, 4, None, 2]), 1) == 1
    assert kth_smallest(build_tree([3, 1, 4, None, 2]), 3) == 3
    assert kth_smallest(build_tree([5, 3, 6, 2, 4, None, None, 1]), 3) == 3
    assert kth_smallest(build_tree([5, 3, 6, 2, 4, None, None, 1]), 6) == 6  # the largest
    assert kth_smallest(build_tree([1]), 1) == 1
    assert kth_smallest(build_tree([2, 1]), 2) == 2
    assert kth_smallest(build_tree([1, None, 2, None, 3]), 2) == 2  # a chain leaning right
    assert kth_smallest(build_tree([0, -3, 4, -5, -1]), 2) == -3  # negatives
