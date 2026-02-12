import pytest
from pydantic import ValidationError

from app.schemas import Ticket, TriageResult


def test_ticket_rejects_unknown_fields():
    payload = {
        "ticket_id": "T1",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "login issue",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "unknown_field": "nope",
    }
    with pytest.raises(ValidationError):
        Ticket.model_validate(payload)


def test_ticket_rejects_bad_platform():
    payload = {
        "ticket_id": "T1",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "login issue",
        "app_version": "1.0",
        "platform": "windows-phone",
        "locale": "en-GB",
    }
    with pytest.raises(ValidationError):
        Ticket.model_validate(payload)


def test_ticket_accepts_minimal_valid():
    payload = {
        "ticket_id": "TCK1",   # <-- fix: at least 3 chars
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "I cannot login. OTP not coming.",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [],
        "logs": [],
    }
    t = Ticket.model_validate(payload)
    assert t.platform == "web"
    assert t.ticket_id == "TCK1"



def test_triage_result_escalation_requires_reason():
    bad = {
        "ticket_id": "T1",
        "issue_type": "other",
        "severity": "P3",
        "confidence": 0.5,
        "action_plan": ["Ask for details"],
        "escalation_required": True,
        "escalation_reason": "",
        "evidence": {
            "telemetry_summary": "x",
            "key_log_lines": [],
            "retrieved_docs": [],
        },
    }
    with pytest.raises(ValidationError):
        TriageResult.model_validate(bad)
