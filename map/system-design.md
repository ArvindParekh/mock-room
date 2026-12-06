# System design

**Why this area, and why later:** Hello Interview: entry-level loops "usually" have no system design round. Meta E3
and Google L3 don't. But Microsoft, Uber, Databricks, Bloomberg and many startups give new grads a simplified
version. So this area comes after coding and the practical rounds, and before your first loop that has a design
round. One exception: data modeling (`data.md`) comes first, because startup coding rounds ask it as a follow-up.

**The new-grad bar:** a working design you can walk end to end, sensible data and API choices, one bottleneck
found and fixed when the interviewer pushes. "Junior candidates can expect the interviewer to point out weaknesses.
Senior candidates should lead" (Hello Interview).

Hello Interview's pages are the spine (free unless marked premium); base
`https://www.hellointerview.com/learn/system-design/`.

---

## `sd-framework` The delivery framework (1 h)
**Why it matters:** without a structure, 45 minutes disappears into the first box. The framework is also what the
interviewer checks you against.
**Learn from:** [in a hurry: delivery](https://www.hellointerview.com/learn/system-design/in-a-hurry/delivery) and
[how to prepare](https://www.hellointerview.com/learn/system-design/in-a-hurry/how-to-prepare).
**The core ideas:** requirements (about 5 minutes: functional, then non-functional with numbers), core entities
(about 2), API (about 5), high-level design (10 to 15, one requirement at a time), deep dives (about 10). Skip
capacity math unless it changes a decision. Take the current user from the auth token, never from the request body.
**Stop here:** at the framework. Everything else in this area hangs on it.
**Prove it:** run a Mock Room design round (Bitly) and hit every phase in order, on time.

## `sd-network` Networking and API design for design rounds (1.5 h)
**Why it matters:** every design starts with "the client calls the API", and how you shape that API is scored.
**Learn from:** `core-concepts/networking-essentials` and `core-concepts/api-design`.
**The core ideas:** REST resources and verbs; pagination (cursor beats offset); idempotency keys for writes that
might be retried; when to push instead of poll (WebSockets, server-sent events); what a load balancer does (spreads
requests, health checks), and that the servers behind it must be stateless.
**Stop here:** at protocol internals; those are `fun-url` and `fun-http`.
**Prove it:** design the API for a Mock Room design round with no correction from the interviewer.

## `sd-scale` The scaling toolbox: cache, queue, shard, replicate (3 h)
**Why it matters:** deep dives are always one of these, and each has a trade-off you must say out loud.
**Learn from:** `core-concepts/caching`, `sharding`, `consistent-hashing`, `cap-theorem`, plus the data-modeling
units you already did.
**The core ideas:**
- **Cache:** serve hot reads from memory. The hard part is invalidation: a TTL, or delete on write, and what stale
  data costs in this product.
- **Queue:** do slow work later and absorb bursts. The cost is that the work is now asynchronous, and failures must
  be retried, so the work must be idempotent.
- **Replicate:** read replicas scale reads and survive failures; replicas lag, so a user may not see their own
  write without care.
- **Shard:** split data by a key when one machine can't hold it or keep up; the key decides your hot spots.
  Consistent hashing moves only a small fraction of keys when machines are added.
- **CAP:** when the network splits, choose to stay available (and possibly stale) or consistent (and possibly
  refusing). Say which one the product needs.
**Stop here:** at consensus algorithms and DDIA ch 6, 7 and 10. Those connect to Raft if you've built it, but new-grad
rounds don't go there.
**Prove it:** in a Mock Room design round, handle the interviewer's push on one bottleneck with a fix and its
trade-off.

## `sd-tech` One of each: Postgres, Redis, Kafka, a load balancer (1.5 h)
**Why it matters:** naming a real technology with a reason sounds like experience. Postgres, Redis, a queue and a
load balancer cover most new-grad designs.
**Learn from:** `deep-dives/redis`, `deep-dives/kafka`, `deep-dives/api-gateway` (free); Postgres from `data.md`.
**The core ideas:** for each one, what it's for, one limit, and when you'd pick something else.
**Stop here:** at operational detail (configs, tuning).
**Prove it:** justify each technology you name in a Mock Room design round in one sentence.

## `sd-core3` First three problems: Bitly, rate limiter, Ticketmaster (4.5 h)
**Why it matters:** these three cover read-heavy systems, a shared counter under load, and contention over a
scarce resource (the "money must not disappear" reasoning fintech asks for). Microsoft new-grad reports include the
rate limiter.
**Learn from:** `problem-breakdowns/bitly`, `problem-breakdowns/distributed-rate-limiter`,
`problem-breakdowns/ticketmaster`. Attempt each yourself in the Mock Room first, then read the breakdown and compare.
**The core ideas:** the breakdowns' own "what's expected at each level" sections; grade yourself against the
mid-level bullets.
**Stop here:** at the senior bullets.
**Prove it:** one Mock Room design round on an unseen problem at Hire.

## `sd-next3` Next three: Dropbox, WhatsApp, news feed (4.5 h)
**Why it matters:** large files, real-time messaging and fan-out. Microsoft new-grad reports include file sync and
"design WhatsApp".
**Learn from:** `problem-breakdowns/dropbox`, `problem-breakdowns/whatsapp`, `problem-breakdowns/fb-news-feed`,
attempted first.
**The core ideas:** presigned URLs keep big files off your servers; WebSockets plus a lookup of which server holds
each user's connection; fan-out on write versus on read.
**Stop here:** at ad-click aggregation, top-k, web crawler and Uber; those are too senior for new-grad rounds.
**Prove it:** two Mock Room design rounds on unseen problems at Hire.
