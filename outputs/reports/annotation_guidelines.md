# Ocean/coastal hazard annotation guidelines (v2)

## Purpose and evidence standard

Annotate the content of each original report, not the event name, source file,
keyword match, dataset relevance annotation, or nearby reports. A hazard term
by itself is not enough: read the whole available text and determine whether
it makes a meaningful ocean/coastal connection. Do not infer missing context,
location, timing, or whether a reported event was independently verified.

The relevance label records the text's relevance to ocean/coastal hazards; it
does not certify that the event happened. Select one label per report:

1. **Confirmed ocean/coastal hazard** — The text clearly reports, warns about,
   predicts, or gives an informative update about a named ocean/coastal hazard.
   This is a text-supported relevance decision, not independent event
   verification. Record the event context separately.
2. **Possibly relevant** — The text plausibly concerns an ocean/coastal hazard,
   but the available text is ambiguous, fragmentary, speculative, or lacks a
   necessary coastal/ocean link.
3. **Irrelevant** — The text is unrelated to ocean/coastal hazards, including
   metaphorical keyword use, unrelated events, or a clearly inland hazard with
   no meaningful ocean/coastal connection.
4. **Cannot determine** — The text is unreadable or too incomplete or
   contradictory to make a relevance decision. Use this rather than guessing.

An unfilled label means **not yet reviewed**; it is not the same as
**Cannot determine**.

## Hazard categories

Choose every category directly supported by the report. Multiple categories
are allowed; do not infer a category from the event name alone.

- **Tsunami** — Tsunami threat, warning, forecast, occurrence, waves, or
  impacts.
- **Storm surge** — Abnormal coastal water rise driven by a storm.
- **Coastal flooding** — Flooding or inundation of a coastal/shore area,
  including tidal or marine flooding when explicit.
- **Extreme waves/high surf** — Dangerous or unusually high surf, waves, or
  swell; do not use solely because the text mentions tsunami waves unless the
  wording also supports this hazard category.
- **Oil spill** — A marine/coastal oil spill or slick. A bare or unrelated
  mention is not sufficient.
- **Harmful algal bloom** — A harmful bloom/red tide or its coastal/marine
  effects.
- **Tropical cyclone coastal impact** — A tropical cyclone's stated or
  forecast coastal impact, such as storm-driven inundation or coastal damage.
  A cyclone name or general inland impact alone is not enough.
- **Other ocean/coastal hazard** — A clearly relevant hazard not covered
  above; specify it in reviewer notes.

For **Irrelevant** reports, leave hazard category blank. For **Possibly
relevant**, annotate only category/categories supported by the text and use
notes to explain uncertainty. For **Cannot determine**, leave category blank
unless the hazard type itself is unambiguous and only relevance is unclear.

## Event-context label

Choose one best-fitting context independently of the relevance label and
hazard category:

- **Actual occurrence** — The text asserts that the hazard or its impacts
  occurred.
- **Warning** — An alert, watch, advisory, evacuation notice, or threat
  assessment. A warning is not evidence that the hazard occurred.
- **Prediction** — A forecast or projection that is not framed as a warning.
- **General discussion** — Background, explanation, opinion, or discussion
  without a specific occurrence, warning, or prediction.
- **Historical reference** — A past event mentioned as history or comparison.
- **Unclear** — The available text does not support a reliable context choice.

When a report includes more than one context, select the primary communicative
purpose and describe the secondary context in notes. In particular, do not
relabel a tsunami warning/watch as an actual tsunami.

## Reviewer procedure and audit trail

1. Read the unmodified original text and use the source event/file/line only
   to retrieve provenance, not as evidence for the label.
2. Enter one relevance label, zero or more supported hazard categories, one
   event-context label, and concise evidence/uncertainty notes.
   In the CSV, separate multiple hazard categories with `; `.
3. Keep the existing AI-assisted label and explanation unchanged. They are
   context to audit, not a suggested ground truth.
4. Record reviewer ID and review date. Keep the decision tied to the candidate
   ID plus source file and line; records without tweet IDs remain traceable by
   those source references.
5. Mark a row human-verified only after a human has actually completed and
   recorded the annotation. Do not treat generated statuses or prior review
   claims as proof of human work.

The current queue intentionally leaves all human annotation, reviewer, and
date fields blank. Resolve disagreements through a documented second review
and adjudication; do not overwrite the original decisions silently.

## Version 2 calibration rules

Apply these tie-breakers from the report text only. Source folders, candidate
IDs, nearby reports, external searches, and AI proposals are not evidence for
an annotation.

1. **Negative tsunami advisories and cancellations.** An event-specific
   advisory remains relevant when it says “no tsunami expected,” “no tsunami
   alert issued,” or that a warning “has been dropped.” Use
   **Confirmed ocean/coastal hazard** and **Tsunami** when the text
   substantively assesses a tsunami threat; use **Warning** for an issued,
   active, withdrawn, or negative threat assessment. These statements do not
   establish an actual tsunami. A generic `#tsunami` without an assessment is
   not an advisory.
2. **Warning versus prediction.** Use **Warning** when the report explicitly
   describes an alert, watch, advisory, evacuation notice, active threat
   monitoring, or cancellation/all-clear. Use **Prediction** for a forecast
   or projection expressed as “may,” “could,” “expected,” or “forecast to”
   when it is not framed as an alert/advisory. A source's authority alone
   does not turn a forecast into a warning; classify the communicative act
   stated in the text. If both occur, select the main purpose and note the
   secondary one.
3. **Actual occurrence versus discussion.** Use **Actual occurrence** only
   when the text asserts that the named hazard or its effects happened.
   Policy proposals, protective infrastructure plans, hypothetical examples,
   comparisons, and background explanations are **General discussion**.
   Observed but non-damaging surf or foam is not automatically an ocean/coastal
   hazard; if the report does not establish a hazard occurrence, use
   **General discussion** or **Unclear** as supported by the text. For an
   automated alert, use **Warning** only for the event the alert actually
   warns about. An inland earthquake-location alert with only a generic
   tsunami hashtag has no tsunami context; use **Unclear**, not **General
   discussion**, unless the text actually discusses tsunami information.
4. **Tropical cyclone coastal impact and multi-label decisions.** A named
   physical hazard (for example **Storm surge** or **Extreme waves/high surf**)
   remains its own category. Add **Tropical cyclone coastal impact** only
   when the text explicitly links the cyclone to a coastal effect, occurrence,
   or forecast; do not use it as a replacement for a named physical hazard.
   Use it alone only when a specific coastal impact is stated but no more
   specific listed hazard is supported. A cyclone name or inland rain/wind
   impact alone is insufficient. **Other ocean/coastal hazard** is for a
   clearly relevant physical hazard without a dedicated category; name it in
   notes (for example, “rip currents”). Do not create a new category in the
   annotation field.
5. **Minimum coastal/marine connection.** A spill in an inland river, on a
   rail line, or in a landlocked area is not an **Oil spill** ocean/coastal
   hazard unless the report states a marine/coastal pathway or effect.
   Floodwater flowing into the sea does not, by itself, establish **Coastal
   flooding** or coastal inundation. A place name or misrouted source-event
   folder is not proof of a coastal link. Use **Possibly relevant** only when
   a connection is plausible from the report text; otherwise use
   **Irrelevant**.
6. **Metaphor and history.** Figurative phrases such as “pension tsunami” or
   “grassroots tsunami” are **Irrelevant** absent a literal hazard report.
   For a past event mentioned as history, use **Historical reference**. A
   historical mention can be relevant only when the text itself establishes
   that the event was an ocean/coastal hazard. Do not supply a spill location,
   marine pathway, or other fact from memory, external sources, or the event
   folder.
7. **Non-English and damaged text.** Preserve and assess the original text.
   Use a reviewer competent in the language or an approved translation
   workflow; document that translation was needed and request a second
   qualified review when meaning remains uncertain. Do not claim a translation
   was verified without a qualified basis. Tokens such as `<NUMBER>` and
   `<REPEAT>`, mojibake, or truncation do not alone require **Cannot
   determine**: use the remaining readable evidence. Use **Possibly relevant**
   when enough text remains to support a plausible ocean/coastal connection
   but an important detail is missing. Use **Cannot determine** when damage,
   contradiction, or language prevents a reliable relevance decision. Leave
   hazard category blank unless the hazard type itself remains unambiguous;
   use **Unclear** for unsupported event context.
8. **Category blank-field rule.** If relevance is **Irrelevant**, leave
   **Human hazard category** blank, even when the report contains a metaphor
   or an unrelated hazard keyword. If relevance is **Cannot determine**, leave
   category blank unless the hazard type itself is unambiguous from readable
   text. Do not enter `Not applicable`, `N/A`, or a free-text substitute.
9. **Spreadsheet safety and audit status.** Keep candidate IDs as text from
   import through export. Prefer a UTF-8 CSV/TSV workflow that does not
   reinterpret numeric-looking IDs; if a spreadsheet requires text-prefixing,
   keep that display copy separate and retain the exact source ID in the
   canonical CSV. Verify IDs against `(Source file, Source line number)`;
   preserve quote-prefixed IDs exactly as stored in the source pilot. Enter a
   stable **Human reviewer ID** and **Human review date** in `YYYY-MM-DD`
   format. Use `awaiting_human_review` until the human has supplied required
   metadata and signed off; only then use `human_reviewed`. Do not use
   `Reviewed` or `needs_adjudication` as a review-status value. Track
   unresolved decisions in a separate adjudication checklist and leave their
   values pending.
10. **Adjudication.** For a disagreement or unresolved category, preserve the
    original annotation in the source worksheet, record the proposed options
    and evidence phrase in a separate checklist, and have a human reviewer
    select or document a new decision. AI proposals may identify cases for
    review but are not ground truth and must not adjudicate cases.
