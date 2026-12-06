"""Check that an undirected graph is a tree

id: cycle-dfs--valid-tree
variant of: cycle-dfs
order: 320
patterns: topo-sort, graph-dfs
needs: graph-build
minutes: 6
problem: graph-valid-tree

shape: Same cycle-hunting DFS, but the graph is undirected, so every edge can be walked from both ends, and the
DFS remembers where it came from instead of keeping a path set. Going back along the edge you arrived on is
not a cycle; arriving at any node you have already seen by some other edge is. A tree must also be in one piece,
so the DFS from node 0 has to reach all n nodes.

key lines:
- `def dfs(node, prev):` and `dfs(nei, node)`: each call knows the node it was reached from.
- `if nei == prev: continue` skips the way back, the one revisit that isn't a cycle.
- `if node in visit: return False` with one `visit` set that never shrinks. In the directed base, two paths could
  meet at a finished course without a cycle (the diamond), which is why a course left `visiting` on the way out.
  In an undirected graph, two different paths meeting at a node make a loop, so any revisit is a cycle.
- `return dfs(0, -1) and len(visit) == n`: no cycle, and nothing left unreached.

mistakes:
- Pasting the base without the parent: from 0 the DFS walks to 1, and 1's list holds 0 again, still on the path,
  so the single edge [[0, 1]] is reported as a cycle. Pass the node you came from and skip it.
- Checking only for cycles misses a graph in several pieces: 4 nodes with [[0, 1], [2, 3]] has no cycle but isn't
  a tree. Also check `len(visit) == n`.
- Skipping every seen neighbor (`if nei in visit: continue`) instead of only the parent hides every cycle, since
  the node that closes a loop is always one you've seen. Skip `prev` only.
"""


# --- task ---
def valid_tree(n: int, edges: list[list[int]]) -> bool:
    """The graph has nodes 0 to n - 1 (n >= 1), and each [a, b] in edges is an undirected edge (no edge appears
    twice and none joins a node to itself). Return True if the graph is a tree: connected and without a cycle.
    Example: n = 5, edges = [[0, 1], [0, 2], [0, 3], [1, 4]] gives True."""
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    visit = set()

    def dfs(node, prev):
        if node in visit:
            return False
        visit.add(node)
        for nei in adj[node]:
            if nei == prev:
                continue
            if not dfs(nei, node):
                return False
        return True

    return dfs(0, -1) and len(visit) == n


if __name__ == "__main__":
    assert valid_tree(5, [[0, 1], [0, 2], [0, 3], [1, 4]]) is True
    assert valid_tree(5, [[0, 1], [1, 2], [2, 3], [1, 3], [1, 4]]) is False  # 1-2-3 is a loop
    assert valid_tree(1, []) is True
    assert valid_tree(2, [[0, 1]]) is True  # walking back to 0 from 1 is not a cycle
    assert valid_tree(2, []) is False  # two pieces
    assert valid_tree(4, [[0, 1], [2, 3]]) is False  # no cycle, but not connected
    assert valid_tree(3, [[0, 1], [1, 2], [2, 0]]) is False
    assert valid_tree(4, [[0, 1], [0, 2], [1, 3], [2, 3]]) is False  # the undirected diamond is a loop
    assert valid_tree(4, [[2, 3], [1, 2], [1, 0]]) is True  # a path listed from the far end
    assert valid_tree(4, [[0, 1], [1, 2], [2, 0]]) is False  # n - 1 edges, but a loop and a lone node 3
