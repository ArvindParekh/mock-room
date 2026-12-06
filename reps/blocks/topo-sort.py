"""Order a graph with Kahn's algorithm

id: topo-sort
order: 330
patterns: topo-sort
needs: graph-build, level-order
minutes: 6
problem: course-schedule-ii

shape: Count each course's unmet prerequisites (its indegree). Courses with none can be taken now, so they start
the queue. Taking a course lowers the count of every course that needed it, and any count that reaches 0 joins the
queue. If a cycle exists, its courses never reach 0, so fewer than all of them get taken.

key lines:
- `adj[pre].append(crs)` and `indegree[crs] += 1`: the edge points from the prerequisite to the course it unlocks.
- `q = deque(i for i in range(num_courses) if indegree[i] == 0)` starts with every free course, not only one.
- `indegree[nei] -= 1` then `if indegree[nei] == 0: q.append(nei)`: a course joins the queue only when its last
  prerequisite is taken.
- `return res if len(res) == num_courses else []` is the cycle check.

mistakes:
- `dict(i for i in range(n), 0)` is a syntax error: a generator next to another argument needs its own parentheses.
  The dict tools are `dict.fromkeys(range(n), 0)` and `d.setdefault(k, [])`, all lower case, but the simplest is
  `indegree = [0] * num_courses`.
- Pointing the edge the wrong way (from the course to its prerequisite) gives the order backwards, so a course
  comes before what it needs.
- Appending a neighbor every time its count drops, instead of when it reaches 0, takes a course before all its
  prerequisites are done.
- Returning `res` without checking its length returns a partial order when there's a cycle. Return `[]` unless
  every course was taken.
"""
from collections import deque


# --- task ---
def find_order(num_courses: int, prerequisites: list[list[int]]) -> list[int]:
    """Courses are numbered 0 to num_courses - 1, and each [a, b] in prerequisites means b must be taken before a.
    Return any order that takes every course exactly once and respects all the prerequisites, or [] if there is
    none. Example: 2 courses with [[1, 0]] gives [0, 1]."""
    adj = {i: [] for i in range(num_courses)}
    indegree = [0] * num_courses
    for crs, pre in prerequisites:
        adj[pre].append(crs)
        indegree[crs] += 1

    q = deque(i for i in range(num_courses) if indegree[i] == 0)
    res = []
    while q:
        node = q.popleft()
        res.append(node)
        for nei in adj[node]:
            indegree[nei] -= 1
            if indegree[nei] == 0:
                q.append(nei)
    return res if len(res) == num_courses else []


if __name__ == "__main__":
    assert find_order(2, [[1, 0]]) == [0, 1]
    assert find_order(1, []) == [0]
    assert sorted(find_order(3, [])) == [0, 1, 2]  # no prerequisites: any order
    assert (lambda o: sorted(o) == [0, 1, 2, 3] and all(o.index(b) < o.index(a) for a, b in [[1, 0], [2, 0], [3, 1],
            [3, 2]]))(find_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]]))  # diamond
    assert (lambda o: sorted(o) == [0, 1, 2, 3, 4] and all(o.index(b) < o.index(a) for a, b in [[0, 4], [1, 0],
            [2, 1], [3, 2]]))(find_order(5, [[0, 4], [1, 0], [2, 1], [3, 2]]))  # a chain not in number order
    assert (lambda o: sorted(o) == [0, 1, 2, 3, 4] and all(o.index(b) < o.index(a) for a, b in [[2, 0], [2, 1],
            [4, 3]]))(find_order(5, [[2, 0], [2, 1], [4, 3]]))  # 2 needs two courses; two separate pieces
    assert find_order(2, [[1, 0], [0, 1]]) == []
    assert find_order(4, [[1, 0], [2, 1], [3, 2], [2, 3]]) == []  # the cycle comes after free courses
    assert find_order(2, [[0, 0]]) == []  # a course that needs itself
