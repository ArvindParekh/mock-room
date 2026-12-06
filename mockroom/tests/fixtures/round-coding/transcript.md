# Coding mock, 2026-12-02-154124-coding-acme

- Round: Coding, 30 min planned, 24:00 actual
- Company: acme

## Pad
Problem: Longest run under a limit

A bank customer has a list of card transactions, in order. Each amount is a positive whole number of dollars. Given a spending limit, return the length of the longest run of consecutive transactions whose total is at most the limit. If no run fits, return 0.

Example 1
  amounts = [3, 1, 2, 7, 4, 2, 1, 1, 5], limit = 8
  output: 4
  The run [4, 2, 1, 1] sums to 8.

Example 2
  amounts = [10, 20], limit = 5
  output: 0

Constraints
  0 <= len(amounts) <= 100,000
  1 <= amounts[i] <= 10,000
  0 <= limit <= 1,000,000,000

def longest_run(amounts: list[int], limit: int) -> int:

## Transcript
- [0:00] **(event):** The candidate has joined the call. Begin the interview.
- [0:20] **Interviewer:** Take a minute with the problem, and talk me through your approach.
- [1:35] **Candidate:** Brute force is every start and end, O(n squared). Since amounts are positive I can slide a window and keep its sum.
- [2:20] **Interviewer:** Sounds good. Go ahead and code it.
- [10:10] **(ran code):** 3
- [10:40] **Candidate:** Three, not four. Let me look at the loop again.
- [22:15] **(private note):** 22:15 Level-2 hint: the loop shape (for r over indices, shrink while over the limit).
- [24:00] **Interviewer:** We're at time. Thanks, that's all for today.

## Final code
```python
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
```
