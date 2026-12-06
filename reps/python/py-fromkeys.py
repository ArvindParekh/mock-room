r"""Start every node at zero with dict.fromkeys

id: py-fromkeys
order: 450
minutes: 1.5
why here: Python's dict methods are all lower case, `fromkeys` and `setdefault`; `fromKeys` and `setDefault` are a
common slip coming from Java or JavaScript.
signals: fromkeys|fromKeys|setdefault|setDefault

shape: `dict.fromkeys(range(n), 0)` makes a dict with every node as a key and 0 as its value. Then each edge adds
1 to the node it points into.

key lines:
- `indeg = dict.fromkeys(range(n), 0)` puts in every node, including the ones no edge points into. Those are the
  ones a topological sort starts from.
- `for a, b in edges: indeg[a] += 1`: edge [a, b] means b -> a, so a is the one with an edge coming in.

mistakes:
- `dict.fromKeys(...)` raises an AttributeError. Python method names are lower case: `fromkeys`, `setdefault`.
- `dict.fromkeys(range(n), [])` gives every node the same list, so adding a neighbor to one adds it to all. For
  adjacency lists write `{i: [] for i in range(n)}`; fromkeys is safe only for values like 0.
- `indeg[b] += 1` counts the edges going out, not in. For [a, b], the arrow points into a.
- Building the dict from the edges alone, with `indeg.get(a, 0) + 1`, leaves out every node with no incoming edge.
"""


# --- task ---
def indegrees(n: int, edges: list[list[int]]) -> dict[int, int]:
    """Nodes are 0 to n - 1, and each edge [a, b] means b -> a, an arrow from b into a. Return a dict from every node
    to how many edges point into it. Example: indegrees(3, [[1, 0], [2, 0]]) == {0: 0, 1: 1, 2: 1}."""
    indeg = dict.fromkeys(range(n), 0)
    for a, b in edges:
        indeg[a] += 1
    return indeg


if __name__ == "__main__":
    assert indegrees(3, [[1, 0], [2, 0]]) == {0: 0, 1: 1, 2: 1}
    assert indegrees(1, []) == {0: 0}
    assert indegrees(2, [[1, 0]]) == {0: 0, 1: 1}
    assert indegrees(3, [[2, 0], [2, 1]]) == {0: 0, 1: 0, 2: 2}  # two edges into 2
    assert indegrees(4, []) == {0: 0, 1: 0, 2: 0, 3: 0}  # every node is a key, even with no edges
    assert indegrees(2, [[0, 1], [1, 0]]) == {0: 1, 1: 1}  # a cycle
