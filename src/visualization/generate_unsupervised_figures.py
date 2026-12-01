"""Generate local presentation figures from the finalized corpus and saved reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)
TRACK_A_PATH = PROJECT_ROOT / "outputs" / "reports" / "track_a_clustering_summary.json"
TRACK_B_PATH = (
    PROJECT_ROOT / "outputs" / "reports" / "track_b_generalization_summary.json"
)
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "figures"
SEED = 42

NAVY = "#0F172A"
SLATE = "#1E293B"
BLUE = "#38BDF8"
SILVER = "#94A3B8"
AMBER = "#F59E0B"
WHITE = "#F8FAFC"
MUTED = "#CBD5E1"
K_COLORS = [SILVER, BLUE, AMBER, "#E2E8F0"]
METRIC_KEYS = ("cosine", "euclidean_l2_svd", "jaccard")
METRIC_LABELS = ("Cosine", "Euclidean L2-SVD", "Jaccard")
K_VALUES = (3, 5, 8, 12)


def _read_inputs() -> tuple[pd.DataFrame, dict[str, Any], dict[str, Any]]:
    for path in (DATA_PATH, TRACK_A_PATH, TRACK_B_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Required presentation input is missing: {path}")
    dataframe = pd.read_csv(DATA_PATH)
    if len(dataframe) != 807:
        raise ValueError(f"Expected 807 corpus records, found {len(dataframe)}")
    track_a = json.loads(TRACK_A_PATH.read_text(encoding="utf-8"))
    track_b = json.loads(TRACK_B_PATH.read_text(encoding="utf-8"))
    return dataframe, track_a, track_b


def _theme(axes: list[plt.Axes], figure: plt.Figure, title: str) -> None:
    figure.patch.set_facecolor(NAVY)
    for axis in axes:
        axis.set_facecolor(SLATE)
        axis.tick_params(colors=MUTED, labelsize=9)
        axis.xaxis.label.set_color(MUTED)
        axis.yaxis.label.set_color(MUTED)
        axis.title.set_color(WHITE)
        axis.grid(axis="x", color="#475569", alpha=0.34, linewidth=0.7)
        axis.set_axisbelow(True)
        for spine in axis.spines.values():
            spine.set_color("#475569")
    figure.suptitle(title, color=WHITE, fontsize=18, fontweight="bold")


def _save(figure: plt.Figure, filename: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    figure.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        facecolor=figure.get_facecolor(),
        bbox_inches="tight",
    )
    plt.close(figure)


def _figure_corpus_skew(dataframe: pd.DataFrame) -> None:
    counts = dataframe["leakage_group_id"].value_counts()
    display = counts.head(9).to_dict()
    display["usgs_automated_alert"] = int(
        (dataframe["leakage_group_id"] == "usgs_automated_alert").sum()
    )
    ordered = sorted(display.items(), key=lambda item: item[1])
    labels = [
        "USGS automated alerts (isolated)"
        if name == "usgs_automated_alert"
        else name
        for name, _ in ordered
    ]
    values = [count for _, count in ordered]
    colors = [
        AMBER
        if name == "usgs_automated_alert"
        else BLUE
        if name == "earthquake-chile-2013"
        else SILVER
        for name, _ in ordered
    ]

    figure, axis = plt.subplots(figsize=(13, 7))
    figure.subplots_adjust(left=0.25, right=0.97, top=0.86, bottom=0.18)
    _theme([axis], figure, "Corpus skew and template-family isolation")
    bars = axis.barh(labels, values, color=colors, height=0.68)
    axis.set_xlabel("Reports")
    axis.set_ylabel("Leakage/provenance group")
    axis.grid(axis="y", visible=False)
    axis.set_xlim(0, max(values) * 1.18)
    for bar, value in zip(bars, values):
        axis.text(
            value + max(values) * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{value:,} ({value / len(dataframe):.1%})",
            va="center",
            color=WHITE,
            fontsize=9,
        )
    figure.text(
        0.99,
        0.035,
        "Chile archive: 468 / 807 (58.0%)     •     USGS family isolated: 52",
        ha="right",
        color=MUTED,
        fontsize=10,
    )
    _save(figure, "01_corpus_skew_and_templates.png")


def _select_track_a_run(
    track_a: dict[str, Any], representation: str, metric: str, k: int
) -> dict[str, Any]:
    runs = track_a["sensitivity"]["full_807"]["runs"]
    for run in runs:
        if (
            run["representation"] == representation
            and run["similarity_metric"] == metric
            and int(run["k"]) == k
        ):
            return run
    raise ValueError(
        f"Track A report has no run for {representation}, {metric}, k={k}"
    )


def _figure_metric_comparison(track_a: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    fig.subplots_adjust(left=0.08, right=0.99, top=0.85, bottom=0.20, wspace=0.12)
    _theme(list(axes), fig, "Track A metric comparison across cluster counts")
    positions = np.arange(len(METRIC_KEYS))
    width = 0.18
    values: dict[str, dict[str, list[float]]] = {
        "silhouette": {},
        "nmi": {},
    }

    for metric, representation in zip(
        METRIC_KEYS,
        ("char_tf_idf", "char_tf_idf", "char_binary_3_5"),
    ):
        for score_name, output_key in (
            ("silhouette", "silhouette"),
            ("NMI_leakage_group_id", "nmi"),
        ):
            values[output_key][metric] = [
                float(
                    _select_track_a_run(track_a, representation, metric, k)[
                        score_name
                    ]
                )
                for k in K_VALUES
            ]

    for panel_index, (key, title, ylabel) in enumerate(
        (
            ("silhouette", "Reported silhouette score", "Silhouette"),
            ("nmi", "Post-hoc NMI with leakage group", "NMI"),
        )
    ):
        axis = axes[panel_index]
        for k_index, k in enumerate(K_VALUES):
            scores = [values[key][metric][k_index] for metric in METRIC_KEYS]
            axis.bar(
                positions + (k_index - 1.5) * width,
                scores,
                width,
                label=f"k={k}",
                color=K_COLORS[k_index],
            )
        axis.set_xticks(positions, METRIC_LABELS)
        axis.set_ylabel(ylabel)
        axis.set_title(title, fontsize=12, pad=12)
        axis.set_ylim(
            bottom=min(0, min(min(v) for v in values[key].values()) - 0.01)
        )
        axis.legend(frameon=False, labelcolor=MUTED, ncol=2, loc="upper left")
        axis.grid(axis="y", visible=False)
    fig.text(
        0.5,
        0.035,
        "Character n-grams shown for cosine/Euclidean; binary character n-grams for Jaccard. "
        "NMI is post-hoc. Cosine silhouette uses Euclidean distance; Jaccard report values are invalid (boolean intersections).",
        ha="center",
        color=MUTED,
        fontsize=9,
    )
    _save(fig, "02_track_a_metric_comparison.png")


def _figure_cluster_projection(dataframe: pd.DataFrame) -> None:
    texts = dataframe["Original tweet text"].fillna("").astype(str).tolist()
    word_matrix = TfidfVectorizer(
        analyzer="word",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
    ).fit_transform(texts)
    normalized = normalize(word_matrix)
    components = min(100, normalized.shape[1], normalized.shape[0] - 1)
    projection_model = TruncatedSVD(n_components=components, random_state=SEED)
    coordinates = projection_model.fit_transform(normalized)
    cluster_labels = KMeans(
        n_clusters=12,
        random_state=SEED,
        n_init=20,
    ).fit_predict(coordinates)

    fig, axes = plt.subplots(1, 2, figsize=(16, 8), constrained_layout=True)
    _theme(list(axes), fig, "Two-dimensional view of all 807 reports")
    cluster_colors = [
        BLUE,
        SILVER,
        AMBER,
        "#7DD3FC",
        "#64748B",
        "#FCD34D",
        "#CBD5E1",
        "#0284C7",
        "#D97706",
        "#A5F3FC",
        "#E2E8F0",
        "#B45309",
    ]
    for cluster in sorted(np.unique(cluster_labels)):
        mask = cluster_labels == cluster
        axes[0].scatter(
            coordinates[mask, 0],
            coordinates[mask, 1],
            s=15,
            alpha=0.72,
            color=cluster_colors[int(cluster)],
            label=f"Cluster {cluster + 1}",
            linewidths=0,
        )
    axes[0].set_title("Word TF-IDF · Euclidean L2-SVD · k=12", color=WHITE)
    axes[0].set_xlabel("SVD component 1")
    axes[0].set_ylabel("SVD component 2")
    axes[0].legend(
        frameon=False,
        labelcolor=MUTED,
        ncol=3,
        fontsize=7,
        loc="upper left",
        bbox_to_anchor=(0, -0.14),
    )

    family_colors = {
        "standard_report": SILVER,
        "costa_rica_2012_warning_news": BLUE,
        "usgs_automated_alert": AMBER,
    }
    families = dataframe["template_family"].astype(str).to_numpy()
    for family, color in family_colors.items():
        mask = families == family
        axes[1].scatter(
            coordinates[mask, 0],
            coordinates[mask, 1],
            s=17,
            alpha=0.78,
            color=color,
            label=family.replace("_", " "),
            linewidths=0,
        )
    axes[1].set_title("Template family", color=WHITE)
    axes[1].set_xlabel("SVD component 1")
    axes[1].set_ylabel("SVD component 2")
    axes[1].legend(frameon=False, labelcolor=MUTED, fontsize=8, loc="best")
    fig.text(
        0.5,
        -0.02,
        "SVD projection is descriptive; the reported top configuration silhouette is 0.0776.",
        ha="center",
        color=MUTED,
        fontsize=9,
    )
    _save(fig, "03_cluster_projection_2d.png")


def _best_silhouette(track_a: dict[str, Any], sensitivity: str) -> dict[str, Any]:
    runs = track_a["sensitivity"][sensitivity]["runs"]
    return max(runs, key=lambda run: float(run.get("silhouette", -1.0)))


def _figure_sensitivity_and_leakage(
    track_a: dict[str, Any], track_b: dict[str, Any]
) -> None:
    sensitivity_names = (
        "full_807",
        "excluding_usgs_automated_alert",
        "excluding_chile_archive",
    )
    sensitivity_labels = ("Full corpus\n807", "No USGS\n755", "No Chile\n339")
    best_runs = [_best_silhouette(track_a, name) for name in sensitivity_names]
    silhouettes = [float(run["silhouette"]) for run in best_runs]

    reference = track_b["in_distribution_reference"]["models"][
        "logistic_regression"
    ]["test"]["macro_f1"]
    grouped = track_b["group_isolated_groupkfold"]["mean_scores"][
        "logistic_regression"
    ]["macro_f1"]

    figure, axes = plt.subplots(1, 2, figsize=(14, 6))
    figure.subplots_adjust(left=0.08, right=0.99, top=0.84, bottom=0.22, wspace=0.16)
    _theme(
        list(axes),
        figure,
        "Sensitivity analysis and row-vs-group evaluation gap",
    )
    left = axes[0]
    bars = left.bar(
        sensitivity_labels,
        silhouettes,
        color=[BLUE, SILVER, AMBER],
        width=0.58,
    )
    left.set_ylabel("Best reported silhouette")
    left.set_title("Track A sensitivity", color=WHITE)
    left.set_ylim(0, max(silhouettes) * 1.28)
    left.grid(axis="y", visible=False)
    for bar, value, run in zip(bars, silhouettes, best_runs):
        left.text(
            bar.get_x() + bar.get_width() / 2,
            value + max(silhouettes) * 0.035,
            f"{value:.4f}\nk={run['k']}",
            ha="center",
            color=WHITE,
            fontsize=9,
        )

    right = axes[1]
    bars = right.bar(
        ("In-distribution\nreference test", "Group-isolated\n5-fold CV"),
        (reference, grouped),
        color=(AMBER, BLUE),
        width=0.56,
    )
    right.set_ylabel("Macro-F1")
    right.set_title("Track B binary relevance · Logistic Regression", color=WHITE)
    right.set_ylim(0, 1.0)
    right.grid(axis="y", visible=False)
    for bar, value in zip(bars, (reference, grouped)):
        right.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.025,
            f"{value:.4f}",
            ha="center",
            color=WHITE,
            fontsize=10,
            fontweight="bold",
        )
    figure.text(
        0.5,
        0.035,
        "Reference splits are row-stratified, NOT event- or group-isolated. "
        "Track A values are exploratory and selected per sensitivity.",
        ha="center",
        color=MUTED,
        fontsize=9,
    )
    _save(figure, "04_sensitivity_and_leakage_impact.png")


def generate_figures() -> list[Path]:
    dataframe, track_a, track_b = _read_inputs()
    _figure_corpus_skew(dataframe)
    _figure_metric_comparison(track_a)
    _figure_cluster_projection(dataframe)
    _figure_sensitivity_and_leakage(track_a, track_b)
    return [
        OUTPUT_DIR / "01_corpus_skew_and_templates.png",
        OUTPUT_DIR / "02_track_a_metric_comparison.png",
        OUTPUT_DIR / "03_cluster_projection_2d.png",
        OUTPUT_DIR / "04_sensitivity_and_leakage_impact.png",
    ]


if __name__ == "__main__":
    for figure_path in generate_figures():
        print(figure_path)
