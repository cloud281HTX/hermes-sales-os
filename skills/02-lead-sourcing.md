---
name: 02-lead-sourcing
department: "Dept 02: Pipeline Build"
version: "1.0.0"
---

# Skill: Lead Sourcing

## Objective
Define scraping/enrichment queries targeting buying triggers and verified decision-makers.

## Inputs
- `packs/<ACTIVE_PACK>/company-profile.md`
- Upstream artifacts in `workspace/staging/<run_id>/`

## Hard Constraints
- Never fabricate case studies, client names, or statistics.
- Respect `workspace/suppression_list.csv` at all times.
- Output must conform to the JSON/CSV contracts in `schemas/`.
