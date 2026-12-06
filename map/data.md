# Data modeling and databases

**Why this area:** startup coding rounds often end with a follow-up like "how would you design and manage a
database of customers?", and B2B startups mostly build multi-tenant software on PostgreSQL. Databases are also where
your résumé deep dives go ("why that index?", "what if two writes collide?"), and the foundation of every system
design round later. Hello Interview: "most of the time, the right answer is a relational database."

Hands-on: with `psql`, `sqlite3` or Docker installed, `docker run --rm -e POSTGRES_PASSWORD=x -p 5432:5432 postgres:17`
gives you a real Postgres for the isolation experiments.

---

## `db-model` Relational modeling from access patterns (2.5 h)
**Why it matters:** this *is* the "design a database" follow-up. Interviewers want a schema that falls out of the requirements,
with keys and constraints, not a list of tables.
**Learn from:**
- [Hello Interview, data modeling](https://www.hellointerview.com/learn/system-design/core-concepts/data-modeling),
  40 minutes.
- *Designing Data-Intensive Applications*, 2nd edition, ch 3 (data models: relational vs document, normalization,
  many-to-many), 90 minutes.
**The core ideas:**
- Start from the *queries*: list the screens and API calls first, then design tables that answer them.
- Entities become tables, and every table gets a system-generated primary key (never an email: emails change).
- One-to-many is a foreign key on the "many" side. Many-to-many is a join table. Enforce both with constraints
  (`FOREIGN KEY`, `NOT NULL`, `UNIQUE`, `CHECK`), so bad data can't exist.
- Normalize first (each fact stored once, so updates can't disagree). Denormalize only for a named query you can
  point to, and say what it costs (writes in two places).
**Stop here:** at normal-form theory beyond third normal form. Nobody asks for BCNF by name.
**Prove it:** a Mock Room system design round with topic "the database for a SaaS that manages its business
customers' insurance applications". In the first 10 minutes: entities, tables with keys and constraints, and
relationships, all justified by queries.

## `db-index` Indexes: why B+trees, which columns, when they hurt (2 h)
**Why it matters:** "which indexes would you add?" follows every schema, and the answer must be tied to queries.
**Learn from:**
- [Use The Index, Luke](https://use-the-index-luke.com/), chapters 1 and 2 (anatomy of an index; the where
  clause), 60 minutes.
- [CMU 15-445 Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html), lecture #08 ("Indexes & Filters
  I", which covers B+trees), if you want the structure from the source.
**The core ideas:**
- A B+tree keeps keys sorted in wide, shallow pages, so a lookup touches about 3 or 4 pages even for millions of
  rows, and range scans read neighbors. That's why databases use B+trees, not hash tables: ranges and ordering.
- A composite index `(org_id, status, updated_at)` is sorted by `org_id` first, then status within it, and so on.
  It serves queries that filter on a *prefix* of its columns. Order the columns to match the query.
- `LIKE '%term'` can't use a B+tree (there's no sorted prefix), and neither can `WHERE lower(email) = ...` on a plain
  index. The follow-up answers: an [expression index](https://www.postgresql.org/docs/current/indexes-expressional.html)
  (`CREATE INDEX ON users (lower(email))`), and a [trigram index](https://www.postgresql.org/docs/current/pgtrgm.html)
  for substring search.
- Indexes cost writes and space. Every insert updates every index. Add the ones a real query needs.
**Stop here:** at the storage engine's page layout and LSM-tree internals. Knowing that write-heavy stores use LSM
trees is enough.
**Prove it:** for three queries you name on your `db-model` schema, write the index and explain why each column is in
that position. Then in Postgres, fill the table with about 100,000 rows (`INSERT ... SELECT ... FROM
generate_series(1, 100000)`), run `ANALYZE`, and read `EXPLAIN ANALYZE` out loud before and after adding the index.
(On a tiny table the planner scans everything whatever the index, so the experiment needs the rows.)

## `db-txn` Transactions and isolation: what goes wrong concurrently (2 h)
**Why it matters:** "money or an approval can't half-happen" is the question behind every fintech and regulated
design. It's also the concurrency question for any résumé project with a database.
**Learn from:**
- DDIA 2nd edition, ch 8 (transactions), the sections on ACID, weak isolation levels, lost updates and write skew,
  90 minutes.
- [PostgreSQL docs, transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), 20 minutes.
**The core ideas:**
- A transaction makes a group of writes all-or-nothing (atomicity) and hides half-done work from others
  (isolation).
- Isolation levels trade safety for speed. Postgres defaults to Read Committed, which still allows a **lost
  update**: two transactions read a balance of 100, both write their version, and one write vanishes.
- Fixes: do the math in the database (`UPDATE ... SET x = x - 10`), lock the row (`SELECT ... FOR UPDATE`), or use
  a stricter level (Repeatable Read, Serializable) and retry on conflict.
- Say when you need a transaction: whenever two writes must agree (a policy change and its audit-log row).
**Stop here:** at MVCC internals and two-phase locking theory. Know that Postgres uses MVCC (readers don't block
writers).
**Prove it:** reproduce a lost update with two `psql` sessions in Docker, then fix it with `FOR UPDATE`, and
explain both in two minutes.

## `db-saas` Multi-tenant SaaS schemas: tenancy, audit, soft delete, history (1 h)
**Why it matters:** most B2B startups are this domain. A schema that shows you understand B2B SaaS on regulated
data stands out from a textbook answer.
**Learn from:** this unit and the
[PostgreSQL row-level security docs](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) (skim).
**The core ideas:**
- Tenancy: an `organization_id` on every row, and every index leads with it. Optional: row-level security, so one
  tenant can't read another's data even if a query forgets the filter.
- Audit: an append-only audit table (who, what, when, before and after). Compliance means you can answer "who
  changed this?"
- Status plus history: a `status` column for fast filters, and a status-history table for "when did it move?"
- Soft delete (`deleted_at`) versus retention rules: what must you keep, and what must you erase?
- Variable fields (each regulator wants different questions): a JSONB column, with the trade-off said out loud
  (flexible, but weaker constraints and indexing).
**Stop here:** at sharding strategies for multi-tenant systems; say "shard by organization" if asked about scale.
**Prove it:** draw the full multi-tenant schema in five minutes in the Mock Room design round (topic `db-saas`),
covering tenancy, audit and one JSONB trade-off, at Lean hire or better.

## `db-sql` SQL you write live: joins, grouping, window functions (1 h)
**Why it matters:** a database follow-up can turn into "write the query for that screen". It's a lower chance than
the schema itself, so this unit comes second.
**Learn from:** [PostgreSQL tutorial, joins and aggregates](https://www.postgresql.org/docs/current/tutorial-join.html)
and [window functions](https://www.postgresql.org/docs/current/tutorial-window.html).
**The core ideas:** inner versus left join (which rows survive); `GROUP BY` with `HAVING` (filter after grouping);
a window function (`ROW_NUMBER() OVER (PARTITION BY org_id ORDER BY updated_at DESC)`) for "latest per group";
keyset pagination (`WHERE (updated_at, id) < (...)`) instead of `OFFSET` for big tables.
**Stop here:** at query-planner internals.
**Prove it:** write three queries against your `db-model` schema (latest status per application, count per status per
organization, page 2 of a sorted list) and run them in Postgres.
