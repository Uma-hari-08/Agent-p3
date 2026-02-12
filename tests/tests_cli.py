import json
import subprocess
import sys
from pathlib import Path


def test_cli_runs_ok(tmp_path: Path):
    ticket = {
        "ticket_id": "TCK-OK",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "I cannot login. OTP not coming.",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [],
        "logs": [],
    }
    p = tmp_path / "ticket.json"
    p.write_text(json.dumps(ticket), encoding="utf-8")

    cmd = [sys.executable, "-m", "app.cli", "--ticket", str(p)]
    result = subprocess.run(cmd, capture_output=True, text=True)

    assert result.returncode == 0
    out = json.loads(result.stdout)
    assert out["ticket_id"] == "TCK-OK"
    assert isinstance(out["action_plan"], list)
    assert len(out["action_plan"]) >= 1


def test_cli_schema_error(tmp_path: Path):
    bad = {"hello": "world"}
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad), encoding="utf-8")

    cmd = [sys.executable, "-m", "app.cli", "--ticket", str(p)]
    result = subprocess.run(cmd, capture_output=True, text=True)

    # Your cli.py returns 4 on schema validation failure (as I advised)
    assert result.returncode in (4,)
    assert "schema" in result.stderr.lower()
