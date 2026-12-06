r"""Shift a letter with ord and chr

id: py-ord-chr
order: 250
minutes: 1.5
why here: `ord["a"]` is a TypeError: ord is a function, called with parentheses.
signals: \bord\(|\bord\[|\bchr\(|ord\(['\"]a

shape: `ord` turns a letter into its number and `chr` turns a number back into a letter. Subtract `ord("a")` to
work in 0 to 25, add k, wrap with `% 26`, then add `ord("a")` back.

key lines:
- `ord(c) - ord("a")` gives a 0, b 1, ... z 25, the same as `c - 'a'` in Java.
- `(... + k) % 26` wraps past z back to a, for any k, even one bigger than 26.

mistakes:
- `ord["a"]` raises a TypeError ("not subscriptable"): square brackets index a list or dict, and ord is a function,
  so call it as `ord("a")`.
- `chr(ord(c) + k)` with no `% 26` runs past z into "{" and other symbols. Shift into 0 to 25, wrap, shift back.
- `(ord(c) + k) % 26` without subtracting `ord("a")` first wraps at the wrong place, because `ord("a")` is 97, not 0.
"""


# --- task ---
def shift_letter(c: str, k: int) -> str:
    """Shift the lowercase letter c forward k places in the alphabet, wrapping from z back to a. k >= 0 and may be
    bigger than 26. Example: shift_letter("y", 3) == "b"."""
    return chr((ord(c) - ord("a") + k) % 26 + ord("a"))


if __name__ == "__main__":
    assert shift_letter("a", 1) == "b"
    assert shift_letter("c", 0) == "c"
    assert shift_letter("y", 3) == "b"  # wraps past z
    assert shift_letter("z", 1) == "a"
    assert shift_letter("a", 52) == "a"  # two full turns
    assert shift_letter("m", 40) == "a"
