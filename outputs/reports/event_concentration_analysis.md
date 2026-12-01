# Chile event concentration analysis

## Scope and caveat

This analysis describes the existing 807-row keyword-screened candidate file.
The prior label column and explanations have no auditable reviewer identity,
timestamp, or annotation procedure. The origin of its “confirmed” labels is
unknown; they are treated as legacy provisional labels, not independently
verified human ground truth. Counts below are descriptive leads pending human
annotation.

## Concentration

The previous file marks **439** `earthquake-chile-2013` candidate IDs as
confirmed, out of **638** legacy-confirmed candidate IDs overall:

**439 / 638 = 68.8%**

The remaining **199** legacy-confirmed IDs occur in **16** other source-event
files. They are unique IDs across those files and do not overlap the 439 Chile
IDs. They are not necessarily statistically independent observations: source
events and collection mechanisms introduce event-level dependence.

| Non-Chile source event | Legacy-confirmed candidate IDs |
|---|---:|
| `earthquake-costarica-2012` | 65 |
| `hurricane-maria-2017` | 33 |
| `hurricane-hagupit-2014` | 23 |
| `hurricane-sandy-2012` | 20 |
| `hurricane-irma-2017` | 13 |
| `earthquake-bohol-2013` | 12 |
| `earthquake-guatemala-2012` | 6 |
| `earthquake-pakistan-2013` | 6 |
| `flood-queensland-2013` | 6 |
| `earthquake-mexico-2017` | 4 |
| `hurricane-harvey-2017` | 3 |
| `hurricane-yolanda-2013` | 3 |
| `hurricane-pam-2015` | 2 |
| `earthquake-california-2013` | 1 |
| `flood-india-2014` | 1 |
| `tornado-oklahoma-2013` | 1 |

## Topic and text-cue audit for Chile

Within the 439 legacy-confirmed Chile records, the previous candidate-topic
keyword tags show:

- 438 contain a tsunami keyword match.
- 18 contain the `high_waves_surf` candidate-topic match; 17 of those also
  have the tsunami tag, since the screen treats “tsunami waves” as both.
- 1 has the wave/surf topic tag without the tsunami tag.
- 0 have the screen's `coastal_flooding`, `storm_surge`, `oil_spill`, or
  `other_ocean_hazards` topic tags.

Mechanical text searches also find warning/watch/advisory terms in 227
records, an occurrence/impact/wave action term in 64, a nearby negation/no-
threat/cancellation cue in 63, and a generic earthquake/quake/magnitude term
in 313. These are overlapping string matches, not reviewed event-context
labels. They cannot establish whether a tsunami occurred, whether a report is
only a warning or threat assessment, or whether a message is general
earthquake discussion. The available screen does not identify a coastal
flooding subset; human review is required to distinguish actual tsunami
reports, warnings, negative threat assessments, and general earthquake
discussion.

## Suitability for comparison

The 199 non-Chile IDs span 16 event files, but several events contribute only
one to six IDs, while Costa Rica contributes 65. Combined with keyword
selection, unverified prior labels, possible event-dependent sampling, and
the concentration in a single earthquake event, this is **not enough for
robust generalization or an event-independent comparative claim**. It may
support a limited descriptive feasibility comparison after human annotation,
with event-stratified reporting and sensitivity checks. Keep Chile records:
do not exclude a report solely because it comes from Chile. Treat source event
as traceability/evaluation metadata, never as a clustering feature.

No preprocessing, vectorization, similarity calculation, or clustering was
performed.
