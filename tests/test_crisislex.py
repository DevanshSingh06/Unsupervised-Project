"""Tests for safe CrisisLex archive acquisition and preservation."""

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from src.data.crisislex_source import (
    CRISISLEX_COLLECTIONS,
    CRISISLEX_REVISION,
    CrisisLexAcquisitionError,
    _safe_extract_selected,
    acquire_crisislex,
)
from src.data.crisislex_inspection import inspect_crisislex


def _make_archive(path: Path, collection: str) -> bytes:
    event = CRISISLEX_COLLECTIONS[collection]["events"][0]
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{collection}/README.md", b"collection readme\n")
        archive.writestr(f"{collection}/{event}/README.md", b"event readme\n")
        archive.writestr(f"{collection}/{event}/tweets.csv", b"id,text,label\n001,hello,on\n")
        archive.writestr(
            f"{collection}/unselected_event/other.csv",
            b"must not extract\n",
        )
    return path.read_bytes()


def test_acquisition_preserves_archives_and_selected_source_bytes(tmp_path: Path) -> None:
    sources: dict[str, Path] = {}
    source_bytes: dict[str, bytes] = {}
    for collection in CRISISLEX_COLLECTIONS:
        source = tmp_path / f"{collection}.zip"
        source_bytes[collection] = _make_archive(source, collection)
        sources[collection] = source

    def downloader(collection: str, revision: str, destination: Path) -> None:
        assert revision == CRISISLEX_REVISION
        destination.write_bytes(source_bytes[collection])

    raw_dir = tmp_path / "raw"
    target = acquire_crisislex(
        raw_dir=raw_dir,
        license_review_confirmed=True,
        permission_notes="Operator-confirmed non-commercial academic permission.",
        downloader=downloader,
    )
    manifest = json.loads((target / "acquisition_manifest.json").read_text(encoding="utf-8"))

    for collection, details in CRISISLEX_COLLECTIONS.items():
        archive_path = target / str(details["archive"])
        assert archive_path.read_bytes() == source_bytes[collection]
        assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == next(
            item["sha256"] for item in manifest["archives"] if item["collection"] == collection
        )
        event = details["events"][0]
        extracted = target / "extracted" / collection / event / "tweets.csv"
        assert extracted.read_bytes() == b"id,text,label\n001,hello,on\n"
        assert not (target / "extracted" / collection / "unselected_event").exists()

    assert manifest["repository_revision"] == CRISISLEX_REVISION
    assert manifest["license_review_confirmed_by_operator"] is True
    assert manifest["permission_confirmation_notes"]
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        acquire_crisislex(
            raw_dir=raw_dir,
            license_review_confirmed=True,
            permission_notes="Operator-confirmed.",
            downloader=downloader,
        )


def test_acquisition_requires_permission_confirmation(tmp_path: Path) -> None:
    def downloader_must_not_run(collection: str, revision: str, destination: Path) -> None:
        raise AssertionError("download started without confirmation")

    with pytest.raises(ValueError, match="Confirm that non-commercial academic use"):
        acquire_crisislex(raw_dir=tmp_path / "raw", downloader=downloader_must_not_run)


def test_acquisition_requires_permission_notes(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Record the source"):
        acquire_crisislex(
            raw_dir=tmp_path / "raw",
            license_review_confirmed=True,
            downloader=lambda collection, revision, destination: None,
        )


def test_failed_download_does_not_publish_partial_directory(tmp_path: Path) -> None:
    def downloader(collection: str, revision: str, destination: Path) -> None:
        if collection == "CrisisLexT6":
            raise CrisisLexAcquisitionError("simulated failure")
        _make_archive(destination, collection)

    raw_dir = tmp_path / "raw"
    with pytest.raises(CrisisLexAcquisitionError, match="simulated failure"):
        acquire_crisislex(
            raw_dir=raw_dir,
            license_review_confirmed=True,
            permission_notes="Operator-confirmed.",
            downloader=downloader,
        )
    assert not list((raw_dir / "crisislex").glob("release-v1.0-rev-*"))
    assert not list((raw_dir / "crisislex").glob(".crisislex-staging-*"))


def test_extract_rejects_zip_traversal(tmp_path: Path) -> None:
    archive_path = tmp_path / "unsafe.zip"
    event = CRISISLEX_COLLECTIONS["CrisisLexT26"]["events"][0]
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("CrisisLexT26/../../outside.csv", "unsafe")
        archive.writestr(f"CrisisLexT26/{event}/safe.csv", "safe")

    with pytest.raises(CrisisLexAcquisitionError, match="Unsafe path"):
        _safe_extract_selected(
            archive_path,
            tmp_path / "extract",
            "CrisisLexT26",
        )


def test_inspection_preserves_rows_and_marks_keyword_hits_for_review(tmp_path: Path) -> None:
    source_dir = tmp_path / "bundle"
    extracted = source_dir / "extracted"
    source_dir.mkdir()
    (source_dir / "acquisition_manifest.json").write_text(
        json.dumps({"repository_revision": CRISISLEX_REVISION}),
        encoding="utf-8",
    )
    for collection, details in CRISISLEX_COLLECTIONS.items():
        for event in details["events"]:
            event_dir = extracted / collection / event
            event_dir.mkdir(parents=True)
            if collection == "CrisisLexT26":
                text_name = f"{event}-tweets_labeled.csv"
                (event_dir / text_name).write_text(
                    "Tweet ID, Tweet Text, Information Source, Information Type, Informativeness\n"
                    '001,"  Storm surge reported near the coast.  ",Media,Caution and advice,Related and informative\n',
                    encoding="utf-8",
                )
                (event_dir / f"{event}-tweetids_entire_period.csv").write_text(
                    "Timestamp, Tweet-ID, Included(Y/N)\n"
                    '"Wed Aug 01 11:00:01 +0000 2012","001",Y\n'
                    '"Wed Aug 01 11:01:01 +0000 2012","002",Y\n',
                    encoding="utf-8",
                )
            else:
                text_name = f"{event}-ontopic_offtopic.csv"
                (event_dir / text_name).write_text(
                    "tweet id, tweet, label\n'001',\"Storm surge reported near the coast.\",on-topic\n",
                    encoding="utf-8",
                )

    processed_dir = tmp_path / "processed"
    reports_dir = tmp_path / "reports"
    tables_dir = tmp_path / "tables"
    result = inspect_crisislex(
        source_dir,
        processed_dir=processed_dir,
        reports_dir=reports_dir,
        tables_dir=tables_dir,
    )

    assert result["normalized_records"] == 9
    assert result["candidate_rows"] == 9
    assert result["t26_unique_ids_without_text"] == 6
    with (tables_dir / "crisislex_ocean_hazard_candidate_review.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        candidates = list(csv.DictReader(stream))
    assert all(row["review_status"] == "pending_manual_review" for row in candidates)
    assert all(row["preliminary_relevance_category"] == "" for row in candidates)
    with (processed_dir / "crisislex_normalized.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        normalized = list(csv.DictReader(stream))
    assert normalized[0]["timestamp"] == ""
    assert normalized[0]["report_text"] == "  Storm surge reported near the coast.  "
    assert normalized[0]["source_annotation_informativeness"] == "Related and informative"
    assert "source_annotation_informativeness" not in candidates[0]
