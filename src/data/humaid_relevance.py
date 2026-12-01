"""Manual-review candidate search for ocean-hazard-related HumAID report text."""

import argparse
import json
import logging
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from src.data.humaid_inspection import _event_directories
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

CANDIDATE_PATTERNS = {
    "coastal_flooding": re.compile(
        r"\b(?:coastal|coast(?:al)?|tidal)\s+flood(?:ing|s)?\b|\bflood(?:ing)?\s+(?:along|near)\s+(?:the\s+)?coast\b",
        re.IGNORECASE,
    ),
    "storm_surge": re.compile(r"\bstorm\s+surge\b", re.IGNORECASE),
    "tsunami": re.compile(r"\btsunamis?\b", re.IGNORECASE),
    "oil_spill": re.compile(r"\boil\s+(?:spill|slick)s?\b", re.IGNORECASE),
    "harmful_algal_bloom": re.compile(
        r"\b(?:(?:harmful|toxic)\s+)?algal\s+blooms?\b|\bred\s+tides?\b",
        re.IGNORECASE,
    ),
    "rogue_wave": re.compile(r"\brogue\s+waves?\b", re.IGNORECASE),
    "extreme_ocean_conditions": re.compile(
        r"\b(?:extreme|high|large|rough|dangerous)\s+(?:ocean|sea|seas|wave|waves|swell|swells)\b"
        r"|\b(?:high|rough|heavy)\s+seas\b",
        re.IGNORECASE,
    ),
}


@dataclass
class CandidateMention:
    """One text-based search hit requiring human relevance review."""

    event_name: str
    split: str
    category: str
    report_id: str | None
    report_text: str


@dataclass
class RelevanceAssessment:
    """Counts and examples of lexical candidates; not verified classifications."""

    report_count: int
    candidate_counts: dict[str, int]
    event_category_counts: dict[tuple[str, str], int]
    samples: dict[tuple[str, str], list[CandidateMention]]


def assess_candidate_mentions(
    acquisition_dir: Path,
    event_names: Sequence[str] | None = None,
    splits: Sequence[str] | None = None,
    samples_per_event_category: int = 3,
) -> RelevanceAssessment:
    """Find keyword candidates in report text; never classify or filter records."""
    if samples_per_event_category < 0:
        raise ValueError("samples_per_event_category cannot be negative.")
    available = _event_directories(acquisition_dir)
    selected_events = (
        select_event_names(event_names)
        if event_names is not None
        else tuple(available)
    )
    missing_events = [event for event in selected_events if event not in available]
    if missing_events:
        raise FileNotFoundError(
            f"Selected event subset(s) not found in acquisition: {', '.join(missing_events)}"
        )
    selected_splits = select_splits(splits)

    report_count = 0
    candidate_counts: Counter[str] = Counter()
    event_category_counts: Counter[tuple[str, str]] = Counter()
    samples: dict[tuple[str, str], list[CandidateMention]] = {}
    for event_name in selected_events:
        for split in selected_splits:
            source_path = acquisition_dir / event_name / f"{split}.json"
            if not source_path.is_file():
                continue
            records = load_source_records(source_path)
            report_count += len(records)
            for record in records:
                text = record.get("tweet_text")
                if not isinstance(text, str) or not text.strip():
                    continue
                for category, pattern in CANDIDATE_PATTERNS.items():
                    if not pattern.search(text):
                        continue
                    key = (event_name, category)
                    candidate_counts[category] += 1
                    event_category_counts[key] += 1
                    if len(samples.setdefault(key, [])) < samples_per_event_category:
                        tweet_id = record.get("tweet_id")
                        samples[key].append(
                            CandidateMention(
                                event_name=event_name,
                                split=split,
                                category=category,
                                report_id=str(tweet_id) if tweet_id is not None else None,
                                report_text=text,
                            )
                        )

    return RelevanceAssessment(
        report_count=report_count,
        candidate_counts={category: candidate_counts[category] for category in CANDIDATE_PATTERNS},
        event_category_counts=dict(event_category_counts),
        samples=samples,
    )


def render_relevance_report(
    assessment: RelevanceAssessment,
    acquisition_name: str,
) -> str:
    """Render keyword hits as candidates for manual review, not labels."""
    lines = [
        f"# HumAID ocean-hazard relevance candidates: {acquisition_name}",
        "",
        f"Reports scanned: {assessment.report_count}",
        "",
        "**These are keyword-search candidates only, not ocean-hazard classifications.** "
        "Terms may produce false positives and miss relevant reports expressed differently. "
        "Review the underlying report and its context before any research inclusion decision.",
        "",
        "Humanitarian `class_label` values and event names are not used in this search. "
        "No record was changed or removed.",
        "",
        "| Candidate topic | Keyword-hit reports |",
        "| --- | ---: |",
    ]
    lines.extend(
        f"| {category.replace('_', ' ')} | {assessment.candidate_counts[category]} |"
        for category in CANDIDATE_PATTERNS
    )
    for event_name, category in sorted(assessment.event_category_counts):
        lines.extend(
            (
                "",
                f"## {event_name}: {category.replace('_', ' ')}",
                "",
                f"Keyword-hit reports: {assessment.event_category_counts[(event_name, category)]}",
                "",
            )
        )
        examples = assessment.samples[(event_name, category)]
        if examples:
            lines.extend(
                f"- Split `{example.split}`, report ID `{example.report_id or 'unavailable'}`: "
                f"{json.dumps(example.report_text[:500], ensure_ascii=False)}"
                for example in examples
            )
        else:
            lines.append("No sample limit was requested; inspect source records manually.")
    lines.extend(
        (
            "",
            "No `hazard_category` or `verified_event_id` is assigned by this report. "
            "Candidate matches must not be used as clustering features or treated as verified labels.",
            "",
        )
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """Write a separate text-candidate assessment for a local acquisition."""
    parser = argparse.ArgumentParser(
        description="Search local HumAID text for ocean-hazard terms for manual review."
    )
    parser.add_argument("acquisition_dir", type=Path, help="Acquired bundle directory.")
    parser.add_argument("--event", action="append", choices=HUMAID_EVENTS)
    parser.add_argument("--split", action="append", choices=HUMAID_SPLITS)
    parser.add_argument("--samples-per-event-category", type=int, default=3)
    args = parser.parse_args(argv)
    acquisition_dir = (
        args.acquisition_dir
        if args.acquisition_dir.is_absolute()
        else PROJECT_ROOT / args.acquisition_dir
    )

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        assessment = assess_candidate_mentions(
            acquisition_dir,
            args.event,
            args.split,
            args.samples_per_event_category,
        )
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = REPORTS_DIR / f"humaid_ocean_candidates_{acquisition_dir.name}.md"
        report_path.write_text(
            render_relevance_report(assessment, acquisition_dir.name),
            encoding="utf-8",
        )
    except (OSError, ValueError) as error:
        LOGGER.error("HumAID relevance inspection failed: %s", error)
        return 2

    LOGGER.info("Relevance candidate report saved to %s", report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
