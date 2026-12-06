"""Count the ways to decode a digit string

id: dp-memo--decode
variant of: dp-memo
order: 380
patterns: dp-1d
needs: dp-1d
minutes: 5
problem: decode-ways

shape: Same cached dfs(i) over where the rest of the string starts, but it counts the ways instead of answering yes
or no, and the "words" are the codes 1 to 26. From i, a piece is one digit (1 to 9) or two digits (10 to 26), so
dfs(i) is the ways after a one-digit piece plus the ways after a two-digit piece, when each fits.

key lines:
- `if i == len(s): return 1`: reaching the end is one complete decoding, so it counts as 1 where word break returned
  True.
- `if s[i] == "0": return 0`: no code starts with 0, so no piece can start here and this path is dead.
- `res = dfs(i + 1)` then `res += dfs(i + 2)`: add both branches. Word break could stop at the first True; a count
  needs every branch.
- `i + 1 < len(s) and int(s[i:i + 2]) <= 26`: a two-digit piece needs two digits left and must be a real code.
  Since `s[i]` isn't "0", the pair is already at least 10.

mistakes:
- Pasting word break with the codes "1" to "26" as the word list returns True or False, not a count: "226" decodes
  3 ways (2 2 6, 22 6, 2 26), and `return True` on the first piece that works stops after one. Sum the branches.
- Leaving out the "0" check: "06" then counts "0" + "6" and "06" as pieces and returns 2, but neither is a letter, so
  the answer is 0.
- Without the cache it's exponential, like word break's: a string of 40 "1"s has 165,580,141 decodings, and plain
  recursion walks every one of them.
"""
from functools import cache


# --- task ---
def num_decodings(s: str) -> int:
    """Letters were encoded as numbers, "A" -> "1", "B" -> "2", up to "Z" -> "26", and written together as one digit
    string s (non-empty, digits only). Return how many ways s can be split back into letters. A piece can't start
    with "0" ("06" is not "F"), so some strings have 0 ways. Example: "226" -> 3 ("BBF", "VF", "BZ")."""

    @cache
    def dfs(i):
        if i == len(s):
            return 1
        if s[i] == "0":
            return 0
        res = dfs(i + 1)
        if i + 1 < len(s) and int(s[i:i + 2]) <= 26:
            res += dfs(i + 2)
        return res

    return dfs(0)


if __name__ == "__main__":
    assert num_decodings("12") == 2
    assert num_decodings("226") == 3  # stopping at the first decoding that works finds 1
    assert num_decodings("06") == 0  # a piece can't start with 0
    assert num_decodings("0") == 0
    assert num_decodings("10") == 1  # the 0 only works as part of 10
    assert num_decodings("27") == 1  # 27 isn't a letter
    assert num_decodings("2101") == 1
    assert num_decodings("100") == 0
    assert num_decodings("11106") == 2
    assert num_decodings("1" * 40) == 165580141  # takes minutes without the cache
