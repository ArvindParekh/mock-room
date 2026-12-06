# CS fundamentals

**Why this area, honestly:** standalone quiz rounds are rare for new grads. Meta, Google and Amazon new-grad loops
are almost all coding plus behavioral. Where fundamentals decide outcomes is *inside* other rounds: résumé deep
dives ("why a queue there?"), design follow-ups, concurrency follow-ups in LLD, front-end trivia. Bloomberg,
Microsoft and trading firms ask them directly. So these units are aimed at those moments, and they stop at the depth
a sharp follow-up reaches.

The database fundamentals (indexes, transactions) live in `data.md`, and the JavaScript event loop in `frontend.md`
(`fe-js`), because practical rounds need those first.

---

## `fun-concurrency` Concurrency: threads, races, locks, condition variables, deadlock (5 h)
**Why it matters:** the most-asked fundamentals topic (Bloomberg, Microsoft, AI labs' concurrent coding), the LLD
follow-up, and a topic where a side project (Raft, a Go service) lets you stand out.
**Learn from:** [OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/), free: ch 26 (concurrency and threads), 27 (the
thread API), 28 (locks), 30 (condition variables), 31 (semaphores), 32 (concurrency bugs, including deadlock).
About 3 hours of reading, then 2 hours of code.
**The core ideas:**
- Processes have separate memory; threads share it. Sharing is the whole benefit and the whole danger.
- A race: `count += 1` is a load, an add and a store, and two threads can interleave them and lose an update. The
  fix makes the read-modify-write one indivisible step (a lock, or an atomic operation).
- A lock protects an *invariant*, not a variable. Hold it for the whole check-then-act.
- A condition variable lets a thread sleep until some state changes ("queue not empty"). Always wait in a `while`
  loop, because wakeups can be spurious or stolen.
- Deadlock needs four conditions at once: mutual exclusion, hold-and-wait, no preemption, circular wait. Break one,
  most simply circular wait, by always taking locks in a global order.
**Stop here:** at lock-free algorithms and memory-model fences. Know the term "happens-before", and that Go's race
detector (`-race`) finds data races.
**Prove it:** a bounded blocking queue in Python (`threading.Condition`) and in Go (with channels, and again with a
mutex plus `sync.Cond`), both tested with many producers and consumers. Then a Mock Room fundamentals round with
topic `fun-concurrency`, solid on every topic.

## `fun-url` What happens when you type a URL (3 h)
**Why it matters:** a classic opener for networking questions, reported in Amazon and other new-grad loops, and the
backbone of every web-related follow-up.
**Learn from:** [High Performance Browser Networking](https://hpbn.co/) (free), ch 1 to 4 (latency, TCP, UDP, TLS)
and ch 9 to 12 (HTTP's history, web performance, HTTP/1.x, HTTP/2). The book predates HTTP/3, so add MDN's short
[QUIC](https://developer.mozilla.org/en-US/docs/Glossary/QUIC) and [HTTP/3](https://developer.mozilla.org/en-US/docs/Glossary/HTTP_3)
entries.
**The core ideas:** the layers in order, each in one or two sentences: DNS lookup (cache, recursive resolver); TCP
handshake (one round trip); TLS handshake (certificates prove identity, then a shared key is agreed); the HTTP
request and response; the browser parses HTML, fetches more resources and renders. Then latency: every round trip
costs real time, which is why connection reuse, HTTP/2 multiplexing and CDNs exist. TCP versus UDP: reliability and
ordering versus speed; head-of-line blocking and why HTTP/3 runs over QUIC on UDP.
**Stop here:** at congestion-control algorithms and the TLS key exchange math.
**Prove it:** a three-minute layered answer in a Mock Room fundamentals round with topic `fun-url`, then two levels
deeper on whichever layer the interviewer picks.

## `fun-http` HTTP semantics: methods, status codes, idempotency, caching, CORS (1.5 h)
**Why it matters:** API design in every design round, and debugging in practical rounds. Idempotency matters in
payments and fintech.
**Learn from:** [MDN, HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP) (overview, methods, status codes,
caching, CORS).
**The core ideas:** GET is safe; PUT and DELETE are idempotent (repeating them changes nothing more); POST isn't, so
retried payments need an idempotency key. Status code classes: 2xx success, 3xx redirect, 4xx your request is wrong,
5xx the server failed. Caching: `Cache-Control` max-age, ETags. CORS: the *browser* blocks cross-origin reads unless
the server allows them; it's not a server-side security wall.
**Stop here:** at the full header list.
**Prove it:** a Mock Room fundamentals round with topic `fun-http`, solid on idempotency and CORS.

## `fun-runtime` Memory and runtimes: stack, heap, GC, the GIL, goroutines (1.5 h)
**Why it matters:** follow-ups on the languages on your résumé, for example Python (a common interview language)
and Go.
**Learn from:** the [Go GC guide](https://go.dev/doc/gc-guide) (first sections); Python's docs on the GIL and
free-threading in 3.14 (PEP 779 made the free-threaded build supported, still optional).
**The core ideas:** the stack holds call frames and is freed automatically; the heap holds anything that outlives a
call. Python frees objects by reference counting plus a cycle collector, and its GIL lets one thread run Python
bytecode at a time, so threads help with I/O, not CPU (use processes, or the free-threaded build). Go uses a
concurrent mark-and-sweep GC. Goroutines are cheap for two reasons: each starts with a small stack (a few KB) that
grows as needed, and the runtime schedules many of them onto a few OS threads in user space (M:N), so switching
between them doesn't need the kernel.
**Stop here:** at GC tuning.
**Prove it:** a Mock Room fundamentals round with topic `fun-runtime`, solid on the GIL and goroutines.

## `fun-vm` Virtual memory and paging (2 h)
**Why it matters:** only for systems-heavy or trading roles. Skip it unless one of your loops is one.
**Learn from:** OSTEP ch 13 (address spaces), 18 (paging), 19 (TLBs).
**The core ideas:** every process sees its own address space; page tables map virtual pages to physical frames;
the TLB caches those mappings, which is why locality matters.
**Stop here:** at multi-level page table details.
**Prove it:** explain a page fault and a TLB miss cold.
