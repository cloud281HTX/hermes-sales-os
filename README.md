# Hermes Sales OS (McKinsey-Style 8-Department AI Sales Team)

A scrappy, plug-and-play, 24/7 AI sales operations template built for solo founders.
Uses a **Maker → Checker → Founder (Slack)** loop with deterministic Python guardrails and weekly PR-gated self-improvement.

## Quickstart (GitHub Codespaces — 2 Minutes)
1. Click **Use this template** → **Open in Codespace**.
2. Wait for the devcontainer to install dependencies and run `pytest`.
3. Run a dry run on the sample data:
   ```bash
   python scripts/dedupe_and_validate.py --input examples/sample-leads.csv --output workspace/staging/dryrun/clean-leads.csv
   python scripts/qa_linter.py --input examples/sample-draft.json
   python scripts/calc_metrics.py --input examples/sample-metrics.csv
   ```
4. Copy `.env.example` to `.env`, pick or customize a pack in `packs/`, and (optionally) open Claude Code in the terminal to tailor the skills.

## 24/7 Production Deploy ($5–$10/mo VPS)
```bash
git clone <your-repo-url> && cd hermes-sales-os
cp .env.example .env   # fill in LLM + Slack tokens
docker compose up -d
```
*Note: Check `# VERIFY:` comments in `docker-compose.yml` and `config/schedule.yaml` to match your installed Hermes Agent CLI version.*

## Multi-venture
Run several businesses from one repo (one Slack workspace and pack each): see DEPLOY.md and `python scripts/new_venture.py <name>`.
