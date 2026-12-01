"""Track A: exploratory all-corpus similarity and clustering."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    silhouette_score,
)
from sklearn.preprocessing import normalize


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)
DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
SEED = 42
CLUSTER_COUNTS = (3, 5, 8, 12)


def purity_score(labels: np.ndarray, truth: np.ndarray) -> float:
    total = 0
    for cluster in np.unique(labels):
        total += int(np.max(np.bincount(truth[labels == cluster], minlength=int(truth.max()) + 1)))
    return total / len(labels)


def encoded_truth(series: pd.Series) -> np.ndarray:
    return pd.Categorical(series.fillna("").astype(str)).codes


def jaccard_distance(binary_matrix) -> np.ndarray:
    binary = binary_matrix.astype(bool).toarray()
    intersections = binary @ binary.T
    sizes = binary.sum(axis=1)
    unions = sizes[:, None] + sizes[None, :] - intersections
    distances = np.ones(unions.shape, dtype=np.float64)
    np.divide(
        intersections,
        unions,
        out=np.zeros_like(distances),
        where=unions != 0,
    )
    distances = 1.0 - np.divide(
        intersections,
        unions,
        out=np.zeros_like(distances),
        where=unions != 0,
    )
    np.fill_diagonal(distances, 0.0)
    return distances


def representation_matrix(text: list[str], representation: str):
    if representation == "word_tf_idf":
        matrix = TfidfVectorizer(
            analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=2
        ).fit_transform(text)
        dense = normalize(matrix).toarray()
        return dense, "cosine"
    if representation == "char_tf_idf":
        matrix = TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), sublinear_tf=True, min_df=2
        ).fit_transform(text)
        dense = normalize(matrix).toarray()
        return dense, "cosine"
    if representation == "char_binary_3_5":
        matrix = TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), binary=True, use_idf=False, min_df=2
        ).fit_transform(text)
        return matrix.astype(bool), "jaccard"
    raise ValueError(f"Unknown representation: {representation}")


def euclidean_svd(dense: np.ndarray, dimensions: int = 100) -> np.ndarray:
    components = min(dimensions, dense.shape[1], dense.shape[0] - 1)
    return TruncatedSVD(n_components=components, random_state=SEED).fit_transform(dense)


def cluster_once(
    matrix,
    metric: str,
    k: int,
) -> tuple[np.ndarray, np.ndarray | None]:
    if metric == "jaccard":
        distance = jaccard_distance(matrix)
        labels = AgglomerativeClustering(
            n_clusters=k, metric="precomputed", linkage="average"
        ).fit_predict(distance)
        return labels, distance

    if metric == "euclidean":
        features = euclidean_svd(matrix)
        labels = KMeans(n_clusters=k, random_state=SEED, n_init=20).fit_predict(features)
        return labels, features

    features = np.asarray(matrix)
    labels = KMeans(n_clusters=k, random_state=SEED, n_init=20).fit_predict(features)
    return labels, features


def diagnostic_metrics(
    labels: np.ndarray,
    features,
    truth_frame: pd.DataFrame,
) -> dict[str, object]:
    unique = np.unique(labels)
    if len(unique) < 2 or len(unique) >= len(labels):
        return {}
    if features is None:
        return {}

    if features.shape[1] if hasattr(features, "shape") and len(features.shape) > 1 else 0:
        if features.shape[0] == features.shape[1]:
            result = {
                "silhouette": silhouette_score(features, labels, metric="precomputed"),
                "calinski_harabasz": None,
                "davies_bouldin": None,
            }
        else:
            result = {
                "silhouette": silhouette_score(features, labels),
                "calinski_harabasz": calinski_harabasz_score(features, labels),
                "davies_bouldin": davies_bouldin_score(features, labels),
            }
    else:
        result = {}

    for column in (
        "Source file",
        "leakage_group_id",
        "Human reviewer label",
        "Human hazard category",
    ):
        truth = encoded_truth(truth_frame[column])
        result[f"NMI_{column}"] = normalized_mutual_info_score(truth, labels)
        result[f"ARI_{column}"] = adjusted_rand_score(truth, labels)
        result[f"purity_{column}"] = purity_score(labels, truth)
    return result


def run_track_a(input_path: Path = DEFAULT_INPUT) -> dict[str, object]:
    dataframe = pd.read_csv(input_path)
    if len(dataframe) != 807:
        raise ValueError(f"Expected 807 records, found {len(dataframe)}")
    text = dataframe["Original tweet text"].fillna("").astype(str).tolist()
    sensitivities = {
        "full_807": dataframe,
        "excluding_usgs_automated_alert": dataframe[
            dataframe["template_family"] != "usgs_automated_alert"
        ],
        "excluding_chile_archive": dataframe[
            dataframe["Source file"] != "earthquake-chile-2013.ndjson"
        ],
    }

    all_results: dict[str, object] = {}
    for sensitivity, sensitivity_frame in sensitivities.items():
        sensitivity_text = (
            sensitivity_frame["Original tweet text"].fillna("").astype(str).tolist()
        )
        runs: list[dict[str, object]] = []
        for representation in ("word_tf_idf", "char_tf_idf", "char_binary_3_5"):
            matrix, representation_metric = representation_matrix(
                sensitivity_text, representation
            )
            metric_options = (
                ("cosine", matrix)
                if representation_metric == "cosine"
                else ("jaccard", matrix)
            )
            metric_name, metric_matrix = metric_options
            if metric_name == "cosine":
                run_matrices = (
                    ("cosine", metric_matrix),
                    ("euclidean_l2_svd", metric_matrix),
                )
            else:
                run_matrices = (("jaccard", metric_matrix),)

            for metric_name, metric_matrix in run_matrices:
                cluster_metric = (
                    "euclidean" if metric_name == "euclidean_l2_svd" else metric_name
                )
                for k in CLUSTER_COUNTS:
                    labels, features = cluster_once(metric_matrix, cluster_metric, k)
                    metrics = diagnostic_metrics(labels, features, sensitivity_frame.reset_index(drop=True))
                    runs.append(
                        {
                            "representation": representation,
                            "similarity_metric": metric_name,
                            "k": k,
                            "cluster_sizes": {
                                str(cluster): int(count)
                                for cluster, count in zip(*np.unique(labels, return_counts=True))
                            },
                            **metrics,
                        }
                    )
        all_results[sensitivity] = {
            "row_count": len(sensitivity_frame),
            "runs": runs,
        }

    return {
        "track": "A",
        "status": "exploratory_no_held_out_generalization",
        "seed": SEED,
        "cluster_counts": list(CLUSTER_COUNTS),
        "sensitivity": all_results,
        "label_features_used": [],
        "prohibited_features": [
            "Human reviewer label",
            "Human hazard category",
            "Event-context label",
            "Source file",
        ],
    }


def render_markdown(summary: dict[str, object]) -> str:
    lines = [
        "# Track A — Exploratory all-corpus clustering",
        "",
        "**Scope:** Exploratory only. This track does not claim held-out generalization.",
        "Human labels and source provenance are used only for post-hoc diagnostics.",
        "",
    ]
    for sensitivity, values in summary["sensitivity"].items():
        lines.extend(
            [
                f"## {sensitivity}",
                "",
                f"- Rows: **{values['row_count']}**",
                "",
                "| Representation | Metric | k | silhouette | CH | DB | NMI source | ARI source | purity source |",
                "|---|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for run in values["runs"]:
            def fmt(name: str) -> str:
                value = run.get(name)
                return "n/a" if value is None else f"{float(value):.4f}"

            lines.append(
                f"| {run['representation']} | {run['similarity_metric']} | {run['k']} "
                f"| {fmt('silhouette')} | {fmt('calinski_harabasz')} "
                f"| {fmt('davies_bouldin')} | {fmt('NMI_Source file')} "
                f"| {fmt('ARI_Source file')} | {fmt('purity_Source file')} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Track A exploratory clustering.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    args = parser.parse_args(list(argv) if argv is not None else None)
    summary = run_track_a(args.input)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "track_a_clustering_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.report_dir / "track_a_clustering_summary.md").write_text(
        render_markdown(summary), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
