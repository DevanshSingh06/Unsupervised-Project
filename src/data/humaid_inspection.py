"""Local, non-destructive summaries of acquired HumAID event subsets."""

import argparse
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from src.data.humaid_json import load_source_records
from src.data.humaid_source import (
    HUMAID_EVENTS,
    HUMAID_SPLITS,
    PROJECT_ROOT,
    select_event_names,
    select_splits,
)


LOGGER = logging.getLogger(__name__)
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"


def _missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


@dataclass
class EventSummary:
    """Counts, fields, missingness, duplicates, and text samples for an event."""

    event_name: str
    report_count: int
    available_fields: list[str]
    missing_value_counts: dict[str, int]
    duplicate_report_id_count: int
    exact_duplicate_text_count: int
    samples: list[dict[str, str]]


def _event_directories(acquisition_dir: Path) -> list[str]:
    if not acquisition_dir.is_dir():
        raise FileNotFoundError(f"HumAID acquisition directory not found: {acquisition_dir}")
    return [
        event_name
        for event_name in HUMAID_EVENTS
        if (acquisition_dir / event_name).is_dir()
    ]


def inspect_event(
    acquisition_dir: Path,
    event_name: str,
    splits: Sequence[str] | None = None,
    sample_size: int = 3,
) -> EventSummary:
    """Inspect one event across selected local splits without changing source files."""
    if event_name not in HUMAID_EVENTS:
        raise ValueError(f"Unknown HumAID event subset: {event_name}")
    if sample_size < 0:
        raise ValueError("sample_size cannot be negative.")
    selected_splits = select_splits(splits)

    records: list[tuple[str, dict[str, Any]]] = []
    for split in selected_splits:
        source_path = acquisition_dir / event_name / f"{split}.json"
        if source_path.is_file():
            records.extend((split, record) for record in load_source_records(source_path))
    if not records:
        raise FileNotFoundError(
            f"No source records found for {event_name} in selected splits "
            f"{', '.join(selected_splits)} under {acquisition_dir}."
        )

    fields = sorted({field for _, record in records for field in record})
    missing_counts = {
        field: sum(_missing(record.get(field)) for _, record in records)
        for field in fields
    }
    ids = [
        str(record["tweet_id"])
        for _, record in records
        if not _missing(record.get("tweet_id"))
    ]
    texts = [
        str(record["tweet_text"])
        for _, record in records
        if not _missing(record.get("tweet_text"))
    ]
    samples: list[dict[str, str]] = []
    for split, record in records:
        text = record.get("tweet_text")
        if not _missing(text) and len(samples) < sample_size:
            samples.append({"split": split, "text": str(text)})

    return EventSummary(
        event_name=event_name,
        report_count=len(records),
        available_fields=fields,
        missing_value_counts=missing_counts,
        duplicate_report_id_count=len(ids) - len(set(ids)),
        exact_duplicate_text_count=len(texts) - len(set(texts)),
        samples=samples,
    )


def inspect_events(
    acquisition_dir: Path,
    event_names: Sequence[str] | None = None,
    splits: Sequence[str] | None = None,
    sample_size: int = 3,
) -> list[EventSummary]:
    """Inspect requested local event folders; event names do not imply relevance."""
    available = _event_directories(acquisition_dir)
    selected = select_event_names(event_names) if event_names is not None else tuple(available)
    missing_events = [event for event in selected if event not in available]
    if missing_events:
        raise FileNotFoundError(
            f"Selected event subset(s) not found in acquisition: {', '.join(missing_events)}"
        )
    return [
        inspect_event(acquisition_dir, event, splits, sample_size)
        for event in selected
    ]


def render_event_report(summaries: Sequence[EventSummary], acquisition_name: str) -> str:
    """Render event metrics and limited text samples as Markdown."""
    lines = [
        f"# HumAID event inspection: {acquisition_name}",
        "",
        f"Events inspected: {len(summaries)}",
        "",
        "Event names are not evidence of ocean-hazard relevance. Relevance is left "
        "unassessed here and requires inspection of report text.",
        "",
    ]
    for summary in summaries:
        lines.extend(
            (
                f"## {summary.event_name}",
                "",
                f"- Reports across selected splits: {summary.report_count}",
                f"- Available fields: {', '.join(summary.available_fields) or 'None'}",
                f"- Duplicate tweet_id rows (after first occurrence): {summary.duplicate_report_id_count}",
                f"- Exact duplicate tweet_text rows (after first occurrence): {summary.exact_duplicate_text_count}",
                "- Potential ocean/coastal relevance: **Not assessed**",
                "",
                "### Missing values by available field",
                "",
                "| Field | Missing values |",
                "| --- | ---: |",
            )
        )
        lines.extend(
            f"| `{field}` | {count} |"
            for field, count in summary.missing_value_counts.items()
        )
        lines.extend(("", "### Sample report texts", ""))
        if summary.samples:
            lines.extend(
                f"- `{sample['split']}`: {json.dumps(sample['text'], ensure_ascii=False)}"
                for sample in summary.samples
            )
        else:
            lines.append("No non-empty `tweet_text` samples available.")
        lines.append("")
    lines.append(
        "All counts are observational. No rows were removed, deduplicated, or classified."
    )
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Write an event summary for an existing local HumAID acquisition."""
    parser = argparse.ArgumentParser(description="Inspect local HumAID event subsets.")
    parser.add_argument("acquisition_dir", type=Path, help="Acquired bundle directory.")
    parser.add_argument("--event", action="append", choices=HUMAID_EVENTS)
    parser.add_argument("--split", action="append", choices=HUMAID_SPLITS)
    parser.add_argument("--sample-size", type=int, default=3)
    args = parser.parse_args(argv)
    acquisition_dir = (
        args.acquisition_dir
        if args.acquisition_dir.is_absolute()
        else PROJECT_ROOT / args.acquisition_dir
    )

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        summaries = inspect_events(
            acquisition_dir,
            args.event,
            args.split,
            args.sample_size,
        )
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = REPORTS_DIR / f"humaid_event_inspection_{acquisition_dir.name}.md"
        report_path.write_text(
            render_event_report(summaries, acquisition_dir.name),
            encoding="utf-8",
        )
    except (OSError, ValueError) as error:
        LOGGER.error("HumAID event inspection failed: %s", error)
        return 2

    LOGGER.info("Inspected %s event(s); report saved to %s", len(summaries), report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
