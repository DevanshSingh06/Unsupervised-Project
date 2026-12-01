"""Pinned CrisisMMD v2.0 metadata and safe acquisition of selected TSV files."""

import argparse
import hashlib
import json
import logging
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
CRISISMMD_REPOSITORY = "QCRI/CrisisMMD"
CRISISMMD_REPOSITORY_URL = "https://huggingface.co/datasets/QCRI/CrisisMMD"
CRISISMMD_REVISION = "10a5626ba112ab9c50369c473a2062bcf205d708"
CRISISMMD_LICENSE = "CC BY-NC-SA 4.0"
CRISISMMD_LICENSE_PATH = "licenses_by-nc-sa_4.0_legalcode.txt"
CRISISMMD_LICENSE_URL = (
    f"{CRISISMMD_REPOSITORY_URL}/blob/{CRISISMMD_REVISION}/"
    f"{CRISISMMD_LICENSE_PATH}"
)
CRISISMMD_CARD_URL = (
    f"{CRISISMMD_REPOSITORY_URL}/blob/{CRISISMMD_REVISION}/README.md"
)
CRISISMMD_EVENTS = (
    "hurricane_harvey",
    "hurricane_irma",
    "hurricane_maria",
    "srilanka_floods",
)
CRISISMMD_FILES = tuple(f"{event}_final_data.tsv" for event in CRISISMMD_EVENTS)


class CrisisMMDAcquisitionError(RuntimeError):
    """Raised when a requested CrisisMMD source file cannot be acquired safely."""


def _download_source_file(repository_file: str, revision: str) -> Path:
    """Fetch one approved file at an immutable revision into the HF cache."""
    try:
        from huggingface_hub import hf_hub_download
        from huggingface_hub.errors import EntryNotFoundError, HfHubHTTPError
    except ImportError as error:
        raise CrisisMMDAcquisitionError(
            "Install project dependencies with `python -m pip install -r requirements.txt`."
        ) from error

    try:
        downloaded_path = hf_hub_download(
            repo_id=CRISISMMD_REPOSITORY,
            repo_type="dataset",
            filename=repository_file,
            revision=revision,
        )
    except (HfHubHTTPError, EntryNotFoundError, OSError, ConnectionError, TimeoutError) as error:
        raise CrisisMMDAcquisitionError(
            f"Could not download {repository_file} at revision {revision}: {error}"
        ) from error
    return Path(downloaded_path)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def acquire_crisismmd(
    raw_dir: Path = RAW_DATA_DIR,
    revision: str = CRISISMMD_REVISION,
    license_review_confirmed: bool = False,
    downloader: Callable[[str, str], Path] | None = None,
) -> Path:
    """Acquire the four approved event TSVs unchanged into a new raw directory.

    The destination is published only after all downloads and checksums succeed.
    Existing CrisisMMD data is never overwritten.
    """
    if not license_review_confirmed:
        raise ValueError(
            "Review the current CC BY-NC-SA 4.0 license, attribution obligations, "
            "and non-commercial/share-alike requirements before acquisition."
        )
    if not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise ValueError("Use a full 40-character immutable Hugging Face commit SHA.")

    download_file = downloader or _download_source_file
    target = raw_dir / "crisismmd"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing CrisisMMD data: {target}")

    stage = Path(tempfile.mkdtemp(prefix=".crisismmd-staging-", dir=target.parent))
    try:
        source_files: list[dict[str, str | int]] = []
        for filename in CRISISMMD_FILES:
            repository_path = f"files_individual_events/{filename}"
            cached_file = download_file(repository_path, revision)
            if not cached_file.is_file():
                raise CrisisMMDAcquisitionError(
                    f"Downloaded source file is missing or not a file: {cached_file}"
                )

            destination = stage / filename
            shutil.copyfile(cached_file, destination)
            source_files.append(
                {
                    "filename": filename,
                    "repository_path": repository_path,
                    "source_url": (
                        f"{CRISISMMD_REPOSITORY_URL}/resolve/{revision}/{repository_path}"
                    ),
                    "size_bytes": destination.stat().st_size,
                    "sha256": _sha256_file(destination),
                }
            )

        manifest = {
            "dataset": "CrisisMMD v2.0",
            "repository_id": CRISISMMD_REPOSITORY,
            "repository_url": CRISISMMD_REPOSITORY_URL,
            "revision": revision.lower(),
            "acquired_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "license": CRISISMMD_LICENSE,
            "license_url": CRISISMMD_LICENSE_URL,
            "dataset_card_url": CRISISMMD_CARD_URL,
            "license_review_confirmed_by_operator": True,
            "license_obligations": [
                "Non-commercial use only.",
                "Provide attribution, license reference, and source link when sharing licensed material.",
                "Indicate modifications if licensed material is modified.",
                "Apply CC BY-NC-SA 4.0 or a compatible license when sharing adapted material.",
                "Do not redistribute the raw dataset from this project.",
            ],
            "source_files": source_files,
        }
        (stage / "acquisition_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing CrisisMMD data: {target}")
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)

    LOGGER.info("CrisisMMD source files saved without transformation to %s", target)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    """Acquire the four selected CrisisMMD event TSVs after license review."""
    parser = argparse.ArgumentParser(
        description="Acquire four original CrisisMMD event TSV files into data/raw/crisismmd/."
    )
    parser.add_argument(
        "--revision",
        default=CRISISMMD_REVISION,
        help="Full 40-character Hugging Face commit SHA.",
    )
    parser.add_argument(
        "--confirm-license-review",
        action="store_true",
        help="Confirm review of the CC BY-NC-SA 4.0 terms and non-commercial research use.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        output_dir = acquire_crisismmd(
            revision=args.revision,
            license_review_confirmed=args.confirm_license_review,
        )
    except (CrisisMMDAcquisitionError, FileExistsError, OSError, ValueError) as error:
        LOGGER.error("CrisisMMD acquisition failed: %s", error)
        return 2

    LOGGER.info("Acquisition complete: %s", output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
