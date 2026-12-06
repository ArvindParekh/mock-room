r"""Rotate with a deque

id: py-deque
order: 110
minutes: 1.5
why here: append adds at the back, popleft takes from the front: the two calls every BFS uses.
signals: add to a deque|how (to|do i) .*deque|appendleft

shape: A deque is a queue that is fast at both ends: `append` adds at the back and `popleft` takes from the front,
which is the pair every BFS uses.

key lines:
- `q.append(q.popleft())` takes the front item and puts it at the back in one line.
- `return list(q)`: a deque never equals a list, even with the same items, so convert it.

mistakes:
- `q.pop()` takes from the back, so `q.append(q.pop())` puts the same item straight back. The front is `popleft`.
- `return q` returns a deque, and `deque([2, 3, 1]) == [2, 3, 1]` is False. Return `list(q)`.
- Popping an empty deque raises `IndexError: pop from an empty deque`. Return early when there are no items.
"""
from collections import deque


# --- task ---
def rotate_left(items: list, k: int) -> list:
    """Move the first item to the back, k times, using a deque, and return the result as a list. items may be empty;
    k >= 0. ([1, 2, 3], 1) -> [2, 3, 1]."""
    if not items:
        return []
    q = deque(items)
    for _ in range(k):
        q.append(q.popleft())
    return list(q)


if __name__ == "__main__":
    assert rotate_left([1, 2, 3], 1) == [2, 3, 1]
    assert rotate_left([1, 2, 3], 2) == [3, 1, 2]
    assert rotate_left([1, 2, 3], 0) == [1, 2, 3]
    assert rotate_left([1, 2, 3], 3) == [1, 2, 3]  # a full turn
    assert rotate_left([1, 2, 3, 4], 5) == [2, 3, 4, 1]
    assert rotate_left([], 2) == []  # nothing to pop
    assert rotate_left(["a"], 4) == ["a"]
    assert type(rotate_left([1, 2], 1)) is list
