---
name: 04-opener-ab
department: "Dept 04: Messaging"
version: "1.0.0"
---

# Skill: Opener A/B

## Objective
Generate 2 distinct first-line openers per segment (Trigger-led vs. Pain-led) for clean A/B testing.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
