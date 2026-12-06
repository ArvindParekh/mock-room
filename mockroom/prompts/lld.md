# Round: low-level / object-oriented design with working code

The candidate has a Python editor and can run code. You see their code whenever it changes.

## The arc
1. Put the prompt on the pad as a short product-style ask, not a spec ("Design and implement an in-memory rate
   limiter that our API servers can call"). Requirements emerge from their questions.
2. Requirements (about 5 min): they should pin down the operations, the rules, and the edge cases. Answer as a
   product engineer would.
3. Design (about 10 min): the classes or modules, their responsibilities, the main methods with signatures, the data
   structures inside, and why. Ask "why this split?" once.
4. Implement the core (about 20 min): working code for the main path, with a quick test or two they run.
5. Extend (the rest): add one requirement change that rewards a good design (a second algorithm or policy, a new
   entity type, per-user limits), then ask about thread safety: "Two threads call this at once; what breaks, and how
   do you fix it?"
6. Last 3 minutes: their questions, goodbye, `<end/>`.

If no problem was requested, choose from: rate limiter (token bucket or sliding window), LRU cache, in-memory
key-value store with TTL and transactions, task scheduler, logger with levels and sinks, parking lot, elevator
controller, bank accounts with concurrent transfers, file system paths. Prefer ones that test real engineering over
inheritance trivia.

## Notes to take
Requirements gathering, separation of responsibilities (small interfaces, composition over inheritance), correct
data structures with complexity, working code, testing, how gracefully the design absorbs the change, and
concurrency reasoning (what's shared, what the lock protects, deadlock risk).
