"""Find a tree's centers by peeling leaves

id: topo-sort--min-height-trees
variant of: topo-sort
order: 330
patterns: topo-sort
needs: graph-build, level-order
minutes: 8
problem: minimum-height-trees

shape: Same queue-and-count loop as Kahn's, but on an undirected tree, peeling from the outside in. The leaves
(nodes with one edge) start the queue, removing a whole layer of leaves turns some inner nodes into new leaves,
and when at most two nodes are left, they are the centers. Rooting the tree at a center gives the smallest height.

key lines:
- `edge_cnt[i] = len(adj[i])` and `if edge_cnt[i] == 1: leaves.append(i)`: in an undirected tree, "free" means
  one edge left, not zero.
- `if n <= 2: return list(leaves)` before each layer: the last one or two nodes are the answer.
- `for i in range(len(leaves)):` removes one whole layer, and `n -= 1` for each node removed.
- `if edge_cnt[nei] == 1: leaves.append(nei)`: a neighbor down to its last edge is a leaf of the next layer.

mistakes:
- Pasting the base starts the queue with the nodes that have 0 edges. In a tree of 2 or more nodes there are none,
  so the queue starts empty and nothing is found. Start from the nodes with exactly 1 edge, and a neighbor joins
  when its count drops to 1, not 0.
- Removing leaves one at a time instead of a layer at a time stops in the middle of a layer: on the path 0-1-2-3-4
  it ends with [3, 2] instead of [2]. Check `n <= 2` only between layers.
- A single node has no edges, so no leaves, and the loop never runs. Handle `n == 1` first: the answer is [0].
"""
from collections import deque


# --- task ---
def find_min_height_trees(n: int, edges: list[list[int]]) -> list[int]:
    """edges are the n - 1 undirected edges of a tree on nodes 0 to n - 1 (n >= 1). Rooting the tree at a node
    gives it a height: the most edges from the root down to a leaf. Return every node whose rooted tree has the
    smallest height, in any order. Example: n = 4, edges = [[1, 0], [1, 2], [1, 3]] gives [1]."""
    if n == 1:
        return [0]
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    edge_cnt = [0] * n
    leaves = deque()
    for i in range(n):
        edge_cnt[i] = len(adj[i])
        if edge_cnt[i] == 1:
            leaves.append(i)

    while leaves:
        if n <= 2:
            return list(leaves)
        for i in range(len(leaves)):
            node = leaves.popleft()
            n -= 1
            for nei in adj[node]:
                edge_cnt[nei] -= 1
                if edge_cnt[nei] == 1:
                    leaves.append(nei)


if __name__ == "__main__":
    assert find_min_height_trees(4, [[1, 0], [1, 2], [1, 3]]) == [1]
    assert sorted(find_min_height_trees(6, [[3, 0], [3, 1], [3, 2], [3, 4], [5, 4]])) == [3, 4]  # two centers
    assert find_min_height_trees(1, []) == [0]  # one node, no edges
    assert sorted(find_min_height_trees(2, [[0, 1]])) == [0, 1]
    assert find_min_height_trees(5, [[0, 1], [1, 2], [2, 3], [3, 4]]) == [2]  # a path: its middle
    assert sorted(find_min_height_trees(4, [[0, 1], [1, 2], [2, 3]])) == [1, 2]  # an even path: two middles
    assert find_min_height_trees(3, [[0, 1], [0, 2]]) == [0]
    # leaves at different depths: the centers are the middle of the longest path 6-4-2-1-3-5
    assert sorted(find_min_height_trees(7, [[0, 1], [1, 2], [1, 3], [2, 4], [3, 5], [4, 6]])) == [1, 2]
    assert sorted(find_min_height_trees(5, [[0, 1], [0, 2], [0, 3], [3, 4]])) == [0, 3]
