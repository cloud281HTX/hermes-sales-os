#!/usr/bin/env python3
"""
Register config/schedule.yaml as Hermes cron jobs.

Hermes does not read schedule.yaml; it keeps its own jobs. This script turns each
job into a `hermes cron create` call. Default is a dry run that only prints the
commands. With --apply it runs them in the running `hermes` compose service and
skips jobs whose name already exists.

Exit codes: 0 = PASS, 1 = FAIL (retryable), 2 = FATAL (escalate)
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXEC = ["docker", "compose", "exec", "-T", "hermes"]


def _scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def parse_schedule(text):
    """Parse the small, flat YAML subset used by schedule.yaml (no PyYAML needed)."""
    cfg = {"jobs": []}
    job = None
    in_jobs = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = raw.split(" #")[0].rstrip()
        if line.startswith("jobs:"):
            in_jobs = True
            continue
        if not in_jobs:
            key, _, value = line.partition(":")
            cfg[key.strip()] = _scalar(value)
            continue
        match = re.match(r"\s*-\s+name:\s*(.+)", line)
        if match:
            job = {"name": _scalar(match.group(1))}
            cfg["jobs"].append(job)
            continue
        if job is None:
            continue
        key, _, value = line.strip().partition(":")
        value = value.strip()
        if value.startswith("["):
            job[key] = [_scalar(v) for v in value.strip("[]").split(",") if v.strip()]
        else:
            job[key] = _scalar(value)
    return cfg


def load_env(path):
    env = {}
    if path.is_file():
        for raw in path.read_text().splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                env[key.strip()] = _scalar(value)
    return env


def expand(value, env):
    return re.sub(
        r"\$\{(\w+)(?::-([^}]*))?\}",
        lambda m: env.get(m.group(1)) or m.group(2) or "",
        value,
    )


def build_prompt(job, cfg, env):
    pack = expand(cfg.get("active_pack", ""), env)
    slack = expand(job.get("slack_target", ""), env)
    parts = [
        f"Scheduled job: {job['name']}.",
        f"Read /app/CLAUDE.md first. Active pack: packs/{pack}/company-profile.md.",
        f"Act as the Worker described in /app/{job['maker']} for departments: "
        + ", ".join(job.get("departments", [])) + ".",
        "Write drafts only to workspace/staging/<run_id>/. Never send email, DMs or webhooks. Never print environment variables or secrets. Run only existing files as `python scripts/<name>.py` (never python -c, heredocs, execute_code or pytest). Create workspace/staging/<run_id>/ with mkdir if it is missing.",
        f"Then act as the Checker described in /app/{job['checker']}: run the matching "
        "scripts in scripts/ first, then the adversarial review.",
        f"Only on PASS, post exactly one approval card to {slack} using the built-in Hermes Slack messaging tool (scripts/notify_slack.py needs a bot token that this runtime does not have). The card has a summary, top accounts, blockers and a line asking the founder to approve by reacting or reply in thread with edits. Then read the channel history back to confirm exactly one post for this run. Never post to any other channel or workspace. On FAIL or FATAL post one short note to #sales-alerts instead.",
    ]
    depts = job.get("departments", [])
    parts.append(
        "Never write to workspace/approved/ (founder-only). "
        "Drop anyone listed in workspace/suppression_list.csv."
    )
    if "02-pipeline-build" in depts:
        parts.append(
            "For each qualified account find a named buyer and a public profile URL; "
            "write unknown when you cannot verify it, never guess."
        )
    else:
        parts.append(
            "Use leads only from workspace/approved/leads.csv. If it is missing, list no approved lead list "
            "under the card blockers and do not fall back to older staging runs."
        )
    if job.get("post_hook"):
        parts.append(f"After the Checker finishes, run: {job['post_hook']}")
    return " ".join(parts)


def build_commands(cfg, env):
    tz = expand(cfg.get("timezone", "UTC"), env)
    return [
        [
            "hermes", "cron", "create", job["cron"], build_prompt(job, cfg, env),
            "--name", job["name"], "--timezone", tz, "--workdir", "/app",
        ]
        for job in cfg["jobs"]
    ]


def existing_jobs():
    out = subprocess.run(EXEC + ["hermes", "cron", "list"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "hermes cron list failed")
    return out.stdout


def result(status, summary, details, code):
    print(json.dumps({"status": status, "summary": summary, "details": details}, indent=2))
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--schedule", default=str(ROOT / "config" / "schedule.yaml"))
    ap.add_argument("--env-file", default=None, help="default: .env (or ventures/<venture>/.env)")
    ap.add_argument("--venture", default=None, help="venture name: target that compose project")
    ap.add_argument("--apply", action="store_true", help="create the jobs (default: dry run)")
    args = ap.parse_args(argv)
    global EXEC
    if args.venture:
        env_path = ROOT / "ventures" / args.venture / ".env"
        EXEC = ["docker", "compose", "--env-file", str(env_path), "-p", args.venture, "exec", "-T", "hermes"]
    else:
        env_path = Path(args.env_file) if args.env_file else ROOT / ".env"
    try:
        cfg = parse_schedule(Path(args.schedule).read_text())
        env = {**load_env(env_path), **os.environ}
    except OSError as exc:
        return result("FATAL", f"Cannot read input: {exc}", {}, 2)
    if not cfg["jobs"]:
        return result("FATAL", "No jobs found in schedule.", {}, 2)
    cmds = build_commands(cfg, env)
    if not args.apply:
        shown = [" ".join(shlex.quote(p) for p in c) for c in cmds]
        return result("PASS", f"Dry run: {len(cmds)} job(s) would be created.", {"commands": shown}, 0)
    created, skipped = [], []
    try:
        listing = existing_jobs()
        for job, cmd in zip(cfg["jobs"], cmds):
            if job["name"] in listing:
                skipped.append(job["name"])
                continue
            run = subprocess.run(EXEC + cmd, capture_output=True, text=True, timeout=120)
            if run.returncode != 0:
                return result("FAIL", f"Creating {job['name']} failed.", {"stderr": run.stderr.strip()}, 1)
            created.append(job["name"])
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        return result("FAIL", f"Hermes not reachable: {exc}", {}, 1)
    return result("PASS", f"Created {len(created)}, skipped {len(skipped)}.", {"created": created, "skipped": skipped}, 0)


if __name__ == "__main__":
    sys.exit(main())
