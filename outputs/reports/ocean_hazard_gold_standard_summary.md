# Ocean-hazard human-reviewed gold-standard corpus

**Split caveat:** The 565/121/121 row-stratified splits are
**in-distribution (row-stratified) reference splits — NOT event- or
group-isolated generalization splits**.

- **Rows:** 807
- **Split seed:** 42
- **Split ratios:** 70% train / 15% validation / 15% test
- **Stratification:** Human reviewer label
- **Rare-label policy:** Labels too small to appear in both holdout splits are retained in train only.

## Full-corpus distributions

### Human Reviewer Label

| Value | Count |
|---|---:|
| Cannot determine | 1 |
| Confirmed ocean/coastal hazard | 680 |
| Irrelevant | 111 |
| Possibly relevant | 15 |

### Human Hazard Category

| Value | Count |
|---|---:|
| Coastal flooding | 12 |
| Extreme waves/high surf | 27 |
| Other ocean/coastal hazard | 6 |
| Storm surge | 67 |
| Tsunami | 576 |

### Event Context

| Value | Count |
|---|---:|
| Actual occurrence | 231 |
| General discussion | 108 |
| Historical reference | 3 |
| Prediction | 57 |
| Unclear | 10 |
| Warning | 398 |

### Source File

| Value | Count |
|---|---:|
| earthquake-bohol-2013.ndjson | 12 |
| earthquake-california-2013.ndjson | 5 |
| earthquake-chile-2013.ndjson | 468 |
| earthquake-costarica-2012.ndjson | 67 |
| earthquake-guatemala-2012.ndjson | 7 |
| earthquake-mexico-2017.ndjson | 4 |
| earthquake-nepal-2018.ndjson | 1 |
| earthquake-pakistan-2013.ndjson | 62 |
| flood-alberta-2013.ndjson | 5 |
| flood-colorado-2013.ndjson | 12 |
| flood-india-2014.ndjson | 5 |
| flood-philipinnes-2012.ndjson | 1 |
| flood-queensland-2013.ndjson | 8 |
| hurricane-hagupit-2014.ndjson | 23 |
| hurricane-harvey-2017.ndjson | 4 |
| hurricane-irma-2017.ndjson | 15 |
| hurricane-maria-2017.ndjson | 36 |
| hurricane-pam-2015.ndjson | 3 |
| hurricane-sandy-2012.ndjson | 60 |
| hurricane-yolanda-2013.ndjson | 4 |
| other-singapore-haze-2013.ndjson | 1 |
| tornado-joplin-2011.ndjson | 1 |
| tornado-oklahoma-2013.ndjson | 1 |
| transportation-la-train-crash-2013.ndjson | 2 |

## Human relevance by split

### Train

| Value | Count |
|---|---:|
| Cannot determine | 1 |
| Confirmed ocean/coastal hazard | 476 |
| Irrelevant | 78 |
| Possibly relevant | 10 |

### Validation

| Value | Count |
|---|---:|
| Confirmed ocean/coastal hazard | 102 |
| Irrelevant | 16 |
| Possibly relevant | 3 |

### Test

| Value | Count |
|---|---:|
| Confirmed ocean/coastal hazard | 102 |
| Irrelevant | 17 |
| Possibly relevant | 2 |

## Split sizes

| Split | Rows |
|---|---:|
| train | 565 |
| validation | 121 |
| test | 121 |
