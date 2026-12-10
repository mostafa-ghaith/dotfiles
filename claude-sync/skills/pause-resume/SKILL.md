---
name: pause-resume
description: Session ledger for work that spans sessions. Use when Mostafa pauses or is closing the PC, usage limits end or reset, he says continue or resume, asks to compact or hand off, asks "where are we", and when starting work that will outlast this session.
---

The ledger is `.scratch/ledger/<date>-<slug>/LEDGER.md` in the working repo (`.scratch/` stays git-excluded). It holds, top to bottom: goal and non-goals in his words; his decisions, verbatim and dated; a requests table (request, status, PR or evidence); one line per in-flight agent with its resume step; what waits on him; next steps; a newest-first log. Agents you brief keep `LEDGER-<lane>.md` beside it. Update it whenever an agent returns, a decision lands, or he adds a request.

**Pause**
1. Tell each running agent: finish the current step, commit work in progress locally, write exact resume steps into its ledger, stop.
2. Stop the background processes you started; list any you leave running.
3. Update LEDGER.md until every in-flight lane has a resume line.
4. Reply with what is paused, what resumes first, and the line he pastes to resume: `Resume from <ledger path>`.

**Resume**
1. Read the ledgers, then check real state (git, PRs, running processes) before repeating any work.
2. Relaunch lanes from their resume lines on the same model tier. On a limit error, report the reset time and stop.

**Compact or hand off**: update LEDGER.md, then give him one paste-ready line: "Read <ledger path> first, then continue from its next steps."

**"Where are we?"**: answer from LEDGER.md: done, in flight with ETA, waiting on him.
