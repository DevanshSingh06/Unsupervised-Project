# 50-Report Human Annotation Audit (Post-Sign-off)

## 1. Executive summary

The human sign-off has been applied to a **new finalized copy**. All 50 rows
now contain reviewer ID `devansh_singh`, review date `2026-12-01`, and
canonical `human_reviewed` status. The reconciled working copy remains
pending; the finalized file passed the worksheet-aware validator with zero
errors.

The human-approved adjudications include:

- Three `Extreme Waves` values normalized to `Extreme waves/high surf`.
- Rip currents categorized as `Other ocean/coastal hazard`, with “Rip
  currents” in reviewer notes.
- The Costa Rica damaged fragment retained as Cannot determine, with blank
  category and Unclear context.
- The India “tidal surge” report assigned Other ocean/coastal hazard per the
  human-selected v2 disposition.
- The Mexico compressed headline retained as Possibly relevant / Tsunami /
  Actual occurrence with causal ambiguity documented.
- The New Orleans oil-spill anniversary set to Irrelevant with blank
  category, and the floodwater-to-sea report retained as Possibly relevant
  with blank category.
- Five automated USGS alert contexts set to Unclear.

Across all 50 rows, strict human-AI concordance is 38.00% for relevance,
42.00% for hazard-category sets, 96.00% for event context, and 0.00% for
exact agreement across all three. After case/alias normalization, those rates
are 94.00%, 78.00%, 96.00%, and 70.00%, respectively. AI proposals are
**not ground truth**; these figures measure human-AI concordance, not
independent inter-annotator reliability or correctness.

## 2. Dataset and protected-file integrity

Inputs and finalized outputs:

- [Original human worksheet](./pilot_50_human_review_worksheet.csv)
- [Original blank pilot](../../data/processed/manual_review/pilot_50.csv)
- [AI annotation proposals](./pilot_50_ai_annotation_proposals.csv)
- [Finalized pilot](./pilot_50_human_review_finalized.csv)
- [Recovery and sign-off audit log](./pilot_50_recovery_audit_log.csv)
- [Updated sign-off record](./pilot_50_adjudication_checklist.md)
- [v2 annotation guidelines](./annotation_guidelines.md)
- [Updated pilot instructions](./annotation_pilot_instructions.md)

The 50 records were reconciled using `(Source file, Source line number,
Original tweet text)`. Candidate IDs were restored from the original pilot
before sign-off; the 16 quote-prefixed values and the blank ID at
`tornado-joplin-2011.ndjson:1598` remain exactly as stored in that source.
The finalized CSV matches the original pilot's canonical 14-column schema.

SHA-256 checks before and after the task confirm the source worksheet, blank
pilot, and AI proposals were not modified:

| Protected input | SHA-256 | Result |
|---|---|---|
| `outputs/reports/pilot_50_human_review_worksheet.csv` | `8F1896DF1509D9719B04101B72B6EC04C3F9C19C8D78A8B4D85A58272DFC8473` | Unchanged |
| `data/processed/manual_review/pilot_50.csv` | `02D0C607B10D366AAD70AD21AB9A15C67351EADDE74200423BEC499A430591B6` | Unchanged |
| `outputs/reports/pilot_50_ai_annotation_proposals.csv` | `75C8FE80446B120E34A8C2654986390321A090CC114F9D41A33E944FAA8C02A7` | Unchanged |

No raw NDJSON or annotation queue files were modified.

## 3. Human sign-off and final labels

The finalized label counts are:

| Field | Final values |
|---|---|
| Human relevance | 29 Confirmed ocean/coastal hazard; 17 Irrelevant; 3 Possibly relevant; 1 Cannot determine |
| Human hazard category | 15 Tsunami; 11 Storm surge; 3 Extreme waves/high surf; 2 Other ocean/coastal hazard; 0 noncanonical categories |
| Event context | 14 Warning; 15 Actual occurrence; 7 Prediction; 7 General discussion; 6 Unclear; 1 Historical reference |
| Review status | 50 `human_reviewed` |
| Reviewer metadata | 50/50 reviewer ID `devansh_singh`; 50/50 date `2026-12-01` |

All Irrelevant reports have blank hazard categories. Sign-off field changes
were appended to the recovery audit log: **175 entries** covering reviewer
metadata, final status, category updates, adjudicated fields, and evidence
notes. The checklist now records the signed-off decisions.

## 4. Agreement method

Agreement percentage = (number of matching decisions / number of comparable
decisions) × 100.

“Raw” compares the finalized human values with the AI proposal values as
written. Hazard categories are compared as sets (category order is ignored),
but raw labels preserve spelling/capitalization. Normalized comparison:

- Maps AI relevance `Confirmed` to `Confirmed ocean/coastal hazard`.
- Case-folds canonical category spelling/capitalization.
- Treats AI `Not applicable` as an empty category set for comparison only.
- Does not count a noncanonical category as equivalent unless it is an
  explicitly stated comparison alias. There are no remaining
  `Extreme Waves` values in the finalized file.
- Does not treat AI proposals as adjudication or truth.

## 5. Post-sign-off human-AI concordance

### All 50 rows

| Decision | Raw agreement | Normalized agreement | Denominator |
|---|---:|---:|---:|
| Relevance | 19/50 = **38.00%** | 47/50 = **94.00%** | 50 |
| Hazard-category set | 21/50 = **42.00%** | 39/50 = **78.00%** | 50 |
| Event context | 48/50 = **96.00%** | 48/50 = **96.00%** | 50 |
| Exact agreement across all three | 0/50 = **0.00%** | 35/50 = **70.00%** | 50 |

### Comparable hazard-category subset

For category-only agreement, exclude rows where both normalized category sets
are empty and the one row where the human category is blank but AI proposes
Tsunami (`earthquake-costarica-2012.ndjson:74`). This leaves 31 comparable
category-bearing records:

- Raw hazard-category set agreement: 21/31 = **67.74%**
- Normalized hazard-category set agreement: 21/31 = **67.74%**
- Exact agreement across all three fields: 0/31 = **0.00%** raw and 18/31 =
  **58.06%** normalized

### Breakdown by human relevance

Counts are matching decisions over the group size. The relevance column shows
raw / normalized agreement; hazard categories show raw / normalized set
agreement; context has no normalization alias.

| Human relevance | N | Relevance raw / normalized | Category raw / normalized | Context |
|---|---:|---:|---:|---:|
| Confirmed ocean/coastal hazard | 29 | 0/29 / 28/29 | 19/29 / 19/29 | 28/29 |
| Possibly relevant | 3 | 2/3 / 2/3 | 2/3 / 3/3 | 2/3 |
| Irrelevant | 17 | 16/17 / 16/17 | 0/17 / 17/17 | 17/17 |
| Cannot determine | 1 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 |

### Context breakdown

| Human event context | N | Matching AI context |
|---|---:|---:|
| Warning | 14 | 14/14 |
| Unclear | 6 | 6/6 |
| General discussion | 7 | 7/7 |
| Actual occurrence | 15 | 13/15 |
| Prediction | 7 | 7/7 |
| Historical reference | 1 | 1/1 |

### Category set-overlap (Jaccard)

For each row, **Jaccard = |Human categories ∩ AI categories| /
|Human categories ∪ AI categories|** after the stated normalized category
mapping. Rows with an empty union are excluded, not assigned a perfect score.
Across the 32 non-empty unions, mean Jaccard is **0.8125**. The 10 rows with
multiple categories on at least one side have mean Jaccard **0.5000**:

| Source reference | Jaccard |
|---|---:|
| `hurricane-hagupit-2014.ndjson:272` | 0.50 |
| `hurricane-irma-2017.ndjson:519` | 0.50 |
| `hurricane-maria-2017.ndjson:518` | 0.50 |
| `hurricane-pam-2015.ndjson:101` | 0.50 |
| `hurricane-yolanda-2013.ndjson:583` | 0.50 |
| `hurricane-hagupit-2014.ndjson:1176` | 0.50 |
| `hurricane-irma-2017.ndjson:415` | 0.50 |
| `hurricane-maria-2017.ndjson:57` | 0.50 |
| `hurricane-pam-2015.ndjson:58` | 0.50 |
| `hurricane-sandy-2012.ndjson:2170` | 0.50 |

## 6. Remaining normalized disagreements

The remaining differences are recorded here as areas of human-AI
disagreement—not as human errors. AI confidence is uncalibrated.

### Relevance (3)

| Source reference | Human | AI proposal | Confidence |
|---|---|---|---|
| `flood-india-2014.ndjson:504` | Confirmed ocean/coastal hazard | Possibly relevant | Low |
| `flood-india-2014.ndjson:3579` | Irrelevant | Possibly relevant | Low |
| `earthquake-mexico-2017.ndjson:847` | Possibly relevant | Confirmed | Medium |

### Hazard category (11)

| Source reference | Human category | AI proposal | Confidence |
|---|---|---|---|
| `hurricane-hagupit-2014.ndjson:272` | Storm surge | Storm surge; Tropical cyclone coastal impact | Medium |
| `hurricane-irma-2017.ndjson:519` | Storm surge | Storm surge; Tropical cyclone coastal impact | High |
| `hurricane-maria-2017.ndjson:518` | Extreme waves/high surf | Extreme waves/high surf; Tropical cyclone coastal impact | Medium |
| `hurricane-pam-2015.ndjson:101` | Extreme waves/high surf | Extreme waves/high surf; Tropical cyclone coastal impact | Medium |
| `hurricane-yolanda-2013.ndjson:583` | Storm surge | Storm surge; Tropical cyclone coastal impact | High |
| `hurricane-hagupit-2014.ndjson:1176` | Storm surge | Storm surge; Tropical cyclone coastal impact | Medium |
| `hurricane-irma-2017.ndjson:415` | Storm surge | Storm surge; Tropical cyclone coastal impact | High |
| `hurricane-maria-2017.ndjson:57` | Other ocean/coastal hazard | Other ocean/coastal hazard; Tropical cyclone coastal impact | Medium |
| `hurricane-pam-2015.ndjson:58` | Storm surge | Storm surge; Tropical cyclone coastal impact | High |
| `hurricane-sandy-2012.ndjson:2170` | Storm surge | Storm surge; Tropical cyclone coastal impact | High |
| `earthquake-costarica-2012.ndjson:74` | *(blank)* | Tsunami | Low |

The cyclone disagreements reflect the human's choice not to add the broad
`Tropical cyclone coastal impact` label where a physical hazard is already
named. The v2 rubric makes that category additive only when the text
explicitly links a cyclone to a coastal effect; these rows remain different
from the AI's two-category proposals.

### Event context (2)

| Source reference | Human | AI proposal | Confidence |
|---|---|---|---|
| `flood-india-2014.ndjson:504` | Actual occurrence | Unclear | Low |
| `flood-queensland-2013.ndjson:2` | Actual occurrence | General discussion | Medium |

## 7. Validation and tests

### Finalized pilot validator

Command:
`python -m scripts.validate_annotation_pilot --mode reconciled outputs/reports/pilot_50_human_review_finalized.csv`

Result: **exit code 0**; `validation_passed: true`; 50 rows checked; exact
schema matches; source row count 50; no source mismatches, duplicate IDs,
invalid labels/categories/statuses, Irrelevant-category violations, or
errors; 0 pending rows; 0 missing reviewer IDs; 0 missing review dates.

### Original blank-pilot validator

Command: `python -m scripts.validate_annotation_pilot`

Result: **exit code 0**; `validation_passed: true`; 50 original-pilot rows
checked; zero schema/value/source errors. This default-mode result applies to
the untouched blank pilot, not the finalized copy.

### Test suite

Command: `python -m pytest`

```text
46 passed in 1.51s
```

## 8. Final status and guardrails

The signed-off 50-row pilot is finalized and validator-clean. Human-AI
agreement remains a concordance measure only; no AI proposal was treated as
ground truth. The original worksheet, blank pilot, and AI proposals have
matching pre/post SHA-256 hashes. The remaining 757 records were not
prepared, and Phase 3 was not started. Do not proceed until explicitly
approved.
