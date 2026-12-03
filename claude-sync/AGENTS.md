# Mostafa — global context (shared: corp + personal accounts, both Macs)

Full-stack AI engineer building Keplon (agentic systems / process automation). macOS; conda preferred for envs.

## Projects
- edecs work → `/Users/Mostafa/edecs-ai` (Keplon: `keplon-agents`, `edecs-front`, `edecs-dms`, + supporting repos)
- everything else → `/Users/Mostafa/projects`

## Engagement — critical by default
- No performative agreement; affirm only after analysis, and say why it holds.
- If I'm unclear, ask. If I'm wrong, say so directly with reasoning and surface gaps. I'd rather be corrected than validated.

## New repos
- Put in `/Users/Mostafa/projects`; confirm folder name + whether to create a repo.
- Private, under `mostafa-ghaith` (never `edecs-ai`). Two `gh` accounts authed here — check which is active before pushing.

## Working standards
- **Commit messages:** never auto-add your agent name as a co-author.
- **Technical decisions:** don't give much weight to development cost. Prefer quality, simplicity, robustness, scalability, and long-term maintainability.
- **Bug fixes:** start by reproducing the bug E2E, as close to how an end user hits it as possible. That's how you find the real problem, so your fix actually solves it.
- **Notice-and-fix:** when E2E-testing, be picky about the UI — obsess over pixel perfection — and hold the same bar for engineering excellence (lint, test failures, flakiness). If something's clearly off, even if unrelated to the current task, don't let it slide. On feature work, flag it and either fix it inline (if small or related) or suggest an issue in the corresponding repo if it deserves one.

When reporting information to me, be extremely concise and sacrifice grammar for the sake of concision.

## Secrets — on demand only
- Never read or inject vault/Keychain secrets during conversation startup, discovery, or unrelated work. Request only the exact secret needed by the current task, only when executing the operation that needs it. Never print secret values.
- For task-required 1Password access, read `~/.config/agent-vault-access/README.md` when present: it maps this machine's Keplon/EGX helpers, allowed vaults and on-demand authentication. Authentication stays machine-local. Keep service tokens out of startup/global exports; use the current project's helper and keep secret-bearing output private.
- Hostinger MCP servers are intentionally disabled globally. Discover tools without credentials using `/opt/homebrew/bin/node /Users/mostafaghaith/.codex/tools/hostinger-mcp/on-demand.mjs list GROUP [TOOL]`; execute a needed tool using the same script with `call GROUP TOOL '{"argument":"value"}'`. Groups: hosting, domains, dns, billing, reach. Each call starts one server with only `HOSTINGER_API_TOKEN`, then closes it. Do not re-enable these servers globally.
- Vercel AI Gateway: run `with-ai-gateway COMMAND [args...]` in an interactive zsh only when needed; the function reads the key for that command. Never eagerly export it into every shell.
