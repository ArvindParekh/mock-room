"""Reverse only a stretch of a linked list

id: reverse-list--between
variant of: reverse-list
order: 150
patterns: linked-list
needs:
minutes: 6
problem: reverse-linked-list-ii

shape: Same arrow-turning loop, but it runs a counted number of times on a stretch in the middle, and then the
reversed stretch has to be sewn back in at both ends. Walk to the node before the stretch (a dummy stands in when
the stretch starts at the head), reverse `right - left + 1` nodes, then reconnect.

key lines:
- `dummy = ListNode(0, head)` and `for i in range(left - 1)` stop `left_prev` on the node before the stretch, and
  `cur` on its first node. With `left = 1` there is no real node before the head, so the dummy is that node.
- `for i in range(right - left + 1):` replaces the base's `while curr:`. It turns exactly the stretch's arrows;
  afterwards `prev` is the stretch's new first node and `cur` is the first node after the stretch.
- `left_prev.next.next = cur`, then `left_prev.next = prev`. `left_prev.next` is still the stretch's old first node,
  which is now its last, so hook it to the rest of the list first, then point `left_prev` at the new first node.

mistakes:
- Pasting the base loop `while cur:` reverses everything from `left` to the end of the list: 1 -> 2 -> 3 -> 4 -> 5
  with left = 2, right = 4 comes back as 1 -> 5 -> 4 -> 3 -> 2. Count the steps with `range(right - left + 1)`.
- Swapping the two reconnect lines loses nodes: after `left_prev.next = prev`, the name `left_prev.next` no longer
  reaches the old first node, so `left_prev.next.next = cur` cuts the list short. Hook the old first node up first.
- Returning `head` is wrong when the stretch starts at the head, because the old head is now inside the list (or at
  its end). Return `dummy.next`.
- `for i in range(left)` walks one node too far, so the reversal starts one position late. `left_prev` needs
  `left - 1` steps from the dummy.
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
def reverse_between(head: ListNode | None, left: int, right: int) -> ListNode | None:
    """Positions count from 1. Reverse the nodes from position left to position right, by relinking them, and return
    the head. The list is non-empty and 1 <= left <= right <= its length. Example: 1 -> 2 -> 3 -> 4 -> 5 with
    left = 2, right = 4 gives 1 -> 4 -> 3 -> 2 -> 5."""
    dummy = ListNode(0, head)
    left_prev, cur = dummy, head
    for i in range(left - 1):
        left_prev = cur
        cur = cur.next

    prev = None
    for i in range(right - left + 1):
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt

    left_prev.next.next = cur
    left_prev.next = prev
    return dummy.next


if __name__ == "__main__":
    assert to_list(reverse_between(build_list([1, 2, 3, 4, 5]), 2, 4)) == [1, 4, 3, 2, 5]
    assert to_list(reverse_between(build_list([5]), 1, 1)) == [5]
    assert to_list(reverse_between(build_list([1, 2]), 1, 2)) == [2, 1]  # the whole list
    assert to_list(reverse_between(build_list([1, 2, 3]), 1, 2)) == [2, 1, 3]  # starts at the head
    assert to_list(reverse_between(build_list([1, 2, 3]), 2, 3)) == [1, 3, 2]  # ends at the tail
    assert to_list(reverse_between(build_list([1, 2, 3, 4]), 3, 3)) == [1, 2, 3, 4]  # left == right
    assert to_list(reverse_between(build_list([-1, 0, 0, 7]), 1, 4)) == [7, 0, 0, -1]
    assert to_list(reverse_between(build_list([1, 2, 3, 4, 5, 6]), 2, 5)) == [1, 5, 4, 3, 2, 6]
