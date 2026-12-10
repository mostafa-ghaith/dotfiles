#!/usr/bin/env python3
"""SSH adapter: fetch selected 1Password keys into a per-command agent.

Keys are searched in every vault listed under "vaults" in ssh-1password.json.

Installed as ~/.local/bin/ssh after required vault/authentication checks.
The ordinary SSH argument vector is passed unchanged. --check-vault verifies
required vault keys without connecting to a remote host.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

REAL_SSH = "/usr/bin/ssh"
SSH_ADD = "/usr/bin/ssh-add"
SSH_AGENT = "/usr/bin/ssh-agent"
CONFIG = Path(__file__).resolve().with_suffix(".json")

class SetupError(Exception):
    pass

def fingerprint(public_key):
    parts = public_key.split()
    if len(parts) < 2:
        raise SetupError("Invalid public key selector")
    return "SHA256:" + base64.b64encode(hashlib.sha256(base64.b64decode(parts[1], validate=True)).digest()).decode().rstrip("=")

def clean_environment():
    return {k: v for k, v in os.environ.items() if not k.startswith("OP_") and k not in ("SSH_AUTH_SOCK", "SSH_AGENT_PID")}

def selected_keys(args, config):
    if args == ["--check-vault"]:
        return [key for key in config["keys"] if key.get("required", True)]
    # ssh -G performs OpenSSH's own parsing, including aliases, -i and -F.
    # Remote commands are never interpreted by this adapter.
    result = subprocess.run([REAL_SSH, "-G", *args], capture_output=True, text=True, timeout=10)
    if result.returncode:
        return []  # Let native SSH print its own diagnostics.
    effective = []
    for line in result.stdout.splitlines():
        name, _, value = line.partition(" ")
        if name == "identityfile":
            effective.append(Path(os.path.expandvars(os.path.expanduser(value))).resolve())
    chosen = []
    managed_public = any(Path(key["public_key"]).expanduser().resolve() in effective for key in config["keys"])
    for key in config["keys"]:
        selector = Path(key["public_key"]).expanduser().resolve()
        private_path = Path(str(selector)[:-4]) if str(selector).endswith(".pub") else None
        # An explicitly selected managed private path must not bypass custody.
        # Native defaults list several identities; leave unmanaged hosts alone.
        if private_path in effective and (len(effective) == 1 or managed_public):
            raise SetupError("Use the public selector for this managed identity: " + key["public_key"])
        if selector not in effective:
            continue
        if not selector.is_file() or fingerprint(selector.read_text()) != key["fingerprint"]:
            raise SetupError("Public key selector is missing or has the wrong fingerprint")
        chosen.append(key)
    return chosen

def op_environment():
    # Prefer the existing Keychain record, so a fresh shell also works. No
    # service token is persisted in this configuration or passed to SSH.
    result = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "op-service-account-agents", "-w"], capture_output=True, timeout=10)
    token = result.stdout.strip().decode() if result.returncode == 0 else os.environ.get("OP_SERVICE_ACCOUNT_TOKEN", "")
    if not token:
        raise SetupError("1Password service-account access is unavailable")
    return {**clean_environment(), "OP_SERVICE_ACCOUNT_TOKEN": token}

def fetch_keys(keys, config):
    op = shutil.which("op")
    if not op:
        raise SetupError("1Password CLI is not installed")
    environment = op_environment()
    # Keys live in the vault of the account they belong to, so search every
    # configured vault; an item title must be unique across all of them.
    items = []
    for vault in config["vaults"]:
        result = subprocess.run([op, "item", "list", "--vault", vault, "--categories", "SSH Key", "--format=json"], capture_output=True, text=True, env=environment, timeout=30)
        if result.returncode:
            raise SetupError("Cannot list SSH keys in the 1Password vault: " + vault)
        items.extend((vault, item) for item in json.loads(result.stdout))
    output = []
    for key in keys:
        matches = [(vault, item) for vault, item in items if item["title"] == key["item_title"]]
        if len(matches) != 1:
            raise SetupError("Import the uniquely named 1Password SSH Key item: " + key["item_title"])
        vault, item = matches[0]
        reference = "op://" + vault + "/" + item["id"] + "/private_key?ssh-format=openssh"
        result = subprocess.run([op, "read", reference], capture_output=True, env=environment, timeout=30)
        if result.returncode or not result.stdout.startswith(b"-----BEGIN OPENSSH PRIVATE KEY-----"):
            raise SetupError("Cannot read a usable native SSH key from 1Password: " + key["item_title"])
        output.append((key, result.stdout))
    environment.clear()
    return output

def run_with_agent(args, keys, config):
    material = fetch_keys(keys, config)
    environment = clean_environment()
    with tempfile.TemporaryDirectory(prefix="op-ssh-") as directory:
        socket = str(Path(directory) / "agent.sock")
        agent = None
        child = None
        def forward(signum, _frame):
            if child is not None and child.poll() is None:
                child.send_signal(signum)
            else:
                raise SystemExit(128 + signum)
        for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(signum, forward)
        try:
            agent = subprocess.Popen([SSH_AGENT, "-D", "-a", socket, "-t", "300"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment)
            # Waiting is bounded; no private key ever enters a temp file.
            import time
            for _ in range(100):
                if Path(socket).exists():
                    break
                if agent.poll() is not None:
                    raise SetupError("Temporary SSH agent exited unexpectedly")
                time.sleep(0.01)
            else:
                raise SetupError("Temporary SSH agent did not start")
            environment["SSH_AUTH_SOCK"] = socket
            for key, data in material:
                result = subprocess.run([SSH_ADD, "-t", "300", "-"], input=data, capture_output=True, env={**environment, "SSH_ASKPASS_REQUIRE": "never"}, timeout=10)
                if result.returncode:
                    raise SetupError("Vault key must be imported and decrypted in the 1Password app: " + key["item_title"])
            material.clear()
            result = subprocess.run([SSH_ADD, "-L"], capture_output=True, text=True, env=environment, timeout=5)
            actual = {fingerprint(line) for line in result.stdout.splitlines() if line.strip()}
            expected = {key["fingerprint"] for key in keys}
            if result.returncode or actual != expected:
                raise SetupError("Vault key fingerprints do not match the approved configuration")
            if args == ["--check-vault"]:
                print("Verified", len(expected), "vault key fingerprints; no remote connection made")
                return 0
            # These options precede user options so the temporary agent wins.
            child = subprocess.Popen([REAL_SSH, "-o", "IdentityAgent=" + socket, "-o", "AddKeysToAgent=no", "-o", "UseKeychain=no", "-o", "BatchMode=yes", *args], env=environment)
            return child.wait()
        finally:
            try:
                if child is not None and child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
            finally:
                if agent is not None:
                    agent.terminate()
                    try:
                        agent.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        agent.kill()
                        agent.wait()

def main():
    try:
        config = json.loads(CONFIG.read_text())
        args = sys.argv[1:]
        # Diagnostics must not fetch secrets or require vault access.
        if args and args[0] in ("-G", "-V", "-Q"):
            os.execve(REAL_SSH, [REAL_SSH, *args], {k: v for k, v in os.environ.items() if not k.startswith("OP_")})
        keys = selected_keys(args, config)
        if not keys:
            os.execve(REAL_SSH, [REAL_SSH, *args], {k: v for k, v in os.environ.items() if not k.startswith("OP_")})
        return run_with_agent(args, keys, config)
    except (SetupError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        # Only our fixed safe diagnostics are rendered. Never print subprocess
        # stderr/stdout, exception payloads containing op output, or key values.
        print("ssh-1password:", str(error) if isinstance(error, SetupError) else "Setup or dependency check failed", file=sys.stderr)
        return 255

if __name__ == "__main__":
    sys.exit(main())
