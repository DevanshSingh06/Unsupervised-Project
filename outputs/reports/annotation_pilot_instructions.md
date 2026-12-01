# Annotation pilot: reviewer instructions

## Files and scope

Review the 50 rows in
`data/processed/manual_review/pilot_50.csv`. This batch covers all 24 source
events in the existing queue, with 1-3 reports per event. Selection uses a
fixed seed and round-robin source-event sampling; it uses no relevance or
hazard labels.

The pilot file intentionally omits the legacy AI-assisted label and
explanation to reduce anchoring. It preserves the candidate ID (when
available), original tweet text, source event, source file and line, dataset
URL, and a source-record reference. A blank candidate ID means the source did
not provide one; use the source file and line to trace that row.

All human annotation, reviewer, and date fields start blank. Do not copy
labels from another file or infer labels from the event name. Keep the original
queue, raw source files, candidate ID, text, and provenance unchanged.

## How to annotate

Read each complete report and apply the [v2 annotation guidelines](./annotation_guidelines.md).
Make decisions from the report text, not from its source event, keyword,
source dataset relevance annotation, or nearby reports.

### Relevance

Enter exactly one **Human reviewer label**:

- **Confirmed ocean/coastal hazard** when the text clearly concerns a
  specified ocean/coastal hazard. This is a text-relevance decision, not
  independent verification that the hazard occurred.
- **Possibly relevant** when an ocean/coastal connection is plausible but
  the text is ambiguous or incomplete.
- **Irrelevant** when the report has no meaningful ocean/coastal connection,
  including metaphorical keyword use.
- **Cannot determine** when the text is too garbled, incomplete, or
  contradictory to decide.

Leave the label blank until you have reviewed the report. Blank means
unreviewed; it does not mean **Cannot determine**.

### Hazard categories

Enter every category supported by the text in **Human hazard category**.
Separate multiple categories with a semicolon (`; `). Use only:

`Tsunami`; `Storm surge`; `Coastal flooding`; `Extreme waves/high surf`;
`Oil spill`; `Harmful algal bloom`; `Tropical cyclone coastal impact`; and
`Other ocean/coastal hazard`.

Do not infer categories from event names. For irrelevant reports, leave the
category blank. For uncertain reports, enter only categories actually
supported by the text and explain uncertainty in notes.

### Event context: warning versus occurrence

Choose one **Event-context label** independently of relevance:

- **Actual occurrence**: the report asserts that the hazard or its effects
  happened.
- **Warning**: an alert, watch, advisory, evacuation notice, or threat
  assessment. A warning is not evidence that the hazard occurred.
- **Prediction**: a forecast or projection not framed as a warning.
- **General discussion**: background or discussion without a specific
  occurrence, warning, or prediction.
- **Historical reference**: a past event mentioned as history or comparison.
- **Unclear**: the text does not support a reliable context choice.

For example, “tsunami warning issued” is **Warning**, not **Actual
occurrence**. If a report mentions both an occurrence and a warning, select
the main communicative purpose and describe the other in notes.

### Ambiguous reports and reviewer notes

Use **Possibly relevant** when the text might concern an ocean/coastal hazard
but lacks enough detail to confirm the connection. Use **Cannot determine**
when the text itself cannot be interpreted reliably. Do not guess missing
locations, event timing, or whether an event occurred.

In **Reviewer notes**, briefly record the evidence phrase and any uncertainty
that explains the decision. For **Other ocean/coastal hazard**, name the
hazard. Do not add facts from external sources or repeat personal information
not needed for the decision. Notes may be blank when the decision is clear.

## Reviewer identity, date, and status

Record a stable **Human reviewer ID** and **Human review date** (ISO format
`YYYY-MM-DD`). After completing the relevance, category, and context fields,
set **Review status** to `human_reviewed`. Until then, keep it
`awaiting_human_review`. Do not mark a row reviewed just because the file was
opened. No labels are prefilled by the pilot-generation or validation tools.

## Validation

Create the pilot reproducibly with:

```powershell
python -m scripts.create_annotation_pilot
```

Validate the file before and after annotation with:

```powershell
python -m scripts.validate_annotation_pilot
```

The validator checks required fields, allowed label/category/context values,
duplicate non-empty report IDs, reviewer-entry completeness, exact text
preservation, and links to the normalized and original NDJSON source rows.
For the initial blank pilot it reports 50 rows awaiting review and missing
reviewer entries as pending; that is expected and does not count as a
validation failure. The validator never predicts or assigns annotations.

## Non-destructive recovery outputs

The original pilot, human worksheet, AI proposal file, queue, and raw NDJSON
are source records and must not be overwritten. The separate
`pilot_50_human_review_reconciled.csv` restores candidate IDs and applies only
documented deterministic label/capitalization mappings. It deliberately keeps
unresolved category labels for human confirmation and leaves Human reviewer ID
and Human review date blank. Its rows remain `awaiting_human_review` until the
reviewer supplies identity/date and signs off; the reconciled copy does not
assert that this audit trail is complete. Resolve entries in
`pilot_50_adjudication_checklist.md` before treating the recovered rows as
final. Keep candidate IDs as text when opening or exporting any CSV, and use
source file/line when an ID is blank or spreadsheet-coerced.
