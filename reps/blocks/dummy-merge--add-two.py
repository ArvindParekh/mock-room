"""Add two numbers stored as digit lists

id: dummy-merge--add-two
variant of: dummy-merge
order: 160
patterns: linked-list
needs: reverse-list
minutes: 6
problem: add-two-numbers

shape: Same dummy and tail, walking two lists side by side, but every step makes a new node from both digits plus a
carry, and the loop runs until both lists and the carry are used up. A missing digit counts as 0, so there is no
leftover to attach at the end.

key lines:
- `while l1 or l2 or carry:` replaces the base's `while list1 and list2:`. A shorter list stops contributing digits,
  and a last carry still needs its own node (5 + 5 is 0 -> 1).
- `v1 = l1.val if l1 else 0`: a finished list adds 0, so one loop handles different lengths.
- `carry = total // 10` and `ListNode(total % 10)`: the node keeps the ones digit and the tens digit moves on.

mistakes:
- Pasting the merge template, `while l1 and l2:` and then `tail.next = l1 or l2`, attaches the longer list's
  leftover digits without adding the carry into them: 9 -> 9 plus 1 gives 0 -> 9 (90) instead of 0 -> 0 -> 1 (100).
- `while l1 or l2:` drops a carry left after the last digits: 5 plus 5 gives 0 instead of 0 -> 1. Keep `or carry` in
  the condition.
- `carry = total / 10` is float division in Python (unlike Java's int division), so the carry becomes 0.7 and every
  digit after it is wrong. Use `//`.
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
def add_two_numbers(l1: ListNode | None, l2: ListNode | None) -> ListNode | None:
    """Each list holds a non-negative number's digits in reverse order, ones digit first (342 is 2 -> 4 -> 3). Both
    lists are non-empty and have no leading zeros, except the number 0 itself. Return their sum as a new list in the
    same form. Example: 2 -> 4 -> 3 plus 5 -> 6 -> 4 gives 7 -> 0 -> 8, because 342 + 465 = 807."""
    dummy = tail = ListNode()
    carry = 0
    while l1 or l2 or carry:
        v1 = l1.val if l1 else 0
        v2 = l2.val if l2 else 0
        total = v1 + v2 + carry
        carry = total // 10
        tail.next = ListNode(total % 10)
        tail = tail.next
        l1 = l1.next if l1 else None
        l2 = l2.next if l2 else None
    return dummy.next


if __name__ == "__main__":
    assert to_list(add_two_numbers(build_list([2, 4, 3]), build_list([5, 6, 4]))) == [7, 0, 8]
    assert to_list(add_two_numbers(build_list([0]), build_list([0]))) == [0]
    assert to_list(add_two_numbers(build_list([5]), build_list([5]))) == [0, 1]  # the last carry makes a new digit
    assert to_list(add_two_numbers(build_list([9, 9, 9, 9]), build_list([1]))) == [0, 0, 0, 0, 1]  # carry runs on
    assert to_list(add_two_numbers(build_list([1, 8]), build_list([0]))) == [1, 8]  # different lengths
    assert to_list(add_two_numbers(build_list([2]), build_list([9, 9]))) == [1, 0, 1]
    assert to_list(add_two_numbers(build_list([9, 9, 9, 9, 9, 9, 9]), build_list([9, 9, 9, 9]))) == [
        8, 9, 9, 9, 0, 0, 0, 1]
    assert to_list(add_two_numbers(build_list([3, 4]), build_list([4, 3]))) == [7, 7]
