# Phase 3A — Incident Identity and Data Leakage Audit

**Status:** Read-only investigation complete. No datasets, splits, source files, or experiments were modified.

## 1. Evidence inspected

The audit used:

- `data/processed/disaster_tweet_corpus_2020/ocean_hazard_gold_standard_807.csv`
- the existing train, validation, and test gold-standard CSVs
- `outputs/reports/ocean_hazard_gold_standard_summary.md`
- `outputs/reports/ocean_hazard_gold_standard_summary.json`
- `config/experiment.json`
- `src/data/disaster_tweet_corpus_finalization.py`
- the dataset, annotation, duplicate, and event-concentration documentation

The corpus has 807 source-traceable rows: 565 train, 121 validation, and 121 test. The split implementation stratifies `Human reviewer label` and does not accept a group column. It consequently provides label-stratified random row splits, not group-isolated evaluation.

The character TF-IDF reproduction used `TfidfVectorizer(analyzer="char", ngram_range=(3, 5))`, fitted across the combined cross-split records, and pairwise cosine similarity. This reproduces the previously reported counts:

| Threshold | Cross-split pairs |
|---:|---:|
| >= 0.90 | 9 |
| >= 0.85 | 24 |
| >= 0.80 | 68 |

The threshold procedure is a template/near-text lead, not incident evidence.

## 2. Near-duplicate cross-split analysis

All 24 pairs at cosine similarity >= 0.85 are listed below. “Source reference” means the candidate ID and source event/file family. The original text is preserved exactly as stored in the gold-standard CSV, including placeholders and encoding artifacts.

### Pair-level findings

| # | Score | Report A | Report B | Same incident? | Templated about different reports/incidents? | Decision | Confidence |
|---:|---:|---|---|---|---|---|---|
| 1 | 0.956869 | Train; `382821772698984448`; `earthquake-pakistan-2013`; Southern Alaska alert | Validation; `382835754302308353`; `earthquake-pakistan-2013`; Northern Alaska alert | No evidence | Yes: USGS bot template with location/date fields | Keep separate; isolate the USGS template family | High |
| 2 | 0.947693 | Train; `382834099846537216`; `earthquake-pakistan-2013`; SW of Manley Hot Springs, Alaska | Test; `382824575886970880`; `earthquake-pakistan-2013`; NNE of Manley Hot Springs, Alaska | No evidence | Yes: same breaking-alert template, different locations/directions | Keep separate; isolate the template family | High |
| 3 | 0.941784 | Train; `382821132958572545`; `earthquake-pakistan-2013`; NW of Geysers, California | Test; `503643990122442752`; `earthquake-california-2013`; ESE of Geysers, California | No | Yes: separate USGS alerts, one cross-misrouted source file | Keep separate; isolate the template family and preserve source labels | High |
| 4 | 0.918377 | Validation; `382829291991748608`; `earthquake-pakistan-2013`; Central California, October | Test; `382825788300460032`; `earthquake-pakistan-2013`; Northern California, October | No evidence | Yes: USGS alert template for different places | Keep separate; isolate template family | High |
| 5 | 0.915863 | Validation; `382835754302308353`; Northern Alaska, October | Test; `382825788300460032`; Northern California, October | No | Yes: different place and bot alerts | Keep separate; isolate template family | High |
| 6 | 0.915199 | Train; `382816039899521024`; Central California, September | Validation; `382829291991748608`; Central California, October | No evidence | Likely separate USGS alerts on different dates | Keep separate; isolate template family | High |
| 7 | 0.912459 | Train; `382819659411509249`; Northern California, September | Test; `382825788300460032`; Northern California, October | No evidence | Likely separate USGS alerts on different dates | Keep separate; isolate template family | High |
| 8 | 0.911891 | Train; `382825313786662912`; Northern Alaska, September | Validation; `382835754302308353`; Northern Alaska, October | No evidence | Likely separate USGS alerts on different dates | Keep separate; isolate template family | High |
| 9 | 0.902952 | Train; `382827324007129088`; Southern California | Test; `382821588863029248`; Southern Alaska | No | Yes: distinct locations in the same past-hour alert template | Keep separate; isolate template family | High |
| 10 | 0.899391 | Train; `243393980551811072`; `earthquake-costarica-2012`; “Powerful quake…” | Validation; `243370358244274176`; `earthquake-costarica-2012`; “Strong quake…” | Possibly—both are Costa Rica 2012 tsunami-warning news reports | Yes: headline variants from a shared news template/topic | Preserve together as a provisional Costa Rica warning family; do not assert one tweet identity | Medium |
| 11 | 0.898921 | Train; `382824599034920960`; WNW of Calimesa, California | Validation; `382828408444436481`; WNW of Cobb, California | No | Yes: USGS alerts for different Californian locations | Keep separate; isolate template family | High |
| 12 | 0.888687 | Train; `503643546604544000`; Northern California, August | Test; `382825788300460032`; Northern California, October | No evidence | Likely separate USGS alerts in a recurring template | Keep separate; isolate template family | Medium-high |
| 13 | 0.885267 | Train; `382831097651814400`; ESE of Anza, California | Test; `503643990122442752`; ESE of Geysers, California | No evidence | Yes: USGS alerts for different locations | Keep separate; isolate template family | High |
| 14 | 0.881743 | Train; `382825313786662912`; Northern Alaska, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 15 | 0.880099 | Train; `382819659411509249`; Northern California, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 16 | 0.873105 | Train; `382821772698984448`; Southern Alaska, October | Test; `382825788300460032`; Northern California, October | No | Yes: recurring USGS template with different places | Keep separate; isolate template family | High |
| 17 | 0.869712 | Train; `382815776425525248`; Southern California, September | Test; `382825788300460032`; Northern California, October | No evidence | Yes: recurring USGS template, different place/date | Keep separate; isolate template family | High |
| 18 | 0.869074 | Train; `382819801800126464`; Southern Alaska, September | Validation; `382835754302308353`; Northern Alaska, October | No evidence | Likely separate USGS alerts on different dates | Keep separate; isolate template family | High |
| 19 | 0.869056 | Train; `382819801800126464`; Southern Alaska, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 20 | 0.867433 | Train; `382815776425525248`; Southern California, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 21 | 0.865441 | Train; `243369645195792384`; CNN Costa Rica tsunami-alert headline | Validation; `243368693072023552`; Costa Rica tsunami-alert headline | Possibly—the same Costa Rica 2012 earthquake-warning topic | Yes: close headline rewrites | Preserve together as a provisional Costa Rica warning family; do not claim exact tweet identity | Medium |
| 22 | 0.861804 | Train; `382822552768233472`; Central Alaska, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 23 | 0.857215 | Train; `382816039899521024`; Central California, September | Validation; `382821085013868544`; Nevada, September | No | Yes: USGS template with different regions | Keep separate; isolate template family | High |
| 24 | 0.853497 | Train; `382815442080776193`; Puerto Rico region, `earthquake-pakistan-2013` | Validation; `246281909850742784`; Puerto Rico region, `earthquake-costarica-2012` | No confirmed evidence | Yes: cross-file copy of a Puerto Rico USGS template | Keep separate; isolate template family and correct both source-event labels from text-only incident metadata | Medium-high |

### Original texts for the 24 pairs

The texts below are the exact stored report values:

1. `382821772698984448`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382835754302308353`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
2. `382834099846537216`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m sw of manley hot springs, alaska <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382824575886970880`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m nne of manley hot springs, alaska <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
3. `382821132958572545`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m nw of the geysers, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `503643990122442752`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m ese of the geysers, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
4. `382829291991748608`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> central california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
5. `382835754302308353`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
6. `382816039899521024`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> central california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382829291991748608`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> central california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
7. `382819659411509249`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
8. `382825313786662912`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382835754302308353`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
9. `382827324007129088`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern california <URL> <HASHTAG> pasthour <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
   `382821588863029248`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern alaska <URL> <HASHTAG> pasthour <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
10. `243393980551811072`: “powerful quake hits costa rica, tsunami warning issued - yahoo! news <URL> via @yahoonews”  
    `243370358244274176`: “strong <NUMBER> quake hits costa rica, tsunami warning issued - yahoo! news <URL> via @yahoonews”
11. `382824599034920960`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m wnw of calimesa, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382828408444436481`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m wnw of cobb, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
12. `503643546604544000`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: august <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
13. `382831097651814400`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m ese of anza, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `503643990122442752`: “ã€ <HASHTAG> usgs <HASHTAG> breakingã€‘ m <NUMBER> <NUMBER> m ese of the geysers, california <URL> <HASHTAG> pasthour <HASHTAG> <NUMBER> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
14. `382825313786662912`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
15. `382819659411509249`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
16. `382821772698984448`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
17. `382815776425525248`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382825788300460032`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern california: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
18. `382819801800126464`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern alaska: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382835754302308353`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> northern alaska: october <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
19. `382819801800126464`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern alaska: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
20. `382815776425525248`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> southern california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
21. `243369645195792384`: “cnn news tsunami alert as <NUMBER> quake strikes off costa rica: a tsunami alert is issued for central america after  <REPEAT> <URL>”  
    `243368693072023552`: “tsunami alert as <NUMBER> quake strikes off costa rica: a tsunami alert is issued for central america after a <NUMBER> mag  <REPEAT> <URL>”
22. `382822552768233472`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> central alaska: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
23. `382816039899521024`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> central california: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `382821085013868544`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> nevada: september <NUMBER> <NUMBER> <NUMBER> <NUMBER> gmt <URL> <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”
24. `382815442080776193`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> puerto rico region <URL> <HASHTAG> pastday <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”  
    `246281909850742784`: “ã€ <HASHTAG> usgs <HASHTAG> alertã€‘ m <NUMBER> puerto rico region <URL> <HASHTAG> pasthour <HASHTAG> earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan”

## 3. Source-event metadata audit

There are 24 distinct source-event labels, all inherited as source NDJSON file names. These labels identify collection/archive provenance; they are not verified incident IDs.

| Source-event label | Rows | Audit finding | Confidence |
|---|---:|---|---|
| `earthquake-chile-2013` | 468 | Dominant group (58.0%). It spans all three existing splits and likely contains heterogeneous Chile earthquake/tsunami-report text, not one demonstrated incident. | High that the label is broad provenance; low that it identifies one incident |
| `earthquake-costarica-2012` | 67 | Defensible as a collection incident family, but includes warnings, headlines, and some unrelated text. It should not absorb every Costa Rica-linked report automatically. | Medium |
| `earthquake-pakistan-2013` | 62 | Strong evidence of misrouting: inspected records include USGS alerts for Alaska, California, Nevada, and Puerto Rico. These are template reports, not Pakistan incidents. | High |
| `hurricane-sandy-2012` | 60 | The source event may contain Sandy reporting, but 60 records are not evidence of one Sandy incident; text review is needed to separate warning, impact, and unrelated mentions. | Medium |
| `hurricane-maria-2017` | 36 | Likely a collection-level hurricane family, but text may mention different locations and phases. | Medium |
| `hurricane-hagupit-2014` | 23 | Collection-level family with storm-surge/high-surf text. | Medium |
| `hurricane-irma-2017` | 15 | Collection-level family; geography and hazard subtopics vary. | Medium |
| `earthquake-bohol-2013` | 12 | Collection-level earthquake/tsunami threat family; source event label is plausible but no incident-level timestamp/location table exists. | Medium |
| `flood-colorado-2013` | 12 | Source event is plausible for collection provenance, but the reviewed rows describe inland river/oil-spill reports rather than ocean hazards. | High about provenance, high that they should not be grouped as coastal incidents |
| `flood-queensland-2013` | 8 | Collection-level family with Queensland coastal/flood context. | Medium |
| `earthquake-guatemala-2012` | 7 | Collection-level offshore earthquake/alert family. | Medium |
| `earthquake-california-2013` | 5 | Mostly inland/USGS-style records; the source event does not establish a coastal incident. | Medium |
| `flood-alberta-2013` | 5 | Collection-level inland flood/oil-spill group, not an ocean-hazard incident group. | High |
| `flood-india-2014` | 5 | Mixed text/hazard categories; source event is archive provenance, not incident identity. | Medium |
| `hurricane-yolanda-2013` | 4 | Collection-level typhoon family. | Medium |
| `earthquake-mexico-2017` | 4 | Plausible collection-level tsunami-warning family. | Medium |
| `hurricane-harvey-2017` | 4 | Collection-level hurricane family. | Medium |
| `hurricane-pam-2015` | 3 | Collection-level cyclone family. | Medium |
| `transportation-la-train-crash-2013` | 2 | Collection-level irrelevant event; it must not be used as an ocean-hazard incident family. | High |
| `earthquake-nepal-2018` | 1 | One text is irrelevant music content; source event does not establish an ocean-hazard incident. | High |
| `flood-philipinnes-2012` | 1 | One metaphorical “tsunami” text; source event is a misspelled collection name, not incident identity. | High |
| `other-singapore-haze-2013` | 1 | The source event is unrelated to the one text's reviewed meaning. | High |
| `tornado-joplin-2011` | 1 | Collection-level tornado provenance, not an ocean-hazard incident. | High |
| `tornado-oklahoma-2013` | 1 | Text may refer to storm surge; source event is not proof of the hazard or incident. | Medium |

### Incorrect assignments and mixed identities

- `earthquake-pakistan-2013` is demonstrably contaminated with USGS alerts for Alaska, California, Nevada, and Puerto Rico. It cannot be treated as a Pakistan incident group.
- The USGS alerts across Pakistan, California, and Costa Rica source files show that source-event provenance is not incident identity and can be the same text template under different folders.
- Costa Rica, Chile, and Sandy records may contain news variants or multiple locations/time phases. One label should not be silently interpreted as one physical incident.
- The flood, tornado, transportation, haze, and Nepal source-event folders include many texts that human review marks irrelevant. Source-event and hazard relevance are independent dimensions.
- Chile's 468 records require special control; it is 58.0% of the corpus and dominates label and source concentration.

## 4. Proposed incident-group assignments

No corrected incident column should be invented in this phase. The only defensible preliminary assignments are template/collection families, because tweet ID, timestamp, location, and external incident verification are absent or incomplete.

| Provisional assignment | Records / evidence | Recommended treatment | Confidence |
|---|---|---|---|
| USGS automated alert family | The repeated `<HASHTAG> usgs <HASHTAG> ... earthquake <HASHTAG> tsunami <HASHTAG> prayfromjapan` variants | Keep the whole family isolated from all holdouts. Do not assign reports to source-event folders as incidents. | High |
| Costa Rica 2012 tsunami-warning news family | Yahoo/CNN headline variants and other Costa Rica tsunami warning text | Keep one family; retain separate tweet/report IDs. Same incident status remains provisional. | Medium |
| Chile archive family | 468 records in `earthquake-chile-2013` | Preserve as archive provenance only until locations, dates, and incident boundaries are established. | Medium-low |
| Hurricane archive families | Sandy, Maria, Irma, Hagupit, Harvey, Pam, Yolanda | Preserve by source archive, not as a verified incident ID. Split no report family across holdouts. | Medium |
| Non-hazard collection reports | Alberta/Colorado floods, Joplin/Oklahoma tornado, Singapore haze, Nepal music, Philippines metaphorical text | Exclude from incident clustering if the purpose is physical ocean-hazard incidents; keep in relevance audit. | High |

### Identity limitation

The corpus does not provide a verified `incident_id`, timestamp, location, or event-level ground-truth key. Candidate IDs are report IDs, not incident IDs. The NDJSON file name is collection provenance. Therefore, a defensible incident partition cannot be generated from the available data alone. The current evidence supports source/template-family isolation, not indisputable incident merging.

## 5. Proposed group-aware split strategy

### Existing splits

The current splits are unsuitable as incident-generalization splits:

- 16 of 24 source-event labels occur in more than one existing split.
- 24 cross-split near-duplicates occur at >= 0.85.
- the split process used no source-event or template-family grouping.
- Chile has 468 rows and appears in train, validation, and test.
- a seed-42 source-event GroupShuffleSplit example was not balanced: 653/54/100 rows across 16/4/4 groups, and validation had no `Possibly relevant` or `Cannot determine` records.

Therefore, do not represent the existing train/validation/test files as group-isolated generalization evidence.

### Recommended split units

1. **Lowest-risk unit:** `source_reference = source_file + source_line_number` for duplicate-report identity.
2. **Practical leakage unit:** source-event label plus a manually identified template family.
3. **Descriptive unit:** report text template family (for example USGS or Costa Rica news headlines).
4. **Target unit:** verified incident ID, available only after external or adjudicated incident identity review.

The source-event-only split is not equivalent to incident-level isolation. It is useful as a conservative fallback and should be combined with template-family isolation.

### Group-aware split feasibility

- The 24 source-event groups are too few and highly imbalanced for a confident fixed 70/15/15.
- Eight groups are not represented outside their principal split; leaving these as a single holdout is also unstable.
- Chile alone has 468 records.
- Human relevance has only 15 `Possibly relevant` records and one `Cannot determine` row.
- A fixed holdout can easily evaluate class proportions with no meaningful support.

**Recommendation:** do not force 70/15/15. Until incident identities and additional groups are obtained, use grouped cross-validation as the primary generalization stress test. If fixed holdouts are required, select holdout groups by explicit size and class balance, lock test before parameter search, and report the exact group/size support. This project currently cannot provide a defensible 70/15/15 incident-level split.

For a larger future corpus, use a locked test of independent incident groups with validation of independent incident groups and leave-one-incident-family-out or repeated GroupKFold cross-validation.

## 6. Separation of experimental tracks

### Track A — Exploratory clustering

- Analyze all 807 reports.
- Preserve source metadata and report IDs.
- Compare cosine, Euclidean, and Jaccard representations.
- Use diagnostics: source-family concentration, near-duplicate density, text-family composition, and human-label composition.
- Do not call this held-out or generalization evidence.
- Do not use human relevance, hazard category, event context, or source event as a clustering feature.

### Track B — Generalization evaluation

- Build group-aware validation/test partitions only after incident/template identities are adjudicated.
- Put each source/template family completely within one split.
- Use validation only for parameter selection.
- Lock test data and do not inspect or tune against it.
- Run final evaluation once.
- Report train/validation/test group identities and class counts for every run.
- Use incident-level or, at minimum, source-and-template-level leakage diagnostics.

No implementation should proceed until the incident identity and holdout feasibility decisions in this report are approved.

## 7. Feasibility and limitations

- 807 records support only a small, source-concentrated descriptive feasibility study.
- The human-reviewed corpus is useful for text relevance analysis, but it is not sufficient for robust incident generalization.
- 680 of 807 labels are `Confirmed ocean/coastal hazard`; rare categories are under-supported.
- Chile represents 468 records and will dominate any clustering or fixed split.
- 24 source-event labels are not 24 incident IDs.
- Incident assignment cannot be reconstructed reliably from the available report text alone.
- The 24-pair audit found strong template leakage, especially for USGS alerts.
- Similarity thresholds can isolate likely template families but cannot prove that two reports describe the same incident.
- External location/time verification is needed before incident merges or a final source-independent split.

## 8. Recommended modelling experiment design

If approved for implementation later:

1. Run no training or clustering in this audit stage.
2. Create the exploratory all-corpus analysis first.
3. Pre-specify feature representations and parameter grids for cosine, Euclidean, and Jaccard.
4. Define text/template-family and source-family leakage keys.
5. For generalization, begin with leave-source-and-template-family-out grouped cross-validation.
6. Validate only with disjoint source/template groups.
7. Select a fixed test partition only after class and group support are documented.
8. Lock the test partition; use it once for final evaluation.
9. Report uncertainty and sensitivity to the Chile and USGS families.
10. Do not claim event-independent generalization unless incident IDs have been independently established.

## 9. Git repository diagnosis

The actual project directory is:

`C:\Users\chief\Downloads\unsupervised project\Ocean-Hazard-Similarity-Analysis`

The parent directory is `C:\Users\chief\Downloads\unsupervised project`.

The previous `git status` failed because the project directory is not currently inside a Git worktree: `git -C "<project>" rev-parse --show-toplevel` returned `fatal: not a git repository (or any of the parent directories): .git`.

There is no `.git` directory in the project or at the visible parent level. This is not a branch/working-directory mismatch; there is simply no repository metadata available for the current project folder. The working directory is inside the intended project root in the filesystem sense, but it is not a Git working tree.

No repository was initialized, no files were committed, and no remote was pushed.
