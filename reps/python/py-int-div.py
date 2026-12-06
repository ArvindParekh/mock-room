r"""Split a number into digits with % and //

id: py-int-div
order: 260
minutes: 1.5
why here: `i = i / 2` makes a float (in Counting Bits, say): `/` always gives a float, `//` keeps ints.
signals: `//`|floor division|integer division|float division|`/` always

shape: `n % 10` is the last digit and `n // 10` is the number without it. Repeat until n is 0, then reverse,
because the digits come out last first.

key lines:
- `res.append(n % 10)` then `n //= 10`: read the last digit, then drop it. Both stay ints.
- `res[::-1]` reverses at the end, since the loop collects the digits from the right.

mistakes:
- `n /= 10` makes n a float (123 / 10 is 12.3), so the next digits come out as floats like 2.3 and the loop runs
  hundreds of times. `n //= 10` divides and stays an int.
- Returning `res` without reversing gives the digits backwards: 123 becomes [3, 2, 1].
- With no special case for 0, `while n > 0` never runs and 0 gives [] instead of [0].
"""


# --- task ---
def digits(n: int) -> list[int]:
    """The digits of n, most significant first. n >= 0, and 0 gives [0]. Example: digits(123) == [1, 2, 3]."""
    if n == 0:
        return [0]
    res = []
    while n > 0:
        res.append(n % 10)
        n //= 10
    return res[::-1]


if __name__ == "__main__":
    assert digits(123) == [1, 2, 3]
    assert digits(0) == [0]
    assert digits(7) == [7]
    assert digits(1000) == [1, 0, 0, 0]  # zeros inside the number
    assert digits(9075) == [9, 0, 7, 5]
    assert [type(d) for d in digits(4096)] == [int, int, int, int]  # ints, not floats
