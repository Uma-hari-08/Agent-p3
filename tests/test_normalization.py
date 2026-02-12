from app.schemas import Ticket
from app.normalization import normalize_ticket, redact_pii


def test_redact_email_and_phone():
    text = "Contact me at uma@test.com or +44 7700 900123"
    out = redact_pii(text)
    assert "[REDACTED_EMAIL]" in out
    assert "[REDACTED_PHONE]" in out


def test_normalize_caps_and_sorts():
    payload = {
        "ticket_id": "TCK-2001",
        "user_id_hash": "12345678",
        "timestamp": "2026-02-05T10:00:00Z",
        "free_text": "Email is x@y.com " + ("a" * 4500),
        "app_version": "1.0",
        "platform": "web",
        "locale": "en-GB",
        "user_events": [
            {"event": "b", "ts": "2026-02-05T10:05:00Z", "metadata": {}},
            {"event": "a", "ts": "2026-02-05T10:01:00Z", "metadata": {}}
        ],
        "logs": [
            {"service": "auth", "level": "error", "code": "X", "msg": "call me +44 7700 900123", "ts": "2026-02-05T10:02:00Z"},
            {"service": "auth", "level": "info", "code": None, "msg": "ok", "ts": "2026-02-05T10:01:00Z"}
        ]
    }
    t = Ticket.model_validate(payload)
    n = normalize_ticket(t)

    # free_text capped + redacted
    assert len(n.free_text) == 3000
    assert "[REDACTED_EMAIL]" in n.free_text

    # events sorted
    assert [e.event for e in n.user_events] == ["a", "b"]

    # log levels uppercased + phone redacted
    assert n.logs[0].level in ("INFO", "ERROR")
    assert "[REDACTED_PHONE]" in n.logs[1].msg or "[REDACTED_PHONE]" in n.logs[0].msg
