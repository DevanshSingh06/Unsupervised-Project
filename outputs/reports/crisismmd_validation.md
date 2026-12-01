# Dataset validation report: CrisisMMD normalized reports

- **Status:** FAIL
- **Rows:** 14516
- **Columns:** 23
- **Missing required columns:** None
- **Rows with missing report IDs:** 0
- **Rows with missing or empty report text:** 0
- **Rows with missing source dataset:** 0
- **Duplicate report ID rows (after first occurrence):** 1678
- **Duplicate report ID groups:** 966
- **Exact duplicate report-text rows (after first occurrence):** 1678
- **Exact duplicate report-text groups:** 966
- **Invalid non-empty timestamps:** 0

## Report text length (characters)

| Statistic | Value |
| --- | ---: |
| non_empty_text_count | 14516 |
| minimum | 38 |
| median | 122.0 |
| mean | 117.23112427666024 |
| maximum | 179 |

## Missing metadata

| Column | Column absent | Missing values | Missing (%) |
| --- | ---: | ---: | ---: |
| timestamp | False | 14516 | 100.00 |
| location | False | 14516 | 100.00 |
| platform | False | 14516 | 100.00 |
| hazard_category | False | 14516 | 100.00 |
| verified_event_id | False | 0 | 0.00 |
| source_url | False | 0 | 0.00 |
| language | False | 14516 | 100.00 |

## Language distribution

Not available (column absent or no populated values).

## Hazard category distribution

Not available (column absent or no populated values).

> Hazard categories and verified-event identifiers are reported as metadata only. They must not be used as clustering input.


## Event identifier distribution (external evaluation metadata)

| Source event name | Rows |
| --- | ---: |
| `hurricane_harvey` | 4434 |
| `hurricane_irma` | 4504 |
| `hurricane_maria` | 4556 |
| `srilanka_floods` | 1022 |

Duplicate IDs/texts are reported without deletion. The source TSV has multiple rows per tweet ID; consequently, report-ID uniqueness checks may fail even though all source rows were preserved. Do not treat humanitarian annotations or event identifiers as clustering features.
