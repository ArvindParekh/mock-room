"""Binary search a sorted grid

id: binary-search--matrix
variant of: binary-search
order: 90
patterns: binary-search
needs:
minutes: 4
problem: search-a-2d-matrix

shape: Same binary search, over a grid this time. Read row by row, the values form one sorted list of ROWS * COLS
values, so search the positions 0 to ROWS * COLS - 1 and turn each middle position into a row and a column. The
list is never built.

key lines:
- `l, r = 0, ROWS * COLS - 1` searches positions in the flattened list.
- `matrix[m // COLS][m % COLS]`: each row holds COLS values, so position m is in row `m // COLS` at column
  `m % COLS`.
- `return True` on a hit and `return False` after the loop: the answer is yes or no, not an index.

mistakes:
- Pasting the base and reading `matrix[m]` compares a whole row with target, which raises a TypeError.
- Dividing by ROWS instead of COLS only works on a square grid: on `[[1, 2, 3], [4, 5, 6]]` it reads the wrong cells
  and runs past the last row.
- `r = ROWS * COLS` without the `- 1` lets m reach one past the last cell: on `[[1]]` with target 2,
  `matrix[1][0]` raises an IndexError.
"""


# --- task ---
def search_matrix(matrix: list[list[int]], target: int) -> bool:
    """Each row of matrix is sorted ascending, and each row starts with a value bigger than the last value of the row
    above, so read row by row the values are in sorted order. matrix and its rows are non-empty. Return True if
    target is in matrix, otherwise False, in O(log(rows * cols)).
    Example: [[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]], target 3 -> True."""
    ROWS, COLS = len(matrix), len(matrix[0])
    l, r = 0, ROWS * COLS - 1
    while l <= r:
        m = (l + r) // 2
        val = matrix[m // COLS][m % COLS]
        if val > target:
            r = m - 1
        elif val < target:
            l = m + 1
        else:
            return True
    return False


if __name__ == "__main__":
    assert search_matrix([[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]], 3) is True
    assert search_matrix([[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]], 13) is False
    assert search_matrix([[1]], 1) is True
    assert search_matrix([[1]], 2) is False  # bigger than everything
    assert search_matrix([[1, 3]], 3) is True  # one row
    assert search_matrix([[1], [3]], 3) is True  # one column
    assert search_matrix([[1, 2, 3], [4, 5, 6]], 6) is True  # not square: the row is m // COLS
    assert search_matrix([[1, 2, 3], [4, 5, 6]], 4) is True
    assert search_matrix([[-5, -2], [0, 4]], -2) is True
    assert search_matrix([[-5, -2], [0, 4]], -3) is False
