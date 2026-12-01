# Disaster Tweet Corpus 2020: acquisition and inspection

## Source and terms

- Zenodo DOI: [10.5281/zenodo.3713920](https://doi.org/10.5281/zenodo.3713920)
- Record version: `1.0.0`; published 2020-03-17.
- License: **Creative Commons Attribution 4.0 International (CC BY 4.0)** ([license terms](https://creativecommons.org/licenses/by/4.0/)).
- Downloaded: `2026-11-18T17:40:54+00:00`.
- Original archive: `disaster-tweet-filtering-incident-tweets.zip`, 7,810,806 bytes; SHA-256 `5916408afadd6c7c2e3342ae4ebb6ec251ab0453f59123fab22b82847695d54e`.
- Only the 7.8 MB incident-tweet archive was downloaded. The 194.7 MB tranquil-tweet archive was not downloaded.

Zenodo describes 48 disasters over 10 disaster types and balanced positive/negative examples per disaster, intended for disaster-tweet filtering. Each JSONL row was parsed as a JSON object; source text was copied without normalization.

Required dataset citation:

> Wiegmann, M., Kersten, J., Klan, F., Potthast, M., & Stein, B. (2020). Analysis of Filtering Models for Disaster-Related Tweets. Proceedings of the 17th ISCRAM.

The Zenodo record also lists the earlier datasets/publications from which the collection compiles tweets; cite applicable original sources when using those underlying records.

## Record structure and counts

- Observed JSON object fields per record: `{'id, relevance, text': 163718}`.
- Event JSONL files: 48 across 10 filename-derived disaster-type prefixes.
- Parsed records: 163,718; records with a non-empty ID: 160,958; unique tweet IDs: 160,567.
- Non-empty texts: 163,718; unique exact texts: 159,237; missing/empty text records: 0.
- Records containing a relevance value: 163,718; annotation distribution: `{'0': 81859, '1': 81859}`.
- Exact duplicate JSON records: 20 groups, 20 excess rows.
- Repeated IDs: 391 groups, 391 excess rows. Repeated exact texts: 2,737 groups, 4,481 excess rows.
- Non-empty text length (characters): {'count': 163718, 'min': 6, 'median': 95.0, 'mean': 93.25, 'max': 2941}.

Per-file event distribution and annotation counts are in `outputs/tables/disaster_tweet_corpus_event_inspection.csv`; the complete inspection summary is in `outputs/tables/disaster_tweet_corpus_inspection_summary.csv`.

## Event files and ocean/coastal leads

| Event file | Filename-derived type | Records | Unique IDs |
|---|---|---:|---:|
| `biological-ebola-2014.ndjson` | `biological` | 3,448 | 3,448 |
| `biological-mers-2014.ndjson` | `biological` | 2,658 | 2,658 |
| `earthquake-bohol-2013.ndjson` | `earthquake` | 1,330 | 1,330 |
| `earthquake-california-2013.ndjson` | `earthquake` | 3,346 | 3,346 |
| `earthquake-chile-2013.ndjson` | `earthquake` | 3,840 | 3,840 |
| `earthquake-costarica-2012.ndjson` | `earthquake` | 568 | 568 |
| `earthquake-guatemala-2012.ndjson` | `earthquake` | 390 | 390 |
| `earthquake-iraq-iran-2017.ndjson` | `earthquake` | 966 | 966 |
| `earthquake-italy-2012.ndjson` | `earthquake` | 268 | 268 |
| `earthquake-mexico-2017.ndjson` | `earthquake` | 2,396 | 2,396 |
| `earthquake-nepal-2015.ndjson` | `earthquake` | 5,930 | 5,930 |
| `earthquake-nepal-2018.ndjson` | `earthquake` | 10,592 | 10,592 |
| `earthquake-pakistan-2013.ndjson` | `earthquake` | 3,468 | 3,468 |
| `flood-alberta-2013.ndjson` | `flood` | 9,060 | 9,059 |
| `flood-colorado-2013.ndjson` | `flood` | 1,706 | 1,706 |
| `flood-india-2014.ndjson` | `flood` | 3,594 | 3,226 |
| `flood-manila-2013.ndjson` | `flood` | 1,224 | 1,224 |
| `flood-pakistan-2014.ndjson` | `flood` | 3,514 | 3,514 |
| `flood-philipinnes-2012.ndjson` | `flood` | 1,324 | 1,324 |
| `flood-queensland-2013.ndjson` | `flood` | 6,336 | 6,336 |
| `flood-sardinia-2013.ndjson` | `flood` | 182 | 182 |
| `flood-srilanka-2017.ndjson` | `flood` | 1,480 | 1,480 |
| `hurricane-hagupit-2014.ndjson` | `hurricane` | 3,916 | 3,916 |
| `hurricane-harvey-2017.ndjson` | `hurricane` | 7,706 | 7,706 |
| `hurricane-irma-2017.ndjson` | `hurricane` | 7,782 | 7,782 |
| `hurricane-maria-2017.ndjson` | `hurricane` | 7,674 | 7,674 |
| `hurricane-odile-2014.ndjson` | `hurricane` | 2,458 | 2,458 |
| `hurricane-pablo-2012.ndjson` | `hurricane` | 1,426 | 1,426 |
| `hurricane-pam-2015.ndjson` | `hurricane` | 3,886 | 3,886 |
| `hurricane-sandy-2012.ndjson` | `hurricane` | 12,530 | 11,646 |
| `hurricane-yolanda-2013.ndjson` | `hurricane` | 1,544 | 1,544 |
| `industrial-savar-building-collapse-2013.ndjson` | `industrial` | 1,462 | 1,462 |
| `industrial-texas-explosion-2013.ndjson` | `industrial` | 8,102 | 8,102 |
| `industrial-venezuela-refinery-fire-2012.ndjson` | `industrial` | 124 | 124 |
| `other-russia-meteor-2013.ndjson` | `other` | 1,524 | 1,524 |
| `other-singapore-haze-2013.ndjson` | `other` | 1,328 | 1,328 |
| `societal-boston-bombing-2013.ndjson` | `societal` | 9,576 | 9,576 |
| `societal-brazil-nightclub-fire-2013.ndjson` | `societal` | 478 | 478 |
| `societal-la-airport-shooting-2013.ndjson` | `societal` | 1,630 | 1,630 |
| `tornado-joplin-2011.ndjson` | `tornado` | 3,752 | 1,876 |
| `tornado-oklahoma-2013.ndjson` | `tornado` | 8,056 | 8,056 |
| `transportation-glasgow-helicopter-crash-2013.ndjson` | `transportation` | 1,554 | 1,554 |
| `transportation-la-train-crash-2013.ndjson` | `transportation` | 948 | 948 |
| `transportation-ny-train-crash-2013.ndjson` | `transportation` | 1,498 | 1,498 |
| `transportation-spain-train-crash-2013.ndjson` | `transportation` | 704 | 704 |
| `wildfire-australia-2013.ndjson` | `wildfire` | 1,730 | 1,730 |
| `wildfire-california-2014.ndjson` | `wildfire` | 2,908 | 2,908 |
| `wildfire-colorado-2012.ndjson` | `wildfire` | 1,802 | 1,802 |

Hurricane, typhoon, cyclone, and flood event names are reported as event-level leads only; they are not treated as proof that any individual report describes an ocean/coastal hazard. Text candidate discovery uses explicit ocean/coastal hazard phrases rather than generic hurricane/typhoon mentions, which occur throughout this incident-relevance corpus.

Keyword discovery produced 807 candidate rows. The previous report's statement
that all candidates were human-reviewed is not substantiated by reviewer
identity, review date, or an audit trail. The stored categories (642 confirmed,
43 possibly relevant, 118 irrelevant, and 4 cannot determine) are legacy,
unaudited provisional labels only. All 807 rows now await human review; 801
have IDs and 6 do not. See `primary_dataset_readiness.md` and
`annotation_guidelines.md`. The source `relevance` annotation is disaster
relevance and is never an ocean-hazard label or clustering feature.

## Research safeguards and outputs

- Source ZIP and extracted files are preserved under `data/raw/`; the archive checksum and extraction checksums are recorded in `acquisition_manifest.json`.
- Source relevance labels are available for dataset benchmarking only and must not be used as clustering features.
- No location, timestamp, or hazard category was invented.
- No text preprocessing, vectorization, similarity calculation, or clustering was performed.
- Normalized inspection copy: `data/processed/disaster_tweet_corpus_2020/disaster_tweet_corpus_normalized.csv`.
- Candidate review: `outputs/tables/disaster_tweet_corpus_ocean_hazard_candidates.csv`.
- Manual review report: `outputs/reports/disaster_tweet_corpus_ocean_hazard_review.md`.
- Review counts by category and event: `outputs/tables/disaster_tweet_corpus_ocean_hazard_review_counts.csv` and `outputs/tables/disaster_tweet_corpus_ocean_hazard_event_review_counts.csv`.
