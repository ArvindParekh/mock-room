"""Join groups with union-find

id: union-find
order: 340
patterns: union-find
needs: graph-build
minutes: 5
problem: redundant-connection

shape: Every node starts as its own group, and each group is named by one root node. Add the edges one by one:
if both ends already have the same root, they were already connected, so this edge closes a cycle and is the
answer.

key lines:
- `par = list(range(n + 1))`: the nodes are 1 to n, so index 0 is a spare and every node is its own parent.
- `par[p] = par[par[p]]` inside the walk up is path compression: each step points a node at its grandparent, so
  later walks get shorter.
- `if p1 == p2: return False` in `union`: same root means already joined, which is how the cycle is found.
- Hang the smaller group's root under the larger one's (`rank`), so the trees stay shallow. NeetCode calls it rank;
  it's really each group's size, which works the same way. Textbook union by rank only raises a rank when two equal
  ones join.

mistakes:
- Comparing the nodes (`a == b`) or their parents instead of their roots misses that two nodes are already in the
  same group. Always compare `find(a)` and `find(b)`, and in `union` link the roots, not the nodes.
- Dropping both path compression and rank still gives right answers, but a group can grow into one long chain,
  and then every `find` walks all of it. Keep at least one of them, and both is standard.
- `par = list(range(n))` with nodes numbered 1 to n leaves no slot for node n, so `par[n]` raises an IndexError.
  Size the arrays `n + 1`.
"""


# --- task ---
def find_redundant_connection(edges: list[list[int]]) -> list[int]:
    """edges are the undirected edges of a tree on nodes 1 to n (n = len(edges)), plus one extra edge that creates a
    cycle. Return an edge you can remove to leave a tree; if several would work, return the one that comes last in
    edges. Example: [[1, 2], [1, 3], [2, 3]] gives [2, 3]."""
    n = len(edges)
    par = list(range(n + 1))
    rank = [1] * (n + 1)

    def find(node):
        p = par[node]
        while p != par[p]:
            par[p] = par[par[p]]
            p = par[p]
        return p

    def union(n1, n2):
        p1, p2 = find(n1), find(n2)
        if p1 == p2:
            return False
        if rank[p1] > rank[p2]:
            par[p2] = p1
            rank[p1] += rank[p2]
        else:
            par[p1] = p2
            rank[p2] += rank[p1]
        return True

    for n1, n2 in edges:
        if not union(n1, n2):
            return [n1, n2]


if __name__ == "__main__":
    assert find_redundant_connection([[1, 2], [1, 3], [2, 3]]) == [2, 3]
    assert find_redundant_connection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]) == [1, 4]
    assert find_redundant_connection([[1, 2], [2, 1]]) == [2, 1]  # the same pair twice
    assert find_redundant_connection([[3, 4], [1, 2], [2, 4], [3, 1]]) == [3, 1]  # cycle closes through two groups
    assert find_redundant_connection([[1, 4], [3, 4], [1, 3], [1, 2], [4, 5]]) == [1, 3]  # node n = 5 appears
    assert find_redundant_connection([[2, 3], [5, 2], [1, 5], [4, 1], [3, 4]]) == [3, 4]  # n = 5 used early
    assert find_redundant_connection([[i, i + 1] for i in range(1, 3000)] + [[1, 3000]]) == [1, 3000]  # long chain
    assert find_redundant_connection([[1, i] for i in range(2, 30001)] + [[2, 3]]) == [2, 3]  # big: needs a fast find
    assert find_redundant_connection([[1, 2], [3, 4], [1, 3], [2, 4]]) == [2, 4]
