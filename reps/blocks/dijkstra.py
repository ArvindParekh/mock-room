"""Shortest paths with Dijkstra

id: dijkstra
order: 350
patterns: dijkstra
needs: heap-top-k, graph-build
minutes: 6
problem: network-delay-time

shape: Keep a min-heap of (time so far, node), starting with (0, k). The first time a node comes off the heap, that
time is its shortest, so mark it visited and push its neighbors with their total times. A node popped again later
is a slower route: skip it.

key lines:
- `edges[u].append((v, w))` builds a directed adjacency list: only u to v.
- `w1, n1 = heapq.heappop(minHeap)` then `if n1 in visit: continue`: the heap can hold several entries for one
  node, and only the first one popped counts.
- `heapq.heappush(minHeap, (w1 + w2, n2))`: the time goes first in the tuple, because the heap orders by it.
- `return t if len(visit) == n else -1`: some nodes may never get the signal.

mistakes:
- Pushing `(node, time)` makes the heap order by node number, so a node can be popped by a slow route before its
  fast one. Put the time first.
- Marking a node visited when you push it locks in the first route found, which isn't always the shortest. Mark it
  when you pop it.
- Returning the last time without checking `len(visit) == n` gives a number even when some node is unreachable.
  Return -1 then.
"""
import heapq


# --- task ---
def network_delay_time(times: list[list[int]], n: int, k: int) -> int:
    """Nodes are 1 to n. Each [u, v, w] in times is a directed edge: a signal sent from u reaches v after w time
    (w >= 0). A signal starts at node k. Return the time until every node has it, or -1 if some node never gets it.
    Example: times = [[2, 1, 1], [2, 3, 1], [3, 4, 1]], n = 4, k = 2 gives 2."""
    edges = {i: [] for i in range(1, n + 1)}
    for u, v, w in times:
        edges[u].append((v, w))

    minHeap = [(0, k)]
    visit = set()
    t = 0
    while minHeap:
        w1, n1 = heapq.heappop(minHeap)
        if n1 in visit:
            continue
        visit.add(n1)
        t = w1
        for n2, w2 in edges[n1]:
            if n2 not in visit:
                heapq.heappush(minHeap, (w1 + w2, n2))
    return t if len(visit) == n else -1


if __name__ == "__main__":
    assert network_delay_time([[2, 1, 1], [2, 3, 1], [3, 4, 1]], 4, 2) == 2
    assert network_delay_time([[1, 2, 1]], 2, 1) == 1
    assert network_delay_time([[1, 2, 1]], 2, 2) == -1  # edges are one-way
    assert network_delay_time([], 1, 1) == 0  # only the start node
    assert network_delay_time([[1, 2, 1]], 3, 1) == -1  # node 3 has no edges in
    assert network_delay_time([[1, 2, 10], [1, 3, 1], [3, 2, 1]], 3, 1) == 2  # the direct edge is the slow one
    assert network_delay_time([[1, 3, 1], [1, 2, 5], [3, 2, 1], [2, 4, 1]], 4, 1) == 3  # node 2 is pushed twice
    assert network_delay_time([[1, 2, 1], [1, 2, 3], [2, 3, 0]], 3, 1) == 1  # a duplicate edge and a 0 weight
    assert network_delay_time([[3, 1, 5], [3, 2, 2], [2, 1, 2], [1, 4, 1]], 4, 3) == 5
