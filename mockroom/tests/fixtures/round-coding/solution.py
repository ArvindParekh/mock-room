# Ctrl+Shift+Enter runs this file.
def longest_run(amounts: list[int], limit: int) -> int:
    best = 0
    total = 0
    left = 0
    for right in range(len(amounts)):
        total += amounts[right]
        while total > limit:
            total -= amounts[left]
            left += 1
        best = max(best, right - left)
    return best


print(longest_run([3, 1, 2, 7, 4, 2, 1, 1, 5], 8))
