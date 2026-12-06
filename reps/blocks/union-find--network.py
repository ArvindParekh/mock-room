"""Count the groups with union-find

id: union-find--network
variant of: union-find
order: 340
patterns: union-find
needs: graph-build
minutes: 5
problem: number-of-operations-to-make-network-connected

shape: Same find and union, but you count the groups instead of looking for the edge that closes a cycle. Start
with n groups, and every union that joins two different groups makes one fewer. k separate groups need k - 1
moved cables to join, and a cable that closes a cycle is a spare you can move. If there are fewer than n - 1
cables in total, no plan can work.

key lines:
- `if len(connections) < n - 1: return -1` first: joining n computers takes at least n - 1 cables.
- `par = list(range(n))`: here the computers are 0 to n - 1, so no spare slot is needed, unlike the base's 1 to n.
- `if union(a, b): groups -= 1`: `union` returns True only when it joins two different groups.
- `return groups - 1`: one cable per join.

mistakes:
- Pasting the base and counting the cables that close a cycle (the spares) answers the wrong question. A network
  that is already connected can still have spares: 4 computers with [[0, 1], [0, 2], [1, 2], [0, 3], [1, 3]] need
  0 moves, not 2. Count the groups.
- Skipping the cable count check returns a number when there aren't enough cables: 6 computers with 4 cables can
  never be joined, so the answer is -1.
- Returning `groups` instead of `groups - 1`: one group needs no moves, and two groups need one cable.
"""


# --- task ---
def make_connected(n: int, connections: list[list[int]]) -> int:
    """n computers are numbered 0 to n - 1 (n >= 1), and each [a, b] in connections is a cable joining a and b (no
    pair appears twice). In one move you can unplug any cable and use it to join any two computers. Return the
    fewest moves to connect every computer, directly or through others, or -1 if it is impossible. Example: n = 4,
    connections = [[0, 1], [0, 2], [1, 2]] gives 1."""
    if len(connections) < n - 1:
        return -1
    par = list(range(n))
    rank = [1] * n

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

    groups = n
    for a, b in connections:
        if union(a, b):
            groups -= 1
    return groups - 1


if __name__ == "__main__":
    assert make_connected(4, [[0, 1], [0, 2], [1, 2]]) == 1
    assert make_connected(6, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3]]) == 2
    assert make_connected(6, [[0, 1], [0, 2], [0, 3], [1, 2]]) == -1  # 4 cables can't join 6 computers
    assert make_connected(1, []) == 0
    assert make_connected(2, []) == -1
    assert make_connected(4, [[0, 1], [0, 2], [1, 2], [0, 3], [1, 3]]) == 0  # connected, with spares
    assert make_connected(5, [[0, 1], [1, 2], [2, 0], [3, 4]]) == 1  # a triangle and a pair
    assert make_connected(3, [[0, 1], [1, 2]]) == 0
    assert make_connected(5, [[0, 1], [0, 2], [1, 2], [0, 3], [1, 3]]) == 1  # two spares, but one move is enough
    assert make_connected(30000, [[0, i] for i in range(1, 29999)] + [[1, 2]]) == 1  # big: needs a fast find
