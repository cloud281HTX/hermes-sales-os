import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bootstrap_hermes_cron as b  # noqa: E402
import new_venture as nv  # noqa: E402
import set_secret as ss  # noqa: E402


@pytest.fixture
def fake_root(tmp_path):
    (tmp_path / "ventures").mkdir()
    shutil.copy(ROOT / "ventures" / "_template.env", tmp_path / "ventures" / "_template.env")
    (tmp_path / "slack").mkdir()
    shutil.copy(ROOT / "slack" / "app-manifest.json", tmp_path / "slack" / "app-manifest.json")
    shutil.copytree(ROOT / "packs" / "_template", tmp_path / "packs" / "_template")
    return tmp_path


def test_scaffold_creates_everything(fake_root):
    vdir = nv.scaffold("bedrock", root=fake_root, timezone="America/New_York")
    env = (vdir / ".env").read_text()
    assert "VENTURE=bedrock" in env
    assert "ACTIVE_PACK=bedrock" in env
    assert "VENTURE_TIMEZONE=America/New_York" in env
    assert "DATA_DIR=./ventures/bedrock/hermes-data" in env
    assert "__" not in env
    assert (vdir / ".env").stat().st_mode & 0o777 == 0o600
    assert (vdir / "workspace" / "suppression_list.csv").read_text().startswith("email,")
    assert (vdir / "workspace" / "approved").is_dir()
    assert (fake_root / "packs" / "bedrock" / "company-profile.md").is_file()
    manifest = json.loads((vdir / "slack-app-manifest.json").read_text())
    assert manifest["display_information"]["name"] == "Bedrock Hermes"


def test_scaffold_refuses_overwrite(fake_root):
    nv.scaffold("bedrock", root=fake_root)
    with pytest.raises(FileExistsError):
        nv.scaffold("bedrock", root=fake_root)


@pytest.mark.parametrize("bad", ["A5", "../x", "x", "5a", "a b", "a" * 40])
def test_scaffold_rejects_bad_names(fake_root, bad):
    with pytest.raises(ValueError):
        nv.scaffold(bad, root=fake_root)


def test_compose_is_parameterised_with_legacy_defaults():
    text = (ROOT / "docker-compose.yml").read_text()
    for token in ("${ENV_FILE:-.env}", "${DATA_DIR:-./hermes-data}", "${WORKSPACE_DIR:-./workspace}",
                  "${EVOLUTION_DIR:-./evolution}", "${HERMES_CONTAINER:-hermes}"):
        assert token in text
    assert "ports:" not in text


def test_gitignore_protects_venture_secrets():
    text = (ROOT / ".gitignore").read_text()
    assert "ventures/*" in text
    assert "!ventures/_template.env" in text


def test_manifest_is_a_socket_mode_bot():
    m = json.loads((ROOT / "slack" / "app-manifest.json").read_text())
    assert m["settings"]["socket_mode_enabled"] is True
    assert "chat:write" in m["oauth_config"]["scopes"]["bot"]


def test_post_deploy_disables_connections_everywhere():
    text = (ROOT / "scripts" / "post_deploy.sh").read_text()
    assert "tools disable connections" in text
    for platform in ("cli", "slack", "cron"):
        assert platform in text


def test_set_value_replaces_and_validates(tmp_path):
    f = tmp_path / ".env"
    f.write_text("SLACK_BOT_TOKEN=\nOTHER=1\n")
    ss.set_value(f, "SLACK_BOT_TOKEN", "xoxb-abc")
    assert f.read_text() == "SLACK_BOT_TOKEN=xoxb-abc\nOTHER=1\n"
    with pytest.raises(ValueError):
        ss.set_value(f, "SLACK_APP_TOKEN", "xoxb-wrong")
    with pytest.raises(ValueError):
        ss.set_value(f, "lowercase", "v")
    with pytest.raises(ValueError):
        ss.set_value(f, "OTHER", "has space")
    ss.set_value(f, "NEW_KEY", "v")
    assert f.read_text().endswith("NEW_KEY=v\n")


def test_bootstrap_venture_dry_run_uses_venture_settings(fake_root, monkeypatch, capsys):
    vdir = nv.scaffold("bedrock", root=fake_root, timezone="America/New_York")
    ss.set_value(vdir / ".env", "SLACK_CHANNEL_APPROVALS", "C111")
    monkeypatch.setattr(b, "ROOT", fake_root)
    monkeypatch.setattr(b, "EXEC", list(b.EXEC))
    code = b.main(["--venture", "bedrock", "--schedule", str(ROOT / "config" / "schedule.yaml")])
    out = capsys.readouterr().out
    assert code == 0
    assert "America/New_York" in out
    assert "C111" in out
    assert "packs/bedrock/company-profile.md" in out
    assert "-p" in b.EXEC and "bedrock" in b.EXEC
