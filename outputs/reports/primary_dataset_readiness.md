# Primary dataset readiness: Disaster Tweet Corpus 2020

## Decision

**Provisional candidate source; not ready as a human-verified primary
ocean-hazard dataset.** The corpus is a broad disaster-tweet collection with
an explicit-term candidate subset. The prior candidate review is unaudited
and must not be used as verified ground truth.

## Evidence and current state

- The normalized corpus contains 163,718 records, 160,567 unique non-empty
  tweet IDs, 159,237 distinct exact texts, and no missing text.
- Keyword screening produced 807 candidate source rows: 801 have a tweet ID,
  and 6 lack one. The candidate screen is reproducible from the configured
  text patterns but is not exhaustive; recall is unknown.
- The legacy candidate table has 642 rows labeled “Confirmed ocean/coastal
  relevance” (638 IDs), 43 “Possibly relevant,” 118 “Irrelevant,” and 4
  “Cannot determine.” These are not human-verified counts. The previous report
  claimed all candidates were manually reviewed, but the table has no reviewer
  identity, review date, or auditable annotation record.
- **807 candidate rows await human annotation; 0 records currently qualify as
  human-verified.** The queue keeps the 801 identifiable IDs and 6 source-
  traceable rows without IDs.
- Source-event concentration is high: 439/638 (68.8%) of the prior
  confirmed-ID subset comes from `earthquake-chile-2013`. See the separate
  event concentration analysis.

## Annotation and status

The annotation queue is
`data/processed/manual_review/disaster_tweet_corpus_2020_annotation_queue.csv`.
It preserves the original text, source event/file/line, and prior label and
explanation in separate fields. Human label, hazard category, event context,
notes, reviewer identity, and review date are blank. The status
`awaiting_human_review` is workflow state only.

The provisional candidate file
`data/processed/disaster_tweet_corpus_2020/ocean_hazard_candidates_unreviewed.csv`
keeps every candidate separate from
`ocean_hazard_candidates_human_verified.csv`, which currently contains only
its header. A final human-verified status may be assigned only after a human
review is actually documented. The detailed rubric is in
`annotation_guidelines.md`.

## Record preservation and duplicate policy

The raw source archive and original records remain unchanged. The normalized
record-level dataset retains all source rows. A separate exact-text analytical
view groups identical text while storing every source reference and every
source relevance annotation in JSON fields. Conflicting annotation values
are flagged, never collapsed into a single value; the current exact-text view
has 2 duplicate-text groups with differing source relevance annotation
values. Near-duplicates are not automatically removed. See
`data/processed/disaster_tweet_corpus_2020/disaster_tweet_corpus_exact_text_analytical_view.csv`.

The source `relevance` annotation is disaster relevance, not ocean-hazard
relevance. Source event names, event labels, relevance labels, and hazard
labels must be excluded from any future clustering features. They may be
retained for provenance, quality control, or external evaluation under a
separate protocol.

## Readiness gates

Before promoting this corpus to a primary analysis dataset:

1. Complete human annotation using the documented rubric and retain reviewer
   identity/date and source-row traceability.
2. Independently audit a subset and adjudicate disagreements.
3. Assess candidate-screen coverage beyond the keyword-selected records.
4. Report results by event and test sensitivity to the dominant Chile event.
5. Keep original rows and annotations intact; never silently drop exact or
   near-duplicate records.

This phase did not begin preprocessing, vectorization, similarity analysis,
or clustering.
