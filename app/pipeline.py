from __future__ import annotations
from dataclasses import dataclass
from typing import List

from app.schemas import Ticket
from app.triage import triage_ticket, TriageResult
from app.retrieval import KBItem, simple_retrieve
from app.responder import ResponseDraft, build_response


@dataclass(frozen=True)
class PipelineOutput:
    triage: TriageResult
    kb_items: List[KBItem]
    response: ResponseDraft


def run_pipeline(ticket: Ticket, kb: List[KBItem]) -> PipelineOutput:
    triage = triage_ticket(ticket)
    kb_items = simple_retrieve(triage.query, kb)
    response = build_response(triage, kb_items)
    return PipelineOutput(triage=triage, kb_items=kb_items, response=response)
