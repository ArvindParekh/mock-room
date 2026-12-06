"""Sort characters by count, with buckets

id: bucket-top-k--sort-chars
variant of: bucket-top-k
order: 30
patterns: counting, top-k
needs: group-anagrams
minutes: 4
problem: sort-characters-by-frequency

shape: Same counts and the same buckets numbered by count, but you read every bucket and write each character out
as many times as it appears. There's no k and no early return: the answer is the whole string, rebuilt from the
highest count down.

key lines:
- `res.append(c * i)`: every character in bucket i appears i times, so `c * i` writes all its copies ("e" * 2 is
  "ee").
- `for i in range(len(freq) - 1, 0, -1):` reads all the buckets, highest count first, and nothing stops early.
- `return "".join(res)` builds the string once at the end, because a str can't be appended to.

mistakes:
- Pasting the top-k walk appends each character once: "tree" comes out "etr", one "e" short.
- Returning `res`, the list of pieces, instead of `"".join(res)`: the answer is a string.
- `[[]] * (len(s) + 1)` puts the same list in every slot, so every character lands in every bucket. Build the
  buckets with `[[] for i in range(len(s) + 1)]`.
"""


# --- task ---
def frequency_sort(s: str) -> str:
    """Rearrange the characters of s so the most frequent come first, with all copies of a character side by side,
    and return the result. Characters with equal counts may come in either order. s is non-empty and may hold any
    characters; "A" and "a" are different. Example: "tree" -> "eert" (or "eetr")."""
    count = {}
    freq = [[] for i in range(len(s) + 1)]  # freq[n] = the characters that appear exactly n times

    for c in s:
        count[c] = 1 + count.get(c, 0)
    for c, n in count.items():
        freq[n].append(c)

    res = []
    for i in range(len(freq) - 1, 0, -1):
        for c in freq[i]:
            res.append(c * i)
    return "".join(res)


if __name__ == "__main__":
    assert frequency_sort("tree") in ("eert", "eetr")
    assert frequency_sort("cccaaa") in ("cccaaa", "aaaccc")
    assert frequency_sort("Aabb") in ("bbAa", "bbaA")  # "A" and "a" are different characters
    assert frequency_sort("a") == "a"
    assert frequency_sort("zzzz") == "zzzz"  # the count equals len(s)
    assert frequency_sort("abbccc") == "cccbba"
    assert frequency_sort("  !!!") == "!!!  "  # spaces count like any character
    assert frequency_sort("mississippi") in ("iiiissssppm", "ssssiiiippm")
