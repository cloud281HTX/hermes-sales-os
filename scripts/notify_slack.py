#!/usr/bin/env python3
"""
Slack Approval Gateway: post a QA-passed sequence to the approvals channel.

Re-runs the deterministic QA linter first and refuses to post anything that fails.
On success, writes `slack_post.json` next to the input so the same run is never
posted twice (use --force to override).

Config (environment variables, falling back to the repo's .env):
  SLACK_BOT_TOKEN          xoxb-... token of the workspace's Hermes Sales OS app
  SLACK_CHANNEL_APPROVALS  channel name (#sales-approvals) or ID (C0...)

Exit codes: 0 = PASS (posted / dry run), 1 = FAIL (retryable), 2 = FATAL (escalate)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qa_linter import lint_draft
from utils import atomic_write_text, emit_result

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER_TOKENS = {"", "xoxb-replace-me"}
# Slack errors that a retry will not fix: config / permission problems.
FATAL_SLACK_ERRORS = {
    "invalid_auth", "not_authed", "account_inactive", "token_revoked", "token_expired",
    "channel_not_found", "not_in_channel", "is_archived", "missing_scope", "no_permission",
}


def load_env_file(path: Path) -> dict[str, str]:
    """Minimal KEY=VALUE parser for .env (no external dependency)."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        val = val.split(" #", 1)[0].strip().strip('"').strip("'")
        values[key.strip()] = val
    return values


def get_setting(name: str, env_file: dict[str, str]) -> str:
    return os.environ.get(name) or env_file.get(name, "")


def build_message(seq: dict, run_id: str) -> str:
    """Render the sequence as Slack mrkdwn."""
    emails = seq.get("emails", [])
    last_day = max((int(e.get("day", 0)) for e in emails), default=0)
    lines = [
        f"*Approval needed: {seq.get('campaign', 'unnamed campaign')}* (`{run_id}`)",
        f"{len(emails)} emails over {last_day} days · QA linter: PASS",
    ]
    openers = seq.get("openers_ab") or {}
    if openers:
        lines += ["", "*Opener A/B*"]
        for key, text in openers.items():
            label = key.replace("variant_", "").upper()
            lines.append(f"• {label}: {text}")
    for e in emails:
        lines += [
            "",
            f"*Email {e.get('step')} — Day {e.get('day', '?')}*",
            f"Subject: {e.get('subject', '')}",
            f"> {e.get('body', '')}",
        ]
    lines += ["", "React ✅ to approve or reply in thread with edits."]
    return "\n".join(lines)


def post_to_slack(api_base: str, token: str, channel: str, text: str) -> dict:
    req = urllib.request.Request(
        f"{api_base.rstrip('/')}/chat.postMessage",
        data=json.dumps({"channel": channel, "text": text, "mrkdwn": True}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path, help="sequence.json in workspace/staging/<run_id>/")
    parser.add_argument("--channel", help="Override SLACK_CHANNEL_APPROVALS")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--dry-run", action="store_true", help="Lint and render only; do not post")
    parser.add_argument("--force", action="store_true", help="Post even if this run was already posted")
    args = parser.parse_args()

    if not args.input.exists():
        emit_result("FATAL", f"Sequence file not found: {args.input}")
        return 2
    try:
        seq = json.loads(args.input.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        emit_result("FATAL", f"Invalid JSON in {args.input}: {exc}")
        return 2
    emails = seq.get("emails") if isinstance(seq, dict) else None
    if not emails:
        emit_result("FATAL", "Sequence has no 'emails' list.")
        return 2

    errors: list[str] = []
    for d in emails:
        errors.extend(lint_draft(d))
    if errors:
        emit_result("FAIL", f"Refusing to post: QA lint failed with {len(errors)} issue(s).", {"errors": errors})
        return 1

    run_id = args.input.parent.name
    text = build_message(seq, run_id)
    record_path = args.input.parent / "slack_post.json"

    if args.dry_run:
        emit_result("PASS", "Dry run: sequence passed QA; message not posted.", {"run_id": run_id, "message": text})
        return 0

    if record_path.exists() and not args.force:
        emit_result("FATAL", f"Run {run_id} was already posted (see {record_path}). Use --force to repost.",
                    {"record": json.loads(record_path.read_text(encoding="utf-8"))})
        return 2

    env_file = load_env_file(args.env_file)
    token = get_setting("SLACK_BOT_TOKEN", env_file)
    channel = args.channel or get_setting("SLACK_CHANNEL_APPROVALS", env_file)
    if token in PLACEHOLDER_TOKENS:
        emit_result("FATAL", "SLACK_BOT_TOKEN is missing or still the placeholder; set it in .env.")
        return 2
    if not channel:
        emit_result("FATAL", "No approvals channel: set SLACK_CHANNEL_APPROVALS or pass --channel.")
        return 2

    api_base = os.environ.get("SLACK_API_BASE", "https://slack.com/api")
    try:
        resp = post_to_slack(api_base, token, channel, text)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        emit_result("FAIL", f"Network error posting to Slack: {exc}", {"channel": channel})
        return 1
    except json.JSONDecodeError:
        emit_result("FAIL", "Slack returned a non-JSON response.", {"channel": channel})
        return 1

    if not resp.get("ok"):
        err = resp.get("error", "unknown_error")
        fatal = err in FATAL_SLACK_ERRORS
        emit_result("FATAL" if fatal else "FAIL", f"Slack API error: {err}", {"channel": channel, "error": err})
        return 2 if fatal else 1

    record = {"run_id": run_id, "channel": resp.get("channel", channel), "ts": resp.get("ts")}
    atomic_write_text(record_path, json.dumps(record, indent=2))
    emit_result("PASS", f"Posted {run_id} to {channel}.", record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
