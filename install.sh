#!/usr/bin/env bash
# Link dotfiles-owned items into place on this Mac and sync Claude plugins/MCP servers.
# Idempotent: safe to re-run after every `git pull`. A real file or dir that would be
# replaced by a link is moved aside to <path>.pre-dotfiles.<timestamp> first.
set -euo pipefail
D="$HOME/dotfiles"

link() { # link <target> <link path>
  if [ -e "$2" ] && [ ! -L "$2" ]; then
    mv "$2" "$2.pre-dotfiles.$(date +%Y%m%d%H%M%S)"
    echo "moved aside: $2"
  fi
  ln -sfn "$1" "$2"
}

mkdir -p "$HOME/.claude/skills" "$HOME/.codex" "$HOME/.local/bin" "$HOME/.local/share"

# Global agent instructions and dotfiles-owned skills (all accounts share ~/.claude/skills).
[ -f "$HOME/.claude/CLAUDE.md" ] || printf '@../dotfiles/claude-sync/AGENTS.md\n' > "$HOME/.claude/CLAUDE.md"
link "$D/claude-sync/AGENTS.md" "$HOME/.codex/AGENTS.md"
for s in "$D"/claude-sync/skills/*/; do
  s="$(basename "$s")"
  link "$D/claude-sync/skills/$s" "$HOME/.claude/skills/$s"
done

# SSH helper: ssh/scp/sftp read keys from 1Password (vaults in ssh/ssh-1password.json).
link "$D/ssh" "$HOME/.local/share/keplon-ssh"
link "$D/ssh/ssh-1password.py" "$HOME/.local/bin/ssh"
link "$D/ssh/transfer-1password.py" "$HOME/.local/bin/scp"
link "$D/ssh/transfer-1password.py" "$HOME/.local/bin/sftp"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "WARNING: put ~/.local/bin first in PATH so the ssh helper is used";; esac

# Plugins, marketplaces and user MCP servers for every Claude account (needs `op` for MCP secrets).
python3 "$D/claude-sync/tools/sync-claude-config.py" apply
