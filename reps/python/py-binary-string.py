r"""A number in binary, zero-padded

id: py-binary-string
order: 270
minutes: 1
why here: bin's "0b" prefix trips people up in bit problems like Reverse Bits; `bin(n)[2:]` drops it and
`.zfill(width)` pads.
signals: \bbin\(|zfill|binary (string|representation)|0b prefix|'0b'

shape: `bin(n)` gives a string like "0b101". Slice off the first two characters, then pad on the left with zeros.

key lines:
- `bin(n)[2:]`: the slice starts at index 2, so it skips the "0" and "b".
- `.zfill(width)` adds zeros on the left until the string is width long. A string already that long is unchanged.

mistakes:
- `bin(n).zfill(width)` keeps the prefix, and zfill pads in front of it: bin(5).zfill(8) is "0000b101". Slice first.
- `.rjust(width)` pads with spaces, not zeros. Use `.zfill(width)`, or `.rjust(width, "0")`.
"""


# --- task ---
def binary_padded(n: int, width: int) -> str:
    """n written in binary with no "0b" prefix, padded on the left with zeros to exactly width characters.
    0 <= n < 2 ** width. Example: binary_padded(5, 8) == "00000101"."""
    return bin(n)[2:].zfill(width)


if __name__ == "__main__":
    assert binary_padded(5, 8) == "00000101"
    assert binary_padded(0, 4) == "0000"
    assert binary_padded(1, 1) == "1"
    assert binary_padded(15, 4) == "1111"  # already full width: no padding
    assert binary_padded(6, 3) == "110"
    assert binary_padded(2 ** 31, 32) == "1" + "0" * 31  # 32 bits, as in Reverse Bits
