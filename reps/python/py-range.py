r"""Count down with range

id: py-range
order: 90
minutes: 1.5
why here: `range(1:n)` is a SyntaxError, and `for r in rows` fails when rows is an int: range takes commas and needs
an int.
signals: `?range`? takes|is an int.*iterable|not iterable|\brange\(\w*:|for \w+ in (rows|cols|n)\b

shape: `range(start, stop, step)` counts from start toward stop and never includes stop, so to count down to 0 you
stop at -1 with a step of -2.

key lines:
- `start = n if n % 2 == 0 else n - 1`: an odd n would give odd numbers, so start one lower.
- `list(range(start, -1, -2))`: stop is excluded, so -1 lets 0 in. A range is lazy and never equals a list, so wrap it.

mistakes:
- `range(start:-1:-2)` is a SyntaxError: range takes commas. Colons are for slices, like `nums[1:n]`.
- `range(start, 0, -2)` leaves 0 out, because the stop is never included. Stop at -1.
- Starting at n itself when n is odd gives 5, 3, 1: check the parity first.
"""


# --- task ---
def countdown_evens(n: int) -> list[int]:
    """Return the even numbers from n down to 0, both ends included, using one range(start, stop, step) call. n >= 0.
    countdown_evens(5) -> [4, 2, 0]."""
    start = n if n % 2 == 0 else n - 1
    return list(range(start, -1, -2))


if __name__ == "__main__":
    assert countdown_evens(6) == [6, 4, 2, 0]
    assert countdown_evens(5) == [4, 2, 0]  # odd n starts one lower
    assert countdown_evens(0) == [0]
    assert countdown_evens(1) == [0]
    assert countdown_evens(2) == [2, 0]
    assert type(countdown_evens(4)) is list  # a range object is not a list
    assert countdown_evens(10) == [10, 8, 6, 4, 2, 0]
