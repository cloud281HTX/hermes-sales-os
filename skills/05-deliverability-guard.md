---
name: 05-deliverability-guard
department: "Dept 05: Quality Assurance"
version: "1.0.0"
---

# Skill: Deliverability Guard

## Objective
Run `scripts/check_dns.py` to verify SPF, DKIM, and DMARC before approving any campaign.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
