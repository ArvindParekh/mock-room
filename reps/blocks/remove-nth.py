"""Remove the nth node from the end in one pass

id: remove-nth
order: 180
patterns: linked-list, fast-slow
needs: dummy-merge, fast-slow
minutes: 4
problem: remove-nth-node-from-end-of-list

shape: Put a dummy before the head and start `left` on it. Move `right` n nodes past the head, then move both
together until `right` falls off the end: `left` is now on the node right before the one to remove, so skip it.

key lines:
- `dummy = ListNode(0, head)`, `left = dummy`, `right = head`: `right` starts one node ahead of `left`, and n more
  steps make the distance n + 1.
- `while right:` moves both until `right` is None. A distance of n + 1 leaves `left` one node before the nth from
  the end.
- `left.next = left.next.next`, then `return dummy.next`, which is the new head even when the old head was removed.

mistakes:
- The distance must be n + 1 when `left` starts at the dummy. Start `right` on `head` and move it n times; starting
  it on the dummy (distance n) stops `left` on the node to remove, and starting it on `head` but moving it n + 1 times
  stops `left` one node too early, and crashes when n is the list's length.
  Check on paper with [1, 2] and n = 1 before you run it.
- [1] with n = 1 must give the empty list: removing the head needs a node before the head, and that is why the
  dummy exists. Without one, `left` can't stop before the head and the code crashes or keeps the head.
- Returning `head` instead of `dummy.next` is wrong exactly when the head was removed: the old head still points
  into the list, so [1, 2] with n = 2 comes back unchanged.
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
def remove_nth_from_end(head: ListNode | None, n: int) -> ListNode | None:
    """Remove the nth node counting from the end (n = 1 is the last node) and return the head. The list is
    non-empty and 1 <= n <= its length. Do it in one pass. Example: 1 -> 2 -> 3 -> 4 -> 5 with n = 2 gives
    1 -> 2 -> 3 -> 5."""
    dummy = ListNode(0, head)
    left = dummy
    right = head
    while n > 0:
        right = right.next
        n -= 1
    while right:
        left = left.next
        right = right.next
    left.next = left.next.next
    return dummy.next


if __name__ == "__main__":
    assert to_list(remove_nth_from_end(build_list([1, 2, 3, 4, 5]), 2)) == [1, 2, 3, 5]
    assert to_list(remove_nth_from_end(build_list([1]), 1)) == []  # removing the only node
    assert to_list(remove_nth_from_end(build_list([1, 2]), 1)) == [1]  # the last node
    assert to_list(remove_nth_from_end(build_list([1, 2]), 2)) == [2]  # the head
    assert to_list(remove_nth_from_end(build_list([1, 2, 3, 4, 5]), 5)) == [2, 3, 4, 5]
    assert to_list(remove_nth_from_end(build_list([1, 2, 3, 4, 5]), 1)) == [1, 2, 3, 4]
    assert to_list(remove_nth_from_end(build_list([1, 2, 3]), 2)) == [1, 3]
    assert to_list(remove_nth_from_end(build_list([-1, 0, 1, 2]), 3)) == [-1, 1, 2]
