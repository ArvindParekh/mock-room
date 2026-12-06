r"""Read a binary string with int(s, 2)

id: py-parse-binary
order: 280
minutes: 1
why here: The 2 in `int(s, 2)` is the base.
signals: int\(\w+, ?2\)|int\(s, base\)|, 2 at the end of int

shape: `int` takes an optional second argument, the base. With 2, each character is a bit.

key lines:
- `int(s, 2)`: the string comes first, the base second. `int(s, 16)` reads hex the same way.
- The way back is `bin(n)[2:]`.

mistakes:
- `int(s)` reads s in base 10, so "1011" becomes one thousand and eleven. Pass the base: `int(s, 2)`.
- `int(2, s)` swaps the arguments and raises a TypeError: the string to read goes first.
"""


# --- task ---
def parse_binary(s: str) -> int:
    """The number the binary string s stands for. s is non-empty and holds only "0" and "1" characters.
    Example: parse_binary("1011") == 11."""
    return int(s, 2)


if __name__ == "__main__":
    assert parse_binary("1011") == 11
    assert parse_binary("0") == 0
    assert parse_binary("1") == 1
    assert parse_binary("0001") == 1  # leading zeros are fine
    assert parse_binary("11111111") == 255
    assert parse_binary("1" + "0" * 31) == 2 ** 31
