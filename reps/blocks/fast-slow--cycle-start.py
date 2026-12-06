"""Find where a cycle starts

id: fast-slow--cycle-start
variant of: fast-slow
order: 170
patterns: fast-slow
needs: reverse-list
minutes: 5
problem: linked-list-cycle-ii

shape: Same race to detect the cycle, but the answer is a node, and the meeting point usually isn't it. After they
meet, start a second pointer at `head` and move it and `slow` one step at a time: they meet again exactly at the
node where the cycle begins.

key lines:
- The first loop is the base unchanged, except that meeting starts phase two instead of returning True.
- `slow2 = head`, then `while slow2 is not slow:` step both by one. The distance from the head to the cycle's start
  equals the distance from the meeting point forward to the start (plus whole laps), so they arrive together.
- `return None` after the first loop: `fast` reached the end, so there is no cycle.

mistakes:
- Pasting the base and returning `slow` where it returned True gives the meeting point, which is somewhere inside
  the cycle, not where it starts: for 3 -> 2 -> 0 -> -4 with -4 linking back to 2, they meet at -4, not 2.
- Comparing values, `slow.val == fast.val`, stops early on equal values in different nodes: in 1 -> 1 -> 1 (no
  cycle) phase two walks off the end and crashes. Compare the nodes with `is`.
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
def detect_cycle(head: ListNode | None) -> ListNode | None:
    """Return the node where the cycle begins: the first node that following next pointers from head reaches a
    second time. Return None if the list has no cycle; it may be empty. Use O(1) extra memory (no set of seen
    nodes)."""
    slow, fast = head, head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            slow2 = head
            while slow2 is not slow:
                slow = slow.next
                slow2 = slow2.next
            return slow
    return None


if __name__ == "__main__":
    assert detect_cycle(None) is None  # empty list
    assert detect_cycle(build_list([1, 1, 1])) is None  # equal values, no cycle
    head = build_list([3, 2, 0, -4])
    head.next.next.next.next = head.next  # -4 links back to 2
    assert detect_cycle(head) is head.next
    pair = build_list([1, 2])
    pair.next.next = pair  # the whole list is the cycle
    assert detect_cycle(pair) is pair
    one = build_list([1])
    one.next = one
    assert detect_cycle(one) is one
    a = build_list([1, 2, 3, 4, 5, 6])
    a.next.next.next.next.next.next = a.next.next.next  # 6 links back to 4
    assert detect_cycle(a) is a.next.next.next
    end = build_list([1, 2, 3])
    end.next.next.next = end.next.next  # the last node points to itself
    assert detect_cycle(end) is end.next.next
    same = build_list([7, 7, 7, 7])
    same.next.next.next.next = same.next
    assert detect_cycle(same) is same.next
    tail = build_list([1, 2, 3, 4, 5, 6, 7])
    tail.next.next.next.next.next.next.next = tail.next.next.next.next.next  # a cycle of two after five nodes
    assert detect_cycle(tail) is tail.next.next.next.next.next
    ring = build_list([0, 1, 2, 3, 4, 5])
    ring.next.next.next.next.next.next = ring.next  # a cycle of five after one node
    assert detect_cycle(ring) is ring.next
