---
name: 02-lead-list-grader
department: "Dept 02: Pipeline Build"
version: "1.0.0"
---

# Skill: Lead List Grader

## Objective
Score every lead 0-100 against the ICP rubric. Drop leads <70. Must pass `scripts/dedupe_and_validate.py`.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
