#!/usr/bin/env python3
"""Route normal scp/sftp SSH transport through the 1Password SSH adapter."""
import getopt
import os
from pathlib import Path
import sys

OPTIONS = {
    "scp": "346ABCOpqRrsTvD:F:J:P:S:X:c:i:l:o:",
    "sftp": "46AaCfNpqrvB:b:c:D:F:J:P:R:S:X:i:l:o:s:",
}

def build_command(client, args):
    if client not in OPTIONS:
        raise ValueError("Invoke this adapter as scp or sftp")
    try:
        options, _ = getopt.getopt(args, OPTIONS[client])
    except getopt.GetoptError:
        # Let the native client handle invalid/unknown options itself.
        return ["/usr/bin/" + client, *args]
    # An explicit user -S is intentional and is honored unchanged; otherwise
    # inject exactly one transport. Parse only options, never path operands.
    transport = [] if any(flag == "-S" for flag, _ in options) else ["-S", str(Path.home() / ".local/bin/ssh")]
    return ["/usr/bin/" + client, *transport, *args]

if __name__ == "__main__":
    client = Path(sys.argv[0]).name
    command = build_command(client, sys.argv[1:])
    environment = {key: value for key, value in os.environ.items() if not key.startswith("OP_")}
    os.execve(command[0], command, environment)
