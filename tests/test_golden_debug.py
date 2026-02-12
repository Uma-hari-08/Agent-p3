import json
from pathlib import Path

from app.io import load_tickets_jsonl
from app.triage import triage_ticket


def _load_golden(path: str):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def test_print_golden_mismatches():
    tickets = load_tickets_jsonl("data/tickets.jsonl")
    tickets_by_id = {t.ticket_id: t for t in tickets}
    golden = _load_golden("data/golden_set.jsonl")

    mismatches = []
    for g in golden:
        t = tickets_by_id[g["ticket_id"]]
        tri = triage_ticket(t)
        if (tri.category != g["expected_category"] or
            tri.severity != g["expected_severity"] or
            tri.decision != g["expected_decision"]):
            mismatches.append((g, tri))

    # Print a clear report (pytest will show it on failure)
    report_lines = []
    for g, tri in mismatches:
        report_lines.append(
            f'{g["ticket_id"]}: '
            f'expected=({g["expected_category"]},{g["expected_severity"]},{g["expected_decision"]}) '
            f'got=({tri.category},{tri.severity},{tri.decision}) '
            f'reasons={tri.reasons}'
        )

    # Force output
    assert not mismatches, "\n" + "\n".join(report_lines)

