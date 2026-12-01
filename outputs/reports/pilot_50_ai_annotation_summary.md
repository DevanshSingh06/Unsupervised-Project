# AI-assisted proposals for the 50-report pilot

## Status and scope

This is a text-only AI proposal summary for the 50 reports in
`data/processed/manual_review/pilot_50.csv`. The proposal rows are separate
from the pilot and are **not human annotations, verified labels, or ground
truth**. Legacy AI labels were not used. All 50 proposals are marked **Needs
human review: Yes**, including high-confidence suggestions.

The existing pilot remains unchanged: all 50 human annotation fields are
blank and `awaiting_human_review`. The existing validator confirms required
fields, unique IDs, original text, and raw-source traceability. This structural
pass does not validate the accuracy of AI proposals.

## Proposed label counts

### Relevance

| Proposed relevance | Count |
|---|---:|
| Confirmed | 29 |
| Possibly relevant | 4 |
| Irrelevant | 16 |
| Cannot determine | 1 |
| **Total** | **50** |

“Confirmed” here means the text appears relevant to an ocean/coastal hazard,
including an explicit warning or threat assessment. It does **not** mean that
the hazard occurred or has been independently verified.

### Hazard categories

Categories may be multiple per report, so these counts do not sum to 50.

| Proposed hazard category | Count |
|---|---:|
| Tsunami | 16 |
| Storm surge | 11 |
| Coastal flooding | 0 |
| Extreme waves/high surf | 3 |
| Oil spill | 0 |
| Harmful algal bloom | 0 |
| Tropical cyclone coastal impact | 10 |
| Other ocean/coastal hazard | 2 |
| Not applicable | 18 |

“Not applicable” is used only in this proposal file when no category is
supported by the text; the human annotation queue should continue to use its
documented blank-field convention.

### Event context

| Proposed event context | Count |
|---|---:|
| Actual occurrence | 13 |
| Warning | 14 |
| Prediction | 7 |
| General discussion | 8 |
| Historical reference | 1 |
| Unclear | 7 |
| **Total** | **50** |

### Confidence and review flags

- Confidence: **High 25**, **Medium 21**, **Low 4**.
- **25** proposals are Medium or Low confidence and are treated as
  edge-case/ambiguous proposals for this summary.
- **5** proposals use the relevance labels **Possibly relevant** or
  **Cannot determine** (4 and 1, respectively).
- **50/50** are flagged for human review. Confidence is an uncalibrated
  AI self-assessment, not a probability or acceptance threshold.

The four Low-confidence rows are the “tidal surge” fragment in
`flood-india-2014.ndjson:504`, the oil-spill anniversary without a stated
marine setting in `flood-india-2014.ndjson:3579`, flood water running into
the sea without stated coastal inundation in
`flood-queensland-2013.ndjson:788`, and the corrupted earthquake/tsunami
fragment in `earthquake-costarica-2012.ndjson:74`.

## Difficult decisions and rubric boundaries

These are proposal examples, not human judgments:

- **Negative assessments versus occurrence:** The Bohol text at
  `earthquake-bohol-2013.ndjson:54` says “no tsunami expected”; the Costa
  Rica text at `earthquake-costarica-2012.ndjson:157` says a warning was
  issued; Chile at `earthquake-chile-2013.ndjson:1906` says a warning was
  dropped. The proposals distinguish Warning from Actual occurrence, but
  whether all-clear/no-threat statements count as Confirmed relevance merits
  a human decision.
- **Literal hazard versus keyword:** The Nepal music title at
  `earthquake-nepal-2018.ndjson:9252` and the political “grassroots tsunami”
  at `flood-philipinnes-2012.ndjson:809` are proposed Irrelevant. Boilerplate
  USGS alert text with tsunami hashtags is also proposed Irrelevant, because
  it does not describe a tsunami threat or impact.
- **Inland spills versus marine hazard:** Calgary/Colorado flood spills and
  the Quebec oil-train spills are proposed Irrelevant where the text gives no
  marine/coastal pathway. The New Orleans oil-spill anniversary reference at
  `flood-india-2014.ndjson:3579` remains Possibly relevant because its text
  does not specify the spill setting.
- **Coast versus coastal flooding:** The Queensland caption at
  `flood-queensland-2013.ndjson:788` says flood waters run into the sea, but
  does not say coastal areas were inundated. It is proposed Possibly relevant,
  without a specific hazard category.
- **Warning versus prediction:** The Hagupit potential-risk text at
  `hurricane-hagupit-2014.ndjson:1176`, Harvey's “watching for” surge at
  `hurricane-harvey-2017.ndjson:2410`, and Irma's “may bring” surge at
  `hurricane-irma-2017.ndjson:415` illustrate uncertainty about when a risk
  update is a Warning versus a Prediction.
- **Language and damaged text:** Spanish bulletin/alert text and corrupted
  fragments receive Medium or Low confidence and remain for human review;
  no translation or missing details were silently supplied.
- **Category overlap:** Several tropical-cyclone surge reports receive both
  Storm surge and Tropical cyclone coastal impact. Rip currents at
  `hurricane-maria-2017.ndjson:57` are placed under Other ocean/coastal
  hazard because the taxonomy has no dedicated rip-current category.

## Cross-event observations

The 50 reports span all 24 source events. Similar decision boundaries recur
across earthquake-event files: tsunami warnings, no-threat statements,
boilerplate hashtag alerts, and actual tsunami reports. Flood and
transportation-event files contain spill mentions with no stated marine
pathway, while hurricane/tropical-cyclone files contain surge, surf, and
rip-current reports at different forecast/occurrence stages.

These are patterns in the AI proposals and source text, **not agreement or
disagreement among human reviewers**. Since the pilot contains no human
annotations, cross-event annotation consistency cannot yet be assessed.

## Guideline ambiguities surfaced

1. Make explicit that “Confirmed” means text relevance, not event occurrence;
   clarify whether explicit negative threat assessments and cancellations
   qualify.
2. Provide tie-breakers for Warning versus Prediction in phrases such as
   “potential remains,” “watching for,” and “may bring.”
3. Define the evidence required for Coastal flooding when water is merely
   flowing into the sea, and clarify whether tidal surge maps to Storm surge
   or Other ocean/coastal hazard.
4. Clarify the coastal/marine connection required for an oil spill to qualify,
   including freshwater contamination and historical references.
5. Add a language/damaged-text protocol and an explicit taxonomy treatment for
   rip currents.

The proposal table is
`outputs/reports/pilot_50_ai_annotation_proposals.csv`. Review every row
against the original text and rubric before making any human annotation. No
pilot fields, queue records, or source records were changed, and the remaining
757 reports were not prepared.
