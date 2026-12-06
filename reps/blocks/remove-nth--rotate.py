"""Rotate a list: cut k from the end and move it to the front

id: remove-nth--rotate
variant of: remove-nth
order: 180
patterns: linked-list
needs: dummy-merge, fast-slow
minutes: 6
problem: rotate-list

shape: The kth node from the end becomes the new head, like finding the nth from the end, but k may be larger than
the list, so a head start of k steps runs off it. Count the length first (the walk also finds the tail), reduce k
with `k % length`, then cut the list before the last k nodes and hook the old tail to the old head.

key lines:
- `while tail.next:` counts the nodes and leaves `tail` on the last one, which you need for the reconnect.
- `k = k % length`: rotating by the length gives the same list back, so only the remainder matters.
- `if k == 0: return head`: nothing moves, and without this the cut point would be the tail itself.
- `for i in range(length - k - 1)` stops `cur` on the node before the new head; then `new_head = cur.next`,
  `cur.next = None`, `tail.next = head`.

mistakes:
- Pasting the gap template, moving a pointer k steps ahead first, crashes when k is longer than the list: the
  pointer runs off the end and `None.next` raises. Count the length and use `k % length`.
- Skipping `k % length` makes `length - k - 1` negative when k is large, so the loop never runs and the cut lands
  in the wrong place: 0 -> 1 -> 2 with k = 4 must give 2 -> 0 -> 1.
- Without `if k == 0: return head`, a rotation by the length cuts after the tail: `new_head` is None, and the tail
  is hooked to the head in a cycle. 1 -> 2 with k = 2 must stay 1 -> 2.
- `range(length - k)` walks one node too far, so the new head is one position late.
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
def rotate_right(head: ListNode | None, k: int) -> ListNode | None:
    """Rotate the list to the right by k places: each place moves the last node to the front. k >= 0 and may be
    larger than the list's length; the list may be empty. Relink the nodes and return the new head. Example:
    1 -> 2 -> 3 -> 4 -> 5 with k = 2 gives 4 -> 5 -> 1 -> 2 -> 3."""
    if not head:
        return head
    length, tail = 1, head
    while tail.next:
        tail = tail.next
        length += 1

    k = k % length
    if k == 0:
        return head

    cur = head
    for i in range(length - k - 1):
        cur = cur.next
    new_head = cur.next
    cur.next = None
    tail.next = head
    return new_head


if __name__ == "__main__":
    assert to_list(rotate_right(build_list([1, 2, 3, 4, 5]), 2)) == [4, 5, 1, 2, 3]
    assert to_list(rotate_right(build_list([0, 1, 2]), 4)) == [2, 0, 1]  # k is longer than the list
    assert rotate_right(None, 3) is None  # empty list
    assert to_list(rotate_right(build_list([1]), 99)) == [1]
    assert to_list(rotate_right(build_list([1, 2]), 0)) == [1, 2]
    assert to_list(rotate_right(build_list([1, 2]), 2)) == [1, 2]  # k equals the length: nothing moves
    assert to_list(rotate_right(build_list([1, 2, 3]), 2000000000)) == [2, 3, 1]  # too many to rotate one by one
    assert to_list(rotate_right(build_list([-1, -1, 5]), 1)) == [5, -1, -1]
