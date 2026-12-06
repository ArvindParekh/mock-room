r"""Split a list in half with slices

id: py-slicing
order: 400
minutes: 1
why here: Slices like `a[:mid]` copy, so changing one half never changes the other or the input.
signals: slice syntax|slicing (copies|makes)|how (to|do i) slice

shape: `mid = len(a) // 2`, then `a[:mid]` is everything before mid and `a[mid:]` is everything from mid on.

key lines:
- `a[:mid], a[mid:]` meet exactly at mid, so no item is lost or repeated.
- A slice is a new list: changing a half leaves `a` as it was.

mistakes:
- `mid = len(a) / 2` is a float, and slicing with it raises a TypeError ("slice indices must be integers"). Use `//`.
- `mid = (len(a) + 1) // 2` puts the middle item in the first half: [1, 2, 3] gives ([1, 2], [3]).
"""


# --- task ---
def halves(a: list[int]) -> tuple[list[int], list[int]]:
    """The first half and the second half of a, as new lists. With an odd length the middle item goes in the second
    half. Example: halves([1, 2, 3]) == ([1], [2, 3])."""
    mid = len(a) // 2
    return a[:mid], a[mid:]


if __name__ == "__main__":
    assert halves([1, 2, 3, 4]) == ([1, 2], [3, 4])
    assert halves([1, 2, 3]) == ([1], [2, 3])  # the middle goes second
    assert halves([]) == ([], [])
    assert halves([7]) == ([], [7])
    a = [5, 6, 7, 8]
    left, right = halves(a)
    left[0] = 0
    assert a == [5, 6, 7, 8] and right == [7, 8]  # the halves are copies
