from dataclasses import dataclass
from typing import List
from app.triage import TriageResult
from app.retrieval import KBItem


@dataclass
class ResponseDraft:
    ticket_id: str
    message: str
    used_kb_ids: List[str]
    confidence: float


def build_response(triage: TriageResult, kb_items: List[KBItem]) -> ResponseDraft:
    """
    Deterministic “agent-like” responder.
    Later this will be replaced by an LLM with a strict contract.
    """

    if triage.decision != "auto_reply":
        return ResponseDraft(
            ticket_id=triage.ticket_id,
            message="Your issue has been escalated to our support team.",
            used_kb_ids=[],
            confidence=0.9,
        )

    if not kb_items:
        return ResponseDraft(
            ticket_id=triage.ticket_id,
            message="We need more details to assist you. Please describe the issue again.",
            used_kb_ids=[],
            confidence=0.4,
        )

    kb = kb_items[0]

    message = (
        f"Here are the next steps based on our support guide:\n"
        f"{kb.content}"
    )

    return ResponseDraft(
        ticket_id=triage.ticket_id,
        message=message,
        used_kb_ids=[kb.id],
        confidence=0.75,
    )
