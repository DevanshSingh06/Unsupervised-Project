# CrisisMMD vs. CrisisLex T26/T6: dataset suitability comparison

## Summary decision

CrisisLex is a **stronger text-volume and event-diversity candidate than the
selected CrisisMMD subset**, but it is **not established as a sufficient
primary ocean-hazard dataset**. It contains substantially more actual report
text (36,320 source rows versus 14,516 image-associated CrisisMMD rows) and
seven unique selected events rather than four. However, the CrisisLex review
contains 148 keyword-discovered rows that remain unadjudicated; none is
counted as a confirmed ocean-hazard report in this phase. The dataset labels
measure informativeness/source/type or relevance to the general crisis, not
ocean-hazard category. CrisisLex text rights also remain incompletely
documented: the GitHub MIT license describes “Software,” while no separate
tweet-text license or platform-rights grant was found. The project operator
confirmed non-commercial academic permission for local inspection, but no
written source/platform terms were supplied.

**Recommendation:** use CrisisLex as a potentially useful supplementary
dataset, and continue seeking a purpose-built ocean/coastal-hazard corpus for
the primary analysis. Neither CrisisMMD nor the reviewed CrisisLex subset can
currently be justified as the primary dataset for broad ocean-hazard
similarity research.

## Counts and data availability

| Measure | CrisisMMD selected four TSVs | CrisisLexT26 selected six events | CrisisLexT6 selected three events |
|---|---:|---:|---:|
| Source rows with text | 14,516 image-associated rows | 6,248 labeled text rows | 30,072 labeled text rows |
| Distinct tweet IDs in text records | 12,838 | 6,248 | 30,068 |
| Distinct exact texts in collection/event files | 12,838 | 5,816 (sum of event-level unique texts) | 27,867 (sum of event-level unique texts) |
| Selected event folders | 4 | 6 | 3 (2 overlap with T26) |
| Exact duplicate-ID excess rows | 1,678 | 0 | 4 |
| Exact repeated-text excess rows within event files | 1,678 | 432 | 2,205 |
| Duplicate-ID excess rows / source text rows | 11.56% | 0.00% | 0.01% |
| Repeated-text excess rows / source text rows | 11.56% | 6.91% | 7.33% |
| Ocean-hazard keyword candidate rows | 47 | 13 | 135 |

Across both CrisisLex collections there are 36,320 text rows, 36,316 distinct
IDs, and 33,563 distinct texts when compared globally (including duplicate
texts shared across events). Within-event exact-text excess rows total 2,637;
cross-event text repeats add 120 more. In CrisisMMD, repeated IDs have
identical report text but distinct image IDs and differing annotations; these
are image-associated records rather than exact duplicate source rows.

### Critical distinction: event totals versus usable text

- **CrisisLexT26:** selected ID files contain 53,103 rows / 53,066 distinct
  IDs. Only 6,248 IDs have text in the released labeled-text files.
  **46,818 unique IDs have no released text**, including 46,524 IDs marked
  included (`Y`). The remaining ID-only records were not hydrated.
- **CrisisLexT6:** the selected archive supplies 30,072 labeled text rows.
  It does not include full event-wide ID-only lists, so event-wide IDs without
  text cannot be counted. The official page's keyword/geo sample totals
  (including multi-million counts for Sandy) are not the text-bearing records
  and are not treated as unique ID inventories.
- **CrisisMMD:** 14,516 rows reduce to 12,838 distinct tweet IDs/texts because
  each post may have multiple image rows.

## Event diversity and ocean-hazard relevance

The selected CrisisLex set covers the 2012 Sandy hurricane, two typhoon
events, and flood events in the Philippines, Manila, Alberta, and Queensland.
Alberta and Queensland appear in both T26 and T6; together the selections
represent seven distinct event names. CrisisMMD covers Harvey, Irma, Maria,
and Sri Lanka floods.

Keyword discovery in CrisisLex found **148 source rows**: 65 Sandy, 13 in
selected T26 records, 4 Alberta T6 rows, and 66 Queensland T6 rows (the
remaining T26/T6 counts are event-specific in
`outputs/tables/crisislex_event_inspection.csv`). Topic hits were:

| Keyword topic | Candidate rows |
|---|---:|
| High waves/surf | 65 |
| Tsunami | 43 |
| Storm surge/tide | 20 |
| Coastal flooding | 13 |
| Oil spill | 6 |
| Other ocean/coastal hazards | 1 |

The counts are **candidate mentions only** and may include overlaps or
irrelevant uses. In this dataset all 148 candidates remain
`pending_manual_review`; there are no Phase 2F confirmed classifications.
Examples illustrate why: a Sandy record forecasts storm surge, a Queensland
record mentions rough waves at Alexandra Headland, while multiple Sandy
“tsunami” matches are jokes or unrelated references. An Alberta oil-spill
headline concerns an inland flood context and needs review before being
considered ocean-relevant.

For comparison, Phase 2E manually reviewed 46 distinct CrisisMMD candidates:
37 were confirmed text-relevant, 7 possibly relevant, and 2 could not be
determined. This difference should not be read as a direct performance
comparison: the candidate keyword sets, event scope, and review state differ.
Neither CrisisLex candidate counts nor CrisisMMD event names establish
ocean-hazard coverage or candidate-screen recall.

The combined CrisisLex keyword-hit count is 148/36,316 (0.41% of distinct
text-bearing IDs), with **zero adjudicated in this phase**. CrisisMMD had 46
distinct keyword candidates among 12,838 unique reports (0.36%), of which 37
were confirmed by the Phase 2E text-only review (0.29% of its unique reports).
These rates use different screens and should not be interpreted as a
head-to-head recall or dataset-quality benchmark.

## Labels and metadata

| Dataset | Available labels/annotations | Metadata gaps and restrictions |
|---|---|---|
| CrisisMMD | Informativeness, text/image humanitarian categories, image damage, confidence scores | No row-level timestamp, location, language, or ocean-hazard label in selected TSVs. Multiple images per tweet; keep image rows and annotations traceable. |
| CrisisLexT26 | Informativeness, information type, information source; authors report majority vote from at least three annotators | Separate all-ID file contains timestamp and inclusion status, but many IDs have no text. Event description location/time is event-level only. No ocean-hazard label. |
| CrisisLexT6 | On-topic/off-topic with respect to the event; authors describe majority vote from at least three annotators | No full event-wide ID-only lists in selected release and no report-level timestamp/location fields in text CSV. No ocean-hazard label. |

All labels, event identities, and event metadata are documentation or
evaluation-only fields. None may be used as clustering features. No timestamp,
location, or language was invented.

## Licensing, use, and citations

- **CrisisMMD:** dataset card, repository metadata, and included license text
  identify CC BY-NC-SA 4.0. Non-commercial use, attribution, modification
  notices, and ShareAlike obligations apply; review platform and third-party
  rights separately.
- **CrisisLex:** the official collection page links the v1.0 archives and
  GitHub repository. The repository has an MIT license, but its text describes
  the “Software”; no separate tweet-text license or platform-rights statement
  was found in the collection documentation. The project operator confirmed
  non-commercial academic permission for this local inspection. Before
  redistribution, obtain written confirmation of the applicable tweet-text
  and platform terms. The archives are not being redistributed.

Required collection citations:

- CrisisLexT26: A. Olteanu, S. Vieweg, and C. Castillo (2015). “What to Expect
  When the Unexpected Happens: Social Media Communications Across Crises.”
  ACM CSCW 2015.
- CrisisLexT6: A. Olteanu, C. Castillo, F. Diaz, and S. Vieweg (2014).
  “CrisisLex: A Lexicon for Collecting and Filtering Microblogged
  Communications in Crises.” AAAI ICWSM 2014.
- CrisisMMD: F. Alam, F. Ofli, and M. Imran (2018). “CrisisMMD: Multimodal
  Twitter Datasets from Natural Disasters.” AAAI ICWSM 2018.

Official CrisisLex collection details and repository:
[CrisisLex data collections](https://crisislex.org/data-collections.html),
[CrisisLexT26 release](https://github.com/sajao/CrisisLex/tree/d67cddd51131dbb28842209014f67cffe359ff42/data/CrisisLexT26),
[CrisisLexT6 release](https://github.com/sajao/CrisisLex/tree/d67cddd51131dbb28842209014f67cffe359ff42/data/CrisisLexT6).

## Research recommendation

CrisisLex is **stronger than the selected CrisisMMD subset for text quantity
and diversity of selected disaster events**, but its ocean-hazard suitability
has not been established. The 148 candidate mentions still require manual
review and the corpus is a broad crisis dataset. The T26 text subset is much
smaller than its full ID list; T6 does not provide complete ID-only inventories.
Neither has ocean-hazard-specific labels, and CrisisLex text licensing remains
less clearly documented than CrisisMMD's.

Proceed with a dedicated, legally documented ocean/coastal-hazard corpus for
the primary research objective. CrisisLex can be retained as a supplementary
dataset after manual candidate review and written data/platform terms are
recorded. Do not start TF-IDF, similarity calculations, or clustering until the
primary corpus and report-level relevance protocol are decided.
