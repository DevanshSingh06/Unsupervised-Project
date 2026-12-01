"""Field mapping from HumAID event records to the project schema."""

from typing import Any


NORMALIZED_SCHEMA = (
    "report_id",
    "report_text",
    "timestamp",
    "location",
    "platform",
    "hazard_category",
    "verified_event_id",
    "source_dataset",
    "source_url",
    "language",
)


def _optional_string(value: Any) -> str | None:
    if value is None or value == "":
        return None
    return str(value)


def map_humaid_record(
    record: dict[str, Any],
    revision: str,
) -> dict[str, str | None]:
    """Map available HumAID fields and leave unsupported schema fields missing.

    The source humanitarian `class_label` is preserved under the extra
    `source_class_label` key, never relabeled as an ocean-hazard category.
    """
    mapped: dict[str, str | None] = {
        "report_id": _optional_string(record.get("tweet_id")),
        "report_text": _optional_string(record.get("tweet_text")),
        "timestamp": None,
        "location": None,
        "platform": None,
        "hazard_category": None,
        "verified_event_id": None,
        "source_dataset": f"QCRI/HumAID-events@{revision}",
        "source_url": None,
        "language": None,
    }
    if "class_label" in record:
        mapped["source_class_label"] = _optional_string(record["class_label"])
    return mapped


def map_humaid_records(
    records: list[dict[str, Any]],
    revision: str,
) -> list[dict[str, str | None]]:
    """Map every source row in order, preserving duplicates and row count."""
    return [map_humaid_record(record, revision) for record in records]
