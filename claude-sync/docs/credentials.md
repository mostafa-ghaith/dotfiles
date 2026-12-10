# Credentials and identities

Read before any secret read, login, SSH key or GitHub identity choice. Print no secret values; read only the secret the current step needs.

**Pick the vault by the account the credential belongs to, not by the project.** His personal GitHub account is used for EDECS work too, yet its key sits in his personal vault.

## 1Password

Agents read 1Password through a service account (its token comes from the login Keychain via `~/.zshenv`), so everything below works while the 1Password app is locked. Read with `op read 'op://<vault>/<item>/<field>'`; a skill that needs a key reads it this way instead of asking him to paste one.

| Vault | Agent access | Holds |
|---|---|---|
| `Keplon Agent Access` | read/write | Keplon and EDECS agent credentials and development env vars: the `edecs-ai` SSH key and PATs, AWS, Rancher, OpenAI, Linear, the keplon-local launcher's env items. Save new agent credentials here. |
| `Personal Dev` | read-only | his personal GitHub identity: SSH key `GitHub — mostafa-ghaith` and token |

His other vaults are his own; agents never touch them.

Items agents often need, in `Keplon Agent Access`:
- OpenAI API key: `op://Keplon Agent Access/EDECS OpenAI Key/credential`.
- E2E test users: item `keplon-agents - e2e`, fields `EMAIL`/`PASSWORD` and `EMAIL2`/`PASSWORD2` (section `env`).
- Staging env for keplon-agents: item `keplon-agents - staging` (section `env`).

## SSH

`ssh`, `scp` and `sftp` in `~/.local/bin` are helpers that fetch the GitHub keys from both vaults through the service account, so SSH and `git push` work while the app is locked.

## GitHub identities

| Identity | SSH host | Key | Use for |
|---|---|---|---|
| `mostafa-ghaith` (his own account, `gh` default) | `github.com` | `Personal Dev` | authoring every commit, PR and comment: `edecs-ai-org/*` and his `mostafa-ghaith/*` repos |
| `edecs-ai` (EDECS agent account) | `github-edecs-ai` | `Keplon Agent Access` | approving PRs in `edecs-ai-org` only when he says so: `GH_TOKEN="$(op read 'op://Keplon Agent Access/GitHub edecs-ai classic PAT/token')" gh pr review --approve` |

Leave `gh auth status` on `mostafa-ghaith` when you finish.
