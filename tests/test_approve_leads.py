import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import approve_leads as al  # noqa: E402

ROWS = [
    {"company": "Pond", "email": "a@pond.ai", "score": "100"},
    {"company": "Quiet", "email": "b@quiet.com", "score": "78"},
    {"company": "Scorecard", "email": "c@scorecard.io", "score": "94"},
]


def make_run(ws, run, rows):
    d = ws / "staging" / run
    d.mkdir(parents=True)
    with (d / "leads_validated.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["company", "email", "score"])
        w.writeheader()
        w.writerows(rows)


def read(path):
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def test_approve_copies_and_drops_suppressed(tmp_path):
    make_run(tmp_path, "run-1", ROWS)
    (tmp_path / "suppression_list.csv").write_text("email,reason,added\nb@quiet.com,unsub,x\n@scorecard.io,domain,x\n")
    assert al.approve("run-1", tmp_path) == (1, 2)
    assert [r["company"] for r in read(tmp_path / "approved" / "leads.csv")] == ["Pond"]
    assert "run-1" in (tmp_path / "approved" / "APPROVED_FROM.txt").read_text()


def test_second_approval_archives_previous(tmp_path):
    make_run(tmp_path, "run-1", ROWS)
    make_run(tmp_path, "run-2", ROWS[:1])
    al.approve("run-1", tmp_path)
    al.approve("run-2", tmp_path)
    assert len(read(tmp_path / "approved" / "leads.csv")) == 1
    assert len(list((tmp_path / "approved" / "archive").glob("leads-*.csv"))) == 1


def test_missing_run_and_bad_id_fail(tmp_path):
    with pytest.raises(FileNotFoundError):
        al.approve("nope-123", tmp_path)
    with pytest.raises(ValueError):
        al.approve("../etc", tmp_path)


def test_everything_suppressed_refuses(tmp_path):
    make_run(tmp_path, "run-1", ROWS[:1])
    (tmp_path / "suppression_list.csv").write_text("email,reason,added\na@pond.ai,x,y\n")
    with pytest.raises(ValueError):
        al.approve("run-1", tmp_path)
    assert not (tmp_path / "approved" / "leads.csv").exists()
