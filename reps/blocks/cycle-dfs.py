"""Find a cycle in a directed graph with DFS

id: cycle-dfs
order: 320
patterns: topo-sort, graph-dfs
needs: graph-build
minutes: 6
problem: course-schedule

shape: Map each course to its prerequisites and DFS from every course. A cycle means you walk back into a course
that is still on the path you're walking now, so keep that path in a `visiting` set: add a course on the way in,
remove it on the way out.

key lines:
- `if crs in visiting: return False` is the cycle check. `visiting` holds only the current path, not every course
  ever seen.
- `visiting.remove(crs)` after its prerequisites pass, so a later path may come through this course again.
- `preMap[crs] = []` marks the course as done: the next time any path reaches it, `if preMap[crs] == []: return
  True` answers at once.
- `for c in range(num_courses): if not dfs(c): return False`, because the graph may be in several pieces.

mistakes:
- A course reached twice is not a cycle. In [[1, 0], [2, 0], [3, 1], [3, 2]] course 3 reaches 0 through 1 and
  through 2, and that's fine. Only a course seen again on the current path is a cycle, which is why a course leaves
  `visiting` on the way out; a plain `visit` set that never shrinks reports cycles that aren't there.
- Calling `dfs(pre)` without using its result throws the cycle away. Write `if not dfs(pre): return False`.
- Without `preMap[crs] = []` the answer is still right, but every path re-explores the same courses. A chain of
  diamonds doubles the work at each one and times out.
- Starting the DFS only from course 0 misses a cycle in a part of the graph course 0 doesn't reach.
"""


# --- task ---
def can_finish(num_courses: int, prerequisites: list[list[int]]) -> bool:
    """Courses are numbered 0 to num_courses - 1. Each [a, b] in prerequisites means course b must be taken before
    course a. Return True if all the courses can be taken in some order, False if the prerequisites make that
    impossible. Example: 2 courses with [[1, 0], [0, 1]] gives False."""
    preMap = {i: [] for i in range(num_courses)}
    for crs, pre in prerequisites:
        preMap[crs].append(pre)

    visiting = set()

    def dfs(crs):
        if crs in visiting:
            return False
        if preMap[crs] == []:
            return True
        visiting.add(crs)
        for pre in preMap[crs]:
            if not dfs(pre):
                return False
        visiting.remove(crs)
        preMap[crs] = []
        return True

    for c in range(num_courses):
        if not dfs(c):
            return False
    return True


if __name__ == "__main__":
    assert can_finish(2, [[1, 0]]) is True
    assert can_finish(2, [[1, 0], [0, 1]]) is False
    assert can_finish(1, []) is True
    assert can_finish(3, []) is True
    assert can_finish(4, [[1, 0], [2, 0], [3, 1], [3, 2]]) is True  # diamond: 3 reaches 0 two ways, no cycle
    assert can_finish(5, [[1, 0], [2, 1], [3, 1], [4, 2], [4, 3]]) is True  # diamond above a course with a prereq
    assert can_finish(4, [[1, 0], [3, 2], [2, 3]]) is False  # the cycle is in the part 0 doesn't reach
    assert can_finish(3, [[1, 0], [2, 1], [0, 2]]) is False  # a cycle of three
    assert can_finish(2, [[1, 1]]) is False  # a course that needs itself
    # 30 diamonds in a row: fast only when finished courses are marked done
    assert can_finish(91, [e for i in range(30) for e in ([3 * i + 1, 3 * i], [3 * i + 2, 3 * i],
                                                         [3 * i + 3, 3 * i + 1], [3 * i + 3, 3 * i + 2])]) is True
