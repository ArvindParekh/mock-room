r"""Rotate a list right

id: rotate-right
order: 90
minutes: 3
problem: rotate-array
kinds: empty, single, zero-target, k-bounds, large, duplicates
example: rotate([1, 2, 3, 4, 5], 2) == [4, 5, 1, 2, 3]

prompt:
You get a list and a whole number k (0 <= k <= 10^9). Return a new list with the elements rotated k places
to the right: each element moves k positions later, and the ones that go past the end wrap around to the
front.

    rotate([1, 2, 3, 4, 5], 2)  -> [4, 5, 1, 2, 3]
"""


# --- reference ---
def rotate(xs: list, k: int) -> list:
    if not xs:
        return []
    n = len(xs)
    k %= n
    return xs[n - k:] + xs[:n - k]


# --- mutants ---
def mod_by_length(xs, k):
    """empty: it reduces k with k % len(xs) before anything else, which divides by zero for an empty list."""
    n = len(xs)
    k %= n
    return xs[n - k:] + xs[:n - k]


def slices_minus_k(xs, k):
    """zero-target: it slices xs[-k:], and -0 is 0, so when k (after % n) is 0 it takes the whole list and returns
    it twice: rotate([1, 2, 3], 0) gives [1, 2, 3, 1, 2, 3]."""
    if not xs:
        return []
    n = len(xs)
    k %= n
    return xs[-k:] + xs[:n - k]


def never_reduces(xs, k):
    """large: it never reduces k mod the length, so with k > len(xs) the slices take everything and nothing:
    rotate([1, 2, 3], 5) comes back unrotated."""
    return xs[-k:] + xs[:-k]


def one_step_at_a_time(xs, k):
    """large: it rotates one place per step, k times without reducing k, so k = 10^9 runs for minutes."""
    out = list(xs)
    for _ in range(k):
        out = [out[-1]] + out[:-1]
    return out


def finds_index_by_value(xs, k):
    """duplicates: it finds each element's position with xs.index(x), which is the first copy's position, so
    repeated values land on the same spot: rotate([1, 1, 2], 1) leaves a None."""
    n = len(xs)
    out = [None] * n
    for x in xs:
        out[(xs.index(x) + k) % n] = x
    return out


if __name__ == "__main__":
    assert rotate([], 3) == []  # empty
    assert rotate([7], 4) == [7]  # single
    assert rotate([1, 2, 3], 0) == [1, 2, 3]  # zero-target
    assert rotate([1, 2, 3], 1) == [3, 1, 2]  # k-bounds
    assert rotate([1, 2, 3], 3) == [1, 2, 3]  # k-bounds
    assert rotate([1, 2, 3], 5) == [2, 3, 1]  # large
    assert rotate([1, 2, 3], 10**9) == [3, 1, 2]  # large
    assert rotate([1, 1, 2], 1) == [2, 1, 1]  # duplicates
