# Claude, Codex and SSH setup sync

Git syncs these paths across both Macs (`.gitignore` ignores the rest of `claude-sync/`). `install.sh` links them into place; re-run it after a pull that adds files.

| Path | What |
|---|---|
| `claude-sync/AGENTS.md` | global agent instructions; `~/.claude/CLAUDE.md` imports it (`@../dotfiles/claude-sync/AGENTS.md`), `~/.codex/AGENTS.md` links to it |
| `claude-sync/docs/` | docs AGENTS.md points to (reporting, orchestration, credentials, self-improvement) |
| `claude-sync/inbox.md`, `inbox-archive.md` | rule proposals agents append; reviewed with `/tune-setup` (`merge=union`, so appends from both Macs never conflict) |
| `claude-sync/skills/` | `wrap-up`, `pause-resume`, `tune-setup`; each linked into `~/.claude/skills/` |
| `claude-sync/claude-config.json` | enabled plugins, marketplaces, user MCP servers for every account (secrets only as `{{op://...}}`) |
| `claude-sync/tools/` | `sync-claude-config.py`; transcript digest and stats scripts for `/tune-setup analyze` |
| `ssh/` | 1Password SSH helper; `~/.local/bin/{ssh,scp,sftp}` link here. Searches every vault in `ssh-1password.json` |

Settings (except the plugin keys), conversations, logins, plugin caches and `.claude.json` stay machine- and account-local.

## Accounts

`cld` → `~/.claude` (primary), `cldai` → `~/.claude-ai`, `cldmg` → `~/.claude-mg`. The overlays symlink `CLAUDE.md`, `settings.json`, `skills/`, `hooks/`, `projects/`, `history.jsonl`, `file-history/`, `plans/` and `statusline-command.sh` into `~/.claude`. `.claude.json` (auth, MCP servers) and `plugins/` (install records, caches) stay per account. claude.ai connectors and `@synced` plugins are server-side per account and can't be synced from disk.

## Plugins and MCP servers

`claude-config.json` is the truth. `sync-claude-config.py apply` merges its `enabledPlugins` and `extraKnownMarketplaces` into `settings.json` (3-way: a local `/plugin` change is kept until the manifest changes that key), and Claude Code installs missing enabled plugins at each account's next session start. It adds its MCP servers to every account (`~/.claude.json`, `~/.claude/.claude.json`, `~/.claude-*/`, Orca profiles) with `claude mcp add-json --scope user`, reading secrets with `op`. `--prune` removes servers the manifest lacks.

- Changed plugins with `/plugin`? `sync-claude-config.py capture`, review `git diff`, commit, push.
- Added an MCP server? Put it in the manifest (secret as `{{op://Keplon Agent Access/<item id>/<field>}}`), then `apply`.
- `status` shows drift per settings file and per account without printing secrets.

## Sync

A `SessionStart` hook in `~/.claude/settings.json` runs `git pull --rebase --autostash` in `~/dotfiles`, then `sync-claude-config.py apply --settings-only`. MCP servers and new links need `./install.sh`. Pushing is by hand (or by the agent that edits these files).

## New machine

```bash
git clone git@github.com:mostafa-ghaith/dotfiles.git ~/dotfiles   # first clone over https if ssh isn't set up yet
security add-generic-password -U -a "$USER" -s op-service-account-agents -w   # agents' 1Password service-account token
~/dotfiles/install.sh
```

Then create the account overlays (symlink the items above from `~/.claude-<x>/` into `~/.claude/`), add the aliases to `~/.zshrc`, `/login` once per alias, and re-run `install.sh` so every account gets the MCP servers.
