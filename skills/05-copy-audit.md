---
name: 05-copy-audit
department: "Dept 05: Quality Assurance"
version: "1.0.0"
---

# Skill: Copy Audit

## Objective
Run `scripts/qa_linter.py` and eliminate spam words, hype adjectives, and unverified claims.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
