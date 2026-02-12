import json
from pathlib import Path

from app.io import load_tickets_jsonl
from app.triage import triage_ticket


def _load_golden(path: str):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rows.append(json.loads(line))
    return rows


def test_golden_set_triage_accuracy_reasonable():
    # Load tickets into a dict by ticket_id
    tickets = load_tickets_jsonl("data/tickets.jsonl")
    tickets_by_id = {t.ticket_id: t for t in tickets}

    golden = _load_golden("data/golden_set.jsonl")
    assert len(golden) == 15

    cat_ok = 0
    sev_ok = 0
    dec_ok = 0

    for g in golden:
        tid = g["ticket_id"]
        t = tickets_by_id[tid]
        tri = triage_ticket(t)

        if tri.category == g["expected_category"]:
            cat_ok += 1
        if tri.severity == g["expected_severity"]:
            sev_ok += 1
        if tri.decision == g["expected_decision"]:
            dec_ok += 1

    # These thresholds are adjustable. Start loose, tighten later.
    assert cat_ok >= 10
    assert dec_ok >= 10
    assert sev_ok >= 8
