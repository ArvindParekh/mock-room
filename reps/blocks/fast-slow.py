"""Find a cycle with a slow and a fast pointer

id: fast-slow
order: 170
patterns: fast-slow
needs: reverse-list
minutes: 3
problem: linked-list-cycle

shape: Move `slow` one node and `fast` two nodes per step. Without a cycle, `fast` runs off the end; with one, both
end up going round the loop, `fast` gains one node per step, and it lands on `slow`.

key lines:
- `while fast and fast.next:` makes both reads of the double step, `fast.next` and `fast.next.next`, safe.
- Move first, then compare with `if slow is fast: return True`. Both start on `head`, so comparing before the first
  move would always say yes.
- Leaving the loop means `fast` reached the end, so `return False`.

mistakes:
- `while fast not None` isn't Python (a SyntaxError). Write `while fast and fast.next:`; `while fast:` alone
  crashes on a one-node list, because `fast.next.next` then reads from None.
- A function that ends without `return False` returns None. `assert not has_cycle(x)` still passes on None, so
  return the bool explicitly and test with `has_cycle(x) is False` and `is True`.
- Comparing values, `slow.val == fast.val`, says [1, 1, 1] has a cycle. Compare the nodes themselves with `is`.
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
def has_cycle(head: ListNode | None) -> bool:
    """Return True if following next pointers from head ever reaches a node a second time, False if it reaches None.
    The list may be empty. Use O(1) extra memory (no set of seen nodes)."""
    slow, fast = head, head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return True
    return False


if __name__ == "__main__":
    assert has_cycle(None) is False  # empty list
    assert has_cycle(build_list([1])) is False
    assert has_cycle(build_list([1, 2])) is False
    assert has_cycle(build_list([1, 1, 1])) is False  # equal values, but three different nodes
    assert has_cycle(build_list([1, 2, 3, 4, 5])) is False
    head = build_list([3, 2, 0, -4])
    head.next.next.next.next = head.next  # the tail links back to the second node
    assert has_cycle(head) is True
    one = build_list([1])
    one.next = one  # a node that points to itself
    assert has_cycle(one) is True
    pair = build_list([1, 2])
    pair.next.next = pair
    assert has_cycle(pair) is True
