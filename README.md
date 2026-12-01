# Ocean Hazard Similarity Analysis

This academic unsupervised-learning project is intended to compare cosine
similarity, Euclidean distance, and Jaccard similarity for grouping
crowdsourced ocean hazard reports.

The repository includes **Phase 1 initialization**, **Phase 2 validation**,
Phase 3A leakage analysis, and acquisition/inspection workflows for HumAID,
CrisisMMD v2.0, CrisisLex T26/T6, and the Disaster Tweet Corpus 2020. Local
source and processed data are git-ignored and are not distributed with the
repository.

## Phase 3B experimental tracks

Track A is exploratory all-corpus clustering. It compares word TF-IDF, char
TF-IDF, cosine, Euclidean with L2 normalization/dense SVD, and Jaccard binary
n-gram similarity across `k = 3, 5, 8, 12`. It does not claim held-out
generalization. Human labels and source provenance are used only for post-hoc
alignment diagnostics, never as clustering inputs.

Track B is leakage-controlled relevance evaluation. It uses
`leakage_group_id` with `GroupKFold`, logistic regression, and LinearSVC.
The Chile and USGS leakage groups receive leave-one-group-out sensitivity
evaluation. The existing 565-train / 121-validation / 121-test row-stratified
corpus files remain available only as an **in-distribution (row-stratified)
reference benchmark — NOT event- or group-isolated generalization splits**.

The deterministic audit metadata is written by:

```powershell
python -m src.data.leakage_groups
python -m src.models.track_a_clustering
python -m src.models.track_b_grouped_eval
```

`template_family` distinguishes USGS automated alerts, Costa Rica 2012
warning-news headlines, and standard reports. `leakage_group_id` combines
cross-folder USGS alerts into one audit unit and otherwise uses the source
NDJSON stem. These columns add metadata only; they do not alter the 807 source
texts or human annotations.

## Quickstart: Run Locally or Launch Interactive Demo

Use the project virtual environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m src.data.leakage_groups
python -m src.models.track_a_clustering
python -m src.models.track_b_grouped_eval
python -m pytest -v
python src/visualization/generate_unsupervised_figures.py
streamlit run app.py
```

The Streamlit explorer and figure generator read the local processed
gold-standard data and saved Track A/Track B reports. They do not download or
alter the source corpus. The 565/121/121 splits are
**in-distribution (row-stratified) reference splits — NOT event- or
group-isolated generalization splits**.

## Project structure

```text
Ocean-Hazard-Similarity-Analysis/
├── config/                 # Experiment settings
├── data/
│   ├── DATASET_README.md   # Normalized schema, provenance, and data handling
│   ├── DATASET_SOURCE_REGISTRY.csv # Source facts, verification states, unknowns
│   ├── HUMAID_SCHEMA_MAPPING.csv # Source-to-normalized field mapping
│   ├── CRISISMMD_SCHEMA_MAPPING.md # CrisisMMD source-to-normalized mapping
│   ├── external/           # External data (not included)
│   ├── processed/          # Local derived data (git-ignored)
│   └── raw/                # Local originals (git-ignored; keep unchanged)
├── notebooks/              # Future exploratory notebooks
├── outputs/
│   ├── figures/            # Generated figures
│   ├── reports/            # Generated reports
│   └── tables/             # Generated tables
├── src/
│   ├── clustering/         # Future clustering components
│   ├── data/               # Validation and dataset acquisition/inspection tooling
│   ├── evaluation/         # Future evaluation components
│   ├── features/           # Future feature components
│   ├── preprocessing/      # Future preprocessing components
│   ├── similarity/         # Future similarity components
│   └── visualization/      # Presentation figure generation
├── tests/                  # Automated tests
├── scripts/                # Acquisition, inspection, and validation CLIs
├── app.py                  # Local interactive Streamlit explorer
├── main.py                 # Project initialization entry point
├── requirements.txt        # Python dependencies
└── .env.example            # Placeholder for future environment settings
```

Raw datasets should remain unchanged. Verified event labels, if available in a
future dataset, must be reserved for external evaluation and must not be used
as clustering input. The selected CrisisMMD raw subset is local and
git-ignored; no synthetic data or analysis results have been generated.

## Requirements

Python 3.11 or a compatible version is recommended.

### Create and activate a virtual environment on Windows

From the project directory, run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
```

### Install dependencies

With the environment activated:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Initialize the project

From the project directory:

```powershell
python main.py
```

An alternate experiment configuration can be supplied with `--config`. Paths
in the configuration are relative to the project directory:

```powershell
python main.py --config config/experiment.json
```

The entry point creates the configured data and output directories if they do
not yet exist, then logs successful initialization. It does not download,
modify, or generate datasets.

## Validate a raw dataset

Read [data/DATASET_README.md](./data/DATASET_README.md) and document candidate
provenance in [data/DATASET_SOURCE_REGISTRY.csv](./data/DATASET_SOURCE_REGISTRY.csv)
before using any dataset. Place the original CSV unchanged under `data/raw/`,
then run from the project directory:

```powershell
python -m scripts.validate_dataset data/raw/your_dataset.csv
```

The validator reads fields as text, reports schema and data-quality findings,
and writes `outputs/reports/validation_<filename>.md`. It never edits or
removes records from the source CSV. Exit code `0` indicates required checks
passed, `1` indicates validation findings, and `2` indicates the input could
not be read or processed. Optional metadata gaps are reported without failing
validation. No clustering features are built from hazard or verified-event
labels.

## HumAID acquisition and inspection

HumAID is a **general disaster Twitter dataset**, not an ocean-hazard-specific
corpus. The Hugging Face repository currently lists 19 event configurations
and 76,484 examples in its event split metadata. The repository metadata and
dataset card disagree on the exact Creative Commons license (CC BY-NC-SA 4.0
vs. CC BY-NC 4.0). Review the current license, publisher terms, and
source-platform restrictions before downloading or using it. The CLI requires
explicit confirmation that this review has happened; that flag does not
resolve the conflict or provide permission.

Acquire selected event subsets and optional splits from the pinned HF commit:

```powershell
python -m scripts.acquire_humaid --event hurricane_florence_2018 --event cyclone_idai_2019 --confirm-license-review
```

The command prints the new bundle path under `data/raw/humaid/`. Original JSON
files are copied byte-for-byte; the bundle also includes a manifest with the
revision, acquisition time, selected events/splits, and checksums. Existing
bundles are never overwritten. The acquisition utility uses Hugging Face
Hub's file download interface rather than converting the files, preserving
the original JSON bytes. Repeat `--split train`, `--split dev`, or
`--split test` to limit splits; omitting `--event` selects all documented
event subsets.

Inspect the local bundle (replace `<bundle-directory>` with the path printed
by acquisition):

```powershell
python -m scripts.inspect_humaid_events data/raw/humaid/<bundle-directory>
python -m scripts.assess_humaid_relevance data/raw/humaid/<bundle-directory>
```

The event report summarizes counts, available fields, missingness, duplicate
IDs/text, and limited text samples. The separate relevance report searches
report text for ocean-hazard terms and emits manual-review candidates only.
It does not determine relevance from event names, assign hazard labels, remove
records, or use humanitarian labels as clustering input. HumAID itself has
not been downloaded or inspected.

The current CrisisBench source page was not reachable during source review;
its component datasets and license/usage restrictions remain unverified. It
is not recommended until each component's provenance, license, attribution
requirements, and actual ocean-hazard relevance are confirmed. See the
[source registry](./data/DATASET_SOURCE_REGISTRY.csv) and
[dataset handling guide](./data/DATASET_README.md) for limitations.

## CrisisMMD v2.0 subset acquisition and inspection

Four event-specific TSVs have been acquired from
[QCRI/CrisisMMD](https://huggingface.co/datasets/QCRI/CrisisMMD) at revision
`10a5626ba112ab9c50369c473a2062bcf205d708`. The source card, current
repository metadata, and the included license legal-code file agree on **CC
BY-NC-SA 4.0**. The license requires non-commercial use, attribution and
license/source notices when sharing, indication of modifications, and
ShareAlike terms for shared adaptations. Review any platform and third-party
rights separately. This project does not redistribute the raw dataset.

In a fresh workspace, after reviewing the terms, use:

```powershell
python -m scripts.acquire_crisismmd --confirm-license-review
python -m scripts.inspect_crisismmd
```

The acquisition command retrieves only the four approved TSVs and refuses to
overwrite an existing raw directory. The inspection command creates normalized
data, a keyword-candidate CSV, and event/validation reports; it also refuses to
overwrite existing outputs. See [the dataset handling guide](./data/DATASET_README.md)
and [CrisisMMD schema mapping](./data/CRISISMMD_SCHEMA_MAPPING.md).
It exits with status `1` when validation finds quality issues; for this subset,
the reported duplicate tweet IDs/texts are preserved rather than deleted.

The acquired files contain 14,516 image-associated rows across four events.
Repeated tweet IDs and texts are preserved, not deduplicated. Source
humanitarian/informativeness annotations are not ocean-hazard labels or
clustering features. The event names are external-evaluation metadata only.
Keyword matches are unverified leads for manual review; the dataset is not
claimed to be ocean-hazard-specific.

To investigate repeated tweet IDs and text-review the keyword candidates, run:

```powershell
python -m scripts.audit_crisismmd_research
```

This audit reads the four original TSVs and the existing candidate CSV without
changing either. It writes duplicate and candidate-review tables under
`outputs/tables/`, plus duplicate, manual-review, and dataset-suitability
reports under `outputs/reports/`. Duplicate image-associated rows and their
annotations are retained; report-level counts group by tweet ID. Candidate
classifications are text-only and are not independently verified labels.

## CrisisLex T26/T6 priority-event investigation

The official [CrisisLex collection page](https://crisislex.org/data-collections.html)
links to the [CrisisLex GitHub repository](https://github.com/sajao/CrisisLex).
The selected v1.0 releases cover six requested T26 events and three requested
T6 events. In the acquired files, T26 contains **6,248 text-bearing labeled
records** alongside 53,066 distinct event IDs, 46,818 of which have no text in
the release. T6 contains **30,072 text-bearing labeled records**; its archive
does not provide full event-wide ID-only lists. Those event/ID totals are not
the number of text reports.

The repository root MIT license describes the “Software”; the collection page
does not specify a separate tweet-text license or resolve platform terms. The
acquisition command therefore requires explicit operator confirmation of
non-commercial academic permission and records the permission notes. Confirm
publisher/platform terms before redistributing any text. Original ZIPs are
preserved under `data/raw/crisislex/`; no tweet IDs are hydrated.

Run:

```powershell
python -m scripts.acquire_crisislex --confirm-academic-permission --permission-notes "Record the permission source"
python -m scripts.inspect_crisislex
```

The inspection writes a normalized text dataset and keyword candidates for
manual review only. Keyword matches are not confirmed ocean hazards, and
T26/T6 humanitarian or event-related annotations must not be clustering
features. See [CrisisLex schema mapping](./data/CRISISLEX_SCHEMA_MAPPING.md),
[dataset inspection report](./outputs/reports/crisislex_dataset_inspection.md),
and [CrisisMMD/CrisisLex comparison](./outputs/reports/crisismmd_crisislex_comparison.md).

## Disaster Tweet Corpus 2020 acquisition and ocean-hazard review

The official [Zenodo record](https://zenodo.org/records/3713920) publishes
version 1.0.0 under CC BY 4.0 and requests citation of Wiegmann et al. (2020),
“Analysis of Filtering Models for Disaster-Related Tweets,” Proceedings of
the 17th ISCRAM. The record describes 48 disasters across 10 types. The
acquisition module downloads only the 7.8 MB incident-tweet archive, verifies
its official MD5 and SHA-256, preserves the ZIP and extracted files, and writes
a checksum manifest. It does not download the 194.7 MB tranquil-tweet archive
or hydrate tweet IDs.

Run from the project directory:

```powershell
python -m scripts.acquire_disaster_tweet_corpus
python -m scripts.inspect_disaster_tweet_corpus data\raw\disaster_tweet_corpus_2020\zenodo-3713920-v1.0.0
python -m scripts.finalize_disaster_tweet_corpus
```

Inspection found 163,718 records, 160,567 unique non-empty tweet IDs,
159,237 unique exact texts, and no missing text. It also found 391
repeated-ID excess rows and 4,481 repeated-text excess rows. The
`relevance` annotation is disaster relevance, not ocean-hazard relevance, and
must not be used as a clustering feature.

The 807-row legacy candidate file contains prior labels and explanations, but
has no auditable reviewer identity, review date, or annotation procedure.
Their origin is unknown, so they are retained as provisional context and not
human-verified ground truth. The 807 source records (801 IDs and 6 rows
without IDs) have since completed human review; the human decisions, not the
legacy labels, form the gold-standard corpus below. The preparation command
creates a review queue with blank human fields, separate unreviewed and
human-verified candidate files, and an exact-text analytical view that retains
source references and annotations. It refuses to overwrite these outputs. See
the [annotation rubric](./outputs/reports/annotation_guidelines.md),
[readiness report](./outputs/reports/primary_dataset_readiness.md),
[event concentration analysis](./outputs/reports/event_concentration_analysis.md),
[legacy review audit](./outputs/reports/disaster_tweet_corpus_ocean_hazard_review.md),
and [four-dataset comparison and research decision](./outputs/reports/disaster_tweet_corpus_dataset_comparison.md).
The candidate subset is not exhaustive, and the 439 Chile-event legacy
confirmed labels are not independently validated; do not remove records only
because they originate from Chile.

After all 50 pilot annotations are signed off and all 757 remaining records
have been reviewed, generate the 807-row human-reviewed corpus and its
reproducible, relevance-stratified 70/15/15 train/validation/test splits with:

```powershell
python -m src.data.disaster_tweet_corpus_finalization
```

The command reads
`outputs/reports/pilot_50_human_review_finalized.csv` and
`data/processed/manual_review/remaining_757_annotation_queue.csv`. It validates
the canonical labels, review status, reviewer metadata, source-key uniqueness,
and absence of pilot/queue overlap before writing the combined corpus and
splits under `data/processed/disaster_tweet_corpus_2020/`. Distribution
summaries are written to `outputs/reports/ocean_hazard_gold_standard_summary.md`
and `.json`. Split generation uses seed 42 by default; `--seed` can select an
alternate seed. Existing outputs are not overwritten.

The GRIIDC [Deepwater Horizon social-media resource](https://data.griidc.org/data/R5.x287.000:0003)
currently lists methodology documentation, not the underlying tweet corpus.
The current custodian and an authorized access route are unverified. See the
comparison report and source registry before treating it as a dataset.

## Research scope

The intended comparison covers cosine similarity, Euclidean distance, and
Jaccard similarity. Track A provides exploratory all-corpus clustering only.
Track B provides leakage-controlled grouped evaluation. The existing
565/121/121 splits are **in-distribution (row-stratified) reference splits —
NOT event- or group-isolated generalization splits**.
