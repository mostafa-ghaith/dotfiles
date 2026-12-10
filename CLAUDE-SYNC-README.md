# Claude and Codex instruction sync

Git syncs only these paths across both Macs (`.gitignore` ignores the rest of `claude-sync/`):

| Path | What |
|---|---|
| `claude-sync/AGENTS.md` | global agent instructions; `~/.claude/CLAUDE.md` imports it (`@../dotfiles/claude-sync/AGENTS.md`), `~/.codex/AGENTS.md` symlinks to it |
| `claude-sync/docs/` | docs AGENTS.md points to (reporting, orchestration, credentials, self-improvement) |
| `claude-sync/inbox.md`, `inbox-archive.md` | rule proposals agents append; reviewed with `/tune-setup` (`merge=union`, so appends from both Macs never conflict) |
| `claude-sync/skills/` | `wrap-up`, `pause-resume`, `tune-setup`; each symlinked into `~/.claude/skills/` |
| `claude-sync/tools/`, `.tune-last-run` | transcript digest and stats scripts for `/tune-setup analyze` |

Settings, plugins, other skills, conversations and logins stay machine-local.

## Accounts

`cld` → `~/.claude` (primary), `cldai` → `~/.claude-ai`, `cldmg` → `~/.claude-mg`. The two overlays symlink `CLAUDE.md`, `settings.json`, `skills/`, `hooks/`, `projects/`, `history.jsonl`, `file-history/`, `plans/` and `statusline-command.sh` into `~/.claude`, so all accounts read the same instructions and skills. `.claude.json`, `plugins/` and runtime state stay per account.

## Sync

A `SessionStart` hook in `~/.claude/settings.json` runs `git pull --rebase --autostash` in `~/dotfiles`. Pushing is by hand (or by the agent that edits these files).

## New machine

```bash
git clone git@github.com:mostafa-ghaith/dotfiles.git ~/dotfiles
mkdir -p ~/.claude/skills ~/.codex
ln -sfn ~/dotfiles/claude-sync/AGENTS.md ~/.codex/AGENTS.md
printf '@../dotfiles/claude-sync/AGENTS.md\n' > ~/.claude/CLAUDE.md
for s in wrap-up pause-resume tune-setup; do ln -sfn ~/dotfiles/claude-sync/skills/$s ~/.claude/skills/$s; done
```

Then create the overlays (symlink the items above from `~/.claude-<x>/` into `~/.claude/`), add the aliases to `~/.zshrc`, and `/login` once per alias.
