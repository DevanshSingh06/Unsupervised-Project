"""Validate annotation pilot fields and source-record traceability."""

import argparse
import json
import logging
from pathlib import Path

from src.data.annotation_pilot import (
    DEFAULT_NORMALIZED,
    DEFAULT_PILOT,
    DEFAULT_QUEUE,
    DEFAULT_RAW_DIR,
    validate_annotation_pilot,
)
from src.data.pilot_50_reconciliation import (
    DEFAULT_RECONCILED,
    validate_reconciled_pilot,
)
from src.data.remaining_annotation_queue import (
    CALIBRATION_SIZE,
    DEFAULT_CALIBRATION,
    DEFAULT_REMAINING,
    REMAINING_SIZE,
    validate_blinded_annotation_file,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a pilot or blinded post-pilot annotation queue."
    )
    parser.add_argument(
        "--mode",
        choices=("pilot", "reconciled", "remaining", "calibration"),
        default="pilot",
        help=(
            "Validate the original pilot, reconciled pilot, complete remaining "
            "queue, or blinded calibration subset."
        ),
    )
    parser.add_argument(
        "pilot_csv",
        nargs="?",
        type=Path,
        help="CSV to validate; defaults depend on --mode.",
    )
    parser.add_argument(
        "--source-pilot",
        type=Path,
        default=DEFAULT_PILOT,
        help="Immutable source pilot used by --mode reconciled.",
    )
    parser.add_argument(
        "--source-queue",
        type=Path,
        default=DEFAULT_QUEUE,
        help="Full 807-record source annotation queue for remaining modes.",
    )
    parser.add_argument(
        "--normalized",
        type=Path,
        default=DEFAULT_NORMALIZED,
        help="Normalized source CSV used to resolve provenance.",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Directory containing the preserved original NDJSON event files.",
    )
    parser.add_argument(
        "--allow-reviewed",
        action="store_true",
        help="Allow canonical human_reviewed rows in remaining/calibration modes.",
    )
    parser.add_argument(
        "--expected-reviewed",
        type=int,
        help="Require this number of human_reviewed rows in remaining/calibration modes.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.mode == "reconciled":
            result = validate_reconciled_pilot(
                args.pilot_csv or DEFAULT_RECONCILED, args.source_pilot
            )
        elif args.mode in ("remaining", "calibration"):
            is_calibration = args.mode == "calibration"
            default_path = DEFAULT_CALIBRATION if is_calibration else DEFAULT_REMAINING
            result = validate_blinded_annotation_file(
                args.pilot_csv or default_path,
                queue_path=args.source_queue,
                pilot_path=args.source_pilot,
                normalized_path=args.normalized,
                expected_rows=CALIBRATION_SIZE if is_calibration else REMAINING_SIZE,
                full_remaining_path=(
                    DEFAULT_REMAINING if is_calibration else None
                ),
                allow_human_reviewed=args.allow_reviewed,
                expected_reviewed_rows=args.expected_reviewed,
            )
        else:
            result = validate_annotation_pilot(
                args.pilot_csv or DEFAULT_PILOT, args.normalized, args.raw_dir
            )
    except (FileNotFoundError, OSError, ValueError) as error:
        logging.error("Could not validate annotation pilot: %s", error)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["validation_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
