#!/usr/bin/env python3
"""Store one secret in a venture's .env through a hidden prompt.

Usage: python scripts/set_secret.py <venture> <KEY>
The value is never echoed, logged, or placed on a command line.
"""
import getpass
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIXES = {"SLACK_BOT_TOKEN": "xoxb-", "SLACK_APP_TOKEN": "xapp-"}
KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def set_value(path, key, value):
    if not KEY_RE.match(key):
        raise ValueError("key must be UPPER_SNAKE_CASE")
    if not value or any(c.isspace() for c in value):
        raise ValueError("value must be non-empty with no spaces")
    prefix = PREFIXES.get(key)
    if prefix and not value.startswith(prefix):
        raise ValueError(f"{key} must start with {prefix}")
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.startswith(key + "="):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    path.write_text("\n".join(lines) + "\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("usage: python scripts/set_secret.py <venture> <KEY>")
        return 2
    venture, key = argv
    path = ROOT / "ventures" / venture / ".env"
    if not path.is_file():
        print(f"FAIL: {path} not found (run scripts/new_venture.py {venture})")
        return 1
    try:
        set_value(path, key, getpass.getpass(f"{key} (hidden): ").strip())
    except ValueError as exc:
        print(f"FAIL: {exc}")
        return 1
    print(f"Saved {key} in ventures/{venture}/.env")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
