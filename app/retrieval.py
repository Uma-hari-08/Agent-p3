from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class KBItem:
    id: str
    title: str
    content: str
    tags: list[str]


def simple_retrieve(query: str, kb: List[KBItem], top_k: int = 2) -> List[KBItem]:
    """
    Simple deterministic retrieval:
    scores KB items by number of tag matches in the query.
    """
    q = (query or "").lower()
    scored: list[tuple[int, KBItem]] = []

    for item in kb:
        score = sum(1 for tag in item.tags if tag.lower() in q)
        if score > 0:
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]
