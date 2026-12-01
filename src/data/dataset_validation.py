"""Validation utilities for normalized ocean-hazard report datasets."""

import argparse
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pandas as pd


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"

REQUIRED_COLUMNS = ("report_id", "report_text", "source_dataset")
OPTIONAL_COLUMNS = (
    "timestamp",
    "location",
    "platform",
    "hazard_category",
    "verified_event_id",
    "source_url",
    "language",
)


@dataclass
class DatasetValidationReport:
    """Data-quality findings for one normalized reports table."""

    row_count: int
    column_count: int
    missing_required_columns: list[str]
    missing_report_id_count: int
    missing_report_text_count: int
    missing_source_dataset_count: int
    duplicate_report_id_count: int
    duplicate_report_id_groups: int
    exact_duplicate_report_count: int
    exact_duplicate_text_groups: int
    invalid_timestamp_count: int
    missing_metadata: dict[str, dict[str, int | bool | float]]
    text_length_statistics: dict[str, int | float | None]
    language_distribution: dict[str, int]
    hazard_category_distribution: dict[str, int]

    @property
    def is_valid(self) -> bool:
        """Return whether required fields and record-level checks passed."""
        return not any(
            (
                self.row_count == 0,
                self.missing_required_columns,
                self.missing_report_id_count,
                self.missing_report_text_count,
                self.missing_source_dataset_count,
                self.duplicate_report_id_count,
                self.exact_duplicate_report_count,
                self.invalid_timestamp_count,
            )
        )

    def to_markdown(self, dataset_name: str) -> str:
        """Render findings as a readable, reproducible Markdown report."""
        status = "PASS" if self.is_valid else "FAIL"
        lines = [
            f"# Dataset validation report: {dataset_name}",
            "",
            f"- **Status:** {status}",
            f"- **Rows:** {self.row_count}",
            f"- **Columns:** {self.column_count}",
            f"- **Missing required columns:** {', '.join(self.missing_required_columns) or 'None'}",
            f"- **Rows with missing report IDs:** {self.missing_report_id_count}",
            f"- **Rows with missing or empty report text:** {self.missing_report_text_count}",
            f"- **Rows with missing source dataset:** {self.missing_source_dataset_count}",
            f"- **Duplicate report ID rows (after first occurrence):** {self.duplicate_report_id_count}",
            f"- **Duplicate report ID groups:** {self.duplicate_report_id_groups}",
            f"- **Exact duplicate report-text rows (after first occurrence):** {self.exact_duplicate_report_count}",
            f"- **Exact duplicate report-text groups:** {self.exact_duplicate_text_groups}",
            f"- **Invalid non-empty timestamps:** {self.invalid_timestamp_count}",
            "",
            "## Report text length (characters)",
            "",
            "| Statistic | Value |",
            "| --- | ---: |",
        ]
        lines.extend(
            f"| {name} | {value if value is not None else 'N/A'} |"
            for name, value in self.text_length_statistics.items()
        )

        lines.extend(("", "## Missing metadata", "", "| Column | Column absent | Missing values | Missing (%) |", "| --- | ---: | ---: | ---: |"))
        for column, counts in self.missing_metadata.items():
            lines.append(
                f"| {column} | {counts['column_absent']} | "
                f"{counts['missing_count']} | {counts['missing_percent']:.2f} |"
            )

        lines.extend(("", "## Language distribution", ""))
        lines.extend(_distribution_lines(self.language_distribution))
        lines.extend(("", "## Hazard category distribution", ""))
        lines.extend(_distribution_lines(self.hazard_category_distribution))
        lines.extend(
            (
                "",
                "> Hazard categories and verified-event identifiers are reported as metadata only. "
                "They must not be used as clustering input.",
                "",
            )
        )
        return "\n".join(lines)


def _distribution_lines(distribution: dict[str, int]) -> list[str]:
    if not distribution:
        return ["Not available (column absent or no populated values)."]
    lines = ["| Value | Count |", "| --- | ---: |"]
    lines.extend(
        f"| {json.dumps(value, ensure_ascii=False)} | {count} |"
        for value, count in distribution.items()
    )
    return lines


def _normalized_text_column(data: pd.DataFrame, column: str) -> pd.Series:
    """Return a nullable string column, or an all-missing series if absent."""
    if column not in data.columns:
        return pd.Series(pd.NA, index=data.index, dtype="string")
    return data[column].astype("string")


def _is_missing_or_blank(values: pd.Series) -> pd.Series:
    return values.isna() | values.str.strip().eq("").fillna(True)


def _distribution(data: pd.DataFrame, column: str) -> dict[str, int]:
    if column not in data.columns:
        return {}
    values = data[column].astype("string").str.strip()
    values = values[~_is_missing_or_blank(values)]
    counts = values.value_counts(sort=False)
    return {str(value): int(counts[value]) for value in sorted(counts.index)}


def validate_dataframe(data: pd.DataFrame) -> DatasetValidationReport:
    """Inspect a dataset without deleting or changing any records."""
    missing_required_columns = [column for column in REQUIRED_COLUMNS if column not in data.columns]

    report_ids = _normalized_text_column(data, "report_id")
    report_text = _normalized_text_column(data, "report_text")
    source_dataset = _normalized_text_column(data, "source_dataset")

    missing_ids = _is_missing_or_blank(report_ids)
    missing_text = _is_missing_or_blank(report_text)
    missing_sources = _is_missing_or_blank(source_dataset)

    valid_ids = report_ids[~missing_ids]
    duplicate_id_mask = valid_ids.duplicated(keep="first")
    duplicate_report_id_count = int(duplicate_id_mask.sum())
    duplicate_report_id_groups = int((valid_ids.value_counts() > 1).sum())

    populated_text = report_text[~missing_text]
    duplicate_text_mask = populated_text.duplicated(keep="first")
    exact_duplicate_report_count = int(duplicate_text_mask.sum())
    exact_duplicate_text_groups = int((populated_text.value_counts() > 1).sum())

    invalid_timestamp_count = 0
    if "timestamp" in data.columns:
        timestamps = _normalized_text_column(data, "timestamp")
        non_empty_timestamps = timestamps[~_is_missing_or_blank(timestamps)]
        parsed_timestamps = pd.to_datetime(
            non_empty_timestamps,
            format="mixed",
            errors="coerce",
            utc=True,
        )
        invalid_timestamp_count = int(parsed_timestamps.isna().sum())

    missing_metadata: dict[str, dict[str, int | bool | float]] = {}
    for column in OPTIONAL_COLUMNS:
        column_absent = column not in data.columns
        missing_count = int(_is_missing_or_blank(_normalized_text_column(data, column)).sum())
        missing_metadata[column] = {
            "column_absent": column_absent,
            "missing_count": missing_count,
            "missing_percent": (100.0 * missing_count / len(data)) if len(data) else 0.0,
        }

    text_lengths = report_text[~missing_text].str.len()
    statistics: dict[str, int | float | None] = {
        "non_empty_text_count": int(text_lengths.count()),
        "minimum": int(text_lengths.min()) if not text_lengths.empty else None,
        "median": float(text_lengths.median()) if not text_lengths.empty else None,
        "mean": float(text_lengths.mean()) if not text_lengths.empty else None,
        "maximum": int(text_lengths.max()) if not text_lengths.empty else None,
    }

    return DatasetValidationReport(
        row_count=len(data),
        column_count=len(data.columns),
        missing_required_columns=missing_required_columns,
        missing_report_id_count=int(missing_ids.sum()) if "report_id" in data.columns else len(data),
        missing_report_text_count=int(missing_text.sum()) if "report_text" in data.columns else len(data),
        missing_source_dataset_count=int(missing_sources.sum()) if "source_dataset" in data.columns else len(data),
        duplicate_report_id_count=duplicate_report_id_count,
        duplicate_report_id_groups=duplicate_report_id_groups,
        exact_duplicate_report_count=exact_duplicate_report_count,
        exact_duplicate_text_groups=exact_duplicate_text_groups,
        invalid_timestamp_count=invalid_timestamp_count,
        missing_metadata=missing_metadata,
        text_length_statistics=statistics,
        language_distribution=_distribution(data, "language"),
        hazard_category_distribution=_distribution(data, "hazard_category"),
    )


def load_csv_dataset(csv_path: Path) -> pd.DataFrame:
    """Load a CSV using string columns so IDs and text remain unchanged."""
    return pd.read_csv(csv_path, dtype="string", keep_default_na=False)


def validate_csv_file(csv_path: Path, reports_dir: Path = REPORTS_DIR) -> tuple[DatasetValidationReport, Path]:
    """Validate a CSV and write a Markdown report without changing the CSV."""
    raw_directory = RAW_DATA_DIR.resolve()
    resolved_csv = csv_path.resolve(strict=True)
    if not resolved_csv.is_relative_to(raw_directory):
        raise ValueError(f"CSV must be located in {raw_directory}.")
    if resolved_csv.suffix.lower() != ".csv":
        raise ValueError("Input dataset must be a .csv file.")
    if not resolved_csv.is_file():
        raise ValueError(f"Input dataset is not a file: {resolved_csv}")

    data = load_csv_dataset(resolved_csv)
    report = validate_dataframe(data)
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"validation_{resolved_csv.stem}.md"
    report_path.write_text(report.to_markdown(resolved_csv.name), encoding="utf-8")
    return report, report_path


def main(argv: Sequence[str] | None = None) -> int:
    """Validate one CSV from data/raw and save findings under outputs/reports."""
    parser = argparse.ArgumentParser(
        description="Validate a normalized report CSV stored in the project's data/raw directory."
    )
    parser.add_argument(
        "csv_file",
        type=Path,
        help="CSV file path (absolute or relative to the project root) within data/raw/.",
    )
    args = parser.parse_args(argv)
    csv_path = args.csv_file if args.csv_file.is_absolute() else PROJECT_ROOT / args.csv_file

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        report, report_path = validate_csv_file(csv_path)
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as error:
        LOGGER.error("Dataset validation could not be completed: %s", error)
        return 2

    LOGGER.info(
        "Validation %s for %s rows; report saved to %s",
        "passed" if report.is_valid else "found issues",
        report.row_count,
        report_path,
    )
    return 0 if report.is_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
