# Recommended annotation guideline improvements

## Evidence available

The 50-row pilot currently contains no human labels, hazard categories,
event-context labels, reviewer notes, reviewer IDs, or review dates. There is
no observed basis for claiming recurring disagreements or judging whether
annotators applied the current rubric consistently. The recommendations below
are prospective clarifications prompted by the rubric's decision boundaries
and text types present in the sample; they are not conclusions from completed
annotations.

## Specific rubric sections and pilot examples

The excerpts below are unchanged sample text, cited by source file and line.
They illustrate decision boundaries; no relevance, hazard, or context label
is assigned here.

| Current guideline section | Pilot text example | Clarification needed |
|---|---|---|
| **Purpose and evidence standard** | `earthquake-nepal-2018.ndjson:9252`: “new music: tyga - tsunami (remix)” | Define a literal hazard referent and clarify metaphorical, title, and hashtag-only mentions. |
| **Relevance label: Confirmed vs Possibly relevant** | `earthquake-bohol-2013.ndjson:54`: earthquake report says “no tsunami expected”; `earthquake-costarica-2012.ndjson:157`: “tsunami warning issued” | State whether event-specific negative threat assessments and alerts count as text-relevant even though they do not assert occurrence. |
| **Relevance label: Irrelevant vs Cannot determine** | `flood-philipinnes-2012.ndjson:809`: “grassroots tsunami to rise up”; `earthquake-chile-2013.ndjson:1591`: garbled text ending “new tsunami warning” | Distinguish interpretable metaphor from text too damaged to interpret; define treatment of partial evidence. |
| **Hazard categories: Coastal flooding / Other** | `flood-queensland-2013.ndjson:788`: flood waters “running into the sea”; `flood-india-2014.ndjson:504`: “tidal surge slows down flood water discharge” | Specify evidence for coastal inundation versus an inland flood that reaches the sea, and distinguish tidal surge from storm surge. |
| **Hazard categories: Oil spill** | `flood-alberta-2013.ndjson:2411`: “Calgary floods trigger an oil spill”; `transportation-la-train-crash-2013.ndjson:257`: oil spill “threatens water supplies” | Clarify when a spill in an inland or freshwater context has a sufficient marine/coastal pathway. |
| **Hazard categories: Storm surge / Tropical cyclone coastal impact** | `hurricane-harvey-2017.ndjson:2410`: “watching for some coastal storm surge”; `hurricane-irma-2017.ndjson:415`: Irma “may bring” significant storm surge | Define how to record the specific hazard and the broader cyclone-impact category together, and distinguish monitoring from forecasts. |
| **Event-context label** | `earthquake-chile-2013.ndjson:1906`: tsunami warning “has been dropped”; `hurricane-yolanda-2013.ndjson:583`: video describes storm surge “before and during” | Add tie-breakers for cancelled alerts, alerts after an event, and retrospective descriptions that can fit more than one context. |
| **Reviewer procedure: language / notes** | `earthquake-guatemala-2012.ndjson:15`: Spanish “no hay alerta de tsunami”; `earthquake-bohol-2013.ndjson:748`: Spanish PTWC bulletin wording | Define an approved approach for non-English or damaged text and how translation assistance/evidence should be recorded. |

These are text-level examples only. Their presence does not imply a reviewer
decision, disagreement, or rubric failure.

## Recommended clarifications

1. **Make “confirmed” explicitly about text relevance.** Keep the required
   label value if the schema is fixed, but display it as “Confirmed
   ocean/coastal hazard (text relevance; occurrence not independently
   verified).” State prominently that this label may cover a warning,
   prediction, or informative threat assessment and does not assert an actual
   occurrence.

2. **Add a short relevance decision sequence.**
   - If the text cannot be interpreted reliably, choose **Cannot determine**.
   - If it is clearly unrelated, including metaphorical use, choose
     **Irrelevant**.
   - If an ocean/coastal connection is plausible but not established, choose
     **Possibly relevant**.
   - Choose **Confirmed ocean/coastal hazard** only when the text itself
     clearly communicates a meaningful ocean/coastal hazard connection.
   Include examples such as the Bohol no-threat statement, Costa Rica warning,
   and Nepal “tsunami” song title at the relevant boundaries.

3. **Define negative threat updates.** Explicit, event-specific “no tsunami
   threat,” warning cancellation, and all-clear statements should be treated
   consistently as hazard-related threat assessments rather than as evidence
   of occurrence. Clarify when a passing or metaphorical mention is instead
   irrelevant. The event context for an alert/cancellation remains
   **Warning**, not **Actual occurrence**.

4. **Specify category overlap rules.**
   - Assign both **Storm surge** and **Coastal flooding** only when the text
     supports both the water-rise mechanism and coastal inundation.
   - Do not assign **Extreme waves/high surf** solely from the phrase
     “tsunami waves”; require a distinct high-surf/wave condition.
   - Clarify when **Tropical cyclone coastal impact** is an additional
     category alongside a specific physical hazard such as storm surge.
   - For an oil/chemical spill, specify whether contamination of a river or
     water supply without a stated marine/coastal pathway is insufficient for
     ocean-hazard relevance.

5. **Distinguish coastal flooding from water reaching the sea.** A flood
   draining into the sea is not automatically coastal flooding. Define the
   evidence needed for actual coastal inundation, and provide examples of
   river/inland floods, coastal flooding, and ambiguous transitions.

6. **Tighten event-context tie-breakers.** State that the main communicative
   purpose governs: an alert, watch, evacuation notice, or cancellation is
   **Warning**; an assertion that impacts occurred is **Actual occurrence**;
   a non-alert forecast is **Prediction**. Add rules for headlines combining
   an occurrence with an alert, warning lifted after an event, and reports
   that retrospectively describe a past occurrence (**Historical reference**
   versus **Actual occurrence**).

7. **Set a language and damaged-text protocol.** The pilot includes
   non-English, malformed, and truncated text. Define whether reviewers may
   use a qualified bilingual reviewer or an approved translation, how that
   assistance is recorded in notes, and when to choose **Cannot determine**.
   Preserve the source text and do not silently substitute a translation.

8. **Use a concise notes template.** Ask reviewers to record: (a) the exact
   evidence phrase, (b) the ocean/coastal connection, (c) the reason for
   uncertainty or the selected event context when not obvious, and (d) any
   approved translation assistance. Notes should not add inferred locations,
   external facts, or unnecessary personal information.

9. **Reduce source-event anchoring.** The source event is needed for
   traceability but must not be used as evidence. Consider showing it only in
   a separate provenance section or hiding it during the first-pass
   annotation, then exposing it for source lookup/adjudication.

## Proposed pilot acceptance gate

Before preparing the remaining queue, require all 50 rows to have a human
relevance label, event-context label, reviewer identity, and review date;
hazard categories should follow the chosen relevance label and evidence.
Have a second reviewer independently annotate a subset or the full pilot,
adjudicate disagreements, and record the resolution. Track disagreement
patterns before updating the rubric. Keep blank fields as unreviewed and never
convert them to **Cannot determine** or a verified status automatically.

These recommendations do not change the existing rubric, pilot, queue, or any
human annotation.
