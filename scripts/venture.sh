#!/usr/bin/env bash
# Run docker compose for one venture, e.g.: scripts/venture.sh a5 up -d | logs -f hermes | exec hermes hermes cron list
set -euo pipefail
V="${1:?usage: scripts/venture.sh <venture> <compose args>}"
shift
ENVF="ventures/$V/.env"
[ -f "$ENVF" ] || { echo "missing $ENVF (run: python scripts/new_venture.py $V)"; exit 1; }
exec docker compose --env-file "$ENVF" -p "$V" "$@"
