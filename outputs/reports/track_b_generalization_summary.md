# Track B — Leakage-controlled generalization

## Binary grouped cross-validation

- Leakage groups: 25
- GroupKFold splits: 5

| Fold | Train rows | Validation rows | Train groups | Validation groups | Disjoint |
|---:|---:|---:|---|---|---|
| 1 | 339 | 468 | earthquake-bohol-2013, earthquake-california-2013, earthquake-costarica-2012, earthquake-guatemala-2012, earthquake-mexico-2017, earthquake-nepal-2018, earthquake-pakistan-2013, flood-alberta-2013, flood-colorado-2013, flood-india-2014, flood-philipinnes-2012, flood-queensland-2013, hurricane-hagupit-2014, hurricane-harvey-2017, hurricane-irma-2017, hurricane-maria-2017, hurricane-pam-2015, hurricane-sandy-2012, hurricane-yolanda-2013, other-singapore-haze-2013, tornado-joplin-2011, tornado-oklahoma-2013, transportation-la-train-crash-2013, usgs_automated_alert | earthquake-chile-2013 | yes |
| 2 | 722 | 85 | earthquake-california-2013, earthquake-chile-2013, earthquake-guatemala-2012, earthquake-mexico-2017, earthquake-nepal-2018, earthquake-pakistan-2013, flood-alberta-2013, flood-colorado-2013, flood-india-2014, flood-queensland-2013, hurricane-hagupit-2014, hurricane-harvey-2017, hurricane-irma-2017, hurricane-maria-2017, hurricane-pam-2015, hurricane-sandy-2012, other-singapore-haze-2013, tornado-joplin-2011, tornado-oklahoma-2013, usgs_automated_alert | earthquake-bohol-2013, earthquake-costarica-2012, flood-philipinnes-2012, hurricane-yolanda-2013, transportation-la-train-crash-2013 | yes |
| 3 | 722 | 85 | earthquake-bohol-2013, earthquake-california-2013, earthquake-chile-2013, earthquake-costarica-2012, earthquake-mexico-2017, earthquake-pakistan-2013, flood-alberta-2013, flood-india-2014, flood-philipinnes-2012, flood-queensland-2013, hurricane-hagupit-2014, hurricane-irma-2017, hurricane-maria-2017, hurricane-pam-2015, hurricane-yolanda-2013, other-singapore-haze-2013, transportation-la-train-crash-2013, usgs_automated_alert | earthquake-guatemala-2012, earthquake-nepal-2018, flood-colorado-2013, hurricane-harvey-2017, hurricane-sandy-2012, tornado-joplin-2011, tornado-oklahoma-2013 | yes |
| 4 | 722 | 85 | earthquake-bohol-2013, earthquake-chile-2013, earthquake-costarica-2012, earthquake-guatemala-2012, earthquake-mexico-2017, earthquake-nepal-2018, flood-colorado-2013, flood-india-2014, flood-philipinnes-2012, hurricane-hagupit-2014, hurricane-harvey-2017, hurricane-irma-2017, hurricane-maria-2017, hurricane-sandy-2012, hurricane-yolanda-2013, other-singapore-haze-2013, tornado-joplin-2011, tornado-oklahoma-2013, transportation-la-train-crash-2013 | earthquake-california-2013, earthquake-pakistan-2013, flood-alberta-2013, flood-queensland-2013, hurricane-pam-2015, usgs_automated_alert | yes |
| 5 | 723 | 84 | earthquake-bohol-2013, earthquake-california-2013, earthquake-chile-2013, earthquake-costarica-2012, earthquake-guatemala-2012, earthquake-nepal-2018, earthquake-pakistan-2013, flood-alberta-2013, flood-colorado-2013, flood-philipinnes-2012, flood-queensland-2013, hurricane-harvey-2017, hurricane-pam-2015, hurricane-sandy-2012, hurricane-yolanda-2013, tornado-joplin-2011, tornado-oklahoma-2013, transportation-la-train-crash-2013, usgs_automated_alert | earthquake-mexico-2017, flood-india-2014, hurricane-hagupit-2014, hurricane-irma-2017, hurricane-maria-2017, other-singapore-haze-2013 | yes |

## Mean grouped scores

- `logistic_regression`: accuracy=0.8682, macro-F1=0.6740
- `linear_svc`: accuracy=0.8045, macro-F1=0.6265

## In-distribution reference benchmark

**Caveat:** 565/121/121 are row-stratified reference splits and are NOT event- or group-isolated generalization splits.

- `logistic_regression`: validation 0.9504/0.8920; test 0.9339/0.8631
- `linear_svc`: validation 0.9504/0.8920; test 0.9339/0.8560

## Leave-one-major-group-out

### earthquake-chile-2013
- Train/held-out rows: 339 / 468
- `logistic_regression`: accuracy=0.8953, macro-F1=0.6266
- `linear_svc`: accuracy=0.8825, macro-F1=0.5809
### usgs_automated_alert
- Train/held-out rows: 755 / 52
- `logistic_regression`: accuracy=1.0000, macro-F1=1.0000
- `linear_svc`: accuracy=1.0000, macro-F1=1.0000

## Interpretation

The in-distribution benchmark is a leakage-prone reference only. It must not be reported as event- or group-isolated generalization.
