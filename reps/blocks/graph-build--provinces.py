"""Count components of a graph given as a matrix

id: graph-build--provinces
variant of: graph-build
order: 310
patterns: graph-dfs
needs: grid-dfs
minutes: 4
problem: number-of-provinces

shape: Same component count, but the graph comes as an n x n matrix instead of an edge list, so there is no
adjacency list to build: row i already says who node i is joined to. Node j is a neighbor of node i exactly when
`is_connected[i][j] == 1`, and the scan and the DFS stay the same.

key lines:
- `n = len(is_connected)`: the number of nodes is the number of rows.
- `for j in range(n): if is_connected[i][j] == 1 and j not in visit: dfs(j)` reads node i's neighbors straight
  from its row.
- `for i in range(n): if i not in visit: dfs(i); res += 1` is the base's scan, unchanged.

mistakes:
- Pasting the base's `for a, b in edges` over the matrix reads each row as an edge. A 3 x 3 matrix crashes (a row
  has three values, not two), and a 2 x 2 one is read as made-up edges: [[1, 0], [0, 1]] has two separate nodes
  but becomes the edge 1-0. Read neighbors from the row with `is_connected[i][j] == 1`.
- `for j in is_connected[i]` gives the row's values, 0s and 1s, not node numbers, so the DFS only ever visits
  nodes 0 and 1. Loop over `range(n)` and test the value.
- Counting inside the DFS counts nodes, not components. Count once per start in the scan.
"""


# --- task ---
def find_circle_num(is_connected: list[list[int]]) -> int:
    """is_connected is an n x n matrix (n >= 1) for an undirected graph on nodes 0 to n - 1: is_connected[i][j] is
    1 if nodes i and j are joined directly and 0 if not, and it is symmetric with 1s on the diagonal. Return how
    many connected components the graph has. Example: [[1, 1, 0], [1, 1, 0], [0, 0, 1]] gives 2."""
    n = len(is_connected)
    visit = set()

    def dfs(i):
        visit.add(i)
        for j in range(n):
            if is_connected[i][j] == 1 and j not in visit:
                dfs(j)

    res = 0
    for i in range(n):
        if i not in visit:
            dfs(i)
            res += 1
    return res


if __name__ == "__main__":
    assert find_circle_num([[1, 1, 0], [1, 1, 0], [0, 0, 1]]) == 2
    assert find_circle_num([[1]]) == 1
    assert find_circle_num([[1, 0], [0, 1]]) == 2  # two nodes, no edge
    assert find_circle_num([[1, 0, 0], [0, 1, 0], [0, 0, 1]]) == 3  # nobody is joined
    assert find_circle_num([[1, 1, 1], [1, 1, 1], [1, 1, 1]]) == 1
    assert find_circle_num([[1, 1, 0, 0], [1, 1, 1, 0], [0, 1, 1, 1], [0, 0, 1, 1]]) == 1  # a chain 0-1-2-3
    assert find_circle_num([[1, 0, 0, 1], [0, 1, 1, 0], [0, 1, 1, 0], [1, 0, 0, 1]]) == 2  # 0-3 and 1-2
    assert find_circle_num([[1, 0, 0, 0, 1], [0, 1, 0, 0, 0], [0, 0, 1, 1, 0], [0, 0, 1, 1, 0],
                            [1, 0, 0, 0, 1]]) == 3  # 0-4, 1 alone, 2-3
