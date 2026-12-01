# CrisisMMD dataset suitability for ocean-hazard similarity research

## Counted evidence

Counts distinguish image-associated source records from unique tweet/report IDs. Duplicate source rows were not removed. Candidate relevance counts are unique tweet IDs; the candidate CSV retains all source rows.

| Measure | Count | Basis |
|---|---:|---|
| Original source records | 14,516 | All four TSVs |
| Unique report IDs | 12,838 | Exact `tweet_id` uniqueness |
| Unique report texts | 12,838 | Exact `tweet_text` uniqueness; no normalization |
| Keyword candidate rows | 47 | Existing candidate CSV, image-associated rows |
| Distinct candidate reports | 46 | Candidate rows grouped by tweet ID |
| Confirmed relevant reports | 37 | Text-only manual review |
| Potentially relevant reports | 7 | Needs further context |
| Cannot determine | 2 | Text does not resolve relevance |
| Irrelevant candidates | 0 | Text-only manual review |

The 37 confirmed reports are **0.29% of the 12,838 unique reports** (0.25% of source rows). The 46 candidates are a keyword-screened subset, not exhaustive relevance annotations; false negatives are possible.

## Event-wise relevance counts (distinct report IDs)

| Event | Confirmed relevant | Potentially relevant | Cannot determine | Irrelevant |
|---|---:|---:|---:|---:|
| `hurricane_harvey` | 2 | 1 | 1 | 0 |
| `hurricane_irma` | 9 | 3 | 1 | 0 |
| `hurricane_maria` | 26 | 3 | 0 | 0 |
| `srilanka_floods` | 0 | 0 | 0 | 0 |

## Hazard-category counts

Category counts are distinct reports and may overlap because multiple categories are allowed. Confirmed, possible, and undetermined content is separated.

| Category | Confirmed | Possibly relevant | Cannot determine | Irrelevant |
|---|---:|---:|---:|---:|
| Coastal flooding | 1 | 0 | 0 | 0 |
| Storm surge | 19 | 2 | 2 | 0 |
| Tsunami | 0 | 2 | 0 | 0 |
| Oil spills | 0 | 1 | 0 | 0 |
| Harmful algal blooms | 0 | 0 | 0 | 0 |
| Rogue waves | 0 | 0 | 0 | 0 |
| Extreme ocean conditions | 18 | 2 | 0 | 0 |
| Other coastal/ocean hazards | 5 | 0 | 0 | 0 |

No reviewed candidate supports harmful algal blooms or rogue waves. Tsunami candidates are warning/headline mentions only; neither confirms an actual tsunami. No candidate confirms an oil spill. Confirmed reports mainly concern storm surge, rough/high surf, large waves, and rip currents.

## Suitability decision

**Recommendation B — CrisisMMD can be used as a supplementary dataset, but another ocean-hazard dataset is needed.**

CrisisMMD contributes a small set of useful text-supported reports (**37 confirmed among 12,838 unique source reports**), including storm-surge alerts and dangerous-surf/rip-current reports. Coverage is heavily concentrated in Maria (26 confirmed) and Irma (9), with only 2 confirmed Harvey reports and none from Sri Lanka floods. The remaining candidates include 7 requiring context and 2 that cannot be assessed from text alone. The 47-row keyword result is not representative and cannot establish overall recall. These constraints do not support CrisisMMD as the primary dataset for broad ocean-hazard similarity comparisons.

Use CrisisMMD as a supplementary disaster-report source or exploratory subset. For primary analysis, acquire and document a purpose-built coastal/ocean-hazard corpus with substantially more directly relevant reports and appropriate permissions and metadata. Verify provenance, licensing/platform terms, actual report content, required metadata, and duplicate structure before selection.

## Research guardrails and outputs

No text preprocessing, vectorization, similarity calculation, or clustering was performed. Raw TSVs and the processed candidate/normalized datasets were not modified. Candidate-level decisions and counts are in `outputs/tables/ocean_hazard_manual_review.csv`, `outputs/tables/ocean_hazard_event_review_counts.csv`, and `outputs/tables/ocean_hazard_category_counts.csv`; duplicate evidence is in `outputs/reports/duplicate_audit.md` and the duplicate audit tables.

**Source attribution:** QCRI, CrisisMMD v2.0, pinned revision `10a5626ba112ab9c50369c473a2062bcf205d708`, CC BY-NC-SA 4.0; [source repository](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/10a5626ba112ab9c50369c473a2062bcf205d708). This report contains derived counts and a text-only review of the local subset; it is not an externally validated hazard annotation.
