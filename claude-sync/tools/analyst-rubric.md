# Shard analyst rubric

Context: Mostafa (full-stack AI engineer, Keplon) uses Claude Code across several accounts, sometimes through an orchestration system (firstmate, Orca) and sometimes plain. He wants to standardize the steering he repeats and fix recurring agent misbehavior. Read his global instructions first, `~/dotfiles/claude-sync/AGENTS.md` and the docs it points to, so you can tell whether a complaint is ALREADY covered by an instruction (meaning the instruction isn't followed or is badly worded) or NOT covered (a missing instruction).

Digest format: `[H typed]` = surely human-typed (strongest signal). `[H slash]` = slash command. `[H sdk]` = sent through a client; it may be human (via Orca/app) or an agent-written brief or firstmate mirror. Judge from the content. `[A len=N]` = an assistant final reply and its full length. `(tools: ...)` = tool calls in between. `[INBOX]` = firstmate ping.

Read every digest in your shard; don't skim only the first few. Find recurring patterns: 2+ occurrences, ideally across sessions. Categories:
1. Repeated steering: instructions he gives again and again (format, process, tools, verification, git, etc.).
2. Corrections and frustration: "no", "I told you", "why did you", re-asking, undoing; what the agent did wrong.
3. Verbosity: replies he called too long or confusing, or that he asked to shorten or re-explain; correlate with [A len].
4. Missing context and explain-loops: agent answers that forced him to ask "what is X", "what does that mean", "which file"; the number of rounds needed.
5. Not following intent: the agent did something other than asked, over-scoped or under-scoped, stopped early, or asked unneeded questions.
6. Orchestration issues: subagent briefing, agents returning junk, firstmate-specific friction (dispatch, monitoring, reports, worktrees).
7. Memory and self-improvement: times he asked to "remember", "save", "update AGENTS.md", or complained an agent forgot something learned earlier.
8. Positive patterns: things he explicitly approved ("perfect", "exactly"), worth codifying.

Output: write findings to `<findings dir named in your brief>/<SHARD>.md`. For each pattern:
- `### <short title>` (category #)
- Frequency: N occurrences in M sessions
- Evidence: 2-4 VERBATIM quotes of his messages, each with the digest file path and the session id8
- What the agent did wrong or what he wanted
- Covered by the current global AGENTS.md? yes (quote the rule) / partially / no
- Candidate fix (one line, with its target: global AGENTS.md, a `docs/` file, a repo AGENTS.md, or a skill)

Order patterns by frequency times pain. Aim for 10-25 patterns. No filler; don't invent; every claim needs a quote. Add a final section, "Project-specific", for patterns that belong in one repo's AGENTS.md rather than the global file. Skip anything already open in `~/dotfiles/claude-sync/inbox.md`.

Report back to the orchestrator in at most 8 lines: the findings path and your top 5 pattern titles with counts.
