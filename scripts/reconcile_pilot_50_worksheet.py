"""Reconcile the human worksheet into a protected canonical pilot copy."""

import argparse
import json
import logging
from pathlib import Path

from src.data.pilot_50_reconciliation import (
    DEFAULT_AUDIT_LOG,
    DEFAULT_CHECKLIST,
    DEFAULT_PILOT,
    DEFAULT_RECONCILED,
    DEFAULT_WORKSHEET,
    reconcile_pilot_50,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create non-destructive reconciled pilot outputs; source worksheets "
            "and pilot files are read-only."
        )
    )
    parser.add_argument("--worksheet", type=Path, default=DEFAULT_WORKSHEET)
    parser.add_argument("--pilot", type=Path, default=DEFAULT_PILOT)
    parser.add_argument("--reconciled", type=Path, default=DEFAULT_RECONCILED)
    parser.add_argument("--audit-log", type=Path, default=DEFAULT_AUDIT_LOG)
    parser.add_argument("--checklist", type=Path, default=DEFAULT_CHECKLIST)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        result = reconcile_pilot_50(
            worksheet_path=args.worksheet,
            pilot_path=args.pilot,
            reconciled_path=args.reconciled,
            audit_log_path=args.audit_log,
            checklist_path=args.checklist,
        )
    except (FileExistsError, FileNotFoundError, OSError, ValueError) as error:
        logging.error("Could not reconcile pilot worksheet: %s", error)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
