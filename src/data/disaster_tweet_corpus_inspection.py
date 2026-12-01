"""Inspect incident-tweet JSONL records without using relevance labels as features."""

import csv
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.data.disaster_tweet_corpus_source import (
    ARCHIVE_NAME,
    DATASET_TITLE,
    LICENSE_URL,
    PROJECT_ROOT,
    RECORD_DOI,
    RECORD_VERSION,
)


REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "disaster_tweet_corpus_2020"
SOURCE_URL = "https://zenodo.org/records/3713920"
REVIEW_CATEGORIES = {
    "Confirmed ocean/coastal relevance",
    "Possibly relevant",
    "Irrelevant",
    "Cannot determine",
}

CANDIDATE_PATTERNS = {
    "storm_surge": re.compile(r"\bstorm\s+(?:surges?|tides?)\b", re.IGNORECASE),
    "coastal_flooding": re.compile(
        r"\b(?:coastal|coastline|shoreline|tidal|shore)\b.{0,60}\b"
        r"(?:flood(?:ing|ed|s)?|inundat(?:e|ed|ion))\b|"
        r"\b(?:flood(?:ing|ed|s)?|inundat(?:e|ed|ion))\b.{0,60}\b"
        r"(?:coastal|coastline|shoreline|tidal|shore)\b",
        re.IGNORECASE,
    ),
    "high_waves_surf": re.compile(
        r"\b(?:high|large|rough|dangerous|heavy|strong|big|huge|powerful)\s+"
        r"(?:ocean\s+)?(?:waves?|surf|swells?|seas?)\b|"
        r"\b(?:rogue|tsunami)\s+waves?\b|\brip\s+currents?\b",
        re.IGNORECASE,
    ),
    "tsunami": re.compile(r"\btsunamis?\b", re.IGNORECASE),
    "oil_spill": re.compile(r"\boil\s+(?:spill|slick)s?\b", re.IGNORECASE),
    "other_ocean_hazards": re.compile(
        r"\b(?:coastal\s+erosion|king\s+tides?|sea[- ]level\s+rise|"
        r"marine\s+flooding|red\s+tides?|algal\s+blooms?|"
        r"harmful\s+algal\s+blooms?|storm\s+surge|storm\s+tide)\b",
        re.IGNORECASE,
    ),
}

NORMALIZED_FIELDS = (
    "report_id",
    "report_text",
    "source_annotation_relevance",
    "source_dataset",
    "source_url",
    "source_event",
    "source_disaster_type",
    "source_file",
    "source_line_number",
)

CANDIDATE_FIELDS = (
    "report_id",
    "event_source",
    "disaster_type",
    "source_file",
    "source_line_number",
    "original_report_text",
    "matched_keywords",
    "candidate_topics",
    "relevance_category",
    "reason_for_classification",
    "review_status",
)


def _write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _candidate_matches(text: str) -> tuple[list[str], list[str]]:
    topics: list[str] = []
    phrases: list[str] = []
    for topic, pattern in CANDIDATE_PATTERNS.items():
        matches = [match.group(0) for match in pattern.finditer(text)]
        if matches:
            topics.append(topic)
            phrases.extend(matches)
    return topics, list(dict.fromkeys(phrases))


def _read_jsonl(path: Path) -> list[tuple[int, dict[str, Any]]]:
    rows: list[tuple[int, dict[str, Any]]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSON at {path}:{line_number}: {error}") from error
            if not isinstance(record, dict):
                raise ValueError(f"Expected a JSON object at {path}:{line_number}")
            rows.append((line_number, record))
    return rows


def _length_summary(lengths: list[int]) -> dict[str, int | float]:
    if not lengths:
        return {"count": 0, "min": 0, "median": 0, "mean": 0, "max": 0}
    return {
        "count": len(lengths),
        "min": min(lengths),
        "median": statistics.median(lengths),
        "mean": round(statistics.mean(lengths), 2),
        "max": max(lengths),
    }


def inspect_disaster_tweet_corpus(
    source_dir: Path,
    reports_dir: Path = REPORTS_DIR,
    tables_dir: Path = TABLES_DIR,
    processed_dir: Path = PROCESSED_DIR,
) -> dict[str, Any]:
    """Inspect all acquired incident JSONL records and write transparent audit outputs."""
    manifest_path = source_dir / "acquisition_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Acquisition manifest is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("doi") != RECORD_DOI or manifest.get("version") != RECORD_VERSION:
        raise ValueError("Acquisition manifest does not match the pinned Zenodo record.")

    extracted_dir = source_dir / "extracted"
    event_files = sorted(extracted_dir.rglob("*.ndjson"))
    if not event_files:
        raise FileNotFoundError(f"No .ndjson event files found under {extracted_dir}")

    candidate_path = tables_dir / "disaster_tweet_corpus_ocean_hazard_candidates.csv"
    normalized_rows: list[dict[str, Any]] = []
    candidate_rows: list[dict[str, Any]] = []
    event_rows: list[dict[str, Any]] = []
    record_fingerprints: Counter[str] = Counter()
    field_set_counts: Counter[tuple[str, ...]] = Counter()
    id_counts: Counter[str] = Counter()
    text_counts: Counter[str] = Counter()
    annotation_counts: Counter[str] = Counter()
    lengths: list[int] = []
    missing_text_records = 0
    records_with_id = 0
    records_with_relevance = 0
    event_ids: dict[str, set[str]] = {}

    for path in event_files:
        event_name = path.stem
        disaster_type = event_name.split("-", 1)[0].lower()
        rows = _read_jsonl(path)
        event_annotations: Counter[str] = Counter()
        event_ids[event_name] = set()
        for line_number, record in rows:
            fingerprint = json.dumps(
                record, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            )
            record_fingerprints[fingerprint] += 1
            field_set_counts[tuple(sorted(record))] += 1

            raw_id = record.get("id")
            report_id = str(raw_id) if raw_id is not None else ""
            if report_id.strip():
                records_with_id += 1
                id_counts[report_id] += 1
                event_ids[event_name].add(report_id)

            raw_text = record.get("text")
            report_text = raw_text if isinstance(raw_text, str) else ""
            if report_text.strip():
                text_counts[report_text] += 1
                lengths.append(len(report_text))
            else:
                missing_text_records += 1

            annotation = record.get("relevance")
            annotation_value = str(annotation) if annotation is not None else "(missing)"
            event_annotations[annotation_value] += 1
            annotation_counts[annotation_value] += 1
            records_with_relevance += annotation is not None

            normalized_rows.append(
                {
                    "report_id": report_id,
                    "report_text": report_text,
                    "source_annotation_relevance": annotation_value
                    if annotation is not None
                    else "",
                    "source_dataset": f"{DATASET_TITLE}@{RECORD_DOI}",
                    "source_url": SOURCE_URL,
                    "source_event": event_name,
                    "source_disaster_type": disaster_type,
                    "source_file": path.name,
                    "source_line_number": line_number,
                }
            )

            if report_text.strip():
                topics, phrases = _candidate_matches(report_text)
                if topics:
                    candidate = {
                        "report_id": report_id,
                        "event_source": event_name,
                        "disaster_type": disaster_type,
                        "source_file": path.name,
                        "source_line_number": line_number,
                        "original_report_text": report_text,
                        "matched_keywords": "; ".join(phrases),
                        "candidate_topics": ";".join(topics),
                        "relevance_category": "",
                        "reason_for_classification": "",
                        "review_status": "pending_manual_review",
                    }
                    candidate_rows.append(candidate)

        event_rows.append(
            {
                "event_source": event_name,
                "disaster_type": disaster_type,
                "source_file": path.name,
                "records": len(rows),
                "unique_tweet_ids": len(event_ids[event_name]),
                "records_missing_id": sum(
                    record.get("id") is None or not str(record.get("id")).strip()
                    for _, record in rows
                ),
                "records_missing_text": sum(
                    not isinstance(record.get("text"), str)
                    or not record.get("text", "").strip()
                    for _, record in rows
                ),
                "annotation_counts": json.dumps(
                    dict(sorted(event_annotations.items())), ensure_ascii=False
                ),
            }
        )

    total_records = len(normalized_rows)
    unique_ids = len(id_counts)
    unique_texts = len(text_counts)
    duplicate_record_groups = sum(count > 1 for count in record_fingerprints.values())
    duplicate_record_excess = sum(
        count - 1 for count in record_fingerprints.values() if count > 1
    )
    duplicate_id_groups = sum(count > 1 for count in id_counts.values())
    duplicate_id_excess = sum(count - 1 for count in id_counts.values() if count > 1)
    duplicate_text_groups = sum(count > 1 for count in text_counts.values())
    duplicate_text_excess = sum(count - 1 for count in text_counts.values() if count > 1)
    length_stats = _length_summary(lengths)
    field_set_distribution = {
        ", ".join(fields): count
        for fields, count in sorted(field_set_counts.items())
    }

    _write_csv(processed_dir / "disaster_tweet_corpus_normalized.csv", NORMALIZED_FIELDS, normalized_rows)
    _write_csv(
        tables_dir / "disaster_tweet_corpus_event_inspection.csv",
        (
            "event_source",
            "disaster_type",
            "source_file",
            "records",
            "unique_tweet_ids",
            "records_missing_id",
            "records_missing_text",
            "annotation_counts",
        ),
        event_rows,
    )
    _write_csv(tables_dir / "disaster_tweet_corpus_ocean_hazard_candidates.csv", CANDIDATE_FIELDS, candidate_rows)
    _write_csv(
        tables_dir / "disaster_tweet_corpus_inspection_summary.csv",
        (
            "dataset",
            "doi",
            "version",
            "event_files",
            "disaster_types",
            "total_records",
            "unique_tweet_ids",
            "unique_texts",
            "missing_text_records",
            "duplicate_record_groups",
            "duplicate_record_excess_rows",
            "duplicate_id_groups",
            "duplicate_id_excess_rows",
            "duplicate_text_groups",
            "duplicate_text_excess_rows",
            "keyword_candidate_records",
            "records_with_id",
            "records_with_relevance",
            "observed_record_field_sets",
            "annotation_counts",
            "text_length_characters",
        ),
        [
            {
                "dataset": DATASET_TITLE,
                "doi": RECORD_DOI,
                "version": RECORD_VERSION,
                "event_files": len(event_files),
                "disaster_types": len({row["disaster_type"] for row in event_rows}),
                "total_records": total_records,
                "unique_tweet_ids": unique_ids,
                "unique_texts": unique_texts,
                "missing_text_records": missing_text_records,
                "duplicate_record_groups": duplicate_record_groups,
                "duplicate_record_excess_rows": duplicate_record_excess,
                "duplicate_id_groups": duplicate_id_groups,
                "duplicate_id_excess_rows": duplicate_id_excess,
                "duplicate_text_groups": duplicate_text_groups,
                "duplicate_text_excess_rows": duplicate_text_excess,
                "keyword_candidate_records": len(candidate_rows),
                "records_with_id": records_with_id,
                "records_with_relevance": records_with_relevance,
                "observed_record_field_sets": json.dumps(
                    field_set_distribution, ensure_ascii=False
                ),
                "annotation_counts": json.dumps(
                    dict(sorted(annotation_counts.items())), ensure_ascii=False
                ),
                "text_length_characters": json.dumps(length_stats, ensure_ascii=False),
            }
        ],
    )

    reviewed_counts = Counter(
        row["relevance_category"] for row in candidate_rows if row["review_status"] == "reviewed"
    )
    pending_count = sum(row["review_status"] != "reviewed" for row in candidate_rows)
    reviewed_rows = [
        row for row in candidate_rows if row["review_status"] == "reviewed"
    ]
    reviewed_ids_by_category: dict[str, set[str]] = defaultdict(set)
    missing_ids_by_category: Counter[str] = Counter()
    event_review_ids: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    confirmed_topic_ids: dict[str, set[str]] = defaultdict(set)
    for row in reviewed_rows:
        category = row["relevance_category"]
        report_id = str(row["report_id"]).strip()
        event_name = row["event_source"]
        if report_id:
            reviewed_ids_by_category[category].add(report_id)
            event_review_ids[event_name][category].add(report_id)
            if category == "Confirmed ocean/coastal relevance":
                for topic in row["candidate_topics"].split(";"):
                    if topic:
                        confirmed_topic_ids[topic].add(report_id)
        else:
            missing_ids_by_category[category] += 1

    review_count_rows = [
        {
            "review_category": category,
            "candidate_rows": reviewed_counts[category],
            "unique_report_ids": len(reviewed_ids_by_category[category]),
            "rows_missing_report_id": missing_ids_by_category[category],
        }
        for category in sorted(REVIEW_CATEGORIES)
    ]
    pending_rows = [
        row for row in candidate_rows if row["review_status"] != "reviewed"
    ]
    if pending_rows:
        review_count_rows.append(
            {
                "review_category": "Pending manual review",
                "candidate_rows": len(pending_rows),
                "unique_report_ids": len(
                    {
                        str(row["report_id"]).strip()
                        for row in pending_rows
                        if str(row["report_id"]).strip()
                    }
                ),
                "rows_missing_report_id": sum(
                    not str(row["report_id"]).strip() for row in pending_rows
                ),
            }
        )
    event_review_rows = []
    for event_name in sorted(
        {row["event_source"] for row in candidate_rows}
    ):
        event_rows_for_source = [
            row for row in candidate_rows if row["event_source"] == event_name
        ]
        event_review_rows.append(
            {
                "event_source": event_name,
                "candidate_rows": len(event_rows_for_source),
                "unique_report_ids": len(
                    {
                        str(row["report_id"]).strip()
                        for row in event_rows_for_source
                        if str(row["report_id"]).strip()
                    }
                ),
                "rows_missing_report_id": sum(
                    not str(row["report_id"]).strip()
                    for row in event_rows_for_source
                ),
                **{
                    f"{category.lower().replace(' ', '_').replace('/', '_')}_report_ids": len(
                        event_review_ids[event_name][category]
                    )
                    for category in sorted(REVIEW_CATEGORIES)
                },
            }
        )

    _write_csv(
        tables_dir / "disaster_tweet_corpus_ocean_hazard_review_counts.csv",
        (
            "review_category",
            "candidate_rows",
            "unique_report_ids",
            "rows_missing_report_id",
        ),
        review_count_rows,
    )
    _write_csv(
        tables_dir / "disaster_tweet_corpus_ocean_hazard_event_review_counts.csv",
        (
            "event_source",
            "candidate_rows",
            "unique_report_ids",
            "rows_missing_report_id",
            *(
                f"{category.lower().replace(' ', '_').replace('/', '_')}_report_ids"
                for category in sorted(REVIEW_CATEGORIES)
            ),
        ),
        event_review_rows,
    )
    report_lines = [
        f"# {DATASET_TITLE}: acquisition and inspection",
        "",
        "## Source and terms",
        "",
        f"- Zenodo DOI: [{RECORD_DOI}](https://doi.org/{RECORD_DOI})",
        f"- Record version: `{RECORD_VERSION}`; published 2020-03-17.",
        f"- License: **{manifest.get('license', 'not recorded')}** "
        f"([license terms]({manifest.get('license_url', LICENSE_URL)})).",
        f"- Downloaded: `{manifest.get('downloaded_at_utc', 'not recorded')}`.",
        f"- Original archive: `{ARCHIVE_NAME}`, "
        f"{manifest['archive']['size_bytes']:,} bytes; "
        f"SHA-256 `{manifest['archive']['sha256']}`.",
        "- Only the 7.8 MB incident-tweet archive was downloaded. The 194.7 MB "
        "tranquil-tweet archive was not downloaded.",
        "",
        "Zenodo describes 48 disasters over 10 disaster types and balanced "
        "positive/negative examples per disaster, intended for disaster-tweet "
        "filtering. Each JSONL row was parsed as a JSON object; source text was "
        "copied without normalization.",
        "",
        "Required dataset citation:",
        "",
        f"> {manifest.get('citation', '')}",
        "",
        "The Zenodo record also lists the earlier datasets/publications from "
        "which the collection compiles tweets; cite applicable original sources "
        "when using those underlying records.",
        "",
        "## Record structure and counts",
        "",
        f"- Observed JSON object fields per record: `{field_set_distribution}`.",
        f"- Event JSONL files: {len(event_files)} across "
        f"{len({row['disaster_type'] for row in event_rows})} filename-derived "
        "disaster-type prefixes.",
        f"- Parsed records: {total_records:,}; records with a non-empty ID: "
        f"{records_with_id:,}; unique tweet IDs: {unique_ids:,}.",
        f"- Non-empty texts: {len(lengths):,}; unique exact texts: "
        f"{unique_texts:,}; missing/empty text records: {missing_text_records:,}.",
        f"- Records containing a relevance value: {records_with_relevance:,}; "
        f"annotation distribution: `{dict(sorted(annotation_counts.items()))}`.",
        f"- Exact duplicate JSON records: {duplicate_record_groups:,} groups, "
        f"{duplicate_record_excess:,} excess rows.",
        f"- Repeated IDs: {duplicate_id_groups:,} groups, {duplicate_id_excess:,} "
        f"excess rows. Repeated exact texts: {duplicate_text_groups:,} groups, "
        f"{duplicate_text_excess:,} excess rows.",
        f"- Non-empty text length (characters): {length_stats}.",
        "",
        "Per-file event distribution and annotation counts are in "
        "`outputs/tables/disaster_tweet_corpus_event_inspection.csv`; the complete "
        "inspection summary is in `outputs/tables/disaster_tweet_corpus_inspection_summary.csv`.",
        "",
        "## Event files and ocean/coastal leads",
        "",
        "| Event file | Filename-derived type | Records | Unique IDs |",
        "|---|---|---:|---:|",
    ]
    report_lines.extend(
        f"| `{row['source_file']}` | `{row['disaster_type']}` | "
        f"{row['records']:,} | {row['unique_tweet_ids']:,} |"
        for row in event_rows
    )
    report_lines.extend(
        [
            "",
            "Hurricane, typhoon, cyclone, and flood event names are reported as "
            "event-level leads only; they are not treated as proof that any "
            "individual report describes an ocean/coastal hazard. Text candidate "
            "discovery uses explicit ocean/coastal hazard phrases rather than "
            "generic hurricane/typhoon mentions, which occur throughout this "
            "incident-relevance corpus.",
            "",
            f"Keyword discovery produced {len(candidate_rows):,} candidate rows. "
            f"Human-reviewed candidates: {sum(reviewed_counts.values()):,}; "
            f"pending review: {pending_count:,}. Review counts by category: "
            f"`{dict(sorted(reviewed_counts.items()))}`.",
            f"These are candidate-row counts; reviewed candidates contain "
            f"{sum(len(ids) for ids in reviewed_ids_by_category.values()):,} "
            "category-assigned report IDs and "
            f"{sum(missing_ids_by_category.values()):,} rows without report IDs. "
            "See the separate review report and count tables for event-level counts.",
            "The review CSV retains text, matched terms, source event/file/line, "
            "a text-only rationale, and an explicit review status. The source "
            "`relevance` annotation is never used to assign the ocean-hazard category.",
            "",
            "## Research safeguards and outputs",
            "",
            "- Source ZIP and extracted files are preserved under `data/raw/`; "
            "the archive checksum and extraction checksums are recorded in "
            "`acquisition_manifest.json`.",
            "- Source relevance labels are available for dataset benchmarking "
            "only and must not be used as clustering features.",
            "- No location, timestamp, or hazard category was invented.",
            "- No text preprocessing, vectorization, similarity calculation, or "
            "clustering was performed.",
            "- Normalized inspection copy: "
            "`data/processed/disaster_tweet_corpus_2020/disaster_tweet_corpus_normalized.csv`.",
            "- Candidate review: "
            "`outputs/tables/disaster_tweet_corpus_ocean_hazard_candidates.csv`.",
            "- Manual review report: "
            "`outputs/reports/disaster_tweet_corpus_ocean_hazard_review.md`.",
            "- Review counts by category and event: "
            "`outputs/tables/disaster_tweet_corpus_ocean_hazard_review_counts.csv` "
            "and `outputs/tables/disaster_tweet_corpus_ocean_hazard_event_review_counts.csv`.",
        ]
    )
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "disaster_tweet_corpus_inspection.md").write_text(
        "\n".join(report_lines) + "\n", encoding="utf-8"
    )

    review_report_lines = [
        "# Disaster Tweet Corpus 2020: ocean/coastal candidate review",
        "",
        "## Scope and review standard",
        "",
        f"Keyword discovery identified {len(candidate_rows):,} candidate rows. "
        f"Human review completed for {sum(reviewed_counts.values()):,}; "
        f"{pending_count:,} remain pending. The table distinguishes candidate "
        "rows from identifiable report IDs; source rows without IDs are not "
        "counted as unique reports.",
        "",
        "Each decision is based on the original report text and its source-row "
        "provenance. Keyword matches and event identity were discovery/context "
        "only, not proof of relevance. “Confirmed” means the text itself "
        "describes, warns of, forecasts, or documents an ocean/coastal hazard; "
        "it does not independently verify the event or source. The source "
        "`relevance` annotation was excluded from classification.",
        "",
        "## Review totals",
        "",
        "| Review category | Candidate rows | Unique report IDs | Rows without report ID |",
        "|---|---:|---:|---:|",
    ]
    review_report_lines.extend(
        f"| {row['review_category']} | {row['candidate_rows']:,} | "
        f"{row['unique_report_ids']:,} | {row['rows_missing_report_id']:,} |"
        for row in review_count_rows
    )
    review_report_lines.extend(
        [
            "",
            "## Event-wise unique report counts",
            "",
            "| Event source | Confirmed | Possibly relevant | Irrelevant | Cannot determine | Total unique IDs | Candidate rows without ID |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    category_columns = {
        category: (
            f"{category.lower().replace(' ', '_').replace('/', '_')}_report_ids"
        )
        for category in REVIEW_CATEGORIES
    }
    for row in event_review_rows:
        review_report_lines.append(
            f"| `{row['event_source']}` | "
            f"{row[category_columns['Confirmed ocean/coastal relevance']]:,} | "
            f"{row[category_columns['Possibly relevant']]:,} | "
            f"{row[category_columns['Irrelevant']]:,} | "
            f"{row[category_columns['Cannot determine']]:,} | "
            f"{row['unique_report_ids']:,} | "
            f"{row['rows_missing_report_id']:,} |"
        )
    review_report_lines.extend(
        [
            "",
            "Counts are unique non-empty IDs within each event file. Candidate "
            "rows without IDs are reported in the review totals and event CSV, "
            "but cannot be deduplicated across records.",
            "",
            "## Confirmed candidate-topic mentions",
            "",
            "These are keyword-topic matches among confirmed report IDs, not "
            "independently assigned hazard labels. Topics can overlap; in "
            "particular, storm-surge phrases also match `other_ocean_hazards`.",
            "",
            "| Candidate topic | Confirmed report IDs with a match |",
            "|---|---:|",
        ]
    )
    review_report_lines.extend(
        f"| `{topic}` | {len(ids):,} |"
        for topic, ids in sorted(confirmed_topic_ids.items())
    )
    example_specs = [
        ("Confirmed: tsunami report", "451187621901791232"),
        ("Confirmed: tsunami watch", "243361403409428480"),
        ("Confirmed: storm surge", "905701790401806336"),
        ("Possibly relevant: tsunami context", "451188066523152384"),
        ("Irrelevant: unrelated Sandy tsunami phrase", "262498364829102081"),
    ]
    candidates_by_normalized_id = {
        str(row["report_id"]).strip().strip("'").strip('"'): row
        for row in candidate_rows
        if str(row["report_id"]).strip()
    }
    review_report_lines.extend(["", "## Representative examples", ""])
    for label, report_id in example_specs:
        example = candidates_by_normalized_id.get(report_id)
        if example is None:
            continue
        text = " ".join(example["original_report_text"].split())
        if len(text) > 280:
            text = text[:277] + "..."
        review_report_lines.append(
            f"- **{label}** (`{report_id}`, `{example['event_source']}`): "
            f"“{text}”"
        )
    review_report_lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"The {len(reviewed_ids_by_category['Confirmed ocean/coastal relevance']):,} "
            "distinct-ID confirmed candidates are text-supported leads, "
            "not a complete census: keyword filtering can miss reports that use "
            "different language, and the dataset was assembled for disaster-"
            "relevance filtering rather than ocean-hazard coverage. The event "
            "and topic counts describe the reviewed candidate subset only.",
            "",
            "The full candidate-level decisions, original text, matched terms, "
            "event/file/line provenance, and rationale are in "
            "`outputs/tables/disaster_tweet_corpus_ocean_hazard_candidates.csv`.",
            "",
            "No preprocessing, vectorization, similarity calculation, or "
            "clustering was performed.",
        ]
    )
    (reports_dir / "disaster_tweet_corpus_ocean_hazard_review.md").write_text(
        "\n".join(review_report_lines) + "\n", encoding="utf-8"
    )
    return {
        "total_records": total_records,
        "unique_tweet_ids": unique_ids,
        "unique_texts": unique_texts,
        "missing_text_records": missing_text_records,
        "duplicate_record_groups": duplicate_record_groups,
        "duplicate_record_excess_rows": duplicate_record_excess,
        "duplicate_id_groups": duplicate_id_groups,
        "duplicate_id_excess_rows": duplicate_id_excess,
        "duplicate_text_groups": duplicate_text_groups,
        "duplicate_text_excess_rows": duplicate_text_excess,
        "event_files": len(event_files),
        "disaster_types": len({row["disaster_type"] for row in event_rows}),
        "annotation_counts": dict(sorted(annotation_counts.items())),
        "text_length_characters": length_stats,
        "keyword_candidate_records": len(candidate_rows),
        "reviewed_candidate_counts": dict(sorted(reviewed_counts.items())),
        "reviewed_candidate_id_counts": {
            category: len(ids)
            for category, ids in sorted(reviewed_ids_by_category.items())
            if ids
        },
        "pending_candidate_records": pending_count,
        "event_rows": event_rows,
        "candidate_rows": candidate_rows,
    }
