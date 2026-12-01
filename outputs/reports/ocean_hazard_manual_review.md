# CrisisMMD ocean-hazard candidate manual review

## Scope and review standard

All **47 candidate source rows** in the existing candidate CSV were reviewed against the original text at the recorded event and source row. They represent **46 distinct tweet IDs** because one Maria tweet has two image-associated source rows. Classification is based on text, not event name or keyword match alone. Linked articles were not opened; no absent location or timestamp was inferred. Event association is provenance, not a hazard label.

Categories are **Confirmed ocean/coastal relevance based on report text**, **Possibly relevant; needs further context**, **Not relevant to ocean hazards**, and **Cannot determine**. “Confirmed” means the text explicitly describes an ocean/coastal hazard, forecast, alert, or mitigation topic; it does not mean independently verified occurrence.

**Source:** QCRI/CrisisMMD v2.0, revision `10a5626ba112ab9c50369c473a2062bcf205d708`; [dataset](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/10a5626ba112ab9c50369c473a2062bcf205d708). License: CC BY-NC-SA 4.0. Full text and row decisions are in the local CSV.

## Results

- Candidate rows reviewed: **47**; distinct reports: **46**.
- Confirmed from text: **37** distinct reports (38 candidate rows, including the repeated image-associated row).
- Possibly relevant: **7** distinct reports.
- Cannot determine: **2** distinct reports.
- Not relevant: **0** distinct reports.

### Event-wise distinct report counts

| Event | Confirmed | Possibly relevant | Cannot determine | Not relevant |
|---|---:|---:|---:|---:|
| `hurricane_harvey` | 2 | 1 | 1 | 0 |
| `hurricane_irma` | 9 | 3 | 1 | 0 |
| `hurricane_maria` | 26 | 3 | 0 | 0 |
| `srilanka_floods` | 0 | 0 | 0 | 0 |

## Representative reviewed examples

- **Confirmed — storm surge (Harvey, `906733384042414080`):** “Watching for some coastal storm surge...” Directly describes monitoring a coastal hazard.
- **Possibly relevant — oil spill (Harvey, `907095681185153024`):** “...oil spill gulf-#irma, how many die?” The reference merits follow-up, but the fragment does not substantiate an incident.
- **Cannot determine — surge/river phrasing (Harvey, `907413526175784960`):** “...a storm surge-powered river in our back yard.” It names surge but does not establish a coastal/ocean setting.
- **Confirmed — high waves (Maria, `910559723770040326`):** “High waves on #Caribbean side and boulders thrown on shore...” Direct text about wave impact. This ID has two image-associated rows and counts once as a report.
- **Possibly relevant — tsunami warning (Maria, `910547919278919680`):** the headline mentions a tsunami warning; it is not evidence that a tsunami occurred.
- **Possibly relevant — ocean condition (Maria, `910693466744721408`):** high sea-surface temperatures are described as fueling Maria; relevant ocean context, not a direct impact report.

## Candidate-level file

`outputs/tables/ocean_hazard_manual_review.csv` contains one row for each original candidate row: ID, event, source row, original report text, exact matched phrase(s), candidate-topic labels, relevance category, rationale, supported hazard categories, and review status. Duplicate candidate rows are retained.
