# The map

This answers the three questions that cost you the most time: **what do I learn next, is this thing worth my
time, and when am I done with it?** Every unit says why it matters (with evidence and which of your loops uses it),
exactly where to learn it, where to stop, and how you prove you know it.

## How it's built
- **Areas**, weighted by what new-grad and early-career loops actually test:
  - coding patterns (`dsa.md`)
  - behavioral (`behavioral.md`)
  - React and practical front end (`frontend.md`)
  - data modeling and databases (`data.md`)
  - system design (`system-design.md`)
  - low-level design (`lld.md`)
  - CS fundamentals (`fundamentals.md`)
  - your résumé (`resume.md`)
  - practical rounds (`practical.md`)
- **Units**, each 30 minutes to a few hours. `units.tsv` lists them all; the area file has the full unit.
- **Loops** (`loops.tsv`): every live or expected interview with a date. It starts empty; add yours with
  `addloop`. Each unit names the loops that need it (`tag`), and a prerequisite is due as early as whatever needs
  it. The order you learn in comes from those dates, so a React round next week pulls the React units forward and
  system design waits until a loop asks for it. The daily coding queue follows the same dates: the patterns your
  nearest loop needs come first, one new pattern a day.

## Each unit has
- **Why it matters:** where it shows up and the evidence. This is the line that settles "should I even do this?"
- **Learn from:** the exact chapter, lecture or page, and about how long it takes.
- **The core ideas:** the first-principles spine, so you know what you're looking for before you read.
- **Stop here:** the interview-depth line. Past it, the return drops fast. Going deeper is a hobby, which is
  allowed, but it isn't prep.
- **Prove it:** a concrete check. A unit counts only when this passes, usually a Mock Room round scored by its
  rubric, a drill whose tests pass, or explaining it cold.

## Status
`todo`, then `learned` (you did the learning session), then `proved` (the check passed). A mock that exposes a gap
can send a unit back to `learned`.

## Commands
```bash
python3 scripts/map.py              # where you stand per area, and the next units with reasons
python3 scripts/map.py plan         # a dated schedule for every remaining unit
python3 scripts/map.py show fe-async
python3 scripts/map.py set fe-async learned "built the search box, race handled with an ignore flag"
python3 scripts/map.py addloop acme-r1 2027-01-20 yes "Acme round 1" "Acme technical phone screen"
python3 scripts/map.py loop acme-r1 2027-01-22 yes   # move a loop's date, or mark it firm
python3 scripts/map.py tag acme-r1 dsa-protocol dsa-graphs
```
`map/capacity.tsv` lowers the hours for a stretch of days (an exam week, a trip): one row per stretch, with the
hours you have on a weekday and on a weekend. Loops list only rounds that need map units.

## How it keeps itself right
- Every Mock Room scorecard names the units behind its fixes, so those come up next.
- Every debrief of a real interview can add a unit, move one earlier, or reopen one.
- Hours are estimates. Adjust them in `units.tsv` once you see how long units actually take you.
