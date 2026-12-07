---
name: 08-ops-rhythm
department: "Dept 08: Performance Review"
version: "1.0.0"
---

# Skill: Ops Rhythm

## Objective
Run `scripts/calc_metrics.py`. Optimize strictly for Replies per 100 Sent and Calls Booked; output Keep/Kill decisions.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
