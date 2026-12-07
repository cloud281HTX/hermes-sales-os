#!/usr/bin/env python3
"""
Deterministic Cold Email QA Linter (Word count, Spam triggers, Links, Generic Openers).
Exit codes: 0 = PASS, 1 = FAIL (retryable), 2 = FATAL
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils import emit_result

SPAM_PHRASES = [
    "free", "guarantee", "guaranteed", "act now", "limited time",
    "game-changer", "revolutionary", "100%", "no obligation", "risk-free",
]
GENERIC_OPENERS = [
    "hope this finds you well", "i hope you're doing well",
    "just reaching out", "my name is", "i noticed your company",
]
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def lint_draft(draft: dict, max_words: int = 75) -> list[str]:
    errors: list[str] = []
    subject = (draft.get("subject") or "").strip()
    body = (draft.get("body") or "").strip()
    step = int(draft.get("step", 1))

    if not subject or len(subject.split()) > 8:
        errors.append(f"Step {step}: Subject must be 1-8 words (got {len(subject.split())}).")

    words = body.split()
    if len(words) > max_words:
        errors.append(f"Step {step}: Body exceeds {max_words} words (got {len(words)}).")

    lower_text = f"{subject} {body}".lower()
    for phrase in SPAM_PHRASES:
        if phrase in lower_text:
            errors.append(f"Step {step}: Contains banned spam/hype phrase '{phrase}'.")

    for opener in GENERIC_OPENERS:
        if opener in body.lower():
            errors.append(f"Step {step}: Contains generic opener '{opener}'.")

    links = URL_RE.findall(body)
    if step == 1 and len(links) > 0:
        errors.append(f"Step 1: Zero links allowed in cold email 1 (found {len(links)}).")
    elif len(links) > 1:
        errors.append(f"Step {step}: Max 1 link allowed (found {len(links)}).")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--max-words", default=75, type=int)
    args = parser.parse_args()

    if not args.input.exists():
        emit_result("FATAL", f"Draft file not found: {args.input}")
        return 2

    data = json.loads(args.input.read_text(encoding="utf-8"))
    drafts = data if isinstance(data, list) else data.get("emails", [data])
    all_errors: list[str] = []
    for d in drafts:
        all_errors.extend(lint_draft(d, max_words=args.max_words))

    if all_errors:
        emit_result("FAIL", f"QA lint failed with {len(all_errors)} issue(s).", {"errors": all_errors})
        return 1

    emit_result("PASS", f"All {len(drafts)} email(s) passed deterministic QA.", {"count": len(drafts)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
