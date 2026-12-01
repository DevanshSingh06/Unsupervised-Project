"""Reconcile the 50-row human worksheet without changing its source files."""

import csv
from collections import Counter
from datetime import date
from pathlib import Path
import tempfile
from typing import Any

from src.data.annotation_pilot import (
    DEFAULT_PILOT,
    PILOT_FIELDS,
    REVIEW_STATUSES,
)
from src.data.disaster_tweet_corpus_finalization import (
    EVENT_CONTEXT_LABELS,
    HAZARD_CATEGORIES,
    HUMAN_LABELS,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKSHEET = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_human_review_worksheet.csv"
)
DEFAULT_RECONCILED = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_human_review_reconciled.csv"
)
DEFAULT_FINALIZED = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_human_review_finalized.csv"
)
DEFAULT_AUDIT_LOG = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_recovery_audit_log.csv"
)
DEFAULT_CHECKLIST = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_adjudication_checklist.md"
)
EXPECTED_ROWS = 50

WORKSHEET_REQUIRED_FIELDS = (
    "Candidate ID",
    "Source event",
    "Source file",
    "Source line number",
    "Original tweet text",
    "Human approved relevance",
    "Human approved hazard category",
    "Human approved event context",
    "Human reviewer notes",
)
AUDIT_FIELDS = (
    "Source file",
    "Source line number",
    "Candidate ID",
    "action",
    "field",
    "old_value",
    "new_value",
    "reason",
    "requires_human_confirmation",
)

CONSISTENCY_FLAGS = {
    ("earthquake-costarica-2012.ndjson", "74"): (
        "Cannot determine is paired with Tsunami and General discussion despite "
        "a damaged, uninterpretable tsunami-height-like fragment."
    ),
    ("flood-india-2014.ndjson", "504"): (
        "Adjudicate whether the fragment supports Other ocean/coastal hazard, "
        "Storm surge, or only Possibly relevant."
    ),
    ("earthquake-mexico-2017.ndjson", "847"): (
        "Adjudicate Possibly relevant alongside Tsunami and Actual occurrence "
        "for the compressed homelessness headline."
    ),
    ("flood-india-2014.ndjson", "3579"): (
        "Adjudicate the oil-spill anniversary category and remove or substantiate "
        "the note's external marine-setting claim using report text only."
    ),
    ("flood-queensland-2013.ndjson", "788"): (
        "Adjudicate whether floodwater running into the sea supports any hazard "
        "category without an explicit coastal impact."
    ),
    ("earthquake-california-2013.ndjson", "756"): (
        "Set a consistent event-context rule for an Irrelevant automated USGS "
        "earthquake alert with a generic tsunami hashtag."
    ),
    ("earthquake-pakistan-2013.ndjson", "1413"): (
        "Set a consistent event-context rule for an Irrelevant automated USGS "
        "earthquake alert with a generic tsunami hashtag."
    ),
    ("earthquake-pakistan-2013.ndjson", "692"): (
        "Set a consistent event-context rule for an Irrelevant automated USGS "
        "earthquake alert with a generic tsunami hashtag."
    ),
    ("earthquake-california-2013.ndjson", "470"): (
        "Set a consistent event-context rule for an Irrelevant automated USGS "
        "earthquake alert with a generic tsunami hashtag."
    ),
    ("earthquake-pakistan-2013.ndjson", "555"): (
        "Set a consistent event-context rule for an Irrelevant automated USGS "
        "earthquake alert with a generic tsunami hashtag."
    ),
}

CATEGORY_FLAGS = {
    "Extreme Waves": (
        "Confirm or replace with the canonical category Extreme waves/high surf."
    ),
    "Rip Currents": (
        "Choose Other ocean/coastal hazard with Rip currents named in notes, "
        "or propose a taxonomy change; do not add a category automatically."
    ),
}

ADJUDICATION_ITEMS = (
    (
        ("flood-queensland-2013.ndjson", "2"),
        "Confirm whether the supported category is Extreme waves/high surf; "
        "the reconciled field remains Extreme Waves pending sign-off.",
    ),
    (
        ("hurricane-maria-2017.ndjson", "518"),
        "Confirm whether the supported category is Extreme waves/high surf; "
        "the reconciled field remains Extreme Waves pending sign-off.",
    ),
    (
        ("hurricane-pam-2015.ndjson", "101"),
        "Confirm whether the supported category is Extreme waves/high surf; "
        "the reconciled field remains Extreme Waves pending sign-off.",
    ),
    (
        ("hurricane-maria-2017.ndjson", "57"),
        "Choose Other ocean/coastal hazard with Rip currents in notes, or "
        "propose adding Rip currents to HAZARD_CATEGORIES.",
    ),
    *tuple((key, reason) for key, reason in CONSISTENCY_FLAGS.items()),
)


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return reader.fieldnames, list(reader)


def _write_csv(
    path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _source_key(row: dict[str, str]) -> tuple[str, str, str]:
    return (
        row.get("Source file", "").strip(),
        row.get("Source line number", "").strip(),
        row.get("Original tweet text", ""),
    )


def _add_log(
    log: list[dict[str, str]],
    row: dict[str, str],
    action: str,
    field: str,
    old_value: str,
    new_value: str,
    reason: str,
    requires_human_confirmation: bool,
) -> None:
    log.append(
        {
            "Source file": row.get("Source file", ""),
            "Source line number": row.get("Source line number", ""),
            "Candidate ID": row.get("Candidate ID", ""),
            "action": action,
            "field": field,
            "old_value": old_value,
            "new_value": new_value,
            "reason": reason,
            "requires_human_confirmation": str(
                requires_human_confirmation
            ).lower(),
        }
    )


def reconcile_rows(
    worksheet_rows: list[dict[str, str]],
    pilot_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[dict[str, str]], set[tuple[str, str]]]:
    """Return canonical-schema rows, a row-level log, and flagged source refs."""
    worksheet_by_key = {_source_key(row): row for row in worksheet_rows}
    pilot_by_key = {_source_key(row): row for row in pilot_rows}
    if len(worksheet_by_key) != len(worksheet_rows):
        raise ValueError("Worksheet contains duplicate source-file/line/text keys.")
    if len(pilot_by_key) != len(pilot_rows):
        raise ValueError("Pilot contains duplicate source-file/line/text keys.")
    if set(worksheet_by_key) != set(pilot_by_key):
        missing_worksheet = sorted(set(pilot_by_key) - set(worksheet_by_key))
        missing_pilot = sorted(set(worksheet_by_key) - set(pilot_by_key))
        raise ValueError(
            "Worksheet and pilot source keys differ: "
            f"missing worksheet={len(missing_worksheet)}, "
            f"missing pilot={len(missing_pilot)}."
        )

    reconciled: list[dict[str, str]] = []
    log: list[dict[str, str]] = []
    flags: set[tuple[str, str]] = set()
    for key, source in pilot_by_key.items():
        worksheet = worksheet_by_key[key]
        source_ref = (source["Source file"], source["Source line number"])
        row = dict(source)

        old_id = worksheet.get("Candidate ID", "")
        new_id = source.get("Candidate ID", "")
        if old_id != new_id:
            _add_log(
                log,
                source,
                "restore_source_value",
                "Candidate ID",
                old_id,
                new_id,
                "Restore the exact ID string from the immutable pilot using the "
                "source-file/line/text match.",
                False,
            )

        old_relevance = worksheet.get("Human approved relevance", "").strip()
        relevance = {
            "Confirmed": "Confirmed ocean/coastal hazard",
            "Confirmed ocean/coastal hazard": "Confirmed ocean/coastal hazard",
            "Possibly relevant": "Possibly relevant",
            "Irrelevant": "Irrelevant",
            "Cannot determine": "Cannot determine",
        }.get(old_relevance)
        if relevance is None:
            raise ValueError(
                f"Unrecognized human relevance {old_relevance!r} at "
                f"{source_ref[0]}:{source_ref[1]}."
            )
        row["Human reviewer label"] = relevance
        if relevance != old_relevance:
            _add_log(
                log,
                source,
                "normalize_label",
                "Human reviewer label",
                old_relevance,
                relevance,
                "Map the worksheet shorthand to the canonical relevance label.",
                False,
            )

        old_category = worksheet.get("Human approved hazard category", "").strip()
        category = old_category
        if old_category == "Not applicable" and relevance == "Irrelevant":
            category = ""
        else:
            category = {
                "Storm Surge": "Storm surge",
                "Other Ocean/Coastal Hazard": "Other ocean/coastal hazard",
            }.get(old_category, old_category)
        row["Human hazard category"] = category
        if category != old_category:
            _add_log(
                log,
                source,
                "normalize_category",
                "Human hazard category",
                old_category,
                category,
                "Apply the explicitly approved deterministic category mapping.",
                False,
            )

        context = worksheet.get("Human approved event context", "")
        if context not in EVENT_CONTEXT_LABELS:
            raise ValueError(
                f"Unrecognized event context {context!r} at "
                f"{source_ref[0]}:{source_ref[1]}."
            )
        row["Event-context label"] = context
        row["Reviewer notes"] = worksheet.get("Human reviewer notes", "")

        if category in CATEGORY_FLAGS:
            flags.add(source_ref)
            _add_log(
                log,
                source,
                "flag_for_human_confirmation",
                "Human hazard category",
                category,
                category,
                CATEGORY_FLAGS[category],
                True,
            )
        consistency_reason = CONSISTENCY_FLAGS.get(source_ref)
        if consistency_reason:
            flags.add(source_ref)
            _add_log(
                log,
                source,
                "flag_for_adjudication",
                "Human annotation/context",
                "|".join(
                    (
                        row["Human reviewer label"],
                        row["Human hazard category"],
                        row["Event-context label"],
                        row["Reviewer notes"],
                    )
                ),
                "|".join(
                    (
                        row["Human reviewer label"],
                        row["Human hazard category"],
                        row["Event-context label"],
                        row["Reviewer notes"],
                    )
                ),
                consistency_reason,
                True,
            )

        for field in ("Human reviewer ID", "Human review date"):
            row[field] = ""
            _add_log(
                log,
                source,
                "missing_required_metadata",
                field,
                "",
                "",
                "Not present in the worksheet; must be supplied by the human "
                "reviewer. No value was inferred.",
                True,
            )

        old_status = worksheet.get("Human review status", "")
        row["Review status"] = "awaiting_human_review"
        if old_status != row["Review status"]:
            _add_log(
                log,
                source,
                "set_pending_status",
                "Review status",
                old_status,
                row["Review status"],
                "Only awaiting_human_review and human_reviewed are canonical. "
                "Keep pending until reviewer identity/date are supplied and "
                "the reviewer signs off.",
                True,
            )

        # Retain exact source provenance from the original pilot.
        for field in ("Candidate ID", "Source event", "Original tweet text",
                      "Source file", "Source line number", "Source dataset URL",
                      "Source record reference"):
            row[field] = source.get(field, "")
        reconciled.append({field: row.get(field, "") for field in PILOT_FIELDS})
    return reconciled, log, flags


def _make_checklist(
    rows: list[dict[str, str]],
    flags: set[tuple[str, str]],
) -> str:
    by_ref = {
        (row["Source file"], row["Source line number"]): row for row in rows
    }
    missing_items = [key for key, _ in ADJUDICATION_ITEMS if key not in by_ref]
    if missing_items:
        raise ValueError(f"Adjudication references not found in pilot: {missing_items}")

    lines = [
        "# Pilot 50 adjudication checklist",
        "",
        "The reconciled CSV is a non-destructive working copy. Do not treat the",
        "AI proposals as ground truth. Fields below remain pending until the",
        "human reviewer supplies metadata and confirms each decision.",
        "",
        "## Required reviewer metadata (all 50 records)",
        "",
        "Supply a stable Human reviewer ID and Human review date in `YYYY-MM-DD`",
        "format for every row in the reconciled CSV. They are intentionally blank;",
        "all rows remain `awaiting_human_review` until this information is supplied",
        "and the reviewer signs off.",
        "",
        "| Source reference | Candidate ID | Human reviewer ID | Human review date (`YYYY-MM-DD`) |",
        "|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['Source file']}:{row['Source line number']}` | "
            f"`{row['Candidate ID']}` |  |  |"
        )
    lines.extend(
        [
            "",
            "## Category confirmation",
            "",
            "| Source reference | Current value | Reviewer decision |",
            "|---|---|---|",
            "| `flood-queensland-2013.ndjson:2` | `Extreme Waves` | Confirm or replace with `Extreme waves/high surf`. |",
            "| `hurricane-maria-2017.ndjson:518` | `Extreme Waves` | Confirm or replace with `Extreme waves/high surf`. |",
            "| `hurricane-pam-2015.ndjson:101` | `Extreme Waves` | Confirm or replace with `Extreme waves/high surf`. |",
            "| `hurricane-maria-2017.ndjson:57` | `Rip Currents` | Choose `Other ocean/coastal hazard` and add `Rip currents` to notes, or propose adding `Rip currents` to `HAZARD_CATEGORIES`. |",
            "",
            "## Annotation and consistency adjudication",
            "",
            "| Source reference | Current annotation / issue | Human decision required |",
            "|---|---|---|",
        ]
    )
    for key, question in ADJUDICATION_ITEMS[4:]:
        row = by_ref[key]
        lines.append(
            f"| `{key[0]}:{key[1]}` | "
            f"`{row['Human reviewer label']}` / "
            f"`{row['Human hazard category']}` / "
            f"`{row['Event-context label']}` | {question} |"
        )
    lines.extend(
        [
            "",
            "The automated USGS-alert event-context question applies separately to",
            "`earthquake-california-2013.ndjson:756`,",
            "`earthquake-california-2013.ndjson:470`,",
            "`earthquake-pakistan-2013.ndjson:1413`,",
            "`earthquake-pakistan-2013.ndjson:692`, and",
            "`earthquake-pakistan-2013.ndjson:555`.",
            "",
            "No adjudicated values have been entered. Use the source-file/line",
            "reference for rows with blank or spreadsheet-coerced Candidate IDs.",
            "",
        ]
    )
    return "\n".join(lines)


def reconcile_pilot_50(
    worksheet_path: Path = DEFAULT_WORKSHEET,
    pilot_path: Path = DEFAULT_PILOT,
    reconciled_path: Path = DEFAULT_RECONCILED,
    audit_log_path: Path = DEFAULT_AUDIT_LOG,
    checklist_path: Path = DEFAULT_CHECKLIST,
) -> dict[str, Any]:
    """Create reconciled data, a transformation log, and a human checklist."""
    outputs = (reconciled_path, audit_log_path, checklist_path)
    existing = [str(path) for path in outputs if path.exists()]
    if existing:
        raise FileExistsError(
            "Refusing to overwrite recovery outputs: " + ", ".join(existing)
        )
    worksheet_fields, worksheet_rows = _read_csv(worksheet_path)
    pilot_fields, pilot_rows = _read_csv(pilot_path)
    missing_worksheet_fields = sorted(set(WORKSHEET_REQUIRED_FIELDS) - set(worksheet_fields))
    if missing_worksheet_fields:
        raise ValueError(
            f"Worksheet is missing required fields: {missing_worksheet_fields}"
        )
    if tuple(pilot_fields) != PILOT_FIELDS:
        raise ValueError("Original pilot does not have the canonical 14-column schema.")
    if len(worksheet_rows) != EXPECTED_ROWS or len(pilot_rows) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} worksheet and pilot rows; found "
            f"{len(worksheet_rows)} and {len(pilot_rows)}."
        )

    reconciled_rows, log_rows, flags = reconcile_rows(worksheet_rows, pilot_rows)
    checklist = _make_checklist(reconciled_rows, flags)
    _write_csv(reconciled_path, PILOT_FIELDS, reconciled_rows)
    _write_csv(audit_log_path, AUDIT_FIELDS, log_rows)
    checklist_path.parent.mkdir(parents=True, exist_ok=True)
    with checklist_path.open("x", encoding="utf-8", newline="") as stream:
        stream.write(checklist)

    actions = Counter(row["action"] for row in log_rows)
    return {
        "rows_reconciled": len(reconciled_rows),
        "unique_source_references": len({_source_key(row) for row in reconciled_rows}),
        "audit_log_rows": len(log_rows),
        "rows_flagged_for_human_confirmation": len(flags),
        "actions": dict(sorted(actions.items())),
        "reconciled_csv": str(reconciled_path),
        "audit_log_csv": str(audit_log_path),
        "adjudication_checklist": str(checklist_path),
    }


def validate_reconciled_pilot(
    reconciled_path: Path,
    source_pilot_path: Path = DEFAULT_PILOT,
) -> dict[str, Any]:
    """Validate a reconciled file against the immutable original pilot."""
    fields, rows = _read_csv(reconciled_path)
    source_fields, source_rows = _read_csv(source_pilot_path)
    errors: list[str] = []
    invalid_values: list[str] = []
    missing_fields = sorted(set(PILOT_FIELDS) - set(fields))
    if missing_fields:
        errors.append(f"Missing required fields: {missing_fields}")
    if tuple(fields) != PILOT_FIELDS:
        errors.append("Reconciled file does not use the exact canonical 14-column schema.")
    if tuple(source_fields) != PILOT_FIELDS:
        errors.append("Source pilot does not use the canonical 14-column schema.")
    if len(rows) != len(source_rows):
        errors.append(
            f"Row count differs from source pilot: {len(rows)} != {len(source_rows)}."
        )

    source_by_key = {_source_key(row): row for row in source_rows}
    if len(source_by_key) != len(source_rows):
        errors.append("Source pilot contains duplicate source keys.")
    seen_keys: set[tuple[str, str, str]] = set()
    duplicate_ids: list[str] = []
    seen_ids: set[str] = set()
    source_mismatches: list[str] = []
    pending_rows = 0
    missing_reviewer_ids = 0
    missing_review_dates = 0
    blank_category_violations: list[str] = []
    for index, row in enumerate(rows, start=2):
        key = _source_key(row)
        if key in seen_keys:
            errors.append(f"Row {index}: duplicate source key {key[:2]}.")
        seen_keys.add(key)
        source = source_by_key.get(key)
        if source is None:
            source_mismatches.append(f"Row {index}: source key does not resolve.")
        else:
            for field in (
                "Candidate ID",
                "Source event",
                "Original tweet text",
                "Source file",
                "Source line number",
                "Source dataset URL",
                "Source record reference",
            ):
                if row.get(field, "") != source.get(field, ""):
                    source_mismatches.append(
                        f"Row {index}: {field} differs from source pilot."
                    )

        candidate_id = row.get("Candidate ID", "").strip()
        if candidate_id:
            if candidate_id in seen_ids:
                duplicate_ids.append(candidate_id)
            seen_ids.add(candidate_id)

        label = row.get("Human reviewer label", "").strip()
        category_text = row.get("Human hazard category", "").strip()
        categories = (
            [part.strip() for part in category_text.split(";")]
            if category_text
            else []
        )
        context = row.get("Event-context label", "").strip()
        status = row.get("Review status", "").strip()
        if label not in HUMAN_LABELS:
            invalid_values.append(f"Row {index}: invalid reviewer label {label!r}.")
        if any(
            not category or category not in HAZARD_CATEGORIES
            for category in categories
        ):
            invalid_values.append(
                f"Row {index}: invalid hazard category list {category_text!r}."
            )
        nonblank_categories = [category for category in categories if category]
        if len(nonblank_categories) != len(set(nonblank_categories)):
            invalid_values.append(
                f"Row {index}: duplicate hazard category in {category_text!r}."
            )
        if context not in EVENT_CONTEXT_LABELS:
            invalid_values.append(f"Row {index}: invalid event context {context!r}.")
        if status not in REVIEW_STATUSES:
            invalid_values.append(f"Row {index}: invalid review status {status!r}.")
        if label == "Irrelevant" and category_text:
            message = (
                f"Row {index}: Irrelevant report must have a blank hazard category."
            )
            blank_category_violations.append(message)
            invalid_values.append(message)
        if status == "awaiting_human_review":
            pending_rows += 1
        reviewer_id = row.get("Human reviewer ID", "").strip()
        review_date = row.get("Human review date", "").strip()
        missing_reviewer_ids += not bool(reviewer_id)
        missing_review_dates += not bool(review_date)
        if review_date:
            try:
                if date.fromisoformat(review_date).isoformat() != review_date:
                    raise ValueError
            except ValueError:
                invalid_values.append(
                    f"Row {index}: Human review date must use YYYY-MM-DD."
                )
        if status == "human_reviewed" and (
            not label or not context or not reviewer_id or not review_date
        ):
            invalid_values.append(
                f"Row {index}: human_reviewed status lacks required reviewer entries."
            )

    if duplicate_ids:
        errors.append(f"Duplicate report IDs: {sorted(set(duplicate_ids))}")
    errors.extend(source_mismatches)
    errors.extend(invalid_values)
    return {
        "validation_passed": not errors,
        "rows_checked": len(rows),
        "required_fields_present": not missing_fields,
        "missing_required_fields": missing_fields,
        "schema_matches": tuple(fields) == PILOT_FIELDS,
        "source_row_count": len(source_rows),
        "source_mismatches": source_mismatches,
        "duplicate_report_ids": sorted(set(duplicate_ids)),
        "invalid_label_or_status_values": invalid_values,
        "irrelevant_category_violations": blank_category_violations,
        "rows_pending_human_review": pending_rows,
        "rows_missing_reviewer_id": missing_reviewer_ids,
        "rows_missing_review_date": missing_review_dates,
        "errors": errors,
    }


def _apply_value(
    row: dict[str, str],
    log: list[dict[str, str]],
    field: str,
    new_value: str,
    reason: str,
) -> None:
    old_value = row.get(field, "")
    row[field] = new_value
    if old_value != new_value:
        _add_log(
            log,
            row,
            "human_signoff",
            field,
            old_value,
            new_value,
            reason,
            False,
        )


def _finalized_checklist(rows: list[dict[str, str]]) -> str:
    by_ref = {
        (row["Source file"], row["Source line number"]): row for row in rows
    }
    lines = [
        "# Pilot 50 human sign-off record",
        "",
        "Human sign-off was applied to the separate finalized CSV. The original",
        "worksheet, blank pilot, AI proposals, source queue, and raw NDJSON were",
        "not changed. AI proposals remain non-ground-truth suggestions.",
        "",
        "## Reviewer metadata",
        "",
        "| Source reference | Candidate ID | Human reviewer ID | Human review date | Status |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['Source file']}:{row['Source line number']}` | "
            f"`{row['Candidate ID']}` | `{row['Human reviewer ID']}` | "
            f"`{row['Human review date']}` | `{row['Review status']}` |"
        )
    decisions = [
        ("flood-queensland-2013.ndjson", "2", "Extreme waves/high surf"),
        ("hurricane-maria-2017.ndjson", "518", "Extreme waves/high surf"),
        ("hurricane-pam-2015.ndjson", "101", "Extreme waves/high surf"),
        (
            "hurricane-maria-2017.ndjson",
            "57",
            "Other ocean/coastal hazard; reviewer notes name Rip currents.",
        ),
        (
            "earthquake-costarica-2012.ndjson",
            "74",
            "Cannot determine; blank category; Unclear context; truncation note.",
        ),
        (
            "flood-india-2014.ndjson",
            "504",
            "Confirmed ocean/coastal hazard; Other ocean/coastal hazard; "
            "v2 rules 4-5 documented.",
        ),
        (
            "earthquake-mexico-2017.ndjson",
            "847",
            "Possibly relevant; Tsunami; Actual occurrence; causal ambiguity noted.",
        ),
        (
            "flood-india-2014.ndjson",
            "3579",
            "Irrelevant; blank category; Historical reference; text-only basis.",
        ),
        (
            "flood-queensland-2013.ndjson",
            "788",
            "Possibly relevant; blank category; runoff does not establish coastal "
            "inundation.",
        ),
        *(
            (key[0], key[1], "Irrelevant; Unclear event context under v2 rule 3.")
            for key in (
                ("earthquake-california-2013.ndjson", "756"),
                ("earthquake-california-2013.ndjson", "470"),
                ("earthquake-pakistan-2013.ndjson", "1413"),
                ("earthquake-pakistan-2013.ndjson", "692"),
                ("earthquake-pakistan-2013.ndjson", "555"),
            )
        ),
    ]
    lines.extend(
        [
            "",
            "## Adjudicated decisions",
            "",
            "| Source reference | Final decision |",
            "|---|---|",
        ]
    )
    for filename, line_number, decision in decisions:
        if (filename, line_number) not in by_ref:
            raise ValueError(
                f"Signed-off source reference not found: {filename}:{line_number}"
            )
        lines.append(f"| `{filename}:{line_number}` | {decision} |")
    lines.extend(
        [
            "",
            "All 50 rows have reviewer metadata and `human_reviewed` status. "
            "Every human-approved field change is appended to "
            "`pilot_50_recovery_audit_log.csv`.",
            "",
        ]
    )
    return "\n".join(lines)


def finalize_pilot_50_signoff(
    reviewer_id: str,
    review_date: str,
    tidal_surge_category: str,
    reconciled_path: Path = DEFAULT_RECONCILED,
    source_pilot_path: Path = DEFAULT_PILOT,
    finalized_path: Path = DEFAULT_FINALIZED,
    audit_log_path: Path = DEFAULT_AUDIT_LOG,
    checklist_path: Path = DEFAULT_CHECKLIST,
) -> dict[str, Any]:
    """Apply approved human decisions to a new final file and append the log."""
    if finalized_path.exists():
        raise FileExistsError(f"Refusing to overwrite finalized pilot: {finalized_path}")
    if not reviewer_id.strip() or "<" in reviewer_id or ">" in reviewer_id:
        raise ValueError("A real, non-placeholder reviewer ID is required.")
    try:
        parsed_date = date.fromisoformat(review_date)
    except ValueError as error:
        raise ValueError("Review date must use YYYY-MM-DD.") from error
    if parsed_date.isoformat() != review_date:
        raise ValueError("Review date must use YYYY-MM-DD.")
    if tidal_surge_category not in (
        "Storm surge",
        "Other ocean/coastal hazard",
    ):
        raise ValueError("Unsupported tidal-surge category sign-off.")
    if not audit_log_path.is_file():
        raise FileNotFoundError(f"Recovery audit log is missing: {audit_log_path}")
    if not checklist_path.is_file():
        raise FileNotFoundError(f"Adjudication checklist is missing: {checklist_path}")

    log_fields, _ = _read_csv(audit_log_path)
    if tuple(log_fields) != AUDIT_FIELDS:
        raise ValueError("Recovery audit log has an unexpected schema.")
    _, rows = _read_csv(reconciled_path)
    _, source_rows = _read_csv(source_pilot_path)
    if len(rows) != EXPECTED_ROWS:
        raise ValueError(f"Expected 50 reconciled rows; found {len(rows)}.")
    source_by_ref = {
        (row["Source file"], row["Source line number"]): row for row in source_rows
    }
    by_ref = {
        (row["Source file"], row["Source line number"]): row for row in rows
    }
    if len(by_ref) != EXPECTED_ROWS or set(by_ref) != set(source_by_ref):
        raise ValueError("Reconciled source references do not match the source pilot.")
    if any(
        row.get("Review status") != "awaiting_human_review"
        or row.get("Human reviewer ID", "").strip()
        or row.get("Human review date", "").strip()
        for row in rows
    ):
        raise ValueError("Sign-off expects a pending reconciled file with blank metadata.")

    log: list[dict[str, str]] = []
    category_rule = (
        "Human sign-off: v2 guideline rules 4-5; selected category is based on "
        "the report text and does not infer a storm-driven rise."
    )
    for row in rows:
        ref = (row["Source file"], row["Source line number"])
        if row["Human hazard category"] == "Extreme Waves":
            _apply_value(
                row,
                log,
                "Human hazard category",
                "Extreme waves/high surf",
                "Human sign-off confirmed the canonical category.",
            )
        if ref == ("hurricane-maria-2017.ndjson", "57"):
            _apply_value(
                row,
                log,
                "Human hazard category",
                "Other ocean/coastal hazard",
                "Human sign-off chose Other ocean/coastal hazard for rip currents.",
            )
            note = row["Reviewer notes"].rstrip()
            if "Rip currents" not in note:
                note += " Rip currents are named here under Other ocean/coastal hazard."
            _apply_value(
                row,
                log,
                "Reviewer notes",
                note,
                "Human sign-off requires the specific Other hazard to be named.",
            )
        if ref == ("earthquake-costarica-2012.ndjson", "74"):
            _apply_value(
                row,
                log,
                "Human hazard category",
                "",
                "Human sign-off: damaged text does not make the hazard type "
                "unambiguous under v2 rules 7-8.",
            )
            _apply_value(
                row,
                log,
                "Event-context label",
                "Unclear",
                "Human sign-off: damaged text does not support a reliable context.",
            )
            _apply_value(
                row,
                log,
                "Reviewer notes",
                "The tsunami-height-like fragment is truncated and corrupted; "
                "the text does not permit a reliable hazard or context decision "
                "(v2 rules 7-8).",
                "Human sign-off documented the damaged-text rationale.",
            )
        if ref == ("flood-india-2014.ndjson", "504"):
            _apply_value(
                row,
                log,
                "Human hazard category",
                tidal_surge_category,
                category_rule,
            )
            _apply_value(
                row,
                log,
                "Reviewer notes",
                "The text says a tidal surge slows floodwater discharge. "
                f"Classified as {tidal_surge_category} by human sign-off under "
                "annotation_guidelines.md v2 rules 4-5; no external setting "
                "was added.",
                "Human sign-off records the selected tidal-surge category and "
                "v2 rationale.",
            )
        if ref == ("earthquake-mexico-2017.ndjson", "847"):
            _apply_value(
                row,
                log,
                "Reviewer notes",
                "The compressed headline links a tsunami with people left "
                "homeless after the Mexico earthquake but does not establish "
                "whether tsunami or earthquake damage caused the homelessness; "
                "retained Possibly relevant, Tsunami, Actual occurrence by "
                "human adjudication.",
                "Human sign-off documented the causal ambiguity.",
            )
        if ref == ("flood-india-2014.ndjson", "3579"):
            _apply_value(
                row,
                log,
                "Human reviewer label",
                "Irrelevant",
                "Human sign-off applied v2 rules 5-6: the report does not state "
                "a marine/coastal setting; no outside context is inferred.",
            )
            _apply_value(
                row,
                log,
                "Human hazard category",
                "",
                "Human sign-off: blank category required for Irrelevant.",
            )
            _apply_value(
                row,
                log,
                "Reviewer notes",
                "The report mentions an oil-spill anniversary but does not state "
                "a marine or coastal setting; no external context was inferred "
                "(v2 rules 5-6).",
                "Human sign-off replaced the unsupported external-context note.",
            )
        if ref == ("flood-queensland-2013.ndjson", "788"):
            _apply_value(
                row,
                log,
                "Human hazard category",
                "",
                "Human sign-off applied v2 rule 5: runoff entering the sea does "
                "not establish a specific coastal hazard.",
            )
            _apply_value(
                row,
                log,
                "Reviewer notes",
                "The text says floodwater runs into the sea, supporting a "
                "plausible coastal connection, but does not state coastal "
                "inundation or another specific hazard; category left blank "
                "under v2 rule 5.",
                "Human sign-off documented why the possibly relevant report "
                "has no category.",
            )
        if ref in {
            ("earthquake-california-2013.ndjson", "756"),
            ("earthquake-california-2013.ndjson", "470"),
            ("earthquake-pakistan-2013.ndjson", "1413"),
            ("earthquake-pakistan-2013.ndjson", "692"),
            ("earthquake-pakistan-2013.ndjson", "555"),
        }:
            _apply_value(
                row,
                log,
                "Event-context label",
                "Unclear",
                "Human sign-off applied v2 rule 3: generic inland earthquake "
                "telemetry with a tsunami hashtag has no tsunami event context.",
            )
            _apply_value(
                row,
                log,
                "Reviewer notes",
                row["Reviewer notes"].rstrip()
                + " Event context Unclear per annotation_guidelines.md v2 rule 3.",
                "Human sign-off documented the automated-alert context rule.",
            )

        for field in ("Human reviewer ID", "Human review date"):
            _apply_value(
                row,
                log,
                field,
                reviewer_id if field == "Human reviewer ID" else review_date,
                "Human-supplied sign-off metadata.",
            )
        _apply_value(
            row,
            log,
            "Review status",
            "human_reviewed",
            "Human sign-off completed all required decisions and supplied "
            "reviewer metadata.",
        )

    with tempfile.TemporaryDirectory(prefix="pilot50-validation-") as temp_dir:
        candidate_path = Path(temp_dir) / "candidate.csv"
        _write_csv(candidate_path, PILOT_FIELDS, rows)
        validation = validate_reconciled_pilot(candidate_path, source_pilot_path)
        if not validation["validation_passed"]:
            raise ValueError(
                "Finalized pilot failed validation: "
                + "; ".join(validation["errors"])
            )

    _write_csv(finalized_path, PILOT_FIELDS, rows)
    with audit_log_path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=AUDIT_FIELDS, extrasaction="ignore")
        writer.writerows(log)
    checklist_path.write_text(_finalized_checklist(rows), encoding="utf-8")
    return {
        "rows_finalized": len(rows),
        "reviewer_id": reviewer_id,
        "review_date": review_date,
        "audit_log_entries_appended": len(log),
        "validation_passed": validation["validation_passed"],
        "finalized_csv": str(finalized_path),
        "audit_log_csv": str(audit_log_path),
        "checklist": str(checklist_path),
    }
