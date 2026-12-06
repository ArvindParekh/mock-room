"""Split a list around a value with two dummies

id: dummy-merge--partition
variant of: dummy-merge
order: 160
patterns: linked-list
needs: reverse-list
minutes: 5
problem: partition-list

shape: The dummy trick, twice, and in reverse: instead of merging two lists into one, deal one list out into two,
each built behind its own dummy. Small values go on one chain and the rest on the other, then the small chain's tail
links to the big chain's first node, and the big chain's tail is cut.

key lines:
- `left, right = ListNode(), ListNode()` with a tail for each: each chain attaches nodes like the base's `tail`.
- `ltail.next = right.next` joins the chains: `right` is the big chain's dummy, so its `.next` is the first real
  node.
- `rtail.next = None` ends the list. The last big node still points wherever it pointed in the original list.

mistakes:
- Pasting the merge habit of attaching and moving on, without `rtail.next = None`: in the merge the last node
  attached was already the end of a list, but here the last big node may still point at a small node, which makes
  a cycle. 1 -> 4 -> 2 with x = 3 loops forever. Cut the big chain's tail.
- `ltail.next = right` attaches the dummy itself, so its 0 shows up in the middle of the answer. Attach
  `right.next`.
- `head.val <= x` puts the nodes equal to x in the small group, but they belong with the big ones. Use `<`.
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
def partition(head: ListNode | None, x: int) -> ListNode | None:
    """Rearrange the list so every node with a value less than x comes before every node with a value of x or more,
    keeping the original order inside each group. Relink the nodes and return the head; the list may be empty.
    Example: 1 -> 4 -> 3 -> 2 -> 5 -> 2 with x = 3 gives 1 -> 2 -> 2 -> 4 -> 3 -> 5."""
    left, right = ListNode(), ListNode()
    ltail, rtail = left, right
    while head:
        if head.val < x:
            ltail.next = head
            ltail = ltail.next
        else:
            rtail.next = head
            rtail = rtail.next
        head = head.next
    ltail.next = right.next
    rtail.next = None
    return left.next


if __name__ == "__main__":
    assert to_list(partition(build_list([1, 4, 3, 2, 5, 2]), 3)) == [1, 2, 2, 4, 3, 5]
    assert to_list(partition(build_list([2, 1]), 2)) == [1, 2]
    assert partition(None, 1) is None  # empty list
    assert to_list(partition(build_list([1]), 0)) == [1]
    assert to_list(partition(build_list([3, 1, 2]), 4)) == [3, 1, 2]  # all small
    assert to_list(partition(build_list([5, 6, 7]), 1)) == [5, 6, 7]  # all big: the small chain stays empty
    assert to_list(partition(build_list([1, 4, 2]), 3)) == [1, 2, 4]  # 4 still points at 2 until it's cut
    assert to_list(partition(build_list([3, 3, 1, -1]), 3)) == [1, -1, 3, 3]  # equal to x goes with the big ones
