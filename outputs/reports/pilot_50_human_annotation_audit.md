# 50-Report Human Annotation Pilot Audit

## 1. Executive summary

The pilot contains 50 worksheet records covering 24 source events. The
worksheet and original pilot have the same 50 unique `(Source file, Source
line number)` references, and all 50 worksheet texts exactly match the
original pilot text. The AI proposal file also has 50 rows; because it does
not include source file/line fields, its records were uniquely aligned by
exact `(Source event, Original tweet text)` and then tied to the worksheet
source reference.

The worksheet is filled in, but it is **not ready for full-scale annotation**:

- All 50 statuses say `Reviewed`, rather than the canonical `human_reviewed`.
- All 29 confirmed relevance labels use the noncanonical shorthand `Confirmed`.
- All 16 Irrelevant rows use `Not applicable` instead of a blank hazard
  category.
- There are 16 additional noncanonical category entries: capitalization
  variants, shortened `Extreme Waves`, and `Rip Currents` (not a listed
  category).
- Reviewer ID and review date are absent from the worksheet schema, so neither
  is recorded for any row.
- 33 nonblank candidate IDs are rendered in scientific notation and no longer
  match the source ID string. The source-file/line key still resolves all
  records, including the one with a legitimately blank candidate ID.

On complete comparable records, strict human-AI agreement is 96.00% for
relevance, 50.00% for hazard category, 84.00% for event context, and 43.75%
for exact agreement across all three. Normalized figures are 96.00%, 65.62%,
84.00%, and 56.25%, respectively. These are comparison rates only, not
measures of annotation correctness.

## 2. Dataset and file integrity

Files examined:

- [Human review worksheet](./pilot_50_human_review_worksheet.csv)
- [AI annotation proposals](./pilot_50_ai_annotation_proposals.csv)
- [Original pilot CSV](../../data/processed/manual_review/pilot_50.csv)
- [Pilot instructions](./annotation_pilot_instructions.md)
- [Annotation guidelines](./annotation_guidelines.md)
- [Canonical taxonomy and pilot validation implementation](../../src/data/disaster_tweet_corpus_finalization.py)
- [Pilot validator implementation](../../src/data/annotation_pilot.py)
- [Validator CLI](../../scripts/validate_annotation_pilot.py)
- [Pilot tests](../../tests/test_annotation_pilot.py)

| File | Data rows | Key / integrity result |
|---|---:|---|
| Human worksheet | 50 | 50 unique source-file/line pairs |
| AI proposals | 50 | 50 unique event/text matches to worksheet |
| Original pilot | 50 | 50 unique source-file/line pairs |

The worksheet and pilot key sets match exactly (50/50). Worksheet text matches
the original pilot text on all 50 rows. Worksheet source file and line are
present on all rows, and the original pilot has a source-record reference on
all 50. AI proposals have no source-file/line columns; exact event/text
matching was unique for every worksheet row. One row has a blank candidate ID
in both worksheet and pilot and was correctly matched through its source
reference.

Candidate ID is not a safe reconciliation key here: 33 worksheet IDs are in
scientific notation and differ from the original pilot ID strings. The source
file/line references remain intact and were therefore used as the primary
record key. The worksheet itself does not carry the pilot's source dataset URL
or source-record-reference columns.

## 3. Human annotation completeness

| Field | Completed | Finding |
|---|---:|---|
| Human relevance decision | 50/50 | All filled; 29 use the shorthand `Confirmed` |
| Human hazard category | 50/50 | Filled, but all 16 Irrelevant rows use `Not applicable`; other taxonomy issues are detailed below |
| Event context | 50/50 | All values are canonical context labels |
| Reviewer notes | 50/50 | All contain notes |
| Review status | 50/50 | All say `Reviewed`, not canonical `human_reviewed` |
| Human reviewer ID | 0/50 | No column in the worksheet |
| Human review date | 0/50 | No column in the worksheet |

The 16 category entries on Irrelevant reports are not missing CSV values, but
they are incomplete relative to the instructions: category must be blank for
Irrelevant reports. The absent reviewer identity/date fields also prevent
verification of who reviewed the rows and when.

## 4. Canonical taxonomy validation

The allowed values were taken from
[disaster_tweet_corpus_finalization.py](../../src/data/disaster_tweet_corpus_finalization.py)
and the category-specific blank convention from
[annotation_guidelines.md](./annotation_guidelines.md).

### Relevance

- 29 rows say `Confirmed`; the canonical value is
  `Confirmed ocean/coastal hazard`. This shorthand is normalized only for the
  agreement calculation below; it remains a taxonomy issue in the worksheet.
- The other 21 relevance values use canonical labels: 16 `Irrelevant`, four
  `Possibly relevant`, and one `Cannot determine`.

### Hazard categories

- **16 Irrelevant rows:** `Not applicable` is not an allowed category and
  should be blank under the guidelines.
- **11 rows:** `Storm Surge` differs in capitalization from canonical
  `Storm surge`.
- **3 rows:** `Other Ocean/Coastal Hazard` differs in capitalization from
  canonical `Other ocean/coastal hazard`.
- **3 rows:** `Extreme Waves` is not canonical `Extreme waves/high surf`; this
  is a shortened label, not a capitalization-only variant.
- **1 row:** `Rip Currents` is not an allowed category. Rip currents may be
  documented under `Other ocean/coastal hazard` if judged relevant, with the
  specific hazard named in notes; this is not an automatic equivalence.

The `Cannot determine` report at
`earthquake-costarica-2012.ndjson:74` has category `Tsunami` and context
`General discussion`. Its text contains a tsunami-height-like fragment but is
severely corrupted; the note says the reviewer cannot establish whether a
threat or measurement occurred. The guidelines allow a category with
`Cannot determine` only when the hazard type itself is unambiguous. This
combination therefore needs adjudication; `Unclear` may also better represent
the unsupported context choice. No value has been changed.

### Event context and status

All 50 event-context values belong to the canonical set. All 50 status values
are `Reviewed`; this is invalid. The required canonical completed status is
`human_reviewed`.

## 5. Human-AI disagreements

AI outputs are proposals, not ground truth. Report identifiers below use the
stable `Source file:line` reference. Confidence is the proposal's stated
confidence, not a calibrated probability.

### Relevance disagreements (2)

| Report identifier | Source event | Human decision | AI proposal | AI confidence |
|---|---|---|---|---|
| `flood-india-2014.ndjson:504` | flood-india-2014 | Confirmed | Possibly relevant | Low |
| `earthquake-mexico-2017.ndjson:847` | earthquake-mexico-2017 | Possibly relevant | Confirmed | Medium |

### Hazard-category strict disagreements (16)

Strict comparison uses the original category strings. The five rows marked
**case-only normalization** become equal after case-folding; all other rows
remain disagreements after normalization. Category sets are compared without
reordering for strict comparison and as sets for normalized comparison.

| Report identifier | Source event | Human category | AI category proposal | AI confidence | Normalized result |
|---|---|---|---|---|---|
| `flood-india-2014.ndjson:504` | flood-india-2014 | Other Ocean/Coastal Hazard | Other ocean/coastal hazard | Low | Case-only normalization |
| `flood-queensland-2013.ndjson:2` | flood-queensland-2013 | Extreme Waves | Extreme waves/high surf | Medium | Still differs |
| `hurricane-hagupit-2014.ndjson:272` | hurricane-hagupit-2014 | Storm Surge | Storm surge; Tropical cyclone coastal impact | Medium | Still differs |
| `hurricane-irma-2017.ndjson:519` | hurricane-irma-2017 | Storm Surge | Storm surge; Tropical cyclone coastal impact | High | Still differs |
| `hurricane-maria-2017.ndjson:518` | hurricane-maria-2017 | Extreme Waves | Extreme waves/high surf; Tropical cyclone coastal impact | Medium | Still differs |
| `hurricane-pam-2015.ndjson:101` | hurricane-pam-2015 | Extreme Waves | Extreme waves/high surf; Tropical cyclone coastal impact | Medium | Still differs |
| `hurricane-yolanda-2013.ndjson:583` | hurricane-yolanda-2013 | Storm Surge | Storm surge; Tropical cyclone coastal impact | High | Still differs |
| `hurricane-hagupit-2014.ndjson:1176` | hurricane-hagupit-2014 | Storm Surge | Storm surge; Tropical cyclone coastal impact | Medium | Still differs |
| `hurricane-harvey-2017.ndjson:2410` | hurricane-harvey-2017 | Storm Surge | Storm surge | High | Case-only normalization |
| `hurricane-irma-2017.ndjson:415` | hurricane-irma-2017 | Storm Surge | Storm surge; Tropical cyclone coastal impact | High | Still differs |
| `hurricane-maria-2017.ndjson:57` | hurricane-maria-2017 | Rip Currents | Other ocean/coastal hazard; Tropical cyclone coastal impact | Medium | Still differs |
| `hurricane-pam-2015.ndjson:58` | hurricane-pam-2015 | Storm Surge | Storm surge; Tropical cyclone coastal impact | High | Still differs |
| `hurricane-sandy-2012.ndjson:2170` | hurricane-sandy-2012 | Storm Surge | Storm surge; Tropical cyclone coastal impact | High | Still differs |
| `hurricane-harvey-2017.ndjson:2920` | hurricane-harvey-2017 | Storm Surge | Storm surge | High | Case-only normalization |
| `tornado-oklahoma-2013.ndjson:4718` | tornado-oklahoma-2013 | Storm Surge | Storm surge | Medium | Case-only normalization |
| `hurricane-yolanda-2013.ndjson:40` | hurricane-yolanda-2013 | Storm Surge | Storm surge | High | Case-only normalization |

Two additional possibly relevant reports have a human category while the AI
proposal has no applicable category, so they are excluded from category
agreement as non-comparable rather than counted as category disagreements:
`flood-india-2014.ndjson:3579` (human Other ocean/coastal hazard; AI Not
applicable; Low confidence) and `flood-queensland-2013.ndjson:788` (human
Other ocean/coastal hazard; AI Not applicable; Low confidence).

### Event-context disagreements (8)

| Report identifier | Source event | Human context | AI proposal | AI confidence |
|---|---|---|---|---|
| `earthquake-california-2013.ndjson:756` | earthquake-california-2013 | General discussion | Unclear | High |
| `earthquake-pakistan-2013.ndjson:1413` | earthquake-pakistan-2013 | General discussion | Unclear | Medium |
| `flood-india-2014.ndjson:504` | flood-india-2014 | Actual occurrence | Unclear | Low |
| `flood-queensland-2013.ndjson:2` | flood-queensland-2013 | Actual occurrence | General discussion | Medium |
| `earthquake-pakistan-2013.ndjson:692` | earthquake-pakistan-2013 | General discussion | Unclear | Medium |
| `earthquake-california-2013.ndjson:470` | earthquake-california-2013 | General discussion | Unclear | Medium |
| `earthquake-costarica-2012.ndjson:74` | earthquake-costarica-2012 | General discussion | Unclear | Low |
| `earthquake-pakistan-2013.ndjson:555` | earthquake-pakistan-2013 | General discussion | Unclear | Medium |

## 6. Consistency analysis

- **Negative tsunami advisories:** Bohol (`earthquake-bohol-2013.ndjson:54`
  and `:12`) and Guatemala (`earthquake-guatemala-2012.ndjson:29` and `:79`,
  plus `:15` in Spanish) are consistently labelled relevant, `Tsunami`, and
  `Warning`, including explicit no-threat/no-alert statements. This is
  consistent with the decision to treat event-specific threat assessments as
  relevant, but the guidelines should explicitly settle whether negative
  advisories and cancellations qualify.
- **Boilerplate earthquake hashtags:** Three near-duplicate USGS-style
  earthquake alerts (`earthquake-california-2013.ndjson:756` and `:470`;
  `earthquake-pakistan-2013.ndjson:1413`, `:692`, and `:555`) are consistently
  Irrelevant because tsunami appears only in generic hashtags. Their human
  contexts are consistently General discussion, while the proposals use
  Unclear. These reports illustrate that event context needs a rule even when
  relevance is Irrelevant.
- **Source event versus report text:** Some boilerplate records are filed under
  an event name that does not match the location in their text (for example,
  a California/Alaska location in a Pakistan source-event file). The human
  Irrelevant decisions are text-based and consistent; event metadata must not
  be used as evidence.
- **Flood-related spill mentions:** The Calgary and Colorado inland spill
  reports, plus the two near-duplicate Quebec oil-train spill reports
  (`transportation-la-train-crash-2013.ndjson:257` and `:260`), are all
  Irrelevant with no marine/coastal pathway stated. The decisions are
  consistent with the guideline. The two Quebec texts are near-duplicates,
  not exact duplicates.
- **Queensland flood reports:** The rough-wave/sea-foam report at
  `flood-queensland-2013.ndjson:2` and runoff-to-sea report at `:788` are both
  Possibly relevant, but receive different categories and contexts. This can
  be justified: one describes rough waves that occurred, the other describes
  floodwater reaching the sea without asserting coastal inundation. Whether
  either supports a category (especially `Other`) remains unclear.
- **India tidal-surge report:** `flood-india-2014.ndjson:504` is human
  Confirmed/Actual occurrence versus AI Possibly relevant/Unclear. “Tidal
  surge slows down flood water discharge” supports an event occurring, but the
  fragment omits the location and coastal effect. Either relevance judgment
  may be defensible under the current ambiguity.
- **Historical oil-spill mention:** At `flood-india-2014.ndjson:3579`, the
  human assigns Other ocean/coastal hazard and notes a Gulf/New Orleans marine
  setting not stated in the report text. The guideline says not to add facts
  from external sources or infer from event metadata; this should be
  adjudicated from the text alone.
- **Tropical-cyclone category overlap:** Human annotations generally assign
  only Storm surge or Extreme waves where AI also assigns Tropical cyclone
  coastal impact. This may reflect different reasonable interpretations of
  a multi-label taxonomy, rather than a relevance disagreement. The taxonomy
  should specify when the impact category is additive to the specific hazard.
- **Duplicate scan:** No exact duplicate original texts occur in the 50 rows.
  The near-duplicate USGS templates and Quebec spill reports described above
  have consistent human relevance decisions.

## 7. Agreement calculations

Formula:

**Agreement percentage = (Number of matching decisions / Number of comparable
decisions) × 100**

Strict agreement compares original labels/strings. Normalized agreement
case-folds category spelling/capitalization, compares category lists as sets,
and maps the approved relevance shorthand `Confirmed` to `Confirmed
ocean/coastal hazard`. It does not treat `Extreme Waves` or `Rip Currents` as
approved category aliases. Irrelevant `Not applicable` values are not hazard
decisions; category agreement excludes them. It also excludes the two rows
where one side has no category. Overall exact agreement uses the same complete
set of records for which both sides supplied a comparable category and all
three decisions.

| Decision | Strict agreement | Normalized agreement | Comparable denominator |
|---|---:|---:|---:|
| Relevance | 48/50 = **96.00%** | 48/50 = **96.00%** | 50 |
| Hazard category | 16/32 = **50.00%** | 21/32 = **65.62%** | 32 |
| Event context | 42/50 = **84.00%** | 42/50 = **84.00%** | 50 |
| Overall exact (all three) | 14/32 = **43.75%** | 18/32 = **56.25%** | 32 |

Agreement percentages describe only how often the human labels match these AI
proposals under the stated comparison rules. They do not measure correctness,
quality, or which annotator is right.

## 8. Ambiguous cases

- **Negative tsunami advisories:** The worksheet treats “no tsunami expected,”
  “no alert issued,” and “no warning” as relevant tsunami warnings. This is
  coherent if negative threat assessments are in scope, but needs an explicit
  rule.
- **Dropped or continuing warnings:** The Chile report at
  `earthquake-chile-2013.ndjson:1906` says a warning was dropped for some
  countries but remained for Chile and Peru. It is labelled Warning; clarify
  whether all-clear/cancellation-only text is also relevant.
- **Tidal surge and coastal evidence:** The damaged India headline at
  `flood-india-2014.ndjson:504` uses “tidal surge,” while the guidelines define
  Storm surge specifically and Coastal flooding only with explicit
  inundation. The report's relationship to a coast is not stated.
- **Historical oil-spill reference:** The anniversary report at
  `flood-india-2014.ndjson:3579` does not identify a marine spill in its text;
  reviewer notes appear to supply external context.
- **Floodwater entering the sea:** `flood-queensland-2013.ndjson:788` says
  runoff enters the sea but does not state coastal flooding. The human assigns
  Other ocean/coastal hazard; the AI leaves category inapplicable.
- **Damaged tsunami-height fragment:** `earthquake-costarica-2012.ndjson:74`
  combines `Cannot determine` with `Tsunami` and `General discussion`.
  Category type and event context are not clearly supported by the damaged
  text.
- **Compressed headline:** `earthquake-mexico-2017.ndjson:847` says
  “tsunami thousands homeless after mexico earthquake.” Human Possibly
  relevant versus AI Confirmed is plausible given uncertainty about what
  caused the homelessness.
- **Rip currents:** `hurricane-maria-2017.ndjson:57` clearly predicts rip
  currents, but the taxonomy has no dedicated category. The human's
  `Rip Currents` is not canonical; AI uses Other ocean/coastal hazard and
  Tropical cyclone coastal impact.
- **Multi-hazard attribution:** Several cyclone reports support a specific
  hazard and a cyclone-related coastal impact. The guidelines do not fully
  explain whether annotators should select both categories or only the direct
  hazard.

## 9. Guideline improvement recommendations

1. **Negative advisories:** State whether no-threat assessments, “no alert
   issued,” warning cancellations, and all-clear messages count as relevant.
   Define their context label as Warning (or another specified value) and
   provide examples contrasting a negative advisory with a generic hashtag.
2. **General coastal-hazard mentions:** Specify the minimum evidence for a
   meaningful coastal connection. Clarify that a coastal place-name, flood
   runoff reaching the sea, or an inland spill alone is not automatically
   Coastal flooding or Oil spill.
3. **Metaphorical references:** Explicitly label figurative phrases such as
   “pension tsunami” or “grassroots tsunami” Irrelevant unless the text also
   reports a literal hazard.
4. **Historical references:** Explain when a past hazard mention is relevant
   and require evidence in the report text; do not infer marine setting,
   event details, or hazard type from source-event metadata or external
   knowledge.
5. **Occurrence, warning, prediction:** Give tie-breakers for “potential
   remains,” “watching for,” “may bring,” “expected,” cancelled alerts, and
   reports mentioning both impacts and alerts. Make clear that a forecast
   does not establish an occurrence.
6. **Non-English text:** Define a translation protocol, required language
   competency or second review, how uncertainty is recorded, and when
   unreadable source text warrants Cannot determine. Do not mark a translation
   as verified without documenting the basis.
7. **Damaged or incomplete text:** Set a decision rule separating Possibly
   relevant (plausible coastal connection but incomplete) from Cannot
   determine (not interpretable enough to decide), and specify how category
   and context fields should be handled in each case.
8. **Multiple hazard categories:** Clarify whether Tropical cyclone coastal
   impact is an additive cause/impact label alongside Storm surge or Extreme
   waves. Add a procedure for hazards such as rip currents: use Other ocean/
   coastal hazard and name the hazard in notes, rather than creating a new
   category label.
9. **Irrelevant and context fields:** Reiterate that hazard category must be
   blank for Irrelevant reports, and state how event context should be assigned
   when the report is irrelevant or mentions no actual ocean/coastal event.
10. **Audit trail and spreadsheet handling:** Keep IDs as text, require source
    file/line alongside candidate ID, and include reviewer ID/date fields.
    Give the exact status token `human_reviewed` and a pre-submission check
    for canonical labels.

## 10. Test results

### Project validator

Command run: `python -m scripts.validate_annotation_pilot`

Actual result: exit code 0; `validation_passed: true`; 50 rows checked; all
required fields present; zero invalid values, duplicate IDs, text mismatches,
source-traceability mismatches, raw-source mismatches, missing source files,
or invalid raw records. The validator reported all 50 original-pilot rows as
`awaiting_human_review`, and reviewer ID/date/entries missing on all 50.

**Scope caveat:** the CLI's default target is the original blank
`data/processed/manual_review/pilot_50.csv`. Its pass verifies that pilot's
schema and provenance; it does not validate the separate completed worksheet
or its labels. The worksheet uses different headers and has no reviewer ID or
date fields. The worksheet taxonomy/status findings in this report were
checked against the canonical source values and instructions without changing
the worksheet.

### Focused test

Initial command `pytest tests/test_annotation_pilot.py` failed during
collection: `ModuleNotFoundError: No module named 'src'` (0 tests collected),
because the standalone pytest launcher did not resolve the project package.
Retry command: `python -m pytest tests/test_annotation_pilot.py`.

Actual retry result: **5 passed in 0.27s**, exit code 0. No warnings were
reported by the successful run.

## 11. Final recommendation

**Do not proceed to full-scale annotation yet.** The 50 rows are traceable by
source file/line and their original text is preserved, but review statuses are
noncanonical, category entries violate the project taxonomy or blank-field
rule, and reviewer identity/date cannot be audited. Several substantive
boundaries also need adjudication, especially negative advisories, context
labels for irrelevant boilerplate, multiple cyclone categories, the damaged
Costa Rica fragment, and the historical oil-spill note.

Preserve the worksheet as-is for this audit. Before scaling, clarify the
guidelines, add the missing audit metadata to the review workflow, and have a
human adjudicator resolve these issues without treating AI proposals as
ground truth.
