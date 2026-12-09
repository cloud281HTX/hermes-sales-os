#!/usr/bin/env python3
"""Promote a checked run's leads to the canonical approved list (founder action).

Usage: python scripts/approve_leads.py <run_id> [--workspace PATH]
Run it only after you react with a check mark on that run's Slack card. It copies
<workspace>/staging/<run_id>/leads_validated.csv to <workspace>/approved/leads.csv,
dropping suppressed emails/domains, and archives the previous list. Jobs after
Monday read only approved/leads.csv, never older staging runs.
"""
import argparse
import csv
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,80}$")


def load_suppressed(path):
    emails, domains = set(), set()
    if path.is_file():
        with path.open(newline="") as fh:
            for row in csv.DictReader(fh):
                value = (row.get("email") or "").strip().lower()
                if not value:
                    continue
                if "@" in value and not value.startswith("@"):
                    emails.add(value)
                else:
                    domains.add(value.lstrip("@"))
    return emails, domains


def is_suppressed(email, emails, domains):
    email = (email or "").strip().lower()
    return bool(email) and (email in emails or email.rsplit("@", 1)[-1] in domains)


def approve(run_id, workspace=None):
    if not RUN_RE.match(run_id):
        raise ValueError("run id looks wrong (letters, digits, - _ . only)")
    ws = Path(workspace) if workspace else ROOT / "workspace"
    src = ws / "staging" / run_id / "leads_validated.csv"
    if not src.is_file():
        raise FileNotFoundError(f"{src} not found; run the Monday job and wait for its card")
    with src.open(newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        rows = list(reader)
    emails, domains = load_suppressed(ws / "suppression_list.csv")
    kept = [r for r in rows if not is_suppressed(r.get("email"), emails, domains)]
    if not kept:
        raise ValueError("no leads left after suppression; nothing to approve")
    out_dir = ws / "approved"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "leads.csv"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if target.is_file():
        (out_dir / "archive").mkdir(exist_ok=True)
        shutil.move(str(target), str(out_dir / "archive" / f"leads-{stamp}.csv"))
    with target.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    note = f"{run_id} {stamp} {len(kept)} leads ({len(rows) - len(kept)} suppressed)\n"
    (out_dir / "APPROVED_FROM.txt").write_text(note)
    return len(kept), len(rows) - len(kept)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_id")
    ap.add_argument("--workspace", default=None)
    args = ap.parse_args(argv)
    try:
        kept, dropped = approve(args.run_id, args.workspace)
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"FAIL: {exc}")
        return 1
    print(f"Approved {kept} leads from {args.run_id} ({dropped} suppressed) -> workspace/approved/leads.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
