# Saving what you learn

Read when Mostafa corrects you, repeats an instruction, or says "remember / save / record / always / never / I told you".

## Does it qualify?

Save when it is one of:
- a correction or instruction he has now given twice, or flags as standing;
- a durable preference about how he works;
- a non-obvious fact no file or command would tell the next agent.

Skip task status, progress, dates, anything `git log` or the code shows, and a ruling on one ticket (that goes on the ticket).

## Where it goes

| Kind | Destination | How |
|---|---|---|
| How he works, any project | `~/dotfiles/claude-sync/inbox.md` | append (below); never edit AGENTS.md or docs yourself |
| Fact or convention of one repo | that repo's AGENTS.md or the doc it points to | propose the exact line in your reply; edit by PR when he says yes |
| Current task state | the session ledger (`pause-resume` skill) | |
| A ritual he dictates step by step for the third time | inbox entry with target `skill` | |
| A rule that already exists and was still broken | inbox entry with the rule's file as target | name the rule and the miss |

Auto-memory holds only short-lived notes local to this folder. Durable preferences and rules go to the inbox for his review: memory never reaches other projects or your subagents.

## Inbox entry format

One line, appended at the end:

```
- [ ] <rule as an imperative, ≤25 words> — why: <≤12 words> — target: <global|docs/<file>|repo:<name>|skill> — src: <YYYY-MM-DD> "<his words, ≤12>"
```

Then: `git -C ~/dotfiles add claude-sync/inbox.md && git -C ~/dotfiles commit -qm "inbox: <5 words>" && git -C ~/dotfiles push -q` (on failure leave it uncommitted; the next session's pull keeps it).
Tell him in one line: "Saved to inbox: <rule>."
