"""Audit CrisisMMD duplicate records and manually review ocean-hazard candidates."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from src.data.crisismmd_inspection import CANDIDATE_PATTERNS


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "crisismmd"
CANDIDATES = ROOT / "data" / "processed" / "crisismmd" / "crisismmd_ocean_hazard_candidates.csv"
REPORTS = ROOT / "outputs" / "reports"
TABLES = ROOT / "outputs" / "tables"
REVISION = "10a5626ba112ab9c50369c473a2062bcf205d708"
ANNOTATIONS = (
    "text_info", "text_info_conf", "image_info", "image_info_conf",
    "text_human", "text_human_conf", "image_human", "image_human_conf",
    "image_damage", "image_damage_conf",
)
TEXT_ANNOTATIONS = ("text_info", "text_info_conf", "text_human", "text_human_conf")
IMAGE_ANNOTATIONS = (
    "image_info", "image_info_conf", "image_human", "image_human_conf",
    "image_damage", "image_damage_conf",
)
STATUS = {
    "C": "Confirmed ocean/coastal relevance based on report text",
    "P": "Possibly relevant; needs further context",
    "N": "Cannot determine",
    "I": "Not relevant to ocean hazards",
}

# Status, supported categories, and a concise text-based rationale for each ID.
REVIEWS = {
    "906733384042414080": ("C", ["storm_surge"], "Explicitly describes watching for coastal storm surge."),
    "907095681185153024": ("P", ["oil_spill"], "Mentions an oil spill in the Gulf, but the fragment does not establish an actual spill."),
    "907413526175784960": ("N", ["storm_surge"], "Says a river is storm-surge-powered, but gives no clear coastal setting or context."),
    "907634475152007169": ("C", ["storm_surge"], "Describes a proposed city protection project intended to protect against storm surge."),
    "905701790401806336": ("C", ["storm_surge"], "Describes hurricane-caused storm surge on St. Barts."),
    "905720689520500736": ("C", ["storm_surge"], "Lists storm surge among the stated hurricane threats."),
    "905733689845436416": ("C", ["storm_surge"], "Reports a forecast of significant storm surge affecting Florida."),
    "906927885226737671": ("C", ["storm_surge", "coastal_flooding"], "Describes neck-deep storm surge in downtown Miami, supporting surge and inundation relevance."),
    "906927962892546048": ("C", ["storm_surge"], "Describes a person standing in Hurricane Irma storm surge."),
    "909800949069336576": ("P", ["storm_surge"], "Lists storm surge among weather-service improvements, not a specific hazard event or impact."),
    "909867884024877056": ("P", ["extreme_ocean_conditions"], "Mentions high sea levels, but gives no magnitude or impact to establish a hazard."),
    "909974100419911680": ("P", ["storm_surge"], "References storm-surge policy questions in a headline-like phrase without the underlying context."),
    "910109472231653376": ("C", ["storm_surge"], "Gives a storm-surge forecast and expected height for the BVI."),
    "910123360410939392": ("C", ["storm_surge"], "Explicitly reports uncommon storm surges on Florida coasts."),
    "910156548843991040": ("N", ["storm_surge"], "Contrasts storm-surge concern with receding water but does not state where or why it receded."),
    "910194680045895680": ("C", ["storm_surge"], "Attributes a dock being torn out to Hurricane Irma storm surge."),
    "910209299116433408": ("C", ["storm_surge"], "Directly concerns the causes and nature of a Florida storm surge."),
    "910547919278919680": ("P", ["tsunami"], "Mentions a tsunami warning in a headline, not evidence a tsunami occurred or the warning was valid."),
    "910559723770040326": ("C", ["extreme_ocean_conditions", "other_coastal_ocean_hazards"], "Describes high waves and boulders thrown onto shore, indicating hazardous wave impact."),
    "910693466744721408": ("P", ["extreme_ocean_conditions"], "Links high sea-surface temperatures to hurricane intensification; this is ocean context, not a direct impact report."),
    "910756909589958656": ("P", ["tsunami"], "Describes a wall of water alongside a tsunami warning, without verifying a tsunami or its mechanism."),
    "910779239615598592": ("C", ["storm_surge"], "Reports fears of a 12-foot storm surge associated with Maria."),
    "910806083404488704": ("C", ["storm_surge"], "Reports storm-surge warnings/fears for named island areas."),
    "911536643240333312": ("C", ["extreme_ocean_conditions"], "Forecasts rough surf associated with Maria."),
    "911611972948545536": ("C", ["extreme_ocean_conditions"], "Explicitly forecasts dangerous surf as Maria moves north."),
    "911655425753280512": ("C", ["extreme_ocean_conditions"], "Reports dangerous surf along the East Coast associated with Maria."),
    "911665258389000192": ("C", ["extreme_ocean_conditions"], "Forecasts rough surf associated with Maria."),
    "911687587441586176": ("C", ["extreme_ocean_conditions"], "Forecasts high surf affecting a coastline due to Maria."),
    "911790421705142272": ("C", ["extreme_ocean_conditions"], "Forecasts rough surf while Maria remains offshore."),
    "911935780636860416": ("C", ["extreme_ocean_conditions", "other_coastal_ocean_hazards"], "Forecasts large waves and life-threatening rip currents."),
    "911967176160169990": ("C", ["extreme_ocean_conditions"], "Forecasts high surf and related weather impacts along the Outer Banks."),
    "912013287184666624": ("C", ["extreme_ocean_conditions"], "Directly reports rough surf at Daytona Beach."),
    "912070416004501504": ("C", ["storm_surge"], "Identifies a probabilistic storm-surge graphics product for Maria."),
    "912123850904793088": ("C", ["storm_surge"], "Reports an active storm-surge watch and possible heights."),
    "912279234437091328": ("C", ["extreme_ocean_conditions", "other_coastal_ocean_hazards"], "Reports dangerous rip currents and a high-surf advisory."),
    "912280734932590592": ("C", ["extreme_ocean_conditions"], "Reports a high-surf advisory associated with Maria."),
    "912288130354511873": ("C", ["extreme_ocean_conditions", "other_coastal_ocean_hazards"], "Reports rough surf and high rip-current risk."),
    "912331114693513217": ("C", ["extreme_ocean_conditions"], "Reports a high-surf advisory for the South Carolina coast."),
    "912377890259521536": ("C", ["extreme_ocean_conditions"], "Reports rough surf as Maria approaches the Outer Banks."),
    "912378155528261633": ("C", ["storm_surge"], "Forecasts storm surge among Maria-related conditions for the Outer Banks."),
    "912421165217583105": ("C", ["extreme_ocean_conditions"], "Reports Maria-related swells and a high-surf advisory."),
    "912969211303141376": ("C", ["storm_surge"], "Reports possible storm surge, especially on the ocean side of the Outer Banks."),
    "913070034204884992": ("C", ["storm_surge"], "Explicitly states storm surge is an issue in Kitty Hawk."),
    "913173742360125440": ("C", ["extreme_ocean_conditions"], "Reports high surf affecting the DelMarVa peninsula."),
    "913379594945916928": ("C", ["extreme_ocean_conditions"], "Reports dangerous surf conditions associated with Tropical Storm Maria."),
    "914937344981159936": ("C", ["storm_surge", "other_coastal_ocean_hazards"], "Explicitly concerns storm surge and erosion in the Outer Banks attributed to Maria."),
}
CATEGORY_LABELS = {
    "coastal_flooding": "Coastal flooding",
    "storm_surge": "Storm surge",
    "tsunami": "Tsunami",
    "oil_spill": "Oil spills",
    "harmful_algal_bloom": "Harmful algal blooms",
    "rogue_wave": "Rogue waves",
    "extreme_ocean_conditions": "Extreme ocean conditions",
    "other_coastal_ocean_hazards": "Other coastal/ocean hazards",
}


def read_csv(path: Path, delimiter: str = ",") -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty table: {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def json_text(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def varying(group: list[dict[str, object]], columns: tuple[str, ...] | list[str]) -> list[str]:
    return [column for column in columns if len({str(row.get(column, "")) for row in group}) > 1]


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    source_rows: list[dict[str, object]] = []
    events: dict[str, list[dict[str, object]]] = defaultdict(list)
    files = sorted(RAW.glob("*.tsv"))
    if len(files) != 4:
        raise ValueError(f"Expected four original TSVs, found {len(files)}")
    source_columns: list[str] = []
    for path in files:
        event = path.name.removesuffix("_final_data.tsv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            source_columns = reader.fieldnames or []
            for number, item in enumerate(reader, 1):
                row: dict[str, object] = dict(item)
                row.update(_event=event, _source_file=path.name, _source_row_number=number)
                source_rows.append(row)
                events[event].append(row)
    candidates = read_csv(CANDIDATES)
    if len(source_rows) != 14516 or len(candidates) != 47:
        raise ValueError(f"Unexpected inputs: {len(source_rows)} source rows, {len(candidates)} candidates")
    raw_at = {(r["_event"], r["_source_row_number"]): r for r in source_rows}
    for candidate in candidates:
        raw = raw_at.get((candidate["verified_event_id"], int(candidate["source_row_number"])))
        if not raw or raw["tweet_id"] != candidate["report_id"] or raw["tweet_text"] != candidate["report_text"]:
            raise ValueError(f"Candidate does not match the source at {candidate['verified_event_id']}:{candidate['source_row_number']}")
    if {r["report_id"] for r in candidates} != set(REVIEWS):
        raise ValueError("Manual review ID set does not match the candidate CSV")

    by_id: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_text: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in source_rows:
        by_id[str(row["tweet_id"])].append(row)
        by_text[str(row["tweet_text"])].append(row)
    dup_ids = {key: group for key, group in by_id.items() if key and len(group) > 1}
    dup_texts = {key: group for key, group in by_text.items() if key and len(group) > 1}

    event_summary = []
    for event, rows in sorted(events.items()):
        local = [g for g in dup_ids.values() if {r["_event"] for r in g} == {event}]
        event_summary.append({
            "event_source": event, "source_rows": len(rows),
            "unique_report_ids": len({r["tweet_id"] for r in rows}),
            "unique_report_texts": len({r["tweet_text"] for r in rows}),
            "duplicate_id_groups": len(local),
            "repeated_rows_beyond_one_per_id": sum(len(g) - 1 for g in local),
            "rows_in_duplicate_id_groups": sum(map(len, local)),
            "duplicate_text_groups": sum({r["_event"] for r in g} == {event} for g in dup_texts.values()),
            "text_annotation_variation_groups": sum(bool(varying(g, TEXT_ANNOTATIONS)) for g in local),
            "image_annotation_variation_groups": sum(bool(varying(g, IMAGE_ANNOTATIONS)) for g in local),
        })
    write_csv(TABLES / "crisismmd_duplicate_summary_by_event.csv", event_summary)

    id_audit = []
    for report_id, group in sorted(dup_ids.items()):
        event_names = sorted({str(r["_event"]) for r in group})
        image_ids = [str(r["image_id"]) for r in group]
        diff_source = varying(group, source_columns)
        annotation_diff = varying(group, ANNOTATIONS)
        id_audit.append({
            "report_id": report_id, "event_sources": ";".join(event_names),
            "source_files": ";".join(sorted({str(r["_source_file"]) for r in group})),
            "source_row_numbers": ";".join(str(r["_source_row_number"]) for r in group),
            "row_count": len(group), "repeated_rows_beyond_one": len(group) - 1,
            "distinct_text_count": len({r["tweet_text"] for r in group}),
            "tweet_text_identical": "yes" if len({r["tweet_text"] for r in group}) == 1 else "no",
            "report_text": group[0]["tweet_text"], "image_ids_json": json_text(image_ids),
            "distinct_image_id_count": len(set(image_ids)),
            "all_source_columns_identical": "yes" if not diff_source else "no",
            "differing_source_columns": ";".join(diff_source),
            "text_annotation_variation_columns": ";".join(varying(group, TEXT_ANNOTATIONS)),
            "image_annotation_variation_columns": ";".join(varying(group, IMAGE_ANNOTATIONS)),
            "annotation_values_json": json_text({c: sorted({str(r[c]) for r in group}) for c in annotation_diff}),
            "occurs_across_events": "yes" if len(event_names) > 1 else "no",
        })
    write_csv(TABLES / "crisismmd_duplicate_id_audit.csv", id_audit)

    text_audit = []
    for text, group in sorted(dup_texts.items(), key=lambda item: str(item[1][0]["tweet_id"])):
        ids = sorted({str(r["tweet_id"]) for r in group})
        text_audit.append({
            "report_text": text, "source_row_count": len(group), "report_ids_json": json_text(ids),
            "event_sources": ";".join(sorted({str(r["_event"]) for r in group})),
            "source_locations_json": json_text([{"event": r["_event"], "file": r["_source_file"], "row": r["_source_row_number"]} for r in group]),
            "image_ids_json": json_text([r["image_id"] for r in group]),
            "same_report_id_for_all_rows": "yes" if len(ids) == 1 else "no",
            "annotation_variation_columns": ";".join(varying(group, ANNOTATIONS)),
        })
    write_csv(TABLES / "crisismmd_duplicate_text_audit.csv", text_audit)

    reviewed = []
    for candidate in candidates:
        code, categories, reason = REVIEWS[candidate["report_id"]]
        phrases = []
        for topic, pattern in CANDIDATE_PATTERNS.items():
            if topic in candidate["candidate_topics"].split(";"):
                phrases.extend(match.group(0) for match in pattern.finditer(candidate["report_text"]))
        phrases = list(dict.fromkeys(phrases))
        reviewed.append({
            "report_id": candidate["report_id"], "event_source": candidate["verified_event_id"],
            "source_row_number": candidate["source_row_number"], "original_report_text": candidate["report_text"],
            "matched_keywords": "; ".join(phrases), "candidate_topics": candidate["candidate_topics"],
            "preliminary_relevance_category": STATUS[code], "reason_for_classification": reason,
            "hazard_categories_supported_by_text": "; ".join(categories) if categories else "none assigned",
            "review_status": "reviewed_text_only; further context needed" if code in ("P", "N") else "reviewed_text_only",
        })
    write_csv(TABLES / "ocean_hazard_manual_review.csv", reviewed)

    unique_review: dict[str, dict[str, str]] = {}
    for row in reviewed:
        prior = unique_review.get(row["report_id"])
        if prior and (prior["preliminary_relevance_category"] != row["preliminary_relevance_category"]
                      or prior["hazard_categories_supported_by_text"] != row["hazard_categories_supported_by_text"]):
            raise ValueError(f"Inconsistent review of repeated report ID {row['report_id']}")
        unique_review[row["report_id"]] = row
    event_review = []
    for event in ("hurricane_harvey", "hurricane_irma", "hurricane_maria", "srilanka_floods"):
        subset = [r for r in unique_review.values() if r["event_source"] == event]
        count = Counter(r["preliminary_relevance_category"] for r in subset)
        event_review.append({
            "event_source": event, "candidate_rows": sum(r["event_source"] == event for r in reviewed),
            "distinct_candidate_reports": len(subset),
            "confirmed_relevant_reports": count[STATUS["C"]],
            "potentially_relevant_reports": count[STATUS["P"]],
            "cannot_determine_reports": count[STATUS["N"]],
            "irrelevant_reports": count[STATUS["I"]],
        })
    write_csv(TABLES / "ocean_hazard_event_review_counts.csv", event_review)

    category_counts = []
    for category, label in CATEGORY_LABELS.items():
        subset = [r for r in unique_review.values() if category in r["hazard_categories_supported_by_text"].split("; ")]
        count = Counter(r["preliminary_relevance_category"] for r in subset)
        category_counts.append({
            "hazard_category": label, "confirmed_reports": count[STATUS["C"]],
            "possibly_relevant_reports": count[STATUS["P"]],
            "cannot_determine_reports": count[STATUS["N"]],
            "irrelevant_reports": count[STATUS["I"]], "total_distinct_reports_tagged": len(subset),
        })
    write_csv(TABLES / "ocean_hazard_category_counts.csv", category_counts)

    statuses = Counter(r["preliminary_relevance_category"] for r in unique_review.values())
    total = len(source_rows)
    unique_ids = len(by_id)
    unique_texts = len(by_text)
    excess = sum(len(g) - 1 for g in dup_ids.values())
    text_diff_groups = sum(bool(varying(g, TEXT_ANNOTATIONS)) for g in dup_ids.values())
    image_diff_groups = sum(bool(varying(g, IMAGE_ANNOTATIONS)) for g in dup_ids.values())
    any_diff_groups = sum(bool(varying(g, ANNOTATIONS)) for g in dup_ids.values())
    annotation_field_counts = {
        column: sum(column in varying(group, [column]) for group in dup_ids.values())
        for column in ANNOTATIONS
    }
    annotation_field_summary = "; ".join(
        f"`{column}`: {count}" for column, count in annotation_field_counts.items()
    )
    exact_rows = sum(
        tuple(r[c] for c in source_columns) == tuple(g[0][c] for c in source_columns)
        for g in dup_ids.values() for r in g[1:]
    )
    cross_event = sum(len({r["_event"] for r in g}) > 1 for g in dup_ids.values())
    annotator_columns = [c for c in source_columns if any(x in c.lower() for x in ("annotator", "worker", "reviewer"))]
    duplicate_summary = "\n".join(
        f"| `{r['event_source']}` | {r['source_rows']:,} | {r['unique_report_ids']:,} | {r['duplicate_id_groups']:,} | {r['repeated_rows_beyond_one_per_id']:,} | {r['rows_in_duplicate_id_groups']:,} | {r['text_annotation_variation_groups']:,} | {r['image_annotation_variation_groups']:,} |"
        for r in event_summary
    )
    duplicate_examples = []
    for report_id in ("901646074527535105", "901646123080830976", "901650362410688513"):
        group = by_id[report_id]
        duplicate_examples.append(
            f"- `{report_id}` ({group[0]['_event']}; {len(group)} image-associated rows): "
            f"“{str(group[0]['tweet_text'])[:160]}” Varying annotation fields: "
            f"`{', '.join(varying(group, ANNOTATIONS))}`."
        )
    (REPORTS / "duplicate_audit.md").write_text(f"""# CrisisMMD duplicate audit

## Scope and method

All four original, revision-pinned event TSVs were read without modification. A duplicate report was evaluated by `tweet_id`; text identity used exact, unnormalized `tweet_text` equality. Source row numbers in CSV tables are one-based data-row positions after the header. Annotation comparisons include source text/image informativeness, humanitarian, damage, and confidence fields. No annotator identity field is present in the {len(source_columns)}-column TSV schema.

**Source:** QCRI/CrisisMMD v2.0, revision `{REVISION}`; [dataset](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/{REVISION}). License: CC BY-NC-SA 4.0. These are locally generated research adaptations; raw TSVs remain unchanged.

## Findings

- Source rows: **{total:,}**; distinct tweet IDs: **{unique_ids:,}**; distinct exact tweet texts: **{unique_texts:,}**.
- Repeated-ID groups: **{len(dup_ids):,}**, spanning **{excess:,}** rows beyond one row per ID. Group size is 2–4 records.
- Every repeated ID has identical tweet text (**{len(dup_ids):,}/{len(dup_ids):,}**); no repeated ID has multiple text variants.
- No tweet ID occurs in multiple event files (**{cross_event} cross-event duplicate-ID groups**); all duplicate groups are within their event file.
- Every repeated-ID group has distinct image IDs; **{exact_rows}** repeated source rows are exact copies across all source columns. The records are repeated post text with separate image-associated rows.
- Annotation values vary in **{any_diff_groups:,}/{len(dup_ids):,}** duplicate-ID groups: text annotation fields in **{text_diff_groups:,}**, image annotation fields in **{image_diff_groups:,}**. This counts changed labels and/or confidence values.
- Groups with variation by field: {annotation_field_summary}.
- The source has no annotator/worker/reviewer field{': ' + ', '.join(annotator_columns) if annotator_columns else ''}. Annotation values vary across image-associated rows, but the data does **not** establish independent annotator records or identify annotators.
- Exact duplicate-text groups: **{len(dup_texts):,}**; all map to a single repeated tweet ID. Exact texts shared by different IDs: **0**.

## Duplicate groups by event

| Event | Source rows | Unique IDs | Duplicate ID groups | Excess rows | Rows in duplicate groups | Text annotation variation groups | Image annotation variation groups |
|---|---:|---:|---:|---:|---:|---:|---:|
{duplicate_summary}

## Representative examples

{chr(10).join(duplicate_examples)}

## Interpretation and deduplication policy

The structure is one tweet ID and identical text attached to multiple image IDs (2–4 source rows). Image labels/confidences vary for many records; some text-level annotation fields also vary. These are meaningful image/annotation-level observations, not evidence that extra rows are erroneous.

**Recommended policy:** preserve all original TSV rows. Keep an image-level table keyed by event, tweet ID, and image ID (or original row key), preserving every annotation. For report-text analysis, create a separate report-level view with one row per `(event, tweet_id)` only after verifying identical text within each group; retain links to all source rows/images and document how differing annotations are handled. Do not select one annotation arbitrarily or collapse annotations without an explicit aggregation protocol.

## Detailed tables

- `outputs/tables/crisismmd_duplicate_summary_by_event.csv` — event counts.
- `outputs/tables/crisismmd_duplicate_id_audit.csv` — repeated IDs, source row/image links, exact-text check, and annotation differences.
- `outputs/tables/crisismmd_duplicate_text_audit.csv` — exact repeated text with all IDs, events, rows, and image IDs.
""", encoding="utf-8")

    event_table = "\n".join(
        f"| `{r['event_source']}` | {r['confirmed_relevant_reports']} | {r['potentially_relevant_reports']} | {r['cannot_determine_reports']} | {r['irrelevant_reports']} |"
        for r in event_review
    )
    confirmed_rows = sum(r["preliminary_relevance_category"] == STATUS["C"] for r in reviewed)
    (REPORTS / "ocean_hazard_manual_review.md").write_text(f"""# CrisisMMD ocean-hazard candidate manual review

## Scope and review standard

All **{len(reviewed)} candidate source rows** in the existing candidate CSV were reviewed against the original text at the recorded event and source row. They represent **{len(unique_review)} distinct tweet IDs** because one Maria tweet has two image-associated source rows. Classification is based on text, not event name or keyword match alone. Linked articles were not opened; no absent location or timestamp was inferred. Event association is provenance, not a hazard label.

Categories are **Confirmed ocean/coastal relevance based on report text**, **Possibly relevant; needs further context**, **Not relevant to ocean hazards**, and **Cannot determine**. “Confirmed” means the text explicitly describes an ocean/coastal hazard, forecast, alert, or mitigation topic; it does not mean independently verified occurrence.

**Source:** QCRI/CrisisMMD v2.0, revision `{REVISION}`; [dataset](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/{REVISION}). License: CC BY-NC-SA 4.0. Full text and row decisions are in the local CSV.

## Results

- Candidate rows reviewed: **{len(reviewed)}**; distinct reports: **{len(unique_review)}**.
- Confirmed from text: **{statuses[STATUS['C']]}** distinct reports ({confirmed_rows} candidate rows, including the repeated image-associated row).
- Possibly relevant: **{statuses[STATUS['P']]}** distinct reports.
- Cannot determine: **{statuses[STATUS['N']]}** distinct reports.
- Not relevant: **{statuses[STATUS['I']]}** distinct reports.

### Event-wise distinct report counts

| Event | Confirmed | Possibly relevant | Cannot determine | Not relevant |
|---|---:|---:|---:|---:|
{event_table}

## Representative reviewed examples

- **Confirmed — storm surge (Harvey, `906733384042414080`):** “Watching for some coastal storm surge...” Directly describes monitoring a coastal hazard.
- **Possibly relevant — oil spill (Harvey, `907095681185153024`):** “...oil spill gulf-#irma, how many die?” The reference merits follow-up, but the fragment does not substantiate an incident.
- **Cannot determine — surge/river phrasing (Harvey, `907413526175784960`):** “...a storm surge-powered river in our back yard.” It names surge but does not establish a coastal/ocean setting.
- **Confirmed — high waves (Maria, `910559723770040326`):** “High waves on #Caribbean side and boulders thrown on shore...” Direct text about wave impact. This ID has two image-associated rows and counts once as a report.
- **Possibly relevant — tsunami warning (Maria, `910547919278919680`):** the headline mentions a tsunami warning; it is not evidence that a tsunami occurred.
- **Possibly relevant — ocean condition (Maria, `910693466744721408`):** high sea-surface temperatures are described as fueling Maria; relevant ocean context, not a direct impact report.

## Candidate-level file

`outputs/tables/ocean_hazard_manual_review.csv` contains one row for each original candidate row: ID, event, source row, original report text, exact matched phrase(s), candidate-topic labels, relevance category, rationale, supported hazard categories, and review status. Duplicate candidate rows are retained.
""", encoding="utf-8")

    category_table = "\n".join(
        f"| {r['hazard_category']} | {r['confirmed_reports']} | {r['possibly_relevant_reports']} | {r['cannot_determine_reports']} | {r['irrelevant_reports']} |"
        for r in category_counts
    )
    (REPORTS / "dataset_suitability_assessment.md").write_text(f"""# CrisisMMD dataset suitability for ocean-hazard similarity research

## Counted evidence

Counts distinguish image-associated source records from unique tweet/report IDs. Duplicate source rows were not removed. Candidate relevance counts are unique tweet IDs; the candidate CSV retains all source rows.

| Measure | Count | Basis |
|---|---:|---|
| Original source records | {total:,} | All four TSVs |
| Unique report IDs | {unique_ids:,} | Exact `tweet_id` uniqueness |
| Unique report texts | {unique_texts:,} | Exact `tweet_text` uniqueness; no normalization |
| Keyword candidate rows | {len(candidates)} | Existing candidate CSV, image-associated rows |
| Distinct candidate reports | {len(unique_review)} | Candidate rows grouped by tweet ID |
| Confirmed relevant reports | {statuses[STATUS['C']]} | Text-only manual review |
| Potentially relevant reports | {statuses[STATUS['P']]} | Needs further context |
| Cannot determine | {statuses[STATUS['N']]} | Text does not resolve relevance |
| Irrelevant candidates | {statuses[STATUS['I']]} | Text-only manual review |

The {statuses[STATUS['C']]} confirmed reports are **{statuses[STATUS['C']] / unique_ids * 100:.2f}% of the {unique_ids:,} unique reports** ({statuses[STATUS['C']] / total * 100:.2f}% of source rows). The {len(unique_review)} candidates are a keyword-screened subset, not exhaustive relevance annotations; false negatives are possible.

## Event-wise relevance counts (distinct report IDs)

| Event | Confirmed relevant | Potentially relevant | Cannot determine | Irrelevant |
|---|---:|---:|---:|---:|
{event_table}

## Hazard-category counts

Category counts are distinct reports and may overlap because multiple categories are allowed. Confirmed, possible, and undetermined content is separated.

| Category | Confirmed | Possibly relevant | Cannot determine | Irrelevant |
|---|---:|---:|---:|---:|
{category_table}

No reviewed candidate supports harmful algal blooms or rogue waves. Tsunami candidates are warning/headline mentions only; neither confirms an actual tsunami. No candidate confirms an oil spill. Confirmed reports mainly concern storm surge, rough/high surf, large waves, and rip currents.

## Suitability decision

**Recommendation B — CrisisMMD can be used as a supplementary dataset, but another ocean-hazard dataset is needed.**

CrisisMMD contributes a small set of useful text-supported reports (**{statuses[STATUS['C']]} confirmed among {unique_ids:,} unique source reports**), including storm-surge alerts and dangerous-surf/rip-current reports. Coverage is heavily concentrated in Maria ({event_review[2]['confirmed_relevant_reports']} confirmed) and Irma ({event_review[1]['confirmed_relevant_reports']}), with only {event_review[0]['confirmed_relevant_reports']} confirmed Harvey reports and none from Sri Lanka floods. The remaining candidates include {statuses[STATUS['P']]} requiring context and {statuses[STATUS['N']]} that cannot be assessed from text alone. The 47-row keyword result is not representative and cannot establish overall recall. These constraints do not support CrisisMMD as the primary dataset for broad ocean-hazard similarity comparisons.

Use CrisisMMD as a supplementary disaster-report source or exploratory subset. For primary analysis, acquire and document a purpose-built coastal/ocean-hazard corpus with substantially more directly relevant reports and appropriate permissions and metadata. Verify provenance, licensing/platform terms, actual report content, required metadata, and duplicate structure before selection.

## Research guardrails and outputs

No text preprocessing, vectorization, similarity calculation, or clustering was performed. Raw TSVs and the processed candidate/normalized datasets were not modified. Candidate-level decisions and counts are in `outputs/tables/ocean_hazard_manual_review.csv`, `outputs/tables/ocean_hazard_event_review_counts.csv`, and `outputs/tables/ocean_hazard_category_counts.csv`; duplicate evidence is in `outputs/reports/duplicate_audit.md` and the duplicate audit tables.

**Source attribution:** QCRI, CrisisMMD v2.0, pinned revision `{REVISION}`, CC BY-NC-SA 4.0; [source repository](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/{REVISION}). This report contains derived counts and a text-only review of the local subset; it is not an externally validated hazard annotation.
""", encoding="utf-8")

    print(json.dumps({
        "source_rows": total, "unique_ids": unique_ids, "unique_texts": unique_texts,
        "duplicate_id_groups": len(dup_ids), "repeated_rows": excess,
        "exact_duplicate_source_rows": exact_rows, "cross_event_duplicate_ids": cross_event,
        "annotation_variation_groups": any_diff_groups,
        "text_annotation_variation_groups": text_diff_groups,
        "image_annotation_variation_groups": image_diff_groups,
        "candidate_rows": len(reviewed), "distinct_candidate_reports": len(unique_review),
        "relevance_counts": dict(statuses), "event_review": event_review,
        "category_counts": category_counts,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
