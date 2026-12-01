"""Track B: leakage-controlled grouped relevance evaluation."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)
DEFAULT_TRAIN = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_train.csv"
)
DEFAULT_VALIDATION = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_validation.csv"
)
DEFAULT_TEST = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_test.csv"
)
DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
SEED = 42


def text_pipeline(model_name: str) -> Pipeline:
    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    min_df=2,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                    min_df=2,
                ),
            ),
        ]
    )
    if model_name == "logistic_regression":
        classifier = LogisticRegression(
            random_state=SEED,
            max_iter=2000,
            class_weight="balanced",
        )
    elif model_name == "linear_svc":
        classifier = LinearSVC(random_state=SEED, class_weight="balanced")
    else:
        raise ValueError(f"Unknown model: {model_name}")
    return Pipeline([("tfidf", features), ("classifier", classifier)])


def binary_target(series: pd.Series) -> np.ndarray:
    return (series.astype(str).str.strip() == "Confirmed ocean/coastal hazard").astype(int).to_numpy()


def multiclass_target(series: pd.Series) -> np.ndarray:
    return pd.Categorical(series.fillna("").astype(str).str.strip()).codes


def class_counts(values: Iterable[object]) -> dict[str, int]:
    return dict(sorted(Counter(str(value) for value in values).items()))


def model_scores(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(
            f1_score(y_true, y_pred, average="macro", zero_division=0)
        ),
    }


def run_groupkfold(
    dataframe: pd.DataFrame,
    target_mode: str = "binary",
) -> dict[str, object]:
    texts = dataframe["Original tweet text"].fillna("").astype(str).to_numpy()
    groups = dataframe["leakage_group_id"].fillna("").astype(str).to_numpy()
    if target_mode == "binary":
        targets = binary_target(dataframe["Human reviewer label"])
    else:
        targets = multiclass_target(dataframe["Human reviewer label"])

    unique_groups = np.unique(groups)
    n_splits = min(5, len(unique_groups))
    if n_splits < 2:
        raise ValueError("At least two leakage groups are required")

    folds: list[dict[str, object]] = []
    model_results: dict[str, list[dict[str, object]]] = {
        "logistic_regression": [],
        "linear_svc": [],
    }
    split = GroupKFold(n_splits=n_splits)
    for fold_number, (train_indices, val_indices) in enumerate(
        split.split(texts, targets, groups), start=1
    ):
        train_groups = set(groups[train_indices].tolist())
        val_groups = set(groups[val_indices].tolist())
        if train_groups & val_groups:
            raise AssertionError("Track B train/validation leakage detected")

        fold_record = {
            "fold": fold_number,
            "train_group_ids": sorted(train_groups),
            "validation_group_ids": sorted(val_groups),
            "train_sample_count": int(len(train_indices)),
            "validation_sample_count": int(len(val_indices)),
            "train_class_counts": class_counts(
                dataframe.iloc[train_indices]["Human reviewer label"].tolist()
            ),
            "validation_class_counts": class_counts(
                dataframe.iloc[val_indices]["Human reviewer label"].tolist()
            ),
            "disjoint": True,
        }
        for model_name in model_results:
            model = text_pipeline(model_name)
            model.fit(texts[train_indices], targets[train_indices])
            predictions = model.predict(texts[val_indices])
            scores = model_scores(targets[val_indices], predictions)
            fold_record[f"{model_name}_scores"] = scores
            model_results[model_name].append(
                {"fold": fold_number, **scores}
            )
        folds.append(fold_record)

    averaged: dict[str, dict[str, float]] = {}
    for model_name, records in model_results.items():
        averaged[model_name] = {
            metric: float(
                np.mean([record[metric] for record in records])
            )
            for metric in ("accuracy", "macro_f1")
        }
    return {
        "target_mode": target_mode,
        "n_splits": n_splits,
        "group_count": int(len(unique_groups)),
        "folds": folds,
        "mean_scores": averaged,
    }


def in_distribution_reference(
    train_path: Path,
    validation_path: Path,
    test_path: Path,
) -> dict[str, object]:
    train = pd.read_csv(train_path)
    validation = pd.read_csv(validation_path)
    test = pd.read_csv(test_path)
    reference: dict[str, object] = {
        "benchmark": "In-Distribution Reference Benchmark",
        "caveat": (
            "565/121/121 are row-stratified reference splits and are NOT "
            "event- or group-isolated generalization splits."
        ),
        "split_sizes": {
            "train": len(train),
            "validation": len(validation),
            "test": len(test),
        },
        "models": {},
    }

    train_text = train["Original tweet text"].fillna("").astype(str).to_numpy()
    train_target = binary_target(train["Human reviewer label"])
    validation_text = validation["Original tweet text"].fillna("").astype(str).to_numpy()
    validation_target = binary_target(validation["Human reviewer label"])
    test_text = test["Original tweet text"].fillna("").astype(str).to_numpy()
    test_target = binary_target(test["Human reviewer label"])

    for model_name in ("logistic_regression", "linear_svc"):
        model = text_pipeline(model_name)
        model.fit(train_text, train_target)
        validation_predictions = model.predict(validation_text)
        test_predictions = model.predict(test_text)
        reference["models"][model_name] = {
            "validation": model_scores(validation_target, validation_predictions),
            "test": model_scores(test_target, test_predictions),
            "validation_class_counts": class_counts(
                validation["Human reviewer label"].tolist()
            ),
            "test_class_counts": class_counts(test["Human reviewer label"].tolist()),
        }
    return reference


def leave_one_major_group_out(
    dataframe: pd.DataFrame,
    group_id: str,
) -> dict[str, object]:
    excluded = dataframe[dataframe["leakage_group_id"] != group_id].copy()
    held_out = dataframe[dataframe["leakage_group_id"] == group_id].copy()
    if held_out.empty:
        raise ValueError(f"Unknown leakage group: {group_id}")

    train_text = excluded["Original tweet text"].fillna("").astype(str).to_numpy()
    train_target = binary_target(excluded["Human reviewer label"])
    held_text = held_out["Original tweet text"].fillna("").astype(str).to_numpy()
    held_target = binary_target(held_out["Human reviewer label"])

    models: dict[str, dict[str, float]] = {}
    for model_name in ("logistic_regression", "linear_svc"):
        model = text_pipeline(model_name)
        model.fit(train_text, train_target)
        predictions = model.predict(held_text)
        models[model_name] = model_scores(held_target, predictions)
    return {
        "held_out_group": group_id,
        "train_row_count": len(excluded),
        "held_out_row_count": len(held_out),
        "held_out_class_counts": class_counts(
            held_out["Human reviewer label"].tolist()
        ),
        "models": models,
    }


def run_track_b(
    input_path: Path = DEFAULT_INPUT,
    train_path: Path = DEFAULT_TRAIN,
    validation_path: Path = DEFAULT_VALIDATION,
    test_path: Path = DEFAULT_TEST,
) -> dict[str, object]:
    dataframe = pd.read_csv(input_path)
    if len(dataframe) != 807:
        raise ValueError(f"Expected 807 records, found {len(dataframe)}")
    return {
        "track": "B",
        "seed": SEED,
        "group_isolated_groupkfold": run_groupkfold(dataframe, "binary"),
        "multiclass_groupkfold": run_groupkfold(dataframe, "multiclass"),
        "leave_one_major_group_out": [
            leave_one_major_group_out(dataframe, "earthquake-chile-2013"),
            leave_one_major_group_out(dataframe, "usgs_automated_alert"),
        ],
        "in_distribution_reference": in_distribution_reference(
            train_path, validation_path, test_path
        ),
    }


def render_markdown(summary: dict[str, object]) -> str:
    binary = summary["group_isolated_groupkfold"]
    reference = summary["in_distribution_reference"]
    lines = [
        "# Track B — Leakage-controlled generalization",
        "",
        "## Binary grouped cross-validation",
        "",
        f"- Leakage groups: {binary['group_count']}",
        f"- GroupKFold splits: {binary['n_splits']}",
        "",
        "| Fold | Train rows | Validation rows | Train groups | Validation groups | Disjoint |",
        "|---:|---:|---:|---|---|---|",
    ]
    for fold in binary["folds"]:
        lines.append(
            f"| {fold['fold']} | {fold['train_sample_count']} | "
            f"{fold['validation_sample_count']} | "
            f"{', '.join(fold['train_group_ids'])} | "
            f"{', '.join(fold['validation_group_ids'])} | "
            f"{'yes' if fold['disjoint'] else 'NO'} |"
        )
    lines.extend(
        [
            "",
            "## Mean grouped scores",
            "",
        ]
    )
    for model_name, scores in binary["mean_scores"].items():
        lines.append(
            f"- `{model_name}`: accuracy={scores['accuracy']:.4f}, "
            f"macro-F1={scores['macro_f1']:.4f}"
        )
    lines.extend(
        [
            "",
            "## In-distribution reference benchmark",
            "",
            f"**Caveat:** {reference['caveat']}",
            "",
        ]
    )
    for model_name, scores in reference["models"].items():
        lines.append(
            f"- `{model_name}`: validation "
            f"{scores['validation']['accuracy']:.4f}/{scores['validation']['macro_f1']:.4f}; "
            f"test {scores['test']['accuracy']:.4f}/{scores['test']['macro_f1']:.4f}"
        )
    lines.extend(["", "## Leave-one-major-group-out", ""])
    for run in summary["leave_one_major_group_out"]:
        lines.append(f"### {run['held_out_group']}")
        lines.append(
            f"- Train/held-out rows: {run['train_row_count']} / "
            f"{run['held_out_row_count']}"
        )
        for model_name, scores in run["models"].items():
            lines.append(
                f"- `{model_name}`: accuracy={scores['accuracy']:.4f}, "
                f"macro-F1={scores['macro_f1']:.4f}"
            )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The in-distribution benchmark is a leakage-prone reference only. "
            "It must not be reported as event- or group-isolated generalization.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Track B grouped evaluation.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--test", type=Path, default=DEFAULT_TEST)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    args = parser.parse_args(list(argv) if argv is not None else None)
    summary = run_track_b(args.input, args.train, args.validation, args.test)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "track_b_generalization_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.report_dir / "track_b_generalization_summary.md").write_text(
        render_markdown(summary), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
