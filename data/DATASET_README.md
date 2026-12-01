# Dataset schema and handling

This project uses a normalized CSV schema for documented crowdsourced
reports. The repository does not distribute source data. This workspace has
local, git-ignored CrisisMMD and CrisisLex raw and processed files; see the
source registry and dataset-specific notes below. The validator does not
collect, synthesize, modify, or remove source records.

## Expected structure

The CSV header uses these field names. Required columns must be present;
optional columns may be omitted or empty when the source does not provide
them. Keep identifiers and source text as supplied by the source.

| Column | Required? | Meaning |
| --- | --- | --- |
| `report_id` | Yes | Stable identifier for this report, unique within the normalized dataset. |
| `report_text` | Yes | Original report text, not an event label or a generated summary. |
| `source_dataset` | Yes | Dataset or collection name identifying the report's provenance. |
| `timestamp` | No | Original report timestamp, with timezone information where available. |
| `location` | No | Location information supplied by the source. |
| `platform` | No | Platform or service on which the report appeared. |
| `hazard_category` | No | Source-provided hazard label, if available; reserve for external evaluation, not clustering input. |
| `verified_event_id` | No | Source-provided event association, if available; reserve for external evaluation, not clustering input. |
| `source_url` | No | URL to the source dataset or report, where available and permitted. |
| `language` | No | Source-provided language code or name, when available. |

`report_id`, `report_text`, and `source_dataset` are required for validation.
All other fields are optional metadata. A missing optional column or value is
reported but does not, by itself, make a dataset invalid. The validator also
accepts additional source-specific columns and does not change them.

Example header (no records are supplied):

```csv
report_id,report_text,timestamp,location,platform,hazard_category,verified_event_id,source_dataset,source_url,language
```

## Provenance and source registry

Before using a dataset, document its exact official source URL, publisher,
retrieval date, source-dataset version, applicable license, attribution
requirements, and any access, redistribution, or research-use restrictions.
Record only fields and record counts confirmed from the source's documentation
or files. Do not infer ocean-hazard specificity or social-media origin from a
general disaster dataset. Review applicable terms and permissions before
acquisition or use; this project does not scrape websites.

Use `DATASET_SOURCE_REGISTRY.csv` to track candidate sources. The HumAID entry
separates verified Hugging Face metadata from unresolved points. The CrisisMMD
entry records the verified repository/card license and the locally acquired
subset. The CrisisBench entry marks unavailable information as unverified.
Component datasets must be checked separately; a shared benchmark name does
not imply shared licensing.

## Storage and preservation

- Store source files exactly as obtained in `data/raw/`. Treat them as
  immutable; do not normalize, relabel, or overwrite them.
- Store normalized or otherwise transformed copies in `data/processed/`.
  Document transformation steps, field mappings, and links back to the raw
  source/version. Keep the transformation reproducible.
- Store independently obtained supporting files in `data/external/`, with
  provenance and license details.
- Do not commit data unless its license and project policy explicitly allow it.
  The repository ignores data files by default.
- Save validation reports in `outputs/reports/`; a report describes findings
  and does not imply that any records have been corrected or removed.

## Licensing and attribution

For each dataset, preserve the license or terms URL and the license/version
text where permitted, required citation, publisher attribution, retrieval date,
and restrictions on redistribution, derivative data, and publication. If the
license is unclear or incompatible with the intended use, do not use or
redistribute the data until permission is resolved. A public URL alone does
not establish permission to scrape, download, or reuse content.

### HumAID

The Hugging Face repository is published as `QCRI/HumAID-events`. Its repository
metadata currently declares **CC BY-NC-SA 4.0**, while the licensing section of
the same dataset card states **CC BY-NC 4.0**. Treat this as an unresolved
conflict. Confirm the applicable license with QCRI and review platform/source
restrictions before acquiring, using, redistributing, or publishing any report
text. The Hugging Face API reports the repository as public and ungated at the
pinned revision, but public availability is not a license grant. The
acquisition command therefore requires operator confirmation that current
license and platform terms were reviewed; that flag does not resolve or
override the conflict.

The HF card describes English tweets collected across 19 natural-disaster
events from 2016 through 2019, with 11 humanitarian `class_label` categories.
The per-event split counts displayed by the card sum to 76,484 reports; this
is a published source count, not a local count or an ocean-hazard count. The
HF viewer shows `tweet_id`, `tweet_text`, and `class_label`, while the card's
Data Fields section documents only `tweet_text` and `class_label`. Confirm
actual fields with the acquired files. The mapping is documented in
`HUMAID_SCHEMA_MAPPING.csv`.

The citation shown on the HF card is:

> Alam, F.; Qazi, U.; Imran, M.; Ofli, F. (2021). “HumAID:
> Human-Annotated Disaster Incidents Data from Twitter.” Proceedings of the
> Fifteenth International AAAI Conference on Web and Social Media (ICWSM '21).
> [Paper](https://ojs.aaai.org/index.php/ICWSM/article/view/18116).

Do not treat `class_label` as an ocean-hazard category. It is a humanitarian
label and must not enter clustering features. Preserve it only as a separate,
clearly named evaluation-only field if the research protocol permits.

### CrisisBench

The supplied QCRI Crisis Datasets & Benchmarks page was unavailable during
verification. Its component datasets, fields, sizes, social-media coverage,
ocean-hazard coverage, licenses, and citations remain unverified. Do not
acquire or recommend a component until its official source, license, platform
terms, attribution, and actual contents have been independently checked.

## HumAID acquisition and inspection

The acquisition utility downloads selected event/split JSON source files from
the Hugging Face dataset repository at a pinned commit using `huggingface_hub`.
It copies JSON bytes unchanged into a new `data/raw/humaid/` bundle and writes
an acquisition manifest with the commit, UTC acquisition time, selected
subsets, sizes, and SHA-256 checksums. Existing bundles are never overwritten.
It does not bypass access restrictions or fall back to another source. A
failed download does not publish a partial bundle.

After confirming current terms, run from the project directory:

```powershell
python -m scripts.acquire_humaid --event hurricane_florence_2018 --event cyclone_idai_2019 --confirm-license-review
```

By default all three source splits (`train`, `dev`, `test`) are acquired for
the selected events. Repeat `--split` to select a subset. Without `--event`,
all 19 documented event configurations are selected. Record the printed
bundle path; its directory name identifies the pinned revision and selected
subset. Repeating the same acquisition refuses to overwrite the existing
bundle.

Inspect an acquired bundle without modifying it:

```powershell
python -m scripts.inspect_humaid_events data/raw/humaid/<bundle-directory> --event hurricane_florence_2018
python -m scripts.assess_humaid_relevance data/raw/humaid/<bundle-directory> --event hurricane_florence_2018
```

The event report shows counts, fields, missing values, duplicate counts, and
small text samples. It deliberately leaves event relevance unassessed. The
separate relevance report searches report text for candidate terms covering
coastal flooding, storm surge, tsunami, oil spills, harmful algal blooms,
rogue waves, and extreme ocean conditions. A term match is only a
manual-review lead, not a verified hazard classification. Event names (even
ones containing “hurricane” or “flood”), humanitarian labels, and keyword
matches are insufficient evidence to classify a report as ocean-related.
Neither script deletes or deduplicates source rows.

The mapping helper maps `tweet_id` to `report_id` and `tweet_text` to
`report_text` when those source columns exist. It leaves unsupported fields
missing, sets `source_dataset` from repository/commit provenance, and preserves
`class_label` separately as `source_class_label`. It does not derive locations,
timestamps, report URLs, hazard categories, verified event IDs, or per-report
language. Duplicate rows remain in their original order.

## CrisisMMD v2.0 selected event TSVs

The four selected original files are stored under `data/raw/crisismmd/` and
were acquired from `QCRI/CrisisMMD` at commit
`10a5626ba112ab9c50369c473a2062bcf205d708`. The local acquisition manifest
records UTC acquisition time, source URLs, sizes, and SHA-256 checksums. Only
these files were downloaded; images and other event files were not acquired.
The source card, repository metadata, and included
`licenses_by-nc-sa_4.0_legalcode.txt` consistently identify **CC BY-NC-SA 4.0**.

This license permits non-commercial use under its conditions. When sharing
licensed material, provide attribution, link to the source and license, retain
required notices, and indicate modifications. If adapted material is shared,
apply CC BY-NC-SA 4.0 or a compatible license. The legal code does not itself
resolve possible third-party rights in tweet content or platform restrictions.
This project will not redistribute the raw dataset. The required CrisisMMD
citations and source terms are documented in the dataset source registry.

Run from the project directory (on an installation with the project venv):

```powershell
python -m scripts.acquire_crisismmd --confirm-license-review
python -m scripts.inspect_crisismmd
```

Acquisition is pinned to the recorded commit, downloads only the four
allow-listed TSVs, and refuses an existing `data/raw/crisismmd/` directory.
The confirmation flag records that the license review and non-commercial use
were acknowledged; it does not grant rights beyond the published license.

The selected source files contain 14,516 rows in total. The TSVs have 15
columns, including tweet text/ID, image associations, and humanitarian or
informativeness annotations. They have no timestamp, row-level location,
platform, language, or ocean-hazard category fields. Multiple source rows
share a tweet ID and text because records are image-associated; all rows are
preserved. Validation therefore reports duplicate IDs and exact texts rather
than silently dropping them.

The event-specific file names are supported by the source documentation and
are mapped to `verified_event_id` only as source event associations for
external evaluation. They are never clustering features. Humanitarian,
informativeness, and image-damage annotations are retained under
`source_annotation_*`; they are not hazard labels. The processed schema and
mapping rules are documented in `CRISISMMD_SCHEMA_MAPPING.md`.

The separate ocean-hazard keyword report and CSV identify manual-review
candidates only. They do not establish that a report is about an ocean hazard,
assign verified labels, or remove unrelated records.
The inspection command returns exit code `1` when the existing validator finds
quality issues (for this subset, duplicate report IDs/texts); it still writes
the normalized file and all reports. Existing outputs are never overwritten.

## CrisisLex T26/T6 selected event collections

The official CrisisLex v1.0 T26 and T6 archives were acquired at repository
revision `d67cddd51131dbb28842209014f67cffe359ff42` after the project operator
confirmed non-commercial academic permission for local inspection. The root
repository MIT license describes the “Software”; the official collection
documentation does not state a separate license for tweet text or resolve
platform terms. Record and verify applicable terms before redistribution.
Original ZIP archives are kept unchanged in `data/raw/crisislex/`, with SHA-256
checksums and source URLs in the acquisition manifest. No tweets were hydrated
from IDs.

The selected T26 text CSVs contain 6,248 non-empty labeled records. Their
separate full-period ID files contain 53,066 distinct IDs, 46,818 without text
in the released text files. The selected T6 files contain 30,072 non-empty
text records and no complete event-wide ID-only lists. Do not report the
published event/keyword/geo tweet totals as text records.

T26 informativeness, information-type, and source annotations and T6
on-topic/off-topic labels are evaluation/documentation metadata only. Event
identity is also metadata, not a clustering feature. The text is retained
without normalization; repeated rows and texts are not silently removed.
Ocean-hazard keyword matches are discovery leads only and remain pending
manual review. See `CRISISLEX_SCHEMA_MAPPING.md` and the generated comparison
and inspection reports for detailed counts and limitations.

## Disaster Tweet Corpus 2020 incident archive

The official [Zenodo record](https://zenodo.org/records/3713920) identifies
version 1.0.0, DOI `10.5281/zenodo.3713920`, and CC BY 4.0. It requests
citation of Wiegmann, Kersten, Klan, Potthast, and Stein (2020), “Analysis of
Filtering Models for Disaster-Related Tweets,” Proceedings of the 17th
ISCRAM. The record describes 48 disasters across 10 disaster types and
recommends citing the original source works as applicable.

The acquisition module downloads only the 7.8 MB incident-tweet ZIP. It
checks the official file size and MD5, preserves the original ZIP and
byte-identical extracted members under
`data/raw/disaster_tweet_corpus_2020/zenodo-3713920-v1.0.0/`, and records
SHA-256 checksums in `acquisition_manifest.json`. The 194.7 MB tranquil-tweet
archive was not downloaded. No tweet IDs were hydrated. The normalized
inspection copy is written separately under
`data/processed/disaster_tweet_corpus_2020/`.

The incident archive has 163,718 records, 160,567 unique non-empty IDs,
159,237 unique exact texts, and no missing text. Its `relevance` annotation
is whether a tweet relates to the named disaster, not whether it reports an
ocean hazard. Do not use it as an ocean-hazard class or clustering feature.
Repeated-ID, repeated-text, and exact-record duplicates are reported and
preserved. Of 391 repeated-ID pairs, 371 have differing stored text strings,
none differs in its source relevance annotation, and 22 IDs occur in multiple
event files; do not silently select a text variant.

The text-only screen found 807 candidate rows. The pre-existing candidate CSV
contains 642 rows labeled confirmed (638 IDs), 43 possibly relevant, 118
irrelevant, and 4 cannot determine, but its reviewer, date, and annotation
method are undocumented. Its earlier report's claim of completed human review
cannot be independently substantiated. The labels' origin is unknown; treat
them as unaudited provisional context, not human-verified ground truth. All 807 rows
(801 with IDs and 6 without IDs) await human review. The workflow and rubric
are documented in `outputs/reports/annotation_guidelines.md`; the queue is
`data/processed/manual_review/disaster_tweet_corpus_2020_annotation_queue.csv`.
Candidate screening is incomplete and its recall is unknown. The legacy
confirmed subset is highly concentrated in the Chile earthquake file; do not
exclude records on that basis alone. See
`outputs/reports/primary_dataset_readiness.md`,
`outputs/reports/event_concentration_analysis.md`, and the audited legacy
review report.

The finalization step keeps unreviewed candidates apart from the currently
empty human-verified dataset. It creates a separate exact-text analytical
view with all source references and source annotations retained per text;
conflicting annotations are explicitly flagged. Original rows are never
deleted, and near-duplicates are not automatically removed. Keep event names,
event labels, relevance labels, and hazard labels out of future clustering
features.

### Deepwater Horizon GRIIDC lead

The [GRIIDC record R5.x287.000:0003](https://data.griidc.org/data/R5.x287.000:0003)
describes a historical Twitter corpus obtained through a service provider,
but lists only a 9,295-byte methodology TXT file, not tweet records. The
record names Jaishree Beedasy, Thomas Chandler, Tim Slack, and Antonia
Samur-Zuniga but does not establish a current corpus custodian or grant access.
Its CC0 metadata applies only to the methodology deposit; the underlying
tweets' license and access terms are unknown. Contact GRIIDC support at
`help@griidc.org` to ask who currently holds the data and what authorized
access route, if any, is available. Do not treat the methodology document as
the corpus.

## Labels and research safeguards

Verified event IDs and hazard categories, when present, are metadata for
external evaluation only. Never include these fields in clustering features.
The validation report may summarize their availability and value counts; it
does not use them to group reports.
