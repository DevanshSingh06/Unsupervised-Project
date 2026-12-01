"""Tests for human-review workflow and duplicate-preserving dataset views."""

import csv
import json
from pathlib import Path

import pytest

from src.data.disaster_tweet_corpus_finalization import (
    EVENT_CONTEXT_LABELS,
    HAZARD_CATEGORIES,
    HUMAN_FIELDS,
    HUMAN_LABELS,
    REVIEW_FIELDS,
    finalize_human_reviewed_corpus,
    finalize_disaster_tweet_corpus,
    validate_human_reviewed_corpus,
)
from src.data.annotation_pilot import PILOT_FIELDS


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_annotation_schema_taxonomies() -> None:
    assert HUMAN_LABELS == (
        "Confirmed ocean/coastal hazard",
        "Possibly relevant",
        "Irrelevant",
        "Cannot determine",
    )
    assert HAZARD_CATEGORIES == (
        "Tsunami",
        "Storm surge",
        "Coastal flooding",
        "Extreme waves/high surf",
        "Oil spill",
        "Harmful algal bloom",
        "Tropical cyclone coastal impact",
        "Other ocean/coastal hazard",
    )
    assert EVENT_CONTEXT_LABELS == (
        "Actual occurrence",
        "Warning",
        "Prediction",
        "General discussion",
        "Historical reference",
        "Unclear",
    )


def test_finalization_creates_blank_human_queue_and_traceable_deduplicated_view(
    tmp_path: Path,
) -> None:
    source_text = "  Tsunami warning at the coast.  "
    candidates_path = tmp_path / "candidates.csv"
    normalized_path = tmp_path / "normalized.csv"
    _write_csv(
        candidates_path,
        [
            {
                "report_id": "id-1",
                "event_source": "earthquake-one",
                "disaster_type": "earthquake",
                "source_file": "earthquake-one.ndjson",
                "source_line_number": "1",
                "original_report_text": source_text,
                "matched_keywords": "tsunami",
                "candidate_topics": "tsunami",
                "relevance_category": "Confirmed ocean/coastal relevance",
                "reason_for_classification": "Legacy explanation.",
                "review_status": "reviewed",
            }
        ],
    )
    _write_csv(
        normalized_path,
        [
            {
                "report_id": "id-1",
                "report_text": source_text,
                "source_annotation_relevance": "1",
                "source_dataset": "dataset",
                "source_url": "source",
                "source_event": "earthquake-one",
                "source_disaster_type": "earthquake",
                "source_file": "earthquake-one.ndjson",
                "source_line_number": "1",
            },
            {
                "report_id": "id-2",
                "report_text": source_text,
                "source_annotation_relevance": "0",
                "source_dataset": "dataset",
                "source_url": "source",
                "source_event": "earthquake-two",
                "source_disaster_type": "earthquake",
                "source_file": "earthquake-two.ndjson",
                "source_line_number": "5",
            },
        ],
    )

    stats = finalize_disaster_tweet_corpus(
        candidates_path,
        normalized_path,
        tmp_path / "manual_review",
        tmp_path / "processed",
    )
    review = _read_csv(Path(stats["review_queue"]))
    assert tuple(review[0]) == REVIEW_FIELDS
    assert all(not row[field].strip() for row in review for field in HUMAN_FIELDS)
    assert review[0]["Review status"] == "awaiting_human_review"
    assert review[0]["Original tweet text"] == source_text
    assert review[0]["Source event"] == "earthquake-one"
    assert review[0]["Existing AI-assisted label"] == (
        "Confirmed ocean/coastal relevance"
    )

    unreviewed = _read_csv(Path(stats["unreviewed_candidates"]))
    assert len(unreviewed) == 1
    assert unreviewed[0]["final_human_verified_status"] == ""
    assert _read_csv(Path(stats["human_verified_candidates"])) == []

    deduplicated = _read_csv(Path(stats["deduplicated_analytical_view"]))
    assert len(deduplicated) == 1
    assert deduplicated[0]["report_text"] == source_text
    assert deduplicated[0]["record_count"] == "2"
    references = json.loads(deduplicated[0]["source_references_json"])
    assert [reference["source_event"] for reference in references] == [
        "earthquake-one",
        "earthquake-two",
    ]
    assert [reference["source_annotation_relevance"] for reference in references] == [
        "1",
        "0",
    ]
    assert deduplicated[0]["annotation_conflict"] == "true"
    assert stats["duplicate_text_groups_with_annotation_conflicts"] == 1


def test_finalization_rejects_candidate_text_or_provenance_mismatch(
    tmp_path: Path,
) -> None:
    candidates_path = tmp_path / "candidates.csv"
    normalized_path = tmp_path / "normalized.csv"
    candidate = {
        "report_id": "id-1",
        "event_source": "earthquake-one",
        "disaster_type": "earthquake",
        "source_file": "earthquake-one.ndjson",
        "source_line_number": "1",
        "original_report_text": "Edited text",
        "matched_keywords": "tsunami",
        "candidate_topics": "tsunami",
        "relevance_category": "",
        "reason_for_classification": "",
        "review_status": "pending_manual_review",
    }
    _write_csv(candidates_path, [candidate])
    _write_csv(
        normalized_path,
        [
            {
                "report_id": "id-1",
                "report_text": "Original text",
                "source_annotation_relevance": "1",
                "source_dataset": "dataset",
                "source_url": "source",
                "source_event": "earthquake-one",
                "source_disaster_type": "earthquake",
                "source_file": "earthquake-one.ndjson",
                "source_line_number": "1",
            }
        ],
    )

    with pytest.raises(ValueError, match="differs from its source record"):
        finalize_disaster_tweet_corpus(
            candidates_path,
            normalized_path,
            tmp_path / "manual_review",
            tmp_path / "processed",
        )


def test_finalization_refuses_to_overwrite_annotation_queue(tmp_path: Path) -> None:
    candidates_path = tmp_path / "candidates.csv"
    normalized_path = tmp_path / "normalized.csv"
    source = {
        "report_id": "id-1",
        "event_source": "earthquake-one",
        "source_file": "earthquake-one.ndjson",
        "source_line_number": "1",
        "original_report_text": "Tsunami warning.",
        "relevance_category": "",
        "reason_for_classification": "",
        "review_status": "pending_manual_review",
    }
    _write_csv(candidates_path, [source])
    _write_csv(
        normalized_path,
        [
            {
                "report_id": "id-1",
                "report_text": "Tsunami warning.",
                "source_annotation_relevance": "1",
                "source_event": "earthquake-one",
                "source_disaster_type": "earthquake",
                "source_file": "earthquake-one.ndjson",
                "source_line_number": "1",
            }
        ],
    )
    review_dir = tmp_path / "manual_review"
    review_dir.mkdir()
    (review_dir / "disaster_tweet_corpus_2020_annotation_queue.csv").write_text(
        "preserve annotations", encoding="utf-8"
    )

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        finalize_disaster_tweet_corpus(
            candidates_path,
            normalized_path,
            review_dir,
            tmp_path / "processed",
        )
    assert (
        review_dir / "disaster_tweet_corpus_2020_annotation_queue.csv"
    ).read_text(encoding="utf-8") == "preserve annotations"


def _human_reviewed_row(index: int) -> dict[str, str]:
    if index < 600:
        label = "Confirmed ocean/coastal hazard"
        category = "Tsunami"
    elif index < 780:
        label = "Irrelevant"
        category = ""
    elif index < 806:
        label = "Possibly relevant"
        category = ""
    else:
        label = "Cannot determine"
        category = ""
    source_file = f"event-{index % 8}.ndjson"
    source_line = str(index + 1)
    return {
        "Candidate ID": "" if index % 11 == 0 else f"text-id-{index}",
        "Source event": f"event-{index % 8}",
        "Original tweet text": f"Reviewed report {index}.",
        "Human reviewer label": label,
        "Human hazard category": category,
        "Event-context label": (
            "Unclear"
            if label == "Cannot determine"
            else "Warning" if index % 2 else "Actual occurrence"
        ),
        "Reviewer notes": f"Evidence for report {index}.",
        "Review status": "human_reviewed",
        "Human reviewer ID": "reviewer",
        "Human review date": "2026-12-01",
        "Source file": source_file,
        "Source line number": source_line,
        "Source dataset URL": "https://example.test/source",
        "Source record reference": f"{source_file}#L{source_line}",
    }


def test_finalize_human_reviewed_corpus_merges_and_stratifies_807_rows(
    tmp_path: Path,
) -> None:
    rows = [_human_reviewed_row(index) for index in range(807)]
    pilot_path = tmp_path / "pilot_finalized.csv"
    remaining_path = tmp_path / "remaining.csv"
    _write_csv(pilot_path, rows[:50])
    _write_csv(remaining_path, rows[50:])
    pilot_before = pilot_path.read_bytes()
    remaining_before = remaining_path.read_bytes()

    result = finalize_human_reviewed_corpus(
        pilot_path=pilot_path,
        remaining_path=remaining_path,
        processed_dir=tmp_path / "processed",
        reports_dir=tmp_path / "reports",
    )
    repeated_result = finalize_human_reviewed_corpus(
        pilot_path=pilot_path,
        remaining_path=remaining_path,
        processed_dir=tmp_path / "processed-repeat",
        reports_dir=tmp_path / "reports-repeat",
    )

    combined = _read_csv(Path(result["combined_csv"]))
    combined_keys = {
        (row["Source file"], row["Source line number"]) for row in combined
    }
    split_rows = {
        name: _read_csv(Path(path)) for name, path in result["splits"].items()
    }
    repeated_split_rows = {
        name: _read_csv(Path(path))
        for name, path in repeated_result["splits"].items()
    }
    split_keys = {
        name: {(row["Source file"], row["Source line number"]) for row in split}
        for name, split in split_rows.items()
    }
    summary = json.loads(Path(result["summary_json"]).read_text(encoding="utf-8"))

    assert result["rows_finalized"] == 807
    assert result["unique_source_keys"] == 807
    assert len(combined) == len(combined_keys) == 807
    assert all(row["Review status"] == "human_reviewed" for row in combined)
    assert {row["Candidate ID"] for row in combined} == {
        row["Candidate ID"] for row in rows
    }
    assert len(split_rows["train"]) == 565
    assert len(split_rows["validation"]) == 121
    assert len(split_rows["test"]) == 121
    assert "Cannot determine" in summary["train_only_rare_labels"]
    assert any(
        row["Human reviewer label"] == "Cannot determine"
        for row in split_rows["train"]
    )
    assert not any(
        row["Human reviewer label"] == "Cannot determine"
        for split in (split_rows["validation"], split_rows["test"])
        for row in split
    )
    assert not (split_keys["train"] & split_keys["validation"])
    assert not (split_keys["train"] & split_keys["test"])
    assert not (split_keys["validation"] & split_keys["test"])
    assert set.union(*split_keys.values()) == combined_keys
    for name in split_rows:
        assert [
            row["Source file"] + ":" + row["Source line number"]
            for row in split_rows[name]
        ] == [
            row["Source file"] + ":" + row["Source line number"]
            for row in repeated_split_rows[name]
        ]
    assert all(summary["validation"]["split_sizes_match_targets"].values())
    assert summary["distributions"]["human_reviewer_label"] == {
        "Confirmed ocean/coastal hazard": 600,
        "Irrelevant": 180,
        "Possibly relevant": 26,
        "Cannot determine": 1,
    }
    assert Path(result["summary_markdown"]).is_file()
    assert pilot_path.read_bytes() == pilot_before
    assert remaining_path.read_bytes() == remaining_before


def test_human_reviewed_corpus_validator_rejects_noncanonical_and_duplicate_rows(
    tmp_path: Path,
) -> None:
    row = _human_reviewed_row(0)
    invalid = dict(row, **{"Human hazard category": "Rip current"})
    duplicate = dict(row)

    result = validate_human_reviewed_corpus([invalid, duplicate], expected_rows=2)

    assert result["validation_passed"] is False
    assert any("invalid hazard category" in error for error in result["errors"])
    assert any("duplicate source reference" in error for error in result["errors"])
