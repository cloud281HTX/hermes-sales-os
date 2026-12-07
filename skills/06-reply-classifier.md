---
name: 06-reply-classifier
department: "Dept 06: Response Management"
version: "1.0.0"
---

# Skill: Reply Classifier

## Objective
Classify every reply into Interested, Objection, Referral, OOO, or Unsubscribe; draft responses for human approval.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
