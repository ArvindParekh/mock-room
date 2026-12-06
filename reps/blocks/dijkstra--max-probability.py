"""Most likely path with Dijkstra

id: dijkstra--max-probability
variant of: dijkstra
order: 350
patterns: dijkstra
needs: heap-top-k, graph-build
minutes: 7
problem: path-with-maximum-probability

shape: Same heap loop, but the best path is the one with the largest product of edge probabilities, not the
smallest sum of times. Multiplying by a probability can only keep a path's value the same or make it smaller,
the way adding a time (never negative) can only keep a sum the same or make it bigger, so the first pop of a node
is still its best. heapq always pops
the smallest, so store the probabilities negated: the most likely path then comes out first.

key lines:
- `adj[a].append((b, p))` and `adj[b].append((a, p))`: these edges go both ways.
- `maxHeap = [(-1.0, start_node)]`: probability 1 at the start, negated.
- `heapq.heappush(maxHeap, (prob * edgeProb, nei))`: a negative times a positive stays negative, so the sign is
  carried along for free.
- `if node == end_node: return -prob` on the pop, and `return 0.0` if the heap runs out first.

mistakes:
- Pasting the base's min-heap of positive values pops the least likely path first: with a direct edge of 0.2 and
  a two-step path of 0.5 x 0.5 = 0.25, it returns 0.2. Negate the probabilities.
- Adding probabilities, as the base adds times, measures nothing: a longer path gets a bigger number. Multiply.
- Adding each edge in one direction only loses the paths that use an edge from its second end.
- Returning `prob` straight from the heap gives a negative number. Undo the sign: `-prob`.
"""
import heapq


# --- task ---
def max_probability(n: int, edges: list[list[int]], succ_prob: list[float], start_node: int,
                    end_node: int) -> float:
    """Nodes are 0 to n - 1. Each edges[i] = [a, b] is an undirected edge that a walk gets across with probability
    succ_prob[i] (between 0 and 1). start_node and end_node are different. Return the highest probability of
    getting from start_node to end_node, the product of the probabilities of the edges on the path, or 0.0 if
    there is no path. Example: n = 3, edges = [[0, 1], [1, 2], [0, 2]], succ_prob = [0.5, 0.5, 0.2], from 0 to 2
    gives 0.25."""
    adj = {i: [] for i in range(n)}
    for i in range(len(edges)):
        a, b = edges[i]
        adj[a].append((b, succ_prob[i]))
        adj[b].append((a, succ_prob[i]))

    maxHeap = [(-1.0, start_node)]
    visit = set()
    while maxHeap:
        prob, node = heapq.heappop(maxHeap)
        if node in visit:
            continue
        visit.add(node)
        if node == end_node:
            return -prob
        for nei, edgeProb in adj[node]:
            if nei not in visit:
                heapq.heappush(maxHeap, (prob * edgeProb, nei))
    return 0.0


if __name__ == "__main__":
    assert abs(max_probability(3, [[0, 1], [1, 2], [0, 2]], [0.5, 0.5, 0.2], 0, 2) - 0.25) < 1e-9
    assert abs(max_probability(3, [[0, 1], [1, 2], [0, 2]], [0.5, 0.5, 0.3], 0, 2) - 0.3) < 1e-9  # direct wins
    assert max_probability(3, [[0, 1]], [0.5], 0, 2) == 0.0  # no path
    assert abs(max_probability(2, [[1, 0]], [0.5], 0, 1) - 0.5) < 1e-9  # the edge is listed from its far end
    # the likelier first step leads to the worse path
    assert abs(max_probability(4, [[0, 1], [1, 3], [0, 2], [2, 3]], [0.9, 0.1, 0.5, 0.5], 0, 3) - 0.25) < 1e-9
    assert abs(max_probability(5, [[0, 1], [1, 2], [2, 3], [3, 4], [0, 4]], [0.9, 0.9, 0.9, 0.9, 0.6], 0, 4)
               - 0.6561) < 1e-9  # four likely steps beat one unlikely edge
    assert abs(max_probability(3, [[0, 1], [1, 2]], [1.0, 1.0], 2, 0) - 1.0) < 1e-9  # walking backwards
    assert abs(max_probability(4, [[0, 1], [1, 2], [2, 3], [0, 3]], [0.5, 0.5, 0.5, 0.1], 3, 1) - 0.25) < 1e-9
