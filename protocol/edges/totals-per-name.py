r"""Totals per name from CSV lines

id: totals-per-name
order: 160
minutes: 3
problem:
kinds: empty, duplicates, spaces, negatives
example: totals(["alice,500", "bob,250"]) == {"alice": 500, "bob": 250}

prompt:
You get the data lines of a CSV export (no header, no blank lines), each "name,amount", where amount is an
integer number of cents. Fields can be padded with spaces, which aren't part of the value. Names are
case-sensitive. Return a dict from each name to the total of its amounts.

    totals(["alice,500", "bob,250"])  -> {"alice": 500, "bob": 250}
"""


# --- reference ---
def totals(lines: list[str]) -> dict[str, int]:
    out = {}
    for line in lines:
        name, amount = line.split(",")
        name = name.strip()
        out[name] = out.get(name, 0) + int(amount)
    return out


# --- mutants ---
def last_amount_wins(lines):
    """duplicates: it assigns each amount instead of adding it, so a name on two lines keeps only its last
    amount."""
    out = {}
    for line in lines:
        name, amount = line.split(",")
        out[name.strip()] = int(amount)
    return out


def strips_the_line(lines):
    """spaces: it strips the whole line but not the fields, so the space in "alice , 500" stays in the name and
    "alice " is a different name from "alice"."""
    out = {}
    for line in lines:
        name, amount = line.strip().split(",")
        out[name] = out.get(name, 0) + int(amount)
    return out


def never_strips(lines):
    """spaces: it never strips the name, so "  alice" and "alice" are different names."""
    out = {}
    for line in lines:
        name, amount = line.split(",")
        out[name] = out.get(name, 0) + int(amount)
    return out


def digits_only(lines):
    """negatives: it skips amounts that aren't all digits as malformed, and "-200".isdigit() is False, so refunds
    vanish."""
    out = {}
    for line in lines:
        name, amount = line.split(",")
        amount = amount.strip()
        if not amount.isdigit():
            continue
        name = name.strip()
        out[name] = out.get(name, 0) + int(amount)
    return out


def sort_and_group(lines):
    """empty: it sorts the rows and starts the first group from rows[0], so no lines at all raises IndexError."""
    rows = sorted((name.strip(), int(amount)) for name, amount in (line.split(",") for line in lines))
    out = {}
    current, total = rows[0][0], 0
    for name, amount in rows:
        if name != current:
            out[current] = total
            current, total = name, 0
        total += amount
    out[current] = total
    return out


if __name__ == "__main__":
    assert totals([]) == {}  # empty
    assert totals(["alice,500", "alice,250"]) == {"alice": 750}  # duplicates
    assert totals(["alice , 500", "  alice,250  "]) == {"alice": 750}  # spaces
    assert totals(["bob,500", "bob,-200"]) == {"bob": 300}  # negatives
    assert totals(["carol,-50"]) == {"carol": -50}  # negatives
