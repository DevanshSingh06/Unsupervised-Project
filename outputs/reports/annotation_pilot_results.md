# Annotation pilot validation results

## Outcome

The pilot file is structurally and source-traceability valid, but it is **not
complete as a human annotation pilot**. All human annotation and reviewer
fields remain blank. No decisions can therefore be compared with the rubric,
and annotation quality or agreement cannot be assessed. No records are
human-verified.

## File and validation checks

The reviewer file contains **50 reports from all 24 source events**, with
1-3 reports per event. The legacy AI-assisted label and explanation were not
included in the pilot file. The original queue and source dataset were not
modified.

| Check | Result |
|---|---:|
| Pilot rows | 50 |
| Completed human annotations | 0 |
| Pending human annotations | 50 |
| Source events represented | 24 |
| Required fields present | Yes |
| Human reviewer labels entered | 0 |
| Reviewer notes entered | 0 |
| Reviewer IDs / dates entered | 0 / 0 |
| Rows awaiting human review | 50 |
| Invalid non-empty label/status values | 0 |
| Duplicate non-empty report IDs | 0 |
| Normalized-text mismatches | 0 |
| Original NDJSON text/identity mismatches | 0 |
| Source-reference mismatches or missing source files | 0 |

The validator passed its structural and provenance checks. Missing reviewer
entries are expected for this blank pilot and are reported as pending, not
treated as completed annotation.

### Entered label distributions

No human label values have been entered. The zero counts below describe
unfilled fields, not reviewed reports.

**Relevance labels**

| Human reviewer label | Count |
|---|---:|
| Confirmed ocean/coastal hazard | 0 |
| Possibly relevant | 0 |
| Irrelevant | 0 |
| Cannot determine | 0 |

**Hazard categories**

| Human hazard category | Count |
|---|---:|
| Tsunami | 0 |
| Storm surge | 0 |
| Coastal flooding | 0 |
| Extreme waves/high surf | 0 |
| Oil spill | 0 |
| Harmful algal bloom | 0 |
| Tropical cyclone coastal impact | 0 |
| Other ocean/coastal hazard | 0 |

**Event-context labels**

| Event-context label | Count |
|---|---:|
| Actual occurrence | 0 |
| Warning | 0 |
| Prediction | 0 |
| General discussion | 0 |
| Historical reference | 0 |
| Unclear | 0 |

## Rubric comparison and notes

There are no entered relevance labels, hazard categories, event contexts, or
reviewer notes to compare with the rubric. All 50 reviewer-note fields are
blank, so no ambiguous decisions were documented and no recurring reviewer
disagreements can be identified. The empty notes are not evidence that the
reports were unambiguous.

The sample text includes useful cases for testing rubric clarity, without
assigning labels here:

- tsunami warnings, cancelled alerts, no-threat statements, and estimated
  arrival times;
- tsunami as a metaphor or a music title, and boilerplate earthquake-alert
  text containing tsunami hashtags;
- oil spills in inland flood or rail-accident contexts versus explicit
  coastal/ocean impacts;
- flood water described as running into the sea and ambiguous “tidal surge”
  wording;
- storm-surge monitoring, protection planning, forecasts, and reports of
  impacts;
- Spanish-language text, garbled encoding, and truncated reports.

These are potential adjudication topics, not observed disagreements or
annotation outcomes.

## Cross-event comparison

All 24 source events are represented, but **every row is pending**, so there
are no annotation decisions to compare across events and no event-level
disagreement pattern to report. The text does expose useful cross-event
calibration cases: no-threat wording in Bohol (`earthquake-bohol-2013.ndjson`,
line 54) and Guatemala (`earthquake-guatemala-2012.ndjson`, line 79), a
tsunami warning in Costa Rica (`earthquake-costarica-2012.ndjson`, line 157),
and a warning being dropped in Chile (`earthquake-chile-2013.ndjson`, line
1906). These are examples to discuss during annotation, not assigned labels.

## Test results

The pilot validator passed. The full project test suite passed: **44 passed**.

## Full-review readiness

The pilot is **not yet satisfactory for deciding full-review readiness**:
it has not received human annotations. The remaining **757 source rows**
remain in the existing queue and were not split into a full-review batch.
Complete the 50 pilot annotations first, validate them, review disagreements,
and then decide whether to prepare the remaining records. Do not treat
unreviewed rows as verified.

See [annotation guideline improvements](./annotation_guideline_improvements.md)
for recommended clarifications before annotation begins.
