"""Prepare and validate blinded annotation files for the post-pilot records."""

import csv
import random
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from src.data.annotation_pilot import (
    DEFAULT_NORMALIZED,
    DEFAULT_QUEUE,
    HUMAN_ANNOTATION_FIELDS,
    PILOT_FIELDS,
    SOURCE_DATASET_URL,
    _record_reference,
    _source_key,
)
from src.data.disaster_tweet_corpus_finalization import (
    EVENT_CONTEXT_LABELS,
    HAZARD_CATEGORIES,
    HUMAN_LABELS,
)
from src.data.disaster_tweet_corpus_source import PROJECT_ROOT


DEFAULT_PILOT = (
    PROJECT_ROOT / "data" / "processed" / "manual_review" / "pilot_50.csv"
)
DEFAULT_REMAINING = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "manual_review"
    / "remaining_757_annotation_queue.csv"
)
DEFAULT_CALIBRATION = (
    PROJECT_ROOT / "data" / "processed" / "manual_review" / "calibration_20_blind.csv"
)
REMAINING_SIZE = 757
PILOT_SIZE = 50
QUEUE_SIZE = 807
CALIBRATION_SIZE = 20
CALIBRATION_SEED = 20261201

COASTAL_FLOOD_CUES = re.compile(
    r"\b(coast(?:al|line)?|shore(?:line)?|tidal flood\w*|king tide|"
    r"storm surge|sea[- ]level|inundat\w*|seawater|marine flood\w*)\b",
    re.IGNORECASE,
)
HAB_CUES = re.compile(
    r"\b(harmful algal bloom|algal bloom|algae bloom|red[ -]tide|"
    r"toxic algae|cyanobacter\w*|sargassum|fish[ -]kill)\b",
    re.IGNORECASE,
)


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return reader.fieldnames, list(reader)


def _write_new_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=PILOT_FIELDS, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def _review_key(row: dict[str, str]) -> tuple[str, str, str]:
    return (
        row.get("Source file", ""),
        row.get("Source line number", ""),
        row.get("Original tweet text", ""),
    )


def _protect_numeric_id(candidate_id: str) -> str:
    value = candidate_id.strip()
    if re.fullmatch(r"\d+", value):
        return f"'{value}"
    if re.fullmatch(r"'\d+", value):
        return value
    return candidate_id


def partition_queue(
    queue_rows: list[dict[str, str]],
    pilot_rows: list[dict[str, str]],
    *,
    expected_queue_rows: int | None = QUEUE_SIZE,
    expected_pilot_rows: int | None = PILOT_SIZE,
) -> list[dict[str, str]]:
    """Return the queue complement after proving pilot inclusion and uniqueness."""
    if expected_queue_rows is not None and len(queue_rows) != expected_queue_rows:
        raise ValueError(
            f"Expected {expected_queue_rows} source queue rows; found {len(queue_rows)}."
        )
    if expected_pilot_rows is not None and len(pilot_rows) != expected_pilot_rows:
        raise ValueError(
            f"Expected {expected_pilot_rows} pilot rows; found {len(pilot_rows)}."
        )

    queue_keys = [_review_key(row) for row in queue_rows]
    pilot_keys = [_review_key(row) for row in pilot_rows]
    if len(set(queue_keys)) != len(queue_keys):
        raise ValueError("Source queue contains duplicate source/text records.")
    if len(set(pilot_keys)) != len(pilot_keys):
        raise ValueError("Pilot contains duplicate source/text records.")

    queue_key_set = set(queue_keys)
    pilot_key_set = set(pilot_keys)
    outside_queue = pilot_key_set - queue_key_set
    if outside_queue:
        raise ValueError(
            f"Pilot contains {len(outside_queue)} record(s) outside the source queue."
        )

    remaining = [row for row in queue_rows if _review_key(row) not in pilot_key_set]
    if len(queue_rows) != len(pilot_rows) + len(remaining):
        raise ValueError("Pilot and remaining queue do not form an exact partition.")
    return remaining


def _make_blinded_rows(
    queue_rows: list[dict[str, str]],
    normalized_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    normalized_by_key: dict[tuple[str, str], dict[str, str]] = {}
    for source in normalized_rows:
        key = (source.get("source_file", ""), source.get("source_line_number", ""))
        if key in normalized_by_key:
            raise ValueError(f"Normalized source has duplicate reference {key}.")
        normalized_by_key[key] = source

    blinded = []
    for source_row in queue_rows:
        key = _source_key(source_row)
        source = normalized_by_key.get(key)
        if source is None:
            raise ValueError(f"Queue source reference does not resolve: {key}.")
        if (
            source_row.get("Original tweet text", "") != source.get("report_text", "")
            or source_row.get("Candidate ID", "") != source.get("report_id", "")
            or source_row.get("Source event", "") != source.get("source_event", "")
        ):
            raise ValueError(f"Queue content differs from normalized source: {key}.")
        source_url = source.get("source_url", "")
        if source_url != SOURCE_DATASET_URL:
            raise ValueError(f"Unexpected source dataset URL for record: {key}.")

        source_file, line_number = key
        blinded.append(
            {
                "Candidate ID": _protect_numeric_id(
                    source_row.get("Candidate ID", "")
                ),
                "Source event": source_row.get("Source event", ""),
                "Original tweet text": source_row.get("Original tweet text", ""),
                "Human reviewer label": "",
                "Human hazard category": "",
                "Event-context label": "",
                "Reviewer notes": "",
                "Review status": "awaiting_human_review",
                "Human reviewer ID": "",
                "Human review date": "",
                "Source file": source_file,
                "Source line number": line_number,
                "Source dataset URL": source_url,
                "Source record reference": _record_reference(source_file, line_number),
            }
        )
    return blinded


def select_calibration_rows(
    remaining_rows: list[dict[str, str]],
    *,
    size: int = CALIBRATION_SIZE,
    seed: int = CALIBRATION_SEED,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Prioritize text-cue candidates, then fill the blind sample reproducibly."""
    if size < 1 or size > len(remaining_rows):
        raise ValueError(
            f"Calibration size {size} is invalid for {len(remaining_rows)} rows."
        )
    if len({_review_key(row) for row in remaining_rows}) != len(remaining_rows):
        raise ValueError("Calibration source contains duplicate records.")

    ordered = sorted(remaining_rows, key=_review_key)
    coastal_pool = [
        row
        for row in ordered
        if COASTAL_FLOOD_CUES.search(row.get("Original tweet text", ""))
    ]
    hab_pool = [
        row for row in ordered if HAB_CUES.search(row.get("Original tweet text", ""))
    ]

    rng = random.Random(seed)
    rng.shuffle(coastal_pool)
    rng.shuffle(hab_pool)
    rng.shuffle(ordered)
    selected: list[dict[str, str]] = []
    selected_keys: set[tuple[str, str, str]] = set()
    targets = (
        (hab_pool, min(10, len(hab_pool))),
        (coastal_pool, min(10, len(coastal_pool))),
    )
    for pool, target in targets:
        added = 0
        for row in pool:
            if len(selected) == size or added >= target:
                break
            key = _review_key(row)
            if key not in selected_keys:
                selected.append(row)
                selected_keys.add(key)
                added += 1

    for row in ordered:
        if len(selected) == size:
            break
        key = _review_key(row)
        if key not in selected_keys:
            selected.append(row)
            selected_keys.add(key)
    if len(selected) != size:
        raise ValueError(f"Could not select {size} calibration records.")

    selected_coastal = sum(
        bool(COASTAL_FLOOD_CUES.search(row.get("Original tweet text", "")))
        for row in selected
    )
    selected_hab = sum(
        bool(HAB_CUES.search(row.get("Original tweet text", ""))) for row in selected
    )
    return selected, {
        "coastal_flood_text_matches_available": len(coastal_pool),
        "harmful_algal_bloom_text_matches_available": len(hab_pool),
        "coastal_flood_text_matches_selected": selected_coastal,
        "harmful_algal_bloom_text_matches_selected": selected_hab,
        "calibration_seed": seed,
    }


def create_remaining_annotation_files(
    queue_path: Path = DEFAULT_QUEUE,
    pilot_path: Path = DEFAULT_PILOT,
    normalized_path: Path = DEFAULT_NORMALIZED,
    remaining_path: Path = DEFAULT_REMAINING,
    calibration_path: Path = DEFAULT_CALIBRATION,
    *,
    expected_queue_rows: int | None = QUEUE_SIZE,
    expected_pilot_rows: int | None = PILOT_SIZE,
    calibration_size: int = CALIBRATION_SIZE,
    seed: int = CALIBRATION_SEED,
) -> dict[str, Any]:
    """Create the blinded remainder and seeded calibration CSV without overwrite."""
    existing = [path for path in (remaining_path, calibration_path) if path.exists()]
    if existing:
        raise FileExistsError(
            "Refusing to overwrite existing blinded output(s): "
            + ", ".join(str(path) for path in existing)
        )

    queue_fields, queue_rows = _read_csv(queue_path)
    pilot_fields, pilot_rows = _read_csv(pilot_path)
    normalized_fields, normalized_rows = _read_csv(normalized_path)
    queue_required = {
        "Candidate ID",
        "Source event",
        "Original tweet text",
        "Source file",
        "Source line number",
    }
    if not queue_required.issubset(queue_fields):
        raise ValueError(
            f"Source queue is missing fields: {sorted(queue_required - set(queue_fields))}"
        )
    if not set(PILOT_FIELDS).issubset(pilot_fields):
        raise ValueError(
            f"Pilot is missing fields: {sorted(set(PILOT_FIELDS) - set(pilot_fields))}"
        )
    normalized_required = {
        "report_id",
        "report_text",
        "source_event",
        "source_file",
        "source_line_number",
        "source_url",
    }
    if not normalized_required.issubset(normalized_fields):
        raise ValueError(
            "Normalized source is missing fields: "
            f"{sorted(normalized_required - set(normalized_fields))}"
        )

    remaining_source = partition_queue(
        queue_rows,
        pilot_rows,
        expected_queue_rows=expected_queue_rows,
        expected_pilot_rows=expected_pilot_rows,
    )
    remaining_rows = _make_blinded_rows(remaining_source, normalized_rows)
    calibration_source, selection_stats = select_calibration_rows(
        remaining_rows, size=calibration_size, seed=seed
    )
    # Calibration rows are selected from the blinded remainder, so their
    # spreadsheet-safe IDs and blank human fields are already established.
    _write_new_csv(remaining_path, remaining_rows)
    _write_new_csv(calibration_path, calibration_source)
    return {
        "source_queue_rows": len(queue_rows),
        "pilot_rows": len(pilot_rows),
        "pilot_remaining_overlap": 0,
        "remaining_rows": len(remaining_rows),
        "partition_sum": len(pilot_rows) + len(remaining_rows),
        "calibration_rows": len(calibration_source),
        "remaining_output": str(remaining_path),
        "calibration_output": str(calibration_path),
        **selection_stats,
    }


def validate_blinded_annotation_file(
    annotation_path: Path,
    *,
    queue_path: Path = DEFAULT_QUEUE,
    pilot_path: Path = DEFAULT_PILOT,
    normalized_path: Path = DEFAULT_NORMALIZED,
    expected_rows: int,
    full_remaining_path: Path | None = None,
    expected_queue_rows: int = QUEUE_SIZE,
    expected_pilot_rows: int = PILOT_SIZE,
    expected_remainder_rows: int = REMAINING_SIZE,
    allow_human_reviewed: bool = False,
    expected_reviewed_rows: int | None = None,
) -> dict[str, Any]:
    """Validate blind or signed-off rows, provenance, and pilot exclusion."""
    errors: list[str] = []
    fieldnames, rows = _read_csv(annotation_path)
    if tuple(fieldnames) != PILOT_FIELDS:
        errors.append("CSV columns do not exactly match the canonical 14-column schema.")
    if len(rows) != expected_rows:
        errors.append(f"Expected {expected_rows} rows; found {len(rows)}.")

    _, queue_rows = _read_csv(queue_path)
    _, pilot_rows = _read_csv(pilot_path)
    _, normalized_rows = _read_csv(normalized_path)
    try:
        remaining_source = partition_queue(
            queue_rows,
            pilot_rows,
            expected_queue_rows=expected_queue_rows,
            expected_pilot_rows=expected_pilot_rows,
        )
    except ValueError as error:
        remaining_source = []
        errors.append(f"Source partition is invalid: {error}")

    source_by_review_key = {_review_key(row): row for row in remaining_source}
    pilot_keys = {_review_key(row) for row in pilot_rows}
    normalized_by_key = {
        (row.get("source_file", ""), row.get("source_line_number", "")): row
        for row in normalized_rows
    }
    expected_keys = set(source_by_review_key)

    if full_remaining_path is None:
        expected_records = remaining_source
        expected_keys = {_review_key(row) for row in expected_records}
        if (
            expected_rows == expected_remainder_rows
            and len(rows) == expected_remainder_rows
        ):
            actual_keys = {_review_key(row) for row in rows}
            if actual_keys != expected_keys:
                errors.append("Remaining file is not the exact source-queue complement.")
    else:
        _, full_rows = _read_csv(full_remaining_path)
        full_keys = {_review_key(row) for row in full_rows}
        if len(full_rows) != expected_remainder_rows or full_keys != expected_keys:
            errors.append("Full remaining file is not the exact source-queue complement.")
        expected_records = [
            source_by_review_key[key]
            for key in sorted({_review_key(row) for row in rows})
            if key in source_by_review_key
        ]
        actual_keys = {_review_key(row) for row in rows}
        if not actual_keys.issubset(full_keys):
            errors.append("Calibration contains a record outside the remaining file.")

    actual_keys = [_review_key(row) for row in rows]
    if len(set(actual_keys)) != len(actual_keys):
        errors.append("Annotation file contains duplicate source/text records.")
    overlap = set(actual_keys) & pilot_keys
    if overlap:
        errors.append(f"Annotation file overlaps the pilot by {len(overlap)} record(s).")

    source_by_key = {_review_key(row): row for row in expected_records}
    annotation_errors = 0
    provenance_mismatches = 0
    numeric_ids_not_protected = 0
    status_counts = Counter(row.get("Review status", "").strip() for row in rows)
    for row_number, row in enumerate(rows, start=2):
        source_key = _review_key(row)
        source_row = source_by_key.get(source_key)
        if source_row is None:
            provenance_mismatches += 1
            errors.append(f"Row {row_number}: source/text key is not an allowed record.")
            continue

        expected_id = _protect_numeric_id(source_row.get("Candidate ID", ""))
        if row.get("Candidate ID", "") != expected_id:
            provenance_mismatches += 1
            if re.fullmatch(r"\d+", row.get("Candidate ID", "").strip()):
                numeric_ids_not_protected += 1
            errors.append(f"Row {row_number}: Candidate ID does not match source.")

        if row.get("Source event", "") != source_row.get("Source event", ""):
            provenance_mismatches += 1
            errors.append(f"Row {row_number}: Source event does not match source.")

        source_file, line_number, _ = source_key
        normalized = normalized_by_key.get((source_file, line_number))
        if normalized is None:
            provenance_mismatches += 1
            errors.append(f"Row {row_number}: normalized provenance is missing.")
        else:
            checks = {
                "Original tweet text": normalized.get("report_text", ""),
                "Source event": normalized.get("source_event", ""),
                "Source dataset URL": normalized.get("source_url", ""),
                "Source record reference": _record_reference(
                    source_file, line_number
                ),
            }
            for field, expected in checks.items():
                if row.get(field, "") != expected:
                    provenance_mismatches += 1
                    errors.append(
                        f"Row {row_number}: {field} does not match provenance."
                    )

        status = row.get("Review status", "").strip()
        if not allow_human_reviewed or status == "awaiting_human_review":
            for field in HUMAN_ANNOTATION_FIELDS:
                if row.get(field, "").strip():
                    annotation_errors += 1
                    errors.append(f"Row {row_number}: {field} must be blank.")
            if status != "awaiting_human_review":
                annotation_errors += 1
                errors.append(
                    f"Row {row_number}: Review status must be awaiting_human_review."
                )
            continue

        if status != "human_reviewed":
            annotation_errors += 1
            errors.append(
                f"Row {row_number}: invalid review status {status!r}."
            )
            continue

        label = row.get("Human reviewer label", "").strip()
        if label not in HUMAN_LABELS:
            annotation_errors += 1
            errors.append(f"Row {row_number}: invalid reviewer label {label!r}.")

        category_text = row.get("Human hazard category", "").strip()
        categories = [part.strip() for part in category_text.split(";")] if category_text else []
        if any(category not in HAZARD_CATEGORIES for category in categories):
            annotation_errors += 1
            errors.append(
                f"Row {row_number}: invalid hazard category {category_text!r}."
            )
        if len(categories) != len(set(categories)):
            annotation_errors += 1
            errors.append(f"Row {row_number}: duplicate hazard category.")
        if label == "Irrelevant" and category_text:
            annotation_errors += 1
            errors.append(
                f"Row {row_number}: Irrelevant reports must have a blank category."
            )

        context = row.get("Event-context label", "").strip()
        if context not in EVENT_CONTEXT_LABELS:
            annotation_errors += 1
            errors.append(f"Row {row_number}: invalid event context {context!r}.")
        if not row.get("Human reviewer ID", "").strip():
            annotation_errors += 1
            errors.append(f"Row {row_number}: Human reviewer ID is required.")
        review_date = row.get("Human review date", "").strip()
        try:
            if date.fromisoformat(review_date).isoformat() != review_date:
                raise ValueError
        except ValueError:
            annotation_errors += 1
            errors.append(
                f"Row {row_number}: Human review date must use YYYY-MM-DD."
            )

    if expected_reviewed_rows is not None:
        if not allow_human_reviewed:
            errors.append("expected_reviewed_rows requires allow_human_reviewed.")
        elif status_counts.get("human_reviewed", 0) != expected_reviewed_rows:
            errors.append(
                "Expected "
                f"{expected_reviewed_rows} human_reviewed rows; found "
                f"{status_counts.get('human_reviewed', 0)}."
            )
        expected_pending_rows = expected_rows - expected_reviewed_rows
        if status_counts.get("awaiting_human_review", 0) != expected_pending_rows:
            errors.append(
                f"Expected {expected_pending_rows} awaiting_human_review rows; "
                f"found {status_counts.get('awaiting_human_review', 0)}."
            )

    return {
        "validation_passed": not errors,
        "file": str(annotation_path),
        "rows_checked": len(rows),
        "expected_rows": expected_rows,
        "canonical_schema_matches": tuple(fieldnames) == PILOT_FIELDS,
        "source_queue_rows": len(queue_rows),
        "pilot_rows": len(pilot_rows),
        "partition_total_rows": len(queue_rows),
        "partition_is_complete": (
            len(queue_rows) == len(pilot_rows) + len(remaining_source)
            and len(queue_rows) == expected_queue_rows
        ),
        "pilot_remaining_overlap_rows": len(overlap),
        "rows_human_reviewed": status_counts.get("human_reviewed", 0),
        "rows_pending_human_review": status_counts.get(
            "awaiting_human_review", 0
        ),
        "provenance_mismatches": provenance_mismatches,
        "annotation_field_errors": annotation_errors,
        "numeric_ids_not_protected": numeric_ids_not_protected,
        "errors": errors,
    }
