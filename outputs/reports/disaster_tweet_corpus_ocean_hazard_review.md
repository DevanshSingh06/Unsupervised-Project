# Audit of the legacy ocean-hazard candidate review

## Audit conclusion

The old review report stated that all 807 candidates had received human
review. That claim cannot be independently substantiated from the available
files: the candidate CSV contains no reviewer identity, review date, or
documented annotation method. Its `review_status=reviewed` values do not prove
that a human annotated the rows. Whether any human annotation occurred cannot
be established. The labels' provenance is unknown, so they are treated as
unaudited provisional context, not human-verified ground truth. The new queue
carries them in the requested “Existing AI-assisted label” field without
claiming that an AI or a human authored them.

## How candidates and labels were generated

The inspection code deterministically screens original report text with
explicit regular expressions for tsunami, storm surge, coastal flooding,
high-wave/surf, oil-spill, and other-ocean-hazard terms. The source event and
candidate-topic matches are discovery/provenance metadata; they are not proof
of relevance.

The inspection code does **not** algorithmically assign the stored relevance
categories or explanations. The earlier inspection implementation carried
forward rows marked `reviewed` with a recognized category and non-empty
rationale, keyed by source file and line. The category and rationale values
were already present in that CSV. Their original decision-maker and production
process are not recorded. That unaudited carry-forward behavior has been
removed: future candidate discovery exports start pending and do not accept
the legacy `reviewed` status as human verification.

## Reproducibility and explanations

- Candidate discovery is reproducible with the checked-in patterns and the
  same source text.
- Independent reproduction of the relevance decisions is not possible from
  the available record: no complete decision protocol, annotator identity,
  timestamp, or adjudication record is present.
- All 807 rows contain a non-empty explanation, but there are only 65 distinct
  explanation strings. The text is frequently templated; for example, 392
  Chile rows share one rationale. An explanation's presence is not evidence
  that a human wrote or verified it.
- The stored legacy row counts are 642 “Confirmed ocean/coastal relevance,”
  43 “Possibly relevant,” 118 “Irrelevant,” and 4 “Cannot determine.” They
  include 801 rows with IDs (638, 43, 116, and 4 IDs by category) and 6 rows
  without IDs (4 confirmed and 2 irrelevant).

## Original text and provenance

All 807 candidate texts exactly match the normalized source record referenced
by their source file and line number. Candidate ID and source event also match
that source row. Original raw archive files remain untouched. Candidate rows
without tweet IDs remain traceable through source event, file, and line.

## Current human-review status

All **807 candidate rows** (801 with tweet IDs and 6 without IDs) await human
annotation. No candidate currently qualifies as human-verified. The new
spreadsheet-ready queue is
`data/processed/manual_review/disaster_tweet_corpus_2020_annotation_queue.csv`;
human fields are blank. Use the separate
`outputs/reports/annotation_guidelines.md`. The previous review table is
retained as legacy input and is not accepted as verification.

See `outputs/reports/primary_dataset_readiness.md` and
`outputs/reports/event_concentration_analysis.md` for current readiness and
Chile concentration findings.
