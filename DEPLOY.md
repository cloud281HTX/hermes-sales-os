# Deploy to a VPS (Hostinger, Ubuntu, 4 GB+ RAM)

Nothing sends to prospects automatically: the Worker only writes drafts to `workspace/staging/`,
and the Checker posts an approval card to Slack. You approve; you send.

## 1. Server (once)
```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER   # log out and back in
```
Firewall: allow SSH only. Do not open any Hermes port.

## 2. Get the code and set secrets
```bash
git clone <your-repo-url> hermes-sales-os && cd hermes-sales-os
cp .env.example .env
nano .env        # set ACTIVE_PACK=a5 and the SLACK_* ids; never commit this file
mkdir -p hermes-data workspace
```

## 3. Configure Hermes (once, interactive)
```bash
docker compose run --rm hermes setup
```
The wizard asks for your model key and Slack tokens and stores them in `hermes-data/.env`.

## 4. Start and register the schedule
```bash
docker compose up -d
python3 scripts/bootstrap_hermes_cron.py            # dry run: review the 4 jobs
python3 scripts/bootstrap_hermes_cron.py --apply    # create them (safe to re-run)
docker compose exec hermes hermes cron list
```

## 5. Test without waiting for Monday
```bash
docker compose exec hermes hermes cron run monday_diagnose_and_pipeline
docker compose logs -f hermes
```
Expect an approval card in `#sales-approvals`. Emergency stop: `docker compose exec hermes hermes pause`.

## Updates
```bash
git pull && docker compose pull && docker compose up -d
```
