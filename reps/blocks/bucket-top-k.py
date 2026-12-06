"""Top k by frequency, with buckets

id: bucket-top-k
order: 30
patterns: counting, top-k
needs: group-anagrams
minutes: 4
problem: top-k-frequent-elements

shape: Count each value, then put each value in a bucket numbered by its count. No count can be bigger than
len(nums), so there are only len(nums) + 1 buckets. Read them from the highest count down until you have k values.

key lines:
- `count[n] = 1 + count.get(n, 0)` counts each value, starting from 0 the first time.
- `freq = [[] for i in range(len(nums) + 1)]` makes a separate empty list per count, from 0 up to len(nums).
- `for i in range(len(freq) - 1, 0, -1):` walks the buckets from the biggest count down, and the function returns
  as soon as `len(res) == k`.

mistakes:
- You don't need a heap. Because a count is at most len(nums), the buckets sort the values by count in O(n); a heap
  gives O(n log k).
- If you do use heapq, its functions take the list every time: `heapq.heappop(heap)`. `heapq.heappop()` with no
  argument is a TypeError.
- `[[]] * (len(nums) + 1)` puts the same list in every slot, so appending to one bucket appends to all of them. Build
  the buckets with `[[] for i in range(len(nums) + 1)]`.
- Sizing `freq` with `len(nums)` leaves out the top bucket: when one value fills the whole list, `freq[len(nums)]`
  is an IndexError.
"""


# --- task ---
def top_k_frequent(nums: list[int], k: int) -> list[int]:
    """Return the k values that appear most often in nums, in any order. nums is non-empty, 1 <= k <= the number of
    distinct values, and the answer is unique (no tie at the cut-off). Aim for O(n).
    Example: [1, 1, 1, 2, 2, 3], k = 2 -> [1, 2]."""
    count = {}
    freq = [[] for i in range(len(nums) + 1)]  # freq[c] = the values that appear exactly c times

    for n in nums:
        count[n] = 1 + count.get(n, 0)
    for n, c in count.items():
        freq[c].append(n)

    res = []
    for i in range(len(freq) - 1, 0, -1):
        for n in freq[i]:
            res.append(n)
            if len(res) == k:
                return res


if __name__ == "__main__":
    assert sorted(top_k_frequent([1, 1, 1, 2, 2, 3], 2)) == [1, 2]
    assert top_k_frequent([1], 1) == [1]
    assert top_k_frequent([5, 5, 5], 1) == [5]  # the count equals len(nums)
    assert top_k_frequent([1, 2, 2, 3, 3, 3], 1) == [3]  # the most frequent value comes last
    assert sorted(top_k_frequent([4, 1, -1, 2, -1, 2, 3], 2)) == [-1, 2]
    assert sorted(top_k_frequent([1, 2, 3], 3)) == [1, 2, 3]
    assert top_k_frequent([3, 0, 1, 0], 1) == [0]
    assert sorted(top_k_frequent([7, 7, 8, 9, 9, 9, 8, 7, 7], 2)) == [7, 9]
