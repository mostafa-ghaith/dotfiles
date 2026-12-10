---
name: wrap-up
description: Completion gate. Use before declaring multi-PR or multi-agent work done, and when Mostafa asks whether everything is committed, merged, closed, or ready for him to close the session.
---

Check real state, never your memory of what you did. Done means every step below holds.

1. List every PR this session created or touched, from GitHub (`gh pr list --author @me --state all` per repo touched) and from the session ledger. Every PR in one list appears in the other, or you explain why.
2. For each PR: state, base branch matches the one the repo's AGENTS.md names, mergeable, required checks green. Fix conflicts and red checks you caused.
3. For each request or issue in scope: closed with evidence, or listed as open with the reason.
4. Local state: worktrees clean and pushed; worktrees and branches of merged PRs removed; nothing he needs left in a temp dir.
5. Release side effects the repo's AGENTS.md lists (migrations, config or secret changes, data scripts): done, or listed as pending.
6. Docs the change made wrong are updated in the same PRs.
7. Reply in the reporting template: PRs in merge order with URLs and state under **Done**, what he must do under **Needs you**.
