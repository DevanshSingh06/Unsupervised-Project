# CrisisMMD duplicate audit

## Scope and method

All four original, revision-pinned event TSVs were read without modification. A duplicate report was evaluated by `tweet_id`; text identity used exact, unnormalized `tweet_text` equality. Source row numbers in CSV tables are one-based data-row positions after the header. Annotation comparisons include source text/image informativeness, humanitarian, damage, and confidence fields. No annotator identity field is present in the 15-column TSV schema.

**Source:** QCRI/CrisisMMD v2.0, revision `10a5626ba112ab9c50369c473a2062bcf205d708`; [dataset](https://huggingface.co/datasets/QCRI/CrisisMMD/tree/10a5626ba112ab9c50369c473a2062bcf205d708). License: CC BY-NC-SA 4.0. These are locally generated research adaptations; raw TSVs remain unchanged.

## Findings

- Source rows: **14,516**; distinct tweet IDs: **12,838**; distinct exact tweet texts: **12,838**.
- Repeated-ID groups: **966**, spanning **1,678** rows beyond one row per ID. Group size is 2–4 records.
- Every repeated ID has identical tweet text (**966/966**); no repeated ID has multiple text variants.
- No tweet ID occurs in multiple event files (**0 cross-event duplicate-ID groups**); all duplicate groups are within their event file.
- Every repeated-ID group has distinct image IDs; **0** repeated source rows are exact copies across all source columns. The records are repeated post text with separate image-associated rows.
- Annotation values vary in **691/966** duplicate-ID groups: text annotation fields in **35**, image annotation fields in **690**. This counts changed labels and/or confidence values.
- Groups with variation by field: `text_info`: 21; `text_info_conf`: 33; `image_info`: 246; `image_info_conf`: 592; `text_human`: 21; `text_human_conf`: 33; `image_human`: 342; `image_human_conf`: 592; `image_damage`: 229; `image_damage_conf`: 258.
- The source has no annotator/worker/reviewer field. Annotation values vary across image-associated rows, but the data does **not** establish independent annotator records or identify annotators.
- Exact duplicate-text groups: **966**; all map to a single repeated tweet ID. Exact texts shared by different IDs: **0**.

## Duplicate groups by event

| Event | Source rows | Unique IDs | Duplicate ID groups | Excess rows | Rows in duplicate groups | Text annotation variation groups | Image annotation variation groups |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hurricane_harvey` | 4,434 | 3,992 | 252 | 442 | 694 | 8 | 172 |
| `hurricane_irma` | 4,504 | 4,021 | 293 | 483 | 776 | 11 | 241 |
| `hurricane_maria` | 4,556 | 3,995 | 322 | 561 | 883 | 12 | 232 |
| `srilanka_floods` | 1,022 | 830 | 99 | 192 | 291 | 4 | 45 |

## Representative examples

- `901646074527535105` (hurricane_harvey; 4 image-associated rows): “RT @ajwamood: #ajwamood : Harvey the first major hurricane to strike the #US since 2005 , causes at least 1 fatality https://t.co/RvDkebyAAC” Varying annotation fields: `image_damage_conf`.
- `901646123080830976` (hurricane_harvey; 4 image-associated rows): “RT @yIIeza: When we get back to SCHS after Harvey hits : https://t.co/kHMnnURUAA” Varying annotation fields: `text_info, text_info_conf, image_info, image_info_conf, text_human, text_human_conf, image_human, image_human_conf, image_damage, image_damage_conf`.
- `901650362410688513` (hurricane_harvey; 4 image-associated rows): “RT @zachrogers03: Prayers needed in Rockport, we took quite a blow #Harvey https://t.co/F7nm1ElXQU” Varying annotation fields: `image_damage, image_damage_conf`.

## Interpretation and deduplication policy

The structure is one tweet ID and identical text attached to multiple image IDs (2–4 source rows). Image labels/confidences vary for many records; some text-level annotation fields also vary. These are meaningful image/annotation-level observations, not evidence that extra rows are erroneous.

**Recommended policy:** preserve all original TSV rows. Keep an image-level table keyed by event, tweet ID, and image ID (or original row key), preserving every annotation. For report-text analysis, create a separate report-level view with one row per `(event, tweet_id)` only after verifying identical text within each group; retain links to all source rows/images and document how differing annotations are handled. Do not select one annotation arbitrarily or collapse annotations without an explicit aggregation protocol.

## Detailed tables

- `outputs/tables/crisismmd_duplicate_summary_by_event.csv` — event counts.
- `outputs/tables/crisismmd_duplicate_id_audit.csv` — repeated IDs, source row/image links, exact-text check, and annotation differences.
- `outputs/tables/crisismmd_duplicate_text_audit.csv` — exact repeated text with all IDs, events, rows, and image IDs.
