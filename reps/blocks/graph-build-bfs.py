"""Count components, by BFS

id: graph-build-bfs
twin of: graph-build
order: 311
patterns: graph-dfs, bfs
needs: graph-build
minutes: 5
problem: number-of-connected-components-in-an-undirected-graph

why here: BFS answers "how far" follow-ups. On a long chain a recursive DFS goes thousands of calls deep; Python
stops at 1,000.

shape: The adjacency list and the scan are the DFS version's, line for line; only the flood changes. Put the start
node in a queue, marked, and keep taking nodes off the front: each neighbor you haven't seen gets marked and
pushed. When the queue is empty the component is done.

key lines:
- `q = deque([start])` with `visit.add(start)` right beside it: the start goes in already marked.
- `node = q.popleft()`, then `for nei in adj[node]: if nei not in visit: visit.add(nei); q.append(nei)`: the
  check the DFS made at the top of its call moves to each neighbor, before it's pushed.
- Mark a node when it goes into the queue, not when it comes out.

mistakes:
- `deque(start)` raises a TypeError: a deque is built from a collection, and an int isn't one. `deque([start])`.
- Marking on pop lets two neighbors queue the same node before either is popped. The count survives; the work
  doesn't, and on a shortest-path problem the distances go wrong.
- Not marking the start node: its first neighbor pushes it straight back.
- Adding each edge in one direction only, as in the DFS version, splits one component into two.
"""
from collections import deque


# --- task ---
def count_components(n: int, edges: list[list[int]]) -> int:
    """The graph has nodes 0 to n - 1 (n >= 1), and each [a, b] in edges is an undirected edge between a and b.
    Return how many connected components it has, flooding each one with BFS, a queue, not with recursion.
    Example: n = 5, edges = [[0, 1], [1, 2], [3, 4]] gives 2."""
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    visit = set()

    def bfs(start):
        q = deque([start])
        visit.add(start)
        while q:
            node = q.popleft()
            for nei in adj[node]:
                if nei not in visit:
                    visit.add(nei)
                    q.append(nei)

    res = 0
    for i in range(n):
        if i not in visit:
            bfs(i)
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
