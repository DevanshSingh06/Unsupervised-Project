"""Deterministic leakage-family metadata for the gold-standard corpus."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Iterable

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807.csv"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "disaster_tweet_corpus_2020"
    / "ocean_hazard_gold_standard_807_with_groups.csv"
)
DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"

USGS_PATTERN = re.compile(
    r"(?=.*\busgs\b)(?=.*(?:alert|breaking))(?=.*\bprayfromjapan\b)",
    re.IGNORECASE,
)
COSTA_RICA_PATTERN = re.compile(
    r"(?=.*\bcosta\s+rica\b)"
    r"(?=.*\b(?:tsunami\s+(?:warning|alert|watch)|warning\s+issued|alert\s+issued|watch\s+issued)\b)",
    re.IGNORECASE,
)


def classify_template_family(text: str, source_file: str) -> str:
    """Assign a deterministic template-family label without changing source metadata."""
    normalized = str(text)
    if USGS_PATTERN.search(normalized):
        return "usgs_automated_alert"
    if str(source_file).strip().lower() == "earthquake-costarica-2012.ndjson" and (
        COSTA_RICA_PATTERN.search(normalized)
    ):
        return "costa_rica_2012_warning_news"
    return "standard_report"


def assign_leakage_groups(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with the two audit columns appended."""
    output = dataframe.copy()
    output["template_family"] = [
        classify_template_family(text, source_file)
        for text, source_file in zip(
            output["Original tweet text"].fillna("").astype(str),
            output["Source file"].fillna("").astype(str),
        )
    ]
    output["leakage_group_id"] = [
        "usgs_automated_alert"
        if family == "usgs_automated_alert"
        else str(source_file).strip().rsplit(".", 1)[0]
        for family, source_file in zip(
            output["template_family"], output["Source file"].fillna("").astype(str)
        )
    ]
    return output


def find_cross_group_near_duplicates(
    dataframe: pd.DataFrame, threshold: float = 0.85
) -> list[dict[str, object]]:
    """Find cross-group char (3,5) TF-IDF pairs outside the USGS family."""
    text = dataframe["Original tweet text"].fillna("").astype(str).tolist()
    groups = dataframe["leakage_group_id"].fillna("").astype(str).tolist()
    matrix = TfidfVectorizer(analyzer="char", ngram_range=(3, 5)).fit_transform(text)
    similarities = cosine_similarity(matrix)
    pairs: list[dict[str, object]] = []
    for left in range(len(dataframe)):
        for right in range(left + 1, len(dataframe)):
            if groups[left] == groups[right]:
                continue
            if groups[left] == "usgs_automated_alert" or groups[right] == "usgs_automated_alert":
                continue
            score = float(similarities[left, right])
            if score >= threshold:
                pairs.append(
                    {
                        "score": score,
                        "candidate_id_a": dataframe.iloc[left]["Candidate ID"],
                        "candidate_id_b": dataframe.iloc[right]["Candidate ID"],
                        "group_a": groups[left],
                        "group_b": groups[right],
                    }
                )
    return pairs


def build_summary(dataframe: pd.DataFrame) -> dict[str, object]:
    groups: dict[str, dict[str, object]] = {}
    for group_id, rows in dataframe.groupby("leakage_group_id", sort=True):
        label_counts = Counter(
            str(value).strip()
            for value in rows["Human reviewer label"].fillna("")
            if str(value).strip()
        )
        template_counts = Counter(
            str(value).strip()
            for value in rows["template_family"].fillna("")
            if str(value).strip()
        )
        groups[str(group_id)] = {
            "row_count": int(len(rows)),
            "human_label_counts": dict(sorted(label_counts.items())),
            "template_family_counts": dict(sorted(template_counts.items())),
        }
    return {
        "row_count": int(len(dataframe)),
        "leakage_group_count": int(len(groups)),
        "groups": groups,
        "template_family_counts": dict(
            sorted(Counter(dataframe["template_family"]).items())
        ),
    }


def render_markdown(summary: dict[str, object]) -> str:
    lines = [
        "# Leakage-group metadata summary",
        "",
        f"- Rows: **{summary['row_count']}**",
        f"- Leakage groups: **{summary['leakage_group_count']}**",
        "",
        "## Group counts",
        "",
        "| Leakage group ID | Rows | Human reviewer label counts | Template families |",
        "|---|---:|---|---|",
    ]
    for group_id, values in summary["groups"].items():
        labels = ", ".join(
            f"{name}: {count}"
            for name, count in values["human_label_counts"].items()
        )
        templates = ", ".join(
            f"{name}: {count}"
            for name, count in values["template_family_counts"].items()
        )
        lines.append(
            f"| `{group_id}` | {values['row_count']} | {labels or 'none'} | "
            f"{templates or 'none'} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "These columns are deterministic audit metadata. They do not alter the "
            "807 report texts or any existing provenance column. "
            "`leakage_group_id=usgs_automated_alert` combines cross-folder USGS "
            "automated alerts. Other groups use the source NDJSON stem.",
        ]
    )
    return "\n".join(lines) + "\n"


def generate_leakage_metadata(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_OUTPUT,
    report_dir: Path = DEFAULT_REPORT_DIR,
) -> dict[str, object]:
    dataframe = pd.read_csv(input_path)
    required = {
        "Original tweet text",
        "Source file",
        "Human reviewer label",
        "Candidate ID",
    }
    missing = required.difference(dataframe.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if len(dataframe) != 807:
        raise ValueError(f"Expected 807 records, found {len(dataframe)}")
    if not dataframe.columns.isin(["template_family", "leakage_group_id"]).sum() == 0:
        raise ValueError("Input unexpectedly contains leakage audit columns")

    grouped = assign_leakage_groups(dataframe)
    grouped.to_csv(output_path, index=False, encoding="utf-8")

    summary = build_summary(grouped)
    pairs = find_cross_group_near_duplicates(grouped)
    summary["cross_group_near_duplicate_pairs_0_85_outside_usgs"] = len(pairs)
    summary["cross_group_near_duplicate_pairs"] = pairs

    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "ocean_hazard_leakage_groups.json"
    markdown_path = report_dir / "ocean_hazard_leakage_groups.md"
    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    markdown_path.write_text(render_markdown(summary), encoding="utf-8")
    return summary


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic leakage groups.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    args = parser.parse_args(list(argv) if argv is not None else None)
    print(
        json.dumps(
            generate_leakage_metadata(args.input, args.output, args.report_dir),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
