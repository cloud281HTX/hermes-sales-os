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
