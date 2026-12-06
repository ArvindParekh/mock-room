"""Reverse a linked list in place

id: reverse-list
order: 150
patterns: linked-list
needs:
minutes: 2
problem: reverse-linked-list

shape: Walk the list once and turn each node's arrow around. `prev` is the front of the part already reversed and
`curr` is the next node to turn; when `curr` falls off the end, `prev` is the new head.

key lines:
- `nxt = curr.next` comes first: once `curr.next = prev` runs, that saved pointer is the only way to reach the rest
  of the list.
- `curr.next = prev`, then `prev = curr` and `curr = nxt`: turn one arrow, then step both pointers forward.
- `return prev`: the loop stops when `curr` is None, and `prev` is then on the old last node.

mistakes:
- Turning the arrow before saving `curr.next` loses the rest of the list: `curr = curr.next` now walks backwards to
  `prev`, so [1, 2, 3] comes back as [1]. Save `nxt = curr.next` as the loop's first line.
- Returning `curr` returns None every time, because None is the only value that ends the loop. Return `prev`.
- `while curr.next:` stops before turning the last node, so the old last node is dropped, and it crashes on an
  empty list. Loop `while curr:`.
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
def reverse_list(head: ListNode | None) -> ListNode | None:
    """Reverse the linked list by relinking its nodes (no new nodes) and return the new head. The list may be empty
    (head is None). Example: 1 -> 2 -> 3 becomes 3 -> 2 -> 1."""
    prev, curr = None, head
    while curr:
        nxt = curr.next
        curr.next = prev
        prev = curr
        curr = nxt
    return prev


if __name__ == "__main__":
    assert to_list(reverse_list(build_list([1, 2, 3, 4, 5]))) == [5, 4, 3, 2, 1]
    assert to_list(reverse_list(build_list([1, 2]))) == [2, 1]
    assert to_list(reverse_list(build_list([7]))) == [7]
    assert reverse_list(None) is None  # empty list
    assert to_list(reverse_list(build_list([3, 3, 1]))) == [1, 3, 3]
    assert to_list(reverse_list(build_list([-1, 0, 1]))) == [1, 0, -1]
    head = build_list([1, 2, 3])
    last = head.next.next
    assert reverse_list(head) is last  # the old last node is the new head: relinked, not copied
    assert head.next is None  # the old head is now the end
