# Your résumé

**Why this area:** startup panels "go deep on your résumé"; Google's loop adds a technical-design discussion of your
past projects; Amazon's Dive Deep probes it; senior-manager rounds sometimes turn an internship project into a
system design. Every claim on the page is a question you'll be asked. A claim you can't back is worse than no claim.
This area turns your résumé from a liability into the strongest part of the loop. The facts come only from you and
your files; nothing here gets invented.

---

## `res-bullets` Every résumé bullet, three levels deep (2 h)
**Why it matters:** "how exactly?", then "why not the obvious alternative?", then "what broke?" That's the standard
deep-dive pattern, and the numbers on your résumé are where it starts.
**Learn from:** your résumé, your own notes on each project (write down any number you can't back), and the Mock
Room deep-dive round, which grills it the way a skeptical senior engineer would.
**The core ideas:** for each bullet: what you built, the actual bottleneck or problem, how it works underneath, the
alternative you didn't choose and why, how the number was measured, and what you'd change now. If a number can't be
measured or recalled, cut it or reword it.
**Stop here:** once every bullet survives three follow-ups.
**Prove it:** a Mock Room deep-dive round where no claim fails, and a list of edits made to the résumé for the ones
that did fail earlier.

## `res-work` Your main work project, on a whiteboard (2 h)
**Why it matters:** the system you worked on at your most recent job or internship is usually your strongest
material. Interviewers will ask you to draw it, and a clear drawing of a real system you worked on is what a hiring
panel remembers.
**Learn from:** your own memory and notes, and the stories in your story inventory (`beh-inventory`) that happened
on that system.
**The core ideas:** draw the components and data flow; mark which parts you owned; for each of your changes, the
before and after and why it was faster or safer; one thing that would break at ten times the load and how you'd fix
it.
**Stop here:** at the parts you touched and their direct neighbors.
**Prove it:** a Mock Room design round with topic "walk me through the system you worked on at <your last job>": a
clear diagram, ownership stated, a scaling answer, at Hire.

## `res-raft` A side project to a milestone you can defend (6 h)
**Why it matters:** medium return, honestly. A side project is worth it as a résumé deep-dive and as practice in
whatever it exercises, not on its own. The example here is Raft: no reports show new-grad interviews asking consensus
outside the candidate's own projects, so its value is as a deep-dive project and as concurrency practice. Cap a
project like this at about 3 hours a week until you have offers.
**Learn from:** for Raft, [MIT 6.5840 Lab 3](https://pdos.csail.mit.edu/6.824/labs/lab-raft1.html) (Raft, in Go) and
the Raft paper's figure 2.
**The core ideas:** for Raft, reach 3A and 3B (leader election and log replication) passing reliably, and be able to
defend election timeouts, the log-matching property, why a majority quorum prevents two leaders in one term, and what
linearizable means. For any project: pick the milestone you can defend line by line, not the furthest one.
**Stop here:** for Raft, at 3B. 3C and 3D (persistence, snapshots) are great engineering and low interview return.
**Prove it:** tests passing at the milestone (3A and 3B for Raft), and a Mock Room deep-dive round on it with no
claim failing.
