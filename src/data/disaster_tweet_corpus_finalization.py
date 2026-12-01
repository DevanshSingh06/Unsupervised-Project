"""Prepare an auditable human-review queue and provisional candidate views."""

import argparse
import csv
import json
import os
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from sklearn.model_selection import train_test_split

from src.data.disaster_tweet_corpus_source import PROJECT_ROOT


DEFAULT_CANDIDATES = (
    PROJECT_ROOT
    / "outputs"
    / "tables"
    / "disaster_tweet_corpus_ocean_hazard_candidates.csv"
)
DEFAULT_NORMALIZED = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "disaster_tweet_corpus_normalized.csv"
)
DEFAULT_REVIEW_DIR = PROJECT_ROOT / "data" / "processed" / "manual_review"
DEFAULT_PROCESSED_DIR = (
    PROJECT_ROOT / "data" / "processed" / "disaster_tweet_corpus_2020"
)
DEFAULT_FINALIZED_PILOT = (
    PROJECT_ROOT / "outputs" / "reports" / "pilot_50_human_review_finalized.csv"
)
DEFAULT_REMAINING_REVIEW = (
    DEFAULT_REVIEW_DIR / "remaining_757_annotation_queue.csv"
)
DEFAULT_GOLD_STANDARD_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
GOLD_STANDARD_STEM = "ocean_hazard_gold_standard"

HUMAN_LABELS = (
    "Confirmed ocean/coastal hazard",
    "Possibly relevant",
    "Irrelevant",
    "Cannot determine",
)
HAZARD_CATEGORIES = (
    "Tsunami",
    "Storm surge",
    "Coastal flooding",
    "Extreme waves/high surf",
    "Oil spill",
    "Harmful algal bloom",
    "Tropical cyclone coastal impact",
    "Other ocean/coastal hazard",
)
EVENT_CONTEXT_LABELS = (
    "Actual occurrence",
    "Warning",
    "Prediction",
    "General discussion",
    "Historical reference",
    "Unclear",
)

REVIEW_FIELDS = (
    "Candidate ID",
    "Source event",
    "Original tweet text",
    "Existing AI-assisted label",
    "Existing explanation",
    "Human reviewer label",
    "Human hazard category",
    "Event-context label",
    "Reviewer notes",
    "Review status",
    "Human reviewer ID",
    "Human review date",
    "Source file",
    "Source line number",
)
HUMAN_FIELDS = (
    "Human reviewer label",
    "Human hazard category",
    "Event-context label",
    "Reviewer notes",
    "Human reviewer ID",
    "Human review date",
)
DEDUP_FIELDS = (
    "report_text",
    "record_count",
    "source_references_json",
    "source_annotation_values_json",
    "annotation_conflict",
)
CANDIDATE_FIELDS = (
    "report_id",
    "source_event",
    "source_file",
    "source_line_number",
    "original_report_text",
    "existing_ai_assisted_label",
    "existing_explanation",
    "final_human_verified_status",
    "review_status",
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(
    path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _source_key(row: dict[str, str]) -> tuple[str, str]:
    return row.get("source_file", ""), row.get("source_line_number", "")


def _assert_source_traceability(
    candidates: list[dict[str, str]], source_records: list[dict[str, str]]
) -> None:
    source_by_key = {_source_key(row): row for row in source_records}
    if len(source_by_key) != len(source_records):
        raise ValueError("Source file/line references are not unique.")
    for candidate in candidates:
        source = source_by_key.get(_source_key(candidate))
        if source is None:
            raise ValueError(
                "Candidate source reference does not resolve: "
                f"{candidate.get('source_file')}:{candidate.get('source_line_number')}"
            )
        if (
            candidate.get("original_report_text") != source.get("report_text")
            or candidate.get("report_id", "") != source.get("report_id", "")
            or candidate.get("event_source", "") != source.get("source_event", "")
        ):
            raise ValueError(
                "Candidate text or provenance differs from its source record: "
                f"{candidate.get('source_file')}:{candidate.get('source_line_number')}"
            )


def _make_review_rows(
    candidates: list[dict[str, str]],
) -> list[dict[str, str]]:
    rows = []
    for candidate in candidates:
        rows.append(
            {
                "Candidate ID": candidate.get("report_id", ""),
                "Source event": candidate.get("event_source", ""),
                "Original tweet text": candidate.get("original_report_text", ""),
                "Existing AI-assisted label": candidate.get("relevance_category", ""),
                "Existing explanation": candidate.get("reason_for_classification", ""),
                "Human reviewer label": "",
                "Human hazard category": "",
                "Event-context label": "",
                "Reviewer notes": "",
                "Review status": "awaiting_human_review",
                "Human reviewer ID": "",
                "Human review date": "",
                "Source file": candidate.get("source_file", ""),
                "Source line number": candidate.get("source_line_number", ""),
            }
        )
    return rows


def _make_deduplicated_rows(
    source_records: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for record in source_records:
        groups[record.get("report_text", "")].append(record)

    rows = []
    duplicate_groups = 0
    duplicate_excess = 0
    annotation_conflict_groups = 0
    for text, records in groups.items():
        references = [
            {
                "report_id": record.get("report_id", ""),
                "source_event": record.get("source_event", ""),
                "source_file": record.get("source_file", ""),
                "source_line_number": record.get("source_line_number", ""),
                "source_annotation_relevance": record.get(
                    "source_annotation_relevance", ""
                ),
            }
            for record in records
        ]
        annotation_values = [
            record.get("source_annotation_relevance", "") for record in records
        ]
        nonempty_annotations = {value for value in annotation_values if value != ""}
        annotation_conflict = len(nonempty_annotations) > 1
        if len(records) > 1:
            duplicate_groups += 1
            duplicate_excess += len(records) - 1
        annotation_conflict_groups += int(annotation_conflict)
        rows.append(
            {
                "report_text": text,
                "record_count": len(records),
                "source_references_json": json.dumps(
                    references, ensure_ascii=False, separators=(",", ":")
                ),
                "source_annotation_values_json": json.dumps(
                    annotation_values, ensure_ascii=False, separators=(",", ":")
                ),
                "annotation_conflict": str(annotation_conflict).lower(),
            }
        )
    return rows, {
        "exact_text_groups": len(groups),
        "exact_duplicate_text_groups": duplicate_groups,
        "exact_duplicate_excess_records": duplicate_excess,
        "duplicate_text_groups_with_annotation_conflicts": annotation_conflict_groups,
    }


def finalize_disaster_tweet_corpus(
    candidates_path: Path = DEFAULT_CANDIDATES,
    normalized_path: Path = DEFAULT_NORMALIZED,
    review_dir: Path = DEFAULT_REVIEW_DIR,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
) -> dict[str, Any]:
    """Write the review queue and distinct provisional/analytical CSV views."""
    candidates = _read_csv(candidates_path)
    source_records = _read_csv(normalized_path)
    _assert_source_traceability(candidates, source_records)

    review_path = review_dir / "disaster_tweet_corpus_2020_annotation_queue.csv"
    unreviewed_path = processed_dir / "ocean_hazard_candidates_unreviewed.csv"
    verified_path = processed_dir / "ocean_hazard_candidates_human_verified.csv"
    deduplicated_path = (
        processed_dir / "disaster_tweet_corpus_exact_text_analytical_view.csv"
    )
    existing_outputs = [
        path
        for path in (review_path, unreviewed_path, verified_path, deduplicated_path)
        if path.exists()
    ]
    if existing_outputs:
        paths = ", ".join(str(path) for path in existing_outputs)
        raise FileExistsError(
            f"Refusing to overwrite review or finalization outputs: {paths}"
        )

    review_rows = _make_review_rows(candidates)
    unreviewed_rows = [
        {
            "report_id": row["Candidate ID"],
            "source_event": row["Source event"],
            "source_file": row["Source file"],
            "source_line_number": row["Source line number"],
            "original_report_text": row["Original tweet text"],
            "existing_ai_assisted_label": row["Existing AI-assisted label"],
            "existing_explanation": row["Existing explanation"],
            "final_human_verified_status": "",
            "review_status": row["Review status"],
        }
        for row in review_rows
    ]
    deduplicated_rows, duplicate_stats = _make_deduplicated_rows(source_records)

    _write_csv(review_path, REVIEW_FIELDS, review_rows)
    _write_csv(unreviewed_path, CANDIDATE_FIELDS, unreviewed_rows)
    _write_csv(verified_path, CANDIDATE_FIELDS, [])
    _write_csv(deduplicated_path, DEDUP_FIELDS, deduplicated_rows)

    confirmed_label = "Confirmed ocean/coastal relevance"
    confirmed_rows = [
        row
        for row in candidates
        if row.get("relevance_category") == confirmed_label and row.get("report_id")
    ]
    candidate_ids = {row["report_id"] for row in candidates if row.get("report_id")}
    return {
        "candidate_rows_awaiting_human_review": len(review_rows),
        "candidate_unique_ids_awaiting_human_review": len(candidate_ids),
        "candidate_rows_without_id": sum(not row.get("report_id") for row in candidates),
        "legacy_confirmed_candidate_rows": len(confirmed_rows),
        "legacy_confirmed_candidate_ids": len(
            {row["report_id"] for row in confirmed_rows}
        ),
        "human_verified_candidate_rows": 0,
        "source_records_preserved": len(source_records),
        "deduplicated_analytical_rows": len(deduplicated_rows),
        **duplicate_stats,
        "review_queue": str(review_path),
        "unreviewed_candidates": str(unreviewed_path),
        "human_verified_candidates": str(verified_path),
        "deduplicated_analytical_view": str(deduplicated_path),
    }


def _read_human_review_csv(
    path: Path, expected_fields: tuple[str, ...]
) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != expected_fields:
            raise ValueError(f"{path} does not match the canonical annotation schema.")
        return list(reader)


def validate_human_reviewed_corpus(
    rows: list[dict[str, str]], expected_rows: int | None = None
) -> dict[str, Any]:
    """Validate canonical annotations and unique source references in a merged corpus."""
    errors: list[str] = []
    if expected_rows is not None and len(rows) != expected_rows:
        errors.append(f"Expected {expected_rows} rows; found {len(rows)}.")

    seen_keys: set[tuple[str, str]] = set()
    for row_number, row in enumerate(rows, start=2):
        source_key = (
            row.get("Source file", "").strip(),
            row.get("Source line number", "").strip(),
        )
        if not all(source_key):
            errors.append(f"Row {row_number}: source file and line number are required.")
        elif source_key in seen_keys:
            errors.append(
                f"Row {row_number}: duplicate source reference "
                f"{source_key[0]}:{source_key[1]}."
            )
        seen_keys.add(source_key)

        if not row.get("Original tweet text", "").strip():
            errors.append(f"Row {row_number}: original tweet text is required.")
        if row.get("Review status", "").strip() != "human_reviewed":
            errors.append(f"Row {row_number}: review status must be human_reviewed.")

        label = row.get("Human reviewer label", "").strip()
        if label not in HUMAN_LABELS:
            errors.append(f"Row {row_number}: invalid reviewer label {label!r}.")

        category_text = row.get("Human hazard category", "").strip()
        categories = (
            [part.strip() for part in category_text.split(";")]
            if category_text
            else []
        )
        if any(category not in HAZARD_CATEGORIES for category in categories):
            errors.append(
                f"Row {row_number}: invalid hazard category {category_text!r}."
            )
        if len(categories) != len(set(categories)):
            errors.append(f"Row {row_number}: duplicate hazard category.")
        if label == "Irrelevant" and category_text:
            errors.append(
                f"Row {row_number}: Irrelevant reports must have a blank category."
            )

        context = row.get("Event-context label", "").strip()
        if context not in EVENT_CONTEXT_LABELS:
            errors.append(f"Row {row_number}: invalid event context {context!r}.")
        if not row.get("Human reviewer ID", "").strip():
            errors.append(f"Row {row_number}: Human reviewer ID is required.")
        review_date = row.get("Human review date", "").strip()
        try:
            if date.fromisoformat(review_date).isoformat() != review_date:
                raise ValueError
        except ValueError:
            errors.append(f"Row {row_number}: review date must use YYYY-MM-DD.")

    return {
        "validation_passed": not errors,
        "rows_checked": len(rows),
        "errors": errors,
    }


def _target_split_sizes(row_count: int) -> dict[str, int]:
    proportions = {"train": 0.70, "validation": 0.15, "test": 0.15}
    sizes = {name: int(row_count * ratio) for name, ratio in proportions.items()}
    remainder = row_count - sum(sizes.values())
    order = sorted(
        proportions,
        key=lambda name: (-(row_count * proportions[name] - sizes[name]), name),
    )
    for name in order[:remainder]:
        sizes[name] += 1
    return sizes


def _stratified_human_splits(
    rows: list[dict[str, str]], seed: int
) -> dict[str, list[dict[str, str]]]:
    sizes = _target_split_sizes(len(rows))
    labels = [row["Human reviewer label"].strip() for row in rows]
    label_counts = Counter(labels)
    holdout_size = sizes["validation"] + sizes["test"]
    min_class_size = (2 * len(rows) + holdout_size - 1) // holdout_size
    train_only_labels = {
        label for label, count in label_counts.items() if count < min_class_size
    }
    train_only_indexes = [
        index for index, label in enumerate(labels) if label in train_only_labels
    ]
    stratifiable_indexes = [
        index for index, label in enumerate(labels) if label not in train_only_labels
    ]
    stratifiable_labels = [labels[index] for index in stratifiable_indexes]
    train_stratifiable_size = sizes["train"] - len(train_only_indexes)
    if train_stratifiable_size <= 0 or len(stratifiable_indexes) <= holdout_size:
        raise ValueError(
            "Too many low-frequency labels to create the requested stratified splits."
        )
    try:
        train_indexes, holdout_indexes = train_test_split(
            stratifiable_indexes,
            train_size=train_stratifiable_size,
            test_size=holdout_size,
            random_state=seed,
            stratify=stratifiable_labels,
        )
        holdout_labels = [labels[index] for index in holdout_indexes]
        validation_indexes, test_indexes = train_test_split(
            holdout_indexes,
            test_size=sizes["test"],
            random_state=seed,
            stratify=holdout_labels,
        )
    except ValueError as error:
        raise ValueError(
            "Could not stratify all three splits by human reviewer label: "
            f"{error}"
        ) from error

    return {
        "train": [rows[index] for index in train_indexes + train_only_indexes],
        "validation": [rows[index] for index in validation_indexes],
        "test": [rows[index] for index in test_indexes],
    }


def _distribution(rows: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    label_counts = Counter(row["Human reviewer label"].strip() for row in rows)
    hazard_counts = Counter(
        category.strip()
        for row in rows
        for category in row.get("Human hazard category", "").split(";")
        if category.strip()
    )
    context_counts = Counter(row["Event-context label"].strip() for row in rows)
    source_file_counts = Counter(row["Source file"].strip() for row in rows)
    return {
        "human_reviewer_label": dict(sorted(label_counts.items())),
        "human_hazard_category": dict(sorted(hazard_counts.items())),
        "event_context": dict(sorted(context_counts.items())),
        "source_file": dict(sorted(source_file_counts.items())),
    }


def _render_gold_standard_summary(summary: dict[str, Any]) -> str:
    lines = [
        "# Ocean-hazard human-reviewed gold-standard corpus",
        "",
        f"- **Rows:** {summary['row_count']}",
        f"- **Split seed:** {summary['seed']}",
        "- **Split ratios:** 70% train / 15% validation / 15% test",
        "- **Stratification:** Human reviewer label",
        "- **Rare-label policy:** Labels too small to appear in both holdout splits are retained in train only.",
        "",
    ]
    for section, title in (
        ("distributions", "Full-corpus distributions"),
        ("split_label_distributions", "Human relevance by split"),
    ):
        lines.extend([f"## {title}", ""])
        for field, counts in summary[section].items():
            field_title = field.replace("_", " ").title()
            lines.extend(
                [
                    f"### {field_title}",
                    "",
                    "| Value | Count |",
                    "|---|---:|",
                ]
            )
            for value, count in counts.items():
                safe_value = value.replace("|", r"\|")
                lines.append(f"| {safe_value} | {count} |")
            if not counts:
                lines.append("| *(none)* | 0 |")
            lines.append("")
    lines.extend(["## Split sizes", "", "| Split | Rows |", "|---|---:|"])
    lines.extend(
        f"| {name} | {count} |"
        for name, count in summary["split_counts"].items()
    )
    lines.append("")
    return "\n".join(lines)


def finalize_human_reviewed_corpus(
    pilot_path: Path = DEFAULT_FINALIZED_PILOT,
    remaining_path: Path = DEFAULT_REMAINING_REVIEW,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
    reports_dir: Path = DEFAULT_GOLD_STANDARD_REPORT_DIR,
    seed: int = 42,
    expected_pilot_rows: int = 50,
    expected_remaining_rows: int = 757,
) -> dict[str, Any]:
    """Merge signed-off annotations, validate them, and create stratified splits."""
    from src.data.annotation_pilot import PILOT_FIELDS

    pilot_rows = _read_human_review_csv(pilot_path, PILOT_FIELDS)
    remaining_rows = _read_human_review_csv(remaining_path, PILOT_FIELDS)
    if len(pilot_rows) != expected_pilot_rows:
        raise ValueError(
            f"Expected {expected_pilot_rows} signed-off pilot rows; "
            f"found {len(pilot_rows)}."
        )
    if len(remaining_rows) != expected_remaining_rows:
        raise ValueError(
            f"Expected {expected_remaining_rows} remaining rows; "
            f"found {len(remaining_rows)}."
        )

    pilot_keys = {
        (row.get("Source file", "").strip(), row.get("Source line number", "").strip())
        for row in pilot_rows
    }
    remaining_keys = {
        (row.get("Source file", "").strip(), row.get("Source line number", "").strip())
        for row in remaining_rows
    }
    if len(pilot_keys) != len(pilot_rows) or len(remaining_keys) != len(remaining_rows):
        raise ValueError("An input file contains duplicate source file/line references.")
    overlap = pilot_keys & remaining_keys
    if overlap:
        raise ValueError(
            f"Pilot and remaining queue overlap on {len(overlap)} source key(s)."
        )

    rows = pilot_rows + remaining_rows
    total_rows = expected_pilot_rows + expected_remaining_rows
    validation = validate_human_reviewed_corpus(rows, expected_rows=total_rows)
    if not validation["validation_passed"]:
        raise ValueError(
            "Human-reviewed corpus failed validation: "
            + "; ".join(validation["errors"])
        )

    split_rows = _stratified_human_splits(rows, seed)
    split_sizes = _target_split_sizes(total_rows)
    holdout_size = split_sizes["validation"] + split_sizes["test"]
    min_class_size_for_holdout = (2 * total_rows + holdout_size - 1) // holdout_size
    summary = {
        "row_count": len(rows),
        "seed": seed,
        "split_ratios": {"train": 0.70, "validation": 0.15, "test": 0.15},
        "rare_label_policy": (
            "Labels too small to appear in both holdout splits are retained in "
            "train only."
        ),
        "train_only_rare_labels": sorted(
            label
            for label, count in Counter(
                row["Human reviewer label"].strip() for row in rows
            ).items()
            if count < min_class_size_for_holdout
        ),
        "split_counts": {name: len(split) for name, split in split_rows.items()},
        "distributions": _distribution(rows),
        "split_label_distributions": {
            split_name: _distribution(split)["human_reviewer_label"]
            for split_name, split in split_rows.items()
        },
        "validation": {
            "unique_source_keys": len(pilot_keys | remaining_keys),
            "human_reviewed_rows": sum(
                row["Review status"] == "human_reviewed" for row in rows
            ),
            "pending_rows": sum(
                row["Review status"] != "human_reviewed" for row in rows
            ),
            "pilot_remaining_overlap": len(overlap),
            "split_sizes_match_targets": {
                name: len(split_rows[name]) == split_sizes[name]
                for name in split_sizes
            },
        },
    }

    combined_path = processed_dir / f"{GOLD_STANDARD_STEM}_807.csv"
    split_paths = {
        name: processed_dir / f"{GOLD_STANDARD_STEM}_{name}.csv"
        for name in ("train", "validation", "test")
    }
    markdown_path = reports_dir / f"{GOLD_STANDARD_STEM}_summary.md"
    json_path = reports_dir / f"{GOLD_STANDARD_STEM}_summary.json"
    output_pairs = [(combined_path, rows)]
    output_pairs.extend((split_paths[name], split_rows[name]) for name in split_paths)
    destinations = [path for path, _ in output_pairs] + [markdown_path, json_path]
    existing = [path for path in destinations if path.exists()]
    if existing:
        raise FileExistsError(
            "Refusing to overwrite gold-standard outputs: "
            + ", ".join(str(path) for path in existing)
        )

    processed_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="ocean-hazard-gold-standard-", dir=processed_dir.parent
    ) as temp_dir:
        staging_dir = Path(temp_dir)
        staged_pairs = []
        for index, (destination, output_rows) in enumerate(output_pairs):
            staged = staging_dir / f"data-{index}.csv"
            _write_csv(staged, PILOT_FIELDS, output_rows)
            staged_pairs.append((staged, destination))
        staged_markdown = staging_dir / "summary.md"
        staged_markdown.write_text(
            _render_gold_standard_summary(summary), encoding="utf-8"
        )
        staged_json = staging_dir / "summary.json"
        staged_json.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        staged_pairs.extend(
            [(staged_markdown, markdown_path), (staged_json, json_path)]
        )

        for destination in destinations:
            destination.parent.mkdir(parents=True, exist_ok=True)
        created: list[Path] = []
        try:
            for staged, destination in staged_pairs:
                os.replace(staged, destination)
                created.append(destination)
        except OSError:
            for destination in created:
                destination.unlink(missing_ok=True)
            raise

    written_rows = _read_human_review_csv(combined_path, PILOT_FIELDS)
    written_validation = validate_human_reviewed_corpus(
        written_rows, expected_rows=total_rows
    )
    if not written_validation["validation_passed"]:
        raise ValueError(
            "Written gold-standard corpus failed validation: "
            + "; ".join(written_validation["errors"])
        )

    return {
        "validation_passed": True,
        "rows_finalized": len(rows),
        "unique_source_keys": len(pilot_keys | remaining_keys),
        "human_reviewed_rows": len(rows),
        "pending_rows": 0,
        "pilot_remaining_overlap": 0,
        "split_counts": summary["split_counts"],
        "distributions": summary["distributions"],
        "combined_csv": str(combined_path),
        "splits": {name: str(path) for name, path in split_paths.items()},
        "summary_markdown": str(markdown_path),
        "summary_json": str(json_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Finalize signed-off human annotations into a gold-standard corpus."
    )
    parser.add_argument("--pilot", type=Path, default=DEFAULT_FINALIZED_PILOT)
    parser.add_argument("--remaining", type=Path, default=DEFAULT_REMAINING_REVIEW)
    parser.add_argument("--processed-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    parser.add_argument(
        "--reports-dir", type=Path, default=DEFAULT_GOLD_STANDARD_REPORT_DIR
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    result = finalize_human_reviewed_corpus(
        pilot_path=args.pilot,
        remaining_path=args.remaining,
        processed_dir=args.processed_dir,
        reports_dir=args.reports_dir,
        seed=args.seed,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
