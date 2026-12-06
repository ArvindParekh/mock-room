r"""Guard a linked list step with is not None

id: py-is-none
order: 330
minutes: 1.5
why here: `while fast not None` isn't Python: it's `is not None`, or `while fast` on its own.
signals: is not None|`not None`|\bis None\b

shape: Before you read `node.next.val`, make sure node exists and so does node.next, checking them in that order.

key lines:
- `node is not None and node.next is not None`: check the node before its next. `and` stops at the first false
  part, so `None.next` is never read.
- `if node and node.next` works too, since a node is truthy and None is falsy. Keep `is not None` for values,
  where 0 is falsy.

mistakes:
- `node not None` is a SyntaxError. The test for None is `is None` or `is not None`.
- Checking only `node.next is not None` raises an AttributeError when node itself is None. Check node first.
- `return node.next.val or default` returns default when the next value is 0, because 0 is falsy. Return the value
  itself.
"""


# --- given ---
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


def build_list(vals):
    """[1, 2, 3] -> the list 1 -> 2 -> 3 (None for [])."""
    dummy = tail = ListNode()
    for v in vals:
        tail.next = ListNode(v)
        tail = tail.next
    return dummy.next


def to_list(head):
    """The list's values, front to back: 1 -> 2 -> 3 -> [1, 2, 3]."""
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out


# --- task ---
def next_val(node: ListNode | None, default: int) -> int:
    """The value of the node after node, node.next.val. If node is None or node has no next node, return default.
    Example: for the list 1 -> 2, next_val(head, 0) == 2."""
    if node is not None and node.next is not None:
        return node.next.val
    return default


if __name__ == "__main__":
    assert next_val(build_list([1, 2]), 0) == 2
    assert next_val(build_list([5]), -1) == -1  # no next node
    assert next_val(None, 7) == 7  # no node at all
    assert next_val(build_list([3, 0, 4]), 9) == 0  # a value of 0 is still a value
    head = build_list([1, 2, 3])
    assert next_val(head.next, 0) == 3
    assert next_val(head.next.next, 42) == 42
