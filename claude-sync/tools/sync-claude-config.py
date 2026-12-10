#!/usr/bin/env python3
"""Sync plugins, marketplaces and user-scope MCP servers across Claude accounts.

Source of truth: ~/dotfiles/claude-sync/claude-config.json (tracked).

  status                  show drift per settings file and per account (never prints secrets)
  apply [--settings-only] [--prune] [--quiet]
                          settings: 3-way merge of enabledPlugins + extraKnownMarketplaces into each
                          distinct settings.json (the manifest wins only for keys it changed since the
                          last apply, so a local /plugin change is kept until you `capture` it).
                          Claude Code installs enabled plugins it is missing at the next session start.
                          MCP: adds/updates manifest servers in every account via `claude mcp add-json
                          --scope user`; --prune also removes servers the manifest lacks.
  capture                 write the enabled plugins and marketplaces of ~/.claude/settings.json back to
                          the manifest (then commit it)

Accounts: ~/.claude (no CLAUDE_CONFIG_DIR -> ~/.claude.json; with it -> ~/.claude/.claude.json),
every ~/.claude-*/ with a .claude.json, and Orca profile homes. Auth, caches, installed_plugins.json
and known_marketplaces.json stay per account; nothing here is symlinked.
"""
import datetime, glob, json, os, re, subprocess, sys, tempfile

HOME = os.path.expanduser("~")
MANIFEST = os.path.join(HOME, "dotfiles/claude-sync/claude-config.json")
STATE = os.path.join(HOME, ".local/state/claude-sync/applied.json")
ORCA_PROFILES = os.path.join(HOME, "Library/Application Support/orca/claude-profiles/*/home")
SETTINGS_KEYS = ("enabledPlugins", "extraKnownMarketplaces")
OP_REF = re.compile(r"\{\{(op://[^}]+)\}\}")
QUIET = "--quiet" in sys.argv


def say(*a):
    if not QUIET:
        print(*a)


def load(path, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default


def write_atomic(path, data):
    path = os.path.realpath(path)
    mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o600
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".sync-")
    with os.fdopen(fd, "w") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def accounts():
    """(label, CLAUDE_CONFIG_DIR or None, path of its .claude.json)"""
    out = [("~/.claude (default)", None, os.path.join(HOME, ".claude.json"))]
    if os.path.exists(os.path.join(HOME, ".claude/.claude.json")):
        out.append(("~/.claude (CLAUDE_CONFIG_DIR)", os.path.join(HOME, ".claude"), os.path.join(HOME, ".claude/.claude.json")))
    for d in sorted(glob.glob(os.path.join(HOME, ".claude-*"))):
        if os.path.isdir(d) and not os.path.islink(d) and os.path.exists(os.path.join(d, ".claude.json")):
            out.append(("~/" + os.path.basename(d), d, os.path.join(d, ".claude.json")))
    for d in sorted(glob.glob(ORCA_PROFILES)):
        if os.path.exists(os.path.join(d, ".claude.json")):
            out.append(("orca:" + d.split("/")[-2][:8], d, os.path.join(d, ".claude.json")))
    return out


def settings_files():
    """Distinct settings.json files written by us. Orca copies ~/.claude/settings.json into its profiles itself."""
    seen, out = set(), []
    for d in [os.path.join(HOME, ".claude")] + sorted(glob.glob(os.path.join(HOME, ".claude-*"))):
        p = os.path.join(d, "settings.json")
        if os.path.isdir(d) and os.path.exists(p) and os.path.realpath(p) not in seen:
            seen.add(os.path.realpath(p))
            out.append(os.path.realpath(p))
    return out


def merge3(local, base, manifest):
    """Per key: take the manifest value where the manifest changed since base, else keep local."""
    result, changed = dict(local), []
    for k in set(base) | set(manifest):
        m, b = manifest.get(k), base.get(k)
        if m != b and result.get(k) != m:
            if m is None:
                result.pop(k, None)
            else:
                result[k] = m
            changed.append(k)
    return result, changed


def resolve_secrets(obj):
    if isinstance(obj, dict):
        return {k: resolve_secrets(v) for k, v in obj.items()}
    if isinstance(obj, str) and OP_REF.search(obj):
        def read(m):
            r = subprocess.run(["op", "read", m.group(1)], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"op read failed for a manifest secret: {r.stderr.strip()[:200]}")
            return r.stdout.strip()
        return OP_REF.sub(read, obj)
    return obj


def claude(config_dir, *args):
    env = dict(os.environ)
    env.pop("CLAUDE_CONFIG_DIR", None)
    if config_dir:
        env["CLAUDE_CONFIG_DIR"] = config_dir
    return subprocess.run(["claude", *args], env=env, capture_output=True, text=True, timeout=120)


def norm(cfg):
    c = dict(cfg)
    c.setdefault("type", "stdio")
    return c


def cmd_status():
    manifest, state = load(MANIFEST), load(STATE, {})
    for path in settings_files():
        s = load(path, {})
        for key in SETTINGS_KEYS:
            local, want = s.get(key, {}), manifest[key]
            missing = [k for k in want if local.get(k) != want[k]]
            extra = [k for k in local if k not in want and local[k] and not k.endswith(("@synced", "@inline"))]
            print(f"{path} {key}: {'in sync' if not missing else 'differs: ' + ', '.join(missing)}"
                  + (f"; local-only: {', '.join(extra)}" if extra else ""))
    print("last apply:", state.get("applied_at", "never"))
    want = set(manifest.get("mcpServers", {}))
    for label, _, path in accounts():
        have = set((load(path, {}) or {}).get("mcpServers", {}))
        print(f"MCP {label}: missing {sorted(want - have) or '-'}; extra {sorted(have - want) or '-'}")


def cmd_apply(settings_only, prune):
    manifest, state = load(MANIFEST), load(STATE, {})
    for path in settings_files():
        s = load(path, {})
        changed_any = []
        for key in SETTINGS_KEYS:
            s[key], changed = merge3(s.get(key, {}), state.get(key, {}), manifest[key])
            changed_any += [f"{key}.{k}" for k in changed]
        if changed_any:
            write_atomic(path, s)
            print(f"{path}: updated {', '.join(sorted(changed_any))}")
        else:
            say(f"{path}: no change")
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    write_atomic(STATE, {**{k: manifest[k] for k in SETTINGS_KEYS}, "applied_at": datetime.datetime.now().isoformat(timespec="seconds")})
    if settings_only:
        return
    want = manifest.get("mcpServers", {})
    resolved = None
    for label, config_dir, path in accounts():
        have = (load(path, {}) or {}).get("mcpServers", {})
        for name, cfg in want.items():
            resolved = resolved or resolve_secrets(want)
            if name in have and norm(have[name]) == norm(resolved[name]):
                continue
            if name in have:
                claude(config_dir, "mcp", "remove", "--scope", "user", name)
            r = claude(config_dir, "mcp", "add-json", "--scope", "user", name, json.dumps(resolved[name]))
            print(f"MCP {label}: {'added ' + name if r.returncode == 0 else 'FAILED ' + name + ': ' + r.stderr.strip()[:200]}")
        for name in have:
            if name not in want:
                if prune:
                    r = claude(config_dir, "mcp", "remove", "--scope", "user", name)
                    print(f"MCP {label}: {'removed ' + name if r.returncode == 0 else 'FAILED remove ' + name}")
                else:
                    print(f"MCP {label}: extra server {name} (not in manifest; --prune removes it)")


def cmd_capture():
    manifest = load(MANIFEST)
    s = load(os.path.join(HOME, ".claude/settings.json"), {})
    manifest["enabledPlugins"] = {k: True for k, v in sorted(s.get("enabledPlugins", {}).items())
                                  if v and not k.endswith(("@synced", "@inline"))}
    manifest["extraKnownMarketplaces"] = dict(sorted(s.get("extraKnownMarketplaces", {}).items()))
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"captured into {MANIFEST}; review with git diff, commit, then run apply")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        cmd_status()
    elif cmd == "apply":
        cmd_apply("--settings-only" in sys.argv, "--prune" in sys.argv)
    elif cmd == "capture":
        cmd_capture()
    else:
        sys.exit(__doc__)
