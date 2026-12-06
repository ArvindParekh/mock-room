# Low-level design

**Why this area:** the CodeSignal Industry Coding Assessment (one project, four levels, 90 minutes) is the most
likely design-style test at mid-size companies. eBay, Meta, Trade Desk and Coinbase OAs in 2025 used an in-memory
database and a banking system. Amazon SDE I has an object-oriented design round, Uber's new-grad loop has
runnable-code LLD, and Bloomberg puts an OOP question inside coding.

US interviews want real code: classes, signatures and working core logic. Pattern names matter less than fit.

---

## `lld-principles` Design principles and the four patterns that come up (1.5 h)
**Why it matters:** the design part of the score is "is this easy to change?", which comes down to a few
principles, not 23 patterns.
**Learn from:** Hello Interview LLD:
- [design principles](https://www.hellointerview.com/learn/low-level-design/in-a-hurry/design-principles)
- [OOP concepts](https://www.hellointerview.com/learn/low-level-design/in-a-hurry/oop-concepts)
- [patterns](https://www.hellointerview.com/learn/low-level-design/in-a-hurry/patterns)
**The core ideas:**
- One reason to change per class. Small interfaces. Composition over inheritance (has-a beats is-a when behavior
  varies).
- The four that come up: **Strategy** (swap an algorithm: token bucket versus sliding window), **Observer** (notify
  subscribers), **State** (an elevator or an order whose behavior depends on its state), **Factory** (create the
  right subtype from input).
- Forcing a pattern where it doesn't fit reads as over-engineering. Start simple; add the abstraction when the
  requirement change arrives.
**Stop here:** at the remaining Gang of Four patterns and SOLID as a checklist.
**Prove it:** for each of the four patterns, name a problem it fits and one where it would be over-engineering.

## `lld-ica` CodeSignal-style progressive builds (4 h)
**Why it matters:** this is the format itself. Level 4 requires refactoring earlier levels, so a messy level 1
costs you later.
**Learn from:** two practice builds, each in four levels with tests per level: an in-memory database (set, get,
delete; then filtered scans; then TTLs; then backups and restores) and a banking system (accounts and transfers,
top spenders, payments with delayed cashback, merges with balance history). Rules: [CodeSignal ICA](https://support.codesignal.com/hc/en-us/articles/19116922232983-What-are-the-Industry-Coding-Assessment-ICA-rules).
**The core ideas:** keep the data model clean at level 1 (one class owning the state, small methods); read all
the levels' public interface first if it's visible; pass each level's tests before the next; refactor when a
level demands it, not before.
**Stop here:** at levels 1 to 3 inside 90 minutes. Level 4 is a bonus; CodeSignal says you're not expected to
finish everything.
**Prove it:** both builds, levels 1 to 3, inside 90 minutes each, tests passing.

## `lld-classics` LRU cache, rate limiter, parking lot from a blank file (3 h)
**Why it matters:** the most asked LLD problems at US companies.
**Learn from:** [LRU Cache](https://neetcode.io/problems/lru-cache/question), a token-bucket rate limiter you write
and test yourself, and [awesome-low-level-design](https://github.com/ashishps1/awesome-low-level-design) for the
parking lot (as a problem list; check its designs against the principles).
**The core ideas:** LRU is a hash map to nodes plus a doubly linked list ordered by recency, so get and put are both
O(1). The token bucket stores a token count and the last refill time, refilling lazily on each call. The parking
lot is about entities and responsibilities (lot, level, spot, vehicle, ticket), and the follow-up is always "add a
new vehicle type" or "add pricing".
**Stop here:** at the elevator and file system. Do those only if a loop asks for LLD.
**Prove it:** a Mock Room LLD round at Hire on one of the three, and each one rebuilt from a blank file in 30
minutes (45 the first time is fine). The blocking queue is in `lld-concurrency`.

## `lld-concurrency` Thread-safe designs (1.5 h)
**Why it matters:** "two threads call this at once; what breaks?" is the standard LLD follow-up, and any concurrent
code you've written (Go, a Raft lab) gives you a head start.
**Learn from:** [Hello Interview, LLD concurrency intro](https://www.hellointerview.com/learn/low-level-design/concurrency/intro),
and `fun-concurrency` first (its blocking queue is this unit's drill).
**The core ideas:** find the shared state; protect each invariant with one lock held for the whole check-then-act;
condition variables to wait for a state change instead of spinning; show where you lock rather than hiding behind
a concurrent container.
**Stop here:** at lock-free data structures.
**Prove it:** a bounded blocking queue passes a many-producers, many-consumers test, and the concurrency follow-up in a Mock Room LLD round scores 3 or
higher.
