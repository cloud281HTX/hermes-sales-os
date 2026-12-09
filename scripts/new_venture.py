#!/usr/bin/env python3
"""Scaffold a new venture: pack, env file, data folders and a Slack app manifest.

Usage: python scripts/new_venture.py <name> [--timezone America/Chicago]
"""
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,30}$")
SUPPRESSION_HEADER = "email,reason,added\n"
DATA_DIRS = ("hermes-data", "workspace/staging", "workspace/approved", "evolution")


def app_name(name):
    return (name.replace("-", " ").title() + " Hermes")[:35]


def scaffold(name, root=ROOT, timezone="America/Chicago"):
    if not NAME_RE.match(name):
        raise ValueError("name must be 2-31 chars: lowercase letters, digits, hyphens, starting with a letter")
    vdir = root / "ventures" / name
    env_path = vdir / ".env"
    if env_path.exists():
        raise FileExistsError(f"{env_path} already exists; refusing to overwrite")
    template = (root / "ventures" / "_template.env").read_text()
    for sub in DATA_DIRS:
        (vdir / sub).mkdir(parents=True, exist_ok=True)
    env_path.write_text(template.replace("__VENTURE__", name).replace("__TIMEZONE__", timezone))
    env_path.chmod(0o600)
    suppression = vdir / "workspace" / "suppression_list.csv"
    if not suppression.exists():
        suppression.write_text(SUPPRESSION_HEADER)
    manifest = (root / "slack" / "app-manifest.json").read_text().replace("__APP_NAME__", app_name(name))
    json.loads(manifest)
    (vdir / "slack-app-manifest.json").write_text(manifest)
    pack = root / "packs" / name
    if not pack.exists():
        shutil.copytree(root / "packs" / "_template", pack)
    return vdir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name")
    ap.add_argument("--timezone", default="America/Chicago")
    args = ap.parse_args(argv)
    try:
        vdir = scaffold(args.name, timezone=args.timezone)
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"FAIL: {exc}")
        return 1
    n = args.name
    print(f"Created ventures/{n}/ and packs/{n}/ (edit packs/{n}/company-profile.md first).")
    print(f"1. Slack: create an app from ventures/{n}/slack-app-manifest.json, install it, invite the bot to 3 channels.")
    print(f"2. python scripts/set_secret.py {n} SLACK_BOT_TOKEN   (then SLACK_APP_TOKEN, FIRECRAWL_API_KEY)")
    print(f"3. Fill SLACK_ALLOWED_USERS and the three SLACK_CHANNEL_* IDs in ventures/{n}/.env")
    print(f"4. scripts/venture.sh {n} up -d && scripts/post_deploy.sh {n}  (see DEPLOY.md)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
