#!/usr/bin/env bash
# One-time hardening after the first `up`: file ownership and Connections toolset off.
# Why: Hermes runs as uid 10000, and its Connections toolset can reach any app
# linked to your Nous Portal account (Gmail, Slack, databases). A drafts-only
# sales agent must only use its own Slack bot token.
set -euo pipefail
V="${1:?usage: scripts/post_deploy.sh <venture>}"
ENVF="ventures/$V/.env"
[ -f "$ENVF" ] || { echo "missing $ENVF"; exit 1; }
val() { grep -E "^$1=" "$ENVF" | head -1 | cut -d= -f2-; }
for k in DATA_DIR WORKSPACE_DIR EVOLUTION_DIR; do
  d="$(val $k)"
  if [ -n "$d" ]; then chown -R 10000:10000 "$d"; fi
done
DC=(docker compose --env-file "$ENVF" -p "$V")
for p in cli slack cron; do
  "${DC[@]}" exec -T hermes hermes tools disable connections --platform "$p" </dev/null
done
"${DC[@]}" restart hermes
echo "Hardened $V: data owned by uid 10000, Connections toolset disabled (cli, slack, cron)."
