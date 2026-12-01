"""Initialize the Ocean Hazard Similarity Analysis project."""

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Sequence


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parent


def load_experiment_config(config_path: Path) -> dict[str, Any]:
    """Load and validate the basic shape of an experiment JSON file."""
    with config_path.open(encoding="utf-8") as config_file:
        config = json.load(config_file)

    if not isinstance(config, dict):
        raise ValueError("The experiment configuration must be a JSON object.")

    paths = config.get("paths")
    if not isinstance(paths, dict) or not paths:
        raise ValueError("The experiment configuration must define a non-empty 'paths' object.")
    if not all(isinstance(value, str) and value for value in paths.values()):
        raise ValueError("Every configured path must be a non-empty string.")

    return config


def initialize_project(config_path: Path, project_root: Path = PROJECT_ROOT) -> None:
    """Create configured data and output directories without touching their contents."""
    config = load_experiment_config(config_path)
    paths = config["paths"]

    for configured_path in paths.values():
        path = Path(configured_path)
        directory = path if path.is_absolute() else project_root / path
        directory.mkdir(parents=True, exist_ok=True)

    LOGGER.info("Project initialized: %s", config.get("project_name", project_root.name))


def main(argv: Sequence[str] | None = None) -> int:
    """Run project initialization from the command line."""
    parser = argparse.ArgumentParser(description="Initialize the project directories.")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "experiment.json",
        help="Path to the experiment JSON file.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        initialize_project(args.config, PROJECT_ROOT)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        LOGGER.error("Project initialization failed: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
