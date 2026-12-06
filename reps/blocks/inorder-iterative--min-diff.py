"""Compare neighbours in an in-order walk

id: inorder-iterative--min-diff
variant of: inorder-iterative
order: 230
patterns: bst
needs: tree-depth
minutes: 5
problem: minimum-absolute-difference-in-bst

shape: Same stack walk, but instead of counting pops it remembers the value popped last. In-order gives the values
sorted, and in a sorted list the smallest gap is always between two neighbours, so compare each value with the
previous one and keep the smallest difference.

key lines:
- `prev = None` and `res = float("inf")` before the walk: nothing to compare with yet, and any real difference is
  smaller than infinity.
- `if prev is not None: res = min(res, curr.val - prev)`, then `prev = curr.val`, right after `stack.pop()`.
  `curr.val - prev` is never negative, because the values come out sorted.
- The walk visits every node and never returns early, so the answer is `res` after the loop.

mistakes:
- Comparing each node only with its children misses neighbours that aren't parent and child: in
  [236, 104, 701, None, 227, None, 911] the closest pair is 227 and 236, two levels apart. Compare with the value
  popped right before it.
- `prev = curr.val` before the `min` line compares each value with itself, so every tree gives 0. Compare first,
  then update `prev`.
- `if prev:` skips the comparison when the previous value is 0, because 0 is falsy. Write `if prev is not None:`.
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
def get_minimum_difference(root: TreeNode | None) -> int:
    """The tree is a binary search tree with at least two nodes and distinct values. Return the smallest difference
    between the values of any two nodes. Walk it with a stack, not recursion. Example: [4, 2, 6, 1, 3] gives 1."""
    res = float("inf")
    prev = None
    stack = []
    curr = root
    while curr or stack:
        while curr:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        if prev is not None:
            res = min(res, curr.val - prev)
        prev = curr.val
        curr = curr.right
    return res


if __name__ == "__main__":
    assert get_minimum_difference(build_tree([4, 2, 6, 1, 3])) == 1
    assert get_minimum_difference(build_tree([1, 0, 48, None, None, 12, 49])) == 1
    assert get_minimum_difference(build_tree([236, 104, 701, None, 227, None, 911])) == 9  # not parent and child
    assert get_minimum_difference(build_tree([3, 0, 10])) == 3  # the previous value is 0
    assert get_minimum_difference(build_tree([1, None, 3])) == 2
    assert get_minimum_difference(build_tree([10, 5])) == 5
    assert get_minimum_difference(build_tree([-5, -9, 7, None, -6])) == 1  # negatives
    assert get_minimum_difference(build_tree([90, 69, None, 49, 89, None, 52])) == 1  # 89 and 90
