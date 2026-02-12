from __future__ import annotations
import json
from pathlib import Path
from typing import List

from app.schemas import Ticket
from app.retrieval import KBItem


def load_tickets_jsonl(path: str | Path) -> List[Ticket]:
    p = Path(path)
    tickets: List[Ticket] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        tickets.append(Ticket.model_validate(obj))
    return tickets


def load_kb_jsonl(path: str | Path) -> List[KBItem]:
    p = Path(path)
    items: List[KBItem] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        items.append(KBItem(**obj))
    return items
