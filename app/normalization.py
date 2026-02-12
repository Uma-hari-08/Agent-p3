from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from app.schemas import Ticket, LogLine, UserEvent


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(\+?\d[\d\s().-]{7,}\d)\b")


def redact_pii(text: str) -> str:
    if not text:
        return text
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    return text


@dataclass(frozen=True)
class NormalizeConfig:
    max_free_text_chars: int = 3000
    max_logs: int = 200
    max_events: int = 200
    max_log_msg_chars: int = 300


def normalize_ticket(ticket: Ticket, cfg: NormalizeConfig = NormalizeConfig()) -> Ticket:
    # 1) trim + redact free text
    free_text = redact_pii(ticket.free_text.strip())
    free_text = free_text[: cfg.max_free_text_chars]

    # 2) normalize events (sort by time, cap count)
    events: List[UserEvent] = sorted(ticket.user_events, key=lambda e: e.ts)
    if len(events) > cfg.max_events:
        events = events[-cfg.max_events :]

    # 3) normalize logs (sort by time, cap count, redact msg, cap msg length)
    logs: List[LogLine] = sorted(ticket.logs, key=lambda l: l.ts)
    if len(logs) > cfg.max_logs:
        logs = logs[-cfg.max_logs :]

    cleaned_logs: List[LogLine] = []
    for l in logs:
        msg = redact_pii(l.msg.strip())
        msg = msg[: cfg.max_log_msg_chars]
        cleaned_logs.append(
            LogLine(
                service=l.service.strip(),
                level=l.level.strip().upper(),
                code=(l.code.strip() if l.code else None),
                msg=msg,
                ts=l.ts,
            )
        )

    # IMPORTANT: return a new Ticket (don’t mutate original)
    return Ticket(
        ticket_id=ticket.ticket_id.strip(),
        user_id_hash=ticket.user_id_hash.strip(),
        timestamp=ticket.timestamp,
        free_text=free_text,
        app_version=ticket.app_version.strip(),
        platform=ticket.platform,  # already validated/normalized
        locale=ticket.locale.strip(),
        exam_context=ticket.exam_context.strip() if ticket.exam_context else None,
        module=ticket.module.strip() if ticket.module else None,
        user_events=events,
        logs=cleaned_logs,
    )
