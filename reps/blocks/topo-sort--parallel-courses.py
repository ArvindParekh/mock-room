"""Fewest semesters to take every course

id: topo-sort--parallel-courses
variant of: topo-sort
order: 330
patterns: topo-sort
needs: graph-build, level-order
minutes: 6
problem: parallel-courses

shape: Same Kahn's algorithm, but the answer is how many rounds it takes instead of the order. One semester is one
level of the queue: every course whose prerequisites are all done is taken together, which is the level loop
from Rotting Oranges. If a cycle leaves some course untaken, the answer is -1.

key lines:
- `for prev, nxt in relations:` reads each pair as [before, after], the opposite of Course Schedule's
  [course, prerequisite]. The edge still points from the course taken first: `adj[prev].append(nxt)`.
- `for i in range(len(q)):` takes only the courses that were free when the semester began, then `semesters += 1`.
- `adj` and `indegree` are sized for courses 1 to n: `range(1, n + 1)` and `[0] * (n + 1)`.
- `return semesters if taken == n else -1` is the base's cycle check, with a count instead of a list.

mistakes:
- Pasting the base and counting every course you pop gives n, not the number of semesters: courses taken in the
  same semester are counted separately. Wrap the pops in `for i in range(len(q))` and count once per level.
- These courses are numbered 1 to n. The base's `[0] * num_courses` has no slot for course n, so `indegree[n]`
  raises an IndexError. Size it `n + 1`.
- Returning the count without checking `taken == n` gives a number even when a cycle blocks some courses.
"""
from collections import deque


# --- task ---
def minimum_semesters(n: int, relations: list[list[int]]) -> int:
    """Courses are numbered 1 to n. Each [a, b] in relations means course a must be taken before course b. In one
    semester you may take any number of courses whose earlier courses are all done. Return the fewest semesters
    needed to take every course, or -1 if it can't be done. Example: n = 3, [[1, 3], [2, 3]] gives 2."""
    adj = {i: [] for i in range(1, n + 1)}
    indegree = [0] * (n + 1)
    for prev, nxt in relations:
        adj[prev].append(nxt)
        indegree[nxt] += 1

    q = deque(i for i in range(1, n + 1) if indegree[i] == 0)
    semesters = 0
    taken = 0
    while q:
        for i in range(len(q)):
            node = q.popleft()
            taken += 1
            for nei in adj[node]:
                indegree[nei] -= 1
                if indegree[nei] == 0:
                    q.append(nei)
        semesters += 1
    return semesters if taken == n else -1


if __name__ == "__main__":
    assert minimum_semesters(3, [[1, 3], [2, 3]]) == 2
    assert minimum_semesters(3, [[1, 2], [2, 3], [3, 1]]) == -1
    assert minimum_semesters(1, []) == 1
    assert minimum_semesters(4, []) == 1  # everything in the first semester
    assert minimum_semesters(4, [[1, 2], [2, 3], [3, 4]]) == 4  # a chain: one course a semester
    assert minimum_semesters(5, [[1, 5], [2, 5], [5, 3], [4, 3]]) == 3  # course 5 = n is needed by 3
    assert minimum_semesters(4, [[1, 2], [2, 3], [3, 2]]) == -1  # the cycle comes after a free course
    assert minimum_semesters(6, [[1, 2], [1, 3], [2, 4], [3, 4], [4, 5], [1, 6]]) == 4  # diamond, then a tail
    assert minimum_semesters(2, [[2, 1]]) == 2  # course 2 comes first
