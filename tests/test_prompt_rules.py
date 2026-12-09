import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bootstrap_hermes_cron as b  # noqa: E402

CFG = b.parse_schedule((ROOT / "config" / "schedule.yaml").read_text())


def prompt(name):
    job = [j for j in CFG["jobs"] if j["name"] == name][0]
    return b.build_prompt(job, CFG, {})


def test_every_job_protects_approved_list_and_suppression():
    for job in CFG["jobs"]:
        text = b.build_prompt(job, CFG, {})
        assert "Never write to workspace/approved/" in text
        assert "workspace/suppression_list.csv" in text


def test_monday_enriches_and_later_jobs_use_approved_leads():
    monday = prompt("monday_diagnose_and_pipeline")
    assert "named buyer" in monday
    assert "workspace/approved/leads.csv" not in monday
    for name in ("tuesday_position_and_messaging", "daily_replies_and_linkedin", "friday_performance_and_evolution"):
        text = prompt(name)
        assert "workspace/approved/leads.csv" in text
        assert "do not fall back to older staging runs" in text
