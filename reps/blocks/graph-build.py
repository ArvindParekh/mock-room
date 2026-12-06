"""Build an adjacency list and count components

id: graph-build
order: 310
patterns: graph-dfs
needs: grid-dfs
minutes: 5
problem: number-of-connected-components-in-an-undirected-graph

shape: Turn the edge list into an adjacency list (each node to its neighbors), then it's the island count again:
try every node as a start, and each start you haven't seen yet is a new component that one DFS floods.

key lines:
- `adj = {i: [] for i in range(n)}` gives every node a list, including nodes with no edges.
- `adj[a].append(b)` and `adj[b].append(a)`: an undirected edge goes both ways.
- `for i in range(n): if i not in visit: dfs(i); res += 1` is the scan. The count goes up here, never inside the
  DFS.

mistakes:
- Adding each edge in one direction only makes some nodes unable to reach their neighbors, so one component is
  counted as two. Append both `adj[a]` and `adj[b]`.
- Counting inside the DFS counts nodes, not components. Count once per start in the outer loop.
- Building the nodes from the edges forgets nodes with no edges. Each isolated node is its own component, so loop
  over `range(n)`.
"""


# --- task ---
def count_components(n: int, edges: list[list[int]]) -> int:
    """The graph has nodes 0 to n - 1 (n >= 1), and each [a, b] in edges is an undirected edge between a and b.
    Return how many connected components it has. Example: n = 5, edges = [[0, 1], [1, 2], [3, 4]] gives 2."""
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    visit = set()

    def dfs(node):
        if node in visit:
            return
        visit.add(node)
        for nei in adj[node]:
            dfs(nei)

    res = 0
    for i in range(n):
        if i not in visit:
            dfs(i)
            res += 1
    return res


if __name__ == "__main__":
    assert count_components(5, [[0, 1], [1, 2], [3, 4]]) == 2
    assert count_components(5, [[0, 1], [1, 2], [2, 3], [3, 4]]) == 1
    assert count_components(1, []) == 1
    assert count_components(4, []) == 4  # no edges: every node alone
    assert count_components(4, [[0, 1]]) == 3  # nodes 2 and 3 have no edges
    assert count_components(3, [[1, 0], [2, 0]]) == 1  # 1 and 2 reach each other only back through 0
    assert count_components(4, [[0, 1], [1, 0], [2, 3]]) == 2  # a repeated edge
    assert count_components(6, [[0, 1], [1, 2], [2, 0], [3, 4]]) == 3  # a cycle, a pair, a lone node
