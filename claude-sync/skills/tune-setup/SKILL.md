---
name: tune-setup
description: Review the instruction inbox and promote approved entries into the global agent setup; with "analyze", mine recent transcripts for new friction.
disable-model-invocation: true
---

Load the `writing-for-agents` skill before editing any instruction file. Nothing changes without his approval.

**Review (default)**
1. Read `~/dotfiles/claude-sync/inbox.md`, `AGENTS.md` and `docs/` in the same folder.
2. For each open entry, propose one action: promote (exact line and target file), merge into an existing line, or drop (duplicate, no-op, too narrow).
3. Show one numbered list: entry, action, exact line. He answers "1 yes 2 drop 3 edit: ...".
4. Apply what he approved, move those entries to `inbox-archive.md`, commit and push dotfiles. Global AGENTS.md stays under ~45 lines; when a promotion would exceed that, propose what moves into a doc.

**Analyze**
1. Let `SINCE` be the date in `~/dotfiles/claude-sync/.tune-last-run` and `RUN=~/.scratch/tune-setup/<today>`. Build digests: `python3 ~/dotfiles/claude-sync/tools/build_digests.py --since $SINCE --out $RUN/digests`. Digests quote transcripts, pasted secrets included: they stay in `$RUN`, never in git.
2. Metrics: `python3 ~/dotfiles/claude-sync/tools/period_stats.py $RUN/digests <date of each AGENTS.md or docs commit since SINCE>` (`git -C ~/dotfiles log --since $SINCE --format=%as -- claude-sync`).
3. Dispatch one analyst per shard in `$RUN/digests/SHARDS.md`, briefed with `~/dotfiles/claude-sync/tools/analyst-rubric.md` and findings dir `$RUN/findings`; keep only claims whose quotes you find by grep in the digests.
4. Add each new pattern as an inbox entry, report the metric changes and the entries added, write today's date to `.tune-last-run`, then commit and push dotfiles.
