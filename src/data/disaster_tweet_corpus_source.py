"""Pinned metadata and non-destructive acquisition for the 2020 Disaster Tweet Corpus."""

import argparse
import hashlib
import json
import logging
import shutil
import stat
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Callable, Sequence


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
RECORD_URL = "https://zenodo.org/records/3713920"
RECORD_API_URL = "https://zenodo.org/api/records/3713920"
RECORD_DOI = "10.5281/zenodo.3713920"
RECORD_VERSION = "1.0.0"
DATASET_TITLE = "Disaster Tweet Corpus 2020"
ARCHIVE_NAME = "disaster-tweet-filtering-incident-tweets.zip"
ARCHIVE_URL = (
    "https://zenodo.org/records/3713920/files/"
    "disaster-tweet-filtering-incident-tweets.zip?download=1"
)
ARCHIVE_SIZE_BYTES = 7_810_806
ARCHIVE_MD5 = "c61c2cb776f420fc51e86731f3a2b544"
DATASET_LICENSE = "Creative Commons Attribution 4.0 International (CC BY 4.0)"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
DATASET_CITATION = (
    "Wiegmann, M., Kersten, J., Klan, F., Potthast, M., & Stein, B. (2020). "
    "Analysis of Filtering Models for Disaster-Related Tweets. Proceedings of "
    "the 17th ISCRAM."
)


class DisasterTweetAcquisitionError(RuntimeError):
    """Raised when the official corpus archive cannot be acquired safely."""


def _file_digest(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_archive(destination: Path) -> None:
    request = urllib.request.Request(
        ARCHIVE_URL,
        headers={"User-Agent": "Ocean-Hazard-Similarity-Analysis/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            with destination.open("wb") as target:
                shutil.copyfileobj(response, target)
    except (urllib.error.URLError, OSError, TimeoutError) as error:
        raise DisasterTweetAcquisitionError(
            f"Could not download the incident-tweet archive from {ARCHIVE_URL}: {error}"
        ) from error


def _extract_archive(
    archive_path: Path,
    destination: Path,
) -> list[dict[str, str | int]]:
    extracted: list[dict[str, str | int]] = []
    try:
        archive = zipfile.ZipFile(archive_path)
    except (OSError, zipfile.BadZipFile) as error:
        raise DisasterTweetAcquisitionError(
            f"The downloaded incident archive is not a valid ZIP file: {error}"
        ) from error

    with archive:
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if (
                path.is_absolute()
                or ".." in path.parts
                or "\\" in member.filename
                or stat.S_ISLNK(member.external_attr >> 16)
            ):
                raise DisasterTweetAcquisitionError(
                    f"Unsafe path or link in incident archive: {member.filename}"
                )
            if member.is_dir():
                continue
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            extracted.append(
                {
                    "archive_member": member.filename,
                    "local_path": path.as_posix(),
                    "size_bytes": target.stat().st_size,
                    "sha256": _file_digest(target, "sha256"),
                }
            )
    if not extracted:
        raise DisasterTweetAcquisitionError("The incident archive contains no files.")
    return extracted


def acquire_disaster_tweet_corpus(
    raw_dir: Path = RAW_DATA_DIR,
    downloader: Callable[[Path], None] | None = None,
) -> Path:
    """Download only the incident-tweet archive, verify it, and preserve its members."""
    target_parent = raw_dir / "disaster_tweet_corpus_2020"
    target = target_parent / f"zenodo-{RECORD_DOI.split('.')[-1]}-v{RECORD_VERSION}"
    target_parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing corpus data: {target}")

    stage = Path(tempfile.mkdtemp(prefix=".disaster-tweets-staging-", dir=target_parent))
    try:
        archive_path = stage / ARCHIVE_NAME
        (downloader or _download_archive)(archive_path)
        if not archive_path.is_file():
            raise DisasterTweetAcquisitionError("Downloader did not create the ZIP archive.")
        size_bytes = archive_path.stat().st_size
        md5 = _file_digest(archive_path, "md5")
        if size_bytes != ARCHIVE_SIZE_BYTES or md5 != ARCHIVE_MD5:
            raise DisasterTweetAcquisitionError(
                "Incident archive does not match the official Zenodo file metadata: "
                f"size={size_bytes} (expected {ARCHIVE_SIZE_BYTES}), "
                f"md5={md5} (expected {ARCHIVE_MD5})."
            )
        try:
            with zipfile.ZipFile(archive_path) as archive:
                bad_member = archive.testzip()
        except zipfile.BadZipFile as error:
            raise DisasterTweetAcquisitionError(
                f"Invalid incident-tweet ZIP archive: {error}"
            ) from error
        if bad_member is not None:
            raise DisasterTweetAcquisitionError(
                f"Corrupt member in incident-tweet ZIP archive: {bad_member}"
            )

        extracted = _extract_archive(archive_path, stage / "extracted")
        manifest = {
            "dataset": DATASET_TITLE,
            "doi": RECORD_DOI,
            "version": RECORD_VERSION,
            "record_url": RECORD_URL,
            "record_api_url": RECORD_API_URL,
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "license": DATASET_LICENSE,
            "license_url": LICENSE_URL,
            "citation": DATASET_CITATION,
            "archive": {
                "filename": ARCHIVE_NAME,
                "source_url": ARCHIVE_URL,
                "size_bytes": size_bytes,
                "official_md5": ARCHIVE_MD5,
                "computed_md5": md5,
                "sha256": _file_digest(archive_path, "sha256"),
            },
            "extracted_files": extracted,
            "preservation": (
                "The downloaded incident-tweet ZIP is retained unchanged. Extracted "
                "files are byte-identical to their archive members. The 194.7 MB "
                "tranquil-tweet archive was not downloaded."
            ),
        }
        (stage / "acquisition_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)

    LOGGER.info("Incident-tweet archive and manifest saved to %s", target)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Acquire the CC BY 4.0 Disaster Tweet Corpus incident archive."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=RAW_DATA_DIR,
        help="Raw data root (default: project data/raw).",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        output = acquire_disaster_tweet_corpus(raw_dir=args.raw_dir)
    except (DisasterTweetAcquisitionError, FileExistsError, OSError, ValueError) as error:
        LOGGER.error("Disaster Tweet Corpus acquisition failed: %s", error)
        return 2
    LOGGER.info("Acquisition complete: %s", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
