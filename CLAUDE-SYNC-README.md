# Claude and Codex instruction sync

This repo syncs **only `claude-sync/AGENTS.md`** as the canonical global instruction
file across machines. Claude Code and Codex use small machine-local loaders that point
to that file. Everything else — settings, statuslines, plugins, skills, conversations,
and authentication — is **machine-local** and managed by hand.

> Simplified 2026-06-27. Previously this repo also symlinked `settings.json`,
> `skills/`, `rules/`, `agents/`, `commands/` into `~/.claude`; that got brittle, so
> it was dropped. See `SKILLS-I-HAD.md` for the old skill list.

## What syncs
- `claude-sync/AGENTS.md` — the only Git-tracked shared instruction file.
- `~/.codex/AGENTS.md` — a machine-local symlink to the canonical file.
- `~/.claude/CLAUDE.md` — a machine-local wrapper that imports the canonical file
  (plus Claude-only `~/.claude/RTK.md` where RTK is installed).

Edit shared instructions only in `~/dotfiles/claude-sync/AGENTS.md`. Do not duplicate
them in either machine-local loader.

## Claude accounts (one primary dir + thin overlays)

| Alias   | Account                   | Config dir                     |
|---------|---------------------------|--------------------------------|
| `cld`   | m.ghaith@edecs.com        | `~/.claude` (primary, default) |
| `cldai` | ai@edecs.com              | `~/.claude-ai`                 |
| `cldmg` | mostafaghaith96@gmail.com | `~/.claude-cldmg`              |

`cld` unsets `CLAUDE_CONFIG_DIR` (and Orca's injected one) so it always lands on
`~/.claude`. The others set `CLAUDE_CONFIG_DIR`. All run `~/.local/bin/claude`:

```zsh
alias cld='env -u CLAUDE_CONFIG_DIR -u ORCA_CLAUDE_INJECTED_CONFIG_DIR ~/.local/bin/claude'
alias cldai='env CLAUDE_CONFIG_DIR="$HOME/.claude-ai" ~/.local/bin/claude'
alias cldmg='env CLAUDE_CONFIG_DIR="$HOME/.claude-cldmg" ~/.local/bin/claude'
```

`~/.claude-ai` and `~/.claude-cldmg` are overlays: symlinks into `~/.claude` for what
should be shared, real files for what must stay per-account.

**Shared (symlink `~/.claude-<x>/<item>` -> `~/.claude/<item>`):**
`projects/` (conversations, so `/resume` shows all accounts), `history.jsonl`,
`file-history/`, `plans/`, `CLAUDE.md`, `RTK.md`, `settings.json` (hooks, permissions,
plugin enablement), `statusline-command.sh`, `skills/`, `hooks/`.
Link only items that exist in `~/.claude`. `CLAUDE.md`'s `@../dotfiles/...` import
resolves to `~/dotfiles` from any of these dirs.

**Per-account (real, never shared):** `.claude.json` (login, userID, trust state),
`plugins/` (install separately per account), policy/remote-settings files, and runtime
state (`sessions/`, `session-env/`, `shell-snapshots/`, `cache/`, `backups/`, `daemon/`,
`paste-cache/`, `chrome/`, telemetry). `settings.local.json` exists only in `~/.claude`.
claude.ai connectors follow each login.

**Caveats**
- Accounts write into the same `projects/` and `history.jsonl`, so history is mixed.
  A resumed session runs under the account that resumed it.
- Running accounts concurrently can interleave `history.jsonl` writes (transcripts are
  one file per session, no collision).
- Shared `settings.json` may enable plugins installed in only one account.
- Don't create standalone extra config dirs (the old `~/.claude-account1` mess); use an
  overlay if a new account is needed.

### Add an overlay account
```bash
mkdir -p ~/.claude-NEW && cd ~/.claude-NEW
for x in projects history.jsonl file-history plans CLAUDE.md RTK.md settings.json \
         statusline-command.sh skills hooks; do
  [ -e ~/.claude/$x ] || continue
  rm -rf "$x"; ln -s ~/.claude/$x "$x"
done
# add: alias cldnew='env CLAUDE_CONFIG_DIR="$HOME/.claude-NEW" ~/.local/bin/claude'
# then run it and /login
```
(If the dir already has real `projects/` or history, merge into `~/.claude` first.)

## Setup on a new machine
```bash
git clone git@github.com:mostafa-ghaith/dotfiles.git ~/dotfiles
mkdir -p ~/.claude ~/.codex

rm -f ~/.codex/AGENTS.md
ln -s ~/dotfiles/claude-sync/AGENTS.md ~/.codex/AGENTS.md

rm -f ~/.claude/CLAUDE.md
printf '@../dotfiles/claude-sync/AGENTS.md\n\n@RTK.md\n' > ~/.claude/CLAUDE.md
```
Drop the `@RTK.md` line if RTK isn't installed. Run `cld` once so `~/.claude` is
populated, create the overlays (see above), add the aliases to `~/.zshrc`, then `/login`
in each alias with its own account. `settings.json`, plugins and connectors are not in
git: copy/build `~/.claude/settings.json` by hand, and install plugins and re-add
connectors per account.

Verify:
```bash
readlink ~/.codex/AGENTS.md          # -> ~/dotfiles/claude-sync/AGENTS.md
sed -n '1,5p' ~/.claude/CLAUDE.md
ls -l ~/.claude-ai ~/.claude-cldmg   # symlinks into ~/.claude
```

## Auto-sync
`~/.claude/settings.json` has `SessionStart` / `SessionEnd` hooks that
`git pull` / `git commit + push` `~/dotfiles` automatically (shared by all aliases via
the settings symlink). Manually:
```bash
cd ~/dotfiles && git pull
cd ~/dotfiles && git add claude-sync/AGENTS.md && git commit -m "Update global instructions" && git push
```
