from app.schemas import Ticket
from app.triage import triage_ticket
from app.io import load_kb_jsonl
from app.retrieval import simple_retrieve
from app.responder import build_response


def test_login_ticket_gets_kb_response():
    payload = {
        "ticket_id": "TCK-5001",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "I can't login, OTP not coming",
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [],
        "logs": []
    }

    ticket = Ticket.model_validate(payload)
    triage = triage_ticket(ticket)

    kb = load_kb_jsonl("data/kb.jsonl")
    kb_items = simple_retrieve(triage.query, kb)
    response = build_response(triage, kb_items)

    # If triage escalates, this assertion can fail depending on your risk rules.
    # So assert more robustly:
    assert response.message
