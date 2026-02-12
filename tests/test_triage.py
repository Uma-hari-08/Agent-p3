from app.schemas import Ticket
from app.triage import triage_ticket


def test_evidence_pack_contains_redactions_not_raw_pii():
    payload = {
        "ticket_id": "TCK-4001",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "email me at uma@test.com call +44 7700 900123",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [],
        "logs": []
    }
    r = triage_ticket(Ticket.model_validate(payload))
    assert "uma@test.com" not in r.evidence_pack
    assert "+44 7700 900123" not in r.evidence_pack
    assert "[REDACTED_EMAIL]" in r.evidence_pack
    assert "[REDACTED_PHONE]" in r.evidence_pack


def test_mixed_issue_is_deterministic_category():
    payload = {
        "ticket_id": "TCK-4002",
        "user_id_hash": "abcdefgh",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "I can't login and also I got charged twice",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [],
        "logs": []
    }
    r = triage_ticket(Ticket.model_validate(payload))
    assert r.category == "login"


def test_evidence_pack_log_and_event_order_stable():
    payload = {
        "ticket_id": "TCK-4003",
        "user_id_hash": "deadbeef",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "App crash",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [
            {"event": "b", "ts": "2026-02-05T10:05:00Z", "metadata": {}},
            {"event": "a", "ts": "2026-02-05T10:01:00Z", "metadata": {}},
        ],
        "logs": [
            {"service": "auth", "level": "info", "code": None, "msg": "ok", "ts": "2026-02-05T10:03:00Z"},
            {"service": "auth", "level": "error", "code": "X", "msg": "boom", "ts": "2026-02-05T10:02:00Z"},
        ],
    }

    r = triage_ticket(Ticket.model_validate(payload))
    lines = r.evidence_pack.splitlines()

    a_idx = next(i for i, line in enumerate(lines) if line.endswith("| a"))
    b_idx = next(i for i, line in enumerate(lines) if line.endswith("| b"))
    assert a_idx < b_idx

    boom_idx = next(i for i, line in enumerate(lines) if line.endswith("| boom"))
    ok_idx = next(i for i, line in enumerate(lines) if line.endswith("| ok"))
    assert boom_idx < ok_idx
