# CrisisLex selected-event inspection

## Source and method

Inspected the preserved official CrisisLexT26 and CrisisLexT6 v1.0 archives at repository revision `d67cddd51131dbb28842209014f67cffe359ff42`. Only the six requested T26 events and three requested T6 events were extracted. The downloaded ZIPs are retained unchanged; normalized records preserve each text-bearing source row. No tweet IDs were hydrated. No source timestamp, location, or language was inferred.

The repository has a top-level MIT license whose text refers to the “Software”; no separate tweet-text data license or platform-rights grant was found in the official collection documentation. The project operator confirmed non-commercial academic permission for this local inspection; the source-specific legal basis and platform terms still require written documentation before redistribution.

## Text records and duplicates

| Collection | Selected events | Text records | Empty text | Unique text-bearing IDs | Duplicate ID groups | Excess ID rows | Duplicate exact-text groups | Excess text rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| CrisisLexT26 | 6 | 6,248 | 0 | 6,248 | 0 | 0 | 237 | 432 |
| CrisisLexT6 | 3 | 30,072 | 0 | 30,068 | 4 | 4 | 767 | 2,205 |

### Per-event counts

| Collection | Event folder | Published count(s) (not text rows) | Text rows | Unique text IDs | ID-file rows | Unique ID-file IDs | Unique IDs without text | Included IDs without text |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| CrisisLexT26 | `2012_Philipinnes_floods` | 2,950 | 1,000 | 1,000 | 2,950 | 2,950 | 1,950 | 1,925 |
| CrisisLexT26 | `2012_Typhoon_Pablo` | 1,944 | 1,000 | 1,000 | 1,977 | 1,977 | 977 | 944 |
| CrisisLexT26 | `2013_Queensland_floods` | 1,223 | 1,200 | 1,200 | 1,223 | 1,223 | 23 | 23 |
| CrisisLexT26 | `2013_Alberta_floods` | 5,887 | 1,000 | 1,000 | 5,887 | 5,875 | 4,875 | 4,788 |
| CrisisLexT26 | `2013_Manila_floods` | 2,032 | 1,000 | 1,000 | 2,033 | 2,032 | 1,032 | 1,031 |
| CrisisLexT26 | `2013_Typhoon_Yolanda` | 38,951 | 1,048 | 1,048 | 39,033 | 39,009 | 37,961 | 37,813 |
| CrisisLexT6 | `2012_Sandy_Hurricane` | keyword sample: 2,775,812; geo sample: 279,454 | 10,008 | 10,008 | not supplied | not supplied | not supplied in archive | not supplied in archive |
| CrisisLexT6 | `2013_Alberta_Floods` | keyword sample: 370,762; geo sample: 166,012 | 10,031 | 10,029 | not supplied | not supplied | not supplied in archive | not supplied in archive |
| CrisisLexT6 | `2013_Queensland_Floods` | keyword sample: 5,393; geo sample: 27,000 | 10,033 | 10,031 | not supplied | not supplied | not supplied in archive | not supplied in archive |

Across the selected text-bearing records there are **36,316 distinct tweet IDs** and **33,563 distinct exact texts** when IDs/texts are compared globally. Collection/event-specific counts remain in the CSV because identical text can occur across source events.

T26 has **53,103** ID-file rows, **53,066** distinct IDs, and **46,818** distinct IDs without text in the released labeled-text files. Of the distinct IDs marked included (`Y`), **46,524** have no released text. There are **0** labeled text IDs absent from their event ID files. The T26 metadata and ID file totals are not text-record counts.

T6 provides only its labeled on-topic/off-topic samples in the release; no event-wide ID-only list is included for the selected events. Therefore the number of event IDs without text cannot be computed from the archive. The event-wide keyword/geo sample counts on the official page must not be subtracted from the text sample as though they were complete unique ID inventories.

## Available annotations

- **CrisisLexT26:** per text row, informativeness, information type, and information source. The authors describe majority-vote labels from at least three crowd workers. The separate ID file provides timestamp and an included/excluded flag, but those were not used as features.
- **CrisisLexT6:** per text row, one on-topic/off-topic label. The collection README says each label is a majority vote among at least three crowd workers.
- All source labels remain in `source_annotation_*` columns for documentation/evaluation only; they are excluded from the candidate review CSV and must not enter clustering features.

## Ocean-hazard candidate discovery (not classifications)

Keyword filtering found **148 source rows** in the nine selected events. Every row is marked `pending_manual_review`; no candidate was automatically called a confirmed ocean hazard.

| Candidate topic | Keyword-matched source rows |
|---|---:|
| coastal_flooding | 13 |
| high_waves_surf | 65 |
| oil_spill | 6 |
| other_ocean_hazards | 1 |
| storm_surge | 20 |
| tsunami | 43 |

Candidates by event:

- `2012_Sandy_Hurricane`: 65
- `2013_Alberta_Floods`: 4
- `2013_Alberta_floods`: 2
- `2013_Queensland_Floods`: 66
- `2013_Queensland_floods`: 7
- `2013_Typhoon_Yolanda`: 4

Representative keyword hits (all remain unreviewed):

- Sandy (`262527235523768320`): “Expect high storm surge, flooding, and extremely damaging winds...”
- Yolanda (`398606909600567296`): “...Tacloban City downtown before and during the storm surge...”
- Queensland (`296508227909214208`): “Some rough seas we experienced from ex tropical cyclone Oswald last week...”
- Sandy tsunami false-positive example (`262453230980694019`): a message about an SAT/“tsunami” promotional hashtag, not a tsunami report.
- Alberta oil-spill lead (`349647428145790978`): “Calgary floods trigger an oil spill and a mass evacuation...” It requires review and does not by itself establish an ocean spill.

Matched text can refer to warnings, quotations, irrelevant comparisons, jokes, or unrelated use of a term. Human review of each candidate is still required. The review CSV preserves original text, matched phrase(s), collection/event provenance, and blank classification/rationale fields.

## Detailed outputs

- `data/processed/crisislex/crisislex_normalized.csv` — all text-bearing source rows with source annotations kept separate and event metadata explicitly identified.
- `outputs/tables/crisislex_event_inspection.csv` — event-level text/ID/duplicate counts.
- `outputs/tables/crisislex_collection_summary.csv` — collection-level duplicate and text counts.
- `outputs/tables/crisislex_ocean_hazard_candidate_review.csv` — keyword candidates, pending human review.

No text preprocessing, vectorization, similarity, or clustering was performed.
