"""Order the courses with the cycle DFS

id: cycle-dfs--order
variant of: cycle-dfs
order: 320
patterns: topo-sort, graph-dfs
needs: graph-build
minutes: 7
problem: course-schedule-ii

shape: Same DFS over each course's prerequisites with the same `visiting` path set, but now it also builds an
order. A course is appended on the way out, after the loop over its prerequisites, so by then every prerequisite
is already in the output. A separate `done` set (courses already in the output) replaces the base's
`preMap[crs] = []` shortcut.

key lines:
- `if crs in visiting: return False` is the base's cycle check, unchanged: back on the current path.
- `if crs in done: return True` comes next: this course and everything under it is already in the output.
- `visiting.remove(crs)`, `done.add(crs)`, `res.append(crs)` after the prerequisites pass: leave the path, mark
  it finished, and only now add it to the order.
- `for c in range(num_courses): if not dfs(c): return []`: any cycle means there is no order at all.

mistakes:
- Pasting the base and adding `res.append(crs)` after `preMap[crs] = []` loses every course that has no
  prerequisites. The base's `if preMap[crs] == []: return True` can't tell "has no prerequisites" from "already
  done", so those courses return before they are appended: 2 courses with [[1, 0]] gives [1] instead of [0, 1].
  Keep a separate `done` set.
- Appending on the way in (before the loop over prerequisites) puts each course before what it needs, so the
  order comes out backwards: 2 courses with [[0, 1]] gives [0, 1], but course 1 has to come first.
- Without the `done` check, a course reached by two paths is appended twice. In the diamond [[1, 0], [2, 0],
  [3, 1], [3, 2]], course 0 is reached through 1 and through 2.
- Ignoring what `dfs(c)` returns keeps the courses taken before a cycle was found and returns that partial order.
  Return `[]` as soon as one call fails.
"""


# --- task ---
def course_order(num_courses: int, prerequisites: list[list[int]]) -> list[int]:
    """Courses are numbered 0 to num_courses - 1, and each [a, b] in prerequisites means b must be taken before a.
    Return any order that takes every course exactly once and respects all the prerequisites, or [] if there is
    none. Example: 2 courses with [[1, 0]] gives [0, 1]."""
    preMap = {i: [] for i in range(num_courses)}
    for crs, pre in prerequisites:
        preMap[crs].append(pre)

    visiting = set()
    done = set()
    res = []

    def dfs(crs):
        if crs in visiting:
            return False
        if crs in done:
            return True
        visiting.add(crs)
        for pre in preMap[crs]:
            if not dfs(pre):
                return False
        visiting.remove(crs)
        done.add(crs)
        res.append(crs)
        return True

    for c in range(num_courses):
        if not dfs(c):
            return []
    return res


if __name__ == "__main__":
    assert course_order(2, [[1, 0]]) == [0, 1]
    assert course_order(2, [[0, 1]]) == [1, 0]  # course 0 needs 1, so 1 goes first
    assert course_order(1, []) == [0]
    assert sorted(course_order(3, [])) == [0, 1, 2]  # no prerequisites: any order
    assert (lambda o: sorted(o) == [0, 1, 2, 3] and all(o.index(b) < o.index(a) for a, b in [[1, 0], [2, 0], [3, 1],
            [3, 2]]))(course_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]]))  # diamond: 0 is reached twice
    assert (lambda o: sorted(o) == [0, 1, 2, 3, 4] and all(o.index(b) < o.index(a) for a, b in [[0, 4], [1, 0],
            [2, 1], [3, 2]]))(course_order(5, [[0, 4], [1, 0], [2, 1], [3, 2]]))  # a chain not in number order
    assert (lambda o: sorted(o) == [0, 1, 2, 3, 4] and all(o.index(b) < o.index(a) for a, b in [[2, 0], [2, 1],
            [4, 3]]))(course_order(5, [[2, 0], [2, 1], [4, 3]]))  # 2 needs two courses; two separate pieces
    assert course_order(2, [[1, 0], [0, 1]]) == []
    assert course_order(4, [[1, 0], [2, 1], [3, 2], [2, 3]]) == []  # the cycle comes after free courses
    assert course_order(2, [[0, 0]]) == []  # a course that needs itself
