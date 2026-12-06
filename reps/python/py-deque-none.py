r"""Start a BFS queue safely

id: py-deque-none
order: 120
minutes: 1
why here: `deque([root])` on an empty tree puts None in the queue: a common BFS slip.
signals: deque\(\[\s*root|deque\(\[None|None in the queue|holds one item even if|empty tree.*deque|deque.*empty tree

shape: Only put the root in the queue when it exists, and test that with `is not None`, so a real value like 0 still
goes in.

key lines:
- `q = deque()` is an empty queue; `deque([x])` would be one holding x.
- `if root is not None:` is true for every value except None. `if root:` is also false for 0, "" and [].

mistakes:
- `deque([root])` on an empty tree gives a queue holding None, of length 1. The BFS loop then pops None and crashes
  on `node.left`. Check for None first.
- `if root:` treats a plain 0 as missing, so a root value of 0 is dropped here. Write `if root is not None:`. For a
  real TreeNode or ListNode, `if not root:` is fine: a node is always truthy, even one whose val is 0.
- `deque(root)` raises a TypeError for a number: deque takes an iterable of items, so wrap one item in a list.
"""
from collections import deque


# --- task ---
def start_queue(root: object) -> deque:
    """Return a deque holding root, or an empty deque when root is None. Only None counts as missing: 0 goes in.
    start_queue(5) -> deque([5]); start_queue(None) -> deque()."""
    q = deque()
    if root is not None:
        q.append(root)
    return q


if __name__ == "__main__":
    assert start_queue(None) == deque()
    assert len(start_queue(None)) == 0  # not a queue holding None
    assert type(start_queue(None)) is deque
    assert start_queue(5) == deque([5])
    assert start_queue(0) == deque([0])  # 0 is a value, not a missing root
    assert start_queue("root") == deque(["root"])  # one item, not four letters
    q = start_queue(7)
    q.append(8)
    assert q.popleft() == 7
