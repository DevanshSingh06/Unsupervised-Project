"""Inspect selected CrisisLex event records and discover ocean-hazard candidates."""

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.data.crisislex_source import (
    CRISISLEX_COLLECTIONS,
    CRISISLEX_REVISION,
    PROJECT_ROOT,
)


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "crisislex"
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
SOURCE_DATASET = f"CrisisLexT26+T6@{CRISISLEX_REVISION}"

EVENT_PUBLISHED_COUNTS = {
    ("CrisisLexT26", "2012_Philipinnes_floods"): 2950,
    ("CrisisLexT26", "2012_Typhoon_Pablo"): 1944,
    ("CrisisLexT26", "2013_Queensland_floods"): 1223,
    ("CrisisLexT26", "2013_Alberta_floods"): 5887,
    ("CrisisLexT26", "2013_Manila_floods"): 2032,
    ("CrisisLexT26", "2013_Typhoon_Yolanda"): 38951,
}
T6_PUBLISHED_SAMPLES = {
    "2012_Sandy_Hurricane": {"keyword_sample": 2_775_812, "geo_sample": 279_454},
    "2013_Alberta_Floods": {"keyword_sample": 370_762, "geo_sample": 166_012},
    "2013_Queensland_Floods": {"keyword_sample": 5_393, "geo_sample": 27_000},
}

CANDIDATE_PATTERNS = {
    "storm_surge": re.compile(r"\bstorm\s+surges?\b|\bstorm\s+tide\b", re.IGNORECASE),
    "coastal_flooding": re.compile(
        r"\b(?:coastal|coastline|shoreline|tidal|shore)\b.{0,50}\b"
        r"(?:flood(?:ing|ed|s)?|inundat(?:e|ed|ion))\b|"
        r"\b(?:flood(?:ing|ed|s)?|inundat(?:e|ed|ion))\b.{0,50}\b"
        r"(?:coastal|coastline|shoreline|tidal|shore)\b",
        re.IGNORECASE,
    ),
    "high_waves_surf": re.compile(
        r"\b(?:high|large|rough|dangerous|heavy|strong|big)\s+"
        r"(?:ocean\s+)?(?:waves?|surf|swells?|seas?)\b|"
        r"\b(?:rogue|tsunami)\s+waves?\b",
        re.IGNORECASE,
    ),
    "tsunami": re.compile(r"\btsunamis?\b", re.IGNORECASE),
    "oil_spill": re.compile(r"\boil\s+(?:spill|slick)s?\b", re.IGNORECASE),
    "other_ocean_hazards": re.compile(
        r"\b(?:rip\s+currents?|coastal\s+erosion|king\s+tides?|"
        r"sea[- ]level\s+rise|marine\s+flooding|red\s+tides?|"
        r"algal\s+blooms?|harmful\s+algal\s+blooms?)\b",
        re.IGNORECASE,
    ),
}

NORMALIZED_FIELDS = (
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
    "source_collection",
    "source_event",
    "source_original_row_number",
    "source_annotation_information_source",
    "source_annotation_information_type",
    "source_annotation_informativeness",
    "source_annotation_relatedness",
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return [
            {str(key).strip(): (value or "") for key, value in row.items()}
            for row in reader
        ]


def _write_csv(path: Path, fieldnames: tuple[str, ...] | list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _event_folder(collection_dir: Path, event: str) -> Path:
    event_dir = collection_dir / event
    if not event_dir.is_dir():
        raise FileNotFoundError(f"Selected CrisisLex event files are missing: {event_dir}")
    return event_dir


def _source_url(collection: str, event: str) -> str:
    return (
        f"https://github.com/sajao/CrisisLex/tree/{CRISISLEX_REVISION}/"
        f"data/{collection}/{event}"
    )


def _candidate_matches(text: str) -> tuple[list[str], list[str]]:
    topics: list[str] = []
    phrases: list[str] = []
    for topic, pattern in CANDIDATE_PATTERNS.items():
        matches = [match.group(0) for match in pattern.finditer(text)]
        if matches:
            topics.append(topic)
            phrases.extend(matches)
    return topics, list(dict.fromkeys(phrases))


def _read_t26_ids(event_dir: Path) -> tuple[list[dict[str, str]], str]:
    files = list(event_dir.glob("*-tweetids_entire_period.csv"))
    if len(files) != 1:
        raise ValueError(f"Expected one T26 tweet-ID file under {event_dir}, found {len(files)}")
    return _read_csv(files[0]), files[0].name


def _read_labeled_rows(
    collection: str,
    event_dir: Path,
) -> tuple[list[dict[str, str]], str]:
    pattern = "*-tweets_labeled.csv" if collection == "CrisisLexT26" else "*-ontopic_offtopic.csv"
    files = list(event_dir.glob(pattern))
    if len(files) != 1:
        raise ValueError(f"Expected one labeled text file under {event_dir}, found {len(files)}")
    return _read_csv(files[0]), files[0].name


def _field(row: dict[str, str], candidates: tuple[str, ...]) -> str:
    lookup = {name.lower().replace("_", " ").strip(): value for name, value in row.items()}
    for candidate in candidates:
        value = lookup.get(candidate.lower().replace("_", " ").strip())
        if value is not None:
            return value
    return ""


def _inspect_duplicate_stats(rows: list[dict[str, str]]) -> dict[str, int]:
    ids = [row["report_id"] for row in rows if row["report_id"].strip()]
    texts = [row["report_text"] for row in rows if row["report_text"].strip()]
    id_counts = Counter(ids)
    text_counts = Counter(texts)
    return {
        "records": len(rows),
        "empty_text_records": sum(not row["report_text"].strip() for row in rows),
        "unique_report_ids": len(set(ids)),
        "duplicate_id_groups": sum(count > 1 for count in id_counts.values()),
        "duplicate_id_excess_rows": sum(count - 1 for count in id_counts.values() if count > 1),
        "unique_exact_texts": len(set(texts)),
        "duplicate_text_groups": sum(count > 1 for count in text_counts.values()),
        "duplicate_text_excess_rows": sum(count - 1 for count in text_counts.values() if count > 1),
    }


def inspect_crisislex(
    source_dir: Path,
    processed_dir: Path = PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
    tables_dir: Path = TABLES_DIR,
) -> dict[str, Any]:
    """Normalize text-bearing priority records and write inspection/review outputs."""
    manifest_path = source_dir / "acquisition_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"CrisisLex acquisition manifest is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("repository_revision") != CRISISLEX_REVISION:
        raise ValueError("CrisisLex manifest revision does not match the inspected source constants.")
    extracted = source_dir / "extracted"
    normalized_rows: list[dict[str, Any]] = []
    event_summaries: list[dict[str, Any]] = []
    candidate_rows: list[dict[str, Any]] = []
    t26_all_id_rows = 0
    t26_unique_ids = 0
    t26_unique_ids_without_text = 0
    t26_included_ids_without_text = 0
    t26_text_ids_outside_id_files = 0
    all_id_only_source_counts: dict[str, int | None] = {}

    for collection, details in CRISISLEX_COLLECTIONS.items():
        for event in details["events"]:
            event_dir = _event_folder(extracted / collection, event)
            raw_rows, text_filename = _read_labeled_rows(collection, event_dir)
            if not raw_rows:
                raise ValueError(f"No text rows found in {event_dir / text_filename}")
            row_id_keys = ("Tweet ID", "tweet id", "tweet_id")
            row_text_keys = ("Tweet Text", "tweet", "text")
            event_rows: list[dict[str, Any]] = []
            for source_row_number, source_row in enumerate(raw_rows, 1):
                report_id = _field(source_row, row_id_keys)
                report_text = _field(source_row, row_text_keys)
                source_fields = {key.lower().strip(): value for key, value in source_row.items()}
                normalized = {
                    "report_id": report_id,
                    "report_text": report_text,
                    "timestamp": "",
                    "location": "",
                    "platform": "",
                    "hazard_category": "",
                    "verified_event_id": event,
                    "source_dataset": SOURCE_DATASET,
                    "source_url": _source_url(collection, event),
                    "language": "",
                    "source_collection": collection,
                    "source_event": event,
                    "source_original_row_number": source_row_number,
                    "source_annotation_information_source": source_fields.get("information source", ""),
                    "source_annotation_information_type": source_fields.get("information type", ""),
                    "source_annotation_informativeness": source_fields.get("informativeness", ""),
                    "source_annotation_relatedness": source_fields.get("label", ""),
                }
                normalized_rows.append(normalized)
                event_rows.append(normalized)
                if report_text.strip():
                    topics, phrases = _candidate_matches(report_text)
                    if topics:
                        candidate_rows.append({
                            "report_id": report_id,
                            "event_source": event,
                            "source_collection": collection,
                            "source_original_row_number": source_row_number,
                            "original_report_text": report_text,
                            "matched_keywords": "; ".join(phrases),
                            "candidate_topics": ";".join(topics),
                            "preliminary_relevance_category": "",
                            "reason_for_classification": "",
                            "review_status": "pending_manual_review",
                        })

            summary = _inspect_duplicate_stats(event_rows)
            summary.update({
                "source_collection": collection,
                "event_source": event,
                "source_text_file": text_filename,
            })
            if collection == "CrisisLexT26":
                id_rows, id_filename = _read_t26_ids(event_dir)
                id_values = [_field(row, ("Tweet-ID", "Tweet ID", "tweet id")) for row in id_rows]
                included_values = [
                    _field(row, ("Included(Y/N)", "Included (Y/N)", "Included"))
                    for row in id_rows
                ]
                id_set = {value for value in id_values if value}
                text_id_set = {str(row["report_id"]) for row in event_rows if row["report_id"]}
                included_set = {
                    value for value, included in zip(id_values, included_values)
                    if value and included.upper() == "Y"
                }
                missing = id_set - text_id_set
                missing_included = included_set - text_id_set
                outside = text_id_set - id_set
                t26_all_id_rows += len(id_rows)
                t26_unique_ids += len(id_set)
                t26_unique_ids_without_text += len(missing)
                t26_included_ids_without_text += len(missing_included)
                t26_text_ids_outside_id_files += len(outside)
                summary.update({
                    "id_file": id_filename,
                    "all_id_records": len(id_rows),
                    "unique_ids_in_id_file": len(id_set),
                    "included_y_id_rows": sum(value.upper() == "Y" for value in included_values),
                    "excluded_n_id_rows": sum(value.upper() == "N" for value in included_values),
                    "unique_ids_without_text": len(missing),
                    "included_unique_ids_without_text": len(missing_included),
                    "text_ids_not_in_id_file": len(outside),
                })
                all_id_only_source_counts[f"{collection}:{event}"] = len(missing)
            else:
                all_id_only_source_counts[f"{collection}:{event}"] = None
            event_summaries.append(summary)

    if not normalized_rows:
        raise ValueError("No CrisisLex text-bearing records were loaded.")
    global_unique_ids = len({str(row["report_id"]) for row in normalized_rows if row["report_id"]})
    global_unique_texts = len({str(row["report_text"]) for row in normalized_rows if row["report_text"]})
    _write_csv(processed_dir / "crisislex_normalized.csv", NORMALIZED_FIELDS, normalized_rows)
    candidate_fields = (
        "report_id", "event_source", "source_collection", "source_original_row_number",
        "original_report_text", "matched_keywords", "candidate_topics",
        "preliminary_relevance_category", "reason_for_classification", "review_status",
    )
    _write_csv(tables_dir / "crisislex_ocean_hazard_candidate_review.csv", candidate_fields, candidate_rows)
    _write_csv(
        tables_dir / "crisislex_event_inspection.csv",
        list(event_summaries[0]),
        event_summaries,
    )

    collection_summaries = []
    for collection in CRISISLEX_COLLECTIONS:
        selected = [row for row in event_summaries if row["source_collection"] == collection]
        collection_summaries.append({
            "collection": collection,
            "selected_events": len(selected),
            "text_records": sum(int(row["records"]) for row in selected),
            "empty_text_records": sum(int(row["empty_text_records"]) for row in selected),
            "unique_ids_with_text": sum(int(row["unique_report_ids"]) for row in selected),
            "duplicate_id_groups": sum(int(row["duplicate_id_groups"]) for row in selected),
            "duplicate_id_excess_rows": sum(int(row["duplicate_id_excess_rows"]) for row in selected),
            "duplicate_text_groups": sum(int(row["duplicate_text_groups"]) for row in selected),
            "duplicate_text_excess_rows": sum(int(row["duplicate_text_excess_rows"]) for row in selected),
        })
    _write_csv(tables_dir / "crisislex_collection_summary.csv", list(collection_summaries[0]), collection_summaries)

    candidate_events = Counter(row["event_source"] for row in candidate_rows)
    topic_counts = Counter(
        topic for row in candidate_rows for topic in row["candidate_topics"].split(";")
    )
    report_lines = [
        "# CrisisLex selected-event inspection",
        "",
        "## Source and method",
        "",
        f"Inspected the preserved official CrisisLexT26 and CrisisLexT6 v1.0 archives at repository revision `{CRISISLEX_REVISION}`. Only the six requested T26 events and three requested T6 events were extracted. The downloaded ZIPs are retained unchanged; normalized records preserve each text-bearing source row. No tweet IDs were hydrated. No source timestamp, location, or language was inferred.",
        "",
        "The repository has a top-level MIT license whose text refers to the “Software”; no separate tweet-text data license or platform-rights grant was found in the official collection documentation. The project operator confirmed non-commercial academic permission for this local inspection; the source-specific legal basis and platform terms still require written documentation before redistribution.",
        "",
        "## Text records and duplicates",
        "",
        "| Collection | Selected events | Text records | Empty text | Unique text-bearing IDs | Duplicate ID groups | Excess ID rows | Duplicate exact-text groups | Excess text rows |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for summary in collection_summaries:
        report_lines.append(
            f"| {summary['collection']} | {summary['selected_events']} | {summary['text_records']:,} | "
            f"{summary['empty_text_records']:,} | {summary['unique_ids_with_text']:,} | "
            f"{summary['duplicate_id_groups']:,} | {summary['duplicate_id_excess_rows']:,} | "
            f"{summary['duplicate_text_groups']:,} | {summary['duplicate_text_excess_rows']:,} |"
        )
    report_lines.extend([
        "",
        "### Per-event counts",
        "",
        "| Collection | Event folder | Published count(s) (not text rows) | Text rows | Unique text IDs | ID-file rows | Unique ID-file IDs | Unique IDs without text | Included IDs without text |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in event_summaries:
        if row["source_collection"] == "CrisisLexT6":
            published = "; ".join(
                f"{kind.replace('_', ' ')}: {count:,}"
                for kind, count in T6_PUBLISHED_SAMPLES[row["event_source"]].items()
            )
        else:
            published = f"{EVENT_PUBLISHED_COUNTS[(row['source_collection'], row['event_source'])]:,}"
        missing_display = (
            f"{row['unique_ids_without_text']:,}"
            if row["source_collection"] == "CrisisLexT26" else "not supplied in archive"
        )
        included_display = (
            f"{row['included_unique_ids_without_text']:,}"
            if row["source_collection"] == "CrisisLexT26" else "not supplied in archive"
        )
        id_rows_display = (
            f"{row['all_id_records']:,}"
            if row["source_collection"] == "CrisisLexT26" else "not supplied"
        )
        unique_id_display = (
            f"{row['unique_ids_in_id_file']:,}"
            if row["source_collection"] == "CrisisLexT26" else "not supplied"
        )
        report_lines.append(
            f"| {row['source_collection']} | `{row['event_source']}` | "
            f"{published} | {row['records']:,} | {row['unique_report_ids']:,} | "
            f"{id_rows_display} | {unique_id_display} | "
            f"{missing_display} | {included_display} |"
        )
    report_lines.extend([
        "",
        f"Across the selected text-bearing records there are **{global_unique_ids:,} distinct tweet IDs** and **{global_unique_texts:,} distinct exact texts** when IDs/texts are compared globally. Collection/event-specific counts remain in the CSV because identical text can occur across source events.",
        "",
        f"T26 has **{t26_all_id_rows:,}** ID-file rows, **{t26_unique_ids:,}** distinct IDs, and **{t26_unique_ids_without_text:,}** distinct IDs without text in the released labeled-text files. Of the distinct IDs marked included (`Y`), **{t26_included_ids_without_text:,}** have no released text. There are **{t26_text_ids_outside_id_files}** labeled text IDs absent from their event ID files. The T26 metadata and ID file totals are not text-record counts.",
        "",
        "T6 provides only its labeled on-topic/off-topic samples in the release; no event-wide ID-only list is included for the selected events. Therefore the number of event IDs without text cannot be computed from the archive. The event-wide keyword/geo sample counts on the official page must not be subtracted from the text sample as though they were complete unique ID inventories.",
        "",
        "## Available annotations",
        "",
        "- **CrisisLexT26:** per text row, informativeness, information type, and information source. The authors describe majority-vote labels from at least three crowd workers. The separate ID file provides timestamp and an included/excluded flag, but those were not used as features.",
        "- **CrisisLexT6:** per text row, one on-topic/off-topic label. The collection README says each label is a majority vote among at least three crowd workers.",
        "- All source labels remain in `source_annotation_*` columns for documentation/evaluation only; they are excluded from the candidate review CSV and must not enter clustering features.",
        "",
        "## Ocean-hazard candidate discovery (not classifications)",
        "",
        f"Keyword filtering found **{len(candidate_rows):,} source rows** in the nine selected events. Every row is marked `pending_manual_review`; no candidate was automatically called a confirmed ocean hazard.",
        "",
        "| Candidate topic | Keyword-matched source rows |",
        "|---|---:|",
    ])
    for topic, count in sorted(topic_counts.items()):
        report_lines.append(f"| {topic} | {count:,} |")
    report_lines.extend(["", "Candidates by event:", ""])
    for event, count in sorted(candidate_events.items()):
        report_lines.append(f"- `{event}`: {count:,}")
    report_lines.extend([
        "",
        "Representative keyword hits (all remain unreviewed):",
        "",
        "- Sandy (`262527235523768320`): “Expect high storm surge, flooding, and extremely damaging winds...”",
        "- Yolanda (`398606909600567296`): “...Tacloban City downtown before and during the storm surge...”",
        "- Queensland (`296508227909214208`): “Some rough seas we experienced from ex tropical cyclone Oswald last week...”",
        "- Sandy tsunami false-positive example (`262453230980694019`): a message about an SAT/“tsunami” promotional hashtag, not a tsunami report.",
        "- Alberta oil-spill lead (`349647428145790978`): “Calgary floods trigger an oil spill and a mass evacuation...” It requires review and does not by itself establish an ocean spill.",
        "",
        "Matched text can refer to warnings, quotations, irrelevant comparisons, jokes, or unrelated use of a term. Human review of each candidate is still required. The review CSV preserves original text, matched phrase(s), collection/event provenance, and blank classification/rationale fields.",
        "",
        "## Detailed outputs",
        "",
        "- `data/processed/crisislex/crisislex_normalized.csv` — all text-bearing source rows with source annotations kept separate and event metadata explicitly identified.",
        "- `outputs/tables/crisislex_event_inspection.csv` — event-level text/ID/duplicate counts.",
        "- `outputs/tables/crisislex_collection_summary.csv` — collection-level duplicate and text counts.",
        "- `outputs/tables/crisislex_ocean_hazard_candidate_review.csv` — keyword candidates, pending human review.",
        "",
        "No text preprocessing, vectorization, similarity, or clustering was performed.",
        "",
    ])
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "crisislex_dataset_inspection.md").write_text(
        "\n".join(report_lines), encoding="utf-8"
    )
    (reports_dir / "crisislex_ocean_hazard_candidates.md").write_text(
        "\n".join([
            "# CrisisLex ocean-hazard candidate discovery",
            "",
            "Candidates were found by keyword matching in the selected, text-bearing CrisisLex records. This is discovery only: terms may be negated, quoted, irrelevant, or otherwise insufficient to establish ocean-hazard relevance.",
            "",
            f"- Candidate rows: **{len(candidate_rows):,}**; all require human review.",
            f"- Distinct IDs among candidates: **{len({row['report_id'] for row in candidate_rows}):,}**.",
            "- Confirmed relevance assignments: **none**; every row remains `pending_manual_review`.",
            "",
            "See `outputs/tables/crisislex_ocean_hazard_candidate_review.csv` for every candidate’s original text, matched keywords, event provenance, and blank manual classification/rationale fields.",
            "",
        ]),
        encoding="utf-8",
    )
    return {
        "normalized_records": len(normalized_rows),
        "global_unique_ids": global_unique_ids,
        "global_unique_texts": global_unique_texts,
        "candidate_rows": len(candidate_rows),
        "event_summaries": event_summaries,
        "collection_summaries": collection_summaries,
        "t26_unique_ids_without_text": t26_unique_ids_without_text,
        "t26_included_ids_without_text": t26_included_ids_without_text,
        "candidate_topic_counts": dict(topic_counts),
        "candidate_event_counts": dict(candidate_events),
    }


def main() -> int:
    """Inspect the default locally acquired CrisisLex archive bundle."""
    source_dir = (
        PROJECT_ROOT / "data" / "raw" / "crisislex"
        / f"release-v1.0-rev-{CRISISLEX_REVISION[:12]}"
    )
    result = inspect_crisislex(source_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
