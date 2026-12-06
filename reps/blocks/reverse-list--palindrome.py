"""Check a palindrome list by reversing its second half

id: reverse-list--palindrome
variant of: reverse-list
order: 150
patterns: linked-list, fast-slow
needs:
minutes: 6
problem: palindrome-linked-list

shape: Same reversal, but only of the second half, so the two halves can be walked side by side and compared. Find
the middle with a slow and a fast pointer, reverse from the middle on, then compare values from both ends inward.

key lines:
- `while fast and fast.next:` with `slow` one step and `fast` two: when it stops, `slow` is on the middle node
  (the second of the two middles for an even length).
- The base loop, started at `slow` instead of `head`, reverses the second half; `prev` ends on the old last node.
- `while right:` compares `left.val` with `right.val`. The reversed half is never longer than the front part,
  because the front part still links into the middle node.

mistakes:
- Reversing the whole list and comparing it with the original fails: the reversal relinks the same nodes, so the
  original order no longer exists to compare against, and `head` is now the last node. Reverse only from the middle.
- `while left:` walks the front part, which still runs into the middle node and is one node longer for an even
  length, so `right` hits None and `right.val` crashes. Loop `while right:`.
- `if left != right:` compares the node objects, which always differ, so every list comes back False. Compare
  `left.val != right.val`.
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
def is_palindrome(head: ListNode | None) -> bool:
    """Return True if the list's values read the same front to back and back to front, False otherwise. The list is
    non-empty. Use O(1) extra memory: don't copy the values into a list. Example: 1 -> 2 -> 2 -> 1 gives True."""
    slow, fast = head, head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next

    prev, curr = None, slow
    while curr:
        nxt = curr.next
        curr.next = prev
        prev = curr
        curr = nxt

    left, right = head, prev
    while right:
        if left.val != right.val:
            return False
        left = left.next
        right = right.next
    return True


if __name__ == "__main__":
    assert is_palindrome(build_list([1, 2, 2, 1])) is True
    assert is_palindrome(build_list([1, 2])) is False
    assert is_palindrome(build_list([1])) is True
    assert is_palindrome(build_list([1, 2, 1])) is True  # odd length: the middle is compared with itself
    assert is_palindrome(build_list([1, 2, 3, 2, 1])) is True
    assert is_palindrome(build_list([1, 2, 3, 1])) is False
    assert is_palindrome(build_list([1, 1, 2, 1])) is False  # the ends match, the inside doesn't
    assert is_palindrome(build_list([-1, -1])) is True
