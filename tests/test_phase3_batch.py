from app.io import load_tickets_jsonl, load_kb_jsonl
from app.pipeline import run_pipeline


def test_phase3_runs_on_all_tickets():
    tickets = load_tickets_jsonl("data/tickets.jsonl")
    kb = load_kb_jsonl("data/kb.jsonl")

    assert len(tickets) == 50
    assert len(kb) == 20

    # Run pipeline on all tickets; should not crash
    outputs = [run_pipeline(t, kb) for t in tickets]
    assert len(outputs) == 50

    # Sanity checks
    for out in outputs:
        assert out.triage.ticket_id
        assert out.triage.category in ("login", "payment", "bug", "content", "account", "security", "unknown")
        assert out.triage.severity in ("P0", "P1", "P2", "P3")
        assert out.triage.decision in ("auto_reply", "human_escalation", "needs_more_info")
        assert isinstance(out.response.message, str) and len(out.response.message) > 0
