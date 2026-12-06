r"""Format negative cents with abs, // and %

id: py-floor-negative
order: 520
minutes: 1.5
why here: A negative amount that prints as -26.01 looks like a float bug, but it's integer math: `-2599 // 100 ==
-26`, `-2599 % 100 == 1`.
signals: floating[ -]point (error|irregular|issue|precision)|-\d+ ?// ?\d+|-\d+ ?% ?\d+|(//|%|modulo|floor).{0,40}negative|negative.{0,40}(//|%|modulo|floor)|floors? toward

shape: `//` rounds down toward minus infinity, and `%` takes the sign of the divisor, so `-2599 // 100` is -26 and
`-2599 % 100` is 1. Work out the sign first, then split `abs(c)`, which is never negative.

key lines:
- `sign = "-" if c < 0 else ""` decides the sign once, before any division.
- `f"{abs(c) // 100}.{abs(c) % 100:02d}"`: on a non-negative number, // and % give the dollars and cents you expect.
  `:02d` pads 5 cents to `05`.

mistakes:
- `f"{c // 100}.{c % 100:02d}"` on the signed number: -2599 gives "-26.01", because // floors to -26 and % gives 1. This is integer math, not a float bug. Split abs(c) and add the sign yourself.
- `{abs(c) % 100}` without `:02d`: 2505 gives "25.5" and 5 gives "0.5". Pad the cents to two digits.
- Taking the sign from the dollars, as in `int(c / 100)`: -5 gives 0 dollars, and 0 has no sign, so you get "0.05". Use `c < 0` for the sign.
"""


# --- task ---
def format_cents(c: int) -> str:
    """Return the amount c (an int number of cents, which may be negative or zero) as a dollars string with
    exactly two digits after the point and a leading "-" only when c < 0. Use integer math, not floats.
    Example: format_cents(-2599) == "-25.99"."""
    sign = "-" if c < 0 else ""
    return sign + f"{abs(c) // 100}.{abs(c) % 100:02d}"


if __name__ == "__main__":
    assert format_cents(2599) == "25.99"
    assert format_cents(-2599) == "-25.99"  # not -26.01: // floors toward minus infinity
    assert format_cents(-5) == "-0.05"  # zero dollars still needs the sign
    assert format_cents(5) == "0.05"
    assert format_cents(0) == "0.00"
    assert format_cents(-100) == "-1.00"
    assert format_cents(123405) == "1234.05"
