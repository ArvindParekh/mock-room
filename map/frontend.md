# React and practical front end

**Why this area:** startups with a product front end often have a 45-minute React round, sometimes with a little
Tailwind: "coding front-end behaviors" or "spin up a web app". If you already ship React, the gap isn't knowledge.
It's building something correct, under a clock, while talking. Interviewers weigh component design, state, effects,
loading and error states, and accessibility above visuals.

Practice happens in the Mock Room's front-end round: a live preview and a fake API (`api.get`, `api.post`) with real
latency and a 1-in-10 failure rate, so races and errors actually happen.

---

## `fe-model` React's mental model: UI as a function of state (1.5 h)
**Why it matters:** every React round question is really "where should this state live, and what's derived?" Get
that right and the code writes itself; get it wrong and you fight effects for 45 minutes.
**Learn from** (official docs, in order, about 80 minutes):
1. [Thinking in React](https://react.dev/learn/thinking-in-react)
2. [Choosing the state structure](https://react.dev/learn/choosing-the-state-structure)
3. [You might not need an effect](https://react.dev/learn/you-might-not-need-an-effect)
**The core ideas:**
- The UI is a pure function of state. Rendering is calling that function; you never touch the DOM.
- Keep the *minimum* state. Anything you can compute from props or other state (a filtered list, a count, "is the
  form valid") is computed during render, not stored. Stored derived state goes stale.
- Put state in the closest common parent of everyone who needs it, and pass it down.
- Effects are for syncing with something *outside* React (the network, a timer, the DOM). Transforming data for
  rendering is never an effect.
**Stop here:** at concurrent rendering internals and the fiber architecture. Interviews ask about state and effects,
not the reconciler.
**Prove it:** a Mock Room front-end round with the unit `fe-model`: the interviewer gives you a component that
stores derived state and misuses an effect, you fix it in the editor, and you explain the four ideas when asked.
Correctness and communication 3 or higher.

## `fe-scaffold` Spin up a React app in three minutes (0.5 h)
**Why it matters:** "spin up a web app" means the clock starts before your first component. Minutes lost to setup
are minutes not spent on the behaviors they're scoring.
**Learn from:** [Vite's guide](https://vite.dev/guide/) and [Tailwind's Vite install page](https://tailwindcss.com/docs/installation/using-vite)
(check it once; Tailwind's setup changed in version 4).
**The core ideas:** one memorized path: `npm create vite@latest app -- --template react-ts`, install, add Tailwind
via its Vite plugin, a `src/api.ts` with a typed `fetch` wrapper that checks `res.ok`, and a running dev server.
Know it so well you can talk while doing it. (The Mock Room's editor accepts the same TSX, so practice there
matches the real thing.)
**Stop here:** once it takes under three minutes from an empty folder.
**Prove it:** a timed run, under three minutes, with Tailwind classes visibly working.

## `fe-js` JavaScript underneath: event loop, closures, promises (1.5 h)
**Why it matters:** front-end rounds open with short trivia (closures, promises, `this`), and the event loop
explains every async bug you'll hit in the live round.
**Learn from:** [MDN, the JavaScript execution model](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Execution_model)
and the [Node.js event loop guide](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick).
**The core ideas:**
- One thread runs your code. After each task, every queued microtask runs (promise callbacks), then the browser
  may render, then the next task (a timer, an event).
- So `setTimeout(f, 0)` runs after every pending `.then`, and a long synchronous loop freezes the page.
- A closure is a function plus the variables it captured. Stale closures are why an interval that reads state
  keeps reading the first value; React's functional updates (`setX(x => x + 1)`) fix that.
- `async`/`await` is promises with nicer syntax; an `await` gives the thread back.
**Stop here:** at Node's six libuv phases in detail; know that timers and I/O callbacks are separate queues.
**Prove it:** predict the output of five snippets mixing `setTimeout`, promises and `await`, all correct, then explain
a stale closure in a React interval.

## `fe-async` Fetching data that survives reality: loading, errors, races (2 h)
**Why it matters:** the most common live React task is "fetch something and show it". What separates hire from
no-hire is the parts beyond the happy path: loading and error states, `res.ok`, and stale responses.
**Learn from:** [Synchronizing with effects](https://react.dev/learn/synchronizing-with-effects) (the section on
fetching data: "ignore" flags and cleanup), [You might not need an effect](https://react.dev/learn/you-might-not-need-an-effect).
**The core ideas:**
- Model request state as one value with a status (`idle`, `loading`, `success` with data, `error` with an error),
  not three booleans that can contradict each other.
- `fetch` doesn't reject on a 404 or 500; check `res.ok`.
- Race condition: type "ab", and the response for "a" can arrive *after* the response for "ab". The effect's
  cleanup sets an `ignore` flag (or aborts with `AbortController`) so a stale response never overwrites a fresh one.
- Debounce input so you don't fire a request per keystroke; say why (server load and races).
**Stop here:** at data libraries. You can mention React Query or SWR as what you'd use in production, but write it
by hand in the interview.
**Prove it:** a Mock Room front-end round, "search users as you type" with `api.get('/users?q=')`. It passes with
correctness 3 or higher: loading, error, empty, debounced, and race-safe, said out loud.

## `fe-forms` Forms: controlled inputs, validation, conditional fields (2 h)
**Why it matters:** a multi-step form with validation and fields that appear based on earlier answers is one of
the most common live React tasks, especially at B2B companies whose product is forms and workflows.
**Learn from:** this unit (rules kept as pure functions, a thin UI on top), and
[React's forms docs](https://react.dev/reference/react-dom/components/input#controlling-an-input-with-a-state-variable).
**The core ideas:**
- Controlled inputs: state is the source of truth, and the input shows it.
- Keep the rules out of the component: `visibleFields(values)` and `validate(step, values)` as pure functions you can
  test. The component just calls them.
- Validate on blur and on submit, not on every keystroke. Show errors next to the field, linked with
  `aria-describedby`.
- When a field gets hidden, decide what happens to its value, and say it (usually drop it on submit).
**Stop here:** at form libraries (react-hook-form). Know what they solve, and write it by hand.
**Prove it:** a multi-step form with one conditional field, its rules as pure functions with passing tests, in under
30 minutes, plus a Mock Room front-end round with a form task at Lean hire or better.

## `fe-lists` Lists and tables: filter, sort, paginate (1 h)
**Why it matters:** "show a table of applications with search, a status filter and sorting" is the other most
common live React task.
**Learn from:** [Rendering lists](https://react.dev/learn/rendering-lists) and [useMemo](https://react.dev/reference/react/useMemo).
**The core ideas:**
- The visible list is *derived*: `filter`, then `sort`, then slice for the page, all computed in render from the
  raw data and the controls' state.
- Keys must be stable ids, never array indexes, or rows keep the wrong state when the order changes.
- Reach for `useMemo` only when the computation is expensive, and say that's why.
- Paginate on the server when data is big (`/products?page=n`), and handle the page changing mid-request.
**Stop here:** at virtualization; mention it for 10,000+ rows.
**Prove it:** a Mock Room front-end round with a table task: filter, sort and pagination working, correctness 3 or
higher.

## `fe-a11y` The accessibility interviewers check (1 h)
**Why it matters:** GreatFrontEnd's interview playbook says accessibility is weighed above visuals for component
questions. Basic accessibility is cheap to show and rare among candidates.
**Learn from:** [the ARIA combobox pattern](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/) (for autocomplete),
MDN on labels.
**The core ideas:** real elements first (`button`, `label`, `form`); every input has a label; everything works from
the keyboard (Tab, Enter, Escape, arrow keys in lists); visible focus; errors announced next to their field.
**Stop here:** at full WCAG audits.
**Prove it:** in a Mock Room front-end round, the autocomplete works with the keyboard alone and you mention it
unprompted.

## `fe-timed` Three timed React rounds (2.5 h)
**Why it matters:** the round is 45 minutes. Knowing React and building fast while talking are different skills;
only reps close the gap.
**Learn from:** the Mock Room, front-end round, three different tasks.
**The core ideas:** milestones out loud ("first the happy path, then loading and error, then validation"); test in
the preview after each one; say what you're skipping and why.
**Stop here:** two rounds in a row at Hire.
**Prove it:** exactly that.
