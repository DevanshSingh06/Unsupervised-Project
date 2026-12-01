"""CrisisLex v1.0 source metadata and non-destructive archive acquisition."""

import argparse
import hashlib
import json
import logging
import shutil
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
CRISISLEX_REPOSITORY = "sajao/CrisisLex"
CRISISLEX_REPOSITORY_URL = "https://github.com/sajao/CrisisLex"
CRISISLEX_OFFICIAL_PAGE = "https://crisislex.org/data-collections.html"
CRISISLEX_REVISION = "d67cddd51131dbb28842209014f67cffe359ff42"
CRISISLEX_LICENSE = "MIT (repository license; scope for tweet text is not specified separately)"
CRISISLEX_COLLECTIONS = {
    "CrisisLexT26": {
        "archive": "CrisisLexT26-v1.0.zip",
        "events": (
            "2012_Philipinnes_floods",
            "2012_Typhoon_Pablo",
            "2013_Queensland_floods",
            "2013_Alberta_floods",
            "2013_Manila_floods",
            "2013_Typhoon_Yolanda",
        ),
    },
    "CrisisLexT6": {
        "archive": "CrisisLexT6-v1.0.zip",
        "events": (
            "2012_Sandy_Hurricane",
            "2013_Alberta_Floods",
            "2013_Queensland_Floods",
        ),
    },
}
ARCHIVE_URLS = {
    collection: (
        f"https://github.com/{CRISISLEX_REPOSITORY}/raw/{CRISISLEX_REVISION}/"
        f"releases/{details['archive']}"
    )
    for collection, details in CRISISLEX_COLLECTIONS.items()
}
PERMISSION_NOTICE = (
    "The repository MIT LICENSE describes the Software but does not state a "
    "separate license for tweet text or resolve platform terms. Operator "
    "confirmation of non-commercial academic permission is recorded; obtain "
    "and retain the applicable publisher/platform terms before redistribution."
)


class CrisisLexAcquisitionError(RuntimeError):
    """Raised when an official CrisisLex archive cannot be acquired safely."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_archive(collection: str, revision: str, destination: Path) -> None:
    """Download a release archive from the pinned official repository revision."""
    if revision != CRISISLEX_REVISION:
        raise ValueError(f"Only the verified CrisisLex revision is supported: {CRISISLEX_REVISION}")
    url = ARCHIVE_URLS[collection]
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Ocean-Hazard-Similarity-Analysis/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with destination.open("wb") as target:
                shutil.copyfileobj(response, target)
    except (urllib.error.URLError, OSError, TimeoutError) as error:
        raise CrisisLexAcquisitionError(
            f"Could not download {collection} from {url}: {error}"
        ) from error


def _safe_extract_selected(
    archive_path: Path,
    destination: Path,
    collection: str,
) -> list[dict[str, str | int]]:
    """Extract selected event files and the collection README without rewriting bytes."""
    selected_events = set(CRISISLEX_COLLECTIONS[collection]["events"])
    extracted: list[dict[str, str | int]] = []
    prefix = f"{collection}/"
    try:
        archive = zipfile.ZipFile(archive_path)
    except (OSError, zipfile.BadZipFile) as error:
        raise CrisisLexAcquisitionError(f"Invalid {collection} ZIP archive: {error}") from error

    with archive:
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if path.is_absolute() or ".." in path.parts:
                raise CrisisLexAcquisitionError(
                    f"Unsafe path in {collection} archive: {member.filename}"
                )
            if member.is_dir() or not member.filename.startswith(prefix):
                continue
            relative = path.relative_to(PurePosixPath(collection))
            if len(relative.parts) == 1 and relative.name == "README.md":
                pass
            elif relative.parts[0] not in selected_events:
                continue

            target = destination.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            extracted.append(
                {
                    "archive_member": member.filename,
                    "local_path": relative.as_posix(),
                    "size_bytes": target.stat().st_size,
                    "sha256": _sha256_file(target),
                }
            )
    if not extracted:
        raise CrisisLexAcquisitionError(
            f"No selected event files found in {collection} archive."
        )
    return extracted


def acquire_crisislex(
    raw_dir: Path = RAW_DATA_DIR,
    license_review_confirmed: bool = False,
    downloader: Callable[[str, str, Path], None] | None = None,
    permission_notes: str = "",
) -> Path:
    """Acquire official T26/T6 v1.0 archives unchanged into a new raw directory.

    The full ZIPs are preserved byte-for-byte; only the selected event files
    and collection READMEs are copied out for inspection. Existing data is not
    overwritten, and a partial acquisition is never published.
    """
    if not license_review_confirmed:
        raise ValueError(
            "Confirm that non-commercial academic use and applicable platform "
            "terms have been reviewed before acquiring CrisisLex."
        )
    if not permission_notes.strip():
        raise ValueError(
            "Record the source of the non-commercial academic permission confirmation."
        )

    target_parent = raw_dir / "crisislex"
    target = target_parent / f"release-v1.0-rev-{CRISISLEX_REVISION[:12]}"
    target_parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing CrisisLex data: {target}")
    stage = Path(tempfile.mkdtemp(prefix=".crisislex-staging-", dir=target_parent))
    download = downloader or _download_archive
    archive_records: list[dict[str, object]] = []
    extracted_records: list[dict[str, object]] = []
    try:
        for collection, details in CRISISLEX_COLLECTIONS.items():
            archive_name = str(details["archive"])
            archive_path = stage / archive_name
            download(collection, CRISISLEX_REVISION, archive_path)
            if not archive_path.is_file():
                raise CrisisLexAcquisitionError(
                    f"Downloader did not create an archive for {collection}."
                )
            archive_records.append(
                {
                    "collection": collection,
                    "filename": archive_name,
                    "source_url": ARCHIVE_URLS[collection],
                    "size_bytes": archive_path.stat().st_size,
                    "sha256": _sha256_file(archive_path),
                }
            )
            extracted_root = stage / "extracted" / collection
            files = _safe_extract_selected(archive_path, extracted_root, collection)
            extracted_records.extend(
                {"collection": collection, **record} for record in files
            )

        manifest = {
            "dataset": "CrisisLexT26 and CrisisLexT6",
            "repository": CRISISLEX_REPOSITORY,
            "repository_url": CRISISLEX_REPOSITORY_URL,
            "official_collections_page": CRISISLEX_OFFICIAL_PAGE,
            "repository_revision": CRISISLEX_REVISION,
            "dataset_release": "v1.0",
            "acquired_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "collections": {
                name: list(details["events"])
                for name, details in CRISISLEX_COLLECTIONS.items()
            },
            "license_as_published": CRISISLEX_LICENSE,
            "license_and_terms_notice": PERMISSION_NOTICE,
            "license_review_confirmed_by_operator": True,
            "permission_confirmation_notes": permission_notes.strip(),
            "archives": archive_records,
            "extracted_selected_files": extracted_records,
            "preservation": (
                "Original ZIP archives are retained unchanged. Extracted event files "
                "are byte-identical to their archive members."
            ),
        }
        (stage / "acquisition_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing CrisisLex data: {target}")
        try:
            stage.rename(target)
        except PermissionError:
            # Windows scanners may briefly hold downloaded archives during rename.
            try:
                shutil.copytree(stage, target)
            except OSError:
                if target.exists():
                    shutil.rmtree(target)
                raise
    finally:
        if stage.exists():
            shutil.rmtree(stage)

    LOGGER.info("CrisisLex archives saved unchanged to %s", target)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    """Acquire official CrisisLex archives after explicit permission review."""
    parser = argparse.ArgumentParser(
        description="Acquire the official CrisisLexT26/T6 v1.0 release archives."
    )
    parser.add_argument(
        "--confirm-academic-permission",
        action="store_true",
        help="Confirm non-commercial academic permission and platform terms were reviewed.",
    )
    parser.add_argument(
        "--permission-notes",
        required=True,
        help="Record the source of the academic-use permission confirmation.",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        output = acquire_crisislex(
            license_review_confirmed=args.confirm_academic_permission,
            permission_notes=args.permission_notes,
        )
    except (CrisisLexAcquisitionError, FileExistsError, OSError, ValueError) as error:
        LOGGER.error("CrisisLex acquisition failed: %s", error)
        return 2
    LOGGER.info("Acquisition complete: %s", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
