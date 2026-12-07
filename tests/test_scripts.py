import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_script(script_rel: str, args: list[str]):
    proc = subprocess.run(
        [sys.executable, str(ROOT / script_rel), *args],
        capture_output=True,
        text=True,
    )
    return proc.returncode, json.loads(proc.stdout)


def test_dedupe_and_validate(tmp_path):
    out_csv = tmp_path / "clean.csv"
    code, payload = run_script(
        "scripts/dedupe_and_validate.py",
        ["--input", str(ROOT / "examples/sample-leads.csv"), "--output", str(out_csv)],
    )
    assert code == 0
    assert payload["status"] == "PASS"
    assert payload["details"]["kept"] == 2
    assert payload["details"]["dropped_dupe"] == 1
    assert payload["details"]["dropped_invalid"] == 1
    assert payload["details"]["dropped_low_score"] == 1


def test_qa_linter_pass():
    code, payload = run_script(
        "scripts/qa_linter.py",
        ["--input", str(ROOT / "examples/sample-draft.json")],
    )
    assert code == 0
    assert payload["status"] == "PASS"


def test_qa_linter_catches_spam_and_length(tmp_path):
    bad_draft = tmp_path / "bad.json"
    bad_draft.write_text(json.dumps({
        "step": 1,
        "subject": "This is a revolutionary free game-changer offer for you",
        "body": "Hope this finds you well! Check out https://example.com for a guaranteed win."
    }))
    code, payload = run_script("scripts/qa_linter.py", ["--input", str(bad_draft)])
    assert code == 1
    assert payload["status"] == "FAIL"
    assert len(payload["details"]["errors"]) >= 3


def test_calc_metrics():
    code, payload = run_script(
        "scripts/calc_metrics.py",
        ["--input", str(ROOT / "examples/sample-metrics.csv")],
    )
    assert code == 0
    verdicts = {r["sequence"]: r["verdict"] for r in payload["details"]["scorecard"]}
    assert verdicts["seq-a-hiring-trigger"] == "KEEP / SCALE"
    assert verdicts["seq-b-generic-pain"] == "KILL / ITERATE"
    assert verdicts["seq-c-new-test"] == "HOLD (Insufficient Sample)"


# --- notify_slack.py -------------------------------------------------------

import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

GOOD_SEQUENCE = {
    "campaign": "test-campaign",
    "openers_ab": {"variant_a": "Saw you are hiring a {{role}}."},
    "emails": [
        {"step": 1, "day": 1, "subject": "{{role}} search", "body": "{{first_name}} - short plain note. Open to a quick look?"},
        {"step": 2, "day": 4, "subject": "Re: {{role}} search", "body": "{{first_name}} - following up on the {{role}} seat."},
    ],
}


def run_notify(args: list[str], env: dict | None = None):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/notify_slack.py"), *args],
        capture_output=True,
        text=True,
        env={**os.environ, "SLACK_BOT_TOKEN": "", "SLACK_CHANNEL_APPROVALS": "", **(env or {})},
    )
    return proc.returncode, json.loads(proc.stdout)


def write_seq(tmp_path, seq) -> Path:
    path = tmp_path / "run-01" / "sequence.json"
    path.parent.mkdir()
    path.write_text(json.dumps(seq))
    return path


class _FakeSlack(BaseHTTPRequestHandler):
    response: dict = {"ok": True, "channel": "C123", "ts": "111.222"}
    received: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _FakeSlack.received.append({"auth": self.headers["Authorization"], **body})
        payload = json.dumps(_FakeSlack.response).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *a):
        pass


def fake_slack(response: dict):
    _FakeSlack.response = response
    _FakeSlack.received = []
    server = HTTPServer(("127.0.0.1", 0), _FakeSlack)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def test_notify_slack_dry_run(tmp_path):
    seq = write_seq(tmp_path, GOOD_SEQUENCE)
    code, payload = run_notify(["--input", str(seq), "--dry-run"])
    assert code == 0
    assert payload["status"] == "PASS"
    assert "Email 2 — Day 4" in payload["details"]["message"]


def test_notify_slack_refuses_failed_lint(tmp_path):
    bad = {**GOOD_SEQUENCE, "emails": [{"step": 1, "subject": "Hi", "body": "Free offer at https://example.com"}]}
    seq = write_seq(tmp_path, bad)
    code, payload = run_notify(["--input", str(seq), "--dry-run"])
    assert code == 1
    assert payload["status"] == "FAIL"


def test_notify_slack_missing_file_and_placeholder_token(tmp_path):
    code, payload = run_notify(["--input", str(tmp_path / "nope.json")])
    assert code == 2
    seq = write_seq(tmp_path, GOOD_SEQUENCE)
    code, payload = run_notify(
        ["--input", str(seq), "--env-file", str(tmp_path / "missing.env")],
        env={"SLACK_BOT_TOKEN": "xoxb-replace-me", "SLACK_CHANNEL_APPROVALS": "#x"},
    )
    assert code == 2
    assert "placeholder" in payload["summary"]


def test_notify_slack_posts_once(tmp_path):
    server, base = fake_slack({"ok": True, "channel": "C123", "ts": "111.222"})
    try:
        seq = write_seq(tmp_path, GOOD_SEQUENCE)
        env = {"SLACK_BOT_TOKEN": "xoxb-test", "SLACK_CHANNEL_APPROVALS": "#sales-approvals", "SLACK_API_BASE": base}
        code, payload = run_notify(["--input", str(seq)], env=env)
        assert code == 0
        assert payload["details"]["ts"] == "111.222"
        assert _FakeSlack.received[0]["auth"] == "Bearer xoxb-test"
        assert _FakeSlack.received[0]["channel"] == "#sales-approvals"
        assert (seq.parent / "slack_post.json").exists()
        # second run is blocked by the duplicate guard
        code, payload = run_notify(["--input", str(seq)], env=env)
        assert code == 2
        assert len(_FakeSlack.received) == 1
    finally:
        server.shutdown()


def test_notify_slack_api_errors(tmp_path):
    seq = write_seq(tmp_path, GOOD_SEQUENCE)
    for error, expected in [("not_in_channel", 2), ("ratelimited", 1)]:
        server, base = fake_slack({"ok": False, "error": error})
        try:
            env = {"SLACK_BOT_TOKEN": "xoxb-test", "SLACK_CHANNEL_APPROVALS": "#x", "SLACK_API_BASE": base}
            code, payload = run_notify(["--input", str(seq)], env=env)
            assert code == expected, error
            assert payload["details"]["error"] == error
        finally:
            server.shutdown()
