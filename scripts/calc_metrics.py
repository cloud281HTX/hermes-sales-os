#!/usr/bin/env python3
"""
Department 08 Performance Calculator.
Computes Replies per 100 Sent, Positive Reply Rate, and Keep/Kill decisions.
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils import emit_result


def evaluate_metrics(input_path: Path, min_sends: int = 100) -> int:
    if not input_path.exists():
        emit_result("FATAL", f"Metrics file not found: {input_path}")
        return 2

    results = []
    with input_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            sends = int(row.get("sends", 0))
            replies = int(row.get("replies", 0))
            positive = int(row.get("positive_replies", 0))
            booked = int(row.get("calls_booked", 0))

            replies_per_100 = round((replies / sends) * 100, 2) if sends > 0 else 0.0
            pos_rate = round((positive / sends) * 100, 2) if sends > 0 else 0.0

            if sends < min_sends:
                verdict = "HOLD (Insufficient Sample)"
            elif booked >= 1 or pos_rate >= 1.5:
                verdict = "KEEP / SCALE"
            else:
                verdict = "KILL / ITERATE"

            results.append({
                "sequence": row.get("sequence", "unknown"),
                "sends": sends,
                "replies_per_100": replies_per_100,
                "positive_reply_rate_pct": pos_rate,
                "calls_booked": booked,
                "verdict": verdict,
            })

    emit_result("PASS", f"Evaluated {len(results)} sequence(s).", {"scorecard": results})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--min-sends", default=100, type=int)
    args = parser.parse_args()
    return evaluate_metrics(args.input, args.min_sends)


if __name__ == "__main__":
    sys.exit(main())
