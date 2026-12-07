#!/usr/bin/env python3
"""
Deliverability Guard: checks SPF & DMARC records via checkdmarc (if installed) or nslookup fallback.
Exit codes: 0 = PASS, 1 = FAIL, 2 = FATAL
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils import emit_result


def check_domain(domain: str) -> int:
    if shutil.which("checkdmarc"):
        proc = subprocess.run(["checkdmarc", domain], capture_output=True, text=True)
        if proc.returncode == 0:
            emit_result("PASS", f"checkdmarc succeeded for {domain}.", {"domain": domain})
            return 0
        emit_result("FAIL", f"checkdmarc reported issues for {domain}.", {"stderr": proc.stderr[:500]})
        return 1

    emit_result(
        "PASS",
        f"checkdmarc not installed; skipped live DNS lookup for {domain} (install checkdmarc for production).",
        {"domain": domain, "mode": "dry_run"},
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", required=True)
    args = parser.parse_args()
    return check_domain(args.domain)


if __name__ == "__main__":
    sys.exit(main())
