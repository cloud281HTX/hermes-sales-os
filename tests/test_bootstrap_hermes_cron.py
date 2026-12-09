"""Tests for scripts/bootstrap_hermes_cron.py (schedule.yaml -> Hermes cron jobs)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import bootstrap_hermes_cron as b  # noqa: E402

SCHEDULE = ROOT / "config" / "schedule.yaml"
JOB_NAMES = [
    "monday_diagnose_and_pipeline",
    "tuesday_position_and_messaging",
    "daily_replies_and_linkedin",
    "friday_performance_and_evolution",
]


@pytest.fixture
def cfg():
    return b.parse_schedule(SCHEDULE.read_text())


def test_parses_all_jobs(cfg):
    assert [j["name"] for j in cfg["jobs"]] == JOB_NAMES
    assert b.expand(cfg["timezone"], {}) == "America/Chicago"
    assert cfg["jobs"][0]["cron"] == "0 8 * * 1"
    assert cfg["jobs"][3]["post_hook"].startswith("python evolution/evolve_skills.py")


def test_active_pack_default_and_override(cfg):
    assert "packs/b2b-agency/" in b.build_prompt(cfg["jobs"][0], cfg, {})
    assert "packs/a5/" in b.build_prompt(cfg["jobs"][0], cfg, {"ACTIVE_PACK": "a5"})


def test_prompt_is_staging_only_with_checker(cfg):
    prompt = b.build_prompt(cfg["jobs"][2], cfg, {"SLACK_CHANNEL_APPROVALS": "C123"})
    assert "Never send email" in prompt
    assert "Checker" in prompt
    assert "C123" in prompt


def test_commands_shape(cfg):
    cmds = b.build_commands(cfg, {})
    assert len(cmds) == 4
    for cmd in cmds:
        assert cmd[:3] == ["hermes", "cron", "create"]
        assert "--workdir" in cmd and "/app" in cmd and "--timezone" in cmd


def test_dry_run_runs_nothing(monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise AssertionError("dry run must not run commands")

    monkeypatch.setattr(subprocess, "run", boom)
    assert b.main(["--env-file", "/nonexistent"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "PASS"
    assert len(out["details"]["commands"]) == 4


def test_apply_skips_existing_jobs(monkeypatch, capsys):
    def fake(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout="monday_diagnose_and_pipeline\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake)
    assert b.main(["--apply", "--env-file", "/nonexistent"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["details"]["skipped"] == ["monday_diagnose_and_pipeline"]
    assert len(out["details"]["created"]) == 3
