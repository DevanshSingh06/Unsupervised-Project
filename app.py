"""Interactive local explorer for the ocean-hazard similarity study."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from scipy import sparse
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics import (
    adjusted_rand_score,
    normalized_mutual_info_score,
    pairwise_distances,
    silhouette_score,
)
from sklearn.preprocessing import normalize


st.set_page_config(
    page_title="Ocean Hazard Unsupervised Similarity Analysis",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent
CORPUS_PATH = (
    ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)
TRACK_A_PATH = ROOT / "outputs" / "reports" / "track_a_clustering_summary.json"
TRACK_B_PATH = ROOT / "outputs" / "reports" / "track_b_generalization_summary.json"
FIGURE_DIR = ROOT / "outputs" / "figures"
K_VALUES = (3, 5, 8, 12)

PRESETS = {
    "Official USGS Bot Alert": (
        "USGS earthquake alert: magnitude 4.2 earthquake near the coast. "
        "Tsunami information is being monitored. #earthquake #PrayForJapan"
    ),
    "Chile Tsunami Warning Report": (
        "An official tsunami warning remains in effect for coastal areas after "
        "a major offshore earthquake. Follow local emergency guidance."
    ),
    "Hurricane Storm-Surge Report": (
        "Storm surge is expected along the coast as the hurricane approaches. "
        "Residents should follow local evacuation guidance."
    ),
    'Metaphorical "Tsunami of Homework" Tweet': (
        "I have a tsunami of homework to finish tonight."
    ),
}


@st.cache_data(show_spinner=False)
def load_corpus(path: str) -> pd.DataFrame:
    corpus_path = Path(path)
    if not corpus_path.is_file():
        raise FileNotFoundError(
            f"Local corpus not found: {corpus_path}. "
            "Run the data-finalization workflow before launching this demo."
        )
    dataframe = pd.read_csv(corpus_path)
    required = {
        "Original tweet text",
        "Source file",
        "Human reviewer label",
        "Human hazard category",
        "template_family",
        "leakage_group_id",
    }
    missing = required.difference(dataframe.columns)
    if missing:
        raise ValueError(f"Corpus is missing required columns: {sorted(missing)}")
    if len(dataframe) != 807:
        raise ValueError(f"Expected 807 corpus records, found {len(dataframe)}")
    return dataframe


def _vectorize(texts: tuple[str, ...], representation: str, *, binary: bool = False):
    if binary:
        if representation == "Word TF-IDF":
            vectorizer = CountVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                binary=True,
                min_df=1,
            )
        else:
            vectorizer = CountVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                binary=True,
                min_df=1,
            )
    elif representation == "Word TF-IDF":
        vectorizer = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=2,
        )
    else:
        vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(3, 5),
            sublinear_tf=True,
            min_df=2,
        )
    return vectorizer, vectorizer.fit_transform(texts)


def _jaccard_distance(binary_matrix: sparse.spmatrix) -> np.ndarray:
    integer_matrix = binary_matrix.astype(np.int32)
    intersections = (integer_matrix @ integer_matrix.T).toarray().astype(float)
    sizes = np.asarray(integer_matrix.sum(axis=1)).ravel().astype(float)
    unions = sizes[:, None] + sizes[None, :] - intersections
    similarities = np.divide(
        intersections,
        unions,
        out=np.ones_like(intersections),
        where=unions != 0,
    )
    return 1.0 - similarities


@st.cache_data(show_spinner="Computing clustering and diagnostics...")
def cluster_view(
    texts: tuple[str, ...],
    source_files: tuple[str, ...],
    human_labels: tuple[str, ...],
    categories: tuple[str, ...],
    leakage_groups: tuple[str, ...],
    representation: str,
    similarity_metric: str,
    cluster_count: int,
) -> dict[str, Any]:
    is_jaccard = similarity_metric == "Jaccard"
    vectorizer, matrix = _vectorize(texts, representation, binary=is_jaccard)

    if similarity_metric == "Cosine":
        distance = pairwise_distances(matrix, metric="cosine")
        cluster_labels = AgglomerativeClustering(
            n_clusters=cluster_count,
            metric="precomputed",
            linkage="average",
        ).fit_predict(distance)
        silhouette = silhouette_score(distance, cluster_labels, metric="precomputed")
        projection_input = matrix
    elif similarity_metric == "Euclidean L2-SVD":
        embedding_size = min(100, matrix.shape[1], matrix.shape[0] - 1)
        embedding = TruncatedSVD(
            n_components=embedding_size,
            random_state=42,
        ).fit_transform(normalize(matrix))
        cluster_labels = KMeans(
            n_clusters=cluster_count,
            random_state=42,
            n_init=20,
        ).fit_predict(embedding)
        silhouette = silhouette_score(embedding, cluster_labels, metric="euclidean")
        projection_input = matrix
    else:
        distance = _jaccard_distance(matrix)
        cluster_labels = AgglomerativeClustering(
            n_clusters=cluster_count,
            metric="precomputed",
            linkage="average",
        ).fit_predict(distance)
        silhouette = silhouette_score(distance, cluster_labels, metric="precomputed")
        projection_input = matrix

    projection = TruncatedSVD(
        n_components=2,
        random_state=42,
    ).fit_transform(normalize(projection_input))

    nmi_human = normalized_mutual_info_score(human_labels, cluster_labels)
    nmi_group = normalized_mutual_info_score(leakage_groups, cluster_labels)
    nmi_category = normalized_mutual_info_score(categories, cluster_labels)
    nmi_source = normalized_mutual_info_score(source_files, cluster_labels)
    ari_human = adjusted_rand_score(human_labels, cluster_labels)

    summary_rows: list[dict[str, Any]] = []
    top_term_rows: list[dict[str, str]] = []
    feature_names = vectorizer.get_feature_names_out()
    global_mean = np.asarray(matrix.mean(axis=0)).ravel()
    for cluster_id in sorted(np.unique(cluster_labels)):
        indices = np.flatnonzero(cluster_labels == cluster_id)
        source_values = [source_files[index] for index in indices]
        dominant_source = pd.Series(source_values).mode().iloc[0]
        summary_rows.append(
            {
                "Cluster": int(cluster_id) + 1,
                "Reports": int(len(indices)),
                "Dominant source": dominant_source,
            }
        )
        cluster_mean = np.asarray(matrix[indices].mean(axis=0)).ravel()
        discriminative = cluster_mean - global_mean
        top_indices = np.argsort(discriminative)[-8:][::-1]
        top_term_rows.append(
            {
                "Cluster": f"Cluster {int(cluster_id) + 1}",
                "Top terms": ", ".join(feature_names[top_indices]),
            }
        )

    return {
        "labels": cluster_labels,
        "projection": projection,
        "silhouette": float(silhouette),
        "nmi_human": float(nmi_human),
        "nmi_group": float(nmi_group),
        "nmi_category": float(nmi_category),
        "nmi_source": float(nmi_source),
        "ari_human": float(ari_human),
        "cluster_summary": pd.DataFrame(summary_rows),
        "top_terms": pd.DataFrame(top_term_rows),
    }


@st.cache_data(show_spinner=False)
def nearest_neighbor_scores(
    corpus_texts: tuple[str, ...],
    query: str,
) -> dict[str, np.ndarray]:
    tfidf = TfidfVectorizer(
        analyzer="char",
        ngram_range=(3, 5),
        min_df=1,
        sublinear_tf=True,
    )
    corpus_matrix = tfidf.fit_transform(corpus_texts)
    query_vector = tfidf.transform([query])
    cosine_scores = (corpus_matrix @ query_vector.T).toarray().ravel()
    euclidean_distances = np.sqrt(
        np.maximum(0.0, 2.0 - 2.0 * cosine_scores)
    )
    euclidean_scores = 1.0 - euclidean_distances / np.sqrt(2.0)

    binary_vectorizer = CountVectorizer(
        analyzer="char",
        ngram_range=(3, 5),
        binary=True,
        min_df=1,
    )
    binary_corpus = binary_vectorizer.fit_transform(corpus_texts).astype(np.int32)
    binary_query = binary_vectorizer.transform([query]).astype(np.int32)
    intersections = (binary_corpus @ binary_query.T).toarray().ravel().astype(float)
    corpus_sizes = np.asarray(binary_corpus.sum(axis=1)).ravel().astype(float)
    query_size = float(binary_query.sum())
    unions = corpus_sizes + query_size - intersections
    jaccard_scores = np.divide(
        intersections,
        unions,
        out=np.zeros_like(intersections),
        where=unions != 0,
    )
    return {
        "Cosine": cosine_scores,
        "Euclidean": euclidean_scores,
        "Jaccard": jaccard_scores,
    }


def _render_cluster_explorer(dataframe: pd.DataFrame) -> None:
    texts = tuple(dataframe["Original tweet text"].fillna("").astype(str))
    sources = tuple(dataframe["Source file"].fillna("").astype(str))
    labels = tuple(dataframe["Human reviewer label"].fillna("").astype(str))
    categories = tuple(dataframe["Human hazard category"].fillna("").astype(str))
    groups = tuple(dataframe["leakage_group_id"].fillna("").astype(str))

    controls = st.columns(3)
    with controls[0]:
        representation = st.segmented_control(
            "Representation",
            ("Word TF-IDF", "Char TF-IDF"),
            default="Word TF-IDF",
            key="cluster_representation",
        )
    with controls[1]:
        metric = st.segmented_control(
            "Similarity metric",
            ("Cosine", "Euclidean L2-SVD", "Jaccard"),
            default="Cosine",
            key="cluster_metric",
        )
    with controls[2]:
        cluster_count = st.segmented_control(
            "Cluster count (k)",
            K_VALUES,
            default=8,
            key="cluster_count",
        )

    if representation is None or metric is None or cluster_count is None:
        st.info("Select a representation, metric, and cluster count to continue.")
        return

    with st.spinner("Fitting the selected unsupervised configuration..."):
        result = cluster_view(
            texts,
            sources,
            labels,
            categories,
            groups,
            representation,
            metric,
            int(cluster_count),
        )

    st.caption(
        "All 807 texts are used for exploratory clustering. Human labels, "
        "hazard categories, event labels, and provenance are post-hoc diagnostics only."
    )
    metric_columns = st.columns(6)
    metric_columns[0].metric("Silhouette", f"{result['silhouette']:.4f}")
    metric_columns[1].metric("NMI · human label", f"{result['nmi_human']:.4f}")
    metric_columns[2].metric("NMI · leakage group", f"{result['nmi_group']:.4f}")
    metric_columns[3].metric("NMI · hazard category", f"{result['nmi_category']:.4f}")
    metric_columns[4].metric("NMI · source", f"{result['nmi_source']:.4f}")
    metric_columns[5].metric("ARI · human label", f"{result['ari_human']:.4f}")
    st.caption(
        "NMI/ARI are post-hoc alignment diagnostics; they do not train or select clusters."
    )

    plot_data = pd.DataFrame(
        {
            "SVD 1": result["projection"][:, 0],
            "SVD 2": result["projection"][:, 1],
            "Cluster": [f"Cluster {int(value) + 1}" for value in result["labels"]],
            "Leakage group": groups,
            "Template family": dataframe["template_family"].astype(str).to_numpy(),
        }
    )
    chart = (
        alt.Chart(plot_data)
        .mark_circle(size=48, opacity=0.68)
        .encode(
            x=alt.X("SVD 1:Q", title="SVD component 1"),
            y=alt.Y("SVD 2:Q", title="SVD component 2"),
            color=alt.Color("Cluster:N", scale=alt.Scale(scheme="tableau20")),
            tooltip=["Cluster:N", "Leakage group:N", "Template family:N"],
        )
        .properties(height=440)
        .interactive()
    )
    st.altair_chart(chart, width="stretch")

    left, right = st.columns([1.15, 1])
    with left:
        st.subheader("Cluster size and dominant provenance")
        st.dataframe(
            result["cluster_summary"],
            hide_index=True,
            width="stretch",
        )
    with right:
        st.subheader("Top discriminative terms")
        st.dataframe(result["top_terms"], hide_index=True, width="stretch")

    st.subheader("Sample reports by cluster")
    for cluster_id in sorted(np.unique(result["labels"])):
        indices = np.flatnonzero(result["labels"] == cluster_id)[:4]
        with st.expander(f"Cluster {int(cluster_id) + 1} · {int(np.sum(result['labels'] == cluster_id))} reports"):
            for index in indices:
                st.write(texts[index])


def _set_preset(label: str) -> None:
    st.session_state["similarity_query"] = PRESETS[label]


def _render_similarity_search(dataframe: pd.DataFrame) -> None:
    st.caption("Preset prompts are illustrative queries, not corpus records.")
    preset_columns = st.columns(4)
    for column, label in zip(preset_columns, PRESETS):
        column.button(
            label,
            key=f"preset_{label}",
            width="stretch",
            on_click=_set_preset,
            args=(label,),
        )

    query = st.text_area(
        "Enter a tweet or short report",
        key="similarity_query",
        height=110,
        placeholder="Example: A tsunami warning has been issued for coastal communities.",
    )
    if not query.strip():
        st.info("Enter text or choose a preset to search the 807 local reports.")
        return

    corpus_texts = tuple(dataframe["Original tweet text"].fillna("").astype(str))
    scores_by_metric = nearest_neighbor_scores(corpus_texts, query.strip())
    for metric, scores in scores_by_metric.items():
        top_indices = np.argsort(scores)[-5:][::-1]
        results = dataframe.iloc[top_indices][
            [
                "Original tweet text",
                "template_family",
                "leakage_group_id",
                "Human reviewer label",
                "Human hazard category",
            ]
        ].copy()
        results.insert(0, f"{metric} similarity", scores[top_indices])
        results[f"{metric} similarity"] = results[f"{metric} similarity"].map(
            lambda value: f"{value:.4f}"
        )
        st.subheader(f"Top 5 · {metric}")
        st.dataframe(results.reset_index(drop=True), hide_index=True, width="stretch")


def _render_findings() -> None:
    st.warning(
        "The 565/121/121 splits are in-distribution (row-stratified) reference "
        "splits — NOT event- or group-isolated generalization splits."
    )
    st.markdown(
        "- The audit identified **24** cross-split near-duplicate pairs at "
        "character TF-IDF cosine similarity ≥ 0.85; similarity alone does not "
        "prove shared incident identity.\n"
        "- **52** automated USGS alerts are isolated into one leakage group "
        "because related templates appeared across source folders.\n"
        "- The Chile archive contributes **468 / 807 reports (58.0%)**, "
        "substantially skewing the corpus toward that source archive.\n"
        "- Track B reports **0.8631** in-distribution reference macro-F1 versus "
        "**0.6740** group-isolated 5-fold macro-F1 for Logistic Regression. "
        "The lower group-isolated result is the relevant generalization check.\n"
        "- The saved Track A comparison has metric caveats: cosine silhouette "
        "uses Euclidean distance, and its Jaccard implementation counts only "
        "whether any feature overlaps. The chart flags these stored-result "
        "limitations; the live explorer uses metric-specific distances."
    )
    figure_files = (
        "01_corpus_skew_and_templates.png",
        "02_track_a_metric_comparison.png",
        "03_cluster_projection_2d.png",
        "04_sensitivity_and_leakage_impact.png",
    )
    for first, second in (figure_files[:2], figure_files[2:]):
        columns = st.columns(2)
        for column, filename in zip(columns, (first, second)):
            path = FIGURE_DIR / filename
            with column:
                if path.is_file():
                    st.image(str(path), caption=filename, width="stretch")
                else:
                    st.warning(f"Figure not generated yet: {path}")


def main() -> None:
    st.title("Ocean Hazard Unsupervised Similarity Analysis")
    st.caption(
        "Local research explorer · 807 finalized reports · no labels or provenance "
        "are used as unsupervised input features"
    )
    try:
        dataframe = load_corpus(str(CORPUS_PATH))
    except (FileNotFoundError, ValueError) as error:
        st.error(str(error))
        st.stop()

    st.info("Corpus text and human-review annotations are read from local files only.")
    cluster_tab, search_tab, findings_tab = st.tabs(
        (
            "Unsupervised Cluster & Metric Explorer",
            "Live Tweet Similarity & Nearest-Neighbor Search",
            "Leakage Audit & Generalization Findings",
        ),
        on_change="rerun",
    )
    if cluster_tab.open:
        with cluster_tab:
            _render_cluster_explorer(dataframe)
    if search_tab.open:
        with search_tab:
            _render_similarity_search(dataframe)
    if findings_tab.open:
        with findings_tab:
            _render_findings()


if __name__ == "__main__":
    main()
