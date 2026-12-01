"""Non-destructive CrisisMMD TSV inspection, mapping, validation, and review aids."""

import argparse
import json
import logging
import re
from collections import Counter
from pathlib import Path
from typing import Sequence

import pandas as pd

from src.data.crisismmd_mapping import (
    event_identifier_from_filename,
    map_crisismmd_frame,
)
from src.data.crisismmd_source import (
    CRISISMMD_CARD_URL,
    CRISISMMD_EVENTS,
    CRISISMMD_FILES,
    CRISISMMD_LICENSE_URL,
    CRISISMMD_REVISION,
    CRISISMMD_REPOSITORY_URL,
    PROJECT_ROOT,
)
from src.data.dataset_validation import DatasetValidationReport, validate_dataframe


LOGGER = logging.getLogger(__name__)
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "crisismmd"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "crisismmd"
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"

CANDIDATE_PATTERNS = {
    "coastal_flooding": re.compile(
        r"\b(?:coastal|coastline|shoreline|tidal)\b.{0,40}\bflood(?:ing|ed|s)?\b"
        r"|\bflood(?:ing|ed|s)?\b.{0,40}\b(?:coastal|coastline|shoreline|tidal)\b",
        re.IGNORECASE,
    ),
    "storm_surge": re.compile(r"\bstorm\s+surges?\b", re.IGNORECASE),
    "tsunami": re.compile(r"\btsunamis?\b", re.IGNORECASE),
    "oil_spill": re.compile(r"\boil\s+(?:spill|slick)s?\b", re.IGNORECASE),
    "harmful_algal_bloom": re.compile(
        r"\b(?:(?:harmful|toxic)\s+)?algal\s+blooms?\b|\bred\s+tides?\b",
        re.IGNORECASE,
    ),
    "rogue_wave": re.compile(r"\brogue\s+waves?\b", re.IGNORECASE),
    "extreme_ocean_conditions": re.compile(
        r"\b(?:extreme|high|large|rough|dangerous|heavy)\s+"
        r"(?:ocean|sea|seas|wave|waves|swell|swells|surf)\b"
        r"|\b(?:high|rough|heavy|dangerous)\s+seas\b",
        re.IGNORECASE,
    ),
}
ANNOTATION_LABEL_COLUMNS = (
    "text_info",
    "image_info",
    "text_human",
    "image_human",
    "image_damage",
)


def load_crisismmd_tsv(path: Path) -> pd.DataFrame:
    """Load a tab-separated source file as strings, preserving identifiers."""
    return pd.read_csv(path, sep="\t", dtype="string", keep_default_na=False)


def _missing_mask(values: pd.Series, column: str) -> pd.Series:
    normalized = values.astype("string").str.strip()
    missing = normalized.eq("").fillna(True)
    if column in {"image_damage", "image_damage_conf"}:
        missing |= normalized.str.lower().eq("nan").fillna(False)
    return missing


def _source_url(filename: str, revision: str = CRISISMMD_REVISION) -> str:
    return (
        f"{CRISISMMD_REPOSITORY_URL}/resolve/{revision}/"
        f"files_individual_events/{filename}"
    )


def _distribution_lines(counts: dict[str, int]) -> list[str]:
    if not counts:
        return ["Not available."]
    lines = ["| Value | Count |", "| --- | ---: |"]
    lines.extend(
        f"| {json.dumps(value, ensure_ascii=False)} | {count} |"
        for value, count in sorted(counts.items())
    )
    return lines


def _field_missing_count(data: pd.DataFrame, column: str) -> int:
    return int(_missing_mask(data[column], column).sum())


def inspect_event_file(path: Path) -> dict[str, object]:
    """Compute quality statistics and fixed-order examples for one TSV file."""
    if path.name not in CRISISMMD_FILES:
        raise ValueError(f"Not a selected CrisisMMD event TSV: {path.name}")
    data = load_crisismmd_tsv(path)
    missing_counts = {
        column: _field_missing_count(data, column)
        for column in data.columns
    }

    ids = data["tweet_id"] if "tweet_id" in data.columns else pd.Series(dtype="string")
    valid_ids = ids[~_missing_mask(ids, "tweet_id")]
    id_counts = valid_ids.value_counts()
    text = data["tweet_text"] if "tweet_text" in data.columns else pd.Series(dtype="string")
    valid_text = text[~_missing_mask(text, "tweet_text")]
    text_counts = valid_text.value_counts()
    lengths = valid_text.str.len()
    text_statistics: dict[str, int | float | None] = {
        "non_empty_text_count": int(lengths.count()),
        "minimum": int(lengths.min()) if not lengths.empty else None,
        "median": float(lengths.median()) if not lengths.empty else None,
        "mean": float(lengths.mean()) if not lengths.empty else None,
        "maximum": int(lengths.max()) if not lengths.empty else None,
    }
    labels: dict[str, dict[str, int]] = {}
    for column in ANNOTATION_LABEL_COLUMNS:
        if column not in data.columns:
            continue
        values = data[column].astype("string").str.strip()
        values = values[~_missing_mask(data[column], column)]
        counts = values.value_counts()
        labels[column] = {str(value): int(count) for value, count in counts.items()}

    samples = [str(value)[:350] for value in valid_text.drop_duplicates().head(5).tolist()]
    return {
        "filename": path.name,
        "event_name": event_identifier_from_filename(path.name),
        "row_count": len(data),
        "column_count": len(data.columns),
        "columns": list(data.columns),
        "dtypes": {column: str(data[column].dtype) for column in data.columns},
        "missing_counts": missing_counts,
        "duplicate_tweet_id_rows": int(valid_ids.duplicated(keep="first").sum()),
        "duplicate_tweet_id_groups": int((id_counts > 1).sum()),
        "unique_tweet_id_count": int(valid_ids.nunique()),
        "duplicate_text_rows": int(valid_text.duplicated(keep="first").sum()),
        "duplicate_text_groups": int((text_counts > 1).sum()),
        "text_length_statistics": text_statistics,
        "event_name_column_present": "event_name" in data.columns,
        "event_name_distribution": (
            data["event_name"].value_counts().astype(int).to_dict()
            if "event_name" in data.columns
            else {}
        ),
        "annotation_label_distributions": labels,
        "samples": samples,
        "data": data,
    }


def build_normalized_dataset(
    raw_dir: Path = RAW_DIR,
    revision: str = CRISISMMD_REVISION,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """Map the four acquired TSVs without dropping duplicate source rows."""
    frames: list[pd.DataFrame] = []
    inspections: list[dict[str, object]] = []
    for filename in CRISISMMD_FILES:
        source_path = raw_dir / filename
        if not source_path.is_file():
            raise FileNotFoundError(f"Required acquired TSV is missing: {source_path}")
        inspection = inspect_event_file(source_path)
        source_data = inspection.pop("data")
        source_url = _source_url(filename, revision)
        frames.append(
            map_crisismmd_frame(source_data, filename, revision, source_url)
        )
        inspections.append(inspection)
    normalized = pd.concat(frames, ignore_index=True, sort=False)
    return normalized, inspections


def build_ocean_candidate_rows(
    raw_dir: Path = RAW_DIR,
    revision: str = CRISISMMD_REVISION,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Find keyword matches for human review; do not assign hazard labels."""
    candidates: list[dict[str, str | int]] = []
    category_row_counts: Counter[str] = Counter()
    for filename in CRISISMMD_FILES:
        source_path = raw_dir / filename
        if not source_path.is_file():
            raise FileNotFoundError(f"Required acquired TSV is missing: {source_path}")
        data = load_crisismmd_tsv(source_path)
        event_name = event_identifier_from_filename(filename)
        url = _source_url(filename, revision)
        for row_number, row in enumerate(data.to_dict(orient="records"), start=1):
            report_text = str(row.get("tweet_text", ""))
            if not report_text.strip():
                continue
            matched = [
                topic
                for topic, pattern in CANDIDATE_PATTERNS.items()
                if pattern.search(report_text)
            ]
            if not matched:
                continue
            category_row_counts.update(matched)
            mapped = {
                "report_id": str(row.get("tweet_id", "")),
                "report_text": report_text,
                "verified_event_id": event_name,
                "source_dataset": f"QCRI/CrisisMMD@{revision}",
                "source_url": url,
                "source_row_number": row_number,
                "candidate_topics": ";".join(matched),
                "relevance_review": "pending_manual_review",
            }
            candidates.append(mapped)
    columns = [
        "report_id",
        "report_text",
        "verified_event_id",
        "source_dataset",
        "source_url",
        "source_row_number",
        "candidate_topics",
        "relevance_review",
    ]
    return pd.DataFrame(candidates, columns=columns), {
        topic: int(category_row_counts[topic]) for topic in CANDIDATE_PATTERNS
    }


def render_event_inspection_report(
    inspections: Sequence[dict[str, object]],
    acquisition_manifest: dict[str, object],
) -> str:
    """Render actual per-event TSV fields, missingness, labels, and samples."""
    lines = [
        "# CrisisMMD v2.0 event TSV inspection",
        "",
        f"- Repository: `{acquisition_manifest['repository_id']}`",
        f"- Dataset card: {CRISISMMD_CARD_URL}",
        f"- Revision: `{acquisition_manifest['revision']}`",
        f"- Acquired at (UTC): `{acquisition_manifest['acquired_at_utc']}`",
        f"- License: {acquisition_manifest['license']} ({CRISISMMD_LICENSE_URL})",
        "",
        "The selected files are event-wise, but the inspected TSVs do not contain "
        "an `event_name` column. Event names below are taken from the documented "
        "event-specific filenames. All TSV columns were loaded as strings to "
        "preserve source IDs and tokens; this is the inspection parser dtype, "
        "not a source-declared type schema.",
        "",
        "## Event distribution",
        "",
        "| Event (documented filename) | Rows |",
        "| --- | ---: |",
    ]
    lines.extend(
        f"| `{item['event_name']}` | {item['row_count']} |"
        for item in inspections
    )
    lines.extend(
        (
            "",
            "## Per-event quality and schema",
            "",
        )
    )
    for item in inspections:
        lines.extend(
            (
                f"### {item['event_name']}",
                "",
                f"- File: `{item['filename']}`",
                f"- Rows: {item['row_count']}",
                f"- Columns: {item['column_count']}",
                f"- Duplicate tweet-ID rows after first occurrence: {item['duplicate_tweet_id_rows']} "
                f"({item['duplicate_tweet_id_groups']} duplicate-ID groups; "
                f"{item['unique_tweet_id_count']} unique IDs)",
                f"- Exact duplicate text rows after first occurrence: {item['duplicate_text_rows']} "
                f"({item['duplicate_text_groups']} text groups)",
                "",
                "#### Actual columns and parser dtypes",
                "",
                "| Column | Parser dtype | Missing values |",
                "| --- | --- | ---: |",
            )
        )
        lines.extend(
            f"| `{column}` | `{item['dtypes'][column]}` | {item['missing_counts'][column]} |"
            for column in item["columns"]
        )
        stats = item["text_length_statistics"]
        lines.extend(
            (
                "",
                "#### Report text lengths (characters)",
                "",
                f"- Non-empty texts: {stats['non_empty_text_count']}",
                f"- Minimum: {stats['minimum']}; median: {stats['median']}; "
                f"mean: {stats['mean']}; maximum: {stats['maximum']}",
                "",
                "#### Annotation label distributions",
                "",
            )
        )
        for column, counts in item["annotation_label_distributions"].items():
            lines.extend((f"**`{column}`**", ""))
            lines.extend(_distribution_lines(counts))
            lines.append("")
        if not item["annotation_label_distributions"]:
            lines.append("No recognized annotation columns were present.")
        lines.extend((        "#### Five distinct source-order sample texts", ""))
        for index, sample in enumerate(item["samples"], start=1):
            lines.append(f"{index}. {json.dumps(sample, ensure_ascii=False)}")
        lines.append("")
    lines.extend(
        (
            "## Interpretation notes",
            "",
            "- Source annotations include informativeness, humanitarian categories, "
            "and image damage. They are not ocean-hazard labels and are retained "
            "only as source annotation metadata.",
            "- Duplicate tweet IDs/texts are reported but not removed. The files "
            "contain multiple rows per tweet ID, consistent with multiple associated "
            "image records; the normalized output preserves every TSV row.",
            "- The `image_damage` and `image_damage_conf` fields use the literal "
            "`nan` token for missing annotation values; these are counted as missing "
            "in reports and mapped to blank processed metadata. Raw TSV bytes remain unchanged.",
            "",
        )
    )
    return "\n".join(lines)


def render_candidate_report(
    candidates: pd.DataFrame,
    category_row_counts: dict[str, int],
) -> str:
    """Describe text matches as manual-review candidates, not verified labels."""
    distinct_ids = int(candidates["report_id"].replace("", pd.NA).nunique()) if not candidates.empty else 0
    lines = [
        "# CrisisMMD ocean-hazard keyword candidates",
        "",
        f"- Candidate source rows: {len(candidates)}",
        f"- Distinct non-empty tweet IDs among candidates: {distinct_ids}",
        "",
        "**Keyword matches are leads for manual review only. They are not verified "
        "ocean-hazard reports or labels.** Event names and humanitarian annotation "
        "labels are not used in candidate matching. Source records are not deleted.",
        "",
        "Each candidate CSV row retains the source text and has "
        "`relevance_review=pending_manual_review`.",
        "",
        "| Candidate topic | Matching source rows |",
        "| --- | ---: |",
    ]
    lines.extend(
        f"| {topic.replace('_', ' ')} | {count} |"
        for topic, count in category_row_counts.items()
    )
    event_counts = (
        candidates["verified_event_id"].value_counts().to_dict()
        if not candidates.empty
        else {}
    )
    lines.extend(
        (
            "",
            "## Candidate rows by source event",
            "",
            "| Source event name | Candidate rows |",
            "| --- | ---: |",
        )
    )
    lines.extend(
        f"| `{event_name}` | {int(event_counts.get(event_name, 0))} |"
        for event_name in CRISISMMD_EVENTS
    )
    if candidates.empty:
        lines.extend(("", "No reports matched the configured search terms.", ""))
    else:
        lines.extend(("", "## Candidate examples (first five rows)", ""))
        for _, row in candidates.head(5).iterrows():
            lines.append(
                f"- `{row['verified_event_id']}` ({row['candidate_topics']}): "
                f"{json.dumps(str(row['report_text'])[:350], ensure_ascii=False)}"
            )
    return "\n".join(lines) + "\n"


def _render_validation_report(
    report: DatasetValidationReport,
    inspections: Sequence[dict[str, object]],
) -> str:
    """Run the established validator and add source-event row counts."""
    lines = [
        report.to_markdown("CrisisMMD normalized reports"),
        "",
        "## Event identifier distribution (external evaluation metadata)",
        "",
        "| Source event name | Rows |",
        "| --- | ---: |",
    ]
    lines.extend(
        f"| `{item['event_name']}` | {item['row_count']} |"
        for item in inspections
    )
    lines.extend(
        (
            "",
            "Duplicate IDs/texts are reported without deletion. The source TSV has "
            "multiple rows per tweet ID; consequently, report-ID uniqueness checks "
            "may fail even though all source rows were preserved. Do not treat "
            "humanitarian annotations or event identifiers as clustering features.",
            "",
        )
    )
    return "\n".join(lines)


def inspect_and_map_crisismmd(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
) -> tuple[dict[str, Path], bool]:
    """Create normalized data and reports, refusing to overwrite prior outputs."""
    manifest_path = raw_dir / "acquisition_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"CrisisMMD acquisition manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    normalized_path = processed_dir / "crisismmd_normalized.csv"
    candidate_csv_path = processed_dir / "crisismmd_ocean_hazard_candidates.csv"
    event_report_path = reports_dir / "crisismmd_event_inspection.md"
    candidate_report_path = reports_dir / "crisismmd_ocean_hazard_candidates.md"
    validation_report_path = reports_dir / "crisismmd_validation.md"
    outputs = (
        normalized_path,
        candidate_csv_path,
        event_report_path,
        candidate_report_path,
        validation_report_path,
    )
    existing = [str(path) for path in outputs if path.exists()]
    if existing:
        raise FileExistsError(
            "Refusing to overwrite existing CrisisMMD inspection output(s): "
            + ", ".join(existing)
        )

    normalized, inspections = build_normalized_dataset(raw_dir, manifest["revision"])
    candidates, category_counts = build_ocean_candidate_rows(raw_dir, manifest["revision"])
    validation = validate_dataframe(normalized)
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    normalized.to_csv(normalized_path, index=False, encoding="utf-8")
    candidates.to_csv(candidate_csv_path, index=False, encoding="utf-8")
    event_report_path.write_text(
        render_event_inspection_report(inspections, manifest),
        encoding="utf-8",
    )
    candidate_report_path.write_text(
        render_candidate_report(candidates, category_counts),
        encoding="utf-8",
    )
    validation_report_path.write_text(
        _render_validation_report(validation, inspections),
        encoding="utf-8",
    )
    return (
        {
            "normalized_csv": normalized_path,
            "candidate_csv": candidate_csv_path,
            "event_report": event_report_path,
            "candidate_report": candidate_report_path,
            "validation_report": validation_report_path,
        },
        validation.is_valid,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Inspect an existing local CrisisMMD acquisition."""
    parser = argparse.ArgumentParser(
        description="Inspect, map, validate, and generate manual-review candidates from CrisisMMD."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=RAW_DIR,
        help="Directory containing the four selected TSVs and acquisition manifest.",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        outputs, is_valid = inspect_and_map_crisismmd(args.raw_dir)
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as error:
        LOGGER.error("CrisisMMD inspection failed: %s", error)
        return 2
    for name, path in outputs.items():
        LOGGER.info("%s: %s", name, path)
    if not is_valid:
        LOGGER.warning(
            "Normalized dataset validation found quality issues; review %s",
            outputs["validation_report"],
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
