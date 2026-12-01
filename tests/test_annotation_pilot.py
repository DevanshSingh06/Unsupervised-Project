"""Tests for event-stratified annotation-pilot generation and validation."""

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from src.data.annotation_pilot import (
    HUMAN_ANNOTATION_FIELDS,
    PILOT_FIELDS,
    create_annotation_pilot,
    validate_annotation_pilot,
)
from src.data.remaining_annotation_queue import (
    create_remaining_annotation_files,
    validate_blinded_annotation_file,
)
from src.data.pilot_50_reconciliation import (
    reconcile_rows,
    validate_reconciled_pilot,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _make_sources(tmp_path: Path, event_count: int = 3, per_event: int = 20):
    queue_rows = []
    normalized_rows = []
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for event_index in range(event_count):
        event = f"event-{event_index:02}"
        source_file = f"{event}.ndjson"
        records = []
        for row_number in range(1, per_event + 1):
            report_id = f"{event}-{row_number}"
            text = f"Original report {event} {row_number}"
            records.append(
                {
                    "id": report_id,
                    "text": text,
                    "relevance": row_number % 2,
                }
            )
            queue_rows.append(
                {
                    "Candidate ID": report_id,
                    "Source event": event,
                    "Original tweet text": text,
                    "Existing AI-assisted label": "legacy value",
                    "Existing explanation": "legacy rationale",
                    "Human reviewer label": "",
                    "Human hazard category": "",
                    "Event-context label": "",
                    "Reviewer notes": "",
                    "Review status": "awaiting_human_review",
                    "Human reviewer ID": "",
                    "Human review date": "",
                    "Source file": source_file,
                    "Source line number": str(row_number),
                }
            )
            normalized_rows.append(
                {
                    "report_id": report_id,
                    "report_text": text,
                    "source_event": event,
                    "source_file": source_file,
                    "source_line_number": str(row_number),
                    "source_url": "https://zenodo.org/records/3713920",
                }
            )
        (raw_dir / source_file).write_text(
            "".join(json.dumps(record) + "\n" for record in records),
            encoding="utf-8",
        )
    queue_path = tmp_path / "queue.csv"
    normalized_path = tmp_path / "normalized.csv"
    _write_csv(queue_path, queue_rows)
    _write_csv(normalized_path, normalized_rows)
    return queue_path, normalized_path, raw_dir


def test_pilot_is_reproducible_stratified_and_unannotated(tmp_path: Path) -> None:
    queue_path, normalized_path, raw_dir = _make_sources(tmp_path)
    pilot_path = tmp_path / "pilot_50.csv"

    result = create_annotation_pilot(
        queue_path, normalized_path, pilot_path, size=50, seed=7
    )
    rows = _read_csv(pilot_path)

    assert len(rows) == 50
    assert tuple(rows[0]) == PILOT_FIELDS
    assert result["source_events_covered"] == 3
    assert sorted(Counter(row["Source event"] for row in rows).values()) == [
        16,
        17,
        17,
    ]
    assert all(not row[field].strip() for row in rows for field in HUMAN_ANNOTATION_FIELDS)
    assert all(row["Review status"] == "awaiting_human_review" for row in rows)
    assert "Existing AI-assisted label" not in rows[0]
    assert all(row["Original tweet text"].startswith("Original report ") for row in rows)
    assert all("#L" in row["Source record reference"] for row in rows)

    validation = validate_annotation_pilot(pilot_path, normalized_path, raw_dir)
    assert validation["validation_passed"] is True
    assert validation["rows_checked"] == 50
    assert validation["rows_pending_human_review"] == 50
    assert validation["rows_missing_reviewer_id"] == 50
    assert validation["rows_missing_review_date"] == 50
    assert validation["rows_missing_reviewer_entries"] == 50
    assert validation["original_text_mismatches"] == 0
    assert validation["raw_source_text_mismatches"] == 0
    assert validation["raw_source_identity_mismatches"] == 0
    assert validation["source_traceability_mismatches"] == 0


def test_validator_detects_invalid_values_duplicate_ids_and_source_mismatch(
    tmp_path: Path,
) -> None:
    queue_path, normalized_path, raw_dir = _make_sources(
        tmp_path, event_count=1, per_event=2
    )
    pilot_path = tmp_path / "pilot.csv"
    create_annotation_pilot(
        queue_path, normalized_path, pilot_path, size=2, seed=1
    )
    rows = _read_csv(pilot_path)
    rows[0]["Human reviewer label"] = "Made-up label"
    rows[0]["Human hazard category"] = "Tsunami; unknown category"
    rows[0]["Event-context label"] = "Warning maybe"
    rows[0]["Review status"] = "human_reviewed"
    rows[1]["Candidate ID"] = rows[0]["Candidate ID"]
    rows[1]["Original tweet text"] = "Altered original text"
    _write_csv(pilot_path, rows)

    result = validate_annotation_pilot(pilot_path, normalized_path, raw_dir)
    assert result["validation_passed"] is False
    assert result["duplicate_report_ids"] == [rows[0]["Candidate ID"]]
    assert len(result["invalid_label_or_status_values"]) == 3
    assert result["original_text_mismatches"] >= 1
    assert result["raw_source_text_mismatches"] == 1
    assert result["raw_source_identity_mismatches"] == 1
    assert result["source_traceability_mismatches"] >= 1
    assert result["incomplete_human_reviewed_rows"] == 1


def test_validator_reports_missing_required_pilot_fields(tmp_path: Path) -> None:
    _, normalized_path, raw_dir = _make_sources(tmp_path)
    pilot_path = tmp_path / "incomplete.csv"
    _write_csv(pilot_path, [{"Candidate ID": "event-00-1"}])

    result = validate_annotation_pilot(pilot_path, normalized_path, raw_dir)

    assert result["validation_passed"] is False
    assert result["required_fields_present"] is False
    assert "Human reviewer label" in result["missing_required_fields"]


def test_pilot_refuses_to_overwrite_an_existing_file(tmp_path: Path) -> None:
    queue_path, normalized_path, _ = _make_sources(tmp_path)
    pilot_path = tmp_path / "pilot_50.csv"
    pilot_path.write_text("existing annotations", encoding="utf-8")

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        create_annotation_pilot(queue_path, normalized_path, pilot_path)
    assert pilot_path.read_text(encoding="utf-8") == "existing annotations"


def test_pilot_creation_rejects_missing_queue_schema(tmp_path: Path) -> None:
    queue_path = tmp_path / "queue.csv"
    normalized_path = tmp_path / "normalized.csv"
    _write_csv(queue_path, [{"Candidate ID": "1"}])
    _write_csv(
        normalized_path,
        [
            {
                "report_id": "1",
                "report_text": "text",
                "source_event": "event",
                "source_file": "event.ndjson",
                "source_line_number": "1",
                "source_url": "https://zenodo.org/records/3713920",
            }
        ],
    )

    with pytest.raises(ValueError, match="Annotation queue is missing required fields"):
        create_annotation_pilot(queue_path, normalized_path, tmp_path / "pilot.csv")


def _make_reconciliation_rows():
    source_rows = []
    worksheet_rows = []
    annotations = [
        ("Confirmed", "Storm Surge", "Warning"),
        ("Irrelevant", "Not applicable", "General discussion"),
        ("Possibly relevant", "Extreme Waves", "Actual occurrence"),
    ]
    for index, (label, category, context) in enumerate(annotations, start=1):
        source_file = f"event-{index}.ndjson"
        line_number = str(index)
        candidate_id = (
            "'quoted-id" if index == 2 else ("source-id-1" if index == 1 else "")
        )
        source_rows.append(
            {
                "Candidate ID": candidate_id,
                "Source event": f"event-{index}",
                "Original tweet text": f"Report {index}",
                "Human reviewer label": "",
                "Human hazard category": "",
                "Event-context label": "",
                "Reviewer notes": "",
                "Review status": "awaiting_human_review",
                "Human reviewer ID": "",
                "Human review date": "",
                "Source file": source_file,
                "Source line number": line_number,
                "Source dataset URL": "https://example.test/dataset",
                "Source record reference": f"{source_file}#L{line_number}",
            }
        )
        worksheet_rows.append(
            {
                "Candidate ID": "1.23E+17" if index == 1 else candidate_id,
                "Source event": f"event-{index}",
                "Source file": source_file,
                "Source line number": line_number,
                "Original tweet text": f"Report {index}",
                "Human approved relevance": label,
                "Human approved hazard category": category,
                "Human approved event context": context,
                "Human reviewer notes": f"Evidence {index}",
                "Human review status": "Reviewed",
            }
        )
    return worksheet_rows, source_rows


def test_reconcile_restores_ids_normalizes_only_approved_values_and_flags_others():
    worksheet_rows, source_rows = _make_reconciliation_rows()

    reconciled, audit_log, flags = reconcile_rows(worksheet_rows, source_rows)

    assert [row["Candidate ID"] for row in reconciled] == [
        "source-id-1",
        "'quoted-id",
        "",
    ]
    assert reconciled[0]["Human reviewer label"] == "Confirmed ocean/coastal hazard"
    assert reconciled[0]["Human hazard category"] == "Storm surge"
    assert reconciled[0]["Reviewer notes"] == "Evidence 1"
    assert reconciled[0]["Event-context label"] == "Warning"
    assert reconciled[1]["Human hazard category"] == ""
    assert reconciled[2]["Human hazard category"] == "Extreme Waves"
    assert reconciled[2]["Human reviewer ID"] == ""
    assert reconciled[2]["Human review date"] == ""
    assert all(row["Review status"] == "awaiting_human_review" for row in reconciled)
    assert ("event-3.ndjson", "3") in flags
    assert any(
        entry["field"] == "Candidate ID"
        and entry["old_value"] == "1.23E+17"
        and entry["new_value"] == "source-id-1"
        for entry in audit_log
    )


def test_reconciled_validator_checks_canonical_values_status_and_irrelevant_category(
    tmp_path: Path,
):
    _, source_rows = _make_reconciliation_rows()
    valid_rows = []
    for row in source_rows:
        clean = dict(row)
        clean["Human reviewer label"] = "Confirmed ocean/coastal hazard"
        clean["Human hazard category"] = "Storm surge"
        clean["Event-context label"] = "Warning"
        clean["Review status"] = "awaiting_human_review"
        valid_rows.append(clean)

    valid_rows[0]["Human reviewer label"] = "Irrelevant"
    valid_rows[0]["Human hazard category"] = ""
    source_path = tmp_path / "source.csv"
    reconciled_path = tmp_path / "reconciled.csv"
    _write_csv(source_path, source_rows)
    _write_csv(reconciled_path, valid_rows)

    valid_result = validate_reconciled_pilot(reconciled_path, source_path)
    assert valid_result["validation_passed"] is True
    assert valid_result["rows_pending_human_review"] == 3

    signed_rows = [dict(row) for row in valid_rows]
    signed_rows[1]["Human reviewer ID"] = "reviewer-test"
    signed_rows[1]["Human review date"] = "2026-12-01"
    signed_rows[1]["Review status"] = "human_reviewed"
    _write_csv(reconciled_path, signed_rows)
    signed_result = validate_reconciled_pilot(reconciled_path, source_path)
    assert signed_result["validation_passed"] is True

    invalid_rows = [dict(row) for row in valid_rows]
    invalid_rows[0]["Human hazard category"] = "Tsunami"
    invalid_rows[1]["Human reviewer label"] = "Confirmed"
    invalid_rows[1]["Human hazard category"] = "Extreme Waves"
    invalid_rows[1]["Review status"] = "Reviewed"
    _write_csv(reconciled_path, invalid_rows)

    invalid_result = validate_reconciled_pilot(reconciled_path, source_path)
    assert invalid_result["validation_passed"] is False
    assert invalid_result["irrelevant_category_violations"]
    assert any("invalid reviewer label" in item for item in invalid_result["invalid_label_or_status_values"])
    assert any("invalid hazard category" in item for item in invalid_result["invalid_label_or_status_values"])
    assert any("invalid review status" in item for item in invalid_result["invalid_label_or_status_values"])


def _make_remaining_queue_sources(tmp_path: Path, row_count: int = 25):
    queue_rows = []
    pilot_rows = []
    normalized_rows = []
    for index in range(row_count):
        source_event = f"event-{index:02}"
        source_file = f"{source_event}.ndjson"
        line_number = str(index + 1)
        candidate_id = "" if index == 12 else str(389900000000000000 + index)
        if index == 5:
            text = "Coastal flooding near the shoreline."
        elif index == 6:
            text = "A harmful algal bloom and red tide were reported."
        else:
            text = f"Original report {index}"
        queue_row = {
            "Candidate ID": candidate_id,
            "Source event": source_event,
            "Original tweet text": text,
            "Existing AI-assisted label": "proposal must not be copied",
            "Existing explanation": "proposal rationale must not be copied",
            "Human reviewer label": "",
            "Human hazard category": "",
            "Event-context label": "",
            "Reviewer notes": "",
            "Review status": "awaiting_human_review",
            "Human reviewer ID": "",
            "Human review date": "",
            "Source file": source_file,
            "Source line number": line_number,
        }
        queue_rows.append(queue_row)
        normalized_rows.append(
            {
                "report_id": candidate_id,
                "report_text": text,
                "source_event": source_event,
                "source_file": source_file,
                "source_line_number": line_number,
                "source_url": "https://zenodo.org/records/3713920",
            }
        )
        if index < 5:
            pilot_rows.append(
                {
                    "Candidate ID": candidate_id,
                    "Source event": source_event,
                    "Original tweet text": text,
                    "Human reviewer label": "",
                    "Human hazard category": "",
                    "Event-context label": "",
                    "Reviewer notes": "",
                    "Review status": "awaiting_human_review",
                    "Human reviewer ID": "",
                    "Human review date": "",
                    "Source file": source_file,
                    "Source line number": line_number,
                    "Source dataset URL": "https://zenodo.org/records/3713920",
                    "Source record reference": f"{source_file}#L{line_number}",
                }
            )

    queue_path = tmp_path / "source_queue.csv"
    pilot_path = tmp_path / "source_pilot.csv"
    normalized_path = tmp_path / "normalized.csv"
    _write_csv(queue_path, queue_rows)
    _write_csv(pilot_path, pilot_rows)
    _write_csv(normalized_path, normalized_rows)
    return queue_path, pilot_path, normalized_path, queue_rows


def test_remaining_queue_is_blinded_partition_with_spreadsheet_safe_ids(
    tmp_path: Path,
):
    queue_path, pilot_path, normalized_path, source_rows = (
        _make_remaining_queue_sources(tmp_path)
    )
    remaining_path = tmp_path / "remaining.csv"
    calibration_path = tmp_path / "calibration.csv"

    result = create_remaining_annotation_files(
        queue_path,
        pilot_path,
        normalized_path,
        remaining_path,
        calibration_path,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        calibration_size=20,
        seed=17,
    )
    remaining = _read_csv(remaining_path)
    calibration = _read_csv(calibration_path)

    assert result["source_queue_rows"] == 25
    assert result["pilot_rows"] == 5
    assert result["pilot_remaining_overlap"] == 0
    assert result["partition_sum"] == 25
    assert result["remaining_rows"] == 20
    assert result["calibration_rows"] == 20
    assert tuple(remaining[0]) == PILOT_FIELDS
    assert tuple(calibration[0]) == PILOT_FIELDS
    assert "Existing AI-assisted label" not in remaining[0]
    assert "Existing explanation" not in calibration[0]
    assert all(
        not row[field].strip()
        for row in remaining + calibration
        for field in HUMAN_ANNOTATION_FIELDS
    )
    assert all(row["Review status"] == "awaiting_human_review" for row in remaining)
    assert all(row["Review status"] == "awaiting_human_review" for row in calibration)
    source_by_key = {
        (row["Source file"], row["Source line number"], row["Original tweet text"]):
        row
        for row in source_rows
    }
    for row in remaining:
        source = source_by_key[
            (row["Source file"], row["Source line number"], row["Original tweet text"])
        ]
        candidate_id = source["Candidate ID"]
        expected_id = f"'{candidate_id}" if candidate_id.isdigit() else candidate_id
        assert row["Candidate ID"] == expected_id
    assert any(not row["Candidate ID"] for row in remaining)

    source_keys = {
        (row["Source file"], row["Source line number"], row["Original tweet text"])
        for row in source_rows
    }
    pilot_keys = {
        (row["Source file"], row["Source line number"], row["Original tweet text"])
        for row in _read_csv(pilot_path)
    }
    remaining_keys = {
        (row["Source file"], row["Source line number"], row["Original tweet text"])
        for row in remaining
    }
    calibration_keys = {
        (row["Source file"], row["Source line number"], row["Original tweet text"])
        for row in calibration
    }
    assert pilot_keys.isdisjoint(remaining_keys)
    assert pilot_keys | remaining_keys == source_keys
    assert calibration_keys.issubset(remaining_keys)
    assert len(calibration_keys) == 20

    validation = validate_blinded_annotation_file(
        remaining_path,
        queue_path=queue_path,
        pilot_path=pilot_path,
        normalized_path=normalized_path,
        expected_rows=20,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        expected_remainder_rows=20,
    )
    assert validation["validation_passed"] is True
    assert validation["provenance_mismatches"] == 0
    assert validation["annotation_field_errors"] == 0

    calibration_validation = validate_blinded_annotation_file(
        calibration_path,
        queue_path=queue_path,
        pilot_path=pilot_path,
        normalized_path=normalized_path,
        expected_rows=20,
        full_remaining_path=remaining_path,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        expected_remainder_rows=20,
    )
    assert calibration_validation["validation_passed"] is True
    assert calibration_validation["pilot_remaining_overlap_rows"] == 0
    assert calibration_validation["provenance_mismatches"] == 0
    assert result["coastal_flood_text_matches_selected"] >= 1
    assert result["harmful_algal_bloom_text_matches_selected"] >= 1


def test_remaining_validator_rejects_annotations_and_pilot_overlap(tmp_path: Path):
    queue_path, pilot_path, normalized_path, _ = _make_remaining_queue_sources(
        tmp_path
    )
    remaining_path = tmp_path / "remaining.csv"
    calibration_path = tmp_path / "calibration.csv"
    create_remaining_annotation_files(
        queue_path,
        pilot_path,
        normalized_path,
        remaining_path,
        calibration_path,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        calibration_size=10,
        seed=19,
    )

    rows = _read_csv(calibration_path)
    pilot_row = _read_csv(pilot_path)[0]
    rows[0]["Human reviewer label"] = "Confirmed ocean/coastal hazard"
    rows[1]["Source file"] = pilot_row["Source file"]
    rows[1]["Source line number"] = pilot_row["Source line number"]
    rows[1]["Original tweet text"] = pilot_row["Original tweet text"]
    _write_csv(calibration_path, rows)

    result = validate_blinded_annotation_file(
        calibration_path,
        queue_path=queue_path,
        pilot_path=pilot_path,
        normalized_path=normalized_path,
        expected_rows=10,
        full_remaining_path=remaining_path,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        expected_remainder_rows=20,
    )
    assert result["validation_passed"] is False
    assert result["annotation_field_errors"] > 0
    assert result["pilot_remaining_overlap_rows"] == 1


def test_remaining_validator_accepts_signed_off_calibration_and_synced_rows(
    tmp_path: Path,
):
    queue_path, pilot_path, normalized_path, _ = _make_remaining_queue_sources(
        tmp_path
    )
    remaining_path = tmp_path / "remaining.csv"
    calibration_path = tmp_path / "calibration.csv"
    create_remaining_annotation_files(
        queue_path,
        pilot_path,
        normalized_path,
        remaining_path,
        calibration_path,
        expected_queue_rows=25,
        expected_pilot_rows=5,
        calibration_size=10,
        seed=23,
    )

    calibration = _read_csv(calibration_path)
    remaining = _read_csv(remaining_path)
    keys = {
        (row["Source file"], row["Source line number"], row["Original tweet text"])
        for row in calibration
    }
    for index, row in enumerate(calibration):
        row["Human reviewer label"] = (
            "Irrelevant" if index == 0 else "Confirmed ocean/coastal hazard"
        )
        row["Human hazard category"] = (
            "" if row["Human reviewer label"] == "Irrelevant" else "Tsunami"
        )
        row["Event-context label"] = "Warning"
        row["Reviewer notes"] = "Human-reviewed test decision."
        row["Review status"] = "human_reviewed"
        row["Human reviewer ID"] = "reviewer-test"
        row["Human review date"] = "2026-12-01"
    for row in remaining:
        key = (row["Source file"], row["Source line number"], row["Original tweet text"])
        if key in keys:
            completed = next(
                item
                for item in calibration
                if (
                    item["Source file"],
                    item["Source line number"],
                    item["Original tweet text"],
                )
                == key
            )
            row.update(
                {
                    field: completed[field]
                    for field in (
                        "Human reviewer label",
                        "Human hazard category",
                        "Event-context label",
                        "Reviewer notes",
                        "Review status",
                        "Human reviewer ID",
                        "Human review date",
                    )
                }
            )
    _write_csv(calibration_path, calibration)
    _write_csv(remaining_path, remaining)

    common = {
        "queue_path": queue_path,
        "pilot_path": pilot_path,
        "normalized_path": normalized_path,
        "expected_queue_rows": 25,
        "expected_pilot_rows": 5,
        "expected_remainder_rows": 20,
        "allow_human_reviewed": True,
        "expected_reviewed_rows": 10,
    }
    calibration_result = validate_blinded_annotation_file(
        calibration_path,
        expected_rows=10,
        full_remaining_path=remaining_path,
        **common,
    )
    remaining_result = validate_blinded_annotation_file(
        remaining_path,
        expected_rows=20,
        **common,
    )
    assert calibration_result["validation_passed"] is True
    assert calibration_result["rows_human_reviewed"] == 10
    assert calibration_result["rows_pending_human_review"] == 0
    assert remaining_result["validation_passed"] is True
    assert remaining_result["rows_human_reviewed"] == 10
    assert remaining_result["rows_pending_human_review"] == 10

    invalid = _read_csv(calibration_path)
    irrelevant = next(
        row for row in invalid if row["Human reviewer label"] == "Irrelevant"
    )
    irrelevant["Human hazard category"] = "Tsunami"
    _write_csv(calibration_path, invalid)
    invalid_result = validate_blinded_annotation_file(
        calibration_path,
        expected_rows=10,
        full_remaining_path=remaining_path,
        **common,
    )
    assert invalid_result["validation_passed"] is False
    assert any(
        "must have a blank category" in error for error in invalid_result["errors"]
    )
