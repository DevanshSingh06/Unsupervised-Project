# Leakage-group metadata summary

- Rows: **807**
- Leakage groups: **25**

## Group counts

| Leakage group ID | Rows | Human reviewer label counts | Template families |
|---|---:|---|---|
| `earthquake-bohol-2013` | 12 | Confirmed ocean/coastal hazard: 12 | standard_report: 12 |
| `earthquake-california-2013` | 1 | Confirmed ocean/coastal hazard: 1 | standard_report: 1 |
| `earthquake-chile-2013` | 468 | Confirmed ocean/coastal hazard: 448, Irrelevant: 12, Possibly relevant: 8 | standard_report: 468 |
| `earthquake-costarica-2012` | 66 | Cannot determine: 1, Confirmed ocean/coastal hazard: 64, Irrelevant: 1 | costa_rica_2012_warning_news: 43, standard_report: 23 |
| `earthquake-guatemala-2012` | 6 | Confirmed ocean/coastal hazard: 6 | standard_report: 6 |
| `earthquake-mexico-2017` | 4 | Confirmed ocean/coastal hazard: 2, Possibly relevant: 2 | standard_report: 4 |
| `earthquake-nepal-2018` | 1 | Irrelevant: 1 | standard_report: 1 |
| `earthquake-pakistan-2013` | 16 | Confirmed ocean/coastal hazard: 6, Irrelevant: 10 | standard_report: 16 |
| `flood-alberta-2013` | 5 | Irrelevant: 5 | standard_report: 5 |
| `flood-colorado-2013` | 12 | Irrelevant: 12 | standard_report: 12 |
| `flood-india-2014` | 5 | Confirmed ocean/coastal hazard: 4, Irrelevant: 1 | standard_report: 5 |
| `flood-philipinnes-2012` | 1 | Irrelevant: 1 | standard_report: 1 |
| `flood-queensland-2013` | 8 | Confirmed ocean/coastal hazard: 4, Possibly relevant: 4 | standard_report: 8 |
| `hurricane-hagupit-2014` | 23 | Confirmed ocean/coastal hazard: 23 | standard_report: 23 |
| `hurricane-harvey-2017` | 4 | Confirmed ocean/coastal hazard: 3, Possibly relevant: 1 | standard_report: 4 |
| `hurricane-irma-2017` | 15 | Confirmed ocean/coastal hazard: 15 | standard_report: 15 |
| `hurricane-maria-2017` | 36 | Confirmed ocean/coastal hazard: 34, Irrelevant: 2 | standard_report: 36 |
| `hurricane-pam-2015` | 3 | Confirmed ocean/coastal hazard: 3 | standard_report: 3 |
| `hurricane-sandy-2012` | 60 | Confirmed ocean/coastal hazard: 50, Irrelevant: 10 | standard_report: 60 |
| `hurricane-yolanda-2013` | 4 | Confirmed ocean/coastal hazard: 4 | standard_report: 4 |
| `other-singapore-haze-2013` | 1 | Irrelevant: 1 | standard_report: 1 |
| `tornado-joplin-2011` | 1 | Irrelevant: 1 | standard_report: 1 |
| `tornado-oklahoma-2013` | 1 | Confirmed ocean/coastal hazard: 1 | standard_report: 1 |
| `transportation-la-train-crash-2013` | 2 | Irrelevant: 2 | standard_report: 2 |
| `usgs_automated_alert` | 52 | Irrelevant: 52 | usgs_automated_alert: 52 |

## Interpretation

These columns are deterministic audit metadata. They do not alter the 807 report texts or any existing provenance column. `leakage_group_id=usgs_automated_alert` combines cross-folder USGS automated alerts. Other groups use the source NDJSON stem.
