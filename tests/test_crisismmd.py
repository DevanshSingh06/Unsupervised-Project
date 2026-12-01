"""Tests for safe CrisisMMD acquisition and source-file mapping."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from src.data.crisismmd_source import (
    CRISISMMD_FILES,
    CRISISMMD_REVISION,
    CrisisMMDAcquisitionError,
    _download_source_file,
    acquire_crisismmd,
)
from src.data.crisismmd_inspection import (
    build_ocean_candidate_rows,
    load_crisismmd_tsv,
    render_candidate_report,
)


def test_acquisition_preserves_only_selected_tsv_bytes_and_records_manifest(
    tmp_path: Path,
) -> None:
    source_files = {
        filename: tmp_path / f"cached-{filename}"
        for filename in CRISISMMD_FILES
    }
    source_bytes = {
        filename: f"tweet_id\ttweet_text\n001\t{filename}\n".encode("utf-8")
        for filename in CRISISMMD_FILES
    }
    for filename, path in source_files.items():
        path.write_bytes(source_bytes[filename])

    requested: list[str] = []

    def downloader(repository_path: str, revision: str) -> Path:
        requested.append(repository_path)
        assert revision == CRISISMMD_REVISION
        return source_files[Path(repository_path).name]

    raw_dir = tmp_path / "data" / "raw"
    output_dir = acquire_crisismmd(
        raw_dir=raw_dir,
        license_review_confirmed=True,
        downloader=downloader,
    )
    manifest = json.loads(
        (output_dir / "acquisition_manifest.json").read_text(encoding="utf-8")
    )

    assert set(requested) == {
        f"files_individual_events/{filename}" for filename in CRISISMMD_FILES
    }
    assert {path.name for path in output_dir.glob("*.tsv")} == set(CRISISMMD_FILES)
    for filename in CRISISMMD_FILES:
        local_path = output_dir / filename
        assert local_path.read_bytes() == source_bytes[filename]
        item = next(entry for entry in manifest["source_files"] if entry["filename"] == filename)
        assert item["size_bytes"] == len(source_bytes[filename])
        assert item["sha256"] == hashlib.sha256(source_bytes[filename]).hexdigest()
        assert item["source_url"].endswith(
            f"/{CRISISMMD_REVISION}/files_individual_events/{filename}"
        )
    assert manifest["revision"] == CRISISMMD_REVISION
    assert manifest["acquired_at_utc"]
    assert manifest["license"] == "CC BY-NC-SA 4.0"

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        acquire_crisismmd(
            raw_dir=raw_dir,
            license_review_confirmed=True,
            downloader=downloader,
        )


def test_acquisition_requires_license_review_without_downloading(tmp_path: Path) -> None:
    def downloader_must_not_run(repository_path: str, revision: str) -> Path:
        raise AssertionError("download started without license review")

    with pytest.raises(ValueError, match="Review the current CC BY-NC-SA 4.0 license"):
        acquire_crisismmd(raw_dir=tmp_path, downloader=downloader_must_not_run)


def test_acquisition_failure_leaves_no_partial_bundle(tmp_path: Path) -> None:
    cached_source = tmp_path / "source.tsv"
    cached_source.write_text("tweet_id\ttweet_text\n1\ttext\n", encoding="utf-8")
    calls = 0

    def downloader(repository_path: str, revision: str) -> Path:
        nonlocal calls
        calls += 1
        if calls == 3:
            raise CrisisMMDAcquisitionError(f"network failed: {repository_path}")
        return cached_source

    raw_dir = tmp_path / "raw"
    with pytest.raises(CrisisMMDAcquisitionError, match="network failed"):
        acquire_crisismmd(
            raw_dir=raw_dir,
            license_review_confirmed=True,
            downloader=downloader,
        )

    assert not (raw_dir / "crisismmd").exists()
    assert not list(raw_dir.glob(".crisismmd-staging-*"))


def test_huggingface_download_errors_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_download(**kwargs: str) -> str:
        raise OSError("network unavailable")

    monkeypatch.setattr("huggingface_hub.hf_hub_download", fail_download)

    with pytest.raises(CrisisMMDAcquisitionError, match="network unavailable"):
        _download_source_file(
            f"files_individual_events/{CRISISMMD_FILES[0]}",
            CRISISMMD_REVISION,
        )


def test_mapping_preserves_rows_and_leaves_unsupported_metadata_missing() -> None:
    from src.data.crisismmd_mapping import map_crisismmd_frame

    source = pd.DataFrame(
        {
            "tweet_id": ["001", "001"],
            "tweet_text": ["Text", "Text"],
            "event_name": ["hurricane_harvey", "hurricane_harvey"],
            "humanitarian": ["affected_individuals", "affected_individuals"],
        },
        dtype="string",
    )

    mapped = map_crisismmd_frame(
        source,
        source_filename="hurricane_harvey_final_data.tsv",
        revision=CRISISMMD_REVISION,
        source_url="https://example.test/source.tsv",
    )

    assert len(mapped) == len(source)
    assert mapped.loc[0, "report_id"] == "001"
    assert mapped.loc[0, "report_text"] == "Text"
    assert mapped.loc[0, "verified_event_id"] == "hurricane_harvey"
    assert mapped.loc[0, "hazard_category"] == ""
    assert mapped.loc[0, "timestamp"] == ""
    assert mapped.loc[0, "location"] == ""
    assert mapped.loc[0, "platform"] == ""
    assert mapped.loc[0, "language"] == ""
    assert mapped.loc[0, "source_annotation_humanitarian"] == "affected_individuals"
    assert mapped.loc[1, "report_id"] == mapped.loc[0, "report_id"]


def test_mapping_uses_documented_event_filename_when_tsv_has_no_event_column() -> None:
    from src.data.crisismmd_mapping import map_crisismmd_frame

    source = pd.DataFrame(
        {"tweet_id": ["7"], "tweet_text": ["Text"]},
        dtype="string",
    )

    mapped = map_crisismmd_frame(
        source,
        source_filename="hurricane_harvey_final_data.tsv",
        revision=CRISISMMD_REVISION,
        source_url="https://example.test/source.tsv",
    )

    assert mapped.loc[0, "verified_event_id"] == "hurricane_harvey"


def test_tsv_loader_preserves_ids_and_candidate_rows_are_review_only(
    tmp_path: Path,
) -> None:
    source_path = tmp_path / CRISISMMD_FILES[0]
    source_path.write_text(
        "tweet_id\timage_id\ttweet_text\timage_damage\n"
        "0007\t0007_0\tCoastal storm surge was reported.\tnan\n"
        "0007\t0007_1\tCoastal storm surge was reported.\tnan\n",
        encoding="utf-8",
    )
    loaded = load_crisismmd_tsv(source_path)
    assert loaded["tweet_id"].tolist() == ["0007", "0007"]

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / source_path.name).write_bytes(source_path.read_bytes())
    for other_filename in CRISISMMD_FILES[1:]:
        (raw_dir / other_filename).write_text(
            "tweet_id\timage_id\ttweet_text\timage_damage\n",
            encoding="utf-8",
        )

    candidates, category_counts = build_ocean_candidate_rows(raw_dir)

    assert len(candidates) == 2
    assert candidates["relevance_review"].tolist() == [
        "pending_manual_review",
        "pending_manual_review",
    ]
    assert candidates["candidate_topics"].tolist() == [
        "storm_surge",
        "storm_surge",
    ]
    assert category_counts["storm_surge"] == 2
    report = render_candidate_report(candidates, category_counts)
    assert "| `hurricane_harvey` | 2 |" in report
    assert "| `srilanka_floods` | 0 |" in report
