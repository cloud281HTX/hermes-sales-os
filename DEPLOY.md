# Deploy a venture (Ubuntu VPS)

One venture = one Docker Compose project = one Slack workspace/app = one pack.
Nothing is ever sent to prospects automatically: the Worker writes drafts to
`workspace/staging/`, the Checker posts one approval card to Slack, you approve and send.

## 0. Server (once per VPS)
Docker with the compose plugin, git, python3. Do NOT also install the Ubuntu
`docker-compose-v2` package (it conflicts). Firewall: SSH only; Hermes needs no inbound port.
Check RAM first (`free -h`, `docker stats --no-stream`); each venture needs about 1 GB.

## 1. Get the code and scaffold the venture
```bash
git clone <your-repo-url> hermes-sales-os && cd hermes-sales-os
python3 scripts/new_venture.py <name> --timezone America/Chicago
nano packs/<name>/company-profile.md      # offer, price, ICP, proof points
```

## 2. Slack (in the venture's own workspace)
1. api.slack.com/apps, Create New App, From a manifest, pick the workspace, paste `ventures/<name>/slack-app-manifest.json`, create, Install to Workspace.
2. Basic Information, App-Level Tokens, Generate with scope `connections:write` (app token, `xapp-`). OAuth & Permissions has the bot token (`xoxb-`).
3. Create #sales-approvals, #sales-alerts, #sales-weekly. In each: `/invite @<bot>`. Copy each channel ID (About tab). Copy your member ID (profile, three dots).

## 3. Secrets (never in chat, screenshots or git)
```bash
python3 scripts/set_secret.py <name> SLACK_BOT_TOKEN      # hidden prompt
python3 scripts/set_secret.py <name> SLACK_APP_TOKEN
python3 scripts/set_secret.py <name> FIRECRAWL_API_KEY
nano ventures/<name>/.env     # SLACK_ALLOWED_USERS and the 3 SLACK_CHANNEL_* IDs (C...)
```
If a token is ever shown anywhere, revoke it in the Slack app and set a new one.

## 4. Start, set the model, harden
```bash
scripts/venture.sh <name> up -d
scripts/venture.sh <name> exec hermes hermes model      # pick a provider and paste its key
sudo scripts/post_deploy.sh <name>                      # file ownership + Connections toolset OFF
```
Why Connections off: Hermes can reach every app linked to your Nous Portal account
(Gmail, Slack, databases). A drafts-only agent must only use its own Slack bot.

## 5. Register the schedule
```bash
python3 scripts/bootstrap_hermes_cron.py --venture <name>           # dry run
python3 scripts/bootstrap_hermes_cron.py --venture <name> --apply
scripts/venture.sh <name> exec hermes hermes cron list
```
After changing prompts or channel IDs: remove each job (`... exec -T hermes hermes cron remove <id> </dev/null`) then run `--apply` again (it skips names that exist).

## 6. First run and the approval loop
```bash
scripts/venture.sh <name> exec -d hermes hermes cron run monday_diagnose_and_pipeline
```
A card appears in #sales-approvals as the bot. React with a check mark to approve, then promote that run's leads:
```bash
scripts/venture.sh <name> exec hermes python scripts/approve_leads.py <run_id>
```
Tuesday, Daily and Friday read only `workspace/approved/leads.csv` and honor `workspace/suppression_list.csv`.
Re-running a job soon after its last run makes the agent skip posting ("duplicate fire"); test Slack by DMing the bot instead.

## Before any email
Set a real `SENDER_DOMAIN`, then `python3 scripts/check_dns.py` until SPF, DKIM and DMARC pass. Warm the mailbox up.

## Troubleshooting
| Symptom | Cause and fix |
|---|---|
| Write denied or files owned by root | `sudo scripts/post_deploy.sh <name>` (chown to uid 10000) |
| Cards land in the wrong workspace | `hermes connectors list`: a Slack account is linked; run post_deploy.sh (Connections off) |
| Card appears under your name | same cause: it was posted by a Portal connector, not the bot |
| Bot ignores you | your member ID is not in SLACK_ALLOWED_USERS |
| Bot cannot post in a channel | `/invite @<bot>` in that channel |
| `hermes cron run` seems frozen | it blocks by design; use `exec -d`, and `hermes cron cancel <name>` |
| Unexpected posts from an old install | `crontab -l` for legacy entries from earlier setups |

## Layout notes
The original single-venture layout (root `.env`, `./hermes-data`) still works unchanged:
the compose defaults match it. New ventures use `ventures/<name>/` and `scripts/venture.sh`.

## Updates
```bash
git pull && scripts/venture.sh <name> pull && scripts/venture.sh <name> up -d
```
