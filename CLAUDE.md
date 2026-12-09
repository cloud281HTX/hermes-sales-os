# Hermes Sales OS — Claude Code Operator Guide

## Architecture
- **Maker-Checker-Founder Loop:** Worker Bot drafts into `workspace/staging/<run_id>/`. Checker Bot runs deterministic scripts (`scripts/`) + adversarial review. Only PASS items go to Slack `#sales-approvals`.
- **Plug-and-Play Packs:** Business context lives in `packs/<ACTIVE_PACK>/company-profile.md`. Never hardcode company names or offers inside `/skills/`.
- **Portable Skills:** All 12 files in `skills/` follow the `agentskills.io` (`SKILL.md`) convention so both Claude Code and Hermes Agent can load them on demand.

## Hard Rules for Claude Code
1. Always run `pytest -v` after modifying any file in `scripts/` or `evolution/`.
2. Never commit files in `workspace/` or `.env`.
3. Every deterministic script must output structured JSON to `stdout` and use exit codes: `0` (PASS), `1` (FAIL/RETRY), `2` (FATAL/ESCALATE).
4. Before deploying 24/7, verify `# VERIFY:` tags in `Dockerfile`, `docker-compose.yml`, and `config/schedule.yaml` against your installed Hermes Agent version.

## Lead hygiene
- workspace/approved/leads.csv is the only approved lead list. Never write there; the founder promotes a run with scripts/approve_leads.py.
- Honor workspace/suppression_list.csv before drafting anything. Unknown contact fields stay unknown.
