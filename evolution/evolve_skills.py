#!/usr/bin/env python3
"""
Self-Improvement Aggregator (PR-Gated).
Reads evolution/error_log.jsonl, groups recurring Checker rejections / Founder edits,
and outputs a proposed skill patch summary ready for a GitHub PR.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from utils import emit_result


def analyze_errors(log_path: Path, min_occurrences: int = 3) -> int:
    if not log_path.exists():
        emit_result("PASS", "No error_log.jsonl found yet; nothing to evolve.", {"proposals": []})
        return 0

    grouped = defaultdict(Counter)
    with log_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            event = json.loads(line)
            grouped[event.get("skill", "unknown")][event.get("reason", "unknown")] += 1

    proposals = []
    for skill, reasons in grouped.items():
        for reason, count in reasons.items():
            if count >= min_occurrences:
                proposals.append({
                    "skill": skill,
                    "recurring_failure": reason,
                    "occurrences": count,
                    "action": "Open Git PR adding hard constraint or few-shot fix to skill file.",
                })

    emit_result("PASS", f"Generated {len(proposals)} skill evolution proposal(s).", {"proposals": proposals})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default=Path("evolution/error_log.jsonl"), type=Path)
    parser.add_argument("--min-occurrences", default=3, type=int)
    args = parser.parse_args()
    return analyze_errors(args.log, args.min_occurrences)


if __name__ == "__main__":
    sys.exit(main())
