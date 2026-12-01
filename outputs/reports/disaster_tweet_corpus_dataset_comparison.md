# CrisisMMD, CrisisLex, and Disaster Tweet Corpus 2020 comparison

## Decision

The **Disaster Tweet Corpus 2020 (DTC)** is the strongest currently available
source for a **provisional candidate dataset**: its incident archive contains
163,718 text records and keyword screening found 807 candidate rows. The
legacy candidate CSV carries 638 IDs labeled confirmed, but the decision
provenance is unaudited and cannot be treated as human-verified ground truth.
All 807 candidates now await human annotation. DTC is not a representative or
comprehensive ocean-hazard corpus. Of the 638 legacy-confirmed IDs, 439
(68.8%) come from the Chile earthquake event file; the source was assembled
for disaster-relevance filtering rather than ocean-hazard research.

DTC is **not ready for an ocean-hazard similarity pilot using confirmed
labels**. It may become suitable for a narrow feasibility study after human
annotation and event-concentration checks. It does not support broad claims
about ocean hazards or hazard-specific clustering quality. Continue to seek
a larger, authorized, ocean/coastal-focused source before treating the study
as generalizable.
Neither CrisisMMD nor CrisisLex is a better-established primary corpus:
CrisisMMD has 37 confirmed distinct-ID candidates, while all 148 CrisisLex
keyword candidates remain unreviewed.

## Actual text availability and review outcomes

Counts are local inspections of the selected/acquired source files. A source
row is not always a unique report. Candidate counts are not estimates of
screen recall.

| Dataset | Text-bearing source rows | Unique IDs | Unique exact texts | Event coverage | Ocean/coastal candidate review |
|---|---:|---:|---:|---|---|
| CrisisMMD v2.0, four selected event TSVs | 14,516 | 12,838 | 12,838 | 4 events | 47 candidate rows / 46 IDs: 37 confirmed, 7 possibly relevant, 2 cannot determine, 0 irrelevant |
| CrisisLexT26/T6, nine selected events | 36,320 | 36,316 | 33,563 | 7 distinct events (two overlap across collections) | 148 candidate rows / 147 IDs: all pending manual review; no confirmed count yet |
| Disaster Tweet Corpus 2020 incident archive | 163,718 | 160,567 | 159,237 | 48 event files / 10 filename-derived disaster types | 807 candidate rows / 801 IDs: legacy labels are 638 confirmed, 43 possibly relevant, 116 irrelevant, 4 cannot determine; 6 rows lack an ID; all await human review |

### Text records are not event or ID totals

- CrisisLex T26 has 6,248 released text rows. Its selected event ID files
  contain 53,066 distinct IDs, 46,818 of which have no text in the released
  labeled-text files. No IDs were hydrated.
- CrisisLex T6 has 30,072 released text rows, but no complete event-wide
  ID-only lists; the archive therefore cannot establish how many other IDs
  lack text.
- All 163,718 DTC rows have non-empty text. There are 160,958 rows with a
  non-empty ID, 160,567 distinct IDs, and 2,760 rows without an ID. The
  candidate review contains 801 non-empty distinct IDs and six rows without
  IDs.
- CrisisMMD's 14,516 rows are image-associated records, not 14,516 distinct
  tweets. Repeated tweet IDs and texts are retained in the source files.

## Duplicate structure

The figures below are excess rows (rows beyond the first in each repeated
group), divided by source text rows. Different corpora use different record
structures, so these rates are descriptive, not a quality ranking.

| Dataset | Repeated-ID excess rows | Repeated exact-text excess rows | Exact full-record duplicate excess rows |
|---|---:|---:|---:|
| CrisisMMD | 1,678 (11.56%) | 1,678 (11.56%) | Not measured as a separate JSON-like record |
| CrisisLex T26/T6 combined | 4 (0.01%) | 2,757 (7.59%), including cross-event repeats | Not measured as a separate full-record fingerprint |
| DTC | 391 (0.24%) | 4,481 (2.74%) | 20 (0.01%) |

For CrisisMMD, repeated IDs have identical report text and multiple
image-associated rows with differing image metadata/annotations. Do not
silently delete these source rows. DTC also contains repeated IDs and repeated
texts; retain provenance and make any report-level deduplication an explicit,
reversible analysis decision. The raw datasets are unchanged.

In the DTC inspection, the 391 repeated-ID groups are pairs: 371 pairs have
different stored text strings, none has different source `relevance` values,
and 22 IDs occur in more than one event file. There are 20 exact full-record
duplicate excess rows. Of the 2,737 repeated-text groups, 2,710 span multiple
event files and two groups contain different `relevance` values. These
overlaps do not establish why records differ; preserve the source text and
event provenance rather than silently selecting a variant.

## Ocean/coastal text review

### CrisisMMD

The 37 confirmed distinct-ID candidates are concentrated in Maria (26), Irma
(9), and Harvey (2); none comes from the selected Sri Lanka floods file. The
review includes storm-surge alerts and high-wave/rip-current reports. Seven
more reports need context and two cannot be determined from text. See the
[CrisisMMD manual review](./ocean_hazard_manual_review.md) and
[suitability assessment](./dataset_suitability_assessment.md).

### CrisisLex

Keyword discovery found 148 candidate rows (147 non-empty IDs) across the
selected CrisisLex events. They are **not confirmed classifications**: all
remain pending manual review. Candidate topics include waves/surf, tsunami,
storm surge, coastal flooding, and oil spill. Its annotations describe general
crisis informativeness, information type/source, or on/off-topic status, not
ocean-hazard classes. The 6,248 T26 text records must not be conflated with
the 53,066 IDs in its event files.

### Disaster Tweet Corpus 2020

The legacy candidate file marks 638 distinct IDs as confirmed, or 0.40% of
the 160,567 unique IDs. This is an unaudited screened-label yield, not
human-verified prevalence or recall. The old review report claimed all 807
rows were human-reviewed, but the file has no auditable reviewer identity,
date, or annotation procedure. The labels' origin is unknown. All 807 rows
now await human annotation; see the [review audit](./disaster_tweet_corpus_ocean_hazard_review.md)
and [readiness report](./primary_dataset_readiness.md). The leading legacy
label event sources are:

| Event source | Confirmed report IDs |
|---|---:|
| `earthquake-chile-2013` | 439 |
| `earthquake-costarica-2012` | 65 |
| `hurricane-maria-2017` | 33 |
| `hurricane-hagupit-2014` | 23 |
| `hurricane-sandy-2012` | 20 |

The top two event files account for 504 of 638 legacy-confirmed IDs (79.0%).
Keyword-topic matches among those legacy-labeled reports include 534 tsunami,
61 storm-surge, 53 high-wave/surf, 8 coastal-flooding, and 51 other-ocean-
hazard matches. These counts overlap and are keyword-derived, not human-
assigned hazard categories. No human hazard-category or event-context
annotations are currently available.

Examples from original text include a Reuters-style report that Chile was
assessing damage after a major quake and tsunami (`451187621901791232`), a
Caribbean-wide tsunami watch after a Costa Rican quake
(`243361403409428480`), and a report that Irma caused storm surge on St. Barts
(`905701790401806336`). These examples show candidate text requiring human
adjudication; they are not independently verified decisions or events. The separate
[legacy review audit](./disaster_tweet_corpus_ocean_hazard_review.md)
documents the provenance limitations and stored legacy counts; the detailed
[candidate CSV](../tables/disaster_tweet_corpus_ocean_hazard_candidates.csv)
retains every candidate row, text, provenance, decision, and rationale.

## Annotations, terms, and limitations

| Dataset | Source annotations | License / use status | Key limitations |
|---|---|---|---|
| CrisisMMD | Humanitarian/informativeness and image damage annotations | CC BY-NC-SA 4.0; non-commercial, attribution, modification notice, and ShareAlike obligations; review third-party/platform rights | No report-level timestamp/location or ocean-hazard labels; image-associated duplicate rows |
| CrisisLex T26/T6 | Informativeness, information source/type, and on/off-topic labels | Repository MIT license describes software; no separate tweet-text license/platform-rights grant located. Operator confirmed non-commercial academic permission for local inspection; clarify terms before redistribution | T26 has 46,818 IDs without released text; T6 has no complete ID inventory; manual ocean-hazard review pending |
| DTC | `relevance` annotation, balanced 81,859/81,859 values | Zenodo record v1.0.0 specifies CC BY 4.0; attribution required; academic use permitted. Review underlying-source/platform rights separately | Annotation means related to the disaster, not ocean hazard; no report-level timestamps or locations; 638 legacy labels are unaudited, event-concentrated, and keyword-screened |

Use source annotations and event identity only as documented provenance or
permitted external-evaluation metadata. Do not use either as clustering input.
Do not treat a keyword match as a confirmed class. The DTC screen is based on
report text and does not establish a candidate-screen false-negative rate.
The inspection code does not use source `relevance` to find candidates; the
legacy classification procedure is undocumented, so its use of that
annotation cannot be independently checked.

Required DTC dataset citation from the official Zenodo record:

> Wiegmann, M., Kersten, J., Klan, F., Potthast, M., & Stein, B. (2020).
> “Analysis of Filtering Models for Disaster-Related Tweets.” Proceedings of
> the 17th ISCRAM. Dataset DOI: [10.5281/zenodo.3713920](https://doi.org/10.5281/zenodo.3713920).

The Zenodo record names this publication but does not provide a separate
publication DOI. It also recommends citations for the underlying source
collections where applicable.

Selected prior-source citations:

- CrisisMMD: Alam, F., Ofli, F., & Imran, M. (2018). “CrisisMMD:
  Multimodal Twitter Datasets from Natural Disasters.” Proceedings of the
  12th International AAAI Conference on Web and Social Media.
  [Dataset source](https://huggingface.co/datasets/QCRI/CrisisMMD).
- CrisisLex T26: Olteanu, A., Vieweg, S., & Castillo, C. (2015). “What to
  Expect When the Unexpected Happens: Social Media Communications Across
  Crises.” ACM CSCW 2015.
  [Collection page](https://crisislex.org/data-collections.html).
- CrisisLex T6: Olteanu, A., Castillo, C., Diaz, F., & Vieweg, S. (2014).
  “CrisisLex: A Lexicon for Collecting and Filtering Microblogged
  Communications in Crises.” Proceedings of ICWSM 2014.
  [Collection page](https://crisislex.org/data-collections.html).

## Deepwater Horizon / GRIIDC lead

The [GRIIDC resource R5.x287.000:0003](https://data.griidc.org/data/R5.x287.000:0003)
is **not the underlying tweet dataset**. It describes the study and its search
method; the repository lists one 9,295-byte methodology TXT file, not tweet
records. The resource says historical tweets were obtained from a service
provider using geospatial and date filters.

The record names Jaishree Beedasy, Thomas Chandler, Tim Slack, and Antonia
Samur-Zuniga as authors, but it does not establish who currently holds or can
authorize access to the underlying tweet corpus. Its CC0 metadata applies only
to the deposited methodology item; the tweet corpus license and access terms
are unknown. No public download or authorized access route for the tweets is
documented. A realistic next step is to ask GRIIDC support
([help@griidc.org](mailto:help@griidc.org)) to identify the current custodian
and then request access and terms from that custodian and the named
researchers. Do not treat the methodology file as the tweet data.

Related publication: Beedasy, J., Samur Zúñiga, A. F., Chandler, T., & Slack,
T. (2020). “Online community discourse during the Deepwater Horizon oil spill:
an analysis of Twitter interactions.” *International Journal of Disaster Risk
Reduction*, 51, 101870. [DOI 10.1016/j.ijdrr.2020.101870](https://doi.org/10.1016/j.ijdrr.2020.101870).

## Research recommendation

Do not treat DTC as ready for a **bounded feasibility pilot using confirmed
ocean/coastal candidates** until the 807 candidate rows have human
annotations. The 638 legacy-confirmed labels are not independently verified.
Do not claim that candidate rows represent all ocean-hazard reporting: the
keyword screen has unknown recall, the corpus is a disaster-filtering
benchmark, and over two-thirds of the legacy-confirmed IDs come from one
event file. Source relevance annotations do not solve the hazard-label or
clustering-evaluation problem.

For a generalizable primary study, pursue an authorized, ocean/coastal-focused
corpus and establish a reproducible report-level relevance and evaluation
protocol first. GRIIDC is a lead to investigate, not an available corpus.
Until that choice is made, preserve all source records and candidate decisions;
do not start preprocessing, vectorization, similarity calculations, or
clustering.
