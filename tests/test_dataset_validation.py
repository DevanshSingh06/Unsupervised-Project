"""Tests for normalized dataset validation."""

import pandas as pd

from src.data.dataset_validation import validate_csv_file, validate_dataframe


def valid_dataset() -> pd.DataFrame:
    """Build a small in-memory fixture for validator tests, not a research dataset."""
    return pd.DataFrame(
        {
            "report_id": ["id-1", "id-2"],
            "report_text": ["Text one", "Text two"],
            "source_dataset": ["documented-source", "documented-source"],
            "timestamp": ["2025-01-01T10:00:00Z", "2025-01-02T11:00:00Z"],
            "language": ["en", "en"],
            "hazard_category": ["category-a", "category-b"],
        },
        dtype="string",
    )


def test_valid_dataset_passes_and_reports_distributions() -> None:
    report = validate_dataframe(valid_dataset())

    assert report.is_valid
    assert report.row_count == 2
    assert report.language_distribution == {"en": 2}
    assert report.hazard_category_distribution == {"category-a": 1, "category-b": 1}
    assert report.text_length_statistics["mean"] == 8.0


def test_missing_required_columns_are_reported() -> None:
    report = validate_dataframe(pd.DataFrame({"report_text": ["Text"]}))

    assert not report.is_valid
    assert report.missing_required_columns == ["report_id", "source_dataset"]


def test_empty_report_text_is_reported() -> None:
    data = valid_dataset()
    data.loc[0, "report_text"] = "  "

    report = validate_dataframe(data)

    assert not report.is_valid
    assert report.missing_report_text_count == 1


def test_duplicate_ids_and_exact_duplicate_texts_are_reported_without_deleting_rows() -> None:
    data = valid_dataset()
    data.loc[1, "report_id"] = "id-1"
    data.loc[1, "report_text"] = "Text one"

    report = validate_dataframe(data)

    assert not report.is_valid
    assert report.row_count == 2
    assert report.duplicate_report_id_count == 1
    assert report.duplicate_report_id_groups == 1
    assert report.exact_duplicate_report_count == 1
    assert report.exact_duplicate_text_groups == 1


def test_invalid_nonempty_timestamp_is_reported() -> None:
    data = valid_dataset()
    data.loc[0, "timestamp"] = "not-a-timestamp"

    report = validate_dataframe(data)

    assert not report.is_valid
    assert report.invalid_timestamp_count == 1


def test_missing_optional_metadata_is_reported_but_does_not_fail() -> None:
    data = valid_dataset().drop(columns=["timestamp"])
    data["source_url"] = pd.NA

    report = validate_dataframe(data)

    assert report.is_valid
    assert report.missing_metadata["timestamp"]["column_absent"]
    assert report.missing_metadata["location"]["column_absent"]
    assert report.missing_metadata["platform"]["column_absent"]
    assert report.missing_metadata["source_url"]["missing_count"] == 2


def test_csv_validation_writes_report_without_modifying_input(tmp_path, monkeypatch) -> None:
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    csv_path = raw_dir / "reports.csv"
    original_bytes = (
        b"report_id,report_text,source_dataset\n"
        b"01,Text,documented-source\n"
    )
    csv_path.write_bytes(original_bytes)
    reports_dir = tmp_path / "outputs" / "reports"
    monkeypatch.setattr("src.data.dataset_validation.RAW_DATA_DIR", raw_dir)

    report, report_path = validate_csv_file(csv_path, reports_dir)

    assert report.is_valid
    assert csv_path.read_bytes() == original_bytes
    assert report_path == reports_dir / "validation_reports.md"
    assert report_path.is_file()
    assert "Status:** PASS" in report_path.read_text(encoding="utf-8")
