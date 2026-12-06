"""Delete the middle node in one pass

id: remove-nth--delete-middle
variant of: remove-nth
order: 180
patterns: linked-list, fast-slow
needs: dummy-merge, fast-slow
minutes: 4
problem: delete-the-middle-node-of-a-linked-list

shape: Same goal of stopping one node before the node to remove, but there is no n to count off: the middle is set by
speed instead. Start `slow` on a dummy before the head and `fast` on the head; when `fast` can't take a double step,
`slow` is right before the middle, so skip the node after it.

key lines:
- `dummy = ListNode(0, head)` and `slow, fast = dummy, head`: `slow` starts one node behind, so it stops before the
  middle instead of on it.
- `while fast and fast.next:` moves `slow` one and `fast` two, as in fast-slow.
- `slow.next = slow.next.next`, then `return dummy.next`, which is the empty list when the only node was deleted.

mistakes:
- Pasting the fast-slow start, `slow, fast = head, head`, stops `slow` on the middle itself, and a singly linked
  list can't delete the node you stand on: the line deletes the node after it, and a one-node list crashes. Start
  `slow` on the dummy.
- `slow, fast = dummy, head.next` deletes the first of the two middles for an even length: 1 -> 2 -> 3 -> 4 gives
  1 -> 3 -> 4 instead of 1 -> 2 -> 4. Start `fast` on `head`.
- Returning `head` is wrong for a one-node list, where the head itself is deleted. Return `dummy.next`.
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
def delete_middle(head: ListNode | None) -> ListNode | None:
    """Delete the middle node and return the head. In a list of n nodes the middle is node n // 2, counting from 0,
    so the second of the two middles when n is even. The list is non-empty; deleting the only node leaves the empty
    list. Do it in one pass. Example: 1 -> 2 -> 3 -> 4 gives 1 -> 2 -> 4."""
    dummy = ListNode(0, head)
    slow, fast = dummy, head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    slow.next = slow.next.next
    return dummy.next


if __name__ == "__main__":
    assert to_list(delete_middle(build_list([1, 3, 4, 7, 1, 2, 6]))) == [1, 3, 4, 1, 2, 6]
    assert to_list(delete_middle(build_list([1, 2, 3, 4]))) == [1, 2, 4]  # even: the second middle goes
    assert to_list(delete_middle(build_list([2, 1]))) == [2]
    assert to_list(delete_middle(build_list([1]))) == []  # the only node
    assert to_list(delete_middle(build_list([1, 2, 3]))) == [1, 3]
    assert to_list(delete_middle(build_list([-3, 0, -3]))) == [-3, -3]
    assert to_list(delete_middle(build_list([1, 2, 3, 4, 5, 6]))) == [1, 2, 3, 5, 6]
    assert to_list(delete_middle(build_list([10, 20, 30, 40, 50]))) == [10, 20, 40, 50]
