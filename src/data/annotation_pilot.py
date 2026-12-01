"""Create and validate a human annotation pilot without producing labels."""

import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.data.disaster_tweet_corpus_finalization import (
    DEFAULT_NORMALIZED,
    EVENT_CONTEXT_LABELS,
    HAZARD_CATEGORIES,
    HUMAN_LABELS,
)
from src.data.disaster_tweet_corpus_source import PROJECT_ROOT


DEFAULT_QUEUE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "manual_review"
    / "disaster_tweet_corpus_2020_annotation_queue.csv"
)
DEFAULT_PILOT = (
    PROJECT_ROOT / "data" / "processed" / "manual_review" / "pilot_50.csv"
)
DEFAULT_RAW_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "disaster_tweet_corpus_2020"
    / "zenodo-3713920-v1.0.0"
    / "extracted"
    / "incident-tweets"
)
SOURCE_DATASET_URL = "https://zenodo.org/records/3713920"
SELECTION_SEED = 20261125

PILOT_FIELDS = (
    "Candidate ID",
    "Source event",
    "Original tweet text",
    "Human reviewer label",
    "Human hazard category",
    "Event-context label",
    "Reviewer notes",
    "Review status",
    "Human reviewer ID",
    "Human review date",
    "Source file",
    "Source line number",
    "Source dataset URL",
    "Source record reference",
)
HUMAN_ANNOTATION_FIELDS = (
    "Human reviewer label",
    "Human hazard category",
    "Event-context label",
    "Reviewer notes",
    "Human reviewer ID",
    "Human review date",
)
REVIEW_STATUSES = ("awaiting_human_review", "human_reviewed")


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return reader.fieldnames, list(reader)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=PILOT_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _source_key(row: dict[str, str]) -> tuple[str, str]:
    return row.get("Source file", ""), row.get("Source line number", "")


def _record_reference(source_file: str, line_number: str) -> str:
    return (
        "data/raw/disaster_tweet_corpus_2020/zenodo-3713920-v1.0.0/"
        f"extracted/incident-tweets/{source_file}#L{line_number}"
    )


def _stratified_round_robin(
    queue_rows: list[dict[str, str]], size: int, seed: int
) -> list[dict[str, str]]:
    if size < 1:
        raise ValueError("Pilot size must be a positive integer.")
    if size > len(queue_rows):
        raise ValueError(
            f"Pilot size {size} exceeds the {len(queue_rows)} available candidates."
        )
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in queue_rows:
        event = row.get("Source event", "").strip()
        if not event:
            raise ValueError(
                "Every candidate must have a source event for event-stratified sampling."
            )
        grouped[event].append(row)

    rng = random.Random(seed)
    events = sorted(grouped)
    for event in events:
        grouped[event].sort(
            key=lambda row: (
                row.get("Source file", ""),
                row.get("Source line number", ""),
                row.get("Candidate ID", ""),
            )
        )
        rng.shuffle(grouped[event])

    selected = []
    positions = {event: 0 for event in events}
    while len(selected) < size:
        made_progress = False
        for event in events:
            position = positions[event]
            if position < len(grouped[event]):
                selected.append(grouped[event][position])
                positions[event] += 1
                made_progress = True
                if len(selected) == size:
                    break
        if not made_progress:
            raise ValueError("Could not fill the requested pilot batch.")
    return selected


def create_annotation_pilot(
    queue_path: Path = DEFAULT_QUEUE,
    normalized_path: Path = DEFAULT_NORMALIZED,
    output_path: Path = DEFAULT_PILOT,
    size: int = 50,
    seed: int = SELECTION_SEED,
) -> dict[str, Any]:
    """Create a reproducible, source-event-balanced reviewer-facing CSV."""
    if output_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite the pilot annotation file: {output_path}"
        )
    queue_fields, queue_rows = _read_csv(queue_path)
    required_queue_fields = {
        "Candidate ID",
        "Source event",
        "Original tweet text",
        "Source file",
        "Source line number",
    }
    missing_queue_fields = sorted(required_queue_fields - set(queue_fields))
    if missing_queue_fields:
        raise ValueError(
            f"Annotation queue is missing required fields: {missing_queue_fields}"
        )

    normalized_fields, normalized_rows = _read_csv(normalized_path)
    normalized_required = {
        "report_id",
        "report_text",
        "source_event",
        "source_file",
        "source_line_number",
        "source_url",
    }
    missing_normalized = sorted(normalized_required - set(normalized_fields))
    if missing_normalized:
        raise ValueError(
            f"Normalized source is missing required fields: {missing_normalized}"
        )
    normalized_by_key = {
        (row["source_file"], row["source_line_number"]): row
        for row in normalized_rows
    }
    selected = _stratified_round_robin(queue_rows, size, seed)
    pilot_rows = []
    for row in selected:
        key = _source_key(row)
        source = normalized_by_key.get(key)
        if source is None:
            raise ValueError(f"Queue source reference does not resolve: {key}")
        if (
            row.get("Original tweet text") != source.get("report_text")
            or row.get("Candidate ID", "") != source.get("report_id", "")
            or row.get("Source event", "") != source.get("source_event", "")
        ):
            raise ValueError(f"Queue content differs from source record: {key}")
        source_file, line_number = key
        source_url = source.get("source_url", "")
        if source_url != SOURCE_DATASET_URL:
            raise ValueError(f"Unexpected source dataset URL for record: {key}")
        pilot_rows.append(
            {
                "Candidate ID": row.get("Candidate ID", ""),
                "Source event": row["Source event"],
                "Original tweet text": row["Original tweet text"],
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
                "Source record reference": _record_reference(
                    source_file, line_number
                ),
            }
        )
    _write_csv(output_path, pilot_rows)
    distribution = dict(
        sorted(Counter(row["Source event"] for row in pilot_rows).items())
    )
    return {
        "pilot_rows": len(pilot_rows),
        "source_events_covered": len(distribution),
        "source_event_distribution": distribution,
        "selection_seed": seed,
        "output_path": str(output_path),
    }


def validate_annotation_pilot(
    pilot_path: Path = DEFAULT_PILOT,
    normalized_path: Path = DEFAULT_NORMALIZED,
    raw_dir: Path = DEFAULT_RAW_DIR,
) -> dict[str, Any]:
    """Check pilot schema, annotation values, review state, and source links."""
    fieldnames, rows = _read_csv(pilot_path)
    errors: list[str] = []
    missing_fields = sorted(set(PILOT_FIELDS) - set(fieldnames))
    if missing_fields:
        errors.append(f"Missing required fields: {missing_fields}")

    normalized_fields, normalized_rows = _read_csv(normalized_path)
    required_normalized = {
        "report_id",
        "report_text",
        "source_event",
        "source_file",
        "source_line_number",
        "source_url",
    }
    missing_normalized = sorted(required_normalized - set(normalized_fields))
    if missing_normalized:
        errors.append(f"Normalized source is missing fields: {missing_normalized}")

    keys = {
        (row.get("Source file", ""), row.get("Source line number", ""))
        for row in rows
    }
    normalized_by_key: dict[tuple[str, str], dict[str, str]] = {}
    duplicate_source_rows = 0
    for source in normalized_rows:
        key = (source.get("source_file", ""), source.get("source_line_number", ""))
        if key in keys:
            if key in normalized_by_key:
                duplicate_source_rows += 1
            else:
                normalized_by_key[key] = source

    invalid_values: list[str] = []
    duplicate_ids: list[str] = []
    seen_ids: set[str] = set()
    seen_refs: set[tuple[str, str]] = set()
    rows_missing_reviewer_id = 0
    rows_missing_review_date = 0
    rows_missing_reviewer_entries = 0
    pending_rows = 0
    incomplete_reviewed_rows = 0
    text_mismatches = 0
    traceability_mismatches = 0
    source_files: dict[str, set[int]] = defaultdict(set)

    if duplicate_source_rows:
        errors.append(
            f"Normalized source contains {duplicate_source_rows} duplicate source references."
        )

    for index, row in enumerate(rows, start=2):
        candidate_id = row.get("Candidate ID", "").strip()
        if candidate_id:
            if candidate_id in seen_ids:
                duplicate_ids.append(candidate_id)
            seen_ids.add(candidate_id)

        source_file = row.get("Source file", "").strip()
        line_text = row.get("Source line number", "").strip()
        key = (source_file, line_text)
        if key in seen_refs:
            traceability_mismatches += 1
            errors.append(f"Row {index}: duplicate source reference {key}.")
        seen_refs.add(key)

        source = normalized_by_key.get(key)
        if source is None:
            traceability_mismatches += 1
            errors.append(f"Row {index}: source reference does not resolve: {key}.")
        else:
            expected_values = (
                (candidate_id, source.get("report_id", ""), "Candidate ID"),
                (
                    row.get("Source event", ""),
                    source.get("source_event", ""),
                    "Source event",
                ),
                (
                    row.get("Original tweet text", ""),
                    source.get("report_text", ""),
                    "Original tweet text",
                ),
                (
                    row.get("Source dataset URL", ""),
                    source.get("source_url", ""),
                    "Source dataset URL",
                ),
                (
                    row.get("Source record reference", ""),
                    _record_reference(source_file, line_text),
                    "Source record reference",
                ),
            )
            for actual, expected, field in expected_values:
                if actual != expected:
                    traceability_mismatches += 1
                    if field == "Original tweet text":
                        text_mismatches += 1
                    errors.append(
                        f"Row {index}: {field} does not match source reference {key}."
                    )

        if not source_file or Path(source_file).name != source_file:
            traceability_mismatches += 1
            errors.append(f"Row {index}: invalid source filename {source_file!r}.")
            continue
        try:
            line_number = int(line_text)
        except ValueError:
            traceability_mismatches += 1
            errors.append(f"Row {index}: source line number is not an integer.")
            continue
        if line_number < 1:
            traceability_mismatches += 1
            errors.append(f"Row {index}: source line number must be positive.")
            continue
        source_files[source_file].add(line_number)

        label = row.get("Human reviewer label", "").strip()
        if label and label not in HUMAN_LABELS:
            invalid_values.append(f"Row {index}: invalid reviewer label {label!r}.")

        categories_text = row.get("Human hazard category", "").strip()
        if categories_text:
            categories = [category.strip() for category in categories_text.split(";")]
            if any(not category or category not in HAZARD_CATEGORIES for category in categories):
                invalid_values.append(
                    f"Row {index}: invalid hazard category list {categories_text!r}."
                )
            if len(categories) != len(set(categories)):
                invalid_values.append(
                    f"Row {index}: duplicate hazard category in {categories_text!r}."
                )

        context = row.get("Event-context label", "").strip()
        if context and context not in EVENT_CONTEXT_LABELS:
            invalid_values.append(f"Row {index}: invalid event context {context!r}.")

        status = row.get("Review status", "").strip()
        if status not in REVIEW_STATUSES:
            invalid_values.append(f"Row {index}: invalid review status {status!r}.")
        missing_reviewer_id = not row.get("Human reviewer ID", "").strip()
        missing_review_date = not row.get("Human review date", "").strip()
        if missing_reviewer_id:
            rows_missing_reviewer_id += 1
        if missing_review_date:
            rows_missing_review_date += 1
        if missing_reviewer_id or missing_review_date:
            rows_missing_reviewer_entries += 1
        if status == "awaiting_human_review":
            pending_rows += 1
        elif status == "human_reviewed" and (
            not label
            or not context
            or missing_reviewer_id
            or missing_review_date
        ):
            incomplete_reviewed_rows += 1
            errors.append(
                f"Row {index}: human_reviewed status lacks required reviewer entries."
            )

    if duplicate_ids:
        unique_duplicates = sorted(set(duplicate_ids))
        errors.append(f"Duplicate report IDs: {unique_duplicates}")
    if invalid_values:
        errors.extend(invalid_values)

    missing_raw_files = 0
    bad_raw_records = 0
    raw_text_mismatches = 0
    raw_identity_mismatches = 0
    pilot_by_key = {
        (row.get("Source file", ""), row.get("Source line number", "")): row
        for row in rows
    }
    for source_file, line_numbers in source_files.items():
        raw_path = raw_dir / source_file
        if not raw_path.is_file():
            missing_raw_files += 1
            errors.append(f"Original source file is missing: {raw_path}")
            continue
        wanted_lines = set(line_numbers)
        maximum_line = max(wanted_lines)
        found_lines: set[int] = set()
        try:
            with raw_path.open(encoding="utf-8") as stream:
                for line_number, line in enumerate(stream, start=1):
                    if line_number > maximum_line:
                        break
                    if line_number not in wanted_lines:
                        continue
                    found_lines.add(line_number)
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        bad_raw_records += 1
                        errors.append(
                            f"Original source row is not valid JSON: "
                            f"{source_file}:{line_number}"
                        )
                        continue
                    if not isinstance(record, dict):
                        bad_raw_records += 1
                        errors.append(
                            f"Original source row is not a JSON object: "
                            f"{source_file}:{line_number}"
                        )
                        continue
                    pilot_row = pilot_by_key[(source_file, str(line_number))]
                    raw_text = record.get("text")
                    expected_text = raw_text if isinstance(raw_text, str) else ""
                    if pilot_row.get("Original tweet text", "") != expected_text:
                        raw_text_mismatches += 1
                        errors.append(
                            f"Original tweet text differs from raw source: "
                            f"{source_file}:{line_number}"
                        )
                    raw_id = record.get("id")
                    expected_id = "" if raw_id is None else str(raw_id).strip()
                    if (
                        pilot_row.get("Candidate ID", "").strip() != expected_id
                        or pilot_row.get("Source event", "")
                        != Path(source_file).stem
                    ):
                        raw_identity_mismatches += 1
                        errors.append(
                            f"Candidate identity differs from raw source: "
                            f"{source_file}:{line_number}"
                        )
            absent_lines = sorted(wanted_lines - found_lines)
            for line_number in absent_lines:
                errors.append(
                    f"Original source row does not exist: {source_file}:{line_number}"
                )
                traceability_mismatches += 1
        except OSError as error:
            missing_raw_files += 1
            errors.append(f"Could not read original source file {raw_path}: {error}")

    return {
        "validation_passed": not errors,
        "rows_checked": len(rows),
        "required_fields_present": not missing_fields,
        "missing_required_fields": missing_fields,
        "invalid_label_or_status_values": invalid_values,
        "duplicate_report_ids": sorted(set(duplicate_ids)),
        "rows_missing_reviewer_id": rows_missing_reviewer_id,
        "rows_missing_review_date": rows_missing_review_date,
        "rows_missing_reviewer_entries": rows_missing_reviewer_entries,
        "rows_pending_human_review": pending_rows,
        "incomplete_human_reviewed_rows": incomplete_reviewed_rows,
        "original_text_mismatches": text_mismatches,
        "raw_source_text_mismatches": raw_text_mismatches,
        "raw_source_identity_mismatches": raw_identity_mismatches,
        "source_traceability_mismatches": traceability_mismatches,
        "missing_raw_source_files": missing_raw_files,
        "invalid_raw_source_records": bad_raw_records,
        "errors": errors,
    }
