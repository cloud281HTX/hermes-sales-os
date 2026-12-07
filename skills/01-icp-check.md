---
name: 01-icp-check
department: "Dept 01: Market Diagnosis"
version: "1.0.0"
---

# Skill: ICP Check

## Objective
Define the buyer in one sentence and build a 0-100 lead scoring rubric from `company-profile.md`.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
