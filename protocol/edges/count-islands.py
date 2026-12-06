r"""Count the islands

id: count-islands
order: 110
minutes: 3
problem: number-of-islands
kinds: empty, single, one-row, all-same, disconnected, shape
example: count_islands(["1100", "1000", "0011", "1000"]) == 3

prompt:
You get a map as a list of equal-length strings, where "1" is land and "0" is water. An island is a group
of land cells joined horizontally or vertically. Return the number of islands.

    count_islands(["1100",
                   "1000",
                   "0011",
                   "1000"])  -> 3
"""


# --- reference ---
def count_islands(grid: list[str]) -> int:
    rows = len(grid)
    cols = len(grid[0]) if grid else 0
    seen = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "1" and (ny, nx) not in seen:
                        seen.add((ny, nx))
                        stack.append((ny, nx))
    return count


# --- mutants ---
def reads_first_row(grid):
    """empty: it reads len(grid[0]) before checking there is a row, so [] raises IndexError."""
    rows, cols = len(grid), len(grid[0])
    seen = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "1" and (ny, nx) not in seen:
                        seen.add((ny, nx))
                        stack.append((ny, nx))
    return count


def square_bounds(grid):
    """one-row: it bounds both coordinates by n = len(grid), as if the map were square, so in one row it never
    steps right: ["1011"] counts 3 islands."""
    n = len(grid)
    seen = set()
    count = 0
    for r in range(n):
        for c in range(len(grid[r])):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < n and 0 <= nx < n and grid[ny][nx] == "1" and (ny, nx) not in seen:
                        seen.add((ny, nx))
                        stack.append((ny, nx))
    return count


def joins_diagonals(grid):
    """disconnected: it treats the diagonal cells as neighbors too, so ["10", "01"] is one island instead of two."""
    rows = len(grid)
    cols = len(grid[0]) if grid else 0
    seen = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "1" and (ny, nx) not in seen:
                            seen.add((ny, nx))
                            stack.append((ny, nx))
    return count


def spreads_right_and_down(grid):
    """shape: it only spreads right and down (the scan already came from the top left), so an island that
    turns back up, like ["101", "111"], counts as two."""
    rows = len(grid)
    cols = len(grid[0]) if grid else 0
    seen = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y + 1, x), (y, x + 1)):
                    if ny < rows and nx < cols and grid[ny][nx] == "1" and (ny, nx) not in seen:
                        seen.add((ny, nx))
                        stack.append((ny, nx))
    return count


def unions_blindly(grid):
    """all-same: its union-find takes one off the count for every pair of land neighbors without checking they're
    already joined, so any loop of land, like an all-land 2 x 2, is undercounted."""
    parent = {}

    def find(cell):
        while parent[cell] != cell:
            cell = parent[cell]
        return cell

    count = 0
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "1":
                parent[(r, c)] = (r, c)
                count += 1
    for r, c in list(parent):
        for nr, nc in ((r + 1, c), (r, c + 1)):
            if (nr, nc) in parent:
                parent[find((nr, nc))] = find((r, c))
                count -= 1
    return count


if __name__ == "__main__":
    assert count_islands([]) == 0  # empty
    assert count_islands(["1"]) == 1  # single
    assert count_islands(["0"]) == 0  # single
    assert count_islands(["1011"]) == 2  # one-row
    assert count_islands(["1", "1", "0", "1"]) == 2  # one-row
    assert count_islands(["111", "111"]) == 1  # all-same
    assert count_islands(["000", "000"]) == 0  # all-same
    assert count_islands(["10", "01"]) == 2  # disconnected
    assert count_islands(["101", "111"]) == 1  # shape
