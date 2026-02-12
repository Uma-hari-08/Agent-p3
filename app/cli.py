import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError
from app.normalization import normalize_ticket

from app.schemas import Ticket
from app.pipeline_stub import triage_stub


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticket", required=True)
    args = parser.parse_args()

    try:
        path = Path(args.ticket)

        if not path.exists():
            print(f"ERROR: File not found: {path.resolve()}", file=sys.stderr)
            sys.exit(2)

        raw = path.read_text(encoding="utf-8").strip()

        if not raw:
            print(
                f"ERROR: File is empty or whitespace: {path.resolve()}",
                file=sys.stderr,
            )
            sys.exit(3)

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON in {path.resolve()}", file=sys.stderr)
            print(f"Reason: {e}", file=sys.stderr)
            print(f"First 120 chars: {repr(raw[:120])}", file=sys.stderr)
            sys.exit(3)

        ticket = Ticket.model_validate(payload)
        ticket = normalize_ticket(ticket)
        result = triage_stub(ticket)
        print(result.model_dump_json(indent=2))

    except ValidationError as e:
        print("ERROR: Schema validation failed:", file=sys.stderr)
        print(e, file=sys.stderr)
        sys.exit(4)
    except Exception as e:
        print(f"ERROR: Unexpected failure: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
