# Ventures

One folder per business (A5, Bedrock, ...). Each runs as its own Docker Compose project
with its own Slack app, secrets and data. Only `_template.env` is committed; everything
else in here is gitignored because it holds secrets and prospect data.

New venture: `python scripts/new_venture.py <name>` (then follow DEPLOY.md).
