"""Count the components where everyone is joined to everyone

id: graph-build--complete-components
variant of: graph-build
order: 310
patterns: graph-dfs
needs: grid-dfs
minutes: 6
problem: count-the-number-of-complete-connected-components

shape: Same adjacency list and scan, but each DFS now collects the nodes of its component in a list, and the
component counts only if it is complete: every node in it has an edge to every other. In a complete component of
k nodes, each node has exactly k - 1 neighbors, so check that for every node in the list.

key lines:
- `comp = []` before each new start, and `comp.append(node)` in the DFS: the flood gathers its component.
- `if all(len(adj[node]) == len(comp) - 1 for node in comp): res += 1`: k - 1, because a node is not its own
  neighbor.
- The build loop is the base's, both directions: `adj[a].append(b)` and `adj[b].append(a)`.

mistakes:
- Pasting the base counts every component, complete or not. The count can only be decided after the DFS has
  found the whole component, so the DFS has to hand its nodes back.
- Checking only the start node's neighbors is not enough: in the star 0-1, 0-2, node 0 has 2 neighbors (k - 1 for
  k = 3), but 1 and 2 aren't joined. Check every node in the component.
- Comparing with `len(comp)` instead of `len(comp) - 1` expects each node to be its own neighbor, so no component
  ever counts, not even a lone node (which is complete: it has 0 neighbors and needs 0).
"""


# --- task ---
def count_complete_components(n: int, edges: list[list[int]]) -> int:
    """The graph has nodes 0 to n - 1 (n >= 1), and each [a, b] in edges is an undirected edge between a and b (no
    edge appears twice). A connected component is complete if there is an edge between every two of its nodes.
    Return how many complete components the graph has. Example: n = 6, edges = [[0, 1], [0, 2], [1, 2], [3, 4]]
    gives 3: the triangle 0-1-2, the pair 3-4 and node 5 on its own."""
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    visit = set()

    def dfs(node, comp):
        if node in visit:
            return
        visit.add(node)
        comp.append(node)
        for nei in adj[node]:
            dfs(nei, comp)

    res = 0
    for i in range(n):
        if i not in visit:
            comp = []
            dfs(i, comp)
            if all(len(adj[node]) == len(comp) - 1 for node in comp):
                res += 1
    return res


if __name__ == "__main__":
    assert count_complete_components(6, [[0, 1], [0, 2], [1, 2], [3, 4]]) == 3
    assert count_complete_components(6, [[0, 1], [0, 2], [1, 2], [3, 4], [3, 5]]) == 1  # 3-4-5 misses edge 4-5
    assert count_complete_components(1, []) == 1  # a lone node is complete
    assert count_complete_components(3, []) == 3
    assert count_complete_components(3, [[0, 1], [0, 2]]) == 0  # a star: the start node 0 looks complete
    assert count_complete_components(4, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]]) == 1  # all six edges
    assert count_complete_components(4, [[0, 1], [1, 2], [2, 3], [3, 0]]) == 0  # a square is missing 0-2 and 1-3
    assert count_complete_components(5, [[1, 2], [3, 4], [2, 3]]) == 1  # a path 1-2-3-4, and node 0 alone
