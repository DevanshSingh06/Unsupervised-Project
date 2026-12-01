"""Tests for Disaster Tweet Corpus acquisition and inspection."""

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

import src.data.disaster_tweet_corpus_source as source_module
from src.data.disaster_tweet_corpus_inspection import inspect_disaster_tweet_corpus
from src.data.disaster_tweet_corpus_source import (
    DisasterTweetAcquisitionError,
    _extract_archive,
    acquire_disaster_tweet_corpus,
)


def _write_zip(path: Path, members: dict[str, bytes]) -> bytes:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return path.read_bytes()


def test_acquisition_preserves_archive_and_extracted_bytes(tmp_path: Path, monkeypatch) -> None:
    archive_path = tmp_path / "source.zip"
    archive_bytes = _write_zip(
        archive_path,
        {
            "incident-tweets/hurricane-example-2020.ndjson": b'{"id":"1","text":"storm surge","relevance":1}\n',
            "incident-tweets/README.txt": b"source notes\n",
        },
    )
    monkeypatch.setattr(source_module, "ARCHIVE_SIZE_BYTES", len(archive_bytes))
    monkeypatch.setattr(
        source_module, "ARCHIVE_MD5", hashlib.md5(archive_bytes).hexdigest()
    )

    def downloader(destination: Path) -> None:
        destination.write_bytes(archive_bytes)

    target = acquire_disaster_tweet_corpus(tmp_path / "raw", downloader=downloader)
    manifest = json.loads(
        (target / "acquisition_manifest.json").read_text(encoding="utf-8")
    )
    saved_archive = target / source_module.ARCHIVE_NAME
    extracted = target / "extracted" / "incident-tweets" / "hurricane-example-2020.ndjson"

    assert saved_archive.read_bytes() == archive_bytes
    assert hashlib.sha256(saved_archive.read_bytes()).hexdigest() == manifest["archive"]["sha256"]
    assert extracted.read_bytes() == b'{"id":"1","text":"storm surge","relevance":1}\n'
    assert manifest["doi"] == source_module.RECORD_DOI
    assert manifest["version"] == source_module.RECORD_VERSION
    assert manifest["archive"]["computed_md5"] == source_module.ARCHIVE_MD5
    assert "tranquil-tweet archive was not downloaded" in manifest["preservation"]
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        acquire_disaster_tweet_corpus(tmp_path / "raw", downloader=downloader)


def test_acquisition_rejects_archive_checksum_mismatch(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    data = _write_zip(source, {"incident-tweets/example.ndjson": b"{}\n"})

    def downloader(destination: Path) -> None:
        destination.write_bytes(data)

    with pytest.raises(DisasterTweetAcquisitionError, match="official Zenodo file metadata"):
        acquire_disaster_tweet_corpus(tmp_path / "raw", downloader=downloader)
    assert not list((tmp_path / "raw").rglob("acquisition_manifest.json"))


def test_extract_rejects_zip_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "unsafe.zip"
    _write_zip(archive, {"../outside.txt": b"unsafe"})
    with pytest.raises(DisasterTweetAcquisitionError, match="Unsafe path"):
        _extract_archive(archive, tmp_path / "extract")


def test_inspection_does_not_promote_legacy_review_status(tmp_path: Path) -> None:
    source_dir = tmp_path / "bundle"
    extracted = source_dir / "extracted" / "incident-tweets"
    extracted.mkdir(parents=True)
    (source_dir / "acquisition_manifest.json").write_text(
        json.dumps(
            {
                "doi": source_module.RECORD_DOI,
                "version": source_module.RECORD_VERSION,
                "license": source_module.DATASET_LICENSE,
                "archive": {"size_bytes": 100, "sha256": "abc"},
                "downloaded_at_utc": "2026-11-18T00:00:00+00:00",
                "citation": source_module.DATASET_CITATION,
                "license_url": source_module.LICENSE_URL,
            }
        ),
        encoding="utf-8",
    )
    rows = [
        {"id": "1", "text": "  A storm surge reached the coast.  ", "relevance": 1},
        {"id": "1", "text": "  A storm surge reached the coast.  ", "relevance": 1},
        {"id": "2", "text": "", "relevance": 0},
        {"id": "", "text": "Storm surge warning on the coast.", "relevance": 0},
    ]
    event_path = extracted / "hurricane-example-2020.ndjson"
    event_path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    second_path = extracted / "flood-example-2021.ndjson"
    second_path.write_text(
        json.dumps({"id": "3", "text": "Flood warning issued.", "relevance": 0}) + "\n",
        encoding="utf-8",
    )

    tables_dir = tmp_path / "tables"
    reports_dir = tmp_path / "reports"
    result = inspect_disaster_tweet_corpus(
        source_dir,
        reports_dir=reports_dir,
        tables_dir=tables_dir,
        processed_dir=tmp_path / "processed",
    )
    assert result["total_records"] == 5
    assert result["unique_tweet_ids"] == 3
    assert result["unique_texts"] == 3
    assert result["missing_text_records"] == 1
    assert result["duplicate_record_groups"] == 1
    assert result["duplicate_record_excess_rows"] == 1
    assert result["duplicate_id_excess_rows"] == 1
    assert result["duplicate_text_excess_rows"] == 1
    assert result["keyword_candidate_records"] == 3
    assert result["pending_candidate_records"] == 3

    candidate_path = tables_dir / "disaster_tweet_corpus_ocean_hazard_candidates.csv"
    with candidate_path.open(encoding="utf-8-sig", newline="") as stream:
        candidates = list(csv.DictReader(stream))
    assert candidates[0]["original_report_text"] == "  A storm surge reached the coast.  "
    assert all(row["review_status"] == "pending_manual_review" for row in candidates)
    assert all(row["relevance_category"] == "" for row in candidates)

    candidates[0]["relevance_category"] = "Confirmed ocean/coastal relevance"
    candidates[0]["reason_for_classification"] = "Text explicitly reports storm surge at the coast."
    candidates[0]["review_status"] = "reviewed"
    with candidate_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=candidates[0].keys())
        writer.writeheader()
        writer.writerows(candidates)

    rerun = inspect_disaster_tweet_corpus(
        source_dir,
        reports_dir=reports_dir,
        tables_dir=tables_dir,
        processed_dir=tmp_path / "processed",
    )
    assert rerun["reviewed_candidate_counts"] == {}
    assert rerun["reviewed_candidate_id_counts"] == {}
    assert rerun["pending_candidate_records"] == 3
    assert "confirmed ocean/coastal category" not in (
        tables_dir / "disaster_tweet_corpus_ocean_hazard_candidates.csv"
    ).read_text(encoding="utf-8")
    review_counts_path = (
        tables_dir / "disaster_tweet_corpus_ocean_hazard_review_counts.csv"
    )
    with review_counts_path.open(encoding="utf-8-sig", newline="") as stream:
        review_counts = list(csv.DictReader(stream))
    pending = next(
        row for row in review_counts if row["review_category"] == "Pending manual review"
    )
    assert pending["candidate_rows"] == "3"
    assert pending["unique_report_ids"] == "1"
    assert pending["rows_missing_report_id"] == "1"
    review_report = (
        reports_dir / "disaster_tweet_corpus_ocean_hazard_review.md"
    ).read_text(encoding="utf-8")
    assert "0 distinct-ID confirmed candidates" in review_report
    assert "hurricane-example-2020" in review_report
