# CrisisLex T26/T6 schema and handling

## Source and acquisition

- Official collections page: https://crisislex.org/data-collections.html
- Official repository: https://github.com/sajao/CrisisLex
- Repository revision acquired: `d67cddd51131dbb28842209014f67cffe359ff42`
- Dataset release: CrisisLexT26 v1.0 and CrisisLexT6 v1.0
- Raw archive checksums, source URLs, acquisition date, selected event files,
  and permission-review notes are in
  `data/raw/crisislex/release-v1.0-rev-d67cddd51131/acquisition_manifest.json`.

The original release ZIP archives are retained unchanged. Extracted event
files are byte-identical copies of selected archive members. Only the six
requested T26 event folders and three requested T6 event folders were extracted.
No tweet IDs were hydrated or otherwise recovered.

## Selected event files and actual text coverage

### CrisisLexT26

The event folders include:

- `*-tweets_labeled.csv`: tweet ID, text, information source, information type,
  and informativeness.
- `*-tweetids_entire_period.csv`: timestamp, tweet ID, and included/excluded
  flag. This file covers more IDs than the labeled-text file.
- `*-event_description.json`: event-level metadata, not report-level text.

The six selected text files contain **6,248 non-empty text records**. The six
ID files contain **53,103 rows / 53,066 distinct IDs**; **46,818 distinct IDs
do not have text in the released labeled-text files**. Among distinct IDs
marked included (`Y`), 46,524 have no released text. The normalized dataset
contains only records with text; IDs without text are not represented as
reports.

The separate timestamps are not joined into the normalized text rows. Event
dates and locations in event descriptions are not assigned to individual
reports.

### CrisisLexT6

Each selected event has a `*-ontopic_offtopic.csv` containing tweet ID, tweet
text, and an on-topic/off-topic label. The three selected files contain
**30,072 non-empty text records** and 30,068 distinct IDs. The archive does not
include full event-wide ID-only lists, so a count of event IDs without text
cannot be computed. Published keyword/geo sample totals are not text counts
and are not treated as complete unique-ID inventories.

## Normalized mapping

| Normalized field | CrisisLex source | Mapping and restrictions |
|---|---|---|
| `report_id` | `Tweet ID` / `tweet id` | Preserved as text; apostrophes present in some T6 IDs are retained as supplied. |
| `report_text` | `Tweet Text` / `tweet` | Preserved as supplied; no text cleaning or normalization. |
| `timestamp` | Separate T26 all-ID file | Blank in normalized rows; no cross-file join performed. |
| `location` | Event description | Blank; no event-level location is propagated to individual reports. |
| `hazard_category` | Not provided | Blank; crisis topic labels are not ocean-hazard labels. |
| `verified_event_id` | Selected source event folder | Event association metadata only; never a clustering feature. |
| `source_annotation_information_source` | T26 `Information Source` | Retained for documentation/evaluation only. |
| `source_annotation_information_type` | T26 `Information Type` | Retained for documentation/evaluation only. |
| `source_annotation_informativeness` | T26 `Informativeness` | Retained for documentation/evaluation only. |
| `source_annotation_relatedness` | T6 `label` | Retained for documentation/evaluation only. |
| `source_original_row_number` | Source text CSV row | One-based data row after the header, for traceability. |

Annotations must not be used as clustering features. No report timestamp,
location, platform, language, or ocean-hazard category is invented.

Repeated source rows and repeated text are preserved. In the selected T6 text
records, four rows repeat tweet IDs. Exact repeated text is also present
between different IDs, likely including reposts; no rows are silently removed.

## Candidate discovery

`outputs/tables/crisislex_ocean_hazard_candidate_review.csv` contains
keyword-matched source rows for storm surge/tide, coastal flooding, high waves
or surf, tsunami, oil spill, and other selected ocean/coastal hazard terms.
Every row is marked `pending_manual_review`. Keyword matches are not verified
hazard classifications; annotations and event names are not used to assign
relevance. The candidate screen is not exhaustive and false negatives are
possible.

## License and citations

The GitHub repository root has an MIT license whose text covers the
“Software”. The official collection documentation does not state a separate
license for the tweet text or resolve platform rights. The project operator
confirmed non-commercial academic permission for this local inspection; the
applicable publisher/platform terms should be documented before redistribution.
The project does not hydrate IDs or redistribute the raw archives.

Required collection citations from the official CrisisLex page:

- CrisisLexT26: A. Olteanu, S. Vieweg, and C. Castillo (2015). “What to Expect
  When the Unexpected Happens: Social Media Communications Across Crises.”
  Proceedings of the ACM Conference on Computer Supported Cooperative Work and
  Social Computing (CSCW '15).
- CrisisLexT6: A. Olteanu, C. Castillo, F. Diaz, and S. Vieweg (2014).
  “CrisisLex: A Lexicon for Collecting and Filtering Microblogged
  Communications in Crises.” Proceedings of the AAAI International Conference
  on Web and Social Media (ICWSM '14).

## Reproducible commands

Acquire after reviewing permission and platform terms:

```powershell
python -m scripts.acquire_crisislex --confirm-academic-permission --permission-notes "Record the permission source"
```

Inspect the pinned, locally acquired files:

```powershell
python -m scripts.inspect_crisislex
```

The commands refuse to overwrite existing CrisisLex data. The inspection
command writes normalized text under `data/processed/crisislex/`, reports under
`outputs/reports/`, and count/review tables under `outputs/tables/`.
