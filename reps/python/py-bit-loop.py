r"""Count the 1 bits with & and >>

id: py-bit-loop
order: 290
minutes: 1.5
why here: `n % 2` (or `n & 1`) reads the last bit and `n >> 1` drops it: the loop behind every bit-counting problem.
signals: n\s*&\s*1|>>=?\s*1|lowest bit|shift (it )?right

shape: `n & 1` reads the last bit (1 if n is odd) and `n >>= 1` drops it. Add up the last bits until n is 0.

key lines:
- `res += n & 1` adds 1 only when the last bit is 1. It's the same as `n % 2`.
- `n >>= 1` shifts every bit one place right, so the old last bit falls off. It's the same as `n //= 2`.

mistakes:
- `res += 1` on every pass counts all the bits, not the 1 bits: 8 is 1000, which has one 1, not four.
- `n >> 1` on its own line computes the shifted number and throws it away, so n never changes and the loop never
  ends. Write `n >>= 1`.
"""


# --- task ---
def count_ones(n: int) -> int:
    """How many 1 bits n has in binary. n >= 0. Use a loop over the bits, not bin().
    Example: count_ones(11) == 3, since 11 is 1011."""
    res = 0
    while n:
        res += n & 1
        n >>= 1
    return res


if __name__ == "__main__":
    assert count_ones(11) == 3
    assert count_ones(0) == 0
    assert count_ones(1) == 1
    assert count_ones(8) == 1  # 1000: one 1 among four bits
    assert count_ones(255) == 8
    assert count_ones(2 ** 31 - 1) == 31
