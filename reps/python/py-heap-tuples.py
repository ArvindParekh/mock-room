r"""Heap of tuples with a tiebreak

id: py-heap-tuples
order: 160
minutes: 2
why here: Heaps often hold dicts or nodes, which Python can't compare. A unique index after the priority settles
  ties before Python reaches them.
signals: tie ?break|compare (the )?(dicts|nodes|objects)|'<' not supported

shape: Push `(priority, i, name)`: the heap orders by priority, and on equal priorities the input index `i`
decides, so ties come out in input order.

key lines:
- `for i, task in enumerate(tasks):` gives each task its input index to use as the tiebreak.
- `heapq.heappush(h, (task["priority"], i, task["name"]))`: Python compares the second item only when the first
  ones are equal, and no two indices are ever equal.
- `heapq.heappop(h)[2]` takes the name back out of the tuple.

mistakes:
- `(priority, task)` without the index raises `TypeError: '<' not supported between instances of 'dict' and 'dict'`
  as soon as two priorities tie: Python moves on to compare the dicts. Put `i` in the middle.
- `(priority, name)` doesn't crash, but ties come out A to Z by name instead of in input order.
"""
import heapq


# --- task ---
def by_priority(tasks: list[dict]) -> list[str]:
    """Each task is a dict {"name": str, "priority": int}. Return the names, lowest priority number first, with equal
    priorities in input order, using a heap of (priority, i, name) tuples.
    [{"name": "b", "priority": 2}, {"name": "a", "priority": 1}] -> ["a", "b"]."""
    h = []
    for i, task in enumerate(tasks):
        heapq.heappush(h, (task["priority"], i, task["name"]))
    return [heapq.heappop(h)[2] for _ in range(len(h))]


if __name__ == "__main__":
    assert by_priority([{"name": "b", "priority": 2}, {"name": "a", "priority": 1}]) == ["a", "b"]
    assert by_priority([]) == []
    assert by_priority([{"name": "x", "priority": 5}]) == ["x"]
    assert by_priority([{"name": "z", "priority": 1}, {"name": "a", "priority": 1}]) == ["z", "a"]  # input order
    assert by_priority([{"name": "b", "priority": 7}, {"name": "c", "priority": 7},
                        {"name": "a", "priority": 7}]) == ["b", "c", "a"]
    assert by_priority([{"name": "c", "priority": 3}, {"name": "b", "priority": 1}, {"name": "a", "priority": 1},
                        {"name": "d", "priority": 0}]) == ["d", "b", "a", "c"]
    assert by_priority([{"name": "n", "priority": -1}, {"name": "m", "priority": 0}]) == ["n", "m"]
