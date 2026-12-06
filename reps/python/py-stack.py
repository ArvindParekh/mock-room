r"""A list as a stack

id: py-stack
order: 130
minutes: 1
why here: A Python list is the stack: `stack[-1]` peeks and `not stack` checks for empty.
signals: how (to|do i) peek|isempty|check (if )?(it\'?s )?empty|`not stack`|stack\[-1\]

shape: A plain list is Python's stack: `append` pushes, `pop()` removes the top, `stack[-1]` peeks at it, and
`not stack` is true when it's empty.

key lines:
- `stack.pop()` with no argument removes the last item, which is the top.
- `return stack[-1] if stack else None`: check for empty before peeking, since `[-1]` on an empty list crashes.

mistakes:
- `stack[-1]` on an empty list raises `IndexError: list index out of range`. Check `if stack` (or `not stack`) first.
- `stack[0]` is the bottom, the first value pushed. The top is `stack[-1]`.
- `stack.pop(0)` removes the bottom item, and it is slow too: every other item shifts down one place.
"""


# --- task ---
def top_after(pushes: list[int], pops: int) -> int | None:
    """Push every value of pushes onto a stack (a list), pop pops times, then return the top value, or None if the
    stack is empty. pops <= len(pushes). ([1, 2, 3], 1) -> 2."""
    stack = []
    for x in pushes:
        stack.append(x)
    for _ in range(pops):
        stack.pop()
    return stack[-1] if stack else None


if __name__ == "__main__":
    assert top_after([1, 2, 3], 1) == 2
    assert top_after([1, 2, 3], 0) == 3
    assert [top_after([1, 2, 3], 3), top_after([1, 2, 3], 2)] == [None, 1]  # popped to empty: no top
    assert [top_after([], 0), top_after([8], 0)] == [None, 8]
    assert top_after([5], 0) == 5
    assert top_after([4, 4, 7], 1) == 4
    assert top_after([-1, 0, 9, 2], 2) == 0
