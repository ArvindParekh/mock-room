"""Merge two sorted lists behind a dummy node

id: dummy-merge
order: 160
patterns: linked-list
needs: reverse-list
minutes: 4
problem: merge-two-sorted-lists

shape: Build the answer behind a dummy node, so attaching the first node works like attaching any other. While both
lists have nodes, attach the smaller front node and step past it; then attach whatever is left in one go.

key lines:
- `dummy = tail = ListNode()`: `tail` is the last node of the answer so far, and `dummy.next` will be its head.
- Attach with `tail.next = list1` and step `list1 = list1.next`, then `tail = tail.next` once, after either branch.
- `tail.next = list1 or list2` after the loop: one list is used up and the rest of the other is already sorted, so
  it goes on as it is.

mistakes:
- Don't move `tail` after the loop: attach the leftover and return `dummy.next`. With both lists empty the loop
  never runs, so an extra `tail = tail.next` makes `tail` None and the next `tail.next` crashes.
- Forgetting the leftover after the loop drops the rest of the list that isn't used up: [1, 2, 3] and [4, 5, 6]
  give [1, 2, 3]. Attach it with `tail.next = list1 or list2`.
- Returning `dummy` instead of `dummy.next` puts the dummy's 0 at the front of the answer.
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
def merge_two_lists(list1: ListNode | None, list2: ListNode | None) -> ListNode | None:
    """Both lists are sorted ascending (either may be empty). Link their nodes into one sorted list and return its
    head. Example: 1 -> 2 -> 4 and 1 -> 3 -> 4 give 1 -> 1 -> 2 -> 3 -> 4 -> 4."""
    dummy = tail = ListNode()
    while list1 and list2:
        if list1.val < list2.val:
            tail.next = list1
            list1 = list1.next
        else:
            tail.next = list2
            list2 = list2.next
        tail = tail.next
    tail.next = list1 or list2
    return dummy.next


if __name__ == "__main__":
    assert to_list(merge_two_lists(build_list([1, 2, 4]), build_list([1, 3, 4]))) == [1, 1, 2, 3, 4, 4]
    assert merge_two_lists(None, None) is None  # both empty: the loop never runs
    assert to_list(merge_two_lists(None, build_list([0]))) == [0]
    assert to_list(merge_two_lists(build_list([2]), None)) == [2]
    assert to_list(merge_two_lists(build_list([1, 2, 3]), build_list([4, 5, 6]))) == [1, 2, 3, 4, 5, 6]  # list2 left
    assert to_list(merge_two_lists(build_list([5, 6, 7]), build_list([1]))) == [1, 5, 6, 7]  # list1 left over
    assert to_list(merge_two_lists(build_list([-3, -1, 2]), build_list([-2, -2, 5]))) == [-3, -2, -2, -1, 2, 5]
    assert to_list(merge_two_lists(build_list([1, 1]), build_list([1]))) == [1, 1, 1]
