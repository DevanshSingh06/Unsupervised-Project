"""Apply supplied reviewer sign-off to a new finalized pilot copy."""

import argparse
import json
import logging
from pathlib import Path

from src.data.pilot_50_reconciliation import (
    DEFAULT_FINALIZED,
    DEFAULT_RECONCILED,
    DEFAULT_AUDIT_LOG,
    DEFAULT_CHECKLIST,
    DEFAULT_PILOT,
    finalize_pilot_50_signoff,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Apply explicit human sign-off to a new file without changing "
            "the original worksheet, pilot, or AI proposals."
        )
    )
    parser.add_argument("--reviewer-id", required=True)
    parser.add_argument("--review-date", required=True, help="YYYY-MM-DD")
    parser.add_argument(
        "--tidal-surge-category",
        required=True,
        choices=("Storm surge", "Other ocean/coastal hazard"),
    )
    parser.add_argument("--reconciled", type=Path, default=DEFAULT_RECONCILED)
    parser.add_argument("--source-pilot", type=Path, default=DEFAULT_PILOT)
    parser.add_argument("--finalized", type=Path, default=DEFAULT_FINALIZED)
    parser.add_argument("--audit-log", type=Path, default=DEFAULT_AUDIT_LOG)
    parser.add_argument("--checklist", type=Path, default=DEFAULT_CHECKLIST)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        result = finalize_pilot_50_signoff(
            reviewer_id=args.reviewer_id,
            review_date=args.review_date,
            tidal_surge_category=args.tidal_surge_category,
            reconciled_path=args.reconciled,
            source_pilot_path=args.source_pilot,
            finalized_path=args.finalized,
            audit_log_path=args.audit_log,
            checklist_path=args.checklist,
        )
    except (FileExistsError, FileNotFoundError, OSError, ValueError) as error:
        logging.error("Could not finalize pilot sign-off: %s", error)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
