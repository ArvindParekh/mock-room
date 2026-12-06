r"""Format cents as dollars

id: format-cents
order: 20
minutes: 3
problem:
kinds: zeros, negatives, large, boundary
example: format_cents(123456) == "$1,234.56"

prompt:
You get an amount of money as a whole number of cents. Return it as a dollar string: a dollar sign, the
whole dollars with a comma between each group of three digits, a dot, and exactly two digits of cents.
A negative amount gets a minus sign in front of the dollar sign.

    format_cents(123456)  -> "$1,234.56"
"""


# --- reference ---
def format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rest:02d}"


# --- mutants ---
def unpadded_cents(cents):
    """zeros: it prints the cents without padding them to two digits, so 5 cents comes out "$0.5"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rest}"


def unpadded_groups(cents):
    """zeros: it peels off three digits at a time but doesn't pad the groups after the first, so 1000 dollars
    comes out "$1,0.00"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    groups = []
    while dollars >= 1000:
        dollars, group = divmod(dollars, 1000)
        groups.append(str(group))
    groups.append(str(dollars))
    return f"{sign}${','.join(reversed(groups))}.{rest:02d}"


def no_digits_under_a_dollar(cents):
    """zeros: its digit loop runs `while dollars`, so under a dollar there are no digits at all: 5 cents comes out
    "$.05"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    groups = []
    while dollars:
        dollars, group = divmod(dollars, 1000)
        groups.append(f"{group:03d}" if dollars else str(group))
    return f"{sign}${','.join(reversed(groups))}.{rest:02d}"


def floors_negative(cents):
    """negatives: divmod rounds toward minus infinity, so -150 splits into -2 dollars and 50 cents and comes out
    "$-2.50" instead of "-$1.50"."""
    dollars, rest = divmod(cents, 100)
    return f"${dollars:,}.{rest:02d}"


def float_format(cents):
    """negatives: it formats cents / 100 as a float, which puts the minus sign after the dollar sign: "$-1.50"."""
    return f"${cents / 100:,.2f}"


def one_comma(cents):
    """large: it only puts a comma before the last three digits, so a million dollars comes out "$1000,000.00"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    digits = str(dollars)
    if len(digits) > 3:
        digits = digits[:-3] + "," + digits[-3:]
    return f"{sign}${digits}.{rest:02d}"


def comma_in_front(cents):
    """boundary: its comma loop runs down to position 0, so dollars with exactly 3 (or 6) digits get a comma in
    front: 99999 cents comes out "$,999.99"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    digits = str(dollars)
    for i in range(len(digits) - 3, -1, -3):
        digits = digits[:i] + "," + digits[i:]
    return f"{sign}${digits}.{rest:02d}"


if __name__ == "__main__":
    assert format_cents(123456) == "$1,234.56"  # boundary
    assert format_cents(0) == "$0.00"  # zeros
    assert format_cents(5) == "$0.05"  # zeros
    assert format_cents(100000) == "$1,000.00"  # zeros
    assert format_cents(-150) == "-$1.50"  # negatives
    assert format_cents(-5) == "-$0.05"  # negatives
    assert format_cents(99999) == "$999.99"  # boundary
    assert format_cents(100000000) == "$1,000,000.00"  # large
