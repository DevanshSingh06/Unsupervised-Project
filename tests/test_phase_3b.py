"""Regression tests for deterministic leakage metadata and Phase 3B tracks."""

import hashlib
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import GroupKFold

from src.data.leakage_groups import (
    assign_leakage_groups,
    find_cross_group_near_duplicates,
)
from src.models.track_a_clustering import run_track_a
from src.models.track_b_grouped_eval import run_track_b


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLD_STANDARD = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807.csv"
)
GROUPED_GOLD_STANDARD = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)

PROTECTED_HASHES = {
    "pilot_50.csv": "02D0C607B10D366AAD70AD21AB9A15C67351EADDE74200423BEC499A430591B6",
    "calibration_20_blind.csv": "6FFC15D1632D055DF15D4C6764EB05C94098389619F8A74CF4276C6A5E9B8A0B",
    "pilot_50_human_review_finalized.csv": "F0F2C3DFA494085EA42EAE26DC9C01B35BBA6E14C674B9EABD4D6565819C0DCC",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_807_rows_preserved_and_existing_columns_unchanged() -> None:
    original = pd.read_csv(GOLD_STANDARD)
    grouped = pd.read_csv(GROUPED_GOLD_STANDARD)

    assert len(original) == 807
    assert len(grouped) == 807
    assert list(original.columns) == list(grouped.columns[:-2])
    pd.testing.assert_frame_equal(
        original,
        grouped[list(original.columns)],
        check_dtype=False,
    )


def test_protected_pilot_artifacts_are_not_modified() -> None:
    protected_paths = {
        "pilot_50.csv": (
            PROJECT_ROOT
            / "data"
            / "processed"
            / "manual_review"
            / "pilot_50.csv"
        ),
        "calibration_20_blind.csv": (
            PROJECT_ROOT
            / "data"
            / "processed"
            / "manual_review"
            / "calibration_20_blind.csv"
        ),
        "pilot_50_human_review_finalized.csv": (
            PROJECT_ROOT
            / "outputs"
            / "reports"
            / "pilot_50_human_review_finalized.csv"
        ),
    }
    for name, path in protected_paths.items():
        assert path.exists(), name
        assert _sha256(path) == PROTECTED_HASHES[name], name


def test_usgs_assignment_and_no_external_cross_group_near_duplicates() -> None:
    dataframe = pd.read_csv(GROUPED_GOLD_STANDARD)
    deterministic = assign_leakage_groups(
        pd.read_csv(GOLD_STANDARD)
    )
    pd.testing.assert_frame_equal(
        deterministic,
        dataframe,
        check_dtype=False,
    )

    usgs = dataframe["template_family"] == "usgs_automated_alert"
    assert int(usgs.sum()) == 52
    assert set(dataframe.loc[usgs, "leakage_group_id"]) == {
        "usgs_automated_alert"
    }
    assert find_cross_group_near_duplicates(dataframe) == []


def test_track_a_is_deterministic() -> None:
    first = run_track_a(GROUPED_GOLD_STANDARD)
    second = run_track_a(GROUPED_GOLD_STANDARD)
    assert first == second
    assert first["status"] == "exploratory_no_held_out_generalization"
    assert first["label_features_used"] == []


def test_track_b_fold_disjointness_and_determinism() -> None:
    dataframe = pd.read_csv(GROUPED_GOLD_STANDARD)
    texts = dataframe["Original tweet text"].fillna("").astype(str).to_numpy()
    targets = (
        dataframe["Human reviewer label"].astype(str).str.strip()
        == "Confirmed ocean/coastal hazard"
    ).astype(int).to_numpy()
    groups = dataframe["leakage_group_id"].astype(str).to_numpy()

    split = GroupKFold(n_splits=5)
    for train_indices, val_indices in split.split(texts, targets, groups):
        train_groups = set(groups[train_indices])
        val_groups = set(groups[val_indices])
        assert train_groups.isdisjoint(val_groups)

    first = run_track_b(GROUPED_GOLD_STANDARD)
    second = run_track_b(GROUPED_GOLD_STANDARD)
    assert first == second
    for fold in first["group_isolated_groupkfold"]["folds"]:
        assert set(fold["train_group_ids"]).isdisjoint(
            set(fold["validation_group_ids"])
        )
