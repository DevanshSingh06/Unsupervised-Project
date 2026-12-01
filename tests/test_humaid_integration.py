"""Tests for pinned HumAID loading, mapping, inspection, and safe acquisition."""

import json
from pathlib import Path

import pytest

from src.data.humaid_inspection import inspect_event
from src.data.humaid_json import load_source_records
from src.data.humaid_mapping import NORMALIZED_SCHEMA, map_humaid_records
from src.data.humaid_relevance import assess_candidate_mentions
from src.data.humaid_source import (
    HUMAID_REVISION,
    DatasetAcquisitionError,
    _download_source_file,
    acquire_humaid,
    select_event_names,
)


def test_loads_json_array_and_json_lines(tmp_path: Path) -> None:
    array_path = tmp_path / "array.json"
    array_path.write_text('[{"tweet_id": 1}, {"tweet_id": 2}]', encoding="utf-8")
    lines_path = tmp_path / "lines.json"
    lines_path.write_text('{"tweet_id": 1}\n{"tweet_id": 2}\n', encoding="utf-8")

    assert load_source_records(array_path) == [{"tweet_id": 1}, {"tweet_id": 2}]
    assert load_source_records(lines_path) == [{"tweet_id": 1}, {"tweet_id": 2}]


def test_event_selection_uses_verified_event_configs_in_source_order() -> None:
    selected = select_event_names(["hurricane_florence_2018", "cyclone_idai_2019"])

    assert selected == ("cyclone_idai_2019", "hurricane_florence_2018")


def test_mapping_preserves_rows_and_leaves_unavailable_schema_fields_missing() -> None:
    records = [
        {"tweet_id": 101, "tweet_text": "Text", "class_label": "aid category"},
        {"tweet_id": 101, "tweet_text": "Text", "class_label": "aid category"},
        {"tweet_text": "Text without source ID"},
    ]

    mapped = map_humaid_records(records, HUMAID_REVISION)

    assert len(mapped) == len(records)
    assert all(all(field in row for field in NORMALIZED_SCHEMA) for row in mapped)
    assert mapped[0]["report_id"] == "101"
    assert mapped[0]["source_class_label"] == "aid category"
    assert mapped[0]["hazard_category"] is None
    assert mapped[0]["verified_event_id"] is None
    assert mapped[0]["timestamp"] is None
    assert mapped[2]["report_id"] is None


def test_event_inspection_counts_duplicates_without_removing_rows(tmp_path: Path) -> None:
    event_dir = tmp_path / "hurricane_florence_2018"
    event_dir.mkdir()
    source_path = event_dir / "train.json"
    rows = [
        {"tweet_id": "same-id", "tweet_text": "Repeated text", "class_label": "label"},
        {"tweet_id": "same-id", "tweet_text": "Repeated text", "class_label": "label"},
    ]
    source_path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )
    original_bytes = source_path.read_bytes()

    summary = inspect_event(
        tmp_path,
        "hurricane_florence_2018",
        splits=["train"],
        sample_size=1,
    )

    assert summary.report_count == 2
    assert summary.duplicate_report_id_count == 1
    assert summary.exact_duplicate_text_count == 1
    assert len(summary.samples) == 1
    assert source_path.read_bytes() == original_bytes


def test_relevance_search_is_candidate_only_and_ignores_class_label(tmp_path: Path) -> None:
    event_dir = tmp_path / "srilanka_floods_2017"
    event_dir.mkdir()
    (event_dir / "train.json").write_text(
        json.dumps(
            [
                {
                    "tweet_id": "1",
                    "tweet_text": "Storm surge reported.",
                    "class_label": "not humanitarian",
                }
            ]
        ),
        encoding="utf-8",
    )

    assessment = assess_candidate_mentions(
        tmp_path,
        event_names=["srilanka_floods_2017"],
        splits=["train"],
    )

    assert assessment.report_count == 1
    assert assessment.candidate_counts["storm_surge"] == 1
    assert assessment.event_category_counts[("srilanka_floods_2017", "storm_surge")] == 1


def test_acquisition_failure_leaves_no_partial_bundle(tmp_path: Path) -> None:
    def failing_downloader(repository_file: str, revision: str) -> Path:
        raise DatasetAcquisitionError(f"simulated source failure for {repository_file}")

    raw_dir = tmp_path / "data" / "raw"
    with pytest.raises(DatasetAcquisitionError, match="simulated source failure"):
        acquire_humaid(
            event_names=["hurricane_florence_2018"],
            splits=["train"],
            raw_dir=raw_dir,
            license_review_confirmed=True,
            downloader=failing_downloader,
        )

    assert not list((raw_dir / "humaid").glob("rev-*"))
    assert not list((raw_dir / "humaid").glob(".humaid-staging-*"))


def test_acquisition_requires_explicit_license_review(tmp_path: Path) -> None:
    def downloader_must_not_run(repository_file: str, revision: str) -> Path:
        raise AssertionError("download started without license review")

    with pytest.raises(ValueError, match="Review the current publisher license"):
        acquire_humaid(
            event_names=["hurricane_florence_2018"],
            splits=["train"],
            raw_dir=tmp_path / "raw",
            downloader=downloader_must_not_run,
        )


def test_huggingface_download_errors_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_download(**kwargs: str) -> str:
        raise OSError("network unavailable")

    monkeypatch.setattr("huggingface_hub.hf_hub_download", fail_download)

    with pytest.raises(DatasetAcquisitionError, match="network unavailable"):
        _download_source_file("hurricane_florence_2018/train.json", HUMAID_REVISION)


def test_acquisition_preserves_source_bytes_and_refuses_overwrite(tmp_path: Path) -> None:
    cached_source = tmp_path / "cached.json"
    original = b'{"tweet_id": "001", "tweet_text": "Source bytes stay unchanged"}\n'
    cached_source.write_bytes(original)
    raw_dir = tmp_path / "raw"

    def downloader(repository_file: str, revision: str) -> Path:
        assert repository_file == "hurricane_florence_2018/train.json"
        assert revision == HUMAID_REVISION
        return cached_source

    bundle = acquire_humaid(
        event_names=["hurricane_florence_2018"],
        splits=["train"],
        raw_dir=raw_dir,
        license_review_confirmed=True,
        downloader=downloader,
    )
    local_source = bundle / "hurricane_florence_2018" / "train.json"
    manifest = json.loads((bundle / "acquisition_manifest.json").read_text(encoding="utf-8"))

    assert local_source.read_bytes() == original
    assert cached_source.read_bytes() == original
    assert manifest["revision"] == HUMAID_REVISION
    assert manifest["acquired_at_utc"]
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        acquire_humaid(
            event_names=["hurricane_florence_2018"],
            splits=["train"],
            raw_dir=raw_dir,
            license_review_confirmed=True,
            downloader=downloader,
        )
