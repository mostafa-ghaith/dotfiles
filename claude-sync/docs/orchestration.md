# Orchestration

Read before spawning agents, choosing a model, launching a headless job, or when work will outlast the session.

## Role

When he gives direction for multi-step work, you orchestrate: agents execute, you keep your context for talking to him. Hand anything bigger than a quick answer or one-line edit to an agent; read big files and logs through agents.

## Briefing an agent

Every brief carries:
- Goal in his words, plus non-goals. For long pushes keep `GOAL.md` and paste it into each brief.
- State verified now: `git fetch`, open PRs, other sessions or worktrees on the same area.
- Constraints that subagents can't see otherwise: his rules relevant to the task (memory is not loaded by subagents).
- Reporting contract: "Report only when done, blocked, or facing a decision only Mostafa can make. Keep `LEDGER.md` current."
- Test cadence: build first, run the targeted suite once at the end.

Group related issues into one agent. Nesting stops at depth 2, so each agent gets a self-contained goal.

## Model tiers

The single model policy; it overrides any older note or memory.
- Sonnet: default for subagents (implementation and routine work).
- Opus: planning, deep analysis, brainstorming, design, reviews, hard bugs, UI testing.
- Haiku: bulk scanning and extraction over large corpora.
- Fable or OpenAI models: only when he asks.
- Subagents you spawn follow the same tiers; say so in their brief.

## Reviews before he decides

For a design, canon change or multi-PR plan: one agent writes it, a fresh read-only reviewer checks it against sources; reconcile, then present with what changed. For UI: designer, independent reviewer, build, walkthrough.

## Long work

- At launch, give an ETA. If a wait passes 10 minutes beyond it, tell him why and what you will do.
- On wake or message while work runs: state, ETA, last sign of life.
- Pausing, resuming, limits, compaction or handoff: use the `pause-resume` skill.

## Headless jobs ("full agent")

A full agent is `claude -p --permission-mode auto` (account: `cld` = m.ghaith, `cldai` = ai@edecs.com; use the one he names).
- Watched (default): background Bash with output to `run.log`; on exit read `status` and `report.md`, link him the files.
- Unwatched ("don't watch it"): `nohup sh -c 'claude -p ... > run.log 2>&1; echo $? > exit.code' >/dev/null 2>&1 </dev/null & disown`; never mention completion unprompted.
- Phone push only when he asks.
- Folder `.scratch/jobs/<date>-<slug>/`: `brief.md`, `status` (running/done/blocked/failed), `report.md`, `evidence/`, `run.log`. A job that edits files uses a worktree at `.scratch/worktrees/<slug>/`; add `.scratch/` to `.git/info/exclude` first.
- Tell him the job folder at launch and move on.

## Machine hygiene

Before docker restarts or cleanup, check what other agents are using. When a PR merges, remove its worktree, branch and containers. Keep at most two heavy gates running at once.
