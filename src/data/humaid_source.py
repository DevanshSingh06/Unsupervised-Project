"""Pinned HumAID source metadata and non-destructive raw-file acquisition."""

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
HUMAID_REPOSITORY = "QCRI/HumAID-events"
HUMAID_REPOSITORY_URL = "https://huggingface.co/datasets/QCRI/HumAID-events"
HUMAID_OFFICIAL_PAGE = "https://crisisnlp.qcri.org/humaid_dataset.html"
HUMAID_REVISION = "2e7ea23332006f075068b90d401b178d847b447a"
HUMAID_LICENSE_WARNING = (
    "Hugging Face repository metadata declares CC BY-NC-SA 4.0, while the "
    "dataset card licensing section says CC BY-NC 4.0. Verify the license and "
    "underlying platform terms with the publisher before use or redistribution."
)
HUMAID_EVENTS = (
    "california_wildfires_2018",
    "canada_wildfires_2016",
    "cyclone_idai_2019",
    "ecuador_earthquake_2016",
    "greece_wildfires_2018",
    "hurricane_dorian_2019",
    "hurricane_florence_2018",
    "hurricane_harvey_2017",
    "hurricane_irma_2017",
    "hurricane_maria_2017",
    "hurricane_matthew_2016",
    "italy_earthquake_aug_2016",
    "kaikoura_earthquake_2016",
    "kerala_floods_2018",
    "maryland_floods_2018",
    "midwestern_us_floods_2019",
    "pakistan_earthquake_2019",
    "puebla_mexico_earthquake_2017",
    "srilanka_floods_2017",
)
HUMAID_SPLITS = ("train", "dev", "test")


class DatasetAcquisitionError(RuntimeError):
    """Raised when a source file cannot be acquired safely."""


def select_event_names(event_names: Sequence[str] | None = None) -> tuple[str, ...]:
    """Validate event selection and return events in the pinned source order."""
    if event_names is None:
        return HUMAID_EVENTS
    requested = set(event_names)
    unknown = requested.difference(HUMAID_EVENTS)
    if unknown:
        raise ValueError(f"Unknown HumAID event subset(s): {', '.join(sorted(unknown))}")
    if not requested:
        raise ValueError("Select at least one HumAID event.")
    return tuple(event for event in HUMAID_EVENTS if event in requested)


def select_splits(splits: Sequence[str] | None = None) -> tuple[str, ...]:
    """Validate split selection and return splits in the source's standard order."""
    if splits is None:
        return HUMAID_SPLITS
    requested = set(splits)
    unknown = requested.difference(HUMAID_SPLITS)
    if unknown:
        raise ValueError(f"Unknown HumAID split(s): {', '.join(sorted(unknown))}")
    if not requested:
        raise ValueError("Select at least one HumAID split.")
    return tuple(split for split in HUMAID_SPLITS if split in requested)


def _download_source_file(repository_file: str, revision: str) -> Path:
    """Fetch one exact source file into the Hugging Face cache."""
    try:
        from huggingface_hub import hf_hub_download
        from huggingface_hub.errors import EntryNotFoundError, HfHubHTTPError
    except ImportError as error:
        raise DatasetAcquisitionError(
            "Install project dependencies with `python -m pip install -r requirements.txt`."
        ) from error

    try:
        downloaded_path = hf_hub_download(
            repo_id=HUMAID_REPOSITORY,
            repo_type="dataset",
            filename=repository_file,
            revision=revision,
        )
    except (HfHubHTTPError, EntryNotFoundError, OSError, ConnectionError, TimeoutError) as error:
        raise DatasetAcquisitionError(
            f"Could not download {repository_file} at revision {revision}: {error}"
        ) from error
    return Path(downloaded_path)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def acquire_humaid(
    event_names: Sequence[str] | None = None,
    splits: Sequence[str] | None = None,
    raw_dir: Path = RAW_DATA_DIR,
    revision: str = HUMAID_REVISION,
    license_review_confirmed: bool = False,
    downloader: Callable[[str, str], Path] | None = None,
) -> Path:
    """Copy pinned, unmodified HumAID JSON files into a new raw-data bundle.

    A bundle is published only after every requested file is downloaded and
    copied. Existing bundles are never overwritten.
    """
    if not license_review_confirmed:
        raise ValueError(
            "Review the current publisher license and platform terms, then pass "
            "license_review_confirmed=True before acquiring this dataset."
        )
    if not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise ValueError("Use a full 40-character immutable Hugging Face commit SHA.")

    selected_events = select_event_names(event_names)
    selected_splits = select_splits(splits)
    download_file = downloader or _download_source_file
    selection_key = "|".join((*selected_events, *selected_splits))
    selection_hash = hashlib.sha256(selection_key.encode("utf-8")).hexdigest()[:12]
    target_parent = raw_dir / "humaid"
    target = target_parent / f"rev-{revision[:12]}-subset-{selection_hash}"

    target_parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing HumAID bundle: {target}")

    stage = Path(tempfile.mkdtemp(prefix=".humaid-staging-", dir=target_parent))
    try:
        source_files: list[dict[str, str | int]] = []
        for event_name in selected_events:
            for split in selected_splits:
                repository_file = f"{event_name}/{split}.json"
                cached_file = download_file(repository_file, revision)
                if not cached_file.is_file():
                    raise DatasetAcquisitionError(
                        f"Downloaded source file is missing or not a file: {cached_file}"
                    )

                relative_path = Path(event_name) / f"{split}.json"
                destination = stage / relative_path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(cached_file, destination)
                source_files.append(
                    {
                        "repository_path": repository_file,
                        "local_path": relative_path.as_posix(),
                        "size_bytes": destination.stat().st_size,
                        "sha256": _sha256_file(destination),
                    }
                )

        manifest = {
            "dataset": HUMAID_REPOSITORY,
            "repository_url": HUMAID_REPOSITORY_URL,
            "official_project_page": HUMAID_OFFICIAL_PAGE,
            "revision": revision.lower(),
            "acquired_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "events": list(selected_events),
            "splits": list(selected_splits),
            "license_review_confirmed_by_operator": True,
            "license_warning": HUMAID_LICENSE_WARNING,
            "source_files": source_files,
        }
        (stage / "acquisition_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing HumAID bundle: {target}")
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)

    LOGGER.info("HumAID source files saved without transformation to %s", target)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    """Acquire selected HumAID event JSON files after license review."""
    parser = argparse.ArgumentParser(
        description="Acquire original HumAID event JSON files into a new data/raw bundle."
    )
    parser.add_argument(
        "--event",
        action="append",
        choices=HUMAID_EVENTS,
        help="Event subset to acquire; repeat to select multiple. Defaults to all 19 events.",
    )
    parser.add_argument(
        "--split",
        action="append",
        choices=HUMAID_SPLITS,
        help="Split to acquire; repeat to select multiple. Defaults to train, dev, and test.",
    )
    parser.add_argument("--revision", default=HUMAID_REVISION, help="Full 40-character commit SHA.")
    parser.add_argument(
        "--confirm-license-review",
        action="store_true",
        help="Confirm that current dataset license, source terms, and platform rules were reviewed.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        bundle = acquire_humaid(
            args.event,
            args.split,
            revision=args.revision,
            license_review_confirmed=args.confirm_license_review,
        )
    except (DatasetAcquisitionError, FileExistsError, OSError, ValueError) as error:
        LOGGER.error("HumAID acquisition failed: %s", error)
        return 2

    LOGGER.info("Acquisition complete: %s", bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
