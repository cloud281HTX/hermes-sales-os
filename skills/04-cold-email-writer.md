---
name: 04-cold-email-writer
department: "Dept 04: Messaging"
version: "1.0.0"
---

# Skill: Cold Email Writer

## Objective
Write a 4-email plain-text sequence. Hard rules: <=75 words per email, 0 links in Email 1, 1 soft CTA.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
