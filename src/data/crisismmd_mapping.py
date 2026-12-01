"""Map CrisisMMD event TSV rows to the normalized report schema."""

import pandas as pd

from src.data.crisismmd_source import (
    CRISISMMD_EVENTS,
    CRISISMMD_FILES,
    CRISISMMD_REPOSITORY,
)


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
ANNOTATION_COLUMNS = (
    "text_info",
    "text_info_conf",
    "image_info",
    "image_info_conf",
    "text_human",
    "text_human_conf",
    "image_human",
    "image_human_conf",
    "image_damage",
    "image_damage_conf",
)


def _source_value(value: object, column: str) -> str:
    """Return a source field as text, translating known TSV missing markers."""
    if pd.isna(value):
        return ""
    text = str(value)
    if not text.strip() or (
        column in {"image_damage", "image_damage_conf", "event_name"}
        and text.strip().lower() == "nan"
    ):
        return ""
    return text


def event_identifier_from_filename(source_filename: str) -> str:
    """Resolve a documented event-wise filename to its source event name."""
    if source_filename not in CRISISMMD_FILES:
        raise ValueError(f"Unrecognized CrisisMMD event file: {source_filename}")
    event_name = source_filename.removesuffix("_final_data.tsv")
    if event_name not in CRISISMMD_EVENTS:
        raise ValueError(f"No documented CrisisMMD event for {source_filename}")
    return event_name


def map_crisismmd_frame(
    source: pd.DataFrame,
    source_filename: str,
    revision: str,
    source_url: str,
) -> pd.DataFrame:
    """Map all source rows without deduplication or inferred hazard labels.

    The documented event-specific file name supplies an event identifier when
    the TSV lacks an event-name column. Event and humanitarian annotations are
    retained only as evaluation metadata, not as clustering features.
    """
    file_event_name = event_identifier_from_filename(source_filename)
    source_dataset = f"{CRISISMMD_REPOSITORY}@{revision}"
    mapped_rows: list[dict[str, str]] = []

    for _, row in source.iterrows():
        event_value = _source_value(row.get("event_name", ""), "event_name")
        mapped = {
            "report_id": _source_value(row.get("tweet_id", ""), "tweet_id"),
            "report_text": _source_value(row.get("tweet_text", ""), "tweet_text"),
            "timestamp": "",
            "location": "",
            "platform": "",
            "hazard_category": "",
            "verified_event_id": event_value or file_event_name,
            "source_dataset": source_dataset,
            "source_url": source_url,
            "language": "",
        }

        for column in source.columns:
            if column in {"tweet_id", "tweet_text", "event_name"}:
                continue
            prefix = (
                "source_annotation_"
                if column in ANNOTATION_COLUMNS or "label" in column.lower()
                or "human" in column.lower() or "inform" in column.lower()
                or "damage" in column.lower()
                else "source_"
            )
            mapped[f"{prefix}{column}"] = _source_value(row[column], column)
        mapped_rows.append(mapped)

    columns = list(NORMALIZED_SCHEMA)
    if mapped_rows:
        columns.extend(
            column
            for column in mapped_rows[0]
            if column not in NORMALIZED_SCHEMA
        )
    return pd.DataFrame(mapped_rows, columns=columns)
