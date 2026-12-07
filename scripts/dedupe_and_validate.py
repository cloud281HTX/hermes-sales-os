#!/usr/bin/env python3
"""
Deterministic Lead List Validator, Deduplicator & Suppression Filter.
Exit codes: 0 = PASS, 1 = FAIL (retryable), 2 = FATAL (escalate)
"""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils import atomic_write_text, emit_result

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REQUIRED_COLS = {"email", "first_name", "company", "title", "icp_score"}


def load_suppression(path: Path) -> set[str]:
    if not path.exists():
        return set()
    suppressed = set()
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            email = (row.get("email") or "").strip().lower()
            if email:
                suppressed.add(email)
    return suppressed


def process_leads(input_path: Path, output_path: Path, suppression_path: Path, min_score: int) -> int:
    if not input_path.exists():
        emit_result("FATAL", f"Input file not found: {input_path}")
        return 2

    suppressed = load_suppression(suppression_path)
    seen_emails: set[str] = set()
    clean_rows: list[dict] = []
    stats = {"total": 0, "kept": 0, "dropped_invalid": 0, "dropped_dupe": 0, "dropped_suppressed": 0, "dropped_low_score": 0}

    with input_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not REQUIRED_COLS.issubset(set(reader.fieldnames)):
            missing = sorted(REQUIRED_COLS - set(reader.fieldnames or []))
            emit_result("FAIL", "CSV schema mismatch", {"missing_columns": missing})
            return 1

        fieldnames = list(reader.fieldnames)
        for row in reader:
            stats["total"] += 1
            email = (row.get("email") or "").strip().lower()
            if not EMAIL_RE.match(email):
                stats["dropped_invalid"] += 1
                continue
            if email in suppressed:
                stats["dropped_suppressed"] += 1
                continue
            if email in seen_emails:
                stats["dropped_dupe"] += 1
                continue
            try:
                score = int(float(row.get("icp_score", 0)))
            except ValueError:
                stats["dropped_invalid"] += 1
                continue
            if score < min_score:
                stats["dropped_low_score"] += 1
                continue

            seen_emails.add(email)
            row["email"] = email
            row["icp_score"] = str(score)
            clean_rows.append(row)
            stats["kept"] += 1

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(clean_rows)
    atomic_write_text(output_path, buf.getvalue())

    if stats["kept"] == 0:
        emit_result("FAIL", "Zero leads survived validation/scoring.", stats)
        return 1

    emit_result("PASS", f"Validated {stats['kept']} leads.", stats)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--suppression", default=Path("workspace/suppression_list.csv"), type=Path)
    parser.add_argument("--min-score", default=70, type=int)
    args = parser.parse_args()
    return process_leads(args.input, args.output, args.suppression, args.min_score)


if __name__ == "__main__":
    sys.exit(main())
