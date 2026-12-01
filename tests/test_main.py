"""Tests for project initialization."""

import json
from pathlib import Path

import pytest

from main import initialize_project


def test_initialize_project_creates_configured_directories(tmp_path: Path) -> None:
    """Configured relative paths are created under the project root."""
    config_path = tmp_path / "experiment.json"
    config_path.write_text(
        json.dumps({"paths": {"raw_data": "data/raw", "figures": "outputs/figures"}}),
        encoding="utf-8",
    )

    initialize_project(config_path, tmp_path)

    assert (tmp_path / "data" / "raw").is_dir()
    assert (tmp_path / "outputs" / "figures").is_dir()


def test_initialize_project_rejects_missing_paths(tmp_path: Path) -> None:
    """Invalid configuration is reported instead of silently accepted."""
    config_path = tmp_path / "experiment.json"
    config_path.write_text(json.dumps({"project_name": "test"}), encoding="utf-8")

    with pytest.raises(ValueError, match="'paths'"):
        initialize_project(config_path, tmp_path)
